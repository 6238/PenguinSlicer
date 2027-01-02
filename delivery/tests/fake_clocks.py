"""The clocks of printer delivery's tests: one that moves only when a test moves it, and the
bound on a wait that has no end. None of them touches the real clock."""

import sys
import threading

from slow_and_stuck import waiting_for


class SimulatedTimeExceeded(BaseException):
    """A test's injected sleep ran past its bound. A BaseException, so no `except
    Exception` in the connector swallows it: it reaches pytest with its message."""


#: The most simulated seconds, and the most calls, one injected sleep may add up to in a
#: test. Far beyond any test's honest waits (the longest is a day of staleness), far below
#: a wait with no end, which then fails in seconds instead of hanging the suite.
SLEEP_LIMIT_SECONDS = 2 * 24 * 3600
SLEEP_LIMIT_CALLS = 100_000


class SleepBound:
    """An injected sleep with a bound: after `seconds` simulated seconds or `calls` calls
    in all, the test fails with SimulatedTimeExceeded naming `what`."""

    def __init__(self, sleep, what, *, seconds=SLEEP_LIMIT_SECONDS, calls=SLEEP_LIMIT_CALLS):
        self.sleep = sleep
        self.what = what
        self.seconds = seconds
        self.calls = calls
        self.slept = 0.0
        self.count = 0

    def __call__(self, seconds):
        self.slept += max(0.0, float(seconds or 0))
        self.count += 1
        if self.slept > self.seconds or self.count > self.calls:
            caller = sys._getframe(1).f_code.co_name
            raise SimulatedTimeExceeded(
                f'{self.what}, sleeping in {caller}: its injected sleep passed '
                f'{self.seconds:.0f} simulated seconds or {self.calls} calls '
                f'({self.slept:.0f} s, {self.count} calls) and the test had not ended. '
                f'The wait in {caller} has no end.')
        return self.sleep(seconds)


#: The most steps (advances and sleeps together) one fake clock takes in a test. Far above
#: the busiest honest test (a day of simulated syncs, about 200,000 steps), far below a loop
#: with no end; past it the test fails with SimulatedTimeExceeded, and `slept`, which keeps
#: every sleep, never holds more than this many numbers.
CLOCK_STEP_LIMIT = 1_000_000


class StepCounter:
    """Counts a fake clock's steps and fails the test past CLOCK_STEP_LIMIT."""

    def __init__(self, what, limit=CLOCK_STEP_LIMIT):
        self.what = what
        self.limit = limit
        self.steps = 0

    def step(self):
        self.steps += 1
        if self.steps > self.limit:
            raise SimulatedTimeExceeded(
                f'{self.what} took more than {self.limit} steps and the test had not ended; '
                'a loop that moves simulated time has no end.')


class FakeClock:
    """A monotonic clock that moves only when a test or a sleep moves it."""

    def __init__(self, now=1000.0):
        self.now = now
        self.slept = []
        self.counter = StepCounter('the connector\'s fake clock')

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.counter.step()
        self.now += seconds

    def sleep(self, seconds):
        self.counter.step()
        self.slept.append(seconds)
        self.now += seconds


class _Waiter:
    __slots__ = ('deadline', 'event', 'woken')

    def __init__(self, deadline, event):
        self.deadline, self.event, self.woken = deadline, event, False


class ThreadClock:
    """A monotonic clock for code on real threads, which moves only when a test moves it.

    `event()` makes an event (set, clear, is_set, wait) whose `wait(seconds)` blocks the calling
    thread until the event is set or the clock reaches the deadline, whichever comes first.
    The test moves time with `advance`, which wakes every thread then due before it returns, and
    waits for a thread to reach its wait with `wait_for_waiters(n)`: so "the thread is waiting,
    then it is stopped" is an order the test writes down. A wait nobody ends is a stuck test,
    ended by test_support/slow_and_stuck.py."""

    def __init__(self, now=1000.0):
        self.now = now
        self.counter = StepCounter("the threads' fake clock")
        self._cond = threading.Condition()
        self._waiters = []

    def __call__(self):
        return self.now

    def advance(self, seconds):
        with self._cond:
            self.counter.step()
            self.now += seconds
            self._wake_due()

    def _wake_due(self):
        """Wake every waiter whose deadline has come or whose event is set. Under the lock;
        a woken waiter stops counting as waiting at once."""
        still = []
        for waiter in self._waiters:
            if ((waiter.deadline is not None and waiter.deadline <= self.now)
                    or waiter.event.is_set()):
                waiter.woken = True
            else:
                still.append(waiter)
        self._waiters = still
        self._cond.notify_all()

    def event(self):
        return FakeEvent(self)

    def _wait(self, seconds, event):
        with self._cond:
            if event.is_set():
                return True
            if seconds is not None and seconds <= 0:
                return False
            waiter = _Waiter(None if seconds is None else self.now + seconds, event)
            self._waiters.append(waiter)
            self._cond.notify_all()
            self._cond.wait_for(lambda: waiter.woken)
            return event.is_set()

    def wait_for_waiters(self, count):
        """Block until `count` threads wait on the clock: the event "they have reached their
        wait", on which a test moves the clock or stops them next."""
        with self._cond:
            with waiting_for(lambda: f'{count} thread(s) at a wait on the fake clock, where '
                                     f'{len(self._waiters)} are'):
                self._cond.wait_for(lambda: len(self._waiters) >= count)


class FakeEvent:
    """An event of ThreadClock: like threading.Event, but its timed wait is on the fake
    clock."""

    def __init__(self, clock):
        self._clock = clock
        self._flag = False

    def is_set(self):
        return self._flag

    def set(self):
        with self._clock._cond:
            self._flag = True
            self._clock._wake_due()

    def clear(self):
        with self._clock._cond:
            self._flag = False

    def wait(self, timeout=None):
        return self._clock._wait(timeout, self)
