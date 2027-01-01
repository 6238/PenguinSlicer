"""The sliced file's second rule, from phase 5: a sliced file a delivery job uses is kept, and
its two hours also count from its last print's end, wherever the front server reckons expiry
(README-details.md, "Two hours, the sweep, and the backstop" and "Running the relay, from
phase 5", item 7; contracts/relay-caller.md, "The sliced files" and "What the front server
asks of the relay for itself"). All on a fake clock against the stand-in relay; none waits."""

import pytest

import relay_fake
from front_helpers import Lines
from penguin_front import sliced
from penguin_front.errors import FRONT_REPORTS
from penguin_front.keeping import NO_USE, Keeping, Use
from penguin_front.records import write_record
from penguin_front.relaying import SlicedFiles
from printer_helpers import app, bucket, calls, client, example, log, relay  # noqa: F401
from sliced_helpers import ENDED, ENDED_AT, FILE, GROUP, JOB, USER, at, get, write_stored

HOUR = 3600


def use(relay, *, live=False, last_ended_at=None, job=JOB):
    relay.uses[(GROUP, job)] = relay_fake.SliceUse(live=live, last_ended_at=last_ended_at)


def details(client):
    return get(client, f"/api/slices/{JOB}/summary")


def sweeper(app):
    return app.extensions["penguin_front"]["sweeper"]


# The rule itself.

def test_a_sliced_file_whose_use_is_live_is_never_due():
    record = {"slice": JOB, "slice_ended_at": ENDED_AT}
    assert sliced.expires(record, Use(live=True)) is None
    assert not sliced.due(record, ENDED + 1000 * HOUR, Use(live=True))
    assert sliced.due(record, ENDED + 2 * HOUR, NO_USE)


def test_the_two_hours_count_from_the_later_of_the_slices_end_and_the_last_prints():
    record = {"slice": JOB, "slice_ended_at": ENDED_AT}
    printed = Use(last_ended_at=ENDED + 5 * HOUR)
    assert sliced.expires(record, printed) == ENDED + 7 * HOUR
    assert sliced.expires(record, Use(last_ended_at=ENDED - HOUR)) == ENDED + 2 * HOUR


def test_a_relay_whose_store_fails_counts_as_not_due_with_a_line():
    class Failing:
        def slice_use(self, group, slice):
            raise relay_fake.StoreUnavailable("the store, by the test")

    lines = Lines()
    got = Keeping(Failing(), relay_fake, lines).use({"slice": JOB, "group": GROUP})
    assert got == Use(known=False) and got.kept
    assert not sliced.due({"slice": JOB, "slice_ended_at": ENDED_AT}, ENDED + 9 * HOUR, got)
    [line] = lines.events("slice_use_failed")
    assert (line["group"], line["slice"]) == (GROUP, JOB)
    assert "StoreUnavailable" in line["why"]


@pytest.mark.parametrize("uses, kept, last_ended_at", [
    ({GROUP: (False, 5.0), "second": (True, None), "third": (False, 9.0)}, True, 9.0),
    ({GROUP: (False, None), "second": (False, 7.0), "third": (False, 3.0)}, False, 7.0),
    ({}, False, None),
])
def test_a_file_sent_in_another_configuration_is_kept_while_its_job_lives(uses, kept,
                                                                         last_ended_at):
    relay = relay_fake.Relay(None, None, None, None, relay_fake.SecretKeys(b"k" * 32), None)
    relay.uses = {(group, JOB): relay_fake.SliceUse(live=live, last_ended_at=ended)
                  for group, (live, ended) in uses.items()}
    got = Keeping(relay, relay_fake, Lines()).use(
        {"slice": JOB, "group": GROUP, "sent_under": ["second", "third"]})
    assert (got.kept, got.last_ended_at) == (kept, last_ended_at)


def test_without_a_relay_or_a_group_the_relay_is_never_asked():
    assert Keeping(None, None, Lines()).use({"slice": JOB, "group": GROUP}) is NO_USE
    relay = relay_fake.Relay(None, None, None, None, relay_fake.SecretKeys(b"k" * 32), None)
    assert Keeping(relay, relay_fake, Lines()).use({"slice": JOB}) is NO_USE
    assert relay.calls == []


# The details, a request and the sweep.

