"""The serial check (certificate.py): the serial number in the certificate read before any
byte after the handshake, on the printer library's status port and file port, so that the
access code never reaches a device with another serial number. The library's real MQTT
client and file-port client run here, over a fake socket that records every byte sent."""

import ftplib
import socket

import bambulabs_api
import pytest

from outage_fakes import OTHER_SERIAL, SERIAL, certificate_der
from penguin_delivery_connector import certificate
from penguin_delivery_connector.printer import PrinterLink

ACCESS_CODE = 'k3Yd81qP'          # made up for the test


class FakeSecureSocket:
    """A socket after its handshake: the certificate the device sent, every byte written."""

    def __init__(self, der):
        self.der = der
        self.sent = bytearray()
        self.closed = False
        self.handshakes = 0

    def do_handshake(self):
        self.handshakes += 1

    def getpeercert(self, binary_form=False):
        return self.der if binary_form else {}

    def send(self, data):
        if self.closed:
            raise OSError('closed')
        self.sent.extend(data)
        return len(data)

    sendall = send

    def recv(self, size):
        raise BlockingIOError()

    def setblocking(self, flag):
        pass

    def settimeout(self, timeout):
        pass

    def fileno(self):
        return -1

    def pending(self):
        return 0

    def close(self):
        self.closed = True


class FakeInner:
    """The context the check stands in front of: wraps any socket as FakeSecureSocket."""

    check_hostname = False

    def __init__(self, der):
        self.der = der
        self.wrapped = []

    def wrap_socket(self, sock, *args, **kwargs):
        secure = FakeSecureSocket(self.der)
        self.wrapped.append(secure)
        return secure


def link_with_library(der):
    """A PrinterLink over the real printer library, its two contexts' inner one a fake that
    hands the certificate `der`."""
    link = PrinterLink('192.168.1.40', SERIAL, ACCESS_CODE,
                       printer_factory=bambulabs_api.Printer)
    checks = []
    link.on_certificate = lambda port, found: checks.append(('passed', port, found))
    link.on_other_serial = lambda port, error: checks.append(('failed', port, error))
    printer = link._make()
    inner = FakeInner(der)
    paho = printer.mqtt_client._client
    assert isinstance(paho._ssl_context, certificate.CheckedContext)
    assert isinstance(printer.ftp_client.ftps.context, certificate.CheckedContext)
    object.__setattr__(paho._ssl_context, '_inner', inner)
    object.__setattr__(printer.ftp_client.ftps.context, '_inner', inner)
    return link, printer, inner, checks


def test_the_certificates_common_name_issuer_and_key_are_read():
    found = certificate.read(certificate_der('serial-4f2a'))
    assert found == certificate.Certificate(common_name=SERIAL, issuer='BBL CA',
                                            key_digest='f318048e4c98f94b', version=1,
                                            key_type='RSA 2048')
    assert found.serial_end == '4F2A'
    assert certificate.read(certificate_der('serial-9c31')).serial_end == '9C31'
    for broken in (b'', b'\x30\x03\x02\x01', certificate_der('serial-4f2a')[:200], b'\x04\x00'):
        with pytest.raises(certificate.Unreadable):
            certificate.read(broken)


def test_the_check_demands_the_serial_number_and_nothing_more():
    found = certificate.read(certificate_der('serial-4f2a'))
    assert certificate.same_serial(found, SERIAL)
    assert certificate.same_serial(found, f' {SERIAL.lower()} ')
    assert not certificate.same_serial(found, OTHER_SERIAL)
    assert not certificate.same_serial(found, '')
    assert not certificate.same_serial(None, SERIAL)


def _connect_mqtt(printer, monkeypatch):
    paho = printer.mqtt_client._client
    # The library's own setting: its callbacks' exceptions are swallowed. The check is not a
    # callback, so this cannot skip it.
    paho.suppress_exceptions = True
    monkeypatch.setattr(paho, '_create_socket_connection', lambda: object())
    paho.connect('192.168.1.40', 8883)
    return paho


def test_no_access_code_before_the_serial_check_on_the_status_port(monkeypatch):
    link, printer, inner, checks = link_with_library(certificate_der('serial-9c31'))
    with pytest.raises(certificate.OtherSerial) as raised:
        _connect_mqtt(printer, monkeypatch)
    assert raised.value.serial_end == '9C31'
    [secure] = inner.wrapped
    assert secure.sent == b'' and ACCESS_CODE.encode() not in secure.sent
    assert [(kind, port) for kind, port, _ in checks] == [('failed', 'status')]
    # The paired printer: the login goes, with the access code, after the check passed.
    link, printer, inner, checks = link_with_library(certificate_der('serial-4f2a'))
    _connect_mqtt(printer, monkeypatch)
    [secure] = inner.wrapped
    assert ACCESS_CODE.encode() in secure.sent
    assert [(kind, port) for kind, port, _ in checks] == [('passed', 'status')]
    assert checks[0][2].issuer == 'BBL CA'


def test_no_access_code_before_the_serial_check_on_the_file_port(monkeypatch):
    link, printer, inner, checks = link_with_library(certificate_der('serial-9c31'))
    monkeypatch.setattr(ftplib.socket, 'create_connection',
                        lambda *args, **kwargs: object())
    with pytest.raises(certificate.OtherSerial):
        printer.ftp_client.list_directory()
    [secure] = inner.wrapped
    assert secure.closed and secure.sent == b''
    assert [(kind, port) for kind, port, _ in checks] == [('failed', 'file')]


def test_a_failing_check_closes_the_socket_before_the_login(monkeypatch):
    link, printer, inner, _checks = link_with_library(certificate_der('serial-9c31'))
    with pytest.raises(certificate.OtherSerial):
        _connect_mqtt(printer, monkeypatch)
    [secure] = inner.wrapped
    assert secure.handshakes >= 1 and secure.closed and secure.sent == b''
    # A certificate that cannot be read is no paired printer either.
    link, printer, inner, _checks = link_with_library(b'not a certificate')
    with pytest.raises(certificate.OtherSerial) as raised:
        _connect_mqtt(printer, monkeypatch)
    assert raised.value.serial_end is None and inner.wrapped[0].closed


def test_the_checked_context_is_the_inner_one_for_everything_else():
    inner = FakeInner(certificate_der('serial-4f2a'))
    checked = certificate.CheckedContext(inner, SERIAL, 'status')
    assert checked.check_hostname is False
    checked.check_hostname = True
    assert inner.check_hostname is True
    # A hook that raises never breaks the connection.
    checked.on_certificate = lambda port, found: 1 / 0
    assert checked.wrap_socket(socket.socket).closed is False


def test_the_check_reads_the_serial_number_afresh_at_each_connection():
    serial = {'now': OTHER_SERIAL}
    checked = certificate.CheckedContext(FakeInner(certificate_der('serial-4f2a')),
                                         lambda: serial['now'], 'status')
    with pytest.raises(certificate.OtherSerial):
        checked.wrap_socket(None)
    serial['now'] = SERIAL
    checked.wrap_socket(None)
