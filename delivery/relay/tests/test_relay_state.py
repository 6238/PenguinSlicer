"""The relay's working memory (relay.py, `PrinterRelay`) without any application: the
printer records, the send refusals, the job slot and its deadlines, the pairing code's
normal form and the job ids. The contract's Relay keys the records by connector id; these
tests use the engine's default key, the pairing code's normal form, which checks that every
entry point applies the key."""

import re
import unittest

import pytest

from penguin_delivery_relay import relay as relay_module
from penguin_delivery_relay.relay import PrinterRelay

from relay_fakes import IDLE, FakeClock, running
from service_fakes import ALEX, H2S_SERIAL, Bench
from service_fakes import IDLE as SERVICE_IDLE


class TestAlphabet(unittest.TestCase):
    def test_alphabet_omits_the_lookalike_letters(self):
        for ch in 'ILOU':
            self.assertNotIn(ch, relay_module.ALPHABET)
        self.assertEqual(len(relay_module.ALPHABET), 32)


class TestNormalization(unittest.TestCase):
    def test_uppercases_and_strips_separators(self):
        self.assertEqual(relay_module.normalize_code(' 7k3m-q9xw '), '7K3MQ9XW')
        self.assertEqual(relay_module.normalize_code('7K3M Q9XW'), '7K3MQ9XW')

    def test_maps_lookalike_letters(self):
        self.assertEqual(relay_module.normalize_code('OIL23456'), '01123456')
        self.assertEqual(relay_module.normalize_code('oil23456'), '01123456')

    def test_accepts_an_integer(self):
        self.assertEqual(relay_module.normalize_code(12345678), '12345678')

    def test_rejects_wrong_length_and_bad_symbols(self):
        for bad in ('7K3MQ9X', '7K3MQ9XWZ', '7K3M-Q9X!', '', None, {'a': 1}, True, 3.5):
            self.assertIsNone(relay_module.normalize_code(bad), bad)


STATUS_DAY = 24 * 60 * 60


class RelayTestCase(unittest.TestCase):
    """Shared fixture: an engine on a fake clock, its connector heard."""

    CODE = '7K3MQ9XW'

    def setUp(self):
        self.clock = FakeClock()
        self.relay = PrinterRelay(clock=self.clock)
        self.relay.note_connector(self.CODE)

    def claim(self, job_id='j8f3a2c1', filename='sample_part.gcode.3mf'):
        return self.relay.claim_job(self.CODE, job_id=job_id, download_path='/download/tok',
                                    filename=filename, group_number=6238)

    def online(self, snapshot=IDLE):
        self.relay.note_connector(self.CODE)
        self.relay.store_status(self.CODE, snapshot)

    def hand_out_a_job(self, filename='sample_part.gcode.3mf'):
        """Sync, send and hand out -- the state most job tests start from."""
        self.online()
        ok, reason, _ = self.claim(filename=filename)
        self.assertTrue(ok, reason)
        handed = self.relay.store_status(self.CODE, IDLE)
        self.assertEqual(handed['id'], 'j8f3a2c1')
        return handed

    def held(self, code=None):
        """The id of the job in the printer's slot, the deadlines applied first, or None."""
        with self.relay._lock:
            record = self.relay._get(self.relay._key(code or self.CODE))
            return record.job['id'] if record is not None and record.job else None

    def ended_code(self, job_id='j8f3a2c1'):
        report = self.relay.delivery_report(self.CODE, job_id)
        self.assertEqual(report['state'], 'failed', report)
        return report['error']['code']


