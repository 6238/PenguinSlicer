"""Starting and running the front server: the settings, the two buckets, the log and the
application, served by waitress in one process with a fixed pool of threads
(README-details.md, "Threads").

A start writes the `start` line with the version; a stop (Ctrl-C, or `SIGTERM` as at every
deploy) takes no new connection or request, lets the work in flight finish within the stop's
one bound (README-details.md, "Stopping"), writes the `stop` line, and writes what the log has
gathered.
"""

import ipaddress
import json
import os
import signal
import socket
import threading
import traceback

import waitress
from waitress import wasyncore
from waitress.channel import HTTPChannel
from waitress.task import ErrorTask
from waitress.utilities import RequestEntityTooLarge

from . import claude_files, configuration, connector_routes, hosting, parts, sentry, slices
from .app import EXTENSION, VERSION_HEADER, create_app
from .errors import error_report, frames_of
from .parts import MAX_PART_BYTES
from .clock import RealClock
from .every import Every
from .load import LOAD_LINE_S, InFlight, Load
from .log import Log, line_text, utc_milliseconds
from .reduced_log import Record
from .relaying import stop_relay
from .settings import Settings, SettingError
from .version import version_at

#: The largest body the web server reads for any request, before the front server's code
#: sees it: the largest any request may hold, a part (`parts.MAX_PART_BYTES`). A body this
#: large or larger is answered by `large_body_refusal` with the refusal the request's own
#: check gives a body over its limit (a part's, a plate configuration's, a configuration's,
#: and `front.bad_request` for the rest, a report's own). Waitress refuses a body of this
#: many bytes or more, so the setting is one more.
MAX_BODY_BYTES = MAX_PART_BYTES
#: The most connections the web server holds open at once (*proposed*): four times the
#: threads of the default, since an idle connection costs no thread and each user may hold
#: four progress streams, and well under a process's usual 1,024 open files. Past it the
#: web server accepts no more until one closes, so a client holding many idle connections
#: open can still stop it accepting more: limits on one client belong to the host (phase 3).
CONNECTION_LIMIT = 400

#: The longest a stop waits for the sliced files being stored to be stored (*proposed*), or
#: the stop's own bound (`PENGUIN_FRONT_STOP_S`) when that is shorter. Measured on one
#: machine across real processes, for a sliced file of 52,428,800 bytes: the stand-in's slice,
#: the storing and the download back took 0.89 s together.
FINISH_STORING_S = 10
#: The longest a stop lets the answers to the connectors' requests in flight be sent once the
#: relay has stopped (*proposed*), or the stop's own bound when that is shorter: the relay's
#: stop answers every held sync at once, and a connector's fetch of a sliced file in flight is
#: let finish within it. Measured on one machine (tests/test_real_relay.py): fifty held
#: syncs answered and sent in well under a second.
CONNECTOR_ANSWERS_S = 5
#: The longest a stop lets the uploads and downloads in progress finish and every answer be
#: sent (*proposed*), or what is left of the stop's own bound when that is shorter: a sliced
#: file of 50 MB passes in 30 s at about 14 Mbit/s. Past it what is left is cut, and the page
#: tries again against the next start.
FINISH_REQUESTS_S = 30
#: How long one round of that wait waits for the web server's sockets; the round ends at
#: once when a socket is ready.
SEND_ROUND_S = 0.05
#: The longest a stop waits for each loop's thread to end (*proposed*), or what is left of
#: the stop's own bound when that is shorter: a collecting, a gathering or a sweep in
#: progress, which takes well under a second against a slice service and a state bucket
#: that answer. Past it the thread is left to end with the process.
FINISH_BACKGROUND_S = 5
#: The longest the web server's own end waits for its request threads: waitress's figure,
#: or what is left of the stop's own bound when that is shorter.
DISPATCHER_S = 5


def build(settings, *, clock, stdout, relay_package=None, release=None):
    """The application and its log, on the two buckets in the form the settings give (a
    folder, or R2: `hosting`), with the relay of `relay_package` when one is given. The
    sender to Sentry's record of faults sent is read first, so that what the application
    writes as it is made (its reduced form) is decided against it; a state bucket that does
    not answer leaves it unread (sentry.SENTRY_ERRORS_UNREAD)."""
    log = Log(clock, stdout, hosting.log_bucket(settings, clock), record=Record(settings.log_in_full))
    version = settings.version or version_at(clock.now())
    state_bucket = hosting.state_bucket(settings, clock)
    sender = sentry.Sender(settings, clock, bucket=state_bucket, release=release,
                           version=version)
    sender.read_record()
    app = create_app(settings, clock=clock, log=log, version=version,
                     state_bucket=state_bucket, relay_package=relay_package,
                     sentry_sender=sender)
    return app, log


