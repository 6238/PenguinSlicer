"""A connection code connects one Claude sign-in once, for 15 minutes, and wrong tries are limited. A
Claude connection cannot be moved to another person by a code until the first person presses End."""

import pytest

from claude_helpers import (ADDRESS, ANNA, BEN, browser, claude_front, connected, context_of, end, new_code,
                            renewed, sign_in_of, signed_in, tell, use)
from front_helpers import Lines
from penguin_front import claude_connecting, claude_users
from penguin_front.buckets import BucketUnavailable


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log, users="person-a,person-b")


def whose(app, tokens):
    return claude_users.connection_of(context_of(app), tokens["access_token"]).user


def listed(app, person=ANNA):
    return [one["id"] for one in browser(app, person).get("/api/claude").get_json()["connections"]]


def whats(log):
    return [(line["what"], line.get("why")) for line in log.events("claude_connection")]


def coded(app, person=ANNA):
    return new_code(browser(app, person))


# One code.

def test_a_code_connects_one_sign_in_once(app, log):
    code, claude, other = coded(app), signed_in(app), signed_in(app)
    assert use(app, claude) == "not_connected"
    assert tell(app, claude, code) == "ok"
    assert (whose(app, claude), use(app, other)) == ("person-a", "not_connected")
    assert tell(app, other, code) == "bad_code"
    assert use(app, other) == "not_connected"
    assert whats(log) == [("code_made", None), ("signed_in", None), ("signed_in", None),
                          ("made", None), ("code_wrong", "no_longer_good")]


def test_a_code_is_read_as_a_pairing_code_is(app):
    code = coded(app)
    told = f" {code[:4].lower()}-{code[4:].lower()} ".replace("0", "o").replace("1", "l")
    assert tell(app, signed_in(app), told) == "ok"


def test_a_code_is_good_for_fifteen_minutes(app, clock):
    client, claude = browser(app, ANNA), signed_in(app)
    code = new_code(client)
    clock.advance(15 * 60 - 1)
    assert client.get("/api/claude").get_json()["code"] is not None
    clock.advance(1)
    assert client.get("/api/claude").get_json()["code"] is None
    assert tell(app, claude, code) == "bad_code"


def test_a_new_code_ends_the_one_before_and_no_other_persons(app):
    first, other, second = coded(app), coded(app, BEN), coded(app)
    assert tell(app, signed_in(app), first) == "bad_code"
    assert tell(app, signed_in(app), second) == "ok"
    assert tell(app, signed_in(app), other) == "ok"


@pytest.mark.parametrize("told", ["", "ABC", "ABCDEFG!", "00000000", "0" * 5000, "é" * 8])
def test_what_is_no_code_of_ours_is_wrong(app, log, told):
    assert tell(app, signed_in(app), told) == "bad_code"
    assert whats(log)[-1] == ("code_wrong", "wrong")


def test_a_code_of_somebody_no_longer_let_in_connects_nothing(tmp_path, clock, app):
    code = coded(app)
    other = claude_front(tmp_path, clock, users="person-b")
    assert tell(other, signed_in(other), code) == "bad_code"


# The same call again, its answer lost.

def test_the_same_call_again_gives_the_same_answer_and_one_connection(app, clock, log):
    code, claude = coded(app), signed_in(app)
    assert tell(app, claude, code) == "ok"
    clock.advance(20 * 60)                     # even past the code's time
    assert tell(app, claude, code) == "ok"
    assert len(listed(app)) == 1
    assert [what for what, _why in whats(log)].count("made") == 1


def test_the_same_call_again_after_end_connects_nothing(app):
    code, claude = coded(app), signed_in(app)
    tell(app, claude, code)
    end(app, claude)
    assert tell(app, claude, code) == "bad_code"
    assert (use(app, claude), listed(app)) == ("not_connected", [])


@pytest.mark.parametrize("written", ["claude/codes/", "claude/users/", "claude/signins/"])
@pytest.mark.parametrize("before", [True, False])
def test_a_call_cut_off_at_any_write_connects_nobody_and_goes_on_when_made_again(
        app, monkeypatch, written, before):
    code, claude, bucket = coded(app), signed_in(app), context_of(app)["state_bucket"]
    put, cut = bucket.put, []

    def cutting(name, data, **condition):
        if not name.startswith(written) or cut:
            return put(name, data, **condition)
        cut.append(name)
        if not before:
            put(name, data, **condition)
        raise BucketUnavailable("planted by the test")

    monkeypatch.setattr(bucket, "put", cutting)
    with pytest.raises(BucketUnavailable):
        tell(app, claude, code)
    done = written == "claude/signins/" and not before
    assert use(app, claude) == ("ok" if done else "not_connected")
    assert len(listed(app)) == (1 if done else 0)          # shown only once it reaches the person
    assert tell(app, signed_in(app), code) == ("ok" if written == "claude/codes/" and before
                                               else "bad_code")
    assert tell(app, claude, code) == ("bad_code" if written == "claude/codes/" and before
                                       else "ok")


