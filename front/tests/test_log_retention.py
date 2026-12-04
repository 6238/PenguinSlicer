"""The log folder does not fill a disk (README-details.md, "The log folder's ninety days and
size"): on one machine the sweep removes the log's files past ninety days, then the oldest
while the rest are over 5 GB; all on a fake clock, none waits."""

import os
from datetime import datetime, timezone

from front_fakes import START
from front_helpers import Lines, environ, shut
from penguin_front import log_retention, sweep
from penguin_front.app import create_app
from penguin_front.buckets import BucketUnavailable, FolderBucket
from penguin_front.log import Log
from penguin_front.settings import Settings
from sliced_helpers import context

DAY = 86_400


def name_at(moment, suffix="0123abcd"):
    """The log's own name for a file written at `moment`."""
    stamp = datetime.fromtimestamp(moment, timezone.utc)
    return stamp.strftime("%Y/%m/%d/%H%M%S-") + suffix + ".jsonl"


def put(root, name, size=10):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def names(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def folder(tmp_path, clock):
    return FolderBucket(tmp_path / "log", clock)


def trim(bucket, log, keep_days=90, keep_bytes=log_retention.LOG_KEEP_BYTES):
    log_retention.trim(bucket, START, keep_days, keep_bytes, log)


def test_the_figures_are_ninety_days_and_five_gigabytes():
    assert log_retention.LOG_KEEP_DAYS == 90
    assert log_retention.LOG_KEEP_BYTES == 5 * 1024 ** 3


def test_a_file_past_ninety_days_is_removed_and_one_a_minute_younger_is_kept(tmp_path, clock):
    bucket, log = folder(tmp_path, clock), Lines()
    old = name_at(START - 90 * DAY - 60, "aaaaaaaa")
    at_ninety = name_at(START - 90 * DAY, "bbbbbbbb")
    younger = name_at(START - 90 * DAY + 60, "cccccccc")
    for name in (old, at_ninety, younger):
        put(bucket.root, name, 7)
    trim(bucket, log)
    assert names(bucket.root) == [younger]
    [line] = log.events("log_files_removed")
    assert line == {"event": "log_files_removed", "why": "age", "count": 2, "bytes": 14,
                    "oldest": old, "newest": at_ninety}
    assert log.events("log_files_failed") == []


def test_past_the_size_the_oldest_go_first_until_under_and_the_newest_is_kept(tmp_path, clock):
    bucket, log = folder(tmp_path, clock), Lines()
    made = [name_at(START - (5 - i) * 3600, f"0000000{i}") for i in range(5)]
    for name in made:
        put(bucket.root, name, 100)
    trim(bucket, log, keep_bytes=250)
    assert names(bucket.root) == made[3:]
    [line] = log.events("log_files_removed")
    assert line == {"event": "log_files_removed", "why": "size", "count": 3, "bytes": 300,
                    "oldest": made[0], "newest": made[2]}
    # The newest alone over the size is still kept: it may be the minute's file being read.
    log = Lines()
    trim(bucket, log, keep_bytes=50)
    assert names(bucket.root) == made[4:]
    assert [line["count"] for line in log.events("log_files_removed")] == [1]


def test_a_folder_under_both_is_left_alone(tmp_path, clock):
    bucket, log = folder(tmp_path, clock), Lines()
    made = [name_at(START - 89 * DAY), name_at(START - 60, "ffffffff")]
    for name in made:
        put(bucket.root, name, 100)
    trim(bucket, log, keep_bytes=200)
    assert names(bucket.root) == sorted(made)
    assert log.lines == []


def test_an_empty_or_missing_folder_is_left_alone(tmp_path, clock):
    log = Lines()
    trim(folder(tmp_path, clock), log, keep_bytes=0)
    assert log.lines == []


def test_a_file_whose_name_is_not_the_logs_form_is_never_removed(tmp_path, clock):
    bucket, log = folder(tmp_path, clock), Lines()
    ancient = START - 400 * DAY
    foreign = [
        "notes.txt",
        "2025/01/01/notes.txt",
        name_at(ancient)[:-len(".jsonl")] + ".json",
        name_at(ancient, "0123ABCD"),          # capitals: not the log's hex
        name_at(ancient, "0123abc"),           # seven digits
        name_at(ancient).replace("/", "-", 1),
        "2025/13/01/000000-0123abcd.jsonl",    # no thirteenth month
        "2025/02/30/000000-0123abcd.jsonl",    # no thirtieth of February
        "2025/01/01/246000-0123abcd.jsonl",    # no hour 24
        "x2025/01/01/000000-0123abcd.jsonl",
        "2025/01/01/000000-0123abcd.jsonl/inside.jsonl",
    ]
    for name in foreign:
        put(bucket.root, name, 1000)
    own = name_at(START - 60)
    put(bucket.root, own, 10)
    trim(bucket, log, keep_bytes=0)
    # The foreign files are neither removed nor counted against the size.
    assert names(bucket.root) == sorted([*foreign, own])
    assert log.lines == []


def test_a_failed_listing_and_a_failed_removal_are_each_a_line_and_the_sweep_goes_on(
        tmp_path, clock, standin, monkeypatch):
    log_bucket = folder(tmp_path, clock)
    log = Log(clock, None, log_bucket)
    lines = Lines()
    log.write = lines.write
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log)
    try:
        sweeper = context(app)["sweeper"]
        old = [name_at(START - 100 * DAY - i, f"0000000{i}") for i in range(2)]
        for name in old:
            put(log_bucket.root, name)
        real_delete = log_bucket.delete

        def delete(name):
            if name == old[1]:
                raise BucketUnavailable("the log bucket refused, by the test")
            real_delete(name)

        monkeypatch.setattr(log_bucket, "delete", delete)
        counts = sweeper.sweep()
        assert counts is not None and lines.events("sweep") != []
        [failed] = lines.events("log_files_failed")
        assert failed["name"] == old[1] and "by the test" in failed["why"]
        [removed] = lines.events("log_files_removed")
        assert (removed["count"], removed["oldest"]) == (1, old[0])
        assert names(log_bucket.root) == [old[1]]

        def refuse(_prefix):
            raise BucketUnavailable("the log bucket cannot be listed, by the test")

        monkeypatch.setattr(log_bucket, "list", refuse)
        lines.lines.clear()
        assert sweeper.sweep() is not None
        [failed] = lines.events("log_files_failed")
        assert failed["name"] is None and "cannot be listed" in failed["why"]
        assert lines.events("sweep") != []
    finally:
        shut(app)


