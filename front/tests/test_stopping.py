"""Finishing work in flight when asked to stop (README-details.md, "Stopping"): over real HTTP
on the running server, a stop lets an upload whose body is arriving and a download being sent
finish, within the stop's bound; takes no request begun after it; and cancels no slice job."""

import io
import json
import socket
import threading
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest

from front_helpers import DEV_GROUP, VERSION, environ, health_checked
from penguin_front.buckets import FolderBucket
from sliced_helpers import JOB, running, write_stored

BRACKET = (Path(__file__).resolve().parents[2] / "contracts" / "examples" / "parts"
           / "bracket.stl").read_bytes()
#: A sliced file larger than every buffer between the web server and the client on the
#: loopback address, so that most of it is still to be sent when the stop begins.
LARGE = bytes(range(256)) * (32 * 4096)


@contextmanager
def running_server(tmp_path, clock, monkeypatch, **extra):
    """The running front server: yields (port, the application, stop, lines). `stop()` asks it
    to stop once, as a signal does, and returns at once; the block's end waits for it."""
    import penguin_front.server as server_module
    from penguin_front.__main__ import parse_args

    built, listening, servers, result, stdout = [], threading.Event(), [], [], io.StringIO()
    real_build = server_module.build

    def keep(*args, **kwargs):
        built.append(real_build(*args, **kwargs))
        return built[-1]

    monkeypatch.setattr(server_module, "build", keep)
    # The web server's own end waits up to five seconds for its request threads, during which
    # a request thread may still push its answer out by itself; here it waits for none, so
    # that what a test sees finish was finished by the stop's own wait.
    from waitress.task import ThreadedTaskDispatcher

    real_shutdown = ThreadedTaskDispatcher.shutdown
    monkeypatch.setattr(ThreadedTaskDispatcher, "shutdown",
                        lambda self, cancel_pending=True, timeout=5:
                        real_shutdown(self, cancel_pending, 0))

    def ready(server):
        servers.append(server)
        listening.set()

    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", "0"]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="3", PENGUIN_VERSION=VERSION, **extra),
        stdout=stdout, stderr=io.StringIO(), clock=clock, on_listening=ready)))
    thread.start()
    assert listening.wait(10)
    asked = []

    def stop():
        if not asked:
            asked.append(True)
            server_module.stop_server(servers[0])

    try:
        yield (int(servers[0].effective_port), built[0][0], stop,
               lambda: [json.loads(line) for line in stdout.getvalue().splitlines()])
    finally:
        stop()
        thread.join(10)
    assert result == [0]


def signed_in_client(port):
    page = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10)
    assert page.get("/signin").status_code == 302
    return page


def held_drain(monkeypatch):
    """The stop's wait for the requests in progress, held until the test lets it go:
    (started, let_go). `started` is set once the stop has reached it."""
    import penguin_front.server as server_module

    real, started, let_go = server_module._finish_requests, threading.Event(), threading.Event()

    def finish(*args, **kwargs):
        started.set()
        let_go.wait(10)
        return real(*args, **kwargs)

    monkeypatch.setattr(server_module, "_finish_requests", finish)
    return started, let_go


def test_a_download_in_progress_when_the_stop_begins_is_sent_whole(tmp_path, clock,
                                                                   monkeypatch):
    write_stored(FolderBucket(tmp_path / "state", clock), file=LARGE)
    started, let_go = held_drain(monkeypatch)
    with running_server(tmp_path, clock, monkeypatch) as (port, _app, stop, lines):
        page = signed_in_client(port)
        answer = page.send(page.build_request("GET", f"/api/slices/{JOB}/file",
                                              headers=DEV_GROUP), stream=True)
        pieces = answer.iter_raw()
        received = [next(pieces)]
        stop()
        started.wait(10)
        let_go.set()
        received.extend(pieces)
        answer.close()
        page.close()
    assert answer.status_code == 200 and b"".join(received) == LARGE
    events = [line["event"] for line in lines()]
    assert "stop_requests_cut" not in events and events[-1] == "stop"
    assert "sliced_file_served" in events


