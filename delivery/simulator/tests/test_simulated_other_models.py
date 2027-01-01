"""The simulated printer as other Bambu Lab models (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Fakes"): the scenario keys `card`, `fun` and `flag3`, `start_answer`, `start_address` and
`model_answer` beside `reports`, and the six hand-written scenarios, every behaviour believed
until cut from a real printer's log (scenarios/README.md).

The first half reads the simulated printer's own record with no socket; the second runs the
real PrinterLink and the pinned printer library against each new scenario over loopback
(`make test-sim`), the printer link told its family as a sync answer would tell it."""

import json
import os
import shutil
import tempfile
import unittest

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_relay.model_families import failure_variant, printer_family
from simulator import printer as sp
from simulator.printer import SimulatedPrinter, load_scenario

from connector_fakes import FakeClock
from network_fakes import Arrivals

SCENARIOS = ('p1_changes_only_print', 'p1_slot_emptied_before_start', 'p1_no_card',
             'a1_mini_ams_lite_print', 'x1_idle_snow_ff', 'signed_only_refused')
#: As the relay's own table gives them, so that a wrong cell there fails a print here.
FAMILIES = {name: printer_family(model) for name, model in (
    ('p1', 'P1S'), ('a1', 'A1 mini'), ('x1', 'X1 Carbon'))}


def scenario(**keys):
    return {**load_scenario('whole_print'), **keys}


def printed(sim):
    """The `print` parts the printer published, in order."""
    return [m['print'] for m in sim.published if isinstance(m, dict) and 'print' in m]


# -- the keys, on the printer's own record --------------------------------------------------

def test_a_printer_of_changes_marks_its_whole_report_and_its_changes():
    sim = SimulatedPrinter(scenario(reports='changes'))
    sim._command(json.dumps({'pushing': {'command': 'pushall'}}).encode())
    whole = printed(sim)[-1]
    assert (whole['command'], whole['msg']) == ('push_status', 0)
    assert whole['gcode_state'] == 'IDLE'
    sim.publish({'gcode_state': 'RUNNING', 'mc_percent': 0})
    change = printed(sim)[-1]
    assert change == {'command': 'push_status', 'msg': 1, 'gcode_state': 'RUNNING'}


def test_a_printer_that_reports_whole_sends_as_before():
    sim = SimulatedPrinter(scenario())
    sim._command(json.dumps({'pushing': {'command': 'pushall'}}).encode())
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
    sim = SimulatedPrinter(scenario(model_answer='Bambu Lab P1S'))
    sim._command(json.dumps({'info': {'sequence_id': '0', 'command': 'get_version'}}).encode())
    [answer] = [m for m in sim.published if 'info' in m]
    assert pr.model_in_answer(answer) == 'P1S'
    silent = SimulatedPrinter(scenario())
    silent._command(json.dumps({'info': {'command': 'get_version'}}).encode())
    assert silent.published == []
    none = SimulatedPrinter(scenario(model_answer=None))
    none._command(json.dumps({'info': {'command': 'get_version'}}).encode())
    assert none.published == []


def start(name, address='store'):
    return json.dumps({'print': pr.start_message(name, pr.start_fields(pr.EXTERNAL),
                                                 address)['print']}).encode()


def test_a_start_accepted_is_echoed_then_plays_the_print():
    sim = SimulatedPrinter(scenario(start_answer='accept'))
    sim.files['part.gcode.3mf'] = b'x'
    sim._command(start('part.gcode.3mf'))
    echo, first = printed(sim)[0], printed(sim)[1]
    assert (echo['command'], echo['result'], echo['reason']) == \
        ('project_file', 'SUCCESS', 'SUCCESS')
    assert echo['sequence_id'] == pr.START_SEQUENCE_ID
    assert first['gcode_state'] == 'PREPARE' and sim.started == ['part.gcode.3mf']


def test_a_start_refused_for_verification_starts_nothing():
    sim = SimulatedPrinter(scenario(start_answer='verify_failed'))
    sim.files['part.gcode.3mf'] = b'x'
    sim._command(start('part.gcode.3mf'))
    [answer] = printed(sim)
    assert (answer['command'], answer['result'], answer['reason']) == \
        ('project_file', 'failed', 'mqtt message verify failed')
    assert sim.started == []


def test_a_start_from_the_card_takes_the_file_on_the_card():
    sim = SimulatedPrinter(scenario(start_address='sdcard'))
    sim.files['part.gcode.3mf'] = b'x'
    sim._command(start('part.gcode.3mf', 'store'))       # the other form: nothing
    assert sim.started == []
    sim._command(start('part.gcode.3mf', 'sdcard'))
    assert sim.started == ['part.gcode.3mf']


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


@pytest.mark.parametrize('name', SCENARIOS)
def test_each_new_scenario_is_invented_and_says_what_is_believed(name):
    loaded = load_scenario(name)
    assert loaded['source'] == 'invented'
    assert loaded['believed'] and all(isinstance(t, str) and t for t in loaded['believed'])
    SimulatedPrinter(loaded)                       # its keys are the printer's
    with open(os.path.join(sp.SCENARIOS, 'README.md'), encoding='utf-8') as fh:
        assert f'`{name}`' in fh.read()


