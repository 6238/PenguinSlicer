"""The walk (penguin_deploy/walk.py) against a stand-in for the hosted front server on the
loopback (front_standin.py): a passing walk, each step failing, a held-back stream, a busy
slicer, a missing key, a cookie the server refuses, and the key never in any output. Time is
the test's clock, moved by the walk's sleeps and by the stand-in's keep-alive comments."""

import io
import json
import struct
import subprocess
from collections import Counter
from types import SimpleNamespace

import pytest

from fakes import FakeRailway, filled_settings
from front_standin import (COOKIE_NAME, FILE_NAME, Clock, FrontStandIn, Ticking, report,
                           sliced_file)
from penguin_deploy import config, walk as walk_module
from penguin_deploy.walk import (BUSY, FAILED, PASSED, Limits, Walk, cookie_key,
                                 front_cookie_maker, held_back, sliced_file_problem, walk_part)

#: A made-up cookie key; never a real one.
KEY = "made-up-cookie-key-for-the-walk-tests-" + "7e" * 13
#: Small bounds, so that a bound is reached in a few of the stand-in's keep-alive comments.
LIMITS = Limits(request_s=5.0, turn_s=30.0, slice_s=30.0, silent_s=0.2, retry_s=5.0,
                reopen_s=1.0)


def made_cookie(standin, seen=None):
    def make(key, hosted):
        if seen is not None:
            seen.append((key, hosted))
        return {"cookie_name": COOKIE_NAME if hosted else "penguinslicer",
                "cookie": standin.cookie, "user": {"id": "penguinslicer-walk",
                "name": "PenguinSlicer's deploy walk (a made-up user, not a person)"},
                "groups": [{"id": "penguinslicer-walk-group",
                            "name": "The deploy walk's own group (made up)"}]}
    return make


def walked(standin, clock, *, key=KEY, make_cookie=None, hosted=True, limits=LIMITS):
    said = []
    status = Walk(standin.url, read_key=lambda: key,
                  make_cookie=make_cookie or made_cookie(standin), say=said.append,
                  clock=clock, sleep=clock.sleep, limits=limits, hosted=hosted,
                  front=Ticking(standin.url, limits, clock)).run()
    return status, said


@pytest.fixture
def clock():
    return Clock()


def failure_line(said):
    lines = [line for line in said if line.lstrip().startswith("FAIL")]
    assert len(lines) == 1, said
    return lines[0]


def joints_of(standin):
    import http.client

    connection = http.client.HTTPConnection("127.0.0.1", standin.server.server_address[1],
                                            timeout=None)
    try:
        connection.request("GET", "/health/joints")
        answer = connection.getresponse()
        return answer.status, json.loads(answer.read())
    finally:
        connection.close()


def test_the_standins_report_of_the_joints_carries_failing_as_the_contract_gives_it(clock):
    # The joints report gained `failing` (the Sentry plan's addition to the wizard and front
    # server contract): the stand-in answers it, empty when all is well, without a sign-in.
    example = json.loads((config.REPOSITORY / "contracts" / "examples" /
                          "sentry-events.json").read_text())
    with FrontStandIn(clock) as standin:
        status, report_ = joints_of(standin)
    assert status == 200 and report_["failing"] == []
    planted = [{"work": "sweep", "reason": "late", "since": "2026-12-06T02:00:00.000Z"}]
    with FrontStandIn(clock, failing=planted) as standin:
        status, report_ = joints_of(standin)
    assert status == 200 and report_["failing"] == planted
    assert {f["work"] for f in report_["failing"]} <= set(example["failing_work"])
    assert set(report_) >= {"version", "reduced", "background_work", "failing"}


# A walk that passes.

def test_a_walk_that_passes_prints_a_few_lines_with_its_total_and_slowest_steps(clock):
    seen = []
    with FrontStandIn(clock) as standin:
        status, said = walked(standin, clock, make_cookie=made_cookie(standin, seen))
    assert status == PASSED
    assert len(said) == 2
    assert said[0].startswith("walk: passed in ") and "as the test identity, 15 steps" in said[0]
    assert "slowest: " in said[0]
    assert FILE_NAME in said[1] and "ninety days" in said[1]
    assert seen == [(KEY, True)]
    asked = [(method, path.split("?")[0]) for method, path, _h, _b in standin.requests]
    assert asked == [("GET", "/api/me"), ("GET", "/api/configuration"),
                     ("GET", "/api/settings-table"), ("GET", "/app"),
                     ("GET", "/assets/panel.3f9a1c2b7e04.js"), ("POST", "/api/parts"),
                     ("POST", "/api/slices"), ("GET", "/api/slices/s1/events"),
                     ("GET", "/api/slices/s1/summary"), ("GET", "/api/slices/s1/file"),
                     ("POST", "/api/parts"), ("POST", "/api/signout"), ("GET", "/api/me")]


