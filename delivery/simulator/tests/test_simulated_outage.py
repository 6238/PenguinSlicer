"""A printer that cannot be connected to, against the simulated printer over loopback sockets
(`make test-sim`): the real printer library, the real serial check and the real search's
handshakes, against a printer that restarts at a second address with its status port opening
late, beside another printer with another serial number. The clock of the outage is a fake
one the test moves; each wait on the network ends on an event (a try that failed, a message
that arrived), with a ceiling only a hang meets."""

import ipaddress
import socket as socket_module
import threading

import pytest

from connector_fakes import FakeClock
from outage_fakes import Notes
from penguin_delivery_connector import observe, outage
from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.looking import Listener, Looking
from simulator.printer import SimulatedPrinter, load_scenario

pytestmark = pytest.mark.simulator

ACCESS_CODE = '40917253'
SERIAL, OTHER_SERIAL = '0930SIM00004F2A', '0930SIM00009C31'
#: A hang guard on each wait for the network, never a check of speed.
CEILING = 10.0


class Heard:
    """Each fact the connector was told, waited on as an event."""

    def __init__(self):
        self.cond = threading.Condition()
        self.facts = []

    def __call__(self, kind):
        with self.cond:
            self.facts.append(kind)
            self.cond.notify_all()

    def wait_for(self, kind, count=1):
        with self.cond:
            assert self.cond.wait_for(lambda: self.facts.count(kind) >= count, CEILING), (
                f'{kind} was not heard {count} time(s) within {CEILING:g} s: {self.facts}')


def tools_on_the_loopback(clock):
    """The real ports and handshakes over the loopback; the computer's own address and a
    network of 6 addresses (127.0.0.1 to .6) in place of the system's tools."""
    return observe.Tools(open_port=observe._open_port,
                         run=lambda argv, timeout_s: (
                             '1: lo    inet 127.0.0.1/29 scope host lo' if '-o' in argv
                             else None),
                         own_address=lambda host: '127.0.0.1',
                         read_certificate=observe.read_certificate,
                         system_opens=lambda host, port: None, clock=clock, os_name='Linux',
                         searched=(ipaddress.ip_network('127.0.0.0/8'),))


class Connector:
    """The real PrinterLink and a Looking on the fake clock, wired as `run` wires them."""

    def __init__(self, printer, *, settings=None):
        self.clock = FakeClock()
        self.heard = Heard()
        self.config = ConnectorConfig(printer_ip=printer.host, printer_serial=printer.serial,
                                      access_code=ACCESS_CODE,
                                      connector_id='d3f8a61c09b27e450')
        # The gate on whole reports open: each new connection's request is answered at once,
        # as these tests of the H2S expect (the gate is test_connector_whole_report_gate.py's).
        self.link = printer_module.PrinterLink(printer.host, printer.serial, ACCESS_CODE,
                                               ports=printer.ports, clock=self.clock,
                                               wall_clock=lambda: 1_765_000_000.0,
                                               whole_report_seconds=0)
        self.saved = []
        self.notes = Notes(lambda: 1_765_000_000.0 + self.clock())
        self.looking = Looking(
            self.config, self.link, self.notes, tools=tools_on_the_loopback(self.clock),
            outage=outage.Outage(clock=self.clock, wall=self.notes.wall, settings=settings),
            clock=self.clock, wall=self.notes.wall, ports=printer.ports, os_name='Linux',
            save_settings=lambda c: self.saved.append((c.printer_ip, c.access_code)),
            connector_id=self.config.connector_id)
        self.link.on_connection = self._told
        self.link.on_document = self._spoke

    def _told(self, kind, **facts):
        self.looking.on_connection(kind, **facts)
        self.heard(kind)

    def _spoke(self):
        self.looking.heard()
        self.heard('message')


def test_a_new_access_code_is_tried_on_a_login_of_its_own_and_kept_when_accepted(reconnects):
    printer = SimulatedPrinter('whole_print', serial=SERIAL, access_code=ACCESS_CODE).start()
    connector = Connector(printer)
    try:
        connector.link.connect()
        connector.heard.wait_for('message')
        # The access code changes on the printer's screen, and the printer restarts.
        printer.set_access_code('NEWCODE9')
        printer.drop_mqtt()
        reconnects.wait_for_pending(1)
        reconnects.release()
        connector.heard.wait_for('failed')
        connector.looking.tick()
        assert connector.looking.outage.case == 'access_code_rejected'
        # A wrong one first: rejected, nothing kept.
        changes = connector.looking.changes
        changes.given({'id': 'c' + '1' * 16, 'printer': SERIAL,
                       'values': {'access_code': 'WRONG001'}})
        connector.looking.tick()
        assert changes.report()['results'] == {'access_code': 'rejected'}
        assert connector.saved == [] and connector.config.access_code == ACCESS_CODE
        # The right one: accepted on a login of its own, written, the connection made again.
        before = connector.heard.facts.count('message')
        changes.given({'id': 'c' + '2' * 16, 'printer': SERIAL,
                       'values': {'access_code': 'NEWCODE9'}})
        connector.looking.tick()
        assert changes.report()['results'] == {'access_code': 'applied'}
        assert connector.saved == [('127.0.0.1', 'NEWCODE9')]
        connector.heard.wait_for('message', count=before + 1)
        assert not connector.looking.outage.active
        assert [accepted for kind, accepted in printer.logins] [-3:] == [False, True, True]
    finally:
        connector.link.disconnect()
        printer.stop()


