"""The slice service's log lines, kept for the front server to collect
(contracts/slice-http-interface.md, GET /log?after=<n>).

The slice service holds no credential to store its own log, so the front server fetches its
new lines every 5 seconds and writes them with every other component's. A LogBuffer is
the log sink of one slice service process: every line it is given is numbered from 1
(`n`), stamped with the wall clock's time (UTC, RFC 3339, to the millisecond) and the
component (`"slice"`), made JSON-safe (a value JSON cannot hold is kept as its words), kept
among the most recent LOG_BUFFER_LINES, and passed on to its sink (stderr under serve), so a
line dropped from a full buffer is still in the process's output. `process` is a random id
made at start: a new process numbers from 1 again under a new id.

The buffer is called through jobs.SafeLog, so a buffer or a sink that fails never changes an
answer or a slice job.
"""
import collections
import itertools
import json
import secrets
import threading
import time
from datetime import datetime, timezone

COMPONENT = "slice"
LOG_BUFFER_LINES = 10_000     # the most recent lines kept in memory (proposed)
LOG_ANSWER_LINES = 1_000      # lines in one answer of GET /log, at most (the contract's)
_STAMPS = ("n", "time", "component")
# A line made JSON-safe: a value JSON cannot hold becomes its words. Bound once, so that the
# buffer depends on nothing a caller may replace.
_ENCODE = json.JSONEncoder(default=str).encode
_DECODE = json.JSONDecoder().decode


def rfc3339_ms(seconds):
    """A moment of the wall clock as a log line carries it: UTC, to the millisecond."""
    moment = datetime.fromtimestamp(round(seconds, 3), timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


class LogBuffer:
    """`buffer(entry)` keeps one log line; `buffer.read(after)` answers GET /log."""

    def __init__(self, sink=None, capacity=LOG_BUFFER_LINES, clock=time.time, process=None):
        self._sink = sink or (lambda line: None)
        self._clock = clock
        self._lines = collections.deque(maxlen=capacity)
        self._last = 0
        self._received = 0            # the highest `after` asked, among the lines handed out before
        self._handed = 0              # the highest `n` handed out in an answer
        self._when_gathered = []      # told once, at the receipt of the last line
        self._lock = threading.Lock()
        self.process = process or "p" + secrets.token_hex(4)

    def __call__(self, entry):
        with self._lock:
            self._last += 1
            line = {"n": self._last, "time": rfc3339_ms(self._clock()), "component": COMPONENT}
            line.update((key, value) for key, value in entry.items() if key not in _STAMPS)
            line = _DECODE(_ENCODE(line))
            self._lines.append(line)
            self._sink(line)          # in the lock, so stderr has the lines in their order

    def read(self, after, limit=LOG_ANSWER_LINES):
        """{process, lines, dropped, more}: the lines numbered after `after`, oldest first, at
        most `limit`; how many of those were dropped from the buffer; whether more remain.
        Asking with `after` is the receipt of every line up to it, and tells when_gathered's
        callers once it reaches the last; but only when `after` is no greater than a line this
        process has handed out in an earlier answer. A larger `after` is another process's
        cursor (the front server's first asking of a new process carries the previous one's):
        it receives nothing, since no line past what was handed out can have been gathered."""
        with self._lock:
            if after <= self._handed:
                self._received = max(self._received, after)
            oldest = self._lines[0]["n"] if self._lines else self._last + 1
            dropped = max(0, oldest - 1 - after)          # lines after `after` no longer kept
            skip = max(after + 1, oldest) - oldest
            lines = list(itertools.islice(self._lines, skip, skip + limit))
            more = bool(lines) and lines[-1]["n"] < self._last
            if lines:
                self._handed = max(self._handed, lines[-1]["n"])
            told = self._take_told()
        for tell in told:
            tell()
        return {"process": self.process, "lines": lines, "dropped": dropped, "more": more}

    def gathered(self):
        """Whether a receipt has reached the last line written (contracts/slice-http-interface.md,
        "Gathered before it exits")."""
        with self._lock:
            return self._received >= self._last

    def received(self):
        """The highest line a receipt has reached; 0 for none."""
        with self._lock:
            return self._received

    def last_line(self):
        """The number of the last line written; 0 for none."""
        with self._lock:
            return self._last

    def when_gathered(self, tell):
        """Call `tell()` once, as soon as a receipt reaches the last line written; at once when
        one already has."""
        with self._lock:
            self._when_gathered.append(tell)
            told = self._take_told()
        for each in told:
            each()

    def _take_told(self):
        """Under the lock: the callers to tell now, removed, when every line is received."""
        if self._received < self._last:
            return []
        told, self._when_gathered = self._when_gathered, []
        return told
