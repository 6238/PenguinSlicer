"""A print stop, the connector's side (contracts/connector-relay.md, "A print stop, to the
connector"; README-details.md, "The print stop").

The relay gives a print stop as data at each sync, `{"id", "watch", "job"}`, until the print
ends, the print stop lapses or the printer is found not to have stopped. The connector sends
the printer its one stop message (PrinterLink.stop) at most once for each print stop, and only
when its own rule (`may_stop`) holds from what it sees of the printer itself: the relay cannot
see whether the connector's watch of the printer broke, so the rule that a stop never reaches a
print it was not meant for is the connector's.

Every sync names in `print_stops_sent` the id of the print stop the relay gave in its last
answer, when that id was published here: a sync lost to a deploy, a restart of the relay or the
network loses nothing. Nothing is kept on disk; a restarted connector has no `Acted` and says
nothing, and the relay lapses the print stop at its minute.
"""

import collections
import re
import threading

#: The contract's forms of the ids.
STOP_ID_RE = re.compile(r's[0-9a-f]{16}')
WATCH_ID_RE = re.compile(r'w[0-9a-f]{16}')
JOB_ID_RE = re.compile(r'j[0-9a-f]{7,8}')
#: The keys of a print stop, exactly.
KEYS = frozenset({'id', 'watch', 'job'})
#: The most print stops `Acted` remembers.
ACTED_KEPT = 50


def read(value):
    """A sync answer's `print_stop` as `(stop, dropped)`: the print stop when it has the
    contract's form (exactly three keys, each id of its form), else None; `dropped` is True
    when the key held something that was not null and not of that form."""
    if value is None:
        return None, False
    if not isinstance(value, dict) or set(value) != KEYS:
        return None, True
    stop_id, watch, job = value['id'], value['watch'], value['job']
    if not (isinstance(stop_id, str) and STOP_ID_RE.fullmatch(stop_id)):
        return None, True
    if watch is not None and not (isinstance(watch, str) and WATCH_ID_RE.fullmatch(watch)):
        return None, True
    if job is not None and not (isinstance(job, str) and JOB_ID_RE.fullmatch(job)):
        return None, True
    return {'id': stop_id, 'watch': watch, 'job': job}, False


def may_stop(stop, watch, whole, fresh, acted, started_by_us):
    """The rule, in one place: may the stop message be sent now for this print stop?

    Only when it has not been acted on; what is known of the printer is whole and fresh;
    a watch is current (its print going or waiting, which is when a watch stands); and
    either the print stop names that watch, or it names no watch and this process started
    the print stop's delivery job under that watch."""
    if stop is None or stop['id'] in acted:
        return False
    if not (whole and fresh) or watch is None:
        return False
    if stop['watch'] is not None:
        return stop['watch'] == watch.id
    return stop['job'] is not None and started_by_us.get(stop['job']) == watch.id


def why_held(stop, watch, whole, fresh, started_by_us):
    """A word for why `may_stop` held a print stop back (`print_stop_held`'s `why`)."""
    if not (whole and fresh):
        return 'not_known'
    if watch is None:
        return 'no_print'
    if stop['watch'] is not None:
        return 'another_watch'
    if stop['job'] is None or stop['job'] not in started_by_us:
        return 'not_started_here'
    return 'another_watch'


class Acted:
    """The print stops this process acted on, the last ACTED_KEPT, each with whether its
    stop message was published."""

    def __init__(self):
        self._lock = threading.Lock()
        self._acted = collections.OrderedDict()
        #: The print stop the relay gave in its last answer, or None.
        self.last_given = None

    def __contains__(self, stop_id):
        with self._lock:
            return stop_id in self._acted

    def claim(self, stop_id):
        """Take the print stop for acting on, in one step: False when it was already taken
        (by this thread or another), else it is recorded as not yet published and True.
        The loop's sync and the held sync may both be given it at once."""
        with self._lock:
            if stop_id in self._acted:
                return False
            self._acted[stop_id] = False
            while len(self._acted) > ACTED_KEPT:
                self._acted.popitem(last=False)
            return True

    def add(self, stop_id, published):
        with self._lock:
            self._acted[stop_id] = bool(published)
            while len(self._acted) > ACTED_KEPT:
                self._acted.popitem(last=False)

    def sent_ids(self):
        """The sync body's `print_stops_sent`: the id the relay last gave, when its message
        was published here; else empty."""
        with self._lock:
            given = self.last_given
            return [given] if given is not None and self._acted.get(given) else []
