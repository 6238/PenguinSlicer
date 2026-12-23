"""Shared set-up for the fast suite.

Every test runs with PENGUIN_SLICE_ORCA pointing at a placeholder file in its own
temporary directory: a test that forgets to replace subprocess.run can never start the
real Orca (the placeholder is not executable, so the slice fails at once with
"The slicer could not be started."), and no test depends on whether Orca is installed.
"""
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
SCRIPTS = TESTS.parent / "scripts"
SUPPORT = TESTS.parents[1] / "test_support"         # what the suites of several components share
for _path in (TESTS, SCRIPTS, SUPPORT):  # helpers.py and the scripts, for every worker and import mode
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))


pytest.register_assert_rewrite("slow_and_stuck")     # a plugin, imported by the helpers first
import no_real_limits  # noqa: E402  (found through the paths above)
import routes_once  # noqa: E402

routes_once.install()     # before any application is made

no_real_limits.install()
pytest_plugins = ["slow_and_stuck"]      # no limit of time on a test


@pytest.fixture(autouse=True)
def no_limit_on_what_must_come(monkeypatch):
    """A limit of the slice service on something that comes, only later on a slow machine, is
    out: the keep-alive of a quiet progress stream, the time Orca is given after SIGTERM, and
    at the stop the pool's shutdown and the answers being written. A limit of 0 s, or one a
    test sets itself, holds: what it is given for never comes."""
    from penguin_slice import __main__ as cli
    from penguin_slice import jobs, slicer
    monkeypatch.setattr(jobs, "WAIT_S", None)
    monkeypatch.setattr(slicer, "STOP_GRACE_S", None)
    within, wait_idle = cli._within, cli.InFlight.wait_idle
    monkeypatch.setattr(cli, "_within", lambda action, seconds: within(action, None if seconds else 0))
    monkeypatch.setattr(cli.InFlight, "wait_idle",
                        lambda self, seconds: wait_idle(self, None if seconds else 0))


@pytest.fixture(autouse=True)
def timers(monkeypatch):
    """No real timer ever runs in the fast suite: a timeout fires when a test fires it."""
    from helpers import ManualTimers
    from penguin_slice import slicer
    made = ManualTimers()
    monkeypatch.setattr(slicer, "TIMER", made)
    return made


@pytest.fixture(autouse=True)
def progress_timers(monkeypatch):
    """The slice job's progress lines (jobs.PROGRESS_TIMER) come only when a test fires
    their timer: no real 5-second timer runs in the fast suite."""
    from helpers import ManualTimers
    from penguin_slice import jobs
    made = ManualTimers()
    monkeypatch.setattr(jobs, "PROGRESS_TIMER", made)
    return made


@pytest.fixture(scope="session")
def _assembled_profiles(tmp_path_factory):
    return tmp_path_factory.mktemp("assembled-profiles")


@pytest.fixture(autouse=True)
def assembled_profiles(_assembled_profiles, monkeypatch):
    """The catalog's assembled profiles of the whole run are in one folder of pytest's own, so
    a run ended by a signal leaves nothing elsewhere; and the work folder a test's serve names
    for them is forgotten with the test. A test of that folder sets `dir` to None."""
    from penguin_slice import catalog
    monkeypatch.setitem(catalog._ASSEMBLED, "root", None)
    monkeypatch.setitem(catalog._ASSEMBLED, "dir", _assembled_profiles)


@pytest.fixture(autouse=True)
def stops_at_once(monkeypatch):
    """serve's web server ends within a hundredth of a second of being asked, not half."""
    from penguin_slice import __main__ as cli
    monkeypatch.setattr(cli, "HTTP_STOP_CHECK_S", 0.01)


@pytest.fixture(autouse=True)
def machine(monkeypatch):
    """No test reads this machine's state while the stand-in Orca runs: the kernel's
    out-of-memory kill count (other processes on the machine move it) is a steady 0, and
    the memory watchdog reads a steady 1 MB. A test that needs either sets its own."""
    from penguin_slice import slicer
    monkeypatch.setattr(slicer, "_oom_kills", lambda: 0)
    monkeypatch.setattr(slicer, "MEMORY_READER", lambda pgid: (1024, 1024))


SENTRY_SETTINGS = ("PENGUIN_SENTRY_DSN", "PENGUIN_SENTRY_REQUIRED", "PENGUIN_SENTRY_LOG_FLUSH_S",
                   "PENGUIN_SLICE_SENTRY_PROGRESS_S")


def refuse_hosted_dsn(environ):
    """No test reaches Sentry: a DSN in the suite's environment that is not of the loopback
    form (a test's fake ingest) stops the run. Returns the refusal's words, or None."""
    from penguin_slice import limits
    dsn = environ.get("PENGUIN_SENTRY_DSN")
    if dsn and limits.dsn_form(dsn) != "loopback":
        return "PENGUIN_SENTRY_DSN is set and is not a loopback DSN: the fast suite never reaches Sentry"
    return None


def pytest_configure(config):
    import os
    refusal = refuse_hosted_dsn(os.environ)
    if refusal:
        raise pytest.UsageError(refusal)
    # The library prints a setup hint at exit when it sees a coding agent's environment; a
    # passing run is quiet, here and in the processes the suite starts.
    os.environ["SENTRY_AGENT_HINTS"] = "0"


class FakeSender:
    """The fake sender's two lists: `errors` (sentry.SENDER) and `lines` (LINE_SENDER), each
    event or line exactly as the gate hands it to the library."""

    def __init__(self):
        self.errors, self.lines = [], []


@pytest.fixture(autouse=True)
def fake_sender(monkeypatch):
    """Every test runs with the fake sender, no Sentry setting from the environment, and
    Python's own excepthooks back after it (serve installs the sender's)."""
    from penguin_slice import sentry
    for name in SENTRY_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    made = FakeSender()
    monkeypatch.setattr(sentry, "SENDER", made.errors.append)
    monkeypatch.setattr(sentry, "LINE_SENDER", made.lines.append)
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    import threading
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    return made


@pytest.fixture
def sentry_sent(fake_sender):
    return fake_sender.errors


@pytest.fixture
def sentry_lines(fake_sender):
    return fake_sender.lines


@pytest.fixture(autouse=True)
def no_start_up_slice(monkeypatch):
    """`serve` in the fast suite slices nothing at start (PENGUIN_SLICE_START_SLICE 0, for the
    processes the suite starts too), so its tests of serve hold what they held; the tests of the
    start-up slice (test_start_slice.py) turn it on."""
    monkeypatch.setenv("PENGUIN_SLICE_START_SLICE", "0")


@pytest.fixture(autouse=True)
def placeholder_orca(tmp_path, monkeypatch):
    path = tmp_path / "orca-placeholder" / "orca-slicer"
    path.parent.mkdir()
    path.write_text("not a program\n")
    monkeypatch.setenv("PENGUIN_SLICE_ORCA", str(path))
    return path
