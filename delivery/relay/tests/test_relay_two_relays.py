"""Two relays on one store, as at every deploy of the front server at Railway: the new front
server's relay starts while the old one still answers, and the old one lives on for the
draining time (README-details.md, "Two relays at once";
docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").

`old` is a Bench whose relay started long ago; `new = old.restarted()` is a second relay on the
same store, clock and sliced files, started now. A send, a pairing or a token's collection made
through the old relay after the new one read the group is in the store and not in the new
relay's memory: the new relay reads the store before it answers that it does not know it. Once
the front server finds a newer one, its relay stands down: its rounds write nothing."""

import json

import pytest

from penguin_delivery_relay import UnknownDelivery
from penguin_delivery_relay.contract import RelaySettings

from service_fakes import (ALEX, CODE, CONNECTOR, GROUP, IDLE, OTHER_GROUP, Bench, running,
                           sliced_file)

#: The relay's default overlap after its start.
OVERLAP_S = RelaySettings().overlap_s
#: The benches' settings: the relay's defaults, but an end read at once (as every Bench's).
SETTINGS = RelaySettings(end_settle_s=0.0)


@pytest.fixture
def old():
    bench = Bench(settings=SETTINGS, overlap=True)
    bench.clock.advance(3600)          # started an hour ago: its own overlap long over
    bench.relay.tick()                 # its first round read every group
    return bench


def test_the_overlap_is_two_minutes_by_default():
    assert OVERLAP_S == 120.0


def test_a_send_made_through_the_old_relay_reaches_the_connector_through_the_new_one(old):
    old.paired()
    new = old.restarted()
    new.relay.printer(ALEX)                        # the new relay holds the group now
    job = old.send()                               # a page's send, still to the old one
    answer = new.sync()                            # the connector's next sync, to the new one
    assert answer.get_json()['job']['id'] == job
    [found] = new.log.events('record_found')
    assert found['delivery'] == job


def test_a_delivery_job_not_held_is_read_from_the_store_before_it_is_unknown(old):
    old.paired()
    new = old.restarted()
    new.relay.printer(ALEX)
    new.clock.advance(OVERLAP_S)                   # the overlap over: memory held as whole
    job = old.send()
    assert new.relay.delivery(ALEX, job).status == 200
    with pytest.raises(UnknownDelivery):
        new.relay.delivery(ALEX, 'j00000000000000aa')     # in no store either
    with pytest.raises(UnknownDelivery):
        new.relay.delivery(ALEX, 'not an id')             # not looked for


def test_a_pairing_made_through_the_old_relay_collects_its_token_through_the_new_one(old):
    new = old.restarted()
    new.relay.printer(ALEX)                        # the new relay: the group has no printer
    assert old.offer().status_code == 404          # the connector's offer, to the old one
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    collected = new.offer()                        # its next offer, to the new one
    assert collected.status_code == 200, collected.get_json()
    assert new.paired_record()['token_collected_at'] is not None
    assert new.relay.printers(ALEX).body['connectors'][0]['state'] == 'not_heard_from'


def test_an_offer_at_the_new_relay_reads_its_index_afresh_for_a_pairing_made_through_the_old(
        old):
    """The new relay's index of codes is built before the pairing; the pairing is made
    through the old relay, so only the store has it. Within the overlap, the connector's next
    offer, at the new relay, reads the index afresh before it answers "not paired"."""
    new = old.restarted()
    new.relay._index()                             # built now: no code of this group in it
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    assert new.relay._hashes is not None and old.paired_record()['code_hash'] \
        not in new.relay._hashes
    collected = new.offer()
    assert collected.status_code == 200, collected.get_json()
    assert new.paired_record()['token_collected_at'] is not None


def test_a_token_collected_through_the_old_relay_is_taken_by_the_new_one_after_the_overlap(
        old):
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    new = old.restarted()
    new.relay.printer(ALEX)                        # holds the pairing, its token uncollected
    new.clock.advance(OVERLAP_S)
    assert old.offer().status_code == 200          # collected through the old one
    new.token = old.token
    assert new.sync().status_code == 200           # not refused as unpaired
    assert new.sync(token='not a token').status_code == 401


def test_the_first_round_after_the_overlap_reads_every_group_held_again(old):
    new = old.restarted()
    new.relay.printer(ALEX)
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    new.clock.advance(OVERLAP_S)
    new.relay.tick()                               # first round: every group read again
    assert list(new.relay._groups[GROUP].connectors) == [old.paired_record()['connector']]
    assert new.relay._reread_after_overlap is True
    writes = len(new.store.writes)
    new.relay.tick()
    assert len(new.store.writes) == writes


