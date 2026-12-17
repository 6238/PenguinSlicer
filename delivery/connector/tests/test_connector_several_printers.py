"""The connector with several printers (the several printers design, "The printer connector's
own computer"): one run for each printer (its link, its looking, its jobs), and one sync for
the connector, whose body lists every printer by its id with no character of a serial number
or an IP address, and whose answer gives each printer its jobs, print stops, files to remove,
name and family. A fake relay answers in the contract's shapes; fake links stand for the
printers; every wait is on the fake clock."""
import json
import os
import shutil
import tempfile
import unittest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl

from connector_fakes import IDLE, FakeClock, FakePrinter, FakeRelay, running

P1, P2, P3 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f', 'p4d7a2c90e1f3b685'
SERIAL1, SERIAL2 = '0938AB000000001', '01S00C000000002'
PAIRED = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-11-21T16:04:52Z'}


def printer_entry(printer, serial, ip, *, name='', pairing=PAIRED['paired_at'], **more):
    return cfg.PrinterSettings(printer=printer, pairing=pairing, name=name,
                               printer_ip=ip, printer_serial=serial,
                               access_code=f'code{serial[-4:]}', **more)


def job(job_id, printer, name='Bracket.gcode.3mf'):
    return {'id': job_id, 'printer': printer,
            'download_path': f'/printer/download/{job_id}/' + 'a' * 32,
            'filename': name, 'created_at': 0, 'size': 9, 'sha256': None}


class PrintersRelay(FakeRelay):
    """A relay of now: `sync_answer` keeps each body whole (`bodies`) and gives the next
    queued answer (`answers`, each a dict of the contract's keys), else nothing to do."""

    def __init__(self, token='signed'):
        super().__init__(token=token)
        self.bodies = []
        self.answers = []
        self.relays_abilities = frozenset({'print_stop', 'remove_files', 'printer_messages',
                                           'several_printers', 'printer_values'})
        self.values_given = []
        self.values_answer = True

    def relay_can(self, ability):
        return ability in self.relays_abilities

    def sync_answer(self, body, job_progress=None, *, hold=False):
        self.bodies.append(json.loads(json.dumps(body)))
        if self.sync_error:
            error, self.sync_error = self.sync_error, None
            raise error
        answer = {'jobs': [], 'holds': False, 'stopping': False}
        if self.answers:
            answer.update(self.answers.pop(0))
        return answer

    def ack(self, job_id, ok, error=None, *, code=None, detail=None, fields=None,
            printer_file=None, start_answer=None):
        return super().ack(job_id, ok, error, code=code, detail=detail, fields=fields)

    def printer_values(self, ask, printer, *, values=None, missing=False):
        self.values_given.append((ask, printer, values, missing))
        if isinstance(self.values_answer, BaseException):
            raise self.values_answer
        return self.values_answer


