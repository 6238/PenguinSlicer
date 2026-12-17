"""The configuration's format 2, an Onshape group's differences from the built-in default: its
rules, and format 1 turned into differences (docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "An Onshape group's differences, format 2"; contracts/
configuration.md, "Format 2, an Onshape group's differences").

**The rules** (`parse_differences`). Rules 1 to 4 and 6 hold as for format 1, rule 3 over the
fields of format 2 (a field missing; a field not listed is rule 11's); rule 5 is format 1's
only. Then:

7. an `id` missing, of the wrong form (1 to 16 characters of `[a-z0-9]`), repeated where it
   must be unique, or an added item's id of the built-in default's form (begins with `d` and
   is not 8 characters);
8. `download_printers` breaking its form or its limit of 10, or holding two entries of one
   printer type (`model_of`);
9. a profile's `layers` missing (in an added profile) or not one of the three words;
10. `filament_overrides` breaking its form (a name not 1 to 100 characters; a value neither a
    string nor an object of `standard` and/or `high_flow`, each a string). A plain string for
    a `per_variant` setting is the slice service's check's to refuse: the front server reads
    no table of settings at a save;
11. `filaments` or a `catalog_filament` breaking its form (1 to 80 characters, never `" @"`),
    or a field this format does not name;
12. `saved` breaking its form.

In a changed entry a name of `overrides` or `filament_overrides` may map to null (the
default's change of it removed), and a flow of a per-flow value too; never in an added one.
The first rule broken is the lowest, and among its mistakes the first the checks meet.

**Format 1 turned into differences** (`differences_of`), at the first `shape=new` read of an
Onshape group with a format 1 document and no differences. Pure: the route asks the slice
service first (`catalog_request`) and hands its answers in.
"""

import base64
import hashlib
import json
import re
from dataclasses import dataclass

from .sizes import size_text

MAX_CONFIGURATION_BYTES = 262_144
FORMAT_2 = 2
MAX_FILAMENTS = MAX_PROFILES = 20
MAX_NAME_CHARS = 40
MAX_PURPOSE_CHARS = 120
MAX_NOTE_CHARS = 2_000
MAX_OVERRIDE_NAME_CHARS = 100
MAX_CATALOG_FILAMENT_CHARS = 80
MAX_DOWNLOAD_PRINTERS = 10
#: The most of a field's name, and of a wrong value, that a line or an answer shows.
MAX_SHOWN_KEY_CHARS = 200
MAX_SHOWN_VALUE_CHARS = 40
UNITS = ("in", "mm")
LAYERS = ("thin", "medium", "thick")
FLOWS = ("standard", "high_flow")
ID = re.compile(r"[a-z0-9]{1,16}")
#: A save's id, and every history entry's (a printer entry's made by the relay, PenguinSlicer's
#: worked out from the built-in default's `changes`).
SAVE_ID = re.compile(r"[a-z0-9]{20}")
#: The longest name of `saved.by`: a name read from the sign-in, as `from_file`'s names.
MAX_BY_NAME_CHARS = 120
RFC3339_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z")
#: A printer profile's name is its model and its nozzle's size ("Bambu Lab X1 Carbon 0.4
#: nozzle"): the model is the name before the size.
_NOZZLE_SUFFIX = re.compile(r" \d+(?:\.\d+)? nozzle$")

#: The fields of each object of format 2: required, then optional. `id` and an added
#: profile's `layers` are rule 7's and rule 9's when missing, never rule 3's.
FIELDS = {
    "document": ({"format"}, {"saved", "upload_units", "download_printers", "filaments"}),
    "saved": ({"save", "by", "at"}, set()),
    "by": ({"name"}, set()),
    "download_printer": ({"printer", "nozzle_flow"}, set()),
    "filaments": (set(), {"added", "removed", "changed"}),
    "filament": ({"id", "name", "catalog_filament", "profiles"}, {"note"}),
    "changed_filament": ({"id"}, {"name", "profiles"}),
    "profiles": (set(), {"added", "removed", "changed"}),
    "profile": ({"id", "name", "purpose", "layers"},
                {"overrides", "filament_overrides", "note"}),
    "changed_profile": ({"id"}, {"name", "purpose", "layers", "overrides",
                                 "filament_overrides"}),
}
#: The rule a field missing or not listed breaks, by the object it is in (else rule 3 for a
#: field missing, rule 11 for one not listed).
_UNLISTED_RULE = {"saved": 12, "by": 12, "download_printer": 8}


