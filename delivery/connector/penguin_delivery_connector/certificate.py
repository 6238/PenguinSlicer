"""The serial check: the serial number in a device's certificate against the paired printer's
(README-details.md, "The serial check").

The printer's certificate holds its serial number as the certificate's common name (seen
once, at the first setup at the H2S; believed for every printer). Neither the connector nor
the printer library verifies the certificate, so Python gives it only in its binary (DER)
form: `read` is a small reader of that form, standard library only, which takes out the
subject's and the issuer's common names and the public key.

`CheckedContext` stands in front of an SSL context: every socket it wraps has finished its
handshake and passed the serial check before it is handed back, so no byte after the
handshake (the login, the access code) reaches a device that is not the paired printer. A
failed check closes the socket and raises `OtherSerial`, an `ssl.SSLError`, inside the
caller's own connect: the printer library's MQTT client and its file-port client both
connect inside a `try` that turns an `OSError` into a failed attempt, and neither calls
anything of ours in between that could swallow it. That is why the check is in the wrap and
not in paho's socket-open callback, whose exceptions the connector has paho swallow.

The check demands the serial number and nothing more, so it can never refuse a real
printer. The issuer and a digest of the key are read and logged at each working connection
(`printer_certificate`), so that a stricter check can be designed from the record.
"""

import hashlib
import ssl
from dataclasses import dataclass

#: The object identifier of a name's common name (2.5.4.3), as DER encodes it.
_COMMON_NAME = bytes.fromhex('550403')
#: The string types a common name may be written in.
_STRINGS = {0x0c: 'utf-8', 0x13: 'ascii', 0x16: 'ascii', 0x14: 'latin-1', 0x1e: 'utf-16-be',
            0x1c: 'utf-32-be'}
#: A public key's algorithm by its object identifier, and an EC key's named curve.
_KEY_ALGORITHMS = {bytes.fromhex('2a864886f70d010101'): 'RSA',
                   bytes.fromhex('2a864886f70d01010a'): 'RSA-PSS',
                   bytes.fromhex('2a8648ce3d0201'): 'EC', bytes.fromhex('2b6570'): 'Ed25519'}
_CURVES = {bytes.fromhex('2a8648ce3d030107'): 'P-256', bytes.fromhex('2b81040022'): 'P-384',
           bytes.fromhex('2b81040023'): 'P-521'}
#: The most characters of the issuer's name kept.
MAX_ISSUER_CHARS = 120


#: The shortest value looked for as a serial number in the issuer's name: a serial number is
#: longer, and a shorter value would match ordinary words.
SHORTEST_SERIAL = 5


def reduced_issuer(issuer, serials):
    """The issuer's name as the connector may tell it: every place it holds one of `serials`
    (the printer's configured serial number, the certificate's own common name), in any case,
    replaced by `<serial ending XXXX>`, the serial number's last four characters; and whether
    anything was replaced. A printer's whole serial number never leaves the connector (a
    self-signed certificate, as the simulated printer's, names it as its issuer)."""
    text, reduced = issuer or '', False
    for serial in sorted({str(s).strip() for s in serials if s and len(str(s).strip()) >= SHORTEST_SERIAL},
                         key=len, reverse=True):
        lowered, needle = text.lower(), serial.lower()
        at = lowered.find(needle)
        while at >= 0:
            shown = f'<serial ending {serial[-4:].upper()}>'
            text = text[:at] + shown + text[at + len(serial):]
            reduced = True
            lowered = text.lower()
            at = lowered.find(needle, at + len(shown))
    return text, reduced


class Unreadable(ValueError):
    """Bytes that are not a certificate this reader understands."""


@dataclass(frozen=True)
class Certificate:
    """What the serial check reads of a certificate: the subject's common name (the serial
    number), the issuer's common name, and the first 16 hexadecimal digits of the SHA-256 of
    the public key in its DER form; and its form, for `printer_tls`: its X.509 version (1 to
    3) and its key's type (`RSA 2048`, `EC P-256`), 'other' for one not known here."""
    common_name: str
    issuer: str
    key_digest: str
    version: int = 0
    key_type: str = 'other'

    @property
    def serial_end(self):
        return self.common_name[-4:]


