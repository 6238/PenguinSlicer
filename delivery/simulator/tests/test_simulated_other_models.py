"""The simulated printer as other Bambu Lab models (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Fakes"): the scenario keys `card`, `fun` and `flag3`, `start_answer`, `start_address` and
`model_answer` beside `reports`, and the six hand-written scenarios, every behaviour believed
until cut from a real printer's log (scenarios/README.md). Read from the simulated printer's own
record, with no socket."""

import os

import pytest

from simulator import printer as sp
from simulator.printer import SimulatedPrinter, load_scenario

from test_simulated_printer import NAME, PUSHALL, received, start_of, tell

SCENARIOS = ('p1_changes_only_print', 'p1_slot_emptied_before_start', 'p1_no_card',
             'a1_mini_ams_lite_print', 'x1_idle_snow_ff', 'signed_only_refused')
SDCARD = 'file:///sdcard/'
MODEL_QUESTION = {'info': {'sequence_id': '0', 'command': 'get_version'}}


def scenario(**keys):
    return {**load_scenario('whole_print'), **keys}


def printed(sim):
    """The `print` parts the printer published, in order."""
    return [m['print'] for m in sim.published if isinstance(m, dict) and 'print' in m]


# -- the keys ---------------------------------------------------------------------------------

def test_a_printer_of_changes_marks_its_whole_report_and_its_changes():
    sim = SimulatedPrinter(scenario(reports='changes'))
    [answer] = tell(sim, PUSHALL)
    assert answer == {'print': {**sim.scenario['idle'], 'command': 'push_status', 'msg': 0}}
    sim.publish({'gcode_state': 'RUNNING', 'mc_percent': 0})
    change = printed(sim)[-1]
    assert change == {'command': 'push_status', 'msg': 1, 'gcode_state': 'RUNNING'}


def test_a_printer_that_reports_whole_sends_as_before():
    sim = SimulatedPrinter(scenario())
    tell(sim, PUSHALL)
    assert 'msg' not in printed(sim)[-1]
    sim.publish({'mc_percent': 5})
    assert 'msg' not in printed(sim)[-1] and printed(sim)[-1]['gcode_state'] == 'IDLE'


@pytest.mark.parametrize('card,bits', [('none', 0), ('normal', 1), ('abnormal', 2),
                                       ('readonly', 3)])
def test_the_card_is_in_bits_8_and_9_of_home_flag(card, bits):
    sim = SimulatedPrinter(scenario(card=card, idle={**load_scenario('whole_print')['idle'],
                                                     'home_flag': 0x4001}))
    assert sim.status['home_flag'] == 0x4001 | (bits << 8)


def test_with_no_card_key_home_flag_is_the_idles():
    assert 'home_flag' not in SimulatedPrinter(scenario()).status
    assert 'home_flag' not in SimulatedPrinter(scenario(card='absent')).status


def test_fun_and_flag3_are_in_the_report():
    sim = SimulatedPrinter(scenario(fun='20000000', flag3=16))
    assert (sim.status['fun'], sim.status['flag3']) == ('20000000', 16)


def test_the_model_question_is_answered_as_the_scenario_says():
    """The form seen once, Sun 2026-12-13 in the hosted log: `get_version`, module `ota`,
    `product_name` "Bambu Lab H2S"."""
    [answer] = tell(SimulatedPrinter(scenario(model_answer='Bambu Lab H2S')), MODEL_QUESTION)
    assert answer['info']['command'] == 'get_version'
    assert {'name': 'ota', 'product_name': 'Bambu Lab H2S'}.items() <= \
        answer['info']['module'][0].items()
    assert tell(SimulatedPrinter(scenario()), MODEL_QUESTION) == []
    assert tell(SimulatedPrinter(scenario(model_answer=None)), MODEL_QUESTION) == []


def test_a_start_accepted_is_echoed_then_plays_the_print():
    sim = SimulatedPrinter(scenario(start_answer='accept'))
    tell(sim, start_of(received(sim)))
    echo, first = printed(sim)[0], printed(sim)[1]
    assert (echo['command'], echo['result'], echo['reason']) == \
        ('project_file', 'SUCCESS', 'SUCCESS')
    assert echo['sequence_id'] == '10000000'
    assert first['gcode_state'] == 'PREPARE' and sim.started == [NAME]


