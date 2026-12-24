"""The Python test build: the Python connector, speaking the wire
(docs/plans/2026-12-23-rust-connector-plan.md, "The wire") instead of using the network, the
printer and the clock.

What is real: the run loop, the relay's client, the settings file, the note of a start, and
`PrinterLink` with its merge, reading the printer's messages and its replies. What asks the
harness: the HTTP session under the relay's client, the sleep, the printer library under
`PrinterLink` (which a stop and a warning answer go through), and the file sent to the printer,
its removal and the start. The kill points are placed by wrapping the note's `save` in this
process; the connector's own code knows nothing of them, and nothing of the planted faults
(`FAULTS`), which are patched into it here.

Run with `--serve <descriptor>` it is the one Python with everything imported that forks a
process for each connector (wire.py's `_Forks`). It imports nothing of the harness."""

import base64
import errno
import functools
import itertools
import json
import os
import signal
import sys
import time
import traceback
from collections import deque
from urllib.parse import urlparse

MISTAKE = 70


def on_one_chunk(function):
    """`function`, called with one large chunk of Python's own stack under it and all it calls.

    CPython keeps its frames in chunks of 16 KB, mapped when a call needs the next one and
    unmapped when that call returns. Code whose loop sits at the edge of a chunk maps and unmaps
    one at every call it makes: that was a third of the time of the random sequences, and most
    of what they cost the system. The frame `call`, which claims a stack of 512 KB it never
    touches, makes Python map a chunk of a megabyte, and what it calls has the rest of it."""
    def call(*args, **kwargs):
        return function(*args, **kwargs)
    call.__code__ = call.__code__.replace(co_stacksize=1 << 16)
    return functools.wraps(function)(call)


class Clock:
    """The only clock of this process: moved by each command and each answer."""

    now = 0.0
    wall = 0.0


def _no_sleep(_seconds):
    raise RuntimeError('the connector slept on the real clock')


if __name__ == '__main__':
    # Before the connector is imported, so that the clocks it binds as defaults are these too.
    # In a process of its own only: imported by in_process.py, the clocks are the tests' too.
    time.monotonic = lambda: Clock.now
    time.time = lambda: Clock.wall
    time.sleep = _no_sleep

import requests                                                                  # noqa: E402

from penguin_delivery_connector import __main__ as connector_main                # noqa: E402
from penguin_delivery_connector import certificate, config, connection_check    # noqa: E402
from penguin_delivery_connector import last_connection, looking, observe, outage # noqa: E402
from penguin_delivery_connector import pairing, paths                            # noqa: E402
from penguin_delivery_connector import printer as printer_module                 # noqa: E402
from penguin_delivery_connector import print_stop, run_loop, start_record        # noqa: E402
from penguin_delivery_connector import telemetry, warning_answer                 # noqa: E402
from penguin_delivery_connector.printer_messages import PrinterMessages          # noqa: E402
from penguin_delivery_connector.real_time import RealTime                        # noqa: E402
from penguin_delivery_connector.relay_client import RelayClient                  # noqa: E402
from penguin_delivery_connector.telling import Telling                           # noqa: E402

REAL_TIME = RealTime(lambda: Clock.now, lambda: Clock.wall)
#: The settings of time `open` may replace, by the run loop's names in lower case.
SECONDS = ('start_slow_seconds', 'start_settle_seconds', 'leftover_end_seconds',
           'printer_wait_seconds', 'warning_report_wait_seconds')
POINTS = ('gate', 'noted', 'sent', 'marked')

FAILURES = {
    'no_connection': lambda: requests.ConnectionError('[Errno 111] Connection refused'),
    'reset': lambda: requests.ConnectionError('Connection reset by peer'),
    'closed': lambda: requests.ConnectionError("('Connection aborted.', RemoteDisconnected())"),
    'no_name': lambda: requests.ConnectionError('Failed to resolve (NameResolutionError)'),
    'not_secure': lambda: requests.exceptions.SSLError('certificate verify failed'),
    'connect_timeout': lambda: requests.exceptions.ConnectTimeout('connect timed out'),
    'read_timeout': lambda: requests.exceptions.ReadTimeout('read timed out'),
}


class Mistake(BaseException):
    """The harness said something this build does not know: the process ends with 70."""


