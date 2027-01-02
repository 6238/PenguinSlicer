"""An Onshape group's configuration: `GET` and `PUT /api/configuration`,
`POST /api/configuration/file-preview` and `POST /api/profiles/check` (README-details.md, "The
configuration"; contracts/configuration.md; contracts/wizard-front-server.md, "The
configuration" and "The configuration format 2, its history and the catalog").

**Two forms in the state bucket.**

- `config/<group>.json`, format 1, today's whole document. Never written by this release or
  any later one. Read as it is for a page of before (a `GET` without `shape=new`), which gets
  exactly the answer it always had: the document, or the built-in default of format 1
  (`default_configuration.json`) in place of none or of one breaking a rule of format 1, with
  a `configuration_invalid` line. And read once to start an Onshape group's differences.
- `config-2/<group>.json`, format 2, the Onshape group's **differences** from the built-in
  default (`default_configuration_2.json`, configuration_merge.py), read only with
  `shape=new` and written only by a save (`PUT`) or by the conversion of format 1.

**The read with `shape=new`** merges the built-in default with the stored differences, or
with format 1 turned into differences (configuration_formats.py) and written at once with
`if_absent` (a lost race reads the winner's; nothing is written while the slice service, which
the conversion asks, cannot be reached: `503 front.slice_unreachable`), or with none. Stored
differences that break a rule, or a format 1 document that does, are **unusable**: the
built-in default alone, with `unusable` saying why, and a `configuration_invalid` line.

**A save** (`PUT`, format 2) carries the differences, `based_on` and the page's `save` id, and
optionally `put_back` or `from_file`. Its form is checked before any read (`400`); past
`SAVES_PER_MINUTE` saves of one user, `429`. The differences are held to the rules, the
merged configuration to the limits of 20 at a save that adds an entry, and every profile whose
`overrides` or `filament_overrides` the save adds or changes is sent to the slice service's
check with no printer (never with `put_back`). Then the conditional write, with `saved` written
over the page's, and the history's entry (configuration_history.py). A repeat of a save is
recognised by its id: the stored document's `saved.save`, or a history entry of that id.
"""

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from flask import request

from . import configuration_history
from .acting import counted_as, via_now
from .answers import json_body
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .configuration_formats import (FLOWS, ID, MAX_CONFIGURATION_BYTES, NOT_AN_OBJECT,
                                    NOT_JSON, SAVE_ID, TOO_LARGE, Broken, catalog_request,
                                    conversion, key_shown, loads, merged_problem,
                                    parse_differences, value_shown, whole)
from .configuration_merge import DEFAULT_2, MAPS, merged, sort_key
from .context import context
from .errors import FrontError, error_report
from .identity import acts_for_group, current_group, signed_in
from .ratelimit import RateLimit
from .records import record_bytes
from .slice_client import (NotOffered, SliceUnreachable, catalog_entries, json_object,
                           profiles_check, settings_table_2)

#: The one format of `config/<group>.json`. Its own number, not `records.FORMATS
#: ["configuration"]`, which is format 2's (the differences).
FORMAT_1 = 1
DEFAULT_NAME = "PenguinSlicer default"
DEFAULT_BYTES = (Path(__file__).with_name("default_configuration.json")).read_bytes()
#: Today's format 1 default file, which the conversion compares with: a field equal to it is
#: no difference.
DEFAULT_1 = json.loads(DEFAULT_BYTES)
#: Each object's required and optional fields in format 1 (contracts/configuration.md).
FIELDS = {
    "document": ({"format", "printer", "upload_units", "filaments"}, {"note"}),
    "filament": ({"name", "colour", "profiles"}, {"note"}),
    "profile": ({"name", "purpose", "printer", "filament", "process"}, {"overrides", "note"}),
}
MAX_FILAMENTS = MAX_PROFILES = 20
MAX_NAME_CHARS = 40
MAX_PURPOSE_CHARS = 120
MAX_NOTE_CHARS = 2_000
MAX_OVERRIDE_NAME_CHARS = 100
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
UNITS = ("in", "mm")
#: Saves one user may make in any minute (the editing design's figure); printer entries of
#: the history are not saves and are not counted.
SAVES_PER_MINUTE = 20
#: The longest of a name a file carries (`file_name`, `group_name`, `by.name`), after
#: trimming.
MAX_FILE_NAME_CHARS = 120
#: The longest Onshape group's id a file may name: as the cookie's values are bounded.
MAX_GROUP_ID_CHARS = 200
#: The fields of a save's body, and of its `from_file`.
SAVE_FIELDS = {"differences", "based_on", "save", "put_back", "from_file"}
FROM_FILE_FIELDS = {"file_name", "group", "group_name", "entry", "at", "by"}
PREVIEW_FIELDS = {"differences", "from_file"}
PREVIEW_FROM_FILE_FIELDS = {"group", "entry"}
CHECK_FIELDS = {"printer", "nozzle_flow", "config_filament_id", "config_profile_id",
                "plate_overrides", "plate_filament_overrides"}
