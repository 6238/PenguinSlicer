"""The running front server: the command, its start line, and an answer over real HTTP on a
port the system chooses."""

import io
import json
import os
import signal
import socket
import threading

import httpx
import pytest
import waitress

from front_helpers import health_checked, make_dist, nobody_listens
from penguin_front.__main__ import main, parse_args
from penguin_front.server import build, serve, stop_server

VERSION = "20261127T221405Z-1a2b3c4"


def environ(tmp_path, **extra):
    """Fresh folders, the development identity on, no cookie key, and a slice service where
    nobody listens unless the test names one: never the fixed default address, where a
    slice service another program runs may answer."""
    return {"PENGUIN_DEV_IDENTITY": "1", "PENGUIN_STATE_DIR": str(tmp_path / "state"),
            "PENGUIN_LOG_DIR": str(tmp_path / "log"), "PENGUIN_VERSION": VERSION,
            "PENGUIN_WIZARD_DIST": str(make_dist(tmp_path / "dist")),
            "PENGUIN_SLICE_URL": nobody_listens(), **extra}


def test_a_refused_setting_stops_the_start_with_status_2_naming_it(tmp_path):
    stderr, stdout = io.StringIO(), io.StringIO()
    status = main(["serve", "--port", "0"], environ={"PENGUIN_FRONT_THREADS": "0",
                                                     "PENGUIN_DEV_IDENTITY": "1"},
                  stdout=stdout, stderr=stderr)
    assert status == 2
    assert stderr.getvalue().startswith("penguin_front serve: PENGUIN_FRONT_THREADS: ")
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert (line["component"], line["event"], line["setting"]) == \
        ("front", "start_refused", "PENGUIN_FRONT_THREADS")
    assert line["detail"].startswith("PENGUIN_FRONT_THREADS: ") and "time" in line


def test_a_missing_cookie_key_stops_the_start_with_a_log_line_without_any_value(tmp_path):
    stderr, stdout = io.StringIO(), io.StringIO()
    assert main(["serve", "--port", "0"], environ={}, stdout=stdout, stderr=stderr) == 2
    assert "PENGUIN_COOKIE_KEY" in stderr.getvalue()
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert line["event"] == "start_refused" and line["setting"] == "PENGUIN_COOKIE_KEY"


def test_the_built_front_server_uses_the_folders_of_its_settings(tmp_path, clock):
    from penguin_front.settings import Settings

    app, log = build(Settings.from_environ(environ(tmp_path)), clock=clock,
                     stdout=io.StringIO())
    context = app.extensions["penguin_front"]
    assert context["state_bucket"].root == tmp_path / "state"
    assert log.bucket.root == tmp_path / "log"
    assert context["version"] == VERSION


def run_served(tmp_path, clock, environment, use, with_server=False, relay_package=None):
    """Serve on a port the system chooses, call `use(port)` (`use(port, server)` with
    `with_server`), stop; gives the lines written on standard output and the exit status."""
    stdout = io.StringIO()
    listening = threading.Event()
    servers = []

    def ready(server):
        servers.append(server)
        listening.set()

    result = []
    thread = threading.Thread(target=lambda: result.append(serve(
        parse_args(["serve", "--port", "0"]), environ=environment, stdout=stdout,
        stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_package)))
    thread.start()
    assert listening.wait()
    port = int(servers[0].effective_port)
    try:
        use(port, servers[0]) if with_server else use(port)
    finally:
        stop_server(servers[0])
        thread.join()
    return [json.loads(line) for line in stdout.getvalue().splitlines()], result, port


def test_the_front_server_answers_over_http_writes_its_start_line_and_stops(tmp_path, clock):
    def use(port):
        answer = httpx.get(f"http://127.0.0.1:{port}/nothing", timeout=None)
        assert answer.status_code == 404
        assert answer.json()["code"] == "front.no_such_request"
        assert answer.headers["X-PenguinSlicer-Version"] == VERSION
        assert answer.headers["Cache-Control"] == "no-store"

    # Four threads, not the hundred of the default: each thread reserves its own memory, and
    # the suite runs under a limit on its address space.
    lines, result, port = run_served(tmp_path, clock,
                                     environ(tmp_path, PENGUIN_FRONT_THREADS="4"), use)
    assert result == [0]
    start = lines[0]
    assert start["event"] == "start" and start["version"] == VERSION
    assert start["port"] == port and start["threads"] == 4
    assert "connector_code_of" not in start and "connector_build_time" not in start
    assert lines[-1]["event"] == "stop"
    written = sorted((tmp_path / "log").rglob("*.jsonl"))
    events = [json.loads(line)["event"] for path in written
              for line in path.read_text().splitlines()]
    assert events[0] == "start" and "error" in events and events[-1] == "stop"


