"""Send a sample sliced file through the relay and the daemon to the stand-in printer.

    make -C delivery together              # over loopback HTTP, on an ephemeral port
    make -C delivery together ARGS=--in-process

Everything runs in this one process: the relay app (served by werkzeug on 127.0.0.1 and a
port the system picks, or called in-process), the daemon's real run loop on its own thread,
the stand-in printer, and a caller that does what a real caller's page does: poll the
status, send the job, and watch it finish. Every state change is printed. The exit status
is 0 when the stand-in printer received the very bytes of the sliced file and the relay
recorded the job as acknowledged, 1 otherwise.

The relay, the daemon and the caller share one clock. By hand it is RealTime, which runs
`--speed` times faster than real time, so the daemon's five-second syncs take a quarter
of a second at the default speed of twenty. The tests pass a fake clock instead
(daemon_fakes.ThreadClock, in turns): the threads that take part (the caller, the
daemon's loop and its job thread) move it only when every one of them waits on it, so no
wall-clock time passes in the tests. Every line printed carries the seconds of that clock
since the start. Nothing is written outside a temporary directory that is removed at the
end.
"""

import argparse
import os
import secrets
import shutil
import socket
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from werkzeug.serving import WSGIRequestHandler, make_server

from penguin_delivery_daemon.config import DaemonConfig
from penguin_delivery_daemon.relay_client import RelayClient
from penguin_delivery_daemon.run_loop import RunLoop
from penguin_delivery_relay import CallerFile, Group, create_app, error_report

from together.stand_in import StandInPrinter
from together.transport import InProcessSession

#: An obviously fake pairing code, valid in the relay's alphabet.
PAIRING_CODE = 'DEM0C0DE'
SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample_part.gcode.3mf')
SEND_TOKEN = 'sample'


class QuietRequestHandler(WSGIRequestHandler):
    """No access log: a download path carries the job's download token, a bearer
    credential, and werkzeug would print it on every download."""

    def log_request(self, *args, **kwargs):
        pass


#: How long, in real seconds, a thread of the run has to end once it is asked to stop. A
#: ceiling: each ends in a fraction of a second, and one still running past it fails the
#: run (`joined`) rather than letting it end as if the thread had stopped.
STOP_CEILING = 5.0


def joined(thread, what, ceiling=STOP_CEILING):
    """Wait for `thread` to end, and fail, naming it, if it is still running at `ceiling`."""
    thread.join(timeout=ceiling)
    if thread.is_alive():
        raise RuntimeError(f'{what} did not stop within {ceiling:g} s of being asked to')


class Serving:
    """Serves `server` on a thread of its own, one connection at a time as it arrives, and
    stops on an event: `stop()` asks, then wakes the server with one empty connection of
    its own. (socketserver's serve_forever looks for a stop only every half second.)"""

    def __init__(self, server, ceiling=STOP_CEILING):
        self._server = server
        self._ceiling = ceiling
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


#: How often the caller asks for the status, in the run's seconds: 0.02 s of real time at
#: the default speed, as often as a page might, under the relay's limit on status requests.
POLL_SECONDS = 0.4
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
    """The daemon's one worker thread, which takes part in the run's clock while a job runs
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
    """The daemon's real client, printing the moment a sync hands a job out: the relay
    moves the job from pending to handed_out inside that sync, between two of the
    caller's polls, and logs nothing for it."""

    def __init__(self, *args, say, **kwargs):
        super().__init__(*args, **kwargs)
        self._say = say
        self._seen = set()

    def sync(self, snapshot, job_progress=None):
        job = super().sync(snapshot, job_progress)
        if job and job['id'] not in self._seen:
            self._seen.add(job['id'])
            self._say('daemon', f"sync handed out job {job['id']} (pending -> handed_out)")
        return job


def build_relay(sliced_path, say, clock):
    group = Group(pairing_code=PAIRING_CODE, group_number=None, user='together')
    sliced = CallerFile(filename=os.path.basename(sliced_path), path=sliced_path)

    return create_app(
        secret_key=secrets.token_hex(16),
        clock=clock,
        identify=lambda request: group,
        find_sliced_file=lambda token, group: sliced if token == SEND_TOKEN else None,
        log=lambda *parts: say('relay', *parts),
        dev=True,                      # plain HTTP on loopback
        trusted_proxy_hops=0)


def describe(status):
    """The parts of a status answer that make a state change worth printing."""
    if 'error' in status:
        return f"status refused: {status['error']}"
    job = status.get('job')
    printer = status.get('status')
    last = status.get('last_result')
    parts = ['online' if status.get('online') else
             ('waiting for the daemon' if status.get('waiting') else 'offline')]
    if printer:
        parts.append(f"printer {printer['state']}"
                     + (f" {printer['display_name']}" if printer.get('display_name') else ''))
    parts.append(f"job {job['id']} {job['state']}" if job else 'no job')
    if last:
        parts.append('last result ok' if last['ok'] else
                     f"last result failed: {last['reason']} "
                     f"[{error_report(last['reason'])['code']}]")
    return ', '.join(parts)


