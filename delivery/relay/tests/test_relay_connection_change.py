"""A connection change, the relay's half (README-details.md, "A connection change";
contracts/relay-caller.md, "The call for a connection change" and "A connection change in the
relay's memory"): the call and its refusals, the change held in memory only and given to the
connector at its sync, its six states, the results passed back, a second relay that never
held it, two users, no count of rejected access codes, and no access code in any line, record
or answer to a page.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock. Every access code is made up at run time."""

import json
import secrets
import threading

import pytest

from penguin_delivery_relay import RelaySettings, abilities
from penguin_delivery_relay import connection_change as cc

from service_fakes import ALEX, ALEX_ELSEWHERE, CONNECTOR, GROUP, SAM, Bench, Clock
from test_relay_outage import (BOOT, INCIDENT, OTHER_BOOT, SERIAL, connected, fixture,
                               new_bench, paired, printer, unreachable)

#: The real seconds a test waits for a held sync's answer: a ceiling, reached only by a test
#: that is already failing.
CEILING_S = 10.0
#: A connector of before: it lists none of the three abilities of a connection change.
BEFORE = ','.join(sorted(set(abilities.RELAYS) - {
    'connection_change', 'connection_value_access_code', 'connection_value_address'}))


def made_up_code():
    """An access code made up at run time, of the form a printer's has."""
    return secrets.token_hex(4)


@pytest.fixture
def bench():
    return paired(new_bench())


def change(bench, values, asker=ALEX, **kwargs):
    """The call, for the group's paired printer."""
    return bench.relay.connection_change(asker, printer(bench, asker)['id'], values, **kwargs)


def sync(bench, snapshot=None, report=None):
    """A sync of the connector, naming a change's results when `report` is given; returns
    its answer's JSON."""
    body = dict(snapshot if snapshot is not None else unreachable('access_code_rejected'))
    if report is not None:
        body['connection_change'] = report
    answer = bench.sync(body)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def report(change_id, **results):
    return {'id': change_id, 'results': results, 'other_serial_end': None}


def lines(bench, event='connection_change'):
    return bench.log.events(event)


def shown(bench, asker=ALEX):
    return printer(bench, asker)['connection_change']


# -- the call -------------------------------------------------------------------------------

def test_a_change_is_held_and_given_at_the_next_sync(bench):
    code = made_up_code()
    answer = change(bench, {'access_code': code})
    assert answer.status == 202
    held = answer.body['printer']['connection_change']
    assert cc.CHANGE_ID_RE.fullmatch(held['id'])
    assert held == {'id': held['id'], 'state': 'sending', 'results': {'access_code': None},
                    'by': {'name': 'Alex Chen', 'you': True},
                    'asked_at': '2026-12-06T22:10:00Z', 'other_serial_end': None}
    [given] = sync(bench)['connection_changes']
    assert given == {'id': held['id'], 'printer': bench.printer_id, 'add': False,
                     'values': {'access_code': code}}
    assert sync(bench)['connection_changes'] == [given]         # until a sync names it
    assert shown(bench, SAM)['by'] == {'name': 'Alex Chen', 'you': False}


@pytest.mark.parametrize('values', [{'address': '192.168.1.57'},
                                    {'address': 'shop-h2s.local'},
                                    {'address': 'fe80::1'},
                                    {'access_code': '!~ab', 'address': '10.0.0.57'}])
def test_each_value_and_both_are_held(bench, values):
    answer = change(bench, values)
    assert answer.status == 202
    assert set(answer.body['printer']['connection_change']['results']) == set(values)
    assert sync(bench)['connection_change']['values'] == values


