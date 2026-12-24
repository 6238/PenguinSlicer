"""Shared stand-ins for the connector's tests: a clock, a clock for code on real threads
(ThreadClock, with its events), the relay client, the printer link and bambulabs_api's
Printer. None of them touches a socket, the real clock or the home directory."""
import json
import os
import sys
import threading

from penguin_delivery_connector import connection_check
from penguin_delivery_connector import printer as pr
from slow_and_stuck import waiting_for

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')

with open(os.path.join(FIXTURES, 'h2s_status.json')) as _fh:
    H2S = json.load(_fh)

IDLE = {'state': pr.IDLE, 'file': '', 'percent': None, 'remaining_min': None,
        'layer': 0, 'layers': 0, 'error': None,
        'printer': {'model': 'H2S', 'name': 'Shop H2S', 'serial': '01P00A'}}

JOB = {'id': 'j8f3a2c1', 'download_path': '/printer/download/tok',
       'filename': 'sample_part.gcode.3mf', 'created_at': 1_789_300_000}
SUFFIXED = 'sample_part-j8f3a2c1.gcode.3mf'

#: What a successful upload returns. The pinned bambulabs_api's Printer.upload_file returns
#: what ftplib's storbinary returns, the server's final reply line; PrinterLink.upload hands
#: it back unchanged. After a failure during the transfer the library returns None instead.
FTP_TRANSFER_COMPLETE = '226 Transfer complete.'


def running(file_name):
    return dict(IDLE, state=pr.RUNNING, file=file_name, percent=3, remaining_min=41)


class SimulatedTimeExceeded(BaseException):
    """A test's injected sleep ran past its bound. A BaseException, so no `except
    Exception` in the connector swallows it: it reaches pytest with its message."""


#: The most simulated seconds, and the most calls, one injected sleep may add up to in a
#: test. Far beyond any test's honest waits (the longest is a day of staleness), far below
#: a wait with no end, which then fails in seconds instead of hanging the suite.
SLEEP_LIMIT_SECONDS = 2 * 24 * 3600
SLEEP_LIMIT_CALLS = 100_000


class SleepBound:
    """An injected sleep with a bound: after `seconds` simulated seconds or `calls` calls
    in all, the test fails with SimulatedTimeExceeded naming `what`."""

    def __init__(self, sleep, what, *, seconds=SLEEP_LIMIT_SECONDS, calls=SLEEP_LIMIT_CALLS):
        self.sleep = sleep
        self.what = what
        self.seconds = seconds
        self.calls = calls
        self.slept = 0.0
        self.count = 0

    def __call__(self, seconds):
        self.slept += max(0.0, float(seconds or 0))
        self.count += 1
        if self.slept > self.seconds or self.count > self.calls:
            caller = sys._getframe(1).f_code.co_name
            raise SimulatedTimeExceeded(
                f'{self.what}, sleeping in {caller}: its injected sleep passed '
                f'{self.seconds:.0f} simulated seconds or {self.calls} calls '
                f'({self.slept:.0f} s, {self.count} calls) and the test had not ended. '
                f'The wait in {caller} has no end.')
        return self.sleep(seconds)


#: The most steps (advances and sleeps together) one fake clock takes in a test. Far above
#: the busiest honest test (a day of simulated syncs, about 200,000 steps), far below a loop
#: with no end; past it the test fails with SimulatedTimeExceeded, and `slept`, which keeps
#: every sleep, never holds more than this many numbers.
CLOCK_STEP_LIMIT = 1_000_000


class StepCounter:
    """Counts a fake clock's steps and fails the test past CLOCK_STEP_LIMIT."""

    def __init__(self, what, limit=CLOCK_STEP_LIMIT):
        self.what = what
        self.limit = limit
        self.steps = 0

    def step(self):
        self.steps += 1
        if self.steps > self.limit:
            raise SimulatedTimeExceeded(
                f'{self.what} took more than {self.limit} steps and the test had not ended; '
                'a loop that moves simulated time has no end.')


