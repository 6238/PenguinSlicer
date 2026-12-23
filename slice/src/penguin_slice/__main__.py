"""The slice service's one command: run its HTTP interface.

    uv run python -m penguin_slice serve --work <dir> [--host 127.0.0.1] [--port 8640]

`--host ::` listens on every address of both families, IPv6 and IPv4, as the slice container
does on Railway's private network (slice/container/as-the-service.sh); the default is the
loopback address only.

`serve` runs the HTTP interface (web.py) on a threaded server, writing one JSON log line for
each slice job transition and each of its own on stderr, until it is asked to stop. Ctrl-C
and SIGTERM (what a container host sends) are the same request to stop
(slice/README-details.md, "Asked to stop"):

1. The first ends every waiting slice job early (cancel_reason "shutdown"), answers every new
   plate configuration slice.stopping, lets the running slice job run to its end, and keeps
   answering every request until no done slice job still holds a sliced file the front
   server has not collected (DELETE /slices/<job>/file); then, its last line written, it
   goes on answering until the front server has received every line it wrote (GET /log), at
   most GATHER_BOUND_S, and exits 0. With the stop's own bound, PENGUIN_SLICE_STOP_S (set
   hosted), the drain is waited for at most that long, and the lines are not waited for.
2. A second also ends the running slice job early ("shutdown") and exits 0 once Orca is gone,
   without waiting for any sliced file to be collected; such a file is lost with the process.
   The stop's own bound, passed, stops it the same way.
3. With the stop's own bound, the end of the stop after its drain (the wait for Orca to go and
   the wait for the answers being written) shares STOP_END_S, so the whole stop fits inside
   the slice service's draining time.

A setting it refuses (limits.SettingError) stops it at start, before it listens, with a
message naming the setting on stderr and exit status 2; an address it cannot listen on, with
exit status 1. Its Sentry sender (sentry.py) is made first, before any other setting is read,
so a refused setting is sent as one error, and the record of faults sent is written, before
it exits; its excepthooks send an exception that ends the process or a thread.

    uv run python -m penguin_slice sentry-test --mark <mark>

sends one test error and one test line to Sentry, each ending in the mark, and exits 1 when
either was dropped (the calibration run, from the slice container).
"""
import argparse
import contextlib
import ctypes
import json
import logging
import os
import queue
import signal
import socket
import sys
import threading
import time
import traceback

from werkzeug.serving import ThreadedWSGIServer, WSGIRequestHandler

from . import catalog, limits, sentry
from .limits import SettingError
from .sentry import SENTRY_FLUSH_S

DEFAULT_PORT = 8640
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
M_ARENA_MAX = -8          # glibc's mallopt parameter for the most malloc arenas
MALLOC_ARENAS = 2         # the request threads' and the slice jobs' threads share these
STOP, DRAINED = "stop", "drained"     # what run_until_stopped waits for, in its queue
STOP_BOUND = "stop_bound"             # the stop's own bound passed (PENGUIN_SLICE_STOP_S)
GATHERED, BOUND = "gathered", "bound"  # what wait_until_gathered waits for, in the same queue
# Once stopped, the longest serve waits for the answers being written to finish (*proposed*):
# every answer after the drain is short (each slice job has ended), so this bounds a hang.
STOP_ANSWERS_S = 10
# With the stop's own bound (PENGUIN_SLICE_STOP_S, hosted), the longest the end of the stop
# takes once the wait for the drain is over, however it ended (*proposed*): the wait for Orca
# to go (SIGTERM, slicer.STOP_GRACE_S of 5 s, then SIGKILL) and the wait for the answers being
# written share it. Hosted, the whole stop is then held to 20 + 8 = 28 s, inside the slice
# service's draining time of 30 s; what is still running past it is left to the end of the
# process, every line already written.
STOP_END_S = 8
# Once stopped, the longest serve waits for the front server to receive its last log line
# (contracts/slice-http-interface.md, "Gathered before it exits"): the front server's interval
# of 5 s, and 5 s for one late or failed gathering and the round trips.
GATHER_BOUND_S = 10
TIMER = threading.Timer       # the bound's timer; the fast suite replaces it
# How long a wait of serve's main thread on its events lasts before it wakes and waits again
# (*proposed*). A stop's signal that arrives in the instant before the wait blocks is handled by
# Python's C-level handler, but the handler that puts STOP runs only when the main thread next
# runs Python code, and a lock's wait the signal did not interrupt never wakes for it: an
# unbounded wait could then never end (seen as two tests of test_serve_stop.py hanging on a busy
# machine). Bounded, the wait wakes, the handler runs, and the next wait finds STOP: a stop
# taken at most this late, never lost.
SIGNAL_CHECK_S = 0.2
# How often the web server's loop looks for the request to end that serve makes last, so the
# longest a stop waits for it (the library's own default; the fast suite sets it short).
HTTP_STOP_CHECK_S = 0.5
MONOTONIC = time.monotonic    # what is left of STOP_END_S is read on it
# A message of the web server's own (werkzeug's), as a log line carries it, at most (*proposed*).
HTTP_SERVER_MESSAGE_CHARS = 2000


