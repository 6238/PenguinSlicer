"""A connection change with both halves together (contracts/connector-relay.md and
contracts/relay-caller.md, "A printer that cannot be connected to"): the page's call to the
contract's Relay, the sync answer that hands the change to the connector's real RunLoop and
Looking, the try at the printer's status port, and the result back in the printer object the
page reads, all on one fake clock.

Each half is tested alone against a fake of the other (test_connector_connection_change.py,
test_relay_connection_change.py). These tests show what the fakes cannot: that the names and
shapes one half sends are the ones the other reads, and that the access code made up at run
time is in nothing either half writes or answers."""

import json
import secrets
import string

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import connection_check, looking as looking_module
from penguin_delivery_connector import outage as outage_module
from penguin_delivery_connector import telemetry as telemetry_module
from penguin_delivery_connector import telling as telling_module
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop, _Lines

import connector_fakes
from outage_fakes import (OTHER_CERTIFICATE, OTHER_SERIAL, PAIRED_CERTIFICATE, SERIAL, FakeLink,
                          FakeNetwork)
from secret_guard import GUARD
from service_fakes import ALEX, CONNECTOR, SAM, Bench
from together.stand_in import StandInPrinter
from together.transport import InProcessSession

BASE = 'https://relay.test'
PRINTER_IP = '192.168.1.40'
#: The design's example addresses: the printer's new one, another printer's, and nothing.
NEW_IP = '192.168.1.57'
OTHER_IP = '192.168.1.66'
EMPTY_IP = '192.168.1.99'


def made_up_code():
    """An access code made up at run time, so that a search for it finds only what this run
    wrote."""
    return 'Z' + ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(11))


class Door:
    """The printer's status port as an access code's own login meets it: `answer` is
    `accept`, `refuse` or `silent`."""

    def __init__(self, answer='accept'):
        self.answer = answer
        self.tried = []

    def login(self, host, port, code, timeout_s, *, context=None):
        assert context is not None and context.expected() == SERIAL      # the serial check
        self.tried.append(host)
        if self.answer == 'refuse':
            raise connection_check.LoginRefused('Not authorized')
        if self.answer == 'silent':
            raise TimeoutError('the printer did not answer the login')
        return self

    def close(self):
        pass


class Clocks:
    """The connector's clock, as the fake network moves it: the shop's two clocks move
    together, so the relay's ages and the connector's agree."""

    def __init__(self, shop):
        self.shop = shop

    def __call__(self):
        return self.shop.mono()

    def advance(self, seconds):
        self.shop.advance(seconds)


class ChangeShop:
    """One relay on fakes (a Bench), one connector of now with its Looking on the fake
    network, a stand-in printer whose snapshot names the paired printer's serial number, and
    the page's calls as ALEX."""

    def __init__(self, tmp_path, *, door='accept', devices=None, serial=SERIAL, bench=None):
        self.tmp_path = tmp_path
        self.bench = bench or Bench()
        self.mono = connector_fakes.FakeClock()
        self.session = InProcessSession(self.relay.connector_app)
        self.printer = StandInPrinter()
        self.printer._snapshot['printer'] = {'model': 'H2S', 'name': None, 'serial': SERIAL}
        self.door = Door(door)
        self.network = FakeNetwork(Clocks(self), devices=devices if devices is not None else {
            PRINTER_IP: PAIRED_CERTIFICATE, NEW_IP: PAIRED_CERTIFICATE,
            OTHER_IP: OTHER_CERTIFICATE})
        self.logged = []
        self.config_path = str(tmp_path / 'config.toml')
        cfg.save_config(cfg.ConnectorConfig(
            backend_url=BASE, connector_id=CONNECTOR, printer_ip=PRINTER_IP,
            printer_serial=serial, access_code='OLDCODE1', printer_model='H2S'),
            path=self.config_path)
        self.loop = None

    @property
    def relay(self):
        return self.bench.relay

    def restart_relay(self):
        """A deploy: the relay asked to stop, its replacement started on the same store and
        clock, answering at the same address; its memory starts empty."""
        self.relay.stop()
        self.bench = self.bench.restarted()
        self.session._client = self.relay.connector_app.test_client()

    def advance(self, seconds):
        self.bench.clock.advance(seconds)
        self.mono.advance(seconds)

    def start_connector(self):
        """A connector process starting from its settings, as `run` assembles it."""
        config = cfg.load_config(self.config_path)
        client = RelayClient(BASE, token=self.bench.token, session=self.session)
        self.telemetry = telemetry_module.Telemetry(client, config, clock=self.mono,
                                                    wall=self.bench.clock.now,
                                                    rand=lambda: 0.0)
        telling = telling_module.Telling(None, _Lines(self._log), self.telemetry,
                                         self.bench.clock.now)
        self.link = FakeLink(config.printer_ip)
        looker = looking_module.Looking(
            config, self.link, telling, tools=self.network.tools(),
            outage=outage_module.Outage(clock=self.mono, wall=self.bench.clock.now,
                                        settings=outage_module.OutageSettings()),
            clock=self.mono, wall=self.bench.clock.now,
            save_settings=lambda c: cfg.save_config(c, path=self.config_path),
            connector_id=CONNECTOR, os_name='Linux', login=self.door.login,
            printer_id=lambda: config.printers[0].printer or None)
        self.loop = RunLoop(config, client, self.printer, clock=self.mono, sleep=self.advance,
                            log=self._log, executor=InlineExecutor(),
                            download_dir=str(self.tmp_path / 'downloads'), telling=telling,
                            telemetry=self.telemetry, looking=looker)
        return self

    def _log(self, *parts):
        self.logged.append(' '.join(str(part) for part in parts))

    def paired(self):
        """The printer connector paired and its printer added through the relay's own steps,
        the settings file holding the printer under the relay's id and the pairing, then the
        connector started with the token it collected."""
        self.bench.paired()
        config = cfg.load_config(self.config_path)
        paired_at = self.bench.connector_record()['paired_at']
        config.pairing = {'group': self.bench.connector_record()['group'],
                          'paired_at': paired_at}
        config.printers[0].printer = self.bench.printer_id
        config.printers[0].pairing = paired_at
        cfg.save_config(config, path=self.config_path)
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
    (None, {'door': 'accept'}, {'access_code': 'applied'}, 'done'),
    (None, {'door': 'refuse'}, {'access_code': 'rejected'}, 'done'),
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
    saved = cfg.load_config(shop.config_path)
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
        shop.door.answer = 'accept'
        shop.loop.looking.on_connection('connected')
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
    assert shop.door.tried == [PRINTER_IP]
    assert cfg.load_config(shop.config_path).access_code == code


