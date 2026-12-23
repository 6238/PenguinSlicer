"""One picture from a printer's camera (contracts/connector-relay.md, "A camera picture"): RTSP
over TLS on one connection, the video interleaved in it, read until its first complete H.264
picture. Standard library only, and no video is decoded here: the page does that.

`take` sends DESCRIBE, SETUP, PLAY and TEARDOWN and nothing else. The access code goes only to
an address whose certificate names the paired printer's serial number (certificate.py).

**What is known of the H2S's camera.** SEEN, in the calibration run of Wed 2026-12-23: port 322
with the path `/streaming/live/1`, TLS 1.3, a certificate that names the serial number, the login
(USER, by Digest), H.264 (FORMAT) of 1680 x 1080 with the video inside the same connection, and a key
picture at once, 1.1 to 1.4 s after connecting began, about 1 s of it the handshake. The video
stopped 9 to 11 s after it began, the connection still open; one picture is long taken by then.
BELIEVED: a login by Basic, and every camera but the H2S's. The simulated printer's camera
(delivery/simulator/camera.py) serves the same: change the two together.
"""

import base64
import errno
import hashlib
import re
import selectors
import socket
import ssl

from penguin_delivery_connector import certificate as certificate_module

USER = 'bblp'
#: The video format read, as the camera's description names it.
FORMAT = 'H264'
#: The longest the whole picture may take, from the first connection on.
PICTURE_WAIT_S = 15.0
#: How often the wait to connect looks whether the reading was ended.
LOOK_S = 0.25
#: The largest picture (the contract's figure).
MAX_PICTURE_BYTES = 2_000_000
#: The most bytes of an answer that is not video, and of one of its lines.
MAX_BODY, MAX_LINE = 1 << 20, 8192
#: What stands before each unit of a picture in the byte stream handed on.
START = b'\x00\x00\x00\x01'

#: What `connect_ex` says of a connection made or under way (the last two are Windows's).
_BEGUN = {0, errno.EINPROGRESS, errno.EWOULDBLOCK, 10035, 10036}

#: The kinds of an H.264 unit that a picture is made of.
_SLICE_OF_KEY_PICTURE, _SEQUENCE_SET, _PICTURE_SET = 5, 7, 8


class NoPicture(Exception):
    """A picture that did not come. `reason` is one of the contract's `failed` words; the text
    holds no address, serial number or access code."""

    def __init__(self, reason, detail):
        super().__init__(detail)
        self.reason = reason


def take(address, port, path, *, serial, access_code, clock, wait_s=PICTURE_WAIT_S, on_open=None):
    """(the picture, the moment on `clock` its first byte came). Raises NoPicture. `on_open` is
    handed the connection's `cancel`, which ends the reading from another thread."""
    camera = _Camera(address, port, path, serial, access_code, clock, wait_s)
    try:
        if on_open is not None:
            on_open(camera.cancel)
        camera.connect()
        camera.start_video()
        return camera.first_picture()
    finally:
        camera.close()