def test_with_a_relay_the_start_line_names_the_code_id_and_build_time_of_the_connector_served(
        tmp_path, clock):
    import relay_fake
    from front_helpers import environ as relay_environ
    from front_helpers import make_connector

    make_connector(tmp_path / "connector")
    lines, result, _port = run_served(
        tmp_path, clock, relay_environ(tmp_path, PENGUIN_VERSION=VERSION), lambda port: None,
        relay_package=relay_fake)
    assert result == [0]
    packed = relay_fake.pack_connector(tmp_path / "connector")
    assert (lines[0]["connector_code_of"], lines[0]["connector_build_time"]) == (
        packed.code_of, relay_fake.BUILD_TIME)
    assert lines[0]["connector_version"] is None  # the checkout holds none


@pytest.mark.parametrize("threads, followed, during", [(4, 2, 2), (2, 3, 1)])
def test_each_following_of_a_slice_job_is_counted_among_the_threads(tmp_path, clock,
                                                                    monkeypatch, threads,
                                                                    followed, during):
    from front_helpers import nobody_listens

    counts, built = [], keep_built(monkeypatch)

    def use(port, server):
        health_checked(port)
        dispatcher = server.task_dispatcher
        running = lambda: len(dispatcher.threads) - dispatcher.stop_count  # noqa: E731
        follower = built[0][0].extensions["penguin_front"]["follower"]
        counts.append(running())
        for n in range(followed):  # nobody answers: each following waits and tries again
            follower.follow("dev-user", f"j{n}", "dev-group")
        counts.append(running())
        follower.stop()   # each following ends at its wait, and gives its thread back
        clock.wake()
        follower.join()
        counts.append(running())

    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS=str(threads),
                                 PENGUIN_SLICE_URL=nobody_listens()), use, with_server=True)
    # At least one thread is always left to serve requests.
    assert result == [0] and counts == [threads, during, threads]
    assert lines[0]["threads"] == threads


def test_the_running_server_sweeps_and_writes_how_full_it_is_once_a_minute(tmp_path, clock,
                                                                          monkeypatch):
    from front_helpers import nobody_listens

    built = keep_built(monkeypatch)

    def use(port):
        health_checked(port)
        ctx = built[0][0].extensions["penguin_front"]
        ctx["sweeper"].every.wait_for_runs(1)
        ctx["load_loop"].wait_for_runs(1)
        # The log's minute, the sweep, the line, the newest front server's round, the
        # gathering and the collecting's wait to try again, all waiting.
        clock.wait_for_sleepers(6)
        clock.advance(60)
        ctx["load_loop"].wait_for_runs(2)

    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="3",
                                 PENGUIN_SLICE_URL=nobody_listens()), use)
    assert result == [0]
    loads = [line for line in lines if line["event"] == "load"]
    assert len(loads) == 2
    assert loads[0]["threads"] == 3 and loads[0]["slices_followed"] == 0
    assert loads[0]["streams_open"] == 0 and loads[0]["threads_in_use"] >= 0
    assert [line["event"] for line in lines].count("sweep") == 1
    assert lines[-1]["event"] == "stop"


def test_the_first_load_line_counts_no_thread_in_use_with_nothing_connected(tmp_path, clock,
                                                                            monkeypatch):
    # The web server's threads report themselves idle only once each has started and waited;
    # a count of "all but the idle" written at start said 71 of 100 with nothing connected.
    built = keep_built(monkeypatch)

    def use(_port):
        built[0][0].extensions["penguin_front"]["load_loop"].wait_for_runs(1)

    lines, result, _port = run_served(tmp_path, clock,
                                      environ(tmp_path, PENGUIN_FRONT_THREADS="60"), use)
    [first] = [line for line in lines if line["event"] == "load"][:1]
    assert result == [0] and (first["threads"], first["threads_in_use"]) == (60, 0)


