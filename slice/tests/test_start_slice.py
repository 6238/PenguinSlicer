"""The start-up slice (slice/README-details.md, "The start-up slice"): before a slice service
process answers its health check as healthy it slices one small built-in plate the way a slice
job is sliced; until that slice has succeeded `GET /health` answers 503 with its state and
reason, and a failure keeps it so, with one log line holding Orca's reason, which the Sentry
sender sends as the failure at start.

Each failure is made on purpose with the stand-in Orca (Orca missing, Orca exiting non-zero,
Orca that cannot read a profile, the slice past its time, the scratch folder not writable),
first through `StartSlice.run` itself, then once through `serve` for the wiring. Nothing waits
a duration: the time limit is a timer the test fires, and every wait is on an event behind
FAILSAFE_S."""
import json
import os
import signal
import threading

import pytest

from helpers import CONTRACTS, FAILSAFE_S, PassedBoundTimer, install_fake_orca, open_gate
from penguin_slice import __main__ as cli
from penguin_slice import jobs, limits, sentry, start_slice, web
from penguin_slice.jobs import JobPool
from penguin_slice.limits import SettingError
from penguin_slice.slicer import Stop
from penguin_slice.start_slice import START_SLICE_TIME_LIMIT_S, StartSlice
from test_serve_stop import event, serve_with

EXAMPLES = CONTRACTS / "examples" / "slice-http"


@pytest.fixture(autouse=True)
def nothing_gathers(monkeypatch):
    """serve's wait for its lines to be gathered meets its bound at once: no test here gathers."""
    monkeypatch.setattr(cli, "TIMER", PassedBoundTimer)


@pytest.fixture
def work(tmp_path):
    folder = tmp_path / "work"
    folder.mkdir()
    return folder


def health(check):
    status, body = check.health()
    return status, json.loads(body)


def left_in(work):
    """What the start-up slice may have left in the work folder: every entry, recursively."""
    return sorted(str(path.relative_to(work)) for path in work.rglob("*"))


def run(check, work, on_progress=None):
    lines = []
    outcome = check.run(work, lines.append, on_progress=on_progress)
    return outcome, lines


class Stages:
    """An on_progress that lets a test wait until the slice reaches a stage."""

    def __init__(self):
        self.seen, self._changed = [], threading.Condition()

    def __call__(self, stage, fraction=None, message=None):
        with self._changed:
            self.seen.append(stage)
            self._changed.notify_all()

    def wait_for(self, stage):
        with self._changed:
            assert self._changed.wait_for(lambda: stage in self.seen, FAILSAFE_S), f"never reached {stage}"


# -- the start-up slice itself -------------------------------------------------------------------

def test_until_it_has_run_the_health_check_answers_starting_with_its_reason():
    status, body = health(StartSlice(version="20261205T221405Z-1a2b3c4"))
    assert status == 503
    assert body == json.loads((EXAMPLES / "health-starting.json").read_text())


def test_without_a_start_up_slice_the_health_check_answers_healthy_at_once():
    status, body = health(StartSlice(version="v", pending=False))
    assert (status, body) == (200, {"version": "v"})


