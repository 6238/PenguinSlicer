"""The check that no test of printer delivery waits on the wall clock.

`conftest.py` puts `wall_clock.GUARD` in front of every test of every suite (the fast
suite, the suite against the simulated printer, the together run): a call of `time.sleep`
or of one of time's clocks reached from printer delivery's own code or its tests, and a run
loop left to sleep on a real event, fail the test that made it. These tests make each kind
of call on purpose and take the record back, so that the test itself passes. Reads of the
time of day are found in the source, and the fast suite fails on any that is not a stamp
for people."""
import os
import subprocess
import sys
import threading
import time
import types
# Bound when pytest imports this module, at collection: the guard must already be in place
# (test_a_clock_imported_by_name_at_the_top_of_a_test_file_is_caught).
from time import clock_gettime_ns as top_clock_gettime_ns
from time import monotonic as top_monotonic
from time import sleep as top_sleep

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import start_record
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_relay import relay as relay_module

import connector_fakes
import wall_clock
from wall_clock import GUARD


def make_loop(tmp_path, **overrides):
    kwargs = dict(clock=connector_fakes.FakeClock(), sleep=lambda s: None, log=lambda *a: None,
                  executor=rl.InlineExecutor(), download_dir=str(tmp_path),
                  save_token=lambda *a: None, instance='guard-test')
    kwargs.update(overrides)
    config = ConnectorConfig(backend_url='https://example.test', pairing_code='7K3MQ9XW',
                          token='signed', path=str(tmp_path / 'c.toml'))
    return rl.RunLoop(config, connector_fakes.FakeRelay(token='signed'),
                      connector_fakes.FakePrinter(), **kwargs)


def test_a_real_sleep_in_a_test_is_caught_and_does_not_sleep():
    # An hour: were it slept, pytest-timeout's limit (pyproject.toml) would fail the test,
    # so the test needs no clock of its own to see that the guard did not sleep.
    assert time.sleep(3600) is None
    taken = GUARD.take()
    assert [v.what for v in taken] == ['time.sleep']
    assert taken[0].where.endswith('test_wall_clock_guard.py:' + str(
        test_a_real_sleep_in_a_test_is_caught_and_does_not_sleep.__code__.co_firstlineno + 3))


def test_reading_the_real_clocks_from_a_test_is_caught():
    time.monotonic()
    time.time()
    time.monotonic_ns()
    time.time_ns()
    time.perf_counter()
    time.perf_counter_ns()
    assert sorted(v.what for v in GUARD.take()) == [
        'time.monotonic', 'time.monotonic_ns', 'time.perf_counter', 'time.perf_counter_ns',
        'time.time', 'time.time_ns']


def test_a_busy_wait_on_the_performance_counter_is_caught():
    """A test that spins on a clock instead of sleeping waits on the wall clock too."""
    began = time.perf_counter()
    while time.perf_counter() - began < 0:              # one read is enough to be caught
        pass
    assert {v.what for v in GUARD.take()} == {'time.perf_counter'}


def test_a_clock_imported_by_name_is_caught():
    """`from time import monotonic_ns` inside a test binds the guard's stand-in."""
    from time import monotonic_ns, perf_counter
    monotonic_ns()
    perf_counter()
    assert sorted(v.what for v in GUARD.take()) == ['time.monotonic_ns', 'time.perf_counter']


def test_a_clock_imported_by_name_at_the_top_of_a_test_file_is_caught():
    """The names this module imported from time at its top were bound at collection,
    before any test ran: `conftest.py` installs the guard when pytest loads it, before
    it imports a test module, so they are the guard's stand-ins too."""
    assert top_sleep(3600) is None                     # an hour: not slept
    top_monotonic()
    top_clock_gettime_ns(time.CLOCK_MONOTONIC)
    assert sorted(v.what for v in GUARD.take()) == [
        'time.clock_gettime_ns', 'time.monotonic', 'time.sleep']


def test_a_busy_wait_on_clock_gettime_is_caught():
    """`clock_gettime` reads the same clocks as `monotonic` and `time`."""
    began = time.clock_gettime(time.CLOCK_MONOTONIC)
    while time.clock_gettime(time.CLOCK_MONOTONIC) - began < 0:     # one read is enough
        pass
    assert {v.what for v in GUARD.take()} == {'time.clock_gettime'}


@pytest.mark.parametrize('call', [
    'datetime.datetime.now()', 'datetime.now()', 'datetime.utcnow()', 'datetime.today()',
    'date.today()', 'dt.datetime.now(tz=None)', 'time.localtime()', 'time.gmtime()',
    'time.ctime()', 'time.asctime()', "time.strftime('%H')", 'localtime()',
    "strftime('%H')"])
