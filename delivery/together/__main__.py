"""Pair a connector, send a sample sliced file through the relay and the connector to the
stand-in printer, and follow it to the end of its print.

    make -C delivery together              # over loopback HTTP, on an ephemeral port
    make -C delivery together ARGS=--in-process

Everything runs in this one process: the contract's Relay behind the stand-in caller
(together/caller.py, served by werkzeug on 127.0.0.1 and a port the system picks, or called
in-process), the connector's real run loop on its own thread, the stand-in printer, and a page
that does what the wizard does: type the connector's pairing code, add the printer, ask for
the printer's status, send the sliced file and follow the delivery job to its end. Every
change it sees is printed. The exit status is 0 when the stand-in printer received the very bytes of the
sliced file, started it once and the delivery job ended `done`, 1 otherwise.

The relay, the connector and the caller share one clock. By hand it is RealTime, which runs
`--speed` times faster than real time, so the connector's five-second syncs take a quarter
of a second at the default speed of twenty. The tests pass a fake clock instead
(connector_fakes.ThreadClock, in turns): the threads that take part (the caller, the
connector's loop and its job thread) move it only when every one of them waits on it, so no
wall-clock time passes in the tests. Every line printed carries the seconds of that clock
since the start. Nothing is written outside a temporary directory that is removed at the
end.
"""

import argparse
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from werkzeug.serving import make_server

from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop

from together.caller import SLICE, StandInCaller
from together.relay_server import SAMPLE, QuietRequestHandler
from together.stand_in import IDENTITY, StandInPrinter
from together.transport import InProcessSession

#: An obviously fake pairing code, valid in the relay's alphabet, as `pair` would write it.
PAIRING_CODE = 'DEM0C0DE'
#: The run's connector id, as `pair` would make it: `d` and sixteen hexadecimal digits.
CONNECTOR_ID = 'd70ae7e2000000001'
#: What the page names the printer connector and the stand-in printer, the three values it
#: types for the printer (made up: the stand-in's serial, a loopback address and an access
#: code of the printer's form), and its addition id.
CONNECTOR_NAME = 'This computer'
PRINTER_NAME = 'Stand-in printer'
PRINTER_VALUES = {'serial': IDENTITY['serial'], 'address': '127.0.0.1',
                  'access_code': 'not-a-code'}
ADDITION = 'c00000000000000d1'

#: How long, in real seconds, a thread of the run has to end once it is asked to stop. A
#: ceiling: each ends in a fraction of a second, and one still running past it fails the
#: run (`joined`) rather than letting it end as if the thread had stopped.
STOP_CEILING = 5.0


def joined(thread, what, ceiling=...):
    """Wait for `thread` to end, and fail, naming it, if it is still running at `ceiling`
    (STOP_CEILING unless given; None waits for its end)."""
    ceiling = STOP_CEILING if ceiling is ... else ceiling
    thread.join(timeout=ceiling)
    if thread.is_alive():
        raise RuntimeError(f'{what} did not stop within {ceiling:g} s of being asked to')


class Serving:
    """Serves `server` on a thread of its own, one connection at a time as it arrives, and
    stops on an event: `stop()` asks, then wakes the server with one empty connection of
    its own. (socketserver's serve_forever looks for a stop only every half second.)"""

    def __init__(self, server, ceiling=...):
        self._server = server
        self._ceiling = STOP_CEILING if ceiling is ... else ceiling
        server.timeout = None                     # handle_request waits for a connection
        self._stopping = False
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        while not self._stopping:
            self._server.handle_request()

    def _wake(self):
        try:
            socket.create_connection(self._server.server_address[:2],
                                     timeout=self._ceiling).close()
        except OSError:
            pass                                  # nothing listens: the thread has ended

    def stop(self):
        self._stopping = True
        self._wake()
        joined(self._thread, 'the relay server', self._ceiling)