@dataclass(frozen=True)
class Broken:
    """A rule a document breaks: its number, the path of the field, and why, in words a
    person writing a document by hand understands."""

    rule: int
    path: str
    why: str


TOO_LARGE = Broken(1, "", f"it is larger than {size_text(MAX_CONFIGURATION_BYTES)}")
NOT_AN_OBJECT = Broken(1, "", "it is not a JSON object")
NOT_JSON = object()


def loads(raw):
    """The value the bytes `raw` hold, or `NOT_JSON`: bytes that are not JSON, and JSON nested
    deeper than Python's reader goes, count alike as rule 1's "not JSON"."""
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):
        return NOT_JSON


def key_shown(key):
    """A field's name as a path, a line and an answer show it: cut to `MAX_SHOWN_KEY_CHARS`."""
    return key if len(key) <= MAX_SHOWN_KEY_CHARS else key[:MAX_SHOWN_KEY_CHARS] + "…"


def value_shown(value):
    """A value of the wrong form as a sentence shows it: a list or an object by its kind, any
    other value as JSON cut to `MAX_SHOWN_VALUE_CHARS`."""
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "an object"
    text = json.dumps(value)
    return text if len(text) <= MAX_SHOWN_VALUE_CHARS else text[:MAX_SHOWN_VALUE_CHARS] + "…"


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_default_id(identifier):
    """Whether `identifier` has the built-in default's form: it begins with `d` and is not 8
    characters long (the wizard and the conversion make exactly 8)."""
    return identifier.startswith("d") and len(identifier) != 8


def model_of(printer):
    """The printer type (model) a printer profile's name names: the name before its nozzle's
    size ("Bambu Lab X1 Carbon" of "Bambu Lab X1 Carbon 0.4 nozzle"), else the whole name."""
    return _NOZZLE_SUFFIX.sub("", printer)


# The rules.

def parse_differences(raw):
    """The differences the bytes `raw` hold and None, or None and the first rule they break
    (the lowest rule broken, and among its mistakes the first the checks meet)."""
    if len(raw) > MAX_CONFIGURATION_BYTES:
        return None, TOO_LARGE
    document = loads(raw)
    if document is NOT_JSON:
        return None, Broken(1, "", "it is not JSON")
    if not isinstance(document, dict):
        return None, NOT_AN_OBJECT
    found = []
    _Checker(found.append).document(document)
    if found:
        return None, min(found, key=lambda broken: broken.rule)
    return document, None


