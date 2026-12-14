"""The relay's reading of the printer's report (`printer_reading.py`): the stages, the wait,
the fault given, how serious it is, the figures, and the lines for what it cannot read."""

import json

import pytest

from penguin_delivery_relay import faults
from penguin_delivery_relay import printer_reading as pr
from penguin_delivery_relay import relay as relay_module

H2S = '0930000A0000001'          # the first three characters name the model's table
PLATE = 0x05008061               # "No print plate detected. ..." in the H2S's table
#: A health report of level 1 in the H2S's table: the heated bed's heater.
BED_ATTR, BED_CODE = 0x03000100, 0x00010001
#: The same module, level 3 (a notice the table holds), and level 4 (one it does not).
NOTICE_CODE, INFO_CODE = 0x00030008, 0x00040001

#: The stage names and words the connector's table held at the commit before PR-9's
#: change to the connector (`PRINTER_STAGES` of `printer.py` at 04e9abf): frozen here, so
#: that no word is lost in the move to the relay.
CONNECTORS_STAGES = {
    0: ('printing', 'Printing'), 1: ('leveling_bed', 'Levelling the bed'),
    2: ('heating_bed', 'Heating the bed'), 3: ('sweeping', 'Sweeping the axes'),
    4: ('changing_filament', 'Changing filament'), 5: ('paused', 'Paused'),
    6: ('paused_filament_runout', 'Paused: the filament ran out'),
    7: ('heating_nozzle', 'Heating the nozzle'),
    8: ('calibrating_extrusion', 'Calibrating extrusion'), 9: ('scanning_bed', 'Scanning the bed'),
    10: ('inspecting_first_layer', 'Inspecting the first layer'),
    11: ('identifying_plate', 'Checking the build plate'),
    12: ('calibrating_lidar', 'Calibrating the camera'), 13: ('homing', 'Homing'),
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
    26: ('paused_ams_lost', 'Paused: the AMS was lost'), 27: ('paused_fan', 'Paused: a fan is too slow'),
    28: ('paused_chamber_temperature', 'Paused: chamber temperature fault'),
    29: ('cooling_chamber', 'Cooling the chamber'), 30: ('paused_by_gcode', 'Paused by the print file'),
    31: ('motor_noise_showoff', 'Testing the motors'),
    32: ('paused_nozzle_covered', 'Paused: filament is covering the nozzle'),
    33: ('paused_cutter', 'Paused: the filament cutter failed'),
    34: ('paused_first_layer', 'Paused: a first layer problem'),
    35: ('paused_nozzle_clog', 'Paused: the nozzle may be clogged'), 255: ('idle', 'Idle'),
}
#: The connector's waiting stages at the same commit.
CONNECTORS_WAITING = {5, 6, 16, 17, 20, 21, 23, 26, 27, 28, 30, 32, 33, 34, 35}


class Lines(list):
    def __call__(self, path, value):
        self.append((path, value))


@pytest.fixture
def lines():
    return Lines()


def read(report, lines, serial=H2S):
    return pr.read(report, serial, lines)


def test_the_stage_table_keeps_every_name_and_word_the_connectors_table_held():
    """But stage 29, the chamber's preparation (cooling it only below a target of 40 °C), and
    255, which is no stage (an idle P1 or A1)."""
    kept = {number: (row.name, row.words) for number, row in pr.STAGES.items()
            if number in CONNECTORS_STAGES}
    assert kept == {n: v for n, v in CONNECTORS_STAGES.items() if n not in (29, 255)} | {
        29: ('preparing_chamber', 'Preparing the chamber')}
    assert 255 in pr.NO_STAGE and 255 not in pr.STAGES
    assert pr.WAITING_STAGES == CONNECTORS_WAITING


def test_every_stage_has_a_class_and_a_mark_and_its_own_name():
    for number, row in pr.STAGES.items():
        assert row.kind in pr.STAGE_CLASSES, number
        assert row.mark.startswith(('seen ', 'believed: ')), number
    names = [row.name for number, row in pr.STAGES.items() if number != 18]
    assert len(names) == len(set(names))          # 12 and 18 are both the camera's
    assert [n for n, row in pr.STAGES.items() if row.kind == pr.PRINTING] == [0]
    assert set(range(36, 78)) | {82} <= set(pr.STAGES)


def test_the_stages_of_the_first_real_print_are_marked_seen():
    """The H2S's first real print, Sat 2026-12-05: -1, then 29, 13, 4, 8, 14, 1, 3, then 0."""
    for number in (29, 13, 4, 8, 14, 1, 3, 0):
        assert pr.STAGES[number].mark.startswith('seen Sat 2026-12-05'), number
    assert pr.NO_STAGE[-1].startswith('seen Sat 2026-12-05')
    for state in ('PREPARE', 'RUNNING', 'FINISH'):
        assert pr.MAIN_STATES[state].startswith('seen Sat 2026-12-05'), state


def test_the_readings_of_the_first_print_from_the_ams_are_marked_seen():
    """The first print from the AMS, Sun 2026-12-13 (docs/orchestration/printer/
    h2s-messages.md): the idle printer before the send read IDLE."""
    assert pr.MAIN_STATES['IDLE'].startswith('seen Sun 2026-12-13')


@pytest.mark.parametrize('number, kind', [(0, 'printing'), (13, 'preparing'),
                                          (29, 'preparing'), (49, 'preparing'),
                                          (16, 'waiting_for_person'), (-1, None), (255, None),
                                          (999, None), ('13', None)])
def test_each_stage_reads_as_its_class(number, kind):
    assert pr.stage_class(number) == kind


def test_a_listed_stage_gives_its_name_and_words(lines):
    reading = read({'gcode_state': 'RUNNING', 'stg_cur': 2}, lines)
    assert reading.stage == ('heating_bed', 'Heating the bed')
    assert not reading.waiting and lines == []


def test_an_unlisted_stage_gives_no_words_and_one_line(lines):
    reading = read({'gcode_state': 'RUNNING', 'stg_cur': -2}, lines)
    assert reading.stage is None
    assert lines == [('print.stg_cur', -2)]


