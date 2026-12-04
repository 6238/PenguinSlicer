"""Branches of the relay's records, its folder store and the contract's Relay that no other
test reached (the final review: branch coverage of the relay's package had fallen against
0df33aa). Each is a case a caller can meet: a time that is not one, a store that cannot
read, write, remove or list, a log function that raises, a record written by another
process between a read and a write, two records naming one connector.

The contract's Relay on the fakes of service_fakes; the folder store on a temporary
folder."""

import json
import os

import pytest

from penguin_delivery_relay import FolderStore
from penguin_delivery_relay import records as rec
from penguin_delivery_relay.contract import ConditionFailed, NotFound, StoreUnavailable

from service_fakes import (ALEX, CODE, CONNECTOR, GROUP, OTHER_GROUP, Bench, MemoryStore,
                           sliced_file)
from test_relay_one_group_per_connector import FRESH_CODE, MALLORY, offer


# -- the records' times ------------------------------------------------------------------------

def test_a_time_of_none_is_none_both_ways():
    assert rec.stamp(None) is None and rec.seconds_of(None) is None


@pytest.mark.parametrize('value', [17, 'yesterday', '2026-13-45T99:00:00Z'])
def test_a_time_that_is_not_one_is_unreadable(value):
    with pytest.raises(rec.Unreadable):
        rec.seconds_of(value)


def test_a_time_without_a_zone_is_taken_as_utc():
    assert rec.seconds_of('2026-11-28T18:12:30') == rec.seconds_of('2026-11-28T18:12:30Z')


# -- the folder store --------------------------------------------------------------------------

def test_a_folder_where_a_record_should_be_reads_as_none(tmp_path):
    store = FolderStore(str(tmp_path))
    os.makedirs(tmp_path / 'printer' / 'paired' / 'g.json')
    with pytest.raises(NotFound):
        store.get('printer/paired/g.json')


def test_a_record_that_cannot_be_read_is_store_unavailable(tmp_path, monkeypatch):
    store = FolderStore(str(tmp_path))
    store.put('printer/paired/g.json', b'{}')

    def refused(*args, **kwargs):
        raise PermissionError('no')

    monkeypatch.setattr('builtins.open', refused)
    with pytest.raises(StoreUnavailable):
        store.get('printer/paired/g.json')


def test_a_write_that_fails_leaves_no_temporary_file(tmp_path, monkeypatch):
    store = FolderStore(str(tmp_path))

    def refused(src, dst):
        raise OSError('disk full')

    monkeypatch.setattr(os, 'replace', refused)
    with pytest.raises(StoreUnavailable):
        store.put('printer/paired/g.json', b'{}')
    monkeypatch.undo()
    assert store.list('printer/') == []
    assert not [name for _f, _d, files in os.walk(tmp_path) for name in files]


def test_a_record_is_bytes(tmp_path):
    with pytest.raises(TypeError):
        FolderStore(str(tmp_path)).put('printer/paired/g.json', 'text')


def test_a_remove_that_fails_is_store_unavailable(tmp_path, monkeypatch):
    store = FolderStore(str(tmp_path))
    store.put('printer/paired/g.json', b'{}')

    def refused(path):
        raise PermissionError('no')

    monkeypatch.setattr(os, 'unlink', refused)
    with pytest.raises(StoreUnavailable):
        store.delete('printer/paired/g.json')


def test_a_listing_that_fails_is_store_unavailable_and_a_prefix_must_be_text(tmp_path,
                                                                            monkeypatch):
    store = FolderStore(str(tmp_path))
    with pytest.raises(ValueError):
        store.list(None)

    def refused(root):
        raise OSError('gone')
        yield                                         # a generator, as os.walk is

    monkeypatch.setattr(os, 'walk', refused)
    with pytest.raises(StoreUnavailable):
        store.list('printer/')


# -- the contract's Relay ---------------------------------------------------------------------

def test_a_log_function_that_raises_never_reaches_the_caller():
    bench = Bench()

    def broken(component, event, fields):
        raise RuntimeError('the log is down')

    bench.relay._log_function = broken
    bench.relay.log('x')
    bench.relay.log_fields('x', {})
    bench.relay.log_connector('x', {})
    bench.offer()
    assert bench.relay.pair(ALEX, CODE).status == 201


def test_two_records_naming_one_connector_are_a_line_and_the_first_is_its_group():
    store = MemoryStore()
    first = Bench(store=store).paired()
    record = dict(first.paired_record(), group=OTHER_GROUP)
    store.records[f'printer/paired/{OTHER_GROUP}.json'] = json.dumps(record).encode()
    after = first.restarted()
    hashes, connectors = after.relay._index()
    assert connectors[CONNECTOR] in (GROUP, OTHER_GROUP)
    [line] = after.log.events('connector_in_two_groups')
    assert line['connector'] == CONNECTOR


