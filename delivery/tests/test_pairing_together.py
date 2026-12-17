"""Pairing a printer connector and adding its printer, with both halves together: the
connector's real RelayClient and RunLoop talking to the contract's Relay
(`relay.connector_app`) through an in-process session, the page's calls made on the Relay as
the front server makes them, the printer played by the stand-in, and both clocks fake and
moved together. No socket, no thread, no waiting.

- pairing with a code used once, ending in the printer connector record, and the printer
  added to it (the several printers design, "The Printers section");
- sending, removing the printer connector, and the connector refused after the removal;
- a connector that was off for a week reconnecting with no pairing again.

The connector starts from its files on disk each time, as `run` does: its settings file,
written by `cfg.save_config` and rewritten through its one writer, and the pairing code's own
file."""

import os

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop
from penguin_delivery_relay import records as rec

import connector_fakes
import joined_steps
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
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR),
                        path=self.config_path)
        pairing.save_code(self.code_path, 'B6MQDN77')    # what `pair` wrote
        self.codes = iter([f'NEWC0DE{n}' for n in range(1, 10)])
        self.printer_id = None
        self.loop = self.start_connector()

    def advance(self, seconds):
        self.wall.advance(seconds)
        self.mono.advance(seconds)

    #: The connector's relay client (a test of a connector that lists no abilities gives
    #: another).
    client_class = RelayClient

    def start_connector(self):
        """A connector process starting from the files on disk, as `run` does."""
        config = cfg.load_config(self.config_path)
        client = self.client_class(BASE, token=config.token or None, session=self.session)
        return RunLoop(config, client, None, clock=self.mono, sleep=self.advance,
                       log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                       executor=InlineExecutor(),
                       download_dir=str(self.tmp_path / 'downloads'),
                       pairing_code_path=self.code_path,
                       new_code=lambda: next(self.codes),
                       start_printer=lambda _entry: (self.printer, None),
                       check_addition=joined_steps.APPLIED_CHECK,
                       addition_executor=InlineExecutor())

    def tick(self, seconds=1):
        self.advance(seconds)
        self.loop.tick()

    def printer_object(self, asker=ALEX):
        return self.relay.printer(asker).body['printer']

    def connector_paired(self, asker=ALEX, code='b6mq dn77'):
        """The code offered, typed by a user, collected at the next offer, and the first
        sync made."""
        self.loop.tick()                          # the first offer: nobody typed it yet
        assert self.relay.pair_connector(asker, code, joined_steps.CONNECTOR_NAME).status \
            == 201
        self.tick(30)                             # the next offer collects the token
        self.tick()                               # the first sync
        return self

    def printer_added(self, asker=ALEX, addition=joined_steps.ADDITION):
        """The printer added on the page, handed out at the next sync, checked by the
        connector and listed by it."""
        answer = self.relay.add_printer(asker, CONNECTOR, joined_steps.PRINTER_NAME,
                                        dict(joined_steps.STAND_IN_VALUES), addition)
        assert answer.status == 202, answer.body
        self.printer_id = answer.body['printer']
        for _ in range(10):
            self.tick()
            if self.printer_object(asker)['state'] == 'free':
                return self
        raise AssertionError(('the printer was never added', self.printer_object(asker)))

    def paired(self, asker=ALEX):
        return self.connector_paired(asker).printer_added(asker)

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


# -- pairing and adding ---------------------------------------------------------------------

def test_a_code_typed_once_pairs_the_onshape_group_with_the_connector_then_its_printer(shop):
    shop.loop.tick()
    answer = shop.relay.pair_connector(ALEX, 'B6MQ-DN77', joined_steps.CONNECTOR_NAME)
    assert (answer.status, answer.body) == (201, {'connector': CONNECTOR})
    record = shop.relay_bench.connector_record()
    assert (record['connector'], record['name'], record['state']) == (
        CONNECTOR, joined_steps.CONNECTOR_NAME, 'paired')
    assert record['code_hash'] == rec.code_hash('B6MQDN77')

    shop.tick(30)                                 # the connector's next offer
    record = shop.relay_bench.connector_record()
    assert record['code_hash'] is None and record['token_collected_at'] is not None
    assert shop.relay.read_token(shop.loop.relay.token) == (CONNECTOR, GROUP)
    # The code is dead and kept nowhere: not in a file, not in the settings.
    assert not os.path.exists(shop.code_path)
    assert 'B6MQDN77' not in open(shop.config_path, encoding='utf-8').read()
    assert cfg.load_config(shop.config_path).token == shop.loop.relay.token
    assert shop.relay.pair_connector(SAM, 'B6MQDN77', 'Other').status == 404
    assert shop.lines(rl.PAIRED_AS.format(name=joined_steps.CONNECTOR_NAME))
    shop.tick()
    assert shop.printer_object()['state'] == 'no_printer'     # no printer added yet

    shop.printer_added()
    printer = shop.printer_object()
    assert (printer['state'], printer['pairing'], printer['name']) == (
        'free', 'complete', joined_steps.PRINTER_NAME)
    held, = cfg.load_config(shop.config_path).printers
    assert (held.printer, held.printer_serial) == (
        shop.printer_id, joined_steps.STAND_IN_VALUES['serial'])


