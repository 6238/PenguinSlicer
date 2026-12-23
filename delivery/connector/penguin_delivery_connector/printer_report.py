"""The printer's report, as the printer reported it (contracts/connector-relay.md, "The
printer's report").

The connector passes on the printer's `print` object merged from its messages, and reads of
it only the main state. Every other reading of it (the stage, a fault and its weight, the
figures, the trays) is the relay's, in tables the relay holds, so a form of the printer's
messages read wrongly is corrected in the relay alone.

The merge is the connector's own, because the relay sees only what a sync carries and the
printer's messages can be turned off, and because the printer library merges one level deep:
a message that carries part of `ams` (only `tray_now`, say) would lose the list of AMS units.

**One reading for every model** (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"The merge"). A printer of the H2 family sends its whole report in every status message
(`push_status` with `msg` 0, seen at the H2S); a P1 or an A1 sends it whole only when asked and
after that only what changed (`msg` 1; src, Orca's `DeviceManager.cpp`, and claim). So:

1. `push_status` with `msg` 0 replaces the held report;
2. `push_status` with `msg` 1 is merged: objects key by key at every depth, and a list whose
   every entry, old and new, is an object with an `id` by `id` (an entry not named is kept,
   a new one added after the others); any other list replaces whole (`hms` among them);
3. no `msg`: replaces when it carries the main state (`gcode_state`), otherwise merged as in 2;
4. a `msg` 1 with no whole report since the connection began is merged, and a whole report is
   asked for (`ask_whole`, which the printer link sends through its gate);
5. any other message (a command's answer) merges as before but for its `err`, every list
   whole; a `msg` of another value is merged and noted once a connection (`note`).

That a change names only changed list entries by `id` and never removes one is believed
(claim; ha-bambulab, Orca's merge not read): an emptied AMS slot is then one whose entry
carries an empty `tray_type`.

A sync body is at most 65,536 bytes, so the report is passed whole up to `LIMIT` bytes;
past it, only the contract's keep list (`KEEP`), which is here because the cut is made
here."""

import json

#: The most bytes of the report passed whole, measured as the relay client sends it.
LIMIT = 49_152

#: The keys kept when the report is cut: the contract's keep list, in its order, then the
#: three the relay reads a model's storage card and signing from (`fun`, `home_flag`, `aux`),
#: the two of a camera picture (where the camera is, and whether the chamber light is on), and
#: the two a warning answer is judged by (`err`, the mark of a pause, and `job_attr`).
KEEP = ('gcode_state', 'stg_cur', 'mc_print_stage', 'mc_print_sub_stage', 'print_error',
        'mc_print_error_code', 'hms', 'mc_percent', 'mc_remaining_time', 'layer_num',
        'total_layer_num', 'gcode_file_prepare_percent', 'subtask_name', 'subtask_id',
        'task_id', 'job_id', 'print_type', 'nozzle_diameter', 'nozzle_type', 'flag3', 'device',
        'ams', 'vt_tray', 'vir_slot', 'command', 'result', 'reason', 'fun', 'home_flag', 'aux',
        'ipcam', 'lights_report', 'err', 'job_attr')

#: The `command` of a status message; a message with no `command` is read as one.
PUSH_STATUS = 'push_status'
#: The values of `msg`: a whole report, and a report of what changed.
WHOLE, CHANGES = 0, 1


def _no_constant(_name):
    """NaN and the infinities, which JSON cannot carry to the relay: kept as nothing."""
    return None


def _with_ids(entries):
    return all(isinstance(entry, dict) and 'id' in entry for entry in entries)


def _merged_by_id(old, new):
    """Two lists of objects with ids: each of `new` merged over the entry of `old` with its
    id, in `old`'s order, the ids `old` does not hold added after in `new`'s order."""
    result = list(old)
    places = {}
    for place, entry in enumerate(result):
        places.setdefault(_id_key(entry['id']), place)
    for entry in new:
        place = places.get(_id_key(entry['id']))
        if place is None:
            places[_id_key(entry['id'])] = len(result)
            result.append(entry)
        else:
            result[place] = _merged(result[place], entry, by_id=True)
    return result


def _id_key(value):
    """An id as a key: its JSON form, so that an id that is itself an object or a list is
    still one key, and `"0"` and `0` stay two ids."""
    try:
        return json.dumps(value, sort_keys=True)
    except (TypeError, ValueError):
        return repr(value)


