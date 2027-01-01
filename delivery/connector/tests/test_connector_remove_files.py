"""Printed files removed from the printer, the connector's side (file_removal.py, run_loop.py,
relay_client.py): a file the relay named is removed only at a free moment, one a tick, and
named back in `removed` while the relay still names it; a name not of the connector's own
form is refused and said; nothing is removed that no sync answer named; and the
acknowledgement names the file exactly as it was written on the printer.

Why this is the connector's and not the relay's: "a file is never removed while it prints" is
one of the three rules the design keeps in the connector. The relay chooses the names; only the
connector sees the printer this moment, and only it wrote the name, so it checks both itself.
Believed, not yet seen at the H2S: that the printer lets a file be removed just after its
print and loses nothing by it."""

import os
import shutil
import tempfile
import threading
import unittest

from hypothesis import given, settings
from hypothesis import strategies as st

from penguin_delivery_connector import file_removal as fr
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import start_record
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import (MAX_REMOVE, DownloadCorrupt, RelayClient,
                                                     RelayError, read_remove)

from connector_fakes import IDLE, JOB, SUFFIXED, FakeClock, FakePrinter, FakeRelay, running
from test_connector_relay_client import FakeResponse, FakeSession

OLD = 'gusset_plate-j5b20e7c4.gcode.3mf'
OLDER = 'bracket-j0a1b2c3d.gcode.3mf'
FINISHED = dict(running(OLD), state=pr.FINISHED, percent=100, remaining_min=0)


class RemovingRelay(FakeRelay):
    """A relay that lists `remove_files` and names the files a test sets (`remove`) in every
    sync answer; the sync bodies are kept."""

    def __init__(self, abilities=('remove_files',)):
        super().__init__(token='signed')
        self.remove = []
        self.bodies = []
        self.ack_printer_files = []
        self.relays_abilities = frozenset(abilities)

    def relay_can(self, ability):
        return ability in self.relays_abilities

    def sync_answer(self, body, progress=None, *, hold=False):
        """`bodies` keeps the one printer's entry of each sync body; the names to remove are
        answered for no printer named (the connector's only one)."""
        self.bodies.append(dict((body.get('printers') or [{}])[0]))
        job, self.sync_job = self.sync_job, None
        return {'jobs': [job] if job else [], 'holds': False, 'stopping': False,
                'printer_messages': False, 'token': None,
                'remove': read_remove([{'printer': None, 'file': name}
                                       for name in self.remove])}

    def ack(self, job_id, ok, error=None, *, code=None, detail=None, fields=None,
            printer_file=None, start_answer=None):
        self.ack_printer_files.append(printer_file)
        return super().ack(job_id, ok, error, code=code, detail=detail, fields=fields)


class DeletingPrinter(FakePrinter):
    """A printer whose answers to the deletes are set in turn (`answers`); none left:
    removed."""

    def __init__(self, snapshot=None, **kwargs):
        super().__init__(snapshot=snapshot, **kwargs)
        self.answers = []

    def delete(self, remote_name):
        self.deleted.append(remote_name)
        if self.answers:
            return self.answers.pop(0)
        return pr.REMOVED, '250 Delete operation successful.'