class FakeClock:
    """A monotonic clock that moves only when a test or a sleep moves it."""

    def __init__(self, now=1000.0):
        self.now = now
        self.slept = []
        self.counter = StepCounter('the connector\'s fake clock')

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.counter.step()
        self.now += seconds

    def sleep(self, seconds):
        self.counter.step()
        self.slept.append(seconds)
        self.now += seconds


class FakeClockStuck(BaseException):
    """A wait on ThreadClock was never ended: nothing moved the clock past its deadline or
    set its event before the ceiling a test gave it. A BaseException, like
    SimulatedTimeExceeded, so no `except Exception` in the connector swallows it."""


class _Waiter:
    __slots__ = ('deadline', 'event', 'woken')

    def __init__(self, deadline, event):
        self.deadline, self.event, self.woken = deadline, event, False


class ThreadClock:
    """A monotonic clock for code on real threads, which moves only when a test moves it.

    `sleep(seconds)` blocks the calling thread until the clock reaches its deadline;
    `event()` makes an event (set, clear, is_set, wait) whose `wait(seconds)` ends when the
    event is set or the clock reaches the deadline, whichever comes first, so a run loop's
    stop event built from it ends every wait at once without any real time passing.

    By hand (the default), the test moves time with `advance`, which wakes every thread
    then due before it returns, and waits for a thread to reach its wait with
    `wait_for_waiters(n)`: so "the job thread is waiting, then stop() arrives" is an order
    the test writes down.

    In turns (`in_turns=True`), the threads that take part (`join()` before each starts,
    `leave()` when it ends) move time themselves: when every one of them waits on the
    clock, the clock jumps to the earliest deadline and wakes that thread. A thread busy
    in anything else, a socket say, holds time still, so the order of events on each
    thread is kept and no real time is waited for. With nobody taking part, a sleep moves
    the clock itself.

    A wait nobody ends is a stuck test, ended by test_support/slow_and_stuck.py, never by a
    count of real seconds; `ceiling` is for the tests of this clock alone (FakeClockStuck)."""

    def __init__(self, now=1000.0, *, in_turns=False, ceiling=None):
        self.now = now
        self.in_turns = in_turns
        self.ceiling = ceiling
        self.counter = StepCounter("the threads' fake clock")
        self._cond = threading.Condition()
        self._waiters = []
        self._taking_part = 0

    def __call__(self):
        return self.now

    # -- moving time ----------------------------------------------------------------------

    def advance(self, seconds):
        with self._cond:
            self.counter.step()
            self.now += seconds
            self._wake_due()

    def _wake_due(self):
        """Wake every waiter whose deadline has come or whose event is set. Under the lock;
        a woken waiter stops counting as waiting at once."""
        still = []
        for waiter in self._waiters:
            if ((waiter.deadline is not None and waiter.deadline <= self.now)
                    or (waiter.event is not None and waiter.event._flag)):
                waiter.woken = True
            else:
                still.append(waiter)
        self._waiters = still
        self._cond.notify_all()

    def _take_turn(self):
        """In turns: when everyone taking part waits, jump to the earliest deadline."""
        if not self.in_turns or len(self._waiters) < max(self._taking_part, 1):
            return
        deadlines = [w.deadline for w in self._waiters if w.deadline is not None]
        if not deadlines:
            return                     # every wait is on an event alone
        self.counter.step()
        self.now = max(self.now, min(deadlines))
        self._wake_due()

    # -- waiting --------------------------------------------------------------------------

    def sleep(self, seconds):
        self._wait(seconds, None)

    def event(self):
        return FakeEvent(self)

    def _wait(self, seconds, event):
        with self._cond:
            if event is not None and event._flag:
                return True
            if seconds is not None and seconds <= 0:
                return False
            waiter = _Waiter(None if seconds is None else self.now + seconds, event)
            self._waiters.append(waiter)
            self._cond.notify_all()
            self._take_turn()
            if not self._cond.wait_for(lambda: waiter.woken, self.ceiling):
                self._waiters.remove(waiter)
                raise FakeClockStuck(
                    f'a thread waited {seconds:g} s on the fake clock at {self.now:g} and '
                    f'nothing moved the clock or set its event within {self.ceiling:g} s '
                    'of real time')
            return event is not None and event._flag

    def waiting(self):
        """How many threads wait on the clock now."""
        with self._cond:
            return len(self._waiters)

    def wait_for_waiters(self, count):
        """Block until `count` threads wait on the clock: the event "they have reached their
        wait", on which a test moves the clock or stops them next."""
        with self._cond:
            with waiting_for(lambda: f'{count} thread(s) at a wait on the fake clock, where '
                                     f'{len(self._waiters)} are'):
                came = self._cond.wait_for(lambda: len(self._waiters) >= count, self.ceiling)
            if not came:
                raise FakeClockStuck(
                    f'{count} thread{"" if count == 1 else "s"} never reached a wait on the '
                    f'fake clock within {self.ceiling:g} s of real time '
                    f'({len(self._waiters)} did)')

    # -- taking part, in turns ------------------------------------------------------------

    def taking_part(self):
        """How many threads take part now, in turns."""
        with self._cond:
            return self._taking_part

    def join(self):
        """One more thread takes part; call it before the thread starts."""
        with self._cond:
            self._taking_part += 1

    def leave(self):
        """A thread taking part has ended."""
        with self._cond:
            self._taking_part -= 1
            self._take_turn()


