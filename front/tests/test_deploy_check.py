"""The check that runs after each deploy (penguin_front/deploy_check.py): against a local front
server, as the hosted one is checked; and each failure it must report, against answers a test
chooses. It reads no bucket and holds no credential: the front server's report of its joints
(`GET /health/joints`) says what the check needs, on the front server's own clock."""

import io
import threading

import httpx
import pytest

import relay_fake
from front_helpers import VERSION, a_free_port, environ
from penguin_front import deploy_check, docs
from penguin_front.pages import CSP_HOSTED, CSP_ONE_MACHINE

#: The Connect page as far as the check reads it: its one button.
CONNECT_PAGE = '<html><body><p><button id="connect" type="button">Connect</button></p>'
#: The documentation's contents page as far as the check reads it: its stylesheet's address.
DOCS_ASSET = "/docs/assets/docs.0123456789ab.css"
DOCS_PAGE = f'<!DOCTYPE html><link rel="stylesheet" href="{DOCS_ASSET}"><main class="docs">'
YEAR = "public, max-age=31536000, immutable"

COMMIT = VERSION.rsplit("-", 1)[1]
#: The slice service's version: of another commit, as after a release that changed one
#: service only.
SLICE_VERSION = "20261120T080000Z-5e6f7a8"
SLICE_COMMIT = "5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f"
#: httpx's client, kept before any test replaces it.
CLIENT = httpx.Client


def check(args, *, clock, client=None, wait=None, environ_=None):
    out, err = io.StringIO(), io.StringIO()
    status = deploy_check.main(args, environ=environ_ or {}, stdout=out, stderr=err,
                               clock=clock, client=client, wait=wait)
    return status, out.getvalue().splitlines(), err.getvalue()


# Against the local front server.

def test_the_check_of_a_local_front_server(tmp_path, clock, monkeypatch, standin):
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
    port = a_free_port()
    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", str(port)]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="3", PENGUIN_VERSION=VERSION,
                        PENGUIN_SLICE_URL=standin.url,
                        PENGUIN_BASE_URL=f"https://127.0.0.1:{port}"),
        stdout=io.StringIO(), stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_fake)))
    thread.start()
    assert listening.wait()
    app, _log = built[0]
    gatherer = app.extensions["penguin_front"]["gatherer"]

    def a_round_passes(_seconds):
        # The gathering's round, on the front server's clock: the slice service is heard.
        runs = gatherer.loop.runs
        clock.advance(deploy_check.GATHERED_RECENT_S / 4)
        gatherer.loop.wait_for_runs(runs + 1)

    try:
        url = f"http://127.0.0.1:{int(servers[0].effective_port)}"
        # Railway's health check, after which the front server claims its background work.
        assert httpx.get(f"{url}/health").status_code == 200
        app.extensions["penguin_front"]["gatherer"].loop.wait_for_runs(1)
        status, report, _err = check(
            ["--url", url, "--expect", COMMIT, "--expect-slice", SLICE_COMMIT,
             "--wait-s", "600", "--round-s", "15"], clock=clock, wait=a_round_passes)
    finally:
        server_module.stop_server(servers[0])
        thread.join()
    assert result == [0]
    assert status == 0, report
    # Hosted on folders, the front server runs reduced, and the report says so first.
    assert report[0].startswith("WARNING  reduced: the buckets are on the container's own disk")
    report = report[1:]
    assert [line.split(":")[0] for line in report[:-1]] == [
        "ok    health", "ok    page", "ok    landing", "ok    file", "ok    file", "ok    onshape",
        "ok    onshape", "ok    mark",
        "ok    signed-out", "ok    docs", "ok    joints"]
    # The local front server's own contents page and its stylesheet, as rendered.
    assert "GET /docs answered 200 under the page policy; GET /docs/assets/docs." in report[-3]
    assert f"the slice service's {SLICE_VERSION} heard" in report[-2]
    assert report[-1] == f"The hosted service at {url} is healthy."


# Each failure, against answers the test chooses.

NOW = "2026-12-06T02:01:10.000Z"


