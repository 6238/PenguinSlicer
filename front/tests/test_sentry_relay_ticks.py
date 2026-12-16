"""J5, a join test of the Sentry plan (docs/plans/2026-12-16-sentry-plan.md, "Join tests"): the
real relay's `last_tick_at`, left past its limit, gives `background_work_late` for the relay's
rounds, and that line's error reaches the fake sender.

What no faster test can show: the failure check's test judges the relay's rounds against a
stand-in exposing `last_tick_at`, and the relay's test holds that `last_tick_at` moves after
each finished tick; only here does the front server's check read the attribute of the relay
the front server really runs.

On the fake clock: the relay's rounds are run by the test (`tick`), never by its thread, and
time passes only when the test moves the clock. A tick that keeps failing finishes none, so
it is judged late, never failing (failure_check.py says why)."""

import penguin_delivery_relay as real
import pytest
from front_lines_helpers import Refusing, application, context_of
from penguin_front import failure_check
from test_sentry_front_lines import RoutedLog

LATE = "background_work_late"


@pytest.fixture
def app(tmp_path, clock, standin):
    log = RoutedLog(clock, Refusing(tmp_path / "log", clock))
    app = application(tmp_path, clock, log=log, state_bucket=Refusing(tmp_path / "state", clock),
                      relay_package=real, PENGUIN_SLICE_URL=standin.url)
    context_of(app)["sentry"].record_read = True
    return app


def test_the_real_relays_rounds_left_past_their_limit_are_late(app, clock, sentry_sent):
    ctx = context_of(app)
    relay, check, log = ctx["relay"], ctx["failure_check"], ctx["log"]
    assert isinstance(relay, real.Relay)
    relay.tick()
    assert relay.last_tick_at == clock.now()
    clock.advance(failure_check.LIMITS_S["relay"])
    check.run()
    assert [line for line in log.events(LATE) if line["work"] == "relay"] == []
    clock.advance(1)
    check.run()
    [late] = [line for line in log.events(LATE) if line["work"] == "relay"]
    assert late["limit_s"] == failure_check.LIMITS_S["relay"]
    assert [event for event in sentry_sent
            if event["fingerprint"] == ["front", "background_work_late", "relay"]]
    relay.tick()                                    # a round finishes again: recovered
    check.run()
    assert [line for line in log.events("background_work_recovered")
            if line["work"] == "relay"]
