"""The build plate a plate was sliced for, in the relay: its word in the delivery job a connector
receives, kept across a restart, and a send refused for a connector that cannot name it."""
import dataclasses

import pytest

from penguin_delivery_relay.contract import PlateNeeds
from penguin_delivery_relay.plate_fit import build_plate_refusal
from service_fakes import AGENT, ALEX, IDLE, Bench, example, sliced_file

BEFORE_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
    name for name in AGENT['X-PenguinSlicer-Abilities'].split(',') if name != 'build_plate')})
NEEDS = PlateNeeds(material='PETG', nozzle_diameter_mm=None, nozzle_flow=None)


def needing(build_plate):
    return dataclasses.replace(NEEDS, build_plate=build_plate)


def bench_of(agent):
    bench = Bench()
    bench.agent = dict(agent)
    bench.paired()
    assert bench.sync(IDLE).status_code == 200
    return bench


def send(bench, build_plate):
    sliced = dataclasses.replace(sliced_file(), needs=needing(build_plate))
    bench.files.add(sliced)
    return bench.relay.send(ALEX, sliced)


def verdict(bench, build_plate):
    return bench.relay.printer(ALEX, plate=needing(build_plate)).body['printer']['for_plate']


def test_the_job_names_another_build_plate_and_keeps_it_across_a_restart_of_the_relay():
    bench = bench_of(AGENT)
    assert verdict(bench, 'hot_plate')['send_allowed'] is True
    assert send(bench, 'hot_plate').status == 202
    assert bench.sync(IDLE).get_json()['job']['build_plate'] == 'hot_plate'
    assert bench.log.events('send')[-1]['needs']['build_plate'] == 'hot_plate'
    later = bench.restarted()
    job = later.sync(IDLE).get_json()['job']
    assert job['build_plate'] == 'hot_plate'
    assert later.record(job['id'])['needs']['build_plate'] == 'hot_plate'


@pytest.mark.parametrize('agent', [AGENT, BEFORE_AGENT])
@pytest.mark.parametrize('build_plate', [None, 'textured_plate'])
def test_textured_pei_is_named_nowhere_and_any_connector_prints_it(agent, build_plate):
    bench = bench_of(agent)
    assert verdict(bench, build_plate)['send_allowed'] is True
    assert send(bench, build_plate).status == 202
    job = bench.sync(IDLE).get_json()['job']
    assert 'build_plate' not in job
    assert 'build_plate' not in bench.record(job['id'])['needs']


def test_another_build_plate_is_refused_for_a_connector_that_cannot_name_it():
    bench = bench_of(BEFORE_AGENT)
    answer = send(bench, 'supertack_plate')
    assert (answer.status, answer.body['code']) == (409, 'delivery.connector_needs_restart')
    assert answer.body['message'].endswith(
        'needs a restart before it can print on the build plate these parts were sliced for.')
    assert answer.body['remedy'] == 'Restart it on its computer, then send again.'
    shown = verdict(bench, 'supertack_plate')
    assert shown['send_allowed'] is False
    assert shown['refusal']['code'] == 'delivery.connector_needs_restart'
    # its connector started again with the ability: the same plate goes
    bench.agent = dict(AGENT)
    bench.sync(IDLE)
    assert verdict(bench, 'supertack_plate')['send_allowed'] is True


def test_the_contracts_example_is_the_relays_refusal():
    assert build_plate_refusal(needing('hot_plate'), can_name=False, connector_name='Shop') == \
        example('wizard-front/printer-send-connector-needs-restart.json')


def test_after_a_restart_nothing_is_refused_before_the_connector_has_said_what_it_can_do():
    bench = bench_of(AGENT)
    assert verdict(bench.restarted(), 'hot_plate')['refusal'] is None
