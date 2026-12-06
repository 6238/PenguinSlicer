"""A limit on how fast one user may do something: at most a number of times in any minute
(README-details.md, "Parts" and "Submitting a plate configuration").

The window slides: each use is remembered for sixty seconds on the front server's clock, and
a use is refused while the user already has the limit's number of uses within the last
sixty seconds. A refused use is not counted. The answer to a refusal is the whole seconds
until the oldest counted use leaves the window, at least 1, for the `Retry-After` header.
The uses are held in memory only, so a restart of the front server forgets them; the limit
protects the slice service from one user, and a restart is rare beside a minute.
"""

import ipaddress
import math
import threading
from collections import deque

WINDOW_S = 60
#: The prefix an IPv6 client is counted by: one machine is commonly given a whole /64, so
#: counted by its full address it would have as many allowances as it liked (the security
#: review's F9).
IPV6_PREFIX = 64


def address_key(address):
    """What a limit counted by the client's address counts: an IPv4 address (or one mapped
    into IPv6) as it is, an IPv6 address by its /64, anything else unchanged."""
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return address
    if parsed.version == 6 and parsed.ipv4_mapped is not None:
        return str(parsed.ipv4_mapped)
    if parsed.version == 6:
        return str(ipaddress.ip_network(f"{parsed}/{IPV6_PREFIX}", strict=False))
    return str(parsed)


class RateLimit:
    """At most `per_minute` uses by one key in any `window_s` (sixty seconds unless given:
    from phase 4 the page's lines are counted over an hour)."""

    def __init__(self, clock, per_minute, window_s=WINDOW_S):
        self._clock = clock
        self._per_minute = per_minute
        self._window_s = window_s
        self._uses = {}
        self._lock = threading.Lock()

    def take(self, user_key):
        """Count one use by `user_key` and give None; or, past the limit, count nothing and
        give the whole seconds until a use is allowed again."""
        now = self._clock.now()
        with self._lock:
            self._forget(now)
            uses = self._uses.setdefault(user_key, deque())
            if len(uses) >= self._per_minute:
                return max(1, math.ceil(uses[0] + self._window_s - now))
            uses.append(now)
            return None

    def give_back(self, user_key):
        """Forget the latest use counted for `user_key`: a use another limit then refused
        (the page's reports, counted for the page and for the user) is not counted."""
        with self._lock:
            uses = self._uses.get(user_key)
            if uses:
                uses.pop()
                if not uses:
                    del self._uses[user_key]

    def _forget(self, now):
        for user_key in list(self._uses):
            uses = self._uses[user_key]
            while uses and uses[0] + self._window_s <= now:
                uses.popleft()
            if not uses:
                del self._uses[user_key]

    def users(self):
        """How many users have a use counted within the window (for the tests)."""
        with self._lock:
            return len(self._uses)