# --- this end of the wire --------------------------------------------------------------------

class Wire:
    def __init__(self):
        self.commands = {}
        self._read = b''
        self._said = []
        self._asks = 0
        #: What takes the events of each connected printer, by its serial number.
        self.listeners = {}
        self._events = deque()
        self._taking = False

    def tell(self, what, **fields):
        """Kept until the next question or `done`, which go in the same write."""
        self._said.append(json.dumps({'tell': what, **fields}))

    def ask(self, what, **fields):
        """Ask, and carry out whatever the harness commands before it answers."""
        self._asks += 1
        number = self._asks
        self._send({'ask': what, 'n': number, **fields})
        while True:
            message = self._next()
            if 'do' in message:
                self.carry_out(message)
            elif message.get('answer') == number:
                return message
            else:
                raise Mistake(f'question {number} is open, and the harness said {message}')

    def listen(self):
        while True:
            message = self._next()
            if 'do' not in message:
                raise Mistake(f'no question is open, and the harness said {message}')
            self.carry_out(message)

    def carry_out(self, message):
        command = self.commands.get(message['do'])
        if command is None:
            raise Mistake(f'unknown command {message}')
        self._send({'done': message['n'], **(command(message) or {})})
        if message['do'] == 'close':
            _exit(0)

    def _send(self, message):
        self._said.append(json.dumps(message))
        data = ('\n'.join(self._said) + '\n').encode()
        self._said.clear()
        while data:
            data = data[os.write(1, data):]

    def _next(self):
        while b'\n' not in self._read:
            data = os.read(0, 1 << 18)
            if not data:
                _exit(1)                        # the harness is gone
            self._read += data
        line, _, self._read = self._read.partition(b'\n')
        return self.heard(json.loads(line))

    def heard(self, message):
        """What every line of the harness does before it is acted on: the clocks, the events."""
        Clock.now, Clock.wall = message['now'], message['wall']
        self._take(message.get('events') or ())
        return message

    def _take(self, events):
        """The events that came with a line, before anything is done about the line itself. One
        that comes while another is taken (which may ask a question) is taken after it."""
        self._events.extend(events)
        if self._taking:
            return
        self._taking = True
        try:
            while self._events:
                event = self._events.popleft()
                if event.get('printer') not in self.listeners:
                    raise Mistake(f'an event of a printer that is not connected: {event}')
                self.listeners[event['printer']](event)
        finally:
            self._taking = False


# --- the relay's transport -------------------------------------------------------------------

class Answer:
    """An `http` answer as the relay's client reads a `requests.Response`."""

    def __init__(self, message):
        self.status_code = message['status']
        self.headers = requests.structures.CaseInsensitiveDict(message.get('headers') or {})
        self._chunks = [base64.b64decode(chunk) for chunk in message.get('chunks') or ()]
        self._broken = message.get('broken')

    def iter_content(self, chunk_size=None):
        yield from self._chunks
        if self._broken:
            raise FAILURES[self._broken]()

    @property
    def text(self):
        return b''.join(self.iter_content()).decode('utf-8', 'replace')

    def json(self):
        return json.loads(self.text)

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False


class Session:
    def __init__(self, wire, address):
        self._wire = wire
        self._address = address

    def _send(self, method, url, headers=None, json=None, timeout=None, stream=False,
              **_ignored):
        answer = self._wire.ask('http', method=method, path=url[len(self._address):],
                                headers=headers or {}, body=json, timeout=timeout)
        if 'failed' in answer:
            raise FAILURES[answer['failed']]()
        if not stream and 'broken' in answer:
            # requests reads such a body whole before it returns.
            raise FAILURES[answer['broken']]()
        return Answer(answer)

    def post(self, url, **kwargs):
        return self._send('POST', url, **kwargs)

    def get(self, url, **kwargs):
        return self._send('GET', url, **kwargs)


# --- the printer -----------------------------------------------------------------------------

class _Message:
    def __init__(self, payload):
        self.payload = payload


class _Sent:
    """What the MQTT client says of a message it was given."""

    def __init__(self, accepted):
        self._accepted = accepted
        self.rc = 0 if accepted else 4                      # paho's "not connected"

    def wait_for_publish(self, timeout=None):
        pass

    def is_published(self):
        return self._accepted


