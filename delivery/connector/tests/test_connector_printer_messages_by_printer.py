"""The printer's messages of several printers (contracts/connector-relay.md, To be built:
telemetry's `printer`): one store for the connector, one count of `seq`, each entry naming
the printer it came from, and the filter's comparisons kept for each printer apart, so one
printer's repeat never leaves out another's message."""
import json

from penguin_delivery_connector.printer_messages import PrinterMessages

P1, P2 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f'
FILTER = {'ignored_paths': ['print.nozzle_temper'], 'pass_on_every_s': 60}


def status(temper=210):
    return json.dumps({'print': {'command': 'push_status', 'gcode_state': 'IDLE',
                                 'nozzle_temper': temper}}).encode()


def test_each_entry_names_its_printer_and_seq_counts_for_the_connector():
    store = PrinterMessages(clock=lambda: 0.0)
    store.told(True)
    store.arrived(status(), 1.0, printer=P1)
    store.arrived(status(), 2.0, printer=P2)
    store.arrived(status(), 3.0)
    entries = store.waiting(1 << 20)
    assert [(e['seq'], e.get('printer')) for e in entries] == [(1, P1), (2, P2), (3, None)]
    assert 'printer' not in entries[2]


def test_the_filter_compares_each_printers_messages_with_its_own():
    store = PrinterMessages(clock=lambda: 0.0)
    store.told(True, FILTER)
    store.arrived(status(210), 1.0, printer=P1)
    store.arrived(status(211), 2.0, printer=P2)      # P2's first: passed on
    store.arrived(status(212), 3.0, printer=P1)      # P1's repeat: left out
    store.arrived(status(213), 4.0, printer=P2)      # P2's repeat: left out
    entries = store.waiting(1 << 20)
    assert [e['printer'] for e in entries] == [P1, P2]


def test_every_printers_access_code_is_replaced_in_every_message():
    store = PrinterMessages(access_code='11112222', clock=lambda: 0.0)
    store.add_access_code('33334444')
    store.told(True)
    store.arrived(b'{"a": "11112222", "b": "33334444"}', 1.0, printer=P2)
    entry = store.waiting(1 << 20)[0]
    assert '11112222' not in json.dumps(entry) and '33334444' not in json.dumps(entry)
    assert entry['access_code_found'] is True
