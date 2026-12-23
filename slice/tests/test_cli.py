"""The command line, `python -m penguin_slice serve --work <dir>`, its one command: the HTTP
interface is the slice service's one interface, so there is no command that slices.

The server is replaced here by FakeServer, which a test makes stop `serve` with a signal it
sends itself; tests/test_serve_stop.py runs the real server on a loopback port the system
chooses."""
import io
import json
import logging
import os
import queue
import runpy
import signal
import socket
import sys
import threading
import urllib.request

import pytest

from helpers import BoundTimer, PassedBoundTimer
from penguin_slice import __main__ as cli
from penguin_slice import catalog
from penguin_slice.__main__ import DRAINED, STOP, main, run_until_stopped

FAILSAFE_S = 10


class FakeServer:
    """What werkzeug's make_server returns, as far as `serve` uses it. serve_forever calls
    `on_serve()` (which sends the test's signal) and then waits until shutdown()."""

    made = []

    def __init__(self, host, port, app, threaded=False, on_serve=None, request_handler=None):
        self.host, self.port, self.app, self.threaded = host, port, app, threaded
        self.request_handler = request_handler
        self.server_port = port or 43210
        self.on_serve = on_serve
        self.ended = threading.Event()
        self.closed = False
        FakeServer.made.append(self)

    def serve_forever(self, poll_interval):
        self.poll_interval = poll_interval
        if self.on_serve:
            self.on_serve()
        self.ended.wait(FAILSAFE_S)

    def shutdown(self):
        self.ended.set()

    def server_close(self):
        self.closed = True


def signalling(sig=signal.SIGTERM, times=1):
    """An on_serve that sends this process `sig`, `times` times."""
    def send():
        for _ in range(times):
            os.kill(os.getpid(), sig)
    return send


@pytest.fixture
def servers(monkeypatch):
    """`serve` listens on FakeServers that send one SIGTERM once listening: the servers made."""
    from penguin_slice.jobs import JobPool
    FakeServer.made = []
    monkeypatch.setattr(cli, "make_server", lambda *a, **k: FakeServer(*a, on_serve=signalling(), **k))
    monkeypatch.setattr(JobPool, "start_sweeper", lambda self, *a, **k: None)
    return FakeServer.made


def run(argv):
    err = io.StringIO()
    code = main(argv, stderr=err)
    return code, err.getvalue()


def lines(err):
    return [json.loads(line) for line in err.splitlines() if line.startswith("{")]


@pytest.mark.parametrize("argv", [[], ["slice", "x.json", "--out", "o"], ["serve"], ["cut", "x.json"]])
def test_usage_errors_exit_two(argv, capsys):
    # `slice` was the command line's own way to slice; it is gone, so it is a usage error.
    with pytest.raises(SystemExit) as caught:
        main(argv)
    assert caught.value.code == 2
    assert "usage: python -m penguin_slice" in capsys.readouterr().err


def test_module_entry_point_runs_serve(tmp_path, monkeypatch, servers):
    monkeypatch.setattr(sys, "argv", ["penguin_slice", "serve", "--work", str(tmp_path / "work"), "--port", "0"])
    monkeypatch.delitem(sys.modules, "penguin_slice.__main__", raising=False)   # run it fresh, as -m does
    class Threaded(FakeServer):           # what the fresh module's server class is made from
        def __init__(self, host, port, app, handler=None):
            super().__init__(host, port, app, threaded=True, on_serve=signalling(), request_handler=handler)
    monkeypatch.setattr("werkzeug.serving.ThreadedWSGIServer", Threaded)
    # The module run fresh takes its TIMER from threading: the bound passes at once.
    monkeypatch.setattr(threading, "Timer", PassedBoundTimer)
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("penguin_slice", run_name="__main__", alter_sys=False)
    assert caught.value.code == 0
    assert [(s.host, s.port, s.threaded) for s in FakeServer.made] == [("127.0.0.1", 0, True)]