def test_the_idle_h2ss_stage_minus_one_is_no_stage_and_no_line(lines):
    """Seen Sat 2026-12-05: every idle report of the H2S, `gcode_state` `FINISH`."""
    reading = read({'gcode_state': 'FINISH', 'stg_cur': -1}, lines)
    assert reading.stage is None and reading.stage_number is None
    assert not reading.waiting and lines == []
    assert pr.NO_STAGE[-1].startswith('seen Sat 2026-12-05')


def test_a_waiting_stage_or_a_paused_main_state_is_a_wait(lines):
    assert read({'gcode_state': 'RUNNING', 'stg_cur': 6}, lines).waiting
    assert read({'gcode_state': 'PAUSE', 'stg_cur': 0}, lines).waiting
    assert not read({'gcode_state': 'RUNNING', 'stg_cur': 0}, lines).waiting


def test_the_error_of_the_print_wins_over_health_reports(lines):
    reading = read({'print_error': PLATE,
                    'hms': [{'attr': BED_ATTR, 'code': BED_CODE}]}, lines)
    assert reading.fault == pr.Fault(
        '05008061', 'print_error', '0500-8061',
        'No print plate detected. Please make sure it is placed correctly.')
    assert reading.fault.as_object() == {
        'code': '0500-8061', 'kind': 'print_error',
        'message': 'No print plate detected. Please make sure it is placed correctly.'}
    assert reading.all_codes == ('0500-8061', '0300-0100-0001-0001')


def test_of_several_health_reports_the_most_serious_is_given(lines):
    reading = read({'print_error': 0,
                    'hms': [{'attr': BED_ATTR, 'code': INFO_CODE},
                            {'attr': BED_ATTR, 'code': BED_CODE},
                            {'attr': BED_ATTR, 'code': NOTICE_CODE}]}, lines)
    assert reading.fault.kind == 'health'
    assert reading.fault.code_shown == '0300-0100-0001-0001'
    assert reading.fault.level == 1
    assert reading.fault.message.startswith('The heatbed temperature is abnormal')
    assert lines == []


@pytest.mark.parametrize('hms', [{'attr': BED_ATTR, 'code': BED_CODE}, 'none', 7])
def test_hms_that_is_not_a_list_gives_no_fault_and_one_line(lines, hms):
    reading = read({'hms': hms}, lines)
    assert reading.fault is None and not reading.serious
    assert [path for path, _value in lines] == ['print.hms']


def test_an_entry_of_hms_in_a_form_not_known_is_passed_over_with_a_line(lines):
    reading = read({'hms': [[BED_ATTR, BED_CODE], {'attr': BED_ATTR, 'code': NOTICE_CODE}]},
                   lines)
    assert reading.fault.code_shown == '0300-0100-0003-0008'
    assert lines == [('print.hms[]', [BED_ATTR, BED_CODE])]


def test_a_printers_report_of_none_reads_as_nothing_known(lines):
    assert read(None, lines) == pr.NOTHING
    assert lines == []


def test_a_printers_report_that_is_not_an_object_reads_as_nothing_known(lines):
    assert read(['print'], lines) == pr.NOTHING
    assert lines == [('print', ['print'])]


@pytest.mark.parametrize('key, value', [
    ('mc_percent', '42'), ('mc_percent', 42.5), ('mc_percent', True), ('mc_percent', 101),
    ('mc_percent', -1), ('layer_num', '3'), ('total_layer_num', [59]),
    ('mc_remaining_time', None), ('stg_cur', '2'), ('stg_cur', True),
    ('print_error', '05008061'), ('print_error', 2 ** 40), ('gcode_state', 'WARMING'),
    ('gcode_state', 7), ('subtask_name', 12),
    # A list or an object for every key read: an unhashable value must not reach a lookup.
    *[(key, value) for key in ('gcode_state', 'stg_cur', 'mc_percent', 'layer_num',
                               'total_layer_num', 'mc_remaining_time', 'print_error',
                               'subtask_name', 'hms')
      for value in ([], {}, ['RUNNING'], {'a': 1})],
])
def test_every_value_outside_its_type_reads_as_not_known(lines, key, value):
    reading = read({key: value}, lines)
    assert (reading.percent, reading.layer, reading.total_layers, reading.remaining_min,
            reading.stage, reading.fault, reading.main, reading.name) == (None,) * 8
    assert len(lines) <= 1


def test_the_figures_are_read_as_reported(lines):
    reading = read({'mc_percent': 34, 'layer_num': 20, 'total_layer_num': 59,
                    'mc_remaining_time': 41, 'subtask_name': 'Gusset_Plate'}, lines)
    assert (reading.percent, reading.layer, reading.total_layers,
            reading.remaining_min) == (34, 20, 59, 41)
    assert reading.name == 'Gusset_Plate'


def test_a_layer_count_of_0_is_not_known(lines):
    assert read({'total_layer_num': 0}, lines).total_layers is None


def test_the_fail_reason_row_is_marked_and_read(lines):
    rows = {name: (form, mark) for name, form, mark in pr.END_FAULT_FIELDS}
    # print_error first, then fail_reason: the order the ending's code is looked for in.
    assert [name for name, _form, _mark in pr.END_FAULT_FIELDS] == ['print_error', 'fail_reason']
    form, mark = rows['fail_reason']
    assert form == 'decimal text'
    assert mark.startswith('seen Sat 2026-12-05 for a stop') and 'believed for a failure' in mark
    # Decimal digits, "0" none; print_error wins when it holds a code.
    assert read({'fail_reason': '50348044'}, lines).end_fault.code_shown == '0300-400C'
    assert read({'fail_reason': '0'}, lines).end_fault is None
    assert read({'print_error': 0x03004001, 'fail_reason': '50348044'},
                lines).end_fault.code_shown == '0300-4001'
    assert read({'print_error': 0, 'fail_reason': '50348044'},
                lines).end_fault.code_shown == '0300-400C'
    assert lines == []
    # Read only for an ending: never the print's fault.
    reading = read({'print_error': 0, 'fail_reason': '50348044', 'hms': []}, lines)
    assert (reading.fault, reading.serious) == (None, False)
    # Any other form reads as none, with a line.
    for value in ('0x0300400C', '-1', '12345678901', [], 'ABC'):
        assert read({'fail_reason': value}, lines).end_fault is None
    assert [path for path, _value in lines] == ['print.fail_reason'] * 5