def test_a_call_cut_off_does_not_go_on_with_a_code_that_is_no_longer_good(app, monkeypatch):
    code, claude = coded(app), signed_in(app)

    def unreachable(*_args, **_kwargs):
        raise BucketUnavailable("planted by the test")

    with monkeypatch.context() as planted:
        planted.setattr(claude_connecting, "put_on_list", unreachable)
        with pytest.raises(BucketUnavailable):
            tell(app, claude, code)
    coded(app)
    assert tell(app, claude, code) == "bad_code"


# A Claude sign-in that is connected.

def test_another_code_of_the_same_person_changes_nothing_and_is_used_up(app, log):
    claude = connected(app)
    (before,) = browser(app, ANNA).get("/api/claude").get_json()["connections"]
    code = coded(app)
    assert tell(app, claude, code) == "ok"
    assert browser(app, ANNA).get("/api/claude").get_json()["connections"] == [before]
    assert tell(app, signed_in(app), code) == "bad_code"
    assert [what for what, _why in whats(log)].count("made") == 1


def test_a_connection_cannot_be_moved_to_another_person_until_the_first_presses_end(app, log):
    claude, code = connected(app), coded(app, BEN)
    for _ in range(2):
        assert tell(app, claude, code) == "connected_to_another"
        assert (whose(app, claude), listed(app, BEN)) == ("person-a", [])
    assert whats(log)[-1] == ("code_wrong", "another_person")
    assert tell(app, signed_in(app), code) == "bad_code"        # used up
    end(app, claude)
    assert use(app, claude) == "not_connected"
    assert tell(app, claude, code) == "bad_code"                # and for this one too
    assert tell(app, claude, coded(app, BEN)) == "ok"
    assert (whose(app, claude), listed(app), len(listed(app, BEN))) == ("person-b", [], 1)


def test_another_person_cannot_end_it(app):
    claude = connected(app)
    end(app, claude, BEN)
    assert whose(app, claude) == "person-a"


def test_a_person_taken_off_the_setting_holds_the_connection_still(tmp_path, clock, app):
    claude = connected(app)
    other = claude_front(tmp_path, clock, users="person-b")
    assert tell(other, claude, coded(other, BEN)) == "connected_to_another"
    assert use(other, claude) == "not_let_in"


def test_end_cut_off_between_its_writes_has_ended_it(app, monkeypatch):
    claude, bucket = connected(app), context_of(app)["state_bucket"]
    put = bucket.put

    def cut(name, data, **condition):
        if name.startswith("claude/users/"):
            raise BucketUnavailable("planted by the test")
        return put(name, data, **condition)

    client = browser(app, ANNA)
    path = "/api/claude/connections/" + sign_in_of(app, claude).connection
    with monkeypatch.context() as planted:
        planted.setattr(bucket, "put", cut)
        assert client.delete(path).status_code == 503
    assert (use(app, claude), listed(app)) == ("not_connected", [])
    assert client.delete(path).status_code == 204
    assert claude_users.read(context_of(app), "person-a")[0]["connections"] == []


# Two at once.

def first(app, monkeypatch, prefix, other):
    """Before the next write under `prefix`, `other()` is done, as by another front server."""
    bucket, done = context_of(app)["state_bucket"], []
    put = bucket.put

    def beaten(name, data, **condition):
        if name.startswith(prefix) and not done:
            done.append(name)
            other()
        return put(name, data, **condition)

    monkeypatch.setattr(bucket, "put", beaten)


def test_of_two_sign_ins_told_a_code_at_once_one_is_connected(app, monkeypatch):
    code, one, other = coded(app), signed_in(app), signed_in(app)
    answers = []
    first(app, monkeypatch, "claude/codes/", lambda: answers.append(tell(app, other, code)))
    assert (tell(app, one, code), answers) == ("bad_code", ["ok"])
    assert (use(app, one), use(app, other)) == ("not_connected", "ok")


@pytest.mark.parametrize("prefix", ["claude/codes/", "claude/users/", "claude/signins/"])
def test_the_same_call_twice_at_once_makes_one_connection(app, monkeypatch, prefix):
    code, claude, answers = coded(app), signed_in(app), []
    first(app, monkeypatch, prefix, lambda: answers.append(tell(app, claude, code)))
    assert (tell(app, claude, code), answers) == ("ok", ["ok"])
    assert len(listed(app)) == 1 and use(app, claude) == "ok"