def test_serve_runs_the_http_interface_until_stopped_and_shuts_its_pool_down(tmp_path, monkeypatch, servers):
    from penguin_slice.jobs import JobPool
    shut = []
    real = JobPool.shutdown
    monkeypatch.setattr(JobPool, "shutdown", lambda self: (shut.append(self), real(self)))
    code, err = run(["serve", "--work", str(tmp_path / "work"), "--port", "0"])
    assert code == 0
    (server,) = servers
    assert (server.host, server.port, server.threaded) == ("127.0.0.1", 0, True)
    assert catalog._ASSEMBLED["root"] == str(tmp_path / "work")   # its assembled profiles' place
    assert server.ended.is_set() and server.closed           # shut down and its socket closed
    assert len(shut) == 1
    events = [line["event"] for line in lines(err)]
    # Nothing gathers its lines here, so it exits at the bound (FiringTimer) and says so.
    assert events == ["slice_service_started", "slice_service_stopping", "slice_service_stopped",
                      "slice_service_lines_not_gathered"]
    assert lines(err)[-1] == {**lines(err)[-1], "last_line": 3, "received": 0}
    started = lines(err)[0]
    assert (started["host"], started["port"], started["pid"]) == ("127.0.0.1", 43210, os.getpid())


@pytest.mark.parametrize("raw, version", [("20261205T221405Z-1a2b3c4", "20261205T221405Z-1a2b3c4"),
                                          ("", None), (None, None)])
def test_the_version_is_on_the_start_line_and_the_load_lines(tmp_path, monkeypatch, servers, raw, version):
    # PENGUIN_VERSION, which the slice container's start command sets from the build's file;
    # null when unset or empty, as on one machine.
    from penguin_slice.jobs import JobPool
    if raw is None:
        monkeypatch.delenv("PENGUIN_VERSION", raising=False)
    else:
        monkeypatch.setenv("PENGUIN_VERSION", raw)
    given = []
    monkeypatch.setattr(JobPool, "start_load_lines", lambda self, memory_kb, **kw: given.append(kw.get("version")))
    code, err = run(["serve", "--work", str(tmp_path / "work"), "--port", "0"])
    assert code == 0
    started = lines(err)[0]
    assert started["event"] == "slice_service_started" and started["version"] == version
    assert given == [version]


def test_with_the_stops_own_bound_it_exits_without_waiting_for_its_lines_to_be_gathered(
        tmp_path, monkeypatch, servers):
    # Hosted (PENGUIN_SLICE_STOP_S set), Railway has moved the name to the new container before
    # the stop, so nothing can count on reaching this process to gather its lines
    # (contracts/slice-http-interface.md, "Gathered before it exits"): a drained stop exits at
    # once, its last lines in its standard error (Railway's log view). Nothing gathers here: a
    # serve that waited would meet the gathering's bound (passed at once) and say so.
    monkeypatch.setenv("PENGUIN_SLICE_STOP_S", "20")
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)
    code, err = run(["serve", "--work", str(tmp_path / "work"), "--port", "0"])
    assert code == 0
    assert [line["event"] for line in lines(err)] == ["slice_service_started", "slice_service_stopping",
                                                      "slice_service_stopped"]
    assert lines(err)[-1]["how"] == "drained"
    assert BoundTimer.made == []                # drained at once: neither bound was made


@pytest.mark.parametrize("raw", ["²", "٣", "0", "lots", "9" * 30])
def test_serve_refuses_a_bad_memory_ceiling_at_start(tmp_path, monkeypatch, raw, servers):
    # "²" once made every slice fail with slice.unexpected; "٣" was read as 3 MB.
    monkeypatch.setenv("PENGUIN_SLICE_MAX_PEAK_MB", raw)
    code, err = run(["serve", "--work", str(tmp_path / "work")])
    assert (code, servers) == (2, [])                             # it never listens
    assert err.startswith("penguin_slice serve: The setting PENGUIN_SLICE_MAX_PEAK_MB is ")
    assert not (tmp_path / "work").exists()                       # refused before anything else


@pytest.mark.parametrize("env, raw", [("PENGUIN_SLICE_TIME_LIMIT_S", "0"), ("PENGUIN_SLICE_MAX_RUNNING", "²"),
                                      ("PENGUIN_SLICE_MAX_WAITING", "101"), ("PENGUIN_SLICE_STOP_S", "0"),
                                      ("PENGUIN_SLICE_STOP_S", "thirty")])