class _Checker:
    def __init__(self, report, default=False):
        self.report = report
        #: True: the built-in default's own file, whose ids all have the default's form.
        self.default = default

    def broken(self, rule, path, why):
        self.report(Broken(rule, path, why))

    def fields(self, value, kind, path, skip=("id",)):
        required, optional = FIELDS[kind]
        at = (lambda key: f"{path}.{key_shown(key)}") if path else key_shown
        for key in sorted(required - set(value) - set(skip)):
            self.broken(_UNLISTED_RULE.get(kind, 3), at(key), f"the field {at(key)} is missing")
        for key in value:
            if key not in required | optional:
                self.broken(_UNLISTED_RULE.get(kind, 11), at(key),
                            f"{at(key)} is not a field of format 2")

    def text(self, value, path, low, high, rule=4):
        if not isinstance(value, str):
            self.broken(rule, path, f"{path} is not text")
        elif not low <= len(value) <= high:
            self.broken(rule, path, f"{path} is not {low} to {high} characters long")

    def identifier(self, item, path, ids, added):
        at = f"{path}.id"
        value = item.get("id")
        if "id" not in item:
            self.broken(7, at, f"the field {at} is missing")
        elif not isinstance(value, str) or not ID.fullmatch(value):
            self.broken(7, at, f"{at} is not 1 to 16 characters of a to z and 0 to 9")
        elif added and is_default_id(value) != self.default:
            self.broken(7, at, f"{at} has the form of the built-in default's ids"
                        if not self.default else
                        f"{at} does not begin with d, or is 8 characters long")
        elif value in ids:
            self.broken(7, at, f"{at} is {json.dumps(value)} again")
        else:
            ids.add(value)

    def document(self, document):
        if "format" not in document:
            self.broken(2, "format", "the field format is missing")
        elif not whole(document["format"]) or document["format"] != FORMAT_2:
            self.broken(2, "format", f"format {value_shown(document['format'])} is not a "
                                     "format this server reads")
        self.fields(document, "document", "")
        if "saved" in document:
            self.saved(document["saved"])
        if "upload_units" in document and document["upload_units"] not in UNITS:
            self.broken(4, "upload_units", 'upload_units is neither "in" nor "mm"')
        if "download_printers" in document:
            self.download_printers(document["download_printers"])
        if "filaments" in document:
            self.filaments(document["filaments"])

    def saved(self, saved):
        if not isinstance(saved, dict):
            self.broken(12, "saved", "saved is not an object")
            return
        self.fields(saved, "saved", "saved")
        if "save" in saved and not (isinstance(saved["save"], str)
                                    and SAVE_ID.fullmatch(saved["save"])):
            self.broken(12, "saved.save", "saved.save is not 20 characters of a to z and 0 "
                                          "to 9")
        if "by" in saved:
            by = saved["by"]
            if not isinstance(by, dict):
                self.broken(12, "saved.by", "saved.by is not an object")
            else:
                self.fields(by, "by", "saved.by")
                if "name" in by:
                    self.text(by["name"], "saved.by", 1, MAX_BY_NAME_CHARS, rule=12)
        if "at" in saved and not (isinstance(saved["at"], str)
                                  and RFC3339_UTC.fullmatch(saved["at"])):
            self.broken(12, "saved.at", "saved.at is not a time in UTC")

    def download_printers(self, printers):
        if not isinstance(printers, list):
            self.broken(8, "download_printers", "download_printers is not a list")
            return
        if len(printers) > MAX_DOWNLOAD_PRINTERS:
            self.broken(8, "download_printers", "download_printers holds more than "
                                                f"{MAX_DOWNLOAD_PRINTERS} printer types")
            return
        models = set()
        for index, item in enumerate(printers):
            path = f"download_printers[{index}]"
            if not isinstance(item, dict):
                self.broken(8, path, f"{path} is not an object")
                continue
            self.fields(item, "download_printer", path)
            if "printer" in item:
                self.text(item["printer"], f"{path}.printer", 1, MAX_NAME_CHARS * 3, rule=8)
            if "nozzle_flow" in item and item["nozzle_flow"] not in FLOWS:
                self.broken(8, f"{path}.nozzle_flow", f"{path}.nozzle_flow is neither "
                                                      '"standard" nor "high_flow"')
            if isinstance(item.get("printer"), str):
                model = model_of(item["printer"])
                if model in models:
                    self.broken(8, path, f"{path} is a second entry for {model}")
                models.add(model)

    def filaments(self, filaments):
        if not isinstance(filaments, dict):
            self.broken(11, "filaments", "filaments is not an object")
            return
        self.fields(filaments, "filaments", "filaments")
        names = set()
        for which in ("added", "removed", "changed"):
            if which in filaments and not isinstance(filaments[which], list):
                self.broken(11, f"filaments.{which}", f"filaments.{which} is not a list")
        added = filaments.get("added")
        if isinstance(added, list):
            ids = set()
            for index, item in enumerate(added):
                self.filament(item, f"filaments.added[{index}]", ids, names)
        removed = filaments.get("removed")
        if isinstance(removed, list):
            self.removed(removed, "filaments.removed")
        changed = filaments.get("changed")
        if isinstance(changed, list):
            ids = set()
            for index, item in enumerate(changed):
                self.changed_filament(item, f"filaments.changed[{index}]", ids)

    def removed(self, removed, path):
        seen = set()
        for index, value in enumerate(removed):
            at = f"{path}[{index}]"
            if not isinstance(value, str) or not ID.fullmatch(value):
                self.broken(7, at, f"{at} is not 1 to 16 characters of a to z and 0 to 9")
            elif value in seen:
                self.broken(7, at, f"{at} is {json.dumps(value)} again")
            else:
                seen.add(value)

    def name(self, value, path, names, which):
        self.text(value, path, 1, MAX_NAME_CHARS)
        if isinstance(value, str):
            if value in names:
                self.broken(4, path, f"{which} are named {json.dumps(value)}")
            names.add(value)

    def note(self, item, path):
        if "note" in item:
            self.text(item["note"], f"{path}.note", 0, MAX_NOTE_CHARS)

    def filament(self, item, path, ids, names):
        if not isinstance(item, dict):
            self.broken(11, path, f"{path} is not an object")
            return
        self.identifier(item, path, ids, added=True)
        self.fields(item, "filament", path)
        if "name" in item:
            self.name(item["name"], f"{path}.name", names, "two filaments")
        if "catalog_filament" in item:
            self.catalog_filament(item["catalog_filament"], f"{path}.catalog_filament")
        self.note(item, path)
        if "profiles" in item:
            profiles = item["profiles"]
            if not isinstance(profiles, list) or not 1 <= len(profiles) <= MAX_PROFILES:
                self.broken(4, f"{path}.profiles", f"{path}.profiles is not a list of 1 to "
                                                   f"{MAX_PROFILES} profiles")
            else:
                profile_ids, profile_names = set(), set()
                for index, profile in enumerate(profiles):
                    self.profile(profile, f"{path}.profiles[{index}]", profile_ids,
                                 profile_names)

    def catalog_filament(self, value, path):
        if not isinstance(value, str) or not 1 <= len(value) <= MAX_CATALOG_FILAMENT_CHARS:
            self.broken(11, path, f"{path} is not 1 to {MAX_CATALOG_FILAMENT_CHARS} "
                                  "characters of text")
        elif " @" in value:
            self.broken(11, path, f"{path} names a filament profile, not a catalog filament")

    def changed_filament(self, item, path, ids):
        if not isinstance(item, dict):
            self.broken(11, path, f"{path} is not an object")
            return
        self.identifier(item, path, ids, added=False)
        self.fields(item, "changed_filament", path)
        if "name" in item:
            self.text(item["name"], f"{path}.name", 1, MAX_NAME_CHARS)
        if "profiles" not in item:
            return
        profiles = item["profiles"]
        at = f"{path}.profiles"
        if not isinstance(profiles, dict):
            self.broken(11, at, f"{at} is not an object")
            return
        self.fields(profiles, "profiles", at)
        for which in ("added", "removed", "changed"):
            if which in profiles and not isinstance(profiles[which], list):
                self.broken(11, f"{at}.{which}", f"{at}.{which} is not a list")
        if isinstance(profiles.get("added"), list):
            profile_ids, profile_names = set(), set()
            for index, profile in enumerate(profiles["added"]):
                self.profile(profile, f"{at}.added[{index}]", profile_ids, profile_names)
        if isinstance(profiles.get("removed"), list):
            self.removed(profiles["removed"], f"{at}.removed")
        if isinstance(profiles.get("changed"), list):
            profile_ids = set()
            for index, profile in enumerate(profiles["changed"]):
                self.changed_profile(profile, f"{at}.changed[{index}]", profile_ids)

    def profile(self, item, path, ids, names):
        if not isinstance(item, dict):
            self.broken(4, path, f"{path} is not an object")
            return
        self.identifier(item, path, ids, added=True)
        self.fields(item, "profile", path, skip=("id", "layers"))
        if "name" in item:
            self.name(item["name"], f"{path}.name", names, "two profiles of one filament")
        if "purpose" in item:
            self.text(item["purpose"], f"{path}.purpose", 1, MAX_PURPOSE_CHARS)
        if "layers" not in item:
            self.broken(9, f"{path}.layers", f"the field {path}.layers is missing")
        self.layers(item, path)
        self.note(item, path)
        self.overrides(item, path, nulls=False)

    def changed_profile(self, item, path, ids):
        if not isinstance(item, dict):
            self.broken(4, path, f"{path} is not an object")
            return
        self.identifier(item, path, ids, added=False)
        self.fields(item, "changed_profile", path)
        if "name" in item:
            self.text(item["name"], f"{path}.name", 1, MAX_NAME_CHARS)
        if "purpose" in item:
            self.text(item["purpose"], f"{path}.purpose", 1, MAX_PURPOSE_CHARS)
        self.layers(item, path)
        self.overrides(item, path, nulls=True)

    def layers(self, item, path):
        if "layers" in item and item["layers"] not in LAYERS:
            self.broken(9, f"{path}.layers", f"{path}.layers must be thin, medium or thick, "
                                             f"not {value_shown(item['layers'])}")

    def overrides(self, item, path, nulls):
        if "overrides" in item:
            overrides = item["overrides"]
            at = f"{path}.overrides"
            if not isinstance(overrides, dict):
                self.broken(4, at, f"{at} is not an object")
            else:
                for key, value in overrides.items():
                    where = f"{at}.{key_shown(key)}"
                    if not 1 <= len(key) <= MAX_OVERRIDE_NAME_CHARS:
                        self.broken(6, where, f"an override's name in {at} is not 1 to "
                                              f"{MAX_OVERRIDE_NAME_CHARS} characters long")
                    elif not (isinstance(value, str) or (nulls and value is None)):
                        self.broken(6, where, f"the override {where} is not written as text")
        if "filament_overrides" in item:
            values = item["filament_overrides"]
            at = f"{path}.filament_overrides"
            if not isinstance(values, dict):
                self.broken(10, at, f"{at} is not an object")
                return
            for key, value in values.items():
                where = f"{at}.{key_shown(key)}"
                if not 1 <= len(key) <= MAX_OVERRIDE_NAME_CHARS:
                    self.broken(10, where, f"a filament setting's name in {at} is not 1 to "
                                           f"{MAX_OVERRIDE_NAME_CHARS} characters long")
                elif not _filament_value(value, nulls):
                    self.broken(10, where, f"{where} is neither text nor an object of "
                                           "standard and high_flow, each text")


