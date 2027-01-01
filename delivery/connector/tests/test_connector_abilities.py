"""Abilities, the connector's side (contracts/connector-relay.md, "Every request"; plan T3.2).

Each half of printer delivery says what it can do in one header, `X-PenguinSlicer-Abilities`:
the connector on every request it sends, the relay on every answer. The connector reads the
relay's list from each answer, the latest replacing the last, and uses a new thing only when
the relay has listed its name. No header means none, and a name the connector does not know is
ignored. `requests` is replaced by a fake session: no network is touched."""

import pytest

from penguin_delivery_connector import abilities
from penguin_delivery_connector.relay_client import RelayClient

from test_connector_relay_client import FakeResponse, FakeSession

JSON = {'Content-Type': 'application/json'}
#: The connector's own list, as its header writes it.
OURS = ('build_plate,camera_picture,connection_change,connection_value_access_code,connection_value_address,'
        'fault_codes,filament_sources,print_stop,printer_messages,printer_values,remove_files,'
        'several_printers,warning_answers')


def answer(payload=None, *, listed=None, status=200):
    """A relay's JSON answer, listing `listed` in the abilities header (none: no header)."""
    headers = dict(JSON)
    if listed is not None:
        headers[abilities.HEADER] = listed
    return FakeResponse(status, payload if payload is not None else {}, headers=headers)


def call_every_route(client, tmp_path):
    """One request on each of the connector's seven routes, each answered as the relay would."""
    client.exchange('B6MQDN77')                                   # offer
    client.sync({'state': 'idle'})                                # sync
    client.ack('j00000001', True)                                 # ack
    client.start_gate('j00000001', 'i1')                          # start gate
    client.telemetry({'boot': 'b', 'reports': []}, token='t')     # telemetry
    client.ping()                                                 # ping
    client.download('/printer/download/d/t', str(tmp_path / 'plate.3mf'))   # download


def seven_answers(listed=None):
    return [answer({'token': 't'}, listed=listed), answer({'job': None}, listed=listed),
            answer({}, listed=listed), answer({'outcome': 'start'}, listed=listed),
            answer({'accepted_through': 0}, listed=listed), answer({}, listed=listed),
            FakeResponse(200, None, headers={'Content-Type': 'application/octet-stream'},
                         chunks=[b'3mf'])]


def test_the_connectors_own_list_is_every_name_the_contract_fixes():
    assert abilities.OURS == ('build_plate', 'camera_picture',
                              'connection_change', 'connection_value_access_code',
                              'connection_value_address', 'fault_codes', 'filament_sources',
                              'print_stop', 'printer_messages', 'printer_values',
                              'remove_files', 'several_printers', 'warning_answers')
    assert abilities.HEADER == 'X-PenguinSlicer-Abilities'


def test_every_request_carries_the_connectors_abilities(tmp_path):
    session = FakeSession(*seven_answers())
    client = RelayClient('https://relay.test', token='t', session=session)
    call_every_route(client, tmp_path)
    assert [url.rsplit('/printer/', 1)[1].split('/')[0] for _m, url, _k in session.calls] == [
        'connector', 'connector', 'connector', 'connector', 'connector', 'connector',
        'download']
    assert len(session.calls) == 7
    for method, url, kwargs in session.calls:
        assert kwargs['headers'][abilities.HEADER] == OURS, (method, url)


def test_the_header_is_written_in_alphabetical_order_joined_by_commas():
    assert abilities.write(['remove_files', 'fault_codes', 'printer_messages']) == \
        'fault_codes,printer_messages,remove_files'
    assert abilities.write(abilities.OURS) == OURS


def test_the_relays_abilities_are_read_from_each_answer_and_replace_the_last():
    session = FakeSession(answer({'job': None}, listed='printer_messages'),
                          answer({'job': None}, listed=''),
                          answer({'job': None}, listed=' printer_messages , fault_codes'),
                          answer({'job': None}))
    client = RelayClient('https://relay.test', token='t', session=session)
    assert client.relay_can('printer_messages') is False          # no answer read yet
    client.sync({'state': 'idle'})
    assert client.relay_can('printer_messages') is True
    assert client.relays_abilities == frozenset({'printer_messages'})
    client.sync({'state': 'idle'})                                 # lists none now
    assert client.relay_can('printer_messages') is False
    client.sync({'state': 'idle'})                                 # spaces are not names
    assert client.relay_can('printer_messages') is True
    client.sync({'state': 'idle'})                                 # no header means none
    assert client.relays_abilities == frozenset()


def test_an_answer_that_is_a_refusal_also_carries_the_relays_list():
    session = FakeSession(answer({'error': 'unknown job'}, listed='printer_messages',
                                 status=404))
    client = RelayClient('https://relay.test', token='t', session=session)
    assert client.ack('j00000001', True) is False
    assert client.relay_can('printer_messages') is True


def test_a_name_the_connector_does_not_know_is_ignored_and_a_long_header_is_cut():
    assert abilities.parse('printer_messages,teleport') == frozenset({'printer_messages'})
    assert abilities.parse(None) == frozenset()
    assert abilities.parse('x' * abilities.MAX_HEADER_CHARS + ',printer_messages') == \
        frozenset()
    assert abilities.parse('PRINTER_MESSAGES') == frozenset()     # names are exact


@pytest.mark.parametrize('listed', [None, '', 'teleport,start_from_anywhere'])
def test_a_relay_that_lists_none_is_asked_for_nothing_new(listed, tmp_path):
    session = FakeSession(*seven_answers(listed))
    client = RelayClient('https://relay.test', token='t', session=session)
    call_every_route(client, tmp_path)
    for name in abilities.OURS:
        assert client.relay_can(name) is False
    # What the connector sends is the as-built request: no key of a new thing in any body.
    for _method, _url, kwargs in session.calls:
        for key in ('printer_messages', 'watching', 'print_stops_sent', 'removed',
                    'printer_file'):
            assert key not in (kwargs.get('json') or {})
    # And the connector still says what it can do itself.
    assert session.calls[-1][2]['headers'][abilities.HEADER] == OURS