class _Socket:
    def __init__(self, tls_version):
        self._tls_version = tls_version

    def version(self):
        return self._tls_version


class _Paho:
    """The MQTT client under the printer library, as far as `PrinterLink` uses it."""

    _reconnect_min_delay, _reconnect_max_delay = 1, 120
    _reconnect_delay = None
    tls_version = None

    def __init__(self, library):
        self._library = library
        self.on_message = library.read
        self.on_pre_connect = self.on_connect_fail = None

    def socket(self):
        return _Socket(self.tls_version)

    def failed(self, event):
        """A try that failed, as paho says it: its callback inside the handler of the error,
        or, for a refused login, the connection's own answer."""
        library, next_try = self._library, event.get('next_try_s')
        # What `PrinterLink` reads the next wait from: paho doubles the last one.
        self._reconnect_delay = None if next_try in (None, 1) else next_try / 2
        if event['failed'] == 'access_code':
            refused = _Reason(event.get('detail') or 'Not authorized')
            library.on_connect_handler(library, self, None, {}, refused, None)
            library.on_disconnect_handler(library, self, None, {}, refused, None)
            return
        if event['failed'] not in ATTEMPT_ERRORS:
            raise Mistake(f'unknown reason of a failed try: {event}')
        try:
            raise ATTEMPT_ERRORS[event['failed']](event.get('detail'))
        except OSError:
            self.on_connect_fail(self, None)

    def publish(self, _topic, payload, qos=0):
        message = json.loads(payload)
        command = message.get('print') or {}
        sequence = command.get('sequence_id')
        if message == printer_module.PUSHALL_MESSAGE:
            # Not by the library's `pushall`, which `PrinterLink` has replaced by one that only
            # holds the request.
            self._library.asks('ask_report')
        elif message == printer_module.MODEL_QUESTION:
            # Needs no asking: its answer is among the messages the harness gives after each
            # connection.
            pass
        elif message == printer_module.stop_message(printer_module.STOP_FORM, sequence):
            return _Sent(self._library.asks('stop', sequence_id=sequence))
        elif message == printer_module.warning_message(
                command.get('command'), command.get('err'), command.get('job_id'), sequence):
            return _Sent(self._library.asks(
                'answer_warning', command=command['command'],
                print_error=int(command['err']), job_id=command['job_id'],
                sequence_id=sequence))
        else:
            raise Mistake(f'a message to the printer the wire has no question for: {payload}')
        return _Sent(True)

    def disconnect(self):
        pass


class _Reason(str):
    """paho's reason code: a name, and a value that says whether it is a failure."""

    value = 135
    is_failure = True

    def getName(self):  # noqa: N802  (paho's name)
        return str(self)


class _OnlyWords(OSError):
    """An error whose text is the one given."""

    def __init__(self, words, number):
        super().__init__(number, words)
        self._words = words

    def __str__(self):
        return self._words


class _Refused(_OnlyWords, ConnectionRefusedError):
    pass


class _TimedOut(_OnlyWords, TimeoutError):
    pass


ATTEMPT_ERRORS = {
    'refused': lambda words: _Refused(words or '[Errno 111] Connection refused',
                                      errno.ECONNREFUSED),
    'timeout': lambda words: _TimedOut(words or 'timed out', errno.ETIMEDOUT),
    'no_route': lambda words: _OnlyWords(words or '[Errno 113] No route to host',
                                         errno.EHOSTUNREACH),
}


class _MqttClient:
    """The printer library's MQTT client: it merges each message one level deep and keeps
    what it holds across a reconnect, as bambulabs_api's does."""

    command_topic = 'device/request'
    pushall_aggressive = True

    def __init__(self, wire, serial):
        self._wire = wire
        self._serial = serial
        self.on_message_handler = self.on_connect_handler = self.on_disconnect_handler = None
        self.held = {}
        self._client = _Paho(self)

    def asks(self, what, **fields):
        """Hand the printer a message, as the wire's question `what`: whether it took it."""
        return self._wire.ask(what, printer=self._serial, **fields).get('accepted')

    def pushall(self):
        self.asks('ask_report')
        return True

    def read(self, _client, _userdata, message):
        document = json.loads(message.payload)
        if not isinstance(document, dict):
            return                          # the real one raises here, and paho goes on
        for key, value in document.items():
            self.held.setdefault(key, {}).update(value)
        self.on_message_handler(self, None, None, message)


