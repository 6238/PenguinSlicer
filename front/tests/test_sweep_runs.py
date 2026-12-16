"""The sweep's run lines (the Sentry design's details, "Long work: start, progress and finish"):
`sweep_started` with a run id, `sweep_progress` every 60 s while it runs, and the finish (the
`sweep` line) carrying the run, its duration and the counts the `counts` callable gives; and
the early warning `run-slow` for a sweep past half its interval. On the fake clock, which a
bucket moves as the sweep reads it."""

import re
from types import SimpleNamespace

import pytest

from front_helpers import Lines
from front_lines_helpers import Refusing
from penguin_front import sliced
from penguin_front.newest import ALWAYS
from penguin_front.records import write_record
from penguin_front.sweep import SWEEP_PROGRESS_S, Sweeper

NOBODY_FOLLOWED = SimpleNamespace(followed=set)


class Slow(Refusing):
    """A state bucket each of whose reads takes `read_s` on the fake clock."""

    def __init__(self, root, clock):
        super().__init__(root, clock)
        self.read_s = 0

    def open(self, name):
        self.clock.advance(self.read_s)
        return super().open(name)


@pytest.fixture
def bucket(tmp_path, clock):
    return Slow(tmp_path / "state", clock)


def sweeper(bucket, clock, log, **extra):
    return Sweeper(clock=clock, bucket=bucket, follower=NOBODY_FOLLOWED, log=log, **extra)


def submitted(bucket, count):
    """`count` fresh `submitted` records, each read once by a sweep and left as it is."""
    for n in range(count):
        write_record(bucket, sliced.record_name("dev-user", f"job{n:02d}"), sliced.KIND,
                     {"slice": f"job{n:02d}", "group": "g", "state": "submitted",
                      "submitted_at": sliced.utc(bucket.clock.now())})


def test_progress_every_sixty_seconds_is_the_designs():
    assert SWEEP_PROGRESS_S == 60


def test_a_sweep_starts_with_a_run_id_and_finishes_with_it_its_duration_and_the_counts(
        bucket, clock):
    log = Lines()
    submitted(bucket, 2)
    bucket.read_s = 4
    sweeper(bucket, clock, log, counts=lambda: {"unsigned_errors": {"front.x": 3}}).sweep()
    [start] = log.events("sweep_started")
    assert re.fullmatch(r"[0-9a-f]{12}", start["run"])
    [finish] = log.events("sweep")
    assert finish["run"] == start["run"] and finish["duration_s"] == 8
    assert finish["unsigned_errors"] == {"front.x": 3} and finish["checked"] == 2
    assert log.events("sweep_progress") == []


def test_each_sweep_has_its_own_run(bucket, clock):
    log = Lines()
    built = sweeper(bucket, clock, log)
    built.sweep()
    built.sweep()
    runs = [line["run"] for line in log.events("sweep_started")]
    assert len(set(runs)) == 2 and runs == [line["run"] for line in log.events("sweep")]


def test_progress_comes_every_sixty_seconds_while_the_sweep_runs(bucket, clock):
    log = Lines()
    submitted(bucket, 7)
    bucket.read_s = 25
    sweeper(bucket, clock, log).sweep()
    progress = log.events("sweep_progress")
    run = log.events("sweep_started")[0]["run"]
    # 175 s of reading: a line once 60 s and once 120 s have passed, none after the finish.
    assert [line["elapsed_s"] for line in progress] == [75, 125]
    assert {line["run"] for line in progress} == {run}
    assert [line["event"] for line in log.lines][-1] == "sweep"


def test_a_listing_that_fails_ends_the_run_with_its_id(bucket, clock):
    log = Lines()
    bucket.refuse_reads = True
    built = sweeper(bucket, clock, log)
    assert built.sweep() is None
    [failed] = log.events("sweep_failed")
    assert failed["run"] == log.events("sweep_started")[0]["run"] and failed["duration_s"] == 0
    assert built.last_outcome == ("failed", clock.now())


def test_an_item_that_fails_names_its_run(bucket, clock):
    log = Lines()
    bucket.put(sliced.record_name("dev-user", "bad"), b'{"format": 1, "state": "stored"}')
    sweeper(bucket, clock, log).sweep()
    assert log.events("sweep_item_failed")[0]["run"] == log.events("sweep_started")[0]["run"]


def test_the_last_finish_is_kept_for_the_failure_check(bucket, clock):
    built = sweeper(bucket, clock, Lines())
    assert built.last_outcome is None
    clock.advance(5)
    built.sweep()
    assert built.last_outcome == ("ok", clock.now())


def test_a_newer_front_server_sweeping_leaves_no_run_line(bucket, clock):
    log = Lines()
    refused = SimpleNamespace(may_work=lambda _work: False)
    assert sweeper(bucket, clock, log, newest=refused).sweep() is None
    assert log.lines == [] and ALWAYS.may_work("sweep")


def test_a_sweep_past_half_its_interval_warns_once(bucket, clock):
    log = Lines()
    submitted(bucket, 4)
    bucket.read_s = 100
    built = sweeper(bucket, clock, log, interval_s=600)
    built.sweep()
    assert log.events("early_warning") == [
        {"event": "early_warning", "warning": "run-slow", "subject": "sweep",
         "run": log.events("sweep_started")[0]["run"], "share": 0.5, "limit": 600,
         "duration_s": 300}]
    bucket.read_s = 0
    built.sweep()                                   # a fast sweep: no warning
    assert len(log.events("early_warning")) == 1


def test_a_sweep_under_half_its_interval_warns_nothing(bucket, clock):
    log = Lines()
    submitted(bucket, 2)
    bucket.read_s = 100
    sweeper(bucket, clock, log, interval_s=600).sweep()
    assert log.events("early_warning") == []
