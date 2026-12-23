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
import time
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

    def run_pair(self, answers=(), argv=None, backend=BACKEND):
        """`pair` with PenguinSlicer's address, which it requires, unless `argv` gives one or
        `backend` is None. It asks nothing (several printers): `answers` must go unread."""
        argv = list(argv or []) + ['--config', self.path]
        if backend is not None and '--backend' not in argv:
            argv += ['--backend', backend]
        args = main_mod.build_parser().parse_args(['pair'] + argv)
        unread = iter(answers)

        def ask():
            raise AssertionError('pair asked a question')

        with mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: self.relay):
            code = main_mod.cmd_pair(args, ask=ask, out=self.out, clock=self.clock,
                                     sleep=self.clock.sleep, wall=lambda: WALL + self.clock())
        self.assertEqual(list(unread), list(answers))
        return code


#: A printer the settings hold, as an addition wrote it.
PRINTER = cfg.PrinterSettings(printer='p2179899153f1b1a3', pairing='2026-11-21T16:04:52Z',
                              name='Shop H2S', printer_ip='10.0.0.42',
                              printer_serial='01P00A00000001', access_code='12345678',
                              printer_model='H2S')
PAIRED_BEFORE = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-11-21T16:04:52Z'}


class TestPair(PairTestCase):
    """`pair` (the several printers design, "The printer connector's own computer"): a new
    pairing code in its own file, offered by `run` with the earlier pairing; it asks
    nothing, clears no printer, and refuses to start while `run` runs."""

    def code_path(self):
        return os.path.join(self.dir, 'pairing-code.json')

    def paired_settings(self):
        cfg.save_config(cfg.ConnectorConfig(backend_url=BACKEND, token='signed',
                                            connector_id='d3f8a61c09b27e450',
                                            pairing=dict(PAIRED_BEFORE),
                                            printers=[cfg.PrinterSettings(**vars(PRINTER))]),
                        path=self.path)

    def test_a_new_connector_gets_an_id_the_address_and_a_code_and_no_printer(self):
        self.assertEqual(self.run_pair(), 0)
        written = cfg.load_config(self.path)
        self.assertTrue(pairing.is_connector_id(written.connector_id))
        self.assertEqual((written.backend_url, written.token, written.printers,
                          written.pairing_code), (BACKEND, '', [], ''))
        code = pairing.load_code(self.code_path())
        text = self.out.getvalue()
        self.assertIn(main_mod.format_pairing_code(code), text)
        self.assertIn('under Add a printer connector, within 15 minutes', text)
        self.assertNotIn(code, open(self.path, encoding='utf-8').read())
        for word in ('team', 'Team', 'student', 'mentor', 'pairing_code:'):
            self.assertNotIn(word, text)

    def test_pair_on_a_paired_connector_forgets_the_token_and_keeps_its_printers(self):
        self.paired_settings()
        self.assertEqual(self.run_pair(), 0)
        written = cfg.load_config(self.path)
        self.assertEqual(written.token, '')
        self.assertEqual(written.pairing, PAIRED_BEFORE)      # offered as the earlier one
        self.assertEqual([vars(p) for p in written.printers], [vars(PRINTER)])
        self.assertEqual(written.connector_id, 'd3f8a61c09b27e450')
        self.assertIn('The printers this printer connector holds stay', self.out.getvalue())
        self.assertNotIn('12345678', self.out.getvalue())

    def test_each_pair_makes_a_new_code(self):
        self.run_pair()
        first = pairing.load_code(self.code_path())
        self.run_pair()
        self.assertNotEqual(pairing.load_code(self.code_path()), first)

    def test_pair_refuses_while_run_runs_and_changes_nothing(self):
        self.paired_settings()
        before = open(self.path, 'rb').read()
        held = pairing.RunLock(pairing.lock_path(self.dir))
        self.assertTrue(held.take())
        self.addCleanup(held.release)
        self.assertEqual(self.run_pair(), 1)
        self.assertIn('The printer connector is running in another window. Stop it there '
                      'first, then run `uv run connector.py pair` again.', self.out.getvalue())
        self.assertEqual(open(self.path, 'rb').read(), before)
        self.assertFalse(os.path.exists(self.code_path()))

    def test_settings_of_another_penguinslicer_keep_only_the_connectors_id(self):
        self.paired_settings()
        self.run_pair(argv=['--backend', 'https://other.example'])
        written = cfg.load_config(self.path)
        self.assertEqual((written.backend_url, written.printers, written.pairing,
                          written.connector_id),
                         ('https://other.example', [], None, 'd3f8a61c09b27e450'))

    def test_a_connector_id_that_is_not_one_is_replaced(self):
        cfg.save_config(cfg.ConnectorConfig(connector_id='not-an-id'), path=self.path)
        self.run_pair()
        self.assertTrue(pairing.is_connector_id(cfg.load_config(self.path).connector_id))

    def test_an_unreadable_old_file_is_replaced_with_a_new_one(self):
        with open(self.path, 'w') as fh:
            fh.write('pairing_code = "7K3M')          # a write that died midway
        self.assertEqual(self.run_pair(), 0)
        self.assertTrue(main_mod.is_pairing_code(pairing.load_code(self.code_path())))

    def test_an_http_address_is_taken_as_an_https_one_with_no_option_and_no_warning(self):
        self.assertEqual(self.run_pair(argv=['--backend', 'http://192.168.1.5:6238']), 0)
        self.assertEqual(cfg.load_config(self.path).backend_url, 'http://192.168.1.5:6238')
        for word in ('WARNING', 'warning', 'development', 'unverified', '--dev'):
            self.assertNotIn(word, self.out.getvalue())

    def test_a_backend_that_is_not_a_url_is_refused(self):
        self.assertEqual(self.run_pair(argv=['--backend', 'penguins']), 2)
        self.assertIn('http:// or https://', self.out.getvalue())
        self.assertFalse(os.path.exists(self.path))

    def test_pair_takes_no_option_of_before(self):
        for option in (['--dev'], ['--fresh'], ['--printer-ports', '1,2']):
            with mock.patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
                main_mod.build_parser().parse_args(['pair', *option])

    def test_pair_says_how_to_run_the_connector_and_names_penguinslicer(self):
        self.run_pair()
        text = ' '.join(self.out.getvalue().split())
        self.assertIn('  `uv run connector.py run`', self.out.getvalue())
        self.assertIn(BACKEND, text)
        self.assertIn('The printer connector offers it to PenguinSlicer, and shows a new code '
                      'if this one runs out.', text)
        self.assertIn('Start the printer connector, if it is not running, and leave it '
                      'running:', text)

    def test_a_folder_that_cannot_be_written_is_a_sentence(self):
        blocked = os.path.join(self.dir, 'file')
        open(blocked, 'w').close()
        self.path = os.path.join(blocked, 'config.toml')
        self.assertEqual(self.run_pair(), 1)
        self.assertIn('cannot be made or written to', self.out.getvalue())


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

    def run_run(self, link=FakePrinterLink, sleep=None, extra=(), address=None):
        """Runs the real RunLoop, so the real preflight check runs, with the tick sleep
        replaced by a Ctrl-C: one tick, then out. `address` is the one `connector.py` came
        from (None: started with `python -m`)."""
        args = main_mod.build_parser().parse_args(['run', '--config', self.path, *extra])
        args.address = address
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

    def test_the_loop_and_the_printers_link_age_things_on_the_same_clocks(self):
        """A sleep of the computer counts for both (real_time.py)."""
        self.write_config()
        self.run_run()
        ages = self.loops[-1].real_time
        self.assertIs(FakePrinterLink.instances[-1].kwargs['real_time'], ages)
        self.assertEqual(ages.now()[2], 1_789_300_000.0 + self.clock())   # the wall clock too

    def test_on_the_computers_own_clock_the_one_that_counts_a_sleep_is_used_beside_it(self):
        self.write_config()
        with mock.patch.object(main_mod, 'time', mock.Mock(wraps=time, monotonic=self.clock)), \
             mock.patch.object(main_mod, 'counts_sleep', lambda: lambda: 86_400.0):
            self.run_run()
        self.assertEqual(self.loops[-1].real_time.now()[1], 86_400.0)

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

    def test_a_config_with_no_token_and_no_code_makes_a_code_and_offers_it(self):
        """The several printers design: `run` with no token makes a pairing code and offers
        it, so nothing need be run first."""
        self.write_config(token='')
        self.relay.exchange_result = None
        self.assertEqual(self.run_run(), 0)
        code = pairing.load_code(self.code_path)
        self.assertTrue(pairing.is_pairing_code(code))
        self.assertEqual(self.relay.exchanges, [code])
        self.assertIn(f'Pairing code: {main_mod.format_pairing_code(code)}',
                      self.out.getvalue())

    def test_run_with_no_settings_writes_them_from_the_address_connector_py_came_from(self):
        self.relay.exchange_result = None
        self.assertEqual(self.run_run(address=BACKEND), 0)
        written = cfg.load_config(self.path)
        self.assertEqual((written.backend_url, written.printers), (BACKEND, []))
        self.assertTrue(pairing.is_connector_id(written.connector_id))

    def test_a_second_run_in_the_same_folder_says_so_and_stops(self):
        self.write_config()
        held = pairing.RunLock(pairing.lock_path(self.dir))
        self.assertTrue(held.take())
        self.addCleanup(held.release)
        self.assertEqual(self.run_run(), 1)
        self.assertIn('already running from this folder', self.out.getvalue())

    def write_config_as_built(self, token=''):
        with open(self.path, 'w', encoding='utf-8') as fh:
            fh.write('backend_url = "https://example.test"\nprinter_ip = "10.0.0.42"\n'
                     'printer_serial = "01P00A"\naccess_code = "12345678"\n'
                     f'pairing_code = "7K3MQ9XW"\ntoken = "{token}"\n')

    def test_a_paired_connector_as_built_drops_its_lasting_code_and_never_offers_it(self):
        """Decision 5: `run` moves a lasting code into its file only when the connector has no
        token. A connector as built that is already paired loses the code from its settings
        and writes no pairing code's file; a bare `403` keeps its token (rule 8)."""
        self.write_config_as_built(token='signed')
        self.relay.sync_error = Unpaired('unpaired', 'signed')
        self.relay.exchange_result = None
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
        self.assertEqual(cfg.load_config(self.path).token, 'signed')
        self.assertEqual(len(ticks), 2)
        self.assertIn("did not recognise this printer connector's pairing",
                      self.out.getvalue())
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
        self.assertIn('printer: none yet; add one on the page, under Add a printer',
                      self.out.getvalue())

    def test_status_checks_each_printer_in_turn(self):
        config = cfg.load_config(self.path)
        config.printers.append(cfg.PrinterSettings(
            printer='p8e04c6a1d93b257f', name='Garage P1S', printer_ip='10.0.0.43',
            printer_serial='01S00C00000002', access_code='87654321'))
        cfg.save_config(config, path=self.path)
        self.run_status(self.healthy_relay())
        self.assertEqual([c['address'] for c in self.check.calls], ['10.0.0.42', '10.0.0.43'])
        self.assertIn('printer: Garage P1S', self.out.getvalue())
        self.assertNotIn('87654321', self.out.getvalue())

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

    def test_pair_takes_backend(self):
        args = main_mod.build_parser().parse_args(['pair', '--backend', 'http://x.test'])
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
        self.assertIn('show a new pairing code, keeping the printers this printer connector '
                      'holds', text)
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
