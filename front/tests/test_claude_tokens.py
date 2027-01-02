"""The tokens of a Claude sign-in: what a repeat, a late use and a replay come to, before a person is
connected, while one is and after End; where a token is good; and both cookie keys."""

import pytest

from claude_helpers import (ANNA, BEN, CLAUDE_CODE, ask_tokens, authorization, browser, claude_front,
                            connected, context_of, end, exchange, new_code, renew, renewed,
                            sign_in_of, signed_in, tell, use)
from front_helpers import KEY, Lines
from penguin_front import claude_users
from penguin_front.buckets import ConditionFailed
from penguin_front.identity import session_cookie_name

NEW_KEY = "1c9e" * 16
NOTHING = {"error": "invalid_grant"}
LATE_S = 301


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log, users="person-a,person-b")


def listed(app):
    (one,) = browser(app, ANNA).get("/api/claude").get_json()["connections"]
    return one


def whats(log):
    return [line["what"] for line in log.events("claude_connection")]


def refused(app, tokens):
    return renew(app, tokens["refresh_token"]).get_json() == NOTHING


# The first exchange.

def test_the_first_exchange_repeated_within_its_minute_gives_the_first_step_again(app, clock, log):
    code = authorization(app)
    first = exchange(app, code).get_json()
    clock.advance(59)
    again = exchange(app, code).get_json()
    assert whats(log) == ["signed_in", "signed_in"]
    # Either pair goes on, and both are of one sign-in.
    connected(app, tokens=first)
    assert use(app, again) == "ok"
    renewed(app, again)
    # A renewal was made: the code is spent, and the connection goes on.
    assert exchange(app, code).get_json() == NOTHING
    assert listed(app)["ended"] is None


def test_the_first_exchange_repeated_late_gives_nothing_and_ends_nothing(app, clock):
    code = authorization(app)
    tokens = connected(app, tokens=exchange(app, code).get_json())
    clock.advance(60)
    assert exchange(app, code).get_json() == NOTHING
    assert use(app, tokens) == "ok"


# Renewing.

def test_an_access_token_lasts_an_hour_and_is_renewed(app, clock):
    tokens = connected(app)
    clock.advance(3599)
    assert use(app, tokens) == "ok"
    clock.advance(1)
    assert use(app, tokens) == "token"
    assert use(app, renewed(app, tokens)) == "ok"


def test_a_sign_in_with_no_person_is_renewed_with_nothing_written(app, clock):
    tokens = signed_in(app)
    for _ in range(3):
        clock.advance(86_400)
        tokens = renewed(app, tokens)
        assert use(app, tokens) == "not_connected"
    assert list(context_of(app)["state_bucket"].list("claude/")) == []
    connected(app, tokens=tokens)
    assert use(app, renewed(app, tokens)) == "ok"


def test_a_sign_in_with_no_person_is_not_renewed_after_a_week_unused(app, clock):
    """A person may take days to give the code; a copy of a token does not wait for months."""
    tokens = signed_in(app)
    clock.advance(7 * 86_400 - 1)
    tokens = renewed(app, tokens)
    clock.advance(7 * 86_400)
    assert refused(app, tokens)
    assert list(context_of(app)["state_bucket"].list("claude/")) == []


def test_once_connected_the_token_from_before_the_code_has_no_end_date(app, clock):
    """It is Claude's own, when nothing was asked of PenguinSlicer since."""
    tokens = connected(app)
    clock.advance(60 * 86_400)
    assert use(app, renewed(app, tokens)) == "open_penguinslicer"


def test_the_step_before_within_five_minutes_gives_the_current_step_again(app, clock, log):
    first = connected(app)
    renewed(app, first)
    clock.advance(300)
    second = renewed(app, first)
    third = renewed(app, second)          # of the current step, not one of its own
    assert use(app, third) == "ok"
    assert whats(log)[-3:] == ["renewed", "renewed_again", "renewed"]


def test_the_step_before_later_than_that_ends_the_connection(app, clock, log):
    first = connected(app)
    second = renewed(app, first)
    clock.advance(LATE_S)
    assert refused(app, first)
    assert use(app, second) == "reused"
    assert refused(app, second)
    assert listed(app)["ended"] == {"at": "2026-11-27T22:19:06Z", "why": "reused"}
    assert whats(log)[-3:] == ["ended_reused", "refused", "refused"]
    # Nor does a code bring it back: Claude signs in again.
    assert tell(app, second, new_code(browser(app, ANNA))) == "reused"


def test_an_older_step_ends_the_connection_at_once(app):
    first = connected(app)
    last = renewed(app, renewed(app, first))
    assert refused(app, first)
    assert use(app, last) == "reused"


def test_the_step_goes_on_across_connecting(app, clock):
    """A renewal token from before the code is as late afterwards as it would have been."""
    first = signed_in(app)
    second = renewed(app, first)
    connected(app, tokens=second)
    assert use(app, renewed(app, first)) == "ok"      # within five minutes: the same step again
    clock.advance(LATE_S)
    assert refused(app, first)
    assert use(app, second) == "reused"


def test_who_kept_a_token_from_before_the_code_is_found_by_the_first_renewal_of_the_other(app):
    """Two hold the sign-in and one of them is steps ahead, where nothing was written of it."""
    claude = signed_in(app)
    other = renewed(app, renewed(app, claude))
    connected(app, tokens=claude)
    other = renewed(app, other)
    assert refused(app, claude)
    assert use(app, other) == "reused"


