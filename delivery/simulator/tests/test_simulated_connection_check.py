"""The connection check against the simulated printer (`make test-sim`): `status` runs the
real check's six steps (connection_check.py: plain sockets, TLS, paho's login and first
message, implicit FTPS) over loopback sockets against simulator/printer.py, made to fail each
step on purpose, and its screen says that step's sentence. The check's waits are bounded by
turns of paho's loop, never by the clock; the clock given measures only each step's time."""

import functools
import io
import socket

import pytest

from penguin_delivery_connector import __main__ as connector_main
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import connection_check

from connector_fakes import FakeClock
from simulator.printer import SimulatedPrinter, load_scenario

pytestmark = pytest.mark.simulator

ACCESS_CODE = '40917253'
#: The bound on the wait for the first message where the simulated printer sends one: a hang
#: guard, never a check of speed. The wait ends when the message arrives, at once on a quiet
#: machine; the guard is long enough that a busy one never meets it, and only a printer that
#: never answers does. Where the test has made it send none, the wait is given no time
#: (`nothing_will_come`).
FIRST_MESSAGE_WAIT_S = 30.0
SENTENCES = {
    'ports': 'This computer cannot reach the printer at that address',
    'tls': 'The secure connection to the printer failed',
    'login': 'The printer refused the access code.',
    'first_message': 'The printer accepted the access code and sent nothing under this serial '
                     'number',
    'file_port': "The printer's file port refused the same login",
}


def nobody_listens():
    """An address on the loopback where nothing listens, for the reports `status` sends."""
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return f'http://127.0.0.1:{probe.getsockname()[1]}'


@pytest.fixture
def status(tmp_path, monkeypatch):
    """`status(printer, serial=, access_code=)`: the screen of `status` on settings that name
    the simulated printer, and its exit status."""
    def run(printer, *, serial=None, access_code=None, nothing_will_come=False):
        """`nothing_will_come`: the test has made the printer send no message, so the first
        message's wait can only run out; it is given no time and turns of a hundredth of a
        second, and the test then waits on the printer's own record, never on the clock."""
        if nothing_will_come:
            monkeypatch.setattr(connection_check, 'POLL_S', 0.01)
        monkeypatch.setattr(connector_main, 'run_check', functools.partial(
            connection_check.check,
            first_message_wait_s=0.0 if nothing_will_come else FIRST_MESSAGE_WAIT_S))
        cfg.save_config(cfg.ConnectorConfig(
            backend_url=nobody_listens(), connector_id='d3f8a61c09b27e450',
            printer_ip='127.0.0.1', printer_serial=serial or printer.serial,
            access_code=access_code or printer.access_code, printer_name='Shop H2S',
            printer_model='H2S', printer_mqtt_port=printer.mqtt_port,
            printer_ftps_port=printer.ftps_port), path=str(tmp_path / 'config.toml'))
        out = io.StringIO()
        code = connector_main.main(['status', '--home', str(tmp_path)], out=out,
                                   clock=FakeClock(), wall=lambda: 1764800000.0)
        return code, out.getvalue()
    return run


@pytest.fixture
def printer():
    started = []

    def start(scenario, **options):
        sim = SimulatedPrinter(scenario, access_code=ACCESS_CODE, **options).start()
        started.append(sim)
        return sim
    yield start
    for sim in started:
        sim.stop()


def failed_step(screen):
    """The step the screen's list marks failed."""
    failed = [line.split(None, 1)[1] for line in screen.splitlines()
              if line.startswith('  failed')]
    names = {text: name for name, text in connection_check.NAMES.items()}
    assert len(failed) == 1, screen
    return names[failed[0].strip()]


def test_every_step_passes_against_the_whole_print(printer, status):
    _code, screen = status(printer('whole_print'))
    assert 'all six steps of the connection check passed' in screen, screen
    assert '  failed' not in screen


@pytest.mark.parametrize('scenario', ['listen_status_only', 'listen_files_only'])
def test_one_port_not_listening_fails_the_ports(printer, status, scenario):
    _code, screen = status(printer(scenario))
    assert failed_step(screen) == 'ports'
    assert SENTENCES['ports'] in screen, screen


def test_a_handshake_that_fails_fails_the_secure_connection(printer, status):
    _code, screen = status(printer('tls_fail'))
    assert failed_step(screen) == 'tls'
    assert SENTENCES['tls'] in screen, screen


def test_a_wrong_access_code_fails_the_login(printer, status):
    sim = printer('whole_print')
    _code, screen = status(sim, access_code='99999999')
    assert failed_step(screen) == 'login'
    assert SENTENCES['login'] in screen, screen
    assert '99999999' not in screen and ACCESS_CODE not in screen


def test_a_wrong_serial_fails_the_serial_check_before_the_login(printer, status):
    """The serial check (certificate.py): the certificate names the printer's own serial
    number, so a serial number typed wrong stops the check at the secure connection, and the
    access code is never sent."""
    sim = printer('whole_print')
    _code, screen = status(sim, serial='0930SIM00000999', nothing_will_come=True)
    assert failed_step(screen) == 'tls'
    assert ('The device at that address is not the printer with that serial number: its '
            'serial number ends in 0001.') in screen, screen
    assert sim.logins == []


def test_the_printer_that_sends_nothing_under_its_serial_fails_the_first_message(
        printer, status):
    """A printer whose certificate names the serial typed but that sends nothing under it
    (its certificate's name and its topic disagree, which no printer is known to do)."""
    sim = printer('whole_print', certificate_serial='0930SIM00000999')
    _code, screen = status(sim, serial='0930SIM00000999', nothing_will_come=True)
    assert failed_step(screen) == 'first_message'
    assert SENTENCES['first_message'] in screen, screen
    assert sim.wait_for(lambda: sim.subscriptions)
    assert all('0930SIM00000999' in topic for topic in sim.subscriptions)


def test_a_printer_that_takes_the_login_and_sends_nothing_fails_the_first_message(
        printer, status):
    quiet = {**load_scenario('whole_print'), 'pushall': 'ignore'}
    sim = printer(quiet)
    _code, screen = status(sim, nothing_will_come=True)
    assert failed_step(screen) == 'first_message'
    assert SENTENCES['first_message'] in screen, screen
    assert sim.wait_for(lambda: sim.pushalls >= 1) and not sim.published


def test_a_file_port_that_refuses_the_login_fails_the_file_port(printer, status):
    _code, screen = status(printer('file_login_refused'))
    assert failed_step(screen) == 'file_port'
    assert SENTENCES['file_port'] in screen, screen
