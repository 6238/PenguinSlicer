"""A connection code works once, for 15 minutes, and wrong tries are limited."""

import pytest

from claude_helpers import (ANNA, BEN, answer_of, browser, claude_front, connect_path,
                            context_of, new_code, type_code)
from front_helpers import Lines
from penguin_front.buckets import ConditionFailed
from penguin_front.claude_page import NOT_TAKEN


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log)


def assert_not_taken(answer, why, status=400):
    assert answer.status_code == status
    assert NOT_TAKEN[why] in answer.get_data(as_text=True)
    assert 'name="code"' in answer.get_data(as_text=True)      # still on the page


def test_a_code_connects_once(app, log):
    code = new_code(browser(app, ANNA))
    assert answer_of(type_code(app, code))["code"]
    assert_not_taken(type_code(app, code), "no_longer_good")
    assert [(line["what"], line.get("why")) for line in log.events("claude_connection")] == [
        ("code_made", None), ("code_wrong", "no_longer_good")]


def test_a_code_is_read_as_a_pairing_code_is(app):
    code = new_code(browser(app, ANNA))
    typed = f" {code[:4].lower()}-{code[4:].lower()} ".replace("0", "o").replace("1", "l")
    assert answer_of(type_code(app, typed))["code"]


def test_a_code_is_good_for_fifteen_minutes(app, clock):
    client = browser(app, ANNA)
    code = new_code(client)
    clock.advance(15 * 60 - 1)
    assert client.get("/api/claude").get_json()["code"] is not None
    clock.advance(1)
    assert client.get("/api/claude").get_json()["code"] is None
    assert_not_taken(type_code(app, code), "no_longer_good")


def test_a_new_code_ends_the_one_before_and_no_other_persons(tmp_path, clock):
    app = claude_front(tmp_path, clock, users="person-a,person-b")
    first, other = new_code(browser(app, ANNA)), new_code(browser(app, BEN))
    second = new_code(browser(app, ANNA))
    assert_not_taken(type_code(app, first), "no_longer_good")
    assert answer_of(type_code(app, second))["code"]
    assert answer_of(type_code(app, other))["code"]


def test_of_two_who_type_a_code_at_once_one_connects(app, monkeypatch):
    code, bucket = new_code(browser(app, ANNA)), context_of(app)["state_bucket"]
    put = bucket.put

    def beaten(name, data, **condition):
        if name.startswith("claude/codes/"):
            put(name, data, **condition)
            raise ConditionFailed(name)
        return put(name, data, **condition)

    monkeypatch.setattr(bucket, "put", beaten)
    assert_not_taken(type_code(app, code), "no_longer_good")


@pytest.mark.parametrize("typed", ["", "ABC", "ABCDEFG!", "00000000", "0" * 5000, "é" * 8])
def test_what_is_no_code_of_ours_is_wrong(app, typed):
    assert_not_taken(type_code(app, typed), "wrong")


def test_the_form_without_its_field_sent_twice_or_too_large_is_a_wrong_code(app):
    client = app.test_client()
    code = new_code(browser(app, ANNA))
    for body in ("", f"code={code}&code={code}", f"code={code}&more=" + "x" * 70_000):
        assert_not_taken(client.post(connect_path(), data=body,
                                     content_type="application/x-www-form-urlencoded"), "wrong")


def test_a_code_of_somebody_no_longer_let_in_connects_nothing(tmp_path, clock):
    code = new_code(browser(claude_front(tmp_path, clock), ANNA))
    assert_not_taken(type_code(claude_front(tmp_path, clock, users="person-b"), code),
                     "no_longer_good")


def test_ten_wrong_codes_a_minute_from_one_address(app, clock):
    code = new_code(browser(app, ANNA))
    here, there = ({"environ_base": {"REMOTE_ADDR": one}} for one in ("203.0.113.5", "203.0.113.6"))
    for _ in range(10):
        assert_not_taken(type_code(app, "00000000", **here), "wrong")
    # The right one too, or a program could go on guessing.
    assert_not_taken(type_code(app, code, **here), "too_many", 429)
    assert_not_taken(type_code(app, "00000000", **there), "wrong")
    clock.advance(60)
    assert answer_of(type_code(app, code, **here))["code"]


def test_sixty_wrong_codes_a_minute_from_everywhere_and_right_ones_do_not_count(app):
    for n in range(60):
        where = {"environ_base": {"REMOTE_ADDR": f"203.0.113.{n}"}}
        if n < 3:
            assert answer_of(type_code(app, new_code(browser(app, ANNA)), **where))["code"]
        assert_not_taken(type_code(app, "00000000", **where), "wrong")
    other = {"environ_base": {"REMOTE_ADDR": "198.51.100.1"}}
    assert_not_taken(type_code(app, "00000000", **other), "too_many", 429)
    assert context_of(app)["claude_wrong_codes"].users() == 60     # none left counted for it


def test_ten_codes_an_hour_for_one_person(tmp_path, clock):
    app = claude_front(tmp_path, clock, users="everyone")
    client = browser(app, ANNA)
    for _ in range(10):
        last = new_code(client)
    answer = client.post("/api/claude/code", json={"time_zone": "UTC"})
    assert answer.status_code == 429 and answer.headers["Retry-After"] == "3600"
    assert answer.get_json()["message"] == "You asked for 10 connection codes within an hour."
    assert answer_of(type_code(app, last))["code"]        # the last one is still good
    new_code(browser(app, BEN))
    clock.advance(3600)
    new_code(browser(app, ANNA))


@pytest.mark.parametrize("body", [{}, [], {"time_zone": None}, {"time_zone": ""},
                                  {"time_zone": "A b"}, {"time_zone": "x" * 65}])
def test_a_code_asked_for_without_a_time_zone_is_refused(app, body):
    answer = browser(app, ANNA).post("/api/claude/code", json=body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
