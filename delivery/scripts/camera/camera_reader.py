"""A reader of the H2S's camera, for the calibration (docs/specs/2026-12-22-printer-camera-
design.md, "The calibration run"). It is sent to a printer connector in debug mode in front of
a script that uses it, such as camera_series.py, and is no part of the product.

    camera = Camera(printer, PORT, PATH, figures); camera.open()
    for when, size, units in camera.pictures(): camera.complete(units)

It reads RTSP over TLS, port 322, the video interleaved in the same connection, and takes the
first complete H.264 picture. Everything here about the camera is BELIEVED until a calibration
run has seen it. The only requests it sends are DESCRIBE, SETUP, PLAY and TEARDOWN."""

import base64
import hashlib
import re
import socket
import ssl
import time

USER = 'bblp'
PORT = 322
PATH = '/streaming/live/1'
PICTURE_WAIT_S = 15.0
MAX_BODY = 1 << 20


class Failed(Exception):
    """A picture that did not come: `kind` is the word the figures use."""

    def __init__(self, kind, detail=''):
        super().__init__(f'{kind}: {detail}' if detail else kind)
        self.kind = kind


def _children(data, start, end):
    """(tag, content start, content end) of each DER element between `start` and `end`."""
    found = []
    while start < end:
        tag, length, start = data[start], data[start + 1], start + 2
        if length & 0x80:
            count = length & 0x7F
            length, start = int.from_bytes(data[start:start + count], 'big'), start + count
        if start + length > end:
            raise ValueError('an element runs past its end')
        found.append((tag, start, start + length))
        start += length
    return found


def certificate_name(der):
    """The common name of a certificate's subject, '' when it cannot be read."""
    try:
        _, start, end = _children(der, 0, len(der))[0]
        _, start, end = _children(der, start, end)[0]
        parts = [part for part in _children(der, start, end) if part[0] != 0xA0]
        for _, set_start, set_end in _children(der, *parts[4][1:]):
            for _, pair_start, pair_end in _children(der, set_start, set_end):
                (_, a, b), (_, c, d) = _children(der, pair_start, pair_end)[:2]
                if der[a:b] == b'\x55\x04\x03':
                    return der[c:d].decode('utf-8', 'replace').strip()
    except (IndexError, ValueError):
        pass
    return ''


