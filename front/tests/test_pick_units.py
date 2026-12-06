"""The units of a part: inches give `in`, exported in inches; every other answer, an
unreadable one and a failed call give `mm`, with the reason; the units call never fails a
pick but for `402` (README-details.md, "A pick into a part"). The readings themselves are
tested in tests/test_pick_reading.py."""

import pytest

from onshape_standin import _example
from panel_helpers import post_pick
from pick_fixtures import *  # noqa: F403 - the fixtures


def exported_units(onshape):
    return onshape.stepped("export")[0]["query"]["units"]


@pytest.mark.parametrize("answer, units, sent, why", [
    (_example("unitinfo-inch.json"), "in", "inch", "inch"),
    (_example("unitinfo-millimeter.json"), "mm", "millimeter", "not_inch"),
    ({"defaultUnits": "?"}, "mm", "millimeter", "unreadable"),
])
def test_the_documents_units_name_the_parts_and_the_exports(client, onshape, log, answer,
                                                           units, sent, why):
    onshape.units = answer
    response = post_pick(client)
    assert response.headers["X-PenguinSlicer-Part-Units"] == units
    assert exported_units(onshape) == sent
    line = log.events("pick")[0]
    assert (line["units"], line["units_why"]) == (units, why)


@pytest.mark.parametrize("status", [403, 404, 429, 500, 503])
def test_a_failed_units_call_gives_millimetres(client, onshape, log, status):
    onshape.plan("units", status, {"message": "no"})
    response = post_pick(client)
    assert response.status_code == 200
    assert response.headers["X-PenguinSlicer-Part-Units"] == "mm"
    assert log.events("pick")[0]["units_why"] == "failed"


def test_units_that_get_no_answer_give_millimetres(app, client, log, monkeypatch):
    from test_pick_refusals import time_out_at

    time_out_at(app, monkeypatch, "units")
    response = post_pick(client)
    assert response.headers["X-PenguinSlicer-Part-Units"] == "mm"
    assert log.events("pick")[0]["units_why"] == "failed"


def test_a_units_call_past_the_picks_bound_ends_the_pick(client, onshape, clock):
    onshape.on_call["units"] = lambda: clock.advance(61)
    assert post_pick(client).get_json()["code"] == "onshape.took_too_long"


def test_a_spent_allowance_at_the_units_call_fails_the_pick(client, onshape):
    onshape.plan("units", 402, {"message": "Payment required"})
    assert post_pick(client).get_json()["code"] == "onshape.allowance_spent"


def test_failed_units_are_not_kept(client, onshape):
    onshape.plan("units", 500, {})
    post_pick(client)
    post_pick(client)
    assert len(onshape.stepped("units")) == 2
