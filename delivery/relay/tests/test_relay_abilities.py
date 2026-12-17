"""Abilities, the relay's side (contracts/connector-relay.md, "Abilities"): the relay lists its own
abilities in the header `X-PenguinSlicer-Abilities` on every answer of every connector route,
reads the connector's from the same header on every request, and calls a connector out of date
when the relay lists an ability the connector did not. The code id and build time in the
`User-Agent` are kept on lines and in the printer object (test_relay_code_id.py), and decide
nothing: no connector is refused for them, nor for the version number a connector of before
code ids names there."""

import json

import pytest

from penguin_delivery_relay import RelaySettings, abilities, printer_reading

from service_fakes import AGENT, ALEX, BUILD_TIME, CODE, CODE_OF, CONNECTOR, IDLE, Bench

HEADER = 'X-PenguinSlicer-Abilities'
ALL = ','.join(sorted(abilities.RELAYS))
#: A connector of before code ids.
OLD_AGENT = 'penguinslicer-connector/1.1.0'


def heard_from(bench, header, *, agent=AGENT['User-Agent'], route='sync'):
    """A request of the paired connector naming `header` as its abilities (None: no header)."""
    headers = {'Authorization': f'Bearer {bench.token}'}
    if agent is not None:
        headers['User-Agent'] = agent
    if header is not None:
        headers[HEADER] = header
    if route == 'sync':
        return bench.client.post('/printer/connector/sync', json=IDLE, headers=headers)
    return bench.client.get('/printer/connector/ping', headers=headers)


def telemetry_body():
    """A telemetry request of one telemetry report, as the connector sends it."""
    return {'connector': CONNECTOR, 'boot': 'b71c0e2a',
            'platform': {'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
                         'runtime': 'CPython 3.12.7'},
            'reports': [{'n': 1, 'at': '2026-11-28T18:02:09.880Z', 'event': 'computer_slept',
                         'level': 'info', 'fields': {'slept_s': 1}}]}


def connector_object(bench):
    return bench.relay.printer(ALEX).body['printer']['connector']


# -- the module -------------------------------------------------------------------------------

def test_the_header_and_the_relays_first_ability_are_the_contracts():
    assert abilities.HEADER == HEADER
    assert abilities.RELAYS == ('connection_change', 'connection_value_access_code',
                                'connection_value_address', 'fault_codes', 'filament_sources',
                                'print_stop', 'printer_messages', 'printer_values',
                                'remove_files', 'several_printers')
    assert abilities.HEARD == set(abilities.RELAYS)


def test_the_header_is_written_in_alphabetical_order_joined_by_commas():
    assert abilities.write(['remove_files', 'fault_codes', 'printer_messages']) == \
        'fault_codes,printer_messages,remove_files'
    assert abilities.write([]) == ''


# -- every answer lists the relay's abilities -------------------------------------------------

def _answers():
    """One answer of each kind each connector route gives: refusals and successes alike."""
    bench = Bench().paired()
    job = bench.collected()
    download = bench.record(job)['download']
    auth = bench.headers()
    telemetry = telemetry_body()
    client = bench.client
    yield 'pair 404', client.post('/printer/connector/pair', json={'code': 'ZZZZZZZZ'})
    yield 'sync 200', client.post('/printer/connector/sync', json=IDLE, headers=auth)
    yield 'sync 401', client.post('/printer/connector/sync', json=IDLE,
                                  headers={'Authorization': 'Bearer not-a-token'})
    yield 'sync 413', client.post('/printer/connector/sync', headers=auth,
                                  data=json.dumps({'pad': 'x' * 70_000}),
                                  content_type='application/json')
    yield 'download 200', client.get(f'/printer/download/{job}/{download}')
    yield 'download 404', client.get(f'/printer/download/{job}/{download}x')
    yield 'start 200', bench.start(job)
    yield 'start 404', bench.start('j00000000')
    yield 'ack 200', bench.ack(job)
    yield 'ack 404', bench.ack('j00000000')
    yield 'ping 200', client.get('/printer/connector/ping', headers=auth)
    yield 'telemetry 200', client.post('/printer/connector/telemetry', json=telemetry,
                                       headers=auth)
    yield 'telemetry 400', client.post('/printer/connector/telemetry', json={'reports': 1},
                                       headers=auth)
    yield 'no such route 404', client.get('/printer/connector/nothing')
    fresh = Bench()
    assert fresh.offer().status_code == 404
    assert fresh.relay.pair(ALEX, CODE).status == 201
    yield 'pair 200', fresh.client.post('/printer/connector/pair',
                                        json={'code': CODE, 'connector': CONNECTOR})