def test_requests_in_flight_are_counted_from_their_call_to_their_answers_close():
    from penguin_front.load import InFlight

    seen = []

    def app(environ, start_response):
        seen.append(counted.count())
        if environ.get("fail"):
            raise RuntimeError("a fault of the application's, by the test")
        start_response("200 OK", [])
        return iter([b"a", b"b"])

    counted = InFlight(app)
    answer = counted({}, lambda *a: None)
    assert counted.count() == 1 and b"".join(answer) == b"ab"
    assert counted.count() == 1  # until the web server closes it
    answer.close()
    answer.close()  # twice, as some servers do: counted once
    assert counted.count() == 0 and seen == [1]
    with pytest.raises(RuntimeError):
        counted({"fail": True}, lambda *a: None)
    assert counted.count() == 0


class _IdleTold:
    """The web server's condition its idle request threads wait on, announcing on `idle`
    each time a thread goes idle (waitress lowers its count of busy threads just before), so
    that a test waits for a count of busy threads by being told, never by looking again."""

    def __init__(self, condition, idle):
        self._condition = condition
        self._idle = idle

    def wait(self, *args):
        self._idle.announce()
        return self._condition.wait(*args)

    def __getattr__(self, name):
        return getattr(self._condition, name)


def keep_built(monkeypatch):
    """The applications `serve` builds, in a list, as each is built."""
    from penguin_front import server as served

    built = []
    real_build = served.build

    def keep(*args, **kwargs):
        built.append(real_build(*args, **kwargs))
        return built[-1]

    monkeypatch.setattr(served, "build", keep)
    return built


def open_page_stream(port, job):
    """Sign the development identity in over HTTP and open a page's progress stream on
    `job`; gives the client and the open answer once its first two events are read."""
    from front_helpers import DEV_GROUP

    page = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None)
    assert page.get("/signin").status_code == 302
    answer = page.send(page.build_request("GET", f"/api/slices/{job}/events",
                                          headers=DEV_GROUP), stream=True)
    assert answer.status_code == 200
    text, pieces = "", answer.iter_raw()
    while text.count("\n\n") < 2:
        text += next(pieces).decode()
    return page, answer


def test_threads_in_use_counts_the_request_thread_a_progress_stream_holds(tmp_path, clock,
                                                                          standin,
                                                                          monkeypatch):
    from front_fakes import Announcer
    from sliced_helpers import running

    built = keep_built(monkeypatch)
    standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")

    def use(port, server):
        dispatcher = server.task_dispatcher
        idle = Announcer()
        dispatcher.queue_cv = _IdleTold(dispatcher.queue_cv, idle)
        page, answer = open_page_stream(port, "j1")
        try:
            ctx = built[0][0].extensions["penguin_front"]
            ctx["load_loop"].wait_for_runs(1)
            # The sign-in's thread is idle again; the stream's is held for as long as the
            # stream is open.
            idle.wait_for(lambda: dispatcher.active_count == 1, "one request thread busy")
            clock.wait_for_sleepers(4)  # the log, the sweep, the line and the stream
            clock.advance(60)
            ctx["load_loop"].wait_for_runs(2)
        finally:
            answer.close()
            page.close()

    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="3",
                                 PENGUIN_SLICE_URL=standin.url), use, with_server=True)
    assert result == [0]
    load = [line for line in lines if line["event"] == "load"][1]
    assert (load["slices_followed"], load["streams_open"], load["connections_open"]) == \
        (1, 1, 2)
    # The stream's request thread, and the following's thread counted among them.
    assert (load["threads"], load["threads_in_use"]) == (3, 2)


def test_the_running_servers_stop_ends_each_pages_progress_stream_before_its_stop_line(
        tmp_path, clock, standin):
    from sliced_helpers import running

    standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")
    opened = []

    def use(port):
        opened.extend(open_page_stream(port, "j1"))

    try:
        lines, result, _port = run_served(
            tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="3",
                                     PENGUIN_SLICE_URL=standin.url), use)
    finally:
        for each in reversed(opened):
            each.close()
    assert result == [0]
    events = [line["event"] for line in lines]
    [closed] = [line for line in lines if line["event"] == "stream_closed"]
    assert closed["why"] == "stopping" and closed["slice"] == "j1"
    # Not "the last line": the thread that follows the slice job may begin, and say so, after it.
    assert events.index("stream_closed") < events.index("stop")