def _element(data, offset):
    """(tag, start of the content, end of the content) of the DER element at `offset`."""
    if offset + 2 > len(data):
        raise Unreadable('the certificate ends inside an element')
    tag = data[offset]
    length = data[offset + 1]
    start = offset + 2
    if length & 0x80:
        count = length & 0x7f
        if count == 0 or count > 4 or start + count > len(data):
            raise Unreadable('an element has a length this reader does not take')
        length = int.from_bytes(data[start:start + count], 'big')
        start += count
    end = start + length
    if end > len(data):
        raise Unreadable('an element runs past the end of the certificate')
    return tag, start, end


def _children(data, start, end):
    """The (tag, start, end, whole start) of each element between `start` and `end`."""
    found = []
    offset = start
    while offset < end:
        tag, child_start, child_end = _element(data, offset)
        found.append((tag, child_start, child_end, offset))
        offset = child_end
    return found


def _common_name(data, start, end):
    """The first common name in a Name (a SEQUENCE of SETs of SEQUENCEs of an object
    identifier and a value), or ''."""
    for _tag, set_start, set_end, _ in _children(data, start, end):
        for _tag2, pair_start, pair_end, _ in _children(data, set_start, set_end):
            parts = _children(data, pair_start, pair_end)
            if len(parts) < 2 or parts[0][0] != 0x06:
                continue
            if data[parts[0][1]:parts[0][2]] != _COMMON_NAME:
                continue
            tag, value_start, value_end, _ = parts[1]
            encoding = _STRINGS.get(tag)
            if encoding is None:
                continue
            return data[value_start:value_end].decode(encoding, 'replace')
    return ''


def _key_type(data, start, end):
    """The type of the public key in a SubjectPublicKeyInfo: `RSA 2048`, `EC P-256`,
    `Ed25519`, or 'other'. Never raises: the check does not depend on it."""
    try:
        algorithm, key = _children(data, start, end)[:2]
        named = _children(data, algorithm[1], algorithm[2])
        kind = _KEY_ALGORITHMS.get(data[named[0][1]:named[0][2]], 'other')
        if kind == 'EC':
            curve = _CURVES.get(data[named[1][1]:named[1][2]], 'other') if len(named) > 1 else 'other'
            return f'EC {curve}'
        if kind.startswith('RSA'):
            # A BIT STRING (its first byte the unused bits) of a SEQUENCE: modulus, exponent.
            whole = _children(data, key[1] + 1, key[2])[0]
            modulus = _children(data, whole[1], whole[2])[0]
            return f"{kind} {int.from_bytes(data[modulus[1]:modulus[2]], 'big').bit_length()}"
        return kind
    except (ValueError, IndexError):
        return 'other'


def read(der):
    """The Certificate in `der`, the binary form `getpeercert(binary_form=True)` gives.
    Raises Unreadable for anything else."""
    data = bytes(der or b'')
    tag, start, end = _element(data, 0)
    if tag != 0x30:
        raise Unreadable('a certificate is a SEQUENCE')
    tbs_tag, tbs_start, tbs_end = _element(data, start)
    if tbs_tag != 0x30:
        raise Unreadable('the signed part of a certificate is a SEQUENCE')
    parts = _children(data, tbs_start, tbs_end)
    version = 1                                  # a certificate that names none is version 1
    if parts and parts[0][0] == 0xa0:            # the explicit version, when it is there
        version = int.from_bytes(data[parts[0][1] + 2:parts[0][2]][:4], 'big') + 1
        parts = parts[1:]
    # serialNumber, signature, issuer, validity, subject, subjectPublicKeyInfo
    if len(parts) < 6 or any(parts[i][0] != 0x30 for i in (1, 2, 3, 4, 5)):
        raise Unreadable('the signed part of a certificate lacks its six first fields')
    issuer, subject, key = parts[2], parts[4], parts[5]
    key_der = data[key[3]:key[2]]
    return Certificate(common_name=_common_name(data, subject[1], subject[2]).strip(),
                       issuer=_common_name(data, issuer[1], issuer[2]).strip()[:MAX_ISSUER_CHARS],
                       key_digest=hashlib.sha256(key_der).hexdigest()[:16],
                       version=version, key_type=_key_type(data, key[1], key[2]))


def same_serial(certificate, serial):
    """Does this certificate name the paired printer? Its common name is the serial number,
    compared without case and spaces around it."""
    return (certificate is not None and bool(serial)
            and certificate.common_name.strip().upper() == str(serial).strip().upper())


