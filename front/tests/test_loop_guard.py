"""The loop guard on the calls to Onshape (retrying.LoopGuard at onshape.Onshape.ask;
README-details.md, "The loop guard"): a runaway caller is refused at the ceiling, unmade, as
`onshape.asked_too_often`, with one `loop_guard_tripped` line a trip; honest use never trips;
and the reports `errors` and `panel` show a trip prominently."""

import pytest

from front_helpers import Lines
from penguin_front import log_reading, retrying
from penguin_front.errors import FrontError
from penguin_front.onshape import Onshape


def test_a_runaway_key_is_refused_past_its_ceiling_until_the_window_has_room(clock):
    guard = retrying.LoopGuard(clock, ceiling=3, window_s=60)
    assert [guard.check("u")[0] for _ in range(5)] == [True, True, True, False, False]
    assert [guard.check("u")[1] for _ in range(2)] == [False, False], "the trip told once"
    assert guard.check("other")[0]
    clock.advance(61)
    assert guard.check("u") == (True, False, 1)


def test_honest_use_never_trips(clock):
    guard = retrying.LoopGuard(clock, retrying.GUARD_ONSHAPE_PER_USER)
    # 30 picks a minute at 8 calls each, for ten minutes
    for _ in range(10 * 30):
        for _call in range(8):
            assert guard.check("u")[0]
        clock.advance(2)


def test_a_call_past_the_guard_is_refused_unmade_with_one_line_a_trip(clock):
    log = Lines()
    client = Onshape(client_id="x", client_secret="y", redirect_uri="http://127.0.0.1/cb",
                     log=log, clock=clock, api_url="http://127.0.0.1:9")
    client._guards["page"] = retrying.LoopGuard(clock, ceiling=2)
    for _ in range(2):
        client._guarded("bom", "u", "p")
    for _ in range(3):
        with pytest.raises(FrontError) as refused:
            client._guarded("bom", "u", "p")
    assert refused.value.code == "onshape.asked_too_often"
    assert "the loop guard" in refused.value.report["detail"]
    [line] = log.events("loop_guard_tripped")
    assert (line["scope"], line["step"], line["page_id"], line["count"]) == ("page", "bom", "p", 2)


def at(time, **line):
    return log_reading.moment_of(time), {"time": time, **line}


def test_the_reports_show_a_trip_first():
    lines = [at("2026-12-06T18:00:00Z", component="front", event="loop_guard_tripped",
                where="onshape", page_id="7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"),
             at("2026-12-06T18:00:01Z", component="wizard", event="failure_report",
                what="loop_guard_tripped", page="7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"),
             at("2026-12-06T18:00:02Z", component="front", event="error",
                code="front.unexpected")]
    errors = log_reading.report_errors(lines)
    assert errors[0].startswith("      2  LOOP GUARD TRIPPED")
    panel = log_reading.report_panel(lines)
    assert panel[1] == "  LOOP GUARD TRIPPED 2 times: something on this page repeated without " \
                       "bound and was stopped"