def test_it_slices_the_built_in_plate_through_a_slice_jobs_own_code_and_turns_healthy(work, tmp_path,
                                                                                       monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    called = []
    real = web.slice_worker

    def worker(job_id, configuration, context):
        called.append(configuration)
        return real(job_id, configuration, context)
    monkeypatch.setattr(web, "slice_worker", worker)
    check = StartSlice(version="v")
    outcome, lines = run(check, work)
    assert outcome == "ok"
    assert health(check) == (200, {"version": "v"})
    (configuration,) = called
    # The built-in default's printer type and nozzle, its first filament and its Layers, as
    # stage 1 works them out from the catalog; one instance of the sample part; no changes.
    assert (configuration.printer, configuration.filament, configuration.process) == (
        "Bambu Lab H2S 0.6 nozzle", "Generic PETG @BBL H2S", "0.24mm Balanced Quality @BBL H2S 0.6 nozzle")
    assert configuration.describe()["nozzle_flow"] == "high_flow"
    assert len(configuration.instances) == 1 and configuration.overrides == {}
    assert configuration.time_limit_s == START_SLICE_TIME_LIMIT_S
    assert configuration.work_dir.parent == work               # a slice job's own folder of the work folder
    (line,) = lines
    assert line["event"] == "slice_service_start_slice" and line["outcome"] == "ok"
    assert line["start_slice_s"] >= 0 and line["sliced_bytes"] > 0
    assert left_in(work) == []                                 # no job, no part, no sliced file left


@pytest.mark.parametrize("mode, code, said", [
    ("exit_bare", "slice.orca_failed", "fake orca: giving up"),
    ("profile_denied", "slice.orca_crashed", "Permission denied"),
])
def test_an_orca_that_fails_leaves_it_not_healthy_with_orcas_reason(work, tmp_path, monkeypatch, mode, code, said):
    install_fake_orca(tmp_path, monkeypatch, mode)
    check = StartSlice(version="v")
    outcome, lines = run(check, work)
    assert outcome == "failed"
    status, body = health(check)
    assert status == 503 and body["state"] == "failed" and body["version"] == "v"
    assert body["reason"].startswith(f"the start-up slice failed with {code}: ") and said in body["reason"]
    (line,) = lines
    assert line["event"] == "slice_service_start_failed" and line["what"] == "start_slice"
    assert line["error_code"] == code and said in line["orca_reason"]
    assert left_in(work) == []


def test_orca_exiting_non_zero_carries_its_exit_code(work, tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "exit_bare")
    _outcome, (line,) = run(StartSlice(), work)
    assert line["exit_code"] == 1


def test_orca_that_cannot_read_a_profile_carries_its_signal(work, tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "profile_denied")
    _outcome, (line,) = run(StartSlice(), work)
    assert line["signal"] == "SIGABRT"


def test_orca_missing(work, tmp_path, monkeypatch):
    monkeypatch.setenv("PENGUIN_SLICE_ORCA", str(tmp_path / "no-orca-here" / "orca-slicer"))
    check = StartSlice()
    outcome, (line,) = run(check, work)
    assert outcome == "failed" and line["error_code"] == "slice.orca_missing"
    assert "no-orca-here" in line["orca_reason"]
    status, body = health(check)
    assert status == 503 and body["reason"].startswith("the start-up slice failed with slice.orca_missing: ")
    assert left_in(work) == []


def test_a_slice_past_its_time_is_stopped_at_the_start_up_slices_own_limit(work, tmp_path, monkeypatch, timers):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    check, stages, ended = StartSlice(), Stages(), {}
    thread = threading.Thread(target=lambda: ended.update(zip(("outcome", "lines"), run(check, work, stages))),
                              daemon=True)
    thread.start()
    stages.wait_for("slicing_mesh")                      # Orca runs
    (timer,) = timers.made
    assert timer.interval == START_SLICE_TIME_LIMIT_S
    timer.fire()
    thread.join(FAILSAFE_S)
    assert ended["outcome"] == "failed" and ended["lines"][0]["error_code"] == "slice.timeout"
    assert health(check)[1]["reason"].startswith("the start-up slice failed with slice.timeout: ")
    assert left_in(work) == []


def test_a_work_folder_it_cannot_write_in(work, tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    work.chmod(0o500)
    try:
        check = StartSlice()
        outcome, (line,) = run(check, work)
    finally:
        work.chmod(0o700)
    assert outcome == "failed" and line["error_code"] == "slice.scratch_unwritable"
    assert "Permission" in line["orca_reason"]
    assert health(check)[1]["reason"].startswith("the start-up slice failed with slice.scratch_unwritable: ")
    assert left_in(work) == []


def test_a_bug_in_the_start_up_slice_is_a_failure_too(work, monkeypatch):
    def broken(*args, **kwargs):
        raise KeyError("a bug")
    monkeypatch.setattr(start_slice, "read_plate_configuration", broken)
    check = StartSlice()
    outcome, (line,) = run(check, work)
    assert outcome == "failed" and line["error_code"] == "slice.unexpected"
    assert health(check)[0] == 503 and left_in(work) == []


def test_a_stop_while_orca_runs_ends_it_with_nothing_left_and_no_failure(work, tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    check, stages, ended = StartSlice(), Stages(), {}
    thread = threading.Thread(target=lambda: ended.update(zip(("outcome", "lines"), run(check, work, stages))),
                              daemon=True)
    thread.start()
    stages.wait_for("slicing_mesh")
    check.stop_signal.set("shutdown")
    thread.join(FAILSAFE_S)
    assert ended["outcome"] == "stopped"
    assert [line["event"] for line in ended["lines"]] == ["slice_service_start_slice"]
    assert ended["lines"][0]["outcome"] == "stopped"
    status, body = health(check)
    assert status == 503 and body["state"] == "stopped"
    assert left_in(work) == []


def test_a_stop_before_it_begins_starts_no_orca(work, tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    check = StartSlice()
    check.stop_signal.set("shutdown")
    outcome, (line,) = run(check, work)
    assert outcome == "stopped" and line["outcome"] == "stopped"
    assert left_in(work) == []


def test_the_failed_answer_is_the_contracts_example_in_shape():
    example = json.loads((EXAMPLES / "health-failed.json").read_text())
    check = StartSlice(version=example["version"])
    check._failed("slice.orca_crashed", "ended by signal 6 (SIGABRT)")
    status, body = health(check)
    assert status == 503 and set(body) == set(example) and body["state"] == example["state"]
    assert example["reason"].startswith("the start-up slice failed with slice.orca_crashed: ")


# -- the line it writes, in Sentry ---------------------------------------------------------------

def test_the_failure_is_the_senders_failure_at_start_with_orcas_reason():
    line = {"event": "slice_service_start_failed", "what": "start_slice", "error_code": "slice.orca_crashed",
            "error_detail": "ended by signal 6", "orca_reason": "Permission denied", "signal": "SIGABRT"}
    (error,) = sentry.outputs_of(line)
    assert error["kind"] == "error"
    assert error["title"] == "Slice service failed at start: start_slice (slice service)"
    assert error["fingerprint"] == ["slice", "start_failed", "start_slice"]
    assert error["fields"]["orca_reason"] == "Permission denied" and error["fields"]["code"] == "slice.orca_crashed"


def test_its_other_lines_are_container_lines():
    (out,) = sentry.outputs_of({"event": "slice_service_start_slice", "outcome": "ok", "start_slice_s": 1.2})
    assert out["level"] == "info"
    assert out["kind"] == "container"


# -- the setting ---------------------------------------------------------------------------------

@pytest.mark.parametrize("value, on", [(None, True), ("", True), ("1", True), ("0", False)])
def test_the_setting_is_on_unless_set_to_0(value, on):
    environ = {} if value is None else {"PENGUIN_SLICE_START_SLICE": value}
    assert limits.start_slice(environ) is on


@pytest.mark.parametrize("value", ["yes", "2", "١", " 1"])
def test_another_value_is_refused_naming_the_setting(value):
    with pytest.raises(SettingError, match="PENGUIN_SLICE_START_SLICE"):
        limits.start_slice({"PENGUIN_SLICE_START_SLICE": value})


# -- the pool's place for Orca -------------------------------------------------------------------

def test_it_takes_one_of_the_pools_places_for_orca_ahead_of_a_user_slice_and_is_no_job():
    release, began, order = threading.Event(), threading.Event(), []

    def start_up():
        began.set()
        assert release.wait(FAILSAFE_S)
        order.append("start-up slice")

    def worker(job_id, payload, context):
        order.append(job_id)
        return {}
    pool = JobPool(worker, max_running=1)
    try:
        pool.run_beside(start_up, Stop())
        assert began.wait(FAILSAFE_S)
        job = pool.submit(user_key="u", plate_id="p", submission_id="s")
        assert pool.get(job)["state"] == "queued"            # waits for the start-up slice's place
        assert [entry["job"] for entry in pool.listing()] == [job]       # the start-up slice is no job
        release.set()
        assert pool.wait(job, 2, timeout=FAILSAFE_S)["state"] == "done"
        assert order == ["start-up slice", job]
    finally:
        release.set()
        pool.shutdown()


@pytest.mark.parametrize("ending", ["stop", "shutdown"])
def test_the_pools_stop_and_shutdown_stop_it(ending):
    pool, stop = JobPool(lambda *args: {}), Stop()
    pool.run_beside(lambda: None, stop)
    getattr(pool, ending)()
    assert stop.reason == "shutdown"
    pool.shutdown()


def test_given_to_a_pool_already_asked_to_stop_it_is_stopped_at_once():
    pool, stop = JobPool(lambda *args: {}), Stop()
    pool.stop()
    pool.run_beside(lambda: None, stop)
    assert stop.reason == "shutdown"
    pool.shutdown()


# -- through serve ------------------------------------------------------------------------------

def health_over(client):
    status, body = client.request("GET", "/health")
    return status, json.loads(body)


def test_serve_is_not_healthy_until_its_start_up_slice_succeeds(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "gate")
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "1")
    seen, stages = {}, Stages()

    class Context(start_slice._Context):          # serve's start-up slice tells the test its stages
        def __init__(self, stop, on_progress):
            super().__init__(stop, stages)
    monkeypatch.setattr(start_slice, "_Context", Context)

    def drive(client, log, returned):
        stages.wait_for("slicing_mesh")                       # Orca runs, held at its gate
        seen["before"] = health_over(client)
        open_gate(tmp_path / "work")
        seen["line"] = log.wait_for(event("slice_service_start_slice", outcome="ok"))
        seen["after"] = health_over(client)
        seen["left"] = [p.name for p in (tmp_path / "work").iterdir() if "start-" in p.name]
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped"))
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    assert seen["before"][0] == 503 and seen["before"][1]["state"] == "starting"
    assert seen["after"] == (200, {"version": None})
    assert seen["left"] == []
    # The health check wrote no line, the 503s included.
    assert not [line for line in log.lines if line.get("event") == "slice_http_refused"]


def test_serve_whose_start_up_slice_fails_stays_not_healthy_and_sends_the_failure(tmp_path, monkeypatch,
                                                                                   sentry_sent):
    install_fake_orca(tmp_path, monkeypatch, "profile_denied")
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "1")
    seen = {}

    def drive(client, log, returned):
        seen["line"] = log.wait_for(event("slice_service_start_failed"))
        seen["health"] = health_over(client)
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped"))
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    assert seen["health"][0] == 503 and seen["health"][1]["state"] == "failed"
    assert "Permission denied" in seen["health"][1]["reason"]
    at_start = [e for e in sentry_sent if "at start" in e["message"]]
    assert [e["message"] for e in at_start] == ["Slice service failed at start: start_slice (slice service)"]
    assert "Permission denied" in at_start[0]["extra"]["orca_reason"]


def test_serve_stopped_during_its_start_up_slice_ends_it_and_leaves_nothing(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "1")

    def drive(client, log, returned):
        log.wait_for(event("slice_service_started"))
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped"))
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0
    events = [line["event"] for line in log.lines]
    assert events.index("slice_service_start_slice") < events.index("slice_service_stopped")
    assert next(line for line in log.lines if line["event"] == "slice_service_start_slice")["outcome"] == "stopped"
    assert [p.name for p in (tmp_path / "work").iterdir() if "start-" in p.name] == []


def test_serve_with_the_setting_off_is_healthy_at_once_and_slices_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "0")
    install_fake_orca(tmp_path, monkeypatch, "abort")             # an Orca that would fail, never run
    seen = {}

    def drive(client, log, returned):
        log.wait_for(event("slice_service_started"))
        seen["health"] = health_over(client)
        os.kill(os.getpid(), signal.SIGTERM)
        log.wait_for(event("slice_service_stopped"))
    code, log, failure = serve_with(tmp_path, monkeypatch, drive)
    assert failure is None, failure
    assert code == 0 and seen["health"] == (200, {"version": None})
    assert not [line for line in log.lines
                if line["event"] in ("slice_service_start_slice", "slice_service_start_failed")]
    assert [p.name for p in (tmp_path / "work").iterdir() if "start-" in p.name] == []


def test_serve_refuses_a_bad_value_of_the_setting_at_start(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "yes")
    err = []

    class Err:
        def write(self, text):
            err.append(text)

        def flush(self):
            pass
    assert cli.main(["serve", "--work", str(tmp_path / "work"), "--port", "0"], stderr=Err()) == 2
    assert "PENGUIN_SLICE_START_SLICE" in "".join(err)


def test_the_fast_suite_runs_serve_without_the_start_up_slice():
    # conftest.py turns it off for every test, so the tests that run serve hold what they held.
    assert os.environ.get("PENGUIN_SLICE_START_SLICE") == "0"


def test_the_start_up_slice_takes_none_of_the_places_a_user_slice_counts():
    # The places a user's slice jobs count (running and waiting) are the same with it as without.
    pool = JobPool(lambda *args: {}, max_running=1, max_queued=0, executor=_Never())
    pool.run_beside(lambda: None, Stop())
    pool.submit(user_key="u", plate_id="a", submission_id="a")
    with pytest.raises(jobs.QueueFull):
        pool.submit(user_key="u", plate_id="b", submission_id="b")


class _Never:
    """An executor that runs nothing."""

    def submit(self, fn):
        return None
