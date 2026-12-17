"""Item 14 end to end: `serve` on a loopback port the system chooses, the fake Orca, and the
stop signals sent by the test to its own process, in an exact order.

`serve` runs in the test's main thread, which is where Python runs signal handlers; a driver
thread makes the HTTP requests and sends the signals. Every wait is on an event (a log line
written, a progress report, the process's own return) behind FAILSAFE_S. A driver that fails
sends two stops, so that `serve` returns and the test fails with the driver's error."""
import io
import json
import logging
import os
import queue
import signal
import threading
import urllib.error
import urllib.request

import pytest

from helpers import FAILSAFE_S, BoundTimer, PassedBoundTimer, box_stl, install_fake_orca, open_gate, part_entry
from penguin_slice import __main__ as cli
from penguin_slice import jobs

BOX = box_stl(20, 20, 10)
USER = {"X-Penguin-User-Key": "user-a"}


class LogWatch(io.TextIOBase):
    """serve's stderr: keeps every JSON line and lets a thread wait for one."""

    def __init__(self):
        self.lines = []
        self.raw = []                 # every line written, JSON or not (print writes its newline alone)
        self._changed = threading.Condition()

    def write(self, text):
        with self._changed:
            self.raw.extend(line for line in text.splitlines() if line)
            for line in text.splitlines():
                if line.startswith("{"):
                    self.lines.append(json.loads(line))
            self._changed.notify_all()
        return len(text)

    def wait_for(self, predicate):
        with self._changed:
            assert self._changed.wait_for(lambda: any(predicate(line) for line in self.lines), FAILSAFE_S), \
                "the log line never came"
            return next(line for line in self.lines if predicate(line))


def event(name, **fields):
    return lambda line: line.get("event") == name and all(line.get(k) == v for k, v in fields.items())


class Client:
    def __init__(self, port):
        self.base = f"http://127.0.0.1:{port}"

    def request(self, method, path, body=None, content_type="application/json"):
        data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={**USER, "Content-Type": content_type})
        try:
            with urllib.request.urlopen(request, timeout=FAILSAFE_S) as answer:
                return answer.status, answer.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    def json(self, method, path, body=None, content_type="application/json"):
        status, raw = self.request(method, path, body, content_type)
        return status, json.loads(raw)

    def until(self, job, predicate):
        """The first progress report of the slice job's stream for which predicate holds."""
        request = urllib.request.Request(f"{self.base}/slices/{job}/events", headers=USER)
        with urllib.request.urlopen(request, timeout=FAILSAFE_S) as stream:
            for raw in stream:
                if raw.startswith(b"data: "):
                    report = json.loads(raw[len(b"data: "):])
                    if predicate(report):
                        return report
        raise AssertionError("the stream ended first")


def plate(submission):
    return {"plate_id": "plate-1", "submission_id": submission, "parts": {"box": part_entry("Box", BOX)},
            "instances": [{"ref": "box", "orientation": "+z", "angle": 0, "x": 50.0, "y": 50.0}]}


def serve_with(tmp_path, monkeypatch, drive, on_return=lambda: None):
    """Run serve in this thread while `drive(client, log, returned)` runs in another: (exit
    status, the log, the driver's error or None). `on_return` runs on the line straight after
    serve returns, before `returned` is set and before the driver is joined."""
    servers, returned, log, failure = queue.SimpleQueue(), threading.Event(), LogWatch(), []
    real = cli.make_server

    def capture(*args, **kwargs):
        server = real(*args, **kwargs)
        servers.put(server)
        return server
    monkeypatch.setattr(cli, "make_server", capture)

    def driver():
        try:
            drive(Client(servers.get(timeout=FAILSAFE_S).server_port), log, returned)
        except BaseException as exc:             # noqa: BLE001 - handed back to the test
            failure.append(exc)
            os.kill(os.getpid(), signal.SIGTERM)
            os.kill(os.getpid(), signal.SIGTERM)
    # A stop that arrives after serve has returned (from a driver whose serve ended too soon)
    # must not end the test's process: outside serve, SIGTERM does nothing.
    previous = signal.signal(signal.SIGTERM, lambda _signum, _frame: None)
    try:
        thread = threading.Thread(target=driver, daemon=True)
        thread.start()
        code = cli.main(["serve", "--work", str(tmp_path / "work"), "--port", "0"], stderr=log)
        on_return()
        returned.set()
        thread.join(FAILSAFE_S)
    finally:
        signal.signal(signal.SIGTERM, previous)
    return code, log, failure[0] if failure else None