def test_every_request_names_the_walk_and_a_changing_one_carries_the_mark_and_origin(clock):
    with FrontStandIn(clock) as standin:
        walked(standin, clock)
    posts = [(p, h) for m, p, h, _b in standin.requests if m == "POST"]
    assert all(h["User-Agent"] == walk_module.USER_AGENT for _m, _p, h, _b in standin.requests)
    assert all(h["Origin"] == standin.url for _p, h in posts)
    assert [p for p, h in posts if h.get("X-PenguinSlicer-Wizard") != "1"] == \
        ["/api/parts?units=mm"]                  # the mark step's request alone
    marked = [h.get("X-PenguinSlicer-Wizard") for m, p, h, _b in standin.requests
              if (m, p) == ("POST", "/api/parts?units=mm")]
    assert marked == ["1", None]
    groups = {h.get("X-PenguinSlicer-Group") for m, p, h, _b in standin.requests
              if p.startswith("/api/slices")}
    assert groups == {"penguinslicer-walk-group"}
    last = standin.requests[-1][2]
    assert "Cookie" not in last, "after signing out the walk holds no cookie"


def test_the_plate_is_one_instance_of_the_tiny_part_with_the_first_profile(clock):
    with FrontStandIn(clock) as standin:
        walked(standin, clock)
    parts = [b for m, p, _h, b in standin.requests if p == "/api/parts?units=mm" and b]
    assert parts == [walk_part()]
    plate = standin.plate
    assert len(plate["instances"]) == 1 and plate["instances"][0]["ref"] == "walk"
    assert plate["parts"]["walk"]["name"] == walk_module.PART_NAME
    assert (plate["printer"], plate["overrides"]) == ("Bambu Lab H2S 0.6 nozzle",
                                                      {"enable_support": "1"})


def test_the_tiny_part_is_a_closed_10_by_10_by_2_box_of_12_triangles_wound_outward():
    data = walk_part()
    count = struct.unpack("<I", data[80:84])[0]
    assert count == 12 and len(data) == 84 + 50 * count
    triangles = [[struct.unpack("<3f", data[84 + i * 50 + 12 + j * 12:84 + i * 50 + 24 + j * 12])
                  for j in range(3)] for i in range(count)]
    edges = Counter((a, b) for t in triangles for a, b in zip(t, t[1:] + t[:1]))
    # Closed and wound alike: every edge once each way.
    assert all(edges[(b, a)] == 1 for (a, b), n in edges.items() if n == 1) and \
        all(n == 1 for n in edges.values())
    # Wound outward: the signed volume is the box's, positive.
    volume = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                 + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in triangles) / 6
    assert volume == pytest.approx(200.0)
    points = [p for t in triangles for p in t]
    assert [max(p[k] for p in points) - min(p[k] for p in points) for k in range(3)] == \
        [10.0, 10.0, 2.0]


def test_on_one_machine_the_mark_is_not_checked_and_the_cookie_has_its_local_name(clock):
    seen = []
    with FrontStandIn(clock, cookie="local-cookie") as standin:
        standin.marks = False

        def make(key, hosted):
            seen.append(hosted)
            return dict(made_cookie(standin)(key, True))     # the stand-in reads one name
        status, said = walked(standin, clock, make_cookie=make, hosted=False)
    assert status == PASSED and seen == [False]
    assert len([p for m, p, _h, _b in standin.requests if p == "/api/parts?units=mm"]) == 1


# Each step failing.