def serve(args, *, environ=None, stdout, stderr, clock=None, on_listening=None,
          relay_package=None):
    """Serve until stopped; 0 on a stop, 2 when a setting is refused, 1 when the relay's
    start fails."""
    clock = clock or RealClock()
    env = os.environ if environ is None else environ
    release = env.get(sentry.RELEASE_VARIABLE) or None
    try:
        settings = Settings.from_environ(environ)
        app, log = build(settings, clock=clock, stdout=stdout, relay_package=relay_package,
                         release=release)
    except SettingError as exc:  # a setting refused, or page files that cannot be served
        # The log's line, on standard output as every line is (the log bucket is not known
        # yet: its folder is a setting), and the same words for whoever typed the command.
        print(line_text({"time": utc_milliseconds(clock.now()), "component": "front",
                         "event": "start_refused", "setting": exc.setting,
                         "detail": str(exc)}), file=stdout, flush=True)
        print(f"penguin_front serve: {exc}", file=stderr, flush=True)
        return 2
    # Sentry's library, started bare when the settings give a DSN, and the front server's
    # own excepthooks, which pass the gate; both put back as they were when serving ends.
    sender = app.extensions[EXTENSION]["sentry"]
    started = sentry.init_sdk(settings, release=sender.release, sender=sender)
    restore_hooks = sentry.install_hooks(log, sender)
    try:
        return _serve(args, settings, app, log, clock, stderr, on_listening)
    finally:
        restore_hooks()
        if started:
            sentry.shutdown()


def _serve(args, settings, app, log, clock, stderr, on_listening):
    in_flight = InFlight(claiming(app, app.extensions[EXTENSION]["newest"]),
                         apart=connector_routes.is_connector_request)
    # Hosted, every client reaches the public address over HTTPS (Railway's edge ends the
    # TLS, and sends X-Forwarded-Proto: https), so the scheme the application sees is https whatever the last hop was.
    server = waitress.create_server(in_flight, **listening_on(args.host, args.port),
                                    threads=settings.threads, ident="",
                                    max_request_body_size=MAX_BODY_BYTES + 1,
                                    connection_limit=CONNECTION_LIMIT,
                                    # One request read ahead on a connection, which is how the web
                                    # server sees a client gone while its request is being
                                    # answered: a call of Claude's that waits then ends.
                                    channel_request_lookahead=1,
                                    url_scheme="https" if settings.hosted else "http")
    server.stop_asked = _Asked()
    stopping = threading.Event()
    server.channel_class = _channel_refusing_large_bodies(
        log, app.extensions[EXTENSION]["version"], stopping)
    tolerate_closed_wakeup(server, log, stopping)
    # Each following of a slice job runs on a thread of its own, counted among the
    # `threads`: while n slice jobs are followed, the web server serves with n fewer (at
    # least one), so the front server holds one set of threads to size and to watch.
    follower = app.extensions[EXTENSION]["follower"]
    follower.on_count = lambda followed: server.task_dispatcher.set_thread_count(
        max(1, settings.threads - followed))
    ctx = app.extensions[EXTENSION]
    load = Load(follower=follower, streams=ctx["streams"], threads=settings.threads,
                busy=in_flight.count, log=log)
    ctx["load_loop"] = Every(clock, LOAD_LINE_S, load.write, log, "load")
    # The signals are taken before the start line, which is what tells a watcher the front
    # server listens: a stop sent at that moment ends the serving as every stop does, with
    # the stop line and what the log gathered, never by the signal's default action.
    status = 0
    with _stop_on_signals() as signals:
        try:
            _begin(args, settings, app, log, ctx, server, on_listening, stderr)
            signals.ask(server)
            _run(server)
        except KeyboardInterrupt:
            # A stop asked before the web server ran: no request was taken yet.
            server.close()
        except RelayStartFailed:
            # Said in the line `relay_start_failed`; the stop below writes the rest.
            server.close()
            status = 1
        finally:
            # Once stopping, a second stop is ignored, so that the stop line and the log's
            # writing out of what it gathered always happen; a host that will not wait ends
            # the process outright.
            signals.ignore()
            stopping.set()
            _end(follower, ctx, server, log, settings, in_flight, clock)
    return status


