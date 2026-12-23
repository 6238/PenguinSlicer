"""A reading of the store that was overtaken (README-details.md, "A reading that was
overtaken"): the relay reads a record, the record changes, and only then is the reading to be
taken into memory. Each test orders the two on one thread: `between(store, method, prefix,
action)` runs `action` after the store has worked out its next answer to that method and before
the relay is given it, which is where another thread's write falls.

`old` and `new` are the two relays of a deploy, as in test_relay_two_relays.py."""

import pytest

from penguin_delivery_relay import printer_records as prc
from penguin_delivery_relay import records as rec
from penguin_delivery_relay.contract import RelaySettings, StoreUnavailable

from service_fakes import ALEX, CODE, CONNECTOR, GROUP, SAM, Bench

OVERLAP_S = RelaySettings().overlap_s
CONNECTORS = prc.connectors_prefix(GROUP)
CONNECTOR_NAME = prc.connector_name(GROUP, CONNECTOR)


@pytest.fixture
def old():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0), overlap=True)
    bench.clock.advance(3600)
    bench.relay.tick()
    return bench


@pytest.fixture
def new(old):
    """The new relay, the group read, its overlap over and its last reading again still to come."""
    bench = old.paired().restarted()
    bench.relay.tick()                             # its first round: every group read
    bench.clock.advance(OVERLAP_S)
    return bench


def between(store, method, prefix, action):
    real = getattr(store, method)

    def once(name, *args, **kwargs):
        try:
            result, failed = real(name, *args, **kwargs), None
        except Exception as error:
            result, failed = None, error
        if name.startswith(prefix):
            setattr(store, method, real)
            action()
        if failed is not None:
            raise failed
        return result

    setattr(store, method, once)


def held_is_the_stores(bench, connector=CONNECTOR):
    """The connector's record in memory and its marker are the store's."""
    group = bench.relay._groups[GROUP]
    try:
        record, marker = bench.relay._read(prc.connector_name(GROUP, connector), 'record')
    except StoreUnavailable:
        raise AssertionError('no record in the store') from None
    assert group.connectors.get(connector) == record
    assert group.connector_markers.get(connector) == marker


def named(bench):
    return bench.relay._connector_record(GROUP, CONNECTOR)['name']


def test_a_pairing_made_while_the_records_are_read_again_still_gives_its_token(old):
    """The failure of `test_fifty_held_syncs...`: the pairing was answered 201, the reading
    begun before it took the connector out of memory, and no offer ever got the token."""
    new = old.restarted()
    new.relay.printer(ALEX)
    new.relay.tick()
    new.clock.advance(OVERLAP_S)
    assert new.offer().status_code == 404
    between(new.store, 'list', CONNECTORS, lambda: new.relay.pair_connector(ALEX, CODE, 'Shop'))
    new.relay.tick()
    assert new.relay._reread_after_overlap is True
    held_is_the_stores(new)
    assert new.offer().status_code == 200


def test_a_change_made_while_the_records_are_read_again_is_kept(new):
    between(new.store, 'get', CONNECTOR_NAME,
            lambda: new.relay.rename_connector(ALEX, CONNECTOR, 'Garage'))
    new.relay.tick()
    assert named(new) == 'Garage'
    held_is_the_stores(new)


def test_a_printer_changed_while_the_records_are_read_again_is_kept(new, old):
    between(new.store, 'get', prc.printer_name(GROUP, old.printer_id),
            lambda: new.relay.remove_printer(ALEX, old.printer_id))
    new.relay.tick()
    assert new.relay._printer_record(GROUP, old.printer_id)['state'] != 'added'