BROKEN = {
    "me": (("GET", "/api/me"), 500, "front.unexpected"),
    "configuration": (("GET", "/api/configuration"), 403, "front.group_not_allowed"),
    "settings-table": (("GET", "/api/settings-table"), 503, "front.slice_unreachable"),
    "page": (("GET", "/app"), 500, "front.unexpected"),
    "asset": (("GET", "/assets/panel.3f9a1c2b7e04.js"), 404, "front.no_such_request"),
    "part": (("POST", "/api/parts"), 422, "slice.part_unreadable"),
    "submit": (("POST", "/api/slices"), 422, "slice.unknown_printer"),
    "progress": (("GET", "/api/slices/s1/events"), 404, "front.slice_unknown"),
    "summary": (("GET", "/api/slices/s1/summary"), 410, "front.sliced_file_expired"),
    "file": (("GET", "/api/slices/s1/file"), 409, "front.sliced_file_not_ready"),
    "sign-out": (("POST", "/api/signout"), 500, "front.unexpected"),
}


@pytest.mark.parametrize("step", sorted(BROKEN))
def test_a_step_that_fails_is_named_with_what_was_expected_and_what_came_back(clock, step):
    route, status, code = BROKEN[step]
    with FrontStandIn(clock) as standin:
        standin.broken[route] = (status, report(code, "The sentence.", "The remedy."))
        result, said = walked(standin, clock)
    assert result == FAILED
    assert said[0].startswith(f"walk: FAILED at the step '{step}' after ")
    line = failure_line(said)
    assert f"FAIL  {step}" in line
    assert f"expected " in line and f"came back status {status}, {code}: " in line
    assert '"The sentence." "The remedy."' in line and "detail: the detail" in line
    # Every step before it is listed with its time, and none after it.
    names = [text.split()[1] for text in said[1:-1]]
    assert names == list(walk_module.STEPS[:walk_module.STEPS.index(step) + 1])
    assert said[-1].startswith("walk: nothing was rolled back")


def test_an_answer_that_is_not_the_front_servers_is_said_to_be_so(clock):
    with FrontStandIn(clock, versioned=False) as standin:
        standin.broken[("GET", "/api/me")] = (502, report("x.y"))
        _result, said = walked(standin, clock)
    assert "not the front server's answer" in failure_line(said)


@pytest.mark.parametrize("route, body, step, words", [
    (("GET", "/api/settings-table"), {"format": 1}, "settings-table", "a format and its settings"),
    (("GET", "/app"), b"<!doctype html><p>hello</p>", "page", "naming its version and its files"),
    (("GET", "/assets/panel.3f9a1c2b7e04.js"), b"", "asset", "an empty file"),
    (("POST", "/api/slices"), {"slice": {}}, "submit", "the slice job's id"),
    (("GET", "/api/slices/s1/summary"), {"sliced_file": {"slice": "s1", "file": "f",
                                                          "size_bytes": 3,
                                                          "summary": {"instances": 2}}},
     "summary", "a summary of one instance"),
])
def test_an_answer_of_the_wrong_shape_fails_its_step(clock, route, body, step, words):
    with FrontStandIn(clock) as standin:
        standin.broken[route] = (202 if step == "submit" else 200, body)
        result, said = walked(standin, clock)
    line = failure_line(said)
    assert result == FAILED and f"FAIL  {step}" in line and words in line


def test_an_error_page_that_is_not_an_error_report_is_quoted(clock):
    with FrontStandIn(clock, versioned=False) as standin:
        standin.broken[("GET", "/api/me")] = (502, b"<html>Bad gateway</html>")
        _result, said = walked(standin, clock)
    assert "status 502, '<html>Bad gateway</html>'" in failure_line(said)


def test_a_report_without_detail_is_said_without_it(clock):
    with FrontStandIn(clock) as standin:
        standin.broken[("GET", "/api/me")] = (500, dict(report("front.unexpected"), detail=""))
        _result, said = walked(standin, clock)
    assert "detail" not in failure_line(said)


def test_nothing_answering_fails_the_first_request_plainly(clock):
    with FrontStandIn(clock) as standin:
        url = standin.url
    said = []
    status = Walk(url, read_key=lambda: KEY, make_cookie=made_cookie(standin), say=said.append,
                  clock=clock, sleep=clock.sleep, limits=LIMITS, hosted=True).run()
    assert status == FAILED and "came back no answer (ConnectionRefusedError" in failure_line(said)


