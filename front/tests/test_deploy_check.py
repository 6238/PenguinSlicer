"""The check that runs after each deploy (penguin_front/deploy_check.py): against a local front
server on the folder form, as the hosted one is checked; and each failure it must report,
against answers a test chooses."""

import io
import json
import threading
from datetime import datetime, timezone

import httpx
import pytest

import relay_fake
from front_fakes import START
from front_helpers import VERSION, environ
from penguin_front import deploy_check
from penguin_front.buckets import FolderBucket

COMMIT = VERSION.rsplit("-", 1)[1]
#: httpx's client, kept before any test replaces it.
CLIENT = httpx.Client
SINCE = datetime.fromtimestamp(START - 60, timezone.utc).isoformat()


def check(args, *, clock, client=None, wait=None, environ_=None):
    out, err = io.StringIO(), io.StringIO()
    status = deploy_check.main(args, environ=environ_ or {}, stdout=out, stderr=err,
                               clock=clock, client=client, wait=wait)
    return status, out.getvalue().splitlines(), err.getvalue()


# Against the local front server, on the folder form.

def test_the_check_of_a_local_front_server_on_the_folder_form(tmp_path, clock, monkeypatch,
                                                              standin):
    import penguin_front.server as server_module
    from penguin_front.__main__ import parse_args

    built, listening, servers, result = [], threading.Event(), [], []
    real_build = server_module.build

    def keep(*args, **kwargs):
        built.append(real_build(*args, **kwargs))
        return built[-1]

    monkeypatch.setattr(server_module, "build", keep)
    standin.log_line("slice_service_started", host="::", port=8640, version=VERSION)

    def ready(server):
        servers.append(server)
        listening.set()

    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", "0"]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="3", PENGUIN_VERSION=VERSION,
                        PENGUIN_SLICE_URL=standin.url),
        stdout=io.StringIO(), stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_fake)))
    thread.start()
    assert listening.wait(10)
    app, log = built[0]
    flushed = threading.Event()
    log.on_flush = flushed.set

    def a_minute_passes(_seconds):
        # The front server writes the log folder once a minute on its clock.
        flushed.clear()
        clock.advance(60)
        assert flushed.wait(10)

    try:
        app.extensions["penguin_front"]["gatherer"].loop.wait_for_runs(1)
        url = f"http://127.0.0.1:{int(servers[0].effective_port)}"
        status, report, _err = check(
            ["--url", url, "--expect", COMMIT, "--since", SINCE, "--slice",
             "--folder", str(tmp_path / "log"), "--wait-s", "600", "--round-s", "60"],
            clock=clock, wait=a_minute_passes)
        # Whether this front server refuses a changing request without the wizard's mark
        # (the defences against requests from other sites are another item of phase 3).
        refused = app.test_client().post("/api/parts?units=mm", data=b"x",
                                         headers={"Origin": deploy_check.ELSEWHERE})
        marked = refused.status_code == 403
    finally:
        server_module.stop_server(servers[0])
        thread.join(10)
    assert result == [0]
    steps = {line.split(":")[0]: line for line in report[:-1]}
    for step in ("ok    health", "ok    page", "ok    signed-out", "ok    log"):
        assert step in steps, report
    assert [line for line in report if line.startswith("ok    file")] and not [
        line for line in report if line.startswith("FAIL  file")]
    assert ("ok    mark" in steps) is marked and ("FAIL  mark" in steps) is not marked
    assert status == (0 if marked else 1)
    assert report[-1].startswith("The hosted service at http://127.0.0.1:")


# Each failure, against answers the test chooses.

def answers(**overrides):
    """A client whose answers are those of a healthy front server of VERSION, but for the
    paths given: `path: (status, json or text, headers)`."""
    def handle(request):
        path = request.url.path
        if path in overrides:
            status, body, headers = overrides[path]
        elif path == "/health":
            status, body, headers = 200, {"version": VERSION}, {}
        elif path == "/":
            status, body, headers = 302, "", {"Location": "/signin?return=%2F"}
        elif path == "/connector.py":
            status, body, headers = 200, f'ADDRESS = "{request.url.scheme}://{request.url.host}"', {}
        elif path == "/api/parts":
            status, body, headers = 403, {"code": "front.not_from_wizard"}, {}
        else:
            status, body, headers = 401, {"code": "front.not_signed_in"}, {}
        headers = {"X-PenguinSlicer-Version": VERSION, **headers}
        if isinstance(body, (dict, list)):
            return httpx.Response(status, json=body, headers=headers)
        return httpx.Response(status, text=body, headers=headers)

    return CLIENT(transport=httpx.MockTransport(handle), follow_redirects=False)


