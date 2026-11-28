"""The two-hour rule: refusing, deleting and the sweep (README-details.md, "Two hours, the
sweep, and the backstop"), all on a fake clock; none waits."""

import pytest

from front_fakes import START
from front_helpers import Lines, environ, shut
from penguin_front import sliced, sweep
from penguin_front.app import create_app
from penguin_front.every import Every
from penguin_front.settings import Settings
from sliced_helpers import (ENDED, ENDED_AT, FILE, GROUP, JOB, USER, app, at,  # noqa: F401
                            bucket, client, context, get, log, queued, read_state,
                            write_failed, write_stored, write_submitted)


def sweeper(app):
    return context(app)["sweeper"]


def names(bucket):
    return [entry.name for entry in bucket.list("sliced/")]


# Refusing and deleting.

def test_a_file_one_second_under_two_hours_is_served_and_at_two_hours_refused_and_deleted(
        client, bucket, clock):
    write_stored(bucket)
    at(clock, ENDED + 7199)
    answer = get(client, f"/api/slices/{JOB}/file", buffered=True)
    assert answer.status_code == 200 and answer.get_data() == FILE
    at(clock, ENDED + 7200)
    answer = get(client, f"/api/slices/{JOB}/file", buffered=True)
    assert answer.status_code == 410
    assert answer.get_json()["code"] == "front.sliced_file_expired"
    assert names(bucket) == [sliced.record_name(USER, JOB)]
    progress = get(client, f"/api/slices/{JOB}").get_json()["progress"]
    assert progress["state"] == "failed"
    assert progress["error"]["code"] == "front.sliced_file_expired"


# The sweep.

def test_the_sweep_deletes_a_file_that_fell_due_and_leaves_one_that_has_not(app, bucket,
                                                                           clock, log):
    write_stored(bucket, "old", ended_at=ENDED_AT)
    write_stored(bucket, "new", ended_at=sliced.utc(ENDED + 60))
    at(clock, ENDED + 7200)
    assert sweeper(app).sweep() == {"checked": 2, "files_expired": 1, "records_deleted": 0,
                                    "files_deleted": 0, "failed": 0}
    assert read_state(bucket, "old") == "expired" and read_state(bucket, "new") == "stored"
    assert sliced.file_name(USER, "old") not in names(bucket)
    assert sliced.file_name(USER, "new") in names(bucket)
    [line] = log.events("sliced_file_expired")
    assert line["by"] == "sweep" and line["slice"] == "old" and line["group"] == GROUP
    [summary] = log.events("sweep")
    assert summary["files_expired"] == 1 and summary["checked"] == 2


def test_a_restarted_front_servers_sweep_finds_a_file_stored_before_the_restart(
        tmp_path, clock, standin):
    def started():
        return create_app(Settings.from_environ(environ(tmp_path,
                                                        PENGUIN_SLICE_URL=standin.url)),
                          clock=clock, log=Lines())

    first = started()
    write_stored(context(first)["state_bucket"])
    shut(first)
    second = started()
    try:
        at(clock, ENDED + 7200)
        assert sweeper(second).sweep()["files_expired"] == 1
        assert read_state(context(second)["state_bucket"]) == "expired"
    finally:
        shut(second)


def test_an_expired_record_is_deleted_once_its_extra_day_has_passed(app, bucket, clock, log):
    write_stored(bucket)
    at(clock, ENDED + 7200)
    sweeper(app).sweep()
    at(clock, ENDED + 7200 + 86_399)
    assert sweeper(app).sweep()["records_deleted"] == 0
    at(clock, ENDED + 7200 + 86_400)
    assert sweeper(app).sweep()["records_deleted"] == 1
    assert names(bucket) == []
    [line] = log.events("sliced_record_deleted")
    assert line == {"event": "sliced_record_deleted", "user_key": USER, "group": GROUP,
                    "slice": JOB, "state": "expired", "age_s": 86_400}


