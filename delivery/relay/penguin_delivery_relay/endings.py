"""The last print's ending (contracts/relay-caller.md, "The last print's ending"): what the
paired-printer record's `last_ending` holds, the three rules it is taken by, whether one
ending replaces the one the record holds, and the printer object's `last_ending` made from it.

Plain data in, plain data out: no clock, no store, no lock. The relay (service.py) decides
when an ending is read and writes it; this module says what it is.

| Rule | When |
|---|---|
| `delivery_job` | A delivery job of the pairing that holds now ended as a print: `done`; `cancelled` with `stopped_by` (`stopped`); `failed` after its start was sent; `stopped_following`; `given_up` |
| `seen_at_printer` | A print the relay saw going with no delivery job going, seen to end |
| `printer_word` | The printer reports `FAILED` and the record knows no ending, or one it contradicts (`done`, `stopped_following`, `given_up`) |
"""

import hashlib
from typing import Optional

from . import faults
from . import records as rec
from .contract import via_of

DELIVERY_JOB, SEEN_AT_PRINTER, PRINTER_WORD = 'delivery_job', 'seen_at_printer', 'printer_word'
RULES = frozenset({DELIVERY_JOB, SEEN_AT_PRINTER, PRINTER_WORD})
#: How a print ended, as `last_ending.ended` says it; the first three alone can be news.
ENDED = frozenset({'done', 'failed', 'stopped', 'stopped_following', 'given_up'})
#: The endings the printer's `FAILED` contradicts: the printer's word replaces them.
CONTRADICTED = frozenset({'done', 'stopped_following', 'given_up'})
#: The record's keys of an ending, in the contract's order.
KEYS = ('id', 'rule', 'ended', 'from_penguinslicer', 'sender', 'description', 'delivery',
        'stopped_by', 'printer_fault', 'layer', 'total_layers', 'ended_at', 'ended_after')


