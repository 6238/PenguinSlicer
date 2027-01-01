"""Delivery jobs through the contract's Relay: progress reports from the send to the end of
the print, staleness, the start gate, cancellation, stop-following, the outcomes of a
print, the day without word, the job slot, what the relay keeps of what a connector sends, and
the delivery job's lines in the log.

The page's calls are the Relay's (as `ALEX`); the connector is played by plain requests to
`connector_app` (service_fakes.Bench); the clock is the bench's, moved by the test, and the
relay's round (`tick`) is run by the test where the relay's thread would run it."""

import dataclasses
import json

import pytest

from penguin_delivery_relay import RelaySettings, UnknownDelivery
from penguin_delivery_relay import deliveries as dl
from penguin_delivery_relay import errors
from penguin_delivery_relay import pause_warnings
from penguin_delivery_relay import printer_reading as pr
from penguin_delivery_relay import relay as relay_module
from penguin_delivery_relay.connector_app import MAX_REQUEST_BYTES

from relay_fakes import IDLE, running
from service_fakes import ALEX, ALEX_ELSEWHERE, CONNECTOR, GROUP, Bench, example, sliced_file

#: The engine's key of the shop's printer: its group and its connector.
#: The engine's key of the bench's printer: the group and the printer's id (the examples' id,
#: by the rule as built, which the bench's printer is added under).
PRINTER = (GROUP, 'p2179899153f1b1a3')

#: How long README-details.md says a final delivery job's report is kept (round 3, defect 5).
A_DAY = 24 * 60 * 60
JOB_FILE = 'sample_part.gcode.3mf'
#: The printer's main state as a connector that passes on the printer's report classes it.
MAIN_STATES = {'running': 'RUNNING', 'paused': 'PAUSE', 'finished': 'FINISH',
               'error': 'FAILED', 'idle': 'IDLE'}
#: A serial number whose first three characters name the H2S's fault table; the rest is
#: invented.
H2S_SERIAL = '0930000A0000001'
DATA = b'3mf-bytes'
#: Development mode, and every limit out of the way: these tests make many requests in
#: the same second of the fake clock. The limits have tests of their own
#: (test_relay_limits.py, test_relay_service.py).
SETTINGS = RelaySettings(status_per_minute=10 ** 6, progress_per_minute=10 ** 6,
                         changes_per_minute=10 ** 6, syncs_per_minute=10 ** 6,
                         connector_requests_per_minute=10 ** 6, end_settle_s=0.0)


def assert_progress_shape(report):
    """contracts/progress-report.md: the required fields, a contract state, a known stage."""
    for field, kind in (('job', str), ('state', str), ('elapsed_s', (int, float)),
                        ('sequence', int)):
        assert isinstance(report[field], kind), field
    assert report['state'] in {'queued', 'running', 'done', 'failed', 'cancelled'}
    assert report['stage'] in dl.STAGE_LABELS
    if 'fraction' in report:
        assert 0.0 <= report['fraction'] <= 1.0
    assert ('error' in report) == (report['state'] == 'failed')


def without_keeping(report):
    """A report without `sliced_file_kept`, whose seconds to go fall as time passes."""
    return {key: value for key, value in report.items() if key != 'sliced_file_kept'}


class Shop:
    """The contract's Relay with its group paired and its connector synced idle."""

    def __init__(self, settings=SETTINGS):
        self.bench = Bench(settings=settings).paired()
        # Each test says which connector it plays: `printing` and the plain snapshots are a
        # connector of the previous version, `reported` one of this version.
        self.bench.reports = False
        self.clock = self.bench.clock
        self.relay = self.bench.relay
        self.engine = self.relay.engine
        self.sent = 0

    # the connector's side
    def sync(self, snapshot, progress=None):
        resp = self.bench.sync(snapshot, progress)
        assert resp.status_code == 200, resp.get_json()
        return resp.get_json()['job']

    def ack(self, job_id, ok, **fields):
        return self.bench.ack(job_id, ok=ok, **fields)

    def start(self, job_id, instance='connector-1'):
        return self.bench.client.post(f'/printer/connector/jobs/{job_id}/start',
                                      json={'instance': instance},
                                      headers=self.bench.headers())

    # the page's side
    def send_answer(self):
        self.sent += 1
        sliced = sliced_file(f'{self.sent:08x}', name=JOB_FILE, data=DATA)
        self.bench.files.add(sliced, DATA)
        return self.relay.send(ALEX, sliced)

    def send(self):
        answer = self.send_answer()
        assert answer.status == 202, answer.body
        return answer.body['delivery']['id']

    def report(self, job_id):
        answer = self.relay.delivery(ALEX, job_id)
        assert answer.status == 200, answer.body
        report = answer.body['progress']
        assert_progress_shape(report)
        return report

    def cancel(self, job_id):
        return self.relay.cancel(ALEX, job_id)

    def stop(self, job_id):
        return self.relay.stop_following(ALEX, job_id)

    def printer(self):
        return self.relay.printer(ALEX).body['printer']

    def printing(self, job_id, **fields):
        """The H2S's snapshot of our job, as the connector maps it."""
        snapshot = running(f'sample_part-{job_id}', percent=fields.pop('percent', 42))
        snapshot.update(job_name=f'sample_part-{job_id}', stage='printing',
                        stage_label='Printing', stage_code=0)
        snapshot.update(fields)
        return snapshot

    def reported(self, job_id=None, *, state='running', file=None, **report):
        """The snapshot of a connector that passes on the printer's report (one that lists
        `fault_codes`): its state from the printer's main state alone, its figures as
        numbers, and the printer's `print` object as merged, with `report`'s keys over an
        ordinary print of our job (or of `file`, a print not sent from here)."""
        name = f'sample_part-{job_id}' if job_id else file
        printer_report = {'gcode_state': MAIN_STATES[state], 'subtask_name': name,
                          'stg_cur': 0, 'print_error': 0, 'hms': []}
        printer_report.update(report)
        return dict(IDLE, state=state, file=name or '', job_name=name or '',
                    percent=printer_report.get('mc_percent'),
                    layer=printer_report.get('layer_num'),
                    layers=printer_report.get('total_layer_num'),
                    remaining_min=printer_report.get('mc_remaining_time'),
                    printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=printer_report, printer_report_cut=False)

    def to_the_start(self, before):
        """A delivery job sent, collected, uploaded and its start allowed, the printer's
        report showing `before` (the previous print's, left over) at the start; acknowledged
        started. Returns its id."""
        job_id = self.send()
        self.sync(IDLE)
        self.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 50,
                         'bytes_total': 100})
        assert self.start(job_id).get_json() == {'start': True, 'outcome': 'start'}
        self.sync(before, {'id': job_id, 'stage': 'starting', 'start_sent': True})
        assert self.ack(job_id, True).status_code == 200
        return job_id

    def through_to_printing(self):
        job_id = self.send()
        self.sync(IDLE)
        self.sync(IDLE, {'id': job_id, 'stage': 'downloading'})
        self.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 50,
                         'bytes_total': 100})
        assert self.start(job_id).get_json() == {'start': True, 'outcome': 'start'}
        assert self.ack(job_id, True).status_code == 200
        return job_id

    def lines(self):
        """Every line of the relay's, as text, for the checks of their length."""
        return [json.dumps(fields, default=str) for _component, _event, fields
                in self.bench.log]


@pytest.fixture
def shop():
    return Shop()


# --- progress through a whole delivery job ----------------------------------------------

