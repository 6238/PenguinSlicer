"""The moment several printers ships (several printers' details, "The moment this ships"): the
paired-printer record of before becomes a printer connector record and a printer record, each
delivery job record gains `printer`, the moved fields are copied again at the end of the overlap
and the record of before is removed; a connector without `several_printers` is answered with no
job, its printer reads `connector_needs_restart`, and its jobs not started end with
`delivery.connector_needs_restart`.

The contract's Relay on the fakes of service_fakes, on the fake clock."""

import dataclasses
import json

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import outage as og

from service_fakes import AGENT, ALEX, CONNECTOR, GROUP, IDLE, KEY, Bench, MemoryStore, sliced_file

PAIRED_AT = '2026-11-28T18:00:00Z'
LEGACY = {
    'format': 1, 'group': GROUP, 'connector': CONNECTOR, 'printer_name': 'Bambu Lab H2S',
    'printer_model': 'H2S', 'printer_serial': '0938ABCD00004F2A',
    'paired_by': {'user_key': ALEX.user_key, 'name': 'Alex Chen'}, 'paired_at': PAIRED_AT,
    'code_hash': None, 'token_collected_at': '2026-11-28T18:00:10Z',
    'token_key': '0123456789abcdef', 'silent_since': None, 'connector_os': 'Windows',
    'last_ending': None,
}
PRINTER = og.printer_id(GROUP, CONNECTOR, PAIRED_AT)
OLD_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': 'fault_codes,print_stop'})


def legacy_bench(record=None, delivery=None, overlap=False):
    store = MemoryStore()
    store.put(f'printer/paired/{GROUP}.json', json.dumps(record or LEGACY).encode())
    if delivery is not None:
        store.put(f'printer/deliveries/{GROUP}/{delivery["id"]}.json',
                  json.dumps(delivery).encode())
    settings = RelaySettings(end_settle_s=0.0, overlap_s=120.0 if overlap else 0.0)
    bench = Bench(store=store, settings=settings, overlap=overlap)
    bench.token = bench.relay.issue_token(CONNECTOR, GROUP, PAIRED_AT)
    bench.printer_id = PRINTER
    return bench


def test_the_record_of_before_becomes_two_records_with_the_id_of_the_rule_as_built():
    bench = legacy_bench()
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['id'], printer['name'], printer['serial_end']) == (
        PRINTER, 'Bambu Lab H2S', '4F2A')
    connector = bench.connector_record()
    assert (connector['name'], connector['state'], connector['upgraded_printer']) == (
        "Alex Chen's Windows computer", 'paired', PRINTER)
    record = bench.printer_record()
    assert (record['state'], record['model'], record['nozzles']) == (
        'added', 'Bambu Lab H2S', [])
    assert '0938ABCD' not in json.dumps([connector, record])
    [line] = bench.log.events('printer_record_upgraded')
    assert (line['connector'], line['printer']) == (CONNECTOR, PRINTER)
    # The connector's token of before goes on working.
    assert bench.sync().status_code == 200


def test_a_computer_whose_system_is_not_known_is_named_by_who_paired_it():
    bench = legacy_bench(dict(LEGACY, connector_os=None))
    bench.relay.printer(ALEX)
    assert bench.connector_record()['name'] == "Alex Chen's computer"


def test_a_delivery_job_record_of_before_gains_its_printer():
    job = {'format': 1, 'id': 'j0000abcd', 'group': GROUP, 'connector': CONNECTOR,
           'slice': '5e2b8c19', 'file': 'x.gcode.3mf', 'sha256': '0' * 64, 'download': '1' * 32,
           'sent_at': '2026-11-28T18:10:00Z', 'sender': {'user_key': ALEX.user_key,
                                                         'name': 'Alex Chen'},
           'ended': 'done', 'ended_at': '2026-11-28T18:11:00Z', 'final_report': {}}
    bench = legacy_bench(delivery=job)
    bench.relay.printer(ALEX)
    assert bench.record('j0000abcd')['printer'] == PRINTER


def test_the_record_of_before_is_removed_at_the_end_of_the_overlap_with_late_changes_copied():
    bench = legacy_bench(overlap=True)
    bench.relay.printer(ALEX)
    late = dict(LEGACY, printer_lost_at='2026-11-28T18:30:00Z')
    bench.store.put(f'printer/paired/{GROUP}.json', json.dumps(late).encode())
    bench.relay.tick()
    assert f'printer/paired/{GROUP}.json' in bench.store.records       # the overlap goes on
    bench.clock.advance(121)
    bench.relay.tick()
    assert f'printer/paired/{GROUP}.json' not in bench.store.records
    assert bench.printer_record()['printer_lost_at'] == '2026-11-28T18:30:00Z'
    assert bench.log.events('paired_printer_record_removed')


def test_a_removal_the_store_refuses_is_tried_again():
    bench = legacy_bench()
    bench.relay.printer(ALEX)
    real_delete = bench.store.delete
    refused = []

    def delete(name):
        if name.startswith('printer/paired/') and not refused:
            refused.append(name)
            from penguin_delivery_relay import StoreUnavailable
            raise StoreUnavailable('refused once')
        return real_delete(name)

    bench.store.delete = delete
    bench.relay.tick()
    assert f'printer/paired/{GROUP}.json' in bench.store.records
    bench.relay.tick()
    assert f'printer/paired/{GROUP}.json' not in bench.store.records


def test_an_upgrade_the_store_refuses_is_tried_again_at_the_tick():
    bench = legacy_bench()
    bench.store.fail_writes = True
    bench.relay.printer(ALEX)
    assert bench.log.events('record_write_failed')
    bench.store.fail_writes = False
    bench.relay.tick()
    assert bench.printer_record()['state'] == 'added'


# -- a connector without several_printers ------------------------------------------------------------

def test_a_connector_without_several_printers_needs_a_restart():
    bench = Bench().paired()
    queued = bench.send()
    bench.agent = dict(OLD_AGENT)
    answer = bench.sync()
    assert answer.status_code == 200 and answer.get_json()['job'] is None
    report = bench.relay.delivery(ALEX, queued).body['progress']
    assert (report['state'], report['error']['code']) == (
        'failed', 'delivery.connector_needs_restart')
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'offline'
    assert printer['outage'] == og.connector_case(og.CONNECTOR_NEEDS_RESTART)
    listed = bench.relay.printers(ALEX).body['printers'][0]
    assert listed['outage']['case'] == 'connector_needs_restart'
    [line] = bench.log.events('printer_case')
    assert line['case'] == 'connector_needs_restart'
    # A send while the case stands is refused at once, never accepted to end at the next sync.
    sliced = sliced_file('a1b2c3d4')
    bench.files.add(sliced)
    refused = bench.relay.send(ALEX, sliced)
    assert (refused.status, refused.body['code']) == (409, 'delivery.connector_needs_restart')
    assert refused.body['remedy'] == 'Restart the printer connector on its computer, then send again.'
    # Once restarted with the new code, it is as before.
    bench.agent = dict(AGENT)
    assert bench.sync().status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'


def test_a_print_going_stays_live_across_the_restart():
    bench = Bench().paired()
    job = bench.printing()
    bench.agent = dict(OLD_AGENT)
    bench.sync()
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'running'


def test_a_legacy_printer_is_assigned_its_id():
    bench = legacy_bench()
    held, bench.printer_id = bench.printer_id, None
    body = bench.body(IDLE)
    body['printers'] = [{'printer': None, 'state': 'idle', 'model': 'H2S'}]
    answer = bench.sync_body(body).get_json()
    assert answer['assign'] == {'printer': held}