def new_id(group, connector, paired_at, print_name, previous_id):
    """The id of an ending the relay saw at the printer: `e` and sixteen lowercase hexadecimal
    digits, taken from the pairing, the print's name and the id of the ending the record held
    when the print was first seen going. So two relays that saw the same print give it one id,
    and each print gives a new one: the next print's previous ending is this one."""
    text = '\x1f'.join(str(part) for part in (group, connector, paired_at, print_name or '',
                                              previous_id or 'none'))
    return 'e' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _figure(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _fault(found):
    """A fault as the record keeps it: `{"code", "message", "kind"}`, the hint left out (it
    is added afresh at each answer); None for anything else."""
    if not isinstance(found, dict) or not isinstance(found.get('code'), str):
        return None
    return {'code': found['code'], 'message': found.get('message')
            if isinstance(found.get('message'), str) else None,
            'kind': found.get('kind') if found.get('kind') in ('print_error', 'health')
            else 'print_error'}


def _user(found):
    """`{"user_key", "name"}` of a record's sender or stopper, with their `via` when it has
    one, or None."""
    if not isinstance(found, dict) or not isinstance(found.get('user_key'), str):
        return None
    return {'user_key': found['user_key'],
            'name': found.get('name') if isinstance(found.get('name'), str) else None,
            **via_of(found)}


def _stopped_by(found):
    """A stop's `stopped_by` as the record keeps it, or None."""
    if not isinstance(found, dict):
        return None
    if found.get('kind') == 'printer':
        return {'kind': 'printer'}
    if found.get('kind') == 'user':
        user = _user(found) or {'user_key': None, 'name': found.get('name')}
        return {'kind': 'user', **user}
    return None


def from_delivery(record, ended, final, *, end_read_at, going_at, finished_at):
    """The ending of a delivery job that ended (`delivery_job`), or None when it was no print:
    a cancel before the start (`cancelled` without `stopped_by`), or a send that failed before
    its start was sent. `ended` is the record's word (`done`, `failed`, `cancelled`,
    `stopped_following`, `given_up`), `final` its final progress report. The times: `ended_at`
    when the relay first read the end (the start of its wait for a cancelling code), or when
    the delivery job ended when the printer showed no end (a print stop with the print gone,
    a following stopped); `ended_after` the last moment the relay saw the print going, None
    when this process never did."""
    final = final if isinstance(final, dict) else {}
    stopped_by = None
    if ended == 'cancelled':
        stopped_by = _stopped_by(final.get('stopped_by') or record.get('stopped_by'))
        if stopped_by is None:
            return None
        ended = 'stopped'
    elif ended == 'failed' and record.get('start_sent_at') is None:
        return None
    if ended not in ENDED:
        return None
    if ended in ('stopped_following', 'given_up') or end_read_at is None:
        at = finished_at
    else:
        at = end_read_at
    return {
        'id': record['id'], 'rule': DELIVERY_JOB, 'ended': ended, 'from_penguinslicer': True,
        'sender': _user(record.get('sender')),
        'description': record.get('description') if isinstance(record.get('description'), str)
        else None,
        'delivery': record['id'],
        'stopped_by': stopped_by,
        'printer_fault': _fault(final.get('printer_fault')) if ended == 'failed' else None,
        'layer': _figure(final.get('layer')),
        'total_layers': _figure(final.get('total_layers')),
        'ended_at': rec.stamp(at),
        'ended_after': rec.stamp(going_at) if going_at is not None else None,
    }


def seen_at_printer(ending_id, ended, *, stopped_by, fault, layer, total_layers, ended_at,
                    ended_after, job=None):
    """The ending of a print the relay saw going and ending at the printer
    (`seen_at_printer`). `job`: the record of the delivery job whose following ended
    (`stopped_following` or `given_up`) that the print's name carries, whose sender it keeps."""
    from_us = job is not None
    return {
        'id': ending_id, 'rule': SEEN_AT_PRINTER, 'ended': ended,
        'from_penguinslicer': from_us,
        'sender': _user(job.get('sender')) if from_us else None,
        'description': job.get('description') if from_us
        and isinstance(job.get('description'), str) else None,
        'delivery': job['id'] if from_us else None,
        'stopped_by': _stopped_by(stopped_by) if ended == 'stopped' else None,
        'printer_fault': _fault(fault) if ended == 'failed' else None,
        'layer': _figure(layer), 'total_layers': _figure(total_layers),
        'ended_at': rec.stamp(ended_at), 'ended_after': rec.stamp(ended_after),
    }


def printer_word(ended, fault):
    """The printer's word alone (`printer_word`): `stopped`, or `failed` with its fault or
    none; no time, no layer, no id."""
    return {
        'id': None, 'rule': PRINTER_WORD, 'ended': ended, 'from_penguinslicer': None,
        'sender': None, 'description': None, 'delivery': None, 'stopped_by': None,
        'printer_fault': _fault(fault) if ended == 'failed' else None,
        'layer': None, 'total_layers': None, 'ended_at': None, 'ended_after': None,
    }


def readable(ending) -> Optional[dict]:
    """The record's ending when it has the contract's form (a relay of after may add keys,
    which are left out), else None: a record of before has none."""
    if not isinstance(ending, dict) or ending.get('ended') not in ENDED \
            or ending.get('rule') not in RULES:
        return None
    try:
        rec.seconds_of(ending.get('ended_at'))
        rec.seconds_of(ending.get('ended_after'))
    except rec.Unreadable:
        return None
    if ending.get('id') is not None and not isinstance(ending.get('id'), str):
        return None
    return {key: ending.get(key) for key in KEYS}


def _code(ending):
    return (ending.get('printer_fault') or {}).get('code')


def replaces(current, new, now) -> bool:
    """Does `new` take the record's place of `current` (the record's, or None), at `now`
    (seconds since the epoch)? The latest ending wins whichever rule gave it, each written
    once: one of the same id is the same ending; the printer's word replaces only no ending,
    one it contradicts, or its own word of another ending or fault; an ending that ended
    before the one held does not, unless the one held lies after `now` (a clock stepped back
    or a damaged record), which would otherwise hold back every later ending."""
    current = readable(current)
    if current is None:
        return True
    if new['rule'] == PRINTER_WORD:
        if current['rule'] == PRINTER_WORD:
            return (current['ended'], _code(current)) != (new['ended'], _code(new))
        return current['ended'] in CONTRADICTED
    if current['id'] is not None and current['id'] == new['id']:
        return False
    held, given = rec.seconds_of(current['ended_at']), rec.seconds_of(new['ended_at'])
    if held is None or given is None or held > now:
        return True
    return given >= held


def for_page(ending, user_key, now):
    """The printer object's `last_ending` for the user `user_key`, from the record's: `you`
    decided by user key, the hint added afresh, `ended_age_s` as of `now`; None when the
    record holds none it can read."""
    ending = readable(ending)
    if ending is None:
        return None
    sender = ending['sender'] if isinstance(ending['sender'], dict) else None
    stopped_by = ending['stopped_by'] if isinstance(ending['stopped_by'], dict) else None
    if stopped_by is not None and stopped_by.get('kind') == 'user':
        stopped_by = {'kind': 'user', 'name': stopped_by.get('name'),
                      'you': stopped_by.get('user_key') == user_key, **via_of(stopped_by)}
    elif stopped_by is not None:
        stopped_by = {'kind': 'printer'}
    fault = _fault(ending['printer_fault'])
    if fault is not None:
        hint = faults.hint(fault['code'].replace('-', ''))
        if hint is not None:
            fault['hint'] = hint
    ended_at = rec.seconds_of(ending['ended_at'])
    return {
        'id': ending['id'],
        'ended': ending['ended'],
        'from_penguinslicer': ending['from_penguinslicer']
        if isinstance(ending['from_penguinslicer'], bool) else None,
        'sender': {'name': sender.get('name'), 'you': sender.get('user_key') == user_key,
                   **via_of(sender)}
        if sender is not None else None,
        'description': ending['description'] if isinstance(ending['description'], str)
        else None,
        'delivery': ending['delivery'] if isinstance(ending['delivery'], str) else None,
        'stopped_by': stopped_by,
        'printer_fault': fault,
        'layer': _figure(ending['layer']),
        'total_layers': _figure(ending['total_layers']),
        'ended_at': ending['ended_at'],
        'ended_after': ending['ended_after'],
        'ended_age_s': max(0, int(now - ended_at)) if ended_at is not None else None,
    }


def log_fields(group, connector, ending, given, health):
    """The fields of a `printer_ending` line: the ending, and what the printer reported when
    the relay read it (`given`: printer_reading.Reading.given; `health`: its health reports)."""
    given = given or {}
    return {
        'group': group, 'connector': connector,
        'ending_id': ending['id'], 'rule': ending['rule'], 'ended': ending['ended'],
        'from_penguinslicer': ending['from_penguinslicer'], 'delivery': ending['delivery'],
        'stopped_by': (ending['stopped_by'] or {}).get('kind'),
        'printer_fault': _code(ending),
        'ended_at': ending['ended_at'], 'ended_after': ending['ended_after'],
        'main_state': given.get('main_state'), 'print_error': given.get('print_error'),
        'fail_reason': given.get('fail_reason'),
        'health': [{'code': fault.code_shown, 'level': fault.level} for fault in health],
    }