def test_a_read_of_the_time_of_day_in_the_source_is_found(tmp_path, call):
    """The time of day is read by functions the guard cannot replace (datetime's are
    methods of a built-in type), so the source is checked instead."""
    (tmp_path / 'hostile.py').write_text(f'def stamp():\n    return {call}\n')
    found = wall_clock.time_of_day_reads(str(tmp_path))
    assert [(r.where.rsplit(':', 1)[1], r.call) for r in found] == [('2', call.split('(')[0])]


@pytest.mark.parametrize('call', [
    'time.localtime(0)', 'time.gmtime(seconds)', "time.strftime('%H', parts)",
    'time.gmtime(**given)', "strftime('%H', **given)",
    'datetime.fromtimestamp(0)', 'clock.now()', 'self.today()'])
def test_a_conversion_of_a_given_time_is_no_read_of_the_time_of_day(tmp_path, call):
    (tmp_path / 'fine.py').write_text(f'def stamp():\n    return {call}\n')
    assert wall_clock.time_of_day_reads(str(tmp_path)) == []


@pytest.fixture(scope='module')
def reads():
    """Every read of the time of day in printer delivery's code and tests, looked for once."""
    return wall_clock.time_of_day_reads(wall_clock.ROOT)


def test_printer_delivery_reads_the_time_of_day_only_in_its_stamps_for_people(reads):
    """Every read of the time of day in printer delivery's code and tests, outside the
    stamps for people listed in wall_clock.TIME_OF_DAY_STAMPS."""
    found = [r for r in reads if not wall_clock.is_time_of_day_stamp(r)]
    assert found == []


def test_each_listed_stamp_for_people_still_exists(reads):
    """A stamp moved or removed leaves its entry behind: the list is kept exact."""
    found = {wall_clock.stamp_key(r) for r in reads}
    assert set(wall_clock.TIME_OF_DAY_STAMPS) <= found


def test_a_real_clock_taken_as_a_default_by_printer_delivery_is_caught(tmp_path):
    """RunLoop's `clock=time.monotonic` was bound when the module was imported: the guard
    swaps such defaults too, so a test that leaves the clock out is caught."""
    loop = make_loop(tmp_path, clock=rl.RunLoop.__init__.__kwdefaults__['clock'])
    loop.clock()
    taken = GUARD.take()
    assert [v.what for v in taken] == ['time.monotonic']
    assert 'test_wall_clock_guard.py' in taken[0].where


def test_a_real_clock_as_a_positional_default_is_caught():
    """PrinterRelay's `clock=time.time` is a positional default (`__defaults__`): a relay
    made without a clock reads the guard's stand-in."""
    assert relay_module.PrinterRelay.__init__.__defaults__[0] is not wall_clock.REAL['time.time']
    relay_module.PrinterRelay()._clock()
    assert [v.what for v in GUARD.take()] == ['time.time']


@pytest.mark.parametrize('kind', ['positional', 'keyword-only'])
def test_a_module_that_bound_the_real_clocks_before_the_guard_is_swapped_and_put_back(
        monkeypatch, kind):
    """A module of printer delivery imported before the guard was installed holds the real
    functions as defaults: the next refresh swaps them, and uninstall puts them back."""
    # A name of its own for each run: the guard scans a module once (a repeated run of
    # this test, under pytest-repeat say, would find it already scanned).
    module = types.ModuleType(f'delivery_bound_before_the_guard_{kind}_{id(object())}')
    module.__file__ = os.path.join(wall_clock.ROOT, 'bound_before_the_guard.py')
    real_clock, real_sleep = wall_clock.REAL['time.monotonic'], wall_clock.REAL['time.sleep']
    if kind == 'positional':
        def waits(seconds, clock=real_clock, sleep=real_sleep):
            return clock, sleep
    else:
        def waits(seconds, *, clock=real_clock, sleep=real_sleep):
            return clock, sleep
    waits.__module__ = module.__name__
    module.waits = waits
    monkeypatch.setitem(sys.modules, module.__name__, module)
    GUARD.refresh()
    clock, sleep = waits(1)
    assert clock is GUARD.stand_ins['time.monotonic'] and sleep is GUARD.stand_ins['time.sleep']
    clock()
    assert sleep(3600) is None
    assert [v.what for v in GUARD.take()] == ['time.monotonic', 'time.sleep']
    GUARD.uninstall()
    try:
        assert waits(1) == (real_clock, real_sleep)
    finally:
        GUARD.install()
    assert waits(1) == (GUARD.stand_ins['time.monotonic'], GUARD.stand_ins['time.sleep'])