#: The longest name of Orca's printer profile the Settings step's check is sent.
MAX_PRINTER_CHARS = 120


def register(app):
    app.add_url_rule("/api/configuration", "configuration_read", read_configuration,
                     methods=["GET"])
    app.add_url_rule("/api/configuration", "configuration_write", write_configuration,
                     methods=["PUT"])
    app.add_url_rule("/api/configurations", "configurations_list", list_configurations,
                     methods=["GET"])
    app.add_url_rule("/api/configuration/file-preview", "configuration_file_preview",
                     file_preview, methods=["POST"])
    app.add_url_rule("/api/profiles/check", "profiles_check", check_profile,
                     methods=["POST"])


def _name(group):
    return f"config/{group}.json"


def differences_name(group):
    return f"config-2/{group}.json"


def history_head_name(group, entry):
    return f"config-history/{group}/{entry}.json"


def _utc(moment):
    return datetime.fromtimestamp(int(moment), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Reading.

def list_configurations():
    """`GET /api/configurations`: every configuration of the user, in the order of `/api/me`,
    each with its printer types for download."""
    ctx, identity = context(), signed_in()
    return {"configurations": [
        {"id": cid, "name": name, "download_printers":
            merged(DEFAULT_2, current(ctx, cid).differences)["download_printers"]}
        for cid, name in identity.configurations]}


@acts_for_group
def read_configuration():
    identity = signed_in()
    group = current_group(identity)
    if request.args.get("shape") == "new":
        return _read_new(identity, group)
    ctx = context()
    try:
        with ctx["state_bucket"].open(_name(group)) as stored:
            revision = stored.marker
            # A document too large is not read at all.
            document, broken = (None, TOO_LARGE) if stored.size > MAX_CONFIGURATION_BYTES \
                else parse(stored.read())
    except NotFound:
        return _default(None)
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", f"reading {_name(group)}: {exc}")
    if broken is not None:
        ctx["log"].write("configuration_invalid", group=group, user_key=identity.user_id,
                         rule=broken.rule, path=broken.path, why=broken.why,
                         revision=revision)
        return _default(revision)
    return {"configuration": document, "source": "group",
            "name": identity.group_name(group), "revision": revision}


def _default(revision):
    return {"configuration": json.loads(DEFAULT_BYTES), "source": "default",
            "name": DEFAULT_NAME, "revision": revision}


class Stored:
    """What the state bucket holds for an Onshape group in format 2: `differences` (usable, or
    None), `revision` (the marker of `config-2/<group>.json`, or None), `broken` (the rule its
    stored document breaks, or None) and `unusable` (the bytes of an unusable stored document,
    for the history's copy, or None)."""

    def __init__(self, differences=None, revision=None, broken=None, unusable=None,
                 format_1=None):
        self.differences, self.revision, self.broken = differences, revision, broken
        self.unusable = unusable
        #: A valid format 1 document waiting to be turned into differences, or None.
        self.format_1 = format_1


def _stored(bucket, group):
    """The Onshape group's stored configuration, format 2 first, then format 1."""
    name = differences_name(group)
    try:
        with bucket.open(name) as stored:
            revision = stored.marker
            if stored.size > MAX_CONFIGURATION_BYTES:
                return Stored(revision=revision, broken=TOO_LARGE)
            raw = stored.read()
    except NotFound:
        return _stored_format_1(bucket, group)
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", f"reading {name}: {exc}")
    differences, broken = parse_differences(raw)
    if broken is None:
        # Rule 4's no filament, or a filament with no profile, is the merged configuration's.
        broken = merged_problem(merged(DEFAULT_2, differences))
    if broken is not None:
        return Stored(revision=revision, broken=broken, unusable=raw)
    return Stored(differences=differences, revision=revision)


def _stored_format_1(bucket, group):
    try:
        with bucket.open(_name(group)) as stored:
            if stored.size > MAX_CONFIGURATION_BYTES:
                return Stored(broken=TOO_LARGE)
            raw = stored.read()
    except NotFound:
        return Stored()
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable", f"reading {_name(group)}: {exc}")
    document, broken = parse(raw)
    if broken is not None:
        return Stored(broken=broken, unusable=raw)
    return Stored(format_1=document)


def why_unusable(broken):
    return f"{broken.why} (rule {broken.rule})"


def _read_new(identity, group):
    ctx = context()
    stored = current(ctx, group)
    if stored.broken is not None:
        ctx["log"].write("configuration_invalid", group=group, user_key=identity.user_id,
                         rule=stored.broken.rule, path=stored.broken.path,
                         why=stored.broken.why, revision=stored.revision)
    return {"configuration": merged(DEFAULT_2, stored.differences),
            "differences": stored.differences,
            "default_version": DEFAULT_2["default_version"],
            "name": identity.group_name(group), "revision": stored.revision,
            "unusable": None if stored.broken is None
            else {"why": why_unusable(stored.broken)}}


def current(ctx, group):
    """The Onshape group's stored configuration in format 2, turning a format 1 document into
    differences first and writing them (`if_absent`) when there are none yet."""
    return current_in(ctx["state_bucket"], ctx["slice"], group, log=ctx["log"])


def current_in(bucket, client, group, log=None):
    """`current`, for the state bucket `bucket` and the slice service's client `client`. A
    conversion that left entries out writes `configuration_converted_left_out` in `log`."""
    stored = _stored(bucket, group)
    if stored.format_1 is None:
        return stored
    differences, left_out = _convert(client, stored.format_1)
    try:
        revision = bucket.put(differences_name(group),
                              record_bytes("configuration", differences), if_absent=True)
    except ConditionFailed:
        # Another front server wrote first: read the winner's.
        return _stored(bucket, group)
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"writing {differences_name(group)}: {exc}")
    if left_out and log is not None:
        log.write("configuration_converted_left_out", group=group, revision=revision,
                  left_out=left_out)
    return Stored(differences=json.loads(record_bytes("configuration", differences)),
                  revision=revision)


