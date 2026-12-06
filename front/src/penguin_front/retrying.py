"""The one retry policy's figures, for the front server's loops that try again after a failure
(README-details.md, "Retrying"; docs/specs/2026-12-06-phase-4-after-first-use-design.md,
"Retrying: one policy").

After each failure the wait before the next attempt is the one before it times `RATIO`,
from `FIRST_WAIT_S`, up to `CEILING_S`, each spread by up to `SPREAD` of itself either way:
1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45, then 60 seconds for as long as the loop
runs. The three loops that use it (following a slice job, storing a sliced file, collecting
at start) are inside PenguinSlicer and go on until they succeed or the front server stops.
So one failing request makes at most `MOST_ATTEMPTS_A_MINUTE` attempts in any 60 seconds.

The spread is drawn from the module's `draw` (`random.random`), read at each wait, or from
the `draw` a `Waits` is given; the fast suite sets the module's to the middle (no spread), so
that a test moving the fake clock knows each wait.
"""

import random

draw = random.random

#: The first wait, in seconds.
FIRST_WAIT_S = 1.0
#: Each wait is the one before it times this.
RATIO = 1.414
#: The longest wait: from here a retry is made every 60 seconds.
CEILING_S = 60.0
#: Each wait is spread by up to this share of itself, either way.
SPREAD = 0.1
#: The most attempts one failing request makes in any 60 seconds.
MOST_ATTEMPTS_A_MINUTE = 12
#: A request that spends a call to Onshape is tried at most three times (the page counts
#: them, `ONSHAPE_TRIES` of its constants); the bill of materials of an assembly whose
#: definition Onshape cannot give is the one exception, tried this many times by the front
#: server within one pick, on the waits above, since it was seen to take long.
BOM_TRIES = 5


#: The loop guard's ceilings on calls to Onshape (`LoopGuard`, at `onshape.Onshape.ask`), as
#: (the most calls, in any so many seconds), against an allowance of 2,500 calls a year. Honest
#: peak: three first clicks at once cost about 21 calls. A user is held to 40 in 10 s and 120 in
#: 60 s, a page to 100 in 60 s. A tripped user stays refused `GUARD_USER_LATCH_S`; a tripped
#: page stays refused until it reloads (a reload is a new page id).
GUARD_ONSHAPE_PER_USER = ((40, 10), (120, 60))
GUARD_ONSHAPE_PER_PAGE = ((100, 60),)
GUARD_USER_LATCH_S = 600


class GuardCheck:
    """One answer of `LoopGuard.check`: `allowed`; `first`, True only for the call that
    tripped, so that the caller writes one line a trip; `count`, the calls in the window that
    tripped; `until`, the moment the trip ends (None while it lasts for good)."""

    __slots__ = ("allowed", "first", "count", "until")

    def __init__(self, allowed, first=False, count=0, until=None):
        self.allowed, self.first, self.count, self.until = allowed, first, count, until


class LoopGuard:
    """A fail-safe against a loop higher up: `check(key)` counts one call of `key` against each
    of `limits`, (the most calls, in any so many seconds); the call past one trips the key,
    which stays refused, unmade and uncounted, for `latch_s` (None: for as long as the front
    server runs). At most `MAX_KEYS` keys are kept, the quietest dropped first."""

    MAX_KEYS = 10_000

    def __init__(self, clock, limits, latch_s=None):
        import threading

        self._clock = clock
        self._limits = tuple(limits)
        self._longest = max(window for _count, window in self._limits)
        self._latch_s = latch_s
        self._calls = {}
        self._tripped = {}
        self._lock = threading.Lock()

    def check(self, key):
        now = self._clock.now()
        with self._lock:
            if key in self._tripped:
                until = self._tripped[key]
                if until is None or now < until:
                    return GuardCheck(False, until=until)
                del self._tripped[key]
            calls = [t for t in self._calls.get(key, []) if t > now - self._longest]
            calls.append(now)
            self._calls[key] = calls
            for most, window in self._limits:
                count = sum(1 for t in calls if t > now - window)
                if count > most:
                    until = None if self._latch_s is None else now + self._latch_s
                    self._tripped[key] = until
                    self._calls.pop(key, None)
                    return GuardCheck(False, True, count, until)
            if len(self._calls) > self.MAX_KEYS:
                for old in sorted(self._calls, key=lambda k: self._calls[k][-1])[:self.MAX_KEYS // 2]:
                    self._calls.pop(old, None)
            if len(self._tripped) > self.MAX_KEYS:
                for old in list(self._tripped)[:self.MAX_KEYS // 2]:
                    self._tripped.pop(old, None)
            return GuardCheck(True, count=len(calls))


def unspread(n):
    """The `n`-th wait (from 0) before its spread."""
    wait = FIRST_WAIT_S
    for _ in range(n):
        wait = min(wait * RATIO, CEILING_S)
        if wait == CEILING_S:
            break
    return wait


class Waits:
    """The growing waits of one loop: `take` gives the next, `reset` starts again from the
    first (after a success)."""

    def __init__(self, draw=None):
        self._draw = draw
        self._n = 0

    def take(self):
        wait = unspread(self._n)
        self._n += 1
        drawn = (self._draw or globals()["draw"])()
        return round(wait * (1 + SPREAD * (2 * drawn - 1)), 3)

    def reset(self):
        self._n = 0