def gather(client, after=0):
    """The front server's gathering (contracts/slice-http-interface.md, GET /log): ask again at
    once while `more`, or while `stopping` with lines; the last ask is the receipt. The answers."""
    answers = []
    while True:
        status, body = client.json("GET", f"/log?after={after}")
        assert status == 200, body
        answers.append(body)
        if body["lines"]:
            after = body["lines"][-1]["n"]
        if not (body["more"] or (body["stopping"] and body["lines"])):
            return answers


def submitted(client, submission):
    assert client.request("POST", "/parts?units=mm", BOX, "application/octet-stream")[0] == 201
    status, body = client.json("POST", "/slices", plate(submission))
    assert status == 202, body
    return body["job"]


@pytest.fixture(autouse=True)
def nothing_gathers(monkeypatch):
    """A test that gathers no lines meets the bound at once (item 19); one that gathers sets
    the bound to a BoundTimer that never fires by itself."""
    monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)


def test_a_stop_while_orca_runs_finishes_the_slice_and_exits_once_its_file_is_deleted(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "gate")
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", BoundTimer)
    seen = {}

    def drive(client, log, returned):
        job = submitted(client, "s1")
        client.until(job, lambda r: r.get("stage") == "slicing_mesh")        # Orca is running
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        seen["stopping"] = client.json("POST", "/slices", plate("s2"))
        seen["repeat"] = client.json("POST", "/slices", plate("s1"))
        open_gate(tmp_path / "work")
        seen["final"] = client.until(job, lambda r: r["state"] in ("done", "failed", "cancelled"))
        seen["file"] = client.request("GET", f"/slices/{job}/file")[0]
        seen["listed"] = client.json("GET", "/slices")[1]["slices"][0]["file_on_disk"]
        seen["still_serving"] = not returned.is_set()
        seen["deleted"] = client.json("DELETE", f"/slices/{job}/file")
        seen["job"] = job
        # The deletion itself ends the drain (the sweeper, which would also wake the wait,
        # is not started in this test).
        log.wait_for(event("slice_service_stopped", how="drained"))
        gather(client)
    monkeypatch.setattr(jobs.JobPool, "start_sweeper", lambda self, *args, **kwargs: None)
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    assert seen["stopping"][0] == 503 and seen["stopping"][1]["code"] == "slice.stopping"
    assert seen["repeat"][0] == 202 and seen["repeat"][1]["job"] == seen["job"]
    assert seen["final"]["state"] == "done"
    assert (seen["file"], seen["listed"], seen["still_serving"]) == (200, True, True)
    assert seen["deleted"] == (200, {"job": seen["job"], "file": "deleted"})
    assert log.lines[-1] == {**log.lines[-1], "event": "slice_service_stopped", "how": "drained", "files_lost": []}


def test_once_stopped_it_answers_until_every_line_is_gathered_then_exits(tmp_path, monkeypatch):
    # The owner's feedback on the phase 2 review, item 19: a deploy loses no line of the slice
    # service's. The bound is never reached here: the test's timer never fires.
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", BoundTimer)
    seen = {}

    def drive(client, log, returned):
        log.wait_for(event("slice_service_started"))           # written just after the server is made
        first = gather(client)                                 # the front server's gathering so far
        os.kill(os.getpid(), signal.SIGTERM)
        stopped = log.wait_for(event("slice_service_stopped", how="drained"))
        assert BoundTimer.any_started.wait(FAILSAFE_S)          # it is waiting for its lines
        seen["still_serving"] = client.json("GET", "/settings-table")[0] == 200 and not returned.is_set()
        seen["refused"] = client.json("POST", "/slices", plate("s9"))[1]["code"]      # one more line
        seen["answers"] = gather(client, after=max(line["n"] for answer in first for line in answer["lines"]))
        seen["stopped_n"] = stopped["n"]
        seen["exited"] = returned.wait(FAILSAFE_S)
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0 and seen["still_serving"] and seen["exited"]
    assert seen["refused"] == "slice.stopping"
    answers = seen["answers"]
    assert all(answer["stopping"] for answer in answers)
    received = [line for answer in answers for line in answer["lines"]]
    assert [line["event"] for line in received][-2:] == ["slice_service_stopped", "slice_job"]
    assert received[-1]["n"] == seen["stopped_n"] + 1 == log.lines[-1]["n"]      # the refusal's line, last
    assert answers[-1]["lines"] == []                          # the receipt
    assert BoundTimer.made[0].cancelled
    assert not [line for line in log.lines if line.get("event") == "slice_service_lines_not_gathered"]


