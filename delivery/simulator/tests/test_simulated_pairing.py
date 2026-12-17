"""Phase 5's pairing, unpairing and a connector that was off, with the simulated printer
(`make test-sim`): the real PrinterLink over loopback sockets to simulator/printer.py, the
connector's real RelayClient and RunLoop, and the contract's Relay on fakes, reached through
an in-process session. The printer's status the relay shows is the one the simulated
printer sent. Every wait is on an event (network_fakes.Arrivals) or a fake clock."""

import os
import shutil
import tempfile
import unittest

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.relay_client import RelayClient

from connector_fakes import FakeClock
from network_fakes import Arrivals
from service_fakes import ALEX, SAM, Bench
from simulator.printer import SimulatedPrinter
from together.transport import InProcessSession

pytestmark = pytest.mark.simulator

BASE = 'https://relay.test'
CONNECTOR = 'd3f8a61c09b27e450'


class TestPairedWithTheSimulatedPrinter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # An access code that is not part of the examples' group id, which the guard of
        # tests/secret_guard.py would find in every line.
        self.sim = SimulatedPrinter('whole_print', access_code='40917253').start()
        self.addCleanup(self.sim.stop)
        self.mono = FakeClock()
        self.logged = []
        self.relay_bench = Bench()
        self.relay = self.relay_bench.relay
        self.session = InProcessSession(self.relay.connector_app)
        self.config_path = os.path.join(self.tmp, 'config.toml')
        self.code_path = os.path.join(self.tmp, 'pairing-code.json')
        cfg.save_config(cfg.ConnectorConfig(
            backend_url=BASE, connector_id=CONNECTOR, printer_ip='127.0.0.1',
            printer_serial=self.sim.serial, access_code=self.sim.access_code,
            printer_name='Shop H2S', printer_model='H2S',
            printer_mqtt_port=self.sim.ports['mqtt'],
            printer_ftps_port=self.sim.ports['ftps']), path=self.config_path)
        pairing.save_code(self.code_path, 'B6MQDN77')

    def advance(self, seconds):
        self.relay_bench.clock.advance(seconds)
        self.mono.advance(seconds)

    def start_connector(self):
        """`run`, from the files on disk, with the real link to the simulated printer."""
        config = cfg.load_config(self.config_path)
        link = pr.PrinterLink(config.printer_ip, config.printer_serial, config.access_code,
                              ports=config.printer_ports(), clock=self.mono,
                              log=self.logged.append, whole_report_seconds=0)  # gate open
        arrivals = Arrivals()
        link.connect()
        self.addCleanup(link.disconnect)
        arrivals.attach(link)
        arrivals.wait_until(lambda: bool(link.raw_report()), 'the first status document')
        client = RelayClient(BASE, token=config.token or None, session=self.session)
        return rl.RunLoop(config, client, link, clock=self.mono, sleep=self.advance,
                          log=self.logged.append, executor=rl.InlineExecutor(),
                          download_dir=self.tmp, pairing_code_path=self.code_path), link

    def tick(self, loop, seconds):
        self.advance(seconds)
        loop.tick()

    def printer_object(self):
        return self.relay.printer(ALEX).body['printer']

    def test_paired_unpaired_and_back_after_a_week_off(self):
        loop, link = self.start_connector()
        loop.tick()                                       # the offer
        self.assertEqual(self.relay.pair(ALEX, 'b6mq-dn77').status, 201)
        self.tick(loop, 30)                               # the token collected
        self.tick(loop, 1)                                # the first sync
        printer = self.printer_object()
        self.assertEqual((printer['state'], printer['name']), ('free', 'Shop H2S'))
        self.assertEqual(link.snapshot()['state'], pr.IDLE)

        # Off for a week, with the printer on: back from its files, with no pairing.
        loop.stop()
        link.disconnect()
        self.advance(7 * 24 * 3600)
        self.assertEqual(self.printer_object()['state'], 'offline')
        loop, link = self.start_connector()
        made = len(self.session.calls)
        loop.tick()
        self.assertEqual([path for _m, path in self.session.calls[made:]],
                         ['/printer/connector/sync'])
        self.assertEqual(self.printer_object()['state'], 'free')

        # Unpaired: refused, said so, and nothing more is sent.
        self.assertEqual(self.relay.unpair(SAM).status, 200)
        self.tick(loop, 5)
        self.assertEqual(len([line for line in self.logged if 'has been unpaired' in line]), 1)
        made = len(self.session.calls)
        for _ in range(20):
            self.tick(loop, 30)
        self.assertEqual(self.session.calls[made:], [])
        self.assertEqual(cfg.load_config(self.config_path).token, '')
