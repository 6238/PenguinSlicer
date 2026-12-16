"""A slice job lost with its slice service process (the Sentry design's details, "Slice job
lost"; docs/plans/2026-12-16-sentry-plan.md, decision 4 and disagreements 1 and 2): the
following of a slice job with no final report, answered `slice.unknown_job`, writes the mark
`sliced/sentry/lost/<job>.json` with `if_absent` on its own thread, then one `slice_job_lost`,
once for each slice job whatever the front servers; a loss after a final `done` is
`sliced_file_lost` alone. Against the stand-in for the slice service, on the fake clock."""

from types import SimpleNamespace

import pytest

from front_helpers import Lines, shut
from front_lines_helpers import Refusing, application, context_of, wait_for_count
from penguin_front import following, sliced
from penguin_front.following import Follower
from penguin_front.sweep import Sweeper
from sliced_helpers import write_stored
from test_following import GROUP, SUMMARY, USER, done, queued, running

GONE = {"code": "slice.file_gone", "message": "m", "remedy": "r", "retryable": False,
        "detail": "d"}
UNKNOWN = {"code": "slice.unknown_job", "message": "m", "remedy": "r", "retryable": False,
           "detail": "d"}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def bucket(tmp_path, clock):
    return Refusing(tmp_path / "state", clock)


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = application(tmp_path, clock, log=log, state_bucket=bucket,
                      PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def follower(app):
    return context_of(app)["follower"]


def ended(follower, job):
    """Wait for the following of `job` to end."""
    for thread in list(follower._threads):
        if thread.name == f"follow-{job}":
            thread.join(10)


def test_the_marks_name_keeps_it_out_of_the_sweeps_listing():
    assert following.lost_mark_name("j1") == "sliced/sentry/lost/j1.json"
    assert following.lost_mark_name("j1").startswith(sliced.PREFIX)


def test_a_slice_job_unknown_before_any_final_report_is_marked_and_said_once(
        follower, bucket, log, clock):
    follower.follow(USER, "j9", GROUP)              # the stand-in knows no such slice job
    ended(follower, "j9")
    assert bucket.get(following.lost_mark_name("j9"))
    assert log.events("slice_job_lost") == [
        {"event": "slice_job_lost", "user_key": USER, "group": GROUP, "slice": "j9",
         "job": "j9", "waited_s": 0, "duration_s": 0, "marked": True}]
    assert log.events("sliced_file_lost") == []


def test_the_times_are_as_far_as_the_following_knows(standin, follower, log, clock):
    standin.add_job("j1", USER, "plate-1", "s-1", queued("j1"), file=b"x", summary=SUMMARY)
    follower.follow(USER, "j1", GROUP)
    wait_for_count(log, "slice_progress", 1)
    clock.advance(7)
    standin.report("j1", running("j1", 2))
    wait_for_count(log, "slice_progress", 2)
    clock.advance(5)
    standin.restart()                               # the process killed: the job unknown
    clock.wait_for_sleepers(1)                      # the following waits to open again
    clock.advance(1)
    log.wait_for("slice_job_lost")
    [lost] = log.events("slice_job_lost")
    assert (lost["waited_s"], lost["duration_s"]) == (7, 13)


def test_the_same_slice_job_met_again_by_a_second_front_server_is_not_said_again(
        app, follower, bucket, log, clock):
    follower.follow(USER, "j9", GROUP)
    ended(follower, "j9")
    ctx = context_of(app)
    other_log = Lines()
    second = Follower(clock=clock, slice_client=ctx["slice"], bucket=bucket, log=other_log)
    second.follow(USER, "j9", GROUP)
    ended(second, "j9")
    assert other_log.events("slice_unknown") and other_log.events("slice_job_lost") == []
    assert len(log.events("slice_job_lost")) == 1


def test_a_bucket_that_refuses_the_mark_says_it_all_the_same(follower, bucket, log):
    bucket.refuse_prefix = "sliced/sentry/"
    follower.follow(USER, "j9", GROUP)
    ended(follower, "j9")
    [lost] = log.events("slice_job_lost")
    assert lost["marked"] is False


def test_unknown_after_a_final_done_is_a_sliced_file_lost_not_a_lost_slice_job(
        standin, follower, bucket, log):
    standin.add_job("j1", USER, "plate-1", "s-1", queued("j1"), file=b"x", summary=SUMMARY)
    follower.follow(USER, "j1", GROUP)
    log.wait_for("slice_progress")
    standin.answer_next("GET", "/slices/j1/file", 404, UNKNOWN)
    standin.report("j1", done("j1", 2))
    log.wait_for("sliced_file_lost")
    ended(follower, "j1")
    assert log.events("slice_job_lost") == []
    assert sliced.read(bucket, USER, "j1", Lines())["state"] == "lost"


def test_a_file_gone_with_a_stored_record_says_nothing(standin, follower, bucket, log):
    write_stored(bucket, "j1", user=USER)
    standin.add_job("j1", USER, "plate-1", "s-1", queued("j1"), file=b"x", summary=SUMMARY)
    standin.answer_next("GET", "/slices/j1/events", 410, GONE)
    follower.follow(USER, "j1", GROUP)
    log.wait_for("sliced_file_already_stored")
    ended(follower, "j1")
    assert log.events("slice_job_lost") == [] and log.events("sliced_file_lost") == []


def test_a_file_gone_with_no_record_is_a_sliced_file_lost_only(standin, follower, log):
    standin.add_job("j1", USER, "plate-1", "s-1", queued("j1"), file=b"x", summary=SUMMARY)
    standin.answer_next("GET", "/slices/j1/events", 410, GONE)
    follower.follow(USER, "j1", GROUP)
    log.wait_for("sliced_file_lost")
    ended(follower, "j1")
    assert log.events("slice_job_lost") == []


def test_a_sweep_over_a_bucket_holding_marks_reads_none_of_them(bucket, clock):
    log = Lines()
    bucket.put(following.lost_mark_name("j9"), b'{"format": 1}')
    Sweeper(clock=clock, bucket=bucket, follower=SimpleNamespace(followed=set),
            log=log).sweep()
    assert bucket.read_names == [] and log.events("sweep_item_failed") == []
    assert log.events("sweep")[0]["checked"] == 0
