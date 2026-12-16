"""The record of faults sent (docs/specs/2026-12-15-sentry-design-details.md, "The records of
faults sent"): written at most once a minute by the round of the front server at work,
conditional on its marker; a refused write read again and merged; nothing written by a front
server stood down; written at once by an excepthook; and a state bucket that hangs on the
write leaves a request answered."""

import json
import threading

from front_fakes import BACKSTOP_S
from front_helpers import front
from penguin_front import sentry
from penguin_front.buckets import FolderBucket
from sentry_helpers import routed


class Newest:
    def __init__(self, working=True):
        self.working = working


def _stored(tmp_path, clock):
    data, _marker = FolderBucket(tmp_path / "state", clock).get(sentry.RECORD_NAME)
    return json.loads(data)


def _fault(sender, name):
    sender.error({"component": "front", "event": name}, ["front", name, "x"], "t")


def test_the_round_writes_the_record_at_most_once_a_minute(tmp_path, clock, sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    sender.newest = Newest()
    puts = []
    real_put = sender.bucket.put

    def put(name, data, **kwargs):
        puts.append(name)
        return real_put(name, data, **kwargs)

    sender.bucket.put = put
    _fault(sender, "one")
    sender.round()
    _fault(sender, "two")
    sender.round()                                       # within the minute: not written
    assert puts == [sentry.RECORD_NAME]
    clock.advance(sentry.RECORD_WRITE_S)
    sender.round()
    assert len(puts) == 2
    record = _stored(tmp_path, clock)
    assert record["format"] == 1 and record["errors_today"] == 2
    assert set(record["faults"]) == {"front|one|x", "front|two|x"}
    assert record["release_started"].startswith("a" * 40 + "@")
    sender.round()                                       # nothing changed: nothing written
    clock.advance(sentry.RECORD_WRITE_S)
    sender.round()
    assert len(puts) == 2


def test_a_stood_down_front_server_writes_nothing(tmp_path, clock, sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    sender.newest = Newest(working=False)
    _fault(sender, "one")
    sender.round()
    assert not (tmp_path / "state" / "sentry").exists()


def test_a_refused_write_is_read_again_and_merged(tmp_path, clock, sentry_sent):
    one, _log1, _said1 = routed(tmp_path, clock)
    two, _log2, _said2 = routed(tmp_path, clock)
    one.newest = two.newest = Newest()
    _fault(one, "first")
    one.round()
    clock.advance(10)
    _fault(two, "second")
    _fault(two, "third")
    two.round()                         # its write is refused (the record exists): merged
    record = _stored(tmp_path, clock)
    assert set(record["faults"]) == {"front|first|x", "front|second|x", "front|third|x"}
    assert record["errors_today"] == 2                  # the larger count, not the sum
    clock.advance(sentry.RECORD_WRITE_S)
    _fault(one, "fourth")
    one.round()                         # its marker is old: read again, merged, written
    assert set(_stored(tmp_path, clock)["faults"]) == {
        "front|first|x", "front|second|x", "front|third|x", "front|fourth|x"}


def test_a_second_front_server_reads_the_first_ones_record(tmp_path, clock, sentry_sent):
    one, _log, _said = routed(tmp_path, clock)
    one.newest = Newest()
    _fault(one, "standing")
    one.round()
    two, _log2, _said2 = routed(tmp_path, clock, read=False)
    assert two.read_record() is True
    clock.advance(120)
    _fault(two, "standing")
    assert len(sentry_sent) == 1                        # a repeat in the second


def test_a_state_bucket_that_does_not_answer_leaves_the_record_unread(tmp_path, clock):
    sender, _log, _said = routed(tmp_path, clock, read=False)

    def broken(name):
        raise OSError("no answer")

    sender.bucket.get = broken
    assert sender.read_record() is False and sender.record_read is False


def test_an_excepthooks_write_is_at_once(tmp_path, clock, sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    _fault(sender, "crash")
    assert sender.write_record() is True
    assert "front|crash|x" in _stored(tmp_path, clock)["faults"]


def test_a_state_bucket_that_hangs_on_the_write_leaves_a_request_answered(tmp_path, clock,
                                                                         sentry_sent):
    app = front(tmp_path, clock)
    sender = app.extensions["penguin_front"]["sentry"]
    sender.newest = Newest()
    sender.record_read = True
    release, entered = threading.Event(), threading.Event()
    real_put = sender.bucket.put

    def hanging(name, data, **kwargs):
        if name == sentry.RECORD_NAME:
            entered.set()
            release.wait(BACKSTOP_S)                     # a hang guard only
        return real_put(name, data, **kwargs)

    sender.bucket.put = hanging
    _fault(sender, "one")
    writer = threading.Thread(target=sender.round, daemon=True)
    writer.start()
    assert entered.wait(BACKSTOP_S)
    try:
        assert app.test_client().get("/health").status_code == 200
    finally:
        release.set()
        writer.join(BACKSTOP_S)