#: The hosts that mean every address of both families: hosted, Railway's edge reaches the
#: container over IPv4 and its health check over IPv6 (an IPv4-mapped peer to the
#: container's private IPv6 address, seen Sat 2026-12-05,
#: docs/orchestration/phase-3/trials/railway.md, C).
DUAL_STACK = ("::", "[::]")


def listening_on(host, port):
    """Waitress's arguments for where to listen. For `::`, one socket of both families made
    here: waitress makes the IPv6 socket of `host="::"` IPv6-only, which would leave out the
    edge's IPv4 connections; a socket waitress is given is used as it is."""
    if host not in DUAL_STACK:
        return {"host": host, "port": port}
    sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("::", port))
    except OSError:
        sock.close()
        raise
    return {"sockets": [sock]}


def _run(server):
    """Serve until asked to stop (a signal, or `stop_server`). Unlike waitress's own `run`,
    the stop leaves every connection open and the web server's threads running, so that the
    stop can answer the connectors' requests in flight once the relay has stopped
    (`_send_connector_answers`) before it closes them. The wait for the sockets is waitress's
    `select` loop, as its own `run` uses by default (at most `CONNECTION_LIMIT` connections,
    well under `select`'s 1,024). The stop is seen between two rounds, so what a round has read
    is always handed on whole (`_stop_on_signals.ask`)."""
    while server._map and not server.stop_asked.is_set():
        wasyncore.poll(server.adj.asyncore_loop_timeout, server._map)


def _send_connector_answers(server, in_flight, clock, log, bound):
    """After the relay's stop has answered every held sync: no new connection is taken, and
    the web server's loop runs until each connector's request in flight has been answered and
    every answer waiting in a connection's buffer has been sent, for at most `bound` seconds
    on the clock; past it the line `stop_connector_answers_cut` (`bound_s`, `in_flight`)."""
    end = clock.now() + bound
    while True:
        if not connector_answers_waiting(list(server._map.values()), in_flight):
            return
        if clock.now() >= end:
            log.write("stop_connector_answers_cut", bound_s=bound,
                      in_flight=in_flight.count_apart())
            return
        wasyncore.poll(SEND_ROUND_S, server._map)


def _finish_requests(server, in_flight, clock, log, bound):
    """Once the progress streams are ended and the relay has answered its held syncs: the
    web server's loop runs until every request in progress has been answered and its answer
    sent, an upload whose body is still arriving and a download still being sent among them,
    for at most `bound` seconds on the clock; past it the line `stop_requests_cut`
    (`bound_s`, `in_flight`, `connections`), and what is left is cut when the connections
    close. Each connection with nothing in progress is closed as it is seen, so a client
    that kept one open meets a closed connection, not a request taken after the stop began
    (`_channel_refusing_large_bodies` reads no new request once stopping)."""
    end = clock.now() + bound
    while True:
        busy = []
        for channel in list(server._map.values()):
            if not isinstance(channel, HTTPChannel):
                continue                     # the web server's wake-up pipe
            if channel_busy(channel):
                busy.append(channel)
            else:
                close_unread(channel)
        if not busy and not in_flight.count():
            return
        if clock.now() >= end:
            log.write("stop_requests_cut", bound_s=bound, in_flight=in_flight.count(),
                      connections=len(busy))
            # Closed now, not when the web server's threads are ended: a request thread
            # waiting to hand an answer to a connection that will not take it is let go at
            # once, its answer dropped, instead of holding the stop for the web server's own
            # five seconds.
            for channel in busy:
                channel.handle_close()
            return
        wasyncore.poll(SEND_ROUND_S, server._map)


def close_unread(channel):
    """Close a connection with nothing in progress, first dropping whatever its client sent
    that was not read (a request begun after the stop): a socket closed with bytes unread
    is reset, and a reset can take from the client the end of an answer it has not yet
    read."""
    try:
        while channel.socket.recv(65536, socket.MSG_DONTWAIT):
            pass
    except OSError:
        pass                                 # nothing more to read now, or already closed
    channel.handle_close()


