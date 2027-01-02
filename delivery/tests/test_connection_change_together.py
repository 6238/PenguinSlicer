"""A connection change with both halves together (contracts/connector-relay.md and
contracts/relay-caller.md, "A printer that cannot be connected to"): the page's call to the
contract's Relay, the sync answer that hands the change to a connector's process
(harness/), the try at the printer's status port, and the result back in the printer object the
page reads, all on one fake clock.

Each half is tested alone against a fake of the other (the connector's own tests and
test_relay_connection_change.py). These tests show what the fakes cannot: that the names and
shapes one half sends are the ones the other reads, and that the access code made up at run
time is in nothing either half writes or answers."""

import json
import os
import secrets
import string

import pytest


import fake_clocks
import settings_folder
from harness import Connector, Messages, Network
from link_faults import CountingPrinter
from secret_guard import GUARD
from service_fakes import ALEX, CONNECTOR, SAM, Bench
from together.transport import InProcessSession

BASE = 'https://relay.test'
PRINTER_IP = '192.168.1.40'
#: The design's example addresses: the printer's new one, another printer's, and nothing.
NEW_IP = '192.168.1.57'
OTHER_IP = '192.168.1.66'
EMPTY_IP = '192.168.1.99'
PLATFORM = {'os': 'Linux', 'os_version': '6.8.0', 'machine': 'x86_64',
            'runtime': 'a connector under test'}


#: The serial numbers the two certificates name, each signed by an issuer named "BBL CA" (made
#: for the tests; no real printer's).
SERIAL, OTHER_SERIAL = '01P00A00004F2A', '01P00A00009C31'
CERTIFICATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'connector-rust',
                            'tests', 'fixtures', 'certificates')


def certificate_der(name):
    with open(os.path.join(CERTIFICATES, f'{name}.der'), 'rb') as handle:
        return handle.read()


def made_up_code():
    """An access code made up at run time, so that a search for it finds only what this run
    wrote."""
    return 'Z' + ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(11))


class ChangeShop:
    """One relay on fakes (a Bench), one connector's process with its looking at the network
    on, a stand-in printer of the serial number SERIAL, and the page's calls as ALEX."""

    def __init__(self, tmp_path, *, door='accepted'):
        self.tmp_path = tmp_path
        self.bench = Bench()
        self.mono = fake_clocks.FakeClock()
        self.session = InProcessSession(self.relay.connector_app)
        self.printer = CountingPrinter(self, print_seconds=float('inf'))
        paired, other = certificate_der('serial-4f2a'), certificate_der('serial-9c31')
        self.network = Network(self.advance, {PRINTER_IP: paired, NEW_IP: paired,
                                              OTHER_IP: other}, door=door)
        self.logged = []
        #: Every request's path and body, in order, and the JSON answer of each.
        self.sent = []
        self.config_path = str(tmp_path / 'config.toml')
        self.loop = None

    def __call__(self):
        return self.bench.clock.now()

    @property
    def relay(self):
        return self.bench.relay

    def restart_relay(self):
        """A deploy: the relay asked to stop, its replacement started on the same store and
        clock, answering at the same address; its memory starts empty."""
        self.relay.stop()
        self.bench = self.bench.restarted()
        self.reach(self.bench)

    def reach(self, bench):
        """The connector's requests reach this relay from now on."""
        self.loop.session = InProcessSession(bench.relay.connector_app)

    def advance(self, seconds):
        self.bench.clock.advance(seconds)
        self.mono.advance(seconds)

    def start_connector(self):
        """A connector's process starting from its settings."""
        self.heard = Messages(self, self.printer, serial=SERIAL)
        self.loop = Connector(
            self.tmp_path, self.session, now=self.mono, wall=self, sleep=self.advance,
            printers=[self.heard], said=self.logged.append,
            sends=lambda path, body: self.sent.append((path, body)),
            answers=self.network.answers(), network={'os': 'Linux'},
            reports={'boot': 'b71c0e2a', 'platform': PLATFORM})

    def syncs(self):
        """The body of every sync sent."""
        return [body for path, body in self.sent if path.endswith('/sync')]

    def paired(self):
        """The printer connector paired and its printer added through the relay's own steps,
        the settings file holding the printer under the relay's id and the pairing, then the
        connector started with the token it collected."""
        self.bench.paired()
        record = self.bench.connector_record()
        settings_folder.save(settings_folder.Settings(
            backend_url=BASE, connector_id=CONNECTOR, token=self.bench.token,
            pairing={'group': record['group'], 'paired_at': record['paired_at']},
            printers=[settings_folder.Printer(
                printer=self.bench.printer_id, pairing=record['paired_at'],
                printer_ip=PRINTER_IP, printer_serial=SERIAL, access_code='OLDCODE1',
                printer_model='H2S')]), self.config_path)
        self.start_connector()
        self.tick()
        return self

    def tick(self, seconds=1):
        self.advance(seconds)
        self.loop.tick()

    def ticks(self, count=30):
        """Thirty seconds of the connector's ticks: several syncs at its idle rhythm."""
        for _ in range(count):
            self.tick()

    def printer_object(self, asker=ALEX):
        return self.relay.printer(asker).body['printer']

    def change(self, values, asker=ALEX, **kwargs):
        return self.relay.connection_change(asker, self.printer_object(asker)['id'], values,
                                            **kwargs)