def test_an_upload_whose_body_is_arriving_when_the_stop_begins_is_read_and_answered(
        tmp_path, clock, monkeypatch, standin):
    started, let_go = held_drain(monkeypatch)
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, _app, stop, _lines):
        cookie = signed_in_client(port).cookies["penguinslicer"]
        connection = socket.create_connection(("127.0.0.1", port), timeout=10)
        # Expect: 100-continue, so that the web server says when it has read the request's
        # head: the upload is then in progress, not begun after the stop.
        connection.sendall((
            f"POST /api/parts?units=mm HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
            f"Cookie: penguinslicer={cookie}\r\nX-PenguinSlicer-Group: dev-group\r\n"
            "X-PenguinSlicer-Wizard: 1\r\nSec-Fetch-Site: same-origin\r\n"
            f"Content-Type: application/octet-stream\r\nContent-Length: {len(BRACKET)}\r\n"
            "Expect: 100-continue\r\nConnection: close\r\n\r\n").encode())
        assert connection.recv(64).startswith(b"HTTP/1.1 100 Continue")
        connection.sendall(BRACKET[:1000])
        stop()
        started.wait(10)
        let_go.set()
        connection.sendall(BRACKET[1000:])
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
        connection.close()
    assert answer.startswith(b"HTTP/1.1 201 ")
    assert isinstance(json.loads(answer.partition(b"\r\n\r\n")[2]), dict)
    [sent] = [r for r in standin.requests if r.path == "/parts"]
    assert sent.body == BRACKET


def test_a_request_begun_after_the_stop_began_is_not_taken(tmp_path, clock, monkeypatch):
    started, let_go = held_drain(monkeypatch)
    with running_server(tmp_path, clock, monkeypatch) as (port, _app, stop, lines):
        connection = socket.create_connection(("127.0.0.1", port), timeout=10)
        connection.sendall(b"GET /health HTTP/1.1\r\nHost: h\r\n\r\n")
        first = b""
        while not first.rstrip().endswith(b"}"):
            first += connection.recv(65536)
        assert first.startswith(b"HTTP/1.1 200 ")
        stop()
        started.wait(10)
        # On the connection kept open, and on a new one, after the stop began.
        connection.sendall(b"GET /health HTTP/1.1\r\nHost: h\r\n\r\n")
        with pytest.raises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=10).close()
        let_go.set()
        try:
            assert connection.recv(65536) == b""      # closed, unanswered
        except ConnectionResetError:
            pass                                      # closed with the request unread
        connection.close()
    health = [line for line in lines() if line.get("path") == "/health"]
    assert health == []


def test_a_request_sent_behind_a_download_after_the_stop_began_is_not_taken(
        tmp_path, clock, monkeypatch):
    # The connection is busy sending a download; a further request on it, sent once the stop
    # has begun, is dropped unread, and the connection closes after the download.
    write_stored(FolderBucket(tmp_path / "state", clock), file=LARGE)
    started, let_go = held_drain(monkeypatch)
    with running_server(tmp_path, clock, monkeypatch) as (port, _app, stop, lines):
        cookie = signed_in_client(port).cookies["penguinslicer"]
        connection = socket.create_connection(("127.0.0.1", port), timeout=10)
        connection.sendall((f"GET /api/slices/{JOB}/file HTTP/1.1\r\nHost: h\r\n"
                            f"Cookie: penguinslicer={cookie}\r\n"
                            "X-PenguinSlicer-Group: dev-group\r\n\r\n").encode())
        answer = connection.recv(65536)
        stop()
        started.wait(10)
        connection.sendall(b"GET /health HTTP/1.1\r\nHost: h\r\n\r\n")
        let_go.set()
        rest = []           # joined once: 32 MB added to piece by piece is copied each time
        while chunk := connection.recv(1 << 20):
            rest.append(chunk)
        answer += b"".join(rest)
        connection.close()
    head, _, body = answer.partition(b"\r\n\r\n")
    assert head.startswith(b"HTTP/1.1 200 ") and body == LARGE
    assert [line for line in lines() if line.get("path") == "/health"] == []