class TestRecords(RelayTestCase):
    def test_note_connector_creates_a_record_and_returns_the_key(self):
        fresh = PrinterRelay(clock=self.clock)
        self.assertEqual(fresh.note_connector('7k3m-q9xw'), self.CODE)
        self.assertEqual(fresh.counts()['records'], 1)
        self.assertEqual(fresh.printer_status(self.CODE), (None, None))

    def test_note_connector_ignores_a_malformed_key(self):
        fresh = PrinterRelay(clock=self.clock)
        self.assertIsNone(fresh.note_connector('nope'))
        self.assertIsNone(fresh.note_connector(None))
        self.assertEqual(fresh.counts()['records'], 0)

    def test_the_snapshot_and_its_arrival_come_from_the_relay_clock(self):
        self.online()
        arrived = self.clock.now
        self.clock.advance(7)
        snapshot, at = self.relay.printer_status(self.CODE)
        self.assertEqual((snapshot['state'], at), ('idle', arrived))

    def test_a_snapshot_that_is_not_a_mapping_is_stored_as_none(self):
        self.relay.store_status(self.CODE, ['not', 'a', 'snapshot'])
        snapshot, at = self.relay.printer_status(self.CODE)
        self.assertIsNone(snapshot)
        self.assertEqual(at, self.clock.now)          # it still arrived

    def test_status_dropped_after_twenty_four_hours(self):
        """Only a sync refreshes the snapshot, so a record a connector keeps alive with other
        requests still loses its day-old status. The two lives are equal, so the touch has
        to fall between them for this to exercise the status branch rather than the
        record one."""
        self.online()
        self.clock.advance(12 * 60 * 60)
        self.relay.note_connector(self.CODE)    # an acknowledgement, say, touches the record
        self.clock.advance(13 * 60 * 60)     # the snapshot is now 25 hours old
        self.assertEqual(self.relay.printer_status(self.CODE), (None, None))
        self.assertEqual(self.relay.counts()['records'], 1)

    def test_record_dropped_when_nothing_touches_it_for_a_day(self):
        self.clock.advance(STATUS_DAY + 1)
        self.assertEqual(self.relay.refusal_for(self.CODE), 'No printer paired')
        self.assertEqual(self.relay.counts()['records'], 0)

    def test_a_dropped_record_takes_its_job_slot_with_it(self):
        """A record untouched for a day is deleted whole; the job inside it never reaches
        a deadline of its own, and its delivery job ends at the sweep (test_relay_deliveries)."""
        self.online()
        self.claim()
        self.clock.advance(STATUS_DAY + 1)
        self.assertIsNone(self.held())