def _filament_value(value, nulls):
    if isinstance(value, str) or (nulls and value is None):
        return True
    if not isinstance(value, dict) or not value or not set(value) <= set(FLOWS):
        return False
    return all(isinstance(v, str) or (nulls and v is None) for v in value.values())


#: The built-in default's own fields.
DEFAULT_FIELDS = {"format", "default_version", "upload_units", "filaments", "dropped",
                  "changes"}


def default_problem(document):
    """The first rule the built-in default's file `document` breaks, or None: its fields, its
    `default_version` derived from `changes`, 1 to 20 filaments each as an added filament of
    format 2 but with ids of the default's own form."""
    found = []
    checker = _Checker(found.append, default=True)
    if set(document) != DEFAULT_FIELDS:
        found.append(Broken(11, "", "the built-in default does not hold exactly "
                                    f"{', '.join(sorted(DEFAULT_FIELDS))}"))
    elif document["format"] != FORMAT_2 or document["upload_units"] not in UNITS:
        found.append(Broken(2, "format", "format or upload_units is not format 2's"))
    elif not isinstance(document["changes"], list) or not document["changes"] or \
            document["default_version"] != \
            f"{document['changes'][-1].get('at')}.{len(document['changes'])}":
        found.append(Broken(4, "default_version", "default_version is not derived from "
                                                  "changes"))
    elif not isinstance(document["filaments"], list) or \
            not 1 <= len(document["filaments"]) <= MAX_FILAMENTS:
        found.append(Broken(4, "filaments", f"filaments is not a list of 1 to "
                                            f"{MAX_FILAMENTS} filaments"))
    else:
        ids, names = set(), set()
        for index, item in enumerate(document["filaments"]):
            checker.filament(item, f"filaments[{index}]", ids, names)
    return min(found, key=lambda broken: broken.rule) if found else None