def test_each_refusal():
    # The user's limit of changes raised: every refusal here is counted (that limit is
    # test_the_users_limit_of_changes_refuses_with_429's).
    bench = paired(new_bench(settings=RelaySettings(end_settle_s=0.0, changes_per_minute=100)))
    # 404: no printer of that id in the group (another pairing's, or none).
    for asker, printer_id in ((ALEX, 'p0000000000000000'), (ALEX, None),
                              (ALEX_ELSEWHERE, printer(bench)['id'])):
        answer = bench.relay.connection_change(asker, printer_id, {'address': '192.168.1.57'})
        assert (answer.status, answer.body['code']) == (404, 'delivery.printer_unknown')
        assert answer.body['message'] == 'This printer is no longer in this Onshape group.'
        assert answer.body['remedy'] == 'Choose another printer.'
        assert answer.body['retryable'] is False
    # 422: an access code that cannot be one; an address that is no IP address or host name.
    for bad in ('abc', 'a' * 33, 'ab cd', 'abcé', 'abc\n'):
        answer = change(bench, {'access_code': bad, 'address': '192.168.1.57'})
        assert (answer.status, answer.body['code']) == (422, 'delivery.access_code_invalid')
        assert answer.body['message'] == 'That is not an access code.'
        # The detail names the rule the value broke, the same words whatever the value: it
        # holds neither the value nor its length.
        assert answer.body['detail'] == cc.access_code_refusal('ab')
    # An IPv6 address with a zone is refused: the connector reads no zone.
    for bad in ('192.168.1.400', '192.168.1', 'shop h2s', 'h2s_shop', 'a' * 254, '',
                'fe80::1%eth0'):
        answer = change(bench, {'address': bad})
        assert (answer.status, answer.body['code']) == (422, 'delivery.address_invalid')
        assert answer.body['message'] == 'That is not an IP address.'
    # The access code is checked before the address.
    answer = change(bench, {'access_code': 'ab', 'address': 'bad address'})
    assert answer.body['code'] == 'delivery.access_code_invalid'
    # 409: a connector heard since the start that lists none of the abilities.
    bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities': BEFORE})
    sync(bench)
    answer = change(bench, {'access_code': made_up_code()})
    assert (answer.status, answer.body['code']) == (409,
                                                    'delivery.connection_change_unavailable')
    assert answer.body['message'] == \
        'This printer connector is too old to take changes from this page.'
    assert answer.body['detail'].endswith(
        'the change needs connection_change and connection_value_access_code')
    # One that lists the change but not the address's value.
    bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities':
                                       'connection_change,connection_value_access_code'})
    sync(bench)
    assert change(bench, {'access_code': made_up_code()}).status == 202
    answer = change(bench, {'address': '192.168.1.57'})
    assert (answer.status, answer.body['code']) == (409,
                                                    'delivery.connection_change_unavailable')
    # Each refusal is a line with its code; none of them holds a change.
    refused = [line for line in lines(bench) if line.get('status')]
    assert {line['code'] for line in refused} == {
        'delivery.printer_unknown', 'delivery.access_code_invalid',
        'delivery.address_invalid', 'delivery.connection_change_unavailable'}


def test_the_users_limit_of_changes_refuses_with_429(bench):
    bench.clock.advance(60)                    # the bench's pairing counted toward it
    for _ in range(10):
        assert change(bench, {'address': '192.168.1.57'}).status == 202
    answer = change(bench, {'address': '192.168.1.57'})
    assert (answer.status, answer.body['code']) == (429, 'delivery.rate_limited')
    assert 'Retry-After' in answer.headers


# -- its states ------------------------------------------------------------------------------

def to_state(bench, state):
    """A change brought to `state`; returns its id."""
    if state == 'too_old':
        # The connector not heard since the relay started is waited for, then syncs without
        # the abilities.
        bench = bench.restarted()
        change_id = change(bench, {'access_code': made_up_code()}).body['printer'][
            'connection_change']['id']
        bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities': BEFORE})
        assert 'connection_change' not in sync(bench)
        return bench, change_id
    change_id = change(bench, {'access_code': made_up_code()}).body['printer'][
        'connection_change']['id']
    if state == 'sending':
        return bench, change_id
    if state == 'not_collected':
        bench.clock.advance(600)
        return bench, change_id
    sync(bench)
    sync(bench, report=report(change_id, access_code=None))
    if state == 'collected':
        return bench, change_id
    if state == 'done':
        sync(bench, report=report(change_id, access_code='applied'))
        return bench, change_id
    assert state == 'forgotten'
    sync(bench, unreachable('access_code_rejected', boot=OTHER_BOOT))
    return bench, change_id


@pytest.mark.parametrize('state', ['sending', 'collected', 'done', 'not_collected',
                                   'forgotten', 'too_old'])
def test_each_state_of_a_change(bench, state):
    bench, change_id = to_state(bench, state)
    held = shown(bench)
    assert (held['id'], held['state']) == (change_id, state)
    # The values are in memory only while the change waits to be collected.
    # (Read as a bool, so that a failure prints no value.)
    forgotten = bench.relay._changes[(GROUP, bench.printer_id)].values is None
    assert forgotten is (state != 'sending')
    [last] = [line for line in lines(bench) if line.get('change_id') == change_id][-1:]
    assert last['state'] == state
    assert last['values'] == ['access_code'] and last['user_key'] == ALEX.user_key
    # Given at a sync only while it is sending.
    answer = sync(bench)
    assert ('connection_change' in answer) is (state == 'sending')


