"""Every test's waits have a bound.

Each sleep a test injects into the connector (the run loop's, the configuration wait's, each
command's) is wrapped in connector_fakes.SleepBound: a wait in the code under test that never
ends -- a regression, a mutation -- fails the test in seconds with a message naming it,
instead of spinning for ever on a fake clock. A wait on a real thread or event has no limit of
real time.

The run loop's `sleep` is a property here, not a plain attribute: whatever a test assigns to
`loop.sleep`, in `__init__` or afterwards, is wrapped as it is stored, so no test can put an
unbounded sleep in its place.

Two more layers sit outside every test: the fake clocks count their steps and fail past
connector_fakes.CLOCK_STEP_LIMIT (so a spinning loop cannot grow without limit), and
test_support/slow_and_stuck.py ends a test that is stuck, which it does not judge by how long
the test took, and names a slow one, which passes. The limits printer delivery sets on real
waits are out (test_support/no_real_limits.py): what a test waits for comes, however late.

No test waits on the wall clock: tests/wall_clock.py's GUARD, installed here as pytest loads
this file (before it imports any test module, so that a name a test file imports from time
at its top is the guard's stand-in), fails any test that reaches `time.sleep` or one of
time's clocks (`monotonic`, `time`, `perf_counter`, `clock_gettime` and their `_ns` forms)
from printer delivery's code or its tests, and any test that leaves a run loop to sleep on
a real `threading.Event` (its default sleep); such a test is given connector_fakes.ThreadClock's
event instead. A call made while the tests are collected fails the first test, and one
made after the last test's check fails the session's end. `asyncio.sleep` is guarded the
same way. Reads of the
time of day are found in the source instead (tests/test_wall_clock_guard.py). A timed wait
on an event, a condition, a join, a socket or `select` is not checked: see
tests/wall_clock.py.
"""

import functools
import pathlib
import sys
import threading

import pytest

from wall_clock import GUARD

GUARD.install()     # before anything else of printer delivery is imported

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'test_support'))
pytest.register_assert_rewrite('slow_and_stuck')     # a plugin, imported by the fakes first
import no_real_limits     # noqa: E402  (after the guard, on purpose)
import routes_once     # noqa: E402
from connector_fakes import SleepBound     # noqa: E402

routes_once.install()     # before any application is made
no_real_limits.install()
pytest_plugins = ['slow_and_stuck']


def _bounded(function, what):
    @functools.wraps(function)
    def call(*args, **kwargs):
        if kwargs.get('sleep') is not None and not isinstance(kwargs['sleep'], SleepBound):
            kwargs['sleep'] = SleepBound(kwargs['sleep'], what)
        return function(*args, **kwargs)
    return call


def _noted_real_wait(wait):
    """The run loop's default sleep, a timed wait on a real threading.Event: each call is a
    wait on the wall clock, noted for the guard, and then made."""
    def sleep(seconds):
        GUARD.note('the run loop sleeping on a real threading.Event')
        return wait(seconds)
    return sleep


def _get_sleep(loop):
    return loop.__dict__['_bounded_sleep']


def _set_sleep(loop, value):
    if (getattr(value, '__name__', None) == 'wait'
            and isinstance(getattr(value, '__self__', None), threading.Event)):
        value = _noted_real_wait(value)
    if not isinstance(value, SleepBound):
        value = SleepBound(value, 'the run loop')
    loop.__dict__['_bounded_sleep'] = value


def pytest_unconfigure(config):
    GUARD.uninstall()


@pytest.fixture(autouse=True, scope='session')
def wall_clock_guard():
    """The first test's start (`no_wall_clock`) fails on what the test modules did while
    they were imported; the session's end, still under the guard, on what was done after
    the last test's check."""
    GUARD.refresh()
    yield GUARD
    try:
        GUARD.start('the end of the session')
    finally:
        GUARD.uninstall()


@pytest.fixture(autouse=True)
def no_wall_clock(wall_clock_guard, request):
    """Fails the test if it, or printer delivery's code on any thread, reached the wall
    clock (tests/wall_clock.py). Modules imported since the last test have their real-clock
    defaults swapped first. What a thread left over from an earlier test did after that
    test's check fails this test's start, naming the earlier test."""
    wall_clock_guard.refresh()
    wall_clock_guard.start(request.node.nodeid)
    yield
    wall_clock_guard.check()


@pytest.fixture(autouse=True)
def no_secret_in_a_line(monkeypatch):
    """Fails the test when a line the relay handed its caller's log holds a secret the test
    passed through printer delivery: a secret key, a token, a pairing code, a download
    address or a printer's access code (tests/secret_guard.py)."""
    import secret_guard

    guard = secret_guard.install(monkeypatch)
    yield guard
    hits = guard.found()
    if hits:
        secret, line = hits[0]
        pytest.fail(f'{len(hits)} line(s) handed to the log hold a secret; the first, '
                    f'{line!r:.300}, holds {secret[:4]}...', pytrace=False)
    said = guard.old_words()
    if said:
        pytest.fail(f'{len(said)} line(s) the connector wrote to its screen say "student", '
                    f'"mentor", "team" or a word of before the rename; the first: '
                    f'{said[0]!r:.300}', pytrace=False)
    faults = guard.screen_faults()
    if faults:
        line, fault = faults[0]
        pytest.fail(f'{len(faults)} line(s) the connector wrote to its screen are not as its '
                    f'screen allows; the first {fault}: {line!r:.300}', pytrace=False)
    unreported = guard.unreported()
    if unreported:
        kind, line = unreported[0]
        pytest.fail(f'{len(unreported)} note(s) of the connector\'s log file kept no telemetry '
                    f'report; the first, {kind}: {line!r:.300}', pytrace=False)


@pytest.fixture(autouse=True)
def bounded_sleeps(monkeypatch):
    from penguin_delivery_connector import __main__ as connector_main
    from penguin_delivery_connector import config, run_loop

    monkeypatch.setattr(run_loop.RunLoop, 'sleep', property(_get_sleep, _set_sleep),
                        raising=False)
    monkeypatch.setattr(config, 'wait_for_config',
                        _bounded(config.wait_for_config, 'wait_for_config'))
    for name in ('cmd_pair', 'cmd_run', 'cmd_status', 'wait_for_paired_config'):
        monkeypatch.setattr(connector_main, name, _bounded(getattr(connector_main, name), name))
