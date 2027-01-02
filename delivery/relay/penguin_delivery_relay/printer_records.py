"""The printer connector record and the printer record (contracts/relay-caller.md, To be built:
"The records"; docs/specs/2026-12-15-several-printers-design-details.md, "What is kept where"
and "Adding and removing across a restart"): their names in the store, the ids, the checks of
what a page types (names, serial numbers, nozzles) and the forms of a record, as pure
functions. The relay's service writes them; nothing here touches the store.

Every check of a typed value answers why it is refused in words that hold no part of the
value: no refusal, `detail` or line of an addition names a typed serial number, address or
access code, its length or its characters.
"""

import hashlib
import re
import secrets
import unicodedata

#: The records' folders in the store.
CONNECTORS_PREFIX = 'printer/connectors/'
PRINTERS_PREFIX = 'printer/printers/'

#: A printer's id, an addition's id and a history entry's id.
PRINTER_ID_RE = re.compile(r'p[0-9a-f]{16}')
ADDITION_ID_RE = re.compile(r'c[0-9a-f]{16}')
ENTRY_ID_RE = re.compile(r'[a-z0-9]{20}')
#: A save of a printer's form, the editing design's save identifier's form.
SAVE_ID_RE = ENTRY_ID_RE

#: The figures of several printers' details, "Figures and limits" (each *proposed* there and
#: settled as proposed). Kept here, not in RelaySettings, which another unit of the build
#: also changes; a test moves the clock past each.
MAX_CONNECTORS = 20
MAX_PRINTERS = 10
MAX_ADDITIONS = 5
ENDED_KEEP_S = 24 * 60 * 60.0
RESULT_LISTED_S = 10 * 60.0
MAX_NAME_CHARS = 40
MIN_SERIAL_CHARS, MAX_SERIAL_CHARS = 8, 32
MAX_NOZZLES = 8
#: The nozzle sizes the relay accepts in a printer's list; which flows a printer type has is
#: the page's, from the catalog. Bambu Lab's are 0.2, 0.4, 0.6 and 0.8, Prusa's the other three
#: and all of those but 0.2.
NOZZLE_DIAMETERS = (0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8)
FLOWS = ('standard', 'high_flow')

#: The states of each record.
CONNECTOR_STATES = ('paired', 'removed', 'moved')
PRINTER_STATES = ('adding', 'added', 'removing', 'ended')
#: The results of an addition (the sync body's `results.add`, the record's `result`).
ADDITION_RESULTS = ('applied', 'rejected', 'address_silent', 'address_other_serial',
                    'already_added', 'not_accepting', 'not_added', 'removed', 'not_prusalink',
                    'other_model', 'printer_not_told', 'prusalink_too_old')
#: What an ended record keeps: the contract's fields, and what `GET /api/printers` lists of
#: an addition whose result was written within its ten minutes (`result_at`, `existing`,
#: `added_by`, `asked_at`), never a typed value.
ENDED_KEYS = ('format', 'group', 'printer', 'addition', 'name', 'connector', 'removed_by',
              'removed_at', 'why', 'result', 'result_at', 'existing', 'added_by', 'asked_at')
#: The printer record's fields moved unchanged from the paired-printer record at the upgrade.
MOVED = ('last_ending', 'print_stop', 'printer_lost_at', 'printer_lost_at_least',
         'address_entered')

MODEL_PREFIX = 'Bambu Lab '
UNNAMED = 'Bambu Lab printer'
_SERIAL_RE = re.compile(r'[A-Za-z0-9]+')


def _group_part(group):
    from .records import group_part
    return group_part(group)


def connectors_prefix(group):
    return f'{CONNECTORS_PREFIX}{_group_part(group)}/'


def printers_prefix(group):
    return f'{PRINTERS_PREFIX}{_group_part(group)}/'


def connector_name(group, connector):
    return f'{connectors_prefix(group)}{connector}.json'


def printer_name(group, printer):
    return f'{printers_prefix(group)}{printer}.json'


def printer_id_for(group, addition):
    """The printer's id of an addition: `p` and the first 16 hexadecimal digits of the
    SHA-256 of `<group> <addition>`, so that every repeat of one press names one record."""
    return 'p' + hashlib.sha256(f'{group} {addition}'.encode('utf-8')).hexdigest()[:16]


def new_entry_id():
    """A history entry's id: 20 characters of `[a-z0-9]` from a cryptographic generator."""
    alphabet = 'abcdefghijklmnopqrstuvwxyz0123456789'
    return ''.join(secrets.choice(alphabet) for _ in range(20))


def name_refusal(value):
    """Why a typed name is refused, as `(variant, detail)` of `delivery.name_invalid`, or
    None: 1 to 40 characters after trimming, none a control, format or direction character."""
    if not isinstance(value, str):
        return 'empty', 'the name is not a text'
    kept = value.strip()
    if not kept:
        return 'empty', 'the name is empty after trimming'
    if any(unicodedata.category(ch).startswith('C') for ch in kept):
        return 'character', 'the name holds a control, format or direction character'
    if len(kept) > MAX_NAME_CHARS:
        return 'too_long', f'the name has more than {MAX_NAME_CHARS} characters'
    return None


def name_key(value):
    """A name as names are compared: trimmed and case folded."""
    return unicodedata.normalize('NFC', value.strip()).casefold()


