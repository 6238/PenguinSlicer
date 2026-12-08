"""Fakes for a printer that cannot be connected to: the network as the probe and the search
see it (observe.Tools), on a fake clock that each look moves by what it would take."""

import errno
import os
import socket

from penguin_delivery_connector import certificate, observe

HERE = os.path.dirname(os.path.abspath(__file__))
CERTIFICATES = os.path.join(HERE, 'fixtures', 'certificates')
TOOL_OUTPUT = os.path.join(HERE, 'fixtures', 'tools')

#: The design's example values: the paired printer's serial number ends in 4F2A, another
#: printer's in 9C31.
SERIAL = '01P00A00004F2A'
OTHER_SERIAL = '01P00A00009C31'


def certificate_der(name):
    """The DER of a fixture certificate: `serial-4f2a` or `serial-9c31`, each signed by an
    issuer named "BBL CA" (made for the tests; no real printer's)."""
    with open(os.path.join(CERTIFICATES, f'{name}.der'), 'rb') as handle:
        return handle.read()


PAIRED_CERTIFICATE = certificate.read(certificate_der('serial-4f2a'))
OTHER_CERTIFICATE = certificate.read(certificate_der('serial-9c31'))


def tool_output(system, name):
    """Recorded output of one system's tool (tests/fixtures/tools/<system>/<name>.txt):
    written by hand from the tools' documentation, BELIEVED until a calibration run on that
    system replaces it with what the tool printed."""
    with open(os.path.join(TOOL_OUTPUT, system, f'{name}.txt'), encoding='utf-8') as handle:
        return handle.read()


def _error(outcome):
    if outcome == observe.REFUSED:
        return ConnectionRefusedError(errno.ECONNREFUSED, 'Connection refused')
    if outcome == observe.NO_ROUTE:
        return OSError(errno.EHOSTUNREACH, 'No route to host')
    return socket.timeout('timed out')


class _Closing:
    def close(self):
        pass


class FakeNetwork:
    """The network the connector's computer is on. `devices` maps an address to what is
    there: None (nothing), 'refuses' (every port refused), or a Certificate (a device whose
    status and file ports open and whose handshake sends it). `tool_output` maps a tool's
    first word (`ping`, `ip`, `arp`, ...) to the output it prints, or a callable of the argv.
    Each look moves `clock` by what it would take: a silent port its whole limit."""

    def __init__(self, clock, *, own='192.168.1.23', os_name='Linux', devices=None,
                 tool_output=None, system_opens=None):
        self.clock = clock
        self.own = own
        self.os_name = os_name
        self.devices = dict(devices or {})
        self.outputs = dict(tool_output or {})
        self.opens = system_opens
        self._batch = None
        #: Every look, in order: ('port', host, port), ('certificate', host, port),
        #: ('tool', argv), ('own', host).
        self.looks = []

    def tools(self):
        return observe.Tools(open_port=self.open_port, run=self.run,
                             own_address=self.own_address,
                             read_certificate=self.read_certificate,
                             system_opens=self.system_opens, clock=self.clock,
                             os_name=self.os_name, pool=self)

    # -- the search's batches: one at a time on the caller's thread, the clock moved once
    # by the batch's longest look, as looks made at once take ----------------------------

    def map(self, fn, items):
        self._batch = 0.0
        try:
            results = [fn(item) for item in items]
        finally:
            longest, self._batch = self._batch, None
        self.clock.advance(longest)
        return results

    def shutdown(self, wait=True):
        pass

    def _wait(self, seconds):
        if getattr(self, '_batch', None) is not None:
            self._batch = max(self._batch, seconds)
        else:
            self.clock.advance(seconds)

    def _outcome(self, host):
        there = self.devices.get(host)
        if there is None:
            return observe.SILENT
        if there == 'refuses':
            return observe.REFUSED
        if there == 'no_route':
            return observe.NO_ROUTE
        return observe.OPEN

    def open_port(self, host, port, timeout_s):
        self.looks.append(('port', host, port))
        outcome = self._outcome(host)
        if outcome == observe.SILENT:
            self.clock.advance(timeout_s)
            raise _error(outcome)
        self.clock.advance(0.002)
        if outcome != observe.OPEN:
            raise _error(outcome)
        return _Closing()

    def read_certificate(self, host, port, timeout_s):
        self.looks.append(('certificate', host, port))
        there = self.devices.get(host)
        if there is None:
            self._wait(timeout_s)
            raise socket.timeout('timed out')
        self._wait(0.01)
        if not isinstance(there, certificate.Certificate):
            raise _error(self._outcome(host))
        return there

    def run(self, argv, timeout_s):
        self.looks.append(('tool', tuple(argv)))
        output = self.outputs.get(argv[0])
        if callable(output):
            output = output(argv)
        if argv[0] == 'ping':
            self.clock.advance(0.003 if output and 'bytes from' in output or
                               output and 'TTL=' in output else 2.0)
        return output

    def own_address(self, host):
        self.looks.append(('own', host))
        return self.own

    def system_opens(self, host, port):
        return self.opens

    def logins(self):
        """Nothing in these tools logs in: the looks are ports, certificates and tools."""
        return [look for look in self.looks if look[0] not in ('port', 'certificate', 'tool',
                                                              'own')]