def test_the_abandoned_writes_are_still_removed(tmp_path, clock, standin):
    log_bucket = folder(tmp_path, clock)
    log = Log(clock, None, log_bucket)
    lines = Lines()
    log.write = lines.write
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log)
    try:

        old = name_at(START - 100 * DAY)
        put(log_bucket.root, old)
        abandoned = log_bucket.root / "2026" / ".tmp-fedcba9876543210"
        abandoned.parent.mkdir(parents=True, exist_ok=True)
        abandoned.write_bytes(b"\0" * 300)
        os.utime(abandoned, (START - sweep.ABANDONED_WRITE_S,) * 2)
        context(app)["sweeper"].sweep()
        assert not abandoned.exists() and not (log_bucket.root / old).exists()
        assert [(line["bucket"], line["bytes"])
                for line in lines.events("abandoned_writes_removed")] == [("log", 300)]
        assert [line["why"] for line in lines.events("log_files_removed")] == ["age"]
    finally:
        shut(app)


class _NotAFolder:
    """A log bucket of another form (R2's, hosted): its own rule removes old files."""

    def __init__(self):
        self.listed = []

    def list(self, prefix):  # pragma: no cover - the test is that it is never called
        self.listed.append(prefix)
        return []

    def remove_abandoned(self, _before):
        return []


def test_it_does_not_run_for_a_bucket_that_is_not_a_folder(tmp_path, clock, standin):
    other = _NotAFolder()
    log = Log(clock, None, other)
    lines = Lines()
    log.write = lines.write
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log)
    try:

        context(app)["sweeper"].sweep()
        assert other.listed == []
        assert lines.events("log_files_failed") == []
    finally:
        shut(app)


def test_the_sweeper_trims_only_when_asked(tmp_path, clock):
    bucket = folder(tmp_path, clock)
    old = name_at(START - 100 * DAY)
    put(bucket.root, old)

    class _Nothing:
        def followed(self):
            return set()

    state = FolderBucket(tmp_path / "state", clock)
    sweep.Sweeper(clock=clock, bucket=state, follower=_Nothing(), log=Lines(),
                  log_bucket=bucket).sweep()
    assert names(bucket.root) == [old]
    sweep.Sweeper(clock=clock, bucket=state, follower=_Nothing(), log=Lines(),
                  log_bucket=bucket, keep_log_within=True).sweep()
    assert names(bucket.root) == []
