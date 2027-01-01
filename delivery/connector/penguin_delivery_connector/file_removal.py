"""Printed files removed from the printer, the connector's side (README-details.md, "Printed
files removed from the printer").

The relay names the files to remove (the sync answer's `remove`): each a name the connector
itself gave it in an acknowledgement (`printer_file`), of a delivery job that has ended. The
connector removes one only at a free moment, by the rule `may_remove`, at most one a tick, and
names each it removed or found not on the printer in the sync body's `removed` for as long as
the relay still names it, so a sync lost to a deploy loses nothing. A removal the printer did
not confirm is tried again at a free moment after the retry policy's wait (retrying.py), each
file by itself. A file that its own job removed is named back without being asked about again.

Why the rule is the connector's: "a file is never removed while it prints" is one of the
three rules the design keeps in the connector. The relay chooses the names; the connector
checks for itself that removing is safe now, and that the name is one of its own, since only
it sees the printer this moment and only it wrote the name.
"""

import collections
import math
import re
import threading

from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector import retrying

#: How many of the files removed by their own jobs are remembered.
MOST_GONE = 50

#: The one form of a name the connector writes on the printer (`printer.suffixed_name`):
#: a plain name ending in the delivery job's id and `.gcode.3mf`.
_OWN_SUFFIX_RE = re.compile(r'-j[0-9a-f]{7,8}\.gcode\.3mf$')

#: The printer's main states in which no print is going or waiting. An unrecognised state
#: is not known to be free.
_FREE = (printer_module.IDLE, printer_module.FINISHED, printer_module.ERROR)

#: `file_removed`'s outcome for a name the connector refused, not being of its own form.
REFUSED_NAME = 'refused_name'

#: The note of a start that could not be read: it may name any file, so none is removed.
UNREADABLE_NOTE = object()


def own_name(name):
    """Is `name` exactly of the form the connector writes on the printer: a plain file name,
    safe on every system, with no folder, ending in `-j<the job's id>.gcode.3mf`? That is,
    the very name `_run_job` makes, `suffixed_name(safe_file_name(<name>), <job id>)`, for the
    name and the job's id it carries."""
    if not isinstance(name, str) or '/' in name or '\\' in name \
            or _OWN_SUFFIX_RE.search(name) is None:
        return False
    base, job_id = printer_module.strip_job_suffix(name), printer_module.job_in_name(name)
    return (job_id is not None and printer_module.safe_file_name(base) == base
            and printer_module.suffixed_name(base, job_id) == name)


def may_remove(name, snapshot, whole, fresh, hold, running_job, start_note):
    """May the connector remove `name`, a name the relay gave, now? Only when the name is of
    its own form; what it knows of the printer is whole and fresh; the printer's main state
    says no print is going or waiting; no start command is unsettled (`hold`); no delivery
    job runs in this process (`running_job`: the upload and the removal share the printer
    library's one file connection); and the note of a start (`start_note`, the name it
    holds, or UNREADABLE_NOTE) does not name it."""
    return (own_name(name) and whole is True and fresh is True
            and snapshot.get('state') in _FREE
            and hold is None and running_job is None
            and start_note is not UNREADABLE_NOTE and name != start_note)


class Named:
    """The names the relay's last sync answer gave to remove, and what became of each.

    Both the loop's sync and the held sync give answers, on their own threads; the removal
    itself is the main loop's. A name the relay no longer gives is forgotten."""

    def __init__(self):
        self._lock = threading.Lock()
        self._names = []
        #: Each name removed or found not on the printer, with that outcome.
        self._done = {}
        #: The names refused for their form, said once each while named.
        self._refused = set()
        #: The names tried and not confirmed: {name: (the wait after this failure before its
        #: spread, the moment before which it is not tried again)}.
        self._failed = {}
        #: The names their own jobs removed, which the relay may name only later.
        self._gone = collections.deque(maxlen=MOST_GONE)

    def given(self, names):
        """A sync answer's `remove`, as `relay_client` read it."""
        with self._lock:
            self._names = list(names)
            kept = set(self._names)
            self._done = {n: o for n, o in self._done.items() if n in kept}
            self._refused &= kept
            self._failed = {n: f for n, f in self._failed.items() if n in kept}

    def _is_gone(self, name):
        return name in self._done or name in self._gone

    def next_name(self, now):
        """The name to act on now, or None: first one not tried yet, then the one due the
        longest, so that one that cannot be removed keeps no other waiting."""
        with self._lock:
            due = {name: self._failed.get(name, (None, -math.inf))[1] for name in self._names
                   if not self._is_gone(name) and name not in self._refused}
            name = min(due, key=due.get, default=None)
            return name if name is not None and due[name] <= now else None

    def refuse(self, name):
        with self._lock:
            self._refused.add(name)

    def tried(self, name, outcome, now, first_wait, spread):
        """The printer's answer to the delete (`printer.REMOVED`, `NOT_ON_PRINTER` or
        `UNCONFIRMED`), come at `now`. One not confirmed waits by the retry policy, from
        `first_wait` on, each wait spread by `spread`."""
        with self._lock:
            if outcome in (printer_module.REMOVED, printer_module.NOT_ON_PRINTER):
                self._failed.pop(name, None)
                self._done[name] = outcome
            else:
                before = self._failed.get(name)
                wait = first_wait if before is None else retrying.next_wait(before[0])
                self._failed[name] = (wait, now + spread(wait))

    def own_file_removed(self, name, outcome):
        """A delivery job's own removal of its file was answered: one that is gone is told so
        once the relay names it, and never asked about again."""
        if outcome in (printer_module.REMOVED, printer_module.NOT_ON_PRINTER):
            with self._lock:
                self._gone.append(name)

    def removed(self):
        """The sync body's `removed`: each name still given that was removed or found not on
        the printer."""
        with self._lock:
            return [name for name in self._names if self._is_gone(name)]
