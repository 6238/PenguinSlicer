"""A connector id belongs to at most one group at any moment, and everything the relay holds
for a printer is reached through the group as well as the connector.

The final review found that two groups' paired-printer records could name one connector id,
and that the relay's working memory was keyed by the connector id alone, so that a user
outside a group could print on its printer and fetch its sliced files: as an attack (a
code of her own offered under the victim's connector id) and in honest use (`pair --fresh`
on a paired connector, its code typed into a second group). These are those two cases and
what closes them:

- an offer under a connector id that a group's record names is on offer only when it
  carries that connector's token for that group (the connector's former token, which
  `pair --fresh` keeps for this), or the code whose hash that record holds;
- a code typed into a second group by the connector a first group's record names ends the
  first pairing (its users see no printer paired), unless a delivery job of the first
  group has not ended, when it is refused as a wrong code is;
- the relay's memory of a printer (its job slot, its status, its held syncs, its last
  sync) is keyed by the group and the connector, so that a record planted or left over
  never shares a job slot with another group's.

The contract's Relay on the fakes of service_fakes."""

import json

from penguin_delivery_relay import Asker
from penguin_delivery_relay.limits import Limit
from penguin_delivery_relay.records import FORMAT

from service_fakes import (AGENT, ALEX, CODE, CONNECTOR, GROUP, OTHER_GROUP, Bench, running,
                           sliced_file)

#: A signed-in user of another group, who knows the first group's connector id.
MALLORY = Asker('7c3f5d2b4e0a7f6d1b9c4567', 'Mallory Stone', OTHER_GROUP)
MALLORY_CODE = 'X4KZ9QW2'
#: The new code `pair --fresh` shows on the first group's connector.
FRESH_CODE = 'C7NRFP88'
OTHER_CONNECTOR = 'd00000000000000b2'


def offer(bench, code, *, connector=CONNECTOR, token=None, name='Shop H2S', address='127.0.0.1'):
    """An offer as the connector makes it, with its former token when it has one."""
    headers = dict(AGENT)
    if token is not None:
        headers['Authorization'] = f'Bearer {token}'
    return bench.client.post('/printer/connector/pair', headers=headers,
                             environ_base={'REMOTE_ADDR': address},
                             json={'code': code, 'connector': connector, 'printer_name': name,
                                   'printer_model': 'H2S'})


def missing(bench, group):
    return f'printer/paired/{group}.json' not in bench.store.list('printer/paired/')


# -- the attack ----------------------------------------------------------------------------

def test_a_stranger_offering_a_paired_connectors_id_is_never_on_offer():
    bench = Bench().paired()
    victim = bench.token
    assert offer(bench, MALLORY_CODE).status_code == 404
    answer = bench.relay.pair(MALLORY, MALLORY_CODE)
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert offer(bench, MALLORY_CODE).status_code == 404          # no token for her group
    assert missing(bench, OTHER_GROUP)
    assert bench.paired_record()['connector'] == CONNECTOR
    refused = [line for line in bench.log.events('connector_request')
               if line.get('route') == 'pair' and line.get('code') == 'connector_id_taken']
    assert refused and refused[0]['connector'] == CONNECTOR
    # The first group's printer and its sends are untouched.
    job = bench.send()
    assert bench.sync(token=victim).get_json()['job']['id'] == job


def test_a_strangers_offer_made_before_a_group_pairs_never_ends_that_pairing():
    """The second review's six steps: a stranger's offer stored while no record named the
    connector is still on offer when a group pairs that connector; typed into her own group, it
    must pair nothing and leave the first group's pairing (and its token) untouched."""
    bench = Bench()
    assert offer(bench, CODE).status_code == 404                          # 1: the connector
    assert offer(bench, MALLORY_CODE, address='203.0.113.9').status_code == 404   # 2
    assert bench.relay.pair(ALEX, CODE).status == 201                     # 3: not collected
    answer = bench.relay.pair(MALLORY, MALLORY_CODE)                      # 4
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert missing(bench, OTHER_GROUP)
    assert bench.paired_record()['connector'] == CONNECTOR
    assert bench.log.events('pairing_ended') == []
    again = offer(bench, MALLORY_CODE, address='203.0.113.9')            # 5
    assert again.status_code == 404
    collected = offer(bench, CODE)                                        # 6: the connector's
    assert collected.status_code == 200
    assert bench.relay.read_token(collected.get_json()['token']) == (CONNECTOR, GROUP)


