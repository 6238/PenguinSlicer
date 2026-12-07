"""The relay offers, preselects, warns and refuses the filament source (PR-14, T14.1; the
design of Thu 2026-12-03, "Choosing the filament source"; contracts/wizard-front-server.md,
"The printer object: the nozzle, the filament sources and the verdict on a plate" and "The
send names its filament source"; contracts/connector-relay.md, "The filament source of a
job").

The rules themselves are tested on `plate_fit` alone (test_relay_plate_fit.py); here, that the
printer's status and the send use them with the connector's ability, that the job and the
record carry the source named, and the one line written when the printer draws from another.
The printer's forms here are those the spec's table believes (none seen from the H2S yet)."""

import dataclasses

import pytest

from penguin_delivery_relay import PlateNeeds
from penguin_delivery_relay import records as rec

from service_fakes import AGENT, ALEX, GROUP, IDLE, Bench, reported, running, sliced_file

#: A connector that starts from a chosen source: every ability the relay lists,
#: `filament_sources` among them.
CHOOSING_AGENT = dict(AGENT)
assert 'filament_sources' in CHOOSING_AGENT['X-PenguinSlicer-Abilities'].split(',')
#: A connector that passes on the printer's report but cannot start from a chosen source: one
#: left running across this deploy.
NOT_CHOOSING_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
    name for name in AGENT['X-PenguinSlicer-Abilities'].split(',')
    if name != 'filament_sources')})

PETG = PlateNeeds(material='PETG', nozzle_diameter_mm=None, nozzle_flow=None)
EXTERNAL = {'kind': 'external'}
SLOT_0 = {'kind': 'ams', 'unit': 0, 'slot': 0}
SLOT_1 = {'kind': 'ams', 'unit': 0, 'slot': 1}
SLOT_2 = {'kind': 'ams', 'unit': 0, 'slot': 2}
UUID = '0123456789ABCDEF0123456789ABCDEF'
PLA_NOT_PETG = ("The printer reports this spool as PLA, but the plate was sliced for PETG. "
                "Load PETG, or correct the material on the printer's screen.")


def with_sources(snapshot=IDLE, tray_now='254'):
    """The snapshot with the printer's report holding the external spool (PLA, no tag) and an AMS of three slots: PETG identified, empty, PETG identified. The forms
    are the believed ones (the plain `vt_tray` and `ams`)."""
    snapshot = reported(snapshot)
    report = dict(snapshot['printer_report'])
    report['vt_tray'] = {'id': '254', 'tray_type': 'PLA', 'tray_color': '000000FF'}
    report['ams'] = {'tray_now': tray_now, 'tray_exist_bits': '5', 'ams': [
        {'id': '0', 'tray': [{'id': '0', 'tray_type': 'PETG', 'tray_uuid': UUID},
                             {'id': '1'},
                             {'id': '2', 'tray_type': 'PETG', 'tray_uuid': UUID}]}]}
    return dict(snapshot, printer_report=report)


@pytest.fixture
def bench():
    bench = Bench()
    bench.agent = dict(CHOOSING_AGENT)
    bench.paired()
    assert bench.sync(with_sources()).status_code == 200
    return bench


def needing(needs, **more):
    sliced = dataclasses.replace(sliced_file(**more), needs=needs)
    return sliced


def send(bench, print_from=None, needs=PETG):
    sliced = needing(needs)
    bench.files.add(sliced)
    return bench.relay.send(ALEX, sliced, print_from=print_from)


def verdict(bench, needs=PETG):
    return bench.relay.printer(ALEX, plate=needs).body['printer']


def test_the_status_preselects_and_warns_for_a_plate(bench):
    printer = verdict(bench)
    assert [(s['place'], s['choosable'], s['reason']) for s in printer['filament_sources']] == [
        (EXTERNAL, True, None), (SLOT_0, True, None),
        (SLOT_1, False, 'This slot is empty.'), (SLOT_2, True, None)]
    assert printer['for_plate'] == {
        'print_from': SLOT_0, 'send_allowed': True, 'refusal': None,
        'warnings': [{'place': EXTERNAL,
                      'message': PLA_NOT_PETG}]}


