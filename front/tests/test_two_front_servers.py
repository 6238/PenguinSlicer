"""Two front servers on one set of buckets, as at every deploy at Railway: the new one serves
while the old one, asked to stop, lives on for the draining time
(docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service"; SEEN in
docs/orchestration/phase-3/trials/railway.md, A). What both may write is harmless written
twice: a sliced file stored twice is the same bytes under the same name; the log's position
is written only if it has not changed; a delivery job's permission to start is given once, by
the bucket's own check.

Each test builds two applications on one folder of the state bucket (the folder form keeps
the R2 form's conditions: front/tests/bucket_interface.py runs the same tests on both), with
one stand-in for the slice service, on the fake clock."""

import hashlib
import json
import threading

import pytest

import penguin_delivery_relay as real
import relay_fake
from front_fakes import BACKSTOP_S
from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front import gathering, newest, sliced
from penguin_front.app import create_app
from penguin_front.buckets import FolderBucket
from penguin_front.gathering import Gatherer
from penguin_front.records import read_record
from penguin_front.settings import Settings
from penguin_front.slice_client import SliceClient
from sliced_helpers import FILE, GROUP, JOB, SUMMARY, USER, requests_to
from test_gathering import Followed, Kept
from test_real_relay import Connector, paired, page, stored
from test_slices import PARTS, PLATE

VERSION = "20261127T221405Z-ab12cd3"


def app_on(tmp_path, clock, standin, bucket, name, **extra):
    """A front server's application on the shared state bucket, with its own log folder and
    the secret keys both front servers of one environment hold (made-up values)."""
    folder = tmp_path / name
    folder.mkdir()
    return create_app(Settings.from_environ(environ(folder, PENGUIN_SLICE_URL=standin.url,
                                                    PENGUIN_RELAY_SECRET_KEY="ab" * 32)),
                      clock=clock, log=Lines(), state_bucket=bucket, version=VERSION, **extra)


@pytest.fixture
def bucket(tmp_path, clock):
    return FolderBucket(tmp_path / "state", clock)


class BothStore(FolderBucket):
    """The folder form, noting the name of every write, and holding each write of the slice
    job's record until the sliced file has been written twice: both followings then fetch
    and store the file before either records it, the order in which two front servers store
    one sliced file twice."""

    def __init__(self, root, clock, file_name, record_name):
        super().__init__(root, clock)
        self.names = []
        self._file, self._record = file_name, record_name
        self._changed = threading.Condition()

    def put(self, name, data, **condition):
        if name == self._record:
            with self._changed:
                assert self._changed.wait_for(lambda: self.names.count(self._file) >= 2,
                                              BACKSTOP_S), "the second store never came"
        marker = super().put(name, data, **condition)
        with self._changed:
            self.names.append(name)
            self._changed.notify_all()
        return marker


def queued(job):
    return {"job": job, "state": "queued", "stage": "queued",
            "stage_label": "Waiting for the slicer", "elapsed_s": 0, "expected_s": 75,
            "sequence": 1, "ahead": 0}


def done(job, sequence):
    return {"job": job, "state": "done", "stage": "reading_result",
            "stage_label": "Reading the sliced file", "fraction": 1.0, "elapsed_s": 52.8,
            "expected_s": 75, "sequence": sequence}


def test_a_sliced_file_stored_by_both_is_the_same_bytes_under_the_same_name(
        tmp_path, clock, standin, bucket):
    bucket = BothStore(tmp_path / "state", clock, sliced.file_name(USER, "j1"),
                       sliced.record_name(USER, "j1"))
    old = app_on(tmp_path, clock, standin, bucket, "old")
    new = app_on(tmp_path, clock, standin, bucket, "new")
    try:
        standin.add_job("j1", USER, "plate-1", "submission-j1", queued("j1"), file=FILE,
                        summary=SUMMARY)
        followers = [app.extensions["penguin_front"]["follower"] for app in (old, new)]
        for follower in followers:
            assert follower.follow(USER, "j1", GROUP)
        standin.changes.wait_for(lambda: standin.open_streams("j1") == 2, "both streams open")
        standin.report("j1", done("j1", 2))
        # Each following ends by itself, after the slice service's delete or its answer that
        # it no longer knows the slice job (the other's delete came first).
        for follower in followers:
            follower.join()
    finally:
        shut(old, standin)
        shut(new, standin)
    assert bucket.names.count(sliced.file_name(USER, "j1")) == 2
    assert bucket.get(sliced.file_name(USER, "j1"))[0] == FILE
    record, _marker = read_record(bucket, sliced.record_name(USER, "j1"), sliced.KIND, Lines())
    assert record["state"] == "stored"
    assert record["sha256"] == hashlib.sha256(FILE).hexdigest()
    assert record["size_bytes"] == len(FILE)