class _ToTheLog(logging.Handler):
    """While serve runs, werkzeug's logger's one handler: its access lines (INFO, one for each
    request, the POST ones wrapped in terminal colour codes) are dropped, since every refusal
    writes a line of its own (web.create_app writes `slice_http_refused` for any answer of 400
    or more that wrote none) and every slice job transition too; anything louder (a failure inside the web
    server itself) becomes a JSON line `http_server_message` through the slice service's log.
    It takes every level and drops the access lines itself: werkzeug adds its own coloured
    handler when no handler of its logger takes INFO."""

    def __init__(self, log):
        super().__init__()
        self._log = log

    def emit(self, record):
        if record.levelno < logging.WARNING:
            return
        try:
            message = record.getMessage()
        except Exception as exc:                  # noqa: BLE001 - a bad format never stops the server
            message = f"(unformattable: {exc!r})"
        entry = {"event": "http_server_message", "level": record.levelname.lower(),
                 "message": message[:HTTP_SERVER_MESSAGE_CHARS]}
        if record.exc_info:
            # An exception the web server caught (one raised while an answer was being
            # streamed, for one): every exception's line carries its stack trace.
            entry["traceback"] = "".join(traceback.format_exception(*record.exc_info))[-HTTP_SERVER_MESSAGE_CHARS:]
        self._log(entry)


@contextlib.contextmanager
def _werkzeug_to_the_log(log):
    """werkzeug's logger writes only through `log` while the block runs, then as before."""
    logger = logging.getLogger("werkzeug")
    before = (list(logger.handlers), logger.propagate, logger.level)
    for handler in before[0]:
        logger.removeHandler(handler)
    handler = _ToTheLog(log)
    logger.addHandler(handler)
    logger.propagate = False
    if logger.level == logging.NOTSET:
        logger.setLevel(logging.INFO)             # what werkzeug sets itself on its first line
    try:
        yield
    finally:
        logger.removeHandler(handler)
        for old in before[0]:
            logger.addHandler(old)
        logger.propagate, logger.level = before[1], before[2]


def cap_malloc_arenas(libc=None):
    """Cap glibc's malloc arenas at MALLOC_ARENAS (as MALLOC_ARENA_MAX would); True when set.

    Each thread that allocates gets an arena of its own, up to 8 per CPU, and an arena keeps
    what it freed: with a new thread per request and per slice job, a slice service process
    that had served 16 of the largest plates in a row peaked at 365 MB, against 178 MB on its
    first; with the cap, 261 MB (see slice/README-details.md, "The cost of the largest plate"). A C library
    without mallopt (macOS) is left alone."""
    libc = ctypes.CDLL(None) if libc is None else libc
    mallopt = getattr(libc, "mallopt", None)
    return mallopt is not None and mallopt(M_ARENA_MAX, MALLOC_ARENAS) == 1


