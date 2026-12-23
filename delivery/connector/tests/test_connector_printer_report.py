"""T9.1a: the connector's own merge of the printer's report, and its bound.

The connector passes the printer's `print` object on as the printer reported it, merged from
its messages (contracts/connector-relay.md, "To be built", "The printer's report"). The merge
is the connector's because the relay sees only what a sync carries and the printer's
messages can be turned off; the printer library's own merge goes one level deep, so a
message carrying part of `ams` loses the list of AMS units. That a message can carry only
part of `ams` is believed, not yet seen from the H2S (the spec's table "What is not yet seen
from the H2S"): the merge keeps whatever arrives, so a later reading of the log changes no
code here."""

import json
import os

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import printer_report
from penguin_delivery_connector import telemetry as tm

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt
from test_connector_cli import FakePrinterLink, RunTestCase


def message(report):
    return json.dumps({'print': report}).encode()


UNITS = {'ams': [{'id': '0', 'tray': [{'id': '0', 'tray_type': 'PETG'}, {'id': '1'}]}],
         'tray_now': '254'}


def test_a_message_that_carries_only_tray_now_keeps_the_list_of_units():
    merged = printer_report.Merged()
    merged.take(message({'gcode_state': 'RUNNING', 'ams': UNITS}))
    merged.take(message({'ams': {'tray_now': '0'}}))
    assert merged.print['ams'] == {'ams': UNITS['ams'], 'tray_now': '0'}
    assert merged.print['gcode_state'] == 'RUNNING'


def test_objects_merge_key_by_key_at_every_depth():
    merged = printer_report.Merged()
    merged.take(message({'device': {'nozzle': {'info': {'diameter': 0.4, 'type': 'HS'}}}}))
    merged.take(message({'device': {'nozzle': {'info': {'type': 'HH'}}, 'fan': 1}}))
    assert merged.print['device'] == {'nozzle': {'info': {'diameter': 0.4, 'type': 'HH'}},
                                      'fan': 1}


def test_a_list_that_arrives_replaces_the_old_list_whole():
    merged = printer_report.Merged()
    merged.take(message({'hms': [{'attr': 1, 'code': 2}, {'attr': 3, 'code': 4}]}))
    merged.take(message({'hms': [{'attr': 5}]}))
    assert merged.print['hms'] == [{'attr': 5}]
    merged.take(message({'hms': []}))
    assert merged.print['hms'] == []


def test_a_value_of_another_kind_replaces_the_old_one():
    merged = printer_report.Merged()
    merged.take(message({'ams': {'tray_now': '1'}, 'stg_cur': 2}))
    merged.take(message({'ams': None, 'stg_cur': {'odd': True}}))
    assert merged.print == {'ams': None, 'stg_cur': {'odd': True}}


def test_what_is_not_an_object_with_an_object_print_is_passed_over():
    merged = printer_report.Merged()
    merged.take(message({'gcode_state': 'IDLE'}))
    for payload in (b'\xff\xfe not json', b'[1, 2]', b'{"print": [1]}', b'{"print": 3}',
                    b'{"info": {"command": "get_version"}}', b'', b'{"print": {"x": NaN}',
                    b'[' * 100_000, None, 12):
        merged.take(payload)
    assert merged.print == {'gcode_state': 'IDLE'}


def test_a_number_json_cannot_carry_is_not_kept_as_one():
    merged = printer_report.Merged()
    merged.take(b'{"print": {"mc_percent": NaN, "mc_remaining_time": Infinity}}')
    assert merged.print == {'mc_percent': None, 'mc_remaining_time': None}
    json.dumps(merged.print, allow_nan=False)


def test_what_was_handed_out_never_changes_after():
    merged = printer_report.Merged()
    merged.take(message({'ams': {'tray_now': '1', 'ams': []}}))
    before = merged.print
    merged.take(message({'ams': {'tray_now': '2'}}))
    assert before == {'ams': {'tray_now': '1', 'ams': []}}
    assert merged.print['ams']['tray_now'] == '2'