class FakeEvent:
    """An event of ThreadClock: like threading.Event, but its timed wait is on the fake
    clock. The run loop's stop event in a test, so stop() ends its waits at once."""

    def __init__(self, clock):
        self._clock = clock
        self._flag = False

    def is_set(self):
        return self._flag

    def set(self):
        with self._clock._cond:
            self._flag = True
            self._clock._wake_due()

    def clear(self):
        with self._clock._cond:
            self._flag = False

    def wait(self, timeout=None):
        return self._clock._wait(timeout, self)


class FakeCheck:
    """Stands in for connection_check.check (`__main__.run_check`): six steps, all `ok`
    unless `fails` names the step that fails first, with `reason` and `detail`; a failing
    `system` comes after the ports' failure, with `finding`. A check made with `reach_only`
    passes unless the ports or the system fail. Each call is kept in `calls`."""

    def __init__(self, fails=None, *, reason='other', detail='why', finding=None):
        self.cc = connection_check
        self.fails, self.reason, self.detail, self.finding = fails, reason, detail, finding
        self.calls = []

    def __call__(self, address, serial, access_code, ports=None, *, clock=None,
                 reach_only=False, **_pieces):
        self.calls.append({'address': address, 'serial': serial, 'access_code': access_code,
                           'ports': ports, 'reach_only': reach_only})
        cc = self.cc
        fails = self.fails
        if reach_only and fails not in ('ports', 'system'):
            fails = None
        steps, failed = [], False
        for name in cc.STEPS:
            if name == 'system' and fails == 'ports':
                # The system is asked after the ports failed, and finds nothing.
                steps.append(cc.Step('system', cc.OK, None, 0))
            elif failed:
                steps.append(cc.Step(name, cc.NOT_REACHED, None, 0))
            elif name == 'ports' and fails == 'system':
                steps.append(cc.Step('ports', cc.FAILED, 'no_route', 12, detail='no route'))
            elif name == fails:
                steps.append(cc.Step(name, cc.FAILED, self.reason, 12, detail=self.detail,
                                     finding=self.finding if name == 'system' else None))
                failed = True
            elif reach_only and name not in ('ports', 'system'):
                steps.append(cc.Step(name, cc.NOT_REACHED, None, 0))
            else:
                steps.append(cc.Step(name, cc.OK, None, 7))
        return steps


