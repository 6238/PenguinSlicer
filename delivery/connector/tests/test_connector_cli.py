"""The commands. Everything that touches a network, a printer or a clock is injected, so
the whole suite runs in milliseconds.

Ported from the original connector's test_main.py. Rewritten: `run` and `status` were driven
with mock.Mock relay clients, so "posts no snapshot" was an assertion about a mock; they now
use the shared FakeRelay, and the assertions are about what was sent. New: the command
dispatch in main(), run's last-resort error paths, a download directory left too open by
an older install, and status for a printer link that raises."""
import argparse
import io
import json
import os
import re
import shutil
import signal
import stat
import tempfile
import unittest
from unittest import mock

from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import connection_check as cc
from penguin_delivery_connector.commands import DEFAULT as DEFAULT_COMMANDS
from penguin_delivery_connector.system_check import Finding
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.relay_client import ChallengeDetected, RelayError, Unpaired

from connector_fakes import FakeCheck, FakeClock, FakeRelay

#: The address of PenguinSlicer each `pair` here is given (the connector has none of its own).
BACKEND = 'https://example.test'
#: What `code_words` says for a packed wheel on a computer in Los Angeles.
CODE_WORDS = 'code fd9f31483dc2, built Sat 2026-12-05 14:03 PST'
#: The wall clock's reading at the fake clock's zero.
WALL = 1_764_352_000.0


class TestCodeGeneration(unittest.TestCase):
    def test_the_alphabet_is_crockford_without_lookalikes(self):
        """The connector must not import the relay (it is not installed beside it), so the
        alphabet lives in two places; delivery/tests pins the two copies together."""
        self.assertEqual(main_mod.ALPHABET, '0123456789ABCDEFGHJKMNPQRSTVWXYZ')

    def test_codes_are_eight_symbols_and_never_all_digits(self):
        for _ in range(300):
            code = main_mod.generate_pairing_code()
            self.assertEqual(len(code), 8)
            self.assertFalse(code.isdigit())
            for ch in code:
                self.assertIn(ch, main_mod.ALPHABET)

    def test_an_all_digit_draw_is_redrawn(self):
        """An all-digit code would load out of an unquoted YAML value as an int."""
        draws = list('01234567') + list('ABCDEFGH')
        with mock.patch.object(pairing.secrets, 'choice',
                               lambda alphabet: draws.pop(0)):
            self.assertEqual(main_mod.generate_pairing_code(), 'ABCDEFGH')
        self.assertEqual(draws, [])

    def test_display_form(self):
        self.assertEqual(main_mod.format_pairing_code('7K3MQ9XW'), '7K3M-Q9XW')


class FakePrinterLink:
    """Stands in for printer.PrinterLink."""

    instances = []

    def __init__(self, ip, serial, access_code, **kwargs):
        self.ip, self.serial, self.access_code = ip, serial, access_code
        self.kwargs = kwargs
        self.connected = False
        self.connects = 0
        self.disconnects = 0
        self.snapshots = [{'state': 'idle', 'file': '', 'percent': None,
                           'remaining_min': None, 'layer': 0, 'layers': 0, 'error': None,
                           # As the real link: the model and name it was given, which
                           # come from the printer's announcement on the network.
                           'printer': {'model': kwargs.get('model'),
                                       'name': kwargs.get('name'), 'serial': serial}}]
        FakePrinterLink.instances.append(self)

    def connect(self):
        self.connected = True
        self.connects += 1

    def disconnect(self):
        self.connected = False
        self.disconnects += 1

    def snapshot(self):
        return self.snapshots[-1]