class _BrokenFiles:
    """The printer library's file transfer, failing inside the library with an error that is
    none of the network's."""

    def __init__(self, fault):
        self._fault = fault

    @property
    def ftps(self):
        raise type(self._fault['kind'], (Exception,), {})(self._fault['message'])


class Library:
    """bambulabs_api.Printer as `PrinterLink` meets it, fed by the events of the wire."""

    def __init__(self, wire, serial):
        self._wire = wire
        self._serial = serial
        self.mqtt_client = _MqttClient(wire, serial)
        self._connected = False

    def take(self, event):
        client = self.mqtt_client
        paho = client._client
        if 'message' in event:
            paho.on_message(None, None, _Message(json.dumps(event['message']).encode()))
        elif 'raw' in event:
            paho.on_message(None, None, _Message(base64.b64decode(event['raw'])))
        elif event.get('connecting') is True:
            paho.on_pre_connect(paho, None)
        elif 'failed' in event:
            paho.failed(event)
        elif event.get('connected') is True:
            self._connected = True
            paho.tls_version = event.get('tls_version')
            client.on_connect_handler(client, None, None, None, 0, None)
        elif event.get('connected') is False:
            self._connected = False
            why = event.get('why')
            client.on_disconnect_handler(client, None, None, None,
                                         None if why is None else _Reason(why), None)
        else:
            raise Mistake(f'unknown event: {event}')

    def mqtt_start(self):
        self._wire.listeners[self._serial] = self.take
        self._wire.ask('connect', printer=self._serial)

    def mqtt_stop(self):
        if self._wire.listeners.pop(self._serial, None) is not None:
            self._wire.tell('disconnect', printer=self._serial)

    def mqtt_client_connected(self):
        return self._connected

    def mqtt_dump(self):
        return self.mqtt_client.held


class Printer(printer_module.PrinterLink):
    """The real link, its picture made from the messages the harness gives; what goes to the
    printer otherwise is a question."""

    def __init__(self, wire, entry, log, **heard):
        self._wire = wire
        super().__init__(entry.printer_ip, entry.printer_serial, entry.access_code,
                         model=entry.printer_model or None, log=log,
                         printer_factory=lambda *_args: Library(wire,
                                                                        entry.printer_serial),
                         ports=entry.printer_ports(), clock=lambda: Clock.now,
                         wall_clock=lambda: Clock.wall, real_time=REAL_TIME,
                         sleep=lambda seconds: wire.ask('sleep', seconds=seconds), **heard)

    def snapshot(self):
        picture = super().snapshot()
        self._wire.tell('read', printer=self.serial, state=picture['state'],
                        whole=picture.get('whole') is not False,
                        report_age_s=picture['report_age_s'], job_name=picture['job_name'],
                        file=picture['file'])
        return picture

    def upload(self, local_path, remote_name, *, progress=None, cancelled=None):
        size = os.path.getsize(local_path)
        answer = self._wire.ask('upload', printer=self.serial, name=remote_name,
                                file=os.path.abspath(local_path), size=size)
        if 'failed' in answer:
            raise printer_module.UploadFailed(answer['failed'])
        if 'fault' in answer:
            self._printer.ftp_client = _BrokenFiles(answer['fault'])
            return super().upload(local_path, remote_name, progress=progress,
                                  cancelled=cancelled)
        if progress is not None:
            progress(size, size)
        return f'the printer has all {size} bytes'

    def delete(self, remote_name):
        answer = self._wire.ask('delete', printer=self.serial, name=remote_name)
        outcome = answer['outcome']
        return (printer_module.UNCONFIRMED if outcome == 'failed' else outcome), answer['said']

    def start(self, remote_name, source=None):
        if source is not None:
            printer_module.start_fields(source)
        with self._answers_lock:
            # As the real start does: from here the printer's answer is kept for this job.
            self._start_job = printer_module.job_in_name(remote_name) or remote_name
            self._start_answer = None
        answer = self._wire.ask('start', printer=self.serial, name=remote_name, source=source)
        if 'failed' in answer:
            raise OSError(answer['failed'])
        return answer['accepted']


