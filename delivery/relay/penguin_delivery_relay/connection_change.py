"""A connection change, the relay's half (README-details.md, "A connection change";
contracts/relay-caller.md, "A connection change in the relay's memory").

A user enters a new access code or IP address on the page; the relay holds it in its memory
only, for the connector to collect at its next sync, and keeps what the connector reports of
it. Never in a record, a line or an answer to a page: the values live in `Change.values` until
the connector names the change's id, or until the change ends, and nothing else of this module
holds them.

Free of Flask imports and of the store, so it unit-tests alone.
"""

import re
import secrets
from dataclasses import dataclass, field
from typing import Optional

from . import kinds
from . import outage as og

#: A connection change's id: `c` and sixteen lowercase hexadecimal digits.
CHANGE_ID_RE = re.compile(r'c[0-9a-f]{16}')
#: A printer's id: `p` and sixteen lowercase hexadecimal digits.
PRINTER_ID_RE = re.compile(r'p[0-9a-f]{16}')
#: The connection values, in the order a change names them.
VALUES = ('access_code', 'address')
#: The connection values of a Prusa, and every value a change can hold.
PRUSA_VALUES = kinds.VALUES[kinds.PRUSA]
ALL_VALUES = ('access_code',) + PRUSA_VALUES
#: The results a connector reports for a value; `pending` is the one that is not final.
RESULTS = ('applied', 'rejected', 'pending', 'address_silent', 'address_other_serial',
           'not_this_printer', 'not_prusalink')
PENDING = 'pending'
#: The states of a change, and the ones it has ended in.
SENDING, COLLECTED, DONE = 'sending', 'collected', 'done'
NOT_COLLECTED, FORGOTTEN, TOO_OLD = 'not_collected', 'forgotten', 'too_old'
ENDED = frozenset({DONE, NOT_COLLECTED, FORGOTTEN, TOO_OLD})

#: An access code: 4 to 32 characters, each printable ASCII other than the space.
ACCESS_CODE_RE = re.compile(r'[!-~]{4,32}')
#: A host name: 1 to 253 letters, digits, dots and hyphens.
HOST_NAME_RE = re.compile(r'[A-Za-z0-9.-]{1,253}')
#: Digits and dots only: an IPv4 address in dotted form, or nothing (never a host name).
DIGITS_AND_DOTS_RE = re.compile(r'[0-9.]+')
#: The simulated printer's address: a host and its MQTT and FTPS ports (the connector's
#: additions._WITH_PORTS reads the same form).
WITH_PORTS_RE = re.compile(r'(?P<host>[A-Za-z0-9.-]{1,253}):(?P<mqtt>[0-9]{1,5}),'
                           r'(?P<ftps>[0-9]{1,5})')


#: A Prusa's address with PrusaLink's port.
WITH_PORT_RE = re.compile(r'(?P<host>[A-Za-z0-9.-]{1,253}):(?P<port>[0-9]{1,5})')
#: PrusaLink's own rule for a username (0.8.1), and the most characters of either value taken.
MIN_USERNAME_CHARS, MAX_PRUSA_CHARS = 3, 256


def new_id():
    return 'c' + secrets.token_hex(8)


def access_code_refusal(value):
    """The rule an access code broke, in words that hold neither the value nor its length;
    None when it is one."""
    if not isinstance(value, str):
        return 'the access code is not a text'
    if not ACCESS_CODE_RE.fullmatch(value):
        return ('an access code is 4 to 32 characters, each printable ASCII other than the '
                'space')
    return None


def address_refusal(value):
    """The rule an address broke, in words that hold neither the value nor its length; None
    when it is an IPv4 address in dotted form, an IPv6 address or a host name. A text of
    digits and dots that is no IPv4 address is refused: it is a mistyped IP address, never a
    host name. The simulated printer's form, an IPv4 address or host name and its two ports
    (`host:mqtt,ftps`, each port 1 to 65535), is one too: a printer connector takes the ports
    only from a front server that is not hosted, and from a hosted one the host alone."""
    if not isinstance(value, str):
        return 'the IP address is not a text'
    with_ports = WITH_PORTS_RE.fullmatch(value)
    if with_ports is not None and all(0 < int(with_ports[port]) < 65536
                                      for port in ('mqtt', 'ftps')):
        value = with_ports['host']
    if og.ip_of(value) is not None and '%' not in value:     # the connector reads no zone
        return None
    if HOST_NAME_RE.fullmatch(value) and not DIGITS_AND_DOTS_RE.fullmatch(value):
        return None
    return ('an IP address is four numbers from 0 to 255 joined by dots, an IPv6 address, or '
            'a host name of letters, digits, dots and hyphens')