class TestSendRefusals(RelayTestCase):
    """Every refusal claim_job can give, word for word: errors.py reads each text as its
    code (test_relay_errors.py)."""

    def test_refused_for_a_key_the_relay_does_not_hold(self):
        self.assertEqual(self.relay.claim_job('ABCDEFGH', job_id='j1', download_path='/d',
                                              filename='f', group_number=None),
                         (False, 'No printer paired', None))
        self.assertEqual(self.relay.refusal_for('ABCDEFGH'), 'No printer paired')

    def test_refused_when_no_connector_has_been_heard_since_the_record_was_made(self):
        """A record rebuilt from a delivery job's record after a restart, before the connector's
        first request."""
        fresh = PrinterRelay(clock=self.clock)
        fresh.restore(self.CODE, job_id='jdone0001', filename='f', size=1, sha256='0' * 64,
                      download_path='/d', sent_at=self.clock.now, collected_at=self.clock.now,
                      cancel_asked=False, start_allowed_to='connector-1',
                      start_allowed_at=self.clock.now, start_sent=True, sequence=3)
        ok, reason, job = fresh.claim_job(self.CODE, job_id='j8f3a2c1',
                                          download_path='/download/tok',
                                          filename='sample_part.gcode.3mf', group_number=None)
        self.assertEqual((ok, reason, job),
                         (False, "The connector's computer has not reported since the service "
                                 'started; check the setup guide.', None))

    def test_refused_when_heard_but_no_snapshot_yet(self):
        self.assertEqual(self.claim()[1], 'No printer reporting yet; try again in a moment.')

    def test_refused_when_the_connector_has_gone_quiet(self):
        self.online()
        self.clock.advance(7 * 60)
        self.assertEqual(self.claim()[1], 'Printer offline, last seen 7 min ago')

    def test_refused_while_the_printer_is_running_without_the_printers_name_for_it(self):
        """The name the printer gives a print it was not sent from here is never shown."""
        self.online(running('other-jdeadbeef.gcode.3mf'))
        self.assertEqual(self.claim()[1], 'Printer busy at 42 percent')

    def test_running_with_no_file_name_names_nothing(self):
        self.online(running(''))
        self.assertEqual(self.claim()[1], 'Printer busy at 42 percent')

    def test_refused_while_paused_unreachable_or_unrecognised(self):
        for state, unrecognised, expected in (
                ('paused', None, 'Paused'),
                ('unreachable', None, "Printer unreachable from the connector's computer"),
                ('unrecognised', "gcode_state 'SLICING'",
                 "Printer state not recognised: gcode_state 'SLICING'"),
                ('busy', None, "Printer state not recognised: state 'busy'"),
                (None, None, 'Printer state not recognised: state None'),
                # A state that is not text is not kept, which reads as none at all.
                (42, None, 'Printer state not recognised: state None')):
            with self.subTest(state=state):
                self.online(dict(IDLE, state=state, unrecognised=unrecognised))
                ok, reason, job = self.claim()
                self.assertEqual((ok, reason, job), (False, expected, None))

    def test_a_printer_whose_last_print_ended_badly_is_free(self):
        """Round 3, defect 4: a stopped or failed print leaves the printer free; the
        connector starts the next one only on a fresh report of a free printer."""
        for error in ('PRINT_ERROR_0300400C', 'HMS_0300_0100_0001_0004', None):
            with self.subTest(error=error):
                self.setUp()
                self.online(dict(IDLE, state='error', error=error))
                self.assertEqual(self.claim()[:2], (True, None))

    def test_busy_without_a_percent_never_says_none(self):
        self.online(dict(IDLE, state='running', file='other.gcode.3mf', percent=None))
        self.assertEqual(self.claim()[1], 'Printer busy')

    def test_refused_when_a_job_is_already_in_flight(self):
        self.hand_out_a_job()
        self.assertEqual(self.claim(job_id='jaaaaaaaa')[1],
                         'A job is already on its way to the printer')

    def test_finished_counts_as_free(self):
        self.online(dict(IDLE, state='finished', file='old-j8f3a2c1.gcode.3mf'))
        self.assertTrue(self.claim()[0])

    def test_accepted_when_idle_and_online(self):
        self.online()
        ok, reason, job = self.claim()
        self.assertTrue(ok, reason)
        self.assertEqual(job['state'], 'pending')
        self.assertEqual(job['download_path'], '/download/tok')
        self.assertEqual(self.held(), 'j8f3a2c1')

    def test_a_refusal_names_a_print_sent_from_here_without_the_job_id(self):
        self.hand_out_a_job()
        self.online(dict(running('sample_part-j8f3a2c1.gcode.3mf'), state='paused'))
        self.assertEqual(self.claim(job_id='jaaaaaaaa')[1], 'Paused, sample_part.gcode.3mf')
        self.online(running('sample_part-j8f3a2c1.gcode.3mf'))
        self.assertEqual(self.claim(job_id='jaaaaaaaa')[1],
                         'Printer busy, printing sample_part.gcode.3mf at 42 percent')

    def test_a_name_with_the_id_of_no_delivery_job_here_is_not_shown(self):
        self.online(dict(running('sample_part-j8f3a2c1.gcode.3mf'), state='paused'))
        self.assertEqual(self.claim(job_id='jaaaaaaaa')[1], 'Paused')