def test_a_strangers_early_offer_never_ends_a_collected_pairing_either():
    bench = Bench()
    assert offer(bench, MALLORY_CODE, address='203.0.113.9').status_code == 404
    assert offer(bench, CODE).status_code == 404
    assert bench.relay.pair(ALEX, CODE).status == 201
    assert offer(bench, CODE).status_code == 200                          # token collected
    answer = bench.relay.pair(MALLORY, MALLORY_CODE)
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert bench.paired_record()['connector'] == CONNECTOR
    assert missing(bench, OTHER_GROUP)


def test_an_offer_proven_against_an_earlier_pairing_does_not_end_the_current_one():
    """The connector's own `pair --fresh` offer, proven against a first pairing that has since
    ended, does not carry over to the record that names the connector now."""
    bench = Bench().paired()
    former = bench.token
    assert offer(bench, FRESH_CODE, token=former, address='198.51.100.4').status_code == 404
    assert bench.relay.unpair(ALEX).status == 200
    bench.clock.advance(20)       # a pairing is told apart by its paired_at, as a token is
    assert offer(bench, 'K9M2T4PQ').status_code == 404
    assert bench.relay.pair(ALEX, 'K9M2T4PQ').status == 201
    answer = bench.relay.pair(MALLORY, FRESH_CODE)
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert bench.paired_record()['connector'] == CONNECTOR
    assert missing(bench, OTHER_GROUP)


def test_a_stranger_with_a_token_of_another_group_is_not_on_offer_either():
    bench = Bench().paired()
    stranger = bench.relay.issue_token(CONNECTOR, OTHER_GROUP, '2026-11-28T18:12:30Z')
    assert offer(bench, MALLORY_CODE, token=stranger).status_code == 404
    assert bench.relay.pair(MALLORY, MALLORY_CODE).status == 404


def test_a_token_of_a_planted_record_naming_the_connector_is_never_handed_the_groups_job():
    """A record of a second group naming the first group's connector, however it got into the
    store, shares nothing with the first group: not the job slot, not a sync's progress,
    not the start gate, not the printer's status."""
    bench = Bench().paired()
    victim = bench.token
    planted = dict(bench.paired_record(), group=OTHER_GROUP,
                   paired_by={'user_key': MALLORY.user_key, 'name': MALLORY.user_name})
    bench.store.put(f'printer/paired/{OTHER_GROUP}.json', json.dumps(planted).encode())
    hers = bench.relay.issue_token(CONNECTOR, OTHER_GROUP, planted['paired_at'])
    assert bench.sync(token=hers).status_code == 200
    job = bench.send()
    answer = bench.sync(token=hers)
    assert answer.status_code == 200 and answer.get_json()['job'] is None
    # Her sync naming the first group's delivery job moves nothing of it.
    bench.sync(progress={'id': job, 'stage': 'uploading', 'bytes_sent': 5,
                         'bytes_total': 10}, token=hers)
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['stage'] == 'waiting_for_connector'
    bench.token = hers
    assert bench.start(job).status_code == 404
    assert bench.ack(job, ok=False, error='not hers').status_code == 404
    # Her printer shows none of the first group's print, and the first group's connector
    # still collects it.
    assert bench.relay.printer(MALLORY).body['printer']['current'] is None
    collected = bench.sync(token=victim).get_json()['job']
    assert collected['id'] == job
    # Her printer's status is her connector's own: a print at "her" printer is not the first
    # group's printer's.
    bench.sync(running('her_own.gcode.3mf'), token=hers)
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'sending'


def test_one_connector_held_for_two_groups_has_a_held_sync_for_each():
    bench = Bench().paired()
    assert bench.relay.hold_begin((GROUP, CONNECTOR)) is not None
    other = bench.relay.hold_begin((OTHER_GROUP, CONNECTOR))
    assert set(bench.relay._holds) == {(GROUP, CONNECTOR), (OTHER_GROUP, CONNECTOR)}
    assert not other.is_set()


# -- honest use: the connector paired again into a second group ---------------------------------

