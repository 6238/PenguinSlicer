"""The check that no test of printer delivery waits on the wall clock.

`conftest.py` puts `wall_clock.GUARD` in front of every test of every suite (the fast
suite, the suite against the simulated printer, the together run): a call of `time.sleep`,
`time.monotonic` or `time.time` reached from printer delivery's own code or its tests, and
a run loop left to sleep on a real event, fail the test that made it. These tests make each
kind of call on purpose and take the record back, so that the test itself passes."""
import threading
import time

import pytest

from penguin_delivery_daemon import printer as pr
from penguin_delivery_daemon import run_loop as rl
from penguin_delivery_daemon import start_record
from penguin_delivery_daemon.config import DaemonConfig
from penguin_delivery_relay import relay as relay_module

import daemon_fakes
import wall_clock
from wall_clock import GUARD


def make_loop(tmp_path, **overrides):
    kwargs = dict(clock=daemon_fakes.FakeClock(), sleep=lambda s: None, log=lambda *a: None,
                  executor=rl.InlineExecutor(), download_dir=str(tmp_path),
                  save_token=lambda *a: None, instance='guard-test')
    kwargs.update(overrides)
    config = DaemonConfig(backend_url='https://example.test', pairing_code='7K3MQ9XW',
                          token='signed', path=str(tmp_path / 'c.toml'))
    return rl.RunLoop(config, daemon_fakes.FakeRelay(token='signed'),
                      daemon_fakes.FakePrinter(), **kwargs)


def test_a_real_sleep_in_a_test_is_caught_and_does_not_sleep():
    began = time.perf_counter()
    time.sleep(30)
    assert time.perf_counter() - began < 5               # the guard did not sleep
    taken = GUARD.take()
    assert [v.what for v in taken] == ['time.sleep']
    assert taken[0].where.endswith('test_wall_clock_guard.py:' + str(
        test_a_real_sleep_in_a_test_is_caught_and_does_not_sleep.__code__.co_firstlineno + 2))


def test_reading_the_real_clocks_from_a_test_is_caught():
    time.monotonic()
    time.time()
    assert sorted(v.what for v in GUARD.take()) == ['time.monotonic', 'time.time']


def test_a_real_clock_taken_as_a_default_by_printer_delivery_is_caught(tmp_path):
    """RunLoop's `clock=time.monotonic` was bound when the module was imported: the guard
    swaps such defaults too, so a test that leaves the clock out is caught."""
    loop = make_loop(tmp_path, clock=rl.RunLoop.__init__.__kwdefaults__['clock'])
    loop.clock()
    taken = GUARD.take()
    assert [v.what for v in taken] == ['time.monotonic']
    assert 'test_wall_clock_guard.py' in taken[0].where


def test_a_real_clock_default_deep_in_the_daemon_is_caught_and_names_the_test():
    link = pr.PrinterLink('10.0.0.42', '01P00A', 'not-a-real-code',
                          printer_factory=daemon_fakes.FakeBambuPrinter)
    link.connect()
    link.snapshot()
    taken = GUARD.take()
    assert taken and {v.what for v in taken} == {'time.monotonic'}
    assert taken[0].where.split(':')[0].endswith('printer.py')
    assert taken[0].via.startswith('tests/test_wall_clock_guard.py:')


def test_a_stamp_for_people_is_no_wait(tmp_path):
    """The two reads of the wall clock that only label something for a person to read:
    the start note's `written_at` and a token's issue time."""
    start_record.save(str(tmp_path / 'note.json'), job_id='j1', remote_name='p.gcode.3mf',
                      printer='S', phase='sent')
    relay_module.issue_token('7K3MQ9XW', 'a-key')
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
    clock = daemon_fakes.ThreadClock()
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


def test_the_guard_puts_back_what_it_replaced():
    assert time.sleep is not wall_clock.REAL['time.sleep']
    assert rl.RunLoop.__init__.__kwdefaults__['clock'] is not wall_clock.REAL['time.monotonic']
    GUARD.uninstall()
    try:
        assert time.sleep is wall_clock.REAL['time.sleep']
        assert time.monotonic is wall_clock.REAL['time.monotonic']
        assert rl.RunLoop.__init__.__kwdefaults__['clock'] is wall_clock.REAL['time.monotonic']
    finally:
        GUARD.install()
