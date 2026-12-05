"""The relay's reading of the printer's report: every reader of it, as tables, in one module.

The connector passes on the printer's `print` object as it merged it from the printer's
messages (`printer_report` of a sync, contracts/connector-relay.md); this module reads it.
What each field means is believed from Orca's source, not yet seen from the H2S (the spec's
table "What is not yet seen from the H2S"), so each reader is a table that a calibration
from the log corrects as data: the stages, the waiting stages, the fields that carry an
error of the print, the levels of a health report that count, and the figures' fields.

A value or a form the tables do not know reads as not known, never as a guess, and one
`printer_report_unread` line goes to the log with its key path and the value cut to
UNREAD_VALUE_CHARS characters, at most once an hour for each path (`Unread`).

A connector of the previous version passes on no report; `fault_from_text` reads its one
`error` text as a code alone.
"""

import json
import re
import threading
from dataclasses import dataclass, field
from typing import Callable, Optional

from . import faults

#: The printer's stage (`stg_cur`): a stable name, and the words a user reads. Believed:
#: taken from the printer library's table of stages, which Orca's source agrees with.
STAGES: dict[int, tuple[str, str]] = {
    0: ('printing', 'Printing'),
    1: ('leveling_bed', 'Levelling the bed'),
    2: ('heating_bed', 'Heating the bed'),
    3: ('sweeping', 'Sweeping the axes'),
    4: ('changing_filament', 'Changing filament'),
    5: ('paused', 'Paused'),
    6: ('paused_filament_runout', 'Paused: the filament ran out'),
    7: ('heating_nozzle', 'Heating the nozzle'),
    8: ('calibrating_extrusion', 'Calibrating extrusion'),
    9: ('scanning_bed', 'Scanning the bed'),
    10: ('inspecting_first_layer', 'Inspecting the first layer'),
    11: ('identifying_plate', 'Checking the build plate'),
    12: ('calibrating_lidar', 'Calibrating the camera'),
    13: ('homing', 'Homing'),
    14: ('cleaning_nozzle', 'Cleaning the nozzle'),
    15: ('checking_temperature', 'Checking the nozzle temperature'),
    16: ('paused_by_user', 'Paused at the printer'),
    17: ('paused_cover_open', 'Paused: the front cover is open'),
    18: ('calibrating_lidar', 'Calibrating the camera'),
    19: ('calibrating_flow', 'Calibrating the flow'),
    20: ('paused_nozzle_temperature', 'Paused: nozzle temperature fault'),
    21: ('paused_bed_temperature', 'Paused: bed temperature fault'),
    22: ('unloading_filament', 'Unloading filament'),
    23: ('paused_skipped_step', 'Paused: a motor skipped steps'),
    24: ('loading_filament', 'Loading filament'),
    25: ('calibrating_motor_noise', 'Calibrating motor noise'),
    26: ('paused_ams_lost', 'Paused: the AMS was lost'),
    27: ('paused_fan', 'Paused: a fan is too slow'),
    28: ('paused_chamber_temperature', 'Paused: chamber temperature fault'),
    29: ('cooling_chamber', 'Cooling the chamber'),
    30: ('paused_by_gcode', 'Paused by the print file'),
    31: ('motor_noise_showoff', 'Testing the motors'),
    32: ('paused_nozzle_covered', 'Paused: filament is covering the nozzle'),
    33: ('paused_cutter', 'Paused: the filament cutter failed'),
    34: ('paused_first_layer', 'Paused: a first layer problem'),
    35: ('paused_nozzle_clog', 'Paused: the nozzle may be clogged'),
    255: ('idle', 'Idle'),
}
#: The stages in which the printer waits for a person.
WAITING_STAGES = frozenset({5, 6, 16, 17, 20, 21, 23, 26, 27, 28, 30, 32, 33, 34, 35})
#: The stages that are no step of a print, so never in a print's stages seen.
NOT_A_STEP = frozenset({255})
#: The stages in which the printer heats, for the printer object's `heating`.
HEATING_STAGES = frozenset({'heating_bed', 'heating_nozzle'})

#: The printer's main states (`gcode_state`) the relay knows, and the one that is a pause.
#: The connector decides from the main state whether a print is going; the relay reads it
#: only for the wait.
MAIN_STATES = frozenset({'IDLE', 'PREPARE', 'SLICING', 'RUNNING', 'PAUSE', 'FINISH',
                         'FAILED'})
PAUSED_MAIN_STATES = frozenset({'PAUSE'})

#: The fields looked up as an error of the print, in order; the first set is the one. One
#: place, so that the log can correct it.
FAULT_FIELDS = ('print_error',)
#: The levels of a health report that make a fault serious (1 fatal, 2 serious): the one
#: table that says which levels count.
SERIOUS_LEVELS = frozenset({1, 2})

