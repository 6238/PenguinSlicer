"""The retry policy's figures, the one place the connector holds them (the design of Sun
2026-12-06, "Retrying: one policy").

A **retry** is a request made again because it failed. After each failure the wait before the
next attempt is the one before it times RATIO, from FIRST_WAIT_S, up to CEILING_S, each wait
spread by up to SPREAD of itself either way at random: 1, 1.414, 2, 2.83, 4, 5.66, 8, 11.3,
16, 22.6, 32, 45.3, then 60 s for as long as the request keeps failing. One failing request so
makes at most MOST_ATTEMPTS_A_MINUTE attempts in any 60 s (ten, with the shortest draws).

Every retry of the connector waits by these: its requests of the relay (the sync, the pairing
offer, the acknowledgements), its telemetry, the download of a sliced file, the upload to the
printer and the start gate. A poll of a healthy thing (a tick, a sync on its rhythm, the
pairing offer every six seconds) is not a retry and does not wait by them. `run
--retry-seconds` gives the first wait of the run loop's retries in place of FIRST_WAIT_S, for
the suites, which wait on no real time; the ratio and the ceiling stay.
"""

import math

#: The wait after a request's first failure.
FIRST_WAIT_S = 1.0
#: Each wait is the one before it times this: the square root of two (1.414), so the waits
#: double every second failure.
RATIO = math.sqrt(2.0)
#: The longest wait; from there a retry is made every this many seconds.
CEILING_S = 60.0
#: Each wait is lengthened or shortened by up to this share of itself, at random, so that
#: connectors that lost the relay at the same moment do not return in step.
SPREAD = 0.1
#: The most attempts one failing request makes in any 60 s, whatever the draws.
MOST_ATTEMPTS_A_MINUTE = 12


def next_wait(wait):
    """The wait after the next failure, given the wait after this one."""
    return min(wait * RATIO, CEILING_S)


def spread(wait, draw):
    """`wait` spread by up to SPREAD either way: a draw of 0 shortens it by SPREAD, 0.5 leaves
    it as it is, 1 lengthens it by SPREAD. A draw outside 0 to 1 counts as the nearer end."""
    draw = max(0.0, min(1.0, draw))
    return wait * (1.0 + SPREAD * (2.0 * draw - 1.0))