def test_the_log_position_is_never_moved_back_by_the_front_server_stopping(
        tmp_path, clock, standin):
    state = FolderBucket(tmp_path / "state", clock)
    for n in range(3):
        standin.log_line("slice_job", state="queued", job=f"j{n}", user_key=USER)
    client = SliceClient(standin.url)
    try:
        old = Gatherer(clock=clock, slice_client=client, bucket=state, follower=Followed(),
                       log=Kept(clock, tmp_path / "old-log"))
        new = Gatherer(clock=clock, slice_client=client, bucket=state, follower=Followed(),
                       log=Kept(clock, tmp_path / "new-log"))
        old.gather_once()                      # the old front server: lines 1 to 3
        new.gather_once()                      # the new one reads the cursor: nothing new
        for n in range(3, 6):
            standin.log_line("slice_job", state="running", job=f"j{n % 3}", user_key=USER)
        new.gather_once()                      # the new one moves it to 6
        # The old one, still alive in its draining time, has one gathering in progress that
        # began before it was asked to stop (its loop starts no new one): it gathers lines it
        # did not have and tries to save its own, older view. The write is refused.
        old._after = 3
        old.gather_once()
    finally:
        client.close()
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert (record["process"], record["after"]) == (standin.process, 6)
    assert old._log.own("slice_log_cursor_moved")[0]["lines_thrown_away"] == 3
    assert not new._log.own("slice_log_cursor_moved")
    # Lines 4 to 6 reach the log once, by the new front server: the old one's refused
    # gathering threw its copies away.
    assert [line["n"] for line in old._log.gathered] == [1, 2, 3]
    assert [line["n"] for line in new._log.gathered] == [4, 5, 6]


def test_a_cursor_written_by_another_front_server_is_read_again_before_the_next_gathering(
        tmp_path, clock, standin):
    state = FolderBucket(tmp_path / "state", clock)
    standin.log_line("slice_job", state="queued", job="j0", user_key=USER)
    client = SliceClient(standin.url)
    try:
        first = Gatherer(clock=clock, slice_client=client, bucket=state, follower=Followed(),
                         log=Kept(clock, tmp_path / "a"))
        second = Gatherer(clock=clock, slice_client=client, bucket=state, follower=Followed(),
                          log=Kept(clock, tmp_path / "b"))
        second.gather_once()                    # nothing written yet when it read: absent
        first._cursor_read, first._marker = True, None
        first._process, first._after = standin.process, 0
        standin.log_line("slice_job", state="running", job="j0", user_key=USER)
        first.gather_once()                     # its write "only if absent" is refused
        assert first._log.own("slice_log_cursor_moved")
        assert first._log.own("slice_log_cursor_moved")[0]["lines_thrown_away"] == 2
        first.gather_once()                     # it reads the cursor again and goes on
    finally:
        client.close()
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert record["after"] == 2
    # Line 2 was gathered in the refused gathering and thrown away with it; gathered again
    # after the cursor was read again (at 1, the other's), it is in the log once.
    assert [line["n"] for line in first._log.gathered] == [2]
    assert [line["n"] for line in second._log.gathered] == [1]


def test_a_delivery_jobs_permission_to_start_is_given_by_one_front_server_only(
        tmp_path, clock, standin, bucket):
    old = app_on(tmp_path, clock, standin, bucket, "old", relay_package=real)
    old_relay = old.extensions["penguin_front"]["relay"]
    old_relay.start()
    new = None
    try:
        client = old.test_client()
        sign_in(client)
        connector = Connector(old.test_client())
        paired(client, connector)
        stored(bucket)
        sent = page(client, "POST", "/api/printer/deliveries", json={"slice": JOB})
        assert sent.status_code == 202, sent.get_json()
        job = connector.job()["id"]
        # The deploy: a new front server starts on the same buckets and the connector's next
        # requests reach it; the old one's memory still says nobody has the permission.
        new = app_on(tmp_path, clock, standin, bucket, "new", relay_package=real)
        new.extensions["penguin_front"]["relay"].start()
        moved = Connector(new.test_client())
        moved.token, moved.printer = connector.token, connector.printer
        assert moved.sync().status_code == 200
        given = moved.http.post(f"/printer/connector/jobs/{job}/start",
                                json={"instance": "shop-pc-4182-2"}, headers=moved.headers())
        assert given.get_json()["start"] is True
        # The old front server, asked by another start of the connector, refuses: the
        # permission is the record's, written once under its marker.
        assert connector.start(job).get_json() == {"start": False, "outcome": "refused"}
    finally:
        old_relay.stop()
        shut(old, standin)
        if new is not None:
            new.extensions["penguin_front"]["relay"].stop()
            shut(new, standin)
    [name] = [entry.name for entry in bucket.list(f"printer/deliveries/{GROUP}/")]
    record = json.loads(bucket.get(name)[0])
    assert record["start_allowed_to"] == "shop-pc-4182-2"