def test_the_merge_starts_again_at_each_connection():
    merged = printer_report.Merged()
    merged.take(message({'gcode_state': 'RUNNING', 'mc_percent': 40}))
    merged.reset()
    assert merged.print == {}
    merged.take(message({'gcode_state': 'IDLE'}))
    assert merged.print == {'gcode_state': 'IDLE'}


# -- the bound ---------------------------------------------------------------------------

def test_a_report_within_the_bound_is_passed_whole():
    report = {'gcode_state': 'RUNNING', 'anything': {'the': ['printer', 'said']}}
    assert printer_report.bounded(report) == (report, False)
    assert printer_report.LIMIT == 49_152


def test_a_printers_report_past_the_bound_keeps_only_the_named_keys_and_says_it_was_cut():
    report = {key: f'{key} value' for key in printer_report.KEEP}
    report['upgrade_state'] = {'blob': 'x' * 60_000}
    report['net'] = {'info': [1, 2, 3]}
    kept, cut = printer_report.bounded(report)
    assert cut is True
    assert set(kept) == set(printer_report.KEEP)
    assert printer_report.size(kept) <= printer_report.LIMIT


def test_the_keep_list_is_the_contracts():
    assert printer_report.KEEP == (
        'gcode_state', 'stg_cur', 'mc_print_stage', 'mc_print_sub_stage', 'print_error',
        'mc_print_error_code', 'hms', 'mc_percent', 'mc_remaining_time', 'layer_num',
        'total_layer_num', 'gcode_file_prepare_percent', 'subtask_name', 'subtask_id',
        'task_id', 'job_id', 'print_type', 'nozzle_diameter', 'nozzle_type', 'flag3', 'device',
        'ams', 'vt_tray', 'vir_slot', 'command', 'result', 'reason',
        # Gained with other Bambu Lab models (contracts/connector-relay.md, To be built).
        'fun', 'home_flag', 'aux',
        # Where the camera is and whether the light is on, for a camera picture.
        'ipcam', 'lights_report',
        # Gained with the warning answers: the mark of a pause, and the kind of job.
        'err', 'job_attr')


def test_an_answer_to_a_command_never_changes_the_mark_of_the_pause():
    merged = printer_report.Merged()
    merged.take(b'{"print": {"command": "push_status", "msg": 0, "gcode_state": "PAUSE",'
                b' "print_error": 83918962, "err": "405008072"}}')
    merged.take(b'{"print": {"command": "ignore", "err": "83918962", "result": "SUCCESS"}}')
    assert (merged.print['err'], merged.print['result']) == ('405008072', 'SUCCESS')


def test_a_kept_key_that_alone_passes_the_bound_is_left_out_so_the_sync_still_goes():
    report = {'gcode_state': 'RUNNING', 'hms': [{'attr': n, 'code': n} for n in range(5000)],
              'mc_percent': 12}
    kept, cut = printer_report.bounded(report, limit=1_000)
    assert cut is True
    assert kept == {'gcode_state': 'RUNNING', 'mc_percent': 12}


def test_a_report_nested_too_deep_to_write_is_cut_to_what_can_be_written():
    deep = {}
    inner = deep
    for _ in range(100_000):
        inner['x'] = {}
        inner = inner['x']
    report = {'gcode_state': 'IDLE', 'device': deep, 'other': deep}
    assert printer_report.bounded(report) == ({'gcode_state': 'IDLE'}, True)


def test_the_size_is_measured_as_the_relay_client_sends_it():
    report = {'subtask_name': 'é' * 10}
    assert printer_report.size(report) == len(json.dumps(report).encode('ascii'))
    kept, cut = printer_report.bounded(report, limit=printer_report.size(report) - 1)
    assert cut is True and kept == {}


