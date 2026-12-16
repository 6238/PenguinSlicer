"""Only the newest front server does background work (README-details.md, "Two front servers
at once"; docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").

Two `Newest` on one folder of the state bucket stand for two front servers of one deploy, on
the fake clock; what each does with its answer is held in test_two_front_servers.py."""

import json

import pytest

from front_helpers import Lines
from penguin_front import newest as newest_module
from penguin_front.buckets import BucketUnavailable, ConditionFailed
from penguin_front.newest import ALWAYS, KIND, NAME, STALE_ROUNDS, Newest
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
                      "version": "v-a1b2", "round": 0,
                      "refreshed_at": "2026-11-27T22:14:05.000Z", "stops_marked": True}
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


def record_now(bucket):
    return read_record(bucket, NAME, KIND, Lines())[0]


def test_one_armed_does_no_work_and_reads_nothing_until_it_claims(bucket, clock):
    built = front_server(bucket, clock, "a")
    began = []
    built.on_take_up(lambda: began.append("work"))
    built.arm()
    bucket.refuse_reads = True                    # a read would be said: none is made
    assert not built.may_work("gathering") and not built.working
    built.round()
    assert began == [] and not built.working
    bucket.refuse_reads = False
    assert list(bucket.list("")) == []
    built.traffic()                               # Railway gives it traffic: it claims
    built.traffic()                               # once
    assert began == ["work"] and built.working
    assert built.may_work("gathering") and record_now(bucket)["boot"] == "a"


def test_traffic_claims_nothing_when_not_armed_nor_once_halted(bucket, clock):
    built = front_server(bucket, clock, "a")
    built.traffic()                               # a test's own application: no claim
    assert list(bucket.list("")) == []
    built.arm()
    built.halt()                                  # the stop began first
    built.traffic()
    assert built.claim() is False and list(bucket.list("")) == []


def test_the_newest_refreshes_its_record_at_each_round(bucket, clock):
    built = front_server(bucket, clock, "a")
    built.claim()
    for expected in (1, 2):
        clock.advance(5)
        built.round()
        record = record_now(bucket)
        assert record["round"] == expected and record["boot"] == "a"
    assert record["refreshed_at"] == "2026-11-27T22:14:15.000Z"
    assert record["started_at"] == "2026-11-27T22:14:05.000Z"


def test_a_refresh_that_cannot_be_written_is_said_once_until_one_is(bucket, clock):
    log = Lines()
    built = front_server(bucket, clock, "a", log)
    built.claim()
    real = bucket.put

    def refused(name, data, **condition):
        raise BucketUnavailable("refused, by the test")

    bucket.put = refused
    built.round()
    built.round()
    assert len(log.events("newest_record_unrefreshed")) == 1
    bucket.put = real
    built.round()
    bucket.put = refused
    built.round()
    assert len(log.events("newest_record_unrefreshed")) == 2


def test_a_refresh_another_wrote_before_is_left_and_read_next_round(bucket, clock,
                                                                   monkeypatch):
    built, other = front_server(bucket, clock, "a"), front_server(bucket, clock, "b")
    built.claim()
    real_write = newest_module.write_record

    def other_first(*args, **kwargs):              # the other claims between read and write
        monkeypatch.setattr(newest_module, "write_record", real_write)
        other.claim()
        return real_write(*args, **kwargs)

    monkeypatch.setattr(newest_module, "write_record", other_first)
    built.round()
    assert record_now(bucket)["boot"] == "b"       # the refresh was refused, not written over
    built.round()
    assert built.stood_down and not built.working


def stood_down_by(bucket, clock, old_boot="old", new_boot="new"):
    """(old, new, actions): the old front server stood down by the new one's claim."""
    actions = []
    old = front_server(bucket, clock, old_boot)
    old.on_stand_down(lambda: actions.append("down"))
    old.on_take_up(lambda: actions.append("up"))
    old.claim()
    clock.advance(30)
    new = front_server(bucket, clock, new_boot)
    new.claim()
    old.round()
    assert old.stood_down and actions == ["up", "down"]
    return old, new, actions


