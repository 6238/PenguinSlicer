"""The printer's own words for its faults: a printer's codes looked up in its model's table.

The tables are in `fault_tables/<prefix>.json`, one for each model of Bambu Lab printer,
taken from Orca's repository by `make -C delivery fault-tables` at the tag in this package's
`pyproject.toml`: `{"orca", "print_error": {"<8 hex>": message}, "health": {"<16 hex>":
message}}`. The prefix is the first three characters of the printer's serial number.
Which field of the printer's report carries the code the printer's screen shows is
believed, not seen, so this module takes keys and does not choose the field.
"""
import json
import re
import threading
from importlib import resources

# The codes Orca's tables word as a cancelling ("The task was canceled.", "Printing was
# cancelled."): the sign of a stop, not a fault.
STOP_KEYS = frozenset({'0300400C', '0500400E'})

#: PenguinSlicer's own words beside a fault, by its key: what the printer's sentence does not
#: say, and what was seen to be the case. Each is ours, never the printer's (the page shows it
#: apart from the printer's sentence), and each row names when it was seen.
#: - 05008086: on Sat 2026-12-05 the H2S paused with "Toolhead Camera is dirty..." while a
#:   part from the print before was still on the plate.
HINTS = {
    '05008086': ('This can also mean that something is still on the plate.', 'Sat 2026-12-05'),
}

MESSAGE_LIMIT = 400
_PREFIX = re.compile(r'[0-9A-Z]{3}')
_LINE_BREAK = re.compile(r'\r\n|\r|\n')
_U32 = 2 ** 32

_tables = {}
_lock = threading.Lock()


def _u32(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < _U32


def print_error_key(value):
    """The printer's error of the print (`print_error`), signed or unsigned, as eight capital
    hexadecimal digits of the unsigned value; None for 0 or anything but a 32-bit integer."""
    if not isinstance(value, int) or isinstance(value, bool):
        return None
    if -(2 ** 31) <= value < 0:
        value += _U32
    if not _u32(value) or value == 0:
        return None
    return f'{value:08X}'


def level(code):
    """A health report's level: the high half of its code, kept only when below 5, else 0."""
    found = code >> 16
    return found if found < 5 else 0


def health_key(attr, code):
    """Orca's key of a health report (`hms` entry): module, module number and part of `attr`
    (bits 24-31, 16-23, 8-15), five zeros, the level, the message code (`code & 0xFFFF`);
    None unless both are unsigned 32-bit integers."""
    if not (_u32(attr) and _u32(code)):
        return None
    return (f'{(attr >> 24) & 0xFF:02X}{(attr >> 16) & 0xFF:02X}{(attr >> 8) & 0xFF:02X}'
            f'00000{level(code):X}{code & 0xFFFF:04X}')


def most_serious(entries):
    """The `(attr, code)` of the most serious of a printer's health reports: the lowest
    level from 1 to 4, the first of equals; level 0 last. An entry that is not an object of
    two such integers is passed over. None when none is left."""
    if not isinstance(entries, list):
        return None
    best = None
    for item in entries:
        if not isinstance(item, dict):
            continue
        attr, code = item.get('attr'), item.get('code')
        if not (_u32(attr) and _u32(code)):
            continue
        rank = level(code) or 5
        if best is None or rank < best[0]:
            best = (rank, attr, code)
    return None if best is None else (best[1], best[2])


def shown(key):
    """A key as a person reads it: groups of four joined by hyphens (`0500-8061`)."""
    return '-'.join(key[i:i + 4] for i in range(0, len(key), 4))


def _read(prefix):
    """The table for a prefix as stored, or None when there is none."""
    entry = resources.files(__package__) / 'fault_tables' / f'{prefix}.json'
    try:
        return json.loads(entry.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None


def _table(prefix):
    with _lock:
        if prefix not in _tables:
            _tables[prefix] = _read(prefix)
        return _tables[prefix]


def forget_tables():
    """Drop the tables read so far (for the tests)."""
    with _lock:
        _tables.clear()


def hint(key):
    """PenguinSlicer's own words beside a fault's key (HINTS), or None."""
    found = HINTS.get(key) if isinstance(key, str) else None
    return found[0] if found else None


def message(serial, key):
    """The printer's own words for a key, from the table of the model the serial number
    names; None for no table, no entry or an empty message. Line breaks become spaces and
    the text is cut to MESSAGE_LIMIT characters."""
    if not isinstance(serial, str) or not isinstance(key, str):
        return None
    prefix = serial[:3].upper()
    if not _PREFIX.fullmatch(prefix):
        return None
    table = _table(prefix)
    if table is None:
        return None
    part = {8: 'print_error', 16: 'health'}.get(len(key))
    words = table.get(part, {}).get(key) if part else None
    if not words:
        return None
    return _LINE_BREAK.sub(' ', words)[:MESSAGE_LIMIT]