def test_every_answer_of_every_connector_route_lists_the_relays_abilities():
    seen = {}
    for name, answer in _answers():
        seen[name] = (answer.status_code, answer.headers.get(HEADER))
        answer.close()
    assert {name: header for name, (_status, header) in seen.items()} == {
        name: ALL for name in seen}, seen
    # Each answer is the kind its name says, so that every path through the app is covered.
    assert {name: status for name, (status, _header) in seen.items()} == {
        name: int(name.split()[-1]) for name in seen}


def test_a_refusal_for_the_rate_is_also_answered_with_the_relays_abilities():
    bench = Bench(settings=RelaySettings(connector_requests_per_minute=1)).paired()
    assert bench.client.get('/printer/connector/ping', headers=bench.headers()).status_code == 200
    refused = bench.client.get('/printer/connector/ping', headers=bench.headers())
    assert refused.status_code == 429
    assert refused.headers[HEADER] == ALL


# -- the connector's abilities -----------------------------------------------------------------

def test_a_connector_that_sends_no_header_has_no_abilities():
    bench = Bench().paired()
    assert heard_from(bench, None).status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is False
    assert heard_from(bench, 'printer_messages').status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is True
    # Each request's header replaces the last: a connector put back to an older one loses them.
    assert heard_from(bench, None, route='ping').status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is False
    assert bench.relay.connector_can('d0000000000000000', 'printer_messages') is False


def test_the_header_is_read_on_the_offer_that_collects_the_token_and_on_telemetry():
    bench = Bench()
    assert bench.offer().status_code == 404
    assert bench.relay.pair(ALEX, CODE).status == 201
    answer = bench.client.post('/printer/connector/pair', json={'code': CODE,
                                                                'connector': CONNECTOR},
                               headers={HEADER: 'printer_messages'})
    assert answer.status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is True
    token = answer.get_json()['token']
    # A ping without the header takes them away, so that telemetry with it must give them back.
    assert bench.client.get('/printer/connector/ping',
                            headers={'Authorization': f'Bearer {token}'}).status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is False
    assert bench.client.post('/printer/connector/telemetry', json=telemetry_body(),
                             headers={'Authorization': f'Bearer {token}',
                                      HEADER: 'printer_messages'}).status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is True
    assert bench.client.post('/printer/connector/telemetry', json=telemetry_body(),
                             headers={'Authorization': f'Bearer {token}'}).status_code == 200
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is False


def test_a_name_the_relay_does_not_know_is_ignored_and_a_long_header_is_cut():
    assert abilities.parse(None) == frozenset()
    assert abilities.parse('') == frozenset()
    assert abilities.parse('fault_codes, printer_messages ,teleport') == {
        'fault_codes', 'printer_messages'}
    assert abilities.parse('PRINTER_MESSAGES') == frozenset()
    assert abilities.parse('print_stop,teleport') == {'print_stop'}
    assert abilities.parse('printer_messages,' + 'x' * 600) == {'printer_messages'}
    # At most 512 characters are read: a name past them is not seen, one cut by them is not
    # a name.
    assert abilities.parse('x' * 496 + ',printer_messages') == frozenset()
    assert abilities.parse('x' * 495 + ',printer_messages') == {'printer_messages'}
    assert len('x' * 495 + ',printer_messages') == 512
    # Through a route, the same.
    bench = Bench().paired()
    heard_from(bench, 'teleport,' + 'y' * 2000)
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is False
    assert bench.relay.connector_can(CONNECTOR, 'teleport') is False
    heard_from(bench, 'teleport, printer_messages')
    assert bench.relay.connector_can(CONNECTOR, 'printer_messages') is True


# -- out of date --------------------------------------------------------------------------------

def test_the_printer_object_says_outdated_when_the_connector_lacks_an_ability_the_relay_lists():
    bench = Bench().paired()
    heard_from(bench, None)
    assert connector_object(bench) == {'code_of': CODE_OF, 'build_time': BUILD_TIME,
                                       'outdated': True}
    heard_from(bench, 'fault_codes')
    assert connector_object(bench)['outdated'] is True


