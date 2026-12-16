"""The relay's `values_in_hand()` (contracts/relay-caller.md, "What the front server's Sentry
sender reads"): a frozen set of the serial numbers, addresses and access codes the relay holds
at that moment, which the front server's Sentry gate replaces in every string it sends. It
holds each paired-printer record's `printer_serial`, the serials and addresses named by the
syncs being answered and by the snapshots the relay keeps of them, and the values of the
connection changes in flight, and nothing once they are gone. It reads memory only and never
raises.

The planted values are the design's ("The planted-values test"); every access code is made
up."""

import secrets

from penguin_delivery_relay import StoreUnavailable

from service_fakes import ALEX
from test_relay_outage import (SERIAL, connected, new_bench, paired, printer, printer_part,
                               unreachable)

PLANTED_SERIAL = '0938PLANTEDSNQZXW'
PLANTED_ADDRESS = '192.168.77.7'


def in_hand(bench):
    held = bench.relay.values_in_hand()
    assert isinstance(held, frozenset)
    return held


def test_a_relay_that_holds_nothing_holds_no_value():
    assert in_hand(new_bench()) == frozenset()


def test_a_paired_printer_and_its_last_sync_are_in_hand():
    bench = paired(new_bench())
    assert bench.paired_record()['printer_serial'] == SERIAL
    held = in_hand(bench)
    assert {SERIAL, '192.168.1.40'} <= held
    assert 'public' not in held


def test_every_address_a_kept_snapshot_names_is_in_hand():
    bench = paired(new_bench())
    snapshot = unreachable(computer={'address_now': '192.168.1.24',
                                     'address_then': '192.168.1.23',
                                     'same_network': False, 'same_router': True})
    snapshot['followed'] = {'from': '192.168.1.39', 'to': '192.168.1.40', 'age_s': 5}
    assert bench.sync(snapshot).status_code == 200
    assert {'192.168.1.24', '192.168.1.23', '192.168.1.39', '192.168.1.40'} <= in_hand(bench)


def test_a_record_read_from_the_store_after_a_restart_is_in_hand_before_any_sync():
    bench = paired(new_bench())
    after = bench.restarted()
    assert in_hand(after) == frozenset()
    after.relay.printer(ALEX)
    assert SERIAL in in_hand(after)


def test_a_sync_being_answered_holds_what_it_names_and_lets_it_go_after(monkeypatch):
    """A sync whose handling raises: the serial and the address it names are in hand while
    it is answered (its `connector_request_failed` line included), and gone once it is, since
    the relay kept nothing of it."""
    bench = paired(new_bench())
    seen = {}

    def broken(printer, body):
        seen['during'] = in_hand(bench)
        raise ValueError(f'a fault with {PLANTED_SERIAL} at {PLANTED_ADDRESS}')

    bench.log.once('connector_request_failed', lambda: seen.update(line=in_hand(bench)))
    monkeypatch.setattr(bench.relay, 'print_stop_heard', broken)
    snapshot = connected(printer=printer_part(serial=PLANTED_SERIAL, address=PLANTED_ADDRESS))
    assert bench.sync(snapshot).status_code == 500
    assert {PLANTED_SERIAL, PLANTED_ADDRESS} <= seen['during']
    assert {PLANTED_SERIAL, PLANTED_ADDRESS} <= seen['line']
    assert not {PLANTED_SERIAL, PLANTED_ADDRESS} & in_hand(bench)
    assert SERIAL in in_hand(bench)                  # the paired record's stays


def test_a_connection_changes_values_are_in_hand_until_the_connector_collects_them():
    bench = paired(new_bench())
    code = secrets.token_hex(4)
    answer = bench.relay.connection_change(ALEX, printer(bench)['id'],
                                           {'access_code': code, 'address': PLANTED_ADDRESS})
    assert answer.status == 202
    assert {code, PLANTED_ADDRESS} <= in_hand(bench)
    change_id = answer.body['printer']['connection_change']['id']
    body = dict(unreachable('access_code_rejected'),
                connection_change={'id': change_id,
                                   'results': {'access_code': None, 'address': None},
                                   'other_serial_end': None})
    assert bench.sync(body).status_code == 200
    held = in_hand(bench)
    assert code not in held and PLANTED_ADDRESS not in held


def test_a_connection_changes_values_are_in_hand_while_its_call_passes(monkeypatch):
    """Refused or not, what a user typed is in hand while the call that took it passes, so
    that a line written then has it replaced; and gone after."""
    bench = paired(new_bench())
    typed = 'PLANTED CODE'               # a space: refused
    seen = {}
    bench.log.once('connection_change', lambda: seen.update(during=in_hand(bench)))
    answer = bench.relay.connection_change(ALEX, printer(bench)['id'],
                                           {'access_code': typed})
    assert answer.status == 422
    assert typed in seen['during']
    assert typed not in in_hand(bench)


def test_unpaired_and_its_last_snapshot_dropped_nothing_is_in_hand():
    """Unpairing removes the record; the last snapshot the relay keeps of the printer still
    names the serial and the address until the relay drops it, a day later."""
    bench = paired(new_bench())
    assert bench.relay.unpair(ALEX).status == 200
    assert {SERIAL, '192.168.1.40'} <= in_hand(bench)
    bench.clock.advance(24 * 3600 + 1)
    bench.relay.tick()
    assert in_hand(bench) == frozenset()


def test_a_value_too_short_to_name_anything_and_a_word_are_left_out():
    """A value under four characters would be replaced inside every word of an event; the
    word `public` stands for an address the relay never kept."""
    bench = paired(new_bench(), snapshot=connected(
        printer=printer_part(serial='0A1', address='public')))
    held = in_hand(bench)
    assert '0A1' not in held and 'public' not in held


def test_it_never_raises(monkeypatch):
    bench = paired(new_bench())

    def broken(*args, **kwargs):
        raise StoreUnavailable('a fault while reading')

    monkeypatch.setattr(bench.relay.engine, 'named_values', broken)
    held = in_hand(bench)
    assert SERIAL in held                            # what was read before the fault