class SilentPrinterLink(FakePrinterLink):
    """A printer that never reports: wrong access code, or Developer Mode off."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.snapshots = [{'state': 'unreachable', 'file': '', 'percent': None,
                           'remaining_min': None, 'layer': 0, 'layers': 0,
                           'error': None, 'printer': {'model': None, 'name': None,
                                                      'serial': None}}]


class PairTestCase(unittest.TestCase):
    def setUp(self):
        FakePrinterLink.instances = []
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')
        self.out = io.StringIO()
        self.clock = FakeClock()
        #: The connection check, faked (all six steps pass unless a test says otherwise),
        #: and the relay its reports go to.
        self.check = FakeCheck()
        self.relay = FakeRelay()

    def run_pair(self, answers, argv=None, discovered=(), link=FakePrinterLink,
                 backend=BACKEND):
        """`pair` as typed with PenguinSlicer's address, which it requires, unless `argv`
        gives one or `backend` is None."""
        argv = list(argv or []) + ['--config', self.path]
        if backend is not None and '--backend' not in argv:
            argv += ['--backend', backend]
        args = main_mod.build_parser().parse_args(['pair'] + argv)
        with mock.patch.object(main_mod, 'PrinterLink', link), \
             mock.patch.object(main_mod, 'discover', lambda **kw: list(discovered)), \
             mock.patch.object(main_mod, 'run_check', self.check), \
             mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: self.relay):
            return main_mod.cmd_pair(args, ask=iter(answers).__next__, out=self.out,
                                     clock=self.clock, sleep=self.clock.sleep,
                                     wall=lambda: WALL + self.clock())


class TestPair(PairTestCase):
    def code_path(self):
        return os.path.join(self.dir, 'pairing-code.json')

    def test_a_typed_ip_and_serial_are_written(self):
        code = self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertEqual(code, 0)
        written = cfg.load_config(self.path)
        self.assertEqual(written.printer_ip, '10.0.0.42')
        self.assertEqual(written.printer_serial, '01P00A')
        self.assertEqual(written.access_code, '12345678')
        self.assertTrue(pairing.is_connector_id(written.connector_id))
        self.assertEqual(written.pairing_code, '')
        self.assertEqual(written.token, '')
        self.assertEqual(written.backend_url, BACKEND)

    def test_the_code_is_shown_and_kept_in_its_own_file_only(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        text = self.out.getvalue()
        code = pairing.load_code(self.code_path())
        self.assertTrue(pairing.is_pairing_code(code))
        self.assertIn(main_mod.format_pairing_code(code), text)
        self.assertIn('PenguinSlicer', text)
        self.assertIn('15 minutes', text)
        self.assertNotIn(code, open(self.path, encoding='utf-8').read())
        for word in ('team', 'Team', 'student', 'mentor', 'pairing_code:'):
            self.assertNotIn(word, text)

    def test_a_discovered_printer_needs_only_the_access_code(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['1', '12345678'], discovered=found)
        written = cfg.load_config(self.path)
        self.assertEqual(written.printer_ip, '10.0.0.42')
        self.assertEqual(written.printer_serial, '01P00A')

    def test_the_printers_name_and_model_are_kept_from_its_report(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['1', '12345678'], discovered=found)
        written = cfg.load_config(self.path)
        self.assertEqual((written.printer_name, written.printer_model), ('Shop H2S', 'H2S'))
        self.assertNotIn('only the', self.out.getvalue())

    def test_a_printer_found_by_its_typed_address_has_no_name_and_nobody_types_one(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        written = cfg.load_config(self.path)
        self.assertEqual((written.printer_name, written.printer_model), ('', ''))
        self.assertNotIn('printer name', self.out.getvalue().lower())   # never asked

    def test_a_model_other_than_the_h2s_is_said_and_paired_all_the_same(self):
        found = [{'serial': '01S00C', 'model': 'X1C', 'name': 'Lab X1',
                  'ip': '10.0.0.43'}]
        self.assertEqual(self.run_pair(['1', '12345678'], discovered=found), 0)
        text = self.out.getvalue()
        self.assertIn('Only the Bambu Lab H2S is supported so far', text)
        self.assertIn('X1C', text)
        self.assertEqual(cfg.load_config(self.path).printer_model, 'X1C')
        self.assertIsNotNone(pairing.load_code(self.code_path()))

    def test_pair_on_a_paired_connector_says_so_and_changes_nothing(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        cfg.save_token('signed', self.path)
        pairing.clear_code(self.code_path())
        before = open(self.path, 'rb').read()
        self.out = io.StringIO()
        FakePrinterLink.instances = []
        self.assertEqual(self.run_pair([]), 0)           # asks nothing
        text = self.out.getvalue()
        self.assertIn('already paired', text)
        self.assertIn(BACKEND, text)
        self.assertIn('01P00A', text)
        self.assertIn('--fresh', text)
        self.assertEqual(open(self.path, 'rb').read(), before)
        self.assertFalse(os.path.exists(self.code_path()))
        self.assertEqual(FakePrinterLink.instances, [])

    def test_a_paired_connector_is_named_by_the_printers_name_when_it_has_one(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['1', '12345678'], discovered=found)
        cfg.save_token('signed', self.path)
        self.out = io.StringIO()
        self.run_pair([])
        self.assertIn('Shop H2S', self.out.getvalue())

    def test_fresh_keeps_the_connector_id_blanks_the_token_and_shows_a_new_code(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        first = cfg.load_config(self.path)
        first_code = pairing.load_code(self.code_path())
        cfg.save_token('signed', self.path)
        self.out = io.StringIO()
        self.assertEqual(self.run_pair(['10.0.0.42', '01P00A', '12345678'],
                                       argv=['--fresh']), 0)
        written = cfg.load_config(self.path)
        self.assertEqual(written.connector_id, first.connector_id)
        self.assertEqual(written.token, '')
        code = pairing.load_code(self.code_path())
        self.assertTrue(pairing.is_pairing_code(code))
        self.assertNotEqual(code, first_code)
        text = self.out.getvalue()
        self.assertIn(main_mod.format_pairing_code(code), text)
        self.assertIn('Unpair the printer in PenguinSlicer first', text)

    def test_re_running_on_an_unpaired_connector_keeps_its_id_and_makes_a_new_code(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        first = cfg.load_config(self.path).connector_id
        first_code = pairing.load_code(self.code_path())
        self.out = io.StringIO()
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertEqual(cfg.load_config(self.path).connector_id, first)
        self.assertNotEqual(pairing.load_code(self.code_path()), first_code)

    def test_a_connector_id_that_is_not_one_is_replaced(self):
        cfg.save_config(cfg.ConnectorConfig(connector_id='not-an-id'), path=self.path)
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertTrue(pairing.is_connector_id(cfg.load_config(self.path).connector_id))

    def test_the_backend_url_is_printed_so_a_typo_is_visible(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertIn(BACKEND, self.out.getvalue())

    def test_an_http_address_is_taken_as_an_https_one_with_no_option_and_no_warning(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'],
                           argv=['--backend', 'http://192.168.1.5:6238'])
        self.assertEqual(rc, 0)
        written = cfg.load_config(self.path)
        self.assertEqual(written.backend_url, 'http://192.168.1.5:6238')
        text = self.out.getvalue()
        for word in ('WARNING', 'warning', 'development', 'unverified', '--dev'):
            self.assertNotIn(word, text)

    def test_pair_takes_no_dev_option(self):
        with mock.patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
            main_mod.build_parser().parse_args(['pair', '--dev'])

    def test_a_printer_that_never_answers_refuses_to_continue(self):
        self.check = FakeCheck('first_message', reason='silent')
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=SilentPrinterLink)
        self.assertNotEqual(rc, 0)
        text = self.out.getvalue()
        self.assertIn('LAN-only mode', text)
        self.assertIn('Developer Mode', text)
        self.assertFalse(os.path.exists(self.path))

    def test_it_waits_on_the_injected_clock_and_not_on_time_sleep(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=SilentPrinterLink)
        self.assertGreater(len(self.clock.slept), 1)

    def test_the_printer_link_is_closed_either_way(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertEqual(FakePrinterLink.instances[-1].disconnects, 1)
        self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=SilentPrinterLink)
        self.assertEqual(FakePrinterLink.instances[-1].disconnects, 1)

    def test_the_access_code_is_never_echoed(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertNotIn('12345678', self.out.getvalue())

    def test_pair_says_how_to_run_the_connector_by_hand(self):
        """The connector runs by hand on any platform: pair writes the file and says how to
        run the connector, and that is all."""
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertIn('  `uv run connector.py run`', self.out.getvalue())

    def test_pair_names_the_printer_connector_on_its_screen(self):
        """The design of Thu 2026-12-03, "The words a user reads": the connector's own screen
        says "the printer connector", and names no kind of network."""
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        text = ' '.join(self.out.getvalue().split())
        self.assertIn('Many networks do not pass on the announcement a printer makes, so '
                      'typing the address is common.', text)
        self.assertIn('The printer connector offers it to PenguinSlicer, and shows a new code '
                      'if this one runs out.', text)
        self.assertIn('Start the printer connector, if it is not running, and leave it '
                      'running:', text)
        cfg.save_token('signed', self.path)
        self.out = io.StringIO()
        self.run_pair([])
        self.assertIn('The printer connector is already paired with PenguinSlicer at '
                      f'{BACKEND}', self.out.getvalue())


class TestPairRunsTheConnectionCheck(PairTestCase):
    """The design of Thu 2026-12-03, "The connection check": `pair` runs it when the printer
    does not answer, and as soon as an address is typed (the first two steps); each step's
    outcome goes to PenguinSlicer as a report without the token."""

    FINDING = Finding('macos', 'macOS is keeping the printer connector from reaching the '
                               'printer; allow it under Local Network.')
    TYPED = ['10.0.0.42', '01P00A', '12345678']

    def failing(self, step):
        return FakeCheck(step, reason='in_the_way' if step == 'system' else 'other',
                         detail='the reason', finding=self.FINDING)

    def said(self):
        return ' '.join(self.out.getvalue().split())

    def test_pair_says_the_first_failing_steps_sentence(self):
        for step in cc.STEPS:
            with self.subTest(step=step):
                self.out, self.relay = io.StringIO(), FakeRelay()
                self.check = self.failing(step)
                rc = self.run_pair(self.TYPED, link=SilentPrinterLink)
                self.assertEqual(rc, 1)
                self.assertFalse(os.path.exists(self.path))
                for other in cc.STEPS:
                    failed = cc.Step(other, cc.FAILED, 'other', 1, detail='the reason')
                    words = cc.sentence(failed, self.FINDING, DEFAULT_COMMANDS)[1]
                    if other == step:
                        self.assertIn(' '.join(words.split()), self.said())
                    else:
                        self.assertNotIn(' '.join(words.split()), self.said(), other)

    def test_a_typed_address_is_checked_before_any_other_question(self):
        self.check = self.failing('system')
        answers = iter(self.TYPED)
        args = main_mod.build_parser().parse_args(['pair', '--config', self.path,
                                                   '--backend', BACKEND])
        with mock.patch.object(main_mod, 'PrinterLink', FakePrinterLink), \
             mock.patch.object(main_mod, 'discover', lambda **kw: []), \
             mock.patch.object(main_mod, 'run_check', self.check), \
             mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: self.relay):
            rc = main_mod.cmd_pair(args, ask=answers.__next__, out=self.out, clock=self.clock,
                                   sleep=self.clock.sleep, wall=lambda: WALL)
        self.assertEqual(rc, 1)
        self.assertEqual(next(answers), '01P00A')       # the serial was never asked
        self.assertNotIn('printer serial', self.out.getvalue())
        self.assertEqual(FakePrinterLink.instances, [])
        self.assertEqual(self.check.calls, [{'address': '10.0.0.42', 'serial': None,
                                             'access_code': None, 'ports': None,
                                             'reach_only': True}])
        # The system's sentence comes first, before anything about the printer.
        after = self.out.getvalue().split('printer IP address: ', 1)[1]
        self.assertEqual(after, self.FINDING.sentence + '\n')
        self.assertNotIn('cannot reach the printer', self.out.getvalue())

    def test_a_printer_chosen_from_those_heard_is_not_checked_before_it_is_tried(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S', 'ip': '10.0.0.42'}]
        self.assertEqual(self.run_pair(['1', '12345678'], discovered=found), 0)
        self.assertEqual(self.check.calls, [])
        self.assertEqual(self.relay.telemetry_bodies, [])

    def test_a_printer_that_answers_needs_no_full_check_and_sends_no_report(self):
        self.assertEqual(self.run_pair(self.TYPED), 0)
        self.assertEqual([c['reach_only'] for c in self.check.calls], [True])
        self.assertEqual(self.relay.telemetry_bodies, [])

    def test_the_full_check_runs_with_what_was_typed(self):
        self.check = self.failing('login')
        self.run_pair(self.TYPED, link=SilentPrinterLink,
                      argv=['--printer-ports', '18883,10990'])
        self.assertEqual(self.check.calls[-1], {
            'address': '10.0.0.42', 'serial': '01P00A', 'access_code': '12345678',
            'ports': {'mqtt': 18883, 'ftps': 10990}, 'reach_only': False})

    def test_a_check_that_finds_nothing_while_the_printer_stays_silent_says_so(self):
        rc = self.run_pair(self.TYPED, link=SilentPrinterLink)
        self.assertEqual(rc, 1)
        self.assertIn('Every step of the connection check passed, but the printer sent no '
                      'report in time. Run `uv run connector.py pair` again.', self.said())

    def test_each_steps_outcome_is_a_report_from_pair_without_a_token(self):
        self.check = FakeCheck('login', reason='access_code')
        self.run_pair(self.TYPED, link=SilentPrinterLink)
        [(body, token)] = self.relay.telemetry_bodies
        self.assertIsNone(token)
        self.assertTrue(pairing.is_connector_id(body['connector']))
        reports = body['reports']
        self.assertEqual([r['event'] for r in reports], ['connection_checked'] * 6)
        system = main_mod.system_check.system_name(main_mod.sys.platform)
        self.assertEqual([r['fields'] for r in reports], [
            {'step': 'ports', 'outcome': 'ok', 'took_ms': 7, 'system': system,
             'command': 'pair'},
            {'step': 'system', 'outcome': 'ok', 'took_ms': 7, 'system': system,
             'command': 'pair'},
            {'step': 'tls', 'outcome': 'ok', 'took_ms': 7, 'system': system,
             'command': 'pair'},
            {'step': 'login', 'outcome': 'failed', 'reason': 'access_code', 'took_ms': 12,
             'system': system, 'command': 'pair'},
            {'step': 'first_message', 'outcome': 'not_reached', 'took_ms': 0,
             'system': system, 'command': 'pair'},
            {'step': 'file_port', 'outcome': 'not_reached', 'took_ms': 0, 'system': system,
             'command': 'pair'}])
        self.assertNotIn('12345678', json.dumps(body))

    def test_an_address_that_cannot_be_a_name_is_the_ports_sentence_not_a_traceback(self):
        """`192.168.1..5`, typed: the real connection check, whose name lookup refuses it
        before any packet is sent."""
        def real_check(address, serial, access_code, ports=None, *, clock=None,
                       reach_only=False):
            return cc.check(address, serial, access_code, ports, system=lambda *a: None,
                            clock=clock, reach_only=reach_only)

        self.check = real_check
        rc = self.run_pair(['192.168.1..5', '01P00A', '12345678'])
        self.assertEqual(rc, 1)
        self.assertIn('This computer cannot reach the printer at that address', self.said())
        self.assertNotIn('printer serial', self.out.getvalue())
        self.assertFalse(os.path.exists(self.path))
        [(body, _token)] = self.relay.telemetry_bodies
        self.assertEqual(body['reports'][0]['fields']['step'], 'ports')
        self.assertEqual(body['reports'][0]['fields']['reason'], 'name')

    def test_a_failed_reach_is_reported_too(self):
        self.check = self.failing('ports')
        self.run_pair(self.TYPED)
        [(body, token)] = self.relay.telemetry_bodies
        self.assertIsNone(token)
        self.assertEqual([(r['fields']['step'], r['fields']['outcome'])
                          for r in body['reports']][:3],
                         [('ports', 'failed'), ('system', 'ok'), ('tls', 'not_reached')])

    def test_pair_never_says_the_old_paragraph_or_names_a_kind_of_network(self):
        kind_of_network = re.compile(r'\b(?!(?:its|the|a)\b)\w+ network\b', re.IGNORECASE)
        for step in (None,) + cc.STEPS:
            with self.subTest(step=step):
                self.out, self.relay = io.StringIO(), FakeRelay()
                self.check = self.failing(step) if step else FakeCheck()
                self.run_pair(self.TYPED, link=SilentPrinterLink)
                text = self.said()
                for old in ('did not answer. Check that it is in LAN-only mode',
                            'Bambu firmware rejects print starts', 'school', 'shop network'):
                    self.assertNotIn(old, text)
                found = [m.group(0) for m in kind_of_network.finditer(
                    text.replace('Local Network', ''))]
                self.assertEqual(found, [])


class TestPairPrompting(PairTestCase):
    def test_an_empty_answer_is_asked_again(self):
        self.run_pair(['', '10.0.0.42', '', '01P00A', '', '12345678'])
        written = cfg.load_config(self.path)
        self.assertEqual(written.printer_ip, '10.0.0.42')
        self.assertEqual(written.printer_serial, '01P00A')
        self.assertEqual(written.access_code, '12345678')

    def test_an_empty_answer_at_the_menu_is_asked_again(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['', '1', '12345678'], discovered=found)
        self.assertEqual(self.out.getvalue().count('printer: '), 2)
        self.assertEqual(cfg.load_config(self.path).printer_ip, '10.0.0.42')

    def test_a_number_that_is_not_on_the_menu_is_asked_again(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['9', '1', '12345678'], discovered=found)
        self.assertIn('There is no printer 9', self.out.getvalue())
        self.assertEqual(cfg.load_config(self.path).printer_ip, '10.0.0.42')

    def test_an_ip_typed_at_the_menu_is_taken_as_an_address(self):
        found = [{'serial': '01P00A', 'model': 'H2S', 'name': 'Shop H2S',
                  'ip': '10.0.0.42'}]
        self.run_pair(['10.0.0.99', '01P00B', '12345678'], discovered=found)
        written = cfg.load_config(self.path)
        self.assertEqual(written.printer_ip, '10.0.0.99')
        self.assertEqual(written.printer_serial, '01P00B')

    def test_a_printer_link_that_raises_is_a_message_not_a_traceback(self):
        class Exploding(FakePrinterLink):
            def connect(self):
                raise RuntimeError('No module named bambulabs_api')

        self.check = FakeCheck('login', reason='access_code')
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=Exploding)
        self.assertNotEqual(rc, 0)
        text = self.out.getvalue()
        self.assertIn('No module named bambulabs_api', text)
        self.assertIn('The printer refused the access code', text)
        self.assertFalse(os.path.exists(self.path))

    def test_a_printer_link_that_cannot_even_be_built_is_a_message_too(self):
        def explode(*a, **kw):
            raise OSError('invalid address')

        rc = self.run_pair(['not-an-ip', '01P00A', '12345678'], link=explode)
        self.assertNotEqual(rc, 0)
        self.assertIn('invalid address', self.out.getvalue())
        self.assertFalse(os.path.exists(self.path))

    def test_discovery_that_cannot_listen_falls_back_to_a_typed_address(self):
        def refuse(**kwargs):
            raise OSError('address already in use')

        args = main_mod.build_parser().parse_args(['pair', '--config', self.path,
                                                   '--backend', BACKEND])
        answers = iter(['10.0.0.42', '01P00A', '12345678'])
        with mock.patch.object(main_mod, 'PrinterLink', FakePrinterLink), \
             mock.patch.object(main_mod, 'discover', refuse), \
             mock.patch.object(main_mod, 'run_check', self.check):
            rc = main_mod.cmd_pair(args, ask=answers.__next__, out=self.out,
                                   clock=self.clock, sleep=self.clock.sleep,
                                   wall=lambda: WALL + self.clock())
        self.assertEqual(rc, 0)
        self.assertIn('Could not listen for printers (address already in use)',
                      self.out.getvalue())
        self.assertEqual(cfg.load_config(self.path).printer_ip, '10.0.0.42')

    def test_an_unreadable_old_config_is_replaced_with_a_new_code(self):
        with open(self.path, 'w') as fh:
            fh.write('pairing_code = "7K3M')          # a pair that died mid-write
        self.assertEqual(self.run_pair(['10.0.0.42', '01P00A', '12345678']), 0)
        code = pairing.load_code(os.path.join(self.dir, 'pairing-code.json'))
        self.assertTrue(main_mod.is_pairing_code(code))

    def test_a_backend_that_is_not_a_url_is_refused_before_any_question(self):
        rc = self.run_pair([], argv=['--backend', 'penguins'])
        self.assertEqual(rc, 2)
        self.assertIn('http:// or https://', self.out.getvalue())


class RecordingExecutor(rl.InlineExecutor):
    def __init__(self):
        self.shutdowns = 0

    def shutdown(self, wait=True):
        self.shutdowns += 1


class RunTestCase(unittest.TestCase):
    def setUp(self):
        FakePrinterLink.instances = []
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')
        self.code_path = os.path.join(self.dir, 'pairing-code.json')
        self.relay = FakeRelay(token='signed')
        self.downloads = os.path.join(self.dir, 'downloads')
        self.out = io.StringIO()
        self.clock = FakeClock()
        self.executor = RecordingExecutor()
        self.loops = []

    def write_config(self, **overrides):
        values = dict(backend_url='https://example.test', printer_ip='10.0.0.42',
                      printer_serial='01P00A', access_code='12345678',
                      pairing_code='7K3MQ9XW', token='signed')
        values.update(overrides)
        cfg.save_config(cfg.ConnectorConfig(**values), path=self.path)

    def _stop(self, seconds):
        raise KeyboardInterrupt

    def run_run(self, link=FakePrinterLink, sleep=None, extra=()):
        """Runs the real RunLoop, so the real preflight check runs, with the tick sleep
        replaced by a Ctrl-C: one tick, then out."""
        args = main_mod.build_parser().parse_args(['run', '--config', self.path, *extra])
        relay = self.relay
        self.relay_args = []

        def make_relay(*a, **kw):
            self.relay_args.append((a, kw))
            relay.token = kw.get('token')
            return relay

        def make_loop(config, client, printer, **kwargs):
            kwargs['executor'] = self.executor
            kwargs['sleep'] = self._stop
            loop = rl.RunLoop(config, client, printer, **kwargs)
            self.loops.append(loop)
            return loop

        with mock.patch.object(main_mod, 'PrinterLink', link), \
             mock.patch.object(main_mod, 'RelayClient', make_relay), \
             mock.patch.object(main_mod, 'RunLoop', make_loop):
            return main_mod.cmd_run(args, out=self.out, download_dir=self.downloads,
                                    clock=self.clock, sleep=sleep or self.clock.sleep,
                                    wall=lambda: 1_789_300_000.0 + self.clock())


class TestRun(RunTestCase):
    def test_run_holds_an_idle_sync_on_a_thread_of_its_own(self):
        """Phase 5's rhythms: `run` gives its loop the held sync's runner, so an idle connector
        talking to a relay that holds makes about one request a minute."""
        self.write_config()
        self.run_run()
        self.assertIsInstance(self.loops[-1].held_executor, rl.HeldThread)

    def test_run_names_the_printer_connector_and_its_code_when_it_starts(self):
        """The code id and build time, as `code_words` puts them (test_connector_code_id.py),
        are how a person tells that a start picked up new code."""
        self.write_config()
        with mock.patch.object(main_mod, 'code_words', lambda: CODE_WORDS):
            self.run_run()
        self.assertIn(f'The printer connector ({CODE_WORDS}) is running for '
                      'PenguinSlicer at https://example.test, for the printer at 10.0.0.42.',
                      self.out.getvalue())

    def test_run_offers_its_pairing_code_every_six_seconds(self):
        self.write_config()
        self.run_run()
        self.assertEqual(self.loops[-1].exchange_interval, 6.0)

    def test_the_help_a_person_reads_shows_no_option_for_any_rhythm(self):
        """The offer's rhythm is six seconds for every person; the rhythms are settings for
        the suites only (they wait on no real time), so `run --help` names none of them."""
        parser = main_mod.build_parser()
        run = next(action for action in parser._actions
                   if isinstance(action, argparse._SubParsersAction)).choices['run']
        helped = parser.format_help() + run.format_help()
        for option in ('--pairing-offer-seconds', '--sync-printing-seconds',
                       '--restart-jitter-seconds', '--tick-seconds', '--sync-taking-seconds',
                       '--start-poll-seconds', '--retry-seconds'):
            self.assertNotIn(option, helped)
        self.assertNotIn('SECONDS', helped)

    def test_run_takes_the_offer_rhythm_a_test_gives_it(self):
        self.write_config()
        self.run_run(extra=['--pairing-offer-seconds', '5'])
        self.assertEqual(self.loops[-1].exchange_interval, 5.0)

    def test_run_takes_an_offer_rhythm_under_a_second(self):
        # The relay's ten offers a minute from one address are the relay's to enforce; a
        # joined run sets that limit higher with its offers (front server,
        # PENGUIN_RELAY_RATE_LIMITS).
        self.write_config()
        self.run_run(extra=['--pairing-offer-seconds', '0.02'])
        self.assertEqual(self.loops[-1].exchange_interval, 0.02)

    def test_run_looks_syncs_while_taking_and_polls_after_a_start_at_its_defaults_unless_told(self):
        self.write_config()
        self.run_run()
        loop = self.loops[-1]
        self.assertEqual((loop.tick_seconds, loop.sync_taking_seconds, loop.start_poll_seconds,
                          loop.retry_seconds), (1.0, 1.0, 2.0, 1.0))
        self.run_run(extra=['--tick-seconds', '0.02', '--sync-taking-seconds', '0.03',
                            '--start-poll-seconds', '0.04', '--retry-seconds', '0.05'])
        loop = self.loops[-1]
        self.assertEqual((loop.tick_seconds, loop.sync_taking_seconds, loop.start_poll_seconds,
                          loop.retry_seconds), (0.02, 0.03, 0.04, 0.05))

    def test_a_tick_taking_start_poll_or_retry_rhythm_of_zero_or_not_a_number_is_refused(self):
        for option in ('--tick-seconds', '--sync-taking-seconds', '--start-poll-seconds',
                       '--retry-seconds'):
            for bad in ('0', '-1', 'inf', 'nan', 'soon'):
                with self.assertRaises(SystemExit), mock.patch('sys.stderr', io.StringIO()):
                    main_mod.build_parser().parse_args(['run', '--config', self.path, option,
                                                        bad])

    def test_an_offer_rhythm_of_zero_or_less_is_refused(self):
        for bad in ('0', '-3', 'inf', 'soon'):
            with self.assertRaises(SystemExit), mock.patch('sys.stderr', io.StringIO()):
                main_mod.build_parser().parse_args(
                    ['run', '--config', self.path, '--pairing-offer-seconds', bad])

    def test_run_syncs_a_print_and_waits_after_a_restart_ten_seconds_unless_told(self):
        self.write_config()
        self.run_run()
        self.assertEqual((self.loops[-1].sync_printing_seconds,
                          self.loops[-1].restart_jitter_seconds), (10.0, 10.0))

    def test_run_takes_the_printing_and_restart_rhythms_a_test_gives_it(self):
        self.write_config()
        self.run_run(extra=['--sync-printing-seconds', '0.5', '--restart-jitter-seconds', '0'])
        self.assertEqual((self.loops[-1].sync_printing_seconds,
                          self.loops[-1].restart_jitter_seconds), (0.5, 0.0))

    def test_a_printing_rhythm_of_zero_or_a_negative_wait_is_refused(self):
        for option, bad in (('--sync-printing-seconds', '0'), ('--sync-printing-seconds', 'inf'),
                            ('--sync-printing-seconds', 'soon'),
                            ('--restart-jitter-seconds', '-1'),
                            ('--restart-jitter-seconds', 'nan')):
            with self.assertRaises(SystemExit), mock.patch('sys.stderr', io.StringIO()):
                main_mod.build_parser().parse_args(['run', '--config', self.path, option, bad])

    def test_ctrl_c_shuts_the_executor_down_and_exits_zero(self):
        self.write_config()
        self.assertEqual(self.run_run(), 0)
        self.assertEqual(self.executor.shutdowns, 1)
        self.assertEqual(FakePrinterLink.instances[-1].connects, 1)
        self.assertEqual(FakePrinterLink.instances[-1].disconnects, 1)
        self.assertIn('stopping', self.out.getvalue())

    def test_several_interrupts_at_once_stop_it_quietly(self):
        """Review 6, defect 7: Ctrl-C sent to the program and to its wrappers at once is
        several SIGINTs in a row. The first stops the connector; the rest, arriving while it
        logs "stopping" and shuts down, change nothing and raise nothing."""
        def interrupt(*_args, **_kwargs):
            os.kill(os.getpid(), signal.SIGINT)

        self.addCleanup(signal.signal, signal.SIGINT, signal.getsignal(signal.SIGINT))
        self._stop = interrupt
        executor_shutdown = self.executor.shutdown

        def shutdown(wait=True):
            interrupt()
            interrupt()
            executor_shutdown(wait)

        self.executor.shutdown = shutdown
        self.write_config()
        with mock.patch.object(FakePrinterLink, 'disconnect', interrupt, create=True):
            self.assertEqual(self.run_run(), 0)
        self.assertEqual(self.executor.shutdowns, 1)
        self.assertTrue(self.out.getvalue().rstrip().endswith(main_mod.STOPPING))

    def test_off_the_main_thread_the_interrupts_are_left_alone(self):
        """Only the main thread may take SIGINT; elsewhere the handler is not installed and
        nothing is put back."""
        import threading
        before = signal.getsignal(signal.SIGINT)
        interrupts = main_mod._InterruptOnce()
        worker = threading.Thread(target=lambda: (interrupts.install(),
                                                  interrupts.uninstall()))
        worker.start()
        worker.join(5)
        self.assertFalse(interrupts.installed)
        self.assertIs(signal.getsignal(signal.SIGINT), before)

    def sent_reports(self):
        return [report for body, _token in self.relay.telemetry_bodies
                for report in body['reports']]

    def test_run_reports_its_start_and_its_stop_to_the_relay(self):
        """Connector telemetry: `connector_started` goes at once, `connector_stopping` in a last
        request as the connector stops, and the marker in its home says it stopped on
        purpose."""
        self.write_config(printer_model='H2S')
        self.assertEqual(self.run_run(), 0)
        # The notes of the log file's other lines go between them.
        reports = [r for r in self.sent_reports() if r['event'] != 'note']
        self.assertEqual([r['event'] for r in reports], ['connector_started', 'connector_stopping'])
        self.assertEqual(reports[0]['fields'], {'paired': True, 'previous_run': 'first',
                                                'relay_host': 'example.test',
                                                'printer_model': 'H2S'})
        self.assertEqual(reports[1]['fields']['why'], 'keyboard')
        body, token = self.relay.telemetry_bodies[0]
        self.assertEqual(token, 'signed')
        self.assertEqual(set(body['platform']), {'os', 'os_version', 'machine', 'runtime'})
        with open(os.path.join(self.dir, 'running'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'stopped\n')

    def test_the_next_run_says_whether_the_previous_one_was_cut_off(self):
        self.write_config()
        self.run_run()
        self.relay.telemetry_bodies.clear()
        self.run_run()
        self.assertEqual(self.sent_reports()[0]['fields']['previous_run'], 'clean')
        with open(os.path.join(self.dir, 'running'), 'w', encoding='utf-8') as handle:
            handle.write('running\n')             # what a power cut leaves
        self.relay.telemetry_bodies.clear()
        self.run_run()
        self.assertEqual(self.sent_reports()[0]['fields']['previous_run'], 'cut_off')

    def test_a_start_that_fails_is_reported_as_an_error_while_starting(self):
        class Broken(FakePrinterLink):
            def connect(self):
                raise OSError('no printer library on this computer')

        self.write_config()
        self.assertEqual(self.run_run(link=Broken), 1)
        reports = self.sent_reports()
        self.assertEqual([r['event'] for r in reports],
                         ['connector_started', 'error', 'connector_stopping'])
        self.assertEqual(reports[1]['fields']['doing'], 'starting')
        self.assertEqual(reports[2]['fields']['why'], 'error')

    def test_the_note_of_a_start_lives_in_the_connectors_home(self):
        """Review 5, defect 3: `run` keeps the note of a start command beside its
        configuration, so the next run finds it."""
        self.write_config()
        self.run_run()
        self.assertEqual(self.loops[-1].start_record_path,
                         os.path.join(os.path.dirname(os.path.abspath(self.path)),
                                      'start.json'))

    def test_one_tick_syncs_the_printers_snapshot_with_the_saved_token(self):
        self.write_config()
        self.run_run()
        self.assertEqual(self.relay_args, [(('https://example.test',), {'token': 'signed'})])
        self.assertEqual([s['state'] for s in self.relay.syncs], ['idle'])
        self.assertIn('running for PenguinSlicer at https://example.test', self.out.getvalue())

    def test_a_config_without_a_token_starts_by_offering_the_waiting_code(self):
        self.write_config(token='', connector_id='d3f8a61c09b27e450')
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.relay.exchange_result = None
        self.run_run()
        self.assertEqual(self.relay_args[0][1], {'token': None})
        self.assertEqual(self.relay.exchanges, ['B6MQDN77'])
        self.assertEqual(self.relay.offers[0]['connector'], 'd3f8a61c09b27e450')
        self.assertEqual(self.loops[-1].pairing_code_path, self.code_path)

    def test_a_config_with_no_connector_id_is_given_one_and_keeps_it(self):
        self.write_config()
        self.run_run()
        made = cfg.load_config(self.path).connector_id
        self.assertTrue(pairing.is_connector_id(made))
        self.run_run()
        self.assertEqual(cfg.load_config(self.path).connector_id, made)

    def test_a_value_error_from_the_loop_exits_two(self):
        """The backstop behind the early backend check."""
        self.write_config()
        with mock.patch.object(rl.RunLoop, 'preflight',
                               side_effect=ValueError('not a backend URL')):
            self.assertEqual(self.run_run(), 2)
        self.assertIn('error: not a backend URL', self.out.getvalue())
        self.assertEqual(self.executor.shutdowns, 1)

    def test_an_address_that_is_not_one_is_refused_before_anything_is_opened(self):
        self.write_config(backend_url='https://192.168.1.5:6238/slicer')
        rc = self.run_run()
        self.assertNotEqual(rc, 0)
        self.assertIn('https://192.168.1.5:6238/slicer', self.out.getvalue())
        # Refused before anything is opened: no loop, no printer connection.
        self.assertEqual(self.loops, [])
        self.assertEqual(FakePrinterLink.instances, [])

    def test_a_printer_connect_that_raises_exits_non_zero_without_a_traceback(self):
        class Exploding(FakePrinterLink):
            def connect(self):
                raise RuntimeError('No module named bambulabs_api')

        self.write_config()
        rc = self.run_run(link=Exploding)
        self.assertNotEqual(rc, 0)
        self.assertIn('No module named bambulabs_api', self.out.getvalue())
        self.assertEqual(self.executor.shutdowns, 1)

    def test_a_plain_http_address_runs_with_no_warning(self):
        self.write_config(backend_url='http://192.168.1.5:6238')
        self.assertEqual(self.run_run(), 0)
        text = self.out.getvalue()
        self.assertIn('running for PenguinSlicer at http://192.168.1.5:6238', text)
        for word in ('WARNING', 'development', 'unverified'):
            self.assertNotIn(word, text)

    def test_the_download_directory_is_created_and_private(self):
        """In the connector's home, readable only by the user who runs it."""
        self.write_config()
        self.run_run()
        self.assertTrue(os.path.isdir(self.downloads))
        self.assertEqual(stat.S_IMODE(os.stat(self.downloads).st_mode), 0o700)
        self.assertEqual(self.loops[0].download_dir, self.downloads)

    def test_a_download_directory_left_too_open_is_made_private(self):
        os.makedirs(self.downloads, mode=0o777)
        os.chmod(self.downloads, 0o777)
        self.write_config()
        self.run_run()
        self.assertEqual(stat.S_IMODE(os.stat(self.downloads).st_mode), 0o700)

    def test_a_config_with_no_pairing_code_is_waited_for_not_exited_on(self):
        """An unpaired config cannot offer anything; waiting, it says why."""
        self.write_config(token='')

        def fix_it_after_two_waits(seconds):
            self.clock.sleep(seconds)
            if len(self.clock.slept) == 2:
                pairing.save_code(self.code_path, '7K3MQ9XW')

        self.assertEqual(self.run_run(sleep=fix_it_after_two_waits), 0)
        text = self.out.getvalue()
        self.assertIn('Run `uv run connector.py pair` first', text)
        self.assertNotIn('sudo', text)
        self.assertEqual(len(self.clock.slept), 2)
        self.assertEqual(self.clock.slept, [5.0, 5.0])

    def test_the_waiting_message_is_logged_once_a_minute_not_every_five_seconds(self):
        self.write_config(token='')

        def fix_it_after_a_while(seconds):
            self.clock.sleep(seconds)
            if len(self.clock.slept) == 5:
                pairing.save_code(self.code_path, '7K3MQ9XW')

        self.run_run(sleep=fix_it_after_a_while)
        self.assertEqual(self.out.getvalue().count('is not paired. Run'), 1)

    def test_the_waiting_message_is_logged_every_ten_minutes_as_the_run_loop_says_it(self):
        """The same state, the same rhythm: the run loop says a connector with no code is not
        paired every ten minutes (IDLE_LOG_EVERY), and so does the wait before it, in the log
        file; the screen says it once, a condition that lasts."""
        self.write_config(token='')

        def fix_it_after_twenty_one_minutes(seconds):
            self.clock.sleep(seconds)
            if sum(self.clock.slept) >= 21 * 60:
                pairing.save_code(self.code_path, '7K3MQ9XW')

        self.run_run(sleep=fix_it_after_twenty_one_minutes)
        shown, logged = self._screen_and_log_file('is not paired. Run')
        self.assertEqual((len(shown), len(logged)), (1, 3))

    def write_config_as_built(self, token=''):
        with open(self.path, 'w', encoding='utf-8') as fh:
            fh.write('backend_url = "https://example.test"\nprinter_ip = "10.0.0.42"\n'
                     'printer_serial = "01P00A"\naccess_code = "12345678"\n'
                     f'pairing_code = "7K3MQ9XW"\ntoken = "{token}"\n')

    def test_a_paired_connector_as_built_drops_its_lasting_code_and_never_offers_it(self):
        """Decision 5: `run` moves a lasting code into its file only when the connector has no
        token. A connector as built that is already paired loses the code from its settings
        and writes no pairing code's file, so an unpairing afterwards offers nothing until
        `pair` writes a new code."""
        self.write_config_as_built(token='signed')
        self.relay.sync_error = Unpaired('unpaired')
        self.relay.exchange_result = None               # a code offered stays in its file
        ticks = []

        def two_ticks(seconds):
            ticks.append(seconds)
            if len(ticks) == 2:
                raise KeyboardInterrupt
            self.clock.sleep(seconds)

        self._stop = two_ticks
        self.assertEqual(self.run_run(), 0)
        self.assertFalse(os.path.exists(self.code_path))
        self.assertNotIn('7K3MQ9XW', open(self.path, encoding='utf-8').read())
        self.assertEqual(cfg.load_config(self.path).pairing_code, '')
        self.assertEqual(len(ticks), 2)                 # a tick after the unpairing ran
        self.assertIn('has been unpaired', self.out.getvalue())
        self.assertEqual(self.relay.exchanges, [])

    def test_a_lasting_code_of_a_connector_as_built_is_enough_to_start(self):
        self.write_config_as_built()
        self.relay.exchange_result = None
        self.assertEqual(self.run_run(), 0)
        self.assertEqual(self.relay.exchanges, ['7K3MQ9XW'])

    def test_the_lasting_code_moves_to_its_own_file_and_a_second_run_offers_it_again(self):
        """`run` on a settings file as built moves the code to the pairing code's file and
        writes the settings without it; a restart of `run` before the code is typed offers
        the same code from that file."""
        self.write_config_as_built()
        self.relay.exchange_result = None
        self.run_run()
        self.assertEqual(pairing.load_code(self.code_path), '7K3MQ9XW')
        self.assertNotIn('7K3MQ9XW', open(self.path, encoding='utf-8').read())
        self.assertEqual(cfg.load_config(self.path).pairing_code, '')
        self.relay.exchanges.clear()
        self.assertEqual(self.run_run(), 0)        # run again, from the files alone
        self.assertEqual(self.relay.exchanges, ['7K3MQ9XW'])

    def test_ctrl_c_while_waiting_is_not_a_crash(self):
        self.write_config(token='')
        self.assertEqual(self.run_run(sleep=self._stop), 0)
        self.assertIn('stopping', self.out.getvalue())

    def test_a_pairing_code_that_is_not_eight_alphabet_symbols_is_not_one(self):
        self.assertTrue(main_mod.is_pairing_code('7K3MQ9XW'))
        for bad in ('', '7K3M-Q9XW', '7K3MQ9X', '7K3MQ9XWW', '7k3mq9xw', 'IIIIIIII', None):
            self.assertFalse(main_mod.is_pairing_code(bad), bad)

    def _held_until(self, seconds):
        """A sleep that moves the fake clock, then stops `run` with a Ctrl-C once `seconds`
        have passed."""
        began = self.clock()

        def sleep(step):
            self.clock.sleep(step)
            if self.clock() - began >= seconds:
                raise KeyboardInterrupt
        return sleep

    def _screen_and_log_file(self, needle):
        with open(os.path.join(self.dir, 'logs', 'connector.log'), encoding='utf-8') as fh:
            logged = [line for line in fh if needle in line]
        shown = [line for line in self.out.getvalue().splitlines() if needle in line]
        return shown, logged

    def test_a_run_waiting_for_its_settings_says_so_once_on_the_screen(self):
        """A condition that lasts is one line on the screen; each later reminder goes only
        to the log file."""
        self.assertEqual(self.run_run(sleep=self._held_until(180)), 0)
        shown, logged = self._screen_and_log_file('waiting for')
        self.assertEqual(len(shown), 1)
        self.assertIn("run `uv run connector.py pair` first", shown[0])
        self.assertNotIn('waited', shown[0])
        self.assertEqual(len(logged), 3)        # at the start, after one and two minutes
        self.assertIn('(waited 120s)', logged[-1])

    def test_a_run_waiting_for_a_pairing_says_so_once_on_the_screen(self):
        self.write_config(token='', pairing_code='')
        self.assertEqual(self.run_run(sleep=self._held_until(25 * 60)), 0)
        shown, logged = self._screen_and_log_file('The printer connector is not paired. Run')
        self.assertEqual(len(shown), 1)
        self.assertNotIn('waited', shown[0])
        self.assertNotIn('token', shown[0])
        self.assertIn('holds no token', logged[-1])
        self.assertEqual(len(logged), 3)        # at the start, after ten and twenty minutes

    def test_a_missing_config_file_is_waited_for(self):
        """`run` can be started before `pair`."""
        waited = []
        config = cfg.ConnectorConfig(backend_url='https://example.test',
                                  printer_ip='10.0.0.42', printer_serial='01P00A',
                                  access_code='12345678', pairing_code='7K3MQ9XW',
                                  token='signed', path=self.path)

        def fake_wait(path, **kwargs):
            waited.append(path)
            return config

        with mock.patch.object(cfg, 'wait_for_config', fake_wait):
            self.assertEqual(self.run_run(), 0)
        self.assertEqual(waited, [self.path])