class FakeRelay:
    """Stands in for RelayClient. Set an *_error to make the next call of that kind fail."""

    def __init__(self, token=None):
        self.token = token
        self.exchanges = []
        self.offers = []
        self.syncs = []
        self.progress = []
        self.acks = []
        self.ack_codes = []
        self.ack_details = []
        self.ack_fields = []
        self.downloads = []
        self.gates = []
        self.exchange_result = 'signed'
        self.exchange_error = None
        self.sync_job = None
        self.sync_error = None
        self.ack_result = True
        self.ack_error = None
        self.download_error = None
        self.download_errors = []       # one per attempt, in order; None succeeds
        self.gate_outcomes = []         # one per ask; an exception is raised; empty: 'start'
        self.content = b'3mf-bytes'
        self.telemetry_bodies = []      # (body, token) of each telemetry request
        self.telemetry_answers = []     # one per request; an exception is raised; empty:
                                        # every report accepted

    def telemetry(self, body, *, token=None):
        self.telemetry_bodies.append((json.loads(json.dumps(body)), token))
        if self.telemetry_answers:
            answer = self.telemetry_answers.pop(0)
            if callable(answer):
                answer = answer(body)       # runs while the request is in flight
            if isinstance(answer, BaseException):
                raise answer
            return answer
        return 'accepted', body['reports'][-1]['n']

    def exchange(self, code, **offered):
        """`offered`: what the connector sent beside its code (connector, printer_name,
        printer_model), in `offers`."""
        self.exchanges.append(code)
        self.offers.append(offered)
        if self.exchange_error:
            error, self.exchange_error = self.exchange_error, None
            raise error
        self.token = self.exchange_result
        return self.exchange_result

    def sync(self, snapshot, job_progress=None):
        self.syncs.append(snapshot)
        self.progress.append(job_progress)
        if self.sync_error:
            error, self.sync_error = self.sync_error, None
            raise error
        job, self.sync_job = self.sync_job, None
        return job

    def ack(self, job_id, ok, error=None, *, code=None, detail=None, fields=None):
        self.acks.append((job_id, ok, error))
        self.ack_codes.append(code)
        self.ack_details.append(detail)
        self.ack_fields.append(fields)
        if self.ack_error:
            failure, self.ack_error = self.ack_error, None
            raise failure
        return self.ack_result

    def start_gate(self, job_id, instance):
        self.gates.append((job_id, instance))
        if self.gate_outcomes:
            outcome = self.gate_outcomes.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome
        return 'start'

    def download(self, path, dest, *, size=None, sha256=None, progress=None,
                 cancelled=None):
        self.downloads.append((path, dest))
        if self.download_errors:
            error = self.download_errors.pop(0)
            if error is not None:
                raise error
        if self.download_error:
            raise self.download_error
        with open(dest, 'wb') as fh:
            fh.write(self.content)
        if progress is not None:
            progress(len(self.content), size)


