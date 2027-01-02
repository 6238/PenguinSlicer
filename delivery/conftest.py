"""No test waits on the wall clock, and none of its lines holds a secret.

tests/wall_clock.py's GUARD, installed here as pytest loads this file (before it imports any
test module, so that a name a test file imports from time at its top is the guard's stand-in),
fails any test that reaches `time.sleep` or one of time's clocks (`monotonic`, `time`,
`perf_counter`, `clock_gettime` and their `_ns` forms) from printer delivery's code or its
tests. A call made while the tests are collected fails the first test, and one made after the
last test's check fails the session's end. `asyncio.sleep` is guarded the same way. Reads of
the time of day are found in the source instead (tests/test_wall_clock_guard.py). A timed wait
on an event, a condition, a join, a socket or `select` is not checked: see
tests/wall_clock.py.

A wait that never ends fails its test: the fake clocks count their steps and fail past
fake_clocks.CLOCK_STEP_LIMIT (so a spinning loop cannot grow without limit), and
test_support/slow_and_stuck.py ends a test that is stuck, which it does not judge by how long
the test took, and names a slow one, which passes. The limits printer delivery sets on real
waits are out (test_support/no_real_limits.py): what a test waits for comes, however late.
"""

import pathlib
import sys

import pytest

from wall_clock import GUARD

GUARD.install()     # before anything else of printer delivery is imported

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'test_support'))
pytest.register_assert_rewrite('slow_and_stuck')     # a plugin, imported by the fakes first
import no_real_limits     # noqa: E402  (after the guard, on purpose)
import routes_once     # noqa: E402

routes_once.install()     # before any application is made
no_real_limits.install()
pytest_plugins = ['slow_and_stuck']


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
