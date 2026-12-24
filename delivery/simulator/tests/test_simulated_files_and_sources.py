"""The simulated printer's parts of PR-12 to PR-14 (`make test-sim`): a file removed over the
file port, which a scenario's `remove` may refuse while a print goes (T12.3); the nozzle and
the filament sources in each believed form, each scenario saying what in it is believed
(T13.6); and a start drawing from the source it names (T14.5).

Most tests drive the printer in-process, with no socket: what is tested is the printer's own
record and the messages it sends. The few over loopback sockets show what only the real
printer library and the real file port show: the delete's answer as the connector reads it,
and the start's fields arriving as the printer's command."""
import io
import json
import threading

import pytest

from penguin_delivery_connector import printer as pr

from simulator import printer as sp
from simulator.printer import SimulatedPrinter, load_scenario, scenario_names

from test_simulated_printer import CONTENT, SimTestCase, SUFFIXED

pytestmark = pytest.mark.simulator

NOZZLE_AND_SOURCE_SCENARIOS = ('nozzle_plain_fields', 'nozzle_new_form', 'nozzle_standard_0_6',
                               'nozzle_not_reported', 'ams_whole', 'ams_in_parts',
                               'ams_slot_empty', 'ams_ht_unit')

#: What a scenario's printer report may hold of the nozzle and the filament sources: a
#: scenario that holds any of them says what in it is believed.
NOZZLE_AND_SOURCE_KEYS = ('nozzle_diameter', 'nozzle_type', 'flag3', 'device', 'ams',
                          'vt_tray', 'vir_slot')


def start_command(name, *, use_ams, ams_mapping):
    """The start command in the printer library's form (`start_print_3mf`)."""
    return json.dumps({'print': {'command': 'project_file', 'param': 'Metadata/plate_1.gcode',
                                 'file': name, 'use_ams': use_ams,
                                 'ams_mapping': ams_mapping}}).encode()


def received(sim, name='bracket.gcode.3mf'):
    """A file the printer holds, as an upload leaves it."""
    sim.files[name] = b'3mf'
    sim.received(name)
    return name


# --- T12.3: a file removed over the file port --------------------------------------------

def test_a_file_is_removed_and_one_not_on_the_printer_is_said_so():
    sim = SimulatedPrinter('whole_print')
    name = received(sim)
    assert sim.remove(name) == '250 Deleted.'
    assert sim.remove(name) == '550 No such file.'
    assert name not in sim.files
    assert sim.removals == [(name, 'removed'), (name, 'not_on_printer')]


def test_by_default_the_printer_lets_a_file_be_removed_while_it_prints():
    """BELIEVED, from nothing (the spec's table): the printer loses nothing by it. The
    connector never removes while a print goes; this is the printer's side only."""
    sim = SimulatedPrinter('whole_print')
    name = received(sim)
    sim.start_at_screen(name)
    assert sim.status['gcode_state'] == 'PREPARE'
    assert sim.remove(name) == '250 Deleted.'


def test_refuse_while_printing_refuses_a_removal_while_a_print_goes_and_takes_it_after():
    sim = SimulatedPrinter({**load_scenario('whole_print'), 'remove': 'refuse_while_printing'})
    name = received(sim)
    sim.start_at_screen(name)
    refused = sim.remove(name)
    assert refused.startswith('450 ') and name in sim.files
    while sim.step():
        pass
    assert sim.status['gcode_state'] == 'FINISH'
    assert sim.remove(name) == '250 Deleted.'
    assert sim.removals == [(name, 'refused'), (name, 'removed')]


def test_a_scenario_with_another_way_to_remove_is_refused():
    with pytest.raises(ValueError, match="'remove'.*'sometimes'"):
        SimulatedPrinter({'idle': {}, 'print': [], 'remove': 'sometimes'})


class TestARemovalRefusedOverTheFilePort(SimTestCase):
    """What only the real file port and the real library show: the connector reads the
    refusal as unconfirmed (tried again) and never as a file not on the printer."""
    scenario = 'remove_refused_while_printing'

    def test_the_connector_reads_a_refusal_as_unconfirmed_and_the_later_removal_as_done(self):
        (ok, _reason), _code = self.run_job()
        self.assertTrue(ok)
        self.assertEqual(self.sim.files[SUFFIXED], CONTENT)
        outcome, answer = self.link.delete(SUFFIXED)
        self.assertEqual(outcome, pr.UNCONFIRMED)
        self.assertTrue(answer.startswith('450 '), answer)
        self.assertIn(SUFFIXED, self.sim.files)
        while self.step():
            pass
        self.assertEqual(self.link.delete(SUFFIXED), (pr.REMOVED, '250 Deleted.'))
        self.assertEqual(self.sim.removals, [(SUFFIXED, 'refused'), (SUFFIXED, 'removed')])


