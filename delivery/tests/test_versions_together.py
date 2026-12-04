"""Phase 5's item 13, the connectors' versions with both halves together: the relay tells the
connector built here apart from the connector made for the previous version by the `User-Agent`
each sends, and a connector of the previous version that the relay refuses as outdated reads
the refusal as a plain `403`, backs off, keeps its token, and goes on once a relay accepts
it again."""

from penguin_delivery_connector import USER_AGENT, VERSION
from penguin_delivery_relay import RelaySettings

from previous_connector import PREVIOUS_VERSION, PreviousVersionClient
from service_fakes import ALEX, IDLE, Bench
from test_deploys_together import DeployShop

CURRENT = RelaySettings().current_connector_version
PREVIOUS_AGENT = f'penguincam-printer/{PREVIOUS_VERSION}'


def sync_as(bench, agent):
    return bench.client.post('/printer/connector/sync', json=IDLE, headers={
        'User-Agent': agent, 'Authorization': f'Bearer {bench.token}'})


def test_the_connector_built_here_is_the_version_the_relay_calls_current():
    assert VERSION == CURRENT
    assert USER_AGENT == f'penguinslicer-connector/{CURRENT}'
    assert PREVIOUS_VERSION != VERSION


def test_the_relay_shows_the_previous_connector_outdated_and_this_one_not():
    bench = Bench().paired()
    assert sync_as(bench, PREVIOUS_AGENT).status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': PREVIOUS_VERSION, 'outdated': True}
    assert sync_as(bench, USER_AGENT).status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'version': VERSION, 'outdated': False}


def test_the_oldest_version_set_to_the_current_one_refuses_the_previous_connector_only():
    bench = Bench(settings=RelaySettings(dev=True, oldest_connector_version=CURRENT)).paired()
    refused = sync_as(bench, PREVIOUS_AGENT)
    assert refused.status_code == 403
    assert refused.get_json() == {'error': 'outdated', 'version': PREVIOUS_VERSION,
                                  'oldest': CURRENT}
    assert sync_as(bench, USER_AGENT).status_code == 200


def test_a_previous_connector_refused_as_outdated_backs_off_and_goes_on_when_accepted(tmp_path):
    shop = DeployShop(tmp_path, PreviousVersionClient,
                      settings=RelaySettings(dev=True, oldest_connector_version=CURRENT))
    token = shop.config.token
    for _ in range(600):                                # ten minutes of refusals
        shop.advance(1)
        shop.loop.tick()
    refusals = [line for line in shop.bench.log.events('connector_request')
                if line.get('code') == 'outdated']
    assert refusals and {line['connector_version'] for line in refusals} == {PREVIOUS_VERSION}
    # Read as the previous version reads a 403 it does not know: a plain failure, backed off.
    said = [line for line in shop.logged if 'sync answered 403' in line]
    assert said and all(line.startswith('network: ') and 'retrying in' in line
                        for line in said)
    assert not any(line.startswith('outdated:') for line in shop.logged)
    # Backed off, doubling to its cap of 60 s less the jitter: 15 syncs in ten minutes, where
    # one every five seconds (its idle rhythm against a relay that does not hold) is 120.
    assert len(refusals) == 15, len(refusals)
    assert shop.loop.relay.token == token               # nothing blanked
    # A deploy that lowers the setting again: the connector goes on with the same token.
    shop.start_new_relay(RelaySettings(dev=True))
    assert shop.bench.relay.settings.oldest_connector_version != CURRENT
    for _ in range(600):
        shop.advance(1)
        shop.loop.tick()
        if shop.loop.last_error_kind is None:
            break
    assert shop.loop.last_error_kind is None
    assert shop.bench.log.events('connector_request')[-1]['status'] == 200
    assert shop.loop.relay.token == token
