"""The slice service's rows (details, "Where each stream goes", the slice service's table),
each from a line written by hand through SafeLog to the fake sender; the placement failures
(the plan's decision 22); an exception in a route and in the sweeper, from the real code."""
import json

import pytest

from helpers import ManualTicks, USER_KEY, in_full
from penguin_slice import errors, sentry
from penguin_slice.jobs import JobPool, SafeLog
from penguin_slice.log_buffer import LogBuffer
from penguin_slice.web import create_app, remove_job_files, slice_worker
from sentry_helpers import PART, finished, kinds, made_sender, refused


@pytest.fixture
def routed(tmp_path, sentry_sent, sentry_lines):
    sender, log, buffer = made_sender(tmp_path / "work", memory_limit=1_000_000)
    return sender, log, sentry_sent, sentry_lines


def test_queued_gives_the_start_line_with_the_figures_and_no_part_names(routed):
    _sender, log, sent, lines = routed
    log(finished(state="queued", ahead=0, part_count=2, instance_count=3, plate_bytes=900, filament="PLA",
                 parts={"bracket": {"name": PART, "sha256": "ab", "triangles": 12, "size_mm": [1, 2, 3]}},
                 instances=[{"name": PART}]))
    (start,) = lines
    assert sent == [] and start["kind"] == "run" and start["level"] == "info"
    attributes = start["attributes"]
    assert (attributes["event"], attributes["work"], attributes["run"], attributes["job"]) == \
        ("start", "slice_job", "j1", "j1")
    assert (attributes["part_count"], attributes["instance_count"], attributes["plate_bytes"],
            attributes["filament"], attributes["ahead"]) == (2, 3, 900, "PLA", 0)
    assert PART not in json.dumps(start)


def test_running_sends_nothing_and_each_progress_line_is_a_progress_run_line(routed):
    _sender, log, sent, lines = routed
    log(finished(state="running"))
    assert lines == []
    log({"event": "slice_job_progress", "job": "j1", "stage": "slicing_mesh", "fraction": 0.4, "elapsed_s": 5.0,
         "stage_s": {"slicing": 1.0, "slicing_mesh": 4.0}, "memory_kb": 1000, "peak_rss_kb": 2000})
    (progress,) = lines
    assert (progress["attributes"]["event"], progress["attributes"]["outcome"], progress["attributes"]["stage_s"]) \
        == ("progress", "running", {"slicing": 1.0, "slicing_mesh": 4.0})
    assert sent == []


@pytest.mark.parametrize("state, outcome", [("done", "ok"), ("failed", "failed"), ("cancelled", "stopped")])
def test_a_final_state_gives_the_finish_line(routed, state, outcome):
    _sender, log, sent, lines = routed
    log(finished(state=state, code="slice.timeout" if state == "failed" else None, orca_reason="Orca said so",
                 exit_code=None, stage_s={"slicing": 3.0}, cancel_reason="replaced" if state == "cancelled" else None))
    (finish,) = lines
    attributes = finish["attributes"]
    assert (finish["kind"], attributes["event"], attributes["outcome"], attributes["duration_s"]) == \
        ("run", "finish", outcome, 3.5)
    assert sent == []                            # a failure the user can act on is no error
    if state == "failed":
        assert (attributes["error_code"], attributes["error_kind"], attributes["orca_reason"]) == \
            ("slice.timeout", "user", "Orca said so")


def test_a_failure_of_the_services_kind_also_gives_its_error(routed):
    _sender, log, sent, lines = routed
    log(finished(code="slice.orca_crashed", signal=11, orca_reason="segfault"))
    assert kinds(lines) == ["run"]
    (error,) = sent
    assert error["message"] == "Slice job failed inside the service: slice.orca_crashed (slice service)"
    assert error["fingerprint"] == ["slice", "slice.orca_crashed"]
    assert (error["extra"]["signal"], error["extra"]["orca_reason"], error["extra"]["job"]) == (11, "segfault", "j1")
    assert error["tags"]["component"] == "slice" and error["user"] == {"id": "user-a"}


@pytest.mark.parametrize("event", ["slice_job", "part_upload", "slice_http_refused"])
def test_a_refusal_the_user_can_act_on_with_a_user_key_is_a_user_failure_line(routed, event):
    _sender, log, sent, lines = routed
    log(refused("slice.too_many_instances", event=event))
    (line,) = lines
    assert (line["kind"], line["level"], line["attributes"]["code"], line["attributes"]["error_kind"]) == \
        ("user_failure", "warn", "slice.too_many_instances", "user")
    assert sent == []
    log(refused("slice.too_many_instances", event=event, user_key=None))
    assert len(lines) == 1                        # with no user key: nothing


