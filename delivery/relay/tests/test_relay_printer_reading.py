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
    assert pr.STAGES == CONNECTORS_STAGES
    assert pr.WAITING_STAGES == CONNECTORS_WAITING


def test_a_listed_stage_gives_its_name_and_words(lines):
    reading = read({'gcode_state': 'RUNNING', 'stg_cur': 2}, lines)
    assert reading.stage == ('heating_bed', 'Heating the bed')
    assert not reading.waiting and lines == []


def test_an_unlisted_stage_gives_no_words_and_one_line(lines):
    reading = read({'gcode_state': 'RUNNING', 'stg_cur': -1}, lines)
    assert reading.stage is None
    assert lines == [('print.stg_cur', -1)]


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