@pytest.mark.parametrize('values, shop_kwargs, results, state', [
    (None, {}, {'access_code': 'applied'}, 'done'),
    (None, {'door': 'refused'}, {'access_code': 'rejected'}, 'done'),
    (None, {'door': 'silent'}, {'access_code': 'pending'}, 'collected'),
    ({'address': NEW_IP}, {}, {'address': 'applied'}, 'done'),
    ({'address': OTHER_IP}, {}, {'address': 'address_other_serial'}, 'done'),
    ({'address': EMPTY_IP}, {}, {'address': 'address_silent'}, 'done'),
], ids=['access code applied', 'access code rejected', 'access code pending',
        'address applied', 'another serial number at the address', 'nothing at the address'])
def test_each_result_reaches_the_printer_object(tmp_path, values, shop_kwargs, results, state):
    shop = ChangeShop(tmp_path, **shop_kwargs).paired()
    values = values or {'access_code': made_up_code()}
    answer = shop.change(values)
    assert answer.status == 202, answer.body
    held = answer.body['printer']['connection_change']
    assert (held['state'], held['results']) == ('sending', {name: None for name in values})
    shop.ticks()
    change = shop.printer_object()['connection_change']
    assert change['id'] == held['id']
    assert (change['state'], change['results']) == (state, results), change
    assert change['by'] == {'name': ALEX.user_name, 'you': True}
    saved, = settings_folder.load(shop.config_path).printers
    if results == {'access_code': 'applied'}:
        assert saved.access_code == values['access_code']
    else:
        assert saved.access_code == 'OLDCODE1'
    # The printer object never holds the printer's IP address (the several printers design:
    # no address is kept on the server); the connector's settings file does.
    assert shop.printer_object()['address'] is None
    if results == {'address': 'applied'}:
        printer = shop.printer_object()
        assert saved.printer_ip == NEW_IP
        assert printer['address_source']['found_by'] == 'entered'
        assert printer['address_source']['by'] == {'name': ALEX.user_name, 'you': True}
        assert shop.printer_object(SAM)['address_source']['by'] == {
            'name': ALEX.user_name, 'you': False}
    elif 'address' in results:
        assert saved.printer_ip == PRINTER_IP
    if results.get('address') == 'address_other_serial':
        assert change['other_serial_end'] == OTHER_SERIAL[-4:]
    if results == {'access_code': 'pending'}:
        # Kept in the connector's memory and tried first once the printer answers again.
        shop.network.door = 'accepted'
        shop.heard.more = [{'connected': False}, {'connected': True}]
        shop.ticks()
        change = shop.printer_object()['connection_change']
        assert (change['state'], change['results']) == ('done', {'access_code': 'applied'})


def test_a_change_across_two_relays(tmp_path):
    """A deploy between the page's Save and the connector's next sync: the relay that took the
    change stops, the new one on the same store has no change in its memory, the tab sees two
    answers without it and sends it again with its `id` and `entered_age_s`, and the change
    reaches the printer once, under its first id, timed from the first Save."""
    shop = ChangeShop(tmp_path).paired()
    code = made_up_code()
    first = shop.change({'access_code': code}).body['printer']['connection_change']
    shop.restart_relay()
    shop.ticks(2)
    assert shop.printer_object()['connection_change'] is None
    assert shop.printer_object()['connection_change'] is None
    shop.advance(40)
    again = shop.change({'access_code': code}, change=first['id'], entered_age_s=42)
    assert again.status == 202, again.body
    held = again.body['printer']['connection_change']
    assert held['id'] == first['id']
    assert held['asked_at'] == first['asked_at']
    shop.ticks()
    done = shop.printer_object()['connection_change']
    assert (done['id'], done['state'], done['results']) == (
        first['id'], 'done', {'access_code': 'applied'})
    assert shop.network.logins == [(PRINTER_IP, SERIAL)]
    assert settings_folder.load(shop.config_path).printers[0].access_code == code