def _convert(client, document):
    """(format 1 `document` turned into differences, what it left out), asking the slice
    service (`client`) for the format 2 table and the catalog entries (the plan's decision
    6)."""
    try:
        table = settings_table_2(client)
        entries = catalog_entries(client, catalog_request(document, table))
    except (SliceUnreachable, NotOffered) as exc:
        raise FrontError("front.slice_unreachable",
                         f"turning the format 1 configuration into differences: {exc}") \
            from None
    return conversion(document, default=DEFAULT_2, default_1=DEFAULT_1, table=table,
                      entries=entries)


# Saving.

def _bad(detail):
    return FrontError("front.bad_request", detail)


def plain_name(value, what):
    """`value` held to the rule every name a file carries follows before it is stored: text
    of 1 to 120 characters after trimming, none a control, format or direction character;
    else `400 front.bad_request`."""
    if not isinstance(value, str):
        raise _bad(f"{what} is not text")
    trimmed = value.strip()
    if not 1 <= len(trimmed) <= MAX_FILE_NAME_CHARS:
        raise _bad(f"{what} is not 1 to {MAX_FILE_NAME_CHARS} characters long")
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in trimmed):
        raise _bad(f"{what} holds a control, format or direction character")
    return trimmed


def _group_id(value, what):
    # A group's id names a folder of the state bucket: no separator, no space, no control.
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_GROUP_ID_CHARS \
            or any(unicodedata.category(c).startswith(("C", "Z")) or c in "/\\"
                   for c in value):
        raise _bad(f"{what} is not an Onshape group's id")
    return value


def _entry_id(value, what):
    if not isinstance(value, str) or not SAVE_ID.fullmatch(value):
        raise _bad(f"{what} is not 20 characters of a to z and 0 to 9")
    return value


def _from_file(value):
    if not isinstance(value, dict) or set(value) != FROM_FILE_FIELDS:
        raise _bad(f"from_file does not hold exactly {', '.join(sorted(FROM_FILE_FIELDS))}")
    by = value["by"]
    if not isinstance(by, dict) or set(by) != {"name"}:
        raise _bad("from_file.by is not an object with a name")
    # the file's own form: a time in UTC, or the date alone of PenguinSlicer's own entry's file
    if not isinstance(value["at"], str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z)?", value["at"]):
        raise _bad("from_file.at is not a time in UTC or a date")
    return {"file_name": plain_name(value["file_name"], "from_file.file_name"),
            "group": _group_id(value["group"], "from_file.group"),
            "group_name": plain_name(value["group_name"], "from_file.group_name"),
            "entry": _entry_id(value["entry"], "from_file.entry"), "at": value["at"],
            "by": {"name": plain_name(by["name"], "from_file.by.name")}}