def test_a_submitted_record_never_to_be_stored_is_deleted_after_four_hours(app, bucket,
                                                                          clock):
    write_submitted(bucket, "j1", sliced.utc(START))
    at(clock, START + 4 * 3600 - 1)
    assert sweeper(app).sweep()["records_deleted"] == 0
    at(clock, START + 4 * 3600)
    assert sweeper(app).sweep()["records_deleted"] == 1
    assert names(bucket) == []


def test_a_sliced_file_beside_an_old_submitted_record_is_deleted_with_it(app, bucket, clock,
                                                                         log):
    # A front server stopped between storing the file and writing its `stored` record
    # leaves the file beside the `submitted` record written at submission.
    write_submitted(bucket, "j1", sliced.utc(START))
    bucket.put(sliced.file_name(USER, "j1"), FILE)
    at(clock, START + 4 * 3600 - 1)
    assert sweeper(app).sweep()["records_deleted"] == 0
    assert len(names(bucket)) == 2
    at(clock, START + 4 * 3600)
    assert sweeper(app).sweep()["records_deleted"] == 1
    assert names(bucket) == []
    [line] = log.events("sliced_record_deleted")
    assert line["state"] == "submitted" and line["slice"] == "j1"


def test_a_submitted_record_of_a_slice_job_followed_is_kept(app, bucket, clock, standin):
    standin.add_job("j1", USER, "p", "s", queued("j1"))
    context(app)["follower"].follow(USER, "j1", GROUP)
    write_submitted(bucket, "j1", sliced.utc(START))
    at(clock, START + 5 * 3600)
    assert sweeper(app).sweep()["records_deleted"] == 0
    assert read_state(bucket, "j1") == "submitted"


def test_a_failed_record_is_deleted_a_day_and_two_hours_after_its_slice_ended(app, bucket,
                                                                             clock):
    write_failed(bucket)
    at(clock, ENDED + 7200 + 86_399)
    assert sweeper(app).sweep()["records_deleted"] == 0
    at(clock, ENDED + 7200 + 86_400)
    assert sweeper(app).sweep()["records_deleted"] == 1


def test_a_lost_record_is_deleted_two_hours_after_the_loss(app, bucket, clock, log):
    # By then the slice service, which remembers a slice job two hours after it ends, has
    # forgotten the slice job too, and asking answers it unknown without the record.
    from penguin_front.records import write_record

    write_record(bucket, sliced.record_name(USER, "j1"), sliced.KIND,
                 {"slice": "j1", "group": GROUP, "state": "lost", "lost_at": sliced.utc(START)})
    at(clock, START + 7199)
    assert sweeper(app).sweep()["records_deleted"] == 0
    at(clock, START + 7200)
    assert sweeper(app).sweep()["records_deleted"] == 1
    assert names(bucket) == []
    assert log.events("sliced_record_deleted")[-1]["state"] == "lost"


def test_a_file_with_no_record_is_deleted_two_hours_after_it_was_stored(app, bucket, clock):
    bucket.put(sliced.file_name(USER, "j1"), FILE)
    at(clock, START + 7199)
    assert sweeper(app).sweep()["files_deleted"] == 0
    at(clock, START + 7200)
    assert sweeper(app).sweep()["files_deleted"] == 1
    assert names(bucket) == []


def test_a_file_with_no_record_whose_slice_job_is_followed_is_kept(app, bucket, clock,
                                                                  standin):
    standin.add_job("j1", USER, "p", "s", queued("j1"))
    context(app)["follower"].follow(USER, "j1", GROUP)
    bucket.put(sliced.file_name(USER, "j1"), FILE)
    at(clock, START + 3 * 3600)
    assert sweeper(app).sweep()["files_deleted"] == 0


def test_a_record_of_a_newer_format_is_left_alone(app, bucket, clock, log):
    write_stored(bucket)
    name = sliced.record_name(USER, JOB)
    bucket.put(name, b'{"format": 99, "kind": "sliced_file", "state": "stored"}')
    at(clock, ENDED + 3 * 86_400)
    assert sweeper(app).sweep()["checked"] == 1
    assert name in names(bucket) and sliced.file_name(USER, JOB) in names(bucket)


