"""The relay client's shapes of several printers (contracts/connector-relay.md, "Several
printers and other Bambu Lab models"): the pair offer and its answer, the sync's answer read
whole, the `403` of a removed pairing told from a bare one, and the answer for a printer's
three values. `requests` is replaced by the fake session of test_connector_relay_client.py; no
network is touched."""
import json
import os

import pytest

from penguin_delivery_connector.relay_client import (
    ChallengeDetected, RelayClient, RelayError, Removed, Unpaired,
)
from test_connector_relay_client import FakeResponse, FakeSession

EXAMPLES = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'contracts', 'examples',
                        'connector-relay')
P1, P2 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f'


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as fh:
        return json.load(fh)


def client_answering(*responses, token='signed'):
    session = FakeSession(*responses)
    return RelayClient('https://example.test', token=token, session=session), session


def test_the_offer_carries_the_code_the_connector_and_the_earlier_pairing():
    offer = example('offer-pairing.json')
    client, session = client_answering(FakeResponse(payload=example('pair-answer.json')),
                                       token=None)
    token = client.exchange(offer['code'], connector=offer['connector'],
                            pairing=offer['pairing'])
    assert token == example('pair-answer.json')['token'] == client.token
    assert session.calls[0][2]['json'] == offer
    assert 'Authorization' not in session.calls[0][2]['headers']
    assert client.last_paired == {'connector_name': 'Shop', 'kept': [P1, P2],
                                  'earlier_removed': False, 'said': True}


def test_an_offer_with_no_earlier_pairing_says_null():
    client, session = client_answering(FakeResponse(404, payload={'error': 'not paired'}),
                                       token=None)
    assert client.exchange('B6MQDN77', connector='d3f8a61c09b27e450', pairing=None) is None
    assert session.calls[0][2]['json'] == {'code': 'B6MQDN77',
                                           'connector': 'd3f8a61c09b27e450', 'pairing': None}
    assert client.last_paired is None


def test_an_answer_that_says_nothing_of_the_printers_is_marked_so():
    client, _ = client_answering(FakeResponse(payload={'token': 't', 'kept': 'all',
                                                       'earlier_removed': 'yes',
                                                       'connector_name': 7}), token=None)
    client.exchange('B6MQDN77')
    assert client.last_paired == {'connector_name': None, 'kept': [],
                                  'earlier_removed': False, 'said': False}


def test_the_ids_kept_are_only_printer_ids():
    client, _ = client_answering(FakeResponse(payload={
        'token': 't', 'kept': [P1, 'x', 3, P2.upper()], 'earlier_removed': True}), token=None)
    client.exchange('B6MQDN77')
    assert client.last_paired['kept'] == [P1] and client.last_paired['earlier_removed'] is True


def test_the_sync_body_is_posted_as_given_and_held_when_asked():
    body = example('sync-body-printers.json')
    client, session = client_answering(FakeResponse(payload={}), FakeResponse(payload={}))
    client.sync_answer(body)
    assert session.calls[0][2]['json'] == body
    client.sync_answer(dict(body, hold=False), hold=True)
    assert session.calls[1][2]['json']['hold'] is True
    assert session.calls[1][2]['timeout'] == RelayClient.HELD_SYNC_TIMEOUT


def test_every_key_of_the_sync_answer_is_read():
    given = example('sync-answer-printers.json')
    client, _ = client_answering(FakeResponse(payload=given))
    answer = client.sync_answer({'printers': []})
    assert answer['jobs'] == given['jobs']
    assert answer['print_stops'] == given['print_stops'] and answer['print_stops_dropped'] == 0
    assert answer['remove'] == given['remove']
    assert answer['connection_changes'] == given['connection_changes']
    assert answer['printers'] == given['printers']
    assert answer['forget'] == given['forget']
    assert answer['assign'] == given['assign']
    assert answer['connector_name'] == 'Shop'
    assert answer['model_marks'] == given['model_marks']
    assert answer['values_asked'] == given['values_asked']
    assert (answer['holds'], answer['stopping'], answer['printer_messages']) == (
        True, False, True)
    assert answer['printer_messages_filter'] == given['printer_messages_filter']
    assert answer['token'] is None


def test_an_empty_answer_reads_as_nothing_to_do():
    client, _ = client_answering(FakeResponse(payload={}))
    answer = client.sync_answer({})
    assert (answer['jobs'], answer['print_stops'], answer['remove'],
            answer['connection_changes'], answer['printers'], answer['forget'],
            answer['assign'], answer['connector_name'], answer['model_marks'],
            answer['values_asked']) == ([], [], [], [], [], [], None, None, {}, [])