def test_the_simulator_prints_each_removal():
    from simulator import __main__ as sim_main

    out = io.StringIO()
    stop = threading.Event()

    def on_ready(printer):
        received(printer, 'a.gcode.3mf')
        received(printer, 'b.gcode.3mf')
        printer.start_at_screen('b.gcode.3mf')
        printer.remove('a.gcode.3mf')
        while printer.step():
            pass
        printer.remove('a.gcode.3mf')
        printer.remove('a.gcode.3mf')
        stop.set()                           # the run ends at its first round

    assert sim_main.run('remove_refused_while_printing', mqtt_port=0, ftps_port=0,
                        step_seconds=3.0, out=out, stop=stop, ready=on_ready) == 0
    said = [line.split('  ', 1)[1] for line in out.getvalue().splitlines()]
    removals = [line for line in said if line.startswith('remove')]
    assert removals == ['remove refused a.gcode.3mf', 'removed a.gcode.3mf',
                        'remove a.gcode.3mf: not on the printer']


# --- T13.6: the nozzle and the filament sources, each believed form ------------------------

def test_each_believed_form_of_the_nozzle_and_the_sources_has_its_scenario():
    assert set(NOZZLE_AND_SOURCE_SCENARIOS) <= set(scenario_names())


def _holds_nozzle_or_sources(scenario):
    documents = [scenario['idle'], *scenario.get('print', [])]
    for key in ('messages_before_start', 'messages_after_start', 'stopped'):
        documents += [entry['message'].get('print', {}) for entry in scenario.get(key, [])]
    return any(key in document for document in documents for key in NOZZLE_AND_SOURCE_KEYS)


def test_every_scenario_reporting_a_nozzle_or_sources_says_what_in_it_is_believed():
    """Until the log shows the H2S's own forms (T13.0 found no printer message), each is
    marked believed, so a calibration replaces the scenario's data."""
    for name in scenario_names():
        scenario = load_scenario(name)
        if _holds_nozzle_or_sources(scenario) and scenario['source'] == 'invented':
            assert scenario.get('believed'), name
            assert 'BELIEVED' in scenario['description'], name


def test_a_scenario_whose_believed_is_not_a_list_of_texts_is_refused():
    with pytest.raises(ValueError, match="'believed'"):
        SimulatedPrinter({'idle': {}, 'print': [], 'believed': 'the nozzle'})


def nozzle_of(idle):
    """What each form says of the nozzle, read as the scenarios write it."""
    plain = {key: idle[key] for key in ('nozzle_diameter', 'nozzle_type', 'flag3')
             if key in idle}
    new = idle.get('device', {}).get('nozzle', {}).get('info')
    return plain, new


def test_the_plain_form_reports_a_0_6_nozzle_as_text_with_flag3_saying_high_flow():
    idle = load_scenario('nozzle_plain_fields')['idle']
    plain, new = nozzle_of(idle)
    assert new is None
    assert plain['nozzle_diameter'] == '0.6' and plain['nozzle_type'] == 'hardened_steel'
    assert (plain['flag3'] >> 10) & 0b111 == 0b111          # bits 10 to 12 set
    assert 'vt_tray' in idle and 'vir_slot' not in idle


def test_the_new_form_reports_the_nozzle_in_a_nested_list_and_the_external_spool_in_vir_slot():
    idle = load_scenario('nozzle_new_form')['idle']
    _plain, new = nozzle_of(idle)
    extruder = idle['device']['extruder']['info'][0]
    current = next(nozzle for nozzle in new if nozzle['id'] == extruder['hnow'])
    # A diameter as a float the printer sends it, which is 0.6 to 0.01 mm.
    assert round(current['diameter'], 2) == 0.6 and current['type'][1] == 'H'
    assert 'vir_slot' in idle and 'vt_tray' not in idle
    assert extruder['snow'] == sp.snow_of(idle['ams']['tray_now'])


def test_a_standard_0_6_nozzle_is_reported_with_a_standard_type():
    idle = load_scenario('nozzle_standard_0_6')['idle']
    _plain, new = nozzle_of(idle)
    assert [(n['diameter'], n['type'][1]) for n in new] == [(0.6, 'S')]


def test_a_printer_reporting_no_nozzle_holds_none_of_its_fields():
    idle = load_scenario('nozzle_not_reported')['idle']
    assert nozzle_of(idle) == ({}, None)