class TestJobLifecycle(RelayTestCase):
    """Every step of the job slot: pending -> handed_out -> finished (ok or failed), and
    the two deadlines."""

    def test_sync_hands_out_a_pending_job_once_then_repeats_it(self):
        self.online()
        self.claim()
        self.clock.advance(4)
        first = self.relay.store_status(self.CODE, IDLE)
        self.assertEqual(first['state'], 'handed_out')
        self.assertEqual(first['handed_out_at'], self.clock.now)
        self.clock.advance(5)
        again = self.relay.store_status(self.CODE, IDLE)
        self.assertEqual(again['id'], 'j8f3a2c1')     # a restarted connector sees it again
        self.assertEqual(again['handed_out_at'], first['handed_out_at'])   # not re-stamped
        self.assertEqual(self.relay.hand_out(self.CODE)['id'], 'j8f3a2c1')

    def test_sync_hands_out_nothing_when_there_is_no_job(self):
        self.assertIsNone(self.relay.store_status(self.CODE, IDLE))
        self.assertIsNone(self.relay.hand_out(self.CODE))

    def test_an_unpublished_job_is_handed_to_no_connector_until_published(self):
        self.online()
        self.relay.claim_job(self.CODE, job_id='j8f3a2c1', download_path='/d', filename='f',
                             group_number=None, published=False)
        self.assertIsNone(self.relay.store_status(self.CODE, IDLE))
        self.relay.publish_job(self.CODE, 'j8f3a2c1')
        self.assertEqual(self.relay.store_status(self.CODE, IDLE)['id'], 'j8f3a2c1')

    def test_a_forgotten_job_is_as_if_never_claimed(self):
        self.online()
        self.relay.claim_job(self.CODE, job_id='j8f3a2c1', download_path='/d', filename='f',
                             group_number=None, published=False)
        self.relay.forget_job(self.CODE, 'j8f3a2c1')
        self.assertIsNone(self.held())
        self.assertIsNone(self.relay.facts('j8f3a2c1'))
        self.assertEqual(self.relay.drain_touched(), set())
        self.assertEqual(self.relay.drain_transitions(), [])

    def test_ack_records_the_outcome_and_clears_the_job(self):
        self.hand_out_a_job()
        self.assertEqual(self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=True, reason=None),
                         (True, 6238))
        self.assertIsNone(self.held())
        self.assertEqual(self.relay.facts('j8f3a2c1')['stage'], 'preparing')

    def test_an_ack_before_the_hand_out_still_finishes_the_job(self):
        self.online()
        self.claim()
        self.assertEqual(self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=False,
                                               reason='x'), (True, 6238))
        self.assertIsNone(self.held())

    def test_ack_for_an_unknown_job_is_not_found_and_changes_nothing(self):
        self.hand_out_a_job()
        self.assertEqual(self.relay.finish_job(self.CODE, 'jffffffff', ok=True, reason=None),
                         (False, None))
        self.assertEqual(self.held(), 'j8f3a2c1')

    def test_ack_with_no_job_held_is_not_found(self):
        self.online()
        self.assertEqual(self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=True, reason=None),
                         (False, None))

    def test_a_failed_ack_keeps_the_connectors_reason_in_the_report(self):
        self.hand_out_a_job()
        self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=False,
                              reason='Upload to printer failed: connection refused')
        report = self.relay.delivery_report(self.CODE, 'j8f3a2c1')
        self.assertEqual(report['error']['detail'],
                         'Upload to printer failed: connection refused')

    def test_pending_job_expires_after_three_minutes(self):
        self.online()
        self.claim()
        self.clock.advance(180)
        self.assertEqual(self.held(), 'j8f3a2c1')   # not yet
        self.clock.advance(1)
        self.assertIsNone(self.held())
        self.assertEqual(self.ended_code(), 'delivery.job_not_picked_up')

    def test_handed_out_job_expires_fifteen_minutes_after_the_hand_out(self):
        self.online()
        self.claim()
        self.clock.advance(170)                 # picked up late, just inside three minutes
        self.relay.store_status(self.CODE, IDLE)
        self.clock.advance(900)                 # fifteen minutes after the hand-out
        self.assertEqual(self.held(), 'j8f3a2c1')
        self.clock.advance(1)
        self.assertIsNone(self.held())
        self.assertEqual(self.ended_code(), 'delivery.job_not_confirmed')

    def test_an_ack_after_the_expiry_is_not_found(self):
        self.hand_out_a_job()
        self.clock.advance(901)
        self.assertEqual(self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=True, reason=None),
                         (False, None))

    def test_a_new_send_is_accepted_once_the_last_job_finished(self):
        self.hand_out_a_job()
        self.relay.finish_job(self.CODE, 'j8f3a2c1', ok=True, reason=None)
        ok, reason, _ = self.claim(job_id='jbbbbbbbb')
        self.assertTrue(ok, reason)


class TestAfterARestart(RelayTestCase):
    def test_a_connectors_request_recreates_the_record(self):
        """A new engine starts empty; the connector's next sync brings the printer back."""
        fresh = PrinterRelay(clock=self.clock)          # stands in for the new process
        self.assertEqual(fresh.printer_status(self.CODE), (None, None))
        fresh.note_connector(self.CODE)                    # what a valid token does
        fresh.store_status(self.CODE, running('sample_part-j8f3a2c1.gcode.3mf'))
        self.assertEqual(fresh.printer_status(self.CODE)[0]['state'], 'running')
        self.assertTrue(fresh.ping(self.CODE)['online'])