def channel_busy(channel):
    """Whether a connection has a request in progress: one whose head or body is still
    arriving, one queued or being served, or an answer not yet all sent."""
    return channel.request is not None or bool(channel.requests) \
        or bool(channel.total_outbufs_len)


def connector_answers_waiting(channels, in_flight):
    """Whether the stop still has a connector's answer to send: a connector's request being served,
    or a connection that carried a connector's request (`connector`) with a request queued and not
    yet started or an answer not yet all sent. A page's connection is never waited for: its
    progress stream is ended after, and a page that reads slowly must not hold the stop."""
    if in_flight.count_apart():
        return True
    return any(getattr(channel, "connector", False)
               and (getattr(channel, "total_outbufs_len", 0) or getattr(channel, "requests", ()))
               for channel in channels)


class StopDeadline:
    """The stop's own bound (`PENGUIN_FRONT_STOP_S`), shared by every wait of the stop: it
    runs from the stop's beginning, so each wait gets its own figure or what is left of the
    bound, whichever is shorter, and none once it has passed. Unset, each wait gets its own
    figure. The relay's `stop()` takes no bound (the contract's), so the time it takes is
    taken from the waits after it, never cut short."""

    def __init__(self, clock, stop_s):
        self._clock = clock
        self._end = None if stop_s is None else clock.now() + stop_s

    def bound(self, own_s):
        if self._end is None:
            return own_s
        return max(0, min(own_s, self._end - self._clock.now()))


def is_loopback(host):
    """Whether `host` (the command's `--host`) is the machine's own loopback address only:
    an address of 127.0.0.0/8 or ::1 (with or without its brackets), or the name
    `localhost` in any case. Every other text, `0.0.0.0`, `::` and the empty text among
    them, reaches beyond the machine or may."""
    if not isinstance(host, str):
        return False
    if host.lower() == "localhost":
        return True
    text = host[1:-1] if host.startswith("[") and host.endswith("]") else host
    try:
        return ipaddress.ip_address(text).is_loopback
    except ValueError:
        return False


def dev_identity_reachable(host):
    """The warning of a front server started with the development identity on an address
    other than the machine's own loopback address (README-details.md, "The development
    identity")."""
    return (f"the development identity is on and the front server listens on {host}, not "
            "only on this machine's loopback address (127.0.0.1): anyone who can reach "
            "that address is signed in without a password, and can pair a printer and "
            "start a print on it")


class RelayStartFailed(Exception):
    """The relay's `start()` raised: the front server stops with status 1, after the line
    `relay_start_failed` with its trace."""


def _begin(args, settings, app, log, ctx, server, on_listening, stderr):
    """The start line, and everything that runs beside the web server, started."""
    versions = ctx["connector_versions"]
    version = None if versions is None else versions.offered
    # With a relay, the code id of the connector version it offers, so that a printer
    # connector's `connector_started` line can be held against it.
    connector = {} if versions is None else {"connector_version": version and version.code}
    if version is not None and version.earlier:
        connector["connector_earlier"] = {system: program.code for system, program
                                          in version.earlier.items()}
    if versions is not None and versions.waiting is not None:
        connector["connector_waiting"] = versions.waiting.code
    log.write("start", version=app.extensions[EXTENSION]["version"], host=args.host,
              port=int(server.effective_port), threads=settings.threads,
              dev_identity=settings.dev_identity, **connector)
    if settings.dev_identity and not is_loopback(args.host):
        # Not refused: a person may mean it (a container whose ports only their own computer
        # reaches), so it is said, in the log and to whoever typed the command.
        detail = dev_identity_reachable(args.host)
        log.write("dev_identity_reachable", host=args.host, detail=detail)
        print(f"penguin_front serve: warning: {detail}", file=stderr, flush=True)
    if settings.cookie_key is None:
        log.write("cookie_key_made", detail="no cookie key given: one was made and is kept "
                  "in memory only, so after a restart the development identity signs in "
                  "again")
    if ctx["relay"] is not None:
        if ctx["relay_key_made"]:
            log.write("relay_key_made", detail="no relay secret key given: one was made and "
                      "is kept in memory only, so after a restart every connector's token fails "
                      "and each connector must be paired again")
        # Before the web server serves its first request, as the relay's contract asks. A
        # start that fails stops the front server's start (`RelayStartFailed`): a front
        # server that served pages but no printer would hide the fault, and a deploy that
        # fails to start leaves the previous front server serving.
        try:
            ctx["relay"].start()
        except Exception as exc:
            log.write("relay_start_failed", trace="".join(traceback.format_exception(exc)),
                      detail="the relay did not start; the front server stops",
                      **frames_of(exc))
            raise RelayStartFailed() from exc
        ctx["relay_started"] = True
    if ctx["claude_mcp"] is not None:
        ctx["claude_engine"].start()
    # No background work before this front server claims it, which it does once Railway
    # gives it traffic (`claiming`), never here: a new front server whose health check never
    # passes leaves the one still serving at work. The claim, and each taking up again after
    # standing down, starts it (each start is once only, but collecting, which runs again).
    newest = ctx["newest"]
    newest.arm()
    newest.on_take_up(lambda: _start_background(ctx))
    log.start()
    newest.start()
    ctx["load_loop"].start()
    (on_listening or _nothing)(server)