@acts_for_group
def write_configuration():
    identity = signed_in()
    group = current_group(identity)
    body = json_body()
    if not isinstance(body, dict):
        raise _bad("PUT /api/configuration takes an object")
    if "configuration" in body and "differences" not in body:
        # Format 1, as a page of before would send: no page writes it.
        raise FrontError("front.configuration_invalid", _broken_detail(Broken(
            2, "format", "format 1 is not a format this server writes")),
            where={"path": "format"})
    unknown = sorted(set(body) - SAVE_FIELDS)
    if unknown:
        raise _bad(f"PUT /api/configuration does not take {key_shown(unknown[0])}")
    for required in ("differences", "based_on", "save"):
        if required not in body:
            raise _bad(f"PUT /api/configuration without {required}")
    save = _entry_id(body["save"], "save")
    based_on = body["based_on"]
    if based_on is not None and not (isinstance(based_on, str) and based_on):
        raise _bad("based_on is neither a revision nor null")
    if "put_back" in body and "from_file" in body:
        raise _bad("a save is either put_back or from_file, never both")
    put_back = _entry_id(body["put_back"], "put_back") if "put_back" in body else None
    from_file = _from_file(body["from_file"]) if "from_file" in body else None
    ctx = context()
    saves = ctx.setdefault("configuration_saves", RateLimit(ctx["clock"], SAVES_PER_MINUTE))
    wait = saves.take(counted_as(identity))
    if wait is not None:
        raise FrontError("front.too_many_requests",
                         f"more than {SAVES_PER_MINUTE} saves of the configuration in a "
                         "minute", headers={"Retry-After": str(wait)})
    return Save(ctx, identity, group, save=save, based_on=based_on, put_back=put_back,
                from_file=from_file).run(body["differences"])


class Save:
    """One save of an Onshape group's differences."""

    def __init__(self, ctx, identity, group, *, save, based_on, put_back, from_file):
        self.ctx, self.identity, self.group = ctx, identity, group
        self.save, self.based_on = save, based_on
        self.put_back, self.from_file = put_back, from_file
        self.bucket = ctx["state_bucket"]
        self.name = differences_name(group)

    def answer(self, revision, **extra):
        return {"revision": revision, "name": self.identity.group_name(self.group), **extra}

    def run(self, differences):
        differences = checked(differences, self.from_file)
        stored = _stored_for_write(self.ctx, self.group)
        repeat = self.repeat(stored)
        if repeat is not None:
            return repeat
        if self.based_on != stored.revision:
            raise FrontError("front.configuration_changed",
                             f"{self.name} is no longer the revision the save was based on")
        old = merged(DEFAULT_2, stored.differences)
        new = merged(DEFAULT_2, differences)
        whole_enough(differences, new, self.from_file)
        if self.put_back is None:
            within_limits(differences, old, new, self.from_file)
            check_with_slice_service(self.ctx, differences, old, new, self.from_file)
        document = {**differences, "saved": {
            "save": self.save, "by": {"name": self.identity.user_name[:MAX_FILE_NAME_CHARS]},
            "at": _utc(self.ctx["clock"].now())}}
        try:
            revision = self.bucket.put(self.name, record_bytes("configuration", document),
                                       **({"if_absent": True} if self.based_on is None
                                          else {"if_marker": self.based_on}))
        except ConditionFailed:
            repeat = self.repeat(_stored_for_write(self.ctx, self.group))
            if repeat is not None:
                return repeat
            raise FrontError("front.configuration_changed",
                             f"{self.name} is no longer the revision the save was based on") \
                from None
        except BucketUnavailable as exc:
            raise FrontError("front.state_bucket_unreachable", f"writing {self.name}: {exc}")
        lines = self.own_lines(stored) + configuration_history.lines_between(old, new)
        self.record(revision, document, lines, stored.unusable)
        self.ctx["log"].write(
            "configuration_edited", group=self.group, user_key=self.identity.user_id,
            user_name=self.identity.user_name, **via_now(), revision=revision, save=self.save,
            put_back=self.put_back,
            lines=[{k: v for k, v in line.items() if k != "file_name"} for line in lines],
            **({"from_file_group": self.from_file["group"],
                "from_file_entry": self.from_file["entry"]} if self.from_file else {}))
        return self.answer(revision)

    def record(self, revision, document, lines, unusable):
        configuration_history.record_save(
            self.bucket, self.ctx["log"], group=self.group, entry=self.save,
            user={"id": self.identity.user_id, "name": self.identity.user_name,
                  **via_now()},
            revision=revision, based_on=self.based_on,
            default_version=DEFAULT_2["default_version"], put_back=self.put_back,
            from_file=None if self.from_file is None
            else {"group": self.from_file["group"], "entry": self.from_file["entry"]},
            lines=lines, differences=document, unusable=unusable)

    def repeat(self, stored):
        """The answer to a repeat of this save, or None: the stored document is this save's
        (its entry written if missing), or this save's history entry exists while the stored
        document has moved on."""
        saved = (stored.differences or {}).get("saved") or {}
        if saved.get("save") == self.save:
            if not self._entry_exists():
                self.record(stored.revision, stored.differences, self.own_lines(stored), None)
            return self.answer(stored.revision)
        if self._entry_exists():
            return self.answer(stored.revision, repeated=True)
        return None

    def _entry_exists(self):
        try:
            self.bucket.get(history_head_name(self.group, self.save))
        except NotFound:
            return False
        except BucketUnavailable as exc:
            raise FrontError("front.state_bucket_unreachable",
                             f"reading {history_head_name(self.group, self.save)}: {exc}")
        return True

    def own_lines(self, stored):
        """The save's own lines, before those between the two merged configurations."""
        name = self.identity.group_name(self.group)
        lines = []
        if stored.broken is not None:
            lines.append({"what": "unusable_replaced", "how": "changed", "name": name})
        if self.put_back is not None:
            line = {"what": "put_back", "how": "changed", "name": name}
            at = self._entry_at(self.put_back)
            if at is not None:
                line["value"] = at
            lines.append(line)
        if self.from_file is not None:
            if self.from_file["group"] == self.group:
                lines.append({"what": "put_back_file", "how": "changed", "name": name,
                              "file_name": self.from_file["file_name"]})
            else:
                lines.append({"what": "replaced_from_file", "how": "changed", "name": name,
                              "value": self.from_file["group_name"],
                              "file_name": self.from_file["file_name"]})
        return lines

    def _entry_at(self, entry):
        """When the history entry `entry` was saved, from its head, or None."""
        try:
            head = json_object(self.bucket.get(history_head_name(self.group, entry))[0])
        except (NotFound, BucketUnavailable):
            return None
        at = (head or {}).get("at")
        return at if isinstance(at, str) else None


