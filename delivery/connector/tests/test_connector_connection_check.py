"""The connection check: the six steps by which the connector finds the first thing that
keeps it from the printer, and says that one thing (connection_check.py).

Every network piece is a fake the test orders: each answers as the test says and moves the
fake clock by what it took, so no test opens a socket or waits."""
import errno
import re
import ssl

import pytest

from penguin_delivery_connector import commands as commands_module
from penguin_delivery_connector import connection_check as cc
from penguin_delivery_connector.system_check import Finding

from connector_fakes import FakeClock

HOST, SERIAL, ACCESS_CODE = '192.168.1.40', '0930SIM00000001', '12345678'
COMMANDS = commands_module.Commands('connector.py', 'darwin', executable=True)
IN_THE_WAY = Finding('macos', 'macOS is keeping the printer connector from reaching the '
                              'printer; allow it under Local Network.')


class Socket:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class Session:
    def __init__(self, net):
        self.net = net
        self.closed = False

    def first_message(self, serial, wait_s):
        self.net.calls.append(('first_message', serial, wait_s))
        self.net.clock.advance(self.net.took.get('first_message', 0.05))
        if 'first_message' in self.net.fail:
            raise self.net.fail['first_message']
        return self.net.message

    def close(self):
        self.closed = True


class Network:
    """The printer as the check meets it. `fail` maps a piece ('mqtt_port', 'ftps_port',
    'tls', 'login', 'ftps') to what it raises; `message` is whether the printer sends a
    message under the serial; `finding` is what the system's question answers."""

    def __init__(self, clock, *, fail=None, message=True, finding=None, took=None):
        self.clock = clock
        self.fail = fail or {}
        self.message = message
        self.finding = finding
        self.took = took or {}
        self.calls = []
        self.sockets = []
        self.sessions = []

    def _maybe(self, piece):
        self.clock.advance(self.took.get(piece, 0.01))
        if piece in self.fail:
            raise self.fail[piece]

    def connect(self, host, port, timeout_s):
        self.calls.append(('connect', host, port, timeout_s))
        self._maybe('mqtt_port' if port == 8883 else 'ftps_port')
        sock = Socket()
        self.sockets.append(sock)
        return sock

    def system(self, failure, host, port):
        self.calls.append(('system', type(failure).__name__, host, port))
        return self.finding

    def tls(self, host, port, timeout_s):
        self.calls.append(('tls', host, port))
        self._maybe('tls')
        return 'TLSv1.3'

    def mqtt(self, host, port, access_code, timeout_s):
        self.calls.append(('mqtt', host, port, access_code))
        self._maybe('login')
        session = Session(self)
        self.sessions.append(session)
        return session

    def ftps(self, host, port, access_code, timeout_s):
        self.calls.append(('ftps', host, port, access_code))
        self._maybe('ftps')

    def check(self, ports=None):
        return cc.check(HOST, SERIAL, ACCESS_CODE, ports, connect=self.connect, tls=self.tls,
                        mqtt=self.mqtt, ftps=self.ftps, system=self.system,
                        clock=self.clock, first_message_wait_s=7.0)


def outcomes(steps):
    return [(s.name, s.outcome) for s in steps]


@pytest.fixture
def clock():
    return FakeClock()


NO_ROUTE = OSError(errno.EHOSTUNREACH, 'No route to host')
REFUSED = ConnectionRefusedError(errno.ECONNREFUSED, 'Connection refused')


# -- all six --------------------------------------------------------------------------------

def test_all_six_ok(clock):
    net = Network(clock, took={'tls': 0.25, 'login': 0.3, 'first_message': 0.4, 'ftps': 0.5})
    steps = net.check()
    assert outcomes(steps) == [(name, 'ok') for name in cc.STEPS]
    assert cc.STEPS == ('ports', 'system', 'tls', 'login', 'first_message', 'file_port')
    assert [s.took_ms for s in steps][2:] == [250, 300, 400, 500]
    assert cc.the_failure(steps) is None
    # Both ports opened, each with its 5 s limit, and closed; the system never asked.
    assert [c for c in net.calls if c[0] == 'connect'] == [
        ('connect', HOST, 8883, cc.PORT_LIMIT_S), ('connect', HOST, 990, cc.PORT_LIMIT_S)]
    assert cc.PORT_LIMIT_S == 5.0
    assert all(sock.closed for sock in net.sockets)
    assert not [c for c in net.calls if c[0] == 'system']
    assert ('first_message', SERIAL, 7.0) in net.calls
    assert all(session.closed for session in net.sessions)


