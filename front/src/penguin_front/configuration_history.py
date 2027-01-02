"""An Onshape group's configuration history (docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "The history"; contracts/wizard-front-server.md, "To be
built: the configuration format 2, its history and the catalog", "The history").

Kind `configuration_history`, format 1 (`records.FORMATS`), in the state bucket under
`config-history/<group>/`:

- `<entry>.json`, the head: `format`, `entry`, `at`, `user` (`{"id", "name"}`), `kind`
  (`"save"` or `"printers"`), `revision`, `based_on` and `default_version` (saves only),
  `put_back` (or null), `from_file` (`{"group", "entry"}`, or absent), `lines` (at most 50,
  then `{"what": "more", "count": n}`), at most 16 kB;
- `<entry>.document.json`, the differences as saved, for every save;
- `<entry>.unusable`, an unusable stored document's bytes (at most 256 kB), copied on the save
  that replaced it, deleted with its head.

An entry's id is 20 characters of `[a-z0-9]`: a save's is its `save`, a printer entry's the
relay's. Heads beyond the newest 100 (by `at`) are deleted with their files. Unit 1F's save
calls `record_save` and `lines_between`; the relay's caller calls `record_printers`; the
history routes (history_routes.py) read the heads and documents through the functions below.

**PenguinSlicer's entries** are never stored: `default_entries` works them out at each read
from the built-in default's `changes`, each shown only where its change reached the Onshape
group's merged configuration and only when dated after the group's oldest kept head.
"""

import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .buckets import ConditionFailed, NotFound
from .errors import frames_of
from .records import UnreadableRecord, read_record, record_bytes, write_record

KIND = "configuration_history"
#: An entry's id: a save's `save`, a printer entry's relay-made id, or PenguinSlicer's entry's
#: `default<YYYYMMDD><five digits>`, one form, so the routes' one check accepts them all.
ENTRY_ID = re.compile(r"[a-z0-9]{20}")
#: The heads kept for an Onshape group; PenguinSlicer's entries are not counted.
KEPT_ENTRIES = 100
#: The lines a head keeps before one line `{"what": "more", "count": n}`.
MAX_LINES = 50
MAX_HEAD_BYTES = 16_384
#: An unusable stored document larger than this is not read by the front server, nor copied.
MAX_UNUSABLE_BYTES = 262_144
#: The lines of a printer entry: their `what`, `how` and fields, and nothing else, so no serial
#: number, IP address or access code can be written into the history
#: (docs/specs/2026-12-15-several-printers-design-details.md, "The Printers section").
PRINTER_WHATS = ("printer", "printer_connector", "nozzle")
PRINTER_HOWS = ("added", "renamed", "removed")
PRINTER_LINE_FIELDS = {"what", "how", "name", "old_name", "connector_name", "nozzle"}
#: A printer connector moved to another configuration, its line in the history it left and in
#: the one it went to, with `configuration`, the other one's name.
MOVED_HOWS = ("moved_out", "moved_in")
MOVED_LINE_FIELDS = {"what", "how", "name", "configuration"}
#: The section a change of the units of uploaded parts is named under in a line `section`
#: (no screen changes them; a file put back or a document placed by hand can).
UPLOAD_UNITS_SECTION = "the units of uploaded parts"
#: The fields of a filament and of a profile that have a line of their own; a change of any
#: other field is the line `section` `changed` naming the filament. `no_longer_offered` and
#: `display_suffix` are the merge's marks, not a user's change.
_MARKS = {"no_longer_offered", "display_suffix"}
_FILAMENT_OWN = {"id", "name", "profiles"} | _MARKS
_PROFILE_OWN = {"id", "name", "layers", "purpose", "overrides", "filament_overrides"} | _MARKS
#: The field of a built-in default item a line of `changes` changes, by its `what`: an
#: Onshape group whose own differences hold that field is not reached by the change.
_FIELD_OF = {"filament": "name", "profile": "name", "profile_layers": "layers",
             "profile_purpose": "purpose"}
