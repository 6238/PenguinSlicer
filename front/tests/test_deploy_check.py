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
from front_fakes import START, FakeClock
from front_helpers import VERSION, environ, nobody_listens
from penguin_front import deploy_check
from penguin_front.buckets import FolderBucket

COMMIT = VERSION.rsplit("-", 1)[1]
#: The slice service's version: of another commit, as after a release that changed one
#: service only.
SLICE_VERSION = "20261120T080000Z-5e6f7a8"
SLICE_COMMIT = "5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f"
#: The front server's version built before the deploy began: the front service untouched.
OLD_VERSION = "20261120T090000Z-" + COMMIT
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
    standin.log_line("slice_service_started", host="::", port=8640, version=SLICE_VERSION)

    def ready(server):
        servers.append(server)
        listening.set()

    # Its public address https, as hosted, so that the defences against requests from other
    # sites are on (signing in's rule: hosted only); over plain HTTP on loopback all the same.
    port = int(nobody_listens().rsplit(":", 1)[1])
    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", str(port)]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="3", PENGUIN_VERSION=VERSION,
                        PENGUIN_SLICE_URL=standin.url,
                        PENGUIN_BASE_URL=f"https://127.0.0.1:{port}"),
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
        url = f"http://127.0.0.1:{int(servers[0].effective_port)}"
        # Railway's health check, after which the front server claims its background work.
        assert httpx.get(f"{url}/health").status_code == 200
        app.extensions["penguin_front"]["gatherer"].loop.wait_for_runs(1)
        status, report, _err = check(
            ["--url", url, "--expect", COMMIT, "--since", SINCE, "--expect-slice", SLICE_COMMIT,
             "--folder", str(tmp_path / "log"), "--wait-s", "600", "--round-s", "60"],
            clock=clock, wait=a_minute_passes)
    finally:
        server_module.stop_server(servers[0])
        thread.join(10)
    assert result == [0]
    assert status == 0, report
    assert [line.split(":")[0] for line in report[:-1]] == [
        "ok    health", "ok    page", "ok    file", "ok    file", "ok    mark",
        "ok    signed-out", "ok    log"]
    assert report[-1] == f"The hosted service at {url} is healthy."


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


def log_file(folder, lines, *, stored_at=START, name="2026/11/27/221500-0a1b2c3d.jsonl"):
    """A log file of `lines`, each given its time in turn unless it has one, stored by the
    bucket at `stored_at`."""
    stamped = [{"time": f"2026-11-27T22:14:{10 + n:02d}.000Z", **line}
               for n, line in enumerate(lines)]
    FolderBucket(folder, FakeClock(stored_at)).put(
        name, "\n".join(map(json.dumps, stamped)).encode() or b"\n")
    return folder


FRONT_START = {"component": "front", "event": "start", "version": VERSION}
SLICE_START = {"component": "slice", "event": "slice_service_started",
               "version": SLICE_VERSION}
SLICE_LOAD = {"component": "slice", "event": "slice_service_load", "version": SLICE_VERSION}


@pytest.fixture
def logged(tmp_path):
    """A log folder holding the front server's start line of VERSION and the slice service's
    start line of SLICE_VERSION."""
    return log_file(tmp_path / "log", [FRONT_START, SLICE_START])


def args(folder, *more):
    return ["--url", "https://penguinslicer.example", "--expect", COMMIT,
            "--expect-slice", SLICE_COMMIT, "--since", SINCE, "--folder", str(folder),
            "--wait-s", "0", *more]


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
    status, report, _err = check(args(logged), clock=clock, client=answers())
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


FRONT_MISSING = "the front server's start line of the version expected"
SLICE_MISSING = "a line of the slice service of the version expected"
OTHER = "20261127T221405Z-9999999"


@pytest.mark.parametrize("lines, stored_at, said", [
    ([], START, FRONT_MISSING),
    ([], START, SLICE_MISSING),
    ([{**FRONT_START, "version": OTHER}, SLICE_START], START, FRONT_MISSING),
    # The front server's line under the slice service's name, or with no version.
    ([{**FRONT_START, "component": "slice"}, SLICE_START], START, FRONT_MISSING),
    ([{**FRONT_START, "version": None}, SLICE_START], START, FRONT_MISSING),
    ([FRONT_START, {**SLICE_START, "version": OTHER}], START, SLICE_MISSING),
    # One machine's slice service writes no version: it is never the one expected.
    ([FRONT_START, {**SLICE_START, "version": None}], START, SLICE_MISSING),
    ([FRONT_START, {**SLICE_LOAD, "version": OTHER}], START, SLICE_MISSING),
    # A slice service's line of its version, but neither its start nor its minute.
    ([FRONT_START, {**SLICE_START, "event": "slice_ended"}], START, SLICE_MISSING),
    # Its once-a-minute line in a file the bucket stored more than five minutes ago.
    ([FRONT_START, SLICE_LOAD], START - deploy_check.SLICE_RECENT_S - 1, SLICE_MISSING),
    ([FRONT_START, SLICE_START], START, None)])