@pytest.mark.parametrize('level_code, serious', [
    (BED_CODE, True), (0x00020001, True), (NOTICE_CODE, False), (INFO_CODE, False)])
def test_serious_is_a_health_report_of_level_1_or_2(lines, level_code, serious):
    reading = read({'hms': [{'attr': BED_ATTR, 'code': level_code}]}, lines)
    assert reading.serious is serious
    assert reading.fault.level == faults.level(level_code)


def test_serious_is_an_error_of_the_print_whatever_its_code(lines):
    assert read({'print_error': PLATE}, lines).serious
    assert not read({'print_error': 0, 'hms': []}, lines).serious


def test_a_code_the_table_lacks_or_a_model_with_no_table_is_the_code_alone(lines):
    assert read({'print_error': 0x0500FFFF}, lines).fault.message is None
    no_table = read({'print_error': PLATE}, lines, serial='ZZZ0000')
    assert no_table.fault.as_object() == {'code': '0500-8061', 'message': None,
                                          'kind': 'print_error'}


def test_a_previous_connectors_error_text_is_a_code_alone():
    assert pr.fault_from_text('PRINT_ERROR_0500400E').as_object() == {
        'code': '0500-400E', 'message': None, 'kind': 'print_error'}
    assert pr.fault_from_text('HMS_0300_0100_0001_0007').as_object() == {
        'code': '0300-0100-0001-0007', 'message': None, 'kind': 'health'}
    for text in (None, '', 'jam', 'PRINT_ERROR_05'):
        assert pr.fault_from_text(text) is None


# --- the marks of this print ------------------------------------------------------------

def figures(percent=None, layer=None, total=None, stage=None):
    return pr.Reading(percent=percent, layer=layer, total_layers=total,
                      stage=pr.STAGES.get(stage), stage_number=stage)


def test_the_first_figures_are_never_this_prints():
    seen = pr.Seen()
    seen.take(figures(100, 59, 59))
    assert seen.figures_first == {'percent': 100, 'layer': 59}
    assert not seen.figures_given
    seen.take(figures(0, 0, 59))
    assert not seen.figures_given
    seen.take(figures(1, 0, 59))
    assert seen.figures_given
    seen.take(figures(None, None, None))
    assert seen.figures_given                     # for the rest of the print


def test_a_stage_of_the_preparation_gives_the_figures_and_printing_begins_at_the_stage_printing():
    seen = pr.Seen()
    seen.take(figures(0, 68, 74, stage=-1))
    assert not seen.figures_given                 # no stage yet: maybe the previous print's
    seen.take(figures(0, 0, 74, stage=13))
    assert seen.figures_given and not seen.printing_begun(figures(0, 0, 74, stage=13))
    seen.take(figures(27, 0, 74, stage=0))
    assert seen.stages == ['homing', 'printing']
    for later in (figures(99, 74, 74, stage=-1), figures(50, 30, 74, stage=4)):
        assert seen.printing_begun(later)         # for the rest of the print


@pytest.mark.parametrize('first, left_over', [
    (figures(34, 20, 59), figures(34, 20, 59, stage=4)),
    (figures(100, 68, 68), figures(0, 68, 74, stage=13))])
def test_a_stage_of_the_preparation_beside_a_layer_above_0_gives_no_figures(first, left_over):
    """A previous print's layer may stand beside a stage (seen in PREPARE: 68 of the new 74)."""
    seen = pr.Seen()
    seen.take(first)
    seen.take(left_over)
    assert not seen.figures_given


def test_steps_false_marks_no_stage_and_gives_no_figures():
    seen = pr.Seen()
    seen.take(figures(0, 0, 74, stage=13), steps=False)
    assert seen.stages == [] and not seen.figures_given


def test_without_stages_a_layer_of_this_prints_begins_the_printing():
    seen = pr.Seen()
    seen.take(figures(100, 59, 59))
    seen.take(figures(1, 1, 48))
    assert seen.figures_given and seen.printing_begun(figures(1, 1, 48))
    assert not seen.printing_begun(figures(1, 0, 48))


def test_a_reading_with_no_figure_sets_no_first_figures():
    seen = pr.Seen()
    seen.take(figures())
    assert seen.figures_first is None
    seen.take(figures(34, 20, 59))
    assert seen.figures_first == {'percent': 34, 'layer': 20} and not seen.figures_given


@pytest.mark.parametrize('first', [figures(None, 20, 59), figures(34, None, None)])
def test_a_first_reading_with_one_figure_does_not_give_the_previous_prints_other(first):
    # A report still being merged after a reconnection holds one figure; the next reading,
    # still the previous print's (stopped at 34 percent, layer 20 of 59), holds both.
    seen = pr.Seen()
    seen.take(first)
    seen.take(figures(34, 20, 59))
    assert not seen.figures_given
    assert seen.figures_first == {'percent': 34, 'layer': 20}
    seen.take(figures(34, 20, 59))
    assert not seen.figures_given
    seen.take(figures(35, 20, 59))
    assert seen.figures_given


def test_a_stage_is_marked_once_in_the_order_first_read_and_no_wait_or_idle():
    seen = pr.Seen()
    for stage in (13, 2, 5, 2, 7, 255, 0, 0):
        seen.take(figures(stage=stage))
    assert seen.stages == ['homing', 'heating_bed', 'heating_nozzle', 'printing']
    seen.take(figures(stage=14), steps=False)
    assert 'cleaning_nozzle' not in seen.stages


def test_the_marks_go_to_the_record_and_back():
    seen = pr.Seen(['heating_bed'], {'percent': 100, 'layer': 48}, True)
    assert pr.Seen.from_record(seen.as_record()) == seen
    assert pr.Seen().as_record() == {}
    assert pr.Seen.from_record({'printer_stages_seen': 'x', 'figures_first': 3,
                                'figures_given': 'yes'}) == pr.Seen()


# --- what the relay keeps of a sync's report ------------------------------------------------

def sized(total):
    """A printer's report whose compact JSON is `total` bytes."""
    report = {'gcode_state': 'RUNNING', 'pad': ''}
    report['pad'] = 'x' * (total - len(json.dumps(report, separators=(',', ':'))))
    return report