def _start_background(ctx):
    """At the claim and each taking up again: collecting at start, the gathering and the
    sweep."""
    ctx["collector"].start()
    ctx["gatherer"].start()
    ctx["sweeper"].start()
    for loop in ctx["loops"]:
        loop.start()


def claiming(app, newest):
    """The application, telling `newest` when Railway gives this front server traffic: before
    a request that is not a health check is handled, and once the health route (`GET
    /health`, the path Railway's health check asks) has answered success. A path under the
    health route's (`/health/...`) is a check too, and claims nothing."""
    health = hosting.HEALTH_PATH

    def wsgi(environ, start_response):
        path = environ.get("PATH_INFO", "")
        if path != health and not path.startswith(health + "/"):
            newest.traffic()
            return app(environ, start_response)
        statuses = []

        def noting(status, headers, exc_info=None):
            statuses.append(status)
            return start_response(status, headers, exc_info)

        answer = app(environ, noting)
        if path == health and statuses and statuses[0].startswith("2"):
            newest.traffic()
        return answer

    return wsgi


def _end(follower, ctx, server, log, settings, in_flight, clock):
    """The stop: everything beside the web server ended, the stop line, the log written."""
    # The slice jobs being followed are left to run; a front server started later follows
    # them again. The web server's threads are no longer adjusted, so that a following ending
    # now starts none after the shutdown. The pages' progress streams end, and each page
    # opens its stream again on the front server started next; they end first, so that each
    # is closed as `stopping`, not as its following's end.
    follower.on_count = None
    deadline = StopDeadline(clock, settings.stop_s)
    # No new connection is taken from here on: the listening socket only is closed, and the
    # connections already open stay, so that what is in progress on them can finish.
    wasyncore.dispatcher.close(server)
    # From here on a new front server may already hold the address and work on the same
    # buckets (at Railway the old one lives on for the draining time): this one starts no new
    # following of a slice job, collects none, gathers no more of the slice service's lines
    # and runs no sweep; a run of one in progress finishes, and their threads are waited for
    # at the end (docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").
    # Nor does it claim, or take the work up again, from here on.
    ctx["newest"].halt()
    follower.halt()
    ctx["collector"].halt()
    ctx["gatherer"].halt()
    ctx["sweeper"].halt()
    for loop in ctx["loops"]:
        loop.halt()
    # The relay first, while the web server still holds its connections: it answers its
    # held syncs at once and calls each delivery job's listener with None, so its progress
    # streams end with the pages' others below; then the connectors' answers are sent before
    # anything is closed, so that each connector reconnects to the next start at once.
    if ctx.get("relay_started"):
        stop_relay(ctx["relay"], log)
        _send_connector_answers(server, in_flight, clock, log, deadline.bound(CONNECTOR_ANSWERS_S))
    if ctx["claude_mcp"] is not None:
        ctx["claude_mcp"].halt()             # a call that waits for a slice or a print is answered
    _wait_for(ctx["collector"], "collecting", deadline, log)
    ctx["streams"].stop()
    follower.stop()
    # A sliced file being written now is let finish, for a bounded time: a write cut short
    # leaves a temporary file (the sweep of the next start removes it) and the slice job to be
    # collected again. The followings are background threads, ended with the process.
    bound = deadline.bound(FINISH_STORING_S)
    if not follower.finish_storing(bound):
        log.write("stop_storing_cut", bound_s=bound)
    # Then the uploads and downloads in progress finish, and every answer is sent.
    _finish_requests(server, in_flight, clock, log, deadline.bound(FINISH_REQUESTS_S))
    # Each loop's thread is waited for within what is left of the stop's bound, so that a
    # slice service that neither answers nor refuses (a gathering waits SLICE_TIMEOUT_S for
    # it, twice) never holds the stop past it: one still running is left to end with the
    # process, said in `stop_background_cut`, and the log is written all the same.
    for part, work in ((ctx["newest"], "newest"), (ctx["sweeper"], "sweep"),
                       (ctx["gatherer"], "gathering"), (ctx["load_loop"], "load"),
                       *((loop, loop.name) for loop in ctx["loops"])):
        _wait_for(part, work, deadline, log)
    server.task_dispatcher.shutdown(timeout=deadline.bound(DISPATCHER_S))
    wasyncore.close_all(server._map)
    if ctx["claude_mcp"] is not None:
        _wait_for(ctx["claude_engine"], "claude_engine", deadline, log)
        ctx["claude_mcp"].stop()
    # The drain is over: each call registered for its end (`ctx["at_drain_end"]`), once; one
    # that raises is written as a loop's failure is, and the next is made all the same.
    for call in ctx["at_drain_end"]:
        try:
            call()
        except Exception as exc:  # a fault of the front server's: written, the stop goes on
            log.write("loop_failed", loop="at_drain_end",
                      trace="".join(traceback.format_exception(exc)), **frames_of(exc))
    log.write("stop")
    # The one flush to Sentry, inside the drain and within what is left of the stop's bound,
    # after the record of faults sent is written by the front server at work.
    sender = ctx.get("sentry")
    if sender is not None and (sender.newest is None or sender.newest.working):
        sender.write_record()
    sentry.flush(deadline.bound(sentry.SENTRY_FLUSH_S))
    log.stop()