class FakePrinter:
    """Stands in for PrinterLink. `starts_running` makes start() behave like a printer that
    picks the file up at once and reports it under the name it was uploaded as."""

    def __init__(self, snapshot=None, starts_running=False):
        self._snapshot = snapshot or dict(IDLE)
        self.uploads = []
        self.starts = []
        self.deleted = []
        self.upload_error = None
        self.upload_errors = []         # one per attempt, in order; None succeeds
        self.start_result = True
        self.start_error = None
        self.starts_running = starts_running
        self.snapshot_calls = 0
        #: Every stop message the connector sent, and what the printer does with the next:
        #: 'obeyed' (the print ends FAILED), 'ignored', 'not_connected' (False, nothing
        #: changes) or an exception, raised.
        self.stops = 0
        self.stop_outcome = 'obeyed'

    def set(self, snapshot):
        self._snapshot = snapshot

    def snapshot(self):
        self.snapshot_calls += 1
        return dict(self._snapshot)

    def upload(self, local_path, remote_name, *, progress=None, cancelled=None):
        if self.upload_errors:
            error = self.upload_errors.pop(0)
            if error is not None:
                raise error
        if self.upload_error:
            raise self.upload_error
        if cancelled is not None and cancelled():
            raise pr.UploadCancelled('cancelled')
        with open(local_path, 'rb') as fh:
            data = fh.read()
        self.uploads.append((remote_name, data))
        if progress is not None:
            progress(len(data), len(data))
        return f'the printer has all {len(data)} bytes'

    def delete(self, remote_name):
        self.deleted.append(remote_name)
        return pr.REMOVED, '250 Delete operation successful.'

    def start(self, remote_name):
        self.starts.append(remote_name)
        if self.start_error is not None:
            raise self.start_error
        if self.starts_running and self.start_result:
            self.set(running(remote_name))
        return self.start_result

    def stop(self):
        """PrinterLink.stop: True when the stop message was published."""
        outcome = self.stop_outcome
        if isinstance(outcome, BaseException):
            raise outcome
        if outcome == 'not_connected':
            return False
        self.stops += 1
        self.last_stop_sequence = str(100 + self.stops)
        self._stop_answers = []
        if outcome == 'refused':
            # The H2S's answer to a stop it does not take (seen Sat 2026-12-05).
            self.answer_stop({'result': 'FAIL', 'reason': 'ERROR COMMAND',
                              'is_from_mqtt': True})
        if outcome == 'obeyed' and self._snapshot.get('state') in (pr.RUNNING, pr.PAUSED):
            self.set(dict(self._snapshot, state=pr.ERROR))
        return True

    #: The warning answers sent (`(command, print_error, job_id)`), what `answer_warning` gives,
    #: and the printer's replies to the last, as PrinterLink keeps them.
    warning_published = True
    warning_replies_heard = 0
    _warning_replies = ()

    def answer_warning(self, command, print_error, job_id):
        self.warnings_answered = [*getattr(self, 'warnings_answered', []),
                                  (command, print_error, job_id)]
        self._warning_replies = []
        return self.warning_published

    def reply_to_warning(self, reply):
        self._warning_replies = [*self._warning_replies, dict(reply)]
        self.warning_replies_heard += 1

    def warning_replies(self):
        return '900', [dict(r) for r in self._warning_replies]

    #: PrinterLink's answers to a stop: how many were heard, and stop_answers().
    stop_answers_heard = 0
    last_stop_sequence = None
    _stop_answers = ()

    def answer_stop(self, answer):
        """The printer answers a stop, as PrinterLink keeps it."""
        self._stop_answers = [*self._stop_answers, dict(answer)]
        self.stop_answers_heard += 1

    def stop_answers(self):
        return self.last_stop_sequence, [dict(a) for a in self._stop_answers]


class FakeReasonCode:
    """paho's ReasonCode as far as PrinterLink reads it: `value`, `is_failure`, its words."""

    def __init__(self, value, words):
        self.value, self.words = value, words
        self.is_failure = value >= 128 or value in (1, 2, 3, 4, 5)

    def __str__(self):
        return self.words


CONNECTED = FakeReasonCode(0, 'Success')
NOT_AUTHORIZED = FakeReasonCode(135, 'Not authorized')