class TestProgress:
    def test_a_whole_delivery_job_reports_every_stage_in_order(self, shop):
        job_id = shop.send()
        seen = [shop.report(job_id)]
        assert (seen[0]['state'], seen[0]['stage']) == ('queued', 'waiting_for_connector')
        shop.clock.advance(2)
        shop.sync(IDLE)
        shop.sync(IDLE, {'id': job_id, 'stage': 'downloading'})
        seen.append(shop.report(job_id))
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 25,
                         'bytes_total': 100})
        seen.append(shop.report(job_id))
        shop.start(job_id)
        seen.append(shop.report(job_id))
        shop.ack(job_id, True)
        shop.sync(shop.reported(job_id, mc_percent=0, stg_cur=2, layer_num=0,
                                total_layer_num=50, mc_remaining_time=17))
        seen.append(shop.report(job_id))
        shop.sync(shop.reported(job_id, mc_percent=60, layer_num=30, total_layer_num=50,
                                mc_remaining_time=7))
        seen.append(shop.report(job_id))
        shop.sync(shop.reported(job_id, state='finished', mc_percent=100))
        seen.append(shop.report(job_id))
        assert [(r['state'], r['stage']) for r in seen] == [
            ('queued', 'waiting_for_connector'), ('running', 'downloading'),
            ('running', 'uploading'), ('running', 'starting'), ('running', 'preparing'),
            ('running', 'printing'), ('done', 'printing')]
        assert seen[4]['fraction'] == pytest.approx(0.10)
        assert seen[2]['bytes_sent'] == 25 and seen[2]['bytes_total'] == 100
        assert seen[2]['fraction'] == pytest.approx(0.035)
        assert seen[4]['printer_stage'] == 'heating_bed'
        assert seen[4]['printer_stage_label'] == 'Heating the bed'
        assert (seen[5]['percent'], seen[5]['layer'], seen[5]['total_layers'],
                seen[5]['remaining_min']) == (60, 30, 50, 7)
        assert seen[5]['fraction'] == pytest.approx(0.64)
        assert seen[5]['expected_s'] == pytest.approx(seen[5]['elapsed_s'] + 420)
        assert seen[6]['fraction'] == 1.0
        sequences = [r['sequence'] for r in seen]
        assert sequences == sorted(set(sequences))
        assert seen[1]['elapsed_s'] == 0.0      # running starts at the hand-out

    def test_a_sync_from_before_the_gate_arriving_after_it_never_takes_the_stage_back(
            self, shop):
        """The connector's main loop copies its job's progress (`uploading`) into a sync while
        its job thread asks the start gate; the two requests race through the front server,
        and the gate's yes may be taken first (seen in the joined printer walk, Wed
        2026-12-16: the card Sending, Starting, Sending, Preparing). From the gate on, a stage
        before it is never taken again: the gate is passed once, and the stream never goes
        back to Sending."""
        job_id = shop.send()
        streamed = []
        shop.relay.subscribe(ALEX, job_id, lambda report: streamed.append(report))
        shop.sync(IDLE)
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 100,
                         'bytes_total': 100})
        assert shop.start(job_id).get_json() == {'start': True, 'outcome': 'start'}
        # the late sync, its progress copied before the connector said `starting`
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 100,
                         'bytes_total': 100})
        shop.sync(IDLE, {'id': job_id, 'stage': 'waiting_for_printer'})
        report = shop.report(job_id)
        assert (report['state'], report['stage']) == ('running', 'starting')
        assert 'bytes_sent' not in report
        shop.sync(IDLE, {'id': job_id, 'stage': 'starting', 'start_sent': True})
        shop.ack(job_id, True)
        stages = [r['stage'] for r in streamed if r is not None]
        after = stages[stages.index('starting'):]
        order = ['starting', 'preparing']
        assert set(after) <= set(order) and after == sorted(after, key=order.index), stages

    def test_a_relay_that_did_not_give_the_start_takes_the_connectors_starting(self, shop):
        """The yes may have come from another relay (a deploy): the connector's `starting`
        and `start_not_shown` show the start was allowed somewhere, so a relay with no yes of
        its own takes them."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 100,
                         'bytes_total': 100})
        shop.sync(IDLE, {'id': job_id, 'stage': 'starting', 'start_sent': True})
        assert shop.report(job_id)['stage'] == 'starting'
        shop.sync(IDLE, {'id': job_id, 'stage': 'start_not_shown', 'start_sent': True,
                         'waited_s': 61})
        assert shop.report(job_id)['stage'] == 'start_not_shown'

    def test_a_repeated_identical_sync_is_not_a_new_report(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id))
        first = shop.report(job_id)['sequence']
        shop.sync(shop.printing(job_id))
        assert shop.report(job_id)['sequence'] == first

    def test_the_senders_own_list_carries_the_latest_report(self, shop):
        job_id = shop.send()
        live = shop.relay.mine(ALEX).body['live']
        assert live['id'] == job_id
        assert live['progress']['state'] == 'queued'

    def test_a_delivery_job_of_another_group_is_unknown(self, shop):
        job_id = shop.send()
        for call in (shop.relay.delivery, shop.relay.cancel, shop.relay.stop_following):
            with pytest.raises(UnknownDelivery):
                call(ALEX_ELSEWHERE, job_id)
        with pytest.raises(UnknownDelivery):
            shop.relay.subscribe(ALEX_ELSEWHERE, job_id, lambda report: None)

    def test_a_connector_progress_report_for_an_unknown_stage_or_job_is_ignored(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        before = shop.report(job_id)
        shop.sync(IDLE, {'id': job_id, 'stage': 'printing'})    # the relay's to decide
        shop.sync(IDLE, {'id': job_id, 'stage': 'melting'})
        shop.sync(IDLE, {'id': 'jffffffff', 'stage': 'downloading'})
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 'x',
                         'bytes_total': 0})
        after = shop.report(job_id)
        assert after['stage'] == 'uploading' and 'fraction' not in after
        assert before['stage'] == 'waiting_for_connector'


class TestStaleness:
    def test_a_quiet_connector_marks_the_report_stale_with_its_age_and_clears_on_return(
            self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=10))
        fresh = shop.report(job_id)
        assert 'stale' not in fresh
        shop.clock.advance(dl.STALE_AFTER_SECONDS + 5)
        stale = shop.report(job_id)
        assert stale['stale'] is True and stale['stale_age_s'] == dl.STALE_AFTER_SECONDS + 5
        assert stale['sequence'] == fresh['sequence'] + 1     # a new report says so
        assert stale['percent'] == 10                         # the old figure, marked old
        shop.clock.advance(10)
        assert shop.report(job_id)['stale_age_s'] == dl.STALE_AFTER_SECONDS + 15
        shop.sync(shop.printing(job_id, percent=11))
        back = shop.report(job_id)
        assert 'stale' not in back and back['percent'] == 11

    def test_the_connectors_silence_before_a_print_is_stale_is_the_setting_stale_after_s(self):
        assert RelaySettings().stale_after_s == dl.STALE_AFTER_SECONDS == 40
        shop = Shop(dataclasses.replace(SETTINGS, stale_after_s=2))
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=10))
        shop.clock.advance(2)
        assert 'stale' not in shop.report(job_id)
        shop.clock.advance(1)
        stale = shop.report(job_id)
        assert stale['stale'] is True and stale['stale_age_s'] == 3

    def test_a_printer_whose_report_stopped_changing_marks_the_print_stale(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, report_age_s=dl.PRINTER_QUIET_SECONDS + 1))
        report = shop.report(job_id)
        assert report['stale'] is True
        assert report['stale_age_s'] == dl.PRINTER_QUIET_SECONDS + 1

    def test_an_unreachable_printer_during_a_print_does_not_fail_it(self, shop):
        """Seems down, then recovers: the print goes on."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        for _ in range(10):
            shop.clock.advance(60)
            shop.sync(dict(IDLE, state='unreachable'))
        assert shop.report(job_id)['state'] == 'running'
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_print_nothing_is_heard_about_stays_running_and_stale_for_a_day(self, shop):
        """Silence is not an end: for a day with no word the job is running and stale,
        then the printer's report of the finished print makes it done."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        for _ in range(23):
            shop.clock.advance(3600)
            shop.relay.tick()
            report = shop.report(job_id)
            assert (report['state'], report['stale']) == ('running', True)
        assert report['stale_age_s'] == 23 * 3600
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_day_with_no_fresh_word_past_the_gate_ends_with_the_outcome_unknown(
            self, shop):
        """Defect 3: a day of continuous staleness past the start gate ends the job, saying
        the outcome is not known, never that the print failed. The job slot is free
        afterwards."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        shop.clock.advance(dl.OUTCOME_UNKNOWN_AFTER_SECONDS - 1)
        assert shop.report(job_id)['state'] == 'running'
        shop.clock.advance(1)
        report = shop.report(job_id)
        assert report['state'] == 'failed'
        error = report['error']
        assert error['code'] == 'delivery.outcome_unknown'
        assert error['message'] == (
            'Contact with the printer was lost after this print was handed over to be '
            'started, so PenguinSlicer cannot tell whether it is printing, has '
            'finished or never started.')
        assert 'fail' not in error['message']
        assert error['retryable'] is False
        assert 'the relay stopped following it after 24 h' in error['detail']
        # The finished print reported later changes nothing: no report after a final one.
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert without_keeping(shop.report(job_id)) == without_keeping(report)
        assert shop.printer()['current'] is None

    @pytest.mark.parametrize('every', [1, 5, 7, 15, 30, 60, 600, 3600])
    @pytest.mark.parametrize('silent_from', ['after_the_gate', 'mid_print'])
    def test_polling_only_the_delivery_job_across_the_day_sees_the_outcome_unknown(
            self, every, silent_from):
        """Round 3, defect 5: nothing touches the printer's record, so it expires around the
        same moment as the 24-hour rule; whichever comes first, a page asking only for the
        delivery job, at any interval, with the relay's round every five seconds, sees it
        end with `delivery.outcome_unknown`, and goes on seeing it for a day."""
        shop = Shop()
        if silent_from == 'after_the_gate':
            job_id = shop.send()
            shop.sync(IDLE)
            assert shop.start(job_id).get_json()['outcome'] == 'start'
        else:
            job_id = shop.through_to_printing()
            shop.sync(shop.printing(job_id, percent=30))
        window = max(600, 2 * every)
        shop.clock.advance(dl.OUTCOME_UNKNOWN_AFTER_SECONDS - window)
        shop.relay.tick()
        assert shop.report(job_id)['state'] == 'running'
        seen = []
        for _ in range(int((window + 3 * relay_module.SWEEP_EVERY_SECONDS) // every) + 2):
            left = every                               # the relay's round every 5 s
            while left > 0:
                step = min(left, SETTINGS.tick_s)
                shop.clock.advance(step)
                shop.relay.tick()
                left -= step
            seen.append(shop.report(job_id)['state'])
            if seen[-1] != 'running':
                break
        report = shop.report(job_id)
        assert (report['state'], report['error']['code']) == ('failed',
                                                              'delivery.outcome_unknown')
        # The stated time, a day, not whatever the constant says.
        shop.clock.advance(A_DAY - 60)
        shop.relay.tick()
        assert without_keeping(shop.report(job_id)) == without_keeping(report)  # a day ...
        shop.clock.advance(120)
        shop.relay.tick()
        with pytest.raises(UnknownDelivery):                                   # ... then gone
            shop.relay.delivery(ALEX, job_id)

    def test_every_final_state_is_kept_a_day_for_a_slow_poller(self, shop):
        """Round 3, defect 5, for every other final state."""
        done = shop.through_to_printing()
        shop.sync(dict(shop.printing(done, percent=100), state='finished'))
        cancelled = shop.send()
        assert shop.cancel(cancelled).status == 200
        failed = shop.send()
        shop.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
        shop.relay.tick()
        expected = {done: 'done', cancelled: 'cancelled', failed: 'failed'}
        assert {job: shop.report(job)['state'] for job in expected} == expected
        shop.clock.advance(A_DAY - relay_module.JOB_PENDING_TIMEOUT_SECONDS - 120)
        shop.relay.tick()
        assert {job: shop.report(job)['state'] for job in expected} == expected

    def test_a_followed_print_under_an_unrecognised_state_is_stale_and_can_be_given_up(
            self, shop):
        """Round 3, defect 1: a main state the connector does not know never ends or vanishes
        a print, and counts as stale so the caller is never locked in."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        unknown = dict(IDLE, state='unrecognised', unrecognised="gcode_state 'SLICING'",
                       report_age_s=0)
        for _ in range(5):
            shop.clock.advance(60)
            shop.sync(unknown)
        report = shop.report(job_id)
        assert (report['state'], report['stage'], report['stale']) == ('running', 'printing',
                                                                       True)
        assert report['percent'] == 30                        # the last figures, kept
        assert report['unrecognised'] == "gcode_state 'SLICING'"
        answer = shop.stop(job_id)
        assert answer.status == 200
        assert answer.body['progress']['error']['code'] == 'delivery.outcome_unknown'

    def test_a_followed_print_whose_printer_goes_idle_with_an_odd_stage_vanishes(self, shop):
        """Round 3, defect 1: IDLE with stage -1 and our file still named is no print, so
        the delivery job does not stay `printing` for ever."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        idle = dict(IDLE, file=f'sample_part-{job_id}', job_name=f'sample_part-{job_id}',
                    stage_code=-1, stage='stage_-1', unrecognised="stg_cur '-1'",
                    report_age_s=0)
        for _ in range(int(dl.PRINT_VANISH_SECONDS // 5) + 2):
            shop.clock.advance(5)
            shop.sync(idle)
        assert shop.report(job_id)['error']['code'] == 'delivery.print_vanished'

    def test_the_day_counts_only_continuous_staleness(self, shop):
        """Fresh word in between starts the day again."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        shop.clock.advance(dl.OUTCOME_UNKNOWN_AFTER_SECONDS - 60)
        shop.sync(shop.printing(job_id, percent=31))           # word again
        shop.report(job_id)
        shop.clock.advance(dl.OUTCOME_UNKNOWN_AFTER_SECONDS - 60)
        report = shop.report(job_id)
        assert (report['state'], report['stale']) == ('running', True)

    def test_a_day_of_staleness_ends_the_job_even_when_nobody_asks(self, shop):
        """The relay's round applies the day to a job nobody reads, before its printer's
        record goes, and a late caller still gets the report."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30))
        shop.clock.advance(dl.OUTCOME_UNKNOWN_AFTER_SECONDS + 3600)
        shop.relay.tick()
        assert shop.engine.counts()['records'] == 0          # the record went too
        report = shop.report(job_id)
        assert (report['state'], report['error']['code']) == ('failed',
                                                              'delivery.outcome_unknown')

    def test_before_the_gate_a_day_of_staleness_is_left_to_the_job_slot_deadlines(
            self, shop):
        job_id = shop.send()
        shop.sync(IDLE)                                     # handed out, never asked to start
        shop.clock.advance(relay_module.JOB_HANDED_OUT_TIMEOUT_SECONDS + 1)
        assert shop.report(job_id)['error']['code'] == 'delivery.job_not_confirmed'

    def test_an_unreachable_printer_during_a_print_is_stale_at_once_with_its_true_age(
            self, shop):
        """Old figures are never shown as fresh: the first sync that finds the printer
        unreachable marks the report stale, aged from the printer's last document."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30, remaining_min=17))
        shop.clock.advance(5)
        shop.sync(dict(IDLE, state='unreachable', report_age_s=5))
        report = shop.report(job_id)
        assert report['stale'] is True and report['stale_age_s'] == 5
        assert (report['state'], report['percent']) == ('running', 30)
        shop.sync(shop.printing(job_id, percent=31, report_age_s=0))
        assert 'stale' not in shop.report(job_id)

    def test_a_printer_that_cannot_be_reached_after_the_start_marks_the_start_stale(
            self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(dict(IDLE, state='unreachable', report_age_s=12),
                  {'id': job_id, 'stage': 'starting'})
        report = shop.report(job_id)
        assert (report['stage'], report['stale'], report['stale_age_s']) == \
            ('starting', True, 12)

    def test_the_connectors_word_without_the_printers_keeps_the_marker_steady(self, shop):
        """Each sync from a connector that cannot reach the printer is not a new report."""
        job_id = shop.through_to_printing()
        shop.sync(dict(IDLE, state='unreachable'))
        first = shop.report(job_id)
        for _ in range(5):
            shop.clock.advance(5)
            shop.sync(dict(IDLE, state='unreachable'))
        assert shop.report(job_id)['sequence'] == first['sequence']


class TestTheEndingRule:
    """`deliveries.ending`, the one rule for how a print the relay followed ended: one test
    for each row of the plan's T10.2."""

    STOP = pr.Fault('0300400C', 'print_error', '0300-400C', 'The task was canceled.')
    PLATE = pr.Fault('05008061', 'print_error', '0500-8061', 'No print plate detected.')
    HEALTH = pr.Fault('0300010000040001', 'health', '0300-0100-0004-0001', None, 4)

    @pytest.mark.parametrize('fault', [None, PLATE, STOP])
    @pytest.mark.parametrize('was_waiting', [False, True])
    def test_finished_is_done_whatever_stands(self, fault, was_waiting):
        assert dl.ending(True, fault, was_waiting) == dl.Ending(dl.DONE)

    @pytest.mark.parametrize('was_waiting', [False, True])
    def test_a_cancelling_code_is_stopped_at_the_printer_with_no_fault(self, was_waiting):
        assert dl.ending(False, self.STOP, was_waiting) == dl.Ending(
            dl.CANCELLED, stopped_by={'kind': 'printer'})

    def test_a_cancelling_code_as_a_health_reports_key_is_no_stop(self):
        health = pr.Fault('0300400C00000000', 'health', 'x', None, 0)
        assert dl.ending(False, health, False).state == dl.FAILED

    @pytest.mark.parametrize('fault', [PLATE, HEALTH])
    def test_an_end_while_waiting_with_a_fault_and_no_stop_ended_while_waiting(self, fault):
        assert dl.ending(False, fault, True) == dl.Ending(
            dl.FAILED, code='delivery.print_ended_while_waiting', fault=fault)

    @pytest.mark.parametrize('fault, was_waiting', [(None, False), (None, True),
                                                    (PLATE, False), (HEALTH, False)])
    def test_any_other_bad_ending_is_the_print_failed(self, fault, was_waiting):
        assert dl.ending(False, fault, was_waiting) == dl.Ending(
            dl.FAILED, code='delivery.print_failed', fault=fault)

    def test_a_print_stop_given_is_stopped_by_its_user_unless_it_finished(self):
        by = {'kind': 'user', 'user_key': 'k', 'name': 'Sam Rivera'}
        assert dl.ending(False, self.PLATE, True, print_stop=by) == dl.Ending(
            dl.CANCELLED, stopped_by=by)
        assert dl.ending(True, None, False, print_stop=by) == dl.Ending(dl.DONE)


class TestPrintOutcomes:
    def test_an_error_code_that_ends_the_print_fails_it_with_the_printers_fault(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='error', print_error=0x07008011,
                                mc_percent=40))
        report = shop.report(job_id)
        assert report['state'] == 'failed'
        assert report['error']['code'] == 'delivery.print_failed'
        assert report['error']['message'] == 'The print failed.'
        assert '0700-8011' in report['error']['detail']
        assert report['printer_fault']['code'] == '0700-8011'
        assert report['printer_fault']['kind'] == 'print_error'

    def test_an_unknown_error_code_is_still_a_truthful_report_with_the_code_kept(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, state='error', error='HMS_9999_0000_0001_0001'))
        report = shop.report(job_id)
        assert report['error']['message'] == 'The print failed.'
        assert '9999-0000-0001-0001' in report['error']['detail']
        assert report['printer_fault'] == {'code': '9999-0000-0001-0001', 'message': None,
                                           'kind': 'health'}

    @pytest.mark.parametrize('stop', [0x0300400C, 0x0500400E])
    def test_a_stop_at_the_printer_is_reported_as_stopped(self, shop, stop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='error', print_error=stop))
        report = shop.report(job_id)
        assert (report['state'], report['stopped_by'], report['printer_fault']) == (
            'cancelled', {'kind': 'printer'}, None)
        assert 'error' not in report

    def test_a_previous_connectors_stop_code_is_reported_as_stopped(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, state='error', error='PRINT_ERROR_0300400C'))
        report = shop.report(job_id)
        assert (report['state'], report['stopped_by']) == ('cancelled', {'kind': 'printer'})

    def test_a_previous_connectors_end_after_a_pause_with_a_fault_ended_while_waiting(
            self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, state='paused', error='PRINT_ERROR_05008061'))
        shop.sync(shop.printing(job_id, state='error', error='PRINT_ERROR_05008061'))
        report = shop.report(job_id)
        assert report['error']['code'] == 'delivery.print_ended_while_waiting'
        assert report['printer_fault'] == {'code': '0500-8061', 'message': None,
                                           'kind': 'print_error'}

    def test_an_error_that_clears_is_not_a_failure_until_it_ends_the_print(self, shop):
        """An HMS entry that does not stop the print leaves the state running."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, error='HMS_0300_0100_0004_0001', percent=20))
        shop.sync(shop.printing(job_id, error=None, percent=21))
        assert shop.report(job_id)['state'] == 'running'

    def test_a_pause_and_resume_at_the_printer_keeps_the_job_running(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='paused', stg_cur=16))
        paused = shop.report(job_id)
        assert (paused['state'], paused['stage'], paused['printer_stage']) == (
            'running', 'waiting_for_person', 'paused_by_user')
        shop.sync(shop.reported(job_id))
        assert shop.report(job_id)['printer_stage'] == 'printing'

    def test_percent_going_backwards_is_reported_as_the_printer_said(self, shop):
        """Never invented: a backwards or jumping figure is passed on, not smoothed."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=50))
        shop.sync(shop.printing(job_id, percent=20))
        assert shop.report(job_id)['percent'] == 20
        shop.sync(shop.printing(job_id, percent=95))
        assert shop.report(job_id)['percent'] == 95

    def test_fields_missing_from_the_snapshot_are_left_out_not_invented(self, shop):
        job_id = shop.through_to_printing()
        shop.sync({'state': 'running', 'job_name': f'sample_part-{job_id}'})
        report = shop.report(job_id)
        assert report['state'] == 'running'
        for field in ('percent', 'layer', 'total_layers', 'remaining_min', 'fraction'):
            assert field not in report

    def test_a_print_the_printer_stops_naming_vanishes_after_the_grace(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id))
        shop.sync(IDLE)                                        # a flicker: not yet
        shop.clock.advance(dl.PRINT_VANISH_SECONDS - 1)
        shop.sync(IDLE)
        assert shop.report(job_id)['state'] == 'running'
        shop.clock.advance(1)
        shop.sync(IDLE)
        report = shop.report(job_id)
        assert report['state'] == 'failed'
        assert report['error']['code'] == 'delivery.print_vanished'

    def test_a_print_the_printer_stops_showing_is_stale_at_once_aged_from_its_last_showing(
            self, shop):
        """Old figures are never shown as fresh (the final review's finding 4 on the
        wizard): while the printer's own reports no longer show a print they showed, the
        report keeps its last figures marked stale, aged from the last report that showed
        it, until the print shows again or the two minutes end it."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=30, remaining_min=17))
        shop.clock.advance(5)
        shop.sync(IDLE)
        report = shop.report(job_id)
        assert (report['state'], report['stage'], report['percent']) == ('running',
                                                                         'printing', 30)
        assert report['stale'] is True and report['stale_age_s'] == 5
        shop.clock.advance(30)
        shop.sync(IDLE)
        assert shop.report(job_id)['stale_age_s'] == 35
        assert shop.printer()['current']['stale'] is True
        shop.sync(shop.printing(job_id, percent=31))           # shown again: fresh
        assert 'stale' not in shop.report(job_id)
        assert shop.printer()['current']['stale'] is False

    def test_a_started_print_not_yet_seen_is_not_called_stale_by_the_printers_idle(
            self, shop):
        """A print started (the connector's acknowledgement) that this process has never seen
        under way has no figures of the printer's to call old: the printer's reports that
        do not show it yet leave it fresh until the vanish rule decides."""
        job_id = shop.through_to_printing()
        shop.sync(IDLE)
        report = shop.report(job_id)
        assert (report['state'], 'stale' in report) == ('running', False)

    def test_a_flicker_shorter_than_the_grace_keeps_the_print(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(IDLE)
        shop.clock.advance(dl.PRINT_VANISH_SECONDS - 1)
        shop.sync(shop.printing(job_id))
        shop.clock.advance(dl.PRINT_VANISH_SECONDS)
        shop.sync(shop.printing(job_id))
        assert shop.report(job_id)['state'] == 'running'

    def test_no_report_after_a_final_state(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(dict(shop.printing(job_id), state='finished'))
        done = shop.report(job_id)
        shop.sync(shop.printing(job_id, state='error', error='PRINT_ERROR_07008011'))
        shop.clock.advance(6 * 3600)
        assert without_keeping(shop.report(job_id)) == without_keeping(done)

    def test_a_printer_idle_but_still_naming_the_file_ends_the_job_as_vanished(self, shop):
        """The printer went back to idle without a finish or an error: after the grace,
        the job ends with an error report instead of showing the print forever."""
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=40))
        idle_naming_ours = dict(shop.printing(job_id, percent=40), state='idle')
        shop.sync(idle_naming_ours)
        shop.clock.advance(dl.PRINT_VANISH_SECONDS)
        shop.sync(idle_naming_ours)
        report = shop.report(job_id)
        assert report['state'] == 'failed'
        assert report['error']['code'] == 'delivery.print_vanished'
        assert report['error']['message'] == (
            'The printer stopped reporting this print without saying it finished.')
        assert "'idle'" in report['error']['detail']

    @pytest.mark.parametrize('between', [
        pytest.param([], id='at_once'),
        pytest.param([dict(state='idle')], id='idle_between'),
    ])
    def test_a_finish_with_no_file_named_ends_a_print_seen_going(self, shop, between):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, mc_percent=26))
        for report in between:
            shop.sync(shop.reported(**report))
        shop.sync(shop.reported(state='finished', mc_percent=100))
        assert shop.report(job_id)['state'] == 'done'

    @pytest.mark.parametrize('reports', [
        pytest.param([dict(state='finished', file='other', mc_percent=100)], id='another_file'),
        pytest.param([dict(file='other', mc_percent=3), dict(state='finished', mc_percent=100)],
                     id='another_print_between'),
        pytest.param([dict(mc_percent=3), dict(state='finished', mc_percent=100)],
                     id='a_print_with_no_name_between'),
        pytest.param([dict(state='finished', mc_percent=26)], id='not_whole'),
        pytest.param([dict(state='error', mc_percent=26)], id='failed'),
    ])
    def test_no_other_report_without_our_name_is_our_finish(self, shop, reports):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, mc_percent=26))
        for report in reports:
            shop.sync(shop.reported(**report))
        assert shop.report(job_id)['state'] == 'running'
        shop.clock.advance(dl.PRINT_VANISH_SECONDS)
        shop.sync(shop.reported(**reports[-1]))
        assert shop.report(job_id)['error']['code'] == 'delivery.print_vanished'

    def test_a_finish_with_no_file_named_there_before_our_print_was_seen_is_not_ours(self, shop):
        """The previous print's, left over: also in a report older than the acknowledgement."""
        left_over = shop.reported(state='finished', mc_percent=100)
        job_id = shop.to_the_start(left_over)
        shop.sync(left_over)
        assert shop.report(job_id)['state'] == 'running'
        shop.sync(shop.reported(job_id, mc_percent=1))
        assert shop.report(job_id)['state'] == 'running'

    def test_a_huge_detail_from_the_connector_is_cut_everywhere_it_travels(self, shop):
        """Nothing proportional to a sliced file's size reaches a report, the printer
        object or a log line, whatever the connector sends."""
        job_id = shop.send()
        shop.sync(IDLE)
        huge = 'x' * 15_000              # three of them stay under the body limit
        assert shop.ack(job_id, False, code='delivery.upload_failed', error=huge,
                        detail=huge, fields={'name': huge, 'seconds': 60, 'junk': huge}
                        ).status_code == 200
        report = shop.report(job_id)
        assert len(report['error']['detail']) <= 2000
        assert report['error']['detail'].endswith('more characters cut]')
        assert len(json.dumps(shop.printer())) < 10_000
        assert len(json.dumps(report)) < 10_000
        assert max(len(line) for line in shop.lines()) < 10_000

    def test_a_connector_failure_code_becomes_the_error_report(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.ack(job_id, False, code='delivery.upload_failed',
                 error='the printer has 10 of 99 bytes', detail='426 Failure reading')
        report = shop.report(job_id)
        assert report['state'] == 'failed'
        assert report['error']['code'] == 'delivery.upload_failed'
        assert report['error']['detail'] == '426 Failure reading'
        last = shop.printer()['last_print']
        assert (last['ended'], last['error']) == ('failed', report['error'])


# --- the start gate and cancellation -------------------------------------------------------

class TestStartGateAndCancel:
    def test_the_start_is_granted_to_one_connector_process_only(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.start(job_id, 'connector-1').get_json()['outcome'] == 'start'
        assert shop.start(job_id, 'connector-1').get_json()['outcome'] == 'start'  # repeated
        assert shop.start(job_id, 'connector-2').get_json() == {'start': False,
                                                             'outcome': 'refused'}
        assert shop.sync(IDLE)['start_granted'] is True

    def test_the_gate_for_a_job_the_relay_does_not_hold_is_404(self, shop):
        assert shop.start('jffffffff').status_code == 404

    @pytest.mark.parametrize('body', [{}, {'instance': ''}, {'instance': '   '},
                                      {'instance': None}, {'instance': 7}])
    def test_a_start_that_names_no_connector_process_is_refused_and_grants_nothing(
            self, shop, body):
        """Round 3, defect 7: a start nobody could hold to the at-most-once rule."""
        job_id = shop.send()
        shop.sync(IDLE)
        for _ in range(2):
            resp = shop.bench.client.post(f'/printer/connector/jobs/{job_id}/start', json=body,
                                          headers=shop.bench.headers())
            assert resp.status_code == 400
            report = resp.get_json()['error_report']
            assert report['code'] == 'delivery.start_without_instance'
            assert report['retryable'] is False
        assert shop.sync(IDLE)['start_granted'] is False
        # A connector that names itself is granted the start, once.
        assert shop.start(job_id, 'connector-1').get_json()['outcome'] == 'start'
        assert shop.start(job_id, 'connector-2').get_json()['outcome'] == 'refused'

    def test_a_job_past_the_gate_whose_printer_record_went_ends_with_the_outcome_unknown(
            self, shop):
        """Round 3, defect 5. In practice the 24-hour rule ends such a job first (fresh
        word touches the record); should the record go anyway, the job still ends."""
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.start(job_id).get_json()['outcome'] == 'start'
        del shop.engine._records[PRINTER]                    # the record went, by any route
        shop.clock.advance(relay_module.SWEEP_EVERY_SECONDS + 1)
        shop.relay.tick()
        report = shop.report(job_id)
        assert (report['state'], report['error']['code']) == ('failed',
                                                              'delivery.outcome_unknown')
        assert 'record expired' in report['error']['detail']

    def test_a_job_whose_starts_named_no_process_ends_at_the_deadline_as_never_started(
            self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.engine.grant_start(PRINTER, job_id, '') == 'no_instance'
        shop.clock.advance(relay_module.JOB_HANDED_OUT_TIMEOUT_SECONDS + 1)
        report = shop.report(job_id)
        assert report['error']['code'] == 'delivery.job_not_confirmed'
        assert report['error']['retryable'] is True

    def test_a_queued_job_is_cancelled_at_once_and_never_handed_out(self, shop):
        job_id = shop.send()
        answer = shop.cancel(job_id)
        assert answer.status == 200
        assert answer.body['progress']['state'] == 'cancelled'
        assert shop.sync(IDLE) is None
        assert shop.printer()['last_print']['ended'] == 'cancelled'

    def test_a_handed_out_job_is_cancelled_on_the_connectors_next_sync(self, shop):
        job_id = shop.send()
        shop.sync(IDLE, None)
        shop.sync(IDLE, {'id': job_id, 'stage': 'uploading', 'bytes_sent': 1,
                         'bytes_total': 9})
        answer = shop.cancel(job_id)
        assert answer.status == 202                         # cancelling
        report = shop.report(job_id)
        assert report['state'] == 'running' and report['cancel_requested'] is True
        assert shop.sync(IDLE)['cancel'] is True
        assert shop.start(job_id).get_json() == {'start': False, 'outcome': 'cancelled'}
        shop.ack(job_id, False, code='delivery.cancelled', error='cancelled')
        assert shop.report(job_id)['state'] == 'cancelled'
        assert 'error' not in shop.report(job_id)

    def test_cancel_after_the_start_was_granted_is_refused_with_an_error_report(self, shop):
        """Review 4, defect 3: between the gate and the connector's word that the command went,
        the refusal says the start is being sent, never that the print started."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        answer = shop.cancel(job_id)
        assert answer.status == 409
        report = answer.body
        assert report['code'] == 'delivery.start_being_sent'
        assert 'started' not in report['message']
        assert 'printer' in report['remedy']
        shop.sync(IDLE, {'id': job_id, 'stage': 'starting', 'start_sent': True})
        report = shop.cancel(job_id).body
        assert report['code'] == 'delivery.cancel_too_late'
        assert 'start command' in report['message'] and 'sent' in report['message']
        shop.ack(job_id, True)
        assert shop.cancel(job_id).body['code'] == 'delivery.cancel_too_late'

    def test_a_connector_that_cannot_know_whether_the_command_went_is_never_taken_to_say_so(
            self, shop):
        """Review 5, defect 4: a connector restarted between the gate and the command reports
        `start_not_shown` with `start_sent` false. The cancel still answers that the
        command may already have been sent, with what to do, never that it was."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.clock.advance(90)
        shop.sync(IDLE, {'id': job_id, 'stage': 'start_not_shown', 'waited_s': 90,
                         'start_sent': False})
        shop.sync(IDLE, {'id': job_id, 'stage': 'start_not_shown', 'waited_s': 91})
        report = shop.cancel(job_id).body
        assert report['code'] == 'delivery.start_being_sent'
        assert 'may already have told the printer' in report['message']
        assert 'If this print starts' in report['remedy']
        assert 'If it does not' in report['remedy']

    def test_a_restarted_connector_is_told_the_gates_age_and_the_previous_start(self, shop):
        """Review 4, defects 2 and 4: the relay knows when the start gate was passed. A
        re-offered job carries its gate's age; the next job names the printer's last start
        granted, so a restarted connector can hold the printer until it settles."""
        first = shop.send()
        shop.sync(IDLE)
        shop.start(first)
        shop.clock.advance(42)
        job = shop.sync(IDLE, {'id': first, 'stage': 'start_not_shown', 'waited_s': 42,
                               'start_sent': True})
        assert (job['id'], job['start_granted'], job['start_granted_age_s']) == \
            (first, True, 42)
        assert 'previous_start' not in job
        shop.ack(first, True)
        shop.sync(shop.printing(first, state='finished', percent=100))
        second = shop.send()
        job = shop.sync(IDLE)
        assert job['id'] == second and not job['start_granted']
        assert 'start_granted_age_s' not in job
        # The relay followed that print to its end (the final review: a restarted connector
        # otherwise held the printer three minutes for a print already finished).
        assert job['previous_start'] == {'id': first, 'filename': JOB_FILE, 'age_s': 42,
                                         'ended': True}

    def test_a_previous_start_whose_end_the_printer_never_showed_is_not_said_ended(self, shop):
        """Only a print the relay followed to the printer's own end is said to have ended:
        a start the connector reports as not shown leaves the printer for the connector to
        settle."""
        first = shop.send()
        shop.sync(IDLE)
        shop.start(first)
        shop.ack(first, False, error='not shown', code='delivery.start_timeout')
        second = shop.send()
        job = shop.sync(IDLE)
        assert job['id'] == second
        assert job['previous_start']['id'] == first
        assert 'ended' not in job['previous_start']

    def test_an_end_reported_with_our_name_before_the_print_shows_is_left_to_the_connector(
            self, shop):
        """The relay does not move a job past the gate to `printing` on an end naming its
        file: only a going state does (the connector tells a left-over end from ours)."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(shop.printing(job_id, state='finished', percent=100))
        assert shop.report(job_id)['stage'] == 'starting'
        shop.sync(shop.printing(job_id, state='paused'))
        assert shop.report(job_id)['stage'] == 'waiting_for_person'

    def test_stop_following_while_the_printer_has_not_shown_the_print_says_so(self, shop):
        """Review 4, defect 3: fresh word past the gate, the print not shown yet. The refusal
        is `delivery.start_not_shown_yet`, never "still reporting, so it is running"."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(IDLE, {'id': job_id, 'stage': 'start_not_shown', 'start_sent': True,
                         'waited_s': 75})
        report = shop.report(job_id)
        assert (report['stage'], report['waited_s']) == ('start_not_shown', 75)
        assert report['stage_label'] == \
            'The printer has the file and has not shown the print yet'
        answer = shop.stop(job_id)
        assert answer.status == 409
        assert answer.body['code'] == 'delivery.start_not_shown_yet'
        assert 'running' not in answer.body['message']

    def test_cancel_of_a_finished_job_says_so(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(dict(shop.printing(job_id), state='finished'))
        answer = shop.cancel(job_id)
        assert answer.status == 409
        assert answer.body['code'] == 'delivery.already_finished'

    def test_a_cancel_the_connector_never_answers_ends_cancelled_at_the_deadline(self, shop):
        """The connector is unreachable: it can never pass the gate, so the file was never
        started, and the job ends as cancelled rather than as unconfirmed."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.cancel(job_id)
        shop.clock.advance(relay_module.JOB_HANDED_OUT_TIMEOUT_SECONDS + 1)
        assert shop.report(job_id)['state'] == 'cancelled'

    def test_an_unconfirmed_job_fails_at_the_deadline_and_can_never_start(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.clock.advance(relay_module.JOB_HANDED_OUT_TIMEOUT_SECONDS + 1)
        report = shop.report(job_id)
        assert report['error']['code'] == 'delivery.job_not_confirmed'
        assert report['error']['message'] == (
            'The printer connector picked up the print and then went offline for 15 minutes. '
            'The print was cancelled before it started.')
        assert shop.start(job_id).status_code == 404          # the gate is shut for good

    def test_a_job_past_the_gate_is_never_ended_by_the_deadline(self, shop):
        """Defect 1, route B: the start was granted, then the link was down for 17
        minutes. The job stays in progress (stale), follows the print from the first
        snapshot that names its file, and the connector's late acknowledgement is taken."""
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.start(job_id).get_json()['outcome'] == 'start'
        shop.clock.advance(17 * 60)
        report = shop.report(job_id)
        assert (report['state'], report['stage'], report['stale']) == \
            ('running', 'starting', True)
        shop.sync(shop.printing(job_id, percent=12))          # the link is back
        report = shop.report(job_id)
        assert (report['state'], report['stage'], report['percent']) == \
            ('running', 'printing', 12)
        assert 'stale' not in report
        assert shop.ack(job_id, True).status_code == 200      # the queued "ok" lands
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_start_failure_after_the_printer_named_the_file_does_not_end_the_print(
            self, shop):
        """The printer's own report outranks a start-stage failure from the connector."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(shop.printing(job_id, percent=3))
        shop.ack(job_id, False, code='delivery.start_timeout',
                 error='the printer did not start the file within 60s')
        assert shop.report(job_id)['state'] == 'running'
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_silent_job_past_the_gate_ends_unknown_before_its_record_goes(self, shop):
        job_id = shop.through_to_printing()
        shop.clock.advance(relay_module.RECORD_TTL_SECONDS + relay_module.SWEEP_EVERY_SECONDS
                           + 1)
        shop.relay.tick()
        report = shop.report(job_id)
        assert report['error']['code'] == 'delivery.outcome_unknown'

    @pytest.mark.parametrize('step, code', [
        ('handed out', 'delivery.job_not_confirmed'),
        ('never collected', 'delivery.job_not_picked_up')])
    def test_a_job_whose_printer_record_went_ends_and_keeps_its_final_report(self, step,
                                                                            code):
        """Round 3, defect 5: nothing read the job slot for a day, so its deadlines never
        ran; the record goes at the relay's round, and the delivery job ends with a report
        a slow poller can still read, instead of vanishing."""
        shop = Shop()
        job_id = shop.send()
        if step == 'handed out':
            shop.sync(IDLE)
        # One round after the whole day: the record goes before its slot's deadlines run.
        shop.clock.advance(relay_module.RECORD_TTL_SECONDS
                           + relay_module.SWEEP_EVERY_SECONDS + 1)
        shop.relay.tick()
        shop.clock.advance(A_DAY - 60 - relay_module.SWEEP_EVERY_SECONDS)
        report = shop.report(job_id)
        assert (report['state'], report['error']['code']) == ('failed', code)
        assert report['error']['retryable'] is True

    def test_a_job_never_picked_up_fails_at_the_deadline(self, shop):
        job_id = shop.send()
        shop.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
        assert shop.report(job_id)['error']['code'] == 'delivery.job_not_picked_up'


# --- after a restart --------------------------------------------------------------------------

class TestAfterARestart:
    def taken_up(self, shop, job_id):
        """The front server restarted: a new Relay on the same store takes the delivery
        job up from its record."""
        shop.relay.stop()
        shop.bench = shop.bench.restarted(SETTINGS)
        shop.relay = shop.bench.relay
        shop.engine = shop.relay.engine
        assert shop.report(job_id)['state'] == 'running'

    def said_sent(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.start(job_id).get_json()['outcome'] == 'start'
        shop.sync(IDLE, {'id': job_id, 'stage': 'start_not_shown', 'start_sent': True,
                         'waited_s': 5})
        return job_id

    def test_a_print_said_sent_and_not_yet_shown_is_given_the_printers_five_minutes(
            self, shop):
        """The relay restarts just after the connector said the start command went, before
        the printer showed the print: taken up as `printing`, the job does not vanish while
        the printer, slow to show it, reports idle for longer than the usual two minutes;
        it follows the print once shown, and ends done."""
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        for _ in range(int(dl.PRINT_VANISH_SECONDS // 5) * 2):      # four minutes idle
            shop.clock.advance(5)
            shop.sync(IDLE)
        assert shop.report(job_id)['state'] == 'running'
        shop.sync(shop.printing(job_id, percent=1))
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_print_said_sent_that_never_shows_vanishes_after_the_five_minutes(self, shop):
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        shop.sync(IDLE)
        shop.clock.advance(dl.RESTORED_VANISH_SECONDS - 1)
        shop.sync(IDLE)
        assert shop.report(job_id)['state'] == 'running'
        shop.clock.advance(1)
        shop.sync(IDLE)
        assert shop.report(job_id)['error']['code'] == 'delivery.print_vanished'

    def test_once_seen_after_the_restart_the_usual_two_minutes_apply(self, shop):
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        shop.sync(shop.printing(job_id, percent=1))
        shop.sync(IDLE)
        shop.clock.advance(dl.PRINT_VANISH_SECONDS)
        shop.sync(IDLE)
        assert shop.report(job_id)['error']['code'] == 'delivery.print_vanished'


    @pytest.mark.parametrize('left_over', ['finished', 'error'])
    def test_a_left_over_end_with_our_name_does_not_end_a_print_not_yet_shown(
            self, shop, left_over):
        """The relay restarts between the start command and the printer showing the print,
        and the printer's report puts this print's name on the previous print's end: the
        delivery job goes on, and ends done with its own print."""
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        for _ in range(int(dl.END_SETTLE_SECONDS // 5) + 2):
            shop.sync(dict(shop.printing(job_id, percent=100), state=left_over))
            assert shop.report(job_id)['state'] == 'running'
            shop.clock.advance(5)
        shop.sync(shop.printing(job_id, percent=1))
        assert shop.report(job_id)['state'] == 'running'
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    @pytest.mark.parametrize('acknowledged', [False, True])
    def test_a_left_over_finish_with_no_file_named_does_not_end_a_print_not_yet_seen(
            self, shop, acknowledged):
        job_id = self.said_sent(shop)
        if acknowledged:
            shop.ack(job_id, True, printer_file=f'Gusset_Plate-{job_id}.gcode.3mf')
        self.taken_up(shop, job_id)
        shop.sync(shop.reported(state='finished', mc_percent=100))
        assert shop.report(job_id)['state'] == 'running'

    def test_an_end_that_stays_the_printers_five_minutes_is_this_prints(self, shop):
        """The print ended while the relay was away and nothing in the record says it was
        seen: its end is found once a printer slow to show a print would have shown it."""
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        finished = dict(shop.printing(job_id, percent=100), state='finished')
        shop.sync(finished)
        shop.clock.advance(dl.RESTORED_VANISH_SECONDS - 1)
        shop.sync(finished)
        assert shop.report(job_id)['state'] == 'running'
        shop.clock.advance(1)
        shop.sync(finished)
        assert shop.report(job_id)['state'] == 'done'

    def test_an_end_of_a_start_past_its_five_minutes_at_the_restart_is_taken_at_once(self, shop):
        """The five minutes count from the gate's yes, not from the restart."""
        job_id = self.said_sent(shop)
        shop.clock.advance(dl.RESTORED_VANISH_SECONDS)
        self.taken_up(shop, job_id)
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_print_told_to_stop_ends_at_the_first_report_of_its_end(self, shop):
        """The connector stops only a print it saw going, so an end after its stop is that
        print's, however young the start."""
        job_id = self.said_sent(shop)
        self.taken_up(shop, job_id)
        user = {'kind': 'user', 'user_key': ALEX.user_key, 'name': 'Alex Chen'}
        assert shop.engine.print_stop_sent(job_id, user)
        shop.sync(dict(shop.printing(job_id, percent=10), state='error'))
        report = shop.report(job_id)
        assert report['state'] == 'cancelled'
        assert report['stopped_by'] == {'kind': 'user', 'name': 'Alex Chen', 'you': True}

    @pytest.mark.parametrize('seen', ['acknowledged', 'stage'])
    def test_a_print_the_record_says_was_seen_ends_at_the_first_report_of_its_end(
            self, shop, seen):
        """It ended while the relay restarted; the record holds the connector's
        acknowledgement (which it gives once the print is seen), or a stage of this print."""
        job_id = self.said_sent(shop)
        if seen == 'acknowledged':
            shop.ack(job_id, True, printer_file=f'Gusset_Plate-{job_id}.gcode.3mf')
        else:
            shop.sync(shop.reported(job_id, mc_percent=50))
        self.taken_up(shop, job_id)
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'


# --- the delivery job's lines in the log ------------------------------------------------------

class TestLogLines:
    def test_every_change_of_state_or_stage_writes_one_line(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(dict(shop.printing(job_id), state='finished'))
        steps = [(f['state'], f['stage']) for f in shop.bench.log.events('delivery_stage')
                 if f['delivery'] == job_id]
        assert steps == [
            ('queued', 'waiting_for_connector'), ('running', 'waiting_for_connector'),
            ('running', 'downloading'), ('running', 'uploading'), ('running', 'starting'),
            ('running', 'preparing'), ('done', 'printing')]
        assert all(f['connector'] == CONNECTOR for f in shop.bench.log.events('delivery_stage'))

    def test_no_line_holds_a_pairing_code_a_token_or_a_download_path(self, shop):
        job_id = shop.through_to_printing()
        token = shop.bench.token
        for line in shop.lines():
            assert 'B6MQDN77' not in line and 'B6MQ-DN77' not in line
            assert token not in line
            assert '/printer/download/' not in line
        assert job_id

    def test_a_failure_names_its_code(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.ack(job_id, False, code='delivery.download_failed', error='reset')
        assert any(f['state'] == 'failed' and f.get('code') == 'delivery.download_failed'
                   for f in shop.bench.log.events('delivery_stage'))


# --- the printer waiting for a person (defect 1, round 2) -----------------------------------

def waiting(shop, job_id, **fields):
    """The connector's snapshot of our print while the printer waits for a person."""
    report = dict(stg_cur=6, print_error=0x07008011)
    report.update(fields)
    return shop.reported(job_id, state='paused', **report)


class TestWaitingForAPerson:
    def test_a_fault_cleared_at_the_printer_is_a_wait_never_an_end(self, shop):
        """The reviewer's probe H: filament out, the printer waits, someone loads filament,
        the print resumes and finishes. The job is done, not failed."""
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, mc_percent=29))
        shop.sync(shop.reported(job_id, mc_percent=30))
        shop.sync(waiting(shop, job_id, mc_percent=30))
        report = shop.report(job_id)
        assert (report['state'], report['stage']) == ('running', 'waiting_for_person')
        assert report['stage_label'] == 'The printer is waiting for someone'
        assert report['printer_fault']['code'] == '0700-8011'
        # The shop's connector lists print_stop, so the sentence offers Stop print.
        assert report['at_the_printer'] == errors.AT_THE_PRINTER_WITH_STOP
        assert report['percent'] == 30 and 'error' not in report
        shop.clock.advance(40 * 60)                 # nobody comes for forty minutes
        shop.sync(waiting(shop, job_id, mc_percent=30))
        assert shop.report(job_id)['stage'] == 'waiting_for_person'
        shop.sync(shop.reported(job_id, mc_percent=31))
        back = shop.report(job_id)
        assert (back['stage'], back['percent']) == ('printing', 31)
        for gone in ('printer_fault', 'at_the_printer'):
            assert gone not in back
        shop.sync(shop.reported(job_id, state='finished', mc_percent=100))
        assert shop.report(job_id)['state'] == 'done'

    def test_a_wait_with_no_fault_still_says_what_to_do(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='paused', stg_cur=16))
        report = shop.report(job_id)
        assert report['stage'] == 'waiting_for_person'
        # The shop's connector lists print_stop, so the sentence offers Stop print.
        assert report['at_the_printer'] == errors.AT_THE_PRINTER_WITH_STOP
        assert 'printer_fault' not in report and 'waiting_label' not in report

    def test_a_waiting_stage_under_a_running_main_state_is_a_wait(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='running', stg_cur=17))
        assert shop.report(job_id)['stage'] == 'waiting_for_person'

    def test_an_unrecognised_value_is_shown_and_the_print_goes_on(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, unrecognised="gcode_state 'SOMETHING_NEW'"))
        report = shop.report(job_id)
        assert (report['state'], report['stage']) == ('running', 'printing')
        assert report['unrecognised'] == "gcode_state 'SOMETHING_NEW'"

    def test_a_wait_counts_as_the_printer_reporting_for_stop_following(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(waiting(shop, job_id))
        answer = shop.stop(job_id)
        assert answer.status == 409
        assert answer.body['code'] == 'delivery.still_reporting'


# --- only this print's figures, the stages seen, and the wait (PR-9) ------------------------

FIGURES = ('percent', 'layer', 'total_layers', 'remaining_min')
#: A health report of the heated bed's heater, at level 1 and at level 4.
BED_ATTR = 0x03000100
LEVEL_1, LEVEL_4 = 0x00010001, 0x00040001
PLATE = 0x05008061
PLATE_WORDS = 'No print plate detected. Please make sure it is placed correctly.'


def figures_of(report):
    return {key: report.get(key) for key in FIGURES}


NONE = dict.fromkeys(FIGURES)


class TestOnlyThisPrintsFigures:
    def finished_before(self, shop, layers=59, layer=59, percent=100):
        """The printer's report of the previous print, finished, left over at the start."""
        return shop.reported(file='old_print', state='finished', mc_percent=percent,
                             layer_num=layer, total_layer_num=layers, mc_remaining_time=0)

    def test_the_previous_prints_59_of_59_and_0_minutes_are_not_given_at_the_start_of_the_next(
            self, shop):
        """Before the printer shows a stage of this print (stg_cur -1, seen on the H2S for
        8 s after the start), its figures may still be the previous print's."""
        job_id = shop.to_the_start(self.finished_before(shop))
        shop.sync(shop.reported(job_id, mc_percent=100, layer_num=59, total_layer_num=59,
                                mc_remaining_time=0, stg_cur=-1))
        report = shop.report(job_id)
        assert figures_of(report) == NONE
        assert 'expected_s' not in report
        current = shop.printer()['current']
        assert figures_of(current) == NONE

    def test_a_stage_of_the_preparation_gives_the_figures_0_included(self, shop):
        """The print file's first `M73 P0 R<minutes>` is at its head, before its start
        instructions claim any stage: once one is claimed the figures are this print's,
        and 0 percent at layer 0 is shown as 0 (seen Sat 2026-12-05 on the H2S)."""
        job_id = shop.to_the_start(self.finished_before(shop, layers=68, layer=68))
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=0, total_layer_num=74,
                                mc_remaining_time=18, stg_cur=-1))
        assert figures_of(shop.report(job_id)) == NONE
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=0, total_layer_num=74,
                                mc_remaining_time=18, stg_cur=13))
        report = shop.report(job_id)
        assert figures_of(report) == {'percent': 0, 'layer': 0, 'total_layers': 74,
                                      'remaining_min': 18}
        assert report['stage'] == 'preparing' and 'expected_s' in report
        assert figures_of(shop.printer()['current']) == figures_of(report)

    def test_layer_0_under_the_previous_prints_count_of_59_gives_nothing(self, shop):
        job_id = shop.to_the_start(self.finished_before(shop, layer=0))
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=0, total_layer_num=59,
                                mc_remaining_time=41))
        assert figures_of(shop.report(job_id)) == NONE

    def test_after_a_stopped_print_its_left_over_layer_and_percent_are_not_taken_as_the_next_prints(
            self, shop):
        before = shop.reported(file='old_print', state='error', mc_percent=34, layer_num=20,
                               total_layer_num=59, mc_remaining_time=30)
        job_id = shop.to_the_start(before)
        shop.sync(shop.reported(job_id, mc_percent=34, layer_num=20, total_layer_num=59,
                                mc_remaining_time=30))
        assert figures_of(shop.report(job_id)) == NONE
        shop.sync(shop.reported(job_id, mc_percent=34, layer_num=0, total_layer_num=48,
                                mc_remaining_time=50))
        assert figures_of(shop.report(job_id)) == NONE

    def test_they_are_given_once_the_percent_is_above_zero_and_has_changed(self, shop):
        job_id = shop.to_the_start(self.finished_before(shop))
        shop.sync(shop.reported(job_id, mc_percent=1, layer_num=59, total_layer_num=59,
                                mc_remaining_time=40))
        assert figures_of(shop.report(job_id)) == {
            'percent': 1, 'layer': 59, 'total_layers': 59, 'remaining_min': 40}
        shop.sync(shop.reported(job_id, mc_percent=1, layer_num=0, total_layer_num=48,
                                mc_remaining_time=40))
        assert figures_of(shop.report(job_id)) == {
            'percent': 1, 'layer': 0, 'total_layers': 48, 'remaining_min': 40}

    def test_they_are_given_once_the_layer_is_at_least_1_below_the_count_and_has_changed(
            self, shop):
        job_id = shop.to_the_start(self.finished_before(shop, percent=0, layer=0))
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=0, total_layer_num=48))
        assert figures_of(shop.report(job_id)) == NONE
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=48, total_layer_num=48))
        assert figures_of(shop.report(job_id)) == NONE
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=1, total_layer_num=48,
                                mc_remaining_time=40))
        assert figures_of(shop.report(job_id))['layer'] == 1
        shop.sync(shop.reported(job_id, mc_percent=0, layer_num=0, total_layer_num=48))
        assert figures_of(shop.report(job_id))['layer'] == 0          # given from then on

    def test_a_stage_is_in_the_list_only_once_it_has_been_seen(self, shop):
        """A pause while homing lists no heating stage; a stage the previous print left
        before this print was shown is not this print's."""
        job_id = shop.to_the_start(shop.reported(file='old_print', state='finished',
                                                 stg_cur=7))
        for stage in (13, 13):
            shop.sync(shop.reported(job_id, stg_cur=stage))
        shop.sync(shop.reported(job_id, state='paused', stg_cur=16))
        report = shop.report(job_id)
        assert report['printer_stages_seen'] == ['homing']
        assert shop.printer()['current']['printer_stages_seen'] == ['homing']
        shop.sync(shop.reported(job_id, stg_cur=2))
        assert shop.report(job_id)['printer_stages_seen'] == ['homing', 'heating_bed']

    def test_an_unlisted_stage_gives_no_words_and_its_number_is_in_the_log(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, stg_cur=-2))
        report = shop.report(job_id)
        assert 'printer_stage' not in report and 'printer_stage_label' not in report
        assert report['printer_stages_seen'] == []
        lines = shop.bench.log.events('printer_report_unread')
        assert [(line['path'], line['value']) for line in lines] == [('print.stg_cur', '-2')]
        assert lines[0]['connector'] == CONNECTOR and lines[0]['group'] == GROUP

    def test_a_waiting_print_carries_the_printers_message_and_code_and_no_expected_finish(
            self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, mc_percent=3, mc_remaining_time=30))
        shop.sync(shop.reported(job_id, mc_percent=4, mc_remaining_time=30))
        shop.sync(shop.reported(job_id, state='paused', stg_cur=2, print_error=PLATE,
                                mc_percent=4, mc_remaining_time=30,
                                hms=[{'attr': BED_ATTR, 'code': LEVEL_1}]))
        report = shop.report(job_id)
        fault = {'code': '0500-8061', 'message': PLATE_WORDS, 'kind': 'print_error'}
        assert report['stage'] == 'waiting_for_person'
        assert report['printer_fault'] == fault
        # The shop's connector lists print_stop, so the sentence offers Stop print.
        there = pause_warnings.at_the_printer('0500-8061', True, 'H2S')
        assert report['at_the_printer'] == there
        assert 'expected_s' not in report and report['remaining_min'] == 30
        current = shop.printer()['current']
        assert (current['printer_fault'], current['at_the_printer']) == (fault, there)
        assert 'waiting_label' not in current
        assert shop.printer()['state'] == 'waiting_for_person'

    def test_a_code_the_table_lacks_is_the_code_alone(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='paused', print_error=0x0500FFFF))
        assert shop.report(job_id)['printer_fault'] == {
            'code': '0500-FFFF', 'message': None, 'kind': 'print_error'}

    @pytest.mark.parametrize('end, state', [(0x07008011, 'failed'), (0x0300400C, 'cancelled')])
    def test_the_waiting_stopping_and_failing_lines_hold_the_printers_codes(self, shop, end,
                                                                           state):
        job_id = shop.through_to_printing()
        shop.sync(shop.reported(job_id, state='paused', print_error=PLATE,
                                hms=[{'attr': BED_ATTR, 'code': LEVEL_4}]))
        shop.sync(shop.reported(job_id, state='error', print_error=end))
        assert shop.report(job_id)['state'] == state
        lines = shop.bench.log.events('delivery_stage')
        waiting = [line for line in lines if line['stage'] == 'waiting_for_person']
        assert waiting[0]['printer_codes'] == ['0500-8061', '0300-0100-0004-0001']
        ended = [line for line in lines if line['state'] == state]
        shown = f'{end:08X}'[:4] + '-' + f'{end:08X}'[4:]
        assert ended[0]['printer_codes'] == [shown]
        assert shop.bench.log.events('delivery_ended')[0]['printer_codes'] == [shown]

    def test_the_same_for_a_print_not_sent_from_penguinslicer(self, shop):
        shop.sync(self.finished_before(shop))
        printing = dict(file='Their_Part', mc_percent=100, layer_num=59, total_layer_num=59,
                        mc_remaining_time=0, stg_cur=-1)
        shop.sync(shop.reported(**printing))
        printer = shop.printer()
        assert printer['state'] == 'preparing'
        assert figures_of(printer['current']) == NONE
        assert printer['current']['printer_stages_seen'] == []
        shop.sync(shop.reported(**dict(printing, mc_percent=0, layer_num=0, total_layer_num=48,
                                       mc_remaining_time=52, stg_cur=2)))
        printer = shop.printer()
        assert printer['state'] == 'preparing'
        assert figures_of(printer['current']) == {
            'percent': 0, 'layer': 0, 'total_layers': 48, 'remaining_min': 52}
        assert printer['current']['printer_stages_seen'] == ['heating_bed']
        shop.sync(shop.reported(**dict(printing, mc_percent=1, layer_num=1, total_layer_num=48,
                                       mc_remaining_time=50, stg_cur=0)))
        printer = shop.printer()
        assert printer['state'] == 'printing'
        assert figures_of(printer['current']) == {
            'percent': 1, 'layer': 1, 'total_layers': 48, 'remaining_min': 50}
        assert printer['current']['printer_stages_seen'] == ['heating_bed', 'printing']
        shop.sync(shop.reported(**dict(printing, state='paused', mc_percent=2, layer_num=2,
                                       total_layer_num=48, stg_cur=0, print_error=PLATE)))
        printer = shop.printer()
        assert printer['state'] == 'waiting_for_person'
        assert printer['current']['printer_fault'] == {
            'code': '0500-8061', 'message': PLATE_WORDS, 'kind': 'print_error'}
        assert printer['current']['at_the_printer'] == pause_warnings.at_the_printer(
            '0500-8061', False, 'H2S')
        assert 'Their_Part' not in json.dumps(printer)
        # Another print begins the marks again.
        shop.sync(shop.reported(file='Next_Part', mc_percent=2, layer_num=2,
                                total_layer_num=48))
        printer = shop.printer()
        assert figures_of(printer['current']) == NONE
        assert printer['current']['printer_stages_seen'] == ['printing']

    def test_an_idle_printer_with_only_a_level_4_health_report_is_free_and_a_send_is_allowed(
            self, shop):
        shop.sync(shop.reported(file='', state='idle', stg_cur=255,
                                hms=[{'attr': BED_ATTR, 'code': LEVEL_4}]))
        assert shop.printer()['state'] == 'free'
        assert shop.send_answer().status == 202

    def test_an_idle_printer_with_a_level_1_health_report_takes_a_send(self, shop):
        """A send is allowed whatever stands on the printer's screen; that the printer reads
        free is test_relay_state.py's."""
        shop.sync(shop.reported(file='', state='idle', stg_cur=255,
                                hms=[{'attr': BED_ATTR, 'code': LEVEL_1}]))
        shop.sync(shop.reported(file='', state='idle', print_error=PLATE))
        assert shop.send_answer().status == 202

    def test_a_connector_without_the_ability_is_shown_as_it_reports(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=100, layer=59, layers=59, stage='heating_bed',
                                stage_label='Heating the bed'))
        report = shop.report(job_id)
        assert figures_of(report) == {'percent': 100, 'layer': 59, 'total_layers': 59,
                                      'remaining_min': 31}
        assert 'printer_stage' not in report and report['printer_stages_seen'] == []
        assert shop.printer()['state'] == 'printing'
        shop.sync(shop.printing(job_id, state='paused', error='PRINT_ERROR_05008061',
                                waiting_label='Paused: words of its own'))
        report = shop.report(job_id)
        assert report['printer_fault'] == {'code': '0500-8061', 'message': None,
                                           'kind': 'print_error'}
        assert 'words of its own' not in json.dumps(shop.printer())

    def test_after_a_restart_of_the_relay_a_figure_already_given_is_still_given_and_no_stage_seen_is_lost(
            self, shop):
        job_id = shop.to_the_start(self.finished_before(shop, layers=48, layer=48))
        for stage, percent in ((2, 100), (1, 100), (7, 100), (0, 1), (0, 2)):
            shop.sync(shop.reported(job_id, stg_cur=stage, mc_percent=percent, layer_num=1,
                                    total_layer_num=200))
        record = shop.bench.record(job_id)
        expected = example('relay-caller/delivery-record-printing.json')
        marks = ('printer_stages_seen', 'figures_first', 'figures_given')
        assert {key: record[key] for key in marks} == {key: expected[key] for key in marks}
        TestAfterARestart().taken_up(shop, job_id)
        shop.sync(shop.reported(job_id, stg_cur=0, mc_percent=2, layer_num=2,
                                total_layer_num=200, mc_remaining_time=60))
        report = shop.report(job_id)
        assert figures_of(report) == {'percent': 2, 'layer': 2, 'total_layers': 200,
                                      'remaining_min': 60}
        assert report['printer_stages_seen'] == expected['printer_stages_seen']


