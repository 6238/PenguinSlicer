"""The seams the Sentry work stands on (docs/plans/2026-12-16-sentry-plan.md, "Shared files
and their seams"): an exception's fields for a log line (`errors.frames_of`); `SafeLog`'s two
hook lists, `prepare` and `after`, on which the Sentry sender registers; and the plate
configuration's bytes (`plate_bytes`) in a slice job's description."""
import json

from helpers import submit
from penguin_slice import errors
from penguin_slice.jobs import SafeLog
from test_web import HeldExecutor, app_with, plate_configuration, work  # noqa: F401 - a fixture


def _raise_inner(message):
    raise ValueError(message)


def _raise_outer(message):
    _raise_inner(message)


def test_frames_of_gives_the_class_the_message_and_the_frames_oldest_first():
    try:
        _raise_outer("the work folder refused")
    except ValueError as exc:
        fields = errors.frames_of(exc)
    assert set(fields) == {"exception_class", "exception_message", "frames"}
    assert (fields["exception_class"], fields["exception_message"]) == ("ValueError", "the work folder refused")
    functions = [frame["function"] for frame in fields["frames"]]
    assert functions == ["test_frames_of_gives_the_class_the_message_and_the_frames_oldest_first",
                         "_raise_outer", "_raise_inner"]
    for frame in fields["frames"]:
        assert set(frame) == {"file", "line", "function"} and isinstance(frame["line"], int)
    # The file from the package or test folder on, never the machine's path to it.
    assert fields["frames"][-1]["file"] == "test_seams.py"


def test_frames_of_names_a_packages_file_from_the_package_on():
    try:
        errors.report_for_code("slice.no_such_code", "x")       # a KeyError inside errors.py
    except KeyError as exc:
        fields = errors.frames_of(exc)
    assert fields["frames"][-1]["file"] == "penguin_slice/errors.py"


def test_frames_of_an_exception_never_raised_has_no_frames_and_a_long_trace_is_cut():
    assert errors.frames_of(RuntimeError("made, not raised")) == {
        "exception_class": "RuntimeError", "exception_message": "made, not raised", "frames": []}

    def deep(n):
        if n == 0:
            raise RecursionError("deep")
        deep(n - 1)

    try:
        deep(errors.FRAMES_KEPT + 20)
    except RecursionError as exc:
        frames = errors.frames_of(exc)["frames"]
    assert len(frames) == errors.FRAMES_KEPT and frames[-1]["function"] == "deep"


def test_safelogs_hooks_are_called_in_order_around_the_sink():
    calls = []
    log = SafeLog(lambda entry: calls.append(("sink", dict(entry))))
    assert log.prepare == [] and log.after == []

    def stamp(entry):
        calls.append(("prepare", dict(entry)))
        entry["incident"] = "0123456789ab"

    log.prepare.append(stamp)
    log.prepare.append(lambda entry: calls.append(("prepare 2", dict(entry))))
    log.after.append(lambda entry: calls.append(("after", dict(entry))))
    log({"event": "slice_http_error"})
    stamped = {"event": "slice_http_error", "incident": "0123456789ab"}
    assert calls == [("prepare", {"event": "slice_http_error"}), ("prepare 2", stamped), ("sink", stamped),
                     ("after", stamped)]
    assert log.failures == 0


def test_a_hook_that_raises_is_counted_as_a_failing_sink_and_changes_nothing_else():
    written, after = [], []

    def broken(entry):
        raise RuntimeError("a hook's fault")

    log = SafeLog(written.append)
    log.prepare.append(broken)
    log.after.extend([broken, after.append])
    log({"event": "slice_job"})
    log({"event": "slice_job"})
    assert written == [{"event": "slice_job"}] * 2 and after == written
    assert log.failures == 4

    failing = SafeLog(lambda entry: 1 / 0)
    failing.after.append(after.append)
    failing({"event": "x"})
    assert failing.failures == 1 and after[-1] == {"event": "x"}


def test_a_submitted_slice_jobs_description_carries_the_plate_configurations_bytes(work):  # noqa: F811
    client, _pool, logs = app_with(work, executor=HeldExecutor())
    configuration = plate_configuration()
    answer = submit(client, configuration)
    assert answer.status_code == 202
    queued = [line for line in logs if line.get("event") == "slice_job" and line["state"] == "queued"]
    assert queued and queued[0]["plate_bytes"] == len(json.dumps(configuration).encode())
