"""The connector's version decides nothing (plan T3.2): it is sent in the `User-Agent` and kept
for display, and what the connector can do travels as abilities (test_connector_abilities.py).
No relay refuses a connector for its version, so the connector knows no such refusal: a `403`
other than `unpaired` is a plain failure, backed off from and tried again, whatever its body."""

import pytest

from penguin_delivery_connector import USER_AGENT, VERSION, relay_client
from penguin_delivery_connector.relay_client import RelayClient, RelayError

from test_connector_relay_client import FakeResponse, FakeSession
from test_connector_keys import make_loop
from test_connector_rhythms import HoldingRelay


def test_the_version_is_named_in_the_user_agent():
    assert USER_AGENT == f'penguinslicer-connector/{VERSION}'


def test_the_client_knows_no_refusal_for_a_version():
    assert not hasattr(relay_client, 'Outdated')


@pytest.mark.parametrize('body', [{'error': 'outdated', 'version': '1.0.0', 'oldest': '1.1.0'},
                                  {'error': 'HTTPS required'}])
@pytest.mark.parametrize('call', ['sync', 'ack', 'start', 'ping', 'exchange'])
def test_any_403_but_unpaired_is_a_plain_failure_on_every_route(call, body):
    session = FakeSession(FakeResponse(403, body))
    client = RelayClient('https://relay.test', token='t', session=session)
    with pytest.raises(RelayError) as raised:
        {'sync': lambda: client.sync({'state': 'idle'}),
         'ack': lambda: client.ack('j00000001', True),
         'start': lambda: client.start_gate('j00000001', 'x'),
         'ping': client.ping,
         'exchange': lambda: client.exchange('B6MQDN77')}[call]()
    assert type(raised.value) is RelayError
    assert 'answered 403' in str(raised.value)


def test_the_run_loop_backs_off_from_a_plain_403_and_tries_again(tmp_path):
    relay = HoldingRelay(token='old-token')
    relay.sync_error = RelayError('sync answered 403')
    loop, clock, logged = make_loop(tmp_path, relay, lambda token, path: None)
    loop.tick()
    assert any(line.startswith('network: sync answered 403') for line in logged), logged
    assert loop.relay.token == 'old-token'          # nothing blanked: not a pairing matter
    relay.sync_error = None
    for _ in range(10):
        clock.advance(1)
        loop.tick()
    assert len(relay.syncs) >= 2                    # tried again after its backoff
    assert loop.last_error_kind is None             # and answered, it goes on