def prusa_address_refusal(value):
    """The rule a Prusa's address broke, in words that hold neither the value nor its length;
    None when it is an address `address_refusal` takes, with `:<port>` after an IPv4 address or
    a host name when PrusaLink is not on port 80."""
    if not isinstance(value, str) or ',' in value:
        return 'the IP address is not one'
    with_port = WITH_PORT_RE.fullmatch(value)
    if with_port is not None and 0 < int(with_port['port']) < 65536:
        value = with_port['host']
    return address_refusal(value)


def username_refusal(value):
    """The rule a PrusaLink username broke, in one word; None when it is one."""
    if not isinstance(value, str) or len(value) < MIN_USERNAME_CHARS:
        return 'too_short'
    if len(value) > MAX_PRUSA_CHARS:
        return 'too_long'
    if ':' in value or '"' in value or not value.isprintable():
        return 'character'
    return None


def password_refusal(value):
    """The rule a PrusaLink password broke, in one word; None when it is one."""
    if not isinstance(value, str) or not value:
        return 'empty'
    return 'too_long' if len(value) > MAX_PRUSA_CHARS else None


def prusa_refusal(values):
    """(code, detail) refusing the typed values of a Prusa, the first wrong of those given in
    the order of PRUSA_VALUES, or None."""
    for name, refusal, code in (('address', prusa_address_refusal, 'delivery.address_invalid'),
                                ('username', username_refusal, 'delivery.username_invalid'),
                                ('password', password_refusal, 'delivery.password_invalid')):
        why = refusal(values[name]) if name in values else None
        if why is not None:
            return code, why
    return None


@dataclass
class Change:
    """One connection change of one printer, in the relay's memory."""

    id: str
    printer: str                    # the printer's id
    connector: str
    serial: Optional[str]           # the paired printer's serial number, as last known
    names: tuple                    # the values' names, in the order of VALUES or PRUSA_VALUES
    values: Optional[dict] = field(repr=False)
    by: dict = field(default_factory=dict)      # {"user_key", "name"}
    asked_at: float = 0.0
    state: str = SENDING
    results: dict = field(default_factory=dict)
    other_serial_end: Optional[str] = None
    ended_at: Optional[float] = None
    #: The connector's run that collected it.
    collected_boot: Optional[str] = None

    @property
    def ended(self):
        return self.state in ENDED

    def end(self, state, now):
        """End it in `state`: its values forgotten."""
        self.state = state
        self.values = None
        self.ended_at = now

    def shown(self, user_key, stamp):
        """The printer object's `connection_change`, as this user reads it, `asked_at` written
        by `stamp`: never a value."""
        return {'id': self.id, 'state': self.state,
                'results': {name: self.results.get(name) for name in self.names},
                'by': {'name': self.by.get('name'), 'you': self.by.get('user_key') == user_key},
                'asked_at': stamp(self.asked_at), 'other_serial_end': self.other_serial_end}

    def for_sync(self):
        """The sync answer's `connection_change`: the one place a value leaves the relay."""
        return {'id': self.id, 'printer': self.serial, 'values': dict(self.values or {})}


def read_report(value):
    """The sync body's `connection_change`, `(id, results, other_serial_end)`, or None when it
    is not of the contract's form. Each result is kept only when it is one of RESULTS."""
    if not isinstance(value, dict):
        return None
    change_id = value.get('id')
    if not isinstance(change_id, str) or not CHANGE_ID_RE.fullmatch(change_id):
        return None
    results = value.get('results')
    results = results if isinstance(results, dict) else {}
    kept = {name: og.choice(results.get(name), RESULTS) for name in ALL_VALUES if name in results}
    return change_id, kept, og.serial_end(value.get('other_serial_end'))


def take_results(change, results, other_serial_end):
    """Take a connector's results into the change. Returns whether anything changed: a result
    it did not hold, or a final result in place of `pending`. A final result is never
    replaced."""
    changed = False
    for name in change.names:
        result = results.get(name)
        current = change.results.get(name)
        if result is None or result == current:
            continue
        if current is not None and current != PENDING:
            continue
        change.results[name] = result
        changed = True
    if other_serial_end is not None and change.other_serial_end != other_serial_end \
            and 'address_other_serial' in change.results.values():
        change.other_serial_end = other_serial_end
        changed = True
    return changed


def all_final(change):
    return all(change.results.get(name) not in (None, PENDING) for name in change.names)