# --- the network -----------------------------------------------------------------------------

LOOK_ERRORS = {
    'refused': lambda: ConnectionRefusedError(errno.ECONNREFUSED, 'Connection refused'),
    'silent': lambda: TimeoutError('timed out'),
    'no_route': lambda: OSError(errno.EHOSTUNREACH, 'No route to host'),
}


class _Nothing:
    def close(self):
        pass


class Network:
    """The looks at the network (observe.Tools) and the try of an access code, each a
    question."""

    def __init__(self, wire, os_name):
        self._wire = wire
        self.os_name = os_name

    def tools(self):
        return observe.Tools(
            open_port=self._open_port, read_certificate=self._read_certificate,
            run=lambda argv, timeout_s: self._wire.ask(
                'run_tool', argv=list(argv), timeout=timeout_s)['output'],
            own_address=lambda host: self._wire.ask('own_address', host=host)['address'],
            system_opens=lambda host, port: self._wire.ask('system_opens', host=host,
                                                           port=port)['opens'],
            clock=lambda: Clock.now, os_name=self.os_name, pool=self)

    def map(self, look, addresses):
        """A search's batch, one look after another."""
        return [look(address) for address in addresses]

    def shutdown(self, wait=True):
        pass

    def _open_port(self, host, port, timeout_s):
        outcome = self._wire.ask('open_port', host=host, port=port, timeout=timeout_s)['outcome']
        if outcome != 'open':
            raise LOOK_ERRORS[outcome]()
        return _Nothing()

    def _read_certificate(self, host, port, timeout_s):
        answer = self._wire.ask('read_certificate', host=host, port=port, timeout=timeout_s)
        if 'certificate' not in answer:
            raise LOOK_ERRORS[answer['outcome']]()
        return certificate.read(base64.b64decode(answer['certificate']))

    def login(self, host, port, _access_code, timeout_s, *, context=None):
        answer = self._wire.ask('login', host=host, port=port, serial=context.expected(),
                                timeout=timeout_s)['login']
        if answer == 'refused':
            raise connection_check.LoginRefused('Not authorized')
        if answer != 'accepted':
            raise TimeoutError('the printer did not answer the login')
        return _Nothing()


# --- planted faults --------------------------------------------------------------------------

def _look_after_the_gate():
    """The look past the start gate gives the picture taken before the gate."""
    real_start, real_snapshot = run_loop.PrinterRun._start, Printer.snapshot
    taken = {}

    def snapshot(self):
        if taken.pop('again', False):
            return dict(taken['picture'])
        taken['picture'] = real_snapshot(self)
        return taken['picture']

    def start(self, *args, **kwargs):
        taken['again'] = True
        return real_start(self, *args, **kwargs)

    Printer.snapshot, run_loop.PrinterRun._start = snapshot, start


def _gates_no_is_yes():
    real = RelayClient.start_gate

    def start_gate(self, *args, **kwargs):
        outcome = real(self, *args, **kwargs)
        return 'start' if outcome == 'refused' else outcome
    RelayClient.start_gate = start_gate


def _raised_start_is_refused():
    real = Printer.start

    def start(self, *args, **kwargs):
        try:
            return real(self, *args, **kwargs)
        except OSError:
            return False
    Printer.start = start


def _evidence_of_an_earlier_print():
    run_loop.StartHold._end_counts = lambda self, now: True


class _Forgets(print_stop.Acted):
    """Never remembers that it acted."""

    def __contains__(self, _id):
        return False

    def claim(self, _id):
        return True


def _each_run(change):
    """`change(run)` for each printer's run loop, once it is made."""
    real = run_loop.PrinterRun.__init__

    def made(self, *args, **kwargs):
        real(self, *args, **kwargs)
        change(self)
    run_loop.PrinterRun.__init__ = made


def _why_held(change):
    """The rule of a warning answer, asked with what `change` makes of its arguments."""
    real = warning_answer.why_held

    def why_held(answer, watch, known, report, stopped_watch, answered=None):
        return real(**change(dict(answer=answer, watch=watch, known=known, report=report,
                                  stopped_watch=stopped_watch, answered=answered)))
    warning_answer.why_held = why_held


def _stop_sent_again():
    _each_run(lambda run: setattr(run, 'print_stops', _Forgets()))