def test_the_printer_object_says_not_outdated_when_it_lists_them_all():
    bench = Bench().paired()
    heard_from(bench, ALL, agent=OLD_AGENT)
    assert connector_object(bench) == {'code_of': None, 'build_time': None, 'outdated': False}
    # A connector that names no code but lists every ability is not out of date.
    heard_from(bench, ALL + ',teleport', agent=None)
    assert connector_object(bench) == {'code_of': None, 'build_time': None, 'outdated': False}


def test_a_connector_of_before_code_ids_is_refused_nothing():
    with pytest.raises(TypeError):
        RelaySettings(oldest_connector_version='1.1.0')   # the setting is gone
    assert not hasattr(RelaySettings(), 'current_connector_version')
    bench = Bench()
    old = {'User-Agent': OLD_AGENT}
    assert bench.client.post('/printer/connector/pair', json={'code': CODE,
                                                              'connector': CONNECTOR},
                             headers=old).status_code == 404
    assert bench.relay.pair(ALEX, CODE).status == 201
    answer = bench.client.post('/printer/connector/pair', json={'code': CODE,
                                                                'connector': CONNECTOR},
                               headers=old)
    assert answer.status_code == 200
    bench.token = answer.get_json()['token']
    auth = dict(old, Authorization=f'Bearer {bench.token}')
    assert bench.client.post('/printer/connector/sync', json=IDLE,
                             headers=auth).status_code == 200
    assert bench.client.get('/printer/connector/ping', headers=auth).status_code == 200
    job = bench.send()
    assert bench.client.post('/printer/connector/sync', json=IDLE,
                             headers=auth).get_json()['job']['id'] == job
    assert bench.client.post(f'/printer/connector/jobs/{job}/start', json={'instance': 'x'},
                             headers=auth).get_json()['start'] is True
    assert bench.client.post(f'/printer/connector/jobs/{job}/ack', json={'ok': True},
                             headers=auth).status_code == 200
    assert not [line for line in bench.log.events('connector_request')
                if line.get('code') == 'outdated']
    assert 'code_of' not in bench.log.events('connector_request')[-1]


def test_after_a_restart_of_the_relay_a_connector_is_not_called_outdated_before_it_is_heard():
    bench = Bench().paired()
    heard_from(bench, None)
    assert connector_object(bench)['outdated'] is True
    after = bench.restarted()
    assert connector_object(after) is None
    assert after.relay.connector_can(CONNECTOR, 'printer_messages') is False
    heard_from(after, ALL)
    assert connector_object(after) == {'code_of': CODE_OF, 'build_time': BUILD_TIME,
                                       'outdated': False}


# -- the sync answer says whether to send printer messages ------------------------------------

def test_the_sync_answer_says_printer_messages_true_to_a_connector_that_lists_the_ability():
    bench = Bench().paired()
    answer = heard_from(bench, 'printer_messages').get_json()
    assert answer['printer_messages'] is True
    # With the yes, the filter, from the relay's table beside its other readings.
    assert answer['printer_messages_filter'] == {
        'ignored_paths': [path for path, _mark in printer_reading.UNCHANGED_IGNORED],
        'pass_on_every_s': printer_reading.PASS_ON_EVERY_S}


def test_the_filters_table_is_the_seen_temperatures_and_the_believed_wifi_signal():
    marks = dict(printer_reading.UNCHANGED_IGNORED)
    assert [path for path, mark in marks.items() if mark.startswith('seen ')] == [
        'print.nozzle_temper', 'print.device.extruder.info[].temp', 'print.info.temp',
        'print.device.ctc.info.temp', 'print.device.bed.info.temp', 'print.bed_temper',
        'print.device.bed_temp']
    assert marks['print.wifi_signal'].startswith('believed')
    assert printer_reading.PASS_ON_EVERY_S == 60


def test_it_says_nothing_of_them_to_a_connector_that_does_not():
    bench = Bench().paired()
    assert 'printer_messages' not in heard_from(bench, None).get_json()
    assert 'printer_messages' not in heard_from(bench, 'teleport').get_json()
    # Each request's list replaces the last: a connector heard with the ability before is
    # answered by this request's list alone.
    heard_from(bench, 'printer_messages')
    answer = heard_from(bench, '').get_json()
    assert 'printer_messages' not in answer and 'printer_messages_filter' not in answer


def test_with_the_setting_off_it_says_false_and_gives_no_filter():
    bench = Bench(settings=RelaySettings(printer_messages=False)).paired()
    answer = heard_from(bench, 'printer_messages').get_json()
    assert answer['printer_messages'] is False and 'printer_messages_filter' not in answer
    assert 'printer_messages' not in heard_from(bench, None).get_json()