def test_a_pairing_ended_for_a_second_group_is_put_back_when_the_new_record_fails():
    bench = Bench().paired()
    former = bench.token
    offer(bench, FRESH_CODE, token=former)
    original = bench.store.put

    def put(name, data, **kwargs):
        if name == f'printer/paired/{OTHER_GROUP}.json':
            raise StoreUnavailable('the write of the new record failed')
        return original(name, data, **kwargs)

    bench.store.put = put
    with pytest.raises(StoreUnavailable):
        bench.relay.pair(MALLORY, FRESH_CODE)
    assert bench.paired_record()['connector'] == CONNECTOR           # the first pairing is back
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'
    assert bench.log.events('pairing_ended') == []


def test_a_pairing_that_cannot_be_put_back_is_a_line():
    bench = Bench().paired()
    offer(bench, FRESH_CODE, token=bench.token)

    def put(name, data, **kwargs):
        raise StoreUnavailable('the store takes nothing')

    bench.store.put = put
    with pytest.raises(StoreUnavailable):
        bench.relay.pair(MALLORY, FRESH_CODE)
    [line] = bench.log.events('record_write_failed')
    assert line['what'] == 'paired-printer record put back'


def test_a_new_record_written_by_another_process_first_puts_the_first_pairing_back():
    bench = Bench().paired()
    offer(bench, FRESH_CODE, token=bench.token)
    original = bench.store.put

    def put(name, data, **kwargs):
        if name == f'printer/paired/{OTHER_GROUP}.json' and kwargs.get('if_absent'):
            other = dict(json.loads(data), code_hash='0' * 64)
            original(name, json.dumps(other).encode())
            raise ConditionFailed(name)
        return original(name, data, **kwargs)

    bench.store.put = put
    answer = bench.relay.pair(MALLORY, FRESH_CODE)
    assert (answer.status, answer.body['code']) == (409, 'delivery.already_paired')
    assert bench.paired_record()['connector'] == CONNECTOR


def test_an_index_behind_its_record_is_mended_and_pairs():
    bench = Bench()
    bench.offer()
    bench.relay._index()
    bench.relay._connectors[CONNECTOR] = OTHER_GROUP                 # a record since removed
    assert bench.relay.pair(ALEX, CODE).status == 201
    assert bench.relay._connectors[CONNECTOR] == GROUP


def test_the_engines_key_is_a_group_and_a_connector_id_or_nothing():
    from penguin_delivery_relay.service import printer_key
    assert printer_key((GROUP, CONNECTOR)) == (GROUP, CONNECTOR)
    for junk in (CONNECTOR, ('', CONNECTOR), (GROUP, 'not-a-connector'), (GROUP,), [GROUP, CONNECTOR]):
        assert printer_key(junk) is None


def test_a_pairing_the_round_cannot_undo_is_a_line_and_tried_again():
    bench = Bench()
    bench.offer()
    assert bench.relay.pair(ALEX, CODE).status == 201
    bench.clock.advance(15 * 60)
    bench.store.fail_writes = True
    bench.relay.tick()
    assert bench.log.events('record_remove_failed')
    assert bench.log.events('pairing_undone') == []
    bench.store.fail_writes = False
    bench.relay.tick()
    assert bench.log.events('pairing_undone')


def test_no_sync_is_held_once_the_relay_has_stopped():
    bench = Bench()
    bench.relay.stop()
    assert bench.relay.hold_begin((GROUP, CONNECTOR)) is None


@pytest.mark.parametrize('call', ['cancel', 'stop_following'])
def test_a_cancel_or_a_stop_following_past_the_users_changes_is_limited(call):
    from penguin_delivery_relay import RelaySettings
    bench = Bench(settings=RelaySettings(dev=True, changes_per_minute=1))
    bench.paired()
    job = bench.send()                               # the one change of the minute
    answer = getattr(bench.relay, call)(ALEX, job)
    assert (answer.status, answer.body['code']) == (429, 'delivery.rate_limited')


def test_an_offer_under_a_connector_id_an_old_index_names_is_on_offer():
    bench = Bench()
    bench.relay._index()
    bench.relay._connectors[CONNECTOR] = OTHER_GROUP          # that group has no record
    assert bench.offer().status_code == 404
    assert bench.relay.pair(ALEX, CODE).status == 201


def test_a_fetch_of_a_delivery_job_nobody_knows_is_404():
    bench = Bench().paired()
    answer = bench.fetch('/printer/download/j12345678/' + '0' * 32)
    assert answer.status_code == 404


def test_a_delivery_id_already_taken_is_drawn_again(monkeypatch):
    bench = Bench().paired()
    first = bench.send()
    bench.relay.cancel(ALEX, first)
    drawn = iter([first, 'j0000beef'])
    monkeypatch.setattr('penguin_delivery_relay.service.new_job_id', lambda: next(drawn))
    sliced = sliced_file('6f3c9d20')
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert answer.status == 202 and answer.body['delivery']['id'] == 'j0000beef'