def test_items_of_another_form_are_left_out_and_never_acted_on():
    client, _ = client_answering(FakeResponse(payload={
        'print_stops': [{'id': 'nope', 'printer': P1, 'watch': None, 'job': None}, 'x',
                        {'id': 's4a9c0e2b7d1f3856', 'printer': P1, 'watch': None,
                         'job': None}],
        'remove': [{'printer': P1, 'file': 7}, 'a.3mf', {'printer': P1, 'file': 'b.3mf'}],
        'connection_changes': ['x', {'id': 'c1e6b04a97d2f3c58'}],
        'printers': ['x', {'printer': 'bad', 'name': 'n'}, {'printer': P1, 'name': 9}],
        'forget': [P1, 'x', 5], 'assign': {'printer': 'x'},
        'model_marks': {'093': 'H2S', '01S': 5, 7: 'x'},
        'values_asked': [{'ask': 'v6e2a0c4d8b1f9357', 'printer': P1},
                         {'ask': 'w', 'printer': P1}, {'ask': 'v6e2a0c4d8b1f9358'}]}))
    answer = client.sync_answer({})
    assert answer['print_stops'] == [{'id': 's4a9c0e2b7d1f3856', 'printer': P1,
                                      'watch': None, 'job': None}]
    assert answer['print_stops_dropped'] == 2
    assert answer['remove'] == [{'printer': P1, 'file': 'b.3mf'}]
    assert answer['connection_changes'] == [{'id': 'c1e6b04a97d2f3c58'}]
    assert answer['printers'] == [{'printer': P1, 'name': '', 'printer_family': None}]
    assert answer['forget'] == [P1] and answer['assign'] is None
    assert answer['model_marks'] == {'093': 'H2S'}
    assert answer['values_asked'] == [{'ask': 'v6e2a0c4d8b1f9357', 'printer': P1}]


def test_a_job_of_the_wrong_shape_is_a_relay_error():
    for jobs in ('x', ['not a job'], [{'no': 'id'}]):
        client, _ = client_answering(FakeResponse(payload={'jobs': jobs}))
        with pytest.raises(RelayError, match='wrong shape'):
            client.sync_answer({})


def test_a_removed_pairing_is_told_from_a_bare_403():
    removed = example('refused-removed.json')
    for call in (lambda c: c.sync_answer({}), lambda c: c.ack('j1', True),
                 lambda c: c.start_gate('j1', 'i'), lambda c: c.ping(),
                 lambda c: c.printer_values('v6e2a0c4d8b1f9357', P1, missing=True)):
        client, _ = client_answering(FakeResponse(403, payload=removed), token='held-now')
        with pytest.raises(Removed) as caught:
            call(client)
        assert caught.value.pairing == removed['pairing']
        assert caught.value.sent_token == 'held-now'
        client, _ = client_answering(FakeResponse(403, payload={'error': 'unpaired'}))
        with pytest.raises(Unpaired) as bare:
            call(client)
        assert not isinstance(bare.value, Removed)


def test_a_403_that_is_not_the_relays_json_names_what_came():
    client, _ = client_answering(FakeResponse(403, payload=None, text='<html>blocked',
                                              headers={'Content-Type': 'text/html'}))
    with pytest.raises(ChallengeDetected):
        client.sync_answer({})
    client, _ = client_answering(FakeResponse(403, payload={'error': 'unpaired',
                                                            'removed': True}))
    with pytest.raises(Unpaired) as caught:
        client.sync_answer({})
    assert not isinstance(caught.value, Removed)


def test_the_three_values_are_answered_once_on_their_route():
    client, session = client_answering(FakeResponse(204, payload=None, text=''))
    given = example('printer-values-answer.json')
    assert client.printer_values(given['ask'], given['printer'], values=given['values']) is True
    method, url, kwargs = session.calls[0]
    assert (method, url) == ('POST', 'https://example.test/printer/connector/printer-values')
    assert kwargs['json'] == given
    assert kwargs['headers']['Authorization'] == 'Bearer signed'
    client, session = client_answering(FakeResponse(404, payload={'error': 'unknown ask'}))
    assert client.printer_values(given['ask'], given['printer'], missing=True) is False
    assert session.calls[0][2]['json'] == example('printer-values-missing.json')


def test_an_answer_for_the_three_values_never_names_them_in_an_error():
    client, _ = client_answering(FakeResponse(500, payload={}))
    with pytest.raises(RelayError) as caught:
        client.printer_values('v6e2a0c4d8b1f9357', P1,
                              values={'serial': '01S00C00000001', 'address': '192.168.1.41',
                                      'access_code': '87654321'})
    for value in ('01S00C00000001', '192.168.1.41', '87654321'):
        assert value not in str(caught.value)
