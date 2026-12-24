"""A failure's reason is written when it happens (test_support/failures_at_once.py)."""

import os
import subprocess
import sys

import pytest

from joined.paths import ROOT

#: The second test ends the whole run at once, as a kill does: nothing after it is written.
CUT_OFF = """
import os
def test_one():
    print("what it wrote")
    assert 1 == 2, "the reason"
def test_two():
    os.kill(os.getpid(), 9)
"""


def run(folder, body):
    (folder / "test_it.py").write_text(body, encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "failures_at_once", "-p", "no:randomly",
                           "-p", "no:cacheprovider", "--rootdir", str(folder), "-c", os.devnull,
                           str(folder / "test_it.py")],
                          env={**os.environ, "PYTHONPATH": str(ROOT / "test_support")},
                          capture_output=True, text=True, check=False)


def test_a_run_cut_off_has_written_the_reason_of_each_failure_before_it(tmp_path):
    done = run(tmp_path, CUT_OFF)
    assert done.returncode == -9
    assert "AssertionError: the reason" in done.stdout and "what it wrote" in done.stdout


@pytest.mark.parametrize("body, code", [(CUT_OFF.split("def test_two")[0], 1), ("def test_one(): pass", 0)])
def test_a_reason_is_written_once_and_a_passing_test_writes_none(tmp_path, body, code):
    done = run(tmp_path, body)
    assert done.returncode == code, done.stdout
    assert done.stdout.count(">       assert 1 == 2") + done.stdout.count(">   assert 1 == 2") == code