def test_the_snapshot_keeps_the_printers_report_up_to_its_bound():
    whole = sized(relay_module.MAX_PRINTER_REPORT_BYTES)
    kept = relay_module.bounded_snapshot({'state': 'running', 'printer_report': whole,
                                          'printer_report_cut': False})
    assert kept['printer_report'] == whole and kept['printer_report_cut'] is False
    over = sized(relay_module.MAX_PRINTER_REPORT_BYTES + 1)
    kept = relay_module.bounded_snapshot({'state': 'running', 'printer_report': over,
                                          'printer_report_cut': 'yes'})
    assert kept['printer_report'] is None and kept['printer_report_cut'] is False


@pytest.mark.parametrize('report', [None, [], 'print', {'x': float('nan')}])
def test_a_printers_report_that_is_not_a_plain_object_is_kept_as_none(report):
    kept = relay_module.bounded_snapshot({'state': 'idle', 'printer_report': report})
    assert kept['printer_report'] is None


def test_a_snapshot_without_a_report_keeps_no_report():
    assert 'printer_report' not in relay_module.bounded_snapshot({'state': 'idle'})


# --- the lines ---------------------------------------------------------------------------

class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_the_nozzle_and_the_sources_of_a_report_reach_the_reading(lines):
    reading = read({'nozzle_diameter': 0.6, 'nozzle_type': 'HH01',
                    'vt_tray': {'id': '254', 'tray_type': 'PLA'}}, lines)
    assert reading.nozzle == pr.Nozzle(0.6, 'high_flow')
    assert [s.material for s in reading.sources] == ['PLA']
    assert pr.NOTHING.nozzle is None and pr.NOTHING.sources is None


def test_an_unread_path_is_logged_at_most_once_an_hour_with_its_value_cut():
    written, clock = [], Clock()
    unread = pr.Unread(lambda **fields: written.append(fields), clock)
    note = unread.for_printer(connector='d1')
    note('print.stg_cur', 'x' * 100)
    note('print.stg_cur', 7)
    note('print.hms', 'y')
    clock.now += pr.UNREAD_EVERY_S - 1
    note('print.stg_cur', 8)
    unread.for_printer(connector='d2')('print.stg_cur', 9)
    clock.now += 1
    note('print.stg_cur', 10)
    assert written == [
        {'path': 'print.stg_cur', 'value': 'x' * 60, 'connector': 'd1'},
        {'path': 'print.hms', 'value': 'y', 'connector': 'd1'},
        {'path': 'print.stg_cur', 'value': '9', 'connector': 'd2'},
        {'path': 'print.stg_cur', 'value': '10', 'connector': 'd1'}]


# --- the nozzle (PR-13; every form believed, from Orca's source: the log held none) --------

def new_form(diameter=0.6, kind='HH01', *, hnow=0, nozzles=None, state=None):
    """The nested form: the nozzles in `device.nozzle.info`, the extruder's current one in
    `device.extruder.info[].hnow`."""
    extruder = {'id': 0, 'hnow': hnow}
    device = {'nozzle': {'info': nozzles if nozzles is not None
                         else [{'id': 0, 'type': kind, 'diameter': diameter}]},
              'extruder': {'info': [extruder]}}
    if state is not None:
        device['extruder']['state'] = state
    return {'device': device}


def test_the_plain_fields_give_the_nozzle(lines):
    assert pr.nozzle({'nozzle_diameter': 0.4, 'nozzle_type': 'HS01'}, lines) == \
        pr.Nozzle(0.4, 'standard')
    assert lines == []


def test_the_new_form_gives_the_extruders_current_nozzle(lines):
    report = new_form(nozzles=[{'id': 0, 'type': 'HS01', 'diameter': 0.4},
                               {'id': 1, 'type': 'HH01', 'diameter': 0.6}], hnow=1)
    assert pr.nozzle(report, lines) == pr.Nozzle(0.6, 'high_flow')


def test_the_new_form_with_one_nozzle_and_no_extruder_gives_that_one(lines):
    report = {'device': {'nozzle': {'info': [{'id': 0, 'type': 'HS01', 'diameter': 0.4}]}}}
    assert pr.nozzle(report, lines) == pr.Nozzle(0.4, 'standard')


def test_the_current_extruder_is_read_from_its_state(lines):
    report = new_form(nozzles=[{'id': 0, 'type': 'HS01', 'diameter': 0.4},
                               {'id': 1, 'type': 'HH01', 'diameter': 0.6}])
    report['device']['extruder'] = {'state': 1 << 4, 'info': [
        {'id': 0, 'hnow': 0}, {'id': 1, 'hnow': 1}]}
    assert pr.nozzle(report, lines) == pr.Nozzle(0.6, 'high_flow')


def test_the_new_form_wins_over_the_plain_fields(lines):
    report = dict(new_form(0.6, 'HH01'), nozzle_diameter=0.4, nozzle_type='HS01')
    assert pr.nozzle(report, lines) == pr.Nozzle(0.6, 'high_flow')


def test_a_new_form_that_cannot_be_read_leaves_the_plain_fields(lines):
    report = {'device': {'nozzle': ['x']}, 'nozzle_diameter': 0.4, 'nozzle_type': 'HS01'}
    assert pr.nozzle(report, lines) == pr.Nozzle(0.4, 'standard')
    assert lines == [('print.device.nozzle', ['x'])]


def test_a_plain_name_gives_no_flow(lines):
    """Review Focus 3: `hardened_steel` names the metal, not the flow; never standard."""
    assert pr.nozzle({'nozzle_diameter': 0.4, 'nozzle_type': 'hardened_steel'}, lines) == \
        pr.Nozzle(0.4, None)
    assert lines == []


def test_a_plain_name_with_flag3_bits_10_to_12_clear_gives_no_flow(lines):
    report = {'nozzle_diameter': 0.4, 'nozzle_type': 'hardened_steel',
              'flag3': (1 << 13) | (1 << 9) | 1}
    assert pr.nozzle(report, lines).flow is None


@pytest.mark.parametrize('bit', [10, 11, 12])
def test_flag3_with_a_bit_of_10_to_12_set_says_high_flow(lines, bit):
    report = {'nozzle_diameter': 0.4, 'nozzle_type': 'hardened_steel', 'flag3': 1 << bit}
    assert pr.nozzle(report, lines).flow == 'high_flow'