def test_serve_refuses_a_bad_place_or_time_limit_at_start(tmp_path, monkeypatch, servers, env, raw):
    monkeypatch.setenv(env, raw)
    code, err = run(["serve", "--work", str(tmp_path / "work")])
    assert (code, servers) == (2, [])
    assert err.startswith(f"penguin_slice serve: The setting {env} is {raw!r}")
    assert not (tmp_path / "work").exists()


def test_serve_refuses_a_bad_part_store_limit_at_start(tmp_path, monkeypatch, servers):
    monkeypatch.setenv("PENGUIN_SLICE_PART_STORE_MAX_MB", "4")
    code, err = run(["serve", "--work", str(tmp_path / "work")])
    assert (code, servers) == (2, [])
    assert err.startswith("penguin_slice serve: The setting PENGUIN_SLICE_PART_STORE_MAX_MB is '4'")
    assert not (tmp_path / "work").exists()


def test_serve_that_cannot_listen_says_so_and_exits_one(tmp_path, monkeypatch):
    from penguin_slice.jobs import JobPool
    shut = []

    def taken(*args, **kwargs):
        raise OSError(98, "Address already in use")
    monkeypatch.setattr(cli, "make_server", taken)
    monkeypatch.setattr(JobPool, "start_sweeper", lambda self, *a, **k: None)
    monkeypatch.setattr(JobPool, "shutdown", lambda self: shut.append(self))
    code, err = run(["serve", "--work", str(tmp_path / "work"), "--port", "20555"])
    assert code == 1 and len(shut) == 1
    assert "penguin_slice serve: cannot listen on 127.0.0.1:20555: [Errno 98] Address already in use" in err


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT])
def test_serve_stopped_by_a_signal_shuts_its_pool_down_and_puts_the_handlers_back(tmp_path, monkeypatch, sig):
    # SIGTERM, what a container host sends, once ended serve at once with no shutdown.
    from penguin_slice.jobs import JobPool
    monkeypatch.setattr(cli, "make_server", lambda *a, **k: FakeServer(*a, on_serve=signalling(sig), **k))
    monkeypatch.setattr(JobPool, "start_sweeper", lambda self, *a, **k: None)
    shut = []
    monkeypatch.setattr(JobPool, "shutdown", lambda self: shut.append(self))
    before = signal.getsignal(signal.SIGTERM), signal.getsignal(signal.SIGINT)
    code, _err = run(["serve", "--work", str(tmp_path / "work")])
    assert code == 0 and len(shut) == 1
    assert (signal.getsignal(signal.SIGTERM), signal.getsignal(signal.SIGINT)) == before


class FakeLibc:
    """A C library whose mallopt records its calls and answers `answer` (glibc: 1 for done)."""

    def __init__(self, answer=1):
        self.calls, self.answer = [], answer

    def mallopt(self, param, value):
        self.calls.append((param, value))
        return self.answer


class TestMallocArenas:
    """Each thread that allocates gets one of glibc's malloc arenas (up to 8 per CPU), and an
    arena keeps what the plate write freed. A slice service process that had served 16 of the
    largest plates in a row peaked at 365 MB (178 MB on the first); with two arenas, at 261 MB.
    `serve` caps them at start."""

    def test_the_cap_is_set_through_mallopt(self):
        from penguin_slice.__main__ import M_ARENA_MAX, MALLOC_ARENAS, cap_malloc_arenas
        libc = FakeLibc()
        assert cap_malloc_arenas(libc) is True
        assert libc.calls == [(M_ARENA_MAX, MALLOC_ARENAS)] == [(-8, 2)]

    def test_a_c_library_without_mallopt_or_that_refuses_is_left_alone(self):
        from penguin_slice.__main__ import cap_malloc_arenas
        assert cap_malloc_arenas(object()) is False         # not glibc (macOS, musl)
        refusing = FakeLibc(answer=0)
        assert cap_malloc_arenas(refusing) is False and len(refusing.calls) == 1

    def test_this_process_c_library_takes_the_cap_when_it_is_glibc(self):
        import ctypes
        from penguin_slice.__main__ import cap_malloc_arenas
        assert cap_malloc_arenas() is hasattr(ctypes.CDLL(None), "mallopt")

    def test_serve_caps_the_arenas_before_it_listens(self, tmp_path, monkeypatch, servers):
        order = []
        monkeypatch.setattr(cli, "cap_malloc_arenas", lambda: order.append("cap"))
        real = cli.make_server
        monkeypatch.setattr(cli, "make_server", lambda *a, **k: (order.append("listen"), real(*a, **k))[1])
        assert run(["serve", "--work", str(tmp_path / "work"), "--port", "0"])[0] == 0
        assert order == ["cap", "listen"]


