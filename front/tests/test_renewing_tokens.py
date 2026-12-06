"""Renewing the user's Onshape tokens (README-details.md, "Renewing Onshape's tokens";
contracts/wizard-front-server.md, "Renewing Onshape's tokens"), against the fake Onshape's
interface, whose renewal spends the renewal token it used, on the fake clock.

The request that calls Onshape here is `GET /api/me` naming a company the cookie does not
list; a pick renews by the same code (`token_renewal.UserCalls`)."""

import pytest

from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from panel_helpers import OTHER_PAGE_ID, panel_app, signed_in
from penguin_front.cookie import Identity
from penguin_front.errors import FrontError
from penguin_front.token_renewal import RENEW_BEFORE_S, SPENT_KEPT_S, Renewals

NEW = "61a9c0d2e4b7f80012345678"
HEADERS = {"X-PenguinSlicer-In": "onshape", "X-PenguinSlicer-Onshape-Company": NEW,
           "X-PenguinSlicer-Page-Id": OTHER_PAGE_ID}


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
def app(tmp_path, clock, log, onshape):
    return panel_app(tmp_path, clock, log, onshape)


@pytest.fixture
def client(app, onshape):
    signed = signed_in(app, onshape)
    # After the sign-in Onshape lists the company named, so that no read leaves it
    # remembered as one the user is not in, which would answer the next request from the
    # cookie with no call.
    onshape.companies = onshape.companies + [{"id": NEW, "name": "Another Robotics"}]
    return signed


def tokens_in(app, client, clock):
    """The tokens the client's cookie holds now."""
    cookie = client.get_cookie("penguinslicer")
    return app.extensions["penguin_front"]["cookie_key"].open(cookie.value, clock.now()).tokens


def copy_of(app, client):
    """A second browser holding the same cookie."""
    other = app.test_client()
    other.set_cookie("penguinslicer", client.get_cookie("penguinslicer").value)
    return other


def renewal_lines(log):
    return [(line["why"], line["outcome"]) for line in log.events("onshape_renewal")]


def test_tokens_near_their_expiry_are_renewed_before_the_call(app, client, clock, log,
                                                              onshape):
    before = tokens_in(app, client, clock)
    clock.advance(3600 - RENEW_BEFORE_S)
    assert client.get("/api/me", headers=HEADERS).status_code == 200
    assert renewal_lines(log) == [("expiring", "renewed")]
    [renewal] = log.events("onshape_renewal")
    assert renewal["page_id"] == OTHER_PAGE_ID and renewal["user_key"] == onshape.user["id"]
    assert log.events("onshape_token")[-1]["grant"] == "refresh_token"
    after = tokens_in(app, client, clock)
    assert after["refresh"] != before["refresh"]
    assert after["expires_at"] == int(clock.now()) + 3600


def test_tokens_far_from_their_expiry_are_not_renewed(client, clock, log):
    clock.advance(3600 - RENEW_BEFORE_S - 1)
    client.get("/api/me", headers=HEADERS)
    assert renewal_lines(log) == []


def test_an_unauthorised_answer_renews_once_and_the_call_is_made_again(app, client, clock,
                                                                       log, onshape):
    onshape.expire_tokens()
    answer = client.get("/api/me", headers=HEADERS)
    assert answer.status_code == 200
    assert renewal_lines(log) == [("unauthorised", "renewed")]
    # The sign-in's two calls, then the read's two.
    assert [line["status"] for line in log.events("onshape_call")] == [200, 200, 401, 200]
    assert log.events("groups_read_again")[0]["calls"] == 2


def test_a_second_unauthorised_answer_is_not_signed_in(client, log, onshape):
    onshape.plan("groups", 401, {"message": "Unauthorized"}, times=2)
    answer = client.get("/api/me", headers=HEADERS)
    assert answer.status_code == 401
    assert answer.get_json()["code"] == "front.not_signed_in"
    assert renewal_lines(log) == [("unauthorised", "renewed")]
    assert log.events("groups_read_again")[0]["failed"] == "front.not_signed_in"


def test_two_requests_with_one_spent_token_make_one_renewal(app, client, clock, log, onshape):
    second = copy_of(app, client)
    clock.advance(3600)
    assert client.get("/api/me", headers=HEADERS).status_code == 200
    assert second.get("/api/me", headers=HEADERS).status_code == 200
    assert onshape.renewals == 1
    assert renewal_lines(log) == [("expiring", "renewed"), ("expiring", "shared")]
    assert tokens_in(app, second, clock) == tokens_in(app, client, clock)