def test_a_code_nobody_typed_in_fifteen_minutes_is_replaced_and_only_the_new_one_pairs(shop):
    for _ in range(31):                           # 15 min 30 s of offers, 30 s apart
        shop.tick(30)
    assert shop.lines('ran out')
    assert pairing.load_code(shop.code_path) == 'NEWC0DE1'
    assert shop.relay.pair_connector(ALEX, 'B6MQDN77', 'Shop').status == 404
    assert shop.relay.pair_connector(ALEX, 'NEWC-0DE1', 'Shop').status == 201
    shop.tick(30)
    assert shop.relay_bench.connector_record()['token_collected_at'] is not None


def test_a_code_typed_before_the_connector_offers_it_is_the_wrong_code(shop):
    """The relay knows a code only from the connector's offers, kept in its memory: a code
    typed before the first offer (or in the half minute after a restart) is wrong."""
    assert shop.relay.pair_connector(ALEX, 'B6MQDN77', 'Shop').body['code'] == \
        'delivery.pairing_code_unknown'
    shop.loop.tick()
    assert shop.relay.pair_connector(ALEX, 'B6MQDN77', 'Shop').status == 201


# -- sending and removing the printer connector ---------------------------------------------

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


def test_after_its_removal_the_connector_is_refused_forgets_its_printers_and_offers_a_code(
        shop):
    shop.paired()
    connector = shop.relay_bench.connector_record()
    answer = shop.relay.remove_connector(SAM, CONNECTOR, connector['paired_at'])
    assert (answer.status, answer.body) == (200, {'removed': True})     # any user of it
    assert shop.relay.remove_connector(SAM, CONNECTOR, connector['paired_at']).body == \
        {'removed': False}                        # a second removal changes nothing
    made = len(shop.session.calls)
    shop.tick(5)                                  # the next sync is refused
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 403
    assert len(shop.lines(rl.CONNECTOR_REMOVED)) == 1
    settings = cfg.load_config(shop.config_path)
    assert settings.token == '' and settings.printers == []
    # It forgot its token, so its only requests from now on are offers of a new code.
    for _ in range(120):                          # an hour
        shop.tick(30)
    paths = {path for _method, path in shop.requests_since(made)}
    assert paths == {'/printer/connector/sync', '/printer/connector/pair'}
    assert [path for _m, path in shop.requests_since(made)].count(
        '/printer/connector/sync') == 1
    assert shop.lines('Pairing code: NEWC-0DE1')
    assert shop.send().body['code'] == 'delivery.not_paired'


def test_pairing_again_after_a_removal_pairs_the_same_connector_id_and_starts_empty(shop):
    shop.paired()
    shop.relay.remove_connector(ALEX, CONNECTOR,
                                shop.relay_bench.connector_record()['paired_at'])
    shop.tick(5)                                  # refused: it shows the code NEWC-0DE1
    shop.tick()
    assert shop.relay.pair_connector(SAM, 'newc 0de1', 'Shop').status == 201
    shop.tick(30)
    shop.tick()
    record = shop.relay_bench.connector_record()
    assert (record['connector'], record['state']) == (CONNECTOR, 'paired')
    assert record['paired_by']['name'] == 'Sam Rivera'
    assert cfg.load_config(shop.config_path).printers == []
    shop.printer_added(SAM, addition=joined_steps.addition_id(2))
    assert shop.send(SAM).status == 202


# -- a connector that was off -----------------------------------------------------------------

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
    assert not shop.lines('Pairing code:')[1:]    # shown once, at the first pairing only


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
    assert shop.lines('Pairing code:') == ['Pairing code: B6MQ-DN77. Type it into '
                                           'PenguinSlicer, under Add a printer connector, '
                                           'within 15 minutes.']


def test_the_connectors_files_are_readable_by_their_owner_only(shop):
    assert os.stat(shop.code_path).st_mode & 0o777 == 0o600
    shop.paired()                                 # the token and the printer, written
    assert os.stat(shop.config_path).st_mode & 0o777 == 0o600