def test_serve_logs_one_json_line_per_transition(tmp_path, monkeypatch, servers):
    from penguin_slice.web import create_app
    captured = {}
    real_create = create_app

    def keep(*args, **kwargs):
        captured["log"] = kwargs["log"]
        return real_create(*args, **kwargs)
    monkeypatch.setattr("penguin_slice.web.create_app", keep)
    err = io.StringIO()
    main(["serve", "--work", str(tmp_path / "work")], stderr=err)
    captured["log"]({"event": "slice_job", "state": "failed", "path": tmp_path})
    assert json.loads(err.getvalue().splitlines()[-1])["state"] == "failed"


class TestTheWebServersOwnMessages:
    """werkzeug's messages while serve runs (cli._ToTheLog): access lines dropped, louder ones
    a JSON line of the slice service's log, a message that cannot be formatted still one."""

    @staticmethod
    def record(level, msg, *args):
        return logging.LogRecord("werkzeug", level, __file__, 1, msg, args, None)

    def test_an_access_line_is_dropped(self):
        lines = []
        cli._ToTheLog(lines.append).emit(self.record(logging.INFO, '"%s" %s', "GET / HTTP/1.1", 200))
        assert lines == []

    def test_a_warning_is_a_line(self):
        lines = []
        cli._ToTheLog(lines.append).emit(self.record(logging.WARNING, "a %s", "warning"))
        assert lines == [{"event": "http_server_message", "level": "warning", "message": "a warning"}]

    def test_an_exception_the_web_server_caught_carries_its_stack_trace(self):
        # Phase 3, item 9: a line for every exception, whichever route; one raised while an
        # answer is streamed reaches only werkzeug, which logs it with its exc_info.
        lines = []
        try:
            raise RuntimeError("the stream broke")
        except RuntimeError:
            record = logging.LogRecord("werkzeug", logging.ERROR, __file__, 1, "Error on request:", (),
                                       sys.exc_info())
        cli._ToTheLog(lines.append).emit(record)
        assert lines[0]["message"] == "Error on request:"
        assert "RuntimeError: the stream broke" in lines[0]["traceback"] and "Traceback" in lines[0]["traceback"]

    def test_a_message_that_cannot_be_formatted_is_still_a_line(self):
        lines = []
        cli._ToTheLog(lines.append).emit(self.record(logging.ERROR, "%d", "not a number"))
        assert lines[0]["level"] == "error" and lines[0]["message"].startswith("(unformattable: ")

    def test_a_logger_with_a_level_of_its_own_keeps_it(self):
        logger = logging.getLogger("werkzeug")
        before = logger.level
        logger.setLevel(logging.ERROR)
        try:
            with cli._werkzeug_to_the_log(lambda line: None):
                assert logger.level == logging.ERROR
            assert logger.level == logging.ERROR
        finally:
            logger.setLevel(before)


@pytest.fixture(autouse=True)
def no_real_bound(monkeypatch):
    """No test of this file waits the 10 s bound: serve's gathering wait meets it at once."""
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)