def test_the_ams_reported_in_parts_is_whole_in_the_answer_to_a_request_for_it():
    """`ams_in_parts`: the units first, then a message carrying only `tray_now`, as believed
    of the H2S. The printer's own status, which a request for it is answered with, holds
    both: a part of `ams` merges into it key by key, never in place of it."""
    sim = SimulatedPrinter('ams_in_parts')
    units = sim.status['ams']['ams']
    assert 'tray_now' not in sim.status['ams']
    while sim.step():
        pass
    parts = [message['print'] for message in sim.published]
    assert {'ams': {'tray_now': '1'}} in parts
    assert sim.status['ams'] == {**load_scenario('ams_in_parts')['idle']['ams'],
                                 'tray_now': '1'}
    assert sim.status['ams']['ams'] == units


def test_ams_whole_reports_every_unit_and_the_loaded_slot_in_one_message():
    idle = load_scenario('ams_whole')['idle']
    assert {'ams', 'tray_now', 'tray_exist_bits', 'ams_exist_bits'} <= set(idle['ams'])
    assert [tray.get('tray_type') for tray in idle['ams']['ams'][0]['tray']] == [
        'PETG', 'PLA', 'PETG', None]


def test_a_scenarios_idle_is_never_changed_by_what_the_printer_plays():
    scenario = load_scenario('ams_in_parts')
    before = json.dumps(scenario['idle'], sort_keys=True)
    sim = SimulatedPrinter(scenario)
    while sim.step():
        pass
    assert json.dumps(scenario['idle'], sort_keys=True) == before


class TestTheNewFormReachesTheConnector(SimTestCase):
    """What only the real library shows: the nested forms reach the connector's hook as the
    printer sent them, in the answer to the request at the connection."""
    scenario = 'nozzle_new_form'

    def test_the_answer_at_the_connection_carries_the_nozzle_and_the_sources_whole(self):
        self.wait_to_hear(1, 'the answer to the request at the connection')
        sent = json.loads(self.heard[0][0])['print']
        idle = self.sim.scenario['idle']
        for key in ('device', 'ams', 'vir_slot'):
            self.assertEqual(sent[key], idle[key], key)


# --- T14.5: a start draws from the source it names ----------------------------------------

@pytest.mark.parametrize('use_ams, ams_mapping, tray_now', [
    (False, [0], '254'),                   # the external spool
    (True, [0], '0'),                      # unit 0 slot 0
    (True, [7], '7'),                      # unit 1 slot 3
    (True, [15], '15'),                    # unit 3 slot 3
])
def test_a_start_moves_the_loaded_source_to_the_one_it_names(use_ams, ams_mapping, tray_now):
    sim = SimulatedPrinter('ams_whole')
    name = received(sim)
    sim._command(start_command(name, use_ams=use_ams, ams_mapping=ams_mapping))
    assert sim.started == [name]
    assert sim.status['ams']['tray_now'] == tray_now
    # Said in a message of its own, a part of `ams`, before the print's first document.
    assert sim.published[-2] == {'print': {'ams': {'tray_now': tray_now}}}
    assert sim.published[-1]['print']['gcode_state'] == 'PREPARE'


def test_a_start_from_an_ams_ht_unit_loads_that_unit():
    sim = SimulatedPrinter('ams_ht_unit')
    name = received(sim)
    sim._command(start_command(name, use_ams=True, ams_mapping=[128]))
    assert sim.status['ams']['tray_now'] == '128'


def test_in_the_new_form_the_extruders_slot_moves_with_it():
    sim = SimulatedPrinter('nozzle_new_form')
    name = received(sim)
    sim._command(start_command(name, use_ams=True, ams_mapping=[2]))
    extruder = sim.status['device']['extruder']['info'][0]
    assert (sim.status['ams']['tray_now'], extruder['snow']) == ('2', (0 << 8) | 2)
    assert extruder['hnow'] == 0                         # the rest of the entry is kept
    assert sim.published[-2]['print']['device']['extruder']['info'][0]['snow'] == 2


@pytest.mark.parametrize('ams_mapping', [[16], [127], [136], [], 'x', ['0'], [True]])
def test_a_start_naming_no_place_a_start_can_name_leaves_the_loaded_source(ams_mapping):
    sim = SimulatedPrinter('ams_whole')
    before = sim.status['ams']['tray_now']
    name = received(sim)
    sim._command(start_command(name, use_ams=True, ams_mapping=ams_mapping))
    assert sim.started == [name]
    assert sim.status['ams']['tray_now'] == before