#: The figures: the reading's name, the report's key, and the largest value taken (the
#: least is 0). Believed: Orca reads each as an integer.
FIGURES = (
    ('percent', 'mc_percent', 100),
    ('layer', 'layer_num', 10 ** 6),
    ('total_layers', 'total_layer_num', 10 ** 6),
    ('remaining_min', 'mc_remaining_time', 10 ** 6),
)
#: The report's key that names the print, and the most characters of it kept.
NAME_FIELD = 'subtask_name'
MAX_NAME_CHARS = 200

#: The most characters of a value an unread line carries, and how often a path is logged.
UNREAD_VALUE_CHARS = 60
UNREAD_EVERY_S = 60 * 60


@dataclass(frozen=True)
class Fault:
    """A fault of the printer: its key in the fault tables, `print_error` or `health`, the
    key as a person reads it, the printer's own sentence (None when no table holds one) and,
    for a health report, its level."""
    key: str
    kind: str
    code_shown: str
    message: Optional[str]
    level: Optional[int] = None

    def as_object(self):
        """The contract's `printer_fault`."""
        return {'code': self.code_shown, 'message': self.message, 'kind': self.kind}


@dataclass(frozen=True)
class Reading:
    """What the relay reads of one printer's report. Every field is None when not known."""
    stage: Optional[tuple] = None
    stage_number: Optional[int] = None
    main: Optional[str] = None
    waiting: bool = False
    fault: Optional[Fault] = None
    serious: bool = False
    all_codes: tuple = ()
    percent: Optional[int] = None
    layer: Optional[int] = None
    total_layers: Optional[int] = None
    remaining_min: Optional[int] = None
    name: Optional[str] = None


NOTHING = Reading()


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def read(printer_report, serial, log: Callable[[str, object], None]) -> Reading:
    """The reading of one printer's report. `serial` names the model's fault table; `log`
    takes (key path, value) for each value or form not known."""
    if printer_report is None:
        return NOTHING
    if not isinstance(printer_report, dict):
        log('print', printer_report)
        return NOTHING
    values = {}
    main = printer_report.get('gcode_state')
    if main is not None and not (isinstance(main, str) and main in MAIN_STATES):
        log('print.gcode_state', main)
        main = None
    stage = number = None
    raw = printer_report.get('stg_cur')
    if raw is not None:
        if _int(raw) and raw in STAGES:
            stage, number = STAGES[raw], raw
        else:
            log('print.stg_cur', raw)
    for name, key, largest in FIGURES:
        value = printer_report.get(key)
        if value is None:
            continue
        if _int(value) and 0 <= value <= largest:
            values[name] = value
        else:
            log(f'print.{key}', value)
    if values.get('total_layers') == 0:
        values['total_layers'] = None              # no count yet
    fault, serious, codes = _faults(printer_report, serial, log)
    name = printer_report.get(NAME_FIELD)
    return Reading(
        stage=stage, stage_number=number, main=main,
        waiting=main in PAUSED_MAIN_STATES or number in WAITING_STAGES,
        fault=fault, serious=serious, all_codes=codes,
        name=name[:MAX_NAME_CHARS] if isinstance(name, str) and name else None, **values)


def _faults(report, serial, log):
    """(the fault given, serious, every code shown): the error of the print when set, else
    the most serious health report."""
    codes = []
    given = None
    serious = False
    for key_name in FAULT_FIELDS:
        value = report.get(key_name)
        if value is None:
            continue
        key = faults.print_error_key(value)
        if key is None:
            if value != 0:
                log(f'print.{key_name}', value)
            continue
        codes.append(faults.shown(key))
        if given is None:
            given = Fault(key, 'print_error', faults.shown(key), faults.message(serial, key))
            serious = True
    entries = report.get('hms')
    if entries is not None and not isinstance(entries, list):
        log('print.hms', entries)
        entries = []
    readable = []
    for entry in entries or ():
        attr = entry.get('attr') if isinstance(entry, dict) else None
        code = entry.get('code') if isinstance(entry, dict) else None
        key = faults.health_key(attr, code)
        if key is None:
            log('print.hms[]', entry)
            continue
        readable.append(entry)
        shown = faults.shown(key)
        if shown not in codes:
            codes.append(shown)
        if faults.level(code) in SERIOUS_LEVELS:
            serious = True
    worst = faults.most_serious(readable)
    if given is None and worst is not None:
        key = faults.health_key(*worst)
        given = Fault(key, 'health', faults.shown(key), faults.message(serial, key),
                      faults.level(worst[1]))
    return given, serious, tuple(codes)


