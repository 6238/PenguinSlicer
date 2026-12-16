"""The failure check (the Sentry design's details, "The failure check"): every minute, each
background work late after its limit, failing after a failed run, recovered when it leaves the
list, on the fake clock; and the joints report's `failing`."""

from types import SimpleNamespace

import pytest

from front_fakes import START
from front_lines_helpers import BucketLines, Refusing, application, context_of, of_work
from penguin_front import failure_check
from penguin_front.joints import moment

LATE, FAILING, RECOVERED = ("background_work_late", "background_work_failing",
                            "background_work_recovered")


@pytest.fixture
def state(tmp_path, clock):
    return Refusing(tmp_path / "state", clock)


@pytest.fixture
def log(tmp_path, clock):
    return BucketLines(Refusing(tmp_path / "log", clock))


@pytest.fixture
def app(tmp_path, clock, log, state):
    return application(tmp_path, clock, log=log, state_bucket=state)


@pytest.fixture
def check(app):
    return context_of(app)["failure_check"]


def test_the_limits_are_the_designs():
    assert failure_check.LIMITS_S == {"sweep": 1500, "log_file": 180, "slice_log": 60,
                                      "relay": 60}
    assert failure_check.FAILURE_CHECK_S == 60


def test_the_check_is_a_loop_of_the_background_work(app, check):
    ctx = context_of(app)
    assert check.loop in ctx["loops"] and check.loop.seconds == 60
    assert check.loop.name == "failure_check"


def test_the_sweep_is_late_after_its_limit_from_the_start_then_from_its_last_finish(
        app, check, log, clock):
    check.run()
    clock.advance(1500)
    check.run()
    assert of_work(log, LATE, "sweep") == []
    clock.advance(1)
    check.run()
    assert of_work(log, LATE, "sweep") == [{"event": LATE, "work": "sweep",
                                            "since": moment(START), "limit_s": 1500}]
    check.run()                                     # still late: said once
    assert len(of_work(log, LATE, "sweep")) == 1
    context_of(app)["sweeper"].sweep()
    check.run()
    assert of_work(log, RECOVERED, "sweep") == [{"event": RECOVERED, "work": "sweep",
                                                 "since": moment(START), "limit_s": 1500}]


def test_the_sweep_is_failing_after_a_failed_run_and_recovers_after_a_good_one(
        app, check, log, state, clock):
    check.run()
    state.refuse_reads = True
    context_of(app)["sweeper"].sweep()
    clock.advance(10)
    check.run()
    assert of_work(log, FAILING, "sweep") == [{"event": FAILING, "work": "sweep",
                                               "since": moment(START), "limit_s": 1500}]
    state.refuse_reads = False
    context_of(app)["sweeper"].sweep()
    check.run()
    assert len(of_work(log, RECOVERED, "sweep")) == 1


def test_the_log_file_is_late_after_three_minutes_and_failing_after_a_refused_write(
        check, log, clock):
    check.run()
    log.bucket.put("2026/11/27/221405-00000000.jsonl", b"{}\n")
    clock.advance(180)
    check.run()
    assert of_work(log, LATE, "log_file") == []
    clock.advance(1)
    check.run()
    assert of_work(log, LATE, "log_file")[0]["since"] == moment(START)
    log.bucket.refuse_writes = True
    with pytest.raises(Exception):
        log.bucket.put("2026/11/27/221706-00000000.jsonl", b"{}\n")
    check.run()
    assert of_work(log, FAILING, "log_file") == [{"event": FAILING, "work": "log_file",
                                                  "since": moment(START + 181),
                                                  "limit_s": 180}]
    log.bucket.refuse_writes = False
    log.bucket.put("2026/11/27/221707-00000000.jsonl", b"{}\n")
    check.run()
    assert len(of_work(log, RECOVERED, "log_file")) == 1


def test_the_gathering_is_late_after_a_minute_but_not_judged_while_the_slice_service_is_silent(
        app, check, log, clock):
    gatherer = context_of(app)["gatherer"]
    check.run()
    gatherer.last_gathered = START + 30
    clock.advance(90)
    check.run()
    assert of_work(log, LATE, "slice_log") == []
    clock.advance(1)
    gatherer._unavailable = True                    # slice_log_unavailable stands: its error
    check.run()
    assert of_work(log, LATE, "slice_log") == []
    gatherer._unavailable = False
    check.run()
    assert of_work(log, LATE, "slice_log") == [{"event": LATE, "work": "slice_log",
                                                "since": moment(START + 30), "limit_s": 60}]


def test_the_relays_rounds_are_judged_by_their_last_tick(app, check, log, clock):
    ctx = context_of(app)
    ctx["relay"] = SimpleNamespace(last_tick_at=None)
    check.run()
    ctx["relay"].last_tick_at = START + 20
    clock.advance(80)
    check.run()
    assert of_work(log, LATE, "relay") == []
    clock.advance(1)
    check.run()
    assert of_work(log, LATE, "relay") == [{"event": LATE, "work": "relay",
                                            "since": moment(START + 20), "limit_s": 60}]
    ctx["relay"].last_tick_at = START + 81
    check.run()
    assert len(of_work(log, RECOVERED, "relay")) == 1


def test_a_relay_that_tells_no_tick_is_not_judged(app, check, log, clock):
    context_of(app)["relay"] = SimpleNamespace()
    check.run()
    clock.advance(3600)
    check.run()
    assert of_work(log, LATE, "relay") == []


def test_a_stood_down_front_server_runs_no_check_and_reports_nothing_failing(
        app, check, log, clock):
    context_of(app)["newest"]._stood_down = True
    check.run()
    clock.advance(3600)
    check.run()
    assert log.events(LATE) == [] and check.failing() == []


def test_failing_lists_each_work_late_or_failing_with_its_since(app, check, state, clock):
    assert check.failing() == []                    # before its first run, nothing judged
    check.run()
    state.refuse_reads = True
    context_of(app)["sweeper"].sweep()
    clock.advance(61)
    assert check.failing() == [
        {"work": "sweep", "reason": "failing", "since": moment(START)},
        {"work": "slice_log", "reason": "late", "since": moment(START)}]
    clock.advance(120)
    assert {"work": "log_file", "reason": "late", "since": moment(START)} in check.failing()
