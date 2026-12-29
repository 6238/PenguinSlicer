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
from typing import Callable, NamedTuple, Optional

from . import faults

class Stage(NamedTuple):
    """A row of the stage table: the stable name, the words a user reads, the stage's class
    (one of STAGE_CLASSES) and its mark, seen (where) or believed (from what)."""
    name: str
    words: str
    kind: str
    mark: str


#: The three classes of stage: the printer prepares the print (homing, levelling, changing
#: filament, calibrating: anything before or between layers that needs nobody), prints its
#: layers, or waits for a person (a pause).
PREPARING, PRINTING, WAITING = 'preparing', 'printing', 'waiting_for_person'
STAGE_CLASSES = (PREPARING, PRINTING, WAITING)

#: The marks the rows below carry. The stage numbers are claimed by the print file's own start
#: instructions (`M1002 gcode_claim_action : N` in the machine profile's start G-code, which
#: `print_gcode_action` echoes), so which stages come, and in what order, changes with the
#: printer's profile, the filament and the print: nothing here reads an order.
_SEEN_FIRST_PRINT = 'seen Sat 2026-12-05: the first real print on the H2S (delivery job of 12:24 PT)'
_LIBRARY = 'believed: the printer library (bambulabs_api 2.6.6), which Orca and Bambu Studio agree with'
_ORCA_STUDIO = 'believed: Orca main and Bambu Studio master, get_stage_string'
_HA = 'believed: ha-bambulab CURRENT_STAGE_IDS only ("H3C: confirmed on-device" there)'


def _row(name, words, kind=PREPARING, mark=_LIBRARY):
    return Stage(name, words, kind, mark)


