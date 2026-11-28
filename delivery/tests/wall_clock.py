"""The check that no test of printer delivery waits on, or reads, the wall clock.

Time in printer delivery's tests passes through a fake clock the test moves, and a test
waits on an event, never on a duration. `GUARD` enforces it for every test of every suite
(`conftest.py` installs it for the session and checks it after each test):

- `time.sleep`, `time.monotonic` and `time.time` are replaced by stand-ins. A call made from
  printer delivery's own code or its tests (any file under `delivery/` outside its `.venv`)
  is recorded with where it was made, on whichever thread made it; a sleep then returns at
  once rather than waiting. Calls from anywhere else go to the real functions: their
  timeouts are ceilings and their timestamps are not waits of a test. The one exception
  is a sleep of more than nothing by a third-party library a test drove (paho's own
  reconnect delay, say): it is a wait on the wall clock, so it is recorded, and slept, so
  the library runs as written. The standard library's sleeps (subprocess polling a
  child's exit) and the test tools' are left alone.
- Two reads of the wall clock are stamps for people that decide nothing (STAMPS), and are
  left alone.
- Printer delivery's functions that take a real clock as a default argument
  (`clock=time.monotonic`, `wall=time.time`, `sleep=time.sleep`), bound when their module
  was imported, have those defaults swapped for the same stand-ins, so a test that leaves
  the clock out is caught too.
- `note()` records any other wall-clock wait a fixture finds: `conftest.py` notes a run loop
  left to sleep on a real `threading.Event`.

After each test, `check()` fails the test with every call recorded. A test of the guard
itself makes such calls on purpose and takes the record back with `take()`.

Waits that end on an event (`Event.wait`, `Condition.wait`, `Thread.join`, a socket) keep
their real timeouts: each is a ceiling, reached only by a test that is already failing.
"""
import dataclasses
import os
import sys
import threading
import time
import types

import _pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_EXCLUDED = (os.path.join(ROOT, '.venv') + os.sep, os.path.abspath(__file__))

#: The real functions, as they were before the guard replaced them.
#: Where the test tools live, whose own sleeps (between workers, say) are no test's.
#: The standard library's own sleeps are its ways of waiting for an event (a child
#: process's exit, polled by subprocess under a timeout), so they are left alone too.
_SITE = os.path.dirname(os.path.dirname(os.path.abspath(_pytest.__file__)))
_TOOLS = tuple(os.path.join(_SITE, name) + os.sep
               for name in ('_pytest', 'pytest', 'pluggy', 'xdist', 'execnet', 'hypothesis',
                            'coverage', 'pytest_randomly', 'pytest_timeout')) + (
    os.path.dirname(os.path.abspath(os.__file__)) + os.sep,)

REAL = {'time.sleep': time.sleep, 'time.monotonic': time.monotonic, 'time.time': time.time}

#: The reads of the wall clock that are stamps for people, never compared with any clock
#: and never deciding anything: (file name, function) of the read. Each is said so where it
#: is made (the token's issue time, "for logging only"; the note's `written_at`, which
#: `load` hands back for the log and nothing reads further).
STAMPS = {
    ('relay.py', 'issue_token'): 'time.time',
    ('start_record.py', 'save'): 'time.time',
}

#: The most calls one test keeps the details of; past it they are only counted, so a loop
#: that polls the real clock cannot fill memory before pytest-timeout ends it.
MAX_KEPT = 100


@dataclasses.dataclass(frozen=True)
class Violation:
    what: str          # 'time.sleep', 'time.monotonic', 'time.time' or a fixture's note
    where: str         # 'path/to/file.py:line' of the call
    function: str
    thread: str
    via: str = ''      # the test's own line that led to it, when the call is deeper

    def __str__(self):
        where = os.path.relpath(self.where, ROOT) if self.where.startswith(ROOT) else self.where
        via = f', reached from {self.via}' if self.via else ''
        return f'{self.what} in {self.function} at {where}{via} (thread {self.thread})'


def ours(filename):
    """Is this file printer delivery's own code or one of its tests?"""
    return filename.startswith(ROOT + os.sep) and not filename.startswith(_EXCLUDED)


def _is_test_file(filename):
    return ours(filename) and os.path.basename(filename).startswith('test_')


