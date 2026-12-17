"""Phase 5's item 11: the relay's two secret keys, and replacing the current one.

The relay accepts a token signed with either key; a connector whose token was signed with the
previous key is handed a new one, signed with the current key, in its sync's answer, and
its paired-printer record's `token_key` moves to the current key once the connector uses the
new token. Each use of the previous key writes a `previous_key_used` line, and
`previous_key_connectors` lists the connectors whose records still show the previous key. In an
emergency the leaked key is not kept as the previous one, and every token is refused."""

import hashlib

import pytest

from penguin_delivery_relay import RelaySettings, SecretKeys
from penguin_delivery_relay import records as rec

from service_fakes import (AGENT, ALEX, CONNECTOR, GROUP, KEY, OTHER_GROUP, Bench, sliced_file)
from test_relay_limits import OTHER_CODE, RIO, SECOND_CONNECTOR

NEW_KEY = b'n' * 32


@pytest.fixture
def bench():
    return Bench()


def fingerprint(key):
    return hashlib.sha256(key).hexdigest()[:16]


def replaced(bench, *, keep_previous=True):
    """The front server restarted with a new current key, the old one kept as the previous
    key (a planned replacement) or not (an emergency)."""
    keys = SecretKeys(current=NEW_KEY, previous=bench.keys.current if keep_previous else None)
    after = Bench(store=bench.store, clock=bench.clock, files=bench.files, keys=keys)
    after.token = bench.token
    after.printer_id = bench.printer_id
    return after


def test_the_record_shows_the_key_its_token_was_issued_under(bench):
    bench.paired()
    assert bench.paired_record()['token_key'] == fingerprint(KEY)
    assert bench.relay.read_token(bench.token) == (CONNECTOR, GROUP)


def test_a_token_under_the_previous_key_is_accepted_and_answered_with_a_new_one(bench):
    bench.paired()
    old = bench.token
    after = replaced(bench)
    answer = after.sync()
    assert answer.status_code == 200
    new = answer.get_json()['token']
    assert new != old
    # The new token is signed with the current key alone.
    assert Bench(keys=SecretKeys(current=NEW_KEY)).relay.read_token(new) == (CONNECTOR, GROUP)
    assert Bench(keys=SecretKeys(current=KEY)).relay.read_token(new) is None
    # Until the connector uses it, the record still shows the previous key.
    assert after.paired_record()['token_key'] == fingerprint(KEY)
    assert after.relay.previous_key_connectors() == [
        {'group': GROUP, 'connector': CONNECTOR, 'name': 'Shop'}]


def test_the_record_moves_to_the_current_key_once_the_connector_uses_the_new_token(bench):
    bench.paired()
    after = replaced(bench)
    after.token = after.sync().get_json()['token']
    answer = after.sync()
    assert answer.status_code == 200
    assert 'token' not in answer.get_json()
    assert after.paired_record()['token_key'] == fingerprint(NEW_KEY)
    assert after.relay.previous_key_connectors() == []
    [moved] = after.log.events('token_key_moved')
    assert (moved['connector'], moved['group']) == (CONNECTOR, GROUP)


def test_a_record_that_names_another_connector_by_the_write_is_not_moved(bench):
    """The race the gate cannot see: a request whose connector passed the gate, the group's
    record naming another connector by the time the move is written (paired again meanwhile).
    The move is the record's connector's alone."""
    bench.paired()
    after = replaced(bench)
    paired_at = after.paired_record()['paired_at']
    assert after.relay.key_used(SECOND_CONNECTOR, GROUP, 'current', 'sync', paired_at) is None
    assert after.paired_record()['token_key'] == fingerprint(KEY)
    assert after.log.events('token_key_moved') == []


def test_a_token_under_the_current_key_is_answered_with_no_new_one(bench):
    bench.paired()
    assert 'token' not in bench.sync().get_json()
    assert bench.log.events('previous_key_used') == []
    assert bench.log.events('token_key_moved') == []


def test_each_use_of_the_previous_key_writes_a_line(bench):
    bench.paired()
    after = replaced(bench)
    after.sync()
    after.sync()
    after.client.get('/printer/connector/ping', headers=after.headers())
    lines = after.log.events('previous_key_used')
    assert [line['route'] for line in lines] == ['sync', 'sync', 'ping']
    assert all((line['connector'], line['group']) == (CONNECTOR, GROUP) for line in lines)


@pytest.mark.parametrize('route', ['ack', 'start', 'ping'])
def test_the_previous_key_is_accepted_on_every_route_with_a_token(bench, route):
    bench.paired()
    job = bench.collected()
    after = replaced(bench)
    answer = {'ack': lambda: after.ack(job, ok=False, code='delivery.job_failed'),
              'start': lambda: after.start(job),
              'ping': lambda: after.client.get('/printer/connector/ping',
                                               headers=after.headers())}[route]()
    assert answer.status_code == 200
    # Only the sync hands out the new token: every connector syncs.
    assert 'token' not in answer.get_json()


