"""The line-level part of the required failures (docs/specs/2026-12-15-sentry-design-details.md,
"Errors from the slicer"): each failure produced on purpose with the stand-in Orca, and read
from the pool's log as the slice job's one finish line, with the figures the Sentry sender
routes: `orca_reason`, `failed_stage`, `exit_code` or `signal`, `error_detail`, and the
shares of the time limit and the memory ceiling.

No test waits on a duration: the time limit is met when the test fires the replaced
slicer.TIMER while the stand-in waits for a signal, its clock moved by the test; the memory
ceiling is met by a stand-in reader of the watchdog; a SIGKILL is sent at the stand-in's first
message. The routing of these lines to Sentry is the sender's (unit C1), and the two together
are the join test's."""
import os
import signal
import threading

import pytest

from helpers import FAILSAFE_S, install_fake_orca, kill_fake, make_part
from penguin_slice import slicer
from penguin_slice.errors import error_report
from penguin_slice.jobs import FINAL, JobPool
from penguin_slice.plate_3mf import write_plate_3mf

USER = "user-a"


class Immediate:
    """Runs the slice job on the calling thread."""
    def submit(self, fn, *args):
        fn(*args)


class Clock:
    """slicer.CLOCK for a test: stands still until moved."""
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def plate(tmp_path):
    stls = tmp_path / "stls"
    stls.mkdir()
    parts = {"box": make_part(stls, "Box", (20, 20, 10))}
    write_plate_3mf(tmp_path / "plate.3mf", [{"ref": "box", "orientation": "+z", "angle": 0, "x": 100.0,
                                              "y": 100.0}], parts)
    return tmp_path / "plate.3mf"


def finish_line(tmp_path, plate, *, out=None, at_mesh=None, describe=None, **slice_kwargs):
    """The one final `slice_job` line of a slice job that slices `plate` with the stand-in
    already installed; `at_mesh()` is called at the stand-in's "Slicing mesh"."""
    out = out or tmp_path / "out"

    def worker(job_id, payload, context):
        def progress(stage, fraction, message):
            context.progress(stage, fraction, message)
            if stage == "slicing_mesh" and at_mesh is not None:
                at_mesh()
        progress.memory = context.progress.memory
        result = slicer.slice_plate(plate, slicer.DEFAULT_PROFILES, out, stop=context.stop, on_progress=progress,
                                    **slice_kwargs)
        return {"file": result.output_path.name}
    logs = []
    pool = JobPool(worker, executor=Immediate(), log=logs.append, error_report=error_report)
    try:
        pool.submit(describe={"user_key": USER, **(describe or {})})
    finally:
        if (out / "fake-orca.pid").exists():
            kill_fake(out)              # a stand-in a failing test left running
    finals = [line for line in logs if line["event"] == "slice_job" and line["state"] in FINAL]
    assert len(finals) == 1, f"one finish line for the slice job, not {len(finals)}"
    return finals[0]


@pytest.mark.parametrize("mode, code", [("reasons_all", "slice.orca_failed"),
                                        ("empty_layers_warned", "slice.empty_layers")])
def test_orcas_reasons_all_reach_orca_reason_with_the_stage_and_exit_code(tmp_path, monkeypatch, plate, mode, code):
    install_fake_orca(tmp_path, monkeypatch, mode)
    line = finish_line(tmp_path, plate)
    assert (line["state"], line["error_code"]) == ("failed", code)
    reason = line["orca_reason"]
    assert "Failed slicing the model." in reason                         # result.json's error_string
    warning = "leaning tall objects" if mode == "reasons_all" else "empty layer between 9.9 and 11.34"
    assert warning in reason                                             # result.json's warning_message
    assert "has floating regions" in reason                              # the debug log's warning
    assert line["failed_stage"] == "slicing_mesh"
    assert line["exit_code"] == 156 and "signal" not in line           # -100, as an exit status
    assert set(line["stage_s"]) >= {"slicing", "slicing_mesh"}
    if code == "slice.empty_layers":                                     # the error report's quotation
        assert "empty layer between 9.9 and 11.34" in line["orca_sentence"]
    else:
        assert "orca_sentence" not in line


def test_a_crash_on_sigsegv_carries_its_signal(tmp_path, monkeypatch, plate):
    install_fake_orca(tmp_path, monkeypatch, "segv")
    line = finish_line(tmp_path, plate)
    assert (line["error_code"], line["signal"]) == ("slice.orca_crashed", "SIGSEGV")
    assert "exit_code" not in line


def test_sigkill_to_the_stand_ins_group_is_orca_killed(tmp_path, monkeypatch, plate):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    out = tmp_path / "out"

    def kill():
        os.killpg(int((out / "fake-orca.pid").read_text()), signal.SIGKILL)
    line = finish_line(tmp_path, plate, out=out, at_mesh=kill)
    assert (line["error_code"], line["signal"]) == ("slice.orca_killed", "SIGKILL")
    assert line["failed_stage"] == "slicing_mesh"


def test_an_orca_setting_naming_no_file_is_orca_missing_at_the_first_slice_job(tmp_path, monkeypatch, plate):
    monkeypatch.setenv(slicer.ORCA_ENV, str(tmp_path / "nowhere" / "orca-slicer"))
    line = finish_line(tmp_path, plate)
    assert line["error_code"] == "slice.orca_missing"
    assert "exit_code" not in line and "signal" not in line              # Orca never ran


def test_a_read_only_work_folder_is_scratch_unwritable_with_its_cause(tmp_path, monkeypatch, plate):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    work = tmp_path / "work"
    work.mkdir()
    work.chmod(0o500)
    try:
        line = finish_line(tmp_path, plate, out=work / "out")
    finally:
        work.chmod(0o700)
    assert line["error_code"] == "slice.scratch_unwritable"
    assert "PermissionError" in line["error_detail"]


def test_the_time_limit_met_gives_a_time_share_over_1(tmp_path, monkeypatch, plate, timers):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    clock = Clock()
    monkeypatch.setattr(slicer, "CLOCK", clock)

    def limit_met():
        clock.now += 1.25                      # the timer fires a little after the limit, as a real one does
        timers.made[-1].fire()
    line = finish_line(tmp_path, plate, at_mesh=limit_met, describe={"time_limit_s": 1}, timeout_s=1)
    assert timers.made[-1].interval == 1
    assert line["error_code"] == "slice.timeout"
    assert line["time_share"] > 1 and line["time_share"] == 1.25


def test_a_ceiling_of_1_mb_gives_a_memory_share_over_1(tmp_path, monkeypatch, plate):
    install_fake_orca(tmp_path, monkeypatch, "hang")
    ready = threading.Event()

    def reader(pgid):
        ready.wait(FAILSAFE_S)                 # the first sample waits for the stand-in's first message
        return (2048, 2048)
    monkeypatch.setattr(slicer, "MEMORY_READER", reader)
    monkeypatch.setattr(slicer, "MEMORY_SAMPLE_S", 0)
    line = finish_line(tmp_path, plate, at_mesh=ready.set, describe={"memory_ceiling_mb": 1}, memory_ceiling_mb=1)
    assert line["error_code"] == "slice.out_of_memory"
    assert line["memory_share"] > 1 and line["memory_share"] == 2.0
