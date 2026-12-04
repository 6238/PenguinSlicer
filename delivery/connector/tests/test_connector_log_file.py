"""The connector's log file (log_file.py): what `run` writes on its computer of what
happened, with each line's date and time, in five files of 2 MB, bounded even when a
rotation fails, and never holding a printer message."""
import io
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import log_file
from penguin_delivery_connector.log_file import LogFile

from connector_fakes import FakeCheck, FakeClock
from test_connector_cli import FakePrinterLink, PairTestCase, PingingRelay, RunTestCase

#: Some wall-clock second; the expected text is made with the same conversion, so the test
#: holds in any time zone.
WALL = 1_789_300_000.0


def stamped(at, line):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(at)) + ' ' + line


class FolderCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.folder = os.path.join(self.dir, 'logs')
        self.clock = FakeClock()
        self.wall = lambda: WALL + self.clock()

    def read(self, name='connector.log'):
        with open(os.path.join(self.folder, name), encoding='utf-8') as fh:
            return fh.read().splitlines()

    def names(self):
        return sorted(os.listdir(self.folder))


class TestLogFile(FolderCase):
    def test_each_line_is_written_with_its_date_and_time_from_the_given_clock(self):
        log = LogFile(self.folder, self.wall)
        first = self.wall()
        log.write('PenguinSlicer is answering again')
        self.clock.sleep(61.0)
        log.write('paired with PenguinSlicer — é')
        log.close()
        self.assertEqual(self.read(), [stamped(first, 'PenguinSlicer is answering again'),
                                       stamped(first + 61.0, 'paired with PenguinSlicer — é')])
        self.assertRegex(self.read()[0], r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ')
        self.assertEqual((log.failures, log.dropped), (0, 0))

    def test_the_files_are_readable_by_their_owner_alone_as_they_may_hold_a_pairing_code(self):
        """`run` writes its screen lines here, the pairing code's among them: the files are
        made as the code's own file is, mode 600, their folder 700, and so after a rotation
        and with one file. (Windows has no such modes; the flags are harmless there.)"""
        for files in (5, 1):
            folder = os.path.join(self.dir, f'logs-{files}')
            log = LogFile(folder, self.wall, max_bytes=100, files=files)
            for n in range(6):
                log.write(f'pairing code: ABCD-EFGH line {n} ' + 'x' * 30)
            log.close()
            self.assertEqual(log.failures, 0)
            if os.name == 'posix':
                self.assertEqual(os.stat(folder).st_mode & 0o777, 0o700)
                for name in os.listdir(folder):
                    self.assertEqual(os.stat(os.path.join(folder, name)).st_mode & 0o777,
                                     0o600, name)

    def test_filled_past_its_size_the_oldest_file_is_gone_and_the_newest_line_is_kept(self):
        log = LogFile(self.folder, self.wall, max_bytes=200)
        lines = [f'line {n:03d} ' + 'x' * 40 for n in range(60)]
        for line in lines:
            log.write(line)
        log.close()
        self.assertEqual(self.names(), ['connector.log', 'connector.log.1', 'connector.log.2',
                                        'connector.log.3', 'connector.log.4'])
        for name in self.names():
            self.assertLessEqual(os.path.getsize(os.path.join(self.folder, name)), 200)
        self.assertTrue(self.read()[-1].endswith(lines[-1]))
        kept = [line for name in reversed(self.names()) for line in self.read(name)]
        self.assertTrue(kept[-1].endswith(lines[-1]))
        self.assertFalse(any(line.endswith(lines[0]) for line in kept))
        # What is kept is the newest lines, in order, with none missing between them.
        first = lines.index(kept[0].split(' ', 2)[2])
        self.assertEqual([line.split(' ', 2)[2] for line in kept], lines[first:])
        self.assertEqual((log.failures, log.dropped), (0, 0))

    def test_a_folder_that_cannot_be_written_stops_nothing(self):
        # A file where the folder should be: no platform can make the folder.
        blocked = os.path.join(self.dir, 'blocked')
        with open(blocked, 'w', encoding='utf-8') as fh:
            fh.write('not a folder')
        log = LogFile(os.path.join(blocked, 'logs'), self.wall)
        log.write('one')
        log.write('two')
        log.close()
        self.assertEqual(log.failures, 2)

    def test_a_write_that_fails_is_counted_and_never_raised(self):
        log = LogFile(self.folder, self.wall)
        log.write('one')
        real = log._file

        class Full:
            closed = False

            def write(self, data):
                raise OSError('disk full')

            def close(self):
                self.closed = True
                real.close()

        log._file = Full()
        log.write('two')
        log.write('three')
        log.close()
        self.assertEqual(log.failures, 1)
        self.assertEqual([line.split(' ', 2)[2] for line in self.read()], ['one', 'three'])

    def test_a_rename_that_fails_once_keeps_writing(self):
        """The Windows case of another process (a reader, an antivirus) holding the file:
        the rename is refused, the line is written all the same, and the next rotation
        works."""
        log = LogFile(self.folder, self.wall, max_bytes=200)
        real = os.replace
        refusals = [PermissionError('in use by another process')]

        def replace(src, dst):
            if refusals:
                raise refusals.pop()
            return real(src, dst)

        lines = [f'line {n:03d} ' + 'x' * 40 for n in range(8)]
        with mock.patch.object(log_file.os, 'replace', replace):
            for line in lines:
                log.write(line)
        log.close()
        self.assertEqual(log.failures, 1)
        self.assertEqual(log.dropped, 0)
        kept = [line.split(' ', 2)[2] for name in reversed(self.names())
                for line in self.read(name)]
        self.assertEqual(kept, lines)
        self.assertIn('connector.log.1', self.names())

    def test_a_rename_that_fails_every_time_keeps_the_file_at_or_under_twice_its_size_and_counts_the_lines_dropped(self):
        log = LogFile(self.folder, self.wall, max_bytes=200)

        def replace(src, dst):
            raise PermissionError('in use by another process')

        line = 'x' * 40
        with mock.patch.object(log_file.os, 'replace', replace):
            for _ in range(50):
                log.write(line)
        size = os.path.getsize(os.path.join(self.folder, 'connector.log'))
        self.assertLessEqual(size, 400)
        self.assertGreater(size, 200)
        self.assertEqual(self.names(), ['connector.log'])
        written = len(self.read())
        self.assertGreater(log.dropped, 0)
        self.assertEqual(written + log.dropped, 50)
        # Once a rotation works again, lines are written again.
        log.write('after')
        log.close()
        self.assertEqual(self.read()[-1].split(' ', 2)[2], 'after')
        self.assertIn('connector.log.1', self.names())

    def test_the_file_is_closed_when_it_is_renamed(self):
        log = LogFile(self.folder, self.wall, max_bytes=200)
        real = os.replace
        seen = []

        def replace(src, dst):
            seen.append(log._file is None or log._file.closed)
            return real(src, dst)

        with mock.patch.object(log_file.os, 'replace', replace):
            for n in range(20):
                log.write(f'line {n:03d} ' + 'x' * 40)
        log.close()
        self.assertTrue(seen)
        self.assertTrue(all(seen))

    def test_after_close_a_line_opens_the_file_again(self):
        log = LogFile(self.folder, self.wall)
        log.write('one')
        log.close()
        log.close()
        log.write('two')
        log.close()
        self.assertEqual([line.split(' ', 2)[2] for line in self.read()], ['one', 'two'])

    def test_a_line_carrying_line_breaks_is_one_line(self):
        log = LogFile(self.folder, self.wall)
        log.write('first\nsecond\r\nthird')
        log.close()
        self.assertEqual(len(self.read()), 1)


class TestOnlyRunWritesIt(PairTestCase):
    def logs(self):
        return os.path.join(self.dir, 'logs')

    def test_pair_and_status_write_no_log_file(self):
        self.assertEqual(self.run_pair(['10.0.0.42', '01P00A', '12345678']), 0)
        args = main_mod.build_parser().parse_args(['status', '--config', self.path])
        with mock.patch.object(main_mod, 'PrinterLink', FakePrinterLink), \
             mock.patch.object(main_mod, 'RelayClient',
                               lambda *a, **kw: PingingRelay(token='signed')), \
             mock.patch.object(main_mod, 'run_check', FakeCheck()):
            self.assertEqual(main_mod.cmd_status(args, out=io.StringIO(), clock=self.clock,
                                                 sleep=self.clock.sleep,
                                                 wall=lambda: 1_764_352_000.0), 0)
        self.assertFalse(os.path.exists(self.logs()))
        self.assertNotIn('logs', os.listdir(self.dir))


class MessagingPrinterLink(FakePrinterLink):
    """A printer whose first message arrives as the connector connects to it."""

    MESSAGE = b'{"print": {"command": "push_status", "subtask_name": "Marker-0451"}}'

    def connect(self):
        super().connect()
        self.kwargs['on_printer_message'](self.MESSAGE, self.kwargs['wall_clock']())


class TestRunWritesIt(RunTestCase):
    def read(self):
        with open(os.path.join(self.dir, 'logs', 'connector.log'), encoding='utf-8') as fh:
            return fh.read()

    def test_run_writes_each_screen_line_and_more_to_the_log_file_with_its_date_and_time(self):
        self.write_config()
        self.assertEqual(self.run_run(), 0)
        screen = [line for line in self.out.getvalue().splitlines() if line]
        written = self.read().splitlines()
        # Every screen line, with the same date, and the notes between them.
        for line in screen:
            self.assertIn(line, written)
        self.assertGreater(len(written), len(screen))
        self.assertTrue(any('started for PenguinSlicer' in line for line in written))
        for line in written:
            self.assertRegex(line, r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ')

    def test_the_screen_dates_its_lines_too(self):
        self.write_config()
        self.run_run()
        self.assertRegex(self.out.getvalue(),
                         r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d The printer connector, version')

    def test_no_printer_message_is_written_to_it(self):
        self.write_config()
        self.assertEqual(self.run_run(link=MessagingPrinterLink), 0)
        self.assertNotIn('Marker-0451', self.read())
        self.assertNotIn('Marker-0451', self.out.getvalue())
        self.assertTrue(self.read())