class TestGatheredBeforeItExits:
    """The owner's feedback on the phase 2 review, item 19 (contracts/slice-http-interface.md,
    "Gathered before it exits"): once stopped, serve waits until the front server has received
    every line, at most GATHER_BOUND_S, a second stop ending the wait. The bound is the test's
    BoundTimer and the receipt a read of the buffer, in an exact order; nothing waits a duration."""

    @pytest.fixture(autouse=True)
    def fake_timer(self, monkeypatch):
        monkeypatch.setattr(cli, "TIMER", BoundTimer)

    @staticmethod
    def buffer_with(count):
        from penguin_slice.log_buffer import LogBuffer
        buffer = LogBuffer()
        for n in range(count):
            buffer({"event": "slice_job", "n_of_test": n})
        return buffer

    def run_in_thread(self, buffer, events):
        logs, outcome = [], []

        def run():
            outcome.append(cli.wait_until_gathered(buffer, events, logs.append))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, logs, outcome

    @staticmethod
    def timer_made():
        """The timer of the wait, once the waiting thread has started it."""
        assert BoundTimer.any_started.wait(FAILSAFE_S), "the wait started no timer"
        return BoundTimer.made[0]

    def test_the_bound_is_ten_seconds(self):
        assert cli.GATHER_BOUND_S == 10

    def test_the_receipt_of_the_last_line_ends_the_wait(self):
        buffer, events = self.buffer_with(3), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(buffer, events)
        timer = self.timer_made()
        assert (timer.interval, timer.started) == (cli.GATHER_BOUND_S, True)
        buffer.read(0)                                          # the gathering, handed lines 1 to 3
        buffer.read(3)
        thread.join(FAILSAFE_S)
        assert outcome == ["gathered"] and logs == [] and timer.cancelled

    def test_a_line_written_during_the_wait_must_be_gathered_too(self):
        from penguin_slice.log_buffer import LogBuffer

        class Watched(LogBuffer):
            """A buffer that tells the test each time the wait asks to be told of the receipt."""
            asked = queue.SimpleQueue()

            def when_gathered(self, tell):
                super().when_gathered(tell)
                self.asked.put("asked")
        buffer, events = Watched(), queue.SimpleQueue()
        for n in range(4):
            buffer({"event": "slice_job", "n_of_test": n})      # the fourth: written while it waits
        thread, _logs, outcome = self.run_in_thread(buffer, events)
        assert buffer.asked.get(timeout=FAILSAFE_S) == "asked"
        buffer.read(0, limit=3)                                 # a gathering of the lines before it
        buffer.read(3)                                          # a receipt of those lines only
        events.put(cli.GATHERED)                                # a stale wake-up is checked again
        assert buffer.asked.get(timeout=FAILSAFE_S) == "asked"  # and the wait goes on, asking again
        assert outcome == []
        buffer.read(4)
        thread.join(FAILSAFE_S)
        assert outcome == ["gathered"]

    def test_never_gathered_it_exits_at_the_bound_with_a_line_saying_so(self):
        buffer, events = self.buffer_with(5), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(buffer, events)
        timer = self.timer_made()
        buffer.read(0, limit=2)                                 # one gathering of lines 1 and 2
        buffer.read(2)                                          # its receipt, then none
        timer.fire()
        thread.join(FAILSAFE_S)
        assert outcome == ["not_gathered"]
        assert logs == [{"event": "slice_service_lines_not_gathered", "last_line": 5, "received": 2}]

    def test_never_asked_it_says_it_received_nothing(self):
        buffer, events = self.buffer_with(1), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(buffer, events)
        self.timer_made().fire()
        thread.join(FAILSAFE_S)
        assert outcome == ["not_gathered"] and logs[0]["received"] == 0

    def test_a_second_stop_ends_the_wait_at_once(self):
        buffer, events = self.buffer_with(2), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(buffer, events)
        timer = self.timer_made()
        events.put(STOP)
        thread.join(FAILSAFE_S)
        assert outcome == ["second_stop"] and timer.cancelled
        assert logs == [{"event": "slice_service_stopped", "how": "second_stop", "files_lost": []}]

    def test_a_drain_told_late_is_no_receipt(self):
        buffer, events = self.buffer_with(1), queue.SimpleQueue()
        thread, _logs, outcome = self.run_in_thread(buffer, events)
        self.timer_made()
        events.put(DRAINED)                                     # the drain's own wake-up, late
        buffer.read(0)
        buffer.read(1)
        thread.join(FAILSAFE_S)
        assert outcome == ["gathered"]

    def test_with_nothing_to_gather_it_does_not_wait(self):
        buffer, events = self.buffer_with(2), queue.SimpleQueue()
        buffer.read(0)
        buffer.read(2)
        assert cli.wait_until_gathered(buffer, events, [].append) == "gathered"
        assert BoundTimer.made == []