def test_a_log_without_the_lines_fails_naming_what_is_missing(tmp_path, clock, lines,
                                                              stored_at, said):
    folder = log_file(tmp_path / "log", lines, stored_at=stored_at)
    status, report, _err = check(args(folder, "--wait-s", "20", "--round-s", "10"),
                                 clock=clock, client=answers(), wait=lambda s: None)
    if said is None:
        assert status == 0, report
        return
    assert status == 1 and log_step(report).startswith("FAIL  log: not in the log bucket since ")
    assert said in log_step(report)


def test_a_slice_service_not_deployed_just_now_shows_by_its_recent_minute_line(tmp_path,
                                                                               clock):
    # Its start was long before the deploy began; its once-a-minute line, of its version,
    # is in a file the bucket stored a moment ago by its own clock.
    folder = log_file(tmp_path / "log", [FRONT_START, SLICE_LOAD],
                      stored_at=START - deploy_check.SLICE_RECENT_S + 1)
    status, report, _err = check(args(folder), clock=clock, client=answers())
    assert status == 0, report
    assert "the slice service's slice_service_load at " in log_step(report)


def test_a_slice_start_written_before_the_deploy_began_does_not_count(tmp_path, clock):
    folder = log_file(tmp_path / "log", [FRONT_START, {**SLICE_START,
                                                       "time": "2026-11-27T22:12:00.000Z"}])
    status, report, _err = check(args(folder), clock=clock, client=answers())
    assert status == 1 and SLICE_MISSING in log_step(report)


def test_a_front_start_written_before_the_deploy_began_does_not_count(tmp_path, clock):
    # A second deploy of one commit within five minutes: the first deploy's start line, of the
    # version expected, is newer than the five minutes the log is read back for, but older
    # than the second deploy's beginning.
    folder = log_file(tmp_path / "log", [{**FRONT_START, "time": "2026-11-27T22:12:00.000Z"},
                                         SLICE_START])
    status, report, _err = check(args(folder), clock=clock, client=answers())
    assert status == 1 and FRONT_MISSING in log_step(report)


def test_a_front_service_not_deployed_just_now_needs_no_start_line(tmp_path, clock):
    # Its version on the health route was built before the deploy began: the release changed
    # the slice service only, and the front server's start is long past.
    folder = log_file(tmp_path / "log", [SLICE_START])
    old = answers(**{"/health": (200, {"version": OLD_VERSION},
                                 {"X-PenguinSlicer-Version": OLD_VERSION})})
    status, report, _err = check(args(folder), clock=clock, client=old)
    assert status == 0, report
    assert "the front service not deployed since then" in log_step(report)
    # The same front server answering a version built since the deploy began needs its line.
    status, report, _err = check(args(folder), clock=clock, client=answers())
    assert status == 1 and FRONT_MISSING in log_step(report)


def test_a_front_service_whose_health_fails_still_needs_its_start_line(tmp_path, clock):
    folder = log_file(tmp_path / "log", [SLICE_START])
    status, report, _err = check(args(folder), clock=clock,
                                 client=answers(**{"/health": (503, "not yet", {})}))
    assert status == 1 and FRONT_MISSING in log_step(report)


def test_lines_written_before_the_deploy_began_do_not_count(logged, clock):
    given = args(logged)
    given[given.index("--since") + 1] = "2026-11-27T22:16:00Z"
    status, report, _err = check(given, clock=clock, client=answers())
    assert status == 1 and log_step(report).startswith("FAIL  log")


def test_a_log_bucket_that_cannot_be_read_fails_the_log_step(tmp_path, clock):
    blocker = tmp_path / "not-a-folder"
    blocker.write_bytes(b"")
    status, report, _err = check(args(blocker), clock=clock, client=answers())
    assert status == 1 and "which could not be read" in log_step(report)


@pytest.mark.parametrize("bad, said", [
    (["--expect", "main"], "--expect 'main' is neither a version nor a commit"),
    (["--expect-slice", "abc"], "--expect-slice 'abc' is neither a version nor a commit"),
    (["--url", "penguinslicer.example"], "is not an http or https address"),
    (["--since", "yesterday"], "is not a date")])
def test_an_argument_of_the_wrong_form_is_status_2(logged, clock, bad, said):
    given = args(logged)
    given[given.index(bad[0]) + 1] = bad[1]
    status, report, err = check(given, clock=clock, client=answers())
    assert status == 2 and report == [] and said in err


def test_without_a_folder_it_reads_with_the_log_readers_credential(clock):
    status, report, err = check(["--url", "https://a.example", "--expect", COMMIT,
                                 "--expect-slice", SLICE_COMMIT],
                                clock=clock, client=answers())
    assert status == 2 and "PENGUIN_LOG_READER_ENDPOINT is not set" in err
    # Both commits are needed: a release may leave either service as it was.
    assert check(["--url", "https://a.example", "--expect", COMMIT, "--folder", "x"],
                 clock=clock)[0] == 2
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