def test_names_the_sweep_does_not_make_are_left_alone(app, bucket, clock):
    for name in ("sliced/x", "sliced/u/notes.txt", "sliced/u/v/w.json"):
        bucket.put(name, b"{}")
    at(clock, START + 3 * 86_400)
    assert sweeper(app).sweep()["checked"] == 0
    assert len(names(bucket)) == 3


def test_the_sweep_removes_the_writes_a_stop_abandoned_in_the_state_and_log_buckets(
        tmp_path, clock, standin):
    # A front server stopped while it stored a sliced file (or wrote a log file) leaves the
    # write's temporary file, which no listing shows: part of a user's G-code kept forever.
    import os

    from penguin_front.buckets import FolderBucket
    from penguin_front.log import Log

    log_bucket = FolderBucket(tmp_path / "log", clock)
    log = Log(clock, None, log_bucket)
    lines = []
    log.write = lambda event, **fields: lines.append({"event": event, **fields})
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log)
    try:
        state = tmp_path / "state" / "sliced" / USER
        state.mkdir(parents=True)
        (tmp_path / "log" / "2026").mkdir(parents=True)
        left = [(state / ".tmp-0123456789abcdef", 1_000_000),
                (tmp_path / "log" / "2026" / ".tmp-fedcba9876543210", 300)]
        for path, size in left:
            path.write_bytes(b"\0" * size)
            os.utime(path, (START - sweep.ABANDONED_WRITE_S, START - sweep.ABANDONED_WRITE_S))
        writing = state / ".tmp-00000000000000aa"  # a write under way now: kept
        writing.write_bytes(b"x")
        os.utime(writing, (START, START))
        sweeper(app).sweep()
        assert [path.exists() for path, _size in left] == [False, False]
        assert writing.exists()
        assert sorted((line["bucket"], line["count"], line["bytes"]) for line in lines
                      if line["event"] == "abandoned_writes_removed") == [
            ("log", 1, 300), ("state", 1, 1_000_000)]
    finally:
        shut(app)


def test_an_abandoned_write_that_cannot_be_removed_is_a_line_and_the_sweep_goes_on(
        app, bucket, clock, log, monkeypatch):
    from penguin_front.buckets import BucketUnavailable

    def refuse(_before):
        raise BucketUnavailable("the state bucket cannot be listed, by the test")

    monkeypatch.setattr(bucket, "remove_abandoned", refuse)
    write_stored(bucket)
    at(clock, ENDED + 7200)
    assert sweeper(app).sweep()["files_expired"] == 1
    [line] = log.events("abandoned_writes_failed")
    assert line["bucket"] == "state" and "by the test" in line["why"]


def test_a_state_bucket_that_cannot_be_listed_fails_the_sweep_with_a_line(app, bucket, log):
    bucket.refuse_reads = True
    assert sweeper(app).sweep() is None
    [line] = log.events("sweep_failed")
    assert "refuses reads" in line["why"]


def test_a_file_that_cannot_be_deleted_is_counted_failed_and_tried_at_the_next_sweep(
        app, bucket, clock, log):
    write_stored(bucket)
    at(clock, ENDED + 7200)
    bucket.refuse_writes = True
    assert sweeper(app).sweep()["failed"] == 1
    [line] = log.events("sweep_item_failed")
    assert line["slice"] == JOB and line["user_key"] == USER and "refuses" in line["why"]
    assert line["group"] == GROUP  # the record's: a sweep has no current group
    bucket.refuse_writes = False
    assert sweeper(app).sweep()["files_expired"] == 1


def test_an_item_whose_record_cannot_be_read_fails_without_a_group(app, bucket, clock, log,
                                                                   monkeypatch):
    from penguin_front.buckets import BucketUnavailable

    write_stored(bucket)

    def unreadable(*_args):
        raise BucketUnavailable("the state bucket refuses reads, by the test")

    monkeypatch.setattr(sliced, "read", unreadable)
    assert sweeper(app).sweep()["failed"] == 1
    [line] = log.events("sweep_item_failed")
    assert line["slice"] == JOB and line["group"] is None