def started(app):
    """The front server's start, as far as the buckets go: its record of the newest written."""
    ctx = app.extensions["penguin_front"]
    assert ctx["newest"].claim()
    return ctx


def test_only_the_newest_front_server_does_background_work(tmp_path, clock, standin, bucket):
    """The old front server, not yet told to stop, finds the new one's record at its next
    round, stands down at once (no gathering, no sweep, no collecting, no new following, the
    relay told) and goes on answering requests; the new one works."""
    old = app_on(tmp_path, clock, standin, bucket, "old", relay_package=relay_fake)
    new = app_on(tmp_path, clock, standin, bucket, "new", relay_package=relay_fake)
    try:
        octx = started(old)
        assert octx["newest"].may_work("gathering")
        clock.advance(1)
        nctx = started(new)
        asked = len(standin.requests)
        octx["collector"].run()                     # its next round: ends at once
        assert octx["newest"].stood_down
        assert not octx["collector"].collected.is_set()
        [line] = octx["log"].events("front_server_stood_down")
        assert (line["newer_boot"], line["work"]) == (nctx["newest"].boot, "collecting")
        assert octx["relay"].stood_down and not nctx["relay"].stood_down
        assert octx["sweeper"].sweep() is None
        octx["gatherer"].gather_once()
        standin.add_job("j9", USER, "plate-9", "submission-j9", queued("j9"))
        assert octx["follower"].follow(USER, "j9", GROUP) is False
        assert len(standin.requests) == asked                # it asked the slice service nothing
        page_at_old = old.test_client()
        sign_in(page_at_old)
        assert page_at_old.get("/api/configuration", headers=DEV_GROUP).status_code == 200
        assert nctx["newest"].may_work("gathering")
        assert nctx["sweeper"].sweep() is not None
        assert nctx["follower"].follow(USER, "j9", GROUP) is True
    finally:
        shut(old, standin)
        shut(new, standin)


def armed(app):
    """A front server's start as the running server makes it: armed, claiming nothing until
    Railway gives it traffic."""
    ctx = app.extensions["penguin_front"]
    ctx["newest"].arm()
    return ctx


def works_fully(app, ctx, standin, bucket):
    """The front server `app` does all of its background work: a plate submitted through it
    is followed to its stored sliced file, it gathers the slice service's lines and sweeps."""
    page = app.test_client()
    sign_in(page)
    for body in PARTS.values():
        assert page.post("/api/parts?units=mm", data=body, headers=DEV_GROUP).status_code == 201
    submitted = page.post("/api/slices", data=json.dumps(PLATE).encode(),
                          content_type="application/json", headers=DEV_GROUP)
    assert submitted.status_code == 202, submitted.get_json()
    job = submitted.get_json()["slice"]["id"]
    assert job in ctx["follower"].followed()
    standin.changes.wait_for(lambda: standin.open_streams(job) == 1, "its following's stream")
    standin.jobs[job].file, standin.jobs[job].summary = FILE, SUMMARY
    standin.report(job, done(job, 2))
    ctx["follower"].join()
    record, _ = read_record(bucket, sliced.record_name(USER, job), sliced.KIND, Lines())
    assert record["state"] == "stored"
    gathered = []
    ctx["log"].gather = gathered.extend
    asked = len(requests_to(standin, "GET", "/log"))
    ctx["gatherer"].gather_once()
    assert len(requests_to(standin, "GET", "/log")) > asked
    assert ctx["sweeper"].sweep() is not None


def test_a_new_front_server_that_never_gets_traffic_leaves_the_old_one_at_work(
        tmp_path, clock, standin, bucket):
    """The final review's scenario: a deploy whose new front server starts and is never given
    traffic (its health check never passes, or it dies first). It writes nothing, and the old
    one goes on storing sliced files, gathering and sweeping, an hour later as at once."""
    old = app_on(tmp_path, clock, standin, bucket, "old", relay_package=relay_fake)
    new = app_on(tmp_path, clock, standin, bucket, "new", relay_package=relay_fake)
    try:
        octx = started(old)
        clock.advance(1)
        nctx = armed(new)
        for _ in range(3):
            nctx["newest"].round()
        assert read_record(bucket, newest.NAME, newest.KIND, Lines())[0]["boot"] == \
            octx["newest"].boot
        clock.advance(3600)
        octx["newest"].round()
        works_fully(old, octx, standin, bucket)
        assert not octx["newest"].stood_down and not octx["relay"].stood_down
        assert octx["log"].events("front_server_stood_down") == []
        assert [octx["newest"].working, nctx["newest"].working] == [True, False]
    finally:
        shut(old, standin)
        shut(new, standin)