def test_a_token_ahead_of_the_record_is_good_for_an_hour_after_it_was_made(app, clock):
    """Claude's own can be ahead when it renewed while the code was being used. Later than that one
    ahead is a copy, and the sign-in ends."""
    claude = signed_in(app)
    ahead = claude
    for _ in range(50):
        ahead = renewed(app, ahead)
    connected(app, tokens=claude)
    for _ in range(20):
        claude = renewed(app, claude)
    clock.advance(3600)
    assert refused(app, ahead)
    assert use(app, claude) == "token" and refused(app, claude)
    assert listed(app)["ended"]["why"] == "reused"


def test_the_last_moment_of_that_hour(app, clock):
    claude = signed_in(app)
    ahead = renewed(app, renewed(app, claude))
    connected(app, tokens=claude)
    clock.advance(3599)
    assert use(app, renewed(app, ahead)) == "ok"


@pytest.mark.parametrize("person", [None, ANNA, BEN])
def test_a_late_token_after_end_ends_the_sign_in_whoever_it_is_connected_to(app, clock, person):
    first = connected(app)
    second = renewed(app, first)
    end(app, second)
    assert use(app, second) == "not_connected"
    second = renewed(app, second)                      # Claude goes on with nobody's
    if person is not None:
        connected(app, person, tokens=second)
    clock.advance(LATE_S)
    assert refused(app, first)
    assert use(app, second) == "reused"


def test_two_renewals_at_once_give_one_step(app, monkeypatch):
    """Two front servers, or two of Claude's own: the one whose write comes second is answered
    as the step before is."""
    tokens, bucket = connected(app), context_of(app)["state_bucket"]
    put, beaten = bucket.put, []

    def second(name, data, **condition):
        if name.startswith("claude/signins/") and not beaten:
            beaten.append(put(name, data, **condition))
            raise ConditionFailed(name)
        return put(name, data, **condition)

    monkeypatch.setattr(bucket, "put", second)
    assert use(app, renewed(app, renewed(app, tokens))) == "ok"


def test_another_client_is_not_renewed(app):
    tokens = connected(app)
    assert renew(app, tokens["refresh_token"], client_id=CLAUDE_CODE).get_json() == NOTHING
    assert renew(app, tokens["refresh_token"], client_id="claude").get_json() == NOTHING
    assert use(app, renewed(app, tokens)) == "ok"


def test_a_renewal_that_names_no_client_is_taken(app):
    assert ask_tokens(app, grant_type="refresh_token",
                      refresh_token=connected(app)["refresh_token"]).status_code == 200


def test_a_sign_in_whose_record_was_cleared_up_begins_anew(app):
    tokens = renewed(app, connected(app))
    bucket = context_of(app)["state_bucket"]
    for entry in list(bucket.list("claude/signins/")):
        bucket.delete(entry.name)
    assert use(app, tokens) == "token"
    assert tell(app, tokens, new_code(browser(app, ANNA))) == "token"
    assert refused(app, tokens)


# Where each is good.

def test_none_is_good_in_the_place_of_another(app):
    client = browser(app, ANNA)
    code = authorization(app)
    tokens = connected(app, tokens=exchange(app, code).get_json())
    access, renewal = tokens["access_token"], tokens["refresh_token"]
    for other in (code, renewal, client.cookie, "", "x", access[:-4] + "AAAA", "é", None):
        assert use(app, {"access_token": other}) == "token"
    for other in (code, access, client.cookie):
        assert renew(app, other).get_json() == NOTHING
    for other in (access, renewal, client.cookie):
        assert exchange(app, other).get_json() == NOTHING


def test_a_token_is_not_good_for_the_pages_requests(app):
    tokens, name = connected(app), session_cookie_name(context_of(app)["settings"])
    for token in (tokens["access_token"], tokens["refresh_token"]):
        client = app.test_client()
        assert client.get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
        client.set_cookie(name, token)
        assert client.get("/api/me").status_code == 401


def test_a_token_is_good_at_one_address_for_claude(tmp_path, clock, app):
    """The same keys and the same state bucket at another address, as a trial's would be."""
    tokens = connected(app)
    other = claude_front(tmp_path, clock, PENGUIN_BASE_URL="http://127.0.0.1:8601")
    assert use(other, tokens) == "token"


def test_after_the_cookie_key_is_replaced_both_keys_are_read(tmp_path, clock, app):
    tokens = connected(app)
    both = claude_front(tmp_path, clock, PENGUIN_COOKIE_KEY=NEW_KEY, PENGUIN_COOKIE_KEY_PREVIOUS=KEY)
    assert use(both, tokens) == "ok"
    new = renewed(both, tokens)
    alone = claude_front(tmp_path, clock, PENGUIN_COOKIE_KEY=NEW_KEY)
    assert use(alone, tokens) == "token"
    assert use(alone, new) == "ok"
    assert use(app, new) == "token"


def test_two_front_servers_take_each_others_tokens(tmp_path, clock, app):
    other = claude_front(tmp_path, clock)
    assert use(other, renewed(other, connected(app))) == "ok"


def test_what_a_token_finds(app):
    tokens = connected(app)
    found = claude_users.connection_of(context_of(app), tokens["access_token"])
    assert (found.user, found.sign_in, found.time_zone) == (
        "person-a", sign_in_of(app, tokens), "America/Los_Angeles")
    assert found.sign_in.client == "claude"
    assert (found.acting.via, found.acting.connection) == ("claude", listed(app)["id"])
    who = found.acting.identity
    assert (who.user_name, who.groups, who.tokens) == (ANNA.user_name, ANNA.groups, None)