class TestStatus(unittest.TestCase):
    def setUp(self):
        FakePrinterLink.instances = []
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')
        cfg.save_config(cfg.ConnectorConfig(
            backend_url='https://example.test', printer_ip='10.0.0.42',
            printer_serial='01P00A', access_code='12345678',
            pairing_code='7K3MQ9XW', token='signed'), path=self.path)
        self.out = io.StringIO()
        self.clock = FakeClock()
        self.check = FakeCheck()

    def run_status(self, relay, link=FakePrinterLink, path=None):
        args = main_mod.build_parser().parse_args(
            ['status', '--config', path or self.path])
        with mock.patch.object(main_mod, 'PrinterLink', link), \
             mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: relay), \
             mock.patch.object(main_mod, 'run_check', self.check):
            return main_mod.cmd_status(args, out=self.out, clock=self.clock,
                                       sleep=self.clock.sleep,
                                       wall=lambda: WALL + self.clock())

    @staticmethod
    def healthy_relay(error=None):
        relay = PingingRelay(token='signed')
        relay.ping_error = error
        return relay

    def test_it_prints_the_non_secret_fields_and_never_the_secrets(self):
        config = cfg.load_config(self.path)
        config.connector_id = 'd3f8a61c09b27e450'
        cfg.save_config(config, path=self.path)
        pairing.save_code(os.path.join(self.dir, 'pairing-code.json'), '7K3MQ9XW')
        with mock.patch.object(main_mod, 'code_words', lambda: CODE_WORDS):
            self.assertEqual(self.run_status(self.healthy_relay()), 0)
        text = self.out.getvalue()
        self.assertIn('10.0.0.42', text)
        self.assertEqual(text.splitlines()[0], f'The printer connector ({CODE_WORDS})')
        self.assertIn("the printer connector's id: d3f8a61c09b27e450", text)
        self.assertIn('pairing code: 7K3M-Q9XW', text)
        self.assertIn('https://example.test', text)
        self.assertIn('printer: answering; all six steps of the connection check passed', text)
        self.assertIn('PenguinSlicer: answering; it hears the printer connector and shows the '
                      'printer as online', text)
        self.assertNotIn('dev mode', text)
        self.assertNotIn('12345678', text)      # the printer's LAN access code
        self.assertNotIn('signed', text)        # the connector token

    def test_it_says_whether_a_token_is_set(self):
        self.run_status(self.healthy_relay())
        self.assertIn('token: set', self.out.getvalue())

    def test_it_says_when_no_token_or_code_is_set(self):
        config = cfg.load_config(self.path)
        config.token = ''
        config.pairing_code = ''
        cfg.save_config(config, path=self.path)
        self.run_status(self.healthy_relay())
        self.assertIn('token: not set', self.out.getvalue())
        self.assertIn('pairing code: (none)', self.out.getvalue())

    def test_a_cloudflare_challenge_is_named(self):
        self.run_status(self.healthy_relay(ChallengeDetected('got HTML from the backend')))
        self.assertIn('PenguinSlicer: blocked by a bot challenge on the way -- got HTML from '
                      'the backend',
                      self.out.getvalue())

    def test_a_backend_that_is_not_reachable_is_named(self):
        self.run_status(self.healthy_relay(RelayError('connection refused')))
        self.assertIn('PenguinSlicer: not reachable (connection refused)', self.out.getvalue())

    def test_a_printer_that_never_answers_is_named(self):
        self.check = FakeCheck('first_message', reason='silent')
        self.run_status(self.healthy_relay())
        text = self.out.getvalue()
        self.assertIn('printer: The printer accepted the access code and sent nothing under '
                      'this serial number', text)
        self.assertIn('Developer Mode', text)
        # The check is the printer's only test: no printer link is opened, and no wait.
        self.assertEqual(FakePrinterLink.instances, [])
        self.assertEqual(self.clock.slept, [])

    def test_status_runs_every_step_and_says_all_six_passed(self):
        self.assertEqual(self.run_status(self.healthy_relay()), 0)
        lines = self.out.getvalue().splitlines()
        start = lines.index('connection check:')
        self.assertEqual(lines[start + 1:start + 7], [
            f'  ok           {cc.NAMES[name]}' for name in cc.STEPS])
        self.assertEqual(lines[start + 7],
                         'printer: answering; all six steps of the connection check passed')
        self.assertEqual([c['reach_only'] for c in self.check.calls], [False])

    def test_status_says_each_failing_steps_sentence(self):
        for step in cc.STEPS:
            with self.subTest(step=step):
                self.out = io.StringIO()
                finding = Finding('macos', 'macOS is in the way.')
                self.check = FakeCheck(step, detail='the reason', finding=finding)
                self.assertEqual(self.run_status(self.healthy_relay()), 0)
                failed = cc.Step(step, cc.FAILED, 'other', 1, detail='the reason')
                words = cc.sentence(failed, finding, DEFAULT_COMMANDS)[1]
                self.assertIn(f'printer: {words}', self.out.getvalue())
                self.assertIn(f'  failed       {cc.NAMES[step]}', self.out.getvalue())

    def test_status_beside_a_paired_run_sends_its_reports_unproven(self):
        """The settings hold a token (a `run` beside it uses it); `status` sends its reports
        without it, so the relay's telemetry key for this connector is not replaced."""
        relay = self.healthy_relay()
        self.check = FakeCheck('tls', reason='tls')
        self.run_status(relay)
        [(body, token)] = relay.telemetry_bodies
        self.assertIsNone(token)
        self.assertEqual(relay.pings, 1)            # the ping still goes with the token
        self.assertEqual([(r['event'], r['fields']['step'], r['fields']['outcome'],
                           r['fields']['command']) for r in body['reports']][:4], [
            ('connection_checked', 'ports', 'ok', 'status'),
            ('connection_checked', 'system', 'ok', 'status'),
            ('connection_checked', 'tls', 'failed', 'status'),
            ('connection_checked', 'login', 'not_reached', 'status')])
        self.assertNotIn('signed', json.dumps(body))
        self.assertNotIn('12345678', json.dumps(body))

    def test_an_unpaired_status_reports_too(self):
        config = cfg.load_config(self.path)
        config.token = ''
        cfg.save_config(config, path=self.path)
        relay = self.healthy_relay()
        self.run_status(relay)
        [(body, token)] = relay.telemetry_bodies
        self.assertIsNone(token)
        self.assertEqual(len(body['reports']), 6)

    def test_the_check_runs_on_the_settings_printer(self):
        config = cfg.load_config(self.path)
        config.printer_mqtt_port, config.printer_ftps_port = 18883, 10990
        cfg.save_config(config, path=self.path)
        self.run_status(self.healthy_relay())
        self.assertEqual(self.check.calls, [{
            'address': '10.0.0.42', 'serial': '01P00A', 'access_code': '12345678',
            'ports': {'mqtt': 18883, 'ftps': 10990}, 'reach_only': False}])

    def test_settings_with_no_printer_run_no_check(self):
        config = cfg.load_config(self.path)
        config.printer_ip = ''
        cfg.save_config(config, path=self.path)
        self.assertEqual(self.run_status(self.healthy_relay()), 0)
        self.assertEqual(self.check.calls, [])
        self.assertIn(f'printer: none in the settings; run `uv run connector.py pair`',
                      self.out.getvalue())

    def test_it_posts_no_snapshot(self):
        relay = self.healthy_relay()
        self.run_status(relay)
        self.assertEqual(relay.syncs, [])
        self.assertEqual(relay.pings, 1)

    def test_no_config_file_says_to_run_pair(self):
        missing = os.path.join(self.dir, 'gone.toml')
        rc = self.run_status(self.healthy_relay(), path=missing)
        self.assertEqual(rc, 1)
        # connector.py gives the address, so the sentence names only the command.
        self.assertIn("Run `uv run connector.py pair` first.", self.out.getvalue())