@pytest.mark.parametrize("stop_s, bound", [(None, 10), ("4", 4), ("60", 10)])
def test_the_stop_waits_a_bounded_time_for_sliced_files_being_stored(tmp_path, clock,
                                                                     monkeypatch, stop_s,
                                                                     bound):
    # A sliced file cut short by the stop leaves a temporary file (the sweep removes it); so
    # the stop first lets a storing under way finish, for at most ten seconds, or the stop's
    # own bound when that is shorter.
    from penguin_front.following import Follower

    waited = []
    monkeypatch.setattr(Follower, "finish_storing",
                        lambda self, bound_s: waited.append((self._stopping.is_set(), bound_s))
                        or True)
    extra = {"PENGUIN_FRONT_STOP_S": stop_s} if stop_s else {}
    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2", **extra), lambda port: None)
    assert result == [0] and waited == [(True, bound)]
    assert lines[-1]["event"] == "stop"


def test_a_stop_that_cut_a_storing_short_says_so_before_its_stop_line(tmp_path, clock,
                                                                      monkeypatch):
    from penguin_front.following import Follower

    monkeypatch.setattr(Follower, "finish_storing", lambda self, bound_s: False)
    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"), lambda port: None)
    events = [line["event"] for line in lines]
    assert result == [0] and events.index("stop_storing_cut") < events.index("stop")
    [cut] = [line for line in lines if line["event"] == "stop_storing_cut"]
    assert cut["bound_s"] == 10


def test_the_running_server_collects_at_start_and_gathers_the_slice_services_lines(
        tmp_path, clock, standin, monkeypatch):
    from penguin_front.buckets import FolderBucket
    from sliced_helpers import FILE, SUMMARY, done, requests_to, write_submitted

    built = keep_built(monkeypatch)
    write_submitted(FolderBucket(tmp_path / "state", clock), "jdone", "2026-11-27T22:00:00Z",
                    group="dev-group")
    standin.add_job("jdone", "dev-user", "p", "s", done("jdone", 9), file=FILE,
                    summary=SUMMARY, ended_at="2026-11-27T22:13:58Z")
    standin.log_line("slice_job", state="done", job="jdone", user_key="dev-user")

    def use(port):
        health_checked(port)
        ctx = built[0][0].extensions["penguin_front"]
        assert ctx["collector"].collected.wait()
        standin.changes.wait_for(lambda: requests_to(standin, "DELETE", "/slices/jdone/file"),
                                 "the collected file's delete")
        ctx["gatherer"].loop.wait_for_runs(1)

    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="3",
                                 PENGUIN_SLICE_URL=standin.url), use)
    assert result == [0]
    # The gathering ended with the server: none runs after the log's last file.
    gathering_loop = built[0][0].extensions["penguin_front"]["gatherer"].loop
    assert gathering_loop._stop.is_set() and not gathering_loop._thread.is_alive()
    assert "slices_collected" in [line["event"] for line in lines]
    written = [json.loads(line) for path in sorted((tmp_path / "log").rglob("*.jsonl"))
               for line in path.read_text().splitlines()]
    [gathered] = [line for line in written if line["component"] == "slice"]
    assert (gathered["event"], gathered["group"], gathered["n"]) == ("slice_job", "dev-group", 1)
    # The slice service's line is in its own output, not printed again by the front server.
    assert all(line["component"] == "front" for line in lines)


def test_a_start_without_a_cookie_key_makes_one_and_says_so_after_the_start_line(tmp_path,
                                                                                 clock):
    lines, result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"), lambda port: None)
    assert result == [0]
    assert [line["event"] for line in lines[:2]] == ["start", "cookie_key_made"]
    assert "memory" in lines[1]["detail"]


def test_a_start_with_a_cookie_key_makes_none(tmp_path, clock):
    lines, _result, _port = run_served(
        tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2",
                                 PENGUIN_COOKIE_KEY="7f3a" * 16),
        lambda port: None)
    assert "cookie_key_made" not in [line["event"] for line in lines]