def joints(**overrides):
    """A healthy front server's report of its joints, started 30 s ago, but for `overrides`
    (a key of a bucket or the slice service given as `state_bucket__last_write_ok`)."""
    report = {"version": VERSION, "reduced": [], "now": NOW,
              "started_at": "2026-12-06T02:00:40.000Z",
              "background_work": True,
              "state_bucket": {"last_write_ok": True, "last_write_at": "2026-12-06T02:01:05.000Z",
                               "last_answered_write_at": "2026-12-06T02:01:05.000Z"},
              "log_bucket": {"last_write_ok": None, "last_write_at": None,
                             "last_answered_write_at": None},
              "slice_service": {"version": SLICE_VERSION,
                                "heard_at": "2026-12-06T02:01:05.000Z"},
              "slice_log_gathered_at": "2026-12-06T02:01:05.000Z",
              "log_file_written_at": None}
    for key, value in overrides.items():
        if "__" in key:
            outer, inner = key.split("__")
            report[outer] = dict(report[outer], **{inner: value})
        else:
            report[key] = value
    return report


LANDING_PAGE = '<nav class="site-bar"></nav><a class="button primary" href="/app">Log in</a>'


def answers(report=None, **overrides):
    """A client whose answers are those of a healthy front server of VERSION, but for the
    paths given: `path: (status, json or text, headers)`; the report of the joints is
    `report` (a healthy one unless given, or a list of them, one an asking)."""
    reports = report if isinstance(report, list) else [report or joints()]

    def handle(request):
        path = request.url.path
        if path == "/" and request.url.query:
            path += "?" + request.url.query.decode()
        if path in overrides:
            status, body, headers = overrides[path]
        elif path == "/?in=onshape":
            status, body, headers = 200, CONNECT_PAGE, {"Content-Security-Policy": CSP_HOSTED}
        elif path in ("/open/connect.js", "/open/window-end.js"):
            status, body, headers = 200, "export {};", {}
        elif path == "/docs":
            status, body, headers = 200, DOCS_PAGE, {"Content-Security-Policy": docs.CSP,
                                                     "Cache-Control": "no-cache"}
        elif path == DOCS_ASSET:
            status, body, headers = 200, "a {}", {"Cache-Control": YEAR}
        elif path == "/health/joints":
            status, body, headers = 200, reports.pop(0) if len(reports) > 1 else reports[0], {}
        elif path == "/health":
            status, body, headers = 200, {"version": VERSION}, {}
        elif path == "/":
            status, body, headers = 200, LANDING_PAGE, {}
        elif path == "/app":
            status, body, headers = 302, "", {"Location": "/signin?return=%2Fapp"}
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


def joints_step(report):
    [line] = [line for line in report if line.split(":")[0].endswith(" joints")]
    return line


def args(*more):
    return ["--url", "https://penguinslicer.example", "--expect", COMMIT,
            "--expect-slice", SLICE_COMMIT, "--wait-s", "0", *more]


def test_every_request_carries_the_checks_own_user_agent(clock):
    # Cloudflare refuses a script's default user agent (403, error 1010).
    agents = []

    def handle(request):
        agents.append(request.headers.get("User-Agent"))
        return httpx.Response(503)

    check(args(), clock=clock, client=CLIENT(transport=httpx.MockTransport(handle)))
    assert len(agents) == 13 and set(agents) == {"penguinslicer-check-deploy/1"}


def test_a_healthy_service_is_status_0_with_every_step_ok(clock):
    status, report, _err = check(args(), clock=clock, client=answers())
    assert status == 0 and all(line.startswith("ok") for line in report[:-1])
    assert len(report) == 12 and report[-1] == (
        "The hosted service at https://penguinslicer.example is healthy.")
    assert "not yet due" not in report[-2] and "started 30 s ago" in report[-2]
    assert report[-3] == (f"ok    docs: GET /docs answered 200 under the page policy; "
                          f"GET {DOCS_ASSET} answered 200 with a year's cache")


@pytest.mark.parametrize("expect", [COMMIT, VERSION])
def test_a_version_of_another_form_is_never_the_one_expected(expect):
    check_ = deploy_check.Check("https://a.example", expect, io.StringIO(), None)
    assert check_.expected(VERSION)
    for other in (None, 7, "", "1a2b3c4", "20261127T221405Z-9999999", VERSION + "x"):
        assert not check_.expected(other)


def test_a_whole_version_may_be_expected(clock):
    given = args()
    given[given.index("--expect") + 1] = VERSION
    assert check(given, clock=clock, client=answers())[0] == 0