class FakePaho:
    """paho's Client as far as PrinterLink uses it: the attempt's and the failed attempt's
    callbacks, the doubling delay between attempts, and the socket's TLS version."""

    def __init__(self):
        self.on_pre_connect = None
        self.on_connect_fail = None
        #: paho's message callback: the library sets its own `_on_message` here.
        self.on_message = None
        self.suppress_exceptions = False
        self._reconnect_delay = None
        self._reconnect_min_delay = 1
        self._reconnect_max_delay = 120
        self.tls_version = 'TLSv1.2'
        #: (topic, payload, qos) of each publish, and whether the next completes:
        #: 'published', 'never' (the wait ends at its limit, unpublished) or an exception.
        self.published = []
        self.publish_outcome = 'published'
        self.publish_waits = []

    def publish(self, topic, payload=None, qos=0, retain=False):
        outcome = self.publish_outcome
        if isinstance(outcome, BaseException):
            raise outcome
        self.published.append((topic, payload, qos))
        paho = self

        class Info:
            rc = 0

            def wait_for_publish(self, timeout=None):
                paho.publish_waits.append(timeout)

            def is_published(self):
                return outcome == 'published'

        return Info()

    def socket(self):
        version = self.tls_version
        return type('FakeTLSSocket', (), {'version': lambda self: version})()

    def disconnect(self):
        pass


class FakeMqtt:
    """bambulabs_api's PrinterMQTTClient as far as PrinterLink uses it, with the steps of a
    connection a test plays on it in order: an attempt that fails with an error, one the
    printer refuses (its access code), one that connects, and a connection lost."""

    def __init__(self):
        self._client = FakePaho()
        self.command_topic = 'device/SERIAL0001/request'
        self.on_connect_handler = None
        self.on_message_handler = None
        self.on_disconnect_handler = None
        #: What the library merged from the documents it read (its `_data`).
        self.merged = {}
        self._client.on_message = self._on_message

    def _on_message(self, client, userdata, msg):
        """The library's own message callback, as the pinned version has it: it parses the
        payload and merges it before its hook, so a payload that is not JSON, or JSON that
        is not an object, raises before `on_message_handler` is called."""
        doc = json.loads(msg.payload)
        for key, value in doc.items():
            self.merged.setdefault(key, {}).update(value)
        if self.on_message_handler is not None:
            self.on_message_handler(self, client, userdata, msg)

    def delivers(self, payload):
        """paho hands one message on the report topic to its `on_message`, whatever sits
        there; with `suppress_exceptions` set, as the connector sets it, a callback's
        exception is swallowed and paho goes on."""
        message = type('FakeMessage', (), {'payload': payload,
                                           'topic': 'device/SERIAL/report'})()
        try:
            self._client.on_message(self._client, None, message)
        except Exception:
            if not self._client.suppress_exceptions:
                raise

    def pushall(self):
        return True

    def _delay(self):
        paho = self._client
        paho._reconnect_delay = (paho._reconnect_min_delay if paho._reconnect_delay is None
                                 else min(paho._reconnect_delay * 2, paho._reconnect_max_delay))

    def attempt_fails(self, error):
        """paho's reconnect: the attempt's callback, the error, the failed attempt's callback
        inside the handler of that error, then its wait."""
        self._client.on_pre_connect(self._client, None)
        try:
            raise error
        except type(error):
            self._client.on_connect_fail(self._client, None)
        self._delay()

    def attempt_refused(self, code=NOT_AUTHORIZED):
        self._client.on_pre_connect(self._client, None)
        self.on_connect_handler(self, self._client, None, {}, code, None)
        self.on_disconnect_handler(self, self._client, None, {}, code, None)
        self._delay()

    def attempt_connects(self):
        self._client.on_pre_connect(self._client, None)
        self._client._reconnect_delay = None
        self.on_connect_handler(self, self._client, None, {}, CONNECTED, None)

    def speaks(self, report):
        """The printer sends a status document: the library's message callback, with the
        MQTT message last."""
        message = type('FakeMessage', (), {'payload': json.dumps({'print': report}).encode()})()
        self.on_message_handler(self, self._client, None, message)

    def drops(self, words='Unspecified error'):
        self.on_disconnect_handler(self, self._client, None, {},
                                   FakeReasonCode(128, words), None)


