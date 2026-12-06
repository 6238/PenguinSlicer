"""Only the newest front server does background work (README-details.md, "Two front servers
at once"; docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").

Two `Newest` on one folder of the state bucket stand for two front servers of one deploy, on
the fake clock; what each does with its answer is held in test_two_front_servers.py."""

import json

import pytest

from front_helpers import Lines
from penguin_front import newest as newest_module
from penguin_front.buckets import ConditionFailed
from penguin_front.newest import ALWAYS, KIND, NAME, Newest
from penguin_front.records import read_record, write_record
from sliced_helpers import Failing


@pytest.fixture
def bucket(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


def front_server(bucket, clock, boot, log=None):
    return Newest(bucket=bucket, clock=clock, log=log or Lines(), version="v-" + boot,
                  boot=boot)


def test_one_never_started_reads_nothing_and_works(bucket, clock):
    bucket.refuse_reads = bucket.refuse_writes = True
    built = front_server(bucket, clock, "a")
    assert built.may_work("gathering") and ALWAYS.may_work("sweep")
    bucket.refuse_reads = False
    assert list(bucket.list("")) == [] and not ALWAYS.stood_down


def test_the_start_writes_the_record_and_the_newest_goes_on_working(bucket, clock):
    log = Lines()
    old = front_server(bucket, clock, "a1b2", log)
    assert old.claim()
    record, _ = read_record(bucket, NAME, KIND, Lines())
    assert record == {"format": 1, "boot": "a1b2", "started_at": "2026-11-27T22:14:05.000Z",
                      "version": "v-a1b2"}
    assert log.events("front_server_newest") == [
        {"event": "front_server_newest", "boot": "a1b2",
         "started_at": "2026-11-27T22:14:05.000Z"}]
    assert old.may_work("gathering") and old.may_work("sweep")


def test_one_that_finds_a_newer_one_stands_down_at_once_and_for_good(bucket, clock):
    log, halted = Lines(), []
    old = front_server(bucket, clock, "old", log)
    old.on_stand_down(lambda: halted.append("loops"))
    old.on_stand_down(lambda: halted.append("relay"))
    old.claim()
    clock.advance(30)
    new = front_server(bucket, clock, "new")
    new.claim()
    assert not old.may_work("gathering")
    assert halted == ["loops", "relay"]
    [line] = log.events("front_server_stood_down")
    assert (line["newer_boot"], line["work"], line["newer_started_at"]) == \
        ("new", "gathering", "2026-11-27T22:14:35.000Z")
    bucket.refuse_reads = True                    # read no more: the answer is kept
    assert not old.may_work("sweep") and old.stood_down
    assert halted == ["loops", "relay"] and len(log.events("front_server_stood_down")) == 1
    bucket.refuse_reads = False
    assert new.may_work("sweep")


def test_a_start_whose_write_failed_writes_before_its_first_round(bucket, clock):
    log = Lines()
    built = front_server(bucket, clock, "a", log)
    bucket.refuse_writes = True
    assert not built.claim()
    assert log.events("newest_record_unwritten")[0]["boot"] == "a"
    assert built.may_work("collecting")           # still refused: works, as it was
    bucket.refuse_writes = False
    assert built.may_work("gathering")
    assert read_record(bucket, NAME, KIND, Lines())[0]["boot"] == "a"
    assert built.may_work("sweep")


def test_a_start_whose_write_failed_writes_over_an_older_front_servers_record(bucket, clock):
    older = front_server(bucket, clock, "older")
    older.claim()
    clock.advance(5)
    built = front_server(bucket, clock, "built")
    bucket.refuse_writes = True
    built.claim()
    bucket.refuse_writes = False
    assert built.may_work("gathering")
    assert read_record(bucket, NAME, KIND, Lines())[0]["boot"] == "built"
    assert not older.may_work("gathering")


def test_a_start_whose_write_failed_never_takes_the_place_of_a_later_one(bucket, clock):
    built = front_server(bucket, clock, "built")
    bucket.refuse_writes = True
    built.claim()
    bucket.refuse_writes = False
    clock.advance(5)
    later = front_server(bucket, clock, "later")
    later.claim()
    assert not built.may_work("gathering")
    assert read_record(bucket, NAME, KIND, Lines())[0]["boot"] == "later"
    assert later.may_work("gathering")


def test_a_retried_write_that_another_wins_is_read_again_next_round(bucket, clock,
                                                                   monkeypatch):
    built = front_server(bucket, clock, "built")
    bucket.refuse_writes = True
    built.claim()
    bucket.refuse_writes = False

    def refused(*_args, **_kwargs):
        raise ConditionFailed("another wrote first, by the test")

    monkeypatch.setattr(newest_module, "write_record", refused)
    assert built.may_work("gathering")
    monkeypatch.undo()
    clock.advance(5)
    front_server(bucket, clock, "later").claim()
    assert not built.may_work("gathering")


def test_a_record_removed_by_hand_is_written_again(bucket, clock):
    built = front_server(bucket, clock, "a")
    built.claim()
    bucket.delete(NAME)
    assert built.may_work("gathering")
    assert read_record(bucket, NAME, KIND, Lines())[0]["boot"] == "a"


def test_a_state_bucket_that_does_not_answer_leaves_it_working_said_once(bucket, clock):
    log = Lines()
    built = front_server(bucket, clock, "a", log)
    built.claim()
    bucket.refuse_reads = True
    assert built.may_work("gathering") and built.may_work("sweep")
    assert len(log.events("newest_record_unread")) == 1
    bucket.refuse_reads = False
    assert built.may_work("gathering")
    bucket.refuse_reads = True
    assert built.may_work("gathering")
    assert len(log.events("newest_record_unread")) == 2


def test_a_record_of_a_newer_format_is_a_newer_front_servers(bucket, clock):
    log = Lines()
    built = front_server(bucket, clock, "a", log)
    built.claim()
    bucket.put(NAME, json.dumps({"format": 99, "boot": "z"}).encode())
    assert not built.may_work("following")
    assert log.events("front_server_stood_down")[0]["newer_boot"] is None


def test_the_record_is_a_kind_of_the_front_servers_records(bucket, clock):
    write_record(bucket, NAME, KIND, {"boot": "x", "started_at": None, "version": None})
    assert read_record(bucket, NAME, KIND, Lines())[0]["format"] == 1