class _Camera:
    def __init__(self, address, port, path, serial, access_code, clock, wait_s):
        self._place = (address, port)
        host = f'[{address}]' if ':' in address else address
        self._url = self._base = f'rtsps://{host}:{port}{path}'
        self._serial, self._code = serial, access_code
        self._clock, self._end = clock, clock() + wait_s
        self._sock = self._ends = self._session = self._login = None
        self._came = bytearray()                    # arrived and not yet read
        self._sent = 0
        self._sets = {}
        self._cancelled = False

    # -- the connection --------------------------------------------------------------------------

    def _left(self, late='no_picture'):
        """The seconds left. Raises NoPicture when there are none (`late`), or when the reading
        was ended."""
        left = self._end - self._clock()
        self._look()
        if left <= 0:
            raise NoPicture(late, 'no complete picture in time' if late == 'no_picture'
                            else 'no connection in time')
        return left

    def _look(self):
        if self._cancelled:
            raise NoPicture('stopped', 'the reading was ended')

    def connect(self):
        try:
            raw = self._connected()
        except ConnectionRefusedError:
            raise NoPicture('camera_off', 'the printer refused the connection') from None
        except OSError as error:
            self._look()
            raise NoPicture('not_reached', _words(error)) from None
        context = certificate_module.CheckedContext(
            certificate_module.unverified_context(), self._serial, 'camera')
        try:
            # A second handle on the connection, for `cancel`: the secure one is out of its
            # reach until the handshake is over.
            self._ends = raw.dup()
            raw.settimeout(self._left('not_reached'))   # the whole handshake's
            self._sock = context.wrap_socket(raw)
        except NoPicture:
            raw.close()
            raise
        except certificate_module.OtherSerial:
            raise NoPicture('other_serial', "the camera's certificate does not name the "
                                            "printer's serial number") from None
        except TimeoutError:
            raw.close()
            self._look()
            raise NoPicture('not_reached', 'no secure connection in time') from None
        except (OSError, ssl.SSLError) as error:
            raw.close()
            self._look()
            raise NoPicture('camera_off', 'the connection ended before it was secure: '
                            + _words(error)) from None

    def _connected(self):
        """The plain connection. Waited for in short looks, so that `cancel` ends the wait on
        every system."""
        failed = OSError('no address')
        for family, kind, proto, _name, place in socket.getaddrinfo(
                *self._place, type=socket.SOCK_STREAM):
            raw = socket.socket(family, kind, proto)
            try:
                raw.setblocking(False)
                number = raw.connect_ex(place)
                if number not in _BEGUN:
                    raise OSError(number, 'not connected')
                with selectors.DefaultSelector() as waiting:
                    waiting.register(raw, selectors.EVENT_WRITE)
                    while not waiting.select(min(LOOK_S, self._left('not_reached'))):
                        pass
                number = raw.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                if number:
                    raise OSError(number, 'not connected')
                return raw
            except OSError as error:
                failed = error
            except NoPicture:
                raw.close()
                raise
            raw.close()
        raise failed

    def cancel(self):
        self._cancelled = True
        try:
            if self._ends is not None:
                self._ends.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def close(self):
        if self._session is not None and not self._cancelled:
            try:
                self._sock.settimeout(1.0)
                self._send('TEARDOWN', self._base)
            except (NoPicture, OSError):
                pass
        for thing in (self._sock, self._ends):
            try:
                if thing is not None:
                    thing.close()
            except OSError:
                pass

    def _read(self, count):
        """The next `count` bytes. The time left is looked at before each arrival is waited for,
        so a camera that sends a little at a time gains nothing by it."""
        while len(self._came) < count:
            try:
                self._sock.settimeout(self._left())
                more = self._sock.recv(65536)
            except TimeoutError:
                raise NoPicture('no_picture', 'the camera sent nothing more') from None
            except (OSError, ValueError) as error:
                self._left()
                raise NoPicture('no_picture', _words(error)) from None
            if not more:
                self._left()
                raise NoPicture('no_picture', 'the camera ended the connection')
            self._came += more
        data = bytes(self._came[:count])
        del self._came[:count]
        return data

    # -- its answers -----------------------------------------------------------------------------

    def _line(self):
        line = bytearray()
        while not line.endswith(b'\n'):
            line += self._read(1)
            if len(line) > MAX_LINE:
                raise NoPicture('no_picture', 'the camera sent a line with no end')
        return line.decode('utf-8', 'replace').strip()

    def _packet(self):
        """(channel, the packet) after a `$`."""
        head = self._read(3)
        return head[0], self._read(int.from_bytes(head[1:], 'big'))

    def _answer(self):
        """(status, headers, body) of the next answer, any video before it passed over."""
        first = self._read(1)
        while first == b'$':
            self._packet()
            first = self._read(1)
        words = (first.decode('latin-1') + self._line()).split()
        if len(words) < 2 or not words[0].startswith('RTSP/') or not words[1].isdigit():
            raise NoPicture('no_picture', 'the camera answered something other than RTSP')
        headers = {}
        while line := self._line():
            key, _, value = line.partition(':')
            headers.setdefault(key.strip().lower(), []).append(value.strip())
            if len(headers) > 100:
                raise NoPicture('no_picture', 'the camera sent an answer with no end')
        size = headers.get('content-length', ['0'])[0]
        if not size.isdigit() or int(size) > MAX_BODY:
            raise NoPicture('no_picture', 'the camera sent an answer of an impossible size')
        return int(words[1]), headers, self._read(int(size)).decode('utf-8', 'replace')

    def _send(self, method, url, *more):
        self._sent += 1
        lines = [f'{method} {url} RTSP/1.0', f'CSeq: {self._sent}', *more]
        if self._session:
            lines.append(f'Session: {self._session}')
        if self._login is not None:
            lines.append(f'Authorization: {self._login(method, url)}')
        try:
            self._sock.sendall(('\r\n'.join(lines) + '\r\n\r\n').encode())
        except OSError as error:
            raise NoPicture('no_picture', _words(error)) from None

    def _ask(self, method, url, *more):
        """(headers, body) of the camera's yes to one request, logging in when it asks."""
        self._sock.settimeout(self._left())
        self._send(method, url, *more)
        status, headers, body = self._answer()
        if status == 401 and self._login is None:
            self._login = self._login_for(headers.get('www-authenticate', []))
            self._send(method, url, *more)
            status, headers, body = self._answer()
        if status in (401, 403):
            raise NoPicture('login_refused', f'the camera answered {status}')
        if status != 200:
            raise NoPicture('no_picture', f'the camera answered {status} to {method}')
        if 'session' in headers:
            self._session = headers['session'][0].split(';')[0]
        return headers, body

    def _login_for(self, offers):
        """The login in the form the camera offers, Digest before Basic: a function from a
        request to its header."""
        digest = next((o for o in offers if o.lower().startswith('digest')), None)
        if digest is None:
            plain = base64.b64encode(f'{USER}:{self._code}'.encode()).decode()
            return lambda _method, _url: f'Basic {plain}'
        given = dict(re.findall(r'(\w+)="([^"]*)"', digest))
        realm, nonce = given.get('realm', ''), given.get('nonce', '')
        who = _md5(f'{USER}:{realm}:{self._code}')

        def proof(method, url):
            response = _md5(f'{who}:{nonce}:' + _md5(f'{method}:{url}'))
            return (f'Digest username="{USER}", realm="{realm}", nonce="{nonce}", uri="{url}", '
                    f'response="{response}"')
        return proof

    # -- the video ---------------------------------------------------------------------------------

    def start_video(self):
        headers, about = self._ask('DESCRIBE', self._url, 'Accept: application/sdp')
        self._base = headers.get('content-base', [self._url])[0].rstrip('/')
        video = _video_of(about)
        coding = next((line.split(None, 1)[1] for line in video
                       if line.startswith('a=rtpmap') and ' ' in line), 'nothing')
        if coding.split('/')[0].upper() != FORMAT:
            raise NoPicture('unknown_format', f'the camera sends {coding[:40]}')
        given = re.search(r'sprop-parameter-sets=([^;\s]+)', '\n'.join(video))
        for text in given[1].split(',') if given else ():
            try:
                self._keep_set(base64.b64decode(text + '=='))
            except ValueError:
                pass
        control = next((line[len('a=control:'):] for line in video
                        if line.startswith('a=control:')), '')
        track = control if '://' in control else f'{self._base}/{control}' if control \
            else self._base
        self._ask('SETUP', track, 'Transport: RTP/AVP/TCP;unicast;interleaved=0-1')
        self._ask('PLAY', self._base, 'Range: npt=0.000-')

    def _keep_set(self, unit):
        if unit and unit[0] & 31 in (_SEQUENCE_SET, _PICTURE_SET):
            self._sets[unit[0] & 31] = bytes(unit)

    def first_picture(self):
        """The first complete key picture and when its first byte came. The pictures before it
        hold only changes, which show nothing alone."""
        units, part, began, size = [], None, None, 0
        while True:
            first = self._read(1)
            if first != b'$':                       # an answer among the video: passed over
                while self._line():
                    pass
                continue
            came = self._clock()
            channel, packet = self._packet()
            data = _payload(packet) if channel == 0 else b''
            if not data:
                continue
            began = came if began is None else began
            size += len(data)
            if size > MAX_PICTURE_BYTES:
                raise NoPicture('too_large', f'a picture of over {MAX_PICTURE_BYTES} bytes')
            kind = data[0] & 31
            if kind == 24:                          # several units in one packet
                units += _units_of(data)
            elif kind == 28 and len(data) > 2:      # one unit in several packets
                if data[1] & 128:
                    part = bytearray([data[0] & 0xE0 | data[1] & 31])
                if part is not None:
                    part += data[2:]
                    if data[1] & 64:
                        units.append(bytes(part))
                        part = None
            elif 0 < kind < 24:
                units.append(data)
            if packet[1] & 128:                     # the picture's last packet
                picture = self._complete(units)
                if picture is not None:
                    return picture, began
                units, part, began, size = [], None, None, 0

    def _complete(self, units):
        """The key picture these units make, as one byte stream with its parameter sets first,
        or None. One joined part way lacks its first slice, whose first bit after the unit's
        head says that it begins at the picture's corner."""
        for unit in units:
            self._keep_set(unit)
        slices = [u for u in units if u and u[0] & 31 == _SLICE_OF_KEY_PICTURE]
        if not slices or len(slices[0]) < 2 or not slices[0][1] & 128 or len(self._sets) < 2:
            return None
        picture = b''.join(START + unit for unit in (
            self._sets[_SEQUENCE_SET], self._sets[_PICTURE_SET], *slices))
        if len(picture) > MAX_PICTURE_BYTES:
            raise NoPicture('too_large', f'a picture of {len(picture)} bytes')
        return picture