def _pause_forgotten():
    _why_held(lambda given: dict(given, answered=None))


def _warning_answer_sent_again():
    _each_run(lambda run: setattr(run, 'warning_answers', _Forgets()))
    _pause_forgotten()


def _old_report():
    run_loop.WARNING_REPORT_SECONDS = float('inf')


def _another_pause():
    def of_the_report(given):
        shown = warning_answer.pause_of(given['report'])
        return given if shown is None else dict(given, answer=dict(
            given['answer'], print_error=shown[0], mark=shown[1]))
    _why_held(of_the_report)


def _stop_does_not_hold():
    _why_held(lambda given: dict(given, stopped_watch=None))


def _another_watch():
    real = print_stop.may_stop
    print_stop.may_stop = lambda stop, watch, *rest: real(
        dict(stop, watch=watch.id) if watch is not None else stop, watch, *rest)


#: Faults planted on purpose, for the tests that show the harness catches them (the wire's
#: section "Planted faults"), each with what plants it; `skip-the-note` is in `_place_points`.
FAULTS = {
    'skip-the-note': lambda: None,
    'skip-the-look-after-the-gate': _look_after_the_gate,
    'start-after-the-gates-no': _gates_no_is_yes,
    'raised-start-is-refused': _raised_start_is_refused,
    'evidence-of-an-earlier-print': _evidence_of_an_earlier_print,
    'stop-sent-again': _stop_sent_again,
    'warning-answer-sent-again': _warning_answer_sent_again,
    'pause-answered-again': _pause_forgotten,
    'warning-answer-on-an-old-report': _old_report,
    'warning-answer-for-another-pause': _another_pause,
    'warning-answer-after-a-stop': _stop_does_not_hold,
    'stop-for-another-watch': _another_watch,
}


# --- the connector ---------------------------------------------------------------------------

class SetAside:
    """Work that `run` gives to a thread of its own, each piece carried out at a command: the
    checks of added printers at `addition`, the held sync at `held`."""

    def __init__(self):
        self._waiting = deque()

    def submit(self, work):
        self._waiting.append(work)

    def run_next(self, _message):
        if not self._waiting:
            return {'ran': False}
        self._waiting.popleft()()
        return {'ran': True}


class Lines:
    """The connector's screen and log file. A line of the screen is written to the log file
    too, undated; it is told once."""

    def __init__(self, wire):
        self._wire = wire
        self._shown = None

    def show(self, line):
        self._shown = line
        self._wire.tell('line', text=line, screen=True)

    def write(self, text):
        shown, self._shown = self._shown, None
        if shown is None or not shown.endswith(text):
            self._wire.tell('line', text=text, screen=False)