def log_step(report):
    [line] = [line for line in report if line.split(":")[0].endswith(" log")]
    return line


@pytest.fixture
def logged(tmp_path, clock):
    """A log folder holding the front server's start line of VERSION and its
    slice_log_resumed after it, and the slice service's start line."""
    folder = tmp_path / "log"
    lines = [{"time": "2026-11-27T22:14:06.000Z", "component": "front", "event": "start",
              "version": VERSION},
             {"time": "2026-11-27T22:14:07.000Z", "component": "front",
              "event": "slice_log_resumed"},
             {"time": "2026-11-27T22:14:01.000Z", "component": "slice",
              "event": "slice_service_started"}]
    FolderBucket(folder, clock).put("2026/11/27/221500-0a1b2c3d.jsonl",
                                    "\n".join(map(json.dumps, lines)).encode())
    return folder


def args(folder, *more):
    return ["--url", "https://penguinslicer.example", "--expect", COMMIT, "--since", SINCE,
            "--folder", str(folder), "--wait-s", "0", *more]


def test_every_request_carries_the_checks_own_user_agent(logged, clock):
    # Cloudflare refuses a script's default user agent (403, error 1010).
    agents = []

    def handle(request):
        agents.append(request.headers.get("User-Agent"))
        return httpx.Response(503)

    check(args(logged), clock=clock,
          client=CLIENT(transport=httpx.MockTransport(handle)))
    assert len(agents) == 6 and set(agents) == {"penguinslicer-check-deploy/1"}


def test_a_healthy_service_is_status_0_with_every_step_ok(logged, clock):
    status, report, _err = check(args(logged, "--slice"), clock=clock, client=answers())
    assert status == 0 and all(line.startswith("ok") for line in report[:-1])
    assert len(report) == 8 and report[-1] == (
        "The hosted service at https://penguinslicer.example is healthy.")


@pytest.mark.parametrize("expect", [COMMIT, VERSION])
def test_a_version_of_another_form_is_never_the_one_expected(expect):
    check_ = deploy_check.Check("https://a.example", expect, io.StringIO(), None)
    assert check_.expected(VERSION)
    for other in (None, 7, "", "1a2b3c4", "20261127T221405Z-9999999", VERSION + "x"):
        assert not check_.expected(other)


def test_a_whole_version_may_be_expected(logged, clock):
    assert check(args(logged)[:3] + [VERSION] + args(logged)[4:], clock=clock,
                 client=answers())[0] == 0


@pytest.mark.parametrize("overrides, step", [
    ({"/health": (200, {"version": "20261127T221405Z-9999999"}, {})}, "health"),
    ({"/health": (503, "not yet", {})}, "health"),
    ({"/health": (200, {"version": VERSION}, {"X-PenguinSlicer-Version": "x"})}, "health"),
    ({"/": (200, "<html>", {})}, "page"),
    ({"/": (302, "", {"Location": "https://cad.onshape.com/oauth"})}, "page"),
    ({"/assets/panel.js": (200, "code", {})}, "file"),
    ({"/connector.py": (200, 'ADDRESS = "http://127.0.0.1:8600"', {})}, "file"),
    ({"/connector.py": (404, {"code": "front.no_such_request"}, {})}, "file"),
    ({"/api/parts": (401, {"code": "front.not_signed_in"}, {})}, "mark"),
    ({"/api/parts": (502, "<html>bad gateway", {})}, "mark"),
    ({"/api/me": (500, {"code": "front.unexpected"}, {})}, "signed-out"),
    ({"/api/me": (200, ["not", "a", "report"], {})}, "signed-out")])
def test_each_step_that_fails_is_said_and_the_status_is_1(logged, clock, overrides, step):
    status, report, _err = check(args(logged), clock=clock, client=answers(**overrides))
    assert status == 1 and f"FAIL  {step}" in {line.split(":")[0] for line in report}
    assert report[-1].endswith(f"is not healthy: {step} failed.")


def test_a_service_that_does_not_answer_fails_each_step_it_asks(logged, clock):
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    client = httpx.Client(transport=httpx.MockTransport(refuse))
    status, report, _err = check(args(logged), clock=clock, client=client)
    assert status == 1
    assert sum(line.startswith("FAIL") and "had no answer: ConnectError" in line
               for line in report) == 6


