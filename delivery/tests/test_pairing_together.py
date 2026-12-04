"""Phase 5's items 4 to 6 with both halves together: the connector's real RelayClient and
RunLoop talking to the contract's Relay (`relay.connector_app`) through an in-process session,
the page's calls made on the Relay as the front server makes them, the printer played by
the stand-in, and both clocks fake and moved together. No socket, no thread, no waiting.

- pairing with a code used once, the connector id and the printer's name, ending in the
  paired-printer record (item 4);
- sending, unpairing, and the connector refused after an unpairing (item 5);
- a connector that was off for a week reconnecting with no pairing again (item 6).

The connector starts from its files on disk each time, as `run` does: its settings file,
written by `cfg.save_config` and rewritten by the real `save_token`, and the pairing
code's own file."""

import os

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop
from penguin_delivery_relay import records as rec

import connector_fakes
from service_fakes import ALEX, GROUP, SAM, Bench, sliced_file
from together.stand_in import StandInPrinter
from together.transport import InProcessSession

BASE = 'https://relay.test'
CONNECTOR = 'd3f8a61c09b27e450'
DATA = b'sliced file bytes'
WEEK = 7 * 24 * 3600


class Shop:
    """One relay on fakes, one connector started from its files, one stand-in printer."""

    def __init__(self, tmp_path):
        self.tmp_path = tmp_path
        self.relay_bench = Bench()
        self.relay = self.relay_bench.relay
        self.wall = self.relay_bench.clock
        self.mono = connector_fakes.FakeClock()
        self.session = InProcessSession(self.relay.connector_app)
        self.printer = StandInPrinter()
        self.logged = []
        self.config_path = str(tmp_path / 'config.toml')
        self.code_path = str(tmp_path / 'pairing-code.json')
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR,
                                         printer_ip='10.0.0.42', printer_serial='01P00A',
                                         access_code='40917253', printer_name='Shop H2S',
                                         printer_model='H2S'), path=self.config_path)
        pairing.save_code(self.code_path, 'B6MQDN77')    # what `pair` wrote
        self.codes = iter(['NEWC0DE1', 'NEWC0DE2'])
        self.loop = self.start_connector()

    def advance(self, seconds):
        self.wall.advance(seconds)
        self.mono.advance(seconds)

    def start_connector(self):
        """A connector process starting from the files on disk, as `run` does."""
        config = cfg.load_config(self.config_path)
        client = RelayClient(BASE, token=config.token or None, session=self.session)
        return RunLoop(config, client, self.printer, clock=self.mono, sleep=self.advance,
                       log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                       executor=InlineExecutor(),
                       download_dir=str(self.tmp_path / 'downloads'),
                       pairing_code_path=self.code_path,
                       new_code=lambda: next(self.codes))

    def tick(self, seconds=1):
        self.advance(seconds)
        self.loop.tick()

    def printer_object(self, asker=ALEX):
        return self.relay.printer(asker).body['printer']

    def paired(self):
        """The code offered, typed by a user, collected at the next offer, and the first
        sync made."""
        self.loop.tick()                          # the first offer: nobody typed it yet
        assert self.relay.pair(ALEX, 'b6mq dn77').status == 201
        self.tick(30)                             # the next offer collects the token
        self.tick()                               # the first sync
        return self

    def send(self, asker=ALEX, slice_id='5e2b8c19'):
        sliced = sliced_file(slice_id, user=asker, data=DATA)
        self.relay_bench.files.add(sliced, DATA)
        return self.relay.send(asker, sliced)

    def requests_since(self, count):
        return self.session.calls[count:]

    def lines(self, needle):
        return [line for line in self.logged if needle in line]


@pytest.fixture
def shop(tmp_path):
    return Shop(tmp_path)


# -- item 4: pairing ---------------------------------------------------------------------

def test_a_code_typed_once_pairs_the_group_with_the_connector_and_its_printers_name(shop):
    shop.loop.tick()
    answer = shop.relay.pair(ALEX, 'B6MQ-DN77')
    assert answer.status == 201
    printer = answer.body['printer']
    assert (printer['state'], printer['pairing'], printer['name']) == (
        'not_heard_from', 'awaiting_connector', 'Shop H2S')
    record = shop.relay_bench.paired_record()
    assert (record['connector'], record['printer_name'], record['printer_model']) == (
        CONNECTOR, 'Shop H2S', 'H2S')
    assert record['code_hash'] == rec.code_hash('B6MQDN77')

    shop.tick(30)                                 # the connector's next offer
    record = shop.relay_bench.paired_record()
    assert record['code_hash'] is None and record['token_collected_at'] is not None
    assert shop.relay.read_token(shop.loop.relay.token) == (CONNECTOR, GROUP)
    # The code is dead and kept nowhere: not in a file, not in the settings.
    assert not os.path.exists(shop.code_path)
    assert 'B6MQDN77' not in open(shop.config_path, encoding='utf-8').read()
    assert cfg.load_config(shop.config_path).token == shop.loop.relay.token
    assert shop.relay.pair(SAM, 'B6MQDN77').status == 404
    shop.tick()
    printer = shop.printer_object()
    assert (printer['state'], printer['pairing']) == ('free', 'complete')


def test_a_code_nobody_typed_in_fifteen_minutes_is_replaced_and_only_the_new_one_pairs(shop):
    for _ in range(31):                           # 15 min 30 s of offers, 30 s apart
        shop.tick(30)
    assert shop.lines('ran out')
    assert pairing.load_code(shop.code_path) == 'NEWC0DE1'
    assert shop.relay.pair(ALEX, 'B6MQDN77').status == 404
    assert shop.relay.pair(ALEX, 'NEWC-0DE1').status == 201
    shop.tick(30)
    assert shop.relay_bench.paired_record()['token_collected_at'] is not None