class FakePool:
    """The pool as run_until_stopped sees it, its drain and its shutdown moved by the test."""

    def __init__(self, drained=False, waiting=(), files=()):
        self.calls, self._drained, self.waiting, self.files = [], drained, list(waiting), list(files)
        self.drain = threading.Event()
        self.shut = threading.Event()

    def stop(self):
        self.calls.append("stop")
        return self.waiting

    def drained(self):
        return self._drained

    def wait_drained(self, timeout=None):
        self.drain.wait(FAILSAFE_S)
        return True

    def listing(self):
        return [{"job": job, "file_on_disk": True} for job in self.files]

    def shutdown(self):
        self.calls.append("shutdown")
        self.shut.set()
        self.drain.set()


class TestRunUntilStopped:
    """Item 14's order, with the stops and the drain put in an exact order by the test."""

    def run_in_thread(self, pool, events):
        logs, outcome = [], []
        thread = threading.Thread(target=lambda: outcome.append(run_until_stopped(pool, events, logs.append)),
                                  daemon=True)
        thread.start()
        return thread, logs, outcome

    def test_the_first_stop_waits_for_the_drain(self):
        pool, events = FakePool(waiting=["j2"]), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(pool, events)
        events.put(STOP)
        pool.drain.set()                         # the running slice ended and its file was collected
        thread.join(FAILSAFE_S)
        assert outcome == ["drained"] and pool.calls == ["stop", "shutdown"]
        assert logs[0] == {"event": "slice_service_stopping", "stop": 1, "waiting_ended": ["j2"], "drained": False}
        assert logs[-1] == {"event": "slice_service_stopped", "how": "drained", "files_lost": []}

    def test_nothing_happens_before_the_first_stop(self):
        pool, events = FakePool(), queue.SimpleQueue()
        thread, _logs, outcome = self.run_in_thread(pool, events)
        events.put(DRAINED)                      # a drain is no stop
        events.put(STOP)
        pool.drain.set()
        thread.join(FAILSAFE_S)
        assert outcome == ["drained"] and pool.calls == ["stop", "shutdown"]

    def test_a_second_stop_shuts_the_pool_down_without_waiting_for_the_drain(self):
        pool, events = FakePool(files=["j1"]), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(pool, events)
        events.put(STOP)
        events.put(STOP)
        thread.join(FAILSAFE_S)
        assert outcome == ["second_stop"] and pool.calls == ["stop", "shutdown"]
        assert logs[1] == {"event": "slice_service_stopping", "stop": 2}
        assert logs[-1] == {"event": "slice_service_stopped", "how": "second_stop", "files_lost": ["j1"]}

    def test_a_drained_pool_ends_at_the_first_stop(self):
        pool, events = FakePool(drained=True), queue.SimpleQueue()
        thread, logs, outcome = self.run_in_thread(pool, events)
        events.put(STOP)
        thread.join(FAILSAFE_S)
        assert outcome == ["drained"] and logs[0]["drained"] is True

    def test_the_stops_own_bound_stops_as_a_second_stop_does(self, monkeypatch):
        # At Railway the draining time is shorter than a slice: the bound ends the stop
        # before Railway kills the container, saying what was lost.
        made, set_up = [], threading.Event()

        class HeldTimer:
            def __init__(self, seconds, fire):
                self.seconds, self.fire, self.cancelled, self.daemon = seconds, fire, False, False
                made.append(self)
                set_up.set()

            def start(self):
                pass

            def cancel(self):
                self.cancelled = True

        monkeypatch.setattr(cli, "TIMER", HeldTimer)
        pool, events, logs, outcome = FakePool(files=["j1"]), queue.SimpleQueue(), [], []
        thread = threading.Thread(target=lambda: outcome.append(run_until_stopped(
            pool, events, logs.append, stop_bound_s=20)), daemon=True)
        thread.start()
        events.put(STOP)
        assert set_up.wait(FAILSAFE_S)           # the bound is set once the first stop is taken
        assert made[0].seconds == 20
        made[0].fire()
        thread.join(FAILSAFE_S)
        assert outcome == ["stop_bound"] and pool.calls == ["stop", "shutdown"]
        assert logs[1] == {"event": "slice_service_stopping", "stop": "bound", "bound_s": 20}
        assert logs[-1] == {"event": "slice_service_stopped", "how": "stop_bound", "files_lost": ["j1"]}
        assert made[0].cancelled

    def test_with_the_bound_a_shutdown_that_never_ends_and_the_answers_share_the_end_of_the_stop(
            self, monkeypatch):
        # Hosted, the whole stop fits inside the draining time of 30 s: the bound (20 s), then
        # Orca's going and the answers being written within STOP_END_S. Here the pool's
        # shutdown never returns (Orca that will not go) and the time read moves only as the
        # test says: the stopped line is written all the same, the answers given what is left.
        assert (cli.STOP_END_S, cli.STOP_ANSWERS_S) == (8, 10)
        monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)
        moments = iter([100.0, 103.0, 103.0])        # the end's start, after the shutdown, after the answers
        monkeypatch.setattr(cli, "MONOTONIC", lambda: next(moments))
        monkeypatch.setattr(cli, "STOP_END_S", 0)    # the wait for the shutdown ends at once
        pool, events, logs, outcome, given = FakePool(files=["j1"]), queue.SimpleQueue(), [], [], []
        released = threading.Event()

        def never_ends():
            pool.calls.append("shutdown")
            released.wait(FAILSAFE_S)
        pool.shutdown = never_ends
        thread = threading.Thread(target=lambda: outcome.append(run_until_stopped(
            pool, events, logs.append, before_stopped=given.append, stop_bound_s=20)), daemon=True)
        thread.start()
        events.put(STOP)
        thread.join(FAILSAFE_S)
        released.set()
        assert outcome == ["stop_bound"] and pool.calls == ["stop", "shutdown"]
        assert {"event": "slice_service_orca_not_gone", "waited_s": 0} in logs
        assert logs[-1] == {"event": "slice_service_stopped", "how": "stop_bound", "files_lost": ["j1"]}
        assert given == [0]                          # nothing left of the end for the answers

    def test_with_the_bound_the_answers_get_what_is_left_of_the_end_at_most_their_own_figure(
            self, monkeypatch):
        # What is left of STOP_END_S less the Sentry sender's flush (sentry.SENTRY_FLUSH_S, 1 s).
        monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)
        for moments, left in (([100.0, 103.0, 107.0], 4.0), ([100.0, 100.0, 100.0], 7)):
            readings = iter(moments)
            monkeypatch.setattr(cli, "MONOTONIC", lambda: next(readings))
            monkeypatch.setattr(cli, "STOP_ANSWERS_S", 10 if left == 4.0 else 6)
            given = []
            run_until_stopped(FakePool(), _stopped_queue(), [].append,
                              before_stopped=given.append, stop_bound_s=20)
            assert given == [min(left, cli.STOP_ANSWERS_S)]

    def test_a_shutdown_that_fails_within_the_end_raises(self, monkeypatch):
        monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)
        pool = FakePool()

        def failing():
            raise RuntimeError("the pool's own fault")
        pool.shutdown = failing
        with pytest.raises(RuntimeError, match="own fault"):
            run_until_stopped(pool, _stopped_queue(), [].append, stop_bound_s=20)

    def test_without_the_bound_the_answers_get_their_own_figure(self):
        given = []
        run_until_stopped(FakePool(drained=True), _stopped_queue(), [].append,
                          before_stopped=given.append)
        assert given == [cli.STOP_ANSWERS_S]

    def test_a_drain_before_the_bound_cancels_it(self, monkeypatch):
        made = []

        class HeldTimer:
            def __init__(self, seconds, fire):
                self.cancelled, self.daemon = False, False
                made.append(self)

            def start(self):
                pass

            def cancel(self):
                self.cancelled = True

        monkeypatch.setattr(cli, "TIMER", HeldTimer)
        pool, events, outcome = FakePool(), queue.SimpleQueue(), []
        thread = threading.Thread(target=lambda: outcome.append(run_until_stopped(
            pool, events, [].append, stop_bound_s=20)), daemon=True)
        thread.start()
        events.put(STOP)
        pool.drain.set()
        thread.join(FAILSAFE_S)
        assert outcome == ["drained"] and made[0].cancelled