# --- the first real print on the H2S, replayed ---------------------------------------------------

#: The first real print on the H2S, Sat 2026-12-05 12:24 to 12:44 PT, read from the front
#: server's log: each report whose main state, stage or figures changed, values only (the
#: changes inside the layers left out but for one). (gcode_state, stg_cur, mc_percent,
#: layer_num, total_layer_num, mc_remaining_time), then what the delivery job shows: its
#: stage, the printer's stage, and the four figures or None while they are not yet given.
FIRST_PRINT_BEFORE = ('FINISH', -1, 100, 68, 68, 0)
FIRST_PRINT = [
    (('PREPARE', -1, 0, 68, 74, 0), ('preparing', None, None)),
    (('RUNNING', -1, 0, 0, 74, 0), ('preparing', None, None)),
    (('RUNNING', -1, 0, 0, 74, 18), ('preparing', None, None)),
    (('RUNNING', 29, 0, 0, 74, 18), ('preparing', 'preparing_chamber', (0, 0, 74, 18))),
    (('RUNNING', 13, 0, 0, 74, 18), ('preparing', 'homing', (0, 0, 74, 18))),
    (('RUNNING', 4, 0, 0, 74, 18), ('preparing', 'changing_filament', (0, 0, 74, 18))),
    (('RUNNING', 8, 0, 0, 74, 18), ('preparing', 'calibrating_extrusion', (0, 0, 74, 18))),
    (('RUNNING', 14, 0, 0, 74, 18), ('preparing', 'cleaning_nozzle', (0, 0, 74, 18))),
    (('RUNNING', 1, 27, 0, 74, 13), ('preparing', 'leveling_bed', (27, 0, 74, 13))),
    (('RUNNING', 3, 27, 0, 74, 13), ('preparing', 'sweeping', (27, 0, 74, 13))),
    (('RUNNING', 0, 27, 0, 74, 13), ('printing', 'printing', (27, 0, 74, 13))),
    (('RUNNING', 0, 29, 1, 74, 13), ('printing', 'printing', (29, 1, 74, 13))),
    (('RUNNING', 0, 99, 74, 74, 0), ('printing', 'printing', (99, 74, 74, 0))),
    (('RUNNING', -1, 99, 74, 74, 0), ('printing', None, (99, 74, 74, 0))),
]
FIRST_PRINT_END = ('FINISH', -1, 100, 74, 74, 0)
CONNECTOR_STATE = {'PREPARE': 'running', 'RUNNING': 'running', 'FINISH': 'finished'}


