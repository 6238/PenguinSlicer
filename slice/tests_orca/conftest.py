"""The tests that run the real Orca Slicer: `make test-orca`. Orca must be installed
(`make install`), at slice/tools/orca or where PENGUIN_SLICE_ORCA points."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _path in (ROOT / "tests", ROOT / "scripts", ROOT.parent / "test_support"):     # helpers.py, the scripts
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

pytest.register_assert_rewrite("slow_and_stuck")     # a plugin, imported by helpers.py first
from penguin_slice.slicer import orca_bin  # noqa: E402

pytest_plugins = ["slow_and_stuck"]      # ends a stuck test, by no limit of time


#: Each time over its target: (test, what, seconds, target).
_over_target = []


@pytest.fixture
def over_target(request):
    """`over_target(what, seconds, target_s)`: a time measured on the real clock is held to its
    target by a report, never by the test's outcome: on a busy machine every slice is slower, and
    failing the test for it would be a false failure. A time at or over its target is named in
    one line at the end of the run as a finding to confirm on a quiet machine."""
    def check(what, seconds, target_s):
        if seconds >= target_s:
            _over_target.append((request.node.nodeid, what, seconds, target_s))
    return check


@pytest.hookimpl(trylast=True)
def pytest_terminal_summary(terminalreporter):
    """One line for each time over its target, at the end of the run."""
    for nodeid, what, seconds, target in _over_target:
        terminalreporter.write_line(
            f"{nodeid}: {what} took {seconds:.1f} s, at or over its target of {target} s. A finding, not "
            "a failure: confirm it on a quiet machine (make -C slice test-upstream alone); if it "
            "holds there, the slowness is a defect to fix.")


@pytest.fixture(scope="session", autouse=True)
def orca_installed():
    if not orca_bin().is_file():
        pytest.fail(f"Orca Slicer is missing at {orca_bin()}; run `make install`")