#: How often the page asks, in the run's seconds: 0.05 s of real time at the default speed,
#: once a second as the wizard's Send step does, within the relay's 120 a minute.
POLL_SECONDS = 1.0
#: How long the page waits before it types the code again after the relay did not know it
#: (the connector's offer not yet in): within the relay's ten wrong codes a minute.
RETYPE_SECONDS = 7.0
#: The wall-clock time the run's clock starts from, for the relay's clock: any fixed
#: moment would do.
EPOCH = 1_789_300_000.0


class RealTime:
    """The run's clock by hand: monotonic seconds `speed` times faster than real time, and
    events whose timed waits shrink to match. `join` and `leave` are for a fake clock that
    moves in turns, and do nothing here."""

    def __init__(self, speed=20.0, *, monotonic=time.monotonic, make_event=threading.Event):
        self.speed = speed
        self._monotonic = monotonic
        self._make_event = make_event
        self._idle = None

    def __call__(self):
        return self._monotonic() * self.speed

    def event(self):
        return _SpedUpEvent(self._make_event(), self.speed)

    def sleep(self, seconds):
        if self._idle is None:
            self._idle = self.event()            # never set: a plain wait
        self._idle.wait(seconds)

    def join(self):
        pass

    def leave(self):
        pass


class _SpedUpEvent:
    def __init__(self, event, speed):
        self._event = event
        self._speed = speed

    def set(self):
        self._event.set()

    def is_set(self):
        return self._event.is_set()

    def wait(self, seconds=None):
        return self._event.wait(None if seconds is None else seconds / self._speed)


class TakingPart:
    """The connector's one worker thread, which takes part in the run's clock while a job runs
    on it (a fake clock that moves in turns waits for it too)."""

    def __init__(self, clock):
        self._clock = clock
        self._pool = ThreadPoolExecutor(max_workers=1)

    def submit(self, fn, *args, **kwargs):
        self._clock.join()

        def job():
            try:
                return fn(*args, **kwargs)
            finally:
                self._clock.leave()

        try:
            return self._pool.submit(job)
        except BaseException:
            self._clock.leave()
            raise

    def shutdown(self, wait=True):
        self._pool.shutdown(wait=wait)


class Printer:
    """One printed line per event, with the run's seconds since the start, from any
    thread."""

    def __init__(self, out, clock):
        self._out = out
        self._lock = threading.Lock()
        self._clock = clock
        self._started = clock()

    def __call__(self, who, *parts):
        text = ' '.join(str(p) for p in parts)
        with self._lock:
            print(f"{self._clock() - self._started:7.2f}s  {who:<7} {text}",
                  file=self._out, flush=True)


class WatchedRelayClient(RelayClient):
    """The connector's real client, printing the moment a sync hands a delivery job out: the
    relay hands it out inside that sync, between two of the page's polls."""

    def __init__(self, *args, say, **kwargs):
        super().__init__(*args, **kwargs)
        self._say = say
        self._seen = set()

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        answer = super().sync_answer(snapshot, job_progress, hold=hold)
        job = answer.get('job')
        if job and job['id'] not in self._seen:
            self._seen.add(job['id'])
            self._say('connector', f"sync handed out delivery job {job['id']}")
        return answer


class RunClock:
    """The front server's clock (now, sleep, wake) on the run's clock: its seconds from a
    fixed moment. The run starts no thread of the relay's and its connector asks for no held
    sync (it is given no runner for one), so the relay never sleeps; the page does the
    relay's round (`tick`) at each of its polls instead."""

    def __init__(self, clock):
        self._clock = clock

    def now(self):
        return EPOCH + self._clock()

    def sleep(self, seconds, stop):
        raise RuntimeError('the together run holds no sync and starts no thread of the '
                           "relay's, so nothing of the relay's sleeps")

    def wake(self):
        pass


#: The relay's lines for the page's own asking, which the run does once a second and which
#: say nothing the page's own lines do not: left out of what the run prints.
QUIET_EVENTS = ('printer', 'delivery')


def relay_log(say):
    def log(component, event, fields):
        if event in QUIET_EVENTS and fields.get('status') == 200:
            return
        text = ' '.join(f'{name}={value}' for name, value in fields.items()
                        if value is not None)
        say('relay' if component == 'relay' else component, f'{event} {text}'.rstrip())
    return log