def _stored_for_write(ctx, group):
    """The stored configuration a save replaces: format 2's, or, with none, a format 1
    document that breaks a rule (its bytes copied into the history). A usable format 1
    document is turned into differences here as at a read (`current`), so a save sent before
    any read never skips the conversion: it then meets the converted revision, `409` for a
    save based on none."""
    return current(ctx, group)


def checked(differences, from_file):
    """The page's differences held to the rules, without the page's `saved`, which the front
    server writes; a broken rule is `422`."""
    if not isinstance(differences, dict):
        refuse(NOT_AN_OBJECT, from_file)
    differences = {key: value for key, value in differences.items() if key != "saved"}
    document, broken = parse_differences(json.dumps(differences).encode())
    if broken is not None:
        refuse(broken, from_file)
    return document


def refuse(broken, from_file):
    if from_file is not None:
        raise FrontError("front.configuration_file_invalid",
                         f"The file's differences break rule {broken.rule}: {broken.why}.",
                         where={"why": "rule", "path": broken.path},
                         message=file_message(from_file["file_name"], "rule"))
    raise FrontError("front.configuration_invalid", _broken_detail(broken),
                     where={"path": broken.path})


def file_message(file_name, why):
    if why == "rule":
        return f"{file_name} is not a PenguinSlicer configuration, so nothing was put back."
    return f"{file_name} holds a value PenguinSlicer does not accept, so nothing was put back."


def _paths(differences):
    """The path in `differences` of each filament (by id) and each profile (by filament id and
    profile id) the differences add or change."""
    filaments, profiles = {}, {}
    wanted = differences.get("filaments") or {}
    for index, item in enumerate(wanted.get("added") or ()):
        filaments[item["id"]] = f"filaments.added[{index}]"
        for place, profile in enumerate(item["profiles"]):
            profiles[item["id"], profile["id"]] = f"filaments.added[{index}].profiles[{place}]"
    for index, item in enumerate(wanted.get("changed") or ()):
        filaments[item["id"]] = f"filaments.changed[{index}]"
        changes = item.get("profiles") or {}
        for which in ("added", "changed"):
            for place, profile in enumerate(changes.get(which) or ()):
                profiles[item["id"], profile["id"]] = \
                    f"filaments.changed[{index}].profiles.{which}[{place}]"
    return filaments, profiles


def whole_enough(differences, new, from_file):
    """Rule 4's no filament and a filament with no profile, held on the merged configuration
    `new` at every save, a Put back's too, and at a file's preview: the page takes neither,
    and the merge brings back no entry of the built-in default's own."""
    broken = merged_problem(new, _paths(differences)[0])
    if broken is not None:
        refuse(broken, from_file)