def test_never_gathered_it_exits_at_the_bound_and_says_so(tmp_path, monkeypatch):
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", BoundTimer)

    def drive(client, log, returned):
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped", how="drained"))
        assert BoundTimer.any_started.wait(FAILSAFE_S)
        assert not returned.is_set()
        BoundTimer.made[0].fire()                               # the 10 s pass with no gathering
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    assert BoundTimer.made[0].interval == cli.GATHER_BOUND_S == 10
    last = log.lines[-1]
    assert (last["event"], last["received"], last["last_line"]) == ("slice_service_lines_not_gathered", 0,
                                                                    log.lines[-2]["n"])


def test_the_answer_to_the_delete_that_ends_the_drain_is_written_before_serve_returns(tmp_path, monkeypatch):
    # Found by the joined suite: the front server's DELETE of the last sliced file drained
    # the slice service, which exited before that DELETE's answer was written, so the front
    # server never heard its file was stored. Here that answer is held past the drain's last
    # line until serve either starts waiting for the answers being written or has returned,
    # whichever comes first. A serve that waits writes it first; a serve that does not returns
    # with it unwritten, which `on_return` sees on the line straight after serve returns.
    #
    # The wait must also end when that answer ends, not at its bound: the bound is set far
    # beyond FAILSAFE_S, and the answer is released while serve holds the wait's lock, so the
    # handler can end the answer only once serve is waiting. Only the handler's wake-up then
    # ends the wait; without it the driver's backstop wakes serve and the test fails.
    install_fake_orca(tmp_path, monkeypatch, "ok")
    monkeypatch.setattr(cli, "STOP_ANSWERS_S", 3600)
    written, release, watch, at_return, waits = threading.Event(), threading.Event(), [], [], []
    real, real_wait_idle = cli.make_server, cli.InFlight.wait_idle

    def holding(host, port, app, **kwargs):
        def held(environ, start_response):
            body = app(environ, start_response)
            if environ["REQUEST_METHOD"] == "DELETE" and environ["PATH_INFO"].endswith("/file"):
                # The drain is done once the body is made; serve writes slice_service_stopped
                # only after the answers being written have ended, so it is not waited for here.
                assert release.wait(FAILSAFE_S), "serve neither waited for the answer nor returned"
                return _Closing(body, written)
            return body
        return real(host, port, held, **kwargs)
    monkeypatch.setattr(cli, "make_server", holding)

    def waiting(self, seconds):
        waits.append(self)
        with self._changed:                   # the handler cannot end the answer until serve waits
            release.set()
            return real_wait_idle(self, seconds)
    monkeypatch.setattr(cli.InFlight, "wait_idle", waiting)

    def on_return():
        at_return.append(written.is_set())
        release.set()

    def drive(client, log, returned):
        watch.append(log)
        job = submitted(client, "s1")
        client.until(job, lambda r: r["state"] == "done")
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        assert client.json("DELETE", f"/slices/{job}/file") == (200, {"job": job, "file": "deleted"})
        if not returned.wait(FAILSAFE_S):
            with waits[0]._changed:           # the backstop: wake serve so that the test can fail
                waits[0]._changed.notify_all()
            raise AssertionError("serve's wait did not end when the last answer ended")
    monkeypatch.setattr(jobs.JobPool, "start_sweeper", lambda self, *args, **kwargs: None)
    code, log, failure = serve_with(tmp_path, monkeypatch, drive, on_return)
    assert at_return == [True], "serve returned before the answer that drained it was written"
    assert failure is None, failure
    assert code == 0
    assert not [line for line in log.lines if line.get("event") == "slice_service_answers_cut"]


