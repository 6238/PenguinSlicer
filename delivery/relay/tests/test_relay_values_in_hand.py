"""The relay's `values_in_hand()` (contracts/relay-caller.md, To be built: "`values_in_hand()`,
amended"): a frozen set of the serial numbers, addresses and access codes passing through the
relay's memory at that moment, which the front server's Sentry gate replaces in every string it
sends: an addition's and a connection change's typed values while they are held, what a call
names while it passes, and the three values fetched for a printer's screen (printer_values.py's
own tests). No record holds one, so none is read from a record, and nothing is held once they
are gone. It reads memory only and never raises.

Every value is made up."""

import secrets

from penguin_delivery_relay import printer_values as pv

from service_fakes import ALEX, CONNECTOR
from test_relay_outage import (SERIAL, connected, new_bench, paired, printer, printer_part,
                               unreachable)

PLANTED_SERIAL = '0938PLANTEDSNQZXW'
PLANTED_ADDRESS = '192.168.77.7'


def in_hand(bench):
    held = bench.relay.values_in_hand()
    assert isinstance(held, frozenset)
    return held


def addition(code=None):
    return {'serial': PLANTED_SERIAL, 'address': PLANTED_ADDRESS,
            'access_code': code or secrets.token_hex(4)}


def test_a_relay_that_holds_nothing_holds_no_value():
    assert in_hand(new_bench()) == frozenset()


def test_a_paired_printer_and_its_syncs_hold_no_value():
    """No record and no sync of several printers names a serial or an address: the sync's
    `printer` is its model alone."""
    bench = paired(new_bench())
    bench.sync(connected(printer=printer_part(serial=SERIAL, address='192.168.1.40')))
    assert in_hand(bench) == frozenset()
    assert in_hand(bench.restarted()) == frozenset()


def test_an_additions_values_are_in_hand_until_its_connector_collects_them():
    bench = paired(new_bench())
    code = secrets.token_hex(4)
    answer = bench.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', addition(code),
                                     'c' + '1' * 16)
    assert answer.status == 202
    assert {PLANTED_SERIAL, PLANTED_ADDRESS, code} <= in_hand(bench)
    body = bench.body(connected())
    body['checking'] = [answer.body['printer']]
    assert bench.sync_body(body).status_code == 200
    assert not {PLANTED_SERIAL, PLANTED_ADDRESS, code} & in_hand(bench)


def test_an_additions_values_are_in_hand_while_a_refused_call_passes():
    bench = paired(new_bench())
    seen = {}
    bench.log.once('add_printer', lambda: seen.update(during=in_hand(bench)))
    answer = bench.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S',
                                     dict(addition(), serial='bad serial'), 'c' + '2' * 16)
    assert answer.status == 422
    assert PLANTED_ADDRESS in seen['during']
    assert PLANTED_ADDRESS not in in_hand(bench)


def test_a_removal_drops_an_additions_values():
    bench = paired(new_bench())
    answer = bench.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', addition(), 'c' + '3' * 16)
    bench.relay.remove_printer(ALEX, answer.body['printer'])
    assert PLANTED_SERIAL not in in_hand(bench)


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


def test_a_connection_changes_values_are_in_hand_while_its_call_passes():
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


def test_a_value_too_short_to_name_anything_and_a_word_are_left_out():
    bench = paired(new_bench())
    token = bench.relay.hold_values(['0A1', 'public'])
    held = in_hand(bench)
    bench.relay.release_values(token)
    assert '0A1' not in held and 'public' not in held


def test_it_never_raises(monkeypatch):
    bench = paired(new_bench())
    code = secrets.token_hex(4)
    bench.relay.connection_change(ALEX, printer(bench)['id'], {'access_code': code})

    def broken(*args, **kwargs):
        raise RuntimeError('a fault while reading')

    monkeypatch.setattr(pv, 'values_in_hand', broken)
    assert code in in_hand(bench)                    # what was gathered before the fault
