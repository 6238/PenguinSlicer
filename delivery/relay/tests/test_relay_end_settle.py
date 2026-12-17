"""How a print stopped at the printer's screen is read when its cancelling code comes after
the end (deliveries.END_SETTLE_SECONDS), and the second real print of Sat 2026-12-05 replayed
through the relay, its values only: a pause on a fault while the printer prepared, a resume
at the printer, a second pause, and a stop at the screen whose 0x0300400C came 4.6 s after
FAILED. Every step is on the fake clock."""

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import deliveries as dl

from service_fakes import ALEX, CONNECTOR, GROUP, H2S_SERIAL, IDLE, Bench, running

SETTLE = dl.END_SETTLE_SECONDS
#: The health reports that stood through the print: 0500-0200-0003-000A (an empty sentence in
#: the tables) and 0300-9600-0003-0001 ("The front door is open.").
STANDING = [{'attr': 83886592, 'code': 196618}, {'attr': 50370048, 'code': 196609}]
#: The health report the first pause added: 0500-0400-0002-0043.
CAMERA = {'attr': 83887104, 'code': 131139}


@pytest.fixture
def bench():
    settings = RelaySettings(status_per_minute=10 ** 6, progress_per_minute=10 ** 6,
                             syncs_per_minute=10 ** 6, connector_requests_per_minute=10 ** 6)
    assert settings.end_settle_s == SETTLE == 15
    return Bench(settings=settings).paired()


def file_of(job):
    return f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'


def report(bench, job, main, **fields):
    """One sync carrying the printer's report as the H2S sent it, `main` the connector's
    reading of `gcode_state`."""
    file = file_of(job)
    printer_report = {'command': 'push_status', 'subtask_name': file[:-len('.gcode.3mf')],
                      'mc_percent': 0, 'layer_num': 0, 'total_layer_num': 74,
                      'mc_remaining_time': 18, 'hms': STANDING, **fields}
    snapshot = dict(running(file, 0, layer=0, layers=74, remaining=18), state=main,
                    printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=printer_report, printer_report_cut=False)
    answer = bench.sync(snapshot)
    assert answer.status_code == 200, answer.get_json()


def progress(bench, job):
    return bench.relay.delivery(ALEX, job).body['progress']


def at(bench, job):
    p = progress(bench, job)
    return p['state'], p['stage'], (p.get('printer_fault') or {}).get('code')


def started(bench):
    """A delivery job collected, uploaded, allowed to start and acknowledged, the printer
    not yet reporting it: what the replay's first report follows."""
    job = bench.collected()
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    assert bench.sync().status_code == 200
    assert bench.ack(job).status_code == 200
    return job


def test_the_second_print_of_sat_2026_12_05_replayed(bench):
    job = started(bench)
    report(bench, job, 'running', gcode_state='RUNNING', stg_cur=13, print_error=0,
           fail_reason='0')
    # Homing: the printer prepares (its stage's class), whatever its main state says.
    assert at(bench, job) == ('running', 'preparing', None)
    # 20:55:53 UTC: a pause while homing, the stage unchanged, a fault and a health report.
    bench.clock.advance(76)
    report(bench, job, 'paused', gcode_state='PAUSE', stg_cur=13, print_error=0x05008086,
           fail_reason='0', hms=[*STANDING, CAMERA])
    assert at(bench, job) == ('running', 'waiting_for_person', '0500-8086')
    fault = progress(bench, job)['printer_fault']
    assert fault['message'].startswith('Toolhead Camera is dirty')
    assert fault['hint'] == 'This can also mean that something is still on the plate.'
    bench.clock.advance(1.3)
    report(bench, job, 'paused', gcode_state='PAUSE', stg_cur=13, print_error=0x05008086,
           fail_reason='83918982', hms=[*STANDING, CAMERA])
    assert at(bench, job) == ('running', 'waiting_for_person', '0500-8086')
    # Resumed at the printer's screen.
    bench.clock.advance(115)
    report(bench, job, 'running', gcode_state='RUNNING', stg_cur=13, print_error=0,
           fail_reason='0')
    assert at(bench, job) == ('running', 'preparing', None)
    # The second pause.
    bench.clock.advance(20)
    report(bench, job, 'paused', gcode_state='PAUSE', stg_cur=13, print_error=0x0500808C,
           fail_reason='83918988')
    assert at(bench, job) == ('running', 'waiting_for_person', '0500-808C')
    # Stopped at the screen: FAILED with no code, held; the stage -1, held.
    bench.clock.advance(15.4)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=13, print_error=0,
           fail_reason='83918988')
    assert at(bench, job) == ('running', 'waiting_for_person', '0500-808C')
    # Still live, so the connector's syncs are not held: the next report comes at once.
    assert bench.relay.may_hold((GROUP, bench.printer_id), {'state': 'error'}, None, None) is False
    bench.clock.advance(1.2)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=-1, print_error=0,
           fail_reason='83918988')
    bench.relay.tick()
    assert progress(bench, job)['state'] == 'running'
    # 0x0300400C 4.6 s after FAILED: the print was stopped at the printer.
    bench.clock.advance(3.4)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=-1, print_error=0x0300400C,
           fail_reason='83918988')
    final = progress(bench, job)
    assert (final['state'], final['stopped_by'], final['printer_fault']) == (
        'cancelled', {'kind': 'printer'}, None)
    assert 'error' not in final
    record = bench.record(job)
    assert (record['ended'], record['stopped_by']) == ('cancelled', {'kind': 'printer'})
    last = bench.relay.printer(ALEX).body['printer']['last_print']
    assert (last['ended'], last['stopped_by'], last['printer_fault']) == (
        'stopped', {'kind': 'printer'}, None)