def test_busy_also_gives_the_early_warning_once_while_it_stands(routed):
    sender, log, sent, lines = routed
    log(refused("slice.busy", event="slice_job"))
    log(refused("slice.busy", event="slice_job"))
    assert kinds(lines) == ["user_failure", "early_warning", "user_failure"]
    assert (lines[1]["attributes"]["warning"], lines[1]["attributes"]["event"]) == ("slice-queue-full", "early_warning")
    sender.clock.advance(8 * 86_400)              # quiet for 8 days, then back
    log(refused("slice.busy", event="slice_job"))
    assert kinds(lines)[-2:] == ["user_failure", "early_warning"] and sent == []


@pytest.mark.parametrize("code", sentry.ROUTINE_CODES)
def test_the_four_routine_codes_give_routine_lines_and_never_an_error(routed, code):
    _sender, log, sent, lines = routed
    for _ in range(3):
        log(refused(code, http_status=404))
    assert kinds(lines) == ["routine"] * 3 and sent == []
    assert lines[0]["attributes"]["subject"] == "GET /slices/<job>"


@pytest.mark.parametrize("code", ["slice.no_user_key", "slice.bad_plate_configuration", "slice.scratch_unwritable",
                                  "slice.unexpected", "slice.bad_units"])
def test_other_service_codes_give_errors(routed, code):
    _sender, log, sent, lines = routed
    log(refused(code, event="slice_job", user_key=None))
    (error,) = sent
    assert error["message"] == f"Request failed inside the service: {code} (slice service)"
    assert error["fingerprint"] == ["slice", code, "POST /slices"] and lines == []


@pytest.mark.parametrize("event", ["slice_http_error", "slice_sweeper_error", "slice_cleanup_error",
                                   "slice_file_delete_error", "slice_service_orca_not_gone",
                                   "slice_service_lines_not_gathered"])
def test_the_error_events_give_errors(routed, event):
    _sender, log, sent, lines = routed
    log({"event": event, "traceback": "Traceback ...", "error": "OSError: no"})
    (error,) = sent
    assert error["message"].endswith(f"failed: {event} (slice service)") and error["fingerprint"][:2] == \
        ["slice", event]
    assert lines == []


def test_a_web_servers_message_is_an_error_only_with_a_traceback(routed):
    _sender, log, sent, _lines = routed
    log({"event": "http_server_message", "level": "error", "message": "no traceback"})
    assert sent == []
    log({"event": "http_server_message", "level": "error", "message": "with one", "traceback": "Traceback ..."})
    assert [e["message"] for e in sent] == ["Web server failed: http_server_message (slice service)"]


def test_near_limit_is_an_early_warning(routed):
    _sender, log, _sent, lines = routed
    log({"event": "slice_near_limit", "level": "warning", "job": "j1", "limit": "memory", "value": 1700,
         "bound": 2000, "share": 0.85, "unit": "kB"})
    (line,) = lines
    assert (line["kind"], line["attributes"]["warning"], line["attributes"]["share"], line["attributes"]["limit"]) \
        == ("early_warning", "slice-near-limit", 0.85, 2000)


def test_memory_high_at_three_quarters_of_the_cgroups_limit_once_while_it_stands(routed):
    _sender, log, sent, lines = routed
    log({"event": "slice_service_load", "memory_kb": 749_999, "running": 1, "waiting": 0})
    assert lines == []
    log({"event": "slice_service_load", "memory_kb": 750_000, "running": 1, "waiting": 0})
    log({"event": "slice_service_load", "memory_kb": 800_000, "running": 1, "waiting": 0})
    (line,) = lines
    assert (line["attributes"]["warning"], line["attributes"]["share"], line["attributes"]["limit"]) == \
        ("memory-high", 0.75, 1_000_000)
    assert sent == []


@pytest.mark.parametrize("limit", ["max\n", None])
def test_no_memory_high_with_the_limit_unreadable_or_max(tmp_path, sentry_lines, monkeypatch, limit):
    path = tmp_path / "memory.max"
    if limit is not None:
        path.write_text(limit)
    monkeypatch.setattr(sentry, "CGROUP_MEMORY_MAX", path)
    sender, log, _buffer = made_sender(tmp_path / "work", memory_limit=None)
    log({"event": "slice_service_load", "memory_kb": 10 ** 12, "running": 0, "waiting": 0})
    assert (sender.memory_limit, sentry_lines) == (None, [])


def test_a_limit_in_bytes_reads_as_kilobytes(tmp_path):
    (tmp_path / "set").write_text(f"{2 * 1024 ** 3}\n")
    assert sentry.memory_limit_kb(tmp_path / "set") == 2 * 1024 ** 2