@pytest.mark.parametrize('letter, flow', [
    ('S', 'standard'), ('A', 'standard'), ('X', 'standard'),
    ('H', 'high_flow'), ('E', 'high_flow'), ('U', 'high_flow'), ('B', 'high_flow')])
def test_each_flow_letter(lines, letter, flow):
    assert pr.nozzle({'nozzle_type': f'H{letter}01', 'nozzle_diameter': 0.4}, lines).flow == flow
    assert pr.nozzle(new_form(kind=f'H{letter}01'), lines).flow == flow


def test_a_four_character_type_whose_letter_is_not_listed_gives_no_flow_and_a_line(lines):
    assert pr.nozzle({'nozzle_type': 'HQ01', 'nozzle_diameter': 0.4}, lines).flow is None
    assert lines == [('print.nozzle_type', 'HQ01')]


@pytest.mark.parametrize('diameter', ['0.6', 0.6000000238418579, 0.6, ' 0.6 ', '0.60'])
def test_a_diameter_as_a_number_or_a_text_wholly_a_number_is_read_to_the_hundredth(
        lines, diameter):
    assert pr.nozzle({'nozzle_diameter': diameter}, lines).diameter_mm == 0.6
    assert pr.nozzle(new_form(diameter=diameter), lines).diameter_mm == 0.6
    assert lines == []


@pytest.mark.parametrize('diameter', ['0.6mm', '', 'nan', 'inf', True, -0.4, 0, [0.6],
                                      '1e400', 10 ** 400])
def test_a_diameter_of_any_other_form_is_not_reported_with_a_line(lines, diameter):
    assert pr.nozzle({'nozzle_diameter': diameter, 'nozzle_type': 'HS01'}, lines) == \
        pr.Nozzle(None, 'standard')
    assert lines[0][0] == 'print.nozzle_diameter'


def test_neither_form_is_no_nozzle(lines):
    assert pr.nozzle({'gcode_state': 'IDLE'}, lines) is None
    assert pr.nozzle({'nozzle_type': 'hardened_steel'}, lines) is None
    assert lines == []


@pytest.mark.parametrize('report, path', [
    ({'device': {'nozzle': {'info': 'x'}}}, 'print.device.nozzle'),
    ({'device': {'nozzle': [{'diameter': 0.6}]}}, 'print.device.nozzle'),
    ({'device': 'x'}, 'print.device'),
    ({'nozzle_diameter': {'mm': 0.6}}, 'print.nozzle_diameter'),
    ({'nozzle_type': ['HS01']}, 'print.nozzle_type'),
])
def test_a_third_form_reads_as_no_nozzle_with_a_line(lines, report, path):
    assert pr.nozzle(report, lines) is None
    assert path in [p for p, _v in lines]


def test_a_new_form_whose_current_nozzle_is_not_listed_is_a_line(lines):
    report = new_form(hnow=5)
    report['device']['nozzle']['info'].append({'id': 1, 'type': 'HS01', 'diameter': 0.4})
    assert pr.nozzle(report, lines) is None
    assert [p for p, _v in lines] == ['print.device.nozzle']


# --- the filament sources (PR-13; believed, from Orca's source) ------------------------------

def tray(slot, material='PLA', **more):
    entry = {'id': str(slot), 'tray_type': material, 'tray_color': 'E4572EFF',
             'tray_sub_brands': 'PLA Basic', 'tray_uuid': '0' * 32}
    entry.update(more)
    return entry


def unit(number, trays, info=None):
    entry = {'id': str(number), 'tray': trays}
    if info is not None:
        entry['info'] = info
    return entry


def ams(units=None, **more):
    """An `ams` object with every slot of unit 0 reported present."""
    body = {'tray_exist_bits': 'f', 'ams_exist_bits': '1', 'tray_now': '255'}
    if units is not None:
        body['ams'] = units
    body.update(more)
    return {'ams': body}


def by_place(sources):
    return {(s.place['kind'], s.place.get('unit'), s.place.get('slot')): s for s in sources}


def test_an_ams_and_the_external_spool_in_the_printers_order(lines):
    report = ams([unit(1, [tray(0)]), unit(0, [tray(1), tray(0)])])
    report['vt_tray'] = {'id': '254', 'tray_type': 'PETG'}
    sources = pr.sources(report, lines)
    assert [s.place for s in sources] == [
        {'kind': 'external'}, {'kind': 'ams', 'unit': 0, 'slot': 0},
        {'kind': 'ams', 'unit': 0, 'slot': 1}, {'kind': 'ams', 'unit': 1, 'slot': 0}]
    first = sources[1]
    assert (first.material, first.colour, first.name, first.unit_kind) == \
        ('PLA', '#E4572E', 'PLA Basic', 'ams')


def test_vir_slot_is_read_before_vt_tray(lines):
    report = {'vir_slot': [{'id': '254', 'tray_type': 'PETG'}],
              'vt_tray': {'id': '254', 'tray_type': 'PLA'}}
    assert [s.material for s in pr.sources(report, lines)] == ['PETG']


def test_vt_tray_alone_is_the_external_spool(lines):
    assert [s.place for s in pr.sources({'vt_tray': {'tray_type': 'PLA'}}, lines)] == \
        [{'kind': 'external'}]


def test_an_external_spool_without_a_tray_type_is_not_empty(lines):
    (external,) = pr.sources({'vt_tray': {'id': '254'}}, lines)
    assert (external.material, external.empty) == (None, False)


def test_a_tray_without_a_tray_type_is_empty(lines):
    sources = by_place(pr.sources(ams([unit(0, [{'id': '0'}, tray(1, '')])]), lines))
    assert sources['ams', 0, 0].empty and sources['ams', 0, 1].empty
    assert sources['ams', 0, 0].material is None


def test_a_slot_whose_presence_bit_is_unset_is_empty(lines):
    report = ams([unit(0, [tray(0), tray(1)])], tray_exist_bits='1')
    sources = by_place(pr.sources(report, lines))
    assert not sources['ams', 0, 0].empty and sources['ams', 0, 1].empty


