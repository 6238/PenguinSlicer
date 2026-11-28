"""Starting and running the front server: the settings, the two buckets, the log and the
application, served by waitress in one process with a fixed pool of threads
(README-details.md, "Threads").

A start writes the `start` line with the version; a stop (Ctrl-C, or `SIGTERM` as at every
deploy) ends the serving, writes the `stop` line, and writes what the log has gathered.
Finishing work in flight when asked to stop is phase 3's (README-details.md, "Stopping").
"""

import signal
import threading

import waitress
from waitress import wasyncore

from .app import EXTENSION, create_app
from .buckets import FolderBucket
from .clock import RealClock
from .every import Every
from .load import LOAD_LINE_S, Load
from .log import Log, line_text, utc_milliseconds
from .settings import Settings, SettingError
from .version import version_at

#: The longest a stop waits for the sliced files being stored to be stored (*proposed*), or
#: the stop's own bound (`PENGUIN_FRONT_STOP_S`) when that is shorter: a 50 MB file takes
#: under a second from a slice service on the same machine or the same private network.
FINISH_STORING_S = 10


def build(settings, *, clock, stdout):
    """The application and its log, on the folders that stand for the two buckets."""
    log = Log(clock, stdout, FolderBucket(settings.log_dir, clock))
    version = settings.version or version_at(clock.now())
    app = create_app(settings, clock=clock, log=log, version=version,
                     state_bucket=FolderBucket(settings.state_dir, clock))
    return app, log


def serve(args, *, environ=None, stdout, stderr, clock=None, on_listening=None):
    """Serve until stopped; 0 on a stop, 2 when a setting is refused."""
    clock = clock or RealClock()
    try:
        settings = Settings.from_environ(environ)
        app, log = build(settings, clock=clock, stdout=stdout)
    except SettingError as exc:  # a setting refused, or page files that cannot be served
        # The log's line, on standard output as every line is (the log bucket is not known
        # yet: its folder is a setting), and the same words for whoever typed the command.
        print(line_text({"time": utc_milliseconds(clock.now()), "component": "front",
                         "event": "start_refused", "setting": exc.setting,
                         "detail": str(exc)}), file=stdout, flush=True)
        print(f"penguin_front serve: {exc}", file=stderr, flush=True)
        return 2
    server = waitress.create_server(app, host=args.host, port=args.port,
                                    threads=settings.threads, ident="")
    # Each following of a slice job runs on a thread of its own, counted among the
    # `threads`: while n slice jobs are followed, the web server serves with n fewer (at
    # least one), so the front server holds one set of threads to size and to watch.
    follower = app.extensions[EXTENSION]["follower"]
    follower.on_count = lambda followed: server.task_dispatcher.set_thread_count(
        max(1, settings.threads - followed))
    ctx = app.extensions[EXTENSION]
    dispatcher = server.task_dispatcher
    load = Load(follower=follower, streams=ctx["streams"], threads=settings.threads,
                busy=lambda: dispatcher.active_count, log=log)
    ctx["load_loop"] = Every(clock, LOAD_LINE_S, load.write, log, "load")
    # The signals are taken before the start line, which is what tells a watcher the front
    # server listens: a stop sent at that moment ends the serving as every stop does, with
    # the stop line and what the log gathered, never by the signal's default action.
    with _stop_on_signals() as signals:
        try:
            _begin(args, settings, app, log, ctx, server, on_listening)
            server.run()
        except KeyboardInterrupt:
            # A stop asked before the web server ran (which takes one itself, and closes).
            server.close()
        finally:
            # Once stopping, a second stop is ignored, so that the stop line and the log's
            # writing out of what it gathered always happen; a host that will not wait ends
            # the process outright.
            signals.ignore()
            _end(follower, ctx, server, log, settings)
    return 0


def _begin(args, settings, app, log, ctx, server, on_listening):
    """The start line, and everything that runs beside the web server, started."""
    log.write("start", version=app.extensions[EXTENSION]["version"], host=args.host,
              port=int(server.effective_port), threads=settings.threads,
              dev_identity=settings.dev_identity)
    if settings.cookie_key is None:
        log.write("cookie_key_made", detail="no cookie key given: one was made and is kept "
                  "in memory only, so after a restart the development identity signs in "
                  "again")
    log.start()
    ctx["collector"].start()
    ctx["gatherer"].start()
    ctx["sweeper"].start()
    ctx["load_loop"].start()
    (on_listening or _nothing)(server)


def _end(follower, ctx, server, log, settings):
    """The stop: everything beside the web server ended, the stop line, the log written."""
    # The slice jobs being followed are left to run; a front server started later follows
    # them again. The web server's threads are no longer adjusted, so that a following ending
    # now starts none after the shutdown. The pages' progress streams end, and each page
    # opens its stream again on the front server started next; they end first, so that each
    # is closed as `stopping`, not as its following's end.
    follower.on_count = None
    ctx["collector"].stop()
    ctx["streams"].stop()
    follower.stop()
    # A sliced file being written now is let finish, for a bounded time: a write cut short
    # leaves a temporary file (the sweep of the next start removes it) and the slice job to be
    # collected again. The followings are daemon threads, ended with the process.
    bound = FINISH_STORING_S if settings.stop_s is None else min(FINISH_STORING_S,
                                                                  settings.stop_s)
    if not follower.finish_storing(bound):
        log.write("stop_storing_cut", bound_s=bound)
    ctx["sweeper"].stop()
    ctx["gatherer"].stop()
    ctx["load_loop"].stop()
    server.task_dispatcher.shutdown()
    log.write("stop")
    log.stop()


def _nothing(_server):
    """No one to tell that the server listens."""


def stop_server(server):
    """End `server.run()` from any thread, as a signal does."""
    server.trigger.pull_trigger(lambda: wasyncore.close_all(server._map))


class _stop_on_signals:
    """`SIGINT` and `SIGTERM` end the serving while the block runs (main thread only)."""

    SIGNALS = (signal.SIGINT, signal.SIGTERM)

    def __enter__(self):
        self._previous = {}
        if threading.current_thread() is threading.main_thread():  # pragma: no cover
            for sig in self.SIGNALS:
                self._previous[sig] = signal.signal(sig, _interrupt)
        return self

    def ignore(self):
        """From now until the block ends, `SIGINT` and `SIGTERM` do nothing."""
        for sig in self._previous:  # pragma: no cover - the main thread only
            signal.signal(sig, signal.SIG_IGN)

    def __exit__(self, *_exc):
        for sig, old in self._previous.items():  # pragma: no cover - the main thread only
            signal.signal(sig, old)


def _interrupt(_signum, _frame):  # pragma: no cover - a signal at the command line
    raise KeyboardInterrupt