@pytest.mark.parametrize("overrides, step", [
    ({"/health": (200, {"version": "20261127T221405Z-9999999"}, {})}, "health"),
    ({"/health": (503, "not yet", {})}, "health"),
    ({"/health": (200, {"version": VERSION}, {"X-PenguinSlicer-Version": "x"})}, "health"),
    ({"/app": (200, "<html>", {})}, "page"),
    ({"/": (302, "", {"Location": "/signin?return=%2F"})}, "landing"),
    ({"/": (200, "<html>", {})}, "landing"),
    ({"/app": (302, "", {"Location": "https://cad.onshape.com/oauth"})}, "page"),
    ({"/assets/panel.js": (200, "code", {})}, "file"),
    ({"/connector.py": (200, 'ADDRESS = "http://127.0.0.1:8600"', {})}, "file"),
    ({"/connector.py": (404, {"code": "front.no_such_request"}, {})}, "file"),
    ({"/?in=onshape": (302, "", {"Location": "/signin"})}, "onshape"),
    ({"/?in=onshape": (200, CONNECT_PAGE, {"Content-Security-Policy": CSP_ONE_MACHINE})},
     "onshape"),
    ({"/?in=onshape": (200, "<html>", {"Content-Security-Policy": CSP_HOSTED})}, "onshape"),
    ({"/open/connect.js": (404, {"code": "front.no_such_request"}, {})}, "onshape"),
    ({"/open/window-end.js": (404, {"code": "front.no_such_request"}, {})}, "onshape"),
    ({"/api/parts": (401, {"code": "front.not_signed_in"}, {})}, "mark"),
    ({"/api/parts": (502, "<html>bad gateway", {})}, "mark"),
    ({"/api/me": (500, {"code": "front.unexpected"}, {})}, "signed-out"),
    ({"/api/me": (200, ["not", "a", "report"], {})}, "signed-out"),
    # The documentation site: the contents page under its policy, and one of its assets.
    ({"/docs": (404, {"code": "front.no_such_request"}, {})}, "docs"),
    ({"/docs": (200, DOCS_PAGE, {})}, "docs"),
    ({"/docs": (200, DOCS_PAGE, {"Content-Security-Policy": CSP_HOSTED})}, "docs"),
    ({"/docs": (200, "<main>", {"Content-Security-Policy": docs.CSP})}, "docs"),
    ({"/docs": (200, DOCS_PAGE, {"Content-Security-Policy": docs.CSP,
                                 "X-PenguinSlicer-Version": "20261127T221405Z-9999999"})},
     "docs"),
    ({DOCS_ASSET: (404, {"code": "front.no_such_request"}, {})}, "docs"),
    ({DOCS_ASSET: (200, "a {}", {"Cache-Control": "no-store"})}, "docs"),
    ({"/health/joints": (404, {"code": "front.no_such_request"}, {})}, "joints"),
    ({"/health/joints": (200, "<html>", {})}, "joints")])
def test_each_step_that_fails_is_said_and_the_status_is_1(clock, overrides, step):
    status, report, _err = check(args(), clock=clock, client=answers(**overrides))
    assert status == 1 and f"FAIL  {step}" in {line.split(":")[0] for line in report}
    assert report[-1].endswith(f"is not healthy: {step} failed.")


def test_a_service_that_does_not_answer_fails_each_step_it_asks(clock):
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    client = httpx.Client(transport=httpx.MockTransport(refuse))
    status, report, _err = check(args(), clock=clock, client=client)
    assert status == 1
    assert sum(line.startswith("FAIL") and "had no answer: ConnectError" in line
               for line in report) == 12


@pytest.mark.parametrize("overrides, said", [
    ({"/docs": (404, {"code": "front.no_such_request"}, {})},
     "FAIL  docs: GET /docs answered 404, expected 200, the contents page under the page "
     "policy"),
    ({"/docs": (200, DOCS_PAGE, {})},
     "FAIL  docs: GET /docs answered 200, its policy not the page policy, expected 200, the "
     "contents page under the page policy"),
    ({"/docs": (200, "<main>", {"Content-Security-Policy": docs.CSP})},
     "FAIL  docs: GET /docs answered 200, naming no asset, expected 200, the contents page "
     "under the page policy"),
    ({DOCS_ASSET: (404, {"code": "front.no_such_request"}, {})},
     f"FAIL  docs: GET /docs answered 200 under the page policy; GET {DOCS_ASSET} answered "
     "404, expected 200 with a year's cache"),
    ({DOCS_ASSET: (200, "a {}", {"Cache-Control": "no-store"})},
     f"FAIL  docs: GET /docs answered 200 under the page policy; GET {DOCS_ASSET} answered "
     "200 with Cache-Control 'no-store', expected 200 with a year's cache")])