def test_the_presence_bit_of_unit_1_is_bit_4_and_up(lines):
    report = ams([unit(1, [tray(0), tray(2)])], tray_exist_bits=format(1 << 6, 'x'))
    sources = by_place(pr.sources(report, lines))
    assert sources['ams', 1, 0].empty and not sources['ams', 1, 2].empty


def test_presence_bits_given_as_a_number_are_read(lines):
    report = ams([unit(0, [tray(0), tray(1)])], tray_exist_bits=1)
    sources = by_place(pr.sources(report, lines))
    assert not sources['ams', 0, 0].empty and sources['ams', 0, 1].empty


def test_presence_bits_that_cannot_be_read_leave_the_tray_type_to_say_with_a_line(lines):
    report = ams([unit(0, [tray(0)])], tray_exist_bits='zz')
    assert not pr.sources(report, lines)[0].empty
    assert ('print.ams.tray_exist_bits', 'zz') in lines


def test_an_ams_ht_units_slot_reads_its_bit_16_up_of_tray_exist_bits_never_ams_exist_bits(
        lines):
    """Orca (DevFilaSystem.cpp, v2.4.2 and main): the HT unit 128's slot is bit 16 of
    `tray_exist_bits`; `ams_exist_bits` bit 4 says only that the unit is there."""
    report = ams([unit(128, [tray(0)], info='4'), unit(129, [tray(0)], info='4')],
                 tray_exist_bits=format(1 << 16, 'x'), ams_exist_bits=format(0b11 << 4, 'x'))
    sources = by_place(pr.sources(report, lines))
    assert not sources['ams', 128, 0].empty
    assert sources['ams', 129, 0].empty
    assert sources['ams', 128, 0].unit_kind == 'ams_ht'


def test_a_unit_without_info_takes_its_kind_from_its_number(lines):
    sources = by_place(pr.sources(ams([unit(0, [tray(0)]), unit(130, [tray(0)])],
                                      tray_exist_bits=format(1 << 18 | 1, 'x')), lines))
    assert sources['ams', 0, 0].unit_kind == 'ams'
    assert sources['ams', 130, 0].unit_kind == 'ams_ht'


@pytest.mark.parametrize('info, kind', [('1', 'ams'), ('2', 'ams_lite'), ('3', 'ams_2_pro'),
                                        ('1001', 'ams'), (3, 'ams_2_pro')])
def test_a_units_info_names_its_kind(lines, info, kind):
    (source,) = pr.sources(ams([unit(0, [tray(0)], info=info)]), lines)
    assert source.unit_kind == kind


@pytest.mark.parametrize('info', ['9', 'x'])
def test_a_unit_of_an_unknown_kind_is_kept_and_read_from_its_tray_type_alone(lines, info):
    report = ams([unit(0, [tray(0), tray(1, '')], info=info)], tray_exist_bits='0')
    sources = by_place(pr.sources(report, lines))
    assert sources['ams', 0, 0].unit_kind is None
    assert not sources['ams', 0, 0].empty and sources['ams', 0, 1].empty
    assert ('print.ams.ams[].info', info) in lines


def test_a_unit_numbered_outside_every_kind_is_of_no_kind(lines):
    (source,) = pr.sources(ams([unit(40, [tray(0)])]), lines)
    assert (source.place, source.unit_kind) == ({'kind': 'ams', 'unit': 40, 'slot': 0}, None)


def test_a_report_without_ams_ams_lists_no_slot_as_empty(lines):
    """After a reconnection the list of units may not have come yet: no slot is read as
    empty, and none is listed."""
    report = ams(None, tray_exist_bits='0')
    report['vt_tray'] = {'tray_type': 'PLA'}
    assert [s.place for s in pr.sources(report, lines)] == [{'kind': 'external'}]


def test_a_slot_the_report_does_not_hold_is_not_listed(lines):
    sources = pr.sources(ams([unit(0, [tray(2)])]), lines)
    assert [s.place['slot'] for s in sources] == [2]


@pytest.mark.parametrize('tray_now, loaded', [
    ('255', None), (255, None), ('254', ('external', None, None)),
    *[(str(n), ('ams', n >> 2, n & 3)) for n in range(16)],
    *[(str(n), ('ams', n, 0)) for n in range(128, 136)],
])
def test_each_tray_now_value_names_the_loaded_source(lines, tray_now, loaded):
    units = [unit(u, [tray(s) for s in range(4)]) for u in range(4)]
    units += [unit(u, [tray(0)]) for u in range(128, 136)]
    report = ams(units, tray_now=tray_now, tray_exist_bits=format(0xff << 16 | 0xffff, 'x'),
                 ams_exist_bits=format(0xff << 4 | 0xf, 'x'))
    report['vt_tray'] = {'tray_type': 'PLA'}
    marked = [key for key, s in by_place(pr.sources(report, lines)).items() if s.loaded]
    assert marked == ([] if loaded is None else [loaded])
    assert lines == []


@pytest.mark.parametrize('tray_now', ['x', 'ten', 3.5, [], '16', '200', -1])
def test_a_tray_now_not_known_marks_none_loaded_with_a_line(lines, tray_now):
    report = ams([unit(0, [tray(0)])], tray_now=tray_now)
    assert not any(s.loaded for s in pr.sources(report, lines))
    assert lines[0][0] == 'print.ams.tray_now'


def _two_nozzles(**extruder):
    report = new_form(nozzles=[{'id': 0, 'type': 'HS01', 'diameter': 0.4},
                               {'id': 1, 'type': 'HH01', 'diameter': 0.6}])
    report['device']['extruder'] = {'state': 0, 'info': [dict({'id': 0, 'hnow': 0}, **extruder)]}
    return report


#: A text of digits that are not ASCII: `str.isdigit()` is true of '²', `int()` refuses it.
NOT_ASCII = '²'