def test_the_log_read_again_until_the_lines_arrive(tmp_path, clock, logged):
    empty = tmp_path / "empty"
    waits = []

    def wait(seconds):
        waits.append(seconds)
        if len(waits) == 2:      # the front server's minute: its file arrives
            (empty / "2026" / "11").mkdir(parents=True)
            (logged / "2026" / "11" / "27").rename(empty / "2026" / "11" / "27")

    status, report, _err = check(args(empty, "--wait-s", "30", "--round-s", "10"),
                                 clock=clock, client=answers(), wait=wait)
    assert status == 0 and waits == [10, 10] and log_step(report).startswith("ok    log: ")


@pytest.mark.parametrize("lines, said", [
    ([], "the front server's start line of the version expected"),
    ([{"component": "front", "event": "start", "version": "20261127T221405Z-9999999"}],
     "the front server's start line of the version expected"),
    ([{"component": "front", "event": "start", "version": VERSION}],
     "the front server's slice_log_resumed line after its start"),
    ([{"component": "front", "event": "slice_log_resumed"},
      {"component": "front", "event": "start", "version": VERSION}],
     "the front server's slice_log_resumed line after its start"),
    ([{"component": "front", "event": "start", "version": VERSION},
      {"component": "front", "event": "slice_log_resumed"},
      {"component": "slice", "event": "slice_service_started", "version": "20261127T221405Z-9999999"}],
     "the slice service's slice_service_started line")])
def test_a_log_without_the_lines_fails_naming_what_is_missing(tmp_path, clock, lines, said):
    folder = tmp_path / "log"
    stamped = [dict(line, time=f"2026-11-27T22:14:{10 + n:02d}.000Z")
               for n, line in enumerate(lines)]
    FolderBucket(folder, clock).put("2026/11/27/221500-0a1b2c3d.jsonl",
                                    "\n".join(map(json.dumps, stamped)).encode() or b"\n")
    status, report, _err = check(args(folder, "--slice", "--wait-s", "20", "--round-s", "10"),
                                 clock=clock, client=answers(), wait=lambda s: None)
    assert status == 1 and log_step(report).startswith("FAIL  log: not in the log bucket since ")
    assert said in log_step(report)


def test_lines_written_before_the_deploy_began_do_not_count(logged, clock):
    status, report, _err = check(args(logged)[:5] + ["2026-11-27T22:16:00Z"] + args(logged)[6:],
                                 clock=clock, client=answers())
    assert status == 1 and log_step(report).startswith("FAIL  log")


def test_a_log_bucket_that_cannot_be_read_fails_the_log_step(tmp_path, clock):
    blocker = tmp_path / "not-a-folder"
    blocker.write_bytes(b"")
    status, report, _err = check(args(blocker), clock=clock, client=answers())
    assert status == 1 and "which could not be read" in log_step(report)


@pytest.mark.parametrize("bad, said", [
    (["--expect", "main"], "is neither a version nor a commit"),
    (["--url", "penguinslicer.example"], "is not an http or https address"),
    (["--since", "yesterday"], "is not a date")])
def test_an_argument_of_the_wrong_form_is_status_2(logged, clock, bad, said):
    given = args(logged)
    given[given.index(bad[0]) + 1] = bad[1]
    status, report, err = check(given, clock=clock, client=answers())
    assert status == 2 and report == [] and said in err


def test_without_a_folder_it_reads_with_the_log_readers_credential(clock):
    status, report, err = check(["--url", "https://a.example", "--expect", COMMIT],
                                clock=clock, client=answers())
    assert status == 2 and "PENGUIN_LOG_READER_ENDPOINT is not set" in err
    assert check(["--url", "x"], clock=clock)[0] == 2 and check(["--help"], clock=clock)[0] == 0


def test_the_front_servers_command_runs_it_with_its_own_client(logged, clock, monkeypatch):
    from penguin_front.__main__ import main

    made = []
    real = httpx.Client

    def client(**kwargs):
        made.append(kwargs)
        return answers()

    monkeypatch.setattr(deploy_check.httpx, "Client", client)
    out = io.StringIO()
    assert main(["check-deploy", *args(logged)], environ={}, stdout=out,
                stderr=io.StringIO(), clock=clock) == 0
    assert made == [{"follow_redirects": False, "timeout": deploy_check.REQUEST_TIMEOUT_S}]
    assert real is not client


def test_the_default_wait_is_the_clocks(logged, clock, tmp_path):
    clock.advance(0)
    sleeps = []

    class Clock:
        def now(self):
            return clock.now()

        def sleep(self, seconds, stop=None):
            sleeps.append(seconds)

    status, _report, _err = check(args(tmp_path / "none", "--wait-s", "10", "--round-s", "10"),
                                  clock=Clock(), client=answers())
    assert status == 1 and sleeps == [10]
