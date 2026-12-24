"""Makes threads late on purpose, so that a test which holds only when they are prompt fails on any
machine and not once a week on a busy one: `make -C <component> test-late [TESTS=<files>]`.

A pytest plugin (`-p late_threads`). PENGUIN_LATE says who is late:

- `begin`: a new thread begins its work late;
- `start`: whoever started a thread goes on late;
- `handover`: whoever sets an event goes on, and whoever waited for one looks, a random short while
  late, as do both of the above.

A test that fails here has a fault, in itself or in what it tests: something it reads was not yet
done, and nothing made it wait. In one test the lateness ends after BUDGET_S in all, so that it is
never taken for a stuck one (slow_and_stuck.py)."""

import os
import random
import threading
import time

FORMS = {"begin": 0.2, "start": 0.1, "handover": 0.03}
BUDGET_S = 20.0

_sleep = time.sleep             # the real one, whatever a suite puts in its place
_spent = [0.0]


def _late(seconds):
    if _spent[0] < BUDGET_S:
        _spent[0] += seconds
        _sleep(seconds)


def _before(cls, name, late):
    was = getattr(cls, name)

    def slow(self, *args, **kwargs):
        late()
        return was(self, *args, **kwargs)
    setattr(cls, name, slow)


def _after(cls, name, late):
    was = getattr(cls, name)

    def slow(self, *args, **kwargs):
        got = was(self, *args, **kwargs)
        late()
        return got
    setattr(cls, name, slow)


def pytest_configure():
    form = os.environ.get("PENGUIN_LATE", "handover")
    most = FORMS[form]
    if form == "begin":
        _before(threading.Thread, "run", lambda: _late(most))
    elif form == "start":
        _after(threading.Thread, "start", lambda: _late(most))
    else:
        def late():
            if random.random() < 0.5:
                _late(random.random() * most)
        _before(threading.Thread, "run", late)
        _after(threading.Thread, "start", late)
        _after(threading.Event, "set", late)
        _after(threading.Condition, "wait", late)       # an event's and a queue's too
        _before(threading.Thread, "join", late)


def pytest_runtest_logstart():
    _spent[0] = 0.0