def test_the_simulated_printers_ports_are_the_ones_checked(clock):
    net = Network(clock)
    net.check(ports={'mqtt': 18883, 'ftps': 10990})
    assert [c[2] for c in net.calls if c[0] in ('connect', 'tls', 'mqtt', 'ftps')] == [
        18883, 10990, 18883, 18883, 10990]


# -- each step failing first ----------------------------------------------------------------

def test_the_ports_failing_first(clock):
    net = Network(clock, fail={'ftps_port': REFUSED})
    steps = net.check()
    assert outcomes(steps) == [('ports', 'failed'), ('system', 'ok'), ('tls', 'not_reached'),
                               ('login', 'not_reached'), ('first_message', 'not_reached'),
                               ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert failure.name == 'ports' and failure.reason == 'refused'
    assert ('system', 'ConnectionRefusedError', HOST, 990) in net.calls
    code, sentence = cc.sentence(failure, failure.finding, COMMANDS)
    assert code == 'delivery.check_unreachable'
    assert 'cannot reach the printer at that address' in sentence


def test_the_system_failing_first(clock):
    net = Network(clock, fail={'mqtt_port': NO_ROUTE}, finding=IN_THE_WAY)
    steps = net.check()
    assert outcomes(steps) == [('ports', 'failed'), ('system', 'failed'),
                               ('tls', 'not_reached'), ('login', 'not_reached'),
                               ('first_message', 'not_reached'), ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert failure.name == 'system' and failure.reason == 'in_the_way'
    assert failure.finding == IN_THE_WAY
    code, sentence = cc.sentence(failure, failure.finding, COMMANDS)
    assert (code, sentence) == ('delivery.check_system_in_the_way', IN_THE_WAY.sentence)


def test_the_secure_connection_failing_first(clock):
    net = Network(clock, fail={'tls': ssl.SSLError(1, '[SSL: TLSV1_ALERT_PROTOCOL_VERSION] '
                                                      'tlsv1 alert protocol version')})
    steps = net.check()
    assert outcomes(steps) == [('ports', 'ok'), ('system', 'ok'), ('tls', 'failed'),
                               ('login', 'not_reached'), ('first_message', 'not_reached'),
                               ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert failure.reason == 'tls'
    code, sentence = cc.sentence(failure, None, COMMANDS)
    assert code == 'delivery.check_secure_connection'
    assert 'secure connection' in sentence and 'TLSV1_ALERT_PROTOCOL_VERSION' in sentence


def test_the_login_failing_first(clock):
    net = Network(clock, fail={'login': cc.LoginRefused('not authorised')})
    steps = net.check()
    assert outcomes(steps)[3:] == [('login', 'failed'), ('first_message', 'not_reached'),
                                   ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert failure.reason == 'access_code'
    code, sentence = cc.sentence(failure, None, COMMANDS)
    assert code == 'delivery.check_access_code'
    assert 'refused the access code' in sentence
    # `pair` asks for no access code: the sentence sends the reader to where it is changed, the
    # printer's screen in PenguinSlicer's configuration area, with Change.
    assert 'pair' not in sentence
    assert "printer's touchscreen" in sentence
    assert "the printer's screen in the configuration area" in sentence and 'Change' in sentence


def test_the_login_timing_out_is_the_logins_failure_with_its_reason(clock):
    net = Network(clock, fail={'login': TimeoutError('the printer did not answer the login')})
    failure = cc.the_failure(net.check())
    assert (failure.name, failure.reason) == ('login', 'timeout')
    code, sentence = cc.sentence(failure, None, COMMANDS)
    # Nothing says the access code was wrong: the printer never answered the login.
    assert code == 'delivery.check_access_code'
    assert 'refused the access code' not in sentence
    assert 'did not complete the login' in sentence
    assert 'the printer did not answer the login' in sentence
    # `pair` asks nothing and runs no check: the sentence sends the reader to `status`, which
    # runs the connection check again.
    assert 'pair' not in sentence
    assert '`./connector.py status`' in sentence


def test_a_login_the_printer_turned_down_for_another_cause_is_not_the_access_code():
    """Only the refused-login codes of the printer's table (printer.ACCESS_REFUSED) blame
    the access code; any other failed answer to the login is the login failing."""
    from paho.mqtt.packettypes import PacketTypes
    from paho.mqtt.reasoncodes import ReasonCode
    for name in ('Bad user name or password', 'Not authorized'):
        assert isinstance(cc.login_failure(ReasonCode(PacketTypes.CONNACK, name)),
                          cc.LoginRefused), name
    for name in ('Server unavailable', 'Unsupported protocol version',
                 'Client identifier not valid', 'Unspecified error'):
        error = cc.login_failure(ReasonCode(PacketTypes.CONNACK, name))
        assert not isinstance(error, cc.LoginRefused), name
        assert isinstance(error, OSError) and name in str(error)
        net = Network(FakeClock(), fail={'login': error})
        failure = cc.the_failure(net.check())
        assert (failure.name, failure.reason) == ('login', 'other')
        assert 'refused the access code' not in cc.sentence(failure, None, COMMANDS)[1]


def test_an_address_that_cannot_be_a_name_is_the_ports_failure_not_a_traceback(clock):
    """`192.168.1..5`: the system's name lookup refuses it with a UnicodeError, a
    ValueError and not an OSError. It is the ports' failure, the address being wrong, and
    the system is not asked: nothing on this computer is in the way of a mistyped name."""
    error = UnicodeError("encoding with 'idna' codec failed (UnicodeError: label empty or "
                         "too long)")
    net = Network(clock, fail={'mqtt_port': error}, finding=IN_THE_WAY)
    steps = net.check()
    assert outcomes(steps) == [('ports', 'failed')] + [
        (name, 'not_reached') for name in cc.STEPS[1:]]
    failure = cc.the_failure(steps)
    assert (failure.name, failure.reason) == ('ports', 'name')
    assert not [c for c in net.calls if c[0] == 'system']
    code, sentence = cc.sentence(failure, failure.finding, COMMANDS)
    assert code == 'delivery.check_unreachable'
    assert 'the address is wrong' in sentence and 'label empty' in sentence


def test_an_address_the_real_name_lookup_refuses_is_the_ports_failure(clock):
    """The real piece that opens a port, on an address the system refuses before any packet
    is sent."""
    steps = cc.check('192.168.1..5', None, None, None, system=lambda *a: None, clock=clock,
                     reach_only=True)
    failure = cc.the_failure(steps)
    assert (failure.name, failure.reason) == ('ports', 'name')


def test_a_serial_the_printer_library_refuses_is_the_first_messages_failure(clock):
    """A serial holding `#` or `+`: the printer library refuses the subscription with a
    ValueError."""
    net = Network(clock, fail={'first_message': ValueError('Invalid subscription filter.')})
    steps = net.check()
    assert outcomes(steps)[3:] == [('login', 'ok'), ('first_message', 'failed'),
                                   ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert (failure.reason, failure.detail) == ('other', 'Invalid subscription filter.')
    assert all(session.closed for session in net.sessions)
    code, sentence = cc.sentence(failure, None, COMMANDS)
    assert code == 'delivery.check_no_message' and 'check the serial number' in sentence


def test_the_first_message_failing_first(clock):
    net = Network(clock, message=False)
    steps = net.check()
    assert outcomes(steps)[3:] == [('login', 'ok'), ('first_message', 'failed'),
                                   ('file_port', 'not_reached')]
    failure = cc.the_failure(steps)
    assert failure.reason == 'silent'
    code, sentence = cc.sentence(failure, None, COMMANDS)
    assert code == 'delivery.check_no_message'
    assert 'accepted the access code and sent nothing under this serial number' in sentence
    assert all(session.closed for session in net.sessions)


def test_the_file_port_failing_first(clock):
    net = Network(clock, fail={'ftps': cc.LoginRefused('530 Login incorrect.')})
    steps = net.check()
    assert outcomes(steps) == [(name, 'ok') for name in cc.STEPS[:-1]] + [('file_port',
                                                                           'failed')]
    failure = cc.the_failure(steps)
    assert failure.reason == 'access_code'
    code, sentence = cc.sentence(failure, None, COMMANDS)
    assert code == 'delivery.check_file_port'
    assert "file port refused the same login" in sentence
    assert 'a send would fail at the upload' in sentence


# -- the system's evidence, and the network's -------------------------------------------------

def test_a_failure_to_reach_with_something_in_the_way_says_the_systems_sentence_not_the_networks(
        clock):
    net = Network(clock, fail={'mqtt_port': NO_ROUTE}, finding=IN_THE_WAY)
    failure = cc.the_failure(net.check())
    code, sentence = cc.sentence(failure, failure.finding, COMMANDS)
    assert code == 'delivery.check_system_in_the_way'
    assert 'cannot reach the printer' not in sentence
    assert 'another network' not in sentence and 'other than' not in sentence


def test_a_timeout_never_blames_the_system(clock):
    """A computer on another network through a tunnel (the Tailscale case) times out; the
    system is asked, finds nothing, and the sentence is the one about reaching the printer."""
    net = Network(clock, fail={'mqtt_port': TimeoutError('timed out')}, finding=None)
    steps = net.check()
    failure = cc.the_failure(steps)
    assert (failure.name, failure.reason) == ('ports', 'timeout')
    assert [s for s in steps if s.name == 'system'][0].outcome == 'ok'
    code, _sentence = cc.sentence(failure, failure.finding, COMMANDS)
    assert code == 'delivery.check_unreachable'


def test_the_system_is_asked_only_when_the_ports_failed(clock):
    net = Network(clock, fail={'tls': ssl.SSLError('bad')}, finding=IN_THE_WAY)
    steps = net.check()
    assert not [c for c in net.calls if c[0] == 'system']
    assert cc.the_failure(steps).name == 'tls'


def test_reach_only_stops_after_the_system_before_anything_needs_the_serial(clock):
    net = Network(clock)
    steps = cc.check(HOST, None, None, None, connect=net.connect, tls=net.tls, mqtt=net.mqtt,
                     ftps=net.ftps, system=net.system, clock=clock, reach_only=True)
    assert outcomes(steps) == [('ports', 'ok'), ('system', 'ok')] + [
        (name, 'not_reached') for name in cc.STEPS[2:]]
    assert [c[0] for c in net.calls] == ['connect', 'connect']
    net = Network(clock, fail={'mqtt_port': NO_ROUTE}, finding=IN_THE_WAY)
    steps = cc.check(HOST, None, None, None, connect=net.connect, tls=net.tls, mqtt=net.mqtt,
                     ftps=net.ftps, system=net.system, clock=clock, reach_only=True)
    assert cc.the_failure(steps).name == 'system'


# -- the words ------------------------------------------------------------------------------

#: The words of each step's row in the design's table that its sentence must hold.
ROW_WORDS = {
    'ports': ['cannot reach the printer at that address', 'the printer is off',
              'the address is wrong or has changed'],
    'tls': ['secure connection to the printer failed'],
    'login': ['refused the access code'],
    'first_message': ['accepted the access code and sent nothing under this serial number',
                      'check the serial number', 'LAN-only mode with Developer Mode on'],
    'file_port': ["file port refused the same login", 'a send would fail at the upload'],
}

KIND_OF_NETWORK = re.compile(r'\b(?!(?:its|the|a)\b)\w+ network\b', re.IGNORECASE)


def failed(name, reason='other', detail='why'):
    return cc.Step(name, 'failed', reason, 10, detail=detail)


def test_no_steps_failure_is_reported_under_anothers_words():
    said = {}
    for name in cc.STEPS:
        finding = IN_THE_WAY if name == 'system' else None
        # The login's row is the access code refused; a login that failed otherwise has
        # its own sentence (test_the_login_timing_out_is_the_logins_failure_with_its_reason).
        reason = 'access_code' if name == 'login' else 'other'
        said[name] = cc.sentence(failed(name, reason), finding, COMMANDS)
    codes = [code for code, _ in said.values()]
    sentences = [sentence for _, sentence in said.values()]
    assert len(set(codes)) == 6 and len(set(sentences)) == 6
    assert codes == ['delivery.check_unreachable', 'delivery.check_system_in_the_way',
                     'delivery.check_secure_connection', 'delivery.check_access_code',
                     'delivery.check_no_message', 'delivery.check_file_port']
    for name, words in ROW_WORDS.items():
        for word in words:
            assert word in said[name][1], (name, word)
            for other in cc.STEPS:
                if other != name and other != 'system':
                    assert word not in said[other][1], (other, word)
    assert [s for s in sentences if KIND_OF_NETWORK.search(s.replace('Local Network', ''))] \
        == []


def test_a_sentence_is_only_for_a_failed_step():
    with pytest.raises(ValueError):
        cc.sentence(cc.Step('tls', 'ok', None, 3), None, COMMANDS)


def test_a_sentence_never_holds_the_access_code():
    step = failed('tls', detail=f'handshake with {ACCESS_CODE}')
    _code, sentence = cc.sentence(step, None, COMMANDS)
    assert 'handshake' in sentence
    steps = Network(FakeClock(), fail={'login': cc.LoginRefused(f'refused {ACCESS_CODE}')}).check()
    assert all(ACCESS_CODE not in (s.detail or '') for s in steps)