class TestTheFirstRealPrint:
    @staticmethod
    def as_reported(shop, job_id, values, file=None):
        main, stage, percent, layer, total, remaining = values
        return shop.reported(job_id, file=file, state=CONNECTOR_STATE[main], gcode_state=main,
                             stg_cur=stage, mc_percent=percent, layer_num=layer,
                             total_layer_num=total, mc_remaining_time=remaining)

    def test_the_job_follows_the_printers_stage_and_shows_every_figure_it_sends(self, shop):
        """The H2S's main state is RUNNING through six minutes of preparation; the job is
        preparing until the printer's stage says printing, and the figures it sends (0
        percent, layer 0 of 74, 18 minutes) are shown from its first stage on."""
        job_id = shop.to_the_start(self.as_reported(shop, None, FIRST_PRINT_BEFORE,
                                                    file='old_print'))
        for values, (stage, printer_stage, shown) in FIRST_PRINT:
            shop.sync(self.as_reported(shop, job_id, values))
            report = shop.report(job_id)
            at = f'at {values}'
            assert (report['stage'], report.get('printer_stage')) == (stage, printer_stage), at
            assert figures_of(report) == (
                NONE if shown is None else dict(zip(FIGURES, shown))), at
            assert ('expected_s' in report) == (shown is not None), at
            if stage == 'preparing':
                # the print's start, whatever the printer's percent of its preparation says
                assert report['fraction'] == pytest.approx(0.10), at
            printer = shop.printer()
            assert printer['state'] == stage, at
            assert figures_of(printer['current']) == figures_of(report), at
        shop.sync(self.as_reported(shop, job_id, FIRST_PRINT_END))
        report = shop.report(job_id)
        assert (report['state'], report['stage']) == ('done', 'printing')
        assert figures_of(report) == dict(zip(FIGURES, (100, 74, 74, 0)))
        assert report['printer_fault'] is None
        assert report['printer_stages_seen'] == [
            'preparing_chamber', 'homing', 'changing_filament', 'calibrating_extrusion',
            'cleaning_nozzle', 'leveling_bed', 'sweeping', 'printing']
        assert shop.bench.log.events('printer_report_unread') == []

    @pytest.mark.parametrize('through, stage', [(5, 'preparing'), (11, 'printing')])
    def test_a_restart_takes_the_job_up_preparing_or_printing_by_its_marks(self, shop,
                                                                          through, stage):
        """The relay restarted during the preparation, or after the stage `printing`: its
        record's marks decide, before the connector's next sync brings the printer's word."""
        job_id = shop.to_the_start(self.as_reported(shop, None, FIRST_PRINT_BEFORE,
                                                    file='old_print'))
        for values, _shown in FIRST_PRINT[:through]:
            shop.sync(self.as_reported(shop, job_id, values))
        TestAfterARestart().taken_up(shop, job_id)
        assert shop.report(job_id)['stage'] == stage

    @pytest.mark.parametrize('marks, stage', [
        ({}, 'preparing'), ({'printer_stages_seen': ['homing']}, 'preparing'),
        ({'printer_stages_seen': ['homing', 'printing'], 'figures_given': True}, 'printing')])
    def test_a_report_from_the_record_alone_is_preparing_or_printing_by_its_marks(
            self, shop, marks, stage):
        record = dict({'start_sent_at': '2026-12-05T20:24:21Z', 'collected_at': 'x',
                       'sequence': 3, 'file': JOB_FILE}, **marks)
        delivery = dataclasses.make_dataclass('D', ['id', 'record'])('j1', record)
        assert shop.relay._report_from_record(delivery)['stage'] == stage