def test_a_store_that_fails_the_round_after_the_overlap_is_tried_again(old):
    new = old.restarted()
    new.relay.tick()
    new.relay.printer(ALEX)
    new.clock.advance(OVERLAP_S)
    new.store.failing = True
    new.relay.tick()
    assert new.relay._reread_after_overlap is False
    assert new.log.events('records_unread')[-1]['group'] == GROUP
    new.store.failing = False
    new.relay.tick()
    assert new.relay._reread_after_overlap is True


def test_a_store_that_fails_a_read_again_leaves_the_call_to_what_is_held(old):
    old.paired()
    new = old.restarted()
    new.relay.printer(ALEX)
    real_list = new.store.list

    def failing_list(prefix):
        raise_it = prefix.startswith('printer/deliveries/')
        if raise_it:
            from penguin_delivery_relay.contract import StoreUnavailable
            raise StoreUnavailable('the fake store fails a listing')
        return real_list(prefix)

    new.store.list = failing_list
    assert new.relay.printer(ALEX).status == 200
    assert new.log.events('records_unread')[-1]['group'] == GROUP


def test_an_unreadable_delivery_record_found_on_reading_again_is_a_store_failure(old):
    old.paired()
    new = old.restarted()
    new.relay.printer(ALEX)
    job = old.send()
    record = json.loads(old.store.records[f'printer/deliveries/{GROUP}/{job}.json'])
    del record['sender']
    old.store.records[f'printer/deliveries/{GROUP}/{job}.json'] = json.dumps(record).encode()
    assert new.relay.printer(ALEX).status == 200
    assert 'sender' in new.log.events('record_unreadable')[-1]['error']


def test_a_removal_through_the_old_relay_is_taken_by_the_new_one(old):
    old.paired()
    new = old.restarted()
    assert new.relay.printer(ALEX).body['printer']['state'] != 'no_printer'
    assert old.relay.remove_printer(ALEX, old.printer_id).body == {'removed': True}
    assert new.relay.printer(ALEX).body['printer']['state'] == 'no_printer'
    assert new.log.events('record_found')[-1]['printer'] == old.printer_id
    # Its next sync, at the new relay, is told to forget the printer.
    assert new.sync().get_json()['forget'] == [old.printer_id]


def test_a_pairing_not_collected_in_time_is_read_again_before_it_is_undone(old):
    """Within the overlap (made long here), the token may have been collected through the
    other relay: the pairing is undone only if the store still shows it uncollected."""
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    new = old.restarted(RelaySettings(end_settle_s=0.0, overlap_s=3600.0))
    new.relay.printer(ALEX)
    new.relay.tick()          # its first round, which reads every group, is behind it
    new.clock.advance(14 * 60)
    assert old.offer().status_code == 200          # collected through the old one
    new.clock.advance(2 * 60)
    new.relay.tick()
    assert new.log.events('pairing_undone') == []
    assert new.paired_record()['token_collected_at'] is not None


def test_a_pairing_not_collected_anywhere_is_undone_within_the_overlap_too(old):
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    new = old.restarted(RelaySettings(end_settle_s=0.0, overlap_s=3600.0))
    new.relay.printer(ALEX)
    new.clock.advance(16 * 60)
    new.relay.tick()
    assert len(new.log.events('pairing_undone')) == 1


def test_a_relay_stood_down_writes_nothing_in_its_rounds(old):
    """A pairing whose token was not collected in time is the newer relay's to undo: the
    one stood down leaves it, and every other write of its rounds."""
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    old.relay.stand_down()
    old.relay.stand_down()                         # said once
    assert len(old.log.events('relay_stood_down')) == 1
    old.clock.advance(16 * 60)
    writes = list(old.store.writes)
    old.relay.tick()
    assert old.store.writes == writes and old.log.events('pairing_undone') == []
    assert old.connector_record()['token_collected_at'] is None


def test_a_relay_stood_down_reads_the_store_for_what_it_does_not_know(old):
    old.paired()
    newer = old.restarted()
    old.relay.printer(ALEX)
    old.relay.stand_down()
    assert newer.sync().status_code == 200         # the connector moved to the newer one
    job = newer.send()                             # a send made through the newer relay
    assert old.relay.delivery(ALEX, job).status == 200
    assert old.relay._others_may_write() is True


