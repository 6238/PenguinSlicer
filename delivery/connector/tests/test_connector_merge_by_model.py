"""One reading for every model: the connector's merge of the printer's messages
(docs/specs/2026-12-15-other-bambu-models-design-details.md, "One reading for every model: the
connector", "The merge").

A printer of the H2 family sends a whole report in every status message (`msg` 0, seen at the
H2S); a P1 or an A1 sends a whole report only when asked and then only what changed (`msg` 1,
believed from Orca's source and OpenBambuAPI). The merge reads both into one picture:

1. `push_status` with `msg` 0 replaces the held report;
2. `push_status` with `msg` 1 is merged: objects key by key at every depth, a list whose every
   entry (old and new) is an object with an `id` by `id`, any other list whole;
3. no `msg`: replaces when it carries the main state, otherwise merged as in 2;
4. a `msg` 1 with no whole report since the connection began is merged, and a whole report is
   asked for;
5. any other message (a command's answer) merges as before, lists whole; a `msg` of another
   value is merged and noted once a connection."""

import json

from penguin_delivery_connector import printer_report


def status(report, msg=None, command='push_status'):
    body = dict(report)
    if command is not None:
        body['command'] = command
    if msg is not None:
        body['msg'] = msg
    return json.dumps({'print': body}).encode()


def answer(report):
    return json.dumps({'print': report}).encode()


WHOLE = {'gcode_state': 'IDLE', 'stg_cur': -1, 'nozzle_diameter': '0.4',
         'ams': {'ams': [{'id': '0', 'tray': [{'id': '0', 'tray_type': 'PLA'},
                                              {'id': '1', 'tray_type': 'PETG'}]}],
                 'tray_now': '0'},
         'vt_tray': {'id': '254', 'tray_type': 'PETG'}}


class Recorder:
    def __init__(self):
        self.asked = 0
        self.notes = []

    def ask(self):
        self.asked += 1

    def note(self, text):
        self.notes.append(text)


def merged_with(recorder=None):
    recorder = recorder or Recorder()
    return printer_report.Merged(ask_whole=recorder.ask, note=recorder.note), recorder


# -- rule 1: msg 0 replaces ------------------------------------------------------------------

def test_a_whole_report_replaces_what_was_held():
    merged, _ = merged_with()
    merged.take(status({**WHOLE, 'mc_percent': 40}, msg=0))
    merged.take(status({'gcode_state': 'RUNNING', 'nozzle_diameter': '0.6'}, msg=0))
    assert merged.print == {'gcode_state': 'RUNNING', 'nozzle_diameter': '0.6',
                            'command': 'push_status', 'msg': 0}


# -- rule 2: msg 1 merges, lists of ids by id -------------------------------------------------

def test_a_change_merges_objects_at_every_depth_and_keeps_the_main_state():
    merged, _ = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'ams': {'tray_now': '1'}, 'mc_percent': 3}, msg=1))
    assert merged.print['gcode_state'] == 'IDLE'
    assert merged.print['nozzle_diameter'] == '0.4'
    assert merged.print['ams']['tray_now'] == '1'
    assert merged.print['ams']['ams'] == WHOLE['ams']['ams']
    assert merged.print['vt_tray'] == WHOLE['vt_tray']
    assert merged.print['mc_percent'] == 3


def test_a_list_of_objects_with_ids_merges_by_id_keeping_the_entries_not_named():
    merged, _ = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'ams': {'ams': [{'id': '0', 'tray': [{'id': '1', 'tray_type': ''}]}]}},
                       msg=1))
    trays = merged.print['ams']['ams'][0]['tray']
    assert trays == [{'id': '0', 'tray_type': 'PLA'}, {'id': '1', 'tray_type': ''}]


def test_an_entry_with_a_new_id_is_added_after_the_others():
    merged, _ = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'ams': {'ams': [{'id': '1', 'tray': [{'id': '0'}]}]}}, msg=1))
    assert [unit['id'] for unit in merged.print['ams']['ams']] == ['0', '1']


def test_a_list_not_all_of_objects_with_ids_replaces_whole():
    merged, _ = merged_with()
    merged.take(status({**WHOLE, 'hms': [{'attr': 1, 'code': 2}, {'attr': 3, 'code': 4}]},
                       msg=0))
    merged.take(status({'hms': [{'attr': 5, 'code': 6}]}, msg=1))
    assert merged.print['hms'] == [{'attr': 5, 'code': 6}]
    merged.take(status({'hms': []}, msg=1))
    assert merged.print['hms'] == []
    # Old entries with ids and a new one without: the list is replaced.
    merged.take(status({'ams': {'ams': [{'tray': []}]}}, msg=1))
    assert merged.print['ams']['ams'] == [{'tray': []}]


