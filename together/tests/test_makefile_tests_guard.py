"""The joined suite's `TESTS` guard (together/Makefile, check-tests): `make -C together test`
runs only `tests` or paths under `tests/`, so no word of `TESTS` can make pytest collect
`tests_orca/` and run the real Orca without its lock. Each case is a dry run (`make -n`), which
prints the commands without running pytest or the wizard's build.
"""

import subprocess
from pathlib import Path

import pytest

TOGETHER = Path(__file__).resolve().parent.parent
REFUSAL = "TESTS must name tests or paths under tests/"


def dry_run(tests):
    return subprocess.run(
        ["make", "-n", "-C", str(TOGETHER), "test", f"TESTS={tests}"],
        capture_output=True, text=True, timeout=60, check=False,
    )


@pytest.mark.parametrize("tests", [
    "",
    "tests_orca",
    "/tmp/x.py",
    "tests/../tests_orca",
    "tests/../tests_orca/test_walk.py",
    "tests/test_printer.py ../tests_orca",
    "tests/..",
])
def test_a_word_outside_tests_is_refused(tests):
    run = dry_run(tests)
    assert run.returncode != 0
    assert REFUSAL in run.stderr
    assert "-m pytest" not in run.stdout


@pytest.mark.parametrize("tests", ["tests", "tests/test_printer.py",
                                   "tests/test_printer.py tests/test_log.py"])
def test_a_path_under_tests_runs(tests):
    run = dry_run(tests)
    assert run.returncode == 0, run.stderr
    pytest_line = next(line for line in run.stdout.splitlines() if "-m pytest" in line)
    for word in tests.split():
        assert pytest_line.split().count(f"{TOGETHER}/{word}") == 1
