"""Phase 5's item 13, the connectors' versions with both halves together: the relay tells the
connector built here apart from the connector made for the previous version by the `User-Agent`
each sends, keeps the version on its lines and in the printer object, and decides nothing by
it: a connector is out of date when it lacks an ability the relay lists (T3.1). T3.3 turns this
file into the test of abilities across the two halves."""

from penguin_delivery_connector import USER_AGENT, VERSION
from penguin_delivery_relay import abilities

from previous_connector import PREVIOUS_VERSION
from service_fakes import ALEX, IDLE, Bench

PREVIOUS_AGENT = f'penguincam-printer/{PREVIOUS_VERSION}'


def sync_as(bench, agent, listed=None):
    headers = {'User-Agent': agent, 'Authorization': f'Bearer {bench.token}'}
    if listed is not None:
        headers[abilities.HEADER] = abilities.write(listed)
    return bench.client.post('/printer/connector/sync', json=IDLE, headers=headers)


def test_the_connector_built_here_names_its_version():
    assert USER_AGENT == f'penguinslicer-connector/{VERSION}'
    assert PREVIOUS_VERSION != VERSION


def test_the_relay_shows_the_previous_connector_outdated_and_one_listing_its_abilities_not():
    bench = Bench().paired()
    assert sync_as(bench, PREVIOUS_AGENT).status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': PREVIOUS_VERSION, 'outdated': True}
    assert sync_as(bench, USER_AGENT, abilities.RELAYS).status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': VERSION, 'outdated': False}