def test_once_stopping_a_connection_reads_no_new_request_but_finishes_one_begun():
    # The web server may read from a connection while the stop waits for the relay's answers
    # (server._send_connector_answers); a request begun after the stop is dropped there.
    from penguin_front.server import _channel_refusing_large_bodies

    stopping = threading.Event()
    channel_class = _channel_refusing_large_bodies(None, VERSION, stopping)
    parsed = []

    class Channel(channel_class):
        def __init__(self):            # no socket: only the reading of what arrives
            self.request = None

    channel = Channel()
    stopping.set()
    real = channel_class.__mro__[1].received
    try:
        channel_class.__mro__[1].received = lambda self, data: parsed.append(data) or True
        assert channel.received(b"GET /health HTTP/1.1\r\n") is True and parsed == []
        assert channel.received(b"") is False
        channel.request = object()      # a request whose head was arriving: read on
        channel.connector, channel.requests_lock, channel.requests = True, threading.Lock(), []
        assert channel.received(b"rest of its body") is True and parsed == [
            b"rest of its body"]
    finally:
        channel_class.__mro__[1].received = real


def test_a_download_still_unsent_at_the_bound_is_cut_and_said(tmp_path, clock, monkeypatch):
    import penguin_front.server as server_module

    write_stored(FolderBucket(tmp_path / "state", clock), file=LARGE)
    real, cut_done = server_module._finish_requests, threading.Event()

    class Passing:
        """The clock as the wait reads it: the bound has passed by its second reading."""

        def __init__(self, bound):
            self.readings, self.bound = 0, bound

        def now(self):
            self.readings += 1
            return clock.now() + (self.bound if self.readings > 1 else 0)

    def finish(server, in_flight, _clock, log, bound):
        real(server, in_flight, Passing(bound), log, bound)
        cut_done.set()

    monkeypatch.setattr(server_module, "_finish_requests", finish)
    with running_server(tmp_path, clock, monkeypatch) as (port, _app, stop, lines):
        page = signed_in_client(port)
        answer = page.send(page.build_request("GET", f"/api/slices/{JOB}/file",
                                              headers=DEV_GROUP), stream=True)
        pieces = answer.iter_raw()
        received = [next(pieces)]
        stop()
        assert cut_done.wait(10)          # the client read nothing meanwhile
        with pytest.raises(httpx.HTTPError):
            received.extend(pieces)
        page.close()
    assert len(b"".join(received)) < len(LARGE)
    [cut] = [line for line in lines() if line["event"] == "stop_requests_cut"]
    assert (cut["bound_s"], cut["connections"]) == (30, 1)
    events = [line["event"] for line in lines()]
    assert events.index("stop_requests_cut") < events.index("stop")


@pytest.mark.parametrize("stop_s, bound", [(None, 30), ("4", 4), ("60", 30)])
def test_the_wait_for_requests_is_its_own_figure_or_what_is_left_of_the_stops_bound(
        tmp_path, clock, monkeypatch, stop_s, bound):
    import penguin_front.server as server_module

    bounds = []
    monkeypatch.setattr(server_module, "_finish_requests",
                        lambda server, in_flight, clock_, log, b: bounds.append(b))
    extra = {"PENGUIN_FRONT_STOP_S": stop_s} if stop_s else {}
    with running_server(tmp_path, clock, monkeypatch, **extra):
        pass
    assert bounds == [bound]


def test_a_stop_while_a_slice_job_is_followed_cancels_nothing(tmp_path, clock, monkeypatch,
                                                              standin):
    standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, lines):
        page = signed_in_client(port)
        answer = page.send(page.build_request("GET", "/api/slices/j1/events",
                                              headers=DEV_GROUP), stream=True)
        assert answer.status_code == 200
        assert app.extensions["penguin_front"]["follower"].group_of("dev-user", "j1")[0]
        stop()
        b"".join(answer.iter_raw())    # the stream ends: closed as stopping
        answer.close()
        page.close()
    assert standin.cancels() == []
    [closed] = [line for line in lines() if line["event"] == "stream_closed"]
    assert closed["why"] == "stopping"


def test_a_connection_with_nothing_in_progress_is_closed_by_the_stop(tmp_path, clock,
                                                                     monkeypatch):
    with running_server(tmp_path, clock, monkeypatch) as (port, _app, stop, lines):
        page = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10)
        assert page.get("/health").status_code == 200      # kept open, idle
        stop()
    page.close()
    assert "stop_requests_cut" not in [line["event"] for line in lines()]