def describe_printer(answer):
    """The parts of the printer object worth printing when they change."""
    printer = answer.get('printer')
    if printer is None:
        return f"printer refused: {answer.get('code')}"
    parts = [printer['state']]
    if printer.get('name'):
        parts.append(printer['name'])
    current = printer.get('current')
    if current:
        parts.append(f"delivery {current.get('delivery')} at {current.get('percent')}%")
    return 'printer ' + ', '.join(parts)


def describe(progress):
    """A delivery job's progress report, as a line worth printing when it changes."""
    if 'progress' not in progress:
        return f"delivery refused: {progress.get('code')}"
    report = progress['progress']
    text = f"delivery {report['job']} {report['state']}, {report['stage']}"
    if report.get('percent') is not None:
        text += f" {report['percent']}%"
    if report.get('error'):
        text += f" [{report['error']['code']}]"
    return text


def run(*, sliced_path=SAMPLE, in_process=False, speed=20.0, timeout=30.0, out=sys.stdout,
        clock=None, printer=None):
    """The run; 0 when the sliced file reached the printer whole. `timeout` is in seconds of
    real time at `speed`, so `timeout * speed` seconds of the run's clock. `clock` is
    RealTime(speed) unless a test passes a fake; `printer` is the stand-in unless a test
    passes one of its own."""
    clock = clock or RealTime(speed)
    say = Printer(out, clock)
    scratch = tempfile.mkdtemp(prefix='penguin-delivery-together-')
    # The relay, the connector and the page run on the one clock, so the relay's deadlines and
    # rate-limit windows keep step with the connector's rhythms and the page's polls.
    stand_in = StandInCaller(store_root=os.path.join(scratch, 'state'),
                             sliced_path=sliced_path, clock=RunClock(clock),
                             log=relay_log(say))
    stand_in.relay._started_at = stand_in.clock.now()   # its start, without its thread
    server = None
    if in_process:
        base_url = 'http://relay.test'
        page = connector_session = InProcessSession(stand_in.app)
    else:
        server = make_server('127.0.0.1', 0, stand_in.app, threaded=True,
                             request_handler=QuietRequestHandler)
        serving = Serving(server)
        base_url = f'http://127.0.0.1:{server.server_port}'
        page, connector_session = requests.Session(), requests.Session()
    say('relay', f'listening at {base_url}' if server else 'called in-process')

    if printer is None:
        printer = StandInPrinter(on_change=lambda text: say('printer', text))
    config = ConnectorConfig(backend_url=base_url, pairing_code=PAIRING_CODE,
                             connector_id=CONNECTOR_ID, path=os.path.join(scratch, 'config.toml'))
    # The loop's own sleep, a wait on its `stopping` event of the run's clock: `loop.stop()`
    # ends every wait of the loop and of its job thread at once. The printer is the one the
    # page adds; the stand-in sits at the PrinterLink seam, with no certificate to read, so
    # the addition's check answers as the real one does for a printer that is there.
    loop = RunLoop(config, WatchedRelayClient(base_url, session=connector_session, say=say),
                   None, clock=clock, stopping=clock.event(),
                   executor=TakingPart(clock),
                   log=lambda *parts: say('connector', *parts),
                   download_dir=scratch, save_token=lambda token, path: None,
                   start_printer=lambda _entry: (printer, None),
                   check_addition=lambda *_values: 'applied',
                   addition_executor=InlineExecutor())

    def run_connector():
        try:
            loop.run_forever()
        finally:
            clock.leave()

    deadline = clock() + timeout * speed
    seen = {}

    def ask(method, path, **kwargs):
        stand_in.relay.tick()                     # the relay's round, on the run's clock
        return getattr(page, method)(f'{base_url}{path}', **kwargs).json()

    def watch(what, path, until, text):
        """Ask as a page would, print each change, until `until(answer)`."""
        while clock() < deadline:
            answer = ask('get', path)
            line = text(answer)
            if line != seen.get(what):
                say('page', line)
                seen[what] = line
            if until(answer):
                return answer
            clock.sleep(POLL_SECONDS)
        return None

    def typed():
        """Type the connector's code until the relay knows it (its first offer is in)."""
        while clock() < deadline:
            answer = ask('post', '/api/printer/connectors',
                         json={'code': PAIRING_CODE, 'name': CONNECTOR_NAME})
            say('page', f"pairing answered {answer.get('connector') or answer.get('code')}")
            if 'connector' in answer:
                return True
            clock.sleep(RETYPE_SECONDS)
        return False

    def added():
        """Add the stand-in printer until the relay takes the addition (the printer connector
        has synced since its pairing)."""
        while clock() < deadline:
            answer = ask('post', '/api/printer/printers', json={
                'connector': CONNECTOR_ID, 'name': PRINTER_NAME,
                'values': dict(PRINTER_VALUES), 'addition': ADDITION})
            say('page', f"addition answered {answer.get('printer') or answer.get('code')}")
            if 'printer' in answer:
                return True
            clock.sleep(RETYPE_SECONDS)
        return False

    connector_thread = threading.Thread(target=run_connector, daemon=True)
    clock.join()                                  # this thread, the page, takes part
    try:
        clock.join()                              # and the connector's loop, from its start
        connector_thread.start()
        clock.sleep(POLL_SECONDS)                 # the connector offers its code
        if not typed():
            say('page', 'the pairing code was never taken')
            return 1
        if not added():
            say('page', 'the printer was never added')
            return 1
        if watch('printer', '/api/printer', lambda a: a.get('printer', {}).get('state')
                 == 'free', describe_printer) is None:
            say('page', 'the printer never came free')
            return 1
        sent = ask('post', '/api/printer/deliveries', json={'slice': SLICE})
        if 'delivery' not in sent:
            say('page', f"send refused: {sent.get('code')}")
            return 1
        delivery = sent['delivery']['id']
        say('page', f'send accepted: delivery job {delivery}')
        path = f'/api/printer/deliveries/{delivery}'

        def printing(answer):
            report = answer.get('progress') or {}
            return (report.get('state') in ('done', 'failed', 'cancelled')
                    or report.get('stage') == 'printing')

        answer = watch('delivery', path, printing, describe)
        if answer is not None and answer['progress']['state'] == 'running':
            printer.finish()                      # the print ends at the printer
            answer = watch('delivery', path, lambda a: (a.get('progress') or {}).get(
                'state') in ('done', 'failed', 'cancelled'), describe)
        if answer is None:
            say('page', f'no end within {timeout:.0f}s')
            return 1
        with open(sliced_path, 'rb') as fh:
            expected = fh.read()
        printed = [name for name in printer.started if delivery in name]
        ok = (answer['progress']['state'] == 'done' and len(printed) == 1
              # what the printer was sent, though its file is removed once the print ends
              and dict(printer.uploads).get(printed[0]) == expected)
        say('page', ('PASS: ' if ok else 'FAIL: ') +
            f'delivery job {delivery} reached the stand-in printer as {printed} '
            f'({len(expected)} bytes, {"identical" if ok else "not as sent"}) and ended '
            f"{answer['progress']['state']}")
        return 0 if ok else 1
    finally:
        clock.leave()                             # the page is done
        loop.stop()
        try:
            if connector_thread.is_alive():
                joined(connector_thread, "the connector's loop")   # the stop ends its waits
            loop.executor.shutdown(wait=True)
            if server is not None:
                serving.stop()
        finally:
            if server is not None:
                server.server_close()
            shutil.rmtree(scratch, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m together', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--file', default=SAMPLE,
                        help='the sliced file to send (default: the placeholder sample)')
    parser.add_argument('--in-process', action='store_true',
                        help='call the relay app directly instead of over loopback HTTP')
    parser.add_argument('--speed', type=float, default=20.0,
                        help="how many times faster than real time the connector's clock runs")
    parser.add_argument('--timeout', type=float, default=30.0)
    args = parser.parse_args(argv)
    return run(sliced_path=os.path.abspath(args.file), in_process=args.in_process,
               speed=args.speed, timeout=args.timeout)


if __name__ == '__main__':
    sys.exit(main())
