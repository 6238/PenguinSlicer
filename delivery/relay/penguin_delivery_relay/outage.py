"""A printer that cannot be connected to, the relay's reading (README-details.md, "A printer
that cannot be connected to"; contracts/connector-relay.md and contracts/relay-caller.md,
"A printer that cannot be connected to").

What a connector's sync says of an outage is kept only in the forms the contract fixes: each
name from its list, each count a plain whole number, each address a private IP address, a host
name or the word `public`, so that nothing a connector sends grows the snapshot or reaches a
page as it was sent. And the outage of the printer object is made here from what was kept, its
ages moved on to the moment of the answer.

Free of Flask imports and of the relay's memory, so it unit-tests alone.
"""

import hashlib
import ipaddress
import unicodedata

#: The cases a connector decides (the design's table, `connector_offline` being the relay's).
CASES = ('access_code_rejected', 'connected_no_status', 'connector_computer_moved',
         'other_device', 'blocked_on_computer', 'printer_not_accepting', 'no_answer',
         'not_known', 'prusalink_without_printer')
#: The relay's own case, whenever the printer object's state is `offline`.
CONNECTOR_OFFLINE = 'connector_offline'
#: The relay's own case for a printer whose connector synced without `several_printers`.
CONNECTOR_NEEDS_RESTART = 'connector_needs_restart'
#: The relay's own case for a Prusa whose connector synced without `prusa_link`.
CONNECTOR_LACKS_KIND = 'connector_lacks_kind'
#: The case of an `unreachable` snapshot that says none (a connector of before).
NOT_KNOWN = 'not_known'
REASONS = ('timeout', 'refused', 'tls', 'access_code', 'no_route', 'name', 'other')
PORTS = ('open', 'refused', 'silent', 'no_route', 'not_read')
PINGS = ('answered', 'silent', 'not_read')
DEVICES = ('printer', 'other', 'none', 'not_read')
LAST_MESSAGE_FROM = ('run', 'file', 'pair')
FOUND_BY = ('typed', 'discovered', 'entered', 'searched')
#: The found_by of an address that has an age (`found_age_s`).
FOUND_WITH_AGE = ('entered', 'searched')
#: A followed printer's notice lasts this long.
FOLLOWED_FOR_S = 24 * 60 * 60

#: The longest address kept: a host name's longest.
MAX_ADDRESS_CHARS = 253
#: The longest system name kept (telemetry's `platform.os`).
MAX_OS_CHARS = 64
#: The largest count or age kept.
MAX_COUNT = 10 ** 9
#: The word an IP address that is not private travels as.
PUBLIC = 'public'

#: The private ranges of the contract's rule of addresses.
PRIVATE = tuple(ipaddress.ip_network(net) for net in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '127.0.0.0/8',
    'fc00::/7', 'fe80::/10', '::1/128'))


def is_private(address):
    """Is this IP address one of the private ranges the contract names?"""
    return any(address.version == net.version and address in net for net in PRIVATE)


def ip_of(text):
    """The IP address `text` is in its plain form (IPv4 dotted, or IPv6), else None."""
    try:
        return ipaddress.ip_address(text)
    except ValueError:
        return None


def _plain(text, limit):
    """Text with control, format and direction characters removed, trimmed and cut."""
    kept = ''.join(ch for ch in text[:limit * 4] if not unicodedata.category(ch).startswith('C'))
    return kept.strip()[:limit]


def address(value):
    """An address as the relay keeps it: an IP address only when it is a private one, else the
    word `public`; a host name as sent, cut to MAX_ADDRESS_CHARS; None for anything else."""
    if not isinstance(value, str):
        return None
    text = _plain(value, MAX_ADDRESS_CHARS)
    if not text:
        return None
    if text == PUBLIC:
        return PUBLIC
    ip = ip_of(text)
    if ip is not None:
        return str(ip) if is_private(ip) else PUBLIC
    return text


