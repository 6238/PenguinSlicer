"""TEMPORARY, with debug_mode.py: a test script's Ed25519 signature (RFC 8032) and the bytes it
covers, standard library only.

The debug mode runs only a script signed with a key this computer never holds. The printer
connector has no library that checks such a signature, and one is not added to every
connector for a mode that is taken out again. Checking handles no secret, so it needs none of
the care that signing does."""

import hashlib
import json

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
_ROOT = pow(2, (P - 1) // 4, P)


def _x(y, sign):
    if y >= P:
        return None
    square = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    x = pow(square, (P + 3) // 8, P)
    if (x * x - square) % P:
        x = x * _ROOT % P
    if (x * x - square) % P or (x == 0 and sign):
        return None
    return P - x if x & 1 != sign else x


def _add(a, b):
    x1, y1, z1, t1 = a
    x2, y2, z2, t2 = b
    e, f = (y1 - x1) * (y2 - x2) % P, (y1 + x1) * (y2 + x2) % P
    c, d = 2 * t1 * t2 * D % P, 2 * z1 * z2 % P
    e, f, g, h = f - e, d - c, d + c, f + e
    return e * f % P, g * h % P, f * g % P, e * h % P


def _times(n, point):
    total = (0, 1, 1, 0)
    while n:
        if n & 1:
            total = _add(total, point)
        point = _add(point, point)
        n >>= 1
    return total


def _point(data):
    y = int.from_bytes(data, 'little')
    x = _x(y & (1 << 255) - 1, y >> 255)
    y &= (1 << 255) - 1
    return None if x is None else (x, y, 1, x * y % P)


_BY = 4 * pow(5, P - 2, P) % P
_BX = _x(_BY, 0)
_BASE = (_BX, _BY, 1, _BX * _BY % P)


def verify(public_key, signature, message):
    """Whether `signature` (64 bytes) is `message`'s by `public_key` (32 bytes)."""
    if len(public_key) != 32 or len(signature) != 64:
        return False
    a, r = _point(public_key), _point(signature[:32])
    s = int.from_bytes(signature[32:], 'little')
    if a is None or r is None or s >= L:
        return False
    # A key of small order would accept signatures nobody made.
    small = _times(8, a)
    if small[0] % P == 0 and (small[1] - small[2]) % P == 0:
        return False
    h = int.from_bytes(hashlib.sha512(signature[:32] + public_key + message).digest(), 'little')
    left, right = _times(s, _BASE), _add(r, _times(h % L, a))
    return ((left[0] * right[2] - right[0] * left[2]) % P == 0
            and (left[1] * right[2] - right[1] * left[2]) % P == 0)


def signed_text(connector, session, run):
    """The bytes a script's signature covers. The front server's connector_debug.py makes the
    same ones."""
    return b'penguinslicer debug script\n' + json.dumps(
        [connector, session, run.get('run'), run.get('printer'), run.get('name'),
         run.get('time_limit_s'), run.get('script')],
        separators=(',', ':'), ensure_ascii=True).encode('ascii')