def test_a_real_clock_default_deep_in_the_connector_is_caught_and_names_the_test():
    link = pr.PrinterLink('10.0.0.42', '01P00A', 'not-a-real-code',
                          printer_factory=connector_fakes.FakeBambuPrinter)
    link.connect()
    link.snapshot()
    taken = GUARD.take()
    assert taken and {v.what for v in taken} == {'time.monotonic'}
    assert taken[0].where.split(':')[0].endswith('real_time.py')    # it reads the link's clock
    assert taken[0].via.startswith('tests/test_wall_clock_guard.py:')


def test_a_stamp_for_people_is_no_wait(tmp_path):
    """The read of the wall clock that only labels something for a person to read: the
    start note's `written_at`."""
    start_record.save(str(tmp_path / 'note.json'), job_id='j1', remote_name='p.gcode.3mf',
                      printer='S', phase='sent')
    assert GUARD.take() == []


def test_a_call_from_on_another_thread_is_caught_too():
    def sleeps():
        time.sleep(30)

    thread = threading.Thread(target=sleeps)
    thread.start()
    thread.join(10)                                       # a ceiling: the guard returns at once
    assert not thread.is_alive()
    assert [v.what for v in GUARD.take()] == ['time.sleep']


def test_a_library_reading_the_clock_is_left_alone():
    """Code outside printer delivery (the standard library, the printer library, paho,
    werkzeug) keeps the real clocks: their reads are not waits of a test."""
    code = compile('import time\nvalue = time.time() + time.monotonic()\ntime.sleep(0)\n',
                   '/usr/lib/python3/somewhere_else.py', 'exec')
    exec(code, {})
    assert GUARD.take() == []


def test_a_library_driven_into_a_sleep_is_caught_and_still_sleeps():
    """paho's own reconnect delay is a `time.sleep` in paho: a test that waits it out waits
    on the wall clock. The library still sleeps, so it runs as written."""
    code = compile('import time\ntime.sleep(0.001)\n', '/usr/lib/python3/paho_like.py', 'exec')
    exec(code, {})
    taken = GUARD.take()
    assert [(v.what, v.where) for v in taken] == [('time.sleep',
                                                   '/usr/lib/python3/paho_like.py:2')]


def test_a_run_loop_left_to_sleep_on_a_real_event_is_caught(tmp_path):
    """The run loop's own default sleep, a wait on a real threading.Event, waits on the
    wall clock; a test gives it the fake clock's event instead."""
    loop = make_loop(tmp_path, sleep=None)
    assert GUARD.take() == []                    # made, not yet sleeping: no wait yet
    loop.stop()
    assert loop.sleep(30) is True                # set: it returns at once, but it is a
    taken = GUARD.take()                         # timed wait on the wall clock
    assert [v.what for v in taken] == ['the run loop sleeping on a real threading.Event']


def test_the_fake_clocks_event_is_no_real_wait(tmp_path):
    clock = connector_fakes.ThreadClock()
    loop = make_loop(tmp_path, sleep=None, clock=clock, stopping=clock.event())
    loop.stop()
    assert loop.sleep(30) is True
    assert GUARD.take() == []


def test_the_failure_names_each_call_and_where_it_was_made():
    time.sleep(1)
    with pytest.raises(pytest.fail.Exception) as failed:
        GUARD.check()
    message = str(failed.value)
    assert 'waited on or read the wall clock' in message
    assert 'time.sleep' in message and 'test_wall_clock_guard.py' in message
    assert GUARD.take() == []                             # check() took the record


def test_a_call_made_after_a_test_ended_fails_the_next_test_and_names_the_first():
    """A thread a test left running that reaches the wall clock after the test's own check
    is not forgotten: the next test's start fails, naming the test that left it."""
    this_test = GUARD.current
    assert this_test.endswith('test_a_call_made_after_a_test_ended_fails_the_next_test_'
                              'and_names_the_first')
    time.sleep(1)                                # stands in for the left-over thread
    with pytest.raises(pytest.fail.Exception) as failed:
        GUARD.start('the next test')
    message = str(failed.value)
    assert f'after {this_test} ended' in message
    assert 'time.sleep' in message and 'test_wall_clock_guard.py' in message
    GUARD.start(this_test)                       # nothing left over: no failure
    assert GUARD.current == this_test