def _merged(old, new, *, by_id=False):
    """`new` merged over `old` into a new object; `old` and everything handed out before is
    never changed, so a reader on another thread needs no lock. With `by_id`, a list whose
    every entry, old and new, is an object with an `id` merges by `id` (rule 2); otherwise,
    and for every other list, the new list replaces the old whole."""
    result = dict(old)
    for key, value in new.items():
        held = result.get(key)
        if isinstance(value, dict) and isinstance(held, dict):
            result[key] = _merged(held, value, by_id=by_id)
        elif (by_id and isinstance(value, list) and isinstance(held, list) and value
              and _with_ids(value) and _with_ids(held)):
            result[key] = _merged_by_id(held, value)
        else:
            result[key] = value
    return result


def _carries_main_state(report):
    return report.get('gcode_state') not in (None, '')


class Merged:
    """The printer's `print` object, merged from each message since the connection began.

    `take` is called on the printer library's thread with every message as sent; `print`
    is read on the connector's own. `take` swaps in a new object and never changes one
    handed out. `ask_whole()` is called (rule 4) for a change before any whole report since
    the connection began; `note(text)` once a connection for a `msg` of another value. Each
    is called on the library's thread, must do no I/O that waits, and whatever it raises is
    swallowed."""

    def __init__(self, *, ask_whole=None, note=None):
        self._print = {}
        self._ask_whole = ask_whole
        self._note = note
        #: Whether a whole report arrived since the connection began.
        self.whole_seen = False
        self._odd_noted = False

    def take(self, payload) -> None:
        """Merge in the `print` object of one message by the five rules. Anything that is not
        a JSON object with an object `print` is passed over, and so is a message nested too
        deep to read."""
        try:
            document = json.loads(payload, parse_constant=_no_constant)
            report = document.get('print') if isinstance(document, dict) else None
            if isinstance(report, dict):
                self._take(report)
        except (ValueError, TypeError, RecursionError):
            pass

    def _take(self, report):
        command = report.get('command', PUSH_STATUS)
        if command != PUSH_STATUS:
            # An answer to `ignore` or `resume` may echo the command's own `err`, a code: never
            # taken for the report's `err`, the mark of the pause (warning_answer.py).
            self._print = _merged(self._print, {k: v for k, v in report.items()
                                                if k != 'err'})            # rule 5
            return
        msg = report.get('msg')
        if _plain_number(msg, WHOLE) or (msg is None and _carries_main_state(report)):
            self._print = dict(report)                                     # rules 1 and 3
            self.whole_seen = True
            return
        self._print = _merged(self._print, report, by_id=True)            # rules 2 and 3
        if msg is None or _plain_number(msg, CHANGES):
            if msg is not None and not self.whole_seen:
                self._call(self._ask_whole)                                # rule 4
            return
        if not self._odd_noted:                                            # rule 5
            self._odd_noted = True
            self._call(self._note, f"the printer sent a status message with 'msg' "
                                   f"{str(msg)[:20]}, read as a report of what changed")

    @staticmethod
    def _call(function, *args):
        if function is None:
            return
        try:
            function(*args)
        except Exception:                   # noqa: BLE001  (the library's thread goes on)
            pass

    def reset(self) -> None:
        """A new connection to the printer: what the last one said is not this one's."""
        self._print = {}
        self.whole_seen = False
        self._odd_noted = False

    @property
    def print(self) -> dict:
        return self._print


def _plain_number(value, number):
    """`value` is the whole number `number` (a yes or no is no number here)."""
    return isinstance(value, int) and not isinstance(value, bool) and value == number


def size(report: dict) -> int:
    """The bytes of `report` as the relay client sends it: JSON with its default spaces and
    every character outside ASCII escaped."""
    return len(json.dumps(report).encode('ascii'))


def bounded(report: dict, limit: int = LIMIT) -> tuple[dict, bool]:
    """(the report, False) when it fits in `limit` bytes; else (only the keys of `KEEP`,
    True). A kept key whose value would itself take the cut past `limit`, or that cannot be
    written as JSON at all (nested too deep), is left out too, so that the sync always goes."""
    if _fits(report, limit):
        return report, False
    kept = {}
    for key in KEEP:
        if key in report:
            kept[key] = report[key]
            if not _fits(kept, limit):
                del kept[key]
    return kept, True


def _fits(report, limit):
    try:
        return size(report) <= limit
    except (ValueError, TypeError, RecursionError):
        return False