class _NotingHandler(io.StringIO):
    """Standard output that notes, when the `start` line is written, what a `SIGTERM` would
    then do."""

    def __init__(self):
        super().__init__()
        self.at_start = None

    def write(self, text):
        if self.at_start is None and '"event": "start"' in text:
            self.at_start = signal.getsignal(signal.SIGTERM)
        return super().write(text)


def test_a_sigterm_while_serving_ends_the_serving_with_the_stop_line(tmp_path, clock):
    # The signal a deploy sends, while the web server's loop waits for its sockets: it wakes the
    # loop, and the stop is the same as every other. Run in the main thread, where the front
    # server takes the signals.
    stdout, answered = io.StringIO(), []

    def answered_then_stopped(port):
        # An answer over HTTP shows the loop is serving; the signal then reaches it there.
        answered.append(httpx.get(f"http://127.0.0.1:{port}/nothing", timeout=None).status_code)
        os.kill(os.getpid(), signal.SIGTERM)

    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                   stderr=io.StringIO(), clock=clock,
                   on_listening=lambda server: threading.Thread(
                       target=answered_then_stopped,
                       args=(int(server.effective_port),)).start())
    assert status == 0 and answered == [404]
    assert [json.loads(line)["event"] for line in stdout.getvalue().splitlines()][-1] == "stop"


@pytest.mark.parametrize("where, before", [
    ("parsed", True), ("handed_to_a_thread", True), ("handed_to_a_thread", False)],
    ids=["read and not yet parsed", "parsed and not yet handed on", "just handed on"])
def test_a_request_being_read_when_the_sigterm_comes_is_answered_and_holds_no_stop(
        tmp_path, clock, monkeypatch, where, before):
    # The signal is delivered to the main thread at a chosen place in its reading of a request. A
    # reading cut in two there left the request unanswered and its connection busy for ever, so
    # the stop waited out the whole of its bound. Such a connection is closed below, so that the
    # test then fails and does not wait.
    from waitress.parser import HTTPRequestParser
    from waitress.task import ThreadedTaskDispatcher

    import penguin_front.server as server_module

    owner, name = {"parsed": (HTTPRequestParser, "received"),
                   "handed_to_a_thread": (ThreadedTaskDispatcher, "add_task")}[where]
    real, real_end = getattr(owner, name), server_module._end
    sent, whole, cut, answers = [], [], [], []

    def signalled(self, *args):
        first = not sent
        if first:
            sent.append(name)
            if before:
                os.kill(os.getpid(), signal.SIGTERM)
        result = real(self, *args)
        if first:
            if not before:
                os.kill(os.getpid(), signal.SIGTERM)
            whole.append(name)
        return result

    def end(follower, ctx, server, *args):
        if not whole:
            cut.append(name)
            for channel in list(server.active_channels.values()):
                channel.handle_close()
        return real_end(follower, ctx, server, *args)

    def ask(port):
        try:
            answers.append(httpx.get(f"http://127.0.0.1:{port}/nothing", timeout=None).status_code)
        except httpx.HTTPError as exc:
            answers.append(type(exc).__name__)

    asking = []

    def listening(server):
        asking.append(threading.Thread(target=ask, args=(int(server.effective_port),)))
        asking[0].start()

    monkeypatch.setattr(owner, name, signalled)
    monkeypatch.setattr(server_module, "_end", end)
    stdout = io.StringIO()
    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                   stderr=io.StringIO(), clock=clock, on_listening=listening)
    asking[0].join()
    assert sent == [name] and cut == []
    assert status == 0 and answers == [404]
    events = [json.loads(line)["event"] for line in stdout.getvalue().splitlines()]
    assert "stop_requests_cut" not in events and events[-1] == "stop"


