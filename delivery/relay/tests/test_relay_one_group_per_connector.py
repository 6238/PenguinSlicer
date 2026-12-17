"""A printer connector paired again, and a printer connector in two Onshape groups (several
printers' details, "Adding and removing across a restart", rule 9; contracts/connector-relay.md,
To be built: the pair offer, the answer that gives the token, `403` for a removed pairing).

A connector id may be paired into a second group while its record in the first stays `paired`
(offline there): everything the relay holds for a printer is reached through the group and the
printer's id, and a token names one group's pairing, so that one group's sends never reach
another's printer. Pairing the same id again into the same group keeps its printers (`kept`);
an earlier pairing that was removed is said (`earlier_removed`), and the connector then starts
empty; a token of the removed pairing is refused `403` with `removed` and its pairing, any
other earlier token with a bare `403`.

The contract's Relay on the fakes of service_fakes."""

from penguin_delivery_relay import Asker

from service_fakes import AGENT, ALEX, CONNECTOR, GROUP, OTHER_GROUP, Bench, sliced_file

#: A signed-in user of another group.
MALLORY = Asker('7c3f5d2b4e0a7f6d1b9c4567', 'Mallory Stone', OTHER_GROUP)
MALLORY_CODE = 'X4KZ9QW2'
#: A new code the connector shows when `pair` runs again.
FRESH_CODE = 'C7NRFP88'
OTHER_CONNECTOR = 'd00000000000000b2'


def offer(bench, code, *, connector=CONNECTOR, token=None, pairing=None, address='127.0.0.1'):
    """An offer as the connector makes it, with the earlier pairing it holds."""
    headers = dict(AGENT)
    if token is not None:
        headers['Authorization'] = f'Bearer {token}'
    body = {'code': code, 'connector': connector}
    if pairing is not None:
        body['pairing'] = pairing
    return bench.client.post('/printer/connector/pair', headers=headers,
                             environ_base={'REMOTE_ADDR': address}, json=body)


def pairing_of(bench, group=GROUP):
    record = bench.connector_record(group)
    return {'group': group, 'paired_at': record['paired_at']}


def paired_again(bench, asker, code=FRESH_CODE, name='Shop', pairing=None):
    """`pair` run again at the connector: a new code, offered with its earlier pairing, typed
    into `asker`'s group; returns the answer that gives the token."""
    assert offer(bench, code, pairing=pairing).status_code == 404
    assert bench.relay.pair_connector(asker, code, name).status == 201
    answer = offer(bench, code, pairing=pairing)
    assert answer.status_code == 200, answer.get_json()
    bench.token = answer.get_json()['token']
    return answer.get_json()


# -- pairing again into the same group --------------------------------------------------------

def test_paired_again_into_its_group_keeps_its_printers_and_refuses_the_old_token():
    bench = Bench().paired()
    old_token = bench.token
    bench.clock.advance(60)
    answer = paired_again(bench, ALEX, pairing=pairing_of(bench))
    assert answer['kept'] == [bench.printer_id] and answer['earlier_removed'] is False
    assert bench.printer_record()['state'] == 'added'
    assert bench.sync().status_code == 200
    refused = bench.sync(token=old_token)
    assert (refused.status_code, refused.get_json()) == (403, {'error': 'unpaired'})


def test_paired_again_with_its_settings_file_lost_ends_the_printer_it_no_longer_lists():
    bench = Bench().paired()
    bench.clock.advance(60)
    assert paired_again(bench, ALEX)['kept'] == [bench.printer_id]
    printer_id, bench.printer_id = bench.printer_id, None
    assert bench.sync().status_code == 200          # its first sync lists no printer
    ended = bench.printer_record(printer_id=printer_id)
    assert (ended['state'], ended['why']) == ('ended', 'not_on_connector')
    assert bench.relay.printers(ALEX).body['removed'] == [
        {'printer': printer_id, 'name': 'Shop H2S', 'by': None}]


# -- a removed connector ------------------------------------------------------------------------

def test_a_removed_connector_is_refused_with_its_pairing_on_every_route():
    bench = Bench().paired()
    pairing = pairing_of(bench)
    job = bench.collected()
    assert bench.relay.remove_connector(ALEX, CONNECTOR, pairing['paired_at']).body == \
        {'removed': True}
    expected = {'error': 'unpaired', 'removed': True, 'pairing': pairing['paired_at']}
    for answer in (bench.sync(), bench.ack(job), bench.start(job),
                   bench.client.get('/printer/connector/ping', headers=bench.headers())):
        assert (answer.status_code, answer.get_json()) == (403, expected)