def test_a_result_answered_by_a_relay_that_does_not_hold_the_change(tmp_path):
    """Two relays at once (a deploy's overlap): relay A gives the change, the sync carrying
    its result is answered by relay B, which does not hold it. The connector names the change
    still, so the result reaches A at its next sync there."""
    shop = ChangeShop(tmp_path).paired()
    code = made_up_code()
    held = shop.change({'access_code': code}).body['printer']['connection_change']
    a_client = shop.session._client
    b = shop.bench.restarted()          # A is not stopped: both answer
    for _ in range(30):
        shop.tick()
        if shop.loop.looking.changes.current is not None:
            break
    shop.session._client = b.relay.connector_app.test_client()
    shop.ticks()
    assert cfg.load_config(shop.config_path).access_code == code
    assert shop.printer_object()['connection_change']['state'] == 'sending'
    shop.session._client = a_client
    shop.ticks()
    done = shop.printer_object()['connection_change']
    assert (done['id'], done['state'], done['results']) == (
        held['id'], 'done', {'access_code': 'applied'})
    assert shop.door.tried == [PRINTER_IP]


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
    assert shop.door.tried == [PRINTER_IP]


def test_no_access_code_anywhere(tmp_path):
    """An access code taken, rejected, kept `pending` and applied, through both halves: it is
    in no line of the relay's, no record of its store, no answer to a page, no sync body the
    connector sent and no line the connector wrote; only the connector's settings hold it once
    the printer accepted it, and the sync answers that carried it."""
    shop = ChangeShop(tmp_path, door='refuse').paired()
    rejected, kept = made_up_code(), made_up_code()
    sent = []
    post = shop.session.post

    def recording(url, **kwargs):
        response = post(url, **kwargs)
        sent.append((kwargs.get('json'), response.json() if response.text else None))
        return response

    shop.session.post = recording
    answers = [shop.change({'access_code': rejected}).body]
    shop.ticks()
    answers.append(shop.relay.printer(ALEX).body)
    shop.door.answer = 'silent'
    answers.append(shop.change({'access_code': kept}).body)
    shop.ticks()
    answers.append(shop.relay.printer(ALEX).body)
    shop.door.answer = 'accept'
    shop.loop.looking.on_connection('connected')
    shop.ticks()
    answers.append(shop.relay.printer(SAM).body)
    assert shop.printer_object()['connection_change']['results'] == {'access_code': 'applied'}

    records = json.dumps({name: (value.decode('latin-1') if isinstance(value, bytes) else value)
                          for name, value in shop.bench.store.records.items()}, default=repr)
    lines = json.dumps(list(shop.bench.log), default=repr)
    bodies = json.dumps([body for body, _answer in sent], default=repr)
    given = json.dumps([answer for _body, answer in sent], default=repr)
    for code in (rejected, kept):
        assert code not in records
        assert code not in lines
        assert code not in json.dumps(answers, default=repr)
        assert code not in bodies
        assert code not in '\n'.join(shop.logged)
        assert code in given                    # the one place each travels
    assert GUARD.found() == []
    assert cfg.load_config(shop.config_path).access_code == kept
