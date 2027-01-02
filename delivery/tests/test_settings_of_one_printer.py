"""A group that paired its connector before a group could have several printers, whose stored
data is of that form on both sides: the relay's one record of the pairing and the printer, and
the connector's settings file with its one printer in fields of its own. A connector started on
them goes on with its token, is given its printer's id by the relay (`assign`) and prints, and
nobody types anything again.

It needs both halves: the relay draws the printer's id from its record, and the connector
writes it in its settings."""

import json

import fake_clocks
import settings_folder
from harness import Connector, Messages
from link_faults import CountingPrinter
from penguin_delivery_relay import outage
from secret_guard import GUARD
from service_fakes import ALEX, CONNECTOR, GROUP, Bench, MemoryStore, sliced_file
from together.transport import InProcessSession

PAIRED_AT = '2026-11-28T18:00:00Z'
SERIAL = '0938ABCD00004F2A'
RECORD = {
    'format': 1, 'group': GROUP, 'connector': CONNECTOR, 'printer_name': 'Bambu Lab H2S',
    'printer_model': 'H2S', 'printer_serial': SERIAL,
    'paired_by': {'user_key': ALEX.user_key, 'name': 'Alex Chen'}, 'paired_at': PAIRED_AT,
    'code_hash': None, 'token_collected_at': '2026-11-28T18:00:10Z', 'token_key': None,
    'silent_since': None, 'connector_os': 'Windows', 'last_ending': None,
}
SETTINGS = '''backend_url = "https://relay.test"
token = "{token}"
connector_id = "{connector}"
printer_ip = "192.168.1.40"
printer_serial = "{serial}"
access_code = "40917253"
printer_name = "Bambu Lab H2S"
printer_model = "H2S"
'''
DATA = b'sliced file bytes'


def test_a_connector_goes_on_from_settings_of_one_printer(tmp_path):
    store = MemoryStore()
    store.put(f'printer/paired/{GROUP}.json', json.dumps(RECORD).encode())
    bench = Bench(store=store, overlap=True)
    relay, clock = bench.relay, fake_clocks.FakeClock()
    path = tmp_path / 'config.toml'
    token = relay.issue_token(CONNECTOR, GROUP, PAIRED_AT)
    path.write_text(SETTINGS.format(token=token, connector=CONNECTOR, serial=SERIAL))
    GUARD.note_secret('40917253')

    def advance(seconds):
        bench.clock.advance(seconds)
        clock.advance(seconds)

    printer = CountingPrinter(bench.clock.now, print_seconds=3600)
    session = InProcessSession(relay.connector_app)
    connector = Connector(tmp_path, session, now=clock, wall=bench.clock.now, sleep=advance,
                          printers=[Messages(bench.clock.now, printer, serial=SERIAL)])

    def drive(seconds):
        for _ in range(seconds):
            connector.tick()
            relay.tick()
            advance(1)

    drive(30)
    given = outage.printer_id(GROUP, CONNECTOR, PAIRED_AT)
    settings = settings_folder.load(path)
    assert [entry.printer for entry in settings.printers] == [given]
    assert relay.read_token(settings.token) == (CONNECTOR, GROUP)
    listed = relay.printers(ALEX).body['printers']
    assert [(entry['id'], entry['state']) for entry in listed] == [(given, 'free')]
    bench.files.add(sliced_file(data=DATA), DATA)
    sent = relay.send(ALEX, sliced_file(data=DATA))
    assert sent.status == 202, sent.body
    drive(60)
    assert [name for name in printer.started if sent.body['delivery']['id'] in name]
    assert not [path for _method, path in session.calls if path.endswith('/pair')]