def test_the_shared_pair_is_remembered_for_its_figure_only(app, client, clock, log, onshape):
    second = copy_of(app, client)
    clock.advance(3600)
    client.get("/api/me", headers=HEADERS)
    clock.advance(SPENT_KEPT_S)
    answer = second.get("/api/me", headers=HEADERS)
    # Forgotten: Onshape is asked, and refuses the spent token.
    assert answer.get_json()["code"] == "front.sign_in_renewing"
    assert onshape.renewals == 2


def test_a_refused_renewal_is_a_quiet_retry_and_a_second_is_not_signed_in(client, clock, log,
                                                                        onshape):
    onshape.refuse_renewals = True
    clock.advance(3600)
    first = client.get("/api/me", headers=HEADERS)
    assert (first.status_code, first.get_json()["code"]) == (503, "front.sign_in_renewing")
    assert first.get_json()["retryable"] is True
    second = client.get("/api/me", headers=HEADERS)
    assert (second.status_code, second.get_json()["code"]) == (401, "front.not_signed_in")
    assert renewal_lines(log) == [("expiring", "refused"), ("expiring", "refused_again")]
    assert onshape.renewals == 1


def test_onshape_not_answering_a_renewal_is_onshape_unreachable_on_me(client, clock, log,
                                                                     onshape):
    onshape.stop()
    clock.advance(3600)
    answer = client.get("/api/me", headers=HEADERS)
    assert answer.get_json()["code"] == "front.onshape_unreachable"
    assert renewal_lines(log) == [("expiring", "unreachable")]


def test_an_answer_moving_the_cookie_on_carries_the_newest_pair_never_an_older_one(
        app, client, clock, log):
    second = copy_of(app, client)
    # A day and more on: both cookies are due to be moved on, and the tokens to be renewed.
    clock.advance(86_401)
    client.get("/api/me", headers=HEADERS)
    renewed = tokens_in(app, client, clock)
    clock.advance(10)
    # The second browser's request calls nothing: its answer moves the cookie on, with the
    # pair the first one's renewal got, not the spent one it arrived with.
    assert second.get("/api/me").status_code == 200
    assert tokens_in(app, second, clock) == renewed
    [line] = log.events("cookie_tokens_newer")
    assert (line["path"], line["user_key"]) == ("/api/me", log.events("sign_in")[0]["user_key"])


def test_an_answer_moving_the_cookie_on_with_no_newer_pair_says_nothing(app, client, clock,
                                                                       log):
    before = tokens_in(app, client, clock)
    clock.advance(86_401)
    client.get("/api/me")
    assert tokens_in(app, client, clock) == before
    assert log.events("cookie_tokens_newer") == []


def test_each_memory_holds_its_figure_of_entries_the_oldest_dropped(clock, monkeypatch):
    from penguin_front import token_renewal

    monkeypatch.setattr(token_renewal, "MEMORY_ENTRIES", 2)
    memory = token_renewal._Memory(60)
    for key in "abc":
        memory.put(key, key, clock.now())
    assert [memory.get(key, clock.now()) for key in "abc"] == [None, "b", "c"]


def test_the_development_identity_has_no_newer_pair(clock):
    identity = Identity("dev-user", "D", (("g", "G"),), None, 0)
    assert Renewals(clock).newer_than(identity) is None


def test_a_cookie_whose_pair_expires_later_than_the_newest_held_keeps_its_own(clock):
    renewals = Renewals(clock)
    renewals._newest.put("u", {"access": "a", "refresh": "r1", "expires_at": 100}, clock.now())
    later = Identity("u", "U", (("g", "G"),), {"access": "b", "refresh": "r2",
                                              "expires_at": 200}, 0)
    assert renewals.newer_than(later) is None
    earlier = Identity("u", "U", (("g", "G"),), {"access": "c", "refresh": "r0",
                                                "expires_at": 50}, 0)
    assert renewals.newer_than(earlier)["refresh"] == "r1"


def test_a_cookie_without_a_renewal_token_is_not_signed_in(clock):
    log = Lines()
    identity = Identity("u", "U", (("g", "G"),), {"access": "a", "refresh": None,
                                                 "expires_at": 0}, 0)
    with pytest.raises(FrontError) as refused:
        Renewals(clock).renew(None, identity, "expiring", log)
    assert refused.value.code == "front.not_signed_in"
    assert log.events("onshape_renewal")[0]["outcome"] == "refused_again"
