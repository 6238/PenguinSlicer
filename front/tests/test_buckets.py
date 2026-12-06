"""The bucket interface (README-details.md, "The bucket interface"): the tests every form
passes (`bucket_interface.py`), run here against the folder form, in a fresh temporary folder
for each test, and against the R2 form on the fake of R2 (`r2_fake.py`), in process; then the
folder form's own tests. The R2 form's own tests are in `test_r2.py`, and the same interface
tests run against a real R2 bucket in the calibration run (`make -C front test-r2`)."""

import os
import threading

import pytest

from bucket_interface import *  # noqa: F401,F403 - the interface's tests, collected here
from bucket_interface import CHUNK
from penguin_front import buckets
from penguin_front.buckets import BucketUnavailable, ConditionFailed, FolderBucket
from penguin_front.r2 import R2Bucket
from r2_fake import FakeR2

FORMS = ["folder", "r2"]
#: How far past the time a test let pass a store time may land: none, on the fake clock.
SLACK = 0
KEY_ID, SECRET = "test-key-id", "test-secret-made-up"


@pytest.fixture(params=FORMS)
def bucket(request, tmp_path, clock):
    if request.param == "folder":
        return FolderBucket(tmp_path / "bucket", clock, chunk_bytes=CHUNK)
    fake = FakeR2(clock, {KEY_ID: SECRET})
    return R2Bucket("https://account.r2.example", "state", KEY_ID, SECRET, clock,
                    chunk_bytes=CHUNK, transport=fake.transport())


@pytest.fixture
def elapse(clock):
    def elapse(seconds):
        clock.advance(seconds)
        return seconds
    return elapse


@pytest.fixture
def slack():
    return SLACK


# The folder form's own tests.

@pytest.fixture
def folder(tmp_path, clock):
    return FolderBucket(tmp_path / "bucket", clock, chunk_bytes=CHUNK)


def test_a_writer_held_between_its_check_and_its_rename_shuts_out_a_second(tmp_path, clock,
                                                                           monkeypatch):
    # The folder form's own test: the first writer is held inside its rename, the second
    # is started and either finishes (no lock: two winners) or reaches the lock; only then
    # is the first let go. No duration is waited on.
    bucket = FolderBucket(tmp_path / "bucket", clock, chunk_bytes=CHUNK)
    marker = bucket.put("config/g.json", b"v1")
    real_replace, real_lock = buckets.os.replace, bucket._lock
    first_in_rename, let_first_go, second_got_on = (threading.Event(), threading.Event(),
                                                    threading.Event())
    results = {}

    def held_replace(source, target):
        if threading.current_thread().name == "first":
            first_in_rename.set()
            let_first_go.wait()
        return real_replace(source, target)

    class AnnouncingLock:
        def __enter__(self):
            if threading.current_thread().name == "second":
                second_got_on.set()
            return real_lock.__enter__()

        def __exit__(self, *exc):
            return real_lock.__exit__(*exc)

    def writer():
        name = threading.current_thread().name
        try:
            bucket.put("config/g.json", name.encode(), if_marker=marker)
            results[name] = "won"
        except ConditionFailed:
            results[name] = "lost"
        finally:
            if name == "second":
                second_got_on.set()

    monkeypatch.setattr(buckets.os, "replace", held_replace)
    bucket._lock = AnnouncingLock()
    first = threading.Thread(target=writer, name="first")
    first.start()
    first_in_rename.wait()
    second = threading.Thread(target=writer, name="second")
    second.start()
    second_got_on.wait()
    let_first_go.set()
    first.join()
    second.join()
    assert results == {"first": "won", "second": "lost"}
    assert bucket.get("config/g.json")[0] == b"first"


def test_a_listing_never_shows_a_temporary_file_or_folder(folder, tmp_path):
    folder.put("d/a", b"x")
    (tmp_path / "bucket" / "d" / ".tmp-left-by-a-crash").write_bytes(b"half")
    (tmp_path / "bucket" / ".hidden").mkdir()
    (tmp_path / "bucket" / ".hidden" / "b").write_bytes(b"y")
    assert [e.name for e in folder.list("")] == ["d/a"]


def test_an_abandoned_write_is_removed_once_older_than_the_moment_given(folder, tmp_path,
                                                                        clock):
    # A process ended in the middle of a write (a stop, a kill) leaves its temporary file;
    # no listing shows it, so only this removes it.
    folder.put("sliced/u/j1.json", b"{}")
    place = tmp_path / "bucket" / "sliced" / "u"
    old, new = place / ".tmp-0123456789abcdef", place / ".tmp-fedcba9876543210"
    old.write_bytes(b"x" * 1000)
    new.write_bytes(b"y" * 10)
    now = clock.now()
    os.utime(old, (now - 601, now - 601))
    os.utime(new, (now - 599, now - 599))
    (tmp_path / "bucket" / ".hidden-folder").mkdir()
    hidden = tmp_path / "bucket" / ".hidden-folder" / ".tmp-0011223344556677"
    hidden.write_bytes(b"z")
    # As old as the removed one, so that only its folder's being hidden keeps it.
    os.utime(hidden, (now - 601, now - 601))
    removed = folder.remove_abandoned(now - 600)
    assert removed == [("sliced/u/.tmp-0123456789abcdef", 1000)]
    assert not old.exists() and new.exists() and hidden.exists()
    assert [e.name for e in folder.list("")] == ["sliced/u/j1.json"]
    assert folder.remove_abandoned(now - 600) == []


def test_removing_abandoned_writes_of_an_empty_or_missing_bucket_removes_nothing(tmp_path,
                                                                                 clock):
    assert FolderBucket(tmp_path / "none", clock).remove_abandoned(clock.now()) == []


def test_a_bucket_that_cannot_be_written_is_unavailable(tmp_path, clock):
    blocker = tmp_path / "not-a-folder"
    blocker.write_bytes(b"")
    broken = FolderBucket(blocker, clock)
    for attempt in (lambda: broken.put("a", b"x"), lambda: broken.get("a"),
                    lambda: broken.list(""), lambda: broken.delete("a"),
                    lambda: broken.copy_onto_itself("a"),
                    lambda: broken.remove_abandoned(clock.now())):
        with pytest.raises(BucketUnavailable):
            attempt()


def test_a_folder_that_cannot_be_read_is_unavailable(tmp_path, clock):
    if os.geteuid() == 0:  # pragma: no cover - permissions do not bind the root user
        pytest.skip("permissions do not bind the root user")
    bucket = FolderBucket(tmp_path / "b", clock)
    bucket.put("d/a", b"x")
    (tmp_path / "b" / "d").chmod(0)
    try:
        with pytest.raises(BucketUnavailable):
            bucket.get("d/a")
        with pytest.raises(BucketUnavailable):
            bucket.list("d/")
        with pytest.raises(BucketUnavailable):
            bucket.delete("d/a")
        with pytest.raises(BucketUnavailable):
            bucket.remove_abandoned(clock.now())
    finally:
        (tmp_path / "b" / "d").chmod(0o755)