def test_the_details_expires_at_is_null_while_a_print_is_live_and_the_file_is_served(
        client, relay, bucket, clock):
    write_stored(bucket)
    use(relay, live=True)
    at(clock, ENDED + 5 * HOUR)
    answer = details(client)
    assert answer.status_code == 200
    kept = answer.get_json()["sliced_file"]
    assert kept["expires_at"] is None and kept["expires_in_s"] is None
    progress = get(client, f"/api/slices/{JOB}").get_json()["progress"]
    assert progress["state"] == "done" and progress["sliced_file"]["expires_at"] is None
    served = get(client, f"/api/slices/{JOB}/file", buffered=True)
    assert served.status_code == 200 and served.get_data() == FILE
    assert ("slice_use", {"group": GROUP, "slice": JOB}) in relay.calls


def test_a_file_whose_print_ended_five_hours_after_its_slice_is_served_an_hour_on_then_due(
        client, relay, bucket, clock, log):
    write_stored(bucket)
    ended = ENDED + 5 * HOUR
    use(relay, last_ended_at=ended)
    at(clock, ended + HOUR)
    kept = details(client).get_json()["sliced_file"]
    assert kept["expires_at"] == sliced.utc(ended + 2 * HOUR)
    assert kept["expires_in_s"] == HOUR
    at(clock, ended + 2 * HOUR)
    answer = details(client)
    assert answer.status_code == 410
    assert answer.get_json()["message"] == example("printer-send-expired.json")["message"]
    assert sliced.file_name(USER, JOB) not in [e.name for e in bucket.list("sliced/")]
    [line] = log.events("sliced_file_expired")
    assert line["last_print_ended_at"] == sliced.utc(ended) and line["late_s"] == 0


@pytest.mark.parametrize("after, kept", [(2 * HOUR - 60, True), (2 * HOUR + 60, False)])
def test_a_file_whose_last_print_ended_1h59_ago_is_kept_and_2h01_ago_is_due(
        app, relay, bucket, clock, after, kept):
    write_stored(bucket)
    ended = ENDED + 3 * HOUR
    use(relay, last_ended_at=ended)
    at(clock, ended + after)
    counts = sweeper(app).sweep()
    assert counts["files_expired"] == (0 if kept else 1)
    assert (sliced.read(bucket, USER, JOB, Lines())["state"] == "stored") is kept


def test_the_sweep_keeps_a_file_a_print_still_uses_past_its_two_hours(app, relay, bucket,
                                                                     clock):
    write_stored(bucket)
    use(relay, live=True)
    at(clock, ENDED + 30 * HOUR)
    assert sweeper(app).sweep()["files_expired"] == 0
    assert bucket.get(sliced.file_name(USER, JOB))[0] == FILE


def test_the_sweep_asks_the_relay_only_of_a_file_its_slices_two_hours_make_due(
        app, relay, bucket, clock):
    write_stored(bucket, "young", ended_at=sliced.utc(ENDED + HOUR))
    write_stored(bucket, "old")
    at(clock, ENDED + 2 * HOUR + 1)
    sweeper(app).sweep()
    assert calls(relay, "slice_use") == [{"group": GROUP, "slice": "old"}]


def test_a_relay_whose_store_fails_keeps_and_serves_the_file(client, relay, bucket, clock,
                                                             log):
    write_stored(bucket)
    relay.fail("slice_use", relay_fake.StoreUnavailable("the store, by the test"))
    at(clock, ENDED + 3 * HOUR)
    answer = details(client)
    assert answer.status_code == 200
    assert answer.get_json()["sliced_file"]["expires_at"] is None
    assert log.events("slice_use_failed")


def test_the_phase_5_sentence_of_the_expired_report_is_the_contracts():
    assert FRONT_REPORTS["front.sliced_file_expired"]["message"] == \
        example("printer-send-expired.json")["message"]
    record = {"slice": "5e2b8c19", "slice_ended_at": "2026-11-28T12:05:41Z",
              "report": {"job": "5e2b8c19", "state": "done", "sequence": 3}}
    assert sliced.expired_report(record)["error"]["detail"] == \
        example("printer-send-expired.json")["detail"]
    printed = sliced.expired_report(record, Use(last_ended_at=ENDED))["error"]["detail"]
    assert f"its last print ended at {sliced.utc(ENDED)}" in printed


# The sliced files the relay reads through.

@pytest.fixture
def files(bucket, clock, log):
    return SlicedFiles(bucket, clock, relay_fake, log)


