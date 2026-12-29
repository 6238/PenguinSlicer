"""Onshape asking PenguinSlicer to wait: a `429` with a `Retry-After` (onshape.AskedWaits;
README-details.md, "Onshape asking to wait"). However long the wait, nothing calls Onshape for
that user before its end: not a pick, a renewal, the groups read again, nor a sign-in."""

import json
from email.utils import formatdate

import pytest

import test_signin_window as window
from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from panel_helpers import pick_body, post_pick
from penguin_front import plain_pages
from penguin_front.onshape import AskedWaits, wait_given
from penguin_front.signing_in import WAIT_COOKIE
from test_signing_in import signing_in_app, trip

PANEL = {"X-PenguinSlicer-In": "onshape", "X-PenguinSlicer-Page-Id": "0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e"}
LONG = {"Retry-After": "7200"}


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def client(tmp_path, clock, onshape):
    return signing_in_app(tmp_path, clock, Lines(), onshape).test_client()


@pytest.fixture
def signed_in(client, onshape):
    assert trip(client, onshape).status_code == 302
    return client


@pytest.mark.parametrize("value, wait", [
    ("12", 12), ("7200", 7200), ("0", None), ("", None), (None, None), ("soon", None), ("-5", None),
    ("²", None), (formatdate(1_000_090, usegmt=True), 90), (formatdate(999_000, usegmt=True), None)])
def test_the_wait_is_seconds_or_a_date_and_none_when_it_says_none(value, wait):
    assert wait_given(value, 1_000_000) == wait


def test_a_shorter_wait_never_ends_a_longer_one_and_the_oldest_user_is_dropped(clock, monkeypatch):
    monkeypatch.setattr(AskedWaits, "HELD", 2)
    waits = AskedWaits(clock)
    waits.note("a", 600)
    waits.note("a", 5)
    assert waits.left("a") == 600
    waits.note("b", 5)
    waits.note("c", 5)
    assert waits.left("a") is None and waits.left("c") == 5
    clock.advance(5)
    assert waits.left("c") is None


def test_nothing_calls_onshape_for_the_user_before_the_wait_has_passed(signed_in, clock, onshape):
    onshape.plan("parts", 429, {}, headers=LONG)
    answer = post_pick(signed_in)
    assert (answer.status_code, answer.get_json()["code"], answer.headers["Retry-After"]) == (
        429, "onshape.asked_too_often", "7200")
    made, exchanged = len(onshape.requests), len(onshape.token_requests)
    early = post_pick(signed_in)              # with tokens that need no renewal
    assert (early.status_code, early.headers["Retry-After"]) == (429, "7200")
    assert len(onshape.requests) == made
    clock.advance(3600)                       # the tokens' hour is over: a renewal would be due
    company = {**PANEL, "X-PenguinSlicer-Onshape-Company": "c0ffee0000000000000000ff"}
    for early in (post_pick(signed_in), signed_in.get("/api/me", headers=PANEL),
                  signed_in.get("/api/me", headers=company), signed_in.get("/signin")):
        assert (early.status_code, early.headers["Retry-After"]) == (429, "3600")
    assert (len(onshape.requests), len(onshape.token_requests)) == (made, exchanged)
    clock.advance(3600)
    assert post_pick(signed_in).status_code == 200


def test_the_units_and_the_second_route_wait_as_long_too(signed_in, clock, onshape):
    onshape.plan("units", 429, {}, headers=LONG)
    assert post_pick(signed_in).headers["Retry-After"] == "7200"
    clock.advance(7200)
    onshape.definition_fails = True
    onshape.plan("bom", 429, {}, headers=LONG)
    assert post_pick(signed_in, pick_body("pick-request-assembly.json")).headers["Retry-After"] == "7200"


def test_a_429_that_gives_no_wait_holds_nothing_back(signed_in, onshape):
    onshape.plan("parts", 429, {})
    answer = post_pick(signed_in)
    assert answer.get_json()["code"] == "onshape.asked_too_often" and "Retry-After" not in answer.headers
    assert post_pick(signed_in).status_code == 200


def test_a_renewal_asked_to_wait_is_made_again_only_then(signed_in, clock, onshape):
    clock.advance(3600)
    onshape.next_exchange = (429, {}, LONG)
    assert signed_in.get("/api/me", headers=PANEL).headers["Retry-After"] == "7200"
    assert post_pick(signed_in).headers["Retry-After"] == "7200"
    assert onshape.renewals == 0
    clock.advance(7200)
    assert signed_in.get("/api/me", headers=PANEL).status_code == 200
    assert onshape.renewals == 1


@pytest.mark.parametrize("where", ["next_exchange", "next_call"])
def test_a_sign_in_asked_to_wait_says_so_and_no_other_begins_before_then(client, clock, onshape, where):
    setattr(onshape, where, (429, {}, LONG))
    page = trip(client, onshape)
    text = page.get_data(as_text=True)
    assert page.status_code == 429 and page.headers["Retry-After"] == "7200"
    assert "<p>Onshape asked PenguinSlicer to wait.</p>" in text
    assert '<p id="again-at" data-wait-s="7200">Sign in again in 2 hours.</p>' in text
    assert '<script type="module" src="/open/again-at.js"></script>' in text
    clock.advance(7199)
    early = client.get("/signin")
    assert early.status_code == 429 and 'data-wait-s="1"' in early.get_data(as_text=True)
    clock.advance(1)
    assert trip(client, onshape).status_code == 302


def test_the_small_window_says_the_same_and_tells_the_panel(client, onshape):
    onshape.next_exchange = (429, {}, {"Retry-After": "90"})
    page = window.through_onshape(client, onshape)
    text = page.get_data(as_text=True)
    assert '<p id="again-at" data-wait-s="90">Sign in again in 2 minutes.</p>' in text
    assert json.loads(window.report_in(page))["remedy"] == "Sign in again in 2 minutes."


def test_a_wait_cookie_of_another_form_is_no_wait(client):
    client.set_cookie(WAIT_COOKIE, "soon", path="/signin")
    assert client.get("/signin").status_code == 302


def test_the_waits_words_never_name_a_time_too_early():
    assert [plain_pages.again_in(s) for s in (12, 60, 61, 7200, 7201)] == [
        "Sign in again in 12 s.", "Sign in again in 1 minute.", "Sign in again in 2 minutes.",
        "Sign in again in 2 hours.", "Sign in again in 3 hours."]