#: "Bambu Lab X1 Carbon 0.4 nozzle": the printer type is the name before the nozzle's size.
_PRINTER_TYPE = re.compile(r"^(.*\S)\s+\d+(?:\.\d+)?\s+nozzle$")
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
#: The time zone of the date in a configuration file's name.
PACIFIC = ZoneInfo("America/Los_Angeles")


def folder(group):
    return f"config-history/{group}/"


def head_name(group, entry):
    return f"{folder(group)}{entry}.json"


def document_name(group, entry):
    return f"{folder(group)}{entry}.document.json"


def unusable_name(group, entry):
    return f"{folder(group)}{entry}.unusable"


def _now_text(bucket):
    return datetime.fromtimestamp(bucket.clock.now(), timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def moment(at):
    """The moment an entry's `at` names: an RFC 3339 time, or a date alone (PenguinSlicer's
    entries), taken as its first moment in UTC; anything else, the epoch, so it sorts oldest."""
    try:
        found = datetime.fromisoformat(at)
    except (TypeError, ValueError):
        return _EPOCH
    return found if found.tzinfo is not None else found.replace(tzinfo=timezone.utc)


# Writing.

def via_of(who):
    """`{"via": …}` of a head's user, when what they did was not asked on the page (`claude`),
    or `{}`."""
    via = who.get("via") if isinstance(who, dict) else None
    return {"via": via} if isinstance(via, str) else {}


def record_save(bucket, log, *, group, entry, user, revision, based_on, default_version,
                put_back, from_file, lines, differences, unusable):
    """Write a save's history entry, called after the conditional write of the differences
    succeeded: the document file (`differences`, and the `unusable` bytes when the save
    replaced an unusable stored document), then the head; then delete the heads beyond the
    newest 100 with their files. An entry already written is left as it is (a repeat of the
    save), and an entry whose first try wrote only its document is finished.

    `bucket` is the state bucket (`ctx["state_bucket"]`) and `log` the log; `group` the
    Onshape group's id; `entry` the save's id (its `save`, 20 characters of `[a-z0-9]`);
    `user` `{"id", "name"}`, with `via` when it was asked through Claude; `revision` the marker the write gave and `based_on` the one it
    started from (or None); `default_version` the built-in default's version the save was
    merged over; `put_back` the entry put back, or None; `from_file` `{"group", "entry"}` of a
    configuration file put back, or None; `lines` the history's lines (`lines_between`, and
    the save's own); `differences` the format 2 document as saved; `unusable` the bytes of
    the unusable stored document the save replaced, or None. The head's `at` is the
    differences' `saved.at`, the moment the front server wrote into them, else the clock's.

    Never raises: a failure to write is the line `configuration_history_failed` and does not
    fail the save (a repeat of the save writes the entry). Returns None."""
    step = "head"
    try:
        if not ENTRY_ID.fullmatch(entry or ""):
            raise ValueError(f"the entry id {entry!r} is not of the form [a-z0-9]{{20}}")
        if not _exists(bucket, head_name(group, entry)):
            step = "document"
            bucket.put(document_name(group, entry), record_bytes("configuration", differences))
            if unusable is not None and len(unusable) <= MAX_UNUSABLE_BYTES:
                bucket.put(unusable_name(group, entry), bytes(unusable))
            step = "head"
            saved = differences.get("saved") if isinstance(differences, dict) else None
            at = saved.get("at") if isinstance(saved, dict) else None
            head = {"entry": entry,
                    "at": at if isinstance(at, str) and at else _now_text(bucket),
                    "user": {"id": user.get("id"), "name": user.get("name"), **via_of(user)},
                    "kind": "save", "revision": revision, "based_on": based_on,
                    "default_version": default_version, "put_back": put_back}
            if from_file is not None:
                head["from_file"] = {"group": from_file.get("group"),
                                     "entry": from_file.get("entry")}
            _write_head(bucket, group, entry, head, lines)
        step = "retention"
        _retain(bucket, log, group)
    except Exception as exc:  # the save is written: its entry's failure never fails it
        log.write("configuration_history_failed", group=group, entry=entry,
                  user_key=(user or {}).get("id") if isinstance(user, dict) else None,
                  step=step, **frames_of(exc))
    return None


def record_printers(bucket, log, *, group, user, entry, lines):
    """Write one printer entry of the history for a change of the Onshape group's printers,
    called in the front server's process by the relay's caller.

    `bucket` the state bucket and `log` the log; `group` the Onshape group's id; `user`
    `{"id", "name"}`, with `via` when it was asked through Claude; `entry` the relay's
    identifier of the change (20 characters of `[a-z0-9]`, kept with the change so a repeat and a restart name the same entry); `lines`
    the lines of `printer`, `printer_connector` or `nozzle`. It takes no other field: never a
    serial number, an IP address or an access code; a line holding any other field, or a user
    of another shape, is `ValueError`, and nothing is written. An entry already written
    answers done and writes nothing, so a repeated call writes one entry. Returns None;
    raises on a failure to write (`BucketUnavailable`), so that the relay keeps the change due
    and calls again."""
    if not isinstance(entry, str) or not ENTRY_ID.fullmatch(entry):
        raise ValueError("a printer entry's id is 20 characters of [a-z0-9]")
    if not (isinstance(user, dict) and set(user) - {"via"} == {"id", "name"}
            and all(isinstance(user[key], str) for key in user)):
        raise ValueError("a printer entry's user is {id, name} and perhaps via, nothing else")
    if not isinstance(lines, list):
        raise ValueError("a printer entry's lines are a list")
    for line in lines:
        _check_printer_line(line)
    head = {"entry": entry, "at": _now_text(bucket), "user": dict(user), "kind": "printers",
            "put_back": None}
    _write_head(bucket, group, entry, head, lines)
    _retain(bucket, log, group)


def _check_printer_line(line):
    if not isinstance(line, dict):
        raise ValueError("a printer entry's line is an object")
    moved = line.get("what") == "printer_connector" and line.get("how") in MOVED_HOWS
    unknown = set(line) - (MOVED_LINE_FIELDS if moved else PRINTER_LINE_FIELDS)
    if unknown:
        raise ValueError(f"a printer entry's line holds fields it does not take: "
                         f"{sorted(unknown)}")
    if not moved and (line.get("what") not in PRINTER_WHATS
                      or line.get("how") not in PRINTER_HOWS):
        raise ValueError("a printer entry's line is not of printer, printer_connector or "
                         "nozzle, added, renamed or removed, nor of a printer connector moved")
    for key, value in line.items():
        if not isinstance(value, str):
            raise ValueError(f"a printer entry's line's {key} is not text")
    if "name" not in line:
        raise ValueError("a printer entry's line has no name")


def _exists(bucket, name):
    try:
        bucket.get(name)
    except NotFound:
        return False
    return True


def _write_head(bucket, group, entry, head, lines):
    """Write `head` with `lines` fitted (`_fitted`) unless the head is already there."""
    try:
        write_record(bucket, head_name(group, entry), KIND, _fitted(head, list(lines)),
                     if_absent=True)
    except ConditionFailed:
        pass  # written by an earlier try: done


def _fitted(head, lines):
    """`head` with `lines`: at most `MAX_LINES`, the rest counted in a line `more`, and fewer
    still while the head would be over `MAX_HEAD_BYTES`."""
    kept = min(len(lines), MAX_LINES)
    while True:
        shown = lines[:kept] + ([{"what": "more", "count": len(lines) - kept}]
                                if kept < len(lines) else [])
        record = {**head, "lines": shown}
        if kept == 0 or len(record_bytes(KIND, record)) <= MAX_HEAD_BYTES:
            return record
        kept -= 1


def _retain(bucket, log, group):
    """Delete the heads beyond the newest `KEPT_ENTRIES` by `at`, each with its files: the
    document and the unusable copy first, the head last, so a deletion cut short is finished
    by the next. A head this front server cannot read is neither counted nor deleted."""
    entries = list_heads(bucket, group)[1]
    if len(entries) <= KEPT_ENTRIES:
        return
    heads = []
    for entry in entries:
        try:
            record, _marker = read_record(bucket, head_name(group, entry), KIND, log)
        except (NotFound, UnreadableRecord):
            continue
        heads.append((moment(record.get("at")), entry))
    heads.sort(reverse=True)
    for _at, entry in heads[KEPT_ENTRIES:]:
        bucket.delete(document_name(group, entry))
        bucket.delete(unusable_name(group, entry))
        bucket.delete(head_name(group, entry))


# Reading.

def list_heads(bucket, group):
    """The names under the Onshape group's folder, and the entries that have a head, from one
    listing."""
    prefix = folder(group)
    names = {item.name[len(prefix):] for item in bucket.list(prefix)}
    entries = sorted(name[:-len(".json")] for name in names
                     if name.endswith(".json") and not name.endswith(".document.json")
                     and ENTRY_ID.fullmatch(name[:-len(".json")]))
    return names, entries


def heads(bucket, log, group):
    """The Onshape group's heads, newest first, each with `has_document`; a head gone between
    the listing and its read, or of a format this front server does not read, is left out."""
    names, entries = list_heads(bucket, group)
    found = []
    for entry in entries:
        try:
            record, _marker = read_record(bucket, head_name(group, entry), KIND, log)
        except (NotFound, UnreadableRecord):
            continue
        found.append({**record, "has_document": f"{entry}.document.json" in names})
    found.sort(key=lambda head: (moment(head.get("at")), head.get("entry")), reverse=True)
    return found


def answer_entry(head):
    """A head in the history route's shape."""
    user = head.get("user") if isinstance(head.get("user"), dict) else {}
    return {"entry": head.get("entry"), "at": head.get("at"), "by": {"name": user.get("name"), **via_of(user)},
            "kind": head.get("kind"), "put_back": head.get("put_back"),
            "has_document": head["has_document"], "lines": head.get("lines", [])}


def history(bucket, log, group, default, merged, differences):
    """`GET /api/configuration/history`'s answer: every kept entry and PenguinSlicer's
    entries that reached the Onshape group, newest first, PenguinSlicer's placed before that
    day's heads."""
    kept = heads(bucket, log, group)
    oldest = kept[-1].get("at") if kept else None
    entries = [(moment(head.get("at")), 1, head.get("entry"), answer_entry(head))
               for head in kept]
    entries += [(moment(entry["at"]), 0, entry["entry"], entry)
                for entry in default_entries(default, merged, differences, oldest)]
    entries.sort(key=lambda item: item[:3], reverse=True)
    return {"entries": [item[3] for item in entries]}


def default_entry_ids(default):
    """PenguinSlicer's entries' ids, each with its item of `changes` and place from 1:
    `default`, the item's date as `YYYYMMDD` and its place as five digits."""
    found = {}
    for place, item in enumerate(default.get("changes", []), start=1):
        found[f"default{str(item['at']).replace('-', '')}{place:05d}"] = (item, place)
    return found


def default_entries(default, merged, differences, oldest_at):
    """PenguinSlicer's entries an Onshape group sees, in the history route's shape: one for
    each item of the built-in default's `changes` dated after the group's oldest kept head
    (`oldest_at`; a group with none sees none), holding the item's lines that reached the
    group's `merged` configuration (`differences` its stored differences, or None); an item
    with no line left shows nothing. A line's `id` is the built-in default's and is not
    shown."""
    if oldest_at is None:
        return []
    first_day = moment(oldest_at).date()
    entries = []
    for entry, (item, _place) in default_entry_ids(default).items():
        if not moment(item["at"]).date() > first_day:
            continue
        lines = [{key: value for key, value in line.items() if key != "id"}
                 for line in item.get("lines", []) if _reached(line, merged, differences)]
        if lines:
            entries.append({"entry": entry, "at": item["at"], "by": {"name": "PenguinSlicer"},
                            "kind": "default", "put_back": None, "has_document": False,
                            "lines": lines})
    return entries


def _reached(line, merged, differences):
    """Whether a line of the built-in default's `changes` reached the Onshape group: an
    `added` item is in its merged configuration (not removed, not left out by a name); a
    `removed` one is not (not kept as no longer offered); a changed one is there and the
    group's own value does not hold the field changed."""
    item = line.get("id")
    present = _find(merged, item)
    if line.get("how") == "added":
        return present
    if line.get("how") == "removed":
        return not present
    if not present:
        return False
    field = _FIELD_OF.get(line.get("what"))
    own = _own(differences, item)
    return field is None or own is None or field not in own


def _find(merged, item):
    for filament in (merged or {}).get("filaments", []):
        if filament.get("id") == item:
            return True
        if any(profile.get("id") == item for profile in filament.get("profiles", [])):
            return True
    return False


def _own(differences, item):
    """The Onshape group's `changed` entry for the built-in default's filament or profile
    `item`, or None."""
    filaments = (differences or {}).get("filaments") or {}
    for filament in filaments.get("changed") or []:
        if not isinstance(filament, dict):
            continue
        if filament.get("id") == item:
            return filament
        for profile in (filament.get("profiles") or {}).get("changed") or []:
            if isinstance(profile, dict) and profile.get("id") == item:
                return profile
    return None


def entry_document(bucket, log, group, entry):
    """The differences a save's entry kept; `NotFound` when the group has no document for
    it; `UnreadableRecord` for one of a format this front server does not read."""
    return read_record(bucket, document_name(group, entry), "configuration", log)[0]


def configuration_file(bucket, log, group, group_name, entry, default):
    """The configuration file of `entry` (contracts/configuration.md, "The configuration
    file"): the configuration as it was after that entry, the differences of the newest save
    at or before it (empty differences when none is kept). `NotFound` when the group has no
    such entry: neither a kept head nor an item of the built-in default's `changes`."""
    kept = heads(bucket, log, group)
    target = next((head for head in kept if head.get("entry") == entry), None)
    if target is not None:
        at, rank = moment(target.get("at")), 1
        by = (target.get("user") or {}).get("name")
        shown_at = target.get("at")
    else:
        item = default_entry_ids(default).get(entry)
        if item is None:
            raise NotFound(entry)
        (item, place) = item
        at, rank, by, shown_at = moment(item["at"]), 0, "PenguinSlicer", item["at"]
    before = [head for head in kept if head.get("kind") == "save" and head["has_document"]
              and (moment(head.get("at")), 1, head.get("entry")) <= (at, rank, entry)]
    differences, version = {"format": 2}, default.get("default_version")
    if before:
        newest = before[0]
        differences = entry_document(bucket, log, group, newest["entry"])
        version = newest.get("default_version") or version
    if target is None:
        version = f"{item['at']}.{place}"
    return {"kind": "penguinslicer_configuration", "format": 1, "group": group,
            "group_name": group_name, "entry": entry, "at": shown_at, "by": {"name": by},
            "default_version": version, "differences": differences}


# The lines between two merged configurations.

def lines_between(old, new):
    """The history's lines between two merged configurations, `old` and `new`: filaments and
    profiles compared by `id`, `download_printers` by printer type, each line
    `{"what", "how", "name", ...}` of the contract's one shape; a change no row covers is a
    line `section` `changed` naming the section (the filament's name, or
    `UPLOAD_UNITS_SECTION`). The filaments' lines first, by name, then each filament's
    profiles' lines, then the sections', then the printer types for download's. `old` None
    counts as a configuration with nothing in it. Gives a list."""
    old = old or {}
    before = {f["id"]: f for f in old.get("filaments", [])}
    after = {f["id"]: f for f in new.get("filaments", [])}
    filament_lines, profile_lines, section_lines = [], [], []
    for fid in sorted(set(before) | set(after),
                      key=lambda i: (after.get(i) or before.get(i))["name"].casefold()):
        was, now = before.get(fid), after.get(fid)
        if was is None:
            filament_lines.append({"what": "filament", "how": "added", "name": now["name"],
                                   "profiles": [p["name"] for p in now.get("profiles", [])]})
            continue
        if now is None:
            filament_lines.append({"what": "filament", "how": "removed", "name": was["name"]})
            continue
        if was["name"] != now["name"]:
            filament_lines.append({"what": "filament", "how": "renamed", "name": now["name"],
                                   "old_name": was["name"]})
        uncovered = _other_fields(was, now, _FILAMENT_OWN)
        profile_lines.extend(_profile_lines(was, now))
        if uncovered or any(_other_fields(p, q, _PROFILE_OWN)
                            for p, q in _pairs(was, now)):
            section_lines.append({"what": "section", "how": "changed", "name": now["name"]})
    if old.get("upload_units") != new.get("upload_units") and old:
        section_lines.append({"what": "section", "how": "changed",
                              "name": UPLOAD_UNITS_SECTION})
    return filament_lines + profile_lines + section_lines + _download_lines(old, new)


def _other_fields(was, now, own):
    keys = (set(was) | set(now)) - own
    return any(was.get(key) != now.get(key) for key in keys)


def _pairs(was, now):
    before = {p["id"]: p for p in was.get("profiles", [])}
    return [(before[p["id"]], p) for p in now.get("profiles", []) if p["id"] in before]


def _profile_lines(was, now):
    filament = now["name"]
    before = {p["id"]: p for p in was.get("profiles", [])}
    after = {p["id"]: p for p in now.get("profiles", [])}
    lines = []
    for profile in now.get("profiles", []):
        old = before.get(profile["id"])
        name = profile["name"]
        if old is None:
            lines.append({"what": "profile", "how": "added", "name": name,
                          "filament": filament})
            continue
        if old.get("layers") != profile.get("layers"):
            lines.append({"what": "profile_layers", "how": "changed", "name": name,
                          "filament": filament, "value": profile.get("layers")})
        if old.get("purpose") != profile.get("purpose"):
            lines.append({"what": "profile_purpose", "how": "changed", "name": name,
                          "filament": filament})
        if (old.get("overrides") or {}) != (profile.get("overrides") or {}) or \
                (old.get("filament_overrides") or {}) != \
                (profile.get("filament_overrides") or {}):
            lines.append({"what": "profile_settings", "how": "changed", "name": name,
                          "filament": filament})
        if old["name"] != name:
            lines.append({"what": "profile", "how": "renamed", "name": name,
                          "old_name": old["name"], "filament": filament})
    for profile in was.get("profiles", []):
        if profile["id"] not in after:
            lines.append({"what": "profile", "how": "removed", "name": profile["name"],
                          "filament": filament})
    return lines


def printer_type(printer):
    """The printer type (model) an Orca printer profile's name names."""
    found = _PRINTER_TYPE.match(printer or "")
    return found.group(1) if found else printer


def _download_lines(old, new):
    before = {printer_type(p["printer"]): p for p in old.get("download_printers") or []}
    after = {printer_type(p["printer"]): p for p in new.get("download_printers") or []}
    lines = []
    for name in sorted(set(before) | set(after), key=str.casefold):
        was, now = before.get(name), after.get(name)
        if was == now:
            continue
        how = "added" if was is None else "removed" if now is None else "changed"
        shown = now if now is not None else was
        lines.append({"what": "download_printer", "how": how, "name": name,
                      "printer": shown["printer"], "nozzle_flow": shown["nozzle_flow"]})
    return lines


def file_date(at):
    """The entry's date in Pacific time as `YYYY-MM-DD`, for the file's name; a date alone is
    its own."""
    if isinstance(at, str) and len(at) == 10:
        return at
    return moment(at).astimezone(PACIFIC).strftime("%Y-%m-%d")