def test_the_docs_step_says_what_it_saw(clock, overrides, said):
    status, report, _err = check(args(), clock=clock, client=answers(**overrides))
    assert status == 1 and said in report


OTHER = "20261127T221405Z-9999999"


@pytest.mark.parametrize("report, said", [
    (joints(version=OTHER), f"the report is of version {OTHER!r}"),
    (joints(background_work=False), "does not do the background work"),
    (joints(background_work=None), "does not do the background work"),
    # The front server cannot reach R2: its last write refused.
    (joints(state_bucket__last_write_ok=False), "the state bucket refused the front "
                                                "server's last write"),
    (joints(log_bucket__last_write_ok=False), "the log bucket refused the front server's "
                                              "last write"),
    # No write answered since this process started.
    (joints(state_bucket__last_answered_write_at=None), "no write to the state bucket"),
    (joints(state_bucket__last_answered_write_at="2026-12-06T02:00:39.999Z"),
     "no write to the state bucket"),
    # No file of the log once one is due.
    (joints(started_at="2026-12-06T01:58:40.000Z"), "no file of the log written in the 150 s"),
    (joints(started_at="2026-12-06T01:58:40.000Z",
            log_file_written_at="2026-12-06T01:58:39.000Z"), "no file of the log"),
    # The slice service: not reached, or not the version expected, or not heard lately.
    (joints(slice_log_gathered_at=None), "the slice service's log has not been read"),
    (joints(slice_log_gathered_at="2026-12-06T02:00:09.999Z"), "has not been read"),
    (joints(slice_service__version=OTHER), f"the slice service's version heard is {OTHER!r}"),
    (joints(slice_service__version=None), "the slice service's version heard is None"),
    (joints(slice_service__heard_at="2026-12-06T01:56:09.999Z"), "expected 5e6f7a8b"),
    (joints(slice_service__heard_at=None), "the slice service's version heard"),
    # A report that is not one, or with no moment to compare.
    ([1, 2], "is not a report"),
    (joints(now=None), "gives no moment"), (joints(started_at="soon"), "gives no moment"),
    (joints(now="2026-12-06T02:01:10"), "gives no moment"),
    (joints(state_bucket="x", slice_service="x"), "no write to the state bucket"),
    # The failure check's list (the Sentry design's details, "The failure check").
    (joints(failing=[{"work": "sweep", "reason": "failing",
                      "since": "2026-12-06T01:50:00.000Z"}]),
     "background work failing: the sweep, since 2026-12-06T01:50:00.000Z"),
    (joints(failing=[{"work": "log_file", "reason": "late",
                      "since": "2026-12-06T01:50:00.000Z"}]),
     "background work late: the log_file, since 2026-12-06T01:50:00.000Z"),
    (joints(failing="x"), "the report's failing is not a list")])
def test_each_broken_joint_is_named(clock, report, said):
    status, lines, _err = check(args(), clock=clock, client=answers([report]))
    assert status == 1 and joints_step(lines).startswith("FAIL  joints: ")
    assert said in joints_step(lines)


@pytest.mark.parametrize("report", [
    # On the edge of each bound: still healthy.
    joints(started_at="2026-12-06T01:58:40.001Z"),       # the log's first file not yet due
    joints(started_at="2026-12-06T01:58:40.000Z", log_file_written_at=NOW),
    joints(slice_log_gathered_at="2026-12-06T02:00:10.000Z"),
    joints(slice_service__heard_at="2026-12-06T01:56:10.000Z"),
    joints(state_bucket__last_answered_write_at="2026-12-06T02:00:40.000Z",
           state_bucket__last_write_ok=None),
    # The failure check's list empty passes; a front server of before has none.
    joints(failing=[])])
def test_a_report_on_the_edge_of_each_bound_is_healthy(clock, report):
    status, lines, _err = check(args(), clock=clock, client=answers(report))
    assert status == 0, lines


