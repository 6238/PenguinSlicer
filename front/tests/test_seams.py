"""The seams the Sentry work stands on (docs/plans/2026-12-16-sentry-plan.md, "Shared files
and their seams"): an exception's fields for a log line (`errors.frames_of`); the loops and
the calls at the drain's end that later modules register on the application
(`ctx["loops"]`, `ctx["at_drain_end"]`); the counts a sweep's line carries
(`Sweeper(counts=...)`, `ctx["sentry_counts"]`); and the two modules registered with
nothing in them yet (`requests_timing`, `failure_check`)."""

from front_helpers import Lines, front, health_checked
from penguin_front import errors, failure_check, requests_timing
from penguin_front.every import Every
from penguin_front.sweep import Sweeper
from test_stopping import running_server


def _raise_inner(message):
    raise ValueError(message)


def _raise_outer(message):
    _raise_inner(message)


def test_frames_of_gives_the_class_the_message_and_the_frames_oldest_first():
    try:
        _raise_outer("the bucket refused")
    except ValueError as exc:
        fields = errors.frames_of(exc)
    assert set(fields) == {"exception_class", "exception_message", "frames"}
    assert fields["exception_class"] == "ValueError"
    assert fields["exception_message"] == "the bucket refused"
    functions = [frame["function"] for frame in fields["frames"]]
    assert functions[-2:] == ["_raise_outer", "_raise_inner"]
    assert functions[0] == "test_frames_of_gives_the_class_the_message_and_the_frames_oldest_first"
    for frame in fields["frames"]:
        assert set(frame) == {"file", "line", "function"} and isinstance(frame["line"], int)
    # The file from the package or test folder on, never the machine's path to it.
    assert fields["frames"][-1]["file"] == "test_seams.py"


def test_frames_of_names_a_packages_file_from_the_package_on():
    try:
        errors.error_report("front.no_such_code", "x")          # a KeyError inside errors.py
    except KeyError as exc:
        fields = errors.frames_of(exc)
    assert fields["frames"][-1]["file"] == "penguin_front/errors.py"


def test_frames_of_an_exception_never_raised_has_no_frames_and_a_long_trace_is_cut():
    assert errors.frames_of(RuntimeError("made, not raised")) == {
        "exception_class": "RuntimeError", "exception_message": "made, not raised",
        "frames": []}

    def deep(n):
        if n == 0:
            raise RecursionError("deep")
        deep(n - 1)

    try:
        deep(errors.FRAMES_KEPT + 20)
    except RecursionError as exc:
        frames = errors.frames_of(exc)["frames"]
    # The innermost frames are kept: the failure's own place.
    assert len(frames) == errors.FRAMES_KEPT
    assert frames[-1]["function"] == "deep"


def test_the_application_holds_the_seams_with_what_unit_b2_registers(tmp_path, clock):
    # Empty as unit A landed them; unit B2's two modules fill them from their `register`:
    # the request summary's loop, the failure check's, and their calls at the drain's end;
    # and the documentation site's lines (docs.py), their round and their count at the stop.
    ctx = front(tmp_path, clock).extensions["penguin_front"]
    assert [loop.name for loop in ctx["loops"]] == ["docs_lines", "request_summary",
                                                    "failure_check"]
    assert ctx["at_drain_end"] == [ctx["docs_lines"].stop, ctx["requests_timing"].summarise,
                                   ctx["newest"].mark_stopped]
    assert ctx["sentry_counts"]() == {}


def test_requests_timing_and_failure_check_are_registered(tmp_path, clock, monkeypatch):
    registered = []
    for module in (requests_timing, failure_check):
        monkeypatch.setattr(module, "register", lambda app, m=module: registered.append(m))
    front(tmp_path, clock)
    assert registered == [requests_timing, failure_check]


class _NothingFollowed:
    def followed(self):
        return set()


def test_the_sweeps_line_carries_the_counts_it_is_given(tmp_path, clock):
    from penguin_front.buckets import FolderBucket

    state = FolderBucket(tmp_path / "state", clock)
    log = Lines()
    plain = Sweeper(clock=clock, bucket=state, follower=_NothingFollowed(), log=log)
    counted = Sweeper(clock=clock, bucket=state, follower=_NothingFollowed(), log=log,
                      counts=lambda: {"route_faults": 2, "unsigned_errors": {"front.x": 1}})
    assert plain.sweep() == counted.sweep()                      # what a sweep gives: its own
    first, second = log.events("sweep")
    assert "route_faults" not in first
    # Each sweep has its own run id (unit B2's run lines); all else is the counts given.
    assert second == dict(first, route_faults=2, unsigned_errors={"front.x": 1},
                          run=second["run"])


def test_the_applications_sweeper_takes_its_counts_from_the_context(tmp_path, clock):
    ctx = front(tmp_path, clock).extensions["penguin_front"]
    ctx["sentry_counts"] = lambda: {"sentry_drops": 7}
    assert ctx["sweeper"]._counts() == {"sentry_drops": 7}


def test_the_running_server_starts_each_loop_with_its_work_and_ends_it_at_the_stop(
        tmp_path, clock, monkeypatch, standin):
    seen = {}
    with running_server(tmp_path, clock, monkeypatch,
                        PENGUIN_SLICE_URL=standin.url) as (port, app, stop, lines):
        ctx = app.extensions["penguin_front"]
        loop = Every(clock, 60, lambda: None, ctx["log"], "seam_loop")
        ctx["loops"].append(loop)

        def at_end():
            seen["loop_ended"] = loop._ended.is_set()
            seen["events"] = [line["event"] for line in lines()]

        def failing():
            raise RuntimeError("a call at the drain's end failed")

        ctx["at_drain_end"].extend([failing, at_end])
        assert loop.runs == 0 and loop._thread is None          # not before the claim
        health_checked(port)
        loop.wait_for_runs(1)
        stop()
    # Waited for at the stop, then each call made after the drain, before the stop line; a
    # call that raises is written and the next is made all the same.
    assert seen["loop_ended"] is True
    assert "stop" not in seen["events"]
    events = [line["event"] for line in lines()]
    assert events.index("loop_failed") < events.index("stop")
    failed = [line for line in lines() if line["event"] == "loop_failed"]
    assert len(failed) == 1 and failed[0]["loop"] == "at_drain_end"
    assert "a call at the drain's end failed" in failed[0]["trace"]
    # Each loop is waited for as every loop of the stop is, by its name.
    assert "seam_loop" not in [line.get("work") for line in lines()
                               if line["event"] == "stop_background_cut"]