def test_the_values_are_forgotten_once_collected_or_ended(bench):
    code = made_up_code()
    change_id = change(bench, {'access_code': code}).body['printer']['connection_change']['id']
    held = bench.relay._changes[(GROUP, bench.printer_id)]
    assert held.values == {'access_code': code}
    sync(bench)
    sync(bench, report=report(change_id, access_code=None))
    assert held.values is None and held.state == 'collected'


def test_pending_then_a_final_result_is_done(bench):
    change_id = change(bench, {'access_code': made_up_code()}).body['printer'][
        'connection_change']['id']
    sync(bench)
    sync(bench, report=report(change_id, access_code='pending'))
    assert (shown(bench)['state'], shown(bench)['results']) == \
        ('collected', {'access_code': 'pending'})
    sync(bench, report=report(change_id, access_code='rejected'))
    assert (shown(bench)['state'], shown(bench)['results']) == \
        ('done', {'access_code': 'rejected'})
    # A final result is never replaced.
    sync(bench, report=report(change_id, access_code='applied'))
    assert shown(bench)['results'] == {'access_code': 'rejected'}


def test_each_result_reaches_the_printer_object(bench):
    for values, results, other in (
            ({'address': '192.168.1.57'}, {'address': 'address_silent'}, None),
            ({'address': '192.168.1.57'}, {'address': 'address_other_serial'}, '9C31'),
            ({'access_code': made_up_code()}, {'access_code': 'not_this_printer'}, None),
            ({'access_code': made_up_code(), 'address': '192.168.1.57'},
             {'access_code': 'applied', 'address': 'applied'}, None)):
        change_id = change(bench, values).body['printer']['connection_change']['id']
        sync(bench)
        sync(bench, report=dict(report(change_id, **results), other_serial_end=other
                                or '01P00A0000ZZZZ'))
        held = shown(bench)
        assert (held['state'], held['results'], held['other_serial_end']) == \
            ('done', results, other)


def test_an_address_applied_is_written_as_who_entered_it_until_it_is_no_longer_used(bench):
    change_id = change(bench, {'address': '192.168.1.57'}, asker=SAM).body['printer'][
        'connection_change']['id']
    sync(bench)
    sync(bench, report=report(change_id, address='applied'))
    entered = bench.paired_record()['address_entered']
    assert entered == {'by': {'user_key': SAM.user_key, 'name': 'Sam Rivera'},
                       'at': '2026-12-06T22:10:00Z'}
    body = connected()
    body['printer'] = dict(body['printer'], address='192.168.1.57', found_by='entered',
                           found_age_s=3)
    sync(bench, body)
    assert printer(bench)['address_source'] == {
        'found_by': 'entered', 'age_s': 3, 'by': {'name': 'Sam Rivera', 'you': False}}
    assert printer(bench, SAM)['address_source']['by']['you'] is True
    body['printer'] = dict(body['printer'], found_by='searched')
    sync(bench, body)
    assert 'address_entered' not in bench.paired_record()


def test_an_ended_change_is_kept_an_hour_then_forgotten(bench):
    to_state(bench, 'done')
    bench.clock.advance(3599)
    assert shown(bench)['state'] == 'done'
    bench.clock.advance(1)
    assert shown(bench) is None


def test_the_figures_are_settings():
    bench = paired(new_bench(settings=RelaySettings(end_settle_s=0.0,
                                                    connection_change_hold_s=0.5,
                                                    connection_change_kept_s=0.25)))
    change(bench, {'address': '192.168.1.57'})
    bench.clock.advance(0.5)
    assert shown(bench)['state'] == 'not_collected'
    bench.clock.advance(0.25)
    assert shown(bench) is None


def test_the_tick_ends_a_change_not_collected_with_its_line(bench):
    change(bench, {'address': '192.168.1.57'})
    bench.clock.advance(600)
    bench.relay.tick()
    assert lines(bench)[-1]['state'] == 'not_collected'


def test_removing_the_printer_forgets_the_change(bench):
    change(bench, {'access_code': made_up_code()})
    assert bench.relay.remove_printer(ALEX, bench.printer_id).body == {'removed': True}
    assert (GROUP, bench.printer_id) not in bench.relay._changes