class TestPing(RelayTestCase):
    def test_ping_reports_flags_and_stores_nothing(self):
        """`penguincam-printer status` must not disturb the running service: a ping makes
        no record and moves no deadline."""
        fresh = PrinterRelay(clock=self.clock)
        self.assertEqual(fresh.ping(self.CODE), {'ok': True, 'waiting': True, 'online': False})
        self.assertEqual(fresh.counts()['records'], 0)

    def test_ping_for_an_unknown_code(self):
        self.assertEqual(self.relay.ping('ABCDEFGH'),
                         {'ok': True, 'waiting': True, 'online': False})

    def test_ping_once_heard_and_once_online(self):
        self.assertEqual(self.relay.ping(self.CODE),
                         {'ok': True, 'waiting': False, 'online': False})
        self.online()
        self.assertEqual(self.relay.ping(self.CODE),
                         {'ok': True, 'waiting': False, 'online': True})


class TestJobIds(unittest.TestCase):
    def test_job_id_is_j_plus_eight_hex_digits(self):
        for _ in range(200):
            self.assertRegex(relay_module.new_job_id(), r'^j[0-9a-f]{8}$')

    def test_job_ids_do_not_repeat(self):
        self.assertEqual(len({relay_module.new_job_id() for _ in range(500)}), 500)


class TestEveryEntryPointAppliesTheKey(RelayTestCase):
    """Everywhere a printer is named, the key is applied before use: another spelling of
    the same key works wherever the canonical one does, and a malformed one is refused
    rather than raising or keying a ghost record."""

    TYPED = '7k3m-q9xw'

    def test_note_connector_accepts_the_other_spelling_without_a_ghost_record(self):
        self.assertEqual(self.relay.note_connector(self.TYPED), self.CODE)
        self.assertEqual(self.relay.counts()['records'], 1)

    def test_store_status_finish_job_and_the_slot_accept_the_other_spelling(self):
        self.hand_out_a_job()
        self.relay.store_status(self.TYPED, IDLE)
        self.assertEqual(self.held(self.TYPED), 'j8f3a2c1')
        self.assertEqual(self.relay.finish_job(self.TYPED, 'j8f3a2c1', ok=True, reason=None),
                         (True, 6238))

    def test_ping_accepts_the_other_spelling(self):
        self.assertFalse(self.relay.ping(self.TYPED)['waiting'])

    def test_a_malformed_key_is_refused_everywhere_and_never_raises(self):
        for bad in (None, '', 'nope', 'OIL!', {'a': 1}):
            self.assertIsNone(self.relay.note_connector(bad), bad)
            self.assertIsNone(self.relay.store_status(bad, IDLE), bad)
            self.assertIsNone(self.relay.hand_out(bad), bad)
            self.assertEqual(self.relay.finish_job(bad, 'j8f3a2c1', ok=True, reason=None),
                             (False, None))
            ok, _, job = self.relay.claim_job(bad, job_id='jaaaaaaaa',
                                              download_path='/download/tok',
                                              filename='sample_part.gcode.3mf',
                                              group_number=6238)
            self.assertFalse(ok, bad)
            self.assertIsNone(job, bad)
            self.assertFalse(self.relay.ping(bad)['online'], bad)
        self.assertEqual(self.relay.counts()['records'], 1)      # no ghost record


class TestFreshnessIsOneRule(RelayTestCase):
    def test_ping_and_send_agree_on_a_fractional_boundary(self):
        """At 120.5 seconds one comparison once said online while a send refused as
        offline, because it truncated the age to whole seconds first."""
        self.online()
        self.clock.advance(120.5)
        self.assertFalse(self.relay.ping(self.CODE)['online'])
        ok, reason, _ = self.claim()
        self.assertFalse(ok)
        self.assertIn('offline', reason)

    def test_exactly_two_minutes_is_still_fresh_everywhere(self):
        self.online()
        self.clock.advance(120)
        self.assertTrue(self.relay.ping(self.CODE)['online'])
        ok, reason, _ = self.claim()
        self.assertTrue(ok, reason)


class TestReadsDoNotLeakTheStoredRecord(RelayTestCase):
    def test_mutating_the_returned_snapshot_does_not_change_the_record(self):
        self.online()
        snapshot, _at = self.relay.printer_status(self.CODE)
        snapshot['state'] = 'running'
        snapshot['printer']['name'] = 'somewhere else'
        again, _at = self.relay.printer_status(self.CODE)
        self.assertEqual(again['state'], 'idle')
        self.assertEqual(again['printer']['name'], 'Shop H2S')

    def test_mutating_a_returned_job_does_not_change_the_record(self):
        self.online()
        _, _, job = self.claim()
        job['state'] = 'handed_out'
        job['download_path'] = '/elsewhere'
        handed = self.relay.store_status(self.CODE, IDLE)
        self.assertEqual(handed['download_path'], '/download/tok')


