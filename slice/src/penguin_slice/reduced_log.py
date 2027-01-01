"""The reduced record (contracts/slice-http-interface.md, "The record of a group").

The slice service does not know whose work it does. The front server says with each request
whether the record of the Onshape group it acts for is kept in full (`LOG_HEADER`, `full`); a
request that does not say so, and a line that belongs to no request and no slice job, is
reduced. `jobs.SafeLog`, which every line passes on its way to the buffer the front server
collects, to standard error and to Sentry, calls `at_the_door` first.

A reduced line keeps numbers, yes or no, and of its texts only those whose field is in `KEPT`,
each through `text`: the names of its parts written "part 1", "part 2", whatever stands in
quotation marks removed, and every address and serial number. A field added later is left out
until it is named here.
"""
import re

from .plate import sanitize_part_name

LOG_HEADER = "X-Penguin-Log"
FULL = "full"
# The mark of a line kept in full, which tells the front server so.
IN_FULL = "in_full"

# The fields whose texts a reduced line keeps: ids, the service's own words and measurements, the
# names of the profile catalog's entries, and the texts Orca and this code write about a failure.
KEPT = frozenset("""
    event level component state stage failed_stage outcome how what stop unit limit warning
    job user_key plate_id submission_id sha256 process previous_process jobs files_lost version
    previous_release refreshed_at incident host method path setting thread signal
    printer filament printer_profile filament_profile nozzle_flow build_plate units
    error_code cancel_reason codes warnings
    error_detail error detail reason orca_reason orca_sentence memory_note stop_note traceback message
    exception_class exception_message frames file function
    stage_s size_mm volume_basis parts instances ref orientation rotation name overrides
    answering kind number_form alias file_discarded
    """.split())
# Of these, what the service itself is and where it listens: no text a request brought.
OWN = frozenset("version process previous_process previous_release host".split())
UNITS = ("mm", "in")
# And those a part's name may stand in; every other text is a word, an id or a catalog's name,
# which a part of the same name changes nothing of.
FREE = frozenset("""
    path answering error_detail error detail reason orca_reason orca_sentence memory_note stop_note traceback
    message exception_message warnings name file file_discarded
    """.split())
_FIELD = re.compile(r"[a-z][a-z0-9_]{0,63}")

_HIDDEN = "…"
_ADDRESS = "[address]"
_PART = re.compile(r"part [0-9]+")
_ID = re.compile(r"[a-z]?[0-9a-f]{8,64}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_CODE_FILE = re.compile(r"[\w./<>-]+\.py|<[\w ]+>")
_CLOSING = {"'": "'", '"': '"', "“": "”", "‘": "’", "`": "`"}
_MAC = re.compile(r"(?<![\w:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![\w:-])")
_MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_SERIAL = re.compile(r"(?<![0-9A-Za-z])(?=[0-9]*[A-Z])(?=(?:[A-Z]*[0-9]){4})[0-9A-Z]{8,32}(?![0-9A-Za-z])")


def text(value, names=None):
    """What a reduced line keeps of the text `value`; `names` maps each name in hand to what it
    is written as (contracts/examples/reduced-texts.json)."""
    from .sentry import replace_addresses
    names = {name: written for name, written in (names or {}).items() if name.strip()}
    if names:
        # A name already written as "part 1" stays, so that a text reduced twice is reduced once.
        pattern = "|".join([r"(?<![0-9A-Za-z])part [0-9]+(?![0-9A-Za-z])"] + [
            r"(?<![0-9A-Za-z])" * name[0].isalnum() + re.escape(name) + r"(?![0-9A-Za-z])" * name[-1].isalnum()
            for name in sorted(names, key=len, reverse=True)])
        value = re.sub(pattern, lambda found: names.get(found.group(0), found.group(0))
                       if not _PART.fullmatch(found.group(0)) else found.group(0), value)
    value = _without_quoted(value)
    value = _MAC.sub(_ADDRESS, _MAIL.sub(_ADDRESS, value))
    value = replace_addresses(value)[0]
    return _SERIAL.sub(lambda found: _HIDDEN + found.group(0)[-4:], value)


def _without_quoted(value):
    """`value` with what stands between quotation marks written …, but a part's number, an id and a
    file of the code's own. A mark inside a word is an apostrophe; one never closed hides the
    rest."""
    out, at = [], 0
    while at < len(value):
        mark = value[at]
        out.append(mark)
        at += 1
        if mark not in _CLOSING or (at > 1 and value[at - 2].isalnum()
                                    and not (value[at - 2] == "b" and not value[max(0, at - 3):at - 2].isalnum())):
            continue
        end = at
        while end < len(value):
            if value[end] == "\\":
                end += 2
                continue
            if value[end] == _CLOSING[mark] and not value[end + 1:end + 2].isalnum():
                break
            end += 1
        inside = value[at:end]
        kept = inside == "" or _PART.fullmatch(inside) or _ID.fullmatch(inside) \
            or _CODE_FILE.fullmatch(inside)
        out.append(inside if kept else _HIDDEN)
        at = end
        if at < len(value):
            out.append(value[at])
            at += 1
    return "".join(out)


def names_of(parts):
    """{each part's name, and the form of it Orca is given: "part 1", "part 2", …} for a plate
    configuration's `parts`, in their order."""
    names = {}
    for number, part in enumerate((parts or {}).values(), start=1) if isinstance(parts, dict) else ():
        name = part.get("name") if isinstance(part, dict) else None
        if isinstance(name, str) and name:
            names.setdefault(name, f"part {number}")
            names.setdefault(sanitize_part_name(name), f"part {number}")
    return names


def reduced(entry, names=None):
    """The line `entry` as the reduced record keeps it. `names`: names in hand beside those of
    the entry's own `parts`."""
    return _fields(entry, {**(names or {}), **names_of(entry.get("parts"))})


def _fields(value, names):
    out = {}
    for key, item in value.items():
        if not isinstance(key, str) or not _FIELD.fullmatch(key):
            continue
        kept = _value(key, item, names)
        if kept is not _LEFT_OUT:
            out[key] = kept
    return out


_LEFT_OUT = object()


def _value(key, item, names):
    if item is None or isinstance(item, (bool, int, float)):
        return item
    if key not in KEPT:
        return _LEFT_OUT
    if isinstance(item, str):
        if key == "units" and item not in UNITS:
            return _LEFT_OUT
        return item if key in OWN else text(item, names if key in FREE else None)
    if isinstance(item, dict):
        if key == "parts":          # by the part's key, which the page made up
            return {text(str(ref)): _fields(part, names) for ref, part in item.items() if isinstance(part, dict)}
        if key == "overrides":      # by the setting's name; the values are the table of settings'
            return {name: text(one) if isinstance(one, str) else one for name, one in item.items()
                    if _FIELD.fullmatch(str(name))}
        return _fields(item, names)
    if isinstance(item, (list, tuple)):
        return [kept for kept in (_value(key, one, names) for one in item) if kept is not _LEFT_OUT]
    return _LEFT_OUT


def at_the_door(entry, full, names=None):
    """The line as it is written: whole and marked `IN_FULL`, or reduced."""
    if full:
        return {**entry, IN_FULL: True}
    return reduced(entry, names)
