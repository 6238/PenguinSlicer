"""The joined suite's `TESTS` guard (together/Makefile, check-tests): `make -C together test`
runs only `tests` or paths under `tests/`, so no word of `TESTS` can make pytest collect
`tests_orca/` and run the real Orca without its lock. Each case is a dry run (`make -n`), which
prints the commands without running pytest or the wizard's build; it starts no server, so it is
a fast test of the Makefile that `make -C together test-guard` runs before the joined run.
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
    # The joined run's own line, the one that prints its slowest tests; the guard's line
    # before it runs this file.
    pytest_line = next(line for line in run.stdout.splitlines()
                       if "-m pytest" in line and "--durations" in line)
    for word in tests.split():
        assert pytest_line.split().count(f"{TOGETHER}/{word}") == 1