def test_a_login_accepted_with_no_status_is_connected_no_status():
    quiet = {**load_scenario('whole_print'), 'pushall': 'ignore'}
    printer = SimulatedPrinter(quiet, serial=SERIAL, access_code=ACCESS_CODE).start()
    connector = Connector(printer, settings=outage.OutageSettings(no_status_s=10))
    try:
        connector.link.connect()
        connector.heard.wait_for('connected')
        connector.clock.advance(10)
        connector.looking.tick()
        assert connector.looking.outage.case == 'connected_no_status'
    finally:
        connector.link.disconnect()
        printer.stop()


def test_the_announcement_is_heard_and_put_through_the_serial_check(reconnects):
    printer = SimulatedPrinter('whole_print', serial=SERIAL, access_code=ACCESS_CODE).start()
    connector = Connector(printer)
    sock = socket_module.socket(socket_module.AF_INET, socket_module.SOCK_DGRAM)
    sock.bind(('127.0.0.1', 0))
    sock.settimeout(0.2)
    listener = Listener(lambda: sock)
    try:
        connector.link.connect()
        connector.heard.wait_for('message')
        printer.move_to('127.0.0.2')
        reconnects.wait_for_pending(1)
        reconnects.release()
        connector.heard.wait_for('failed')
        heard = threading.Event()
        announced = connector.looking.announced
        connector.looking.announced = lambda seen: (announced(seen), heard.set())
        connector.looking.listener = listener
        connector.looking.tick()                     # the probe; the listener starts
        printer.announce(sock.getsockname()[1])
        assert heard.wait(CEILING)
        before = connector.heard.facts.count('message')
        connector.looking.tick()
        assert connector.link.ip == '127.0.0.2'
        assert connector.notes.events('printer_followed') == [
            {'from': '127.0.0.1', 'to': '127.0.0.2', 'found_by': 'discovered'}]
        assert connector.link.name == 'Simulated H2S'
        connector.heard.wait_for('message', count=before + 1)
    finally:
        listener.stop()
        connector.link.disconnect()
        printer.stop()


def test_following_to_a_second_address_after_a_late_start(reconnects):
    printer = SimulatedPrinter('whole_print', serial=SERIAL, access_code=ACCESS_CODE).start()
    other = None
    link = None
    try:
        other = SimulatedPrinter('whole_print', serial=OTHER_SERIAL, access_code=ACCESS_CODE,
                                 host='127.0.0.3').start(mqtt_port=printer.mqtt_port,
                                                         ftps_port=printer.ftps_port)
        clock = FakeClock()
        heard = Heard()
        config = ConnectorConfig(printer_ip='127.0.0.1', printer_serial=SERIAL,
                                 access_code=ACCESS_CODE, connector_id='d3f8a61c09b27e450')
        link = printer_module.PrinterLink('127.0.0.1', SERIAL, ACCESS_CODE,
                                          ports=printer.ports, clock=clock,
                                          wall_clock=lambda: 1_765_000_000.0,
                                          whole_report_seconds=0)     # the gate open
        saved = []
        notes = Notes(lambda: 1_765_000_000.0 + clock())
        looking = Looking(config, link, notes, tools=tools_on_the_loopback(clock),
                          outage=outage.Outage(clock=clock, wall=notes.wall), clock=clock,
                          wall=notes.wall, ports=printer.ports, os_name='Linux',
                          save_settings=lambda c: saved.append(c.printer_ip),
                          connector_id=config.connector_id)

        def told(kind, **facts):
            looking.on_connection(kind, **facts)
            heard(kind)

        def spoke():
            looking.heard()
            heard('message')

        link.on_connection = told
        link.on_document = spoke
        link.on_certificate = lambda port, found: (looking.certificate(port, found),
                                                   heard('certificate'))
        link.connect()
        heard.wait_for('message')
        assert notes.events('printer_certificate')[0]['serial_end'] == '4F2A'

        # The printer restarts at 127.0.0.2, its status port closed while it starts.
        printer.move_to('127.0.0.2', status_port_late=True)
        reconnects.wait_for_pending(1)              # the library noticed the drop
        reconnects.release()
        heard.wait_for('failed')                    # 127.0.0.1 refuses
        looking.tick()                              # the probe
        assert looking.outage.case == 'printer_not_accepting'
        clock.advance(60)
        looking.tick()                              # the search at 1 minute
        first = looking.outage.search
        assert first.addresses == 6 and first.found is None
        assert notes.events('printer_follow_refused') == [
            {'address': '127.0.0.3', 'found_by': 'searched', 'other_serial_end': '9C31'}]
        assert link.ip == '127.0.0.1' and other.logins == []

        # It has finished starting: the search at 2 minutes finds it by its serial number.
        printer.open_status_port()
        clock.advance(60)
        before = heard.facts.count('message')
        looking.tick()
        assert looking.outage.search.found == '127.0.0.2'
        assert link.ip == '127.0.0.2' and saved == ['127.0.0.2']
        assert notes.events('printer_followed') == [
            {'from': '127.0.0.1', 'to': '127.0.0.2', 'found_by': 'searched'}]
        heard.wait_for('message', count=before + 1)  # connected there, the code it had
        assert not looking.outage.active
        assert printer.logins[-1] == ('mqtt', True)
        assert other.logins == []                   # never sent the access code
        # The sync body says it was followed and when, never where (the several printers
        # design: no address leaves the computer); where is in the note above.
        assert set(looking.snapshot_keys({'state': 'idle'})['followed']) == {'age_s'}
    finally:
        if link is not None:
            link.disconnect()
        printer.stop()
        if other is not None:
            other.stop()