def _wait_for(part, work, deadline, log):
    """Stop `part` (its `stop(bound_s)`) and wait for its thread for at most
    `FINISH_BACKGROUND_S` or what is left of the stop's bound; past it the line
    `stop_background_cut` (`work`, `bound_s`)."""
    bound = deadline.bound(FINISH_BACKGROUND_S)
    if not part.stop(bound):
        log.write("stop_background_cut", work=work, bound_s=bound)


def tolerate_closed_wakeup(server, log, stopping):
    """Once `stopping` is set, a failure of the web server's wake-up (its loop has closed the
    pipe, as at a stop with a progress stream still ending its answer) writes the line
    `answer_after_stop` once, with the failure, instead of waitress's raw traceback; before
    the stop it is a fault and is raised as before."""
    real = server.pull_trigger
    told = []

    def pull_trigger():
        try:
            real()
        except OSError as exc:
            if not stopping.is_set():
                raise
            if not told:
                told.append(True)
                log.write("answer_after_stop", why=f"{type(exc).__name__}: {exc}",
                          detail="an answer ended after the web server had closed; the page "
                                 "reconnects to the next start")

    server.pull_trigger = pull_trigger


def large_body_refusal(method, path, length):
    """(status, report) for a request whose body is `MAX_BODY_BYTES` or more, refused before
    it is read: what the request's own check would answer for a body over its limit, so a
    caller sees the same refusal at any size; `front.bad_request` for any other request."""
    if (method, path) == ("POST", "/api/parts"):
        return 413, parts.over_size(length)
    if (method, path) == ("POST", "/api/slices"):
        return 413, slices.over_size(f"plate configuration Content-Length {length:,} bytes, "
                                     f"cap {slices.MAX_PLATE_CONFIGURATION_BYTES:,}")
    if (method, path) == ("PUT", "/api/configuration"):
        return 422, configuration.over_size(length)
    if method == "PUT" and path.startswith(claude_files.PATH):
        return 413, claude_files.over_size(length)
    if path.startswith(connector_routes.PREFIX):
        # The relay's own limits (1,048,576 bytes for a paired connector's telemetry, 32,768
        # for other telemetry, 65,536 elsewhere) are far below: this bound is met only by a
        # body no connector sends, and it keeps the web server from spooling it to disk.
        # Under it, the web server takes in the whole body before the relay's code runs,
        # so the relay's "refused unread" holds only inside the relay.
        return 400, error_report("front.bad_request",
                                 f"a body of {length:,} bytes or more on the relay's path, "
                                 f"over the {MAX_BODY_BYTES:,} any request may hold; it was "
                                 "not read and did not reach the relay")
    return 400, error_report("front.bad_request",
                             f"a body of {length:,} bytes or more, over the "
                             f"{MAX_BODY_BYTES:,} any request may hold; it was not read")


