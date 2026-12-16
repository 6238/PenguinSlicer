"""J3, a join test of the Sentry plan (docs/plans/2026-12-16-sentry-plan.md, "Join tests"):
each new line of the front server, written by the real code that writes it, reaches the fake
sender as its row of `sentry.ROUTES` says.

What no faster test can show: the tests of the new lines (test_newest.py,
test_slice_lost.py, test_signing_in_failing.py, test_failure_check.py,
test_requests_timing.py, test_sweep_runs.py) read each line at the log, with no sender; the
sender's row tests (test_sentry_rows.py) route lines written by hand. Only here does a line
the real code writes, with the fields that code gives it, meet the real row, so a field the
writer and the router name differently fails here and nowhere else.

On the fake clock, against the stand-ins for the slice service and for Onshape; nothing
waits on a real interval."""

import io

import pytest
from flask import request

from front_helpers import shut, sign_in
from front_lines_helpers import Refusing, application, buffered, context_of
from onshape_standin import OnshapeStandIn
from penguin_front import sentry
from penguin_front.identity import signed_in
from penguin_front.log import Log
from test_newest import _record_of_before
from test_signing_in import signing_in_app, trip
from test_slice_lost import ended

USER, GROUP = "dev-user", "dev-group"


class RoutedLog(Log):
    """The real log, its every line routed to the application's sender, and kept for the
    test as written."""

    def __init__(self, clock, bucket):
        super().__init__(clock, io.StringIO(), bucket)
        self.lines = []

    def write_as(self, component, event, printed=True, /, **fields):
        written = super().write_as(component, event, printed, **fields)
        self.lines.append(written)
        return written

    def events(self, event):
        return [line for line in self.lines if line["event"] == event]


@pytest.fixture
def state(tmp_path, clock):
    return Refusing(tmp_path / "state", clock)


@pytest.fixture
def log(tmp_path, clock):
    return RoutedLog(clock, Refusing(tmp_path / "log", clock))


@pytest.fixture
def app(tmp_path, clock, log, state, standin):
    app = buffered(application(tmp_path, clock, log=log, state_bucket=state,
                               PENGUIN_SLICE_URL=standin.url))
    context_of(app)["sentry"].record_read = True

    @app.get("/test/slow/<thing>")
    def slow(thing):
        signed_in()
        clock.advance(float(request.args.get("s", "2")))
        return {"thing": thing}

    yield app
    shut(app, standin)


def errors(sent, fingerprint):
    return [event for event in sent if event["fingerprint"] == fingerprint]


def lines_of(lines, kind, **attributes):
    return [line for line in lines if line["attributes"]["kind"] == kind
            and all(line["attributes"].get(k) == v for k, v in attributes.items())]


def test_a_front_server_that_crashed_and_came_back_sends_the_restart_error(
        app, state, clock, sentry_sent):
    _record_of_before(state, clock, age_s=3 * 3600)
    assert context_of(app)["newest"].claim()
    [error] = errors(sentry_sent, ["front", "restarted_without_stop"])
    # The times as the line writes them, in Pacific: last seen at 11:14, seen gone at 14:14.
    assert "11:14" in error["message"] and "14:14" in error["message"], error["message"]
    assert "unknown" not in error["message"]


def test_a_slice_job_lost_sends_its_finish_line_and_its_error(app, sentry_sent, sentry_lines):
    follower = context_of(app)["follower"]
    follower.follow(USER, "j9", GROUP)              # the stand-in knows no such slice job
    ended(follower, "j9")
    [finish] = lines_of(sentry_lines, "run", work="slice_job", event="finish")
    assert (finish["attributes"]["outcome"], finish["attributes"]["job"]) == ("lost", "j9")
    [error] = errors(sentry_sent, ["front", "slice_job_lost"])
    assert error["extra"]["jobs"] == ["j9"]


def test_sign_in_failing_sends_one_error(tmp_path, clock, sentry_sent):
    onshape = OnshapeStandIn()
    onshape.start()
    try:
        log = RoutedLog(clock, Refusing(tmp_path / "log", clock))
        app = signing_in_app(tmp_path, clock, log, onshape)
        context_of(app)["sentry"].record_read = True
        client = app.test_client()
        onshape.refuse_codes = True
        for _ in range(3):
            trip(client, onshape)
    finally:
        onshape.stop()
    [error] = errors(sentry_sent, ["front", "sign_in_failing"])
    assert error["extra"]["codes"] == ["front.sign_in_failed"] * 3


def test_late_then_failing_background_work_each_send_an_error(app, state, clock,
                                                              sentry_sent):
    check = context_of(app)["failure_check"]
    check.run()
    clock.advance(1501)
    check.run()
    [late] = errors(sentry_sent, ["front", "background_work_late", "sweep"])
    assert "has not finished for 25 minutes" in late["message"]
    state.refuse_reads = True
    context_of(app)["sweeper"].sweep()
    clock.advance(10)
    check.run()
    assert errors(sentry_sent, ["front", "background_work_failing", "sweep"])


def test_slow_and_summary_lines_within_their_ceiling_and_an_early_warning_once(
        app, clock, sentry_lines, monkeypatch):
    monkeypatch.setitem(sentry.CEILINGS, "slow", 3)
    client = app.test_client()
    sign_in(client)
    timing = context_of(app)["requests_timing"]
    for _ in range(10):
        client.get("/test/slow/x?s=5.5")           # each past the page's 1 s
    timing.summarise()
    slow = lines_of(sentry_lines, "slow")
    assert len(slow) == 3 and {line["attributes"]["type"] for line in slow} == {"page"}
    assert "x" not in slow[0]["attributes"]["route"].split("/")
    assert lines_of(sentry_lines, "summary", type="page")
    assert len(lines_of(sentry_lines, "early_warning", warning="requests-slow")) == 1
    for _ in range(10):
        client.get("/test/slow/x?s=6")
    timing.summarise()                                 # still standing: not sent again
    assert len(lines_of(sentry_lines, "early_warning", warning="requests-slow")) == 1


def test_the_sweeps_finish_line_carries_the_senders_counts(app, log, sentry_lines):
    log.write("error", code="front.no_such_request", status=404)     # an unsigned error
    context_of(app)["sweeper"].sweep()
    [finish] = lines_of(sentry_lines, "run", work="sweep", event="finish")
    assert finish["attributes"]["outcome"] == "ok"
    assert '"front.no_such_request": 1' in finish["attributes"]["unsigned_errors"]