def test_a_send_names_its_source_and_the_connector_is_given_it(bench):
    answer = send(bench, SLOT_2)
    assert answer.status == 202
    job = bench.sync(with_sources()).get_json()['job']
    assert job['print_from'] == SLOT_2
    assert bench.record(job['id'])['print_from'] == SLOT_2
    assert bench.record(job['id'])['needs'] == {
        'material': 'PETG', 'nozzle_diameter_mm': None, 'nozzle_flow': None}


def test_a_send_with_a_warning_is_accepted(bench):
    assert send(bench, EXTERNAL).status == 202
    job = bench.sync(with_sources()).get_json()['job']
    assert job['print_from'] == EXTERNAL


def test_a_send_naming_no_source_is_as_today(bench):
    assert send(bench, None, needs=None).status == 202
    job = bench.sync(with_sources()).get_json()['job']
    assert 'print_from' not in job
    record = bench.record(job['id'])
    assert 'print_from' not in record and 'needs' not in record


@pytest.mark.parametrize('print_from, code', [
    ({'kind': 'ams', 'unit': 1, 'slot': 0}, 'delivery.filament_source_gone'),
    (SLOT_1, 'delivery.filament_source_empty'),
    ({'kind': 'ams', 'unit': True, 'slot': 0}, 'delivery.filament_source_unnamable'),
])
def test_each_refusal_of_a_send_with_its_code(bench, print_from, code):
    answer = send(bench, print_from)
    assert (answer.status, answer.body['code']) == (409, code)
    assert 'where' not in answer.body
    assert bench.log.events('send')[-1]['status'] == 409
    assert not bench.store.list(rec.deliveries_prefix(GROUP))


def test_the_nozzle_is_refused_before_the_source(bench):
    needs = PlateNeeds('PETG', 0.6, 'high_flow')
    snapshot = with_sources()
    snapshot['printer_report'].update(nozzle_diameter=0.4, nozzle_type='HH01')
    bench.sync(snapshot)
    assert send(bench, SLOT_1, needs=needs).body['code'] == 'delivery.nozzle_mismatch'


def test_no_sources_reported_gives_no_choice_and_a_send_as_today():
    bench = Bench()
    bench.agent = dict(CHOOSING_AGENT)
    bench.paired()
    bench.sync(IDLE)
    printer = verdict(bench)
    assert printer['filament_sources'] is None
    assert (printer['for_plate']['print_from'], printer['for_plate']['warnings']) == (None, [])
    assert send(bench, None).status == 202


def test_an_offline_connector_offers_no_source_for_a_plate(bench):
    """The reading still holds the sources of the last report; the printer object shows none,
    so none is preselected or warned about."""
    bench.clock.advance(154)
    printer = verdict(bench)
    assert printer['state'] == 'offline'
    assert printer['filament_sources'] is None
    assert (printer['for_plate']['print_from'], printer['for_plate']['warnings']) == (None, [])


def test_a_connector_without_the_ability():
    """It lists `fault_codes` but not `filament_sources`, with an AMS reported: its slots
    are not choosable with the reason, a slot of the plate's material loaded is not
    preselected, a send naming it is unnamable, and a send naming the external spool goes
    with no `print_from` in the job."""
    bench = Bench()
    bench.agent = dict(NOT_CHOOSING_AGENT)
    assert 'fault_codes' in bench.agent['X-PenguinSlicer-Abilities']
    bench.paired()
    bench.sync(with_sources(tray_now='0'))            # slot 0, PETG, loaded
    printer = verdict(bench)
    cannot = 'The printer connector cannot start a print from this unit.'
    assert [(s['choosable'], s['reason']) for s in printer['filament_sources']] == [
        (True, None), (False, cannot), (False, cannot), (False, cannot)]
    assert printer['filament_sources'][1]['loaded'] is True
    assert printer['for_plate']['print_from'] is None
    assert printer['for_plate']['warnings'] == [
        {'place': EXTERNAL, 'message': PLA_NOT_PETG}]
    answer = send(bench, SLOT_0)
    assert (answer.status, answer.body['code']) == (409, 'delivery.filament_source_unnamable')
    assert send(bench, EXTERNAL).status == 202
    job = bench.sync(with_sources(tray_now='0')).get_json()['job']
    assert 'print_from' not in job