def test_a_code_typed_before_the_connector_offers_it_is_the_wrong_code(shop):
    """The relay knows a code only from the connector's offers, kept in its memory: a code
    typed before the first offer (or in the half minute after a restart) is wrong."""
    assert shop.relay.pair(ALEX, 'B6MQDN77').body['code'] == 'delivery.pairing_code_unknown'
    shop.loop.tick()
    assert shop.relay.pair(ALEX, 'B6MQDN77').status == 201


# -- item 5: sending and unpairing ---------------------------------------------------------

def test_a_send_goes_to_the_paired_connector_and_is_printed_once(shop):
    shop.paired()
    answer = shop.send()
    assert answer.status == 202
    delivery = answer.body['delivery']['id']
    shop.tick(5)                                  # the sync hands the job out; it runs
    remote = f'Gusset_Plate-20261128-1205-{delivery}.gcode.3mf'
    assert shop.printer.received == {remote: DATA}
    assert shop.printer.started == [remote]
    shop.tick(10)
    assert shop.printer_object()['state'] == 'printing'
    for _ in range(5):
        shop.tick(10)
    assert shop.printer.started == [remote]       # never started twice


def test_after_an_unpairing_the_connector_is_refused_says_so_and_sends_nothing(shop):
    shop.paired()
    answer = shop.relay.unpair(SAM)               # any user of the group
    assert answer.status == 200 and answer.body['printer']['state'] == 'no_printer'
    assert shop.relay.unpair(SAM) == answer       # a second unpairing answers the same
    shop.tick(5)                                  # the next sync is refused
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 403
    unpaired = shop.lines('has been unpaired')
    assert len(unpaired) == 1 and 'python -m penguin_delivery_connector pair' in unpaired[0]
    assert cfg.load_config(shop.config_path).token == ''
    made = len(shop.session.calls)
    for _ in range(120):                          # an hour
        shop.tick(30)
    assert shop.requests_since(made) == []
    assert shop.send().body['code'] == 'delivery.not_paired'


def test_pairing_again_after_an_unpairing_pairs_the_same_connector_id(shop):
    shop.paired()
    shop.relay.unpair(ALEX)
    shop.tick(5)
    pairing.save_code(shop.code_path, 'ZZZZ1111')   # `pair` run again on its computer
    shop.tick()
    assert shop.relay.pair(SAM, 'zzzz 1111').status == 201
    shop.tick(30)
    shop.tick()
    assert shop.relay_bench.paired_record()['connector'] == CONNECTOR
    assert shop.relay_bench.paired_record()['paired_by']['name'] == 'Sam Rivera'
    assert shop.send(SAM).status == 202


def test_an_unpairing_while_a_print_is_followed_is_refused_and_the_connector_goes_on(shop):
    shop.paired()
    shop.send()
    shop.tick(5)
    shop.tick(10)
    answer = shop.relay.unpair(SAM)
    assert (answer.status, answer.body['code']) == (409, 'delivery.unpair_while_printing')
    shop.tick(10)
    assert shop.lines('has been unpaired') == []
    assert shop.printer_object()['state'] == 'printing'


# -- item 6: a connector that was off -------------------------------------------------------

def test_a_connector_off_for_a_week_syncs_with_its_saved_token_and_takes_a_send(shop):
    shop.paired()
    token = shop.loop.relay.token
    shop.loop.stop()                              # the computer is switched off
    shop.advance(WEEK)
    printer = shop.printer_object()
    assert printer['state'] == 'offline'
    assert printer['silent_for_s'] >= WEEK
    assert shop.send().body['code'] == 'delivery.connector_silent'

    shop.loop = shop.start_connector()               # switched on again: from its files
    assert shop.loop.relay.token == token
    made = len(shop.session.calls)
    shop.loop.tick()
    assert [path for _method, path in shop.requests_since(made)] == ['/printer/connector/sync']
    assert shop.printer_object()['state'] == 'free'
    answer = shop.send()
    assert answer.status == 202
    shop.tick(5)
    assert len(shop.printer.started) == 1
    assert not shop.lines('pairing code:')[1:]    # shown once, at the first pairing only


def test_a_connector_off_through_a_restart_of_the_front_server_reconnects_too(shop):
    shop.paired()
    token = shop.loop.relay.token
    shop.loop.stop()
    shop.advance(3 * 24 * 3600)
    restarted = shop.relay_bench.restarted()      # the front server was deployed meanwhile
    shop.relay_bench, shop.relay = restarted, restarted.relay
    shop.session = InProcessSession(restarted.relay.connector_app)
    shop.loop = shop.start_connector()
    assert shop.loop.relay.token == token
    shop.loop.tick()
    assert [path for _method, path in shop.session.calls] == ['/printer/connector/sync']
    assert shop.printer_object()['state'] == 'free'
    answer = shop.send()
    assert answer.status == 202
    shop.tick(5)
    delivery = answer.body['delivery']['id']
    assert len(shop.printer.started) == 1
    assert shop.printer.started[0].endswith(f'-{delivery}.gcode.3mf')
    assert shop.lines('pairing code:') == ['pairing code: B6MQ-DN77 -- type it into '
                                           'PenguinSlicer, in the printer details, within '
                                           '15 minutes']


def test_the_connectors_files_are_readable_by_their_owner_only(shop):
    assert os.stat(shop.code_path).st_mode & 0o777 == 0o600
    shop.paired()                                 # the token written by save_token
    assert os.stat(shop.config_path).st_mode & 0o777 == 0o600
