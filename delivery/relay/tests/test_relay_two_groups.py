"""Two printers at once (several printers' details, "Tests, at the lowest level": two delivery
jobs on two printers of one connector, and of two connectors): each printer holds its own job,
its own sync's word moves only its own, and neither group's page nor connector ever sees,
collects, starts, acknowledges or fetches another group's delivery job.

The contract's Relay on the fakes of service_fakes."""

import hashlib

import pytest

from penguin_delivery_relay import RelaySettings, UnknownDelivery

from relay_fakes import IDLE, running
from service_fakes import ALEX, CONNECTOR, GROUP, SAM, Bench, sliced_file
from test_relay_limits import RIO, SECOND_CONNECTOR, two_connectors

A_BYTES = b'group A sliced bytes'
B_BYTES = b'group B sliced bytes, longer'


def as_printer(bench, printer_id, snapshot=IDLE, token=None, progress=None):
    """A sync naming one printer (of the connector whose token it carries)."""
    held, bench.printer_id = bench.printer_id, printer_id
    try:
        return bench.sync(snapshot, progress=progress, token=token)
    finally:
        bench.printer_id = held


def both_sent():
    """Each group sends its own sliced file to its own printer."""
    bench, first, second = two_connectors(RelaySettings())
    printers = {GROUP: bench.printer_id}
    printers[RIO.group] = bench.printer_added(RIO, name='Lab X1', connector=SECOND_CONNECTOR)
    bench.printer_id = printers[GROUP]
    assert as_printer(bench, printers[RIO.group], token=second).status_code == 200
    jobs = {}
    for asker, data, token in ((ALEX, A_BYTES, first), (RIO, B_BYTES, second)):
        sliced = sliced_file('5e2b8c19', user=asker, data=data)
        bench.files.add(sliced, data)
        answer = bench.relay.send(asker, sliced)
        assert answer.status == 202, answer.body
        jobs[asker.group] = (answer.body['delivery']['id'], token, printers[asker.group])
    return bench, jobs


def collect(bench, token, printer_id):
    answer = as_printer(bench, printer_id, token=token)
    assert answer.status_code == 200
    return answer.get_json()['job']


def test_both_groups_hold_a_job_at_once_and_each_download_serves_its_own_bytes():
    bench, jobs = both_sent()
    for group, data in ((ALEX.group, A_BYTES), (RIO.group, B_BYTES)):
        job_id, token, printer_id = jobs[group]
        job = collect(bench, token, printer_id)
        assert job['id'] == job_id                   # each connector is handed its own
        assert job['sha256'] == hashlib.sha256(data).hexdigest()
        fetched = bench.fetch(job['download_path'])
        assert fetched.status_code == 200 and fetched.data == data


def test_a_groups_page_never_sees_the_other_groups_delivery_job():
    bench, jobs = both_sent()
    a_job, _token, _printer = jobs[ALEX.group]
    b_job, _token, _printer = jobs[RIO.group]
    for asker, other in ((ALEX, b_job), (RIO, a_job)):
        for call in (bench.relay.delivery, bench.relay.cancel, bench.relay.stop_following):
            with pytest.raises(UnknownDelivery):
                call(asker, other)
        assert bench.relay.mine(asker).body['live']['id'] != other
    assert bench.relay.printer(RIO).body['printer']['name'] == 'Lab X1'
    assert bench.relay.printer(ALEX).body['printer']['name'] == 'Shop H2S'


def test_a_groups_connector_can_neither_start_nor_acknowledge_the_other_groups_job():
    bench, jobs = both_sent()
    a_job, a_token, a_printer = jobs[ALEX.group]
    _b_job, b_token, b_printer = jobs[RIO.group]
    collect(bench, a_token, a_printer)
    collect(bench, b_token, b_printer)
    bench.token = b_token
    assert bench.start(a_job).status_code == 404
    assert bench.ack(a_job, ok=False, error='not mine').status_code == 404
    report = bench.relay.delivery(ALEX, a_job).body['progress']
    assert (report['state'], report['stage']) == ('running', 'waiting_for_connector')
    bench.token = a_token
    assert bench.start(a_job).get_json() == {'start': True, 'outcome': 'start'}


def test_a_printer_reporting_another_groups_job_id_moves_nothing_of_that_group():
    bench, jobs = both_sent()
    a_job, a_token, a_printer = jobs[ALEX.group]
    _b_job, b_token, b_printer = jobs[RIO.group]
    collect(bench, a_token, a_printer)
    bench.token = a_token
    assert bench.start(a_job).get_json()['start'] is True
    before = bench.relay.delivery(ALEX, a_job).body['progress']
    assert as_printer(bench, b_printer, running(f'sample_part-{a_job}.gcode.3mf'),
                      token=b_token).status_code == 200
    after = bench.relay.delivery(ALEX, a_job).body['progress']
    assert (after['stage'], after['sequence']) == (before['stage'], before['sequence'])


# -- two printers of one connector ----------------------------------------------------------------

def two_printers():
    """One connector with two printers of one group, both heard."""
    bench = Bench().paired()
    first = bench.printer_id
    record = bench.printer_record()
    record.update(printer='p' + '1' * 16, name='Garage H2S')
    bench.store.put(f'printer/printers/{GROUP}/{record["printer"]}.json',
                    __import__('json').dumps(record).encode())
    bench.relay._fresh_printer(GROUP, record['printer'])
    body = bench.body(IDLE)
    second_entry = dict(body['printers'][0], printer=record['printer'])
    body['printers'].append(second_entry)
    assert bench.sync_body(body).status_code == 200
    return bench, first, record['printer']


def test_two_printers_of_one_connector_each_hold_a_job_and_print_at_once():
    bench, first, second = two_printers()
    sams = sliced_file('6f3c9d20', user=SAM)
    bench.files.add(sams)
    bench.files.add(sliced_file())
    alex_job = bench.relay.send(ALEX, sliced_file(), printer=first).body['delivery']['id']
    sam_job = bench.relay.send(SAM, sams, printer=second).body['delivery']['id']
    body = bench.body(IDLE)
    body['printers'].append(dict(body['printers'][0], printer=second))
    answer = bench.sync_body(body).get_json()
    assert sorted((job['printer'], job['id']) for job in answer['jobs']) == \
        sorted([(first, alex_job), (second, sam_job)])
    # Printing the first printer's job leaves the second printer free for its own.
    assert bench.record(alex_job)['printer'] == first
    assert bench.record(sam_job)['printer'] == second
    assert bench.relay.delivery(SAM, sam_job).body['progress']['state'] == 'running'


def test_a_send_without_a_printer_named_is_refused_with_several():
    bench, first, _second = two_printers()
    bench.files.add(sliced_file())
    answer = bench.relay.send(ALEX, sliced_file())
    assert (answer.status, answer.body['code']) == (409, 'delivery.printer_not_named')
    assert bench.relay.send(ALEX, sliced_file(), printer=first).status == 202


def test_the_printers_list_names_both_printers_of_the_connector():
    bench, first, second = two_printers()
    body = bench.relay.printers(ALEX).body
    assert [p['id'] for p in body['printers']] == [second, first]    # by name
    assert {p['printer_connector']['id'] for p in body['printers']} == {CONNECTOR}
    sync = bench.sync().get_json()
    assert sorted(p['printer'] for p in sync['printers']) == sorted([first, second])
