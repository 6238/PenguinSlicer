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

from front_helpers import DEV_GROUP, VERSION, environ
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
        while chunk := connection.recv(1 << 20):
            answer += chunk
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
                        PENGUIN_SLICE_URL=standin.url) as (_port, app, stop, _lines):
        ctx = app.extensions["penguin_front"]
        gatherer, sweeper = ctx["gatherer"].loop, ctx["sweeper"].every
        gatherer.wait_for_runs(1)
        sweeper.wait_for_runs(1)
        stop()
        assert started.wait(10)
        gathered, swept, asked = gatherer.runs, sweeper.runs, len(standin.requests)
        for _ in range(3):
            clock.advance(3600)
        assert ctx["follower"].follow("dev-user", "j9", "dev-group") is False
        assert (gatherer.runs, sweeper.runs) == (gathered, swept)
        assert len(standin.requests) == asked
        assert ctx["collector"]._stopping.is_set()
        let_go.set()


def test_the_start_writes_the_newest_record_before_any_background_work(
        tmp_path, clock, monkeypatch, standin):
    """README-details.md, "Two front servers at once": written at the start, so that a front
    server still alive from before stands down at its next round."""
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (_port, app, stop, lines):
        ctx = app.extensions["penguin_front"]
        ctx["gatherer"].loop.wait_for_runs(1)
        record = json.loads(ctx["state_bucket"].get("front-servers/newest.json")[0])
        assert record["boot"] == ctx["newest"].boot and record["version"] == VERSION
        events = [line["event"] for line in lines()]
        assert events.index("front_server_newest") < events.index("slice_log_resumed")
        stop()
