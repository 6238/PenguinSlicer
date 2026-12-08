"""Everything the connector says, through one object (README-details.md, "The connector's
screen while it runs").

The screen is for the person who started the connector and says only what that person needs:
`say` writes a line on the screen, beginning with the date and the time on that computer's
clock, and the same line in the log file. Everything else goes through `note`: a line in the
log file, and a telemetry report, so that what the log file holds can be read from the server
without asking anyone for the file. A note's kind is the report's event when connector
telemetry has one of that name; otherwise the report is the event `note`, carrying the kind
and the note's fields. The line's text never travels: it may name a file or a folder of that
computer, which no report holds.

A condition that lasts (the server not answering, the printer not answering) is one line
when it begins and one when it ends, however many tries come between: `lasting`.

This is the connector's own screen, so it could not be the relay's: the server sends the
connector data, and what that computer shows is decided here.
"""

import threading
import time
import traceback

from penguin_delivery_connector import telemetry as telemetry_module

#: The mark in a lasting condition's first line replaced by the time of day it began.
SINCE = '{since}'
#: What replaces a secret added for the run (`add_secret`) in a line.
SECRET_MARK = '[access code]'


def stamp(seconds):
    """The date and the time on that computer's clock, as each screen line begins:
    `2026-12-04 20:51:07`."""
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(seconds))


def time_of_day(seconds):
    """`8:51 pm`: the time of day a condition began, as a person says it."""
    moment = time.localtime(seconds)
    hour = moment.tm_hour % 12 or 12
    return f"{hour}:{moment.tm_min:02d} {'am' if moment.tm_hour < 12 else 'pm'}"


def _count(number, unit):
    return f"{number} {unit}{'' if number == 1 else 's'}"


def after(seconds):
    """How long a condition lasted, as its last line says it: `after 40 seconds`, `after 12
    minutes`, `after 2 hours 5 minutes`."""
    whole = max(0, int(seconds))
    if whole < 60:
        return f"after {_count(whole, 'second')}"
    minutes = whole // 60
    if minutes < 60:
        return f"after {_count(minutes, 'minute')}"
    hours, minutes = divmod(minutes, 60)
    return f"after {_count(hours, 'hour')}" + (f" {_count(minutes, 'minute')}" if minutes
                                               else '')


class Lasting:
    """A condition that lasts: `begin` says its first line the first time only, `end` says
    its last line, with how long it lasted, only when it had begun."""

    def __init__(self, telling, key, began, ended):
        self.telling = telling
        self.key = key
        self.began = began
        self.ended = ended
        self.since = None
        self._lock = threading.Lock()

    @property
    def active(self):
        return self.since is not None

    def begin(self):
        """True when this call began it (and said its line)."""
        with self._lock:
            if self.since is not None:
                return False
            self.since = self.telling.wall()
            since = self.since
        self.telling.say(self.began.replace(SINCE, time_of_day(since)))
        return True

    def end(self):
        """The seconds it lasted when this call ended it (and said its line), else None."""
        with self._lock:
            if self.since is None:
                return None
            lasted = max(0.0, self.telling.wall() - self.since)
            self.since = None
        self.telling.say(self.ended(lasted))
        return lasted


class Telling:
    """`screen(line)` shows one line to the person (None: no screen); `log_file` has
    `write(text)`, which dates the line itself (log_file.LogFile; None: no log file);
    `telemetry` is connector telemetry (None notes no report, which only a test, or the time
    before the settings are read, may have); `wall` is that computer's clock."""

    #: How long a condition lasted, in words (for the lines of `lasting`).
    after = staticmethod(after)

    def __init__(self, screen, log_file, telemetry, wall):
        self.screen = screen
        self.log_file = log_file
        self.telemetry = telemetry
        self.wall = wall
        self._lastings = {}
        self._lock = threading.Lock()
        self._secrets = ()

    # -- the two writers ---------------------------------------------------------------------

    def _show(self, line):
        if self.screen is None:
            return
        try:
            self.screen(line)
        except Exception:                   # noqa: BLE001  (a screen gone never stops the work)
            pass

    def _write(self, text):
        if self.log_file is None:
            return
        try:
            self.log_file.write(text)
        except Exception:                   # noqa: BLE001  (a log file never stops the work)
            pass

    # -- what is said ------------------------------------------------------------------------

    def add_secret(self, value):
        """A secret no line of the screen or the log file may hold, for the whole run: an
        access code a connection change brought, before any try of it. Each is replaced by
        `[access code]`, the mark the printer's messages carry in its place."""
        if isinstance(value, str) and len(value) >= 4 and value not in self._secrets:
            self._secrets = (*self._secrets, value)

    def _clean(self, text):
        for secret in self._secrets:
            if secret in text:
                text = text.replace(secret, SECRET_MARK)
        return text

    def say(self, text):
        """A dated line on the screen, and the same line in the log file."""
        text = self._clean(str(text))
        self._show(f'{stamp(self.wall())} {text}')
        self._write(text)

    def note(self, kind, text, /, **fields):
        """A line in the log file, and its report: the event `kind` with `fields` when
        connector telemetry has that event, else the event `note` with `kind` and the
        fields. The text never travels. (`kind` and `text` are positional only: the `error`
        event has a field named `kind`.)"""
        self._write(self._clean(str(text)))
        telemetry = self.telemetry
        if telemetry is None:
            return
        if kind in telemetry_module.EVENTS and kind != telemetry_module.NOTE:
            telemetry.note(kind, **fields)
        else:
            telemetry.note(telemetry_module.NOTE, **{**fields, 'kind': kind})

    def note_error(self, doing, error, *, delivery=None, said=None):
        """An exception caught: its whole traceback in the log file only, after `said` (else
        what the connector was doing), and the `error` report, which names its kind, its
        message and the connector's frames."""
        try:
            text = ''.join(traceback.format_exception(type(error), error,
                                                      error.__traceback__))
        except Exception:                   # noqa: BLE001
            text = repr(error)
        self.note(telemetry_module.ERROR, f'{said or doing}: {text}',
                  **telemetry_module.error_fields(doing, error, delivery=delivery))

    def lasting(self, key, began, ended):
        """The condition named `key`: the same object for the same key. `began` is its first
        line (SINCE in it becomes the time of day it began); `ended(seconds)` its last."""
        with self._lock:
            lasting = self._lastings.get(key)
            if lasting is None:
                lasting = self._lastings[key] = Lasting(self, key, began, ended)
            return lasting