@contextlib.contextmanager
def _on_signals(handler):
    """`handler(signum, frame)` for SIGINT and SIGTERM while the block runs, then the old ones."""
    previous = {sig: signal.signal(sig, handler) for sig in STOP_SIGNALS}
    try:
        yield
    finally:
        for sig, old in previous.items():
            signal.signal(sig, old)


def _next(events):
    """The next item of `events`, waiting in waits of at most SIGNAL_CHECK_S, so that a signal's
    handler pending behind a wait runs at the next wake."""
    while True:
        try:
            return events.get(timeout=SIGNAL_CHECK_S)
        except queue.Empty:
            continue


def run_until_stopped(pool, events, log, before_stopped=lambda _seconds: None, stop_bound_s=None,
                      flush=lambda _seconds: None):
    """Wait for the first STOP in `events` (a queue.SimpleQueue, which a signal handler may
    put into), then stop as the module says: "drained" once the pool is drained, or
    "second_stop" at a second STOP, or "stop_bound" when `stop_bound_s` (PENGUIN_SLICE_STOP_S)
    passes first on TIMER, which stops as a second stop does. Either way the pool is shut
    down, and `before_stopped(seconds)` has run (serve's wait for the answers being written,
    for at most `seconds`) before the line `slice_service_stopped` is written and it returns.
    With `stop_bound_s`, the shutdown and `before_stopped` share STOP_END_S from the end of
    the wait for the drain: a shutdown still running past it writes
    `slice_service_orca_not_gone` and is left running, and `before_stopped` is given what is
    left (at most STOP_ANSWERS_S); without, the shutdown is waited for and `before_stopped`
    is given STOP_ANSWERS_S. After `slice_service_stopped`, `flush(seconds)` (the Sentry
    sender's one flush) is given at most sentry.SENTRY_FLUSH_S; with `stop_bound_s` that
    second is taken out of STOP_END_S, before `before_stopped`'s share."""
    while _next(events) != STOP:
        pass
    ended = pool.stop()
    drained = pool.drained()
    log({"event": "slice_service_stopping", "stop": 1, "waiting_ended": ended, "drained": drained})
    how = "drained"
    if not drained:
        def tell_when_drained():
            pool.wait_drained()
            events.put(DRAINED)
        threading.Thread(target=tell_when_drained, name="slice-stop-drain", daemon=True).start()
        deadline = None
        if stop_bound_s is not None:
            deadline = TIMER(stop_bound_s, lambda: events.put(STOP_BOUND))
            deadline.daemon = True
            deadline.start()
        try:
            got = _next(events)
        finally:
            if deadline is not None:
                deadline.cancel()
        if got == STOP:
            how = "second_stop"
            log({"event": "slice_service_stopping", "stop": 2})
        elif got == STOP_BOUND:
            how = "stop_bound"
            log({"event": "slice_service_stopping", "stop": "bound", "bound_s": stop_bound_s})
    if stop_bound_s is None:
        pool.shutdown()      # at a second stop, ends the running slice job early and waits until Orca is gone
        before_stopped(STOP_ANSWERS_S)
        flush_s = SENTRY_FLUSH_S
    else:
        end = MONOTONIC() + STOP_END_S
        shutdown_s = max(0, STOP_END_S - SENTRY_FLUSH_S)       # the flush's second kept back
        if not _within(pool.shutdown, shutdown_s):
            log({"event": "slice_service_orca_not_gone", "waited_s": shutdown_s})
        before_stopped(max(0, min(STOP_ANSWERS_S, end - SENTRY_FLUSH_S - MONOTONIC())))
        flush_s = max(0, min(SENTRY_FLUSH_S, end - MONOTONIC()))
    lost =[entry["job"] for entry in pool.listing() if entry["file_on_disk"]]
    log({"event": "slice_service_stopped", "how": how, "files_lost": lost})
    flush(flush_s)
    return how