def test_a_stop_is_heard_from_before_the_start_line(tmp_path, clock):
    # A stop sent the moment the start line appears (a deploy, or the joined suite) must end
    # the serving as every stop does, with its stop line and what the log gathered: so the
    # signals are taken before the start line is written. Run in the main thread, where the
    # front server takes them; nothing here sends a signal.
    stdout = _NotingHandler()
    before = signal.getsignal(signal.SIGTERM)
    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                   stderr=io.StringIO(), clock=clock,
                   on_listening=lambda server: threading.Thread(
                       target=stop_server, args=(server,)).start())
    assert status == 0
    assert stdout.at_start not in (signal.SIG_DFL, signal.SIG_IGN, None, before)
    assert signal.getsignal(signal.SIGTERM) == before
    assert [json.loads(line)["event"] for line in stdout.getvalue().splitlines()][-1] == "stop"


class _StopAtStart(io.StringIO):
    """Standard output that sends the process a `SIGTERM` the moment the `start` line is
    written, as a deploy that follows another at once does."""

    def __init__(self):
        super().__init__()
        self.sent = False

    def write(self, text):
        written = super().write(text)
        if not self.sent and '"event": "start"' in text:
            self.sent = True
            os.kill(os.getpid(), signal.SIGTERM)
        return written


def test_a_stop_sent_as_the_start_line_is_written_ends_the_serving_with_the_stop_line(
        tmp_path, clock):
    # The stop just after start-up that once killed the front server with no stop line and lost
    # what its log had gathered. No real process is needed: the signal is the real one, sent to
    # this process at the moment a watcher can first see the start line, and a SIGTERM that found
    # no handler of the front server's would reach the one put here, which records it and ends
    # the serving so that the test fails rather than hangs or kills pytest.
    stdout = _StopAtStart()
    servers, missed = [], []

    def end_the_serving_if_missed():
        if missed and servers:
            threading.Thread(target=stop_server, args=(servers[0],)).start()

    def not_the_front_servers(_signum, _frame):
        missed.append("SIGTERM")
        end_the_serving_if_missed()

    def listening(server):
        servers.append(server)
        end_the_serving_if_missed()

    before = signal.signal(signal.SIGTERM, not_the_front_servers)
    try:
        status = serve(parse_args(["serve", "--port", "0"]),
                       environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                       stderr=io.StringIO(), clock=clock, on_listening=listening)
    finally:
        signal.signal(signal.SIGTERM, before)
    assert stdout.sent and missed == []
    assert status == 0
    events = [json.loads(line)["event"] for line in stdout.getvalue().splitlines()]
    assert events[0] == "start" and events[-1] == "stop"
    written = [json.loads(line)["event"] for path in sorted((tmp_path / "log").rglob("*.jsonl"))
               for line in path.read_text().splitlines()]
    assert written[-1] == "stop"


def test_a_stop_before_the_serving_begins_still_writes_the_stop_line(tmp_path, clock):
    # The signal's handler raises KeyboardInterrupt wherever the main thread is; before the
    # web server runs, that is outside it, and the stop is the same.
    def interrupted(_server):
        raise KeyboardInterrupt

    stdout = io.StringIO()
    try:
        status = serve(parse_args(["serve", "--port", "0"]),
                       environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                       stderr=io.StringIO(), clock=clock, on_listening=interrupted)
    except KeyboardInterrupt:
        pytest.fail("the stop escaped the front server, which wrote no stop line")
    assert status == 0
    events = [json.loads(line)["event"] for line in stdout.getvalue().splitlines()]
    assert events[0] == "start" and events[-1] == "stop"
    written = [json.loads(line)["event"] for path in sorted((tmp_path / "log").rglob("*.jsonl"))
               for line in path.read_text().splitlines()]
    assert written[-1] == "stop"


class _SecondStop(io.StringIO):
    """Standard output that, when the `stop` line is written, sends the process a second
    `SIGTERM`, as a host or a person pressing Ctrl-C again does during a stop."""

    def write(self, text):
        written = super().write(text)
        if '"event": "stop"' in text:
            os.kill(os.getpid(), signal.SIGTERM)
        return written