@pytest.mark.parametrize('report, path', [
    (ams([unit(0, [tray(0)]), {'id': NOT_ASCII, 'tray': [tray(0)]}]), 'print.ams.ams[]'),
    (ams([unit(0, [tray(0), tray(NOT_ASCII)])]), 'print.ams.ams[].tray[]'),
    (ams([unit(0, [tray(0)])], tray_now=NOT_ASCII), 'print.ams.tray_now'),
    (_two_nozzles(hnow=NOT_ASCII), 'print.device.nozzle'),
    (_two_nozzles(id=NOT_ASCII), 'print.device.nozzle'),
], ids=['unit id', 'slot id', 'tray_now', 'hnow', 'extruder id'])
def test_a_number_of_digits_that_are_not_ascii_is_not_known_with_a_line(lines, report, path):
    reading = read(report, lines)
    assert path in [p for p, _v in lines]
    assert reading.nozzle is None
    assert not any(s.loaded for s in reading.sources or ())
    assert [s.place for s in reading.sources or ()] in (
        [], [{'kind': 'ams', 'unit': 0, 'slot': 0}])


def test_the_h2s_with_no_ams_has_its_external_spool_loaded_whatever_tray_now_says(lines):
    """Seen Sat 2026-12-05: the H2S with no AMS sends `tray_now` "0" beside the extruder's
    `snow` 0xFF00, the external spool. `snow` wins, as in Orca."""
    report = {'ams': {'ams': [], 'tray_exist_bits': '0', 'ams_exist_bits': '0',
                      'tray_now': '0', 'tray_tar': '0'},
              'vir_slot': [{'id': '255', 'tray_type': 'PETG', 'tray_info_idx': 'GFG60',
                            'tag_uid': '0000000000000000'}],
              'device': {'extruder': {'state': 1, 'info': [{'id': 0, 'hnow': 0,
                                                            'snow': 0xFF00}]}}}
    (source,) = pr.sources(report, lines)
    assert (source.place, source.loaded) == ({'kind': 'external'}, True)
    assert lines == []


def test_the_extruders_snow_names_the_loaded_source_before_tray_now(lines):
    report = ams([unit(0, [tray(0), tray(1)])], tray_now='0')
    report['vt_tray'] = {'tray_type': 'PLA'}
    report['device'] = {'extruder': {'info': [{'id': 0, 'snow': (0 << 8) | 1}]}}
    assert [k for k, s in by_place(pr.sources(report, lines)).items() if s.loaded] == \
        [('ams', 0, 1)]
    report['device']['extruder']['info'][0]['snow'] = 254 << 8
    assert [k for k, s in by_place(pr.sources(report, lines)).items() if s.loaded] == \
        [('external', None, None)]
    report['device']['extruder']['info'][0]['snow'] = 0xFFFF
    assert not any(s.loaded for s in pr.sources(report, lines))
    del report['device']                          # no snow: tray_now "0", unit 0's slot 0
    assert [k for k, s in by_place(pr.sources(report, lines)).items() if s.loaded] == \
        [('ams', 0, 0)]


@pytest.mark.parametrize('model, serial, name', [
    ('O1S', None, 'H2S'), ('o1s ', None, 'H2S'), ('BL-P001', '093X', 'X1 Carbon'),
    ('H2S', '094X', 'H2S'), ('h2d pro', None, 'H2D Pro'),
    ('', '0930000A0000001', 'H2S'), (None, '094ABC', 'H2D'), ('Z9', '999', None),
    (None, None, None), (7, ['093'], None)])
def test_the_model_is_named_from_its_id_else_its_serial(model, serial, name):
    assert pr.model_name(model, serial) == name


def test_a_material_is_cut_and_cleaned_and_a_tag_stays_text(lines):
    report = {'vt_tray': {'tray_type': 'P‮L\nA' + 'x' * 500,
                          'tray_sub_brands': '<b>Bambu</b>' + 'y' * 500}}
    (source,) = pr.sources(report, lines)
    assert source.material == ('PLA' + 'x' * 500)[:16]
    assert source.name == ('<b>Bambu</b>' + 'y' * 500)[:40]


@pytest.mark.parametrize('colour, shown', [
    ('E4572EFF', '#E4572E'), ('e4572e', '#E4572E'), ('GG572EFF', None), ('E457', None),
    ('#E4572E', None), (16777215, None), (None, None)])
def test_a_colour_is_six_or_eight_hexadecimal_digits_or_null(lines, colour, shown):
    (source,) = pr.sources({'vt_tray': {'tray_type': 'PLA', 'tray_color': colour}}, lines)
    assert source.colour == shown


@pytest.mark.parametrize('more, identified', [
    ({'tray_uuid': '0' * 32}, False), ({'tray_uuid': 'A1' + '0' * 30}, True),
    ({'tag_uid': '0000000000000000'}, False), ({'tag_uid': '12AB000000000000'}, True),
    ({}, False), ({'tray_uuid': 5}, False)])
def test_a_spool_is_identified_when_the_printer_read_its_tag(lines, more, identified):
    (source,) = pr.sources({'vt_tray': dict({'tray_type': 'PLA'}, **more)}, lines)
    assert source.identified is identified


def test_neither_form_is_no_sources(lines):
    assert pr.sources({'gcode_state': 'IDLE'}, lines) is None
    assert pr.sources(ams(None), lines) is None


@pytest.mark.parametrize('report, path', [
    ({'ams': 'x'}, 'print.ams'),
    ({'ams': {'ams': 'x'}}, 'print.ams.ams'),
    ({'ams': {'ams': ['x']}}, 'print.ams.ams[]'),
    ({'ams': {'ams': [{'id': 'zero', 'tray': []}]}}, 'print.ams.ams[]'),
    ({'ams': {'ams': [{'id': '0', 'tray': 'x'}]}}, 'print.ams.ams[].tray'),
    ({'ams': {'ams': [{'id': '0', 'tray': [{'id': 'x'}]}]}}, 'print.ams.ams[].tray[]'),
    ({'vt_tray': 'x'}, 'print.vt_tray'),
    ({'vir_slot': 'x'}, 'print.vir_slot'),
])
def test_a_third_form_of_the_sources_reads_as_none_with_a_line(lines, report, path):
    assert pr.sources(report, lines) is None
    assert path in [p for p, _v in lines]


def test_a_unit_listed_twice_is_read_once(lines):
    sources = pr.sources(ams([unit(0, [tray(0)]), unit(0, [tray(0, 'PETG')])]), lines)
    assert [s.material for s in sources] == ['PLA']


# --- the filament sources as the H2S sent them with an AMS 2 Pro, Sun 2026-12-06 ---------------
# Each report below holds the fields the reading uses, with the values the H2S sent (the
# printer's messages in the front server's log, 13:27 to 14:15 and 22:10 PT on).