def test_the_answer_that_is_the_receipt_of_the_last_line_is_written_before_serve_returns(tmp_path, monkeypatch):
    # Review round 1 of item 19: the GET /log whose `after` reaches the last line ends the wait
    # for the gathering as soon as it is answered, before its answer is written. A serve that
    # returned then would cut that answer, and the front server would see a failed gathering.
    # Here the receipt's answer is held until serve starts its second wait for the answers
    # being written (the first is before slice_service_stopped) or has returned, whichever
    # comes first; as in the test of the DELETE above, it is released under the wait's lock,
    # so only the handler's wake-up ends the wait, whose bound is set far past FAILSAFE_S.
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", BoundTimer)
    monkeypatch.setattr(cli, "STOP_ANSWERS_S", 3600)
    written, release, at_return, waits = threading.Event(), threading.Event(), [], []
    real, real_wait_idle = cli.make_server, cli.InFlight.wait_idle

    def holding(host, port, app, **kwargs):
        def held(environ, start_response):
            body = app(environ, start_response)
            if environ["PATH_INFO"] != "/log":
                return body
            data = b"".join(body)
            getattr(body, "close", lambda: None)()
            answer = json.loads(data)
            if answer["stopping"] and not answer["lines"]:            # the receipt
                assert release.wait(FAILSAFE_S), "serve neither waited for the answer nor returned"
                return _Closing([data], written)
            return [data]
        return real(host, port, held, **kwargs)
    monkeypatch.setattr(cli, "make_server", holding)

    def waiting(self, seconds):
        waits.append(self)
        if len(waits) < 2:                    # the wait before slice_service_stopped
            return real_wait_idle(self, seconds)
        with self._changed:                   # the handler cannot end the answer until serve waits
            release.set()
            return real_wait_idle(self, seconds)
    monkeypatch.setattr(cli.InFlight, "wait_idle", waiting)

    def on_return():
        at_return.append(written.is_set())
        release.set()

    def drive(client, log, returned):
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped", how="drained"))
        assert BoundTimer.any_started.wait(FAILSAFE_S)          # it is waiting for its lines
        assert gather(client)[-1]["lines"] == []
        if not returned.wait(FAILSAFE_S):
            with waits[-1]._changed:          # the backstop: wake serve so that the test can fail
                waits[-1]._changed.notify_all()
            raise AssertionError("serve's wait did not end when the receipt's answer ended")
    code, log, failure = serve_with(tmp_path, monkeypatch, drive, on_return)
    assert at_return == [True], "serve returned before the receipt's answer was written"
    assert failure is None, failure
    assert code == 0
    assert BoundTimer.made[0].cancelled
    assert not [line for line in log.lines if line.get("event") in ("slice_service_answers_cut",
                                                                    "slice_service_lines_not_gathered")]