def nothing_read_tools(os_name='', *, clock=None):
    """Tools that read nothing and reach nothing: every connector test that does not test the
    probe gets these in place of the real ones (conftest.py)."""
    def unreachable(*_args, **_kwargs):
        raise OSError(errno.EHOSTUNREACH, 'No route to host (a test reaches no network)')

    return observe.Tools(open_port=unreachable, run=lambda argv, timeout_s: None,
                         own_address=lambda host: None, read_certificate=unreachable,
                         system_opens=lambda host, port: None,
                         clock=clock or (lambda: 0.0), os_name=os_name)


class FakeLink:
    """PrinterLink as the looking uses it: its address, the moves and the access codes."""

    def __init__(self, ip='192.168.1.40'):
        self.ip = ip
        self.name = None
        self.model = None
        self.moves = []
        self.access_codes = []

    def move_to(self, ip, found_by=None):
        self.moves.append((ip, found_by))
        self.ip = ip

    def use_access_code(self, code):
        self.access_codes.append(code)


class Notes:
    """A Telling's stand-in that keeps every screen line and every note."""

    def __init__(self, wall):
        self.wall = wall
        self.screen = []
        self.notes = []

    def say(self, text):
        self.screen.append(text)

    def note(self, kind, text, /, **fields):
        self.notes.append((kind, text, fields))

    def note_error(self, doing, error, **kwargs):
        raise error

    def events(self, kind):
        return [fields for k, _text, fields in self.notes if k == kind]


def make_looking(clock, *, network=None, home=None, link=None, config=None, saved=None,
                 settings=None, login=None, wall=None, listener=None):
    """A Looking on the fake clock and network, its work done at once on the caller's
    thread."""
    from penguin_delivery_connector import config as config_module
    from penguin_delivery_connector import last_connection, looking, outage

    wall = wall or (lambda: 1_765_065_000.0 + clock())
    network = network or FakeNetwork(clock)
    config = config or config_module.ConnectorConfig(
        printer_ip='192.168.1.40', printer_serial=SERIAL, access_code='OLDCODE1',
        connector_id='d3f8a61c09b27e450')
    last_path = last_connection.path_in(home) if home else None
    watch = outage.Outage(clock=clock, wall=wall,
                          settings=settings or outage.OutageSettings(),
                          last_file=last_connection.load(last_path) if last_path else None)
    saved = saved if saved is not None else []
    notes = Notes(wall)
    found = looking.Looking(
        config, link or FakeLink(config.printer_ip), notes, tools=network.tools(),
        outage=watch, clock=clock, wall=wall, save_settings=lambda c: saved.append(
            (c.printer_ip, c.access_code)), last_path=last_path,
        connector_id=config.connector_id, os_name=network.os_name, login=login,
        listener=listener)
    return found, notes


class NoListener:
    """An announcement's listener that never binds a port."""

    def __init__(self, *args, **kwargs):
        self.started = 0

    def start(self, heard):
        self.started += 1

    def stop(self):
        pass