class TestNoFlaskImport(unittest.TestCase):
    def test_the_relay_state_never_imports_flask(self):
        """relay.py stays importable and testable without an app."""
        with open(relay_module.__file__, encoding='utf-8') as handle:
            source = handle.read()
        for line in source.splitlines():
            self.assertIsNone(re.match(r'\s*(import|from)\s+flask\b', line, re.IGNORECASE),
                              line)


class TestStripJobSuffix(unittest.TestCase):
    """The connector uploads 'sample_part-<job id>.gcode.3mf' so the printer's own display
    names the job; a refusal names the file without that suffix."""

    def test_strips_the_job_id_the_connector_added(self):
        self.assertEqual(relay_module.strip_job_suffix('sample_part-j8f3a2c1.gcode.3mf'),
                         'sample_part.gcode.3mf')

    def test_strips_a_real_new_job_id(self):
        job_id = relay_module.new_job_id()
        self.assertEqual(relay_module.strip_job_suffix(f'sample_part-{job_id}.gcode.3mf'),
                         'sample_part.gcode.3mf')

    def test_leaves_any_other_name_alone(self):
        for name in ('sample_part.gcode.3mf',          # no suffix at all
                     'sample_part-j8f3a2.gcode.3mf',   # too short to be a job id
                     'sample_part-jzzzzzzz.gcode.3mf',  # not hex
                     'sample_part-j8f3a2c1.3mf',       # a different extension
                     'sample_part-j8f3a2c1.gcode.3mf.bak',  # not at the end
                     'holder v2.gcode.3mf',
                     ''):
            self.assertEqual(relay_module.strip_job_suffix(name), name)

    def test_a_non_string_passes_through(self):
        self.assertIsNone(relay_module.strip_job_suffix(None))


# -- the printer object's `state`: what the printer can do now (contracts/wizard-front-server.md,
# "`state` never `failed`") ------------------------------------------------------------------

#: 0500-0200-0003-000A, level 3, which stood all day on Sun 2026-12-06 on a printer that
#: printed normally; and a level 1 report.
LEVEL_3 = {'attr': 83886592, 'code': 196618}
LEVEL_1 = {'attr': 0x03000100, 'code': 0x00010001}


def _printer_report(main, **fields):
    return dict({'gcode_state': main, 'stg_cur': -1, 'print_error': 0, 'fail_reason': '0',
                 'hms': []}, **fields)


def _sync(bench, state, main, file='', **fields):
    snapshot = dict(SERVICE_IDLE, state=state, file=file, job_name=file,
                    printer=dict(SERVICE_IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=_printer_report(main, subtask_name=file, **fields),
                    printer_report_cut=False)
    assert bench.sync(snapshot).status_code == 200


@pytest.mark.parametrize('state, main, fields', [
    ('error', 'FAILED', {'fail_reason': '50348044'}),
    ('error', 'FAILED', {'print_error': 0x03004001}),
    ('error', 'FAILED', {}),
    ('finished', 'FINISH', {}),
    ('idle', 'IDLE', {'hms': [LEVEL_1]}),
])
def test_free_whatever_the_last_print_did(state, main, fields):
    """The relay never sends `failed`: with no print going the printer is free, whatever its
    main state and however its last print ended, and a send is taken."""
    bench = Bench().paired()
    _sync(bench, state, main, **fields)
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'
    bench.send()


def test_a_level_3_report_on_a_usable_printer_raises_nothing():
    bench = Bench().paired()
    for _ in range(3):
        _sync(bench, 'finished', 'FINISH', hms=[LEVEL_3])
        bench.clock.advance(60)
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['printer_notice']) == ('free', None)
    job = bench.printing()
    _sync(bench, 'running', 'RUNNING', file=f'Part-{job}.gcode.3mf', stg_cur=0, layer_num=4,
          hms=[LEVEL_3])
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'printing'
    assert printer['current']['printer_fault'] is None
    assert printer['printer_notice'] is None
