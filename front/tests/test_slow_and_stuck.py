"""test_support/slow_and_stuck.py, which every Python suite runs under: a slow test passes and is
named, and a stuck one fails, says what it waited for, and lets the run go on. It is shown on
runs of pytest of their own, since what it does is end tests; the limits there are a second,
which a busy machine does not reach sooner (a test that is not stuck could always run)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

SUPPORT = Path(__file__).resolve().parents[2] / "test_support"
SAMPLE = '''
import subprocess, sys, threading
from slow_and_stuck import waiting_for

def test_deadlock():
    with waiting_for("an event nobody sets"):
        threading.Event().wait()

def test_endless_loop():
    while True:
        pass

def test_child_that_never_ends():
    subprocess.run([sys.executable, "-c", "import threading; threading.Event().wait()"])

def test_fine():
    subprocess.run([sys.executable, "-c", "sum(range(10 ** 7))"], check=True)
'''


def run(folder, limits, *options):
    """What a run of pytest on the folder's sample prints."""
    (folder / "pytest.ini").write_text("[pytest]\nslow_test_s = 0\n" + limits)
    env = {**os.environ, "PYTHONPATH": str(SUPPORT)}
    env.pop("PYTEST_ADDOPTS", None)
    for name in [name for name in env if name.startswith("PYTEST_XDIST")]:
        del env[name]
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "slow_and_stuck", "-p", "no:cacheprovider",
         "-p", "no:randomly", "-c", str(folder / "pytest.ini"), *options, str(folder)],
        cwd=folder, env=env, capture_output=True, text=True)
    return done.stdout + done.stderr


def test_a_slow_test_passes_with_a_warning_and_a_stuck_one_fails_alone(tmp_path):
    (tmp_path / "test_sample.py").write_text(SAMPLE)
    out = run(tmp_path, "stuck_idle_s = 1\nstuck_processor_s = 1\n")
    assert "3 failed, 1 passed" in out, out
    assert "the test is stuck, waiting for an event nobody sets" in out
    for name in ("test_deadlock", "test_endless_loop", "test_child_that_never_ends"):
        assert f"STUCK: test_sample.py::{name}" in out, out
    slow = [line for line in out.splitlines() if line.startswith("SLOW:")]
    assert len(slow) == 1 and "test_fine" in slow[0] and "never a failure" in slow[0]


def test_a_process_with_no_test_left_is_not_stuck_while_another_runs_a_long_one(tmp_path):
    """On two processes, the first is idle for longer than the limit while the second's test
    uses its processor: seen Wed 2026-12-23, when the last random sequence outlasted the rest by a
    minute and the idle process was ended as stuck."""
    (tmp_path / "test_sample.py").write_text(
        "import time\n\ndef test_short(): pass\n\ndef test_long():\n"
        "    end = time.process_time() + 2.5\n    while time.process_time() < end: pass\n")
    done = run(tmp_path, "stuck_idle_s = 1\nstuck_processor_s = 600\n", "-n", "2")
    assert "2 passed" in done and "STUCK" not in done, done


@pytest.mark.parametrize("form, sample", [
    ("begin", "    assert seen == ['done']"),              # it looks at once: too soon
    ("start", "    assert seen == []"),                    # as wrong the other way round
    ("handover", "    for n in range(2, 42):\n"
                 "        threading.Thread(target=seen.append, args=(n,)).start()\n"
                 "        assert len(seen) == n")])
def test_threads_made_late_show_a_test_that_looks_too_soon(tmp_path, monkeypatch, form, sample):
    monkeypatch.setenv("PENGUIN_LATE", form)
    (tmp_path / "test_sample.py").write_text(
        "import threading\n\ndef test_it():\n    seen = []\n"
        "    threading.Thread(target=seen.append, args=('done',)).start()\n" + sample + "\n")
    done = run(tmp_path, "", "-p", "late_threads")
    assert "1 failed" in done and "STUCK" not in done, done