class Camera:
    """One connection to the printer's camera: RTSP over TLS, the video inside it."""

    def __init__(self, printer, port, path, figures):
        self.figures = figures
        self._began = time.monotonic()
        self._end = self._began + PICTURE_WAIT_S
        self._code = printer.access_code
        self._seq = 0
        self._session = self._auth = None
        host = printer.address
        self._url = f"rtsps://{f'[{host}]' if ':' in host else host}:{port}{path}"
        try:
            raw = socket.create_connection((host, port), timeout=PICTURE_WAIT_S)
        except ConnectionRefusedError:
            raise Failed('port closed', 'the printer refused the connection') from None
        except OSError as error:
            raise Failed('not reached', str(error) or type(error).__name__) from None
        self._note('connected_s')
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE       # the printer's certificate is its own
        try:
            self._sock = context.wrap_socket(raw)
        except OSError as error:
            raw.close()
            raise Failed('port closed', 'the connection ended before it was secure: '
                         + (str(error) or type(error).__name__)) from None
        self._file = self._sock.makefile('rb')
        self._note('secure_s')
        self.figures['tls'] = self._sock.version()
        name = certificate_name(self._sock.getpeercert(binary_form=True) or b'')
        serial = printer.serial
        self.figures['certificate_names'] = (
            'nothing readable' if not name
            else "the printer's serial number" if name.upper() == serial.upper()
            else 'something else')
        self._known = bool(name) and name.upper() == serial.upper()

    def _note(self, key):
        self.figures[key] = round(time.monotonic() - self._began, 2)

    def close(self):
        for thing in (self._file, self._sock):
            try:
                thing.close()
            except OSError:
                pass

    def _read(self, count):
        """Exactly `count` bytes, or Failed."""
        left = self._end - time.monotonic()
        if left <= 0:
            raise Failed('no picture', 'time ran out')
        try:
            self._sock.settimeout(left)
            data = self._file.read(count)
        except socket.timeout:
            raise Failed('no picture', 'the camera sent nothing more') from None
        except OSError as error:
            raise Failed('cut off', str(error) or type(error).__name__) from None
        if len(data) < count:
            raise Failed('cut off', 'the camera closed the connection')
        return data

    def _line(self):
        line = b''
        while not line.endswith(b'\n'):
            line += self._read(1)
            if len(line) > 8192:
                raise Failed('not understood', 'a line with no end')
        return line.decode('utf-8', 'replace').strip()

    def _answer(self):
        """The camera's next answer, any video before it passed over."""
        first = self._read(1)
        while first == b'$':
            self._read(1)
            self._read(int.from_bytes(self._read(2), 'big'))
            first = self._read(1)
        words = (first.decode('latin-1') + self._line()).split()
        if len(words) < 2 or not words[0].startswith('RTSP/') or not words[1].isdigit():
            raise Failed('not understood', 'the answer is not RTSP')
        headers = {}
        while True:
            line = self._line()
            if not line:
                break
            key, _, value = line.partition(':')
            headers.setdefault(key.lower(), []).append(value.strip())
        size = headers.get('content-length', ['0'])[0]
        if not size.isdigit() or int(size) > MAX_BODY:
            raise Failed('not understood', 'an answer of an impossible size')
        return int(words[1]), headers, self._read(int(size)).decode('utf-8', 'replace') if int(size) else ''

    def _send(self, method, url, *extra):
        self._seq += 1
        lines = [f'{method} {url} RTSP/1.0', f'CSeq: {self._seq}', *extra]
        if self._session:
            lines.append(f'Session: {self._session}')
        if self._auth:
            lines.append(f'Authorization: {self._auth(method, url)}')
        try:
            self._sock.sendall(('\r\n'.join(lines) + '\r\n\r\n').encode())
        except OSError as error:
            raise Failed('cut off', str(error) or type(error).__name__) from None

    def _login(self, offers):
        """Take the login form the camera offers: Digest before Basic."""
        digest = next((o for o in offers if o.lower().startswith('digest')), None)
        if digest is None:
            self.figures['login'] = 'Basic'
            if not self._known:
                # Basic sends the access code itself: never to something that may not be the
                # printer. Digest sends only a proof of it.
                raise Failed('stopped', 'it asks for the access code itself (Basic), and its '
                             "certificate does not name the printer's serial number")
            plain = base64.b64encode(f'{USER}:{self._code}'.encode()).decode()
            self._auth = lambda method, url: f'Basic {plain}'
            return
        given = dict(re.findall(r'(\w+)="([^"]*)"', digest))
        realm, nonce = given.get('realm', ''), given.get('nonce', '')
        self.figures['login'] = 'Digest'

        def md5(text):
            return hashlib.md5(text.encode()).hexdigest()

        def auth(method, url):
            proof = md5(md5(f'{USER}:{realm}:{self._code}') + f':{nonce}:' + md5(f'{method}:{url}'))
            return (f'Digest username="{USER}", realm="{realm}", nonce="{nonce}", uri="{url}", '
                    f'response="{proof}"')
        self._auth = auth

    def _ask(self, method, url, *extra):
        self._send(method, url, *extra)
        status, headers, body = self._answer()
        if status == 401 and self._auth is None:
            self._login(headers.get('www-authenticate', []))
            self._send(method, url, *extra)
            status, headers, body = self._answer()
        if status in (401, 403):
            raise Failed('login refused', f'the camera answered {status}')
        if status != 200:
            raise Failed('refused', f'the camera answered {status} to {method}')
        if 'session' in headers:
            self._session = headers['session'][0].split(';')[0]
        return headers, body

    def open(self):
        """Log in and start the video. Raises Failed when it is not H.264."""
        headers, about = self._ask('DESCRIBE', self._url, 'Accept: application/sdp')
        self._note('logged_in_s')
        base = headers.get('content-base', [self._url])[0].rstrip('/')
        if 'server' in headers:
            self.figures['server'] = headers['server'][0]
        lines = [line.strip() for line in about.splitlines()]
        at = next((n for n, line in enumerate(lines) if line.startswith('m=video')), None)
        self.figures['sound'] = any(line.startswith('m=audio') for line in lines)
        if at is None:
            raise Failed('no video', 'the camera offers no video')
        video = [lines[at]]
        for line in lines[at + 1:]:
            if line.startswith('m='):
                break
            video.append(line)
        self.figures['video_as_described'] = [
            line for line in video if line.startswith(('m=', 'a=rtpmap', 'a=fmtp', 'a=framerate'))]
        coding = next((line.split(None, 1)[1] for line in video
                       if line.startswith('a=rtpmap') and ' ' in line), 'not said')
        self.figures['format'] = coding
        if not coding.upper().startswith('H264/'):
            raise Failed('not H.264', f'the camera says {coding}')
        control = next((line[len('a=control:'):] for line in video
                        if line.startswith('a=control:')), '')
        parameters = re.search(r'sprop-parameter-sets=([^;\s]+)', '\n'.join(video))
        self.sets = {}
        for text in (parameters.group(1).split(',') if parameters else ()):
            try:
                unit = base64.b64decode(text + '==')
            except ValueError:
                continue
            if unit:
                self.sets[unit[0] & 31] = unit
        track = control if '://' in control else f'{base}/{control}' if control else base
        self._ask('SETUP', track, 'Transport: RTP/AVP/TCP;unicast;interleaved=0-1')
        self._base = base
        self._ask('PLAY', base, 'Range: npt=0.000-')
        self._note('video_started_s')

    def pictures(self, seconds=PICTURE_WAIT_S):
        """Each picture of the video as (when, bytes on the way, its units), for `seconds`."""
        self._end = time.monotonic() + seconds
        units, part, size = [], None, 0
        while True:
            first = self._read(1)
            if first != b'$':                     # an answer among the video: pass over it
                while self._line():
                    pass
                continue
            channel = self._read(1)[0]
            packet = self._read(int.from_bytes(self._read(2), 'big'))
            if channel != 0 or len(packet) < 13:
                continue
            size += len(packet)
            start = 12 + 4 * (packet[0] & 15)
            if packet[0] & 16:
                start += 4 + 4 * int.from_bytes(packet[start + 2:start + 4], 'big')
            data = packet[start:len(packet) - (packet[-1] if packet[0] & 32 else 0)]
            if not data:
                continue
            kind = data[0] & 31
            if kind == 24:                        # several units in one packet
                at = 1
                while at + 2 <= len(data):
                    length = int.from_bytes(data[at:at + 2], 'big')
                    units.append(data[at + 2:at + 2 + length])
                    at += 2 + length
            elif kind == 28 and len(data) > 2:    # one unit in several packets
                if data[1] & 128:
                    part = bytearray([data[0] & 0xE0 | data[1] & 31])
                if part is not None:
                    part += data[2:]
                    if data[1] & 64:
                        units.append(bytes(part))
                        part = None
            elif 0 < kind < 24:
                units.append(data)
            if packet[1] & 128:                   # the picture's last packet
                yield time.monotonic(), size, [unit for unit in units if unit]
                units, size = [], 0

    def complete(self, units):
        """(SPS, PPS, the picture's slices) when these units are a complete picture, else None."""
        for unit in units:
            if unit[0] & 31 in (7, 8):
                self.sets[unit[0] & 31] = unit
        slices = [unit for unit in units if unit[0] & 31 == 5]
        if slices and 7 in self.sets and 8 in self.sets:
            return self.sets[7], self.sets[8], slices
        return None

    def end(self):
        try:
            self._send('TEARDOWN', self._base)
        except Failed:
            pass
        self.close()