def test_a_progress_stream_that_is_dropped_unanswered_fails(clock):
    with FrontStandIn(clock, stream="drop") as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "FAIL  progress" in failure_line(said)
    assert "no answer (RemoteDisconnected" in failure_line(said)


def test_a_progress_stream_cut_off_mid_way_is_opened_again(clock):
    with FrontStandIn(clock, stream="broken") as standin:
        result, said = walked(standin, clock)
    assert result == PASSED, said
    assert standin.streams_opened == 2


def test_a_done_report_without_the_sliced_files_details_fails(clock):
    with FrontStandIn(clock, stream="bare_done") as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "carrying the sliced file's details" in failure_line(said)


def test_a_cookie_written_again_is_kept_and_never_said(clock):
    with FrontStandIn(clock, extends="the-cookie-moved-on", stream="failed") as standin:
        result, said = walked(standin, clock)
    assert result == FAILED
    sent = [h.get("Cookie") for _m, p, h, _b in standin.requests if p == "/api/configuration"]
    assert sent == [f"{COOKIE_NAME}=the-cookie-moved-on"]
    assert "the-cookie-moved-on" not in "\n".join(said)


def test_a_profile_without_overrides_is_sliced_without_them(clock):
    with FrontStandIn(clock) as standin:
        standin.broken[("GET", "/api/configuration")] = (200, {"configuration": {"filaments": [
            {"profiles": []}, {"profiles": [{"name": "half", "printer": "p"},
                          {"printer": "p", "filament": "f", "process": "q"}]}]}})
        result, _said = walked(standin, clock)
    assert result == PASSED and "overrides" not in standin.plate
    assert (standin.plate["printer"], standin.plate["process"]) == ("p", "q")


def test_signed_in_as_someone_else_fails_at_who_is_signed_in(clock):
    with FrontStandIn(clock) as standin:
        def other(key, hosted):
            made = made_cookie(standin)(key, hosted)
            return dict(made, user={"id": "someone-else", "name": "x"})
        result, said = walked(standin, clock, make_cookie=other)
    assert result == FAILED and "FAIL  me" in failure_line(said)


def test_no_configuration_to_slice_with_fails_its_step(clock):
    with FrontStandIn(clock) as standin:
        standin.broken[("GET", "/api/configuration")] = (200, {"configuration": {},
                                                               "source": "default"})
        result, said = walked(standin, clock)
    assert result == FAILED and "a profile to slice with" in failure_line(said)


def test_a_part_record_of_other_bytes_fails_the_part_step(clock):
    with FrontStandIn(clock) as standin:
        standin.broken[("POST", "/api/parts")] = (201, {"sha256": "0" * 64})
        result, said = walked(standin, clock)
    assert result == FAILED and "FAIL  part" in failure_line(said)


def test_a_missing_cookie_key_fails_the_first_step(clock):
    with FrontStandIn(clock) as standin:
        result, said = walked(standin, clock, key=None)
    assert result == FAILED
    assert "FAIL  key" in failure_line(said) and "no PENGUIN_COOKIE_KEY" in failure_line(said)
    assert standin.requests == []


def test_a_cookie_the_server_refuses_says_the_key_may_not_be_the_one_it_runs_with(clock):
    with FrontStandIn(clock, cookie="the-cookie-the-front-server-reads") as standin:
        def stale(key, hosted):
            return dict(made_cookie(standin)(key, hosted), cookie="made-with-another-key")
        result, said = walked(standin, clock, make_cookie=stale)
    line = failure_line(said)
    assert result == FAILED and "FAIL  me" in line and "front.not_signed_in" in line
    assert "changed at Railway and not yet deployed" in line


def test_a_cookie_the_front_servers_code_could_not_make_fails_its_step(clock):
    def broken(key, hosted):
        raise walk_module.CookieNotMade("no front server's environment at /x (make -C front "
                                        "install)")
    with FrontStandIn(clock) as standin:
        result, said = walked(standin, clock, make_cookie=broken)
    assert result == FAILED and "FAIL  cookie" in failure_line(said)
    assert "make -C front install" in failure_line(said)


# The progress stream.

def test_a_held_back_stream_fails_the_progress_step(clock):
    with FrontStandIn(clock, stream="held") as standin:
        result, said = walked(standin, clock)
    line = failure_line(said)
    assert result == FAILED and "FAIL  progress" in line and "held back" in line


