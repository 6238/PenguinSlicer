"""The relay's reading of the printer's report: every reader of it, as tables, in one module.

The connector passes on the printer's `print` object as it merged it from the printer's
messages (`printer_report` of a sync, contracts/connector-relay.md); this module reads it.
What each field means is believed from Orca's source, not yet seen from the H2S (the spec's
table "What is not yet seen from the H2S"), but for the rows marked seen, so each reader is
a table that a calibration from the log corrects as data: the stages, the values that are
no stage, the waiting stages, the fields that carry an error of the print, the levels of a
health report that count, and the figures' fields. Beside them is the connector's filter of
the printer's messages (UNCHANGED_IGNORED), data the relay sends it.

A value or a form the tables do not know reads as not known, never as a guess, and one
`printer_report_unread` line goes to the log with its key path and the value cut to
UNREAD_VALUE_CHARS characters, at most once an hour for each path (`Unread`).

A connector of the previous version passes on no report; `fault_from_text` reads its one
`error` text as a code alone.
"""

import json
import re
import threading
import unicodedata
from dataclasses import dataclass, field, replace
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
#: The stage values that say the printer is in no stage: read as no stage, with no line. Each
#: row marked seen (where) or believed.
NO_STAGE: dict[int, str] = {
    -1: 'seen Sat 2026-12-05: every idle report of the H2S (gcode_state FINISH), and a '
        'few reports in PREPARE and RUNNING at the start of a print',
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

#: The connector's filter of the printer's messages (`printer_messages_filter` in the sync's
#: answer, contracts/connector-relay.md): the key paths, in the form `make printer-messages`
#: prints (`[]` for any list index), whose change alone does not make a message worth passing
#: on, each row marked seen (where) or believed. A message equal to the last one of its kind
#: passed on, these paths left out, is left out, but at least one of each kind is passed on
#: every PASS_ON_EVERY_S seconds.
UNCHANGED_IGNORED: tuple[tuple[str, str], ...] = (
    ('print.nozzle_temper', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.device.extruder.info[].temp', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.info.temp', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.device.ctc.info.temp', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.device.bed.info.temp', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.bed_temper', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.device.bed_temp', 'seen Sat 2026-12-05: moves a degree while idle'),
    ('print.wifi_signal', 'believed: a signal strength jitters; constant in the idle log of '
                          'Sat 2026-12-05'),
)
PASS_ON_EVERY_S = 60


def message_filter() -> dict:
    """The sync answer's `printer_messages_filter`."""
    return {'ignored_paths': [path for path, _mark in UNCHANGED_IGNORED],
            'pass_on_every_s': PASS_ON_EVERY_S}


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
        """The contract's `printer_fault`, with PenguinSlicer's own `hint` beside the
        printer's sentence when the relay's table of hints holds one for its key."""
        found = {'code': self.code_shown, 'message': self.message, 'kind': self.kind}
        hint = faults.hint(self.key)
        if hint is not None:
            found['hint'] = hint
        return found


@dataclass(frozen=True)
class Nozzle:
    """The nozzle the printer reports: its diameter in millimetres, rounded to 0.01, and its
    flow, `standard` or `high_flow`; each None when not reported."""
    diameter_mm: Optional[float]
    flow: Optional[str]


@dataclass(frozen=True)
class Source:
    """A filament source the printer reports: its place (`{"kind": "external"}` or
    `{"kind": "ams", "unit", "slot"}`), the spool's material, colour and name as the printer
    reports them, whether the printer identified the spool, whether it is the one loaded in
    the nozzle, whether the slot holds no spool, and the kind of its unit (a key of
    UNIT_KINDS; None for the external spool and for a unit of a kind not listed)."""
    place: dict
    material: Optional[str]
    colour: Optional[str]
    name: Optional[str]
    identified: bool
    loaded: bool
    empty: bool
    unit_kind: Optional[str]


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
    nozzle: Optional[Nozzle] = None
    sources: Optional[tuple] = None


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
        elif not (_int(raw) and raw in NO_STAGE):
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
    found = sources(printer_report, log)
    return Reading(
        stage=stage, stage_number=number, main=main,
        waiting=main in PAUSED_MAIN_STATES or number in WAITING_STAGES,
        fault=fault, serious=serious, all_codes=codes,
        name=name[:MAX_NAME_CHARS] if isinstance(name, str) and name else None,
        nozzle=nozzle(printer_report, log),
        sources=tuple(found) if found is not None else None, **values)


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


# -- the nozzle -----------------------------------------------------------------------------
# Believed, every row, from Orca's source (2.4.2 and its main branch), which does not say which
# form the H2S sends: the log held no printer message when this was built (T13.0). The relay
# reads both forms; a third reads as no nozzle, with a line.

#: The second character of a four-character nozzle type: its flow.
FLOW_LETTERS = {'S': 'standard', 'A': 'standard', 'X': 'standard',
                'H': 'high_flow', 'E': 'high_flow', 'U': 'high_flow', 'B': 'high_flow'}
#: A nozzle type that names its flow: this many characters, the flow's letter at this place.
FLOW_TYPE_CHARS = 4
FLOW_LETTER_AT = 1
#: `flag3`'s bits 10 to 12: any set says a high-flow nozzle (in Orca they mark one maker's
#: high-flow nozzle, on some printers only). Clear, they say nothing; never standard.
FLAG3_HIGH_FLOW = 0b111 << 10
#: The two plain fields, and the nested form's places: the nozzles in `device.nozzle.info`
#: (`id`, `type`, `diameter`), the extruders in `device.extruder.info` (`id`, `hnow` the
#: nozzle on it now, `snow` the filament source loaded in it), the current extruder in bits 4
#: to 7 of `device.extruder.state`.
PLAIN_DIAMETER, PLAIN_TYPE = 'nozzle_diameter', 'nozzle_type'
NESTED_DIAMETER, NESTED_TYPE = 'diameter', 'type'
EXTRUDER_STATE_SHIFT, EXTRUDER_STATE_MASK = 4, 0xF
#: The decimal places a diameter keeps, and the largest taken.
DIAMETER_PLACES = 2
MAX_DIAMETER_MM = 5.0
_WHOLLY_A_NUMBER = re.compile(r'\d{1,3}(?:\.\d{1,20})?')


def _diameter(value, path, log):
    """A diameter from a number or from a text that is wholly a number, rounded to 0.01 mm;
    None, with a line, for anything else (`"0.6mm"` included)."""
    number = None
    if isinstance(value, str) and _WHOLLY_A_NUMBER.fullmatch(value.strip()):
        number = float(value.strip())
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            number = float(value)
        except OverflowError:
            number = None
    if number is None or not (0 < number <= MAX_DIAMETER_MM):
        log(path, value)
        return None
    return round(number, DIAMETER_PLACES)


def _flow(kind, flag3, path, log):
    """The flow from a four-character type whose second character is a flow letter, else
    from `flag3`'s bits 10 to 12, which can only say high flow. A plain name
    (`hardened_steel`) says nothing."""
    if kind is not None and not isinstance(kind, str):
        log(path, kind)
    elif isinstance(kind, str) and len(kind) == FLOW_TYPE_CHARS and kind.isalnum():
        letter = kind[FLOW_LETTER_AT].upper()
        if letter in FLOW_LETTERS:
            return FLOW_LETTERS[letter]
        log(path, kind)
    if _int(flag3) and flag3 & FLAG3_HIGH_FLOW:
        return 'high_flow'
    return None


def _number(value):
    """A whole number from a JSON integer or a text of ASCII decimal digits, else None
    (`'²'.isdigit()` is true, and `int('²')` raises)."""
    if _int(value):
        return value
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 6:
        return int(value)
    return None


def _current_extruder(device):
    """The current extruder's entry of `device.extruder.info`, or None."""
    extruder = device.get('extruder') if isinstance(device, dict) else None
    if not isinstance(extruder, dict) or not isinstance(extruder.get('info'), list):
        return None
    entries = [e for e in extruder['info'] if isinstance(e, dict)]
    if not entries:
        return None
    state = extruder.get('state')
    if _int(state):
        current = (state >> EXTRUDER_STATE_SHIFT) & EXTRUDER_STATE_MASK
        for entry in entries:
            if _number(entry.get('id')) == current:
                return entry
        return None
    return entries[0]


def _nested_nozzle(report, flag3, log):
    """The nozzle of the nested form, or None (with a line when the form is there and cannot
    be read)."""
    device = report.get('device')
    if not isinstance(device, dict):
        if device is not None:
            log('print.device', device)
        return None
    if 'nozzle' not in device:
        return None
    nozzles = device.get('nozzle')
    info = nozzles.get('info') if isinstance(nozzles, dict) else None
    if not isinstance(info, list) or not info \
            or not all(isinstance(entry, dict) for entry in info):
        log('print.device.nozzle', nozzles)
        return None
    extruder = _current_extruder(device)
    now = _number(extruder.get('hnow')) if extruder is not None else None
    chosen = [entry for entry in info if now is not None and _number(entry.get('id')) == now]
    if not chosen and now is None and len(info) == 1:
        chosen = info
    if not chosen:
        log('print.device.nozzle', nozzles)
        return None
    entry = chosen[0]
    diameter = entry.get(NESTED_DIAMETER)
    return Nozzle(
        _diameter(diameter, 'print.device.nozzle.info[].diameter', log)
        if diameter is not None else None,
        _flow(entry.get(NESTED_TYPE), flag3, 'print.device.nozzle.info[].type', log))


def nozzle(report, log: Callable[[str, object], None] = lambda path, value: None) \
        -> Optional[Nozzle]:
    """The nozzle the printer's report gives: the nested form when it can be read, else the
    two plain fields; None when the report gives neither diameter nor flow."""
    if not isinstance(report, dict):
        return None
    flag3 = report.get('flag3')
    found = _nested_nozzle(report, flag3, log)
    if found is None and (PLAIN_DIAMETER in report or PLAIN_TYPE in report):
        diameter = report.get(PLAIN_DIAMETER)
        found = Nozzle(
            _diameter(diameter, f'print.{PLAIN_DIAMETER}', log) if diameter is not None
            else None,
            _flow(report.get(PLAIN_TYPE), flag3, f'print.{PLAIN_TYPE}', log))
    if found is None or (found.diameter_mm is None and found.flow is None):
        return None
    return found


# -- the filament sources -------------------------------------------------------------------
# Believed, every row, from Orca's source: the units in `ams.ams[]`, each with its slots in
# `tray[]`; the external spool in `vir_slot[]` or `vt_tray`; the one loaded in `ams.tray_now`
# or the extruder's `snow`; whether a slot holds a spool in a bit of `ams.tray_exist_bits` or
# `ams.ams_exist_bits`, by the unit's kind.


@dataclass(frozen=True)
class UnitKind:
    """A kind of unit of the AMS: the kind numbers its `info` names (bits 0 to 3), the units'
    numbers, its slots, where a slot's presence bit is (the field, the bit of the kind's first
    unit's first slot, and the bits each unit takes; None when the kind reports none), and
    whether a start can name its slots (held to the contract's `filament-source-places.json`)."""
    info_kinds: tuple
    ids: range
    slots: int
    presence_field: Optional[str]
    presence_first_bit: int
    presence_bits_per_unit: int
    start_can_name: bool
    #: The kind a unit of these numbers is taken for when it sends no `info`.
    without_info: bool = False

    def presence_bit(self, unit, slot):
        return (self.presence_first_bit + (unit - self.ids.start) * self.presence_bits_per_unit
                + slot)


#: The kinds of unit. For a unit of a kind below 4, bit `unit * 4 + slot` of
#: `tray_exist_bits`; for an AMS HT unit (128 to 135, one slot), bit `4 + unit - 128` of
#: `ams_exist_bits`, never `tray_exist_bits`, whose bits from 512 up are always unset.
UNIT_KINDS: dict[str, UnitKind] = {
    'ams': UnitKind((1,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True, without_info=True),
    'ams_lite': UnitKind((2,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True),
    'ams_2_pro': UnitKind((3,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True),
    'ams_ht': UnitKind((4,), range(128, 136), 1, 'ams_exist_bits', 4, 1, True,
                       without_info=True),
}
UNIT_INFO_KIND_MASK = 0xF
#: `ams.tray_now`: nothing loaded, the external spool; 128 to 135 an AMS HT unit's one slot;
#: 0 to 15 unit `n >> 2`, slot `n & 3`.
TRAY_NOW_NOTHING, TRAY_NOW_EXTERNAL = 255, 254
TRAY_NOW_HT = range(128, 136)
TRAY_NOW_SLOTS = range(0, 16)
#: The extruder's `snow`: the unit in bits 8 to 15, the slot in bits 0 to 7; these units are
#: the external spool, and this value is nothing loaded.
SNOW_NOTHING = 0xFFFF
SNOW_EXTERNAL_UNITS = frozenset({254, 255})
#: A slot's fields: its material, colour and name, and the fields whose value, not all
#: zeros, says the printer read the spool's tag.
MATERIAL_FIELD, COLOUR_FIELD, SPOOL_NAME_FIELD = 'tray_type', 'tray_color', 'tray_sub_brands'
IDENTIFIED_FIELDS = ('tray_uuid', 'tag_uid')
#: The most characters kept of a material and of a spool's name, and the most units and
#: slots read.
MAX_MATERIAL_CHARS, MAX_SPOOL_NAME_CHARS = 16, 40
MAX_UNITS, MAX_SLOTS = 16, 16
_HEX_COLOUR = re.compile(r'[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?')
_HEX = re.compile(r'[0-9A-Fa-f]{1,16}')
_EXTERNAL = {'kind': 'external'}


def _text(value, limit):
    """A printer's text as the relay cleans a snapshot's (control, format and direction
    characters removed), cut to `limit`; None for an empty one or one that is not a text."""
    if not isinstance(value, str):
        return None
    kept = ''.join(ch for ch in value[:limit * 4]
                   if not unicodedata.category(ch).startswith('C'))[:limit]
    return kept or None


def _bits(value, path, log):
    """Bits given as a JSON integer or as hexadecimal text; None, with a line, otherwise."""
    if value is None:
        return None
    if _int(value) and value >= 0:
        return value
    if isinstance(value, str) and _HEX.fullmatch(value):
        return int(value, 16)
    log(path, value)
    return None


def _identified(slot):
    for key in IDENTIFIED_FIELDS:
        value = slot.get(key)
        if isinstance(value, str) and _HEX.fullmatch(value[:16]) and value.strip('0'):
            return True
    return False


def _source(place, slot, empty, kind):
    colour = slot.get(COLOUR_FIELD)
    return Source(
        place=place,
        material=_text(slot.get(MATERIAL_FIELD), MAX_MATERIAL_CHARS),
        colour=('#' + colour[:6].upper()) if isinstance(colour, str)
        and _HEX_COLOUR.fullmatch(colour) else None,
        name=_text(slot.get(SPOOL_NAME_FIELD), MAX_SPOOL_NAME_CHARS),
        identified=_identified(slot), loaded=False, empty=empty, unit_kind=kind)


def _unit_kind(number, info, log):
    """The key in UNIT_KINDS of a unit, or None for a kind not listed."""
    if info is None:
        for name, kind in UNIT_KINDS.items():
            if kind.without_info and number in kind.ids:
                return name
        return None
    kind_number = _bits(info, 'print.ams.ams[].info', log)
    if kind_number is None:
        return None
    for name, kind in UNIT_KINDS.items():
        if kind_number & UNIT_INFO_KIND_MASK in kind.info_kinds and number in kind.ids:
            return name
    log('print.ams.ams[].info', info)
    return None


def _ams_sources(body, log):
    """The AMS's slots, in the printer's order; [] when the list of units is not there."""
    if 'ams' not in body:
        return []
    units = body.get('ams')
    if not isinstance(units, list):
        log('print.ams.ams', units)
        return []
    present = {name: _bits(body.get(name), f'print.ams.{name}', log)
               for name in {kind.presence_field for kind in UNIT_KINDS.values()
                            if kind.presence_field}}
    found, seen_units = [], set()
    for entry in units[:MAX_UNITS]:
        number = _number(entry.get('id')) if isinstance(entry, dict) else None
        if number is None or number > 255:
            log('print.ams.ams[]', entry)
            continue
        if number in seen_units:
            continue
        seen_units.add(number)
        kind_name = _unit_kind(number, entry.get('info'), log)
        kind = UNIT_KINDS.get(kind_name)
        trays = entry.get('tray')
        if not isinstance(trays, list):
            log('print.ams.ams[].tray', trays)
            continue
        seen_slots = set()
        for slot in trays[:MAX_SLOTS]:
            slot_number = _number(slot.get('id')) if isinstance(slot, dict) else None
            if slot_number is None or slot_number >= MAX_SLOTS:
                log('print.ams.ams[].tray[]', slot)
                continue
            if slot_number in seen_slots:
                continue
            seen_slots.add(slot_number)
            empty = not _text(slot.get(MATERIAL_FIELD), MAX_MATERIAL_CHARS)
            bits = present.get(kind.presence_field) if kind is not None else None
            if bits is not None and slot_number < kind.slots:
                empty = empty or not bits >> kind.presence_bit(number, slot_number) & 1
            found.append(_source({'kind': 'ams', 'unit': number, 'slot': slot_number}, slot,
                                 empty, kind_name))
    found.sort(key=lambda s: (s.place['unit'], s.place['slot']))
    return found


def _external(report, log):
    """The external spool's slot: the first of `vir_slot`, else `vt_tray`; None when
    neither is there."""
    if 'vir_slot' in report:
        slots = report.get('vir_slot')
        if isinstance(slots, list) and slots and isinstance(slots[0], dict):
            return slots[0]
        log('print.vir_slot', slots)
    if 'vt_tray' in report:
        slot = report.get('vt_tray')
        if isinstance(slot, dict):
            return slot
        log('print.vt_tray', slot)
    return None


def _loaded(report, body, log):
    """The place of the source loaded in the nozzle: from `ams.tray_now`, else the
    extruder's `snow`; None for nothing loaded or not known."""
    raw = body.get('tray_now') if body is not None else None
    if raw is not None:
        value = _number(raw)
        if value == TRAY_NOW_NOTHING:
            return None
        if value == TRAY_NOW_EXTERNAL:
            return _EXTERNAL
        if value in TRAY_NOW_HT:
            return {'kind': 'ams', 'unit': value, 'slot': 0}
        if value in TRAY_NOW_SLOTS:
            return {'kind': 'ams', 'unit': value >> 2, 'slot': value & 3}
        log('print.ams.tray_now', raw)
        return None
    device = report.get('device')
    extruder = _current_extruder(device) if isinstance(device, dict) else None
    snow = extruder.get('snow') if extruder is not None else None
    if snow is None:
        return None
    if not _int(snow) or not 0 <= snow <= 0xFFFF:
        log('print.device.extruder.info[].snow', snow)
        return None
    if snow == SNOW_NOTHING:
        return None
    if snow >> 8 in SNOW_EXTERNAL_UNITS:
        return _EXTERNAL
    return {'kind': 'ams', 'unit': snow >> 8, 'slot': snow & 0xFF}


def sources(report, log: Callable[[str, object], None] = lambda path, value: None) \
        -> Optional[list]:
    """The filament sources the printer's report gives, the external spool first, then each
    slot of the AMS in the printer's order; None when it gives none. A slot the report does
    not hold (the list of units not yet received after a reconnection) is not listed, and
    never read as empty."""
    if not isinstance(report, dict):
        return None
    body = report.get('ams')
    if body is not None and not isinstance(body, dict):
        log('print.ams', body)
        body = None
    found = []
    external = _external(report, log)
    if external is not None:
        found.append(_source(_EXTERNAL, external, False, None))
    if body is not None:
        found += _ams_sources(body, log)
    if not found:
        return None
    loaded = _loaded(report, body, log)
    return [replace(source, loaded=True) if source.place == loaded else source
            for source in found]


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
