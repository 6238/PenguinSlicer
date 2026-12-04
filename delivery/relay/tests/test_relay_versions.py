"""Phase 5's item 13, connector versions: the relay reads each connector's version from its
`User-Agent`, writes it on the connector's lines, shows it in the printer object, and refuses a
connector below `RelaySettings.oldest_connector_version`, which is None (refusing nothing) unless
set."""

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay.service import parse_version, version_from_agent

from service_fakes import ALEX, CODE, CONNECTOR, IDLE, Bench


def agent(version):
    return {'User-Agent': f'penguincam-printer/{version}'} if version else {}


def ask(bench, route, version, job='j00000000'):
    headers = dict(agent(version), Authorization=f'Bearer {bench.token}')
    return {
        'sync': lambda: bench.client.post('/printer/connector/sync', json=IDLE, headers=headers),
        'ack': lambda: bench.client.post(f'/printer/connector/jobs/{job}/ack', json={'ok': True},
                                         headers=headers),
        'start': lambda: bench.client.post(f'/printer/connector/jobs/{job}/start',
                                           json={'instance': 'x'}, headers=headers),
        'ping': lambda: bench.client.get('/printer/connector/ping', headers=headers),
        'pair': lambda: bench.client.post('/printer/connector/pair',
                                          json={'code': CODE, 'connector': CONNECTOR},
                                          headers=agent(version)),
    }[route]()


def test_every_connector_line_carries_the_connectors_version():
    bench = Bench().paired()
    ask(bench, 'sync', '1.0.0')
    lines = bench.log.events('connector_request')
    assert lines[-1]['connector_version'] == '1.0.0'
    assert {line['connector_version'] for line in lines} == {'1.1.0', '1.0.0'}
    ask(bench, 'ping', None)
    assert bench.log.events('connector_request')[-1]['connector_version'] == 'unknown'


def test_by_default_no_connector_is_refused_for_its_version():
    bench = Bench().paired()
    assert RelaySettings().oldest_connector_version is None
    for version in ('0.1.0', '1.0.0', None):
        assert ask(bench, 'sync', version).status_code == 200


@pytest.mark.parametrize('route', ['sync', 'ack', 'start', 'ping', 'pair'])
def test_a_connector_below_the_oldest_version_is_refused_on_every_route_with_a_token_and_the_offer(
        route):
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    answer = ask(bench, route, '1.0.9')
    assert answer.status_code == 403
    assert answer.get_json() == {'error': 'outdated', 'version': '1.0.9', 'oldest': '1.1.0'}
    line = bench.log.events('connector_request')[-1]
    assert (line['route'], line['status'], line['code'], line['connector_version']) == (
        route, 403, 'outdated', '1.0.9')


def test_the_fetch_of_a_sliced_file_is_not_refused_for_the_connectors_version():
    """The fetch carries no token and names no connector: its address is its whole authority.
    A connector below the oldest version is never handed a delivery job (its sync is refused),
    and one that holds a job from before the setting was raised fetches it."""
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    job = bench.collected()
    download = bench.record(job)['download']
    answer = bench.client.get(f'/printer/download/{job}/{download}', headers=agent('1.0.9'))
    assert answer.status_code == 200
    assert bench.log.events('connector_request')[-1]['connector_version'] == '1.0.9'


def test_a_refused_connector_changes_nothing():
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    bench.clock.advance(100)
    ask(bench, 'sync', '1.0.0')
    bench.clock.advance(21)
    # Not heard: the refused sync did not keep the printer online.
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'offline'


@pytest.mark.parametrize('version', ['1.0.9.9', '1.0.9.0', '1.0'])
def test_a_four_part_or_short_version_below_the_oldest_is_refused(version):
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    answer = ask(bench, 'sync', version)
    assert answer.status_code == 403
    assert answer.get_json()['error'] == 'outdated'


@pytest.mark.parametrize('route', ['sync', 'ack', 'start', 'ping'])
def test_the_version_is_checked_before_the_token(route):
    """An outdated connector whose token is no longer valid is told it is outdated, not to
    pair again: pairing again would not make it new enough."""
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    bench.token = 'not-a-token'
    answer = ask(bench, route, '1.0.9')
    assert answer.status_code == 403
    assert answer.get_json()['error'] == 'outdated'


@pytest.mark.parametrize('version', ['١.١.٠', '１.１.０', '1.٢'])
def test_a_version_in_digits_other_than_ascii_is_not_read(version):
    assert parse_version(version) is None
    assert version_from_agent(f'penguincam-printer/{version}') == 'unknown'


@pytest.mark.parametrize('version', ['1.1.0', '1.1', '1.1.0.0', '1.2.0', '2.0', None])
def test_a_connector_at_or_above_the_oldest_version_or_naming_none_passes(version):
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    assert ask(bench, 'sync', version).status_code == 200


def test_an_oldest_version_that_is_not_one_refuses_nothing():
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='latest')).paired()
    assert ask(bench, 'sync', '0.0.1').status_code == 200


def test_the_printer_object_names_the_version_and_whether_it_is_outdated():
    bench = Bench().paired()
    ask(bench, 'sync', '1.0.0')
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': '1.0.0', 'outdated': True}
    ask(bench, 'sync', '1.1.0')
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': '1.1.0', 'outdated': False}


def test_a_restart_keeps_the_relays_settings_unless_the_deploy_brings_others():
    """The test bench's restart: a refusal set before it is still in force after it, and a
    deploy that lowers the setting says so."""
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version='1.1.0')).paired()
    after = bench.restarted()
    after.relay._started_at = bench.clock.now()
    assert ask(after, 'sync', '1.0.9').status_code == 403
    lowered = after.restarted(RelaySettings(dev=True))
    lowered.relay._started_at = bench.clock.now()
    assert ask(lowered, 'sync', '1.0.9').status_code == 200