def test_a_slice_that_never_ends_meets_the_hang_guard(clock):
    with FrontStandIn(clock, stream="hang") as standin:
        result, said = walked(standin, clock)
    line = failure_line(said)
    assert result == FAILED and "a hang guard" in line and "still running after" in line


def test_a_stream_that_carries_nothing_fails(clock):
    with FrontStandIn(clock, stream="silent") as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "nothing for 0 s" in failure_line(said)


def test_a_slice_that_failed_gives_its_error_reports_sentences(clock):
    with FrontStandIn(clock, stream="failed") as standin:
        result, said = walked(standin, clock)
    line = failure_line(said)
    assert result == FAILED and "failed, slice.empty_layers" in line
    assert '"The part has a gap with nothing under it." "Turn on supports."' in line


def test_a_slice_cancelled_at_a_stop_fails_with_its_reason(clock):
    with FrontStandIn(clock, stream="cancelled") as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "cancelled (shutdown)" in failure_line(said)


def test_a_stream_closed_before_its_end_is_opened_again(clock):
    with FrontStandIn(clock, stream="closes") as standin:
        result, said = walked(standin, clock)
    assert result == PASSED, said
    assert standin.streams_opened == 2


# A busy slicer.

def test_a_slicer_busy_past_the_walks_turn_is_reported_busy_not_failed(clock):
    with FrontStandIn(clock, busy=-1) as standin:
        result, said = walked(standin, clock)
    assert result == BUSY
    assert said[0].startswith("walk: not finished after ") and "the slicer was busy" in said[0]
    assert "not a failure of the release" in said[0] and "FAIL" not in said[0]
    submits = [p for m, p, _h, _b in standin.requests if p == "/api/slices"]
    assert len(submits) == 7       # at 0, 5, ... 30 s by the test's clock: past the 30 s


def test_a_slicer_busy_for_a_while_is_waited_for(clock):
    with FrontStandIn(clock, busy=2) as standin:
        result, said = walked(standin, clock)
    assert result == PASSED, said


def test_a_slice_job_still_waiting_past_the_walks_turn_is_reported_busy(clock):
    with FrontStandIn(clock, stream="queued") as standin:
        result, said = walked(standin, clock)
    assert result == BUSY and "still waiting for its turn" in said[0]


def test_held_back_is_judged_against_the_slice_services_own_clock():
    # As written: each report arrives as long after the first as it was written.
    held, judged = held_back([(10.0, 0.5), (11.0, 1.5), (12.5, 3.0)])
    assert held == pytest.approx(0.0) and not judged
    # Held to the end: the first arrives with the last though written 2.5 s before it.
    held, judged = held_back([(12.4, 0.5), (12.45, 1.5), (12.5, 3.0)])
    assert held == pytest.approx(2.4) and judged
    # A slice of a few tenths of a second, as the tiny part's: held to its end, every report
    # at once, is held; passed on with the network's jitter is not.
    assert held_back([(5.0, 0.10), (5.0, 0.20), (5.001, 0.35)])[1]
    assert not held_back([(5.0, 0.10), (5.13, 0.20), (5.24, 0.35)])[1]
    # The tiny part's running reports, as the real Orca wrote them on an aarch64 Linux
    # machine: too quick to tell.
    assert held_back([(0.0, 0.074), (0.0205, 0.095), (0.0238, 0.098), (0.0303, 0.105)]) is None
    # A long slice: more than a second late is held, whatever its share.
    assert held_back([(10.0, 0.0), (21.5, 10.0), (21.6, 20.0)])[1]
    # Too little of the slice service's time to tell, or too few reports.
    assert held_back([(10.0, 0.5), (10.01, 0.55)]) is None
    assert held_back([(10.0, 0.5)]) is None


# The sliced file.

@pytest.mark.parametrize("data, why", [
    (b"not a zip", "not a zip"),
    (sliced_file(gcode="G1 X1\n"), "total layer number"),
    (sliced_file(gcode="; total layer number: 3\n; nothing\n"), "no move"),
])
def test_a_download_that_is_not_a_sliced_file_fails_the_file_step(clock, data, why):
    with FrontStandIn(clock, sliced=data) as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "FAIL  file" in failure_line(said) and why in failure_line(said)
    assert sliced_file_problem(sliced_file()) is None