# Format 1 turned into differences.

#: The bounds of `POST /catalog/entries`' `process_names` (contracts/slice-http-interface.md,
#: "The wider catalog and profiles"): a name past them is never sent and reads as lost.
MAX_PROCESS_NAMES = 100
MAX_PROCESS_NAME_CHARS = 120
#: Own filament profiles the slice service writes itself, each with the built-in default's
#: filament that replaced it: a format 1 filament on one is matched to that filament whatever
#: its name or catalog filament, never added (the one rule for an own filament profile).
OWN_FILAMENT_PROFILES = {"Polymaker G-Flex PETG @BBL H2S": "dgflex"}
#: The order a word is preferred in: an exact set named by two words (Thin as Medium), or a
#: tie in layer height, goes to Medium.
_WORD_ORDER = ("medium", "thin", "thick")


def alias_of(filament_profile):
    """A filament profile's catalog filament: its name before `" @"`."""
    return filament_profile.split(" @", 1)[0]


def derived_id(prefix, name, used):
    """An added item's id: the first 8 characters of a base-32 SHA-256 of `prefix`, a line
    break and `name`, in lower case; one in `used` has its last character replaced by the
    first digit that makes it new."""
    digest = hashlib.sha256(f"{prefix}\n{name}".encode()).digest()
    base = base64.b32encode(digest).decode().lower()[:8]
    if base not in used:
        return base
    for digit in "0123456789":
        if base[:7] + digit not in used:
            return base[:7] + digit
    raise ValueError(f"no free id for {name!r}")  # pragma: no cover - eleven of one base