def test_once_asked_to_stop_it_starts_no_following_gathering_collecting_or_sweep(
        tmp_path, clock, monkeypatch, standin):
    """At a deploy the old front server lives on beside the new one for the draining time
    (docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service"): from the moment
    it is asked to stop, while a request in progress still holds the stop, it starts no new
    following, and its gathering, collecting and sweep run no more however long it waits."""
    started, let_go = held_drain(monkeypatch)
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, _lines):
        health_checked(port)
        ctx = app.extensions["penguin_front"]
        loops = {"gathering": ctx["gatherer"].loop, "sweep": ctx["sweeper"].every,
                 "newest": ctx["newest"].loop}
        for loop in loops.values():
            loop.wait_for_runs(1)
        assert ctx["collector"].collected.wait(10)
        stop()
        assert started.wait(10)
        runs, asked = {name: loop.runs for name, loop in loops.items()}, len(standin.requests)
        for _ in range(3):
            # Each loop, woken by the stop, ends at its wait instead of running again: a loop
            # the stop forgot to halt would be found asleep, and would run at this advance.
            for name, loop in loops.items():
                assert loop._ended.wait(10), f"the {name} loop still runs after the stop"
            clock.advance(3600)
        assert ctx["follower"].follow("dev-user", "j9", "dev-group") is False
        assert {name: loop.runs for name, loop in loops.items()} == runs
        assert len(standin.requests) == asked
        assert ctx["collector"]._stopping.is_set()
        assert ctx["newest"].claim() is False           # nor does it claim, or take up again
        let_go.set()


def test_the_start_claims_nothing_until_railway_gives_it_traffic(
        tmp_path, clock, monkeypatch, standin):
    """README-details.md, "Two front servers at once": no record and no background work at
    the start, so that a new front server whose health check never passes leaves the old one
    at work; its health route answered once, it claims, then starts its background work."""
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, lines):
        ctx = app.extensions["penguin_front"]
        ctx["load_loop"].wait_for_runs(1)
        ctx["newest"].loop.wait_for_runs(1)
        state = ctx["state_bucket"]
        assert list(state.list("front-servers/")) == []
        assert ctx["gatherer"].loop.runs == 0 and standin.requests == []
        assert not ctx["newest"].working
        # A request under the health route's own path is a check too: it claims nothing.
        assert httpx.get(f"http://127.0.0.1:{port}/health/other").status_code == 404
        assert list(state.list("front-servers/")) == []
        health_checked(port)
        record = json.loads(state.get("front-servers/newest.json")[0])
        assert record["boot"] == ctx["newest"].boot and record["version"] == VERSION
        assert ctx["newest"].working
        ctx["gatherer"].loop.wait_for_runs(1)
        events = [line["event"] for line in lines()]
        assert events.index("front_server_newest") < events.index("slice_log_resumed")
        stop()


def test_taking_the_work_up_again_collects_again(tmp_path, clock, monkeypatch, standin):
    """The running server's wiring of the taking up again: a replacement claimed and died;
    once its record is stale this front server collects again, for the slice jobs the dead
    one left."""
    from front_helpers import Lines
    from penguin_front.newest import STALE_ROUNDS, Newest

    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, lines):
        health_checked(port)
        ctx = app.extensions["penguin_front"]
        assert ctx["collector"].collected.wait(10)
        Newest(bucket=ctx["state_bucket"], clock=clock, log=Lines(), boot="replacement").claim()
        ctx["newest"].round()
        assert ctx["newest"].stood_down
        for _ in range(STALE_ROUNDS):
            ctx["newest"].round()
        assert ctx["newest"].working
        ctx["collector"]._thread.join(10)
        assert [line["event"] for line in lines()].count("slices_collected") == 2
        stop()