#: The printer's stage (`stg_cur`): its stable name, the words a user reads, its class and
#: its mark, read from the sources in docs/research/2026-12-05-bambu-printer-messages.md. No
#: stage above 35 is a pause in any source, so each is of the class preparing.
STAGES: dict[int, Stage] = {
    0: _row('printing', 'Printing', PRINTING, _SEEN_FIRST_PRINT),
    1: _row('leveling_bed', 'Levelling the bed', mark=_SEEN_FIRST_PRINT),
    2: _row('heating_bed', 'Heating the bed'),
    3: _row('sweeping', 'Sweeping the axes', mark=_SEEN_FIRST_PRINT),
    4: _row('changing_filament', 'Changing filament', mark=_SEEN_FIRST_PRINT),
    5: _row('paused', 'Paused', WAITING),
    6: _row('paused_filament_runout', 'Paused: the filament ran out', WAITING),
    7: _row('heating_nozzle', 'Heating the nozzle'),
    8: _row('calibrating_extrusion', 'Calibrating extrusion', mark=_SEEN_FIRST_PRINT),
    9: _row('scanning_bed', 'Scanning the bed'),
    10: _row('inspecting_first_layer', 'Inspecting the first layer'),
    11: _row('identifying_plate', 'Checking the build plate'),
    12: _row('calibrating_lidar', 'Calibrating the camera'),
    13: _row('homing', 'Homing', mark=_SEEN_FIRST_PRINT),
    14: _row('cleaning_nozzle', 'Cleaning the nozzle', mark=_SEEN_FIRST_PRINT),
    15: _row('checking_temperature', 'Checking the nozzle temperature'),
    16: _row('paused_by_user', 'Paused at the printer', WAITING),
    17: _row('paused_cover_open', 'Paused: the front cover is open', WAITING),
    18: _row('calibrating_lidar', 'Calibrating the camera'),
    19: _row('calibrating_flow', 'Calibrating the flow'),
    20: _row('paused_nozzle_temperature', 'Paused: nozzle temperature fault', WAITING),
    21: _row('paused_bed_temperature', 'Paused: bed temperature fault', WAITING),
    22: _row('unloading_filament', 'Unloading filament'),
    23: _row('paused_skipped_step', 'Paused: a motor skipped steps', WAITING),
    24: _row('loading_filament', 'Loading filament'),
    25: _row('calibrating_motor_noise', 'Calibrating motor noise'),
    26: _row('paused_ams_lost', 'Paused: the AMS was lost', WAITING),
    27: _row('paused_fan', 'Paused: a fan is too slow', WAITING),
    28: _row('paused_chamber_temperature', 'Paused: chamber temperature fault', WAITING),
    # The profile claims 29 for setting the air duct and waiting on the chamber when the
    # chamber's target is below 40 °C: a second or two for PETG.
    29: _row('preparing_chamber', 'Preparing the chamber', mark=_SEEN_FIRST_PRINT),
    30: _row('paused_by_gcode', 'Paused by the print file', WAITING),
    31: _row('motor_noise_showoff', 'Testing the motors'),
    32: _row('paused_nozzle_covered', 'Paused: filament is covering the nozzle', WAITING),
    33: _row('paused_cutter', 'Paused: the filament cutter failed', WAITING),
    34: _row('paused_first_layer', 'Paused: a first layer problem', WAITING),
    35: _row('paused_nozzle_clog', 'Paused: the nozzle may be clogged', WAITING),
    36: _row('measuring_motion_precision', 'Measuring motion precision', mark=_ORCA_STUDIO),
    37: _row('enhancing_motion_precision', 'Enhancing motion precision', mark=_ORCA_STUDIO),
    38: _row('measuring_motion_accuracy', 'Measuring motion accuracy', mark=_ORCA_STUDIO),
    39: _row('calibrating_nozzle_offset', 'Calibrating the nozzle offset', mark=_ORCA_STUDIO),
    40: _row('leveling_bed_hot', 'Levelling the bed at high temperature', mark=_ORCA_STUDIO),
    41: _row('checking_lever', 'Checking the quick-release lever', mark=_ORCA_STUDIO),
    42: _row('checking_door', 'Checking the door and top cover', mark=_ORCA_STUDIO),
    43: _row('calibrating_laser', 'Calibrating the laser', mark=_ORCA_STUDIO),
    44: _row('checking_platform', 'Checking the platform', mark=_ORCA_STUDIO),
    45: _row('checking_birdseye_camera', 'Checking the BirdsEye camera', mark=_ORCA_STUDIO),
    46: _row('calibrating_birdseye_camera', 'Calibrating the BirdsEye camera',
             mark=_ORCA_STUDIO),
    47: _row('leveling_bed_phase_1', 'Levelling the bed: first pass', mark=_ORCA_STUDIO),
    48: _row('leveling_bed_phase_2', 'Levelling the bed: second pass', mark=_ORCA_STUDIO),
    # Claimed by the H2S profile when the chamber's target is 40 °C or more (ABS, ASA).
    49: _row('heating_chamber', 'Heating the chamber', mark=_ORCA_STUDIO),
    50: _row('adjusting_bed_temperature', 'Adjusting the bed temperature', mark=_ORCA_STUDIO),
    51: _row('printing_calibration_lines', 'Printing calibration lines', mark=_ORCA_STUDIO),
    52: _row('checking_filament', 'Checking the filament', mark=_ORCA_STUDIO),
    53: _row('calibrating_live_view_camera', 'Calibrating the live-view camera',
             mark=_ORCA_STUDIO),
    54: _row('bed_reaching_temperature', 'Bringing the bed to temperature', mark=_ORCA_STUDIO),
    55: _row('checking_filament_position', 'Checking the filament position', mark=_ORCA_STUDIO),
    56: _row('calibrating_cutter_offset', 'Calibrating the cutting module', mark=_ORCA_STUDIO),
    57: _row('measuring_surface', 'Measuring the surface', mark=_ORCA_STUDIO),
    58: _row('preconditioning_first_layer', 'Warming up for the first layer',
             mark=_ORCA_STUDIO),
    59: _row('homing_blade_holder', 'Homing the blade holder', mark=_ORCA_STUDIO),
    60: _row('calibrating_camera_offset', 'Calibrating the camera offset', mark=_ORCA_STUDIO),
    61: _row('calibrating_blade_holder', 'Calibrating the blade holder', mark=_ORCA_STUDIO),
    62: _row('testing_hotend_change', 'Testing the hotend change', mark=_ORCA_STUDIO),
    # Tagged in Bambu Studio for the H2S, H2D and H2D Pro.
    63: _row('chamber_temperature_settling', 'Letting the chamber temperature settle',
             mark=_ORCA_STUDIO),
    64: _row('preparing_hotend', 'Preparing the hotend', mark=_ORCA_STUDIO),
    65: _row('calibrating_clump_detection', 'Calibrating nozzle clump detection',
             mark=_ORCA_STUDIO),
    66: _row('purifying_chamber_air', 'Purifying the chamber air', mark=_ORCA_STUDIO),
    67: _row('measuring_rotary_attachment', 'Measuring the rotary attachment',
             mark=_ORCA_STUDIO),
    68: _row('moving_to_purge_chute', 'Moving to the purge chute', mark=_ORCA_STUDIO),
    69: _row('cooling_nozzle', 'Cooling the nozzle', mark=_ORCA_STUDIO),
    70: _row('moving_to_bed_centre', 'Moving to the centre of the bed', mark=_ORCA_STUDIO),
    71: _row('fitting_arcs', 'Fitting arcs', mark=_ORCA_STUDIO),
    72: _row('detecting_hotend_type', 'Detecting the hotend type', mark=_ORCA_STUDIO),
    73: _row('checking_plate_alignment', 'Checking the build plate alignment',
             mark=_ORCA_STUDIO),
    74: _row('checking_bed_surface', 'Checking the bed for objects', mark=_ORCA_STUDIO),
    75: _row('checking_bed_underside', 'Checking under the bed for objects',
             mark=_ORCA_STUDIO),
    76: _row('pre_extruding', 'Pre-extruding', mark=_ORCA_STUDIO),
    77: _row('preparing_ams', 'Preparing the AMS', mark=_ORCA_STUDIO),
    82: _row('bed_temperature_settling', 'Letting the bed temperature settle', mark=_HA),
}
#: The stage values that say the printer is in no stage, in any main state: read as no stage,
#: with no line. Each row marked seen (where) or believed.
NO_STAGE: dict[int, str] = {
    -1: 'seen Sat 2026-12-05: every idle report of the H2S (gcode_state FINISH), the first '
        '8 s of a print in PREPARE and RUNNING, and its last RUNNING report and FINISH at '
        'its end',
    255: 'believed: ha-bambulab, the P1 and A1 when idle (the printer library names it idle)',
}
#: The stages in which the printer waits for a person.
WAITING_STAGES = frozenset(n for n, row in STAGES.items() if row.kind == WAITING)


def stage_class(number) -> Optional[str]:
    """The class of a stage number (one of STAGE_CLASSES), or None for no stage or a number
    the table does not list."""
    row = STAGES.get(number) if _int(number) else None
    return row.kind if row is not None else None


