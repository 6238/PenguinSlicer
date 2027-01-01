"""The relay's `history` callable, which the front server passes (contracts/relay-caller.md, "To
be built", "The history callable"): `history(group, user, entry, lines) -> bool` writes one
printer entry of the Onshape group's history with `configuration_history.record_printers`;
True once written and for a repeat; False while the state bucket does not answer, so that the
relay calls again; a call of another shape is a line and True. All on a fake clock."""

import json

import pytest

import relay_fake
from front_helpers import Lines, shut
from penguin_front import configuration_history as history
from penguin_front.records import read_record
from penguin_front.relaying import history_writer
from printer_helpers import printer_app
from sliced_helpers import Failing

GROUP = "dev-group"
ENTRY = "f4j7m2x9c5v8b1n6q3wk"
USER = {"user_key": "dev-user", "name": "Development User"}
LINES = [{"what": "printer", "how": "added", "name": "Shop H2S", "connector_name": "Shop"}]


@pytest.fixture
def bucket(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


@pytest.fixture
def log():
    return Lines()


def head(bucket):
    record, _marker = read_record(bucket, history.head_name(GROUP, ENTRY), history.KIND,
                                  Lines())
    return record


def test_an_entry_is_written_with_the_relays_user_as_the_historys(bucket, log):
    assert history_writer(bucket, log)(GROUP, USER, ENTRY, LINES) is True
    written = head(bucket)
    assert written["user"] == {"id": "dev-user", "name": "Development User"}
    assert (written["kind"], written["lines"]) == ("printers", LINES)


def test_a_repeat_answers_true_and_writes_nothing(bucket, log, clock):
    writer = history_writer(bucket, log)
    assert writer(GROUP, USER, ENTRY, LINES) is True
    first = head(bucket)
    clock.advance(3600)
    assert writer(GROUP, USER, ENTRY, LINES[:0]) is True
    assert head(bucket) == first


def test_a_bucket_that_does_not_answer_is_false_with_no_line_and_true_once_it_does(bucket,
                                                                                   log):
    writer = history_writer(bucket, log)
    bucket.refuse_writes = True
    assert writer(GROUP, USER, ENTRY, LINES) is False
    assert log.lines == []
    bucket.refuse_writes = False
    assert writer(GROUP, USER, ENTRY, LINES) is True


@pytest.mark.parametrize("how", ["moved_out", "moved_in"])
def test_a_move_is_in_both_histories(bucket, log, how):
    line = {"what": "printer_connector", "how": how, "name": "Shop", "configuration": "Only me"}
    assert history_writer(bucket, log)(GROUP, USER, ENTRY, [line]) is True
    assert head(bucket)["lines"] == [line] and log.lines == []


@pytest.mark.parametrize("user, entry, lines", [
    (USER, ENTRY, [{"what": "printer", "how": "added", "name": "H2S", "serial": "planted"}]),
    (USER, ENTRY, [{"what": "printer", "how": "moved_in", "name": "H2S"}]),
    (USER, ENTRY, [{"what": "printer_connector", "how": "renamed", "name": "Shop",
                    "configuration": "Only me"}]),
    (USER, "not-an-entry", LINES),
    ({"id": "dev-user", "name": "D"}, ENTRY, LINES),
    ("dev-user", ENTRY, LINES),
])
def test_a_call_of_another_shape_writes_a_line_and_answers_true(bucket, log, user, entry,
                                                               lines):
    assert history_writer(bucket, log)(GROUP, user, entry, lines) is True
    [line] = log.events("configuration_history_failed")
    assert (line["group"], line["step"]) == (GROUP, "printers")
    assert "planted" not in json.dumps(log.lines)


def test_the_relay_is_made_with_the_history_writer(tmp_path, clock, standin, bucket, log):
    app = printer_app(tmp_path, clock, log, standin, bucket)
    try:
        writer = app.extensions["penguin_front"]["relay"].made_with["history"]
        assert writer(GROUP, USER, ENTRY, LINES) is True
        assert head(bucket)["lines"] == LINES
    finally:
        shut(app, standin)


def test_the_stand_in_relay_takes_the_history_keyword():
    relay = relay_fake.Relay(None, None, None, None, relay_fake.SecretKeys(b"k" * 32), None,
                             history=print)
    assert relay.made_with["history"] is print