def _video_of(about):
    """The lines of the description's video part."""
    lines = [line.strip() for line in about.splitlines()]
    at = next((n for n, line in enumerate(lines) if line.startswith('m=video')), None)
    if at is None:
        raise NoPicture('unknown_format', 'the camera offers no video')
    end = next((n for n in range(at + 1, len(lines)) if lines[n].startswith('m=')), len(lines))
    return lines[at:end]


def _payload(packet):
    """What an RTP packet carries, less its head, its extension and its padding."""
    if len(packet) < 13:
        return b''
    start = 12 + 4 * (packet[0] & 15)
    if packet[0] & 16:
        start += 4 + 4 * int.from_bytes(packet[start + 2:start + 4], 'big')
    return packet[start:len(packet) - (packet[-1] if packet[0] & 32 else 0)]


def _units_of(data):
    units, at = [], 1
    while at + 2 < len(data):
        length = int.from_bytes(data[at:at + 2], 'big')
        units.append(data[at + 2:at + 2 + length])
        at += 2 + length
    return units


def _md5(text):
    return hashlib.md5(text.encode(), usedforsecurity=False).hexdigest()


def _words(error):
    """A failure's kind and number, never its text, which may hold an address."""
    number = getattr(error, 'errno', None)
    return type(error).__name__ + (f' {number}' if isinstance(number, int) else '')
