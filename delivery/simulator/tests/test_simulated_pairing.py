"""Pairing a printer connector, adding the simulated printer, removing the printer connector
and a connector that was off, with the simulated printer (`make test-sim`): the real
PrinterLink over loopback sockets to simulator/printer.py, the connector's real addition
check (its certificate, its login and its first status, additions.check_printer), its real
RelayClient and RunLoop, and the contract's Relay on fakes, reached through an in-process
session. The printer's status the relay shows is the one the simulated printer sent. Every
wait is on an event (network_fakes.Arrivals) or a fake clock.

What this shows that the fast suite cannot: the real check of an addition accepts the
simulated printer, whose ports travel in the address typed (`127.0.0.1:<mqtt>,<ftps>`)."""

import os
import shutil
import tempfile
import unittest

import pytest

from penguin_delivery_connector import additions as additions_module
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import observe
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

#: Not hosted: the simulated printer's ports travel in the address of an addition.
BASE = 'http://relay.test'
CONNECTOR = 'd3f8a61c09b27e450'
ADDITION = 'c00000000000000b1'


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
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR),
                        path=self.config_path)
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.links = []

    def advance(self, seconds):
        self.relay_bench.clock.advance(seconds)
        self.mono.advance(seconds)

    def start_link(self, entry):
        """A printer's link, as `run` makes one for each printer it holds, connected by the
        run loop (`RunLoop.connect` at the start, or as the printer is added)."""
        link = pr.PrinterLink(entry.printer_ip, entry.printer_serial, entry.access_code,
                              ports=entry.printer_ports(), clock=self.mono,
                              log=self.logged.append, whole_report_seconds=0)  # gate open
        self.addCleanup(link.disconnect)
        self.arrivals.attach(link)
        self.links.append(link)
        return link, None

    def heard(self):
        """The newest link's first status document arrived."""
        link = self.links[-1]
        self.arrivals.wait_until(lambda: bool(link.raw_report()), 'the first status document')

    def start_connector(self):
        """`run`, from the files on disk, with the real link to the simulated printer and
        the real check of an addition."""
        config = cfg.load_config(self.config_path)
        client = RelayClient(BASE, token=config.token or None, session=self.session)
        self.arrivals = Arrivals()
        loop = rl.RunLoop(config, client, None, clock=self.mono, sleep=self.advance,
                          log=self.logged.append, executor=rl.InlineExecutor(),
                          download_dir=self.tmp, pairing_code_path=self.code_path,
                          start_printer=self.start_link,
                          check_addition=additions_module.check_printer(
                              read_certificate=observe.read_certificate),
                          addition_executor=rl.InlineExecutor())
        loop.connect()                                    # as `run` does
        if loop.runs:
            self.heard()
        return loop

    def tick(self, loop, seconds):
        self.advance(seconds)
        loop.tick()

    def printer_object(self):
        return self.relay.printer(ALEX).body['printer']

    def test_paired_added_removed_and_back_after_a_week_off(self):
        loop = self.start_connector()
        loop.tick()                                       # the offer
        self.assertEqual(self.relay.pair_connector(ALEX, 'b6mq-dn77', 'Shop').status, 201)
        self.tick(loop, 30)                               # the token collected
        self.tick(loop, 1)                                # the first sync
        values = {'serial': self.sim.serial, 'access_code': self.sim.access_code,
                  'address': f"127.0.0.1:{self.sim.ports['mqtt']},{self.sim.ports['ftps']}"}
        self.assertEqual(self.relay.add_printer(ALEX, CONNECTOR, 'Shop H2S', values,
                                                ADDITION).status, 202)
        for _ in range(15):                               # handed out, checked, listed
            self.tick(loop, 1)
            if loop.runs and not self.links[-1].raw_report():
                self.heard()                              # its link connected as it came
            if self.printer_object()['state'] == 'free':
                break
        printer = self.printer_object()
        self.assertEqual((printer['state'], printer['name']), ('free', 'Shop H2S'))
        self.assertEqual(printer['model_standing'], 'seen')
        self.assertEqual(self.links[-1].snapshot()['state'], pr.IDLE)
        held, = cfg.load_config(self.config_path).printers
        self.assertEqual((held.printer_ip, held.printer_ports()), (
            '127.0.0.1', {'mqtt': self.sim.ports['mqtt'], 'ftps': self.sim.ports['ftps']}))

        # Off for a week, with the printer on: back from its files, with no pairing.
        loop.stop()
        self.links[-1].disconnect()
        self.advance(7 * 24 * 3600)
        self.assertEqual(self.printer_object()['state'], 'offline')
        loop = self.start_connector()
        made = len(self.session.calls)
        loop.tick()
        self.assertEqual([path for _m, path in self.session.calls[made:]],
                         ['/printer/connector/sync'])
        self.assertEqual(self.printer_object()['state'], 'free')

        # Removed: refused, said so once, its printer and token forgotten, a new code shown.
        paired_at = self.relay_bench.connector_record()['paired_at']
        self.assertEqual(self.relay.remove_connector(SAM, CONNECTOR, paired_at).body,
                         {'removed': True})
        self.tick(loop, 5)
        self.assertEqual(len([line for line in self.logged if rl.CONNECTOR_REMOVED in line]), 1)
        made = len(self.session.calls)
        for _ in range(20):
            self.tick(loop, 30)
        self.assertEqual({path for _m, path in self.session.calls[made:]},
                         {'/printer/connector/pair'})
        settings = cfg.load_config(self.config_path)
        self.assertEqual((settings.token, settings.printers), ('', []))