def test_a_request_that_is_not_a_health_check_claims_before_it_is_handled(
        tmp_path, clock, monkeypatch, standin):
    """A page's submission reaching a front server that has not yet claimed is followed:
    the claim comes first."""
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, _lines):
        standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")
        page = signed_in_client(port)                   # the first request: it claims
        follower = app.extensions["penguin_front"]["follower"]
        assert app.extensions["penguin_front"]["state_bucket"].get("front-servers/newest.json")
        answer = page.get("/api/slices/j1", headers=DEV_GROUP)
        assert answer.status_code == 200 and "j1" in follower.followed()
        page.close()
        stop()


@pytest.mark.parametrize("stop_s, passed, bound", [(None, 0, 5), (30, 0, 5), (30, 28, 2),
                                                   (30, 40, 0)])
def test_each_loop_is_waited_for_its_own_figure_or_what_is_left_of_the_stops_bound(
        clock, stop_s, passed, bound):
    from front_helpers import Lines
    from penguin_front.server import FINISH_BACKGROUND_S, StopDeadline, _wait_for

    class Part:
        def __init__(self, ends):
            self.ends, self.given = ends, []

        def stop(self, bound_s):
            self.given.append(bound_s)
            return self.ends

    assert FINISH_BACKGROUND_S == 5
    deadline, log = StopDeadline(clock, stop_s), Lines()
    clock.advance(passed)
    ended, still = Part(True), Part(False)
    _wait_for(ended, "sweep", deadline, log)
    _wait_for(still, "gathering", deadline, log)
    assert ended.given == still.given == [bound]
    assert log.events("stop_background_cut") == [
        {"event": "stop_background_cut", "work": "gathering", "bound_s": bound}]


def test_the_stop_holds_its_bound_with_a_slice_service_that_never_answers(
        tmp_path, clock, monkeypatch, standin):
    """A gathering in progress against a slice service that neither answers nor refuses: the
    stop waits for it only what is left of its bound (PENGUIN_FRONT_STOP_S), says so, and
    writes its stop line and the log all the same."""
    asked, never, joining = threading.Event(), threading.Event(), threading.Event()

    class Silent:
        """The slice client of a gathering: its request is sent and never answered."""

        def send(self, *_args, **_kwargs):
            asked.set()
            never.wait(10)
            raise AssertionError("the stop waited for the silent slice service")

    try:
        with running_server(tmp_path, clock, monkeypatch, PENGUIN_SLICE_URL=standin.url,
                            PENGUIN_FRONT_STOP_S="30") as (port, app, stop, lines):
            ctx = app.extensions["penguin_front"]
            gatherer = ctx["gatherer"]
            gatherer._slice = Silent()
            real_stop = gatherer.stop

            def stopping(bound_s=None):
                joining.set()
                return real_stop(bound_s)

            gatherer.stop = stopping
            health_checked(port)
            assert asked.wait(10) and ctx["collector"].collected.wait(10)
            stop()
            assert joining.wait(10)
            # The stop waits for the gathering on the clock, beside the log's minute and the
            # once-a-minute line: the clock moves past its figure.
            clock.wait_for_sleepers(3)
            clock.advance(5)
    finally:
        never.set()
    events = [line["event"] for line in lines()]
    [cut] = [line for line in lines() if line["event"] == "stop_background_cut"]
    assert (cut["work"], cut["bound_s"]) == ("gathering", 5)
    assert events[-1] == "stop" and events.index("stop_background_cut") < events.index("stop")
    written = [json.loads(text) for path in (tmp_path / "log").rglob("*.jsonl")
               for text in path.read_text().splitlines()]
    assert "stop" in [line["event"] for line in written]       # the log written all the same


def test_the_end_of_the_drain_marks_the_stop_in_the_newest_record(tmp_path, clock,
                                                                  monkeypatch):
    """The record of the front server at work holds `stopped_at` once its drain is over, so
    that the next one to claim knows it stopped (the Sentry design's details, "Front server
    restarted without a stop"): what only the running server's own stop shows."""
    with running_server(tmp_path, clock, monkeypatch) as (port, app, stop, _lines):
        health_checked(port)
        state = app.extensions["penguin_front"]["state_bucket"]
        assert "stopped_at" not in json.loads(state.get("front-servers/newest.json")[0])
        stop()
    record = json.loads(FolderBucket(tmp_path / "state", clock)
                        .get("front-servers/newest.json")[0])
    assert record["stopped_at"] and record["stops_marked"] is True