def target(document, table):
    """(the printer type for download or None, the printer type and nozzle the profiles'
    layers are worked out on): format 1's `printer` when the catalog holds it, with its
    catalog's flow (High Flow where the catalog has it, but standard for a 0.2 mm nozzle),
    else the built-in default's."""
    from .configuration_merge import DEFAULT_PRINTER

    printer = document.get("printer")
    rows = [p for p in table.get("catalog", {}).get("printers", []) if p.get("name") == printer]
    if printer == DEFAULT_PRINTER["printer"] or not rows:
        return None, dict(DEFAULT_PRINTER)
    flows = {row.get("nozzle_flow") for row in rows}
    small = any(row.get("nozzle_diameter_mm") == 0.2 for row in rows)
    flow = "high_flow" if "high_flow" in flows and not (small and "standard" in flows) \
        else "standard"
    chosen = {"printer": printer, "nozzle_flow": flow}
    return chosen, dict(chosen)


def _processes(document):
    """Every profile's `process` of a format 1 document, each once, in document order."""
    found = []
    for filament in document.get("filaments", []):
        for profile in filament.get("profiles", []):
            if profile.get("process") not in found:
                found.append(profile.get("process"))
    return found


def catalog_request(document, table):
    """The body of `POST /catalog/entries` the conversion of `document` (format 1, valid)
    sends: the printer type and nozzle its layers are worked out on, no filament, and its
    profiles' Orca print settings within the route's bounds."""
    names = [name for name in _processes(document)
             if isinstance(name, str) and 1 <= len(name) <= MAX_PROCESS_NAME_CHARS]
    return {"printers": [target(document, table)[1]], "filaments": [],
            "process_names": names[:MAX_PROCESS_NAMES]}


class _Layers:
    """Each format 1 `process` as a word and the values it carries, on one printer type and
    nozzle, from the slice service's answer."""

    def __init__(self, printer, entries, follows):
        self.row = entries.get("layers", {}).get(printer)
        self.named = {p["name"]: p for p in entries.get("named_processes", [])}
        self.heights = {p["name"]: p.get("layer_height")
                        for p in entries.get("processes", []) + entries.get(
                            "named_processes", [])}
        self.values = entries.get("process_values", {})
        self.follows = follows

    def convert(self, process):
        """(the word, the overrides it carries) for `process`; Medium and none for a set the
        catalog lacks."""
        if self.row is None or process not in self.named:
            return "medium", {}
        words = [w for w in _WORD_ORDER if self.row.get(w) == process]
        if words:
            word = words[0]
        else:
            height = self.heights.get(process)
            if not isinstance(height, (int, float)):
                return "medium", {}
            word = min(_WORD_ORDER, key=lambda w: (
                round(abs(height - (self.heights.get(self.row.get(w)) or 0)), 6),
                _WORD_ORDER.index(w)))
        named = self.values.get(process, {})
        own = self.values.get(self.row.get(word), {})
        carried = {key: value for key, value in named.items()
                   if key not in self.follows and own.get(key) != value}
        return word, carried


def merged_problem(configuration, paths=None):
    """The rule 4 a merged configuration breaks whatever its limits, or None: it holds no
    filament, or a filament with no profile (the page takes neither). `paths` maps a
    filament's id to its path in the differences, for the path reported."""
    if not configuration["filaments"]:
        return Broken(4, "filaments", "the configuration holds no filament")
    for item in configuration["filaments"]:
        if not item["profiles"]:
            path = f"{(paths or {}).get(item['id'], 'filaments')}.profiles"
            return Broken(4, path, f"the filament {json.dumps(item['name'])} holds no profile")
    return None


def conversion_problem(differences, default):
    """The first rule converted `differences` break as a read holds them (as the bytes stored,
    with the size), or the merged configuration's rule 4 (`merged_problem`); else None."""
    from .configuration_merge import merged

    _, broken = parse_differences(json.dumps({"format": FORMAT_2, **differences}).encode())
    return broken or merged_problem(merged(default, differences))


#: Why a profile is left out of the conversion.
NO_CATALOG_FILAMENT = "its filament profile names no catalog filament"