def test_a_start_refused_for_verification_starts_nothing():
    sim = SimulatedPrinter('signed_only_refused')
    assert sim.status['fun'] == '20000000'
    tell(sim, start_of(received(sim)))
    [answer] = printed(sim)
    assert (answer['command'], answer['result'], answer['reason']) == \
        ('project_file', 'failed', 'mqtt message verify failed')
    assert sim.started == []


def test_a_start_from_the_card_takes_the_file_on_the_card():
    sim = SimulatedPrinter(scenario(start_address='sdcard'))
    received(sim)
    tell(sim, start_of(NAME))                            # the other form: nothing
    assert sim.started == []
    tell(sim, start_of(NAME, SDCARD))
    assert sim.started == [NAME]


def test_the_file_store_lists_a_folder_by_its_names():
    sim = SimulatedPrinter(scenario(folders=['sdcard']))
    sim.files.update({'top.gcode.3mf': b'a', 'sdcard/part.gcode.3mf': b'bb'})
    assert sim.listing('') == [('top.gcode.3mf', 1)]
    assert sim.listing('sdcard/') == [('part.gcode.3mf', 2)]
    assert sim.listing('sdcard') == [('part.gcode.3mf', 2)]


def test_a_printer_that_prints_from_its_card_refuses_every_file_without_one():
    def refused(**keys):
        return SimulatedPrinter(scenario(**keys)).store_refused('part.gcode.3mf')
    assert refused(card='none', start_address='sdcard').startswith('550')
    assert refused(card='normal', start_address='sdcard') is None
    assert refused(card='none') is None


def test_a_file_for_a_folder_the_file_port_does_not_hold_is_refused():
    assert SimulatedPrinter(scenario()).store_refused('sdcard/part.gcode.3mf').startswith('553')
    assert SimulatedPrinter(scenario(folders=['models'])).store_refused('models/p.gcode.3mf') is None


@pytest.mark.parametrize('key,value', [('card', 'maybe'), ('start_answer', 'ignore'),
                                       ('start_address', 'usb'), ('model_answer', 7),
                                       ('model_answer', '')])
def test_a_key_of_another_value_is_refused(key, value):
    with pytest.raises(ValueError, match=key):
        SimulatedPrinter(scenario(**{key: value}))


# -- the scenarios ----------------------------------------------------------------------------

@pytest.mark.parametrize('name', SCENARIOS)
def test_each_new_scenario_is_invented_and_says_what_is_believed(name):
    loaded = load_scenario(name)
    assert loaded['source'] == 'invented'
    assert loaded['believed'] and all(isinstance(t, str) and t for t in loaded['believed'])
    SimulatedPrinter(loaded)                       # its keys are the printer's
    with open(os.path.join(sp.SCENARIOS, 'README.md'), encoding='utf-8') as fh:
        assert f'`{name}`' in fh.read()


def test_a_p1_plays_its_print_in_changes_alone_and_names_no_file_after_its_finish():
    sim = SimulatedPrinter('p1_changes_only_print')
    tell(sim, start_of(received(sim), SDCARD))
    while sim.step():
        pass
    reports = [part for part in printed(sim) if 'gcode_state' in part]
    assert reports and all(part['msg'] == 1 and 'nozzle_diameter' not in part for part in reports)
    # As a P1P's, Fri 2027-01-01: its report names no file after the finish.
    assert (sim.status['gcode_state'], sim.status['subtask_name'],
            sim.status['nozzle_diameter']) == ('FINISH', '', '0.4')


def test_a_p1s_slot_is_emptied_before_the_start():
    sim = SimulatedPrinter('p1_slot_emptied_before_start')

    def slot():
        return sim.status['ams']['ams'][0]['tray'][1].get('tray_type')
    assert slot() and sim.step() and not slot()


def test_an_a1_mini_prints_from_a_slot_of_its_ams_lite():
    sim = SimulatedPrinter('a1_mini_ams_lite_print')
    tell(sim, start_of(received(sim), SDCARD, use_ams=True, ams_mapping=[2]))
    assert sim.started == [NAME] and sim.status['ams']['tray_now'] == '2'


def test_an_idle_x1s_report_says_no_slot_is_loaded():
    sim = SimulatedPrinter('x1_idle_snow_ff')
    assert sim.status['device']['extruder']['info'][0]['snow'] == 0xFF