def within_limits(differences, old, new, from_file):
    """The limits of 20 filaments and 20 profiles of one filament, held on the merged
    configuration at a save that adds an entry (rule 4)."""
    filament_paths, _ = _paths(differences)
    if len(new["filaments"]) > MAX_FILAMENTS and len(new["filaments"]) > len(old["filaments"]):
        refuse(Broken(4, "filaments.added", f"the configuration would hold more than "
                                            f"{MAX_FILAMENTS} filaments"), from_file)
    before = {f["id"]: len(f["profiles"]) for f in old["filaments"]}
    for item in new["filaments"]:
        count = len(item["profiles"])
        if count > MAX_PROFILES and count > before.get(item["id"], 0):
            path = filament_paths.get(item["id"], "filaments")
            refuse(Broken(4, f"{path}.profiles", f"{json.dumps(item['name'])} would hold more than "
                                                 f"{MAX_PROFILES} profiles"), from_file)


def _profiles_by_id(configuration):
    return {(f["id"], p["id"]): (f, p) for f in configuration["filaments"]
            for p in f["profiles"]}


def check_with_slice_service(ctx, differences, old, new, from_file):
    """Send every profile whose `overrides` or `filament_overrides` the save adds or changes
    (compared by id with the merged configuration it replaces) to the slice service's check,
    with no printer; a new profile whose two maps are empty is not sent. A problem is `422`;
    a slice service that cannot be reached, `503` with nothing written."""
    _, paths = _paths(differences)
    before = _profiles_by_id(old)
    asked = []
    for key, (filament, profile) in _profiles_by_id(new).items():
        if key in before:
            if all(before[key][1].get(m, {}) == profile.get(m, {}) for m in MAPS):
                continue
        elif not any(profile.get(m) for m in MAPS):
            continue
        asked.append({"path": paths.get(key, f"filaments[{filament['id']}].profiles"
                                             f"[{profile['id']}]"),
                      "alias": filament["catalog_filament"],
                      "overrides": profile.get("overrides", {}),
                      "filament_overrides": profile.get("filament_overrides", {})})
    if not asked:
        return
    try:
        raw = profiles_check(ctx["slice"], {"printers": [], "profiles": asked})
    except (SliceUnreachable, NotOffered) as exc:
        raise FrontError("front.slice_unreachable",
                         f"the slice service's check of the save: {exc}") from None
    problems = json_object(raw.body).get("problems")
    if not isinstance(problems, list):
        raise RuntimeError(f"POST /profiles/check answered no list of problems: "
                           f"{raw.body[:200]!r}")
    if not problems:
        return
    problem = problems[0]
    report = problem.get("report") or {}
    evidence = f"{report.get('code')}, {report.get('detail')}"
    if from_file is not None:
        filament, profile = _named(new, paths, problem.get("path"))
        raise FrontError("front.configuration_file_invalid",
                         f"The slice service's check refused the file's differences: "
                         f"{evidence}.",
                         where={"why": "value", "path": problem.get("path"),
                                "problem": f"{profile} of {filament}: {report.get('message')}"},
                         message=file_message(from_file["file_name"], "value"))
    raise FrontError("front.configuration_invalid",
                     f"The slice service's check refused a profile: {evidence}",
                     where={"path": problem.get("path")})


def _named(configuration, paths, path):
    """(filament name, profile name) of the profile at `path` in the differences."""
    for (filament_id, profile_id), at in paths.items():
        if at == path:
            filament, profile = _profiles_by_id(configuration)[filament_id, profile_id]
            return filament["name"], profile["name"]
    return "?", "?"


# Put back from a file: what the file holds.

@acts_for_group
def file_preview():
    identity = signed_in()
    group = current_group(identity)
    body = json_body()
    if not isinstance(body, dict) or set(body) != PREVIEW_FIELDS:
        raise _bad("POST /api/configuration/file-preview takes differences and from_file")
    chosen = body["from_file"]
    if not isinstance(chosen, dict) or set(chosen) != PREVIEW_FROM_FILE_FIELDS:
        raise _bad(f"from_file does not hold exactly {', '.join(sorted(PREVIEW_FROM_FILE_FIELDS))}")
    from_file = {"group": _group_id(chosen["group"], "from_file.group"),
                 "entry": _entry_id(chosen["entry"], "from_file.entry"),
                 "file_name": "The file"}
    ctx = context()
    differences = checked(body["differences"], from_file)
    stored = _stored_for_write(ctx, group)
    old = merged(DEFAULT_2, stored.differences)
    new = merged(DEFAULT_2, differences)
    whole_enough(differences, new, from_file)
    within_limits(differences, old, new, from_file)
    check_with_slice_service(ctx, differences, old, new, from_file)
    return {"filaments": sorted((f["name"] for f in new["filaments"]), key=sort_key),
            "profiles": sum(len(f["profiles"]) for f in new["filaments"])}