def test_a_relay_taken_up_again_writes_in_its_rounds_after_reading_what_the_other_wrote(old):
    """The newer front server died after its claim: the one stood down takes the work up
    again. Its relay's rounds write again, with an overlap from that moment in which it reads
    the store again at each need, and the first round after it reads every group held again."""
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    old.relay.stand_down()
    old.clock.advance(16 * 60)
    old.relay.tick()
    assert old.log.events('pairing_undone') == []          # stood down: the other's to undo
    old.relay.take_up()
    old.relay.take_up()                                    # said once
    assert len(old.log.events('relay_took_up')) == 1
    assert old.relay._others_may_write() is True           # the overlap from the taking up
    old.relay.tick()
    assert len(old.log.events('pairing_undone')) == 1      # its rounds write again
    old.clock.advance(OVERLAP_S)
    assert old.relay._others_may_write() is False
    assert old.relay._reread_after_overlap is False
    old.relay.tick()                                       # every group held read again
    assert old.relay._reread_after_overlap is True


def test_a_relay_never_stood_down_takes_nothing_up(old):
    old.relay.take_up()
    assert old.log.events('relay_took_up') == []
    assert old.relay._others_may_write() is False


def test_a_print_stop_sent_through_the_old_relay_is_known_to_the_new_one(old):
    old.paired()
    job = old.printing()
    new = old.restarted()
    new.relay.printer(ALEX)
    record = old.printer_record()
    record['print_stop'] = {'id': 's0000000000000001', 'print': job, 'watch': None, 'job': job,
                            'asked_by': {'user_key': ALEX.user_key, 'name': ALEX.user_name},
                            'asked_at': '2026-11-28T19:12:30Z', 'given_at': None,
                            'sent_at': '2026-11-28T19:12:31Z', 'state': 'sent'}
    old.store.records[f'printer/printers/{GROUP}/{old.printer_id}.json'] = \
        json.dumps(record).encode()
    new.relay.printer(ALEX)
    assert new.relay._groups[GROUP].printers[old.printer_id]['print_stop']['state'] == 'sent'


def test_a_start_allowed_by_the_old_relay_is_followed_by_the_new_one_to_the_print(old):
    """The old relay gives the gate's yes; the connector's later syncs reach the new relay,
    which already holds the delivery job with no yes of its own. The connector's `starting`
    and `start_not_shown` show the start was allowed, so the new relay takes them, and then
    the printer's report of the print going: the card never freezes on Sending."""
    old.paired()
    job = old.send()
    assert old.sync().get_json()['job']['id'] == job
    old.sync(IDLE, {'id': job, 'stage': 'uploading', 'bytes_sent': 50, 'bytes_total': 100})
    new = old.restarted()
    new.relay.printer(ALEX)

    def stage(bench):
        return bench.relay.delivery(ALEX, job).body['progress']['stage']

    new.sync(IDLE, {'id': job, 'stage': 'uploading', 'bytes_sent': 100, 'bytes_total': 100})
    assert stage(new) == 'uploading'
    assert old.start(job).get_json()['outcome'] == 'start'
    new.sync(IDLE, {'id': job, 'stage': 'starting', 'start_sent': True})
    assert stage(new) == 'starting'
    new.sync(IDLE, {'id': job, 'stage': 'start_not_shown', 'start_sent': True, 'waited_s': 61})
    assert stage(new) == 'start_not_shown'
    new.clock.advance(OVERLAP_S + 10)
    new.relay.tick()
    new.sync(running(f'sample_part-{job}'),
             {'id': job, 'stage': 'start_not_shown', 'start_sent': True, 'waited_s': 200})
    assert stage(new) == 'printing'


def test_an_ended_delivery_job_found_is_held_and_not_restored(old):
    old.paired()
    job = old.collected()
    new = old.restarted()
    new.relay.printer(ALEX)
    name = f'printer/deliveries/{GROUP}/{job}.json'
    record = json.loads(old.store.records[name])
    ended_id = 'j00000000000000e1'
    record.update(id=ended_id, ended='cancelled', ended_at='2026-11-28T19:00:00Z')
    old.store.records[f'printer/deliveries/{GROUP}/{ended_id}.json'] = \
        json.dumps(record).encode()
    assert new.relay.delivery(ALEX, ended_id).status == 200
    assert [line['delivery'] for line in new.log.events('delivery_restored')] == [job]