def differences_of(document, *, default, default_1, table, entries):
    """The differences of `conversion`, without what it left out."""
    return conversion(document, default=default, default_1=default_1, table=table,
                      entries=entries)[0]


def conversion(document, *, default, default_1, table, entries):
    """(the differences of a valid format 1 `document` from the built-in default `default`,
    what was left out). `printer` becomes `download_printers`, each profile's `process` a
    Layers word with the values it carries, filaments are matched to the default's by name
    and catalog filament (or by the own filament profile), a field equal to today's format 1
    default file (`default_1`) is no difference, and every other filament or profile is added
    with a derived id. `table` is the format 2 table of settings (its printers and
    `follows_nozzle`), `entries` the slice service's answer to `catalog_request`.

    The result always passes the rules a read holds differences to (`conversion_problem`),
    by these rules, in order: a split filament's later names take the next number no
    filament of the document and no earlier split holds; a catalog filament past 80
    characters is cut to 80; a profile whose filament profile names no catalog filament (its
    `filament` empty or beginning `" @"`) is left out, and a filament left with no profile
    with it; then, while the result still breaks a rule (its size above all, since each
    converted profile gains the values its set carries), the last added filament, else the
    last changed one, is left out. Each item left out is `{"filament", "profile" (None for a
    whole filament), "why"}`."""
    left_out = []
    download, printer = target(document, table)
    follows = {s["name"] for s in table.get("settings", []) if s.get("follows_nozzle")}
    layers = _Layers(printer["printer"], entries, follows)
    result = {"format": FORMAT_2}
    if document.get("upload_units", default["upload_units"]) != default["upload_units"]:
        result["upload_units"] = document["upload_units"]
    if download is not None:
        result["download_printers"] = [download]
    added, changed, matched = [], [], set()
    used = set()
    for filament in _split(document, left_out):
        source = _match(filament, default, matched)
        if source is None:
            added.append(_added_filament(filament, layers, used))
            continue
        matched.add(source["id"])
        change = _changed_filament(filament, source, default_1, layers)
        if change is not None:
            changed.append(change)
    filaments = {}
    if added:
        filaments["added"] = added
    if changed:
        filaments["changed"] = changed
    if filaments:
        result["filaments"] = filaments
    return _held(result, default, left_out), left_out


def _held(result, default, left_out):
    """`result` with entries left out from the end until it breaks no rule
    (`conversion_problem`), each reported in `left_out`."""
    names = {item["id"]: item["name"] for item in default["filaments"]}
    while (broken := conversion_problem(result, default)) is not None:
        filaments = result.get("filaments", {})
        which = "added" if filaments.get("added") else "changed" \
            if filaments.get("changed") else None
        if which is None:
            # Nothing left to leave out but the document's own fields, which always pass.
            kept = {key: result[key] for key in ("format", "upload_units") if key in result}
            left_out.append({"filament": None, "profile": None,
                             "why": f"the converted configuration broke rule {broken.rule}: "
                                    f"{broken.why}"})
            return kept
        item = filaments[which].pop()
        if not filaments[which]:
            del filaments[which]
        if not filaments:
            del result["filaments"]
        left_out.append({"filament": item.get("name", names.get(item["id"])),
                         "profile": None,
                         "why": f"the converted configuration broke rule {broken.rule}: "
                                f"{broken.why}"})
    return result


def _catalog_filament(filament_profile):
    """The catalog filament a format 1 profile's `filament` names, cut to 80 characters, or
    None when it names none (empty, or beginning `" @"`)."""
    alias = alias_of(filament_profile)
    return alias[:MAX_CATALOG_FILAMENT_CHARS] if alias else None


