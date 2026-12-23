"""A print started, and how it ended: what the main loop sees of a print on the printer
(README-details.md, "The connector's screen while it runs").

The run loop hands every picture it takes of the printer to `PrintSighting.sees`. A watch
begins when a whole, fresh picture shows a print going or waiting for a person, and none was
watched or the print's name changed. It ends when a whole, fresh picture shows the print
finished or ended at the printer, and breaks on a picture that is not whole or not fresh (a
reconnection makes those), a state neither going nor waiting, or another name.

For a print this connector sent (its name carries a delivery job's id, as the connector
writes it on the printer) the screen says "The print started." and one of "The print
finished.", "The print ended at the printer." and "The printer connector lost sight of the
print." The connector knows only the class of the ending; the relay's sentence for it is not
available here. Every watch, ours or not, is a line of the log file and a note.

Why this is the connector's and not the relay's: the screen's line must be said while the
server cannot be reached, and the print stop's rule needs the same watch on the connector's
side. (The watch for the printer's silence is telemetry.PrinterWatch, another thing.)
"""

import dataclasses
import secrets
import threading

from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector.real_time import RealTime

#: The states of a print going on, or waiting for a person: a watch begins and goes on.
_WATCHED = (printer_module.RUNNING, printer_module.PAUSED)
#: The screen's lines.
STARTED = 'The print started.'
FINISHED = 'The print finished.'
ENDED_AT_THE_PRINTER = 'The print ended at the printer.'
LOST_SIGHT = 'The printer connector lost sight of the print.'
#: How a watch ended, by the state that ended it: the words of its note and its screen line.
_ENDINGS = {printer_module.FINISHED: ('finished', FINISHED),
            printer_module.ERROR: ('ended_at_the_printer', ENDED_AT_THE_PRINTER)}
#: A look at the printer is what is known now for this long. The main loop looks far oftener
#: than this: only a sleep of the computer, or a loop that hangs, passes it.
SIGHT_SECONDS = 15.0
#: A watch whose last look is longer ago than this is broken: the print seen now may be
#: another of the same name. Far above the time a request to the relay can keep the loop.
WATCH_GAP_SECONDS = 120.0
#: The most delivery jobs `started_by_us` remembers.
STARTED_KEPT = 50


@dataclasses.dataclass(frozen=True)
class Watch:
    """One unbroken watch of a print: its name on the printer, when it began on the run
    loop's clock, and whether this connector sent it. `id` is new for each unbroken watch
    ("w" and 16 hexadecimal digits), so the same file printed again is another watch; `job`
    is the delivery job's id its name carries, or None."""
    name: str
    began: float
    ours: bool
    id: str = dataclasses.field(default='', compare=False)
    job: str | None = dataclasses.field(default=None, compare=False)


def new_watch_id():
    return 'w' + secrets.token_hex(8)


def _name(snapshot):
    return str(snapshot.get('file') or snapshot.get('job_name') or '')


def is_ours(name):
    """A print this connector sent: its name carries a delivery job's id."""
    return bool(name) and printer_module.strip_job_suffix(name) != name


class PrintSighting:
    def __init__(self, telling, clock, real_time=None):
        self.telling = telling
        self.clock = clock
        self.real_time = real_time or RealTime(clock)
        self.current = None
        self._lock = threading.Lock()
        #: Whether the last picture was whole and fresh, and when it was taken.
        self.whole = False
        self.fresh = False
        self._seen_at = None
        #: The delivery jobs this process sent the start command of, not yet seen printing.
        self._started = set()
        #: {delivery job id: watch id}: the first watch that showed a job this process
        #: started. In memory only: a restarted connector has none.
        self.started_by_us = {}

    def watching_ours(self):
        current = self.current
        return current is not None and current.ours

    def started(self, job_id):
        """This process sent the start command of `job_id`."""
        with self._lock:
            self._started.add(job_id)

    def watching(self):
        """The sync body's `watching`: `{"id", "job"}` of the current watch, or None when
        no print is going or waiting, or what is known is not whole and fresh."""
        with self._lock:
            current = self.current
            if current is None or not (self.whole and self.fresh):
                return None
            return {'id': current.id, 'job': current.job}

    def state(self):
        """(the current watch, whole, fresh, started_by_us), read together. A look more than
        SIGHT_SECONDS ago is not fresh: the computer slept since, and another print may be
        going."""
        with self._lock:
            fresh = self.fresh and self.real_time.since(self._seen_at) <= SIGHT_SECONDS
            return self.current, self.whole, fresh, dict(self.started_by_us)

    def sees(self, snapshot, whole, fresh):
        """One picture of the printer, whole or not, fresh or not."""
        with self._lock:
            self.whole, self.fresh = bool(whole), bool(fresh)
            if (self.current is not None
                    and self.real_time.since(self._seen_at) > WATCH_GAP_SECONDS):
                self._end(self.current, 'lost_sight', LOST_SIGHT)
            self._seen_at = self.real_time.now()
            self._sees(snapshot, whole, fresh)

    def _sees(self, snapshot, whole, fresh):
        state = snapshot.get('state')
        name = _name(snapshot)
        current = self.current
        if not (whole and fresh):
            if current is not None:
                self._end(current, 'lost_sight', LOST_SIGHT)
            return
        if current is not None and name == current.name and state in _ENDINGS:
            how, line = _ENDINGS[state]
            self._end(current, how, line)
            return
        if current is not None and (state not in _WATCHED or name != current.name):
            self._end(current, 'lost_sight', LOST_SIGHT)
            current = None
        if current is None and state in _WATCHED and name:
            job = printer_module.job_in_name(name)
            self._begin(Watch(name, self.clock(), is_ours(name), new_watch_id(), job), state)

    def _begin(self, watch, state):
        self.current = watch
        if watch.job is not None and watch.job in self._started:
            self._started.discard(watch.job)
            self.started_by_us[watch.job] = watch.id
            while len(self.started_by_us) > STARTED_KEPT:
                del self.started_by_us[next(iter(self.started_by_us))]
        self.telling.note('print_watch_began', f'the printer shows {watch.name} {state}',
                          ours=watch.ours, printer_state=state)
        if watch.ours:
            self.telling.say(STARTED)

    def _end(self, watch, how, line):
        self.current = None
        lasted = round(self.clock() - watch.began, 1)
        self.telling.note('print_watch_ended', f'the watch of {watch.name} ended: {how}, '
                          f'after {lasted} s', ours=watch.ours, how=how, watched_s=lasted)
        if watch.ours:
            self.telling.say(line)
