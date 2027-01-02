"""The simulated printer's prints played whole into the relay, one status document at a time:
a wait for a person is never an end, and each print is followed to its own. What one stage
number or fault code means is test_relay_printer_reading.py's."""

import pytest

from service_fakes import ALEX, Bench

from test_relay_last_ending import file_of, play, scenario, settings


def followed(name):
    """The delivery job's progress after each status document of the scenario's print."""
    bench = Bench(settings=settings(end_settle_s=0)).paired()
    found = scenario(name)
    status = {**scenario('whole_print')['idle'], **found.get('idle', {})}
    play(bench, status)
    job = bench.collected()
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    play(bench, status)                                  # as it is when the start goes
    assert bench.ack(job).status_code == 200
    reports = []
    for document in found['print']:
        bench.clock.advance(10)
        status.update(document)
        play(bench, status, file_of(job))
        reports.append(bench.relay.delivery(ALEX, job).body['progress'])
    return reports


WAITED = ['printing', 'waiting_for_person', 'printing']


@pytest.mark.parametrize('name, stages, end', [
    ('pause_resume', WAITED, 'done'),
    ('filament_runout', WAITED, 'done'),
    ('cover_open', WAITED, 'done'),
    ('plate_not_in_place', ['preparing', 'waiting_for_person', 'printing'], 'done'),
    ('error_clears', ['printing'] * 5, 'done'),
    ('error_mid_print', ['printing'] * 3, 'failed'),
])
def test_a_print_is_followed_through_its_waits_and_errors_to_its_end(name, stages, end):
    *going, last = followed(name)
    assert [(r['state'], r['stage']) for r in going] == [('running', s) for s in stages]
    assert last['state'] == end
    assert (last.get('error') or {}).get('code') == (
        'delivery.print_failed' if end == 'failed' else None)


def test_a_whole_print_shows_each_stage_and_figure_in_order():
    *going, last = followed('whole_print')
    assert [(r['stage'], r.get('printer_stage'), r.get('percent')) for r in going
            if r.get('printer_stage')] == [
        ('preparing', 'preparing_chamber', 0), ('preparing', 'homing', 0),
        ('preparing', 'cleaning_nozzle', 0), ('preparing', 'leveling_bed', 27),
        ('printing', 'printing', 27), ('printing', 'printing', 50), ('printing', 'printing', 75)]
    assert (last['state'], last['percent'], last['total_layers']) == ('done', 100, 50)


def test_a_print_begun_under_the_previous_prints_figures_ends_with_its_own():
    *going, last = followed('left_over_figures')
    assert going[0].get('layer') is None                 # 59 of 59: the print's before it
    assert (going[3]['layer'], going[3]['total_layers']) == (1, 42)
    assert (last['state'], last['total_layers']) == ('done', 42)