def _channel_refusing_large_bodies(log, version, stopping=None):
    """The web server's connection, whose refusal of a body too large to read is an error
    report with the front server's headers and its `error` line, not the web server's plain
    text; every other refusal of the web server's is its own, as before. Once `stopping` is
    set, a connection reads no new request: the bytes of one begun after the stop began are
    dropped unread, and the connection is closed once what it had in progress is sent
    (`_finish_requests`); a request whose head or body was already arriving is read to its
    end and answered."""

    class RefusingTask(ErrorTask):
        def execute(self):
            error = self.request.error
            if not isinstance(error, RequestEntityTooLarge):
                return super().execute()
            method, path = self.request.command, self.request.path
            length = max(self.request.content_length, self.request.body_bytes_received)
            status, report = large_body_refusal(method, path, length)
            body = json.dumps(report).encode()
            self.status = f"{status} {'Request Entity Too Large' if status == 413 else 'Bad Request'}"
            self.response_headers.extend([("Content-Type", "application/json"),
                                          (VERSION_HEADER, version),
                                          ("Cache-Control", "no-store")])
            self.set_close_on_finish()
            self.content_length = len(body)
            self.write(body)
            log.write("error", code=report["code"], status=status, method=method,
                      path=connector_routes.logged_path({"PATH_INFO": path}),
                      detail=report.get("detail"))

    class Channel(HTTPChannel):
        error_task_class = RefusingTask
        #: Whether this connection has carried a connector's request: the stop waits for such a
        #: connection's queued requests and unsent answers (`connector_answers_waiting`).
        connector = False

        def received(self, data):
            if stopping is not None and stopping.is_set() and self.request is None:
                return bool(data)            # a request begun after the stop: not taken
            taken = super().received(data)
            if not self.connector:
                with self.requests_lock:
                    self.connector = any(request.path.startswith(connector_routes.PREFIX)
                                      for request in self.requests)
            return taken

    return Channel


def _nothing(_server):
    """No one to tell that the server listens."""


def stop_server(server):
    """End the serving from any thread, as a signal does. A web server `serve` did not make
    (a test's own waitress) has its loop ended by closing every socket."""
    asked = getattr(server, "stop_asked", None)
    server.trigger.pull_trigger(asked.set if asked is not None
                                else lambda: wasyncore.close_all(server._map))


class _Asked:
    """Whether the stop was asked for. Not a `threading.Event`: its `set()` takes a lock, which a
    signal's handler could find held by the very thread it interrupts."""

    def __init__(self):
        self._asked = False

    def set(self):
        self._asked = True

    def is_set(self):
        return self._asked


class _stop_on_signals:
    """`SIGINT` and `SIGTERM` end the serving while the block runs (main thread only): before the
    web server runs, by an exception wherever the main thread is; from `ask` on, by asking."""

    SIGNALS = (signal.SIGINT, signal.SIGTERM)

    def __enter__(self):
        self._previous = {}
        if threading.current_thread() is threading.main_thread():  # pragma: no cover
            for sig in self.SIGNALS:
                self._previous[sig] = signal.signal(sig, _interrupt)
        return self

    def ask(self, server):
        """From now on a signal only asks `server` to stop and wakes its loop. An exception raised
        there could cut in two the reading of a request: read from its connection and never
        answered, and the connection taken for busy until the stop's bound had passed."""
        def asked(_signum, _frame):
            server.stop_asked.set()
            server.trigger.pull_trigger()       # takes no lock when given nothing to call

        for sig in self._previous:
            signal.signal(sig, asked)

    def ignore(self):
        """From now until the block ends, `SIGINT` and `SIGTERM` do nothing."""
        for sig in self._previous:  # pragma: no cover - the main thread only
            signal.signal(sig, signal.SIG_IGN)

    def __exit__(self, *_exc):
        for sig, old in self._previous.items():  # pragma: no cover - the main thread only
            signal.signal(sig, old)


def _interrupt(_signum, _frame):  # pragma: no cover - a signal at the command line
    raise KeyboardInterrupt
