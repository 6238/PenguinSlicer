"""Ending, being taken off the setting, leaving an Onshape group and 30 days each take effect at
Claude's next call."""

from dataclasses import replace

import pytest

from claude_helpers import (ANNA, BEN, ENGINE, browser, claude_front, connected, context_of, end,
                            new_code, renewed, signed_in, tell, use)
from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from penguin_front import claude_users
from penguin_front.buckets import BucketUnavailable
from penguin_front.cookie import Identity
from penguin_front.errors import FrontError
from test_signing_in import signing_in_app, trip

DAY_S = 86_400


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log)


def reached(app, tokens):
    """The configurations a call with these tokens may name."""
    identity = claude_users.connection_of(context_of(app), tokens["access_token"]).acting.identity
    return [gid for gid, _name in identity.configurations]


def test_ending_a_connection_ends_its_next_call(app):
    tokens, other = connected(app), connected(app)
    end(app, other)
    assert (use(app, tokens), use(app, other)) == ("ok", "not_connected")


def test_being_taken_off_the_setting_refuses_the_next_call_while_it_holds(tmp_path, clock, app):
    tokens = connected(app)
    assert use(claude_front(tmp_path, clock, users="person-b,person-aa"), tokens) == "not_let_in"
    assert use(claude_front(tmp_path, clock, users="everyone"), tokens) == "ok"


def test_leaving_a_group_takes_it_away_at_the_next_reading(app, clock):
    tokens = connected(app)
    assert reached(app, tokens) == ["person-a", "group-1", "group-2"]
    clock.advance(60)
    browser(app, replace(ANNA, groups=ANNA.groups[1:])).get("/api/me")
    assert reached(app, tokens) == ["person-a", "group-2"]
    # Another browser, whose cookie lists the groups of before, gives none of them back.
    browser(app, ANNA, read_at=clock.now() - 60).get("/api/me")
    assert reached(app, tokens) == ["person-a", "group-2"]
    clock.advance(60)
    browser(app, replace(ANNA, groups=(("person-a", "Person A"),))).get("/api/me")
    assert reached(app, tokens) == ["person-a"]


def test_a_code_made_from_an_older_reading_gives_no_group_back(app, clock):
    old = browser(app, ANNA)
    clock.advance(60)
    connected(app, replace(ANNA, groups=ANNA.groups[1:]))
    assert tell(app, signed_in(app), new_code(old)) == "ok"
    record, _marker = claude_users.read(context_of(app), "person-a")
    assert [one["id"] for one in record["configurations"]] == ["person-a", "group-2"]
    assert len(record["connections"]) == 2


def test_thirty_days_after_the_reading_the_person_opens_penguinslicer(app, clock):
    tokens = connected(app)
    clock.advance(30 * DAY_S - 1)
    tokens = renewed(app, tokens)
    assert use(app, tokens) == "ok"
    clock.advance(1)
    assert use(app, tokens) == "open_penguinslicer"
    # Opening it with groups read no later than that changes nothing; a new reading does.
    browser(app, ANNA, read_at=clock.now() - 30 * DAY_S).get("/api/me")
    assert use(app, tokens) == "open_penguinslicer"
    browser(app, ANNA).get("/api/me")
    assert use(app, tokens) == "ok"


def test_a_cookie_that_does_not_say_when_counts_from_its_last_use(clock):
    unknown = replace(ANNA, used_at=1234)
    assert claude_users.read_at(unknown) == 1234
    assert claude_users.read_at(replace(unknown, groups_read_at=5)) == 5


def test_the_development_identity_is_never_old(tmp_path, clock):
    app = claude_front(tmp_path, clock, users="dev-user")
    client = app.test_client()
    client.get("/signin")
    tokens = signed_in(app)
    assert tell(app, tokens, new_code(client)) == "ok"
    clock.advance(40 * DAY_S)
    assert use(app, renewed(app, tokens)) == "ok"


def test_a_sign_in_brings_the_record_up_to_date(tmp_path, clock, log):
    """The sign-in itself, through Onshape: a browser that only signs in asks nothing else."""
    onshape = OnshapeStandIn()
    onshape.start()
    try:
        app = signing_in_app(tmp_path, clock, log, onshape, PENGUIN_CLAUDE_USERS="everyone",
                             PENGUIN_ENGINE=ENGINE)
        person = Identity(onshape.user["id"], "Name before", (("group-9", "Left since"),),
                          {"access": "made-up-access"}, 0)
        tokens = connected(app, person)
        clock.advance(60)
        trip(app.test_client(), onshape)
    finally:
        onshape.stop()
    found = claude_users.connection_of(context_of(app), tokens["access_token"]).acting.identity
    assert (found.user_name, found.groups) == (
        onshape.user["name"], tuple((one["id"], one["name"]) for one in onshape.companies))


def test_a_name_changed_at_onshape_is_taken_and_a_person_with_no_record_gets_none(app, clock):
    tokens = connected(app)
    browser(app, replace(ANNA, user_name="Person A, renamed")).get("/api/me")
    found = claude_users.connection_of(context_of(app), tokens["access_token"])
    assert found.acting.identity.user_name == "Person A, renamed"
    browser(app, BEN).get("/api/me")
    assert claude_users.read(context_of(app), "person-b") == (None, None)


def test_a_state_bucket_that_does_not_answer_fails_a_call_and_not_the_page(app, clock, log, monkeypatch):
    tokens, client = connected(app), browser(app, replace(ANNA, user_name="Renamed"))

    def unreachable(*_args, **_kwargs):
        raise BucketUnavailable("planted by the test")

    monkeypatch.setattr(context_of(app)["state_bucket"], "get", unreachable)
    assert client.get("/api/me").status_code == 200
    assert log.events("claude_reach_not_noted")[0]["exception_class"] == "BucketUnavailable"
    with pytest.raises(FrontError) as refused:             # not a 401, which would end it
        use(app, tokens)
    assert refused.value.code == "front.state_bucket_unreachable"


def test_the_page_of_a_person_not_let_in_reads_nothing_of_claudes(app, monkeypatch):
    bucket, read = context_of(app)["state_bucket"], []
    get = bucket.get
    monkeypatch.setattr(bucket, "get", lambda name: read.append(name) or get(name))
    assert "claude" not in browser(app, BEN).get("/api/me").get_json()
    assert [name for name in read if name.startswith("claude/")] == []
    browser(app, ANNA).get("/api/me")
    assert [name for name in read if name.startswith("claude/")] == ["claude/users/person-a.json"]


@pytest.mark.parametrize("user, part", [
    ("56a1b2", "56a1b2"), ("../other", "%2E.%2Fother"), ("a/b", "a%2Fb"), (".", "%2E"),
    ("é %", "%C3%A9%20%25"), ("a%2Fb", "a%252Fb")])
def test_a_users_id_of_any_form_is_one_part_of_a_name(user, part):
    from penguin_front.buckets import check_name
    assert claude_users.path_part(user) == part
    assert check_name(claude_users.record_name(user)) == ["claude", "users", part + ".json"]