def test_of_two_persons_codes_at_once_one_connects_and_the_other_is_refused(app, monkeypatch):
    mine, theirs, claude, answers = coded(app), coded(app, BEN), signed_in(app), []
    first(app, monkeypatch, "claude/signins/", lambda: answers.append(tell(app, claude, theirs)))
    assert (tell(app, claude, mine), answers) == ("connected_to_another", ["ok"])
    assert (whose(app, claude), listed(app), len(listed(app, BEN))) == ("person-b", [], 1)
    record, _marker = claude_users.read(context_of(app), "person-a")
    assert record["connections"] == []


def test_end_pressed_while_connecting_leaves_it_ended(app, monkeypatch):
    code, claude, client = coded(app), signed_in(app), browser(app, ANNA)
    path = "/api/claude/connections/" + sign_in_of(app, claude).connection
    first(app, monkeypatch, "claude/signins/", lambda: client.delete(path))
    assert tell(app, claude, code) == "not_connected"
    assert (use(app, claude), listed(app)) == ("not_connected", [])
    assert tell(app, claude, coded(app)) == "ok"


def test_a_renewal_while_connecting_loses_neither(app, monkeypatch):
    claude, got = signed_in(app), []
    first(app, monkeypatch, "claude/signins/", lambda: got.append(renewed(app, claude)))
    connected(app, tokens=claude)
    assert use(app, got[0]) == "ok"
    assert use(app, renewed(app, renewed(app, got[0]))) == "ok"


# The limits.

def test_five_wrong_codes_in_ten_minutes_by_one_sign_in(app, clock):
    code, claude = coded(app), signed_in(app)
    for _ in range(5):
        assert tell(app, claude, "00000000") == "bad_code"
        clock.advance(1)
    with pytest.raises(claude_users.Refused) as refused:    # the right one too
        claude_connecting.connect(context_of(app), sign_in_of(app, claude), code, ADDRESS)
    assert (refused.value.why, refused.value.wait_s) == ("too_many_codes", 595)
    assert tell(app, signed_in(app), "00000000") == "bad_code"
    clock.advance(595)
    assert tell(app, claude, code) == "ok"


def wrong(app, address):
    """What a wrong code told to a new sign-in from this address comes to."""
    return tell(app, signed_in(app), "00000000", address)


def test_thirty_wrong_codes_a_minute_from_one_address_and_a_right_one_is_taken_all_the_same(app, clock):
    for _ in range(30):
        assert wrong(app, "192.0.2.7") == "bad_code"
    assert wrong(app, "192.0.2.7") == "too_many_codes"
    assert tell(app, signed_in(app), coded(app), "192.0.2.7") == "ok"
    assert wrong(app, "192.0.2.8") == "bad_code"
    clock.advance(60)
    assert wrong(app, "192.0.2.7") == "bad_code"


def test_sixty_wrong_codes_a_minute_from_everywhere_and_a_right_one_is_taken_all_the_same(app, clock):
    for n in range(60):
        assert wrong(app, f"192.0.2.{n}") == "bad_code"
    assert wrong(app, "192.0.2.99") == "too_many_codes"
    assert tell(app, signed_in(app), coded(app), "192.0.2.99") == "ok"
    clock.advance(60)
    assert wrong(app, "192.0.2.99") == "bad_code"


def test_what_one_address_sends_past_its_own_count_fills_nobody_elses(app):
    for _ in range(70):
        wrong(app, "192.0.2.7")
    assert [wrong(app, f"192.0.2.{n}") for n in range(20, 50)] == ["bad_code"] * 30


def test_a_state_bucket_that_does_not_answer_counts_as_no_wrong_code(app, monkeypatch):
    code, claude = coded(app), signed_in(app)

    def unreachable(*_args, **_kwargs):
        raise BucketUnavailable("planted by the test")

    with monkeypatch.context() as planted:
        planted.setattr(claude_connecting, "read_sign_in", lambda *_: (None, None))
        planted.setattr(context_of(app)["state_bucket"], "get", unreachable)
        for _ in range(6):
            with pytest.raises(BucketUnavailable):
                tell(app, claude, code)
    assert tell(app, claude, code) == "ok"


def test_ten_codes_an_hour_for_one_person(app, clock):
    client = browser(app, ANNA)
    for _ in range(10):
        last = new_code(client)
    answer = client.post("/api/claude/code", json={"time_zone": "UTC"})
    assert answer.status_code == 429 and answer.headers["Retry-After"] == "3600"
    assert answer.get_json()["message"] == "You asked for 10 connection codes within an hour."
    assert tell(app, signed_in(app), last) == "ok"        # the last one is still good
    coded(app, BEN)
    clock.advance(3600)
    coded(app)


@pytest.mark.parametrize("body", [{}, [], {"time_zone": None}, {"time_zone": ""},
                                  {"time_zone": "A b"}, {"time_zone": "x" * 65}])
def test_a_code_asked_for_without_a_time_zone_is_refused(app, body):
    answer = browser(app, ANNA).post("/api/claude/code", json=body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
