"""The fake clock for code on real threads (connector_fakes.ThreadClock), on which every test
that runs the connector, the together run or the simulated printer on threads waits.

Every wait here ends on an event: a thread's wait on the fake clock ends when the test moves
the clock past its deadline or sets the event it waits on, never because real time passed.
Each real timeout below is a ceiling, reached only if the fake is broken."""
import threading

import pytest

from connector_fakes import FakeClockStuck, ThreadClock

CEILING = 10


def waiting_thread(clock, seconds, event=None):
    """A thread that waits `seconds` on the clock (or on `event`), and what it saw."""
    seen = {}

    def body():
        if event is None:
            clock.sleep(seconds)
            seen['woke_at'] = clock()
        else:
            seen['set'] = event.wait(seconds)
            seen['woke_at'] = clock()

    thread = threading.Thread(target=body, daemon=True)
    thread.start()
    return thread, seen


def test_a_sleep_ends_when_the_test_moves_the_clock_past_it():
    clock = ThreadClock(now=100.0)
    thread, seen = waiting_thread(clock, 5)
    clock.wait_for_waiters(1)
    clock.advance(4)
    assert clock.waiting() == 1                       # not yet due
    clock.advance(1)
    assert clock.waiting() == 0                       # woken by the advance itself
    thread.join(CEILING)
    assert seen == {'woke_at': 105.0}


def test_an_event_ends_a_wait_at_once_without_moving_the_clock():
    clock = ThreadClock(now=100.0)
    stop = clock.event()
    thread, seen = waiting_thread(clock, 3600, stop)
    clock.wait_for_waiters(1)
    stop.set()
    thread.join(CEILING)
    assert seen == {'set': True, 'woke_at': 100.0}
    assert stop.is_set() and stop.wait(5) is True     # set: no wait at all


def test_an_event_wait_that_reaches_its_deadline_answers_false():
    clock = ThreadClock()
    stop = clock.event()
    thread, seen = waiting_thread(clock, 2, stop)
    clock.wait_for_waiters(1)
    clock.advance(2)
    thread.join(CEILING)
    assert seen['set'] is False


def test_a_wait_of_nothing_returns_at_once():
    clock = ThreadClock()
    clock.sleep(0)
    clock.sleep(-1)
    assert clock.event().wait(0) is False
    assert clock() == ThreadClock().now


def test_an_event_cleared_waits_again():
    clock = ThreadClock()
    stop = clock.event()
    stop.set()
    stop.clear()
    assert not stop.is_set()
    assert stop.wait(0) is False


def test_in_turns_the_clock_moves_when_every_thread_taking_part_waits():
    """The together run's mode: three threads take part; time moves to the earliest
    deadline only when all three wait on the clock, so a thread busy in a socket holds
    time still."""
    clock = ThreadClock(now=0.0, in_turns=True)
    order = []
    lock = threading.Lock()
    release = threading.Event()

    def party(name, step, rounds):
        try:
            for _ in range(rounds):
                clock.sleep(step)
                with lock:
                    order.append((clock(), name))
        finally:
            clock.leave()

    def slow_party():
        try:
            release.wait(CEILING)                     # "busy in a socket" until released
            clock.sleep(10)
            with lock:
                order.append((clock(), 'slow'))
        finally:
            clock.leave()

    threads = []
    for name, step, rounds in (('a', 2, 3), ('b', 3, 2)):
        clock.join()
        threads.append(threading.Thread(target=party, args=(name, step, rounds), daemon=True))
    clock.join()
    threads.append(threading.Thread(target=slow_party, daemon=True))
    for thread in threads:
        thread.start()
    clock.wait_for_waiters(2)
    assert clock() == 0.0                             # the slow party is not waiting yet
    release.set()
    for thread in threads:
        thread.join(CEILING)
    assert [t for t, _ in order] == sorted(t for t, _ in order)
    assert set(order) == {(2.0, 'a'), (4.0, 'a'), (6.0, 'a'), (3.0, 'b'), (6.0, 'b'),
                          (10.0, 'slow')}


def test_in_turns_with_nobody_taking_part_a_sleep_moves_the_clock_itself():
    clock = ThreadClock(now=0.0, in_turns=True)
    clock.sleep(7)
    assert clock() == 7.0


def test_a_wait_nobody_ends_fails_at_the_ceiling_naming_it():
    clock = ThreadClock(ceiling=0.01)
    with pytest.raises(FakeClockStuck, match='waited 5 s on the fake clock'):
        clock.sleep(5)


def test_waiting_for_waiters_that_never_come_fails_at_the_ceiling():
    clock = ThreadClock(ceiling=0.01)
    with pytest.raises(FakeClockStuck, match='1 thread'):
        clock.wait_for_waiters(1)


def test_a_clock_that_runs_away_fails_the_test():
    from connector_fakes import SimulatedTimeExceeded
    clock = ThreadClock()
    clock.counter.limit = 3
    with pytest.raises(SimulatedTimeExceeded):
        for _ in range(4):
            clock.advance(1)