class RemovalCase(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.logged = []
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.relay = RemovingRelay()
        self.printer = DeletingPrinter(dict(FINISHED))
        self.loop = self.make()

    def make(self, **overrides):
        config = ConnectorConfig(backend_url='https://example.test', printer_ip='10.0.0.42',
                                 printer_serial='01P00A', access_code='12345678',
                                 pairing_code='', token='signed',
                                 path=os.path.join(self.tmp, 'config.toml'))
        kwargs = dict(clock=self.clock, sleep=self.clock.sleep,
                      log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                      executor=rl.InlineExecutor(), download_dir=self.tmp,
                      rand=lambda: 0.0, instance='connector-test',
                      save_token=lambda token, path: None)
        kwargs.update(overrides)
        return rl.RunLoop(config, self.relay, self.printer, **kwargs)

    def tick(self, snapshot=None):
        """One picture of the printer and the tick it makes, a sync due."""
        if snapshot is not None:
            self.printer.set(snapshot)
        self.clock.advance(rl.SYNC_INTERVAL)
        self.loop.tick()

    def said(self, outcome):
        return [line for line in self.logged if outcome in line]


class TestAFreeMoment(RemovalCase):
    def test_a_named_file_is_removed_and_named_back_while_the_relay_names_it(self):
        self.relay.remove = [OLD]
        self.tick()
        assert self.printer.deleted == [OLD]
        self.tick()
        self.tick()
        assert self.printer.deleted == [OLD]                # once
        assert self.relay.bodies[-1]['removed'] == [OLD]    # at each sync while named
        assert self.relay.bodies[-2]['removed'] == [OLD]
        self.relay.remove = []
        self.tick()
        self.tick()
        assert self.relay.bodies[-1]['removed'] == []

    def test_a_file_not_on_the_printer_is_named_back_too(self):
        self.printer.answers = [(pr.NOT_ON_PRINTER, '550 No such file.')]
        self.relay.remove = [OLD]
        self.tick()
        self.tick()
        assert self.relay.bodies[-1]['removed'] == [OLD]
        assert self.said(f'{OLD} was not on the printer')

    def test_not_removed_while_a_print_goes_or_waits(self):
        self.relay.remove = [OLD]
        for snapshot in (running(OLDER), dict(running(OLDER), state=pr.PAUSED),
                         dict(IDLE, state=pr.UNRECOGNISED_STATE)):
            self.tick(snapshot)
            self.tick()
        assert self.printer.deleted == []
        self.tick(dict(FINISHED))
        assert self.printer.deleted == [OLD]

    def test_not_removed_when_what_is_known_is_not_whole_or_not_fresh(self):
        self.relay.remove = [OLD]
        self.tick(dict(FINISHED, whole=False))
        self.tick(dict(FINISHED, report_age_s=rl.FRESH_REPORT_SECONDS + 1))
        self.tick(dict(IDLE, state=pr.UNREACHABLE))
        assert self.printer.deleted == []

    def test_not_removed_while_a_start_is_unsettled(self):
        path = os.path.join(self.tmp, 'start.json')
        start_record.save(path, job_id='j11111111', remote_name='x-j11111111.gcode.3mf',
                          printer='01P00A', phase=start_record.SENT)
        self.loop = self.make(start_record_path=path)
        assert self.loop.hold is not None
        self.relay.remove = [OLD]
        self.tick()
        self.tick()
        assert self.printer.deleted == []

    def test_not_removed_while_a_delivery_job_runs(self):
        self.relay.remove = [OLD]
        self.loop.running_job_id = 'j22222222'
        self.tick()
        self.tick()
        assert self.printer.deleted == []
        self.loop.running_job_id = None
        self.tick()
        assert self.printer.deleted == [OLD]

    def test_not_the_file_the_note_of_a_start_names(self):
        path = os.path.join(self.tmp, 'start.json')
        start_record.save(path, job_id='j5b20e7c4', remote_name=OLD, printer='01P00A',
                          phase=start_record.SENT)
        self.loop = self.make(start_record_path=path)
        self.loop.hold = None                   # settled, but the note could not be removed
        self.relay.remove = [OLDER, OLD]
        for _ in range(4):
            self.tick()
        assert self.printer.deleted == [OLDER]

    def test_one_removal_a_tick(self):
        self.relay.remove = [OLD, OLDER]
        self.tick()
        assert self.printer.deleted == [OLD]
        self.tick()
        assert self.printer.deleted == [OLD, OLDER]

    def test_an_unconfirmed_removal_is_tried_again_at_the_next_free_moment(self):
        self.printer.answers = [(pr.UNCONFIRMED, 'no answer: timed out')]
        self.relay.remove = [OLD]
        self.tick()
        assert self.relay.bodies[-1].get('removed') == []
        self.tick(running(OLDER))               # the printer busy: not tried
        assert self.printer.deleted == [OLD]
        self.tick(dict(FINISHED))
        assert self.printer.deleted == [OLD, OLD]
        self.tick()
        assert self.relay.bodies[-1]['removed'] == [OLD]
        assert self.said(f'could not confirm that {OLD} was removed')

    def test_a_file_its_cancelled_job_removed_is_named_back_and_not_asked_about_again(self):
        upload = self.printer.upload

        def cancelled_meanwhile(*args, **kwargs):
            self.loop._maybe_start_job(dict(JOB, cancel=True))
            return upload(*args, **kwargs)

        self.printer.upload = cancelled_meanwhile
        self.relay.sync_job = dict(JOB)
        self.tick()
        assert self.printer.deleted == [SUFFIXED]
        self.tick()                             # an answer that does not name it yet
        self.relay.remove = [SUFFIXED]
        self.tick()
        self.tick()
        assert self.printer.deleted == [SUFFIXED]
        assert self.relay.bodies[-1]['removed'] == [SUFFIXED]

    def test_a_file_that_cannot_be_removed_waits_by_the_retry_policy_and_keeps_no_other_waiting(self):
        """The passes of the printer seen on Fri 2027-01-01, each with a sync answer."""
        deleted = self.printer.deleted

        def delete(name):
            deleted.append(name)
            return ((pr.UNCONFIRMED, '550 Delete operation failed.') if name == OLD
                    else (pr.REMOVED, '250 Deleted.'))

        def passes(count):
            for _ in range(count):
                self.clock.advance(2.8)
                self.loop.last_sync_at = None
                self.loop.tick()

        self.printer.delete = delete
        self.relay.remove = [OLD, OLDER]
        passes(2)
        assert sorted(deleted) == sorted([OLD, OLDER])
        passes(20)
        assert 5 <= deleted.count(OLD) <= 12
        passes(200)
        before = deleted.count(OLD)
        passes(215)                             # at the longest wait, over ten minutes
        assert 8 <= deleted.count(OLD) - before <= 12
        assert deleted.count(OLDER) == 1

    def test_nothing_is_removed_that_no_sync_answer_named(self):
        for _ in range(5):
            self.tick()
        assert self.printer.deleted == []
        assert self.relay.bodies[-1]['removed'] == []


class _WatchedLock:
    """The run loop's hand-on lock, watched on one thread: `attempted` is set once that
    thread has tried it, and `waited` says whether it found the lock held."""

    def __init__(self, inner, thread_name):
        self.inner, self.thread_name = inner, thread_name
        self.attempted = threading.Event()
        self.waited = False

    def __enter__(self):
        if threading.current_thread().name == self.thread_name:
            self.waited = not self.inner.acquire(blocking=False)
            self.attempted.set()                       # only now: whoever holds it may let go
            if self.waited:
                self.inner.acquire()
        else:
            self.inner.acquire()
        return self

    def __exit__(self, *exc):
        self.inner.release()


class TestNoJobHandedOnDuringARemoval(RemovalCase):
    """Two real threads, since the hazard is one: the printer library has one file connection,
    and a held sync's answer hands a job on from its own thread."""

    def test_a_job_handed_on_by_a_held_answer_waits_for_the_delete(self):
        watched = _WatchedLock(self.loop._hand_lock, 'held-answer')
        self.loop._hand_lock = watched
        operations, deleting = [], threading.Event()
        printer, upload = self.printer, self.printer.upload

        def delete(remote_name):
            operations.append('delete begins')
            deleting.set()
            watched.attempted.wait()                   # the held answer is at the lock
            operations.append('delete ends')
            return pr.REMOVED, '250 Delete operation successful.'

        def upload_noted(*args, **kwargs):
            operations.append('upload')
            return upload(*args, **kwargs)

        printer.delete, printer.upload = delete, upload_noted
        self.relay.remove = [OLD]
        self.clock.advance(rl.SYNC_INTERVAL)
        loop_thread = threading.Thread(target=self.loop.tick, name='loop')
        held = threading.Thread(target=self.loop._maybe_start_job, args=(dict(JOB),),
                                name='held-answer')
        loop_thread.start()
        assert deleting.wait()
        held.start()
        held.join()
        loop_thread.join()
        assert not held.is_alive() and not loop_thread.is_alive()
        assert watched.waited
        assert operations[:3] == ['delete begins', 'delete ends', 'upload']


class TestTheName(RemovalCase):
    def test_a_name_with_a_folder_or_not_of_the_connectors_form_is_refused_and_said(self):
        refused = ['../etc/passwd', 'cache/part-j5b20e7c4.gcode.3mf',
                   'cache\\part-j5b20e7c4.gcode.3mf', 'part.gcode.3mf', 'part-jzzzzzzzz.gcode.3mf',
                   'part-j5b20e7c4.3mf', 'pa:rt-j5b20e7c4.gcode.3mf', '']
        self.relay.remove = refused
        for _ in range(len(refused) + 2):
            self.tick()
        assert self.printer.deleted == []
        assert len(self.said('not a name this connector writes')) == len(refused)  # once each
        assert self.relay.bodies[-1]['removed'] == []

    def test_the_names_the_connector_writes_are_its_own(self):
        for filename in ('sample_part.gcode.3mf', 'x' * 200 + '.gcode.3mf',
                         'Gusset Plate (2).gcode.3mf', 'CON.gcode.3mf'):
            name = pr.suffixed_name(pr.safe_file_name(filename), 'j5b20e7c4')
            assert fr.own_name(name), name

    @settings(max_examples=200, deadline=None)
    @given(st.text(max_size=150))
    def test_any_name_the_connector_writes_is_its_own(self, filename):
        assert fr.own_name(pr.suffixed_name(pr.safe_file_name(filename + '.gcode.3mf'),
                                            'j0a1b2c3d'))

    def test_the_rule_holds_each_condition_alone(self):
        free = dict(FINISHED)
        ok = dict(name=OLD, snapshot=free, whole=True, fresh=True, hold=None,
                  running_job=None, start_note=None)
        assert fr.may_remove(**ok)
        for change in ({'name': 'x/' + OLD}, {'snapshot': running(OLDER)},
                       {'whole': False}, {'fresh': False}, {'hold': object()},
                       {'running_job': 'j22222222'}, {'start_note': OLD},
                       {'start_note': fr.UNREADABLE_NOTE}):
            assert not fr.may_remove(**dict(ok, **change)), change

    def test_a_damaged_note_of_a_start_removes_nothing(self):
        path = os.path.join(self.tmp, 'start.json')
        with open(path, 'w') as fh:
            fh.write('{not json')
        self.loop = self.make(start_record_path=path)
        self.loop.hold = None
        self.relay.remove = [OLD]
        self.tick()
        assert self.printer.deleted == []


class TestTheReport(RemovalCase):
    def test_each_removal_and_refusal_is_a_file_removed_report_with_its_outcome(self):
        reports = []
        note = self.loop.telling.note
        self.loop.telling.note = lambda kind, text, /, **fields: (
            reports.append((kind, fields)), note(kind, text, **fields))
        self.printer.answers = [(pr.UNCONFIRMED, '550 Permission denied.'),
                                (pr.NOT_ON_PRINTER, '550 No such file.')]
        self.relay.remove = [OLD, 'x/' + OLD, OLDER]
        for _ in range(4):
            self.tick()
        assert [f for kind, f in reports if kind == 'file_removed'] == [
            {'delivery': 'j5b20e7c4', 'outcome': 'unconfirmed',
             'detail': '550 Permission denied.'},
            {'delivery': 'j5b20e7c4', 'outcome': fr.REFUSED_NAME},
            {'delivery': 'j0a1b2c3d', 'outcome': 'not_on_printer',
             'detail': '550 No such file.'},
            {'delivery': 'j5b20e7c4', 'outcome': 'removed',    # once the others had their turn
             'detail': '250 Delete operation successful.'}]


class TestTheRelaysAbility(RemovalCase):
    def test_to_a_relay_without_the_ability_no_removed_is_sent(self):
        self.relay.relays_abilities = frozenset()
        self.tick()
        assert 'removed' not in self.relay.bodies[-1]


class TestTheAcknowledgement(RemovalCase):
    def run_job(self, job=None):
        self.printer = DeletingPrinter(starts_running=True)
        self.loop = self.make()
        self.relay.sync_job = dict(job or JOB)
        self.tick()

    def test_it_names_the_file_exactly_as_it_was_written_on_the_printer(self):
        self.run_job()
        [(written, _data)] = self.printer.uploads
        assert written == SUFFIXED
        assert self.relay.acks[0][1] is True
        assert self.relay.ack_printer_files == [written]

    def test_an_acknowledgement_sent_again_still_names_the_file(self):
        """By the time it is sent again the job has ended, so the queued acknowledgement is the
        only place the name lives; without it the file stays on the printer."""
        self.relay.ack_error = RelayError('reset')
        self.run_job()
        assert self.loop.running_job_id is None
        self.clock.advance(self.loop.retry_seconds)
        self.tick()
        assert [job for job, _ok, _e in self.relay.acks] == [JOB['id'], JOB['id']]
        assert self.relay.ack_printer_files == [SUFFIXED, SUFFIXED]

    def test_a_job_that_ended_before_its_upload_names_no_file(self):
        self.relay.download_error = DownloadCorrupt("the download's checksum does not match")
        self.run_job()
        assert self.printer.uploads == []
        assert self.relay.ack_printer_files == [None]

    def test_to_a_relay_without_the_ability_no_file_is_named(self):
        self.relay.relays_abilities = frozenset()
        self.run_job()
        assert self.relay.acks[0][1] is True
        assert self.relay.ack_printer_files == [None]


class TestTheRelayClient(unittest.TestCase):
    def client(self, *responses):
        session = FakeSession(*responses)
        return RelayClient('https://example.test', token='t', session=session), session

    def test_the_sync_answer_reads_each_printers_file_names_of_remove(self):
        """Each entry `{"printer", "file"}` (several printers); a text or an entry whose file
        is not one is none, and at most MAX_REMOVE are read."""
        printer = 'p2179899153f1b1a3'
        names = [{'printer': printer, 'file': f'p{i}-j5b20e7c4.gcode.3mf'}
                 for i in range(MAX_REMOVE + 5)]
        for given_, read in (([*names[:3], 7, None, 'p-j5b20e7c4.gcode.3mf',
                               {'printer': printer, 'file': 7}], names[:3]),
                             (names, names[:MAX_REMOVE]),
                             ('p-j5b20e7c4.gcode.3mf', []), (None, [])):
            payload = {'jobs': [], 'holds': True, 'stopping': False, 'remove': given_}
            client, _ = self.client(FakeResponse(200, payload))
            assert client.sync_answer({'state': 'idle'})['remove'] == read

    def test_the_acknowledgement_carries_printer_file_only_when_given(self):
        client, session = self.client(FakeResponse(200, {'ok': True}),
                                      FakeResponse(200, {'ok': True}))
        client.ack(JOB['id'], True, printer_file=SUFFIXED)
        client.ack(JOB['id'], True)
        assert session.calls[0][2]['json']['printer_file'] == SUFFIXED
        assert 'printer_file' not in session.calls[1][2]['json']
