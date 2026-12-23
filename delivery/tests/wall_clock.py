"""The check that no test of printer delivery waits on, or reads, the wall clock.

Time in printer delivery's tests passes through a fake clock the test moves, and a test
waits on an event, never on a duration. `GUARD` enforces it for every test of every suite
(`conftest.py` installs it when pytest loads it, before any test module is imported, so a
name a test file imports from time at its top is a stand-in too; it checks it after each
test):

- `time.sleep` and time's clocks (`monotonic`, `time`, `perf_counter`, `clock_gettime` and
  the `_ns` form of each) are replaced by stand-ins. A call made from
  printer delivery's own code or its tests (any file under `delivery/` outside its `.venv`)
  is recorded with where it was made, on whichever thread made it; a sleep then returns at
  once rather than waiting. Calls from anywhere else go to the real functions: their
  timeouts are ceilings and their timestamps are not waits of a test. The one exception
  is a sleep of more than nothing by a third-party library a test drove (paho's own
  reconnect delay, say): it is a wait on the wall clock, so it is recorded, and slept, so
  the library runs as written. The standard library's sleeps (subprocess polling a
  child's exit) and the test tools' are left alone.
- `asyncio.sleep` (and `asyncio.tasks.sleep`, the same function under its module's name)
  of more than nothing, called from printer delivery or its tests, is recorded the same way and only yields to the event loop; `asyncio.sleep(0)` is a yield,
  not a wait. (No code of printer delivery uses asyncio today.)
- One read of the wall clock is a stamp for people that decides nothing (STAMPS), and is
  left alone.
- Printer delivery's functions that take a real clock as a default argument
  (`clock=time.monotonic`, `wall=time.time`, `sleep=time.sleep`), bound when their module
  was imported, have those defaults swapped for the same stand-ins, so a test that leaves
  the clock out is caught too.
- `note()` records any other wall-clock wait a fixture finds: `conftest.py` notes a run loop
  left to sleep on a real `threading.Event`.

- The time of day (datetime's `now`, `utcnow` and `today`, and `time.localtime()`,
  `gmtime()`, `ctime()`, `asctime()` and `strftime(format)` given no time) is read through
  built-in methods no stand-in can replace, so the source is checked instead:
  `time_of_day_reads` finds every such call in printer delivery's code and tests, and the
  fast suite fails on any that is not one of TIME_OF_DAY_STAMPS.

After each test, `check()` fails the test with every call recorded; at the start of the
next, `start()` fails it with whatever a thread the earlier test left running recorded
after that check, naming the earlier test; at the first test's start, with whatever the
test modules did while they were imported; and at the end of the session, before the guard
is taken out, with whatever was recorded after the last test's check. A test of the guard
itself makes such calls on purpose and takes the record back with `take()`.

Not checked: waits that end on an event (`Event.wait`, `Condition.wait`, `Thread.join`, a
socket's timeout, `select.select`, asyncio's own timers other than `asyncio.sleep`) keep
their real timeouts. Each is meant as a ceiling; but a test that waits with one on an
event nothing sets (`threading.Event().wait(0.3)`) sleeps on the wall clock and is not
caught. Nor is what a thread does after the session's last check.
Code outside printer delivery's files is not checked either, nor are time's CPU clocks
(`process_time`, `thread_time`), which count work rather than the wall clock.
"""
import ast
import asyncio
import dataclasses
import os
import re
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

REAL = {name: getattr(time, name.split('.')[1]) for name in (
    'time.sleep', 'time.monotonic', 'time.monotonic_ns', 'time.time', 'time.time_ns',
    'time.perf_counter', 'time.perf_counter_ns', 'time.clock_gettime',
    'time.clock_gettime_ns')}

#: asyncio's sleep, a wait on the wall clock through its event loop's timer.
REAL_ASYNCIO_SLEEP = asyncio.sleep

#: The reads of the wall clock that are stamps for people, never compared with any clock
#: and never deciding anything: (file name, function) of the read. Each is said so where it
#: is made (the note's `written_at`, which `load` hands back for the log and nothing reads
#: further).
STAMPS = {
    ('start_record.py', 'save'): 'time.time',
}

#: The most calls one test keeps the details of; past it they are only counted, so a loop
#: that polls the real clock cannot fill memory before pytest-timeout ends it.
MAX_KEPT = 100


