"""The commands. Everything that touches a network, a printer or a clock is injected, so
the whole suite runs in milliseconds.

Ported from the original connector's test_main.py. Rewritten: `run` and `status` were driven
with mock.Mock relay clients, so "posts no snapshot" was an assertion about a mock; they now
use the shared FakeRelay, and the assertions are about what was sent. New: the command
dispatch in main(), run's last-resort error paths, a download directory left too open by
an older install, and status for a printer link that raises."""
import argparse
import io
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
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.relay_client import ChallengeDetected, RelayError, Unpaired

from connector_fakes import FakeClock, FakeRelay

#: The address of PenguinSlicer each `pair` here is given (the connector has none of its own).
BACKEND = 'https://example.test'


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

    def run_pair(self, answers, argv=None, discovered=(), link=FakePrinterLink,
                 backend=BACKEND):
        """`pair` as typed with PenguinSlicer's address, which it requires, unless `argv`
        gives one or `backend` is None."""
        argv = list(argv or []) + ['--config', self.path]
        if backend is not None and '--backend' not in argv:
            argv += ['--backend', backend]
        args = main_mod.build_parser().parse_args(['pair'] + argv)
        with mock.patch.object(main_mod, 'PrinterLink', link), \
             mock.patch.object(main_mod, 'discover', lambda **kw: list(discovered)):
            return main_mod.cmd_pair(args, ask=iter(answers).__next__, out=self.out,
                                     clock=self.clock, sleep=self.clock.sleep)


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

    def test_an_http_backend_is_refused_without_dev(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'],
                           argv=['--backend', 'http://192.168.1.5:6238'])
        self.assertNotEqual(rc, 0)
        self.assertFalse(os.path.exists(self.path))

    def test_an_http_backend_is_accepted_with_dev_and_recorded(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'],
                           argv=['--backend', 'http://192.168.1.5:6238', '--dev'])
        self.assertEqual(rc, 0)
        written = cfg.load_config(self.path)
        self.assertTrue(written.dev)
        self.assertEqual(written.backend_url, 'http://192.168.1.5:6238')

    def test_a_printer_that_never_answers_refuses_to_continue(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=SilentPrinterLink)
        self.assertNotEqual(rc, 0)
        text = self.out.getvalue()
        self.assertIn('LAN', text)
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
        self.assertIn(f'python -m penguin_delivery_connector run --home {self.dir}',
                      self.out.getvalue())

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

        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=Exploding)
        self.assertNotEqual(rc, 0)
        text = self.out.getvalue()
        self.assertIn('No module named bambulabs_api', text)
        self.assertIn('Developer Mode', text)
        self.assertFalse(os.path.exists(self.path))

    def test_a_printer_link_that_cannot_even_be_built_is_a_message_too(self):
        def explode(*a, **kw):
            raise OSError('invalid address')

        rc = self.run_pair(['not-an-ip', '01P00A', '12345678'], link=explode)
        self.assertNotEqual(rc, 0)
        self.assertIn('invalid address', self.out.getvalue())
        self.assertFalse(os.path.exists(self.path))

    def test_dev_is_recorded_only_for_a_plain_http_backend(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], argv=['--dev'])
        self.assertEqual(rc, 0)
        self.assertFalse(cfg.load_config(self.path).dev)
        self.assertIn('--dev was not needed', self.out.getvalue())

    def test_discovery_that_cannot_listen_falls_back_to_a_typed_address(self):
        def refuse(**kwargs):
            raise OSError('address already in use')

        args = main_mod.build_parser().parse_args(['pair', '--config', self.path,
                                                   '--backend', BACKEND])
        answers = iter(['10.0.0.42', '01P00A', '12345678'])
        with mock.patch.object(main_mod, 'PrinterLink', FakePrinterLink), \
             mock.patch.object(main_mod, 'discover', refuse):
            rc = main_mod.cmd_pair(args, ask=answers.__next__, out=self.out,
                                   clock=self.clock, sleep=self.clock.sleep)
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
        self.assertIn('is not a backend URL', self.out.getvalue())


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

    def test_run_names_the_printer_connector_when_it_starts(self):
        self.write_config()
        self.run_run()
        self.assertIn(f'The printer connector, version {main_mod.VERSION}, is running for PenguinSlicer '
                      'at https://example.test; printer at 10.0.0.42', self.out.getvalue())

    def test_run_offers_its_pairing_code_every_thirty_seconds_unless_told(self):
        self.write_config()
        self.run_run()
        self.assertEqual(self.loops[-1].exchange_interval, 30.0)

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
                          loop.retry_seconds), (1.0, 1.0, 2.0, 5.0))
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
        self.assertTrue(self.out.getvalue().rstrip().endswith('stopping'))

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
        reports = self.sent_reports()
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

    def test_a_plain_http_backend_is_refused(self):
        self.write_config(backend_url='http://192.168.1.5:6238')
        rc = self.run_run()
        self.assertNotEqual(rc, 0)
        self.assertIn('http://192.168.1.5:6238', self.out.getvalue())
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

    def test_dev_mode_accepts_it_with_a_warning(self):
        self.write_config(backend_url='http://192.168.1.5:6238', dev=True)
        self.assertEqual(self.run_run(), 0)
        text = self.out.getvalue()
        self.assertIn('WARNING', text)
        self.assertIn('http://192.168.1.5:6238', text)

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
        self.assertIn('run `python -m penguin_delivery_connector pair` first', text)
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
        self.assertEqual(self.out.getvalue().count('no pairing code'), 1)

    def test_the_waiting_message_is_logged_every_ten_minutes_as_the_run_loop_says_it(self):
        """The same state, the same rhythm: the run loop says a connector with no code is not
        paired every ten minutes (IDLE_LOG_EVERY), and so does the wait before it."""
        self.write_config(token='')

        def fix_it_after_twenty_one_minutes(seconds):
            self.clock.sleep(seconds)
            if sum(self.clock.slept) >= 21 * 60:
                pairing.save_code(self.code_path, '7K3MQ9XW')

        self.run_run(sleep=fix_it_after_twenty_one_minutes)
        self.assertEqual(self.out.getvalue().count('no pairing code'), 3)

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

    def run_status(self, relay, link=FakePrinterLink, path=None):
        args = main_mod.build_parser().parse_args(
            ['status', '--config', path or self.path])
        with mock.patch.object(main_mod, 'PrinterLink', link), \
             mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: relay):
            return main_mod.cmd_status(args, out=self.out, clock=self.clock,
                                       sleep=self.clock.sleep)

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
        self.assertEqual(self.run_status(self.healthy_relay()), 0)
        text = self.out.getvalue()
        self.assertIn('10.0.0.42', text)
        self.assertEqual(text.splitlines()[0],
                         f'The printer connector, version {main_mod.VERSION}')
        self.assertIn("the printer connector's id: d3f8a61c09b27e450", text)
        self.assertIn('pairing code: 7K3M-Q9XW', text)
        self.assertIn('https://example.test', text)
        self.assertIn('printer: answering, state idle', text)
        self.assertIn('PenguinSlicer: answering; it hears the printer connector and shows the '
                      'printer as online', text)
        self.assertIn('dev mode: no', text)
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
        self.run_status(self.healthy_relay(), link=SilentPrinterLink)
        text = self.out.getvalue()
        self.assertIn('Developer Mode', text)
        self.assertEqual(FakePrinterLink.instances[-1].disconnects, 1)
        self.assertEqual(self.clock.slept, [main_mod.CONNECT_POLL_SECONDS] * int(
            main_mod.STATUS_WAIT_SECONDS / main_mod.CONNECT_POLL_SECONDS))

    def test_a_printer_link_that_raises_is_named_and_closed(self):
        class Exploding(FakePrinterLink):
            def connect(self):
                raise RuntimeError('no route to printer')

        self.run_status(self.healthy_relay(), link=Exploding)
        self.assertIn('printer: could not connect (no route to printer)', self.out.getvalue())
        self.assertEqual(FakePrinterLink.instances[-1].disconnects, 1)

    def test_it_posts_no_snapshot(self):
        relay = self.healthy_relay()
        self.run_status(relay)
        self.assertEqual(relay.syncs, [])
        self.assertEqual(relay.pings, 1)

    def test_no_config_file_says_to_run_pair(self):
        missing = os.path.join(self.dir, 'gone.toml')
        rc = self.run_status(self.healthy_relay(), path=missing)
        self.assertEqual(rc, 1)
        # The first pair needs PenguinSlicer's address, so the sentence names it.
        self.assertIn("Run `python -m penguin_delivery_connector pair --backend <PenguinSlicer's "
                      "address>` first.", self.out.getvalue())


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

    def test_pair_takes_fresh_backend_and_dev(self):
        args = main_mod.build_parser().parse_args(
            ['pair', '--fresh', '--backend', 'http://x.test', '--dev'])
        self.assertTrue(args.fresh)
        self.assertTrue(args.dev)
        self.assertEqual(args.backend, 'http://x.test')

    def test_every_command_takes_its_own_config_path(self):
        for command in ('pair', 'run', 'status'):
            args = main_mod.build_parser().parse_args([command, '--config', '/tmp/c.toml'])
            self.assertEqual(args.config, '/tmp/c.toml')

    def test_the_help_names_the_printer_connector_and_never_a_bare_connector(self):
        """The command's name, `penguin_delivery_connector`, is a command, not a word. The
        default home is fixed here, so a home folder whose path says "connector" cannot fail
        the test."""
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
        self.assertEqual(re.findall(r'(?<!printer )\bconnectors?\b', text, re.IGNORECASE), [])

    def test_no_command_prints_the_help_and_fails(self):
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            rc = main_mod.main([])
        self.assertNotEqual(rc, 0)
        self.assertIn('pair', out.getvalue())


if __name__ == '__main__':
    unittest.main()