def class_of_name(name) -> Optional[str]:
    """The class of a stage's stable name, or None for a name the table does not list."""
    for row in STAGES.values():
        if row.name == name:
            return row.kind
    return None

#: The printer's main states (`gcode_state`) the relay knows, each marked, and the one that
#: is a pause. The connector decides from the main state whether a print is going; the relay
#: reads it only for the wait. On the H2S the main state says little of a print: PREPARE is
#: the file's download (1.3 s), and the whole preparation, homing and levelling included, is
#: in RUNNING, told apart only by the stage.
MAIN_STATES: dict[str, str] = {
    'IDLE': 'seen Sun 2026-12-13: an idle H2S with an AMS before the first print from it, '
            'stg_cur -1 (the idle reports of Sat 2026-12-05 read FINISH)',
    'PREPARE': f'{_SEEN_FIRST_PRINT}, for 1 s after the start, before RUNNING',
    'SLICING': 'believed: Orca (a print sliced in Bambu\'s cloud)',
    'RUNNING': f'{_SEEN_FIRST_PRINT}, through the preparation and the layers',
    'PAUSE': 'believed: Orca and the printer library',
    'FINISH': f'{_SEEN_FIRST_PRINT}: at its end, with stg_cur -1, mc_percent 100, layer_num '
              'equal to total_layer_num and print_error 0; and on every idle report',
    'FAILED': 'believed: Orca and the printer library',
}
PAUSED_MAIN_STATES = frozenset({'PAUSE'})

#: The fields looked up as an error of the print, in order; the first set is the one. One
#: place, so that the log can correct it. `print_error` was seen 0 all through the first real
#: print, and at its end (Sat 2026-12-05); a value other than 0 is believed from Orca.
FAULT_FIELDS = ('print_error',)
#: The fields an ending's code is looked for in, in order, read only to read how a print
#: ended (its cancelling code or its fault), never for a print's fault while it goes and never
#: for a printer notice: the field, its form, and its mark. `fail_reason` is a text of decimal
#: digits ("0" for none); it follows `print_error` one message later and keeps the last code
#: after `print_error` clears, until the next print's first RUNNING, so in the next print's
#: PREPARE it still holds the previous print's code.
END_FAULT_FIELDS: tuple[tuple[str, str, str], ...] = (
    ('print_error', 'integer',
     f'{_SEEN_FIRST_PRINT}: 0 all through; a value other than 0 believed from Orca; '
     'seen Sat 2026-12-05 to clear to 0 after the end of a stopped print'),
    ('fail_reason', 'decimal text',
     'seen Sat 2026-12-05 for a stop ("50348044", 0300-400C, standing after print_error '
     'cleared until the next print, about 18 h 44 min); believed for a failure, which has '
     'never been seen at the real printer'),
)
#: The levels of a health report that make a fault serious (1 fatal, 2 serious): the one
#: table that says which levels count. While no print is going, one that stands is a printer
#: notice (believed; seen once, 07FF-2000-0002-0004 for 10 s on Sun 2026-12-06); a level 3
#: report is never one (seen: 0500-0200-0003-000A stood all day Sun 2026-12-06, idle and
#: printing, on a printer that printed normally).
SERIOUS_LEVELS = frozenset({1, 2})
#: The most characters of `fail_reason` taken: a 32-bit code is at most ten digits.
MAX_FAIL_REASON_CHARS = 10

