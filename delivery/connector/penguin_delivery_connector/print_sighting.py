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
import threading

from penguin_delivery_connector import printer as printer_module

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


@dataclasses.dataclass(frozen=True)
class Watch:
    """One unbroken watch of a print: its name on the printer, when it began on the run
    loop's clock, and whether this connector sent it."""
    name: str
    began: float
    ours: bool


def _name(snapshot):
    return str(snapshot.get('file') or snapshot.get('job_name') or '')


def is_ours(name):
    """A print this connector sent: its name carries a delivery job's id."""
    return bool(name) and printer_module.strip_job_suffix(name) != name


class PrintSighting:
    def __init__(self, telling, clock):
        self.telling = telling
        self.clock = clock
        self.current = None
        self._lock = threading.Lock()

    def watching_ours(self):
        current = self.current
        return current is not None and current.ours

    def sees(self, snapshot, whole, fresh):
        """One picture of the printer, whole or not, fresh or not."""
        with self._lock:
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
            self._begin(Watch(name, self.clock(), is_ours(name)), state)

    def _begin(self, watch, state):
        self.current = watch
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
