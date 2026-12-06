"""Renewing the user's Onshape tokens (README-details.md, "Renewing Onshape's tokens";
contracts/wizard-front-server.md, "Renewing Onshape's tokens"), against the fake Onshape's
interface, whose renewal spends the renewal token it used, on the fake clock.

The request that calls Onshape here is `GET /api/me` naming a company the cookie does not
list; a pick renews by the same code (`token_renewal.UserCalls`)."""

import pytest

from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from panel_helpers import OTHER_PAGE_ID, panel_app, post_pick, signed_in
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


def pick(client):
    return post_pick(client, page_id=OTHER_PAGE_ID)


def test_tokens_near_their_expiry_are_renewed_before_the_call(app, client, clock, log,
                                                              onshape):
    before = tokens_in(app, client, clock)
    clock.advance(3600 - RENEW_BEFORE_S)
    assert pick(client).status_code == 200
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
    assert renewal_lines(log) == [("opening", "renewed"), ("opening", "shared")]
    assert tokens_in(app, second, clock) == tokens_in(app, client, clock)


def test_the_shared_pair_is_remembered_for_its_figure_only(app, client, clock, log, onshape):
    second = copy_of(app, client)
    clock.advance(3600)
    pick(client)
    clock.advance(SPENT_KEPT_S)
    answer = pick(second)
    # Forgotten: Onshape is asked, and refuses the spent token.
    assert answer.get_json()["code"] == "front.sign_in_renewing"
    assert onshape.renewals == 2


def test_a_refused_renewal_is_a_quiet_retry_and_a_second_is_not_signed_in(client, clock, log,
                                                                        onshape):
    onshape.refuse_renewals = True
    clock.advance(3600)
    first = pick(client)
    assert (first.status_code, first.get_json()["code"]) == (503, "front.sign_in_renewing")
    assert first.get_json()["retryable"] is True
    second = pick(client)
    assert (second.status_code, second.get_json()["code"]) == (401, "front.not_signed_in")
    assert renewal_lines(log) == [("expiring", "refused"), ("expiring", "refused_again")]
    assert onshape.renewals == 1


def test_onshape_not_answering_a_renewal_is_onshape_unreachable_on_me(client, clock, log,
                                                                     onshape):
    onshape.stop()
    clock.advance(3600)
    answer = client.get("/api/me", headers=HEADERS)
    assert (answer.status_code, answer.get_json()["code"]) == \
        (503, "front.onshape_unreachable")
    assert renewal_lines(log) == [("opening", "unreachable")]


# The sign-in checked when the panel opens: `GET /api/me` from the panel renews tokens whose
# hour has passed or is within RENEW_BEFORE_S of passing.

IN_PANEL = {"X-PenguinSlicer-In": "onshape", "X-PenguinSlicer-Page-Id": OTHER_PAGE_ID}


def test_the_panels_opening_request_renews_tokens_near_their_expiry(app, client, clock, log,
                                                                    onshape):
    before = tokens_in(app, client, clock)
    clock.advance(3600 - RENEW_BEFORE_S)
    answer = client.get("/api/me", headers=IN_PANEL)
    assert answer.status_code == 200
    assert any(c.startswith("penguinslicer=") for c in answer.headers.getlist("Set-Cookie"))
    assert tokens_in(app, client, clock)["refresh"] != before["refresh"]
    [line] = log.events("onshape_renewal")
    assert (line["why"], line["outcome"], line["page_id"]) == ("opening", "renewed",
                                                               OTHER_PAGE_ID)
    assert onshape.calls == []      # a renewal is no call of the interface


@pytest.mark.parametrize("headers, wait", [
    (IN_PANEL, 3600 - RENEW_BEFORE_S - 1),          # far from its expiry
    ({"X-PenguinSlicer-Page-Id": OTHER_PAGE_ID}, 3600),   # not from the panel
    ({"X-PenguinSlicer-In": "tab"}, 3600),
])
def test_no_renewal_far_from_expiry_or_outside_the_panel(client, clock, log, headers, wait):
    clock.advance(wait)
    assert client.get("/api/me", headers=headers).status_code == 200
    assert renewal_lines(log) == []


def test_a_renewal_refused_at_opening_is_not_signed_in_at_once(client, clock, log, onshape):
    onshape.refuse_renewals = True
    clock.advance(3600)
    answer = client.get("/api/me", headers=IN_PANEL)
    assert (answer.status_code, answer.get_json()["code"]) == (401, "front.not_signed_in")
    assert renewal_lines(log) == [("opening", "refused")]
    again = client.get("/api/me", headers=IN_PANEL)
    assert (again.status_code, again.get_json()["code"]) == (401, "front.not_signed_in")
    assert renewal_lines(log)[-1] == ("opening", "refused_again")
    assert onshape.renewals == 1


def test_the_renewal_is_sent_in_penguincams_form(app, client, clock, onshape):
    # PenguinCAM's refresh_access_token, seen working in production: a POST to
    # `https://cad.onshape.com/oauth/token` (here the stand-in's), the client's id and secret
    # in HTTP Basic, a form of `grant_type` and `refresh_token` only, form-encoded.
    settings = app.extensions["penguin_front"]["onshape"]
    assert settings.token_url == onshape.url + "/oauth/token"
    from penguin_front.onshape import TOKEN_URL
    assert TOKEN_URL == "https://cad.onshape.com/oauth/token"
    clock.advance(3600)
    client.get("/api/me", headers=IN_PANEL)
    assert onshape.token_requests[-1] == {
        "path": "/oauth/token", "content_type": "application/x-www-form-urlencoded",
        "basic": True, "fields": ["grant_type", "refresh_token"]}
    assert onshape.exchanges[-1]["grant_type"] == "refresh_token"


def test_the_renewals_line_keeps_onshapes_reason_cut_and_with_no_token(app, client, clock,
                                                                       log, onshape):
    refresh = tokens_in(app, client, clock)["refresh"]
    onshape.next_exchange = (400, {"error": "invalid_grant", "error_description":
                                   f"Refresh token {refresh} is spent " + "x" * 300})
    clock.advance(3600)
    client.get("/api/me", headers=IN_PANEL)
    [line] = log.events("onshape_renewal")
    assert line["status"] == 400
    assert line["reason"].startswith("invalid_grant: Refresh token [renewal token] is spent")
    assert len(line["reason"]) == 200 and refresh not in line["reason"]


@pytest.mark.parametrize("body, reason", [
    ({"error": "invalid_client"}, "invalid_client"),
    ({"error_description": "no such grant"}, "no such grant"),
    ({}, None), (["invalid"], None), ("<html>", None),
])
def test_the_reason_is_what_onshape_gave_of_error_and_its_description(client, clock, log,
                                                                      onshape, body, reason):
    onshape.next_exchange = (400, body)
    clock.advance(3600)
    client.get("/api/me", headers=IN_PANEL)
    assert log.events("onshape_renewal")[0].get("reason") == reason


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