def test_a_result_for_a_change_not_held_is_one_line_and_dropped(bench):
    for _ in range(3):
        answer = sync(bench, report=report('c' + '0' * 16, access_code='pending'))
        assert 'connection_change' not in answer
    [line] = lines(bench, 'connection_change_result_dropped')
    assert line == {'group': GROUP, 'connector': CONNECTOR, 'printer': bench.printer_id,
                    'change_id': 'c' + '0' * 16, 'results': {'access_code': 'pending'}}
    sync(bench, report=report('c' + '0' * 16, access_code='applied'))
    assert len(lines(bench, 'connection_change_result_dropped')) == 2
    # A report naming none, or of another form, writes nothing.
    sync(bench, report=report('c' + '1' * 16, access_code=None))
    sync(bench, report={'id': 'not an id', 'results': {'access_code': 'applied'}})
    assert len(lines(bench, 'connection_change_result_dropped')) == 2


def test_a_sync_never_held_while_a_change_waits(bench):
    change(bench, {'address': '192.168.1.57'})
    body = bench.body(dict(unreachable('no_answer'), hold=True))
    answer = bench.client.post('/printer/connector/sync', json=body, headers=bench.headers())
    assert answer.get_json()['connection_changes'][0]['values'] == {'address': '192.168.1.57'}


def test_a_held_sync_is_answered_for_a_change(bench):
    done = threading.Event()
    got = {}
    client = bench.relay.connector_app.test_client()
    body = bench.body(dict(connected(), hold=True))
    headers = bench.headers()

    def run():
        try:
            got['answer'] = client.post('/printer/connector/sync', json=body, headers=headers)
        finally:
            done.set()

    thread = threading.Thread(target=run, name='held-sync', daemon=True)
    thread.start()
    bench.clock.wait_for_sleepers(1)
    code = made_up_code()
    change(bench, {'access_code': code})
    assert done.wait(CEILING_S), 'the held sync was never answered'
    thread.join(CEILING_S)
    assert got['answer'].get_json()['connection_changes'][0]['values'] == {'access_code': code}


# -- across a deploy, and two users ------------------------------------------------------------

def test_a_second_relay_that_never_held_the_change(bench):
    """A front server process that never held the change: its printer object has none, a
    result for it is dropped, and the tab's change sent again with its id and its age is held
    under that id, its ten minutes from the user's Save."""
    code = made_up_code()
    first = change(bench, {'access_code': code}).body['printer']['connection_change']
    other = bench.restarted()
    assert shown(other) is None
    bench.clock.advance(120)
    again = other.relay.connection_change(ALEX, printer(other)['id'], {'access_code': code},
                                          first['id'], 120)
    held = again.body['printer']['connection_change']
    assert (held['id'], held['state'], held['asked_at']) == \
        (first['id'], 'sending', first['asked_at'])
    assert sync(other)['connection_change']['id'] == first['id']
    bench.clock.advance(480)
    assert shown(other)['state'] == 'not_collected'


def test_a_change_sent_again_that_the_relay_holds_changes_nothing(bench):
    first = change(bench, {'access_code': made_up_code()}).body['printer']['connection_change']
    sync(bench)
    sync(bench, report=report(first['id'], access_code='applied'))
    again = change(bench, {'access_code': made_up_code()}, change=first['id'],
                   entered_age_s=30)
    assert again.body['printer']['connection_change'] == dict(first, state='done',
                                                              results={'access_code':
                                                                       'applied'})
    assert 'connection_change' not in sync(bench)


def test_two_users(bench):
    """The later change replaces the earlier; a resend of the earlier changes nothing and
    names the later, by which the earlier tab learns it was replaced."""
    alex = change(bench, {'access_code': made_up_code()}).body['printer']['connection_change']
    bench.clock.advance(20)
    sams_code = made_up_code()
    sam = change(bench, {'access_code': sams_code}, asker=SAM).body['printer'][
        'connection_change']
    assert sam['id'] != alex['id']
    resent = change(bench, {'access_code': made_up_code()}, change=alex['id'],
                    entered_age_s=40)
    assert resent.status == 202
    assert resent.body['printer']['connection_change'] == dict(sam, by={'name': 'Sam Rivera',
                                                                        'you': False})
    assert sync(bench)['connection_change']['values'] == {'access_code': sams_code}