def serial_refusal(value):
    """Why a typed serial number is refused, or None: 8 to 32 ASCII letters and digits. The
    words name the rule, never the value."""
    if (not isinstance(value, str) or not _SERIAL_RE.fullmatch(value)
            or not MIN_SERIAL_CHARS <= len(value) <= MAX_SERIAL_CHARS):
        return (f'a serial number has {MIN_SERIAL_CHARS} to {MAX_SERIAL_CHARS} ASCII letters '
                'and digits, and the one typed does not')
    return None


def serial_end(value):
    """The last 4 characters of a serial number, upper case."""
    return value[-4:].upper() if isinstance(value, str) and len(value) >= 4 else None


def long_model(model):
    """"Bambu Lab " and the model in the relay's short form, or None."""
    if not isinstance(model, str) or not model.strip():
        return None
    model = model.strip()
    return model if model.startswith(MODEL_PREFIX) else MODEL_PREFIX + model


def read_nozzle(value, *, flow_may_be_null=False):
    """A nozzle `{"diameter_mm", "flow"}` in the relay's form, or None when it is not one."""
    if not isinstance(value, dict):
        return None
    diameter, flow = value.get('diameter_mm'), value.get('flow')
    if isinstance(diameter, bool) or not isinstance(diameter, (int, float)):
        return None
    if flow not in FLOWS and not (flow_may_be_null and flow is None):
        return None
    return {'diameter_mm': round(float(diameter), 2), 'flow': flow}


def listed_nozzle(value):
    """A reported nozzle as a printer's list of nozzles holds it: a `null` flow as standard."""
    nozzle = read_nozzle(value, flow_may_be_null=True)
    if nozzle is None:
        return None
    return {'diameter_mm': nozzle['diameter_mm'], 'flow': nozzle['flow'] or 'standard'}


def nozzle_key(nozzle):
    return (nozzle['diameter_mm'], nozzle['flow'])


def nozzles_refusal(nozzles):
    """Why a list of nozzles a write would leave is refused (`delivery.nozzles_invalid`), or
    None: 1 to 8, each of a size the relay accepts, no High Flow at 0.2 mm."""
    if not nozzles:
        return 'the list of nozzles would be empty'
    if len(nozzles) > MAX_NOZZLES:
        return f'the list of nozzles would hold more than {MAX_NOZZLES}'
    for nozzle in nozzles:
        if nozzle['diameter_mm'] not in NOZZLE_DIAMETERS:
            return f'a nozzle of {nozzle["diameter_mm"]:g} mm is not a size PenguinSlicer slices for'
        if nozzle['diameter_mm'] == 0.2 and nozzle['flow'] == 'high_flow':
            return 'a 0.2 mm nozzle is standard only'
    return None


def ended(record):
    """The record as an ended record keeps it."""
    kept = {key: record.get(key) for key in ENDED_KEYS}
    for key in ('kind', 'moves', 'moved_from'):
        if record.get(key) is not None:
            kept[key] = record[key]
    kept['state'] = 'ended'
    return kept


def moves(record):
    """The count of the last move that wrote a record, 0 for none and for no record."""
    return int((record or {}).get('moves') or 0)


def waiting_code(record):
    """The code hash a printer connector record has on offer: a `paired` record's alone."""
    return record.get('code_hash') or None if record.get('state') == 'paired' else None


def _gone_along(record, moved, group):
    """A record moved out of `group`, as the configuration it goes to first holds it: every
    field but what belongs to where it was."""
    new = {key: value for key, value in record.items()
           if key not in ('moved', 'history_due', 'history_waiting')}
    left = [other for other in record.get('moved_from') or []
            if other not in (group, moved['to'])]
    new.update({'group': moved['to'], 'moved_from': left + [group], 'history_due': None})
    return new


def connector_arriving(record):
    """The printer connector record in the configuration a `moved` record went to."""
    moved, group = record['moved'], record['group']
    new = _gone_along(record, moved, group)
    new.update({'state': 'paired', 'name': moved['name']})
    if isinstance(new.get('before_pairing'), dict):
        new['before_pairing'] = dict(new['before_pairing'], group=new['group'],
                                     moves=new['moves'], moved_from=new['moved_from'])
    return new


def printer_arriving(record, mover):
    """A printer record not `ended` in the configuration its printer connector went to
    (`mover`: the `moved` printer connector record). One being added is given up, so that the
    printer connector is told to forget what it may have added."""
    new = _gone_along(record, mover['moved'], mover['group'])
    new['moves'] = mover['moves']
    if new.get('state') == 'adding':
        new.update(state='removing', why='not_added', result='not_added',
                   result_at=mover['moved']['at'])
    return new


def printer_left(record, mover):
    """The same printer record as the configuration left keeps it."""
    left = dict(record, why='moved', moves=mover['moves'], removed_by=None,
                removed_at=mover['moved']['at'])
    if record.get('state') == 'adding':
        left.update(result='not_added', result_at=mover['moved']['at'])
    return ended(left)


def user(asker):
    return {'user_key': asker.user_key, 'name': asker.user_name}


def due(entry_user, lines):
    """A history entry still to be written (`history_due`)."""
    return {'entry': new_entry_id(), 'user': dict(entry_user), 'lines': list(lines)}


def add_due(record, entry_user, lines):
    """Store the history entry of a change in the record being written: in `history_due`, or,
    while one is due already, beside it in `history_waiting`, so that two changes in a row each
    keep their own entry."""
    entry = due(entry_user, lines)
    if record.get('history_due') is None:
        record['history_due'] = entry
    else:
        record['history_waiting'] = list(record.get('history_waiting') or []) + [entry]
    return entry
