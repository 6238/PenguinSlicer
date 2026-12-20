"""The connector's side of pairing (README-details.md, "Pairing"): its connector id, its pairing
codes and the pairing code's own file.

- The **connector id** is `d` and sixteen lowercase hexadecimal digits, made once by `pair`
  and kept for good in the settings file (config.py).
- A **pairing code** is eight symbols of Crockford base32 without I, L, O and U (forty
  random bits), shown as two groups of four. It is used once and is good for fifteen
  minutes (PAIRING_CODE_SECONDS); a connector still unpaired after that makes a new one.
- **The pairing code's file**, `pairing-code.json` in the connector's home (paths.py), holds
  the code `pair` made, or the one `run` made when the last ran out, until the connector
  collects its token; then it is removed. The code is never in the settings file. `run`
  reads it from the file, so a code `pair` writes while `run` is already running (after an
  unpairing) is taken up at once.

Written whole, like the note of a start command: a temporary file, flushed, renamed over
the old one, mode 600.
"""

import base64
import json
import os
import re
import secrets
import zlib

# The run lock's system calls: `fcntl` where the system has it, else Windows' `msvcrt`.
# Imported here, never inside a function (entry.py imports every module before a command).
try:
    import fcntl
except ImportError:                         # Windows
    fcntl = None
try:
    import msvcrt
except ImportError:                         # every system but Windows
    msvcrt = None

# Crockford base32 without I, L, O and U. Deliberately duplicated from the relay's
# penguin_delivery_relay/relay.py: the relay is not installed beside the connector, which never
# imports it. A test in delivery/tests pins the two literals together, so a change to one is
# caught.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH = 8
#: A pairing code is good for this long after the connector first offers it; the relay counts
#: the same fifteen minutes from the first offer it hears (RelaySettings.code_life_s).
PAIRING_CODE_SECONDS = 15 * 60.0
#: The most characters of the printer's name and model the relay keeps.
MAX_PRINTER_TEXT = 64
FORMAT = 1
_CONNECTOR_ID_RE = re.compile(r'd[0-9a-f]{16}')
#: A code file is a few dozen bytes; anything far larger is not one.
_MAX_BYTES = 4096


def new_connector_id():
    """A random connector id: `d` and sixteen lowercase hexadecimal digits (64 bits)."""
    return 'd' + secrets.token_hex(8)


def is_connector_id(value):
    return isinstance(value, str) and _CONNECTOR_ID_RE.fullmatch(value) is not None


def generate_pairing_code():
    """Forty bits, never all digits (a code of digits alone reads as a number wherever it
    is pasted without quotes)."""
    while True:
        code = ''.join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
        if not code.isdigit():
            return code


def format_pairing_code(code):
    """Display form: two groups of four separated by a dash."""
    return f"{code[:4]}-{code[4:]}"


def is_pairing_code(value):
    """True for the eight symbols the connector makes. Anything else (an empty field, the
    display form with its dash, a truncated line) is not a code the relay could
    recognise."""
    return (isinstance(value, str) and len(value) == CODE_LENGTH
            and all(ch in ALPHABET for ch in value))


def printer_text(value):
    """The printer's name or model as the relay keeps it: trimmed, at most 64 characters,
    or None when there is none."""
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()[:MAX_PRINTER_TEXT]


def load_code(path):
    """The pairing code in the file at `path`, or None when there is no file or it holds
    no code (a file that cannot be read is no code: `pair` writes a new one)."""
    try:
        with open(path, 'rb') as fh:
            data = fh.read(_MAX_BYTES + 1)
    except OSError:
        return None
    if len(data) > _MAX_BYTES:
        return None
    try:
        held = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(held, dict):
        return None
    code = held.get('code')
    return code if is_pairing_code(code) else None


def save_code(path, code):
    """Write the file whole, mode 600, or raise OSError and leave the old one."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    tmp = f'{path}.tmp'
    try:
        handle = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, 'wb') as fh:
            fh.write(json.dumps({'format': FORMAT, 'code': code}).encode('utf-8'))
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def clear_code(path):
    """Remove the file. True when it is gone (or was never there)."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True


#: The lock `run` holds for its whole life, in the connector's home: `pair` refuses to start
#: while another process holds it, so the settings file has one writer (rule 10).
LOCK_NAME = 'run.lock'


def lock_path(home):
    return os.path.join(home, LOCK_NAME)


class RunLock:
    """A lock on a file in the connector's home, held by `run` while it runs. The system holds
    it: a process that ends however it ends lets it go, so a crash never leaves the connector
    locked. `fcntl.flock` where the system has it, else Windows' `msvcrt.locking` (the
    connector runs wherever Python does)."""

    def __init__(self, path):
        self.path = path
        self._handle = None

    def take(self):
        """True when the lock is now this object's; False when another holds it, or the file
        cannot be opened (a folder that cannot be written)."""
        if self._handle is not None:
            return True
        try:
            directory = os.path.dirname(self.path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            handle = open(self.path, 'a+b')
        except OSError:
            return False
        try:
            _lock(handle)
        except OSError:
            handle.close()
            return False
        self._handle = handle
        return True

    def release(self):
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            _unlock(handle)
        except OSError:
            pass
        handle.close()

    @classmethod
    def held_elsewhere(cls, path):
        """Does another process (or another lock object) hold it now?"""
        probe = cls(path)
        if probe.take():
            probe.release()
            return False
        return os.path.exists(path)


def _lock(handle):
    if fcntl is None:                       # Windows
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        return
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(handle):
    if fcntl is None:                       # Windows
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        return
    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def token_pairing(token):
    """The pairing a token names, `{"group", "paired_at"}`, read from its payload (the
    relay's tokens are itsdangerous' URL-safe form: JSON, compressed with zlib behind a
    leading dot when that is shorter, then a dot and the signature); None when the token
    names none. The signature is never checked: only the relay can, and the connector reads
    only its own token. The pair answer does not say the pairing, so this is where the
    connector learns the `paired_at` a `403 removed` names and its next offer carries."""
    if not isinstance(token, str) or not token:
        return None
    compressed = token.startswith('.')
    body = token[1:] if compressed else token
    payload, dot, _signature = body.partition('.')
    if not dot or not payload:
        return None
    try:
        data = base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4))
        if compressed:
            data = zlib.decompress(data)
        claims = json.loads(data.decode('utf-8'))
    except (ValueError, zlib.error, UnicodeDecodeError):
        return None
    if not isinstance(claims, dict):
        return None
    group, paired = claims.get('group'), claims.get('paired')
    if not (isinstance(group, str) and group and isinstance(paired, str) and paired):
        return None
    return {'group': group, 'paired_at': paired}