class PingingRelay(FakeRelay):
    def __init__(self, token=None):
        super().__init__(token)
        self.pings = 0
        self.ping_error = None

    def ping(self):
        self.pings += 1
        if self.ping_error is not None:
            raise self.ping_error
        return {'ok': True, 'waiting': False, 'online': True}


class TestMain(unittest.TestCase):
    def test_each_command_runs_its_function_with_the_parsed_arguments(self):
        for command in ('pair', 'run', 'status'):
            seen = []
            with mock.patch.object(main_mod, f'cmd_{command}',
                                   lambda args: seen.append(args.command) or 7):
                self.assertEqual(main_mod.main([command, '--config', 'x.toml']), 7)
            self.assertEqual(seen, [command])


class TestParser(unittest.TestCase):
    def test_the_three_commands_exist(self):
        """Exactly these three: the record command went when the printer's messages began to
        reach the relay whole."""
        parser = main_mod.build_parser()
        [commands] = [action for action in parser._actions
                      if isinstance(action, argparse._SubParsersAction)]
        self.assertEqual(sorted(commands.choices), ['pair', 'run', 'status'])
        for command in ('pair', 'run', 'status'):
            self.assertEqual(parser.parse_args([command]).command, command)
        with mock.patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(['record'])

    def test_pair_takes_fresh_and_backend(self):
        args = main_mod.build_parser().parse_args(
            ['pair', '--fresh', '--backend', 'http://x.test'])
        self.assertTrue(args.fresh)
        self.assertEqual(args.backend, 'http://x.test')

    def test_every_command_takes_its_own_config_path(self):
        for command in ('pair', 'run', 'status'):
            args = main_mod.build_parser().parse_args([command, '--config', '/tmp/c.toml'])
            self.assertEqual(args.config, '/tmp/c.toml')

    def test_the_help_names_the_printer_connector_and_never_a_bare_connector(self):
        """The file's name, `connector.py`, is a file, not a word. The default home is fixed
        here, so a home folder whose path says "connector" cannot fail the test."""
        with mock.patch.object(main_mod.paths, 'default_home', lambda: '/home/a/.penguin'):
            parser = main_mod.build_parser()
        [commands] = [action for action in parser._actions
                      if isinstance(action, argparse._SubParsersAction)]
        helps = [parser.format_help()] + [sub.format_help()
                                          for sub in commands.choices.values()]
        text = ' '.join(' '.join(helps).split())
        self.assertIn('The printer connector', text)
        self.assertIn('run the printer connector until stopped', text)
        self.assertIn('pair the printer connector again: keep its id, forget its token', text)
        self.assertEqual(re.findall(r'(?<!printer )\bconnectors?\b(?!\.py)', text,
                                    re.IGNORECASE), [])

    def test_no_command_prints_the_help_and_fails(self):
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            rc = main_mod.main([])
        self.assertNotEqual(rc, 0)
        self.assertIn('pair', out.getvalue())


if __name__ == '__main__':
    unittest.main()