def picture_size(sps):
    """(width, height) from an H.264 sequence parameter set."""
    data = re.sub(b'\x00\x00\x03', b'\x00\x00', sps[4:])
    bits = ''.join(f'{byte:08b}' for byte in data)
    at = 0

    def u(count):
        nonlocal at
        at += count
        return int(bits[at - count:at], 2)

    def ue():
        nonlocal at
        zeros = bits.index('1', at) - at
        at += zeros
        return u(zeros + 1) - 1

    def se():
        value = ue()
        return (value + 1) // 2 if value % 2 else -(value // 2)

    ue()
    chroma = 1
    if sps[1] in (100, 110, 122, 244, 44, 83, 86, 118, 128):
        chroma = ue()
        if chroma == 3:
            u(1)
        ue(), ue(), u(1)
        if u(1):
            for n in range(12 if chroma == 3 else 8):
                if u(1):
                    last = following = 8
                    for _ in range(16 if n < 6 else 64):
                        if following:
                            following = (last + se()) % 256
                        last = following or last
    ue()
    order = ue()
    if order == 0:
        ue()
    elif order == 1:
        u(1), se(), se()
        for _ in range(ue()):
            se()
    ue(), u(1)
    width, height = (ue() + 1) * 16, ue() + 1
    frames = u(1)
    height *= 16 * (2 - frames)
    if not frames:
        u(1)
    u(1)
    if u(1):
        across = 2 if chroma in (1, 2) else 1
        down = (2 if chroma == 1 else 1) * (2 - frames)
        left, right, top, bottom = ue(), ue(), ue(), ue()
        width -= across * (left + right)
        height -= down * (top + bottom)
    return width, height
