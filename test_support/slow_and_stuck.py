"""No test passes or fails by how long it took: a pytest plugin, `-p slow_and_stuck`.

A slow test passes, and the run's last lines name it: each test over the suite's target
(`slow_test_s`), its set-up included, slowest first.

A test that is stuck fails where it stands, with the stack of every thread. stuck_watch.py says how
that is decided without timing the test: by `stuck_idle_s` in which nothing in it could run, or by
`stuck_processor_s` of processor time. A test therefore waits for an event that must come with no
bound of its own, `event.wait()` and never `event.wait(10)`; `waiting_for(what)` round a wait
whose stack would not say it names what is waited for."""

import contextlib
import os
import re
import resource
import signal
import subprocess
import sys
import threading
import traceback
from pathlib import Path

import pytest

SHOWN = 10
BETWEEN = ""            # no test: the process may wait for its next one, and is not watched
RUNNER = re.compile(r"site-packages/(_pytest|pluggy|xdist|execnet)/|slow_and_stuck\.py$|^<string>$")
_took = {}
_watch = None
_errors = None          # pytest's own standard error, not the one a test's capture took
_waited_for = []


@contextlib.contextmanager
def waiting_for(what):
    """While in it, a stuck test's failure says it waited for `what`: a text, or a function that
    gives one when asked."""
    _waited_for.append(what)
    try:
        yield
    finally:
        _waited_for.remove(what)


def pytest_addoption(parser):
    parser.addini("slow_test_s", "the target for one test, in seconds; one over it is named and passes",
                  default="5")
    parser.addini("stuck_idle_s", "seconds of one test in which nothing in it could run: it is stuck",
                  default="60")
    parser.addini("stuck_processor_s", "seconds of processor time of one test: it loops for ever",
                  default="900")


def pytest_configure():
    global _errors
    if _errors is None:
        _errors = os.fdopen(os.dup(2), "w")


def _stuck(_signal, _frame):
    names = {thread.ident: thread.name for thread in threading.enumerate()}
    for ident, frame in sys._current_frames().items():
        print(f"Thread {names.get(ident, ident)}:", file=_errors)
        for at in traceback.extract_stack(frame):
            if not RUNNER.search(at.filename):          # pytest's own frames say nothing here
                print(f"  {at.filename}:{at.lineno} in {at.name}: {at.line}", file=_errors)
    _errors.flush()
    what = "; ".join(w() if callable(w) else w for w in _waited_for)
    pytest.fail("the test is stuck" + (f", waiting for {what}" if what else "")
                + ": the lines beginning STUCK, on standard error, say how that was decided")


def pytest_sessionstart(session):
    global _watch
    config = session.config
    hands_out = getattr(config.option, "numprocesses", None) and not hasattr(config, "workerinput")
    if _watch is not None or hands_out or not Path("/proc/self/schedstat").exists():
        return
    resource.setrlimit(resource.RLIMIT_CORE, (0, resource.getrlimit(resource.RLIMIT_CORE)[1]))
    signal.signal(signal.SIGUSR1, _stuck)
    # It ends with this process, whose end closes its standard input: it also sees a run that
    # cannot end after its last test.
    _watch = subprocess.Popen(
        [sys.executable, "-I", "-S", str(Path(__file__).with_name("stuck_watch.py")), str(os.getpid()),
         config.getini("stuck_idle_s"), config.getini("stuck_processor_s")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=_errors, text=True, start_new_session=True)


def _tell(name):
    if _watch is not None:
        try:
            _watch.stdin.write(name.replace("\n", " ") + "\n")
            _watch.stdin.flush()
        except OSError:
            pass


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logstart(nodeid):
    _tell(nodeid)


def pytest_runtest_logfinish():
    _tell(BETWEEN)


def pytest_collection_finish():
    _tell(BETWEEN)


def pytest_sessionfinish(session):
    # A process of a run on several waits, once it has no test left, for the others to end theirs.
    _tell(BETWEEN if hasattr(session.config, "workerinput") else "(after the last test)")


def pytest_runtest_logreport(report):
    _took[report.nodeid] = _took.get(report.nodeid, 0.0) + report.duration


def pytest_terminal_summary(terminalreporter, config):
    target = float(config.getini("slow_test_s"))
    failed = {report.nodeid for kind in ("failed", "error") for report in terminalreporter.stats.get(kind, ())}
    slow = sorted(((took, nodeid) for nodeid, took in _took.items()
                   if took > target and nodeid not in failed), reverse=True)
    for took, nodeid in slow[:SHOWN]:
        terminalreporter.write_line(
            f"SLOW: {nodeid} took {took:.1f} s, over the target of {target:g} s for one test. It passed: "
            "the time is a warning, never a failure.")
    if len(slow) > SHOWN:
        terminalreporter.write_line(f"SLOW: and {len(slow) - SHOWN} more.")