def test_a_second_stop_during_the_stop_still_writes_what_the_log_gathered(tmp_path, clock, monkeypatch):
    # The stop takes up to a few seconds (the progress streams, the followings, the web
    # server's threads). A second SIGTERM or Ctrl-C in that time must not cut it short: the
    # stop line and the log's writing out of what it gathered still happen. Run in the main
    # thread, where the front server takes the signals. A second stop is sent both as the
    # stop begins (before the first thing it ends) and at its stop line.
    import penguin_front.server as server_module

    real_end = server_module._end

    def end_after_a_second_stop(*args):
        os.kill(os.getpid(), signal.SIGTERM)
        return real_end(*args)
    monkeypatch.setattr(server_module, "_end", end_after_a_second_stop)
    stdout = _SecondStop()
    try:
        status = serve(parse_args(["serve", "--port", "0"]),
                       environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                       stderr=io.StringIO(), clock=clock,
                       on_listening=lambda server: threading.Thread(
                           target=stop_server, args=(server,)).start())
    except KeyboardInterrupt:
        pytest.fail("the second stop cut the stop short")
    assert status == 0
    written = [json.loads(line)["event"] for path in sorted((tmp_path / "log").rglob("*.jsonl"))
               for line in path.read_text().splitlines()]
    assert written[-1] == "stop"


def head_only(port, method, path, length):
    """Send a request's head stating `length` bytes of body and none of the body; give the
    answer's status, headers (lower-cased) and JSON body, once the server has closed."""
    with socket.create_connection(("127.0.0.1", port), timeout=None) as connection:
        connection.sendall(f"{method} {path} HTTP/1.1\r\nHost: h\r\nContent-Length: {length}\r\n"
                           "Content-Type: application/octet-stream\r\n\r\n".encode("latin-1"))
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    head, _, body = answer.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    headers = dict(line.split(": ", 1) for line in lines[1:])
    return int(lines[0].split()[1]), {k.lower(): v for k, v in headers.items()}, json.loads(body)


@pytest.mark.parametrize("method, path, status, code", [
    ("POST", "/api/parts", 413, "slice.part_too_detailed"),
    ("POST", "/api/slices", 413, "slice.bad_plate_configuration"),
    ("PUT", "/api/configuration", 422, "front.configuration_invalid"),
    ("GET", "/nothing", 400, "front.bad_request"),
])
def test_a_body_larger_than_any_request_may_hold_is_refused_before_it_is_read(
        tmp_path, clock, method, path, status, code):
    # Anyone, signed in or not, could otherwise make the web server spool up to its default
    # of 1 GiB to disk for each request before the front server's own checks see it.
    from penguin_front import parts

    seen = []

    def use(port):
        seen.append(head_only(port, method, path, parts.MAX_PART_BYTES + 1))
        seen.append(head_only(port, method, path, 1_000_000_000))

    lines, result, _port = run_served(tmp_path, clock,
                                      environ(tmp_path, PENGUIN_FRONT_THREADS="2"), use)
    assert result == [0]
    for answered_status, headers, report in seen:
        assert (answered_status, report["code"]) == (status, code)
        assert {"message", "remedy", "retryable", "detail"} <= set(report)
        assert headers["content-type"] == "application/json"
        assert headers["x-penguinslicer-version"] == VERSION
        assert headers["cache-control"] == "no-store"
    errors = [line for line in lines if line["event"] == "error"]
    assert [(e["code"], e["status"], e["method"], e["path"]) for e in errors] == \
        [(code, status, method, path)] * 2


def test_an_answer_ending_after_the_web_server_closed_writes_one_line_not_a_traceback():
    # A page's progress stream ended by the stop finishes its answer after the web server's
    # loop has closed its wake-up pipe; waitress's own wake-up then fails with a bad file
    # descriptor, which it would print as a raw traceback with no line of the log.
    from front_helpers import Lines
    from penguin_front.server import tolerate_closed_wakeup

    server = waitress.create_server(lambda environ, start: [], host="127.0.0.1", port=0,
                                    threads=1, ident="")
    log, stopping = Lines(), threading.Event()
    tolerate_closed_wakeup(server, log, stopping)
    try:
        server.pull_trigger()  # open: as before
        server.trigger.close()
        with pytest.raises(OSError):  # not stopping: a fault, raised as before
            server.pull_trigger()
        stopping.set()
        server.pull_trigger()
        server.pull_trigger()
        assert [line["event"] for line in log.lines] == ["answer_after_stop"]
        assert "Bad file descriptor" in log.lines[0]["why"]
    finally:
        server.close()
        server.task_dispatcher.shutdown()