def test_one_stood_down_stays_down_while_the_newest_refreshes(bucket, clock):
    old, new, actions = stood_down_by(bucket, clock)
    for _ in range(3 * STALE_ROUNDS):
        new.round()
        old.round()
    assert old.stood_down and actions == ["up", "down"]
    assert new.may_work("sweep") and not old.may_work("sweep")


def test_a_replacement_that_died_after_its_claim_is_survived(bucket, clock):
    """The new one claimed, then died (its process gone): its record is never refreshed
    again. The old one takes the work up again after STALE_ROUNDS rounds, not before."""
    log = Lines()
    old, new, actions = stood_down_by(bucket, clock)
    old._log = log
    for _ in range(STALE_ROUNDS - 1):
        old.round()
    assert old.stood_down and actions == ["up", "down"]
    old.round()                               # the record unchanged at six rounds in a row
    assert not old.stood_down and old.working and actions == ["up", "down", "up"]
    record = record_now(bucket)
    assert record["boot"] == "old" and record["started_at"] == "2026-11-27T22:14:05.000Z"
    [line] = log.events("front_server_took_up")
    assert (line["stale_boot"], line["stale_round"], line["rounds"]) == ("new", 0, STALE_ROUNDS)
    assert old.may_work("gathering")
    assert not new.may_work("gathering")      # were the new one alive after all, it stands down


def test_a_record_refreshed_by_the_newest_resets_the_count(bucket, clock):
    old, new, _actions = stood_down_by(bucket, clock)
    for _ in range(STALE_ROUNDS - 1):
        old.round()
    new.round()                               # a late refresh: alive after all
    for _ in range(STALE_ROUNDS):
        old.round()
    assert old.stood_down
    old.round()
    assert not old.stood_down


def test_stale_rounds_is_six_of_the_gatherings_five_seconds():
    assert (STALE_ROUNDS, newest_module.ROUND_S) == (6, 5)


def test_two_stood_down_that_take_up_at_once_leave_one_at_work(bucket, clock, monkeypatch):
    first, _new, _actions = stood_down_by(bucket, clock, "first", "new")
    second = front_server(bucket, clock, "second")
    second.claim()
    second._stood_down = True                 # stood down by the same record, below
    write_record(bucket, NAME, KIND, {"boot": "new", "started_at": "x", "version": None,
                                      "round": 9})
    for _ in range(STALE_ROUNDS):             # the record read, then unchanged five times
        first.round()
        second.round()
    assert first.stood_down and second.stood_down
    real = newest_module.write_record

    def first_writes_first(bucket_, name, kind, record, **condition):
        # Both read the stale record; the first's write lands between the second's read
        # and its write.
        if record["boot"] == "second":
            monkeypatch.setattr(newest_module, "write_record", real)
            first.round()
        return real(bucket_, name, kind, record, **condition)

    monkeypatch.setattr(newest_module, "write_record", first_writes_first)
    second.round()
    # The first wrote under the stale record's marker; the second's write under the same
    # marker was refused.
    assert [first.stood_down, second.stood_down] == [False, True]
    assert record_now(bucket)["boot"] == "first"
    for _ in range(3 * STALE_ROUNDS):
        first.round()
        second.round()
    assert [first.may_work("sweep"), second.may_work("sweep")] == [True, False]


def test_two_that_claim_at_once_leave_one_at_work(bucket, clock):
    one, two = front_server(bucket, clock, "one"), front_server(bucket, clock, "two")
    one.claim()
    two.claim()
    for _ in range(3 * STALE_ROUNDS):
        one.round()
        two.round()
    assert [one.working, two.working] == [False, True]
    assert [one.may_work("sweep"), two.may_work("sweep")] == [False, True]


def test_a_record_of_the_previous_release_is_never_taken_up(bucket, clock):
    """A previous release's front server writes its record once and never refreshes it."""
    old = front_server(bucket, clock, "old")
    old.claim()
    write_record(bucket, NAME, KIND, {"boot": "prev", "started_at": "2026-11-27T23:00:00.000Z",
                                      "version": "v-prev"})
    assert not old.may_work("gathering")
    for _ in range(3 * STALE_ROUNDS):
        old.round()
    assert old.stood_down