def test_the_report_is_asked_again_until_the_joints_hold(clock):
    # A fresh start: nothing written yet, the slice service not yet heard; then all of it.
    fresh = joints(state_bucket__last_answered_write_at=None, slice_log_gathered_at=None)
    waits = []
    status, report, _err = check(args("--wait-s", "30", "--round-s", "10"), clock=clock,
                                 client=answers([fresh, fresh, fresh, joints()]),
                                 wait=waits.append)
    assert status == 0 and waits == [10, 10] and joints_step(report).startswith("ok    joints")


@pytest.mark.parametrize("reduced",[["sign_in"], ["buckets"], ["sign_in", "buckets"]])
def test_the_reduced_form_passes_and_is_said_first_and_whole_makes_it_fail(clock, reduced):
    # The owner's decision of Sat 2026-12-05: production up before the owner's values exist,
    # never silently.
    status, report, _err = check(args(), clock=clock, client=answers(joints(reduced=reduced)))
    assert status == 0
    warnings = report[:len(reduced)]
    assert all(line.startswith("WARNING  reduced: ") for line in warnings)
    assert ("nobody can sign in" in "".join(warnings)) == ("sign_in" in reduced)
    assert ("nothing is kept across a deploy" in "".join(warnings)) == ("buckets" in reduced)
    assert report[len(reduced)].startswith("ok    health")
    status, report, _err = check(args("--whole"), clock=clock,
                                 client=answers(joints(reduced=reduced)))
    assert status == 1 and report[-2] == "FAIL  whole: runs reduced, without: " + \
        ", ".join(reduced)


def test_whole_passes_a_front_server_that_runs_whole(clock):
    status, report, _err = check(args("--whole"), clock=clock, client=answers())
    assert status == 0 and report[-2] == "ok    whole: runs whole, nothing reduced"
    assert not any(line.startswith("WARNING") for line in report)


def test_a_report_with_no_reduced_list_names_no_reduction(clock):
    report = joints()
    del report["reduced"]
    status, lines, _err = check(args(), clock=clock, client=answers(report))
    assert status == 0 and not any(line.startswith("WARNING") for line in lines)


def test_joints_that_never_hold_fail_after_the_bounded_wait(clock):
    waits = []
    status, report, _err = check(args("--wait-s", "30", "--round-s", "10"), clock=clock,
                                 client=answers(joints(slice_log_gathered_at=None)),
                                 wait=waits.append)
    assert status == 1 and waits == [10, 10, 10]
    assert "does not reach the slice service" in joints_step(report)


@pytest.mark.parametrize("bad, said", [
    (["--expect", "main"], "--expect 'main' is neither a version nor a commit"),
    (["--expect-slice", "abc"], "--expect-slice 'abc' is neither a version nor a commit"),
    (["--url", "penguinslicer.example"], "is not an http or https address")])
def test_an_argument_of_the_wrong_form_is_status_2(clock, bad, said):
    given = args()
    given[given.index(bad[0]) + 1] = bad[1]
    status, report, err = check(given, clock=clock, client=answers())
    assert status == 2 and report == [] and said in err


def test_it_needs_no_credential_and_both_commits(clock):
    # Nothing in the environment: it reads no bucket.
    assert check(args(), clock=clock, client=answers(), environ_={})[0] == 0
    # Both commits are needed: a release may leave either service as it was.
    assert check(["--url", "https://a.example", "--expect", COMMIT], clock=clock)[0] == 2
    assert check(["--url", "x"], clock=clock)[0] == 2 and check(["--help"], clock=clock)[0] == 0


def test_the_front_servers_command_runs_it_with_its_own_client(clock, monkeypatch):
    from penguin_front.__main__ import main

    made = []
    real = httpx.Client

    def client(**kwargs):
        made.append(kwargs)
        return answers()

    monkeypatch.setattr(deploy_check.httpx, "Client", client)
    out = io.StringIO()
    assert main(["check-deploy", *args()], environ={}, stdout=out,
                stderr=io.StringIO(), clock=clock) == 0
    assert made == [{"follow_redirects": False, "timeout": deploy_check.REQUEST_TIMEOUT_S}]
    assert real is not client


def test_the_default_wait_is_the_clocks(clock):
    sleeps = []

    class Clock:
        def now(self):
            return clock.now()

        def sleep(self, seconds, stop=None):
            sleeps.append(seconds)

    status, _report, _err = check(args("--wait-s", "10", "--round-s", "10"), clock=Clock(),
                                  client=answers(joints(slice_log_gathered_at=None)))
    assert status == 1 and sleeps == [10]