class StepExecutor:
    """Holds a submitted job until the test releases it, the way a job thread would still
    be running while the loop keeps ticking."""

    def __init__(self):
        self.pending = []
        self.shutdowns = 0

    def submit(self, fn, *args, **kwargs):
        self.pending.append((fn, args, kwargs))

    def release(self):
        fn, args, kwargs = self.pending.pop(0)
        fn(*args, **kwargs)

    def shutdown(self, wait=True):
        self.shutdowns += 1


class _FakeDataConnection:
    def __init__(self, tls_version):
        self._tls_version = tls_version
        if tls_version is not None:
            self.version = lambda: self._tls_version     # an ssl.SSLSocket has version()


class FakeFTPS:
    """The library's ImplicitFTP_TLS as far as PrinterLink uses it: `timeout`, and
    `ntransfercmd`, which ftplib's transfer calls to open the data connection; that
    connection is made under `data_tls_version` (None: a plain socket, no `version`)."""

    def __init__(self):
        self.timeout = None
        self.data_tls_version = 'TLSv1.2'

    def ntransfercmd(self, cmd, rest=None):
        return _FakeDataConnection(self.data_tls_version), None


class _FakeFtpClient:
    """bambulabs_api's PrinterFTPClient as far as PrinterLink uses it: `ftps` (whose
    timeout is set) and list_directory, which answers (reply, LIST lines) or, after a
    swallowed failure, None."""

    def __init__(self, printer):
        self._printer = printer
        self.ftps = FakeFTPS()

    def list_directory(self, path=None):
        if self._printer.list_fails:
            return None
        if self._printer.list_lines != 'files':       # a listing in a format of its own
            lines = self._printer.list_lines
            return '226 Transfer complete.', None if lines is None else list(lines)
        lines = [f'-rw-rw-rw- 1 root root {len(data)} Nov 19 18:00 {name}'
                 for name, data in sorted(self._printer.files.items())]
        return '226 Transfer complete.', lines