# -- in the snapshot ---------------------------------------------------------------------

def linked():
    mqtt = FakeMqtt()

    def factory(ip, access_code, serial):
        printer = FakeBambuPrinter(ip, access_code, serial)
        printer.mqtt_client = mqtt
        printer.report = mqtt.merged.setdefault('print', {})     # the library's own merge
        return printer

    link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=factory,
                          clock=FakeClock())
    link.connect()
    mqtt.attempt_connects()
    return link, mqtt


def test_the_snapshot_carries_the_connectors_merge_not_the_librarys():
    link, mqtt = linked()
    mqtt.delivers(message({'gcode_state': 'RUNNING', 'ams': UNITS}))
    mqtt.delivers(message({'ams': {'tray_now': '0'}}))
    snapshot = link.snapshot()
    assert mqtt.merged['print']['ams'] == {'tray_now': '0'}      # the library lost the units
    assert snapshot['state'] == pr.RUNNING
    assert snapshot['printer_report']['ams'] == {'ams': UNITS['ams'], 'tray_now': '0'}
    assert snapshot['printer_report_cut'] is False


def test_a_new_connection_starts_the_report_again():
    link, mqtt = linked()
    mqtt.delivers(message({'gcode_state': 'RUNNING', 'mc_percent': 40}))
    mqtt.drops()
    mqtt.attempt_connects()
    mqtt.delivers(message({'gcode_state': 'IDLE'}))
    assert link.snapshot()['printer_report'] == {'gcode_state': 'IDLE'}


def test_with_no_word_from_the_printer_there_is_no_report():
    link, _ = linked()
    snapshot = pr.map_status({})
    assert snapshot['printer_report'] is None and snapshot['printer_report_cut'] is False
    assert link.snapshot()['printer_report'] is None


def test_a_library_without_the_message_hook_passes_its_own_report():
    link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678',
                          printer_factory=FakeBambuPrinter, clock=FakeClock())
    link.connect()
    link._printer.report = {'gcode_state': 'IDLE', 'mc_percent': 0}
    assert link.snapshot()['printer_report'] == {'gcode_state': 'IDLE', 'mc_percent': 0}


def test_a_cut_report_is_said_in_telemetry_once_until_it_fits_again():
    link, mqtt = linked()
    said = []
    link.on_report_cut = said.append
    mqtt.delivers(message({'gcode_state': 'RUNNING', 'big': 'x' * 50_000}))
    snapshot = link.snapshot()
    assert snapshot['printer_report_cut'] is True
    assert snapshot['printer_report'] == {'gcode_state': 'RUNNING'}
    link.snapshot()
    assert len(said) == 1 and said[0] > printer_report.LIMIT
    mqtt.delivers(message({'big': 'small'}))
    assert link.snapshot()['printer_report_cut'] is False
    mqtt.delivers(message({'big': 'y' * 50_000}))
    link.snapshot()
    assert len(said) == 2


def test_printer_report_cut_is_an_event_of_connector_telemetry():
    assert tm.EVENTS['printer_report_cut'] == ('warning', True, ('bytes',))


class CuttingPrinterLink(FakePrinterLink):
    """A printer whose report is cut as the connector connects to it."""

    def connect(self):
        super().connect()
        self.on_report_cut(61_440)


class TestRunSaysTheCut(RunTestCase):
    def test_run_writes_the_cut_to_its_log_file_and_reports_it(self):
        self.write_config()
        self.assertEqual(self.run_run(link=CuttingPrinterLink), 0)
        with open(os.path.join(self.dir, 'logs', 'connector.log'), encoding='utf-8') as fh:
            self.assertIn("the printer's report is 61440 bytes", fh.read())
        sent = [report for body, _ in self.relay.telemetry_bodies for report in body['reports']
                if report['event'] == 'printer_report_cut']
        self.assertEqual([report['fields'] for report in sent], [{'bytes': 61_440}])