#: The `error` text of a connector of the previous version: its two forms.
_PRINT_ERROR_TEXT = re.compile(r'PRINT_ERROR_([0-9A-F]{8})')
_HEALTH_TEXT = re.compile(r'HMS_([0-9A-F]{4})_([0-9A-F]{4})_([0-9A-F]{4})_([0-9A-F]{4})')


def fault_from_text(text) -> Optional[Fault]:
    """The fault a connector of the previous version names in its `error` text, as a code
    alone; None for any other text."""
    if not isinstance(text, str):
        return None
    match = _PRINT_ERROR_TEXT.fullmatch(text)
    if match:
        key = match.group(1)
        return Fault(key, 'print_error', faults.shown(key), None)
    match = _HEALTH_TEXT.fullmatch(text)
    if match:
        key = ''.join(match.groups())
        return Fault(key, 'health', faults.shown(key), None)
    return None


# -- only this print's figures ------------------------------------------------------------

@dataclass
class Seen:
    """The marks of what has been seen of one print: its stages in the order first read,
    the first figures read after its start was allowed (each figure the first time it is
    read, so that a report holding only one of them leaves the other still to come), and
    whether its figures are this print's (from then on for the rest of the print)."""
    stages: list = field(default_factory=list)
    figures_first: Optional[dict] = None
    figures_given: bool = False

    def take(self, reading: Reading, *, steps=True):
        """Mark what this reading shows; `steps` false while the printer does not yet show
        this print, whose stage may be the previous print's."""
        if self.figures_first is not None and not self.figures_given \
                and this_prints(self, reading):
            self.figures_given = True
        if reading.percent is not None or reading.layer is not None:
            first = dict(self.figures_first or {'percent': None, 'layer': None})
            for name in ('percent', 'layer'):
                if first.get(name) is None:
                    first[name] = getattr(reading, name)
            self.figures_first = first
        if steps and reading.stage is not None and reading.stage_number not in NOT_A_STEP \
                and reading.stage_number not in WAITING_STAGES \
                and reading.stage[0] not in self.stages:
            self.stages = self.stages + [reading.stage[0]]

    def as_record(self):
        """The delivery job record's three fields, each left out when unset."""
        marks = {}
        if self.stages:
            marks['printer_stages_seen'] = list(self.stages)
        if self.figures_first is not None:
            marks['figures_first'] = dict(self.figures_first)
        if self.figures_given:
            marks['figures_given'] = True
        return marks

    @classmethod
    def from_record(cls, record):
        stages = record.get('printer_stages_seen')
        first = record.get('figures_first')
        return cls(
            stages=[s for s in stages if isinstance(s, str)] if isinstance(stages, list)
            else [],
            figures_first={'percent': first.get('percent'), 'layer': first.get('layer')}
            if isinstance(first, dict) else None,
            figures_given=record.get('figures_given') is True)


def this_prints(seen: Seen, reading: Reading) -> bool:
    """Are the reading's figures this print's? Once the percent is above zero and differs
    from the first percent read, or the layer is at least 1, below the layer count and
    differs from the first layer. A previous print leaves its figures on the printer ("0 of
    59" after a finished print, "20 of 59" at 34 percent after one stopped partway), which
    the spec's words alone would take for this print's. A figure whose first value is not
    yet read is not compared: not known is not different."""
    first = seen.figures_first or {}
    percent, layer, total = reading.percent, reading.layer, reading.total_layers
    first_percent, first_layer = first.get('percent'), first.get('layer')
    if percent is not None and first_percent is not None and percent > 0 \
            and percent != first_percent:
        return True
    return (layer is not None and total is not None and first_layer is not None
            and 1 <= layer < total and layer != first_layer)


# -- the log -------------------------------------------------------------------------------

class Unread:
    """The `printer_report_unread` lines: `write(path=, value=, **about)` at most once every
    UNREAD_EVERY_S for each (about, path), on the relay's clock."""

    def __init__(self, write, clock, every_s=UNREAD_EVERY_S):
        self._write = write
        self._clock = clock
        self._every_s = every_s
        self._last = {}
        self._lock = threading.Lock()

    def note(self, path, value, **about):
        key = (tuple(sorted(about.items())), path)
        now = self._clock()
        with self._lock:
            last = self._last.get(key)
            if last is not None and now - last < self._every_s:
                return
            self._last[key] = now
            if len(self._last) > 10_000:            # bounded whatever a connector sends
                self._last = {key: now}
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        self._write(path=path, value=text[:UNREAD_VALUE_CHARS], **about)

    def for_printer(self, **about):
        return lambda path, value: self.note(path, value, **about)
