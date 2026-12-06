"""The connector has no version number: its code id and build time say which code runs
(contracts/connector-relay.md, "Every request"). They are sent in the `User-Agent` and shown
to a person, and decide nothing: what the connector can do travels as abilities
(test_connector_abilities.py). No relay refuses a connector for its code, so the connector
knows no such refusal: a `403` other than `unpaired` is a plain failure, backed off from and
tried again, whatever its body."""

import time

import pytest

from penguin_delivery_connector import code_words, relay_client, user_agent
from penguin_delivery_connector.relay_client import RelayClient, RelayError

from test_connector_relay_client import FakeResponse, FakeSession
from test_connector_keys import make_loop
from test_connector_rhythms import HoldingRelay

CODE_OF = 'fd9f31483dc2'
BUILD_TIME = '2026-12-05T22:03:11Z'


def pacific(moment):
    """`time.localtime` on a computer in Los Angeles in December."""
    shown = time.gmtime(moment - 8 * 3600)
    return time.struct_time(tuple(shown)[:9] + ('PST', -8 * 3600))


def no_zone_name(moment):
    shown = time.gmtime(moment + 5 * 3600 + 30 * 60)
    return time.struct_time(tuple(shown)[:9] + ('', 5 * 3600 + 30 * 60))


def test_the_user_agent_names_the_code_id_and_the_build_time():
    assert user_agent(CODE_OF, BUILD_TIME) == (
        f'penguinslicer-connector/{CODE_OF} (built {BUILD_TIME})')
    assert user_agent(CODE_OF, None) == f'penguinslicer-connector/{CODE_OF}'
    # Run from a checkout, no packing: a word the relay reads as no code id.
    assert user_agent(None, None) == 'penguinslicer-connector/unpacked'
    assert user_agent(None, BUILD_TIME) == 'penguinslicer-connector/unpacked'


def test_a_person_reads_the_code_id_and_the_build_time_in_their_own_time_zone():
    assert code_words(CODE_OF, BUILD_TIME, local=pacific) == (
        'code fd9f31483dc2, built Sat 2026-12-05 14:03 PST')
    assert code_words(CODE_OF, BUILD_TIME, local=no_zone_name) == (
        'code fd9f31483dc2, built Sun 2026-12-06 03:33 UTC+05:30')


def test_by_default_the_build_time_is_shown_in_the_computers_own_zone(monkeypatch):
    monkeypatch.setenv('TZ', 'America/Los_Angeles')
    time.tzset()
    try:
        assert code_words(CODE_OF, BUILD_TIME) == (
            'code fd9f31483dc2, built Sat 2026-12-05 14:03 PST')
    finally:
        monkeypatch.undo()
        time.tzset()


@pytest.mark.parametrize('build_time', [None, '', 'yesterday', '2026-13-05T22:03:11Z'])
def test_a_build_time_not_known_is_said_so(build_time):
    assert code_words(CODE_OF, build_time, local=pacific) == (
        'code fd9f31483dc2, build time not known')


def test_code_not_packed_is_said_so():
    assert code_words(None, None) == 'code not packed, run from a checkout'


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