@pytest.mark.parametrize("record, why", [
    ({"slice": "broken", "group": GROUP, "state": "stored"}, "slice_ended_at"),
    ({"slice": "broken", "group": GROUP, "state": "stored", "slice_ended_at": "noon"},
     "noon"),
    ({"slice": "broken", "group": GROUP, "state": "submitted", "submitted_at": 5}, "str"),
    ({"slice": "broken", "group": GROUP, "state": "expired", "expired_at": None}, "str"),
], ids=["missing", "malformed", "wrong-type", "null"])
def test_a_record_with_a_missing_or_malformed_field_fails_alone_and_the_sweep_goes_on(
        app, bucket, clock, log, record, why):
    from penguin_front.records import write_record

    # "aaaa" sorts before USER: the broken record is checked before the due file.
    write_record(bucket, sliced.record_name("aaaa", "broken"), sliced.KIND, record)
    write_stored(bucket)
    at(clock, ENDED + 7200)
    counts = sweeper(app).sweep()
    assert counts["failed"] == 1 and counts["files_expired"] == 1 and counts["checked"] == 2
    assert read_state(bucket) == "expired"
    [line] = log.events("sweep_item_failed")
    assert line["user_key"] == "aaaa" and line["slice"] == "broken"
    assert line["group"] == GROUP and why in line["why"]
    [summary] = log.events("sweep")
    assert summary["failed"] == 1 and summary["files_expired"] == 1
    assert sliced.record_name("aaaa", "broken") in names(bucket)


@pytest.mark.parametrize("body", [
    b"not json", b"", b"\xff\xfe", b"[1, 2]", b'"stored"', b'{"slice": "broken"}',
    b'{"format": 2, "slice": "broken", "state": "stored"}',
    b'{"format": "1", "slice": "broken", "state": "stored"}',
    b"[" * 100_000 + b"]" * 100_000,
    b'{"format": 1, "d": ' + b"[" * 100_000 + b"]" * 100_000 + b"}",
], ids=["not-json", "empty", "not-utf8", "a-list", "a-string", "no-format",
        "a-future-format", "a-format-as-text", "nested-too-deep", "a-field-nested-too-deep"])
def test_a_record_that_cannot_be_read_is_left_alone_and_the_sweep_goes_on(
        app, bucket, clock, log, body):
    # "aaaa" sorts before USER: the unreadable record is met before the due file.
    bucket.put(sliced.record_name("aaaa", "broken"), body)
    write_stored(bucket)
    at(clock, ENDED + 7200)
    for expired in (1, 0):  # the due file goes at the first sweep; the record stays
        counts = sweeper(app).sweep()
        assert counts["files_expired"] == expired and counts["failed"] == 0
    assert read_state(bucket) == "expired"
    assert sliced.record_name("aaaa", "broken") in names(bucket)
    assert [line["record"] for line in log.events("record_unreadable")] == [
        sliced.record_name("aaaa", "broken")] * 2


@pytest.mark.parametrize("record", [
    {"slice": "broken", "group": GROUP, "state": ["stored"]},
    {"slice": "broken", "group": GROUP, "state": {"stored": 1}},
    {"slice": "broken", "group": GROUP, "state": "stored", "slice_ended_at": ["x"]},
    {"slice": "broken", "group": GROUP, "state": "stored",
     "slice_ended_at": "99999-01-01T00:00:00Z"},
    {"group": GROUP, "state": "stored", "slice_ended_at": ENDED_AT},
    {"slice": "broken", "group": GROUP, "state": "failed", "slice_ended_at": 1e300},
], ids=["state-a-list", "state-an-object", "end-a-list", "end-past-year-9999",
        "due-without-slice", "end-a-number"])