def test_a_resend_of_an_older_change_never_replaces_a_newer_one_that_ended(bench):
    bench2 = bench.restarted()
    older = change(bench, {'access_code': made_up_code()}).body['printer']['connection_change']
    bench.clock.advance(60)
    newer = change(bench2, {'access_code': made_up_code()}, asker=SAM).body['printer'][
        'connection_change']
    sync(bench2)
    sync(bench2, report=report(newer['id'], access_code='applied'))
    resent = change(bench2, {'access_code': made_up_code()}, change=older['id'],
                    entered_age_s=60)
    assert resent.body['printer']['connection_change']['id'] == newer['id']


# -- old and new together -----------------------------------------------------------------------

def test_a_connector_of_before(bench):
    """Heard since the start without the abilities: `409`. Not heard since the start: waited
    for, then `too_old` at its first sync without them."""
    bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities': BEFORE})
    sync(bench)
    assert change(bench, {'access_code': made_up_code()}).status == 409
    assert printer(bench)['connector']['outdated'] is True
    later, change_id = to_state(bench, 'too_old')
    assert shown(later)['state'] == 'too_old'


# -- no limit of its own -------------------------------------------------------------------------

def test_no_count_of_rejections(bench):
    """Twenty rejected changes in a row, ten a minute, each held and given; the eleventh in a
    minute refused only by the limit every change has. Each try is in the log with who, when,
    the printer and the result."""
    bench.clock.advance(60)                    # the bench's pairing counted toward the limit
    for minute in range(2):
        for _ in range(10):
            code = made_up_code()
            change_id = change(bench, {'access_code': code}).body['printer'][
                'connection_change']['id']
            assert sync(bench)['connection_change']['values'] == {'access_code': code}
            sync(bench, report=report(change_id, access_code='rejected'))
            assert shown(bench)['results'] == {'access_code': 'rejected'}
            bench.clock.advance(1)
        refused = change(bench, {'access_code': made_up_code()})
        assert (refused.status, refused.body['code']) == (429, 'delivery.rate_limited')
        bench.clock.advance(60)
    done = [line for line in lines(bench) if line.get('state') == 'done']
    assert len(done) == 20
    for line in done:
        assert line['results'] == {'access_code': 'rejected'}
        assert (line['group'], line['connector'], line['user_key']) == \
            (GROUP, CONNECTOR, ALEX.user_key)
    expected = fixture('log-line-connection-change.json')['fields']
    assert set(done[0]) == set(expected) | {'printer'}
    assert done[0]['printer'] == bench.printer_id


# -- no access code anywhere ---------------------------------------------------------------------

def test_the_access_code_is_in_no_line_record_or_answer(bench):
    """An access code made up here is in no line the relay writes, no record of the store, no
    answer to a page, in every state of a change, a refusal and a second relay included: only
    in the sync answers that give it to the connector."""
    codes = []
    answers = []

    def entered(target, values, **kwargs):
        codes.extend(v for k, v in values.items() if k == 'access_code')
        answer = change(target, values, **kwargs)
        answers.append(answer.body)
        return answer

    first = entered(bench, {'access_code': made_up_code()}).body['printer'][
        'connection_change']
    given = [sync(bench)]
    sync(bench, report=report(first['id'], access_code='pending'))
    answers.append(printer(bench))
    sync(bench, report=report(first['id'], access_code='rejected'))
    entered(bench, {'access_code': made_up_code(), 'address': 'bad address'})   # a refusal
    entered(bench, {'access_code': made_up_code() + ' '})                       # a refusal
    second = entered(bench, {'access_code': made_up_code()}).body['printer'][
        'connection_change']
    given.append(sync(bench))
    sync(bench, report=report(second['id'], access_code=None))                  # collected
    sync(bench, unreachable('access_code_rejected', boot=OTHER_BOOT))           # forgotten
    assert shown(bench)['state'] == 'forgotten'
    entered(bench, {'access_code': made_up_code()})
    bench.clock.advance(600)                                                    # not_collected
    answers.append(printer(bench))
    other = bench.restarted()
    entered(other, {'access_code': codes[-1]}, change=second['id'], entered_age_s=5)
    other.agent = dict(other.agent, **{'X-PenguinSlicer-Abilities': BEFORE})
    sync(other)                                                                 # too_old
    answers.append(printer(other))
    assert len(codes) == 6
    texts = [json.dumps(line, default=str) for line in list(bench.log) + list(other.log)]
    texts += [bytes(data).decode('utf-8', 'replace') for data in bench.store.records.values()]
    texts += [json.dumps(body) for body in answers]
    for code in codes:
        for text in texts:
            assert code.strip() not in text
    assert any(codes[0] in json.dumps(answer) for answer in given)
