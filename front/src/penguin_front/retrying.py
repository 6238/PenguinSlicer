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