# The Settings step's check.

@acts_for_group
def check_profile():
    identity = signed_in()
    group = current_group(identity)
    body = json_body()
    if not isinstance(body, dict) or set(body) != CHECK_FIELDS:
        raise _bad("POST /api/profiles/check takes exactly "
                   f"{', '.join(sorted(CHECK_FIELDS))}")
    printer = body["printer"]
    if not isinstance(printer, str) or not 1 <= len(printer) <= MAX_PRINTER_CHARS:
        raise _bad("printer is not the name of Orca's printer profile")
    if body["nozzle_flow"] not in FLOWS:
        raise _bad('nozzle_flow is neither "standard" nor "high_flow"')
    for name in ("config_filament_id", "config_profile_id"):
        if not isinstance(body[name], str) or not ID.fullmatch(body[name]):
            raise _bad(f"{name} is not an id of the configuration")
    for name in ("plate_overrides", "plate_filament_overrides"):
        values = body[name]
        if not isinstance(values, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in values.items()):
            raise _bad(f"{name} is not an object of settings, each written as text")
    ctx = context()
    configuration = merged(DEFAULT_2, current(ctx, group).differences)
    found = None
    for index, filament in enumerate(configuration["filaments"]):
        for place, profile in enumerate(filament["profiles"]):
            if (filament["id"], profile["id"]) == (body["config_filament_id"],
                                                   body["config_profile_id"]):
                found = index, place, filament, profile
    if found is None:
        raise _bad("no filament and profile of the configuration have those ids")
    index, place, filament, profile = found
    asked = {"printers": [{"printer": printer, "nozzle_flow": body["nozzle_flow"]}],
             "profiles": [{"path": f"filaments[{index}].profiles[{place}]",
                           "alias": filament["catalog_filament"],
                           "overrides": {**profile["overrides"], **body["plate_overrides"]},
                           "filament_overrides": {**profile["filament_overrides"],
                                                  **body["plate_filament_overrides"]}}]}
    try:
        raw = profiles_check(ctx["slice"], asked)
    except (SliceUnreachable, NotOffered) as exc:
        raise FrontError("front.slice_unreachable", f"the Settings step's check: {exc}") \
            from None
    return json_object(raw.body)


# Format 1's rules (contracts/configuration.md, "When a document is invalid"), for the read of
# a page of before and for the conversion.

def _broken_detail(broken):
    return f"rule {broken.rule}, at {broken.path or 'the document'}: {broken.why}"


def over_size(length):
    """The refusal of a save whose body of `length` bytes the web server would not read
    (server.large_body_refusal): the report a configuration over the limit is refused with,
    since no body that large holds one under it but by padding."""
    return error_report("front.configuration_invalid",
                        f"{_broken_detail(TOO_LARGE)} (a body of {length:,} bytes, not read)",
                        where={"path": ""})


def parse(raw):
    """The format 1 document the bytes `raw` hold and None, or None and the first rule it
    breaks: the lowest rule broken, and among the mistakes of that rule the first the checks
    meet. The checks run in a fixed order of fields, not in the document's order: in each
    object the fields missing (by name) before the fields not listed (in the document's
    order); then the document's `printer`, `upload_units`, `note` and `filaments`; each
    filament's `name`, `colour`, `note` and `profiles`; each profile's `name`, `purpose`,
    `printer`, `filament`, `process`, `note` and `overrides`; filaments and profiles in their
    lists' order."""
    if len(raw) > MAX_CONFIGURATION_BYTES:
        return None, TOO_LARGE
    document = loads(raw)
    if document is NOT_JSON:
        return None, Broken(1, "", "it is not JSON")
    if not isinstance(document, dict):
        return None, NOT_AN_OBJECT
    found = []
    _check_document(document, found.append)
    if found:
        return None, min(found, key=lambda broken: broken.rule)
    return document, None


def _fields(value, kind, path, report):
    required, optional = FIELDS[kind]
    at = (lambda key: f"{path}.{key_shown(key)}") if path else key_shown
    for key in sorted(required - set(value)):
        report(Broken(3, at(key), f"the field {at(key)} is missing"))
    for key in value:
        if key not in required | optional:
            report(Broken(3, at(key), f"the field {at(key)} is not one the configuration "
                                      "has"))