def seen_slot(slot, colour, material='PETG', info_idx='GFG60'):
    """A slot of a spool without an RFID tag, its material set on the printer's screen."""
    return {'id': str(slot), 'state': 11, 'tray_type': material, 'tray_color': colour,
            'cols': [colour], 'tray_info_idx': info_idx, 'tray_sub_brands': '',
            'tray_id_name': '', 'tag_uid': '0' * 16, 'tray_uuid': '0' * 32, 'remain': -1}


def seen_report(slots, tray_exist_bits='f', tray_now='255', snow=0xFFFF):
    return {
        'ams': {'ams': [{'id': '0', 'info': '10941023', 'humidity': '4', 'temp': '64.5',
                         'tray': slots}],
                'ams_exist_bits': '1', 'tray_exist_bits': tray_exist_bits,
                'tray_is_bbl_bits': 'f', 'tray_now': tray_now, 'tray_tar': '255'},
        'vir_slot': [dict(seen_slot(255, '161616FF'), remain=0)],
        'device': {'extruder': {'state': 1, 'info': [{'id': 0, 'hnow': 0, 'snow': snow}]}}}


def test_the_idle_h2s_with_four_spools_set_on_its_screen_seen(lines):
    """22:10 PT on: four spools without tags, each set to PETG, nothing loaded."""
    report = seen_report([seen_slot(0, 'F72323FF'), seen_slot(1, 'FFFFFFFF'),
                          seen_slot(2, 'FFF144FF'), seen_slot(3, 'C1C1C1FF')])
    assert [(s.place, s.material, s.colour, s.name, s.identified, s.loaded, s.empty,
             s.unit_kind) for s in pr.sources(report, lines)] == [
        ({'kind': 'external'}, 'PETG', '#161616', None, False, False, False, None),
        *[({'kind': 'ams', 'unit': 0, 'slot': n}, 'PETG', colour, None, False, False, False,
           'ams_2_pro')
          for n, colour in enumerate(('#F72323', '#FFFFFF', '#FFF144', '#C1C1C1'))]]
    assert lines == []


def test_each_spools_filament_profile_id_is_read_seen(lines):
    """`tray_info_idx`: GFG60 where PETG was set on the screen, GFL99 where the printer filled
    PLA by itself; absent, empty or not a text, none."""
    report = seen_report([seen_slot(0, 'FFFFFFFF'), seen_slot(1, 'FFFFFFFF', 'PLA', 'GFL99'),
                          seen_slot(2, 'FFFFFFFF', info_idx=''),
                          seen_slot(3, 'FFFFFFFF', info_idx=60)])
    assert [s.profile_id for s in pr.sources(report, lines)] == [
        'GFG60', 'GFG60', 'GFL99', None, None]


def test_the_external_spool_loaded_beside_an_ams_is_read_from_snow_not_tray_now_seen(lines):
    """13:27 PT: the AMS just fitted, its slots empty, the external spool still loaded:
    `tray_now` "0" beside `snow` 0xFF00."""
    report = seen_report([{'id': str(n), 'state': 0} for n in range(4)],
                         tray_exist_bits='0', tray_now='0', snow=0xFF00)
    sources = by_place(pr.sources(report, lines))
    assert [k for k, s in sources.items() if s.loaded] == [('external', None, None)]
    assert all(sources['ams', 0, n].empty for n in range(4))
    assert lines == []


@pytest.mark.parametrize('snow, tray_now, slot', [
    (1, '1', 1), (0, '0', 0), (2, '2', 2), (3, '3', 3), (3, '255', 3), (1, '0', 1)])
def test_a_slot_the_ams_feeds_is_named_by_snow_seen(lines, snow, tray_now, slot):
    """13:42 to 13:48 PT: as each spool went in, the AMS fed it and `snow` named its slot;
    `tray_now` agreed but for two reports."""
    report = seen_report([seen_slot(n, 'FFFFFFFF', 'PLA', 'GFL99') for n in range(4)],
                         tray_now=tray_now, snow=snow)
    assert [k for k, s in by_place(pr.sources(report, lines)).items() if s.loaded] == \
        [('ams', 0, slot)]


def test_a_slot_takes_its_presence_bit_as_its_spool_goes_in_seen(lines):
    """13:42:56 PT: the first spool, in slot 1, filled by the printer as PLA; `tray_exist_bits`
    "2"; the other three slots send only `id` and `state` 0."""
    report = seen_report([{'id': '0', 'state': 0}, seen_slot(1, 'FFFFFFFF', 'PLA', 'GFL99'),
                          {'id': '2', 'state': 0}, {'id': '3', 'state': 0}],
                         tray_exist_bits='2')
    sources = by_place(pr.sources(report, lines))
    assert [n for n in range(4) if not sources['ams', 0, n].empty] == [1]
    assert (sources['ams', 0, 1].material, sources['ams', 0, 1].colour) == ('PLA', '#FFFFFF')
    assert lines == []


def test_a_spool_in_whose_material_is_not_set_reads_as_empty_seen(lines):
    """13:46:31 to 13:51:51 PT: slot 3's spool in (its bit set) with no material: `state` 9."""
    report = seen_report([seen_slot(n, 'FFFFFFFF') for n in range(3)]
                         + [{'id': '3', 'state': 9}])
    sources = by_place(pr.sources(report, lines))
    assert sources['ams', 0, 3].empty and sources['ams', 0, 3].material is None
    assert lines == []


def test_the_kinds_a_start_can_name_are_the_contracts_places():
    """`UNIT_KINDS` says which units a start can name; the contract's
    `filament-source-places.json` lists them."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                        'contracts', 'examples', 'connector-relay', 'filament-source-places.json')
    with open(path, encoding='utf-8') as handle:
        places = [p['print_from'] for p in json.load(handle)['places']]
    named = [{'kind': 'ams', 'unit': u, 'slot': s}
             for kind in pr.UNIT_KINDS.values() if kind.start_can_name
             for u in kind.ids for s in range(kind.slots)]
    assert sorted(map(json.dumps, places)) == \
        sorted(set(map(json.dumps, [{'kind': 'external'}] + named)))