def _split(document, left_out):
    """The format 1 filaments, each split into one filament per catalog filament its profiles
    name (the later ones named "<name> 2", "<name> 3", each the next number free among the
    document's names and the names given before it, cut to 40 characters), each `(name,
    catalog filament, own filament's default id or None, profiles, note)`. A profile naming no
    catalog filament is left out, reported in `left_out`."""
    split = []
    taken = {filament["name"] for filament in document.get("filaments", [])}
    for filament in document.get("filaments", []):
        groups = {}
        for profile in filament["profiles"]:
            alias = _catalog_filament(profile["filament"])
            if alias is None:
                left_out.append({"filament": filament["name"], "profile": profile["name"],
                                 "why": NO_CATALOG_FILAMENT})
                continue
            groups.setdefault(alias, []).append(profile)
        for place, (alias, profiles) in enumerate(groups.items()):
            name = filament["name"]
            number = place + 1
            while place:
                suffix = f" {number}"
                name = filament["name"][:MAX_NAME_CHARS - len(suffix)] + suffix
                if name not in taken:
                    taken.add(name)
                    break
                number += 1
            own = OWN_FILAMENT_PROFILES.get(profiles[0]["filament"])
            split.append({"name": name, "catalog_filament": alias, "own": own,
                          "profiles": profiles, "note": filament.get("note")
                          if not place else None})
    return split


def _match(filament, default, matched):
    for source in default["filaments"]:
        if source["id"] in matched:
            continue
        if filament["own"] is not None and source["id"] == filament["own"]:
            return source
        if filament["own"] is None and source["name"] == filament["name"] \
                and source["catalog_filament"] == filament["catalog_filament"]:
            return source
    return None


def _entry(profile, layers, used, filament_overrides):
    word, carried = layers.convert(profile["process"])
    entry = {"id": derived_id("p", profile["name"], used), "name": profile["name"],
             "purpose": profile["purpose"], "layers": word,
             "overrides": {**carried, **profile.get("overrides", {})},
             "filament_overrides": dict(filament_overrides)}
    used.add(entry["id"])
    if "note" in profile:
        entry["note"] = profile["note"]
    return entry


def _added_filament(filament, layers, used):
    identifier = derived_id("f", filament["name"], used)
    used.add(identifier)
    profile_ids = set()
    item = {"id": identifier, "name": filament["name"],
            "catalog_filament": filament["catalog_filament"],
            "profiles": [_entry(p, layers, profile_ids, {}) for p in filament["profiles"]]}
    if filament["note"] is not None:
        item["note"] = filament["note"]
    return item


def _old_default(default_1, *names):
    for name in names:
        for filament in default_1["filaments"]:
            if filament["name"] == name:
                return filament
    return None


def _changed_filament(filament, source, default_1, layers):
    """The changed entry of the default's filament `source` for the format 1 `filament`, or
    None when nothing differs."""
    change = {"id": source["id"]}
    if filament["name"] != source["name"]:
        change["name"] = filament["name"]
    old_default = _old_default(default_1, filament["name"], source["name"])
    by_name = {p["name"]: p for p in source["profiles"]}
    taken = {p["id"] for p in source["profiles"]}
    added, changed = [], []
    for profile in filament["profiles"]:
        mine = by_name.pop(profile["name"], None)
        if mine is None:
            extra = source["profiles"][0].get("filament_overrides", {}) \
                if filament["own"] is not None else {}
            added.append(_entry(profile, layers, taken, extra))
            continue
        before = None if old_default is None else next(
            (p for p in old_default["profiles"] if p["name"] == profile["name"]), None)
        profile_change = _changed_profile(profile, mine, before, layers)
        if profile_change is not None:
            changed.append(profile_change)
    profiles = {}
    if added:
        profiles["added"] = added
    if changed:
        profiles["changed"] = changed
    if profiles:
        change["profiles"] = profiles
    return change if len(change) > 1 else None


def _changed_profile(profile, mine, before, layers):
    """The changed entry of the default's profile `mine` for the format 1 `profile`, `before`
    the same profile in today's format 1 default file (or None): a field equal to `before`'s
    is no difference; another is one where it differs from `mine`."""
    change = {"id": mine["id"]}
    if (before is None or profile["purpose"] != before["purpose"]) \
            and profile["purpose"] != mine["purpose"]:
        change["purpose"] = profile["purpose"]
    same_process = before is not None and profile["process"] == before["process"]
    word, carried = ("", {}) if same_process else layers.convert(profile["process"])
    if not same_process and word != mine["layers"]:
        change["layers"] = word
    values = {**carried, **profile.get("overrides", {})}
    followed = before.get("overrides", {}) if before is not None else {}
    defaults = mine.get("overrides", {})
    overrides = {}
    for key in sorted(set(values) | set(followed)):
        if key in followed and values.get(key) == followed[key]:
            continue
        if values.get(key) != defaults.get(key):
            overrides[key] = values.get(key)
    if overrides:
        change["overrides"] = overrides
    return change if len(change) > 1 else None