def test_a_result_answered_by_a_relay_that_does_not_hold_the_change(tmp_path):
    """Two relays at once (a deploy's overlap): relay A gives the change, the sync carrying
    its result is answered by relay B, which does not hold it. The connector names the change
    still, so the result reaches A at its next sync there."""
    shop = ChangeShop(tmp_path).paired()
    code = made_up_code()
    held = shop.change({'access_code': code}).body['printer']['connection_change']
    b = shop.bench.restarted()          # A is not stopped: both answer
    for _ in range(30):
        shop.tick()
        if shop.loop.answer('sync')['connection_changes']:
            break                       # the connector has it
    shop.reach(b)
    shop.ticks()
    assert settings_folder.load(shop.config_path).printers[0].access_code == code
    assert shop.printer_object()['connection_change']['state'] == 'sending'
    shop.reach(shop.bench)
    shop.ticks()
    done = shop.printer_object()['connection_change']
    assert (done['id'], done['state'], done['results']) == (
        held['id'], 'done', {'access_code': 'applied'})
    assert shop.network.logins == [(PRINTER_IP, SERIAL)]


def test_a_deploy_between_the_result_and_the_pages_next_question(tmp_path):
    """Relay A heard the result; a deploy replaces it before the page asks again; the new
    relay holds nothing, the tab sends the change again with its id, and the connector names
    it again with the result it kept, trying nothing again."""
    shop = ChangeShop(tmp_path).paired()
    code = made_up_code()
    first = shop.change({'access_code': code}).body['printer']['connection_change']
    shop.ticks()
    assert shop.printer_object()['connection_change']['state'] == 'done'
    shop.restart_relay()
    shop.ticks(2)
    assert shop.printer_object()['connection_change'] is None
    assert shop.printer_object()['connection_change'] is None
    again = shop.change({'access_code': code}, change=first['id'], entered_age_s=35)
    assert again.status == 202, again.body
    shop.ticks()
    done = shop.printer_object()['connection_change']
    assert (done['id'], done['state'], done['results']) == (
        first['id'], 'done', {'access_code': 'applied'})
    assert shop.network.logins == [(PRINTER_IP, SERIAL)]


def test_no_access_code_anywhere(tmp_path):
    """An access code taken, rejected, kept `pending` and applied, through both halves: it is
    in no line of the relay's, no record of its store, no answer to a page, no sync body the
    connector sent and no line the connector wrote; only the connector's settings hold it once
    the printer accepted it, and the sync answers that carried it."""
    shop = ChangeShop(tmp_path, door='refused').paired()
    rejected, kept = made_up_code(), made_up_code()
    given = []
    shop.loop.new_answer = lambda _path, answer: given.append(answer) or answer
    answers = [shop.change({'access_code': rejected}).body]
    shop.ticks()
    answers.append(shop.relay.printer(ALEX).body)
    shop.network.door = 'silent'
    answers.append(shop.change({'access_code': kept}).body)
    shop.ticks()
    answers.append(shop.relay.printer(ALEX).body)
    shop.network.door = 'accepted'
    shop.heard.more = [{'connected': False}, {'connected': True}]
    shop.ticks()
    answers.append(shop.relay.printer(SAM).body)
    assert shop.printer_object()['connection_change']['results'] == {'access_code': 'applied'}

    records = json.dumps({name: (value.decode('latin-1') if isinstance(value, bytes) else value)
                          for name, value in shop.bench.store.records.items()}, default=repr)
    lines = json.dumps(list(shop.bench.log), default=repr)
    bodies = json.dumps(shop.sent, default=repr)
    given = json.dumps(given, default=repr)
    for code in (rejected, kept):
        assert code not in records
        assert code not in lines
        assert code not in json.dumps(answers, default=repr)
        assert code not in bodies
        assert code not in '\n'.join(shop.logged)
        assert code in given                    # the one place each travels
    assert GUARD.found() == []
    assert settings_folder.load(shop.config_path).printers[0].access_code == kept