class OtherSerial(ssl.SSLError):
    """The device at the address completed the secure connection with a certificate that
    does not name the paired printer: nothing more is sent to it. `certificate` is what was
    read, None when it could not be read."""

    def __init__(self, certificate, expected):
        self.certificate = certificate
        named = (f'ending in {certificate.serial_end}' if certificate is not None
                 and certificate.common_name else 'that could not be read')
        super().__init__(f"the device's certificate names another serial number, {named}, "
                         f"not the paired printer's")
        self.expected = expected

    @property
    def serial_end(self):
        if self.certificate is None or not self.certificate.common_name:
            return None
        return self.certificate.serial_end


class CheckedContext:
    """An SSL context that hands back only sockets whose peer passed the serial check.

    `inner` is the context that does the work (the printer's certificate is not verified, as
    the printer library does not verify it); `serial` is the paired printer's serial number,
    read afresh at each wrap (`serial()` when it is a callable), so a change of printer needs
    no new context; `port` is `status` or `file`, as `printer_certificate` names it.
    `on_certificate(port, certificate)` hears each check that passed, `on_other(port,
    error)` each that failed, and `on_secure(port, form)` the form of each connection whose
    check passed (`secure_form`); none may raise into the connection (they are called inside
    a `try`).

    Everything else is the inner context's (`check_hostname`, `verify_mode`, ...), so a
    library that reads or sets them sees what it expects."""

    def __init__(self, inner, serial, port, *, on_certificate=None, on_other=None,
                 on_secure=None):
        object.__setattr__(self, '_inner', inner)
        object.__setattr__(self, '_serial', serial)
        object.__setattr__(self, 'port', port)
        object.__setattr__(self, 'on_certificate', on_certificate)
        object.__setattr__(self, 'on_other', on_other)
        object.__setattr__(self, 'on_secure', on_secure)

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def __setattr__(self, name, value):
        if name in ('on_certificate', 'on_other', 'on_secure'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._inner, name, value)

    def expected(self):
        return self._serial() if callable(self._serial) else self._serial

    def wrap_socket(self, sock, *args, **kwargs):
        """Wrap and finish the handshake now, whatever the caller asked; then the check. A
        socket whose handshake completed once does it again at no cost, so a caller that
        asked for `do_handshake_on_connect=False` and calls `do_handshake()` itself is
        served the same."""
        kwargs['do_handshake_on_connect'] = False
        secure = self._inner.wrap_socket(sock, *args, **kwargs)
        try:
            secure.do_handshake()
            self.check(secure)
        except BaseException:
            _close(secure)
            raise
        return secure

    def check(self, secure):
        """Raise OtherSerial, before anything is sent, when the peer is not the paired
        printer."""
        expected = self.expected()
        try:
            certificate = read(secure.getpeercert(binary_form=True))
        except (Unreadable, ValueError, OSError):
            certificate = None
        if same_serial(certificate, expected):
            self._tell(self.on_certificate, certificate)
            self._tell(self.on_secure, secure_form(secure, certificate))
            return certificate
        error = OtherSerial(certificate, expected)
        self._tell(self.on_other, error)
        raise error

    def _tell(self, hook, value):
        if hook is None:
            return
        try:
            hook(self.port, value)
        except Exception:                   # noqa: BLE001  (never into the connection)
            pass


def secure_form(secure, certificate):
    """The form of a secure connection to a printer, as `printer_tls` tells it: the TLS
    version, the cipher, and the certificate's X.509 version and key type. No serial number
    and no address. Never raises."""
    try:
        tls_version, cipher = secure.version(), secure.cipher()
    except Exception:                       # noqa: BLE001  (a stand-in without them)
        tls_version, cipher = None, None
    return {'tls_version': tls_version if isinstance(tls_version, str) else None,
            'cipher': cipher[0] if isinstance(cipher, tuple) and cipher else None,
            'certificate_version': certificate.version, 'key_type': certificate.key_type}


def _close(sock):
    try:
        sock.close()
    except Exception:                       # noqa: BLE001  (closing; nothing left to say)
        pass


def unverified_context():
    """The context the printer's connections use: TLS, its certificate not verified (it is
    signed by nobody a computer knows)."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context