def test_a_download_of_another_size_fails_the_file_step(clock):
    with FrontStandIn(clock) as standin:
        standin.details = lambda: {"slice": "s1", "file": FILE_NAME, "size_bytes": 1,
                                   "summary": {"instances": 1}}
        result, said = walked(standin, clock)
    assert result == FAILED and "FAIL  file" in failure_line(said)


# The mark and signing out.

def test_a_changing_request_without_the_mark_that_is_accepted_fails_the_mark_step(clock):
    with FrontStandIn(clock, marks=False) as standin:
        result, said = walked(standin, clock)
    line = failure_line(said)
    assert result == FAILED and "FAIL  mark" in line and "front.not_from_wizard" in line


def test_a_sign_out_that_leaves_the_cookie_fails(clock):
    with FrontStandIn(clock, removes_cookie=False) as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "without a Set-Cookie removing" in failure_line(said)


def test_a_request_after_signing_out_that_is_not_refused_fails(clock):
    class StillSignedIn(FrontStandIn):
        def signed_in(self, handler):
            return True
    with StillSignedIn(clock) as standin:
        result, said = walked(standin, clock)
    assert result == FAILED and "FAIL  signed-out" in failure_line(said)


# Never a secret.

SCENARIOS = [dict(), dict(stream="held"), dict(stream="failed"), dict(busy=-1),
             dict(removes_cookie=False), dict(marks=False)]


@pytest.mark.parametrize("scenario", range(len(SCENARIOS)))
def test_the_key_and_the_cookie_never_appear_in_the_walks_output(clock, scenario):
    with FrontStandIn(clock, cookie="the-cookie-" + KEY[-12:], **SCENARIOS[scenario]) as standin:
        if scenario == 0:
            # A front server that echoes what it was sent: still nothing of either is said.
            standin.broken[("GET", "/api/configuration")] = (
                500, report("front.unexpected", detail=f"cookie {standin.cookie} key {KEY}"))
        _result, said = walked(standin, clock)
    text = "\n".join(said)
    assert KEY not in text and standin.cookie not in text
    if scenario == 0:
        assert "<withheld>" in text


# The front server's own code makes the cookie.

def run_returning(stdout="", stderr="", code=0, calls=None):
    def run(argv, **kwargs):
        if calls is not None:
            calls.append((argv, kwargs))
        return SimpleNamespace(returncode=code, stdout=stdout, stderr=stderr)
    return run


def front_folder(tmp_path):
    python = tmp_path / "front" / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("")
    return tmp_path / "front"


def test_the_cookie_is_made_by_the_front_servers_code_the_key_on_its_standard_input(tmp_path):
    calls = []
    answer = {"cookie_name": COOKIE_NAME, "cookie": "c", "user": {}, "groups": []}
    environ = {"PATH": "/usr/bin", "RAILWAY_API_TOKEN": "t", "PENGUINSLICER_X": "s",
               "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "t", "PENGUIN_COOKIE_KEY": "k"}
    make = front_cookie_maker(environ, run=run_returning(json.dumps(answer), calls=calls),
                              front=front_folder(tmp_path))
    assert make(KEY, True) == answer
    (argv, kwargs), = calls
    assert argv[1:] == ["-m", "penguin_front.walk_identity", "--hosted"]
    assert kwargs["input"] == KEY and KEY not in " ".join(argv)
    assert kwargs["env"] == {"PATH": "/usr/bin"}
    make(KEY, False)
    assert calls[-1][0][-1] == "--local"


@pytest.mark.parametrize("run, words", [
    (run_returning(stderr=f"Traceback ... ValueError: {KEY}", code=1), "ended with status 1"),
    (run_returning(stdout="not json"), "answered no cookie"),
    (run_returning(stdout=json.dumps({"cookie": "c"})), "answered no cookie"),
])
def test_the_front_servers_code_failing_is_said_without_the_key(tmp_path, run, words):
    make = front_cookie_maker({}, run=run, front=front_folder(tmp_path))
    with pytest.raises(walk_module.CookieNotMade) as raised:
        make(KEY, True)
    assert words in str(raised.value) and KEY not in str(raised.value)


def test_the_front_servers_code_that_cannot_run_is_said_plainly(tmp_path):
    def run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 60)
    with pytest.raises(walk_module.CookieNotMade, match="did not run: TimeoutExpired"):
        front_cookie_maker({}, run=run, front=front_folder(tmp_path))(KEY, True)
    with pytest.raises(walk_module.CookieNotMade, match="make -C front install"):
        front_cookie_maker({}, run=run, front=tmp_path / "nowhere")(KEY, True)