def test_a_record_of_a_newer_format_is_never_taken_up(bucket, clock):
    old = front_server(bucket, clock, "old")
    old.claim()
    bucket.put(NAME, json.dumps({"format": 99, "boot": "z"}).encode())
    assert not old.may_work("following")
    for _ in range(3 * STALE_ROUNDS):
        old.round()
    assert old.stood_down


def test_a_record_removed_while_stood_down_is_taken_up_at_once(bucket, clock):
    old, _new, actions = stood_down_by(bucket, clock)
    bucket.delete(NAME)
    old.round()
    assert not old.stood_down and record_now(bucket)["boot"] == "old"


def test_a_state_bucket_that_fails_while_stood_down_neither_counts_nor_takes_up(bucket,
                                                                               clock):
    old, _new, _actions = stood_down_by(bucket, clock)
    bucket.refuse_reads = True
    for _ in range(3 * STALE_ROUNDS):
        old.round()
    assert old.stood_down
    bucket.refuse_reads = False
    for _ in range(STALE_ROUNDS - 1):
        old.round()
    bucket.refuse_writes = True               # stale, but its taking up cannot be written
    old.round()
    old.round()
    assert old.stood_down
    bucket.refuse_writes = False
    old.round()
    assert not old.stood_down


def test_a_halted_one_never_takes_up(bucket, clock):
    old, _new, actions = stood_down_by(bucket, clock)
    old.halt()
    for _ in range(3 * STALE_ROUNDS):
        old.round()
    assert old.stood_down and actions == ["up", "down"]


def test_its_rounds_run_at_its_interval_until_stopped(bucket, clock):
    built = Newest(bucket=bucket, clock=clock, log=Lines(), boot="a", every_s=5)
    built.claim()
    built.start()
    built.loop.wait_for_runs(1)
    clock.wait_for_sleepers(1)
    clock.advance(5)
    built.loop.wait_for_runs(2)
    assert record_now(bucket)["round"] == 2
    assert built.stop(10) and built.loop.seconds == 5


def test_the_record_is_a_kind_of_the_front_servers_records(bucket, clock):
    write_record(bucket, NAME, KIND, {"boot": "x", "started_at": None, "version": None})
    assert read_record(bucket, NAME, KIND, Lines())[0]["format"] == 1


# A front server that crashed and came back says so (the Sentry design's details, "Front
# server restarted without a stop"; docs/plans/2026-12-16-sentry-plan.md, decision 6).

def _record_of_before(bucket, clock, *, stopped=False, marked=True, boot="dead", age_s=None,
                      version="v-dead"):
    """The record a front server of before left: refreshed `age_s` ago (by default past the
    stale bound), with `stopped_at` when it stopped, and `stops_marked` unless it is of
    today's release, which never writes it."""
    age_s = STALE_ROUNDS * newest_module.ROUND_S + 1 if age_s is None else age_s
    record = {"boot": boot, "started_at": "2026-11-27T21:00:00.000Z", "version": version,
              "round": 40,
              "refreshed_at": newest_module.utc_milliseconds(clock.now() - age_s)}
    if marked:
        record["stops_marked"] = True
    if stopped:
        record["stopped_at"] = newest_module.utc_milliseconds(clock.now() - age_s)
    write_record(bucket, NAME, KIND, record)


def test_a_claim_over_a_fresh_record_says_nothing(bucket, clock):
    log = Lines()
    _record_of_before(bucket, clock, age_s=STALE_ROUNDS * newest_module.ROUND_S - 1)
    assert front_server(bucket, clock, "a", log).claim()
    assert log.events("front_server_restarted") == []


def test_a_claim_over_a_stale_record_that_stopped_says_nothing(bucket, clock):
    log = Lines()
    _record_of_before(bucket, clock, stopped=True)
    assert front_server(bucket, clock, "a", log).claim()
    assert log.events("front_server_restarted") == []