class Guard:
    def __init__(self):
        self._lock = threading.Lock()
        self._kept = []
        self._more = 0
        self._installed = False
        self._swapped = []           # (holder, key) whose default the guard replaced
        self._scanned = set()        # names of the modules already scanned
        self.stand_ins = {name: self._stand_in(name, real) for name, real in REAL.items()}
        self._by_real = {id(real): self.stand_ins[name] for name, real in REAL.items()}

    # -- recording ------------------------------------------------------------------------

    def _record(self, what, frame):
        test = frame
        while test is not None and not _is_test_file(test.f_code.co_filename):
            test = test.f_back
        via = '' if test is None or test is frame else \
            f'{os.path.relpath(test.f_code.co_filename, ROOT)}:{test.f_lineno}'
        violation = Violation(what, f'{frame.f_code.co_filename}:{frame.f_lineno}',
                              frame.f_code.co_name, threading.current_thread().name, via)
        with self._lock:
            if len(self._kept) < MAX_KEPT:
                self._kept.append(violation)
            else:
                self._more += 1

    def _stand_in(self, name, real):
        is_sleep = name == 'time.sleep'

        def stand_in(*args):
            frame = sys._getframe(1)
            filename = frame.f_code.co_filename
            if is_sleep and not ours(filename):
                # A library a test drove into a sleep (paho's own reconnect delay, say)
                # waits on the wall clock too: recorded, and slept, so the library runs on
                # as written. pytest's own machinery is not a test's.
                if not filename.startswith(_TOOLS) and args and args[0] > 0:
                    self._record(name, frame)
                return real(*args)
            if not ours(filename) or STAMPS.get(
                    (os.path.basename(filename), frame.f_code.co_name)) == name:
                return real(*args)
            self._record(name, frame)
            return None if is_sleep else real(*args)

        stand_in.__name__ = stand_in.__qualname__ = f'guarded_{name.split(".")[1]}'
        stand_in.__doc__ = f'{name}, recorded when printer delivery or its tests call it.'
        return stand_in

    def note(self, what):
        """Record a wall-clock wait a fixture found, at the first frame of a test or of
        printer delivery outside the fixtures and the run loop."""
        frame = sys._getframe(1)
        while frame is not None and (not ours(frame.f_code.co_filename)
                                     or frame.f_code.co_filename.endswith(
                                         ('conftest.py', 'run_loop.py'))):
            frame = frame.f_back
        self._record(what, frame or sys._getframe(1))

    def take(self):
        """The calls recorded since the last take, which are then forgotten."""
        with self._lock:
            taken, self._kept, more, self._more = self._kept, [], self._more, 0
        if more:
            taken.append(Violation(f'{more} more calls', '', '', ''))
        return taken

    def check(self):
        """Fail the current test if anything was recorded since the last take."""
        import pytest
        taken = self.take()
        if taken:
            pytest.fail('This test waited on or read the wall clock; a test moves a fake '
                        'clock and waits on an event (see tests/wall_clock.py):\n  '
                        + '\n  '.join(str(v) for v in taken), pytrace=False)

    # -- installing -----------------------------------------------------------------------

    def install(self):
        for name, stand_in in self.stand_ins.items():
            setattr(time, name.split('.')[1], stand_in)
        self._installed = True
        for holder, key in self._swapped:
            self._swap(holder, key, to_guard=True)
        self.refresh()

    def uninstall(self):
        for name, real in REAL.items():
            setattr(time, name.split('.')[1], real)
        for holder, key in self._swapped:
            self._swap(holder, key, to_guard=False)
        self._installed = False

    def refresh(self):
        """Swap the real-clock defaults of printer delivery's modules imported since."""
        if not self._installed:
            return
        for name, module in list(sys.modules.items()):
            if name in self._scanned:
                continue
            filename = getattr(module, '__file__', None) or ''
            if not ours(os.path.abspath(filename)):
                continue
            self._scanned.add(name)
            for function in self._functions(module):
                for holder, key in self._defaults(function):
                    self._swapped.append((holder, key))
                    self._swap(holder, key, to_guard=True)

    @staticmethod
    def _functions(module):
        # Only plain functions and classes, tested by type: a module may hold proxies
        # (Flask's `request`) that raise on any attribute read.
        for obj in list(vars(module).values()):
            if isinstance(obj, type) and obj.__module__ == module.__name__:
                for member in list(vars(obj).values()):
                    if isinstance(member, (staticmethod, classmethod)):
                        member = member.__func__
                    if isinstance(member, types.FunctionType):
                        yield member
            elif isinstance(obj, types.FunctionType) and obj.__module__ == module.__name__:
                yield obj

    def _defaults(self, function):
        """(holder, key) for each default argument of `function` that is a real clock."""
        found = []
        for index, value in enumerate(function.__defaults__ or ()):
            if id(value) in self._by_real:
                found.append((('defaults', function), index))
        for key, value in (function.__kwdefaults__ or {}).items():
            if id(value) in self._by_real:
                found.append((('kwdefaults', function), key))
        return found

    def _swap(self, holder, key, *, to_guard):
        kind, function = holder
        if kind == 'kwdefaults':
            value = function.__kwdefaults__[key]
            function.__kwdefaults__[key] = self._exchange(value, to_guard)
        else:
            values = list(function.__defaults__)
            values[key] = self._exchange(values[key], to_guard)
            function.__defaults__ = tuple(values)

    def _exchange(self, value, to_guard):
        if to_guard:
            return self._by_real.get(id(value), value)
        for name, stand_in in self.stand_ins.items():
            if value is stand_in:
                return REAL[name]
        return value


GUARD = Guard()
