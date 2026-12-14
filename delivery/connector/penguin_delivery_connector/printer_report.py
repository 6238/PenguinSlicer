"""The printer's report, as the printer reported it (contracts/connector-relay.md, "The
printer's report").

The connector passes on the printer's `print` object merged from its messages, and reads of
it only the main state. Every other reading of it (the stage, a fault and its weight, the
figures, the trays) is the relay's, in tables the relay holds, so a form of the printer's
messages read wrongly is corrected in the relay alone.

The merge is the connector's own, because the relay sees only what a sync carries and the
printer's messages can be turned off, and because the printer library merges one level deep:
a message that carries part of `ams` (only `tray_now`, say) would lose the list of AMS units.
Objects merge key by key at every depth; a list, or any value that is not an object,
replaces what was there whole. That the H2S sends `ams` in parts is believed, not yet seen
(the spec's table "What is not yet seen from the H2S"; every status report of the AMS print
of Sun 2026-12-13 carried `ams` whole); the merge keeps whatever arrives,
so either form needs no change here.

A sync body is at most 65,536 bytes, so the report is passed whole up to `LIMIT` bytes;
past it, only the contract's keep list (`KEEP`), which is here because the cut is made
here."""

import json

#: The most bytes of the report passed whole, measured as the relay client sends it.
LIMIT = 49_152

#: The keys kept when the report is cut: the contract's keep list, in its order.
KEEP = ('gcode_state', 'stg_cur', 'mc_print_stage', 'mc_print_sub_stage', 'print_error',
        'mc_print_error_code', 'hms', 'mc_percent', 'mc_remaining_time', 'layer_num',
        'total_layer_num', 'gcode_file_prepare_percent', 'subtask_name', 'subtask_id',
        'task_id', 'job_id', 'print_type', 'nozzle_diameter', 'nozzle_type', 'flag3', 'device',
        'ams', 'vt_tray', 'vir_slot', 'command', 'result', 'reason')


def _no_constant(_name):
    """NaN and the infinities, which JSON cannot carry to the relay: kept as nothing."""
    return None


def _merged(old, new):
    """`new` merged over `old` into a new object; `old` and everything handed out before is
    never changed, so a reader on another thread needs no lock."""
    result = dict(old)
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merged(result[key], value)
        else:
            result[key] = value
    return result


class Merged:
    """The printer's `print` object, merged from each message since the connection began.

    `take` is called on the printer library's thread with every message as sent; `print`
    is read on the connector's own. `take` swaps in a new object and never changes one
    handed out."""

    def __init__(self):
        self._print = {}

    def take(self, payload) -> None:
        """Merge in the `print` object of one message. Anything that is not a JSON object
        with an object `print` is passed over, and so is a message nested too deep to read."""
        try:
            document = json.loads(payload, parse_constant=_no_constant)
            report = document.get('print') if isinstance(document, dict) else None
            if isinstance(report, dict):
                self._print = _merged(self._print, report)
        except (ValueError, TypeError, RecursionError):
            pass

    def reset(self) -> None:
        """A new connection to the printer: what the last one said is not this one's."""
        self._print = {}

    @property
    def print(self) -> dict:
        return self._print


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