def test_a_call_made_while_the_tests_were_collected_is_named_as_such():
    """Before the first test no test has run: what was recorded was done while the test
    modules were imported, and the first test's start says so."""
    this_test = GUARD.current
    time.monotonic()                             # stands in for a test module's import
    GUARD.current = None                         # as before the first test
    with pytest.raises(pytest.fail.Exception) as failed:
        GUARD.start(this_test)
    message = str(failed.value)
    assert message.startswith('While the tests were collected, a test module or what it '
                              'imported waited on or read the wall clock')
    assert 'thread left running' not in message
    assert 'time.monotonic' in message and 'test_wall_clock_guard.py' in message
    assert GUARD.current == this_test


CASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guard_cases')


def test_the_collection_and_the_end_of_the_session_are_checked():
    """The two checks outside any test, wired by conftest.py's fixtures, in a pytest of
    their own on tests/guard_cases/: a clock read while a test module is imported fails
    the first test, and one made after the last test's own check fails the session's end,
    naming that test. (A case file's name matches neither of pytest's patterns, `test_*.py`
    and `*_test.py`, so the suites never collect one.)"""
    ran = subprocess.run(
        [sys.executable, '-m', 'pytest', '-q', '-p', 'no:randomly', '-p', 'no:xdist',
         '-o', 'python_files=case_*.py', CASES],
        cwd=wall_clock.ROOT, capture_output=True, text=True, timeout=120)   # a ceiling
    out = ran.stdout
    assert ran.returncode == 1, out
    assert '1 passed, 2 errors' in out, out
    assert ('ERROR at setup of test_the_first_test_after_the_collection') in out, out
    assert 'While the tests were collected' in out, out
    assert 'case_1_read_at_collection.py:6' in out, out
    assert 'ERROR at teardown of test_the_last_test' in out, out
    assert ('A thread left running after tests/guard_cases/case_2_read_at_the_end.py::'
            'test_the_last_test ended') in out, out
    assert 'case_2_read_at_the_end.py:13' in out, out


def test_a_loop_on_the_real_clock_keeps_only_the_first_calls():
    """Past MAX_KEPT calls in one test only a count is kept, so a test that polls the real
    clock cannot fill memory before pytest-timeout ends it."""
    for _ in range(wall_clock.MAX_KEPT + 5):
        time.monotonic()
    taken = GUARD.take()
    assert len(taken) == wall_clock.MAX_KEPT + 1
    assert {v.what for v in taken[:-1]} == {'time.monotonic'}
    assert taken[-1].what == '5 more calls'
    assert GUARD.take() == []


def test_an_asyncio_sleep_in_a_test_is_caught_and_does_not_sleep():
    import asyncio

    async def waits():
        return await asyncio.sleep(3600, result='woke')   # an hour: were it slept,
        #                                                   pytest-timeout would fail it
    assert asyncio.run(waits()) == 'woke'
    assert [v.what for v in GUARD.take()] == ['asyncio.sleep']


def test_an_asyncio_sleep_by_its_module_name_is_caught_too():
    """`asyncio.tasks.sleep` is the same function under its own module's name."""
    import asyncio
    import asyncio.tasks

    async def waits():
        return await asyncio.tasks.sleep(3600, result='woke')
    assert asyncio.run(waits()) == 'woke'
    assert [v.what for v in GUARD.take()] == ['asyncio.sleep']


def test_an_asyncio_sleep_of_nothing_is_a_yield_not_a_wait():
    import asyncio

    async def yields():
        await asyncio.sleep(0)

    asyncio.run(yields())
    assert GUARD.take() == []


def test_the_guard_puts_back_what_it_replaced():
    assert time.sleep is not wall_clock.REAL['time.sleep']
    assert rl.RunLoop.__init__.__kwdefaults__['clock'] is not wall_clock.REAL['time.monotonic']
    import asyncio
    assert asyncio.sleep is not wall_clock.REAL_ASYNCIO_SLEEP
    GUARD.uninstall()
    try:
        assert time.sleep is wall_clock.REAL['time.sleep']
        assert time.monotonic is wall_clock.REAL['time.monotonic']
        assert asyncio.sleep is wall_clock.REAL_ASYNCIO_SLEEP
        assert asyncio.tasks.sleep is wall_clock.REAL_ASYNCIO_SLEEP
        assert rl.RunLoop.__init__.__kwdefaults__['clock'] is wall_clock.REAL['time.monotonic']
    finally:
        GUARD.install()
