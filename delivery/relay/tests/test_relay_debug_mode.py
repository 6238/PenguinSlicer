"""TEMPORARY: the relay's half of the debug mode (debug_mode.py): who may send a script, to
whom it goes, and that nothing of it stays. The signature is a stand-in's; the real one is
held by the front server's test (front/tests/test_connector_debug.py)."""

import json

import pytest

from penguin_delivery_relay import debug_mode
from service_fakes import Bench

SESSION, RUN, PRINTER = 'ab' * 16, 'r00000000000000a1', 'p00000000000000a1'
SCRIPT = {'run': RUN, 'printer': PRINTER, 'name': 'a-test', 'time_limit_s': 5,
          'script': 'print("in the script")', 'signature': '11' * 64}


class DebugBench(Bench):
    def __init__(self, **options):
        super().__init__(**options)
        self.relay.debug.public_key = '22' * 32
        self.relay.debug.verify = lambda message, signature: (
            message.startswith(b'penguinslicer debug request\n') and signature == b'good')
        self.asked = 0

    def operator(self, signature=b'good', at=0.0, nonce=None, **what):
        self.asked += 1
        return self.client.post('/printer/debug', data=json.dumps(
            {'at': self.clock.now() + at, 'nonce': nonce or f'nonce-{self.asked:020}', **what}),
            headers={'X-PenguinSlicer-Debug-Signature': signature.hex()})

    def send(self, connector, **over):
        return self.operator(do='send', connector=connector, session=SESSION,
                             script={**SCRIPT, **over})

    def ask(self, token=None, session=SESSION, **more):
        return self.client.post('/printer/connector/debug', headers=self.headers(token),
                                json={'session': session, 'ends_in_s': 60, 'printers': [PRINTER],
                                      **more})

    def its_id(self):
        [own] = self.operator(do='list').get_json()['connectors']
        return own['connector']


@pytest.fixture
def bench():
    bench = DebugBench()
    bench.paired()
    return bench


def test_a_script_goes_to_the_connector_named_and_its_result_back_once(bench):
    assert 'run' not in bench.ask().get_json()
    own = bench.its_id()
    assert bench.send(own).status_code == 200
    assert bench.send(own, run='r00000000000000a2').status_code == 409   # one at a time
    given = bench.ask().get_json()
    assert given['run'] == SCRIPT and given['key'] == '22' * 32
    result = {'run': RUN, 'outcome': 'ended', 'output': 'said by it', 'files': [
        {'name': 'a.h264', 'data': 'QUJD' * 400_000}]}
    assert bench.ask(result=result).get_json() == {'taken': True}
    assert bench.ask(result={'run': RUN}).get_json() == {'taken': False}
    fetched = bench.operator(do='result', run=RUN).get_json()
    assert fetched == {'state': 'done', 'result': result}
    assert bench.operator(do='result', run=RUN, forget=True).status_code == 200
    assert bench.operator(do='result', run=RUN).status_code == 404
    assert bench.relay.debug._runs == {}
    lines = repr(list(bench.log)) + repr(vars(bench.store))
    assert 'debug_script_sent' in lines and 'debug_script_result' in lines
    for part in ('in the script', 'said by it', 'QUJDQUJD'):
        assert part not in lines


@pytest.mark.parametrize('what', [{'signature': b'bad'}, {'signature': b''}, {'at': -121.0},
                                  {'at': 121.0}, {'nonce': 'short'}])
def test_a_request_not_signed_now_is_answered_as_if_the_route_were_not_there(bench, what):
    bench.ask()
    assert bench.operator(do='list', **what).status_code == 404


def test_a_signed_request_works_once(bench):
    assert bench.operator(do='list', nonce='x' * 20).status_code == 200
    assert bench.operator(do='list', nonce='x' * 20).status_code == 404


def test_a_connector_not_in_debug_mode_is_sent_nothing(bench):
    assert bench.send('d3f8a61c09b27e450').status_code == 409
    bench.ask()
    own = bench.its_id()
    # Started again: the script was for the start before.
    bench.ask(session='cd' * 16)
    assert bench.send(own).status_code == 409
    bench.clock.advance(debug_mode.SESSION_KEPT_S + 1)
    assert bench.operator(do='list').get_json() == {'connectors': []}


def test_another_connector_gets_neither_the_script_nor_a_say_in_its_result(bench):
    bench.ask()
    bench.send(bench.its_id())
    debug = bench.relay.debug
    other = ('another-group', 'another')
    assert 'run' not in debug.heard(other, {'session': SESSION, 'ends_in_s': 1, 'printers': []})
    bench.ask()
    assert debug.heard(other, {'session': SESSION, 'result': {'run': RUN}}) == {'taken': False}
    assert not debug.expects_result(other)


def test_a_large_body_is_read_only_from_a_connector_with_a_script_to_answer(bench):
    assert bench.ask(result={'run': RUN, 'output': 'x' * 5_000}).status_code == 413
    bench.ask()
    bench.send(bench.its_id())
    bench.ask()
    assert bench.ask(result={'run': RUN, 'output': 'x' * debug_mode.MAX_RESULT_BYTES}
                     ).status_code == 413


def test_without_a_token_or_without_the_key_the_routes_give_nothing(bench):
    assert bench.ask(token='made-up').status_code == 401
    bench.relay.debug.verify = bench.relay.debug.public_key = None
    assert bench.ask().status_code == 404 and bench.operator(do='list').status_code == 404


@pytest.mark.parametrize('body', [b'', b'[]', b'{"do": 1}', b'[' * 5_000, b'\xff'])
def test_a_signed_body_of_another_form_is_no_fault(bench, body):
    answer = bench.client.post('/printer/debug', data=body, headers={
        'X-PenguinSlicer-Debug-Signature': b'good'.hex()})
    assert answer.status_code == 404