def test_a_record_listed_then_gone_is_left_out(old):
    old.paired()
    new = old.restarted()
    new.relay.printer(ALEX)
    real_list = new.store.list

    def listing_one_more(prefix):
        names = real_list(prefix)
        if prefix.startswith('printer/deliveries/'):
            names = sorted(names + [f'{prefix}j00000000000000ff.json'])
        return names

    new.store.list = listing_one_more
    assert new.relay.printer(ALEX).status == 200
    assert new.log.events('record_found') == []


def test_the_index_of_codes_and_connectors_follows_what_another_relay_wrote(old):
    """The new relay built its index while the pairing's token was uncollected; the token is
    collected, then the group unpaired, through the old relay. Each change read again keeps
    the index to the record."""
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    new = old.restarted()
    new.relay.printer(ALEX)
    new.relay._index()
    code_hash = old.paired_record()['code_hash']
    assert new.relay._hashes[code_hash][0] == GROUP
    assert old.offer().status_code == 200          # the token collected through the old one
    new.relay.printer(ALEX)
    assert code_hash not in new.relay._hashes


def test_a_send_through_the_new_relay_is_not_taken_twice_while_it_is_written(old):
    """The new relay's own send: its engine holds the delivery job before its record is
    written, so reading the store again in between leaves it to the send."""
    old.paired()
    new = old.restarted()
    assert new.sync().status_code == 200
    store, real_put = new.store, new.store.put

    def put_then_read_again(name, data, **condition):
        marker = real_put(name, data, **condition)
        if name.startswith('printer/deliveries/'):
            new.relay.printer(ALEX)                 # another request reads the group again
        return marker

    store.put = put_then_read_again
    job = new.send(sliced=sliced_file('6f3c9d20'))
    store.put = real_put
    assert new.log.events('record_found') == []
    assert new.relay.delivery(ALEX, job).status == 200


def test_two_relays_write_one_ending(old):
    """The connector's syncs reach both front servers during a deploy: each reads the end of
    the print, and the paired-printer record takes one ending, written once, with one line."""
    old.paired()
    job = old.printing()
    new = old.restarted()
    new.relay.printer(ALEX)                        # the new relay holds the delivery job too
    new.sync(running(f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'))
    old.finish(job)
    new.finish(job)
    endings = old.log.events('printer_ending') + new.log.events('printer_ending')
    assert [line['ending_id'] for line in endings] == [job]
    assert new.relay.printer(ALEX).body['printer']['last_ending']['id'] == job
    # A print started on the printer's screen, seen by both: one id, one ending.
    for bench in (old, new):
        bench.sync(running('Bracket.gcode.3mf'))
    for bench in (old, new):
        bench.sync(dict(running('Bracket.gcode.3mf'), state='finished'))
    endings = old.log.events('printer_ending') + new.log.events('printer_ending')
    assert len(endings) == 2 and endings[-1]['rule'] == 'seen_at_printer'
    assert (old.relay.printer(ALEX).body['printer']['last_ending']
            == new.relay.printer(ALEX).body['printer']['last_ending'])


# -- a printer connector moved during a deploy ---------------------------------------------------

def moved(bench):
    return bench.relay.move_connector(ALEX, CONNECTOR, OTHER_GROUP, from_name='6238',
                                      to_name='FRC 1678')


def test_a_move_through_one_relay_is_followed_at_the_other(old):
    old.paired()
    new = old.restarted()
    new.sync()                                     # the new relay holds both as they were
    moved(old)
    given = new.sync().get_json()['token']
    assert new.relay.read_token(given)[1] == OTHER_GROUP


def test_a_moved_record_is_left_alone_by_a_relay_that_does_not_know_it(old):
    """The relay of before: to it `moved` is a state that is not `paired`, and no work is due
    for one (its `_printers_round`), which is how `old` is made here."""
    written = []
    old.relay.history = lambda *entry: written.append(entry) or True
    old.paired()
    written.clear()
    old.relay.moving.due = lambda record: False
    new = old.restarted()
    new.relay.history = lambda *entry: False       # so that the two lines stay to be written
    assert moved(new).status == 200
    before = dict(old.store.records)
    for _ in range(3):
        old.clock.advance(SETTINGS.token_collection_s)
        old.relay.tick()
    assert old.relay.printers(ALEX).body['connectors'] == []
    assert (old.store.records, written) == (before, [])
    lines = []
    new.relay.history = lambda group, user, entry, entries: lines.append(entries) or True
    new.relay.tick()
    assert [line['how'] for [line] in lines] == ['moved_out', 'moved_in']