def test_a_record_of_other_wrong_types_fails_alone_and_the_sweep_goes_on(
        app, bucket, clock, log, record):
    from penguin_front.records import write_record

    write_record(bucket, sliced.record_name("aaaa", "broken"), sliced.KIND, record)
    write_stored(bucket)
    at(clock, ENDED + 7200)
    for expired in (1, 0):  # it fails again at the next sweep, left as it is
        counts = sweeper(app).sweep()
        assert counts["files_expired"] == expired and counts["checked"] == 2
        assert counts["failed"] == 1
    assert read_state(bucket) == "expired"
    assert sliced.record_name("aaaa", "broken") in names(bucket)
    lines = log.events("sweep_item_failed")
    assert [(line["user_key"], line["slice"], line["group"]) for line in lines] == [
        ("aaaa", "broken", GROUP)] * 2
    assert all(line["why"].startswith("the record is malformed: ") for line in lines)


def test_a_folder_where_a_record_or_a_sliced_file_is_expected_is_passed_over(
        app, bucket, clock, log):
    # In the folder form a name can be a folder of other names: such names are not the
    # front server's, and the sweep goes on past them.
    bucket.put(sliced.record_name("aaaa", "broken") + "/inside", b"{}")
    bucket.put(sliced.file_name("aaaa", "broken") + "/inside", b"x")
    bucket.put("sliced/aaab", b"a file where a user's folder is")
    write_stored(bucket)
    at(clock, ENDED + 7200)
    counts = sweeper(app).sweep()
    assert counts == {"checked": 1, "files_expired": 1, "records_deleted": 0,
                      "files_deleted": 0, "failed": 0}
    assert read_state(bucket) == "expired"


def test_a_lone_file_that_cannot_be_deleted_fails_without_a_group(app, bucket, clock, log):
    bucket.put(sliced.file_name(USER, JOB), FILE)
    at(clock, START + 7200)
    bucket.refuse_deletes = True
    assert sweeper(app).sweep()["failed"] == 1
    [line] = log.events("sweep_item_failed")
    assert line["slice"] == JOB and line["group"] is None


def test_a_record_is_never_expired_beside_a_file_still_there(app, bucket, clock):
    # The file is deleted first, then the record turned `expired`: a delete that fails
    # leaves the record `stored`, for the next sweep.
    write_stored(bucket)
    at(clock, ENDED + 7200)
    bucket.refuse_deletes = True
    assert sweeper(app).sweep()["failed"] == 1
    assert read_state(bucket) == "stored"
    assert sliced.file_name(USER, JOB) in names(bucket)


# The sweep's loop.

def test_the_sweep_runs_at_start_and_every_ten_minutes_on_the_clock(app, bucket, clock):
    write_stored(bucket)
    loop = sweeper(app).every
    assert loop.seconds == sweep.SWEEP_INTERVAL_S == 600
    sweeper(app).start()
    try:
        loop.wait_for_runs(1)
        assert read_state(bucket) == "stored"
        clock.wait_for_sleepers(1)
        at(clock, ENDED + 7200)  # far past the ten minutes of the loop's wait
        loop.wait_for_runs(2)
        assert read_state(bucket) == "expired"
    finally:
        sweeper(app).stop()
    assert loop.wait_for_runs(2) is None


def test_a_failure_inside_a_loop_is_logged_and_the_loop_goes_on(clock):
    log = Lines()
    calls = []

    def action():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("by the test")

    loop = Every(clock, 60, action, log, "test_loop")
    loop.start()
    try:
        loop.wait_for_runs(1)
        clock.wait_for_sleepers(1)
        clock.advance(60)
        loop.wait_for_runs(2)
    finally:
        loop.stop()
    [line] = log.events("loop_failed")
    assert line["loop"] == "test_loop" and "RuntimeError: by the test" in line["trace"]


def test_a_loop_stopped_before_it_starts_never_runs(clock):
    calls = []
    loop = Every(clock, 60, lambda: calls.append(1), Lines(), "test_loop")
    loop.stop()  # nothing started: nothing to wait for
    loop.start()
    loop.stop()
    assert calls == []


def test_a_loop_that_never_ran_is_reported_so(clock):
    loop = Every(clock, 60, lambda: None, Lines(), "test_loop")
    with pytest.raises(AssertionError):
        loop.wait_for_runs(1, backstop_s=0)
