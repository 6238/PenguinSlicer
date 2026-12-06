"""A different person at the same browser (contracts/wizard-front-server.md, "Inside
Onshape's panel", "A different person"): an `X-PenguinSlicer-Onshape-User` other than the
cookie's user is answered as not signed in, and recorded by the two ids' shapes."""

import pytest

from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from panel_helpers import OTHER_PAGE_ID, panel_app, panel_headers, signed_in

OTHER_USER = "5F0C2A9E1B7D4C3A8E6F1234"


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def client(tmp_path, clock, log, onshape):
    return signed_in(panel_app(tmp_path, clock, log, onshape), onshape)


def test_another_user_is_answered_not_signed_in_and_recorded_by_shape(client, log, onshape):
    answer = client.get("/api/me", headers=panel_headers(
        group=None, **{"X-PenguinSlicer-Onshape-User": OTHER_USER}))
    assert answer.status_code == 401
    assert answer.get_json()["code"] == "front.not_signed_in"
    [line] = log.events("panel_user_mismatch")
    assert line == {"event": "panel_user_mismatch", "page_id": OTHER_PAGE_ID,
                    "user_key": onshape.user["id"],
                    "panel_user": {"length": 24, "classes": ["digit", "upper"],
                                   "unfilled": False},
                    "user": {"length": 24, "classes": ["digit", "lower"], "unfilled": False},
                    "method": "GET", "path": "/api/me"}
    assert OTHER_USER not in str(line)
    assert log.events("error")[-1]["page_id"] == OTHER_PAGE_ID


def test_the_same_user_in_another_letter_case_is_the_same_user(client, onshape):
    answer = client.get("/api/me", headers={
        "X-PenguinSlicer-Onshape-User": onshape.user["id"].upper()})
    assert answer.status_code == 200


@pytest.mark.parametrize("value", ["", "{$userId}", "5f0c2a9e1b7d4c3a8e6f123", "someone"])
def test_a_value_of_another_form_is_ignored(client, log, value):
    assert client.get("/api/me", headers={"X-PenguinSlicer-Onshape-User": value}) \
        .status_code == 200
    assert log.events("panel_user_mismatch") == []


def test_every_api_request_is_held_to_it_but_the_pages_lines(client, log, onshape):
    other = {"X-PenguinSlicer-Onshape-User": OTHER_USER}
    pick = client.post("/api/onshape/parts", json={}, headers=panel_headers(**other))
    assert pick.status_code == 401
    lines = client.post("/api/onshape/lines", json={"lines": [
        {"seq": 1, "at_ms": 1, "kind": "width", "width_px": 300}]},
        headers=panel_headers(**other))
    assert lines.status_code == 204
    assert log.events("panel_width")[0]["user_key"] == onshape.user["id"]
    # A page is not an /api/ request.
    assert client.get("/?in=onshape", headers=other).status_code == 200
