"""The loop guard on the calls to Onshape (retrying.LoopGuard at onshape.Onshape.ask;
README-details.md, "The loop guard"): a runaway caller is refused at the ceiling, unmade, as
`onshape.asked_too_often`, with one `loop_guard_tripped` line a trip; honest use never trips;
and the reports `errors` and `panel` show a trip prominently."""

import pytest

from front_helpers import Lines
from penguin_front import log_reading, retrying
from penguin_front.errors import FrontError
from penguin_front.onshape import Onshape


def test_the_figures_protect_the_years_allowance():
    assert retrying.GUARD_ONSHAPE_PER_USER == ((40, 10), (120, 60))
    assert retrying.GUARD_ONSHAPE_PER_PAGE == ((100, 60),)
    assert retrying.GUARD_USER_LATCH_S == 600


def test_a_runaway_key_trips_and_stays_refused_until_its_latch_ends(clock):
    guard = retrying.LoopGuard(clock, limits=((3, 10), (5, 60)), latch_s=600)
    assert [guard.check("u").allowed for _ in range(5)] == [True, True, True, False, False]
    assert [guard.check("u").first for _ in range(2)] == [False, False], "the trip told once"
    assert guard.check("other").allowed
    clock.advance(61)
    tripped = guard.check("u")
    assert not tripped.allowed, "latched: an empty window does not reopen it"
    assert tripped.until == clock.now() - 61 + 600
    clock.advance(600)
    assert guard.check("u").allowed


def test_the_longer_window_trips_too(clock):
    guard = retrying.LoopGuard(clock, limits=((3, 10), (5, 60)), latch_s=600)
    allowed = []
    for _ in range(8):
        allowed.append(guard.check("u").allowed)
        clock.advance(4)                     # under the 10 s ceiling, over the 60 s one
    assert allowed == [True] * 5 + [False] * 3


def test_a_page_latched_with_no_end_stays_refused(clock):
    guard = retrying.LoopGuard(clock, limits=((2, 60),), latch_s=None)
    for _ in range(3):
        guard.check("p")
    clock.advance(10_000)
    check = guard.check("p")
    assert not check.allowed and check.until is None


def test_honest_use_never_trips(clock):
    user = retrying.LoopGuard(clock, retrying.GUARD_ONSHAPE_PER_USER,
                              latch_s=retrying.GUARD_USER_LATCH_S)
    page = retrying.LoopGuard(clock, retrying.GUARD_ONSHAPE_PER_PAGE, latch_s=None)
    # three first clicks at once, about 21 calls, then a click every 20 s at 7 calls, for
    # ten minutes
    for _ in range(21):
        assert user.check("u").allowed and page.check("p").allowed
    for _ in range(30):
        clock.advance(20)
        for _call in range(7):
            assert user.check("u").allowed and page.check("p").allowed


def test_a_call_past_the_guard_is_refused_unmade_with_one_line_a_trip(clock):
    log = Lines()
    client = Onshape(client_id="x", client_secret="y", redirect_uri="http://127.0.0.1/cb",
                     log=log, clock=clock, api_url="http://127.0.0.1:9")
    client._guards["user"] = retrying.LoopGuard(clock, limits=((2, 10),), latch_s=600)
    for _ in range(2):
        client._guarded("bom", "u", "p")
    for _ in range(3):
        with pytest.raises(FrontError) as refused:
            client._guarded("bom", "u", "p")
    assert refused.value.code == "onshape.asked_too_often"
    assert "the loop guard" in refused.value.report["detail"]
    [line] = log.events("loop_guard_tripped")
    assert (line["scope"], line["step"], line["user_key"], line["count"]) == ("user", "bom", "u", 3)
    assert line["until"].endswith("Z")


def at(time, **line):
    return log_reading.moment_of(time), {"time": time, **line}


def test_the_panel_report_shows_a_trip_first():
    # The report `errors` that put a trip first is retired: a trip is a Sentry error now (the
    # Sentry design's details, "Where each stream goes"); the page's story still leads with it.
    lines = [at("2026-12-06T18:00:00Z", component="front", event="loop_guard_tripped",
                where="onshape", page_id="7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"),
             at("2026-12-06T18:00:01Z", component="wizard", event="failure_report",
                what="loop_guard_tripped", page="7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"),
             at("2026-12-06T18:00:02Z", component="front", event="error",
                code="front.unexpected")]
    panel = log_reading.report_panel(lines)
    assert panel[1] == "  LOOP GUARD TRIPPED 2 times: something on this page repeated without " \
                       "bound and was stopped"
