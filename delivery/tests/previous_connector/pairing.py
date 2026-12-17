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

import json
import os
import re
import secrets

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