def test_a_connector_paired_again_into_a_second_group_ends_the_first_pairing():
    bench = Bench().paired()
    former = bench.token
    # `pair --fresh` on the connector's computer: a new code, offered with its former token.
    assert offer(bench, FRESH_CODE, token=former).status_code == 404
    answer = bench.relay.pair(MALLORY, FRESH_CODE)
    assert answer.status == 201
    assert answer.body['printer']['name'] == 'Shop H2S'
    # The first group's users see no printer paired, and cannot send.
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'no_printer'
    assert missing(bench, GROUP)
    sliced = sliced_file()
    bench.files.add(sliced)
    refused = bench.relay.send(ALEX, sliced)
    assert (refused.status, refused.body['code']) == (409, 'delivery.not_paired')
    ended = bench.log.events('pairing_ended')
    assert ended == [{'group': GROUP, 'connector': CONNECTOR, 'by_group': OTHER_GROUP,
                      'user_key': MALLORY.user_key,
                      'why': 'its connector was paired with another group'}]
    # The former token is unpaired; the next offer collects the second group's.
    synced = bench.sync(token=former)
    assert synced.status_code == 403 and synced.get_json() == {'error': 'unpaired'}
    collected = offer(bench, FRESH_CODE, token=former)
    assert collected.status_code == 200
    token = collected.get_json()['token']
    assert bench.relay.read_token(token) == (CONNECTOR, OTHER_GROUP)
    assert bench.sync(token=token).status_code == 200
    assert bench.relay.printer(MALLORY).body['printer']['state'] == 'free'


def test_a_fresh_code_without_the_former_token_is_not_on_offer_while_paired():
    """The reviewer's honest case with a connector that kept no former token: its offers are
    a stranger's, and the first group keeps its printer until it unpairs."""
    bench = Bench().paired()
    assert offer(bench, FRESH_CODE).status_code == 404
    assert bench.relay.pair(MALLORY, FRESH_CODE).status == 404
    assert bench.paired_record()['connector'] == CONNECTOR
    assert bench.relay.unpair(ALEX).status == 200
    assert offer(bench, FRESH_CODE).status_code == 404            # on offer now
    assert bench.relay.pair(MALLORY, FRESH_CODE).status == 201


def test_a_connector_printing_for_its_group_is_not_paired_into_another():
    bench = Bench().paired()
    former = bench.token
    job = bench.printing()
    assert offer(bench, FRESH_CODE, token=former).status_code == 404
    answer = bench.relay.pair(MALLORY, FRESH_CODE)
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert bench.paired_record()['connector'] == CONNECTOR
    assert missing(bench, OTHER_GROUP)
    assert bench.relay.delivery(ALEX, job).body['progress']['stage'] == 'printing'
    # Not counted as a wrong code: the user typed the code the connector shows.
    assert bench.relay.limiter.blocked('wrong_code', f'user:{MALLORY.user_key}',
                                       Limit(1, 60.0)) is None


def test_after_a_restart_the_second_group_still_sees_the_first_groups_connector_id():
    bench = Bench().paired()
    after = bench.restarted()
    assert offer(after, MALLORY_CODE).status_code == 404
    assert after.relay.pair(MALLORY, MALLORY_CODE).status == 404
    assert missing(after, OTHER_GROUP)


# -- two connectors, one code -------------------------------------------------------------------

def test_a_code_offered_by_two_connectors_pairs_neither():
    bench = Bench()
    assert offer(bench, CODE).status_code == 404
    assert offer(bench, CODE, connector=OTHER_CONNECTOR, name='Evil').status_code == 404
    answer = bench.relay.pair(ALEX, CODE)
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')
    assert missing(bench, GROUP)


def test_a_strangers_code_under_an_unpaired_connectors_id_does_not_displace_its_offer():
    bench = Bench()
    assert offer(bench, CODE).status_code == 404
    # The same connector id from another address.
    assert offer(bench, MALLORY_CODE, address='203.0.113.9').status_code == 404
    assert bench.relay.pair(ALEX, CODE).status == 201
    assert bench.paired_record()['printer_name'] == 'Shop H2S'


def test_a_connectors_new_code_from_its_own_address_replaces_its_earlier_one():
    bench = Bench()
    assert offer(bench, CODE).status_code == 404
    assert offer(bench, MALLORY_CODE).status_code == 404           # its newest code
    assert bench.relay.pair(ALEX, CODE).status == 404
    assert bench.relay.pair(ALEX, MALLORY_CODE).status == 201


def test_records_written_by_this_relay_never_name_one_connector_twice():
    bench = Bench().paired()
    former = bench.token
    offer(bench, FRESH_CODE, token=former)
    bench.relay.pair(MALLORY, FRESH_CODE)
    named = []
    for name in bench.store.list('printer/paired/'):
        record = bench.store.json(name)
        assert record['format'] == FORMAT
        named.append(record['connector'])
    assert named == [CONNECTOR]


def test_an_idle_sync_of_the_first_groups_connector_is_answered_when_it_is_paired_elsewhere():
    bench = Bench().paired()
    event = bench.relay.hold_begin((GROUP, CONNECTOR))
    offer(bench, FRESH_CODE, token=bench.token)
    assert not event.is_set()
    assert bench.relay.pair(MALLORY, FRESH_CODE).status == 201
    assert event.is_set()
