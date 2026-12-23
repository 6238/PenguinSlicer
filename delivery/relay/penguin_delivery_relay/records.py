"""The relay's records in the store (contracts/relay-caller.md, "The relay's records"): their
names, their times, and reading one with its format checked.

Two kinds, each one JSON object carrying `format`: the paired-printer record,
`printer/paired/<group>.json`, and a delivery job's record,
`printer/deliveries/<group>/<delivery>.json`. The relay reads every format up to its own
(FORMAT) and refuses one it does not know.
"""

import copy
import hashlib
import json
import marshal
import re
from datetime import datetime, timezone

#: The format of every record this relay writes, and the highest it reads.
FORMAT = 1

PAIRED_PREFIX = 'printer/paired/'
DELIVERIES_PREFIX = 'printer/deliveries/'

#: A group's id used as it is in a record's name when it is made of these characters only;
#: any other id is named by `g` and the SHA-256 of its text, so that every name is one the
#: store takes. The record itself always holds the id as given.
_PLAIN_GROUP = re.compile(r'[A-Za-z0-9_-]{1,200}')


class Unreadable(Exception):
    """A record that is not a JSON object, or of a format this relay does not read."""


def copied(document):
    """A copy of plain data (what JSON holds: a record, a report, a part of one) that shares no
    object or list with it.
    Each sync copies some forty of them, so this is `copy.deepcopy` by way of `marshal`, which
    takes a fifth of the time; what `marshal` does not take is given to `copy.deepcopy`."""
    try:
        return marshal.loads(marshal.dumps(document))
    except ValueError:
        return copy.deepcopy(document)


def group_part(group):
    if _PLAIN_GROUP.fullmatch(group):
        return group
    return 'g' + hashlib.sha256(group.encode('utf-8')).hexdigest()


def paired_name(group):
    return f'{PAIRED_PREFIX}{group_part(group)}.json'


def deliveries_prefix(group):
    return f'{DELIVERIES_PREFIX}{group_part(group)}/'


def delivery_name(group, delivery):
    return f'{deliveries_prefix(group)}{delivery}.json'


def stamp(seconds):
    """Seconds since the epoch as RFC 3339 in UTC, to the second."""
    if seconds is None:
        return None
    moment = datetime.fromtimestamp(int(seconds), tz=timezone.utc)
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def seconds_of(text):
    """An RFC 3339 time in UTC back to seconds since the epoch, or None."""
    if text is None:
        return None
    if not isinstance(text, str):
        raise Unreadable(f'a time that is not a string: {text!r:.40}')
    try:
        moment = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError as error:
        raise Unreadable(f'a time that cannot be read: {text!r:.40}') from error
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.timestamp()


def encode(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':')).encode('utf-8')


def decode(data, *, kind):
    """The record in `data`, or Unreadable naming what is wrong with it."""
    try:
        record = json.loads(data)
    except (ValueError, UnicodeDecodeError) as error:
        raise Unreadable(f'{kind} is not JSON: {error}') from error
    if not isinstance(record, dict):
        raise Unreadable(f'{kind} is not a JSON object')
    version = record.get('format')
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise Unreadable(f'{kind} has no format number')
    if version > FORMAT:
        raise Unreadable(f'{kind} is of format {version}; this relay reads up to {FORMAT}')
    return record


def code_hash(code):
    """The SHA-256 of a normalised pairing code, as the paired-printer record keeps it."""
    return hashlib.sha256(code.encode('ascii')).hexdigest()


def key_fingerprint(key):
    """Which secret key a token was issued under: the first sixteen hexadecimal digits of
    the SHA-256 of the key."""
    return hashlib.sha256(key).hexdigest()[:16]
