"""How much real time went by, the computer's sleep included.

The connector measures its waits on `time.monotonic`, which stands still while a computer that
runs Linux or macOS sleeps and goes on in Windows. A report, the gate's yes or a warning answer
from before a sleep would then read as seconds old on waking. What a command to the printer rests
on is therefore aged by `RealTime`, which takes the longest that any of three clocks shows:

- the connector's own clock;
- `counts_sleep()`, the system's clock that goes on in a sleep: CLOCK_BOOTTIME on Linux and
  CLOCK_MONOTONIC on macOS, by their documentation. Windows needs none: its monotonic clock,
  the performance counter or the tick count, goes on by itself;
- the wall clock, once it is more than WALL_STEP_S ahead of the connector's own. A time
  server's small correction is no time that went by, and a wall clock put back hides nothing the
  other two show.

So a clock that is wrong can only make things look older than they are."""

import sys
import time

#: The wall clock moving at most this much further than the connector's own clock is a
#: correction, not a sleep.
WALL_STEP_S = 5.0


def counts_sleep():
    """The system's clock that goes on while the computer sleeps, or None where there is none
    but `time.monotonic`."""
    name = {'linux': 'CLOCK_BOOTTIME', 'darwin': 'CLOCK_MONOTONIC'}.get(sys.platform)
    which = getattr(time, name, None) if name is not None else None
    return None if which is None else lambda: time.clock_gettime(which)


class RealTime:
    """`clock` is the connector's own; `wall` and `counting` (`counts_sleep()`) may be None."""

    def __init__(self, clock, wall=None, counting=None):
        self._clocks = (clock, counting or clock, wall or clock)

    def now(self):
        """This moment, for `since` alone."""
        return tuple(clock() for clock in self._clocks)

    def since(self, moment):
        """The seconds since `moment`, never fewer than went by on the connector's own clock."""
        own, counting, wall = (now - then for now, then in zip(self.now(), moment))
        return max(own, counting, wall if wall - own > WALL_STEP_S else own)