def test_the_h2ss_model_answer_is_the_one_seen():
    """Seen once, Sun 2026-12-13 in the hosted log: `get_version`, module `ota`,
    `product_name` "Bambu Lab H2S"."""
    sim = SimulatedPrinter(scenario(model_answer='Bambu Lab H2S'))
    sim._command(json.dumps({'info': {'sequence_id': '0', 'command': 'get_version'}}).encode())
    [answer] = sim.published
    assert answer['info']['command'] == 'get_version'
    assert {'name': 'ota', 'product_name': 'Bambu Lab H2S'}.items() <= \
        answer['info']['module'][0].items()


# -- the connector against each scenario, over loopback ---------------------------------------

@pytest.mark.simulator
class OtherModel(unittest.TestCase):
    scenario = None
    family = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.sim = SimulatedPrinter(self.scenario).start()
        self.addCleanup(self.sim.stop)
        self.clock = FakeClock()
        self.notes = []
        self.arrivals = Arrivals()
        self.link = pr.PrinterLink('127.0.0.1', self.sim.serial, self.sim.access_code,
                                   ports=self.sim.ports, clock=self.clock,
                                   sleep=self.sleep, before_start_wait_s=30)
        self.link.on_note = lambda kind, text, **fields: self.notes.append((kind, fields))
        self.arrivals.attach(self.link)
        self.link.take_family(FAMILIES[self.family])
        self.link.connect()
        self.addCleanup(self.link.disconnect)
        self.until(lambda: self.link._merged.whole_seen, 'the first whole report')

    def sleep(self, seconds):
        """`before_start` waits: the clock moves, and once its request has gone the wait
        lasts until the printer's answer has arrived (an event, never a real interval)."""
        self.clock.advance(seconds)
        self.link._tick()
        if not self.link._gate.pending:
            self.until(lambda: self.link._main_state_seq > self.link._last_send_seq,
                       'the answer to the request for a whole report')

    def until(self, predicate, what):
        self.arrivals.wait_until(predicate, what)

    def sliced(self):
        path = os.path.join(self.tmp, 'sliced.gcode.3mf')
        with open(path, 'wb') as fh:
            fh.write(bytes(range(256)) * 40)
        return path

    def step(self):
        """The printer's next message, waited for until the link has heard it."""
        before = self.arrivals.count
        assert self.sim.step()
        self.until(lambda: self.arrivals.count > before, 'the next message')


class TestAP1PrintOfChangesOnly(OtherModel):
    scenario, family = 'p1_changes_only_print', 'p1'

    def test_the_changes_merge_into_the_whole_report_and_the_file_goes_to_the_card(self):
        self.until(lambda: self.link.model == 'P1S', 'the model answer')
        self.assertIn('believed_model_answer', [kind for kind, _ in self.notes])
        # The file port's connection is a real one: its form is told (`printer_tls`).
        secured = []
        self.link.on_secure = lambda port, form: secured.append((port, form))
        name = 'front bracket-j8f3a2c1.gcode.3mf'
        self.link.upload(self.sliced(), name)
        port, form = secured[0]
        self.assertEqual((port, form['key_type'], form['certificate_version']), ('file', 'RSA 2048', 3))
        self.assertTrue(form['tls_version'].startswith('TLSv1.') and form['cipher'])
        self.assertEqual(list(self.sim.files), [name])
        self.assertTrue(self.link.start(name))
        self.assertTrue(self.sim.wait_for(lambda: self.sim.started))
        self.until(lambda: self.link._merged.print.get('gcode_state') == 'PREPARE', 'PREPARE')
        while self.sim.steps:
            self.step()
        report = self.link._merged.print
        self.assertEqual(report['gcode_state'], 'FINISH')
        # Each change carried only what changed; the merge kept the rest.
        self.assertEqual(report['total_layer_num'], 50)
        self.assertEqual(report['nozzle_diameter'], '0.4')
        self.assertEqual(report['ams']['ams'][0]['tray'][0]['tray_type'], 'PLA')
        snapshot = self.link.snapshot()
        self.assertEqual((snapshot['state'], snapshot['percent']), (pr.FINISHED, 100))
        # As a P1P's, Fri 2027-01-01: its report names no file after the finish.
        self.assertEqual((snapshot['file'], snapshot['job_name']), ('', ''))
        self.assertEqual([n for n, _ in self.notes].count('believed_model_start'), 1)

    def test_a_file_for_the_folder_orca_names_does_not_arrive_and_is_not_found_to_remove(self):
        """What a P1P did on Thu 2026-12-31 while the relay named the folder `sdcard/`; the next
        sync answer's family mends it with no restart."""
        name = 'front bracket-j8f3a2c1.gcode.3mf'
        self.link.take_family({**FAMILIES['p1'], 'upload_folder': 'sdcard/'})
        with self.assertRaisesRegex(pr.UploadFailed, 'did not confirm') as caught:
            self.link.upload(self.sliced(), name)
        self.assertIn('553 Could not create file.', caught.exception.detail)
        self.assertEqual(failure_variant('P1P', caught.exception.detail), 'storage_card')
        # A folder it has not is listed as an empty one, which shows nothing.
        self.assertEqual(self.link.delete(name), (
            pr.UNCONFIRMED, '550 Delete operation failed.; its listing does not settle it'))
        self.link.take_family(FAMILIES['p1'])
        self.link.upload(self.sliced(), name)
        self.assertEqual(self.link.delete(name)[0], pr.REMOVED)
        # Asked again, beside another file, as on Fri 2027-01-01.
        self.link.upload(self.sliced(), 'other-j7e2b1d0.gcode.3mf')
        self.assertEqual(self.link.delete(name), (
            pr.NOT_ON_PRINTER, '550 Delete operation failed.; its listing does not hold it'))


