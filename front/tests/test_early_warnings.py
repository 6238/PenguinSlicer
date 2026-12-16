"""The early warning `store-retrying` (the Sentry design's details, "Early warnings"): at least
five retries of the state bucket in one run (a following's storing) or in one minute, once
while it stands; on the fake clock. And the following counting its retries of the state
bucket, never those of the slice service."""

import pytest

from front_helpers import Lines
from penguin_front.early_warnings import STORE_RETRIES, STORE_RETRY_WINDOW_S, StoreRetries
from test_following import FILE, USER, app, bucket, clock, done, follower, log, start, watch  # noqa: F401


def test_five_in_a_run_or_a_minute_is_the_designs():
    assert (STORE_RETRIES, STORE_RETRY_WINDOW_S) == (5, 60)


def test_five_retries_in_one_run_warn_once(clock):
    log = Lines()
    retries = StoreRetries(clock, log)
    for _ in range(4):
        retries.note("j1")
        clock.advance(20)                         # spread past a minute: the run counts
    assert log.events("early_warning") == []
    retries.note("j1")
    assert log.events("early_warning") == [
        {"event": "early_warning", "warning": "store-retrying", "subject": "state_bucket",
         "share": 1.0, "limit": 5, "count": 5, "run": "j1"}]
    retries.note("j1")
    assert len(log.events("early_warning")) == 1


def test_five_retries_in_a_minute_across_runs_warn_once_while_it_stands(clock):
    log = Lines()
    retries = StoreRetries(clock, log)
    for job in ("a", "b", "c", "d", "e"):
        retries.note(job)
        clock.advance(10)
    [warning] = log.events("early_warning")
    assert (warning["count"], warning["run"]) == (5, None)
    retries.note("f")
    assert len(log.events("early_warning")) == 1
    clock.advance(120)                            # quiet: it no longer stands
    for job in ("g", "h", "i", "j", "k"):
        retries.note(job)
    assert len(log.events("early_warning")) == 2


def test_fewer_spread_over_runs_and_minutes_warn_nothing(clock):
    log = Lines()
    retries = StoreRetries(clock, log)
    for job in ("a", "b", "c", "d", "e", "f"):
        retries.note(job)
        clock.advance(30)
    assert log.events("early_warning") == []


def test_the_following_counts_its_retries_of_the_state_bucket(standin, follower, bucket,
                                                             clock, log):
    page = start(standin, follower)
    watch(follower, "j1", page)
    bucket.refuse = True
    standin.report("j1", done("j1", 2))
    for _ in range(5):
        clock.next_wait()
        clock.advance(60)
    clock.next_wait()
    assert [line["warning"] for line in log.events("early_warning")] == ["store-retrying"]
    bucket.refuse = False
    clock.advance(60)
    page.wait(lambda p: p.closed, "done")


def test_the_following_does_not_count_the_slice_services_retries(standin, follower, clock,
                                                                log):
    page = start(standin, follower)
    watch(follower, "j1", page)
    for _ in range(6):
        standin.answer_next("GET", "/slices/j1/summary", 503,
                            {"code": "slice.unexpected", "message": "m", "remedy": "r",
                             "retryable": True, "detail": "d"})
    standin.report("j1", done("j1", 2))
    for _ in range(6):
        clock.next_wait()
        clock.advance(60)
    page.wait(lambda p: p.closed, "done")
    assert len(log.events("sliced_file_retry")) == 6
    assert log.events("early_warning") == []
