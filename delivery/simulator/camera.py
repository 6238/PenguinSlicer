"""The simulated printer's camera: RTSP over TLS as the H2S is BELIEVED to serve it.

SEEN (the H2S's own report, Sat 2026-12-19 to Tue 2026-12-22): the address it gives, on port
322, and a picture size of 1080p. BELIEVED, until the calibration run at the H2S: the path
`/streaming/live/1`, the login `bblp` with the access code by Digest, H.264 with the video in
the same connection, a certificate that names the serial number, and that a reader who joins
gets a complete picture only at the next key picture.

Its key picture is `camera_picture.h264`, a made-up chamber drawn by draw_camera_picture.py that
a browser can show; the pictures between are made-up units. `login` is 'digest' or 'basic';
`listening` False closes the port, as LAN Only Liveview off is BELIEVED to do; `video` is
'pictures', 'silent' (it never sends any), 'changes' (no key picture ever), 'late' (a key
picture after LATE_AFTER others), 'slow' (every byte on its own), 'endless' (pictures between, with
no key picture, until the reader leaves), 'large' (a key picture of over 2 MB) or 'other_format'.
None of them waits: a reader's time is its caller's clock. Requests are kept in `asked`, never a
login."""

import hashlib
import itertools
import os
import re
import socket
import ssl
import struct
import threading

from simulator.printer import _make_certificate

with open(os.path.join(os.path.dirname(__file__), 'camera_picture.h264'), 'rb') as _handle:
    #: The drawn picture's units: its two parameter sets, then its slices (without the encoder's
    #: own remark, a unit of kind 6).
    SPS, PPS, *SLICES = [unit for unit in re.split(b'\0\0\0?\1', _handle.read())[1:]
                         if unit[0] & 31 != 6]
VIDEOS = ('pictures', 'silent', 'changes', 'late', 'slow', 'endless', 'large', 'other_format')
#: The pictures before the key picture of a `late` video.
LATE_AFTER = 1000
OTHER_PICTURE = b'\x41\x9a' + b'made-up change ' * 20


def _md5(text):
    return hashlib.md5(text.encode()).hexdigest()


class SimulatedCamera:
    def __init__(self, folder, *, serial='0930SIM00000001', access_code='12345678',
                 login='digest', listening=True, video='pictures'):
        if video not in VIDEOS:
            raise ValueError(f'the video is one of {", ".join(VIDEOS)}, not {video!r}')
        self.video = video
        self.access_code, self.login = access_code, login
        cert, key = _make_certificate(folder, serial)
        self._context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self._context.load_cert_chain(cert, key)
        self._listener = socket.create_server(('127.0.0.1', 0))
        self.port = self._listener.getsockname()[1]
        self.asked = []
        if not listening:
            self._listener.close()
            return
        threading.Thread(target=self._accept, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self._listener.close()

    def _accept(self):
        while True:
            try:
                raw, _address = self._listener.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(raw,), daemon=True).start()

    def _serve(self, raw):
        try:
            with self._context.wrap_socket(raw, server_side=True) as conn:
                asked = conn.makefile('rb')
                while self._answer(conn, asked):
                    pass
        except (OSError, ValueError):
            pass

    def _allowed(self, method, url, given):
        if self.login == 'basic':
            return given.startswith('Basic ')
        proof = _md5(_md5(f'bblp:sim:{self.access_code}') + ':n0:' + _md5(f'{method}:{url}'))
        return f'response="{proof}"' in given

    def _answer(self, conn, asked):
        line = asked.readline().decode()
        if not line.strip():
            return False
        method, url, _version = line.split()
        headers = {}
        while text := asked.readline().decode().strip():
            key, _, value = text.partition(':')
            headers[key.lower()] = value.strip()
        self.asked.append(method)

        def say(status, extra='', body=''):
            conn.sendall(f"RTSP/1.0 {status}\r\nCSeq: {headers.get('cseq')}\r\n{extra}"
                         f'Content-Length: {len(body)}\r\n\r\n{body}'.encode())

        if not self._allowed(method, url, headers.get('authorization', '')):
            form = 'Basic realm="sim"' if self.login == 'basic' else \
                'Digest realm="sim", nonce="n0"'
            say('401 Unauthorized', f'WWW-Authenticate: {form}\r\n')
        elif method == 'DESCRIBE':
            coding = 'H265' if self.video == 'other_format' else 'H264'
            say('200 OK', 'Content-Type: application/sdp\r\n',
                f'v=0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 {coding}/90000\r\n'
                'a=fmtp:96 packetization-mode=1\r\na=control:track1\r\n')
        elif method == 'SETUP':
            say('200 OK', 'Session: 1\r\nTransport: RTP/AVP/TCP;interleaved=0-1\r\n')
        elif method == 'PLAY':
            say('200 OK')
            for packet in self._video():
                for part in ([packet] if self.video != 'slow' else
                             [packet[at:at + 1] for at in range(len(packet))]):
                    conn.sendall(part)
        else:
            say('200 OK')
            return False
        return True

    def _video(self):
        """A reader joins between key pictures, then two groups of pictures."""
        key = [SPS, PPS, *SLICES]
        if self.video == 'large':
            key = [SPS, PPS, SLICES[0] + b'\x55' * 2_000_000]
        between = [[OTHER_PICTURE]] * 3
        pictures = between + ([key] + between) * 2
        if self.video == 'silent':
            pictures = []
        elif self.video == 'changes':
            pictures = between
        elif self.video == 'late':
            pictures = [[OTHER_PICTURE]] * LATE_AFTER + [key]
        elif self.video == 'endless':
            pictures = itertools.repeat([OTHER_PICTURE])
        number = 0
        for units in pictures:
            for unit in units:
                pieces = [unit]
                if len(unit) > 1400:            # one unit in several packets (FU-A)
                    head, rest = unit[0], unit[1:]
                    cut = [rest[at:at + 1400] for at in range(0, len(rest), 1400)]
                    pieces = [bytes([head & 0xE0 | 28, (at == 0) << 7 | (at == len(cut) - 1) << 6
                                     | head & 31]) + part for at, part in enumerate(cut)]
                for at, piece in enumerate(pieces):
                    last = unit is units[-1] and at == len(pieces) - 1
                    packet = struct.pack('>BBHII', 128, 96 | last << 7, number, 0, 1) + piece
                    number = (number + 1) % 65536
                    yield b'$\0' + struct.pack('>H', len(packet)) + packet