def test_a_token_under_a_removed_key_is_refused_repair(bench):
    bench.paired()
    after = replaced(bench)
    after.sync()
    gone = Bench(store=bench.store, clock=bench.clock, files=bench.files,
                 keys=SecretKeys(current=NEW_KEY))
    gone.token = bench.token
    answer = gone.sync()
    assert (answer.status_code, answer.get_json()) == (401, {'error': 'repair'})


def test_an_emergency_replacement_refuses_every_token(bench):
    bench.paired()
    bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR)
    bench.relay.pair_connector(RIO, OTHER_CODE, 'Lab')
    bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR)
    second = bench.token
    after = replaced(bench, keep_previous=False)
    for token in (second, bench.relay.issue_token(CONNECTOR, GROUP,
                                                  bench.paired_record()['paired_at'])):
        answer = after.sync(token=token)
        assert (answer.status_code, answer.get_json()) == (401, {'error': 'repair'})
    assert after.relay.previous_key_connectors() == []
    assert after.log.events('previous_key_used') == []


def test_previous_key_connectors_lists_exactly_the_connectors_not_yet_renewed(bench):
    bench.paired()
    first = bench.token
    bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR)
    bench.relay.pair_connector(RIO, OTHER_CODE, 'Lab')
    bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR)
    second = bench.token
    after = replaced(bench)
    renewed = after.sync(token=second).get_json()['token']
    after.sync(token=renewed)
    assert after.relay.previous_key_connectors() == [
        {'group': GROUP, 'connector': CONNECTOR, 'name': 'Shop'}]
    assert after.connector_record(OTHER_GROUP, SECOND_CONNECTOR)['token_key'] == \
        fingerprint(NEW_KEY)
    assert after.sync(token=first).status_code == 200


def test_a_renewed_token_verifies_across_a_restart_of_the_front_server(bench):
    bench.paired()
    after = replaced(bench)
    after.token = after.sync().get_json()['token']
    after.sync()
    again = after.restarted()
    assert again.sync().status_code == 200
    assert again.paired_record()['token_key'] == fingerprint(NEW_KEY)
    assert again.log.events('token_key_moved') == []


def test_a_store_that_fails_the_move_answers_the_sync_and_tries_again_at_the_next(bench):
    bench.paired()
    after = replaced(bench)
    after.token = after.sync().get_json()['token']
    after.store.fail_writes = True
    assert after.sync().status_code == 200
    [failed] = after.log.events('record_write_failed')
    assert failed['what'] == 'token_key'
    after.store.fail_writes = False
    assert after.sync().status_code == 200
    assert after.paired_record()['token_key'] == fingerprint(NEW_KEY)


def test_a_connector_removed_meanwhile_is_refused_and_its_key_is_not_moved(bench):
    bench.paired()
    after = replaced(bench)
    after.token = after.sync().get_json()['token']
    paired_at = after.connector_record()['paired_at']
    after.relay.remove_connector(ALEX, CONNECTOR, paired_at)
    assert after.sync().status_code == 403
    assert after.connector_record()['token_key'] is None


def test_a_connector_paired_after_the_replacement_collects_a_token_under_the_current_key():
    keys = SecretKeys(current=NEW_KEY, previous=KEY)
    bench = Bench(keys=keys)
    bench.paired()
    assert bench.paired_record()['token_key'] == fingerprint(NEW_KEY)
    assert bench.relay.previous_key_connectors() == []
    assert 'token' not in bench.sync().get_json()


def test_no_line_holds_either_key_or_either_token(bench):
    bench.paired()
    old = bench.token
    after = replaced(bench)
    new = after.sync().get_json()['token']
    after.token = new
    after.sync()
    after.files.add(sliced_file())
    after.relay.send(ALEX, sliced_file())
    text = repr(list(bench.log) + list(after.log))
    for secret in (old, new, KEY.decode(), NEW_KEY.decode(), KEY.hex(), NEW_KEY.hex()):
        assert secret not in text


@pytest.mark.parametrize('base_url', ['https://relay.test', 'http://relay.test'])
def test_the_relay_hands_the_new_token_over_the_connection_the_connector_chose(base_url):
    """The relay takes the connector's requests over plain HTTP as over HTTPS (the design of
    Thu 2026-12-03, "A plain connection"): the new token goes back the way the sync came."""
    bench = Bench(settings=RelaySettings())
    bench.keys = SecretKeys(current=KEY)
    body = {'code': 'B6MQDN77', 'connector': CONNECTOR}
    post = bench.client.post
    post('/printer/connector/pair', json=body, base_url=base_url, headers=AGENT)
    bench.relay.pair_connector(ALEX, 'B6MQDN77', 'Shop')
    token = post('/printer/connector/pair', json=body, base_url=base_url,
                 headers=AGENT).get_json()['token']
    after = Bench(store=bench.store, clock=bench.clock, files=bench.files,
                  keys=SecretKeys(current=NEW_KEY, previous=KEY),
                  settings=RelaySettings())
    headers = dict(AGENT, Authorization=f'Bearer {token}')
    answer = after.client.post('/printer/connector/sync', json={}, headers=headers,
                               base_url=base_url)
    assert answer.status_code == 200 and answer.get_json()['token']
    assert answer.get_json()['token'] != token


def test_the_fingerprint_is_the_contracts():
    assert rec.key_fingerprint(KEY) == fingerprint(KEY)
