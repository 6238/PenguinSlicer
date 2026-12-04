"""Phase 5's item 13, connector versions: the relay reads each connector's version from its
`User-Agent`, writes it on the connector's lines and shows it in the printer object. The version
decides nothing: no version is refused, and whether a connector is out of date is its abilities'
to say (test_relay_abilities.py)."""

import pytest

from penguin_delivery_relay.abilities import HEADER, RELAYS
from penguin_delivery_relay.service import parse_version, version_from_agent

from service_fakes import ALEX, IDLE, Bench


def agent(version):
    return {'User-Agent': f'penguinslicer-connector/{version}'} if version else {}


def ask(bench, route, version, listed=RELAYS):
    headers = dict(agent(version), Authorization=f'Bearer {bench.token}')
    headers[HEADER] = ','.join(sorted(listed))
    return {
        'sync': lambda: bench.client.post('/printer/connector/sync', json=IDLE, headers=headers),
        'ping': lambda: bench.client.get('/printer/connector/ping', headers=headers),
    }[route]()


def test_every_connector_line_carries_the_connectors_version():
    bench = Bench().paired()
    ask(bench, 'sync', '1.0.0')
    lines = bench.log.events('connector_request')
    assert lines[-1]['connector_version'] == '1.0.0'
    assert {line['connector_version'] for line in lines} == {'1.1.0', '1.0.0'}
    ask(bench, 'ping', None)
    assert bench.log.events('connector_request')[-1]['connector_version'] == 'unknown'


@pytest.mark.parametrize('version', ['١.١.٠', '１.１.０', '1.٢'])
def test_a_version_in_digits_other_than_ascii_is_not_read(version):
    assert parse_version(version) is None
    assert version_from_agent(f'penguinslicer-connector/{version}') == 'unknown'


def test_the_printer_object_names_the_version_and_its_abilities_say_whether_it_is_outdated():
    bench = Bench().paired()
    ask(bench, 'sync', '1.0.0')
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': '1.0.0', 'outdated': False}
    ask(bench, 'sync', '9.0.0', listed=())
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': '9.0.0', 'outdated': True}