def _within(action, seconds):
    """Run `action()` on a thread of its own and wait for it at most `seconds`: whether it
    ended. A failure it raised within them is raised here."""
    ended, failed = threading.Event(), []

    def run():
        try:
            action()
        except BaseException as exc:             # noqa: BLE001 - handed back to the caller
            failed.append(exc)
        finally:
            ended.set()
    threading.Thread(target=run, name="slice-stop-end", daemon=True).start()
    if not ended.wait(seconds):
        return False
    if failed:
        raise failed[0]
    return True


def wait_until_gathered(buffer, events, log):
    """Once stopped and drained, wait until the front server has received every log line in
    `buffer` (log_buffer.LogBuffer.gathered: a GET /log whose `after` reaches the last line),
    at most GATHER_BOUND_S on TIMER; a STOP in `events` (a second stop) ends the wait at once.
    "gathered" (at once when every line is already received), "second_stop" (with the line
    `slice_service_stopped`, `how` "second_stop") or "not_gathered" (with the line
    `slice_service_lines_not_gathered`: the last line's number and the highest received)."""
    if buffer.gathered():
        return "gathered"
    deadline = TIMER(GATHER_BOUND_S, lambda: events.put(BOUND))
    deadline.daemon = True
    deadline.start()
    try:
        buffer.when_gathered(lambda: events.put(GATHERED))
        while True:
            got = _next(events)
            if got == GATHERED:
                if buffer.gathered():
                    return "gathered"
                buffer.when_gathered(lambda: events.put(GATHERED))      # a line written since
            elif got == STOP:
                log({"event": "slice_service_stopped", "how": "second_stop", "files_lost": []})
                return "second_stop"
            elif got == BOUND:
                log({"event": "slice_service_lines_not_gathered", "last_line": buffer.last_line(),
                     "received": buffer.received()})
                return "not_gathered"
    finally:
        deadline.cancel()


class InFlight:
    """The connections being answered, counted by the web server's request handler (`handler`)
    from the moment one is accepted until its handling ends, the answer written or the
    connection dropped. The development server closes each connection after one answer, so
    one connection is one request. `wait_idle(seconds)` returns True once none is being
    answered, False when `seconds` pass first. (Counting at the WSGI app's `close` would miss
    an answer whose client went away: the server then skips the close.)"""

    def __init__(self):
        self._answering = {}          # a token for each connection: "METHOD path" once known
        self._changed = threading.Condition()
        in_flight = self

        class Handler(WSGIRequestHandler):
            def handle(self):
                token = object()
                with in_flight._changed:
                    in_flight._answering[token] = "(reading the request)"
                self._penguin_token = token
                try:
                    super().handle()
                finally:
                    with in_flight._changed:
                        in_flight._answering.pop(token, None)
                        in_flight._changed.notify_all()

            def run_wsgi(self):
                with in_flight._changed:
                    in_flight._answering[self._penguin_token] = f"{self.command} {self.path[:80]}"
                return super().run_wsgi()
        self.handler = Handler

    def answering(self):
        """The requests being answered now, as "METHOD path"."""
        with self._changed:
            return sorted(self._answering.values())

    def wait_idle(self, seconds):
        with self._changed:
            return self._changed.wait_for(lambda: not self._answering, seconds)


class _Server(ThreadedWSGIServer):
    """werkzeug's threaded server, which on an IPv6 address (`--host ::`, as the slice
    container listens on Railway's private network) also takes IPv4: IPV6_V6ONLY is cleared
    before it binds, whatever the machine's default (net.ipv6.bindv6only)."""

    def server_bind(self):
        if self.address_family == socket.AF_INET6:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def make_server(host, port, app, threaded=True, request_handler=None):
    """The threaded server `serve` listens on (werkzeug's make_server, but for _Server)."""
    return _Server(host, port, app, request_handler)