def count(value):
    """A whole number from 0 to MAX_COUNT, else None (a bool is not one)."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_COUNT:
        return None
    return value


def choice(value, allowed):
    return value if isinstance(value, str) and value in allowed else None


def flag(value):
    return value if isinstance(value, bool) else None


def serial_end(value):
    """The last 4 characters of a serial number, letters and digits only, else None."""
    if not isinstance(value, str):
        return None
    kept = ''.join(ch for ch in value if ch.isascii() and ch.isalnum())
    return kept[-4:] or None


def system(value):
    """The computer's system name, as telemetry's `platform.os`, cut to MAX_OS_CHARS."""
    if not isinstance(value, str):
        return None
    return _plain(value, MAX_OS_CHARS) or None


def read_outage(value):
    """The snapshot's `outage` as the relay keeps it, every key present, or None when it is
    not an object. A case off its list is `not_known`; any other value off its form is
    `null`, and a port that is not one of the five is `not_read`."""
    if not isinstance(value, dict):
        return None
    ports = value.get('ports')
    computer = value.get('computer')
    search = value.get('search')
    ping = choice(value.get('ping'), PINGS)
    return {
        'case': choice(value.get('case'), CASES) or NOT_KNOWN,
        'case_age_s': count(value.get('case_age_s')),
        'last_message_age_s': count(value.get('last_message_age_s')),
        'last_message_from': choice(value.get('last_message_from'), LAST_MESSAGE_FROM),
        'tries': count(value.get('tries')),
        'last_try_age_s': count(value.get('last_try_age_s')),
        'last_try_took_s': count(value.get('last_try_took_s')),
        'last_reason': choice(value.get('last_reason'), REASONS),
        'rejected_age_s': count(value.get('rejected_age_s')),
        'ports': {name: choice(ports.get(name), PORTS) or 'not_read'
                  for name in ('status_port', 'file_port')} if isinstance(ports, dict) else None,
        'ping': ping,
        'ping_ms': count(value.get('ping_ms')) if ping == 'answered' else None,
        'device': choice(value.get('device'), DEVICES),
        # No address and no character of another serial number is kept (several printers'
        # details, "What is kept where"): the keys stay, null, for the printer object of
        # `GET /api/printer` as built.
        'computer': {
            'address_now': None,
            'address_then': None,
            'same_network': flag(computer.get('same_network')),
            'same_router': flag(computer.get('same_router')),
        } if isinstance(computer, dict) else None,
        'other_serial_end': None,
        'search': {
            'age_s': count(search.get('age_s')),
            'addresses': count(search.get('addresses')),
            'found': flag(search.get('found')),
        } if isinstance(search, dict) else None,
    }


def read_followed(value):
    """The snapshot's `followed`, `{"from", "to", "age_s"}` with no address kept (`from` and
    `to` null), or None."""
    if not isinstance(value, dict):
        return None
    age = count(value.get('age_s'))
    if age is None:
        return None
    return {'from': None, 'to': None, 'age_s': age}


def read_printer(printer):
    """The three keys the snapshot's `printer` gains: `address` (never kept: null),
    `found_by` and `found_age_s` (only for `entered` and `searched`)."""
    found_by = choice(printer.get('found_by'), FOUND_BY)
    return {'address': None, 'found_by': found_by,
            'found_age_s': count(printer.get('found_age_s'))
            if found_by in FOUND_WITH_AGE else None}


def listed_outage(shown):
    """A printer object's `outage` as `GET /api/printers` lists it: its computer without
    addresses and no `other_serial_end` (contracts/wizard-front-server.md, To be built)."""
    if shown is None:
        return None
    shown = {key: value for key, value in shown.items() if key != 'other_serial_end'}
    if isinstance(shown.get('computer'), dict):
        shown['computer'] = {key: shown['computer'].get(key)
                             for key in ('same_network', 'same_router')}
    return shown


def listed_followed(shown):
    """A printer object's `followed` as `GET /api/printers` lists it: `{"age_s"}` only."""
    return None if shown is None else {'age_s': shown['age_s']}


def connector_case(case):
    """The outage of a printer its connector cannot serve as it is: the relay's own `case`,
    every other key null."""
    shown = dict.fromkeys(OBJECT_KEYS)
    shown['case'] = case
    return shown


# -- the printer object ----------------------------------------------------------------------

#: The outage of the printer object, every key, in the contract's order.
OBJECT_KEYS = ('case', 'case_age_s', 'lost_at', 'lost_at_least', 'last_message_from', 'tries',
               'last_try_age_s', 'last_try_took_s', 'last_reason', 'rejected_age_s', 'ports',
               'ping', 'ping_ms', 'device', 'computer', 'other_serial_end', 'search')


def _on(age, moved):
    return None if age is None else age + moved


def offline_object(lost_at, lost_at_least):
    """The outage of a printer object in the state `offline`: the relay's case, and the time
    of the last connection when the record holds one."""
    shown = dict.fromkeys(OBJECT_KEYS)
    shown['case'] = CONNECTOR_OFFLINE
    shown['lost_at'] = lost_at
    shown['lost_at_least'] = (bool(lost_at_least) if lost_at is not None else None)
    return shown


def unreachable_object(kept, moved, lost_at, lost_at_least):
    """The outage of a printer object in the state `unreachable`, from the snapshot's kept
    outage (None from a connector of before: `not_known`), every age moved on by `moved`
    whole seconds, with the time of the last connection."""
    shown = dict.fromkeys(OBJECT_KEYS)
    shown['case'] = NOT_KNOWN
    shown['lost_at'] = lost_at
    shown['lost_at_least'] = (bool(lost_at_least) if lost_at is not None else None)
    if kept is None:
        return shown
    for key in ('case', 'last_message_from', 'tries', 'last_try_took_s', 'last_reason',
                'ping', 'ping_ms', 'device', 'other_serial_end'):
        shown[key] = kept[key]
    for key in ('case_age_s', 'last_try_age_s', 'rejected_age_s'):
        shown[key] = _on(kept[key], moved)
    shown['ports'] = dict(kept['ports']) if kept['ports'] is not None else None
    shown['computer'] = dict(kept['computer']) if kept['computer'] is not None else None
    if kept['search'] is not None:
        shown['search'] = dict(kept['search'], age_s=_on(kept['search']['age_s'], moved))
    return shown


def followed_object(kept, moved):
    """The printer object's `followed`, its age moved on; None once 24 hours have passed."""
    if kept is None:
        return None
    age = kept['age_s'] + moved
    if age >= FOLLOWED_FOR_S:
        return None
    return dict(kept, age_s=age)


def printer_id(group, connector, paired_at):
    """The printer's id: `p` and the first sixteen hexadecimal digits of the SHA-256 of the
    paired-printer record's group, connector and `paired_at` joined by single spaces. Two
    relays give the same id from the same record; a new pairing gives a new one."""
    joined = f'{group} {connector} {paired_at}'
    return 'p' + hashlib.sha256(joined.encode('utf-8')).hexdigest()[:16]
