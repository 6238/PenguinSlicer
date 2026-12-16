"""Sign-in failing (the Sentry design's details, "Which failures are Sentry errors"): three
failed sign-ins in a row with a trip open and none finished between them, across every
address, write one `sign_in_failing` with the three codes; against the stand-in for Onshape,
on the fake clock."""

import pytest

from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from penguin_front.signing_in import SIGN_IN_FAILURES_IN_A_ROW
from test_signing_in import approve, begin, callback, signing_in_app, trip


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
    return signing_in_app(tmp_path, clock, log, onshape).test_client()


def test_three_in_a_row_is_the_designs():
    assert SIGN_IN_FAILURES_IN_A_ROW == 3


def test_an_onshape_refusing_every_exchange_gives_one_at_the_third_failure(client, onshape,
                                                                          log):
    onshape.refuse_codes = True
    trip(client, onshape)
    trip(client, onshape)
    assert log.events("sign_in_failing") == []
    trip(client, onshape)
    assert log.events("sign_in_failing") == [
        {"event": "sign_in_failing", "codes": ["front.sign_in_failed"] * 3}]


def test_the_count_begins_again_after_it_is_said(client, onshape, log):
    onshape.refuse_codes = True
    for _ in range(5):
        trip(client, onshape)
    assert len(log.events("sign_in_failing")) == 1
    trip(client, onshape)
    assert len(log.events("sign_in_failing")) == 2


def test_a_sign_in_finished_between_the_second_and_third_gives_none(client, onshape, log):
    onshape.refuse_codes = True
    trip(client, onshape)
    trip(client, onshape)
    onshape.refuse_codes = False
    assert trip(client, onshape).status_code == 302
    onshape.refuse_codes = True
    trip(client, onshape)
    trip(client, onshape)
    assert log.events("sign_in_failing") == []


def test_onshape_not_answering_three_times_gives_one(client, onshape, log):
    for _ in range(3):
        _answer, approval = begin(client)
        query = approve(onshape, approval)
        onshape.unreachable()
        callback(client, query)
        onshape.reachable()
    assert log.events("sign_in_failing") == [
        {"event": "sign_in_failing", "codes": ["front.onshape_unreachable"] * 3}]


def test_three_refusals_by_the_user_give_none(client, onshape, log):
    for _ in range(3):
        _answer, approval = begin(client)
        query = approve(onshape, approval)
        callback(client, {"state": query["state"], "error": "access_denied"})
    assert [line["code"] for line in log.events("error")] == ["front.sign_in_refused"] * 3
    assert log.events("sign_in_failing") == []


def test_callbacks_with_no_trip_open_and_limited_ones_give_none(client, onshape, log):
    # With no trip's cookie (a callback used again, or never begun here): no trip open.
    for _ in range(10):
        client.get("/signin/callback", query_string={"state": "x", "code": "y"})
    # Past the address's ten failures a minute: refused before Onshape is asked.
    for _ in range(3):
        client.get("/signin/callback", query_string={"state": "x", "code": "y"})
    codes = [line["code"] for line in log.events("error")]
    assert codes == ["front.sign_in_failed"] * 10 + ["front.sign_in_limited"] * 3
    assert log.events("sign_in_failing") == []