def test_a_claim_over_a_stale_record_with_no_stop_says_it_restarted(bucket, clock):
    log = Lines()
    _record_of_before(bucket, clock, age_s=3 * 3600)
    assert front_server(bucket, clock, "a", log).claim()
    # START is Fri 2026-11-27 14:14:05 PT: the record was last refreshed at 11:14 that day.
    assert log.events("front_server_restarted") == [
        {"event": "front_server_restarted", "stale_boot": "dead",
         "refreshed_at": "Fri 11-27 11:14", "seen_at": "14:14", "stale_version": "v-dead"}]
    # Its own record is written all the same, marked.
    assert record_now(bucket)["boot"] == "a" and record_now(bucket)["stops_marked"] is True


def test_the_restart_names_the_day_of_each_time_when_they_differ(bucket, clock):
    log = Lines()
    _record_of_before(bucket, clock, age_s=20 * 3600)
    front_server(bucket, clock, "a", log).claim()
    line = log.events("front_server_restarted")[0]
    assert (line["refreshed_at"], line["seen_at"]) == ("Thu 11-26 18:14", "Fri 11-27 14:14")


def test_a_claim_over_a_stale_record_of_todays_release_says_nothing(bucket, clock):
    log = Lines()
    _record_of_before(bucket, clock, marked=False)
    assert front_server(bucket, clock, "a", log).claim()
    assert log.events("front_server_restarted") == []


def test_a_claim_over_no_record_or_one_it_cannot_read_says_nothing(bucket, clock):
    log = Lines()
    assert front_server(bucket, clock, "a", log).claim()
    bucket.delete(NAME)
    bucket.put(NAME, b"not a record")
    assert front_server(bucket, clock, "b", log).claim()
    _record_of_before(bucket, clock)
    bucket.refuse_reads = True
    assert front_server(bucket, clock, "c", log).claim()
    assert log.events("front_server_restarted") == []


def test_a_take_up_gives_the_same_verdicts(bucket, clock):
    for stopped, marked, expected in ((False, True, 1), (True, True, 0), (False, False, 0)):
        log = Lines()
        old, _new, _actions = stood_down_by(bucket, clock)
        old._log = log
        # The newer one's record, left by it as it died, stopped or was replaced.
        _record_of_before(bucket, clock, boot="new", stopped=stopped, marked=marked,
                          age_s=0)
        for _ in range(STALE_ROUNDS + 1):
            clock.advance(newest_module.ROUND_S)
            old.round()
        assert not old.stood_down
        assert len(log.events("front_server_restarted")) == expected, (stopped, marked)
        bucket.delete(NAME)


def test_the_new_fields_change_no_verdict_of_todays_reading(bucket, clock):
    # A front server of today's release reads a record holding `stopped_at` and
    # `stops_marked` through the same code path as before: read, its mark and round seen.
    _record_of_before(bucket, clock, stopped=True)
    record, _marker = read_record(bucket, NAME, KIND, Lines())
    assert newest_module._seen(record) == ("dead", 40)
    old = front_server(bucket, clock, "a")
    old.claim()
    clock.advance(1)
    _record_of_before(bucket, clock, boot="newer", stopped=True, age_s=0)
    assert not old.may_work("sweep") and old.stood_down


def test_stopped_at_is_written_at_the_stop_under_its_own_marker(bucket, clock):
    built = front_server(bucket, clock, "a")
    built.claim()
    clock.advance(12)
    built.halt()
    built.mark_stopped()
    record = record_now(bucket)
    assert record["boot"] == "a" and record["stopped_at"] == "2026-11-27T22:14:17.000Z"
    assert record["stops_marked"] is True


def test_a_stood_down_one_never_writes_its_stop_over_the_newer_ones_record(bucket, clock):
    old, _new, _actions = stood_down_by(bucket, clock)
    before = bucket.get(NAME)
    old.halt()
    old.mark_stopped()
    assert bucket.get(NAME) == before


def test_one_that_never_claimed_or_cannot_reach_the_bucket_writes_no_stop(bucket, clock):
    log = Lines()
    never = front_server(bucket, clock, "a", log)
    never.mark_stopped()
    assert list(bucket.list("")) == []
    built = front_server(bucket, clock, "b", log)
    built.claim()
    before = bucket.get(NAME)
    bucket.refuse_reads = True
    built.mark_stopped()
    bucket.refuse_reads = False
    assert bucket.get(NAME) == before