# --- stop following (defect 3, round 2) -------------------------------------------------------

class TestStopFollowing:
    def test_a_stale_job_past_the_gate_can_be_given_up_and_the_queue_is_freed(self, shop):
        """The printer was switched off mid-print: the user stops following, the job
        ends saying the outcome is unknown, the slot is free, and the next send is guarded
        only by the printer's own report."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)                            # granted; the ack never arrives
        shop.sync(shop.printing(job_id, percent=20))
        shop.sync(dict(IDLE, state='unreachable', report_age_s=0))
        shop.clock.advance(30)
        shop.sync(dict(IDLE, state='unreachable', report_age_s=30))
        answer = shop.stop(job_id)
        assert answer.status == 200, answer.body
        progress = answer.body['progress']
        assert (progress['state'], progress['error']['code']) == ('failed',
                                                                  'delivery.outcome_unknown')
        assert 'the caller stopped following it' in progress['error']['detail']
        printer = shop.printer()
        assert printer['current'] is None             # the job slot is free
        assert printer['last_print']['ended'] == 'stopped_following'
        assert shop.start(job_id).status_code == 404  # the gate stays shut
        assert shop.ack(job_id, True).status_code == 404      # a late ack is final
        # A send while the printer cannot be heard is refused by the printer's report ...
        refused = shop.send_answer()
        assert refused.status == 409
        assert refused.body['code'] == 'delivery.printer_unreachable'
        # ... and goes ahead once the printer reports idle again.
        shop.sync(IDLE)
        assert shop.send_answer().status == 202

    def test_a_job_whose_connector_went_silent_can_be_given_up(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=20))
        shop.clock.advance(dl.STALE_AFTER_SECONDS + 1)
        assert shop.stop(job_id).status == 200

    def test_a_starting_job_that_went_stale_can_be_given_up(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.clock.advance(dl.STALE_AFTER_SECONDS + 1)
        assert shop.stop(job_id).status == 200
        assert shop.printer()['current'] is None

    def test_a_fresh_print_is_refused_because_it_is_running(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(shop.printing(job_id, percent=20))
        answer = shop.stop(job_id)
        assert answer.status == 409
        assert answer.body['code'] == 'delivery.still_reporting'
        assert answer.body['message'] == ('The printer is still reporting this print, so it '
                                          'is running and can only be stopped at the '
                                          'printer.')
        assert shop.report(job_id)['state'] == 'running'

    def test_before_the_gate_it_says_to_cancel_instead(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.clock.advance(dl.STALE_AFTER_SECONDS + 1)
        answer = shop.stop(job_id)
        assert answer.status == 409
        assert (answer.body['code'], answer.body['action']) == ('delivery.not_started',
                                                                'cancel')

    def test_a_finished_or_unknown_job(self, shop):
        job_id = shop.through_to_printing()
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        answer = shop.stop(job_id)
        assert (answer.status, answer.body['code']) == (409, 'delivery.already_finished')
        with pytest.raises(UnknownDelivery):
            shop.stop('jdeadbeef')

    def test_it_is_logged(self, shop):
        job_id = shop.through_to_printing()
        shop.clock.advance(dl.STALE_AFTER_SECONDS + 1)
        shop.stop(job_id)
        assert [f['status'] for f in shop.bench.log.events('stop_following')] == [200]


# --- the job slot is freed by any end (defect 2, round 2) -----------------------------------

class TestTheSlotIsFreedByAnyEnd:
    def test_a_print_that_ends_before_the_ack_frees_the_slot(self, shop):
        """The connector's ok acknowledgement never reached the relay (a proxy's 404 page
        answered it): the printer's own report of the finished print frees the slot, and
        the next send is accepted."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(shop.printing(job_id, percent=50))
        shop.sync(dict(shop.printing(job_id, percent=100), state='finished'))
        assert shop.report(job_id)['state'] == 'done'
        printer = shop.printer()
        assert printer['current'] is None
        assert printer['last_print']['ended'] == 'done'
        assert shop.ack(job_id, True).status_code == 404      # final for the connector
        shop.sync(IDLE)
        assert shop.send_answer().status == 202

    def test_a_print_that_fails_before_the_ack_frees_the_slot_with_its_report(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(shop.printing(job_id))
        shop.sync(shop.printing(job_id, state='error', error='PRINT_ERROR_07008011'))
        last = shop.printer()['last_print']
        assert last['ended'] == 'failed'
        assert last['error']['code'] == 'delivery.print_failed'

    @pytest.mark.parametrize('state', ['finished', 'error'])
    def test_an_end_naming_the_file_before_it_was_seen_going_is_not_taken(self, shop,
                                                                        state):
        """Review 4, defect 2, the relay's half: our name under the previous print's end
        (`FINISH`, `FAILED`, idle with an error code) in the first seconds after the gate is
        not the end of this print. The relay waits for the connector, which can tell."""
        job_id = shop.send()
        shop.sync(IDLE)
        shop.start(job_id)
        shop.sync(shop.printing(job_id, state=state, percent=100,
                                error='PRINT_ERROR_0300400C' if state == 'error' else None))
        report = shop.report(job_id)
        assert (report['state'], report['stage']) == ('running', 'starting')
        shop.sync(shop.printing(job_id, percent=1))
        assert shop.report(job_id)['stage'] == 'printing'


# --- what the relay keeps of what a connector sends (defect 5, round 2) ------------------------

class TestSizeLimits:
    BIG = 'x' * 30_000

    def test_a_body_over_the_limit_is_refused_before_it_is_read(self, shop):
        body = {'state': 'running', 'junk': 'x' * (MAX_REQUEST_BYTES + 1)}
        resp = shop.bench.client.post('/printer/connector/sync', json=body,
                                      headers=shop.bench.headers())
        assert resp.status_code == 413
        assert resp.get_json()['error_report']['code'] == 'delivery.request_too_large'
        snapshot, _at = shop.engine.printer_status(PRINTER)
        assert snapshot['state'] == 'idle'                       # the old one

    @pytest.mark.parametrize('path', ['/printer/connector/pair', '/printer/connector/sync',
                                      '/printer/connector/jobs/j00000001/ack',
                                      '/printer/connector/jobs/j00000001/start',
                                      '/printer/nowhere'])
    def test_every_other_route_still_refuses_a_body_over_65536_bytes(self, shop, path):
        """Telemetry alone reads more (test_relay_telemetry.py)."""
        assert MAX_REQUEST_BYTES == 65_536
        for size, refused in ((MAX_REQUEST_BYTES, False), (MAX_REQUEST_BYTES + 1, True)):
            resp = shop.bench.client.post(path, data=b'x' * size,
                                          content_type='application/json',
                                          headers=shop.bench.headers())
            assert (resp.status_code == 413) is refused, (path, size, resp.status_code)

    def test_the_snapshot_is_cut_where_it_is_stored_served_and_logged(self, shop):
        """The reviewer's probe I: one sync with oversized strings, numbers and unknown
        fields. What the relay keeps, the printer object and every log line stay small."""
        job_id = shop.send()
        big = self.BIG[:5_000]                      # nine of them stay under the limit
        snapshot = dict(shop.printing(job_id), file=big, job_name=big, stage_label=big,
                        error=big, junk=big, percent=10 ** 400, layer=float('inf'),
                        printer={'model': big, 'name': None, 'serial': 7, 'extra': big})
        resp = shop.bench.client.post(
            '/printer/connector/sync', headers=shop.bench.headers(),
            data=json.dumps(shop.bench.body(snapshot, progress={'id': job_id, 'stage': big,
                                                                'junk': big})),
            content_type='application/json')
        assert resp.status_code == 200
        kept, _at = shop.engine.printer_status(PRINTER)
        assert 'junk' not in kept
        assert len(kept['file']) == relay_module.MAX_SNAPSHOT_TEXT
        assert kept['percent'] is None and kept['layer'] is None
        assert kept['printer'] == {'model': 'x' * relay_module.MAX_SNAPSHOT_TEXT,
                                   'name': None, 'serial': None}
        assert len(json.dumps(shop.printer())) < 3_000
        assert len(json.dumps(shop.report(job_id))) < 3_000
        assert max(len(line) for line in shop.lines()) < 2_000

    def test_the_start_gate_keeps_a_short_instance_and_logs_a_short_job_id(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        assert shop.start(job_id, instance=self.BIG).get_json()['outcome'] == 'start'
        assert shop.start(job_id, instance=self.BIG[:relay_module.MAX_INSTANCE_CHARS]
                          ).get_json()['outcome'] == 'start'
        held = shop.engine._records[PRINTER].job['start_granted_to']
        assert len(held) == relay_module.MAX_INSTANCE_CHARS
        shop.bench.client.post(f"/printer/connector/jobs/j{'f' * 5000}/ack", json={'ok': True},
                               headers=shop.bench.headers())
        assert max(len(line) for line in shop.lines()) < 2_000

    def test_an_acknowledgements_code_is_cut(self, shop):
        job_id = shop.send()
        shop.sync(IDLE)
        shop.ack(job_id, False, code='delivery.' + self.BIG, error='x')
        report = shop.report(job_id)
        assert len(json.dumps(report)) < 3_000
        assert max(len(line) for line in shop.lines()) < 2_000