def test_a_printer_that_ignores_the_slot_keeps_the_loaded_source_and_prints():
    sim = SimulatedPrinter({**load_scenario('ams_whole'), 'start_from_slot': 'ignore'})
    before = sim.status['ams']['tray_now']
    name = received(sim)
    sim._command(start_command(name, use_ams=True, ams_mapping=[1]))
    assert sim.started == [name] and sim.status['gcode_state'] == 'PREPARE'
    assert sim.status['ams']['tray_now'] == before
    # Only the print's first document, the whole status, its loaded source as it was.
    assert [m['print']['ams']['tray_now'] for m in sim.published] == [before]


def test_a_scenario_with_another_way_to_start_from_a_slot_is_refused():
    with pytest.raises(ValueError, match="'start_from_slot'.*'sometimes'"):
        SimulatedPrinter({'idle': {}, 'print': [], 'start_from_slot': 'sometimes'})


def test_a_printer_with_no_ams_says_nothing_of_a_source_at_a_start():
    sim = SimulatedPrinter('whole_print')
    name = received(sim)
    sim._command(start_command(name, use_ams=False, ams_mapping=[0]))
    assert 'ams' not in sim.status
    assert [m['print']['gcode_state'] for m in sim.published] == ['PREPARE']


def test_a_scenario_from_the_log_plays_only_what_the_printer_sent_at_a_start():
    """Its messages after the start are the printer's own answer: the simulated printer
    adds no loaded source of its own making to them."""
    scenario = {**load_scenario('ams_whole'), 'source': 'from the log'}
    sim = SimulatedPrinter(scenario)
    name = received(sim)
    sim._command(start_command(name, use_ams=True, ams_mapping=[1]))
    assert len(sim.published) == 1 and sim.status['ams']['tray_now'] == '0'


def test_the_slot_emptied_between_the_upload_and_the_start_is_empty_in_the_report():
    """`ams_slot_empty`: unit 0 slot 1 holds PLA at the upload and is emptied before the
    start, both by its `tray_type` gone and by its presence bit cleared; a request for the
    whole status is then answered with the slot empty, as the connector's one look after
    the gate reads it."""
    sim = SimulatedPrinter('ams_slot_empty')
    name = received(sim)
    slot = sim.status['ams']['ams'][0]['tray'][1]
    assert slot['tray_type'] == 'PLA' and int(sim.status['ams']['tray_exist_bits'], 16) & 0b10
    assert sim.step()                                      # the spool is taken out
    slot = sim.status['ams']['ams'][0]['tray'][1]
    assert 'tray_type' not in slot and not int(sim.status['ams']['tray_exist_bits'], 16) & 0b10
    sim._command(b'{"pushing": {"command": "pushall"}}')
    assert sim.published[-1]['print']['ams']['ams'][0]['tray'][1] == {'id': '1'}
    assert sim.files[name] == b'3mf'


class TestAStartFromASlotOverTheSocket(SimTestCase):
    """What only the real library shows: its start command's `use_ams` and `ams_mapping`
    arrive as the printer's command, and the loaded source it then reports reaches the
    connector."""
    scenario = 'ams_whole'

    def test_the_librarys_start_naming_unit_1_slot_3_loads_it(self):
        path = f'{self.tmp}/{SUFFIXED}'
        with open(path, 'wb') as fh:
            fh.write(CONTENT)
        self.link.upload(path, SUFFIXED)
        self.assertTrue(self.link._printer.start_print(SUFFIXED, 1, use_ams=True,
                                                       ams_mapping=[7]))
        self.assertTrue(self.sim.wait_for(lambda: self.sim.started))
        command = self.sim.commands[-1]
        self.assertEqual((command['use_ams'], command['ams_mapping']), (True, [7]))
        self.wait_until(lambda: self.link.raw_report().get('gcode_state') == 'PREPARE',
                        'the answer to the start')
        self.assertEqual(self.sim.status['ams']['tray_now'], '7')


def test_whoever_waits_on_the_printer_sees_a_command_only_once_it_is_answered(monkeypatch):
    """While a request's answer is being sent, no other thread gets the condition `wait_for`
    waits on. Seen Wed 2026-12-23 on a busy machine: a test that saw the request counted, and
    not yet answered, compared the connector's report with a status it never got."""
    sim = SimulatedPrinter('nozzle_new_form')
    others = []

    def try_it():
        took = sim.changed.acquire(blocking=False)
        others.append(took)
        if took:
            sim.changed.release()

    send = SimulatedPrinter.publish_message

    def publish_message(self, message):
        other = threading.Thread(target=try_it)
        other.start()
        other.join()
        send(self, message)

    monkeypatch.setattr(SimulatedPrinter, 'publish_message', publish_message)
    sim._command(b'{"pushing": {"command": "pushall"}}')
    assert others == [False] and sim.wait_for(lambda: sim.pushalls == 1, timeout=0)