def _stopped_queue():
    """The events of a slice service asked to stop once."""
    events = queue.SimpleQueue()
    events.put(STOP)
    return events


def _ipv6_loopback():
    try:
        with socket.socket(socket.AF_INET6) as probe:
            probe.bind(("::1", 0))
        return True
    except OSError:
        return False


@pytest.mark.skipif(not _ipv6_loopback(), reason="this machine has no IPv6 loopback")
def test_on_the_ipv6_any_address_serve_answers_ipv4_and_ipv6():
    # Phase 3, item 7: the slice container listens with `--host ::`, and Railway's private
    # name resolves to IPv4 and IPv6 in new environments; one socket answers both.
    def app(environ, start_response):
        start_response("200 OK", [("Content-Type", "text/plain")])
        return [environ["REMOTE_ADDR"].encode()]
    server = cli.make_server("::", 0, app, threaded=True)
    listening = threading.Thread(target=server.serve_forever, daemon=True)
    listening.start()
    try:
        port = server.server_port
        seen = [urllib.request.urlopen(f"http://{host}:{port}/", timeout=FAILSAFE_S).read().decode()
                for host in ("127.0.0.1", "[::1]")]
    finally:
        server.shutdown()
        server.server_close()
    assert seen[0] in ("127.0.0.1", "::ffff:127.0.0.1") and seen[1] == "::1"