def failed_while_waiting(bench):
    job = bench.printing(percent=0)
    report(bench, job, 'paused', gcode_state='PAUSE', stg_cur=13, print_error=0x0500808C)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=13, print_error=0)
    return job


def test_an_end_with_no_cancelling_code_is_decided_when_the_settle_is_over_and_not_before(
        bench):
    job = failed_while_waiting(bench)
    bench.clock.advance(SETTLE - 0.1)
    bench.relay.tick()
    assert progress(bench, job)['state'] == 'running'
    bench.clock.advance(0.1)
    bench.relay.tick()
    final = progress(bench, job)
    # The rule's verdict from when the end was first shown: the wait it ended in, and the
    # standing health report as the fault (a print error of 0 is none).
    assert (final['state'], final['error']['code']) == (
        'failed', 'delivery.print_ended_while_waiting')
    assert final['printer_fault']['code'] == '0500-0200-0003-000A'


def test_a_later_report_past_the_settle_decides_it_too(bench):
    job = failed_while_waiting(bench)
    bench.clock.advance(SETTLE)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=-1, print_error=0)
    assert progress(bench, job)['error']['code'] == 'delivery.print_ended_while_waiting'


def test_a_cancelling_code_with_the_end_is_read_at_once(bench):
    job = bench.printing(percent=0)
    report(bench, job, 'error', gcode_state='FAILED', stg_cur=-1, print_error=0x0300400C)
    assert progress(bench, job)['stopped_by'] == {'kind': 'printer'}


def test_a_cancelling_code_in_a_report_that_no_longer_names_the_print_is_still_its_stop(bench):
    job = failed_while_waiting(bench)
    snapshot = dict(IDLE, state='error', printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report={'gcode_state': 'FAILED', 'stg_cur': -1,
                                    'print_error': 0x0300400C, 'hms': []},
                    printer_report_cut=False)
    assert bench.sync(snapshot).status_code == 200
    assert progress(bench, job)['stopped_by'] == {'kind': 'printer'}


def test_a_print_that_goes_on_after_a_failed_report_is_not_ended(bench):
    job = failed_while_waiting(bench)
    report(bench, job, 'running', gcode_state='RUNNING', stg_cur=0, print_error=0)
    bench.clock.advance(SETTLE)
    bench.relay.tick()
    assert at(bench, job)[:2] == ('running', 'printing')


def test_a_finished_print_is_never_held(bench):
    job = bench.printing(percent=0)
    report(bench, job, 'finished', gcode_state='FINISH', stg_cur=-1, mc_percent=100)
    assert progress(bench, job)['state'] == 'done'


def test_a_fault_that_comes_after_the_end_is_kept_and_one_that_clears_is_not_lost(bench):
    job = bench.printing(percent=0)
    report(bench, job, 'error', gcode_state='FAILED', print_error=0, hms=[])
    bench.clock.advance(1)
    report(bench, job, 'error', gcode_state='FAILED', print_error=0x07008011, hms=[])
    bench.clock.advance(1)
    report(bench, job, 'error', gcode_state='FAILED', print_error=0, hms=STANDING)
    bench.clock.advance(SETTLE - 2)                  # 15 s after the first FAILED
    bench.relay.tick()
    final = progress(bench, job)
    assert (final['state'], final['error']['code'], final['printer_fault']['code']) == (
        'failed', 'delivery.print_failed', '0700-8011')
    assert '0700-8011' in final['error']['detail']