def _text(value, path, low, high, report, what="the field"):
    """Report rule 4 unless `value` is a string of `low` to `high` characters."""
    if not isinstance(value, str):
        report(Broken(4, path, f"{what} {path} is not text"))
    elif not low <= len(value) <= high:
        report(Broken(4, path, f"{what} {path} is not {low} to {high} characters long"))


def _note(value, path, report):
    if "note" in value:
        _text(value["note"], f"{path}.note" if path else "note", 0, MAX_NOTE_CHARS, report)


def _check_document(document, report):
    if "format" not in document:
        report(Broken(2, "format", "the field format is missing"))
    elif not whole(document["format"]) or \
            document["format"] != FORMAT_1:
        report(Broken(2, "format", f"format {value_shown(document['format'])} is not a "
                                   "format this server reads"))
    _fields(document, "document", "", report)
    printer = document.get("printer")
    if "printer" in document and not isinstance(printer, str):
        report(Broken(4, "printer", "the field printer is not text"))
    if "upload_units" in document and document["upload_units"] not in UNITS:
        report(Broken(4, "upload_units", 'upload_units is neither "in" nor "mm"'))
    _note(document, "", report)
    if "filaments" in document:
        filaments = document["filaments"]
        if not isinstance(filaments, list) or not 1 <= len(filaments) <= MAX_FILAMENTS:
            report(Broken(4, "filaments", f"filaments is not a list of 1 to {MAX_FILAMENTS} "
                                          "filaments"))
        else:
            names = set()
            for index, filament in enumerate(filaments):
                _check_filament(filament, f"filaments[{index}]", names,
                                printer if isinstance(printer, str) else None, report)


def _unique_name(name, path, names, which, report):
    """Report rule 4 unless `name` is text of 1 to 40 characters not among `names`."""
    _text(name, path, 1, MAX_NAME_CHARS, report)
    if isinstance(name, str):
        if name in names:
            report(Broken(4, path, f"{which} are named {json.dumps(name)}"))
        names.add(name)


def _check_filament(filament, path, names, printer, report):
    if not isinstance(filament, dict):
        report(Broken(4, path, f"{path} is not an object"))
        return
    _fields(filament, "filament", path, report)
    if "name" in filament:
        _unique_name(filament["name"], f"{path}.name", names, "two filaments", report)
    if "colour" in filament and not (isinstance(filament["colour"], str)
                                     and COLOUR.fullmatch(filament["colour"])):
        report(Broken(4, f"{path}.colour", f"{path}.colour is not # and six hexadecimal "
                                           "digits"))
    _note(filament, path, report)
    if "profiles" in filament:
        profiles = filament["profiles"]
        if not isinstance(profiles, list) or not 1 <= len(profiles) <= MAX_PROFILES:
            report(Broken(4, f"{path}.profiles", f"{path}.profiles is not a list of 1 to "
                                                 f"{MAX_PROFILES} profiles"))
        else:
            profile_names = set()
            for index, profile in enumerate(profiles):
                _check_profile(profile, f"{path}.profiles[{index}]", profile_names, printer,
                               report)


def _check_profile(profile, path, names, printer, report):
    if not isinstance(profile, dict):
        report(Broken(4, path, f"{path} is not an object"))
        return
    _fields(profile, "profile", path, report)
    if "name" in profile:
        _unique_name(profile["name"], f"{path}.name", names, "two profiles of one filament",
                     report)
    if "purpose" in profile:
        _text(profile["purpose"], f"{path}.purpose", 1, MAX_PURPOSE_CHARS, report)
    for key in ("printer", "filament", "process"):
        if key in profile and not isinstance(profile[key], str):
            report(Broken(4, f"{path}.{key}", f"the field {path}.{key} is not text"))
    if isinstance(profile.get("printer"), str) and printer is not None \
            and profile["printer"] != printer:
        report(Broken(5, f"{path}.printer", f"{path}.printer is not the document's printer"))
    _note(profile, path, report)
    if "overrides" in profile:
        overrides = profile["overrides"]
        if not isinstance(overrides, dict):
            report(Broken(4, f"{path}.overrides", f"{path}.overrides is not an object"))
            return
        for key, value in overrides.items():
            at = f"{path}.overrides.{key_shown(key)}"
            if not 1 <= len(key) <= MAX_OVERRIDE_NAME_CHARS:
                report(Broken(6, at, f"an override's name in {path}.overrides is not 1 to "
                                     f"{MAX_OVERRIDE_NAME_CHARS} characters long"))
            elif not isinstance(value, str):
                report(Broken(6, at, f"the override {at} is not written as text"))
