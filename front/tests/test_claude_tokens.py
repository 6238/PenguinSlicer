"""The tokens of a Claude connection: what a repeat, a late use and a replay come to, where a
token is good, and both cookie keys."""

import pytest

from claude_helpers import (ANNA, CLAUDE_CODE, answer_of, browser, claude_front, connected,
                            context_of, exchange, new_code, renew, type_code, use)
from front_helpers import KEY, Lines
from penguin_front import claude_users
from penguin_front.buckets import ConditionFailed
from penguin_front.identity import session_cookie_name

NEW_KEY = "1c9e" * 16
NOTHING = {"error": "invalid_grant"}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log)


def listed(app):
    (one,) = browser(app, ANNA).get("/api/claude").get_json()["connections"]
    return one


def whats(log):
    return [line["what"] for line in log.events("claude_connection")]


def renewed(app, tokens):
    answer = renew(app, tokens["refresh_token"])
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return answer.get_json()


# The first exchange.

def test_the_first_exchange_repeated_within_its_minute_gives_the_first_step_again(app, clock, log):
    code = answer_of(type_code(app, new_code(browser(app, ANNA))))["code"]
    exchange(app, code)
    clock.advance(59)
    again = exchange(app, code).get_json()
    assert use(app, again) == "ok"
    assert whats(log) == ["code_made", "made", "renewed_again"]
    renewed(app, again)
    # A renewal was made: the code is spent, and the connection goes on.
    assert exchange(app, code).get_json() == NOTHING
    assert listed(app)["ended"] is None


def test_the_first_exchange_repeated_late_gives_nothing_and_ends_nothing(app, clock):
    code = answer_of(type_code(app, new_code(browser(app, ANNA))))["code"]
    tokens = exchange(app, code).get_json()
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
    clock.advance(301)
    assert renew(app, first["refresh_token"]).get_json() == NOTHING
    assert use(app, second) == "ended"
    assert renew(app, second["refresh_token"]).get_json() == NOTHING
    assert listed(app)["ended"] == {"at": "2026-11-27T22:19:06Z", "why": "reused"}
    assert whats(log)[-3:] == ["ended_reused", "refused", "refused"]


def test_an_older_step_ends_the_connection_at_once(app):
    first = connected(app)
    last = renewed(app, renewed(app, first))
    assert renew(app, first["refresh_token"]).get_json() == NOTHING
    assert use(app, last) == "ended"


def test_two_renewals_at_once_give_one_step(app, monkeypatch):
    """Two front servers, or two of Claude's own: the one whose write comes second is answered
    as the step before is."""
    tokens, bucket = connected(app), context_of(app)["state_bucket"]
    put, beaten = bucket.put, []

    def second(name, data, **condition):
        if name.startswith("claude/users/") and not beaten:
            beaten.append(put(name, data, **condition))
            raise ConditionFailed(name)
        return put(name, data, **condition)

    monkeypatch.setattr(bucket, "put", second)
    assert use(app, renewed(app, renewed(app, tokens))) == "ok"


def test_another_client_or_an_ended_connection_is_not_renewed(app):
    tokens = connected(app)
    assert renew(app, tokens["refresh_token"], client_id=CLAUDE_CODE).get_json() == NOTHING
    assert renew(app, tokens["refresh_token"], client_id="claude").get_json() == NOTHING
    browser(app, ANNA).delete("/api/claude/connections/" + listed(app)["id"])
    assert renew(app, tokens["refresh_token"]).get_json() == NOTHING


def test_a_renewal_that_names_no_client_is_taken(app):
    from claude_helpers import ask_tokens
    assert ask_tokens(app, grant_type="refresh_token",
                      refresh_token=connected(app)["refresh_token"]).status_code == 200


# Where each is good.

def test_none_is_good_in_the_place_of_another(app):
    client = browser(app, ANNA)
    code = answer_of(type_code(app, new_code(client)))["code"]
    tokens = exchange(app, code).get_json()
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
    assert (found.user, found.client, found.time_zone) == ("person-a", "claude", "America/Los_Angeles")
    assert (found.acting.via, found.acting.connection) == ("claude", listed(app)["id"])
    who = found.acting.identity
    assert (who.user_name, who.groups, who.tokens) == (ANNA.user_name, ANNA.groups, None)