class Build:
    """One connector, made as `run` makes it (`__main__._run_locked`) but for what the wire
    leaves out unless `open` turns it on: the reports, the held sync and the looking at the
    network."""

    def __init__(self, wire, faults):
        self.wire = wire
        self.faults = faults
        self.additions = SetAside()
        self.held_syncs = SetAside()
        self.reports = self.running = self.telling = self.searcher = None
        self.loop = self.lock = None
        #: What it changed outside itself, as `(module, name, value before)`.
        self.changed = []
        wire.commands = {'open': self.open, 'tick': self.tick,
                         'addition': self.additions.run_next, 'held': self.held_syncs.run_next,
                         'close': self.close}

    def open(self, message):
        if message['wire'] != 1 or self.loop is not None:
            raise Mistake(f'not an open of wire 1, or a second one: {message}')
        self._take_seconds(message.get('seconds') or {})
        self._place_points(message.get('points') or ())
        additions_ = message.get('additions', 'at_once')
        if additions_ not in ('at_once', 'held'):
            raise Mistake(f'unknown additions: {additions_}')
        home = paths.home_for(message['home'])
        self.lock = pairing.RunLock(pairing.lock_path(home.root))
        if not self.lock.take():
            raise RuntimeError(connector_main.RUN_TWICE)
        lines = Lines(self.wire)
        telling = self.telling = Telling(lines.show, lines, None, lambda: Clock.wall)
        settings = config.load_config(home.config)
        connector_main._settle_connector_id(settings, home.pairing_code, telling.say)
        codes = iter([message['code'], *(message.get('new_codes') or ())])
        numbers = itertools.cycle(message.get('rand') or [0.5])

        relay = RelayClient(settings.backend_url, token=settings.token or None,
                            session=Session(self.wire, settings.backend_url))
        rand = lambda: next(numbers)                                             # noqa: E731
        if message.get('reports'):
            self.reports = self._reports(message['reports'], relay, settings, home, rand)
            telling.telemetry = self.reports

        def start_printer(entry):
            told = telemetry.PrinterTelling(telling, entry.printer or None)
            heard = {}
            if self.reports is not None:
                heard = {'on_printer_message': lambda payload, at:
                         self.reports.printer_messages.arrived(payload, at,
                                                               printer=entry.printer or None)}
            link = Printer(self.wire, entry, lambda line: told.note('printer_library', line),
                           **heard)
            if self.reports is not None:
                link.on_connection = telemetry.PrinterWatch(
                    told, lambda: Clock.now, address=entry.printer_ip,
                    found_by=entry.printer_found_by or 'typed', name=entry.name)
            if message.get('network') is None:
                return link, None
            return link, self._looking(message['network'], entry, link, told, settings, home)

        def start_record_for(entry):
            return (home.start_record if not entry.printer
                    else os.path.join(home.root, f'start-{entry.printer}.json'))

        def check_addition(host, ports, serial, _access_code):
            return self.wire.ask('check_addition', address=host, ports=ports,
                                 serial=serial)['result']

        self.writer = config.SettingsWriter(settings)
        self.loop = run_loop.RunLoop(
            settings, relay, None, clock=lambda: Clock.now,
            sleep=lambda seconds: self.wire.ask('sleep', seconds=seconds),
            rand=rand, executor=run_loop.InlineExecutor(), telemetry=self.reports,
            download_dir=connector_main._ensure_download_dir(home.downloads),
            start_record_path=home.start_record, pairing_code_path=home.pairing_code,
            new_code=lambda: next(codes), telling=telling,
            writer=self.writer, start_printer=start_printer,
            start_record_for=start_record_for, check_addition=check_addition,
            addition_executor=(self.additions if additions_ == 'held'
                               else run_loop.InlineExecutor()),
            held_executor=self.held_syncs if message.get('held_sync') else None,
            home=home.root, real_time=REAL_TIME)
        if self.reports is not None:
            first = settings.first()
            telling.note('connector_started', 'the printer connector started',
                         paired=bool(settings.token),
                         previous_run=telemetry.previous_run(home.running),
                         relay_host=urlparse(settings.backend_url).hostname or '',
                         printer_model=(first.printer_model if first is not None else None)
                         or None)
            telemetry.mark_run(home.running, telemetry.RUNNING)
            self.running = home.running
        self.loop.preflight()
        self.loop.connect()

    def _looking(self, about, entry, link, told, settings, home):
        """The looking of one printer, as `run` makes it (`__main__._start_printer`), its work
        done on this thread."""
        network = Network(self.wire, about['os'])
        if self.searcher is None:
            self.searcher = looking.Searcher()
        last = last_connection.path_in(home.root, entry.printer or None)
        clock, wall = (lambda: Clock.now), (lambda: Clock.wall)

        def add_secret(code):
            if self.reports is not None:
                self.reports.add_secret(code)
                self.reports.printer_messages.add_access_code(code)

        looker = looking.Looking(
            entry, link, told, tools=network.tools(),
            outage=outage.Outage(clock=clock, wall=wall, settings=outage.OutageSettings(),
                                 last_file=last_connection.load(last)),
            clock=clock, wall=wall, save_settings=self.writer.save_entry, last_path=last,
            connector_id=settings.connector_id, os_name=network.os_name,
            ports=entry.printer_ports() or {}, login=network.login,
            found_by=entry.printer_found_by or 'typed',
            found_at=connector_main._found_at(entry, clock=clock, wall=wall),
            add_secret=add_secret, printer_id=lambda: entry.printer or None,
            searcher=self.searcher)
        watch = link.on_connection or telemetry.PrinterWatch(
            told, clock, address=entry.printer_ip, found_by=entry.printer_found_by or 'typed',
            name=entry.name)
        link.on_connection = connector_main.Both(watch, looker.on_connection)
        link.on_document = looker.heard
        link.on_certificate = looker.certificate
        link.on_other_serial = looker.other_serial
        link.on_secure = looker.secured
        return looker

    @staticmethod
    def _reports(about, relay, settings, home, rand):
        """The reports and the store of the printers' messages, as `run` makes them."""
        reports = telemetry.Telemetry(
            relay, settings, clock=lambda: Clock.now, wall=lambda: Clock.wall, rand=rand,
            boot=about['boot'], platform=about['platform'], homes=(home.root,),
            folders=(home.downloads,))
        reports.printer_messages = PrinterMessages(access_code=settings.access_code or '',
                                                   clock=lambda: Clock.now)
        for entry in settings.printers:
            reports.printer_messages.add_access_code(entry.access_code)
        return reports

    def _take_seconds(self, seconds):
        for name, value in seconds.items():
            if name not in SECONDS:
                raise Mistake(f'unknown setting of time: {name}')
            self._change(run_loop, name.upper(), float(value))

    def _change(self, module, name, value):
        self.changed.append((module, name, getattr(module, name)))
        setattr(module, name, value)

    def _place_points(self, points):
        """The kill points, round the note's `save`."""
        if set(points) - set(POINTS):
            raise Mistake(f'unknown kill points: {points}')
        real_save = start_record.save

        def reach(point, path):
            if point in points and 'fail' in self.wire.ask('point', point=point, file=path):
                raise OSError(f'the harness let the note fail at {point}')

        def save(path, **fields):
            before, after = (('gate', 'noted') if fields['phase'] == start_record.SENDING
                             else ('sent', 'marked'))
            reach(before, path)
            if not ('skip-the-note' in self.faults and before == 'gate'):
                real_save(path, **fields, wall=lambda: Clock.wall)
            reach(after, path)

        self._change(start_record, 'save', save)

    def tick(self, _message):
        """One pass. `run` would log an exception out of it and go on; here it ends the
        process, so that no test passes over one."""
        self.loop.tick()

    def close(self, _message):
        self.loop.stop()
        self.loop.shutdown()
        if self.reports is not None:
            self.telling.note('connector_stopping', 'stopping', why='signal', ran_s=Clock.now)
            self.reports.flush()
            telemetry.mark_run(self.running, telemetry.STOPPED)
        self.lock.release()


