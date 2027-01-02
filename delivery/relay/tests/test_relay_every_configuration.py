"""The printers and the user's own delivery jobs over every configuration of a user
(contracts/relay-caller.md: `printers` and `mine` with `configurations`): each configuration's
items in the order given, each naming its configuration, counted once in the limit."""

import dataclasses

from penguin_delivery_relay import RelaySettings
from service_fakes import ALEX, GROUP, OTHER_GROUP, Bench, example, sliced_file

OTHER_CONNECTOR = 'd00000000000000b2'
#: Alex's own configuration, Only me.
ONLY_ME = dataclasses.replace(ALEX, group=ALEX.user_key)
#: The front server's order, in which no printer name or send falls by itself.
ORDER = [OTHER_GROUP, GROUP, ALEX.user_key]
CODES = {GROUP: 'B6MQDN77', ALEX.user_key: 'C7NRFP88'}


def two_configurations(**settings):
    """A printer `added` in the Onshape group and one in Only me, each on a connector of its
    own; nothing in the third."""
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, **settings))
    printers, tokens = {}, {}
    for asker, connector, name in ((ALEX, 'd3f8a61c09b27e450', 'Shop H2S'),
                                   (ONLY_ME, OTHER_CONNECTOR, 'Attic H2S')):
        code = CODES[asker.group]
        bench.offer(code, connector)
        assert bench.relay.pair_connector(asker, code, name.split()[0]).status == 201
        assert bench.offer(code, connector).status_code == 200
        printers[asker.group] = bench.printer_added(asker, name, connector=connector)
        tokens[asker.group] = bench.token
        assert bench.sync().status_code == 200
    return bench, printers, tokens


def test_the_lists_hold_each_configurations_items_in_order():
    bench, _printers, _tokens = two_configurations()
    body = bench.relay.printers(ALEX, configurations=ORDER).body
    assert [(p['name'], p['configuration']) for p in body['printers']] == [
        ('Shop H2S', GROUP), ('Attic H2S', ALEX.user_key)]
    assert [(c['name'], c['configuration']) for c in body['connectors']] == [
        ('Shop', GROUP), ('Attic', ALEX.user_key)]
    expected = example('wizard-front/printers-every-configuration.json')
    assert set(body) == set(expected)
    # The example was written before these fields of every item.
    assert set(body['printers'][0]) - set(expected['printers'][0]) <= {'kind', 'stated_model'}
    assert set(expected['printers'][0]) <= set(body['printers'][0])
    alone = bench.relay.printers(ALEX).body
    assert [dict(item, configuration=GROUP) for item in alone['printers']] == \
        body['printers'][:1]


def test_removed_printers_and_additions_name_their_configuration():
    bench, printers, _tokens = two_configurations()
    bench.relay.remove_printer(ONLY_ME, printers[ALEX.user_key])
    added = bench.relay.add_printer(
        ALEX, 'd3f8a61c09b27e450', 'Bench H2S',
        {'serial': '0938ABCD00004F2A', 'address': '192.168.1.40', 'access_code': '40917253'},
        'c' + '1' * 16)
    assert added.status == 202
    body = bench.relay.printers(ALEX, configurations=ORDER).body
    assert [(r['name'], r['configuration']) for r in body['removed']] == [
        ('Attic H2S', ALEX.user_key)]
    assert [(a['name'], a['configuration']) for a in body['additions']] == [('Bench H2S', GROUP)]


def test_mine_holds_every_configurations_jobs():
    bench, printers, tokens = two_configurations()
    jobs = {}
    for asker, slice_id in ((ONLY_ME, '0000beef'), (ALEX, '0000cafe')):
        sliced = sliced_file(slice_id)
        bench.files.add(sliced)
        jobs[asker.group] = bench.relay.send(asker, sliced).body['delivery']['id']
        bench.clock.advance(5)
    body = bench.relay.mine(ONLY_ME, configurations=ORDER).body
    assert [(d['id'], d['configuration']) for d in body['lives']] == [
        (jobs[GROUP], GROUP), (jobs[ALEX.user_key], ALEX.user_key)]
    assert [d['printer'] for d in body['lives']] == [
        bench.relay.printers(ALEX, configurations=[one]).body['printers'][0]['id']
        for one in (GROUP, ALEX.user_key)]
    assert body['live'] == body['lives'][0]                       # the latest sent
    assert set(body['live']) == set(
        example('wizard-front/printer-mine-every-configuration.json')['live'])
    bench.relay.cancel(ONLY_ME, jobs[ALEX.user_key])
    body = bench.relay.mine(ALEX, configurations=ORDER).body
    assert (body['last_print']['id'], body['last_print']['configuration']) == (
        jobs[ALEX.user_key], ALEX.user_key)
    assert 'configuration' not in bench.relay.mine(ALEX).body['live']


def test_it_counts_once():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, status_per_minute=2))
    assert bench.relay.printers(ALEX, configurations=ORDER).status == 200
    assert bench.relay.mine(ALEX, configurations=ORDER).status == 200
    assert bench.relay.printers(ALEX, configurations=ORDER).status == 429