class FakeBambuPrinter:
    """Stands in for bambulabs_api.Printer, with the method names and return conventions of
    the pinned bambulabs_api (connector/pyproject.toml): upload_file returns the FTP server's
    final reply on success and None when its own FTPS code caught a failure during the
    transfer (a refused connection or login raises instead)."""

    def __init__(self, ip_address, access_code, serial):
        self.ip_address, self.access_code, self.serial = ip_address, access_code, serial
        self.report = {}
        self.started = None
        self.uploaded = None
        self.mqtt_running = False
        self.connected = True
        self.upload_returns_none = False    # a failure during the transfer: nothing arrives
        self.arrives_but_426 = False        # the H2S case: all bytes arrive, reply 426
        self.short_by = 0                   # the reply says 226 but bytes are missing
        self.upload_raises = None           # a refused connection or login
        self.list_fails = False
        self.list_lines = 'files'           # or the LIST lines answered instead (or None)
        self.files = {}                    # what the printer's FTP server lists
        self.deleted = []
        self.delete_failure = None          # the reply the library logs and swallows ('' logs none)
        self.delete_reply = None            # a reply of its own answered for the delete
        self.delete_raises = None           # a refused connection or login
        self.report_after_start = None
        self.ftp_client = _FakeFtpClient(self)
        #: The messages the connector published on the command topic, and its requests for
        #: a whole report through the library's `pushall`.
        self.commands = []
        self.pushalls = 0
        #: The command topic only (the connector's own start goes there): a test that plays
        #: the steps of a connection puts a FakeMqtt in its place.
        self.mqtt_client = _CommandClient(self)

    def delete_file(self, file_path):
        """Like the library: the FTP server's reply on success; a failure is logged and
        swallowed (None), the way its connect_and_run does with ftplib's error for a 5xx
        or 4xx reply; a refused connection or login raises."""
        import logging
        logger = logging.getLogger('bambulabs_api')
        if self.delete_raises is not None:
            raise self.delete_raises
        logger.info(f'Deleting file: {file_path}')
        self.deleted.append(file_path)
        if self.delete_failure is not None:
            if self.delete_failure:
                logger.error(f'Failed to execute function: {self.delete_failure}')
            return None
        if self.delete_reply is not None:
            return self.delete_reply
        if self.files.pop(file_path, None) is None:
            logger.error('Failed to execute function: 550 No such file.')
            return None
        return '250 Delete operation successful.'

    def mqtt_start(self):
        self.mqtt_running = True

    def mqtt_stop(self):
        self.mqtt_running = False

    def camera_start(self):          # never called: Pillow frames cost the connector's computer
        raise AssertionError('the connector must not start the camera')

    def mqtt_client_connected(self):
        return self.connected

    def mqtt_dump(self):
        return {'print': self.report}

    def upload_file(self, file_obj, filename):
        """Like the library: blocks of 32768 bytes read from the file object; a failure
        during the transfer is logged and swallowed (None); the file object is closed."""
        import logging
        logger = logging.getLogger('bambulabs_api')
        if self.upload_raises is not None:
            file_obj.close()
            raise Exception(f'Exception occurred during file upload: {self.upload_raises}')
        # storbinary's transfercmd opens the data connection through ntransfercmd.
        self.ftp_client.ftps.ntransfercmd(f'STOR {filename}')
        chunks = []
        try:
            while True:
                block = file_obj.read(32768)
                if not block:
                    break
                chunks.append(block)
        except Exception as e:                       # what connect_and_run does
            logger.error(f'Failed to execute function: {e}')
            self.files[filename] = b''.join(chunks)  # a partial file is left behind
            return None
        finally:
            file_obj.close()
        data = b''.join(chunks)
        if self.upload_returns_none:
            logger.error('Failed to execute function: 550 Could not create file.')
            return None              # what the library returns after logging a failure
        if self.short_by:
            data = data[:-self.short_by]
        self.files[filename] = data
        self.uploaded = (filename, data)
        if self.arrives_but_426:
            logger.error('Failed to execute function: 426 Failure reading network stream.')
            return None
        return FTP_TRANSFER_COMPLETE

    def start_print(self, *args, **kwargs):
        raise AssertionError('the start is the connector\'s own message, never the '
                             'library\'s start_print')

    def took_command(self, payload):
        """A message the connector published on the command topic. A start (`project_file`)
        is read as the printer would: `started` holds what it names, and the printer reports
        it as `report_after_start` says."""
        try:
            command = json.loads(payload).get('print') or {}
        except (ValueError, AttributeError):
            return
        self.commands.append(command)
        if command.get('command') != 'project_file':
            return
        plate = str(command.get('param') or '')
        number = plate[len('Metadata/plate_'):-len('.gcode')] if plate.startswith(
            'Metadata/plate_') else plate
        self.started = {'filename': command.get('file'),
                        'plate_number': int(number) if number.isdigit() else plate,
                        'use_ams': command.get('use_ams'),
                        'ams_mapping': list(command.get('ams_mapping') or []),
                        'flow_calibration': command.get('flow_cali')}
        if self.report_after_start is not None:
            self.report = self.report_after_start(command.get('file'))


class _CommandPaho(FakePaho):
    """paho's client on the command topic: each message published is handed to the fake
    printer as it would arrive there."""

    def __init__(self, printer):
        super().__init__()
        self._printer = printer

    def publish(self, topic, payload=None, qos=0, retain=False):
        info = super().publish(topic, payload, qos, retain)
        self._printer.took_command(payload)
        return info


class _CommandClient:
    """bambulabs_api's MQTT client as far as the connector publishes through it: the command
    topic, paho's client, and the library's `pushall`; no hooks, so the library is listened
    to as a stand-in is."""

    def __init__(self, printer):
        self._printer = printer
        self.command_topic = f'device/{printer.serial}/request'
        self._client = _CommandPaho(printer)

    def pushall(self):
        self._printer.pushalls += 1
        return True