def test_the_load_line_carries_the_minutes_drops_faults_and_lines_held(routed, monkeypatch):
    sender, log, _sent, _lines = routed
    log({"event": "slice_service_load", "memory_kb": 1, "running": 0, "waiting": 0})
    monkeypatch.setitem(sentry.ROUTES, "slice_http_refused", lambda line: 1 / 0)
    log(refused("slice.busy"))
    sender.counts["lines_held"] += 3
    log({"event": "slice_service_load", "memory_kb": 1, "running": 0, "waiting": 0})
    log({"event": "slice_service_load", "memory_kb": 1, "running": 0, "waiting": 0})
    loads = [line for line in log._sink.read(0)["lines"] if line["event"] == "slice_service_load"]
    assert [(line["sentry_drops"], line["route_faults"], line["lines_held"]) for line in loads] == \
        [(0, 0, 0), (0, 1, 3), (0, 0, 0)]


@pytest.mark.parametrize("event", ["slice_service_started", "slice_service_stopping", "slice_service_stopped",
                                   "slice_service_answers_cut"])
def test_the_service_lines_are_container_lines(routed, event):
    _sender, log, sent, lines = routed
    log({"event": event, "how": "drained"})
    (line,) = lines
    assert line["kind"] == "container" and sent == []
    assert line["level"] == ("warn" if event == "slice_service_answers_cut" else "info")


@pytest.mark.parametrize("line", [{"event": "slice_repeat", "job": "j1"},
                                  {"event": "part_upload", "state": "stored", "sha256": "ab"},
                                  {"event": "part_upload", "state": "stored_again"},
                                  finished(state="file_deleted"), finished(state="expired"),
                                  finished(state="cancelling")])
def test_every_other_line_sends_nothing(routed, line):
    _sender, log, sent, lines = routed
    log(line)
    assert (sent, lines) == ([], [])


# -- Placement failures (decision 22) -------------------------------------------------------

@pytest.mark.parametrize("code", sentry.PLACEMENT_CODES)
def test_a_placement_failure_gives_no_error_and_no_text_that_names_the_part(routed, code):
    _sender, log, sent, lines = routed
    texts = {"error_detail": f"{PART} #1 is too close to {PART} #2", "orca_reason": f"object {PART} failed",
             "orca_sentence": f"{PART} has a gap"}
    if errors.CODES[code][0] == "checking":
        log(refused(code, event="slice_job", distance_mm=1.5, **texts))
    else:
        log(finished(code=code, distance_mm=1.5, **texts))
    assert sent == []
    (line,) = lines
    assert line["attributes"]["code" if line["kind"] == "user_failure" else "error_code"] == code
    assert line["kind"] in ("user_failure", "run")
    assert not set(texts) & set(line["attributes"])
    assert PART not in json.dumps(line)


# -- An exception in a route, and in the sweeper, from the real code ------------------------

def test_an_exception_in_a_route_gives_one_unexpected_failure_with_its_message_and_frames(tmp_path, sentry_sent):
    app = create_app(tmp_path / "work", start_sweeper=False)
    pool = app.extensions["penguin_slice_pool"]

    def listing_fails():
        raise KeyError(PART)
    pool.listing = listing_fails
    answer = in_full(app.test_client()).get("/slices")
    assert answer.status_code == 500 and answer.get_json()["code"] == "slice.unexpected"
    (error,) = sentry_sent
    assert error["message"] == "Unexpected failure: KeyError in listing_fails (slice service)"
    assert error["fingerprint"] == ["slice", "KeyError", "test_sentry_rows.py", "listing_fails"]
    (value,) = error["exception"]["values"]
    assert value["type"] == "KeyError" and PART in value["value"]
    assert [f["function"] for f in value["stacktrace"]["frames"]][-1] == "listing_fails"
    assert error["extra"]["subject"] == "GET /slices" and error["extra"]["incident"]


def test_an_exception_in_the_sweeper_gives_one_error_from_its_line(tmp_path, sentry_sent):
    sender, log, _buffer = made_sender(tmp_path / "work")
    pool = JobPool(slice_worker, error_report=errors.error_report, cleanup=remove_job_files, log=log)
    pool.sweep = lambda: 1 / 0
    ticks = ManualTicks()
    thread = pool.start_sweeper(wait=ticks)
    ticks.tick()
    ticks.tick()
    ticks.stop()
    thread.join()
    (error,) = sentry_sent
    assert error["message"] == "Sweep failed: slice_sweeper_error (slice service)"


def test_a_line_through_an_apps_own_log_reaches_the_sender(tmp_path, sentry_sent):
    app = create_app(tmp_path / "work", start_sweeper=False, log=LogBuffer())
    assert isinstance(app.extensions["penguin_slice_log"], SafeLog)
    app.test_client().get("/slices/j1")                     # no user key: slice.no_user_key
    (error,) = sentry_sent
    assert error["fingerprint"] == ["slice", "slice.no_user_key", "/slices/<job>"]
    assert USER_KEY not in json.dumps(error)
