"""J2, a join test of the Sentry plan (docs/plans/2026-12-16-sentry-plan.md, "Join tests"): the
details' table of required failures ("Errors from the slicer") from end to end, the stand-in
Orca, then the pool, then `SafeLog` and its hooks, then the sender's gate and the fake
sender. Each failure gives one finish line, with Orca's own reason in full; an error comes only
for a failure of the service's kind, carrying the same reason.

What no faster test can show: the pool's tests (test_job_figures_failures.py) read the
finish line at the log with no sender, and the sender's row tests (test_sentry_rows.py) route
lines written by hand; only here do the fields the pool writes for a real failure meet the
sender's row, so a field the two name differently, or one the gate leaves out, fails here.

No test waits on a duration: the stand-in Orca fails at once, or is killed at its first
message."""
import os
import signal

import pytest

from helpers import install_fake_orca, kill_fake
from penguin_slice import errors, slicer
from penguin_slice.errors import error_report
from penguin_slice.jobs import JobPool
from sentry_helpers import made_sender
from test_job_figures_failures import USER, Immediate, plate  # noqa: F401 - the fixture


def sent_for(tmp_path, plate, sent, lines, *, out=None, at_mesh=None):  # noqa: F811
    """What the fake sender received for one slice job of `plate`, and the pool's own
    finish line, read from the buffer `GET /log` serves."""
    out = out or tmp_path / "out"
    _sender, log, buffer = made_sender(tmp_path / "work")

    def worker(job_id, payload, context):
        def progress(stage, fraction, message):
            context.progress(stage, fraction, message)
            if stage == "slicing_mesh" and at_mesh is not None:
                at_mesh()
        progress.memory = context.progress.memory
        result = slicer.slice_plate(plate, slicer.DEFAULT_PROFILES, out, stop=context.stop,
                                    on_progress=progress)
        return {"file": result.output_path.name}

    pool = JobPool(worker, executor=Immediate(), log=log, error_report=error_report)
    try:
        job = pool.submit(describe={"user_key": USER})
    finally:
        if (out / "fake-orca.pid").exists():
            kill_fake(out)
    [line] = [entry for entry in buffer.read(0)["lines"]
              if entry.get("event") == "slice_job" and entry.get("state") == "failed"]
    finishes = [entry for entry in lines if entry["attributes"].get("work") == "slice_job"
                and entry["attributes"].get("event") == "finish"
                and entry["attributes"].get("job") == job]
    return line, finishes, [event for event in sent if event["extra"].get("job") == job]


def _orca_missing(tmp_path, monkeypatch):
    monkeypatch.setenv(slicer.ORCA_ENV, str(tmp_path / "nowhere" / "orca-slicer"))
    return {}


def _scratch_unwritable(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    (tmp_path / "ro").mkdir()
    (tmp_path / "ro").chmod(0o500)
    return {"out": tmp_path / "ro" / "out"}


def _killed(tmp_path, monkeypatch):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    out = tmp_path / "out"
    return {"out": out,
            "at_mesh": lambda: os.killpg(int((out / "fake-orca.pid").read_text()), signal.SIGKILL)}


def _mode(mode):
    def given(tmp_path, monkeypatch):
        install_fake_orca(tmp_path, monkeypatch, mode)
        return {}
    return given


CASES = {
    "slice.orca_failed": _mode("reasons_all"),
    "slice.empty_layers": _mode("empty_layers_warned"),
    "slice.orca_crashed": _mode("segv"),
    "slice.orca_killed": _killed,
    "slice.orca_missing": _orca_missing,
    "slice.scratch_unwritable": _scratch_unwritable,
}


@pytest.mark.parametrize("code", sorted(CASES))
def test_each_required_failure_gives_one_finish_line_and_an_error_only_of_the_services_kind(
        tmp_path, monkeypatch, plate, code, sentry_sent, sentry_lines):  # noqa: F811
    given = CASES[code](tmp_path, monkeypatch)
    try:
        line, finishes, errors_sent = sent_for(tmp_path, plate, sentry_sent, sentry_lines,
                                               **given)
    finally:
        if (tmp_path / "ro").exists():
            (tmp_path / "ro").chmod(0o700)
    assert line["error_code"] == code
    assert len(finishes) == 1, f"one finish line, not {len(finishes)}"
    [finish] = finishes
    assert (finish["attributes"]["outcome"], finish["attributes"]["error_code"]) == ("failed",
                                                                                     code)
    service = code in errors.SERVICE_CODES
    assert finish["attributes"]["error_kind"] == ("service" if service else "user")
    assert len(errors_sent) == (1 if service else 0)
    # Orca's own reason, and the slice service's account, reach Sentry whole (each well under
    # the cut at 8,192 characters) on the finish line and on the error.
    for name in ("orca_reason", "error_detail", "exit_code", "signal", "failed_stage"):
        if name in line:
            assert finish["attributes"][name] == line[name], name
            for event in errors_sent:
                assert event["extra"][name] == line[name], name
    assert "cut" not in finish["attributes"]
    if code == "slice.empty_layers":
        assert finish["attributes"]["orca_sentence"] == line["orca_sentence"]
