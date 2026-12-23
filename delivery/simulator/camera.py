"""The simulated printer's camera: RTSP over TLS as the H2S is BELIEVED to serve it.

SEEN (the H2S's own report, Sat 2026-12-19 to Tue 2026-12-22): the address it gives, on port
322, and a picture size of 1080p. BELIEVED, until the calibration run at the H2S: the path
`/streaming/live/1`, the login `bblp` with the access code by Digest, H.264 with the video in
the same connection, a certificate that names the serial number, and that a reader who joins
gets a complete picture only at the next key picture.

Its video is a few made-up units with a real 1920 x 1080 parameter set, not a decodable
picture. `login` is 'digest' or 'basic'; `listening` False closes the port, as LAN Only
Liveview off is BELIEVED to do. Requests are kept in `asked`, never a login."""

import hashlib
import socket
import ssl
import struct
import threading

from simulator.printer import _make_certificate

SPS = bytes.fromhex('67640028acb403c0113f2c20000003002000000781e30654')
PPS = bytes.fromhex('68ef3cb0')
KEY_PICTURE = b'\x65\x88' + b'made-up picture ' * 400
OTHER_PICTURE = b'\x41\x9a' + b'made-up change ' * 20


def _md5(text):
    return hashlib.md5(text.encode()).hexdigest()


class SimulatedCamera:
    def __init__(self, folder, *, serial='0930SIM00000001', access_code='12345678',
                 login='digest', listening=True):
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
            say('200 OK', 'Content-Type: application/sdp\r\n',
                'v=0\r\nm=video 0 RTP/AVP 96\r\na=rtpmap:96 H264/90000\r\n'
                'a=fmtp:96 packetization-mode=1\r\na=control:track1\r\n')
        elif method == 'SETUP':
            say('200 OK', 'Session: 1\r\nTransport: RTP/AVP/TCP;interleaved=0-1\r\n')
        elif method == 'PLAY':
            say('200 OK')
            for packet in self._video():
                conn.sendall(packet)
        else:
            say('200 OK')
            return False
        return True

    @staticmethod
    def _video():
        """A reader joins between key pictures, then two groups of pictures."""
        pictures = [[OTHER_PICTURE]] * 3 + ([[SPS, PPS, KEY_PICTURE]] + [[OTHER_PICTURE]] * 3) * 2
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
                    number += 1
                    yield b'$\0' + struct.pack('>H', len(packet)) + packet