def test_a_request_the_web_server_cannot_parse_keeps_its_own_refusal(tmp_path, clock):
    answers = []

    def use(port):
        with socket.create_connection(("127.0.0.1", port), timeout=None) as connection:
            connection.sendall(b"GET / HTTP/1.1\r\nHost: h\r\nContent-Length: x\r\n\r\n")
            answer = b""
            while chunk := connection.recv(65536):
                answer += chunk
        answers.append(answer)

    _lines, result, _port = run_served(tmp_path, clock,
                                       environ(tmp_path, PENGUIN_FRONT_THREADS="2"), use)
    assert result == [0] and answers[0].startswith(b"HTTP/1.1 400 Bad Request")


def test_the_web_server_holds_a_body_bound_and_a_connection_limit_set_on_purpose(
        tmp_path, clock):
    from penguin_front import parts, server as served_module

    def use(_port, server):
        assert server.adj.max_request_body_size == parts.MAX_PART_BYTES + 1
        assert server.adj.connection_limit == served_module.CONNECTION_LIMIT == 400

    _lines, result, _port = run_served(tmp_path, clock,
                                       environ(tmp_path, PENGUIN_FRONT_THREADS="2"), use,
                                       with_server=True)
    assert result == [0]


@pytest.fixture
def served(tmp_path, clock):
    """The application, with a planted `GET /t/x`, served by waitress on a port the system
    chooses; gives a function that sends one raw request line and gives (status, body)."""
    from penguin_front.app import create_app
    from penguin_front.settings import Settings

    from front_helpers import Lines

    log = Lines()
    lines = log.lines
    app = create_app(Settings.from_environ(environ(tmp_path)), clock=clock,
                     log=log, version=VERSION)

    @app.get("/t/x")
    def planted():
        return {"served": "/t/x"}

    server = waitress.create_server(app, host="127.0.0.1", port=0, threads=2, ident="")
    thread = threading.Thread(target=server.run)
    thread.start()
    port = int(server.effective_port)

    def send(target):
        with socket.create_connection(("127.0.0.1", port), timeout=None) as connection:
            connection.sendall(f"GET {target} HTTP/1.1\r\nHost: h\r\n"
                               "Connection: close\r\n\r\n".encode("latin-1"))
            answer = b""
            while chunk := connection.recv(65536):
                answer += chunk
        head, _, body = answer.partition(b"\r\n\r\n")
        return int(head.split()[1]), json.loads(body), lines[-1] if lines else None

    try:
        yield send
    finally:
        stop_server(server)
        thread.join()
        # The web server's own threads end with it, as `serve` ends them, so that no test
        # leaves threads behind for the next to count against the limit on memory.
        server.task_dispatcher.shutdown()


@pytest.mark.parametrize("target", ["/t/x", "http://h/t/x", "/t/x?a=1"])
def test_a_path_offered_is_served_through_waitress(served, target):
    status, body, _line = served(target)
    assert (status, body) == (200, {"served": "/t/x"})


@pytest.mark.parametrize("target, path", [
    ("//t/x", "//t/x"), ("///t/x", "///t/x"), ("http://h//t/x", "//t/x"),
    ("https://h//t/x?a=1", "//t/x"), ("t/x", "t/x"), ("/t//x", "/t//x"),
    ("/t/%2Fx", "/t/%2Fx"), ("http://h", ""), ("//t/x?a=b//c", "//t/x"),
    ("/t%2Fx", "/t%2Fx"), ("/t%2fx", "/t%2fx"), ("http://h/t%2Fx?a=1", "/t%2Fx"),
])
def test_a_path_not_offered_is_404_through_waitress_as_sent(served, target, path):
    # Waitress drops a path's leading slashes before the application sees it, so the rule
    # is checked on the request's target as sent.
    status, body, line = served(target)
    assert status == 404 and body["code"] == "front.no_such_request"
    assert line["path"] == path


@pytest.mark.parametrize("target", ["/t/x?a=b//c", "http://h/t/x?next=//y"])
def test_a_doubled_slash_in_the_query_alone_is_served(served, target):
    status, body, _line = served(target)
    assert (status, body) == (200, {"served": "/t/x"})


@pytest.mark.parametrize("argv", [["serve", "--port", "x"], ["nothing"], []])
def test_the_command_refuses_arguments_it_does_not_take(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)