def _exit(status):
    sys.stderr.flush()
    os._exit(status)


@on_one_chunk
def speak(faults):
    """Be one connector on standard input and output, until the end of this process."""
    status = 1
    try:
        for fault in faults:
            if fault not in FAULTS:
                raise Mistake(f'unknown fault to plant: {fault}')
            FAULTS[fault]()
        wire = Wire()
        wire.tell('hello', wire=1, connector='python')
        Build(wire, faults)
        wire.listen()
    except Mistake as mistake:
        print(mistake, file=sys.stderr)
        status = MISTAKE
    except BaseException:                       # noqa: BLE001  (its end is this process's)
        traceback.print_exc()
    _exit(status)


# --- one process for each connector ----------------------------------------------------------

def serve(control):
    """Fork a connector for each `fork`, with the faults it names planted (its three
    descriptors come with it), and end and reap one for each `end`, until the harness closes
    its side."""
    import gc
    import socket
    gc.freeze()
    control = socket.socket(fileno=control)
    while True:
        request, fds, _flags, _address = socket.recv_fds(control, 4096, 3)
        if not request:
            return
        request = json.loads(request)
        if 'fork' in request:
            pid = os.fork()
            if pid == 0:
                control.close()
                for number, fd in enumerate(fds):
                    os.dup2(fd, number)
                    os.close(fd)
                speak(request['fork'])
            for fd in fds:
                os.close(fd)
            reply = {'pid': pid}
        else:
            # Not reaped before this, so the number is still this process's: a kill of one
            # that ended already changes nothing, its status included.
            os.kill(request['end'], signal.SIGKILL)
            _pid, status = os.waitpid(request['end'], 0)
            reply = {'status': os.waitstatus_to_exitcode(status)}
        control.sendall(json.dumps(reply).encode() + b'\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--serve']:
        serve(int(sys.argv[2]))
    else:
        speak(sys.argv[1:])