def test_a_new_front_server_that_dies_after_its_claim_is_survived_by_the_old_one(
        tmp_path, clock, standin, bucket):
    """The new one claimed (Railway gave it traffic) and then died: the old one stands down at
    its next round, finds the record unchanged for STALE_ROUNDS rounds, takes the work up again
    (its relay told) and does all of it."""
    old = app_on(tmp_path, clock, standin, bucket, "old", relay_package=relay_fake)
    new = app_on(tmp_path, clock, standin, bucket, "new", relay_package=relay_fake)
    try:
        octx = started(old)
        clock.advance(1)
        nctx = started(new)
        octx["newest"].round()
        assert octx["newest"].stood_down and octx["relay"].stood_down
        assert octx["follower"].follow(USER, "j9", GROUP) is False
        shut(new, None)                      # its process gone: nothing writes its record now
        for _ in range(newest.STALE_ROUNDS):
            clock.advance(5)
            octx["newest"].round()
        assert not octx["newest"].stood_down and not octx["relay"].stood_down
        assert ("take_up", {}) in octx["relay"].calls
        works_fully(old, octx, standin, bucket)
        # Were the new one alive after all, it would stand down at its next round: at most
        # one works.
        assert not nctx["newest"].may_work("gathering") and octx["newest"].working
    finally:
        shut(old, standin)


def test_two_front_servers_that_claim_at_once_leave_one_at_work(tmp_path, clock, standin,
                                                                bucket):
    one = app_on(tmp_path, clock, standin, bucket, "one", relay_package=relay_fake)
    two = app_on(tmp_path, clock, standin, bucket, "two", relay_package=relay_fake)
    try:
        contexts = [armed(one), armed(two)]
        for ctx in contexts:
            ctx["newest"].traffic()
        for _ in range(3 * newest.STALE_ROUNDS):
            clock.advance(5)
            for ctx in contexts:
                ctx["newest"].round()
        working = [ctx["newest"].working for ctx in contexts]
        assert working == [False, True]
        assert [ctx["relay"].stood_down for ctx in contexts] == [True, False]
        assert [ctx["sweeper"].sweep() is not None for ctx in contexts] == [False, True]
    finally:
        shut(one, standin)
        shut(two, standin)


def test_a_slice_job_submitted_through_the_old_one_is_followed_by_the_new_one_when_asked(
        tmp_path, clock, standin, bucket):
    """Spec review S13: the new front server collected before the slice job existed; the
    page submitted it through the old one, which follows nothing more. Its progress stream
    there closes at once, the page asks again and reaches the new one, which follows the
    slice job from that asking and stores its sliced file."""
    old = app_on(tmp_path, clock, standin, bucket, "old")
    new = app_on(tmp_path, clock, standin, bucket, "new")
    try:
        octx = started(old)
        clock.advance(1)
        nctx = started(new)
        nctx["collector"].run()
        assert nctx["collector"].collected.is_set()
        page_at_old = old.test_client()
        sign_in(page_at_old)
        for body in PARTS.values():
            assert page_at_old.post("/api/parts?units=mm", data=body,
                                    headers=DEV_GROUP).status_code == 201
        submitted = page_at_old.post("/api/slices", data=json.dumps(PLATE).encode(),
                                     content_type="application/json", headers=DEV_GROUP)
        assert submitted.status_code == 202, submitted.get_json()
        job = submitted.get_json()["slice"]["id"]
        assert job not in octx["follower"].followed()        # it stood down at its read
        assert octx["newest"].stood_down
        page_at_new = new.test_client()
        sign_in(page_at_new)
        asked = page_at_new.get(f"/api/slices/{job}", headers=DEV_GROUP)
        assert asked.status_code == 200
        assert job in nctx["follower"].followed()
        standin.changes.wait_for(lambda: standin.open_streams(job) == 1, "the new one's stream")
        standin.jobs[job].file, standin.jobs[job].summary = FILE, SUMMARY
        standin.report(job, done(job, 2))
        nctx["follower"].join()
    finally:
        shut(old, standin)
        shut(new, standin)
    record, _ = read_record(bucket, sliced.record_name(USER, job), sliced.KIND, Lines())
    assert record["state"] == "stored" and record["group"] == GROUP
    assert bucket.get(sliced.file_name(USER, job))[0] == FILE