def test_an_answer_still_being_written_past_the_bound_is_cut_and_logged(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    monkeypatch.setattr(cli, "STOP_ANSWERS_S", 0)
    held, releases = threading.Event(), []
    real = cli.make_server

    def holding(host, port, app, **kwargs):
        def slow(environ, start_response):
            if environ["PATH_INFO"] == "/settings-table":
                held.set()
                releases[0].wait(FAILSAFE_S)        # until serve has returned
            return app(environ, start_response)
        return real(host, port, slow, **kwargs)
    monkeypatch.setattr(cli, "make_server", holding)

    asking = []

    def drive(client, log, returned):
        releases.append(returned)
        asking.append(threading.Thread(target=client.request, args=("GET", "/settings-table"), daemon=True))
        asking[0].start()
        assert held.wait(FAILSAFE_S)
        os.kill(os.getpid(), signal.SIGTERM)
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    # The held answer is written once serve has returned: wait for it within this test, or its
    # access line reaches werkzeug's logger during the next test (seen once in 40 runs on a busy
    # machine, as test_the_output_is_json_lines_only_with_no_access_lines failing).
    asking[0].join(FAILSAFE_S)
    assert not asking[0].is_alive(), "the held request never ended"
    assert failure is None, failure
    assert code == 0
    cut = log.wait_for(event("slice_service_answers_cut"))
    assert (cut["answering"], cut["waited_s"]) == (["GET /settings-table"], 0)


class _Closing:
    """An answer's body that, once written and closed, sets `written`, then closes the body."""

    def __init__(self, body, written):
        self._body, self._written = body, written

    def __iter__(self):
        return iter(self._body)

    def close(self):
        self._written.set()
        getattr(self._body, "close", lambda: None)()


def test_a_waiting_slice_job_ends_with_shutdown_at_the_stop(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "gate")
    seen = {}

    def drive(client, log, returned):
        running = submitted(client, "s1")
        client.until(running, lambda r: r.get("stage") == "slicing_mesh")
        waiting = client.json("POST", "/slices", dict(plate("s2"), plate_id="plate-2"))[1]["job"]
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        seen["waiting"] = client.json("GET", f"/slices/{waiting}")[1]
        open_gate(tmp_path / "work")
        client.until(running, lambda r: r["state"] == "done")
        client.request("DELETE", f"/slices/{running}/file")
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    assert (seen["waiting"]["state"], seen["waiting"]["cancel_reason"]) == ("cancelled", "shutdown")


def test_a_second_stop_ends_the_running_slice_with_shutdown_once_orca_is_gone(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "gate")
    seen = {}

    def drive(client, log, returned):
        job = submitted(client, "s1")
        client.until(job, lambda r: r.get("stage") == "slicing_mesh")
        seen["pid"] = int(next((tmp_path / "work").rglob("fake-orca.pid")).read_text())
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        os.kill(os.getpid(), signal.SIGTERM)
        seen["job"] = job
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    cancelled = [line for line in log.lines if line.get("job") == seen["job"] and line.get("state") == "cancelled"]
    assert [line["cancel_reason"] for line in cancelled] == ["shutdown"]
    try:
        os.kill(seen["pid"], 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive                              # Orca was gone before serve returned
    assert log.lines[-1]["how"] == "second_stop" and log.lines[-1]["files_lost"] == []


def test_a_second_stop_while_a_sliced_file_is_uncollected_exits_at_once(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    seen = {}

    def drive(client, log, returned):
        job = submitted(client, "s1")
        client.until(job, lambda r: r["state"] == "done")
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        seen["still_serving"] = client.json("GET", f"/slices/{job}")[1]["state"] == "done" and not returned.is_set()
        os.kill(os.getpid(), signal.SIGTERM)
        seen["job"] = job
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0 and seen["still_serving"]
    assert log.lines[-1]["how"] == "second_stop" and log.lines[-1]["files_lost"] == [seen["job"]]


class Kept(logging.Handler):
    """A handler already on werkzeug's logger, as werkzeug's own coloured one is once any
    server of this process has logged a request: it keeps what reaches it."""

    def __init__(self):
        super().__init__()
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


def test_the_output_is_json_lines_only_with_no_access_lines(tmp_path, monkeypatch):
    # Found by the final review: werkzeug wrote an access line for every request, POST ones
    # wrapped in terminal colour codes, among the JSON lines. Its access lines are dropped and
    # its other messages (a failure inside the web server itself) become JSON lines.
    install_fake_orca(tmp_path, monkeypatch, "ok")
    werkzeug, kept = logging.getLogger("werkzeug"), Kept()
    werkzeug.addHandler(kept)
    before = (list(werkzeug.handlers), werkzeug.propagate)
    seen = {}

    def drive(client, log, returned):
        job = submitted(client, "s1")
        client.until(job, lambda r: r["state"] == "done")
        seen["missing"] = client.request("GET", "/nothing")[0]
        logging.getLogger("werkzeug").error("Error on request:\nTraceback (most recent call last): " + "x" * 3000)
        log.wait_for(event("http_server_message"))
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopping", stop=1))
        os.kill(os.getpid(), signal.SIGTERM)
    try:
        code, log, failure = serve_with(tmp_path, monkeypatch, drive)
        after = (list(werkzeug.handlers), werkzeug.propagate)
    finally:
        werkzeug.removeHandler(kept)
    assert failure is None, failure
    assert code == 0 and seen["missing"] == 404
    # The access line is gone, but the refusal leaves a line of its own (found by the
    # fixes' review: a path not offered left no trace at all).
    assert [(l["path"], l["http_status"]) for l in log.lines if l["event"] == "slice_http_refused"] == \
        [("/nothing", 404)]
    assert log.raw and all(line.startswith("{") for line in log.raw), [l for l in log.raw if not l.startswith("{")]
    assert not any("HTTP/1.1" in line or "\x1b[" in line for line in log.raw)
    assert kept.messages == []                    # nothing went to werkzeug's own handlers while serving
    assert after == before                        # and they are back once serve returns
    message = next(line for line in log.lines if line["event"] == "http_server_message")
    assert message["level"] == "error" and message["message"].startswith("Error on request:\nTraceback")
    assert len(message["message"]) == cli.HTTP_SERVER_MESSAGE_CHARS


# -- The Sentry sender's one flush at the stop (the plan's unit C1) --------------------------

def test_one_flush_of_at_most_a_second_follows_the_stopped_line(tmp_path, monkeypatch):
    from penguin_slice import sentry
    order, real_write = [], LogWatch.write

    def write(self, text):
        order.extend(json.loads(line)["event"] for line in text.splitlines() if line.startswith("{"))
        return real_write(self, text)
    monkeypatch.setattr(LogWatch, "write", write)
    monkeypatch.setattr(sentry, "flush", lambda seconds: order.append(("flush", seconds)))

    def drive(client, log, returned):
        log.wait_for(event("slice_service_started"))
        os.kill(os.getpid(), signal.SIGTERM)
    code, _log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    flushes = [entry for entry in order if isinstance(entry, tuple)]
    assert flushes == [("flush", sentry.SENTRY_FLUSH_S)] and sentry.SENTRY_FLUSH_S == 1.0
    assert order[order.index(flushes[0]) - 1] == "slice_service_stopped"      # straight after the stopped line
    record = json.loads((tmp_path / "work" / "sentry" / "running.json").read_text())
    assert record["stopped_at"] is not None              # the record of running says it stopped


def test_a_second_stop_while_waiting_for_the_lines_to_be_gathered_flushes_once_more(tmp_path, monkeypatch):
    from penguin_slice import sentry
    BoundTimer.reset()
    monkeypatch.setattr(cli, "TIMER", BoundTimer)               # the gathering's bound never passes
    flushes = []
    monkeypatch.setattr(sentry, "flush", flushes.append)

    def drive(client, log, returned):
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped", how="drained"))
        assert BoundTimer.any_started.wait(FAILSAFE_S)          # waiting for its lines
        os.kill(os.getpid(), signal.SIGTERM)
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0 and log.lines[-1]["how"] == "second_stop"
    assert flushes == [sentry.SENTRY_FLUSH_S] * 2               # after each stopped line


def test_with_the_stops_own_bound_the_flush_is_taken_out_of_the_end_of_the_stop(monkeypatch):
    # STOP_END_S (8 s) holds the wait for Orca, the answers and the flush together: the
    # shutdown is given 7 s, the answers what is left less the flush's second, the flush the rest.
    from test_cli import FakePool, _stopped_queue
    readings = iter([100.0, 101.0, 106.5])
    monkeypatch.setattr(cli, "MONOTONIC", lambda: next(readings))
    monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)
    within, given, flushed, logs = [], [], [], []
    real_within = cli._within
    monkeypatch.setattr(cli, "_within", lambda action, seconds: within.append(seconds) or real_within(action, seconds))
    cli.run_until_stopped(FakePool(), _stopped_queue(), logs.append, before_stopped=given.append, stop_bound_s=20,
                          flush=flushed.append)
    assert within == [cli.STOP_END_S - 1] == [7]
    assert given == [6.0] and flushed == [1.0]
    assert logs[-1]["event"] == "slice_service_stopped"