def test_an_empty_list_in_a_change_replaces_a_list_of_ids():
    merged, _ = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'ams': {'ams': []}}, msg=1))
    assert merged.print['ams']['ams'] == []


# -- rule 3: no msg -----------------------------------------------------------------------------

def test_with_no_msg_a_report_with_the_main_state_replaces():
    merged, _ = merged_with()
    merged.take(answer(WHOLE))
    merged.take(answer({'gcode_state': 'RUNNING'}))
    assert merged.print == {'gcode_state': 'RUNNING'}


def test_with_no_msg_a_fragment_merges_keeping_the_main_state_nozzle_and_sources():
    merged, _ = merged_with()
    merged.take(answer(WHOLE))
    merged.take(answer({'ams': {'ams': [{'id': '0', 'tray': [{'id': '1', 'tray_type': ''}]}]},
                        'mc_percent': 9}))
    assert merged.print['gcode_state'] == 'IDLE'
    assert merged.print['nozzle_diameter'] == '0.4'
    assert merged.print['vt_tray'] == WHOLE['vt_tray']
    assert merged.print['ams']['ams'][0]['tray'] == [{'id': '0', 'tray_type': 'PLA'},
                                                     {'id': '1', 'tray_type': ''}]


# -- rule 4: a change before any whole report --------------------------------------------------

def test_a_change_before_any_whole_report_is_merged_and_asks_for_one():
    merged, recorder = merged_with()
    merged.take(status({'mc_percent': 3}, msg=1))
    assert merged.print['mc_percent'] == 3
    assert recorder.asked == 1
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'mc_percent': 4}, msg=1))
    assert recorder.asked == 1


def test_a_report_with_the_main_state_and_no_msg_counts_as_whole():
    merged, recorder = merged_with()
    merged.take(answer(WHOLE))
    merged.take(status({'mc_percent': 4}, msg=1))
    assert recorder.asked == 0


def test_a_new_connection_asks_again_until_a_whole_report_comes():
    merged, recorder = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.reset()
    assert merged.print == {}
    merged.take(status({'mc_percent': 4}, msg=1))
    assert recorder.asked == 1


def test_without_an_asker_a_change_is_merged_all_the_same():
    merged = printer_report.Merged()
    merged.take(status({'mc_percent': 3}, msg=1))
    assert merged.print == {'mc_percent': 3, 'command': 'push_status', 'msg': 1}


# -- rule 5: answers and other msg values -------------------------------------------------------

def test_a_commands_answer_merges_as_before_with_lists_whole():
    merged, recorder = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(answer({'command': 'project_file', 'result': 'SUCCESS',
                        'ams': {'ams': [{'id': '0', 'tray': [{'id': '0'}]}]}}))
    assert merged.print['gcode_state'] == 'IDLE'
    assert merged.print['command'] == 'project_file'
    assert merged.print['ams']['ams'] == [{'id': '0', 'tray': [{'id': '0'}]}]
    assert recorder.asked == 0


def test_a_msg_of_another_value_is_merged_and_noted_once_a_connection():
    merged, recorder = merged_with()
    merged.take(status(WHOLE, msg=0))
    merged.take(status({'mc_percent': 5}, msg=2))
    merged.take(status({'mc_percent': 6}, msg='x'))
    assert merged.print['gcode_state'] == 'IDLE' and merged.print['mc_percent'] == 6
    assert len(recorder.notes) == 1 and "'msg' 2" in recorder.notes[0]
    merged.reset()
    merged.take(status({'mc_percent': 7}, msg=2))
    assert len(recorder.notes) == 2


def test_an_asker_or_a_noter_that_raises_never_stops_the_merge():
    def boom(*_args):
        raise RuntimeError('no')

    merged = printer_report.Merged(ask_whole=boom, note=boom)
    merged.take(status({'mc_percent': 3}, msg=1))
    merged.take(status({'mc_percent': 4}, msg=7))
    assert merged.print['mc_percent'] == 4


def test_what_was_handed_out_never_changes_after_a_merge_by_id():
    merged, _ = merged_with()
    merged.take(status(WHOLE, msg=0))
    before = merged.print
    snapshot = json.dumps(before, sort_keys=True)
    merged.take(status({'ams': {'ams': [{'id': '0', 'tray': [{'id': '0', 'tray_type': ''}]}]}},
                       msg=1))
    assert json.dumps(before, sort_keys=True) == snapshot


# -- the keep list --------------------------------------------------------------------------

def test_the_keep_list_gains_fun_home_flag_and_aux():
    for key in ('fun', 'home_flag', 'aux', 'flag3'):
        assert key in printer_report.KEEP