# The cookie key at Railway.

def test_the_cookie_key_is_read_from_the_front_services_variables_in_one_request():
    settings = filled_settings()
    railway = FakeRailway()
    railway.create_service(walk_module.FRONT, "production")
    railway.set_variable(walk_module.FRONT, "production", walk_module.COOKIE_KEY_VARIABLE, KEY)
    assert cookie_key(railway, settings) == KEY
    assert walk_module.COOKIE_KEY_VARIABLE in \
        next(s for s in settings.ordered_services() if s.name == walk_module.FRONT).made_keys


def test_the_walk_of_the_hosted_address_uses_the_key_at_railway(clock):
    settings = filled_settings()
    railway = FakeRailway()
    railway.create_service(walk_module.FRONT, "production")
    railway.set_variable(walk_module.FRONT, "production", walk_module.COOKIE_KEY_VARIABLE, KEY)
    seen = []
    with FrontStandIn(clock) as standin:
        def make(key, hosted):
            seen.append((key, hosted))
            return made_cookie(standin)(key, True)     # the stand-in reads the hosted name
        status = walk_module.walk(settings, railway, {}, say=lambda s: None, url=standin.url,
                                  clock=clock, sleep=clock.sleep, make_cookie=make,
                                  limits=LIMITS)
    assert status == PASSED and seen == [(KEY, False)]


# The commands: the walk alone, and after every deploy.

def command(argv, *, walk_status=0, check_status=0):
    from test_deploy import GIT, NEW, OLD, Clock as DeployClock, ready
    from fakes import FakeCloudflare, FakeGit
    from penguin_deploy.__main__ import main

    out, clock, walked_with = io.StringIO(), DeployClock(), []
    railway = ready(OLD)

    def walk(client):
        walked_with.append(client)
        return walk_status
    status = main([a.replace("NEW", NEW) for a in argv], environ={"RAILWAY_API_TOKEN": "t"},
                  out=out, clients=(railway, FakeCloudflare()),
                  git=FakeGit(GIT, main=[OLD, NEW]), check=lambda commits: check_status,
                  walk=walk, found=lambda tool: True, clock=clock, sleep=clock.sleep,
                  settings=filled_settings())
    return status, out.getvalue(), walked_with == [railway] * len(walked_with), len(walked_with)


@pytest.mark.parametrize("argv", [["walk"], ["deploy", "--commit", "NEW"]])
def test_the_walk_runs_alone_and_after_every_deploy(argv):
    status, text, same, walks = command(argv)
    # A deploy's last line is the month's Sentry use, after the walk's verdict.
    assert (status, walks, same) == (0, 1, True) and "the walk passed\n" in text
    assert text.endswith("the walk passed\n" if argv == ["walk"]
                         else "the walk passed\nsentry: month's use not read\n")


@pytest.mark.parametrize("argv", [["walk"], ["deploy", "--commit", "NEW"]])
def test_a_failed_walk_fails_the_command_as_a_failed_check_does(argv):
    status, text, _same, _walks = command(argv, walk_status=FAILED)
    assert status == 1 and text.endswith("failed: the walk failed (its report is above)\n")


@pytest.mark.parametrize("argv", [["walk"], ["deploy", "--commit", "NEW"]])
def test_a_busy_slicer_ends_the_command_with_its_own_status(argv):
    status, text, _same, _walks = command(argv, walk_status=BUSY)
    assert status == 3 and "the slicer was busy" in text


def test_after_a_failed_check_the_walk_does_not_run():
    status, _text, _same, walks = command(["deploy", "--commit", "NEW"], check_status=1)
    assert status == 1 and walks == 0


def test_the_walk_command_needs_the_railway_token():
    from penguin_deploy.__main__ import main

    out = io.StringIO()
    assert main(["walk"], environ={}, out=out) == 1
    assert "RAILWAY_API_TOKEN" in out.getvalue()