class SignalAtTheWait:
    """`events` as serve's main thread meets it when a stop's signal arrives in the instant
    before its wait blocks: Python's C-level handler has run, but the handler that puts STOP
    runs only when the main thread next runs Python, and a lock's wait the signal did not
    interrupt never wakes for it. Found as two tests of test_serve_stop.py hanging on a busy
    machine. A wait with no bound is refused here (it would hang); a bounded wait wakes, the
    pending handler runs (`pending` put), and the next wait finds STOP. `timeouts` holds the
    bound of every wait."""

    def __init__(self, *pending):
        self.pending, self.timeouts, self.queue = list(pending), [], queue.SimpleQueue()

    def put(self, item):
        self.queue.put(item)

    def get(self, block=True, timeout=None):
        assert block and timeout is not None, "an unbounded wait on events: a stop's signal can be lost"
        self.timeouts.append(timeout)
        try:
            return self.queue.get_nowait()
        except queue.Empty:
            if self.pending:
                self.queue.put(self.pending.pop(0))      # the handler, run as the wait wakes
            raise


class TestAStopsSignalIsNeverLost:
    """Every wait of serve's main thread on its events is bounded by SIGNAL_CHECK_S, so a stop
    whose signal came just before the wait is taken at the next wake, never lost."""

    def test_the_first_stop_ends_the_wait_for_it(self):
        events = SignalAtTheWait(STOP)
        assert run_until_stopped(FakePool(drained=True), events, [].append) == "drained"
        assert events.timeouts == [cli.SIGNAL_CHECK_S] * 2 and 0 < cli.SIGNAL_CHECK_S <= 0.5

    def test_a_second_stop_ends_the_wait_for_the_drain(self, monkeypatch):
        monkeypatch.setattr(cli, "TIMER", BoundTimer)
        events = SignalAtTheWait(STOP)
        events.put(STOP)
        pool = FakePool()
        assert run_until_stopped(pool, events, [].append) == "second_stop"
        assert "shutdown" in pool.calls

    def test_a_second_stop_ends_the_wait_for_the_lines_to_be_gathered(self, monkeypatch):
        BoundTimer.reset()
        monkeypatch.setattr(cli, "TIMER", BoundTimer)
        buffer = TestGatheredBeforeItExits.buffer_with(2)
        logs = []
        assert cli.wait_until_gathered(buffer, SignalAtTheWait(STOP), logs.append) == "second_stop"
        assert logs[-1]["how"] == "second_stop" and BoundTimer.made[0].cancelled