def test_the_job_keeps_its_source_across_a_restart_of_the_relay(bench):
    assert send(bench, SLOT_2).status == 202
    later = bench.restarted()
    job = later.sync(with_sources()).get_json()['job']
    assert job['print_from'] == SLOT_2
    assert later.record(job['id'])['print_from'] == SLOT_2


def test_the_connector_finding_the_slot_empty_at_the_start_fails_the_job(bench):
    """The connector's acknowledgement `delivery.filament_source_empty_at_start` (its one look
    after the start gate): a final report at the stage `starting`, in the contract's words."""
    assert send(bench, SLOT_2).status == 202
    job = bench.sync(with_sources()).get_json()['job']['id']
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    detail = ('ams unit 0 slot 2 reports no tray_type at the start; no start command sent; '
              'the file was removed from the printer')
    assert bench.ack(job, ok=False, error=detail,
                     code='delivery.filament_source_empty_at_start').status_code == 200
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['state'] == 'failed'
    error = report['error']
    assert (error['code'], error['retryable'], error['where']) == (
        'delivery.filament_source_empty_at_start', True, {'stage': 'starting'})
    assert error['message'] == ('The slot chosen to print from held no spool when the print '
                                'was about to start, so the print was not started.')


def test_the_connector_refusing_the_source_before_the_upload_fails_the_job(bench):
    """The connector's acknowledgement `delivery.filament_source_unnamable`: a place its
    start cannot name, refused before the upload."""
    assert send(bench, SLOT_2).status == 202
    job = bench.sync(with_sources()).get_json()['job']['id']
    assert bench.ack(job, ok=False, error='print_from of another shape',
                     code='delivery.filament_source_unnamable').status_code == 200
    error = bench.relay.delivery(ALEX, job).body['progress']['error']
    assert (error['code'], error['retryable']) == ('delivery.filament_source_unnamable', False)


def started(bench, print_from, *, tray_now):
    """A delivery job naming `print_from`, collected, uploaded, started and shown printing
    with the printer's report saying `tray_now` is loaded. Returns its id."""
    assert send(bench, print_from).status == 202
    job = bench.sync(with_sources()).get_json()['job']['id']
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    assert bench.sync(with_sources(tray_now=tray_now)).status_code == 200
    assert bench.ack(job).status_code == 200
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    for percent in (38, 39, 40):
        assert bench.sync(with_sources(running(file, percent), tray_now=tray_now)) \
            .status_code == 200
    return job


def test_a_start_drawing_from_another_source_writes_one_line(bench):
    job = started(bench, SLOT_2, tray_now='0')
    lines = bench.log.events('filament_source_not_used')
    assert len(lines) == 1
    assert lines[0]['delivery'] == job
    assert (lines[0]['named'], lines[0]['loaded']) == (SLOT_2, SLOT_0)
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'running'


def test_a_start_drawing_from_the_source_named_writes_none(bench):
    started(bench, SLOT_2, tray_now='2')
    assert bench.log.events('filament_source_not_used') == []


def test_a_source_loaded_before_the_print_goes_is_not_compared(bench):
    """While the print is being started the printer may still be loading the filament: the
    look is made once the delivery job is printing."""
    assert send(bench, SLOT_2).status == 202
    job = bench.sync(with_sources(tray_now='0')).get_json()['job']['id']
    bench.uploading(job)
    assert bench.sync(with_sources(tray_now='0')).status_code == 200
    assert bench.log.events('filament_source_not_used') == []