@dataclasses.dataclass(frozen=True)
class Violation:
    what: str          # 'time.sleep', one of time's clocks ('time.monotonic') or a note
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
        self.current = None          # the test running now, by its pytest node id
        self._swapped = []           # (holder, key) whose default the guard replaced
        self._scanned = set()        # names of the modules already scanned
        self._looked_at = {}         # name -> id of the module last looked at under it
        self.stand_ins = {name: self._stand_in(name, real) for name, real in REAL.items()}
        self._by_real = {id(real): self.stand_ins[name] for name, real in REAL.items()}
        self._stand_in_ids = {id(s) for s in self.stand_ins.values()}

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

    def _asyncio_sleep(self, delay, result=None):
        """asyncio.sleep: a sleep of more than nothing called from printer delivery or its
        tests is recorded and only yields to the event loop; `sleep(0)` is a yield, not a
        wait, and is left alone."""
        frame = sys._getframe(1)
        if ours(frame.f_code.co_filename) and delay > 0:
            self._record('asyncio.sleep', frame)
            return REAL_ASYNCIO_SLEEP(0, result)
        return REAL_ASYNCIO_SLEEP(delay, result)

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

    def start(self, test):
        """A test named `test` starts (or, at the end of the session, `test` names it).
        Anything recorded since the last check was done by a thread an earlier test left
        running, after that test's own check: it fails this test, naming the test that
        left the thread. Before the first test, it was done while the test modules were
        imported, and the failure says so."""
        import pytest
        taken = self.take()
        earlier, self.current = self.current, test
        if not taken:
            return
        listed = '\n  ' + '\n  '.join(str(v) for v in taken)
        if earlier is None:
            pytest.fail('While the tests were collected, a test module or what it imported '
                        'waited on or read the wall clock; a module does neither at its '
                        'import (see tests/wall_clock.py):' + listed, pytrace=False)
        pytest.fail(f'A thread left running after {earlier} ended waited on or read the '
                    'wall clock; a test stops every thread it starts (see '
                    'tests/wall_clock.py):' + listed, pytrace=False)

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
        asyncio.sleep = asyncio.tasks.sleep = self._asyncio_sleep
        self._installed = True
        for holder, key in self._swapped:
            self._swap(holder, key, to_guard=True)
        self.refresh()

    def uninstall(self):
        for name, real in REAL.items():
            setattr(time, name.split('.')[1], real)
        asyncio.sleep = asyncio.tasks.sleep = REAL_ASYNCIO_SLEEP
        for holder, key in self._swapped:
            self._swap(holder, key, to_guard=False)
        self._installed = False

    def refresh(self):
        """Swap the real-clock defaults of printer delivery's modules imported since."""
        if not self._installed:
            return
        for name, module in list(sys.modules.items()):
            # Called at every test's start: a module seen before costs one look-up.
            if name in self._scanned or self._looked_at.get(name) == id(module):
                continue
            self._looked_at[name] = id(module)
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
        """(holder, key) for each default argument of `function` that is a real clock, or
        already the guard's stand-in for one (a module imported after the guard was
        installed bound the stand-in), so that `uninstall` puts the real one back."""
        found = []
        clocks = self._by_real.keys() | self._stand_in_ids
        for index, value in enumerate(function.__defaults__ or ()):
            if id(value) in clocks:
                found.append((('defaults', function), index))
        for key, value in (function.__kwdefaults__ or {}).items():
            if id(value) in clocks:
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


# -- the time of day, in the source -------------------------------------------------------
#
# datetime's `now`, `utcnow` and `today` are methods of built-in types, which no stand-in
# can replace, and `time.localtime()` and its kin read the time of day only when given no
# time. So the source of printer delivery and its tests is checked instead: every call that
# reads the time of day is found, and the fast suite fails on any that is not one of the
# stamps for people below.

#: The reads of the time of day that only label a line or a file for a person to read, and
#: decide nothing: (path under delivery/, the function that makes it, the call).
TIME_OF_DAY_STAMPS = {
    ('simulator/__main__.py', 'say', 'time.strftime'):
        "the simulated printer's printed lines, by hand",
    ('together/relay_server.py', 'log', 'time.strftime'):
        "the relay's printed lines, by hand",
}

_NOW_METHODS = {'now', 'utcnow', 'today'}
_NOW_TYPES = {'datetime', 'date'}
#: time's functions that read the time of day when given no time, with how many positional
#: arguments that takes.
_TIME_OF_DAY = {'localtime': 0, 'gmtime': 0, 'ctime': 0, 'asctime': 0, 'strftime': 1}
#: A file whose text holds none of those names holds no such call, and is not parsed.
_READS_RE = re.compile(r'\b(?:' + '|'.join(sorted(_NOW_METHODS | set(_TIME_OF_DAY))) + r')\b')
_SKIPPED_FOLDERS = {'.venv', '__pycache__', 'dist', 'build', '.git'}


@dataclasses.dataclass(frozen=True)
class TimeOfDayRead:
    where: str         # 'path/under/delivery.py:line'
    function: str      # the innermost function around the call, '' at module level
    call: str          # the call as written, without its arguments: 'datetime.now'


def _reads_time_of_day(call):
    func = call.func
    if isinstance(func, ast.Attribute) and func.attr in _NOW_METHODS:
        receiver = func.value
        name = receiver.attr if isinstance(receiver, ast.Attribute) else getattr(
            receiver, 'id', None)
        return name in _NOW_TYPES
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) \
            and func.value.id == 'time':
        name = func.attr
    elif isinstance(func, ast.Name):
        name = func.id
    else:
        return False
    if name not in _TIME_OF_DAY:
        return False
    return len(call.args) <= _TIME_OF_DAY[name] and not call.keywords


class _Finder(ast.NodeVisitor):
    def __init__(self, path):
        self.path = path
        self.stack = []
        self.found = []

    def _function(self, node):
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def visit_Call(self, node):
        if _reads_time_of_day(node):
            self.found.append(TimeOfDayRead(f'{self.path}:{node.lineno}',
                                            self.stack[-1] if self.stack else '',
                                            ast.unparse(node.func)))
        self.generic_visit(node)


def time_of_day_reads(root):
    """Every call in the Python files under `root` (outside its environments and builds)
    that reads the time of day, in file order."""
    found = []
    for folder, folders, files in os.walk(root):
        folders[:] = sorted(f for f in folders if f not in _SKIPPED_FOLDERS)
        for name in sorted(files):
            if not name.endswith('.py'):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding='utf-8') as fh:
                source = fh.read()
            if not _READS_RE.search(source):
                continue
            tree = ast.parse(source, filename=path)
            finder = _Finder(os.path.relpath(path, root))
            finder.visit(tree)
            found.extend(finder.found)
    return found


def stamp_key(read):
    return (read.where.rsplit(':', 1)[0], read.function, read.call)


def is_time_of_day_stamp(read):
    return stamp_key(read) in TIME_OF_DAY_STAMPS