class FamilyPrinter(FakePrinter):
    """A FakePrinter that keeps the families it was told and reports a model."""

    def __init__(self, *args, model=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.model = model
        self.families = []
        self.connects = 0
        self.disconnects = 0

    def take_family(self, family):
        self.families.append(family)

    def connect(self):
        self.connects += 1

    def disconnect(self):
        self.disconnects += 1


class SeveralCase(unittest.TestCase):
    """A connector holding the printers `held()` gives, each run on a FamilyPrinter of its own
    (`links`, by serial), every job on the loop's thread."""

    def setUp(self):
        self.clock = FakeClock()
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')
        self.relay = PrintersRelay()
        self.links = {}
        self.logged = []
        self.checks = []

    def held(self):
        return [printer_entry(P1, SERIAL1, '192.168.1.41', name='Shop H2S'),
                printer_entry(P2, SERIAL2, '192.168.1.42', name='Garage P1S')]

    def start_printer(self, entry):
        link = self.links.setdefault(entry.printer_serial, FamilyPrinter())
        return link, None

    def check_addition(self, host, ports, serial, access_code):
        self.checks.append((host, ports, serial))
        return 'applied'

    def make(self, printers=None, *, token='signed', **kwargs):
        self.config = cfg.ConnectorConfig(
            backend_url='https://example.test', token=token, connector_id='d3f8a61c09b27e450',
            pairing=dict(PAIRED), printers=self.held() if printers is None else printers,
            path=self.path)
        cfg.save_config(self.config)
        self.relay.token = token or None
        options = dict(clock=self.clock, sleep=self.clock.sleep,
                       log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                       executor=rl.InlineExecutor(), download_dir=self.dir, rand=lambda: 0.0,
                       instance='connector-test', start_printer=self.start_printer,
                       start_record_for=lambda e: os.path.join(self.dir,
                                                               f'start-{e.printer}.json'),
                       check_addition=self.check_addition,
                       addition_executor=rl.InlineExecutor(), home=self.dir,
                       pairing_code_path=os.path.join(self.dir, 'pairing-code.json'),
                       new_code=iter(['NEWC0DE1', 'NEWC0DE2']).__next__)
        options.update(kwargs)
        return rl.RunLoop(self.config, self.relay, None, **options)

    def said(self, needle):
        return [line for line in self.logged if needle in line]

    def body(self):
        return self.relay.bodies[-1]

    def entry_of(self, body, printer):
        return next(e for e in body['printers'] if e['printer'] == printer)


class TestTheBody(SeveralCase):
    def test_every_printer_is_listed_by_its_id_with_no_serial_or_address(self):
        loop = self.make()
        self.links[SERIAL1].set(dict(IDLE, printer={'model': 'H2S', 'name': 'x',
                                                    'serial': SERIAL1}))
        loop.tick()
        body = self.body()
        assert [e['printer'] for e in body['printers']] == [P1, P2]
        text = json.dumps(body)
        for value in (SERIAL1, SERIAL2, SERIAL1[-4:], '192.168.1.41', '192.168.1.42',
                      'Shop H2S', 'code0001'):
            assert value not in text, value
        entry = self.entry_of(body, P1)
        assert 'name' not in entry and 'serial' not in entry and 'address' not in entry
        assert entry['found_by'] == 'typed' and entry['found_age_s'] is None
        assert (body['checking'], body['connection_changes']) == ([], [])

    def test_the_model_is_the_printers_answer_else_the_relays_marks_in_the_short_form(self):
        loop = self.make()
        self.links[SERIAL1].model = 'Bambu Lab H2S'
        loop.tick()
        assert self.entry_of(self.body(), P1)['model'] == 'H2S'
        assert self.entry_of(self.body(), P2)['model'] is None
        self.relay.answers.append({'model_marks': {'01S': 'P1S', '093': 'H2S'}})
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert self.entry_of(self.body(), P2)['model'] == 'P1S'
        assert cfg.load_config(self.path).printer_entry(P2).printer_model == 'P1S'

    def test_each_printers_job_progress_is_in_its_own_entry(self):
        loop = self.make()
        loop.runs[1]._stage('j00000002', 'uploading', bytes_sent=1, bytes_total=9)
        loop.tick()
        assert self.entry_of(self.body(), P1)['job_progress'] is None
        assert self.entry_of(self.body(), P2)['job_progress']['id'] == 'j00000002'


class TestTheAnswer(SeveralCase):
    def test_each_job_goes_to_its_printer(self):
        loop = self.make()
        self.relay.answers.append({'jobs': [job('j00000002', P2)]})
        loop.tick()
        assert self.links[SERIAL2].starts and not self.links[SERIAL1].starts
        assert self.links[SERIAL2].uploads[0][0].endswith('-j00000002.gcode.3mf')

    def test_a_job_for_a_printer_not_held_is_left_and_said_once(self):
        loop = self.make()
        self.relay.answers += [{'jobs': [job('j00000003', P3)]},
                               {'jobs': [job('j00000003', P3)]}]
        loop.tick()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert not any(link.uploads for link in self.links.values())
        assert len(self.said('names a printer this printer connector does not hold')) == 1

    def test_two_printers_print_at_once(self):
        """Each printer's job runs on an executor of its own: a job of one does not wait for
        the other's."""
        class Held:
            def __init__(self):
                self.pending = []

            def submit(self, fn, *args):
                self.pending.append((fn, args))

        loop = self.make(executor=Held())
        self.relay.answers.append({'jobs': [job('j00000001', P1), job('j00000002', P2)]})
        loop.tick()
        assert (loop.runs[0].running_job_id, loop.runs[1].running_job_id) == (
            'j00000001', 'j00000002')

    def test_names_and_families_reach_each_printer(self):
        loop = self.make()
        family = {'standing': 'believed', 'start_address': 'sdcard', 'upload_folder': 'sdcard/',
                  'whole_report_every_s': 300, 'reports': 'changes'}
        self.relay.answers.append({'printers': [
            {'printer': P1, 'name': 'Front room', 'printer_family': None},
            {'printer': P2, 'name': 'Garage P1S', 'printer_family': family}],
            'connector_name': 'Shop'})
        loop.tick()
        assert self.links[SERIAL1].families == [None]
        assert self.links[SERIAL2].families == [family]
        assert cfg.load_config(self.path).printer_entry(P1).name == 'Front room'
        assert loop.connector_name == 'Shop'

    def test_print_stops_and_files_to_remove_go_to_their_printer(self):
        loop = self.make()
        old = 'Gusset_Plate-20261128-1205-j5b20e7c4.gcode.3mf'
        self.relay.answers.append({'remove': [{'printer': P2, 'file': old}]})
        loop.tick()
        assert self.links[SERIAL2].deleted == [old] and self.links[SERIAL1].deleted == []

    def test_an_addition_applied_starts_a_run_for_its_printer(self):
        loop = self.make()
        self.relay.answers.append({'connection_changes': [
            {'id': 'c1e6b04a97d2f3c58', 'printer': P3, 'add': True,
             'values': {'serial': '01S00C000000003', 'address': '192.168.1.43',
                        'access_code': '12345678'}}]})
        loop.tick()                                  # collected
        assert self.body()['checking'] == []
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()                                  # checked, written, reported
        assert [run.id for run in loop.runs] == [P1, P2, P3]
        assert self.links['01S00C000000003'].connects == 1
        assert self.body()['connection_changes'] == [
            {'id': 'c1e6b04a97d2f3c58', 'printer': P3, 'results': {'add': 'applied'},
             'existing': None}]
        assert cfg.load_config(self.path).printer_entry(P3).printer_ip == '192.168.1.43'
        assert self.said('is added. This printer connector now sends prints to it.')
        assert not self.said('12345678')

    def test_an_addition_waiting_is_listed_in_checking(self):
        class Held:
            def __init__(self):
                self.pending = []

            def submit(self, fn):
                self.pending.append(fn)

        held = Held()
        loop = self.make(addition_executor=held)
        self.relay.answers.append({'connection_changes': [
            {'id': 'c1e6b04a97d2f3c58', 'printer': P3, 'add': True,
             'values': {'serial': '01S00C000000003', 'address': '192.168.1.43',
                        'access_code': '12345678'}}]})
        loop.tick()
        loop.tick()                                  # news: a sync at once
        assert self.body()['checking'] == [P3]


class TestTheFirstPrinterShorthand(SeveralCase):
    def test_a_connector_with_one_printer_reads_as_before(self):
        loop = self.make(printers=[printer_entry(P1, SERIAL1, '192.168.1.41')])
        assert loop.printer is self.links[SERIAL1]
        loop.hold = 'x'
        assert loop.runs[0].hold == 'x'

    def test_the_screen_names_the_printer_only_while_there_are_several(self):
        loop = self.make()
        self.relay.answers.append({'jobs': [job('j00000002', P2)]})
        loop.tick()
        assert self.said('A print for Garage P1S arrived from PenguinSlicer.')


class TestUnknownPrinters(SeveralCase):
    def held(self):
        return [printer_entry(P1, SERIAL1, '192.168.1.41', name='Shop H2S'),
                printer_entry(P2, SERIAL2, '192.168.1.42', name='Garage P1S', unknown=True)]

    def test_an_unknown_printer_is_kept_never_connected_and_listed_by_its_id_only(self):
        loop = self.make()
        assert [run.id for run in loop.runs] == [P1] and SERIAL2 not in self.links
        assert self.said('PenguinSlicer has no record of the printer Garage P1S. Add it again '
                         "on the page, or delete this printer connector's folder to remove "
                         'its access code.')
        loop.tick()
        entry = self.entry_of(self.body(), P2)
        assert entry['state'] == pr.UNREACHABLE and entry['job_progress'] is None
        assert SERIAL2 not in json.dumps(self.body())


class TestTelemetryNamesThePrinter(unittest.TestCase):
    """Telemetry's `printer` (contracts/connector-relay.md, To be built): the six printer events
    carry the printer's id beside their row's fields, and a note carries it as one of its own;
    any other event's row is the relay's table, unchanged."""

    def telemetry(self):
        from penguin_delivery_connector import telemetry as tm
        relay = FakeRelay(token='signed')
        config = cfg.ConnectorConfig(connector_id='d3f8a61c09b27e450')
        return tm, tm.Telemetry(relay, config, clock=FakeClock(), wall=lambda: 1e9,
                                boot='b71c0e2a', platform={'os': 'Linux'})

    def test_the_printer_events_carry_the_printers_id(self):
        tm, telemetry = self.telemetry()
        # The six of the contract's "Telemetry", and the answer for a printer's three values
        # (`printer_values_given`, "The three values").
        assert tm.PRINTER_EVENTS == {'printer_probe', 'printer_certificate',
                                     'printer_connecting', 'printer_followed',
                                     'printer_follow_refused', 'connection_change',
                                     'printer_values_given'}
        telemetry.note('printer_connecting', printer=P1, attempt=1)
        telemetry.note('printer_connected', printer=P1, attempt=1)
        telemetry.note('note', kind='addition_checked', printer=P2)
        telemetry.note('printer_followed', printer='not-an-id', found_by='searched')
        fields = [r['fields'] for r in telemetry.pending()]
        assert fields[0] == {'printer': P1, 'attempt': 1}
        assert fields[1] == {'attempt': 1}
        assert fields[2] == {'kind': 'addition_checked', 'printer': P2}
        assert fields[3] == {'found_by': 'searched'}

    def test_a_printers_telling_names_it_in_every_note_and_keeps_its_own_lasting(self):
        from penguin_delivery_connector import telemetry as tm
        notes = []

        class Telling:
            wall = staticmethod(lambda: 0.0)

            def note(self, kind, text, **fields):
                notes.append((kind, fields))

            def lasting(self, key, began, ended):
                return key

        told = tm.PrinterTelling(Telling(), P1)
        told.note('printer_probe', 'x', case='no_answer')
        assert notes == [('printer_probe', {'case': 'no_answer', 'printer': P1})]
        assert told.lasting('printer', 'a', 'b') == f'printer {P1}'
        assert tm.PrinterTelling(Telling(), None).lasting('printer', 'a', 'b') == 'printer'


from test_connector_cli import RunTestCase  # noqa: E402  (after the fakes above)


class TestRunGivesEachPrinterItsOwnLinkAndLooking(RunTestCase):
    """`run` (__main__.py): one PrinterLink and one Looking for each printer held, each
    looking registered with the one search, each link's notes for a believed model naming
    its printer (unit 2N's `on_note`), and each printer's messages tagged with its id."""

    def test_two_printers_two_links_two_lookings_one_search(self):
        from penguin_delivery_connector import __main__ as main_mod
        cfg.save_config(cfg.ConnectorConfig(
            backend_url='https://example.test', token='signed',
            connector_id='d3f8a61c09b27e450', pairing=dict(PAIRED),
            printers=[printer_entry(P1, SERIAL1, '192.168.1.41', name='Shop H2S'),
                      printer_entry(P2, SERIAL2, '192.168.1.42', name='Garage P1S'),
                      printer_entry(P3, '01S00C000000003', '192.168.1.43', unknown=True)]),
            path=self.path)
        self.assertEqual(self.run_run(), 0)
        loop = self.loops[-1]
        self.assertEqual([run.id for run in loop.runs], [P1, P2])
        links = [run.printer for run in loop.runs]
        self.assertEqual([(link.ip, link.serial) for link in links],
                         [('192.168.1.41', SERIAL1), ('192.168.1.42', SERIAL2)])
        lookings = [run.looking for run in loop.runs]
        self.assertIsNot(lookings[0], lookings[1])
        self.assertIs(lookings[0].searcher, lookings[1].searcher)
        self.assertEqual(lookings[0].searcher.lookings, lookings)
        self.assertEqual([lk.printer_id() for lk in lookings], [P1, P2])
        self.assertEqual(lookings[1].last_path,
                         os.path.join(self.dir, f'last-connection-{P2}.json'))
        self.assertEqual(loop.runs[1].start_record_path,
                         os.path.join(self.dir, f'start-{P2}.json'))
        self.assertTrue(callable(links[1].on_note))
        store = loop.telemetry.printer_messages
        links[1].kwargs['on_printer_message'](b'{"print": {}}', 1.0)
        store.told(True)
        links[1].kwargs['on_printer_message'](b'{"print": {}}', 2.0)
        self.assertEqual([e.get('printer') for e in store.waiting(1 << 20)], [P2])
        self.assertIn('for 2 printers', self.out.getvalue())
        for link in links:
            self.assertEqual(link.disconnects, 1)
        self.assertIsInstance(loop.runs[0].looking, main_mod.looking.Looking)


class TestTheAdditionsIntervals(unittest.TestCase):
    def test_the_serial_check_and_the_first_status_are_settings_the_help_does_not_show(self):
        import io
        from unittest import mock
        from penguin_delivery_connector import __main__ as main_mod
        args = main_mod.build_parser().parse_args(['run'])
        assert (args.serial_check_seconds, args.first_status_seconds) == (15.0, 20.0)
        args = main_mod.build_parser().parse_args(['run', '--serial-check-seconds', '0.05',
                                                   '--first-status-seconds', '0.05'])
        assert (args.serial_check_seconds, args.first_status_seconds) == (0.05, 0.05)
        out = io.StringIO()
        with mock.patch('sys.stdout', out), self.assertRaises(SystemExit):
            main_mod.build_parser().parse_args(['run', '--help'])
        assert 'serial-check' not in out.getvalue() and 'first-status' not in out.getvalue()


if __name__ == '__main__':
    unittest.main()
