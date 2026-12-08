"""Two groups on one relay, each with its own printer and connector: neither group's page nor
connector ever sees, collects, starts, acknowledges or fetches the other's delivery job, and a
printer that reports the other group's job id moves nothing of the other group's.

The contract's Relay on the fakes of service_fakes; the second group's pairing is
test_relay_limits.two_connectors'."""

import hashlib

import pytest

from penguin_delivery_relay import RelaySettings, UnknownDelivery

from relay_fakes import IDLE, running
from service_fakes import ALEX, sliced_file
from test_relay_limits import RIO, two_connectors

A_BYTES = b'group A sliced bytes'
B_BYTES = b'group B sliced bytes, longer'


def both_sent():
    """Each group sends its own sliced file and its connector collects it."""
    bench, first, second = two_connectors(RelaySettings())
    # Both connectors heard, the second's printer naming itself as it announced itself at the
    # offer (a sync's name is the printer's latest announcement, kept in the record).
    lab = dict(IDLE, printer=dict(IDLE['printer'], name='Lab X1'))
    assert bench.sync(lab, token=second).status_code == 200
    jobs = {}
    for asker, data, token in ((ALEX, A_BYTES, first), (RIO, B_BYTES, second)):
        sliced = sliced_file('5e2b8c19', user=asker, data=data)
        bench.files.add(sliced, data)
        answer = bench.relay.send(asker, sliced)
        assert answer.status == 202, answer.body
        jobs[asker.group] = (answer.body['delivery']['id'], token)
    return bench, jobs


def collect(bench, token):
    answer = bench.sync(token=token)
    assert answer.status_code == 200
    return answer.get_json()['job']


def test_both_groups_hold_a_job_at_once_and_each_download_serves_its_own_bytes():
    bench, jobs = both_sent()
    for group, data in ((ALEX.group, A_BYTES), (RIO.group, B_BYTES)):
        job_id, token = jobs[group]
        job = collect(bench, token)
        assert job['id'] == job_id                   # each connector is handed its own
        assert job['sha256'] == hashlib.sha256(data).hexdigest()
        fetched = bench.fetch(job['download_path'])
        assert fetched.status_code == 200 and fetched.data == data


def test_a_groups_page_never_sees_the_other_groups_delivery_job():
    bench, jobs = both_sent()
    a_job, _token = jobs[ALEX.group]
    b_job, _token = jobs[RIO.group]
    for asker, other in ((ALEX, b_job), (RIO, a_job)):
        for call in (bench.relay.delivery, bench.relay.cancel, bench.relay.stop_following):
            with pytest.raises(UnknownDelivery):
                call(asker, other)
        assert bench.relay.mine(asker).body['live']['id'] != other
    assert bench.relay.printer(RIO).body['printer']['name'] == 'Lab X1'
    assert bench.relay.printer(ALEX).body['printer']['name'] == 'Shop H2S'


def test_a_groups_connector_can_neither_start_nor_acknowledge_the_other_groups_job():
    bench, jobs = both_sent()
    a_job, a_token = jobs[ALEX.group]
    _b_job, b_token = jobs[RIO.group]
    collect(bench, a_token)
    collect(bench, b_token)
    bench.token = b_token
    assert bench.start(a_job).status_code == 404
    assert bench.ack(a_job, ok=False, error='not mine').status_code == 404
    report = bench.relay.delivery(ALEX, a_job).body['progress']
    assert (report['state'], report['stage']) == ('running', 'waiting_for_connector')
    bench.token = a_token
    assert bench.start(a_job).get_json() == {'start': True, 'outcome': 'start'}


def test_a_printer_reporting_another_groups_job_id_moves_nothing_of_that_group():
    bench, jobs = both_sent()
    a_job, a_token = jobs[ALEX.group]
    _b_job, b_token = jobs[RIO.group]
    collect(bench, a_token)
    bench.token = a_token
    assert bench.start(a_job).get_json()['start'] is True
    before = bench.relay.delivery(ALEX, a_job).body['progress']
    # The second group's printer reports a file named with the first group's job id.
    assert bench.sync(running(f'sample_part-{a_job}.gcode.3mf'), token=b_token
                      ).status_code == 200
    after = bench.relay.delivery(ALEX, a_job).body['progress']
    assert (after['stage'], after['sequence']) == (before['stage'], before['sequence'])
    assert bench.sync(IDLE, token=a_token).status_code == 200
