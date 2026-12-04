"""Phase 5's item 13 on the connector's side: a relay that refuses this connector's version
(`403 {"error": "outdated"}`) is named on the connector's screen with what to do, and the connector
backs off and tries again, so that it goes on once the relay accepts it."""

import pytest

from penguin_delivery_connector.relay_client import Outdated, RelayClient, RelayError

from test_connector_relay_client import FakeResponse, FakeSession
from test_connector_keys import make_loop
from test_connector_rhythms import HoldingRelay

OUTDATED = {'error': 'outdated', 'version': '1.0.0', 'oldest': '1.1.0'}


@pytest.mark.parametrize('call', ['sync', 'ack', 'start', 'ping', 'exchange'])
def test_the_client_names_an_outdated_refusal_on_every_route(call):
    session = FakeSession(FakeResponse(403, OUTDATED))
    client = RelayClient('https://relay.test', token='t', session=session)
    with pytest.raises(Outdated) as raised:
        {'sync': lambda: client.sync({'state': 'idle'}),
         'ack': lambda: client.ack('j00000001', True),
         'start': lambda: client.start_gate('j00000001', 'x'),
         'ping': client.ping,
         'exchange': lambda: client.exchange('B6MQDN77')}[call]()
    assert (raised.value.version, raised.value.oldest) == ('1.0.0', '1.1.0')
    assert 'install the new version' in str(raised.value)


def test_any_other_403_is_still_a_plain_failure():
    session = FakeSession(FakeResponse(403, {'error': 'HTTPS required'}))
    client = RelayClient('https://relay.test', token='t', session=session)
    with pytest.raises(RelayError) as raised:
        client.ping()
    assert not isinstance(raised.value, Outdated)


def test_the_run_loop_says_to_install_the_new_version_and_tries_again(tmp_path):
    relay = HoldingRelay(token='old-token')
    relay.sync_error = Outdated('1.0.0', '1.1.0')
    loop, clock, logged = make_loop(tmp_path, relay, lambda token, path: None)
    loop.tick()
    [said] = [line for line in logged if line.startswith('outdated:')]
    assert ('PenguinSlicer accepts the printer connector from version 1.1.0 on, and this one '
            'is 1.0.0: install the new version of the printer connector on this computer'
            ) in said
    assert loop.relay.token == 'old-token'          # nothing blanked: not a pairing matter
    for _ in range(10):
        clock.advance(1)
        loop.tick()
    assert len(relay.syncs) >= 2                    # tried again after its backoff
    assert loop.last_error_kind is None             # and answered, it goes on