def test_open_gives_the_sliced_file_in_pieces_with_its_size(files, bucket, log):
    write_stored(bucket, file=FILE * 300)
    with files.open(USER, JOB) as reader:
        assert reader.size_bytes == len(FILE) * 300
        pieces = list(reader.chunks())
    assert b"".join(pieces) == FILE * 300
    assert len(pieces) > 1 and max(map(len, pieces)) <= 1 << 20
    reader.close()  # a second close is harmless
    [line] = log.events("sliced_file_served")
    assert line["to"] == "connector" and line["whole"] is True and line["group"] == GROUP


def test_open_never_applies_the_two_hour_rule(files, bucket, clock):
    # A plate sliced 1 h 55 min before its send and fetched at 2 h 05 min is opened.
    write_stored(bucket)
    at(clock, ENDED + 2 * HOUR + 300)
    with files.open(USER, JOB) as reader:
        assert b"".join(reader.chunks()) == FILE


def test_open_refuses_a_sliced_file_already_removed(files, bucket):
    with pytest.raises(relay_fake.SlicedFileGone):
        files.open(USER, JOB)  # no record
    write_stored(bucket)
    bucket.delete(sliced.file_name(USER, JOB))
    with pytest.raises(relay_fake.SlicedFileGone):
        files.open(USER, JOB)  # its file gone
    record = write_stored(bucket)
    write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND,
                 dict(record, state="expired", expired_at=ENDED_AT))
    with pytest.raises(relay_fake.SlicedFileGone):
        files.open(USER, JOB)  # expired
    for user, job in (("", JOB), ("a/b", JOB), (USER, "../x"), (USER, 7)):
        with pytest.raises(relay_fake.SlicedFileGone):
            files.open(user, job)


def test_open_and_expiry_turn_a_failing_bucket_or_a_newer_record_into_store_unavailable(
        files, bucket):
    write_stored(bucket)
    bucket.refuse_reads = True
    with pytest.raises(relay_fake.StoreUnavailable):
        files.open(USER, JOB)
    with pytest.raises(relay_fake.StoreUnavailable):
        files.expiry(USER, JOB, print_live=False, last_print_ended_at=None)
    bucket.refuse_reads = False
    bucket.put(sliced.record_name(USER, JOB), b'{"format": 99}')
    with pytest.raises(relay_fake.StoreUnavailable):
        files.open(USER, JOB)


def test_open_refuses_with_store_unavailable_when_the_files_read_fails(files, bucket):
    write_stored(bucket)
    real_open = bucket.open

    def failing(name):
        if name == sliced.file_name(USER, JOB):
            raise sliced.BucketUnavailable("the file, by the test")
        return real_open(name)

    bucket.open = failing
    with pytest.raises(relay_fake.StoreUnavailable):
        files.open(USER, JOB)


def test_expiry_with_a_print_live_has_null_times_and_calls_nothing_of_the_relay(
        relay, bucket, clock):
    # The sliced files the application made its relay with; every call of the relay is
    # scripted to fail, and none is made.
    files = relay.made_with["sliced_files"]
    for call in list(relay_fake.REQUESTS) + ["slice_use", "previous_key_connectors"]:
        relay.fail(call, AssertionError(f"the relay's {call} was called from expiry"))
    write_stored(bucket)
    at(clock, ENDED + 9 * HOUR)
    assert files.expiry(USER, JOB, print_live=True, last_print_ended_at=None) == \
        {"slice": JOB, "expires_at": None, "expires_in_s": None}
    with files.open(USER, JOB) as reader:
        reader.chunks()
    assert relay.calls == []


def test_expiry_reckons_from_the_last_print_and_the_slice(files, bucket, clock):
    write_stored(bucket)
    ended = ENDED + 5 * HOUR
    at(clock, ended + 120)
    assert files.expiry(USER, JOB, print_live=False, last_print_ended_at=ended) == \
        {"slice": JOB, "expires_at": sliced.utc(ended + 2 * HOUR),
         "expires_in_s": 2 * HOUR - 120}
    at(clock, ended + 2 * HOUR)
    assert files.expiry(USER, JOB, print_live=False, last_print_ended_at=ended) is None


def test_expiry_of_a_sliced_file_not_kept_is_none(files, bucket):
    assert files.expiry(USER, JOB, print_live=False, last_print_ended_at=None) is None
    assert files.expiry("", JOB, print_live=False, last_print_ended_at=None) is None