def run(*, sliced_path=SAMPLE, in_process=False, speed=20.0, timeout=30.0, out=sys.stdout,
        clock=None, printer=None):
    """The run; 0 when the sliced file reached the printer whole. `timeout` is in seconds of
    real time at `speed`, so `timeout * speed` seconds of the run's clock. `clock` is
    RealTime(speed) unless a test passes a fake; `printer` is the stand-in unless a test
    passes one of its own."""
    clock = clock or RealTime(speed)
    say = Printer(out, clock)
    # Both halves and the caller run on the one clock, so the relay's deadlines and
    # rate-limit windows keep step with the daemon's intervals and the caller's polls.
    app = build_relay(sliced_path, say, clock=lambda: EPOCH + clock())
    server = None
    if in_process:
        base_url = 'http://relay.test'
        caller = daemon_session = InProcessSession(app)
    else:
        server = make_server('127.0.0.1', 0, app, threaded=True,
                             request_handler=QuietRequestHandler)
        serving = Serving(server)
        base_url = f'http://127.0.0.1:{server.server_port}'
        caller, daemon_session = requests.Session(), requests.Session()
    say('relay', f'listening at {base_url}' if server else 'called in-process')

    scratch = tempfile.mkdtemp(prefix='penguin-delivery-together-')

    if printer is None:
        printer = StandInPrinter(on_change=lambda text: say('printer', text))
    config = DaemonConfig(backend_url=base_url, pairing_code=PAIRING_CODE, dev=True,
                          path=os.path.join(scratch, 'config.toml'))
    # The loop's own sleep, a wait on its `stopping` event of the run's clock: `loop.stop()`
    # ends every wait of the loop and of its job thread at once.
    loop = RunLoop(config, WatchedRelayClient(base_url, session=daemon_session, say=say),
                   printer, clock=clock, stopping=clock.event(),
                   executor=TakingPart(clock),
                   log=lambda *parts: say('daemon', *parts),
                   download_dir=scratch, save_token=lambda token, path: None)

    def run_daemon():
        try:
            loop.run_forever()
        finally:
            clock.leave()

    def status():
        return caller.get(f'{base_url}/printer/status').json()

    deadline = clock() + timeout * speed
    seen = [None]

    def watch(until):
        """Poll the status as a page would, print each change, until `until(status)`."""
        while clock() < deadline:
            current = status()
            text = describe(current)
            if text != seen[0]:
                say('caller', text)
                seen[0] = text
            if until(current):
                return current
            clock.sleep(POLL_SECONDS)
        return None

    daemon_thread = threading.Thread(target=run_daemon, daemon=True)
    clock.join()                                  # this thread, the caller, takes part
    try:
        watch(lambda s: True)                     # the first poll presents the code
        clock.join()                              # and the daemon's loop, from its start
        daemon_thread.start()
        if watch(lambda s: s.get('online') and s['status']['state'] == 'idle') is None:
            say('caller', 'the daemon never came online')
            return 1
        sent = caller.post(f'{base_url}/printer/jobs', json={'token': SEND_TOKEN})
        say('caller', f'send answered {sent.status_code}: {sent.json()}')
        if sent.status_code != 202:
            return 1
        job_id = sent.json()['job_id']

        result = {}

        def finished(s):
            """The job's result is in, and for a success the printer's next report shows
            our file printing. The relay drops a successful result as soon as a sync names
            the job, so the result is remembered from the poll that first showed it."""
            if 'last_result' not in s:
                return False                      # a refused poll, e.g. rate limited
            if s['last_result'] is not None:
                result.setdefault('ok', s['last_result']['ok'])
            if 'ok' not in result:
                return False
            return (not result['ok']) or (s['status']['state'] == 'running'
                                          and job_id in s['status']['file'])

        if watch(finished) is None:
            say('caller', f'no result within {timeout:.0f}s')
            return 1
        with open(sliced_path, 'rb') as fh:
            expected = fh.read()
        printed = [name for name in printer.started if job_id in name]
        ok = (result['ok'] and len(printed) == 1
              and printer.received.get(printed[0]) == expected)
        say('caller', ('PASS: ' if ok else 'FAIL: ') +
            f'job {job_id} reached the stand-in printer as {printed} '
            f'({len(expected)} bytes, {"identical" if ok else "not as sent"})')
        return 0 if ok else 1
    finally:
        clock.leave()                             # the caller is done
        loop.stop()
        try:
            if daemon_thread.is_alive():
                joined(daemon_thread, "the daemon's loop")   # the stop ends its waits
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
                        help="how many times faster than real time the daemon's clock runs")
    parser.add_argument('--timeout', type=float, default=30.0)
    args = parser.parse_args(argv)
    return run(sliced_path=os.path.abspath(args.file), in_process=args.in_process,
               speed=args.speed, timeout=args.timeout)


if __name__ == '__main__':
    sys.exit(main())
