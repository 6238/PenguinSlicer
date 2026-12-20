"""What the printer connector shows while it runs (README-details.md, "The connector's screen
while it runs"): the screen says only what the person who started it needs, each line dated,
a condition that lasts in one line at its start and one at its end; every other line goes to
the log file and to the server. Run on fakes and a fake clock, through a Telling with a
screen, a log file and connector telemetry each a list."""

import os
import re
import shutil
import tempfile
import unittest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import retrying
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector import telling as tl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayError, RelayUnreachable, Unpaired

from connector_fakes import IDLE, JOB, SUFFIXED, FakeClock, FakePrinter, FakeRelay, running

#: 2026-12-04 20:51:07 UTC, when these tests' fake clock reads 1000.
WALL_AT_1000 = 1796417467.0
DATED = re.compile(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ')


class LogFile:
    def __init__(self):
        self.lines = []

    def write(self, text):
        self.lines.append(text)


class ScreenTestCase(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.config = ConnectorConfig(backend_url='https://example.test', token='signed-0123',
                                      connector_id='d3f8a61c09b27e450',
                                      path=os.path.join(self.tmp, 'c.toml'))
        self.relay = FakeRelay(token='signed-0123')
        self.printer = FakePrinter(starts_running=True)
        self.screen = []
        self.log_file = LogFile()
        self.telemetry = tm.Telemetry(self.relay, self.config,
                                      clock=self.clock, wall=self.wall, boot='b71c0e2a',
                                      platform={}, rand=lambda: 0.0)
        self.telling = tl.Telling(self.screen.append, self.log_file, self.telemetry,
                                  self.wall)

    def wall(self):
        return WALL_AT_1000 + self.clock() - 1000.0

    def make(self, **overrides):
        kwargs = dict(clock=self.clock, sleep=self.clock.sleep, executor=rl.InlineExecutor(),
                      download_dir=self.tmp, rand=lambda: 0.0, instance='connector-a',
                      save_token=lambda token, path: None, telemetry=self.telemetry,
                      telling=self.telling)
        kwargs.update(overrides)
        return rl.RunLoop(self.config, self.relay, self.printer, **kwargs)

    def shown(self):
        """The screen's lines without their dates."""
        return [line[20:] for line in self.screen]

    def logged(self, needle):
        return [line for line in self.log_file.lines if needle in line]

    def notes(self):
        return [r['fields'].get('kind', r['event']) for r in self.telemetry.pending()]


class TestTheServersSilence(ScreenTestCase):
    def test_a_silence_of_the_server_is_one_line_at_its_start_and_one_at_its_end_however_many_tries(self):
        loop = self.make()
        # The server answers nothing: neither the syncs nor telemetry's own requests.
        self.relay.telemetry_answers = [RelayUnreachable('telemetry: no answer')] * 30
        for _ in range(30):
            self.relay.sync_error = RelayUnreachable('no answer from PenguinSlicer')
            self.clock.advance(retrying.CEILING_S)
            loop.tick()
        self.assertEqual(len(self.relay.syncs), 30)
        self.clock.advance(retrying.CEILING_S)
        loop.tick()
        self.assertEqual(self.shown(), [
            f'PenguinSlicer has not answered since {tl.time_of_day(WALL_AT_1000 + 60)}.',
            'PenguinSlicer is answering again, after 30 minutes.'])
        self.assertEqual(len(self.logged('no answer from PenguinSlicer')), 30)
        self.assertIn('relay_unreachable', self.notes())

    def test_a_silence_of_the_printer_is_one_line_at_its_start_and_one_at_its_end(self):
        watch = tm.PrinterWatch(self.telling, self.clock, address='192.168.1.40',
                                found_by='typed')
        watch('attempting')
        watch('connected', tls_version='TLSv1.2')
        self.clock.advance(5)
        watch('lost', reason='timeout')
        for _ in range(50):
            watch('attempting')
            watch('failed', reason='timeout')
            self.clock.advance(1)
        self.clock.advance(35)
        watch('attempting')
        watch('connected', tls_version='TLSv1.2')
        self.assertEqual(self.shown(), [
            f'The printer has not answered since {tl.time_of_day(WALL_AT_1000 + 5)}.',
            'The printer is answering again, after 1 minute.'])
        # Each attempt, failure, connection, loss and return: 52 + 50 + 2 + 1 + 1.
        self.assertEqual(len(self.logged('192.168.1.40')), 106)


class TestPairing(ScreenTestCase):
    def test_the_code_and_the_pairing_are_on_the_screen_and_each_offer_is_in_the_log_file(self):
        self.config.token = ''
        self.config.pairing_code = '7K3MQ9XW'
        self.relay.token = None
        self.relay.exchange_result = None
        loop = self.make()
        for _ in range(3):
            loop.tick()
            self.clock.advance(rl.EXCHANGE_INTERVAL)
        self.relay.exchange_result = 'signed-0123'
        loop.tick()
        self.assertEqual(self.shown(), [
            'Pairing code: 7K3M-Q9XW. Type it into PenguinSlicer, under Add a printer '
            'connector, within 15 minutes.',
            'The printer connector is paired with PenguinSlicer.'])
        self.assertTrue(self.logged('waiting for the pairing code'))

    def test_a_pairing_not_recognised_is_on_the_screen_once(self):
        loop = self.make()
        self.relay.sync_error = Unpaired('unpaired', self.relay.token)
        loop.tick()
        self.clock.advance(rl.IDLE_LOG_EVERY)
        self.relay.sync_error = Unpaired('unpaired', self.relay.token)
        loop.tick()
        self.assertEqual(len(self.shown()), 1)
        self.assertIn("PenguinSlicer did not recognise this printer connector's pairing",
                      self.shown()[0])


class TestADeliveryJob(ScreenTestCase):
    def run_job(self, job=None):
        loop = self.make()
        self.relay.sync_job = dict(job or JOB)
        loop.tick()
        return loop

    def test_a_print_that_goes_is_one_line_that_it_arrived(self):
        self.run_job()
        self.assertEqual(self.shown(), ['A print arrived from PenguinSlicer.'])

    def test_a_delivery_job_that_ends_before_it_prints_says_one_line_with_the_step_that_failed(self):
        def fetch():
            self.relay.download_errors = [RelayError('the download answered 500')] * 3

        def upload():
            self.printer.upload_errors = [pr.UploadFailed('426 the transfer was cut')] * 3

        def busy():
            self.printer.set(running('someone_elses-part.gcode.3mf'))

        for prepare, words in ((fetch, 'This computer could not download the file.'),
                               (upload, 'The printer did not take the file.'),
                               (busy, 'The printer was busy.')):
            with self.subTest(words=words):
                self.setUp()
                prepare()
                self.run_job()
                self.assertEqual(self.shown(), [
                    'A print arrived from PenguinSlicer.',
                    f'The print could not be sent to the printer. {words}'])

    def test_a_delivery_job_whose_filament_source_was_empty_says_so(self):
        loop = self.make()
        loop._ack('j8f3a2c1', False, 'the slot holds no spool',
                  code='delivery.filament_source_empty_at_start')
        self.assertEqual(self.shown(), [
            'The print could not be sent to the printer. The filament source was empty.'])

    def test_a_delivery_job_acknowledged_twice_says_its_failure_once(self):
        loop = self.make()
        self.relay.ack_error = RelayUnreachable('no answer')
        loop._ack('j8f3a2c1', False, 'busy', code='delivery.printer_busy_at_start')
        loop._ack('j8f3a2c1', False, 'busy', code='delivery.printer_busy_at_start')
        self.assertEqual(self.shown(), [
            'The print could not be sent to the printer. The printer was busy.'])

    def test_each_try_and_each_step_of_a_delivery_job_is_in_the_log_file(self):
        self.relay.download_errors = [RelayError('the download answered 500'), None]
        self.printer.upload_errors = [pr.UploadFailed('426 the transfer was cut'), None]
        self.run_job()
        for needle in ('downloading the sliced file', 'the download did not work',
                       'uploading to the printer', 'the upload did not work', 'uploaded;',
                       'starting the print', 'start accepted', 'PenguinSlicer has been told'):
            with self.subTest(needle=needle):
                self.assertTrue(self.logged(needle), self.log_file.lines)
        notes = self.notes()
        for kind in ('job_received', 'fetch_failed', 'fetch_done', 'fetch_retry',
                     'upload_failed', 'upload_retry', 'upload_done', 'start_sent',
                     'job_ended'):
            with self.subTest(kind=kind):
                self.assertIn(kind, notes)
        self.assertEqual(self.shown(), ['A print arrived from PenguinSlicer.'])

    def test_a_traceback_goes_to_the_log_file_only(self):
        job = dict(JOB)
        del job['filename']
        self.run_job(job)
        self.assertTrue(self.logged('Traceback (most recent call last)'))
        self.assertFalse([line for line in self.screen if 'Traceback' in line])
        self.assertFalse([line for line in self.screen if 'KeyError' in line])
        self.assertIn('error', [r['event'] for r in self.telemetry.pending()])

    def test_while_its_own_print_goes_no_line_says_nothing_was_sent(self):
        self.printer.set(running(SUFFIXED))
        loop = self.make()
        for _ in range(3):
            loop.tick()
            self.clock.advance(rl.IDLE_LOG_EVERY)
        self.assertFalse(self.logged('nothing sent to print'))
        self.assertFalse([line for line in self.screen if 'nothing' in line])
        self.printer.set(dict(IDLE))
        loop.tick()
        self.assertTrue(self.logged('nothing sent to print'))
        self.assertFalse([line for line in self.screen if 'nothing' in line])


class TestEveryScreenLine(ScreenTestCase):
    def test_every_screen_line_begins_with_a_date_and_a_time(self):
        """Here over one run with a failed fetch and a print; the guard (secret_guard.py)
        checks every screen line of the whole suite the same way."""
        self.relay.download_errors = [RelayError('the download answered 500')] * 3
        loop = self.make()
        self.relay.sync_job = dict(JOB)
        loop.tick()
        self.relay.sync_job = dict(JOB, id='j8f3a2c2')
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        self.assertGreaterEqual(len(self.screen), 3)
        for line in self.screen:
            self.assertRegex(line, DATED)

    def test_no_screen_line_holds_a_route_a_delivery_jobs_id_or_a_files_name(self):
        """Here over one run; the guard checks every screen line of the whole suite."""
        self.relay.download_errors = [RelayError('the download answered 500 for '
                                                 '/printer/download/j8f3a2c1/x')] * 3
        loop = self.make()
        self.relay.sync_job = dict(JOB)
        loop.tick()
        self.assertGreaterEqual(len(self.screen), 2)
        for line in self.screen:
            self.assertNotIn('/printer/', line)
            self.assertNotIn('j8f3a2c1', line)
            self.assertNotIn('.3mf', line)