def test_a_removed_connector_paired_again_is_told_its_earlier_pairing_was_removed():
    bench = Bench().paired()
    pairing = pairing_of(bench)
    old_token = bench.token
    bench.relay.remove_connector(ALEX, CONNECTOR, pairing['paired_at'])
    bench.clock.advance(60)
    answer = paired_again(bench, ALEX, pairing=pairing)
    assert (answer['kept'], answer['earlier_removed']) == ([], True)
    # The old token after the new pairing: a bare 403, nothing forgotten by it.
    refused = bench.sync(token=old_token)
    assert (refused.status_code, refused.get_json()) == (403, {'error': 'unpaired'})


def test_a_late_repeat_of_a_removal_naming_the_earlier_pairing_changes_nothing():
    bench = Bench().paired()
    pairing = pairing_of(bench)
    bench.relay.remove_connector(ALEX, CONNECTOR, pairing['paired_at'])
    bench.clock.advance(60)
    paired_again(bench, ALEX, pairing=pairing)
    answer = bench.relay.remove_connector(ALEX, CONNECTOR, pairing['paired_at'])
    assert answer.body == {'removed': False}
    assert bench.connector_record()['state'] == 'paired'


# -- two groups --------------------------------------------------------------------------------

def test_paired_into_another_group_it_stays_paired_offline_in_the_first():
    bench = Bench().paired()
    bench.clock.advance(60)
    answer = paired_again(bench, MALLORY, pairing=pairing_of(bench))
    assert (answer['kept'], answer['earlier_removed']) == ([], False)
    assert bench.connector_record(GROUP)['state'] == 'paired'
    assert bench.relay.printers(ALEX).body['printers'][0]['id'] == bench.printer_id


def test_one_groups_send_never_reaches_the_other_groups_token():
    bench = Bench().paired()
    first = bench.token
    paired_again(bench, MALLORY)
    other = bench.token
    bench.token = first
    job = bench.send()
    assert bench.sync_body({'printers': []}, token=other).get_json()['jobs'] == []
    assert bench.sync().get_json()['job']['id'] == job


def test_a_stranger_offering_a_paired_connectors_id_never_obtains_its_groups_token():
    bench = Bench().paired()
    assert offer(bench, MALLORY_CODE).status_code == 404
    assert bench.relay.pair_connector(MALLORY, MALLORY_CODE, 'Mine').status == 201
    token = offer(bench, MALLORY_CODE).get_json()['token']
    assert bench.relay.read_token(token) == (CONNECTOR, OTHER_GROUP)
    job = bench.send()
    assert bench.sync_body({'printers': []}, token=token).get_json()['jobs'] == []
    assert bench.record(job)['collected_at'] is None


# -- offers ------------------------------------------------------------------------------------

def test_a_code_offered_by_two_connectors_pairs_neither():
    bench = Bench()
    offer(bench, MALLORY_CODE)
    offer(bench, MALLORY_CODE, connector=OTHER_CONNECTOR)
    answer = bench.relay.pair_connector(ALEX, MALLORY_CODE, 'Shop')
    assert (answer.status, answer.body['code']) == (404, 'delivery.pairing_code_unknown')


def test_a_strangers_code_under_a_connectors_id_does_not_displace_its_offer():
    bench = Bench()
    offer(bench, FRESH_CODE)
    offer(bench, MALLORY_CODE, address='10.0.0.66')
    assert bench.relay.pair_connector(ALEX, FRESH_CODE, 'Shop').status == 201


def test_a_connectors_new_code_from_its_own_address_replaces_its_earlier_one():
    bench = Bench()
    offer(bench, FRESH_CODE)
    offer(bench, MALLORY_CODE)
    assert bench.relay.pair_connector(ALEX, FRESH_CODE, 'Shop').status == 404
    assert bench.relay.pair_connector(ALEX, MALLORY_CODE, 'Shop').status == 201


def test_a_send_to_one_group_is_never_collected_by_the_others_sync():
    bench = Bench().paired()
    bench.files.add(sliced_file())
    paired_again(bench, MALLORY)
    job = bench.relay.send(ALEX, sliced_file()).body['delivery']['id']
    assert bench.record(job)['printer'] == bench.printer_id