def start_up(app, pool, log):
    """Once listening: the start-up slice (start_slice.py) on one of the pool's places for an
    Orca, the health check answering healthy only once it has succeeded; with
    PENGUIN_SLICE_START_SLICE 0, nothing (healthy at once, no line)."""
    start = app.extensions["penguin_slice_start"]
    if not start.pending:
        return
    work_dir = app.extensions["penguin_slice_work_dir"]
    pool.run_beside(lambda: start.run(work_dir, log), start.stop_signal)


def serve(args, stderr):
    from .web import create_app

    def write(entry):
        print(json.dumps(entry, default=str), file=stderr, flush=True)

    cap_malloc_arenas()
    # The Sentry sender first, before any other setting is read, so that a refused setting is
    # sent. A refused Sentry setting itself cannot be sent, and is not.
    try:
        sentry_settings = limits.sentry_settings()
    except SettingError as exc:
        print(f"penguin_slice serve: {exc}", file=stderr, flush=True)
        return 2
    sender = sentry.start(args.work, sentry_settings, stderr=stderr)
    catalog.assemble_under(args.work)
    try:
        app = create_app(args.work, log=write, sentry=sender, start_up_slice=True)
    except SettingError as exc:
        print(f"penguin_slice serve: {exc}", file=stderr, flush=True)
        sender.start_failed(exc)
        return 2
    pool, log = app.extensions["penguin_slice_pool"], app.extensions["penguin_slice_log"]
    answering = InFlight()
    events = queue.SimpleQueue()          # put() is safe in a signal handler
    with _on_signals(lambda _signum, _frame: events.put(STOP)), _werkzeug_to_the_log(log):
        try:
            server = make_server(args.host, args.port, app, threaded=True, request_handler=answering.handler)
        except OSError as exc:
            print(f"penguin_slice serve: cannot listen on {args.host}:{args.port}: {exc}", file=stderr, flush=True)
            pool.shutdown()
            return 1
        listening = threading.Thread(target=server.serve_forever, name="slice-http", daemon=True,
                                     kwargs={"poll_interval": HTTP_STOP_CHECK_S})
        listening.start()
        log({"event": "slice_service_started", "host": args.host, "port": server.server_port, "pid": os.getpid(),
             "version": app.extensions["penguin_slice_version"]})
        start_up(app, pool, log)

        def answers_written(seconds=STOP_ANSWERS_S):
            if not answering.wait_idle(seconds):
                log({"event": "slice_service_answers_cut", "answering": answering.answering(),
                     "waited_s": seconds})
        try:
            # The answers being written are finished before slice_service_stopped: above all
            # the front server's DELETE of the last sliced file, which is what drained it, and
            # whose answer tells the front server its file is stored.
            stop_bound_s = limits.stop_bound_s()
            how = run_until_stopped(pool, events, log, before_stopped=answers_written,
                                    stop_bound_s=stop_bound_s, flush=sentry.flush)
            if how == "drained" and stop_bound_s is None:
                # On one machine it then goes on answering until the front server holds every
                # line it wrote, and the answer that was the receipt is written before it exits.
                # With the stop's own bound (hosted) it does not: Railway has moved the name to
                # the new container, so nothing can count on reaching this one to gather.
                if wait_until_gathered(app.extensions["penguin_slice_log_buffer"], events, log) == "second_stop":
                    sentry.flush(SENTRY_FLUSH_S)
                answers_written()
        finally:
            server.shutdown()
            server.server_close()
    return 0


def main(argv=None, stderr=None):
    stderr = stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="python -m penguin_slice", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    serve_cmd = commands.add_parser("serve", help="run the HTTP interface")
    serve_cmd.add_argument("--work", required=True, help="the directory every slice job's files live in")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=DEFAULT_PORT)
    test_cmd = commands.add_parser("sentry-test", help="send one test error and one test line to Sentry")
    test_cmd.add_argument("--mark", required=True, help="what the test error and line end in")
    args = parser.parse_args(argv)
    if args.command == "sentry-test":
        return sentry.send_test(args.mark)
    return serve(args, stderr)


if __name__ == "__main__":
    sys.exit(main())