class TestAP1SlotEmptiedBeforeTheStart(OtherModel):
    scenario, family = 'p1_slot_emptied_before_start', 'p1'

    def test_the_whole_report_before_the_start_finds_the_slot_empty(self):
        job = {'id': 'j8f3a2c1', 'print_from': {'kind': 'ams', 'unit': 0, 'slot': 1}}
        self.assertEqual(pr.slot_look(self.link._merged.print, job['print_from'])[0],
                         pr.SLOT_HOLDS)                 # what the Send step read
        self.step()                                     # the spool comes out
        self.clock.advance(300)                         # the gate's gap since the connection
        refusal = self.link.before_start(job)
        self.assertEqual(refusal['code'], 'delivery.filament_source_empty')


class TestAP1WithNoCard(OtherModel):
    scenario, family = 'p1_no_card', 'p1'

    def test_the_card_reads_none_and_the_upload_is_refused(self):
        self.assertEqual((self.link._merged.print['home_flag'] >> 8) & 3, 0)
        with self.assertRaises(pr.UploadFailed):
            self.link.upload(self.sliced(), 'part-j8f3a2c1.gcode.3mf')


class TestAnA1MiniWithAnAmsLite(OtherModel):
    scenario, family = 'a1_mini_ams_lite_print', 'a1'

    def test_a_print_from_a_slot_of_the_ams_lite(self):
        self.until(lambda: self.link.model == 'A1 mini', 'the model answer')
        self.link.upload(self.sliced(), 'part-j8f3a2c1.gcode.3mf')
        job = {'id': 'j8f3a2c1', 'print_from': {'kind': 'ams', 'unit': 0, 'slot': 2}}
        self.clock.advance(300)
        self.assertIsNone(self.link.before_start(job))
        self.assertTrue(self.link.start('part-j8f3a2c1.gcode.3mf', job['print_from']))
        self.assertTrue(self.sim.wait_for(lambda: self.sim.started))
        start = [c for c in self.sim.commands if c.get('command') == 'project_file'][-1]
        self.assertEqual((start['use_ams'], start['ams_mapping']), (True, [2]))
        self.assertEqual(start['url'], 'file:///sdcard/part-j8f3a2c1.gcode.3mf')
        self.until(lambda: self.link._merged.print.get('ams', {}).get('tray_now') == '2',
                   'the slot loaded')


class TestAnX1IdleWithSnowFF(OtherModel):
    scenario, family = 'x1_idle_snow_ff', 'x1'

    def test_the_idle_report_carries_snow_ff_and_the_start_goes_to_the_store(self):
        info = self.link._merged.print['device']['extruder']['info'][0]
        self.assertEqual(info['snow'], 0xFF)
        self.assertIsNone(self.link.before_start({'id': 'j8f3a2c1'}))   # reports whole
        self.link.upload(self.sliced(), 'part-j8f3a2c1.gcode.3mf')
        self.assertIn('part-j8f3a2c1.gcode.3mf', self.sim.files)
        self.assertTrue(self.link.start('part-j8f3a2c1.gcode.3mf'))
        self.assertTrue(self.sim.wait_for(lambda: self.sim.started))


class TestAStartRefusedForSigning(OtherModel):
    scenario, family = 'signed_only_refused', 'x1'

    def test_the_refusal_is_the_starts_answer_and_nothing_prints(self):
        self.assertEqual(self.link._merged.print['fun'], '20000000')
        self.link.upload(self.sliced(), 'part-j8f3a2c1.gcode.3mf')
        self.assertTrue(self.link.start('part-j8f3a2c1.gcode.3mf'))
        self.until(lambda: self.link.start_answer('j8f3a2c1') is not None, 'the answer')
        self.assertEqual(self.link.start_answer('j8f3a2c1'),
                         {'command': 'project_file', 'result': 'failed',
                          'reason': 'mqtt message verify failed'})
        self.assertEqual(self.sim.started, [])
        self.assertIn('believed_model_start_answer', [kind for kind, _ in self.notes])