def test_an_older_reading_never_replaces_the_other_relays_later_write(old):
    """Within the overlap: while one request's reading is on its way, the other relay writes
    and a second request here takes that."""
    new = old.paired().restarted()
    new.relay.printer(ALEX)

    def other_writes_and_it_is_read():
        old.relay.rename_connector(ALEX, CONNECTOR, 'Garage')
        new.relay._fresh_connector(GROUP, CONNECTOR)

    between(new.store, 'get', CONNECTOR_NAME, other_writes_and_it_is_read)
    new.relay._read_group_again(GROUP, new.relay._groups[GROUP])
    assert named(new) == 'Garage'
    held_is_the_stores(new)


def test_an_own_write_never_replaces_the_other_relays_later_one(old):
    """This relay's write is done, and before it is held the other relay writes the record
    again and a second request here takes that."""
    new = old.paired().restarted()
    new.relay.printer(ALEX)

    def other_writes_and_it_is_read():
        old.relay.rename_connector(SAM, CONNECTOR, 'Garage')
        new.relay._fresh_connector(GROUP, CONNECTOR)

    def change(record):
        record['name'] = 'Attic'
        return record

    between(new.store, 'put', CONNECTOR_NAME, other_writes_and_it_is_read)
    new.relay._update_connector(GROUP, CONNECTOR, change)
    assert named(new) == 'Garage'
    held_is_the_stores(new)


def test_a_record_made_again_while_its_removal_is_held_stays(old):
    """A pairing nobody collected is undone, and the code is typed again before the removal
    reaches memory."""
    assert old.offer().status_code == 404
    assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    old.clock.advance(16 * 60)
    assert old.offer(code='C7NREP88').status_code == 404
    between(old.store, 'delete', CONNECTOR_NAME,
            lambda: old.relay.pair_connector(ALEX, 'C7NREP88', 'Shop'))
    old.relay.tick()
    held_is_the_stores(old)
    assert old.offer(code='C7NREP88').status_code == 200


def test_a_write_that_cannot_be_read_again_is_held_as_written(old):
    """The record was written, so the call has not failed, even when the reading that would
    settle which of two is newer does."""
    bench = old.paired()

    def read_then_the_store_fails():
        group = bench.relay._groups[GROUP]
        with bench.relay._lock:
            bench.relay._hold(GROUP, group, 'connector', CONNECTOR,
                              dict(group.connectors[CONNECTOR], name='Older'), 'older')
        bench.store.failing = True

    def change(record):
        record['name'] = 'Attic'
        return record

    between(bench.store, 'put', CONNECTOR_NAME, read_then_the_store_fails)
    assert bench.relay._update_connector(GROUP, CONNECTOR, change)['name'] == 'Attic'
    bench.store.failing = False
    held_is_the_stores(bench)


def test_a_delivery_jobs_older_write_never_replaces_a_later_one(old):
    """Two threads write one delivery job's record: the first is done and not yet held when
    the second meets it at the store, reads it, writes on top of it and is held."""
    old.paired()
    delivery = old.relay._deliveries[old.send()]
    name = rec.delivery_name(GROUP, delivery.id)

    def mark(which):
        def change(record):
            record[which] = True
            return record
        return change

    between(old.store, 'put', name, lambda: old.relay._update(delivery, mark('second')))
    old.relay._update(delivery, mark('first'))
    assert delivery.record.get('first') and delivery.record.get('second')
    assert (delivery.record, delivery.marker) == old.relay._read(name, 'record')


def test_an_index_read_before_the_overlap_ended_is_not_kept_after_it(old):
    """An offer's reading of the code hashes is on its way when the other relay pairs a printer
    connector of a group not held here, and the first round after the overlap drops the index."""
    new = old.restarted()
    new.relay.tick()
    new.clock.advance(OVERLAP_S)
    new.relay._hashes = None

    def paired_elsewhere_and_dropped():
        assert old.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
        new.relay.tick()

    assert old.offer().status_code == 404
    between(new.store, 'list', prc.CONNECTORS_PREFIX, paired_elsewhere_and_dropped)
    new.offer(code='C7NREP88', connector='d0000000000000a1')
    assert new.offer().status_code == 200
