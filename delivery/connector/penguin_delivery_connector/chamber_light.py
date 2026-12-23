"""The chamber lights of one printer, turned on for a camera picture and put back
(docs/specs/2026-12-22-printer-camera-design.md, "The light").

Only a light the printer reports `off` is turned on, and the lights turned on are **owed**: the
debt is written to a note beside the settings before the first command goes, and ends when the
printer reports them off again. A debt that could not be paid (the printer out of reach, this
program killed) is paid later: `put_back` again, or at the next start from the note. It is
given up, the light left as it is, once it is older than OWED_S or was tried TRIES times: by then
someone may have turned the light on for themselves (`gave_up`).

SEEN at the H2S: the report's `lights_report`, a list of `{"node", "mode"}` that names both
lights; and, in the calibration run of Wed 2026-12-23, the command's form (`light_message`) for
both lights, the report following it after 1.4 s (off) and 2.4 s (on), within LIGHT_ON_S.
BELIEVED: every other model. The simulated printer takes the same command: change the two together.
"""

import json
import os
import re
import time

LIGHTS = ('chamber_light', 'chamber_light2')
ON, OFF = 'on', 'off'
#: How long the printer is given to report a light on, then how long the camera is given to
#: get used to it; how long to report it off again, how often to look, and how often to say it
#: again.
LIGHT_ON_S = 4.0
SETTLE_S = 1.0
LIGHT_OFF_S = 10.0
LOOK_S = 0.25
#: How long after the light was turned on it may still be put back, and the most tries.
OWED_S = 300.0
TRIES = 8
AGAIN_S = 3.0

#: The contract's words for the light of a picture.
AS_IT_WAS, TURNED_ON, STAYED_OFF = 'as_it_was', 'turned_on', 'off'

_NOTE = re.compile(r'light-(p[0-9a-f]{16})\.json')


def light_message(light, mode, sequence):
    """The command that switches one chamber light."""
    return {'system': {'sequence_id': str(sequence), 'command': 'ledctrl', 'led_node': light,
                       'led_mode': mode, 'led_on_time': 500, 'led_off_time': 500,
                       'loop_times': 0, 'interval_time': 0}}


def reported(report):
    """The lights of a printer's report, by name: `on`, `off` or another word."""
    lights = report.get('lights_report') if isinstance(report, dict) else None
    return {light['node']: light.get('mode') for light in lights
            if isinstance(light, dict) and isinstance(light.get('node'), str)} \
        if isinstance(lights, list) else {}


def owed_notes(home):
    """The ids of the printers with a note in `home`: lights an earlier run left on."""
    try:
        names = os.listdir(home)
    except OSError:
        return []
    return [found[1] for found in map(_NOTE.fullmatch, names) if found]


class ChamberLight:
    """`link` gives `current_report()` and `switch_light(light, mode)`; `clock` and
    `pause(seconds)` are the caller's. `wall` is the time of day, which a note needs to be read
    by a later run."""

    def __init__(self, link, home, printer, *, clock, pause, wall=time.time):
        self.link, self.clock, self.pause, self.wall = link, clock, pause, wall
        self._note = os.path.join(home, f'light-{printer}.json') if home else None
        self._tries = 0
        #: When the lights owed were last turned on, on `wall`.
        self._at = 0.0
        self.owed = self._read_note()

    def _read_note(self):
        """The lights of the note. One with no time is taken as too old to be paid."""
        try:
            with open(self._note, encoding='utf-8') as handle:
                note = json.loads(handle.read(4096))
            lights = [light for light in LIGHTS if light in note['turned_on']]
        except (OSError, TypeError, ValueError, KeyError):
            return []
        at = note.get('at')
        self._at = float(at) if type(at) in (int, float) else 0.0
        return lights

    def _write_note(self):
        """The debt in the note, or no note without one. False when it could not be written."""
        if self._note is None:
            return True
        try:
            if not self.owed:
                os.unlink(self._note)
                return True
            with open(f'{self._note}.tmp', 'w', encoding='utf-8') as handle:
                json.dump({'turned_on': self.owed, 'at': self._at}, handle)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(f'{self._note}.tmp', self._note)
        except FileNotFoundError:
            return not self.owed
        except OSError:
            return False
        return True

    def forget(self):
        """The printer is no longer this printer connector's: its debt goes with it."""
        self.owed = []
        self._write_note()

    def turn_on(self):
        """Turns on each chamber light reported off and waits until the printer reports it on.
        Returns the contract's word for the picture's light."""
        shown = reported(self.link.current_report())
        dark = [light for light in LIGHTS if shown.get(light) == OFF]
        if not dark:
            return TURNED_ON if self.owed else AS_IT_WAS
        before, self.owed = self.owed, [x for x in LIGHTS if x in self.owed or x in dark]
        self._at, self._tries = self.wall(), 0
        if not self._write_note():
            # With no note a light left on would stay on for good: it is not touched.
            self.owed = before
            return STAYED_OFF
        if not self._switched(dark, ON, LIGHT_ON_S):
            return STAYED_OFF
        self.pause(SETTLE_S)
        return TURNED_ON

    def begin_to_put_back(self):
        """Says once that the lights owed go off, without waiting: the picture is sent
        meanwhile, and `put_back` sees to the rest."""
        for light in self.owed:
            self.link.switch_light(light, OFF)

    def gave_up(self):
        """Whether the debt was too old, or tried too often, and is now dropped. A time of day
        set back since makes it too old as well."""
        if not self.owed or (0 <= self.wall() - self._at < OWED_S and self._tries < TRIES):
            return False
        self.forget()
        return True

    def put_back(self):
        """Turns off the lights owed and waits until the printer reports them off. True when
        nothing is owed any more; else the debt stays, here and in the note."""
        self._tries += 1
        if self.owed and self._switched(self.owed, OFF, LIGHT_OFF_S, at_least_once=True):
            self.owed = []
            self._write_note()
        return not self.owed

    def _switched(self, lights, mode, wait_s, at_least_once=False):
        """Sends the command until the report shows every light so. `at_least_once`: a report
        that already shows it may be older than the command that changed it, so the command
        goes first."""
        began, said_at, sent = self.clock(), None, set()
        while True:
            now, shown = self.clock(), reported(self.link.current_report())
            left = [x for x in lights if shown.get(x) != mode
                    or (at_least_once and x not in sent)]
            if not left:
                return True
            if now - began >= wait_s:
                return False
            if said_at is None or now - said_at >= AGAIN_S:
                said_at = now
                for light in left:
                    if self.link.switch_light(light, mode):
                        sent.add(light)
            self.pause(LOOK_S)