#: The figures: the reading's name, the report's key, the largest value taken (the least is
#: 0), and its mark. Each a whole number, as Orca reads it. The percent and minutes are the
#: last `M73 P<percent> R<minutes>` the print file ran, which the slicer writes from its time
#: estimate: on the H2S they hold at 0 and the whole estimate through most of the
#: preparation, then jump (0 to 27 percent, 18 to 13 minutes, at bed levelling).
FIGURES = (
    ('percent', 'mc_percent', 100,
     f'{_SEEN_FIRST_PRINT}: 0 from the start, 27 at bed levelling, 100 at the end'),
    ('layer', 'layer_num', 10 ** 6,
     f'{_SEEN_FIRST_PRINT}: 0 until the first layer, then each layer to 74; in PREPARE '
     'still the previous print\'s'),
    ('total_layers', 'total_layer_num', 10 ** 6,
     f'{_SEEN_FIRST_PRINT}: 74 from PREPARE on'),
    ('remaining_min', 'mc_remaining_time', 10 ** 6,
     f'{_SEEN_FIRST_PRINT}: 0, then 18 a second into RUNNING, 13 at bed levelling, 0 at '
     'the end'),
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


#: The printer's model as a person knows it, from the model id a printer names itself by
#: (Orca's `resources/printers/*.json`; the connector passes on the id the printer's
#: discovery answer gives, `printer.model` of a sync): believed, every row, from Orca main at
#: cb660ec. No H2S report carries a model id (no `printer_type`, seen Sat 2026-12-05).
MODEL_IDS: dict[str, tuple[str, str]] = {
    'BL-P001': ('X1 Carbon', 'believed: Orca'), 'BL-P002': ('X1', 'believed: Orca'),
    'C13': ('X1E', 'believed: Orca'), 'C11': ('P1P', 'believed: Orca'),
    'C12': ('P1S', 'believed: Orca'), 'N7': ('P2S', 'believed: Orca'),
    'N6': ('X2D', 'believed: Orca'), 'N2S': ('A1', 'believed: Orca'),
    'N1': ('A1 mini', 'believed: Orca'), 'O1D': ('H2D', 'believed: Orca'),
    'O1E': ('H2D Pro', 'believed: Orca'), 'O1S': ('H2S', 'believed: Orca'),
    'O1C': ('H2C', 'believed: Orca'), 'O1C2': ('H2C', 'believed: Orca'),
    'N9': ('A2L', 'believed: Orca'),
}
#: The model from the first three characters of the printer's serial number, which every
#: sync names (`printer.serial`): for a printer paired by its address, whose discovery
#: answer was never read. No source maps every prefix; each row is believed.
SERIAL_PREFIXES: dict[str, tuple[str, str]] = {
    '093': ('H2S', 'believed: Orca keeps the H2S\'s fault table under 093'),
    '094': ('H2D', 'believed: Orca keeps a fault table under 094; community lists name the H2D'),
    '00M': ('X1 Carbon', 'believed: community lists'),
    '00W': ('X1', 'believed: community lists'),
    '03W': ('X1E', 'believed: community lists'),
    '01S': ('P1P', 'believed: community lists'),
    '01P': ('P1S', 'believed: community lists'),
    '030': ('A1 mini', 'believed: community lists'),
    '039': ('A1', 'believed: community lists'),
}


#: The maker's name before a model in the one form ("Bambu Lab H2S"), as the printer's answer
#: to the model question gives it (`product_name`, seen once on the H2S, Sun 2026-12-13).
MAKER = 'Bambu Lab '
#: The models of Prusa the relay knows, each with its mark, and their maker's name.
PRUSA_MAKER = 'Prusa '
PRUSA_MODELS = {
    'MK3S+': 'read: PrusaLink const.py:29, one type I3MK3S for the MK3S and the MK3S+',
    **dict.fromkeys(('MK3.5', 'MK4', 'MK4S', 'MINI+', 'XL', 'CORE One', 'CORE One L'),
                    'read: Prusa-Firmware-Buddy 9.2.0, include/common/printer_model_data.hpp')}
#: Those that can have a High Flow nozzle (Orca 2.4.2's profiles). PrusaLink never says whether one does.
PRUSA_HIGH_FLOW = frozenset({'MK4S', 'CORE One', 'CORE One L'})
#: The most characters kept of a model no table lists, for its line.
MAX_UNLISTED_CHARS = 40
_NAMES = {name.upper(): name for name, _mark in MODEL_IDS.values()}
_PRUSA_NAMES = {given.upper(): name for name in PRUSA_MODELS for given in (name, PRUSA_MAKER + name)}


def full_name(short) -> str:
    """A listed model's short form after its maker's name ("Bambu Lab H2S", "Prusa MK3S+")."""
    return (PRUSA_MAKER if short in PRUSA_MODELS else MAKER) + short


def listed_model(model) -> Optional[str]:
    """A model the relay's tables list, in its short form ("H2S", "A1 mini", "MK3S+"), from its model
    id ("O1S"), its name ("h2s") or the name after the maker's ("Bambu Lab H2S"); None for
    anything else."""
    if not isinstance(model, str):
        return None
    given = model.strip().upper()
    if given in _PRUSA_NAMES:
        return _PRUSA_NAMES[given]
    if given.startswith(MAKER.upper()):
        given = given[len(MAKER):].strip()
    if given in MODEL_IDS:
        return MODEL_IDS[given][0]
    return _NAMES.get(given)


def model_name(model, serial) -> Optional[str]:
    """The printer's model as a person knows it ("H2S"): from its model id, or the model's
    own name, when the table lists it, else from its serial number's first three characters;
    None when neither names one. (The name shown for a printer; its standing reads
    `model_identity`.)"""
    listed = listed_model(model)
    if listed is not None:
        return listed
    if isinstance(serial, str) and serial[:3].upper() in SERIAL_PREFIXES:
        return SERIAL_PREFIXES[serial[:3].upper()][0]
    return None


class ModelIdentity(NamedTuple):
    """Which model a printer is (the other models' details, "The model's identity"):
    `model`, the short form, None when not known; the model the answer names and the one the
    serial's prefix names, each None when it names none; whether the two disagree; and an
    answer no table lists, cleaned and cut to MAX_UNLISTED_CHARS (else None)."""
    model: Optional[str]
    answer_model: Optional[str]
    prefix_model: Optional[str]
    disagrees: bool
    unlisted: Optional[str]


def model_identity(answer, serial=None) -> ModelIdentity:
    """The printer's answer to the model question first; the serial's prefix only with no
    answer. Both known and different: no model, and `disagrees`. An answer no table lists is
    `unlisted`, and the prefix is not read in its place."""
    given = _text(answer, MAX_UNLISTED_CHARS * 4) if isinstance(answer, str) \
        and answer.strip() else None
    answer_model = listed_model(answer)
    prefix_model = SERIAL_PREFIXES[serial[:3].upper()][0] \
        if isinstance(serial, str) and serial[:3].upper() in SERIAL_PREFIXES else None
    if given is None:
        return ModelIdentity(prefix_model, None, prefix_model, False, None)
    if answer_model is None:
        return ModelIdentity(None, None, prefix_model, False,
                             given.strip()[:MAX_UNLISTED_CHARS] or None)
    if prefix_model is not None and prefix_model != answer_model:
        return ModelIdentity(None, answer_model, prefix_model, True, None)
    return ModelIdentity(answer_model, answer_model, prefix_model, False, None)


def model_marks() -> dict:
    """The sync answer's `model_marks`: each serial prefix of the one table, to its model in
    the short form, from which the connector names a printer's model when the printer does
    not answer the model question."""
    return {prefix: name for prefix, (name, _mark) in SERIAL_PREFIXES.items()}


#: PrusaLink's answers likewise, given only to a connector that lists `prusa_link`.
PRUSALINK_UNCHANGED_IGNORED: tuple[tuple[str, str], ...] = (
    ('prusalink.body.printer.temp_nozzle', 'believed: moves while idle'),
    ('prusalink.body.printer.temp_bed', 'believed: moves while idle'),
    ('prusalink.body.printer.axis_z', 'believed: moves at every layer'),
    ('prusalink.body.printer.fan_hotend', 'believed: a fan speed as measured'),
    ('prusalink.body.printer.fan_print', 'believed: a fan speed as measured'),
    ('prusalink.body.job.time_printing', 'read: a count of seconds'),
)


def message_filter(prusalink=False) -> dict:
    """The sync answer's `printer_messages_filter`; with `prusalink`, PrusaLink's paths too."""
    rows = UNCHANGED_IGNORED + (PRUSALINK_UNCHANGED_IGNORED if prusalink else ())
    return {'ignored_paths': [path for path, _mark in rows],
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
    UNIT_KINDS; None for the external spool and for a unit of a kind not listed), and the
    id of the filament profile the printer reports for the spool (`GFG60`), None when it
    reports none."""
    place: dict
    material: Optional[str]
    colour: Optional[str]
    name: Optional[str]
    identified: bool
    loaded: bool
    empty: bool
    unit_kind: Optional[str]
    profile_id: Optional[str] = None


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
    #: The code a print ended with, read from END_FAULT_FIELDS in order (an error of the
    #: print), or None: read only for an ending.
    end_fault: Optional[Fault] = None
    #: Every health report standing, as Faults with their levels, in the printer's order.
    health: tuple = ()
    #: What the report gave, for the log's `printer_ending`: `gcode_state`, `print_error` and
    #: `fail_reason` as given (None when absent; a text cut to MAX_FAIL_REASON_CHARS * 4).
    given: Optional[dict] = field(default=None, compare=False)
    #: The storage card's state (CARD_STATES), and the field it was read from (`aux` or
    #: `home_flag`); None when the report gives neither.
    card: Optional[int] = None
    card_field: Optional[str] = None
    #: Whether the report suggests the printer takes only signed commands, and the field
    #: that says so (`fun` or `flag3`); None when not known.
    signed_only: Optional[bool] = None
    signed_field: Optional[str] = None
    #: The printer's camera: a Camera, CAMERA_OFF, or None when the report names none that can
    #: be read.
    camera: object = None
    #: `print_error` as the printer's unsigned number (None for none), and the mark the printer
    #: gives each pause, the report's `err` (warning_answers.py): `405008072` and `505008072`
    #: were two pauses of one print on one warning, Fri 2026-12-18. That it is new for each
    #: pause is believed from the six seen.
    print_error: Optional[int] = None
    pause_mark: Optional[str] = None
    #: False when the report says the job is not a plain print, one that Bambu Studio and
    #: OrcaSlicer refuse to resume from outside (a laser job; `job_attr` bits 4 to 7 above 1:
    #: believed, from their source).
    plain_print: bool = True
    #: The report's figures are always those of the print it shows, and a print it shows going
    #: is printing: PrusaLink's, which names no stage and tells no preparation.
    own_figures: bool = False


NOTHING = Reading()
#: The sign of a print stopped for a printer that says so in a word of its own (PrusaLink's
#: STOPPED), not by a cancelling code: never shown (deliveries.is_stop_sign).
STOPPED_AT_THE_PRINTER = Fault('STOPPED', 'stopped', 'STOPPED', None)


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
            stage, number = (STAGES[raw].name, STAGES[raw].words), raw
        elif not (_int(raw) and raw in NO_STAGE):
            log('print.stg_cur', raw)
    for name, key, largest, _mark in FIGURES:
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
    values['card'], values['card_field'] = card(printer_report, log)
    values['signed_only'], values['signed_field'] = signed_only(printer_report, log)
    values['camera'] = camera(printer_report, log)
    return Reading(
        stage=stage, stage_number=number, main=main,
        waiting=main in PAUSED_MAIN_STATES or number in WAITING_STAGES,
        fault=fault, serious=serious, all_codes=codes,
        name=name[:MAX_NAME_CHARS] if isinstance(name, str) and name else None,
        nozzle=nozzle(printer_report, log),
        sources=tuple(found) if found is not None else None,
        end_fault=end_fault(printer_report, serial, log),
        health=_health(printer_report, serial),
        given=_given(printer_report), **_pause(printer_report), **values)


_PAUSE_MARK = re.compile(r'[0-9A-F]{9,24}')
JOB_KIND_SHIFT, JOB_KIND_MASK = 4, 0xF


def _pause(report):
    """What a warning answer needs of the report: the error of the print, the mark of the pause
    and whether the job is a plain print. A mark of another form is none, so that no
    answer is offered for it."""
    key = faults.print_error_key(report.get('print_error'))
    mark = report.get('err')
    mark = mark.upper() if isinstance(mark, str) else ''
    kind = report.get('job_attr')
    return {'print_error': int(key, 16) if key else None,
            'pause_mark': mark if _PAUSE_MARK.fullmatch(mark) else None,
            'plain_print': kind is None or (
                _int(kind) and (kind >> JOB_KIND_SHIFT) & JOB_KIND_MASK <= 1)}


def _given(report):
    """`gcode_state`, `print_error` and `fail_reason` as the report gave them, for the log: a
    text cut short, a value of another kind as None."""
    kept = {}
    for name, key in (('main_state', 'gcode_state'), ('print_error', 'print_error'),
                      ('fail_reason', 'fail_reason')):
        value = report.get(key)
        if isinstance(value, str):
            value = value[:MAX_FAIL_REASON_CHARS * 4]
        elif not (_int(value) and abs(value) < 2 ** 32):
            value = None
        kept[name] = value
    return kept


def fail_reason_key(value):
    """The key of a `fail_reason` (decimal digits, "0" for none, as a text or a whole number)
    as eight capital hexadecimal digits, as `print_error`'s; None for none and for any other
    form."""
    if isinstance(value, str) and value.isascii() and value.isdigit() \
            and len(value) <= MAX_FAIL_REASON_CHARS:
        value = int(value)
    if not _int(value) or not 0 <= value < 2 ** 32:
        return None
    return faults.print_error_key(value)


def end_fault(report, serial, log: Callable[[str, object], None] = lambda path, value: None) \
        -> Optional[Fault]:
    """The code a print ended with, from END_FAULT_FIELDS in order: `print_error`, then
    `fail_reason`; an error of the print, or None when neither holds one. A value of another
    form is a line (`print_error`'s is written by the reading of its fault), and read as
    none."""
    if not isinstance(report, dict):
        return None
    for key_name, form, _mark in END_FAULT_FIELDS:
        value = report.get(key_name)
        if value is None:
            continue
        if form == 'integer':
            key = faults.print_error_key(value)
        else:
            key = fail_reason_key(value)
            if key is None and value not in ('0', 0):
                log(f'print.{key_name}', value)
        if key is not None:
            return Fault(key, 'print_error', faults.shown(key), faults.message(serial, key))
    return None


def _health(report, serial):
    """Every readable health report of the report, as Faults with their levels."""
    entries = report.get('hms')
    found = []
    for entry in entries if isinstance(entries, list) else ():
        if not isinstance(entry, dict):
            continue
        key = faults.health_key(entry.get('attr'), entry.get('code'))
        if key is None:
            continue
        fault = Fault(key, 'health', faults.shown(key), faults.message(serial, key),
                      faults.level(entry['code']))
        if fault not in found:
            found.append(fault)
    return tuple(found)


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
# From Orca's source, believed but where marked seen: the units in `ams.ams[]`, each with its
# slots in `tray[]`; the external spool in `vir_slot[]` (seen on the H2S, one entry) or
# `vt_tray`; the one loaded in the extruder's `snow` (seen on the H2S), else `ams.tray_now`;
# whether a slot holds a spool in a bit of `ams.tray_exist_bits`, by the unit's kind.
# Seen Sun 2026-12-06 (13:27 to 14:15 PT and 22:10 PT on; an AMS 2 Pro fitted to the H2S,
# four spools without RFID tags put in one by one and set on the printer's screen): the
# unit `ams.ams[]` with `id` "0" and its four slots `tray[]` with `id` "0" to "3", as text;
# `vir_slot` still one entry beside the AMS, `vt_tray` absent; an empty slot sending only
# its `id` and `state` 0, its presence bit clear; a spool fed in whose material the printer
# has not filled sending the same, with `state` 9 and its presence bit set (read as empty).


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


#: The kinds of unit, each believed from Orca's `DevFilaSystem.cpp` (v2.4.2 and main) but
#: `ams_2_pro`'s kind, numbers, slots and presence bits, seen Sun 2026-12-06 on the H2S: its
#: `info` an eight-digit hexadecimal text whose low four bits are 3, unit 0, four slots,
#: `tray_exist_bits` hexadecimal text going "0", "2", "3", "7", "f" as spools went into slots
#: 1, 0, 2 and 3, `ams_exist_bits` "1"; a start naming unit 0 slot 0 (`use_ams` true,
#: `ams_mapping` [0]) seen Sun 2026-12-13, the H2S drawing from that slot; other slots and
#: units believed. A slot's presence: for a unit of a kind below 4, bit
#: `unit * 4 + slot` of `tray_exist_bits`; for an AMS HT unit (128 to 135, one slot), bit
#: `16 + unit - 128` of `tray_exist_bits` (`ams_exist_bits` bit `4 + unit - 128` says only
#: whether the unit itself is there).
UNIT_KINDS: dict[str, UnitKind] = {
    'ams': UnitKind((1,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True, without_info=True),
    'ams_lite': UnitKind((2,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True),
    'ams_2_pro': UnitKind((3,), range(0, 4), 4, 'tray_exist_bits', 0, 4, True),
    'ams_ht': UnitKind((4,), range(128, 136), 1, 'tray_exist_bits', 16, 1, True,
                       without_info=True),
}
UNIT_INFO_KIND_MASK = 0xF
#: `ams.tray_now`: nothing loaded, the external spool; 128 to 135 an AMS HT unit's one slot;
#: 0 to 15 unit `n >> 2`, slot `n & 3`. Seen Sun 2026-12-06, as text: "255" with nothing
#: loaded, "0" to "3" while the AMS fed unit 0's slots, each beside `snow` naming the same
#: slot but for one report ("0" beside `snow` 1, a slot changing); and "0" beside `snow`
#: 0xFF00 while the external spool was loaded with the AMS fitted, which alone would read as
#: slot 0: `tray_now` is never read when `snow` is there. 254 and 128 to 135 believed.
TRAY_NOW_NOTHING, TRAY_NOW_EXTERNAL = 255, 254
TRAY_NOW_HT = range(128, 136)
TRAY_NOW_SLOTS = range(0, 16)
#: The extruder's `snow`: the unit in bits 8 to 15, the slot in bits 0 to 7; these units are
#: the external spool, and this value is nothing loaded. Seen on the H2S: 0xFF00 the external
#: spool (Sat 2026-12-05), 0xFFFF nothing loaded and 0 to 3 unit 0's slots (Sun 2026-12-06);
#: a print's own loading seen Sun 2026-12-13: `tray_tar` and `star`, then `snow`, then
#: `tray_now` naming the slot in the change of filament, and all back to nothing in the last
#: layer. 254 as the external spool's unit believed.
SNOW_NOTHING = 0xFFFF
SNOW_EXTERNAL_UNITS = frozenset({254, 255})
#: A slot's fields: its material, colour and name, and the fields whose value, not all
#: zeros, says the printer read the spool's tag. Seen Sun 2026-12-06 for spools without a
#: tag, in the AMS and the external spool alike: `tray_type` the material set on the
#: printer's screen (the printer fills "PLA" by itself when a spool without a tag is fed),
#: `tray_color` eight hexadecimal digits RRGGBBAA, alpha "FF", the same as `cols[0]`,
#: `tray_sub_brands` "", `tag_uid` 16 zeros and `tray_uuid` 32 zeros (while
#: `ams.tray_is_bbl_bits` said "f": not a sign of a tag). A colour of a spool without a tag is
#: the printer's colour for that slot or one set on its screen; nothing in the report tells
#: the two apart. A tag read, and a spool's name, are believed. A material set on the screen
#: is read as a tag's is: `identified` only says whether a tag was read.
MATERIAL_FIELD, COLOUR_FIELD, SPOOL_NAME_FIELD = 'tray_type', 'tray_color', 'tray_sub_brands'
IDENTIFIED_FIELDS = ('tray_uuid', 'tag_uid')
#: The id of the filament profile the printer reports for a spool. Seen Sun 2026-12-06 for
#: spools without a tag: `GFG60` once PETG was set on the printer's screen, `GFL99` where the
#: printer filled PLA by itself, `GFA05` for a slot set earlier; `GFG99` for a slot set on the
#: screen to Generic PETG (Sun 2026-12-13); a tagged spool's believed
#: (Orca's source) to be its own profile's. Named by the contract's table of filament profile
#: names (plate_fit.PROFILE_NAMES).
PROFILE_ID_FIELD = 'tray_info_idx'
#: The most characters kept of a material, of a spool's name and of a filament profile's id,
#: and the most units and slots read.
MAX_MATERIAL_CHARS, MAX_SPOOL_NAME_CHARS, MAX_PROFILE_ID_CHARS = 16, 40, 16
MAX_UNITS, MAX_SLOTS = 16, 16
_HEX_COLOUR = re.compile(r'[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?')
_HEX = re.compile(r'[0-9A-Fa-f]{1,16}')
_HEX_ANY = re.compile(r'[0-9A-Fa-f]{1,32}')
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
        identified=_identified(slot), loaded=False, empty=empty, unit_kind=kind,
        profile_id=_text(slot.get(PROFILE_ID_FIELD), MAX_PROFILE_ID_CHARS))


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
    """The place of the source loaded in the nozzle: from the current extruder's `snow` when
    the report holds one, else from `ams.tray_now`; None for nothing loaded or not known.

    `snow` wins, as in Orca, which reads the `device` subtree after the flat fields. Seen Sat
    2026-12-05: the H2S, with no AMS and the external spool loaded, sends `snow` 0xFF00
    (external) beside `tray_now` "0", which alone would read as the AMS's first slot."""
    device = report.get('device')
    extruder = _current_extruder(device) if isinstance(device, dict) else None
    snow = extruder.get('snow') if extruder is not None else None
    if snow is not None:
        if not _int(snow) or not 0 <= snow <= 0xFFFF:
            log('print.device.extruder.info[].snow', snow)
            return None
        if snow == SNOW_NOTHING:
            return None
        if snow >> 8 in SNOW_EXTERNAL_UNITS:
            return _EXTERNAL
        return {'kind': 'ams', 'unit': snow >> 8, 'slot': snow & 0xFF}
    raw = body.get('tray_now') if body is not None else None
    if raw is None:
        return None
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
    # A loaded place no listed source has (the X1 Carbon's `snow` 0xFF, claim) marks none
    # loaded, and writes no line: it is a form of nothing loaded, not a value not known.
    return [replace(source, loaded=True) if source.place == loaded else source
            for source in found]


# -- the storage card and the signing bits (the other models' details, "The relay's
# reading"; every row believed: Orca's source, and a community library for the signing) ---

#: The storage card's states, as Orca 2.4.2's `SdcardState` (DevStorage.h) numbers them:
#: src, read Wed 2026-12-16; believed for every printer.
CARD_STATES = {0: 'none', 1: 'normal', 2: 'abnormal', 3: 'read_only'}
#: Where the state is: two bits of `aux` when the report sends `aux`, else two bits of
#: `home_flag` (Orca 2.4.2 DeviceManager.cpp, src; believed). The H2S sends both (`aux` as
#: hexadecimal text, `home_flag` as a signed integer, seen Sat 2026-12-05), and needs no card.
CARD_FIELDS = (('aux', 12), ('home_flag', 8))
CARD_MASK = 0b11
#: The bit of `fun` that ha-bambulab reads as "signed commands required", and the bit of
#: `flag3` read in its place when `fun` is empty (claim: ha-bambulab pybambu, main, read Wed
#: 2026-12-16). The H2S's `fun` has the bit clear (seen Sat 2026-12-05, in Developer Mode).
FUN_SIGNED_BIT = 0x20000000
FLAG3_SIGNED_BIT = 0x10
_SIGNED_32 = range(-(2 ** 31), 0)


def card(report, log: Callable[[str, object], None] = lambda path, value: None) -> tuple:
    """(the storage card's state, the field it was read from), or (None, None) when the
    report gives neither field, or gives the first it holds in a form not known (a line)."""
    if not isinstance(report, dict):
        return None, None
    for name, shift in CARD_FIELDS:
        if name not in report:
            continue
        value = report.get(name)
        if _int(value) and value in _SIGNED_32:
            value += 2 ** 32                          # a signed 32-bit integer, as the H2S's
        bits = _bits(value, f'print.{name}', log) if value is not None else None
        if bits is None:
            if value is None:
                log(f'print.{name}', value)
            return None, None
        return (bits >> shift) & CARD_MASK, name
    return None, None


def signed_only(report, log: Callable[[str, object], None] = lambda path, value: None) -> tuple:
    """(whether the report suggests the printer takes only signed commands, the field that
    says so): `fun`, read as hexadecimal, when it is given and not empty; else `flag3`.
    (None, None) when neither says, or `fun` is of another form (a line)."""
    if not isinstance(report, dict):
        return None, None
    fun = report.get('fun')
    if fun is not None and fun != '':
        if not (isinstance(fun, str) and _HEX_ANY.fullmatch(fun)):
            log('print.fun', fun)
            return None, None
        return bool(int(fun, 16) & FUN_SIGNED_BIT), 'fun'
    flag3 = report.get('flag3')
    if _int(flag3) and flag3 >= 0:
        return bool(flag3 & FLAG3_SIGNED_BIT), 'flag3'
    return None, None


# -- the camera ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Camera:
    """Where the printer's camera answers, less the printer's address: `form` is the camera's
    form in the contract with the connector."""

    form: str
    port: int
    path: str


#: The report says that the printer does not share its camera (LAN Only Liveview off).
CAMERA_OFF = 'off'
#: What `ipcam.rtsp_url` reads then. BELIEVED (OpenBambuAPI, from an H2S and an H2D, and how
#: OrcaSlicer reads it); never seen from the owner's H2S, whose camera is shared.
CAMERA_OFF_WORDS = frozenset({'disable'})
#: The address of a camera that is shared, `rtsps://<address>:322/streaming/live/1`: SEEN from
#: the H2S in every report since Sat 2026-12-05. That the X1, P2S and other H2 models give the
#: same is BELIEVED. A P1 or an A1 gives none: its camera has another form, not read here.
_CAMERA_URL = re.compile(r'(rtsps)://(?:\[[0-9a-fA-F:.]+\]|[^/:\[\]@\s]+)(?::([0-9]{1,5}))?'
                         r'(/[A-Za-z0-9_./-]{0,100})')
_CAMERA_PORT = 322


def camera(report, log: Callable[[str, object], None] = lambda path, value: None):
    """The camera the report names: a Camera, CAMERA_OFF, or None. An address of a form not
    known makes a line that holds its scheme only, never the address."""
    about = report.get('ipcam') if isinstance(report, dict) else None
    url = about.get('rtsp_url') if isinstance(about, dict) else None
    if url is None or url == '':
        return None
    if isinstance(url, str) and url in CAMERA_OFF_WORDS:
        return CAMERA_OFF
    found = _CAMERA_URL.fullmatch(url) if isinstance(url, str) else None
    port = int(found[2] or _CAMERA_PORT) if found else 0
    if not 1 <= port <= 65535:
        log('print.ipcam.rtsp_url',
            url.partition(':')[0][:16] if isinstance(url, str) else type(url).__name__)
        return None
    return Camera(found[1], port, found[3])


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
        if steps and reading.own_figures:
            self.figures_given = True
        kind = stage_class(reading.stage_number) if reading.stage is not None else None
        if steps and kind == PREPARING and not reading.layer:
            # The print file's start instructions are running: its first `M73 P0 R<minutes>`,
            # at the file's head, came before them, so the figures are this print's own. Only
            # at layer 0 (or none): a layer above 0 beside a stage of the preparation may be
            # the previous print's, left over (seen in PREPARE: 68 of the new 74).
            self.figures_given = True
        # A stage is the printer's step now, claimed by the file it runs (the H2S reports -1
        # in PREPARE and after FINISH), unlike the figures, which stay until the new file's
        # first M73: so a stage seen while the printer shows this print is this print's.
        if steps and kind in (PREPARING, PRINTING) and reading.stage[0] not in self.stages:
            self.stages = self.stages + [reading.stage[0]]

    def printing_begun(self, reading: Reading) -> bool:
        """Has the printer said it prints this print's layers: a stage of the class printing
        seen, or a layer of at least 1 among figures that are this print's (for a printer
        that reports no stage). Once a stage of the class printing is seen, for the rest of
        the print, so that a stage of the class preparing between layers (a filament change)
        or no stage at the very end (seen on the H2S) is still printing."""
        if reading.own_figures or any(class_of_name(name) == PRINTING for name in self.stages):
            return True
        return self.figures_given and reading.layer is not None and reading.layer >= 1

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
