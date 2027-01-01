#!/usr/bin/env python3
"""Flatten Orca Slicer profile inheritance chains into self-contained JSON.

Orca's vendor profiles are chains: a Bambu printer profile inherits from a
family profile, which inherits from a base, and each file holds only the keys
it overrides. The command line does not resolve those chains: it loads exactly
the keys in the files it is given and fills the rest with built-in defaults,
silently. The desktop app's export does not help either: it writes the user
preset's differences plus its parent's name. So the profiles the slice service
ships in src/penguin_slice/profiles/ are produced by this script from the tree
inside the installed Orca build, and an integration test fails when they drift.

It writes three things: the three default profiles (profiles/printer.json,
filament.json, process.json); the catalog in profiles/catalog/; and the table of
layers, profiles/layers-table.json. Profiles are found by their `name` field
through an index over the BBL tree and Orca's separate filament library,
because many BBL filaments sit in vendor subfolders and inherit from a library
base.

The catalog (the wider profile catalog's details, "What the build takes" and
"How it is stored") holds every instantiable machine profile of the BBL tree but
those of the models with two nozzles (TWO_NOZZLE_MODELS), each with the flows it
is built for: a flow is in when "<main extruder's type> <flow>" is in its
printer_extruder_variant, but a 0.2 mm nozzle is standard only. It holds every
instantiable filament profile and set of Orca print settings of the BBL tree
whose compatible_printers names one of those machine profiles, with its fits,
the pairs (printer, nozzle_flow) it may be sliced with: a filament profile fits
each flow of each machine profile it names, marked `no_high_flow_form` where its
filament_extruder_variant lacks the High Flow string; Orca print settings fit a
flow only where print_extruder_variant holds its string. The files are grouped:
one per printer type (printer/), one per catalog filament (filament/, the part of
a filament profile's name before " @"), each a `shared` part and each profile's
own settings, and one flattened file per set of Orca print settings (process/),
with index.json. What the build leaves out of the BBL tree is listed in the index's
`skipped`.

The printers of other makers are the rows of OTHER_PRINTERS, one for each nozzle and flow, with
Orca's print settings for them, the maker's own filament profiles and those of Orca's filament
library (add_other_printers says by which rules). Their filament profiles are stored apart
from the Bambu Lab ones, so that those files stay as they are: one file per catalog filament
in other/, and other-with.json, the values a library profile takes from one of the maker's own.

The offered list (profiles/offered.json) is checked against the catalog, and its
`removed` entries are left out of it.

The table of layers holds, for each machine profile, the three Orca print
settings Thin, Medium and Thick slice with, by the profiles design's rule
(`layers_table`).

An own filament profile is a filament profile PenguinSlicer writes itself: one
hand-written file in profiles/own/filament/ (the folder is the --own-filaments
argument, and build_catalog's `own_filaments`) holding its `name`, its
`parent` (an Orca filament profile of the catalog), the `compatible_printers`
it fits, the `settings` it replaces and the `source` of its figures. It is
written into the catalog as its parent's flattened profile with the replaced
settings, the name and the printers written over it. The build fails, naming
the fault, on a replaced setting the parent does not hold (the pinned Orca
ignores an unknown setting without a word), a value of another form or length
than the parent's, a value equal to the parent's, a name or a filament_id of
an Orca filament profile, a parent missing from the catalog, or a printer the
parent does not fit.

Two selections cannot be inherited because they are not part of any vendor
profile - the desktop app makes them from the device or the plate picker, and
the command line has no such thing. This script writes them in explicitly:

  * the nozzle's flow, through `nozzle_volume_type` (see below), and
  * the Textured PEI Plate, through `curr_bed_type`.

The default printer profile is written with both, for its High Flow nozzle; a
catalog printer profile is stored without them, and the slice service writes
them when it assembles a printer type and nozzle (penguin_slice/catalog.py).

Usage (after `make -C slice install`):

    uv run --project slice python slice/scripts/flatten_orca_profiles.py

Options:
    --profile-dir DIR   Orca's BBL vendor tree (default: inside the installed Orca)
    --out DIR           Output directory (default: src/penguin_slice/profiles)
    --catalog-out DIR   Catalog directory (default: src/penguin_slice/profiles/catalog)
    --own-filaments DIR The own filament profiles (default: src/penguin_slice/profiles/own/filament)
    --offered FILE      The offered list (default: src/penguin_slice/profiles/offered.json)
    --layers-out FILE   The table of layers (default: src/penguin_slice/profiles/layers-table.json)
    --no-catalog        Write the three defaults only
    --audit-only        Print the audit, write nothing
"""
import argparse
import json
import re
import sys
from pathlib import Path

from penguin_slice.build_plates import taken_by
from penguin_slice.catalog import (
    FLOW_VARIANT_WORDS, FLOWS, LAYERS, LAYERS_PATH, OFFERED_PATH, OTHER_WITH_FILE, alias_of, is_standard_only,
    offered_names, offered_problems,
)
from penguin_slice.slicer import PKG, orca_bin

CATALOG_OUT = PKG / "profiles" / "catalog"
# The own filament profiles: hand-written, one file each, never generated.
OWN_FILAMENT_DIR = PKG / "profiles" / "own" / "filament"
# The fields of an own filament profile's file, all required.
OWN_FIELDS = {"name", "parent", "compatible_printers", "settings", "source"}
# Written from the file's own fields, so never a replaced setting.
OWN_WRITTEN = ("name", "compatible_printers")
# Written by the build into every flattened profile (flatten_indexed, and the kind of the
# file), so never a replaced setting either.
BUILD_WRITTEN = ("inherits", "from", "type")

# The models with two nozzles, which the build leaves out (the plan's backlog entry "One
# nozzle of a two-nozzle printer"), each machine profile listed in the index's `skipped`
# with the filament profiles and Orca print settings that fit only them.
TWO_NOZZLE_MODELS = ("Bambu Lab H2D", "Bambu Lab H2D Pro", "Bambu Lab X2D")


def _nozzles(orca, model, sizes, flow="standard", filaments_of=None):
    """Rows of OTHER_PRINTERS: `model`'s nozzles of one flow, `orca` being Orca's name of the
    machine profile and `filaments_of` that of the one whose filament profiles it takes."""
    ours = model + (" HF" if flow == "high_flow" else "")
    return tuple({"vendor": "Prusa", "profile": orca.format(size), "name": f"{ours} {size} nozzle", "model": model,
                  "flow": flow, "printer_file": "gcode", "filaments_of": (filaments_of or orca).format(size)}
                 for size in sizes)


_FOUR, _SIX = ("0.25", "0.4", "0.6", "0.8"), ("0.25", "0.3", "0.4", "0.5", "0.6", "0.8")
_WIDE = ("0.4", "0.5", "0.6", "0.8")
# The printers of other makers than Bambu Lab, one row for each nozzle and flow: the folder of
# Orca's profile tree (`vendor`), Orca's name of the machine profile (`profile`), our `name` and
# `model` for it, its `flow`, what the printer itself takes (`printer_file`, the sliced file's
# summary) and the machine profile whose filament profiles it takes (`filaments_of`). Orca lists
# the CORE One L in two filament profiles only, and names the CORE One's as its defaults.
OTHER_PRINTERS = (
    *_nozzles("Prusa MK3S {} nozzle", "Prusa MK3S+", _FOUR),
    *_nozzles("Prusa MK3.5 {} nozzle", "Prusa MK3.5", _FOUR),
    *_nozzles("Prusa MK4 {} nozzle", "Prusa MK4", _FOUR),
    *_nozzles("Prusa MK4S {} nozzle", "Prusa MK4S", _SIX),
    *_nozzles("Prusa MK4S HF{} nozzle", "Prusa MK4S", _WIDE, "high_flow"),
    *_nozzles("Prusa MINIIS {} nozzle", "Prusa MINI+", _FOUR),
    *_nozzles("Prusa XL {} nozzle", "Prusa XL", _SIX),
    *_nozzles("Prusa CORE One {} nozzle", "Prusa CORE One", _SIX),
    *_nozzles("Prusa CORE One HF {} nozzle", "Prusa CORE One", _WIDE, "high_flow"),
    *_nozzles("Prusa CORE One L {} nozzle", "Prusa CORE One L", _WIDE, filaments_of="Prusa CORE One {} nozzle"),
    *_nozzles("Prusa CORE One L HF {} nozzle", "Prusa CORE One L", _WIDE, "high_flow", "Prusa CORE One HF {} nozzle"),
)
# The start G-code lines Orca's one-tool Prusa XL profile leaves out, for which the printer asks
# at every print: {model: (the line they follow, the lines)}. They are those of its five-tool
# profile, whose speeds and accelerations are the same.
START_LINES = {"Prusa XL": ('M862.3 P "XL" ; printer model check',
                            ("M862.5 P2 ; g-code level check", 'M862.6 P"Input shaper" ; FW feature check'))}
# The start of the names of a maker's own profiles of a plain material, whose catalog filament
# is Bambu Lab's and the library's "Generic ...", and the one whose name differs there.
OWN_GENERIC, OUR_GENERIC = "Prusa Generic ", "Generic "
SAME_FILAMENT = {"Generic FLEX": "Generic TPU"}
# The maker's own filament profiles left out: those for a High Flow nozzle of the MK3.5 and MINI+,
# for which Orca has no machine profile (the plan's backlog entry).
OWN_LEFT_OUT = " HF"
# The words a Prusa knows for a plastic (Prusa's firmware 9.2.0, read): it compares the sliced
# file's `filament_type` with the loaded filament's word by exact text, and asks when they differ.
PLASTIC_WORDS = ("PLA", "PETG", "ASA", "PC", "PVB", "ABS", "HIPS", "PP", "FLEX", "PA", "PPS", "PPA", "PVA", "BVOH")
# What a library filament profile takes from the maker's own of the same plastic: the settings
# that belong to the printer, each with what it is where the maker's leaves it out (None: the
# library's value stands).
TAKEN = {"filament_start_gcode": [""], "enable_pressure_advance": ["0"], "pressure_advance": ["0"],
         "chamber_temperature": None, "idle_temperature": None}
FLOW_LIMIT = "filament_max_volumetric_speed"      # the lower of the two holds
# The families of Orca print settings of other makers that are never offered, in capitals: the
# soluble ones need two filaments, and the High Flow one has no machine profile.
OTHER_LEFT_OUT = ("SOLUBLE FULL", "SOLUBLE INTERFACE", "HIGH FLOW")
# The families of Orca print settings that are not general-purpose, never a candidate of the
# table of layers (the words between "mm " and " @").
NOT_GENERAL_PURPOSE = ("Strength", "High Quality")
# No catalog file is larger than this (the owner's "no very large files", for the repository's
# sake; a fast test holds it). Nothing that reads the files has a limit.
MAX_CATALOG_FILE_BYTES = 512 * 1024
CATALOG_FORMAT = 1

# Output file stem -> (subdirectory of the vendor tree, profile name).
PROFILE_SOURCES = {
    "printer": ("machine", "Bambu Lab H2S 0.6 nozzle"),
    "filament": ("filament", "Generic PETG @BBL H2S"),
    "process": ("process", "0.24mm Balanced Quality @BBL H2S 0.6 nozzle"),
}

# The nozzle we print with. Orca stores every variant-aware value as an array
# parallel to the profile's *_extruder_variant array, and resolves it at slice
# time: Print::apply calls DynamicPrintConfig::update_values_to_printer_extruders,
# which asks get_index_for_extruder for the index whose variant string equals
# "<extruder_type> <nozzle_volume_type>". Nothing in the vendor profiles selects
# a variant; the machine profile only records default_nozzle_volume_type, which
# the command line never reads. Without the explicit nozzle_volume_type below,
# the CLI falls back to nvtStandard = index 0.
EXTRUDER_TYPE = "Direct Drive"
NOZZLE_VOLUME_TYPE = "High Flow"
EXTRUDER_VARIANT = f"{EXTRUDER_TYPE} {NOZZLE_VOLUME_TYPE}"

# The plate. The CLI reads curr_bed_type (a coEnum parsed through
# s_keys_map_BedType, so the name below is the reliable spelling) and picks the
# filament's bed temperature key from it: btPTE -> textured_plate_temp.
#
# default_bed_type is NOT a substitute. Preset::get_default_bed_type claims to
# accept "both numeric and string format" but runs atoi() on the value, so a
# name yields 0, fails the `> 0` test, logs "invalid bed type" and returns
# btPEI - the smooth High Temp Plate, not this one. It is also GUI-only: no CLI
# path reads it. It is written here numerically (btPTE = 4) purely so the value
# is right if a generated 3mf is ever opened in the desktop app.
BED_TYPE = "Textured PEI Plate"
BED_TYPE_ENUM = "4"

# The variant array in each profile kind, and the id array beside it. Orca
# matches EXTRUDER_VARIANT against these to pick the index for every
# variant-aware value of that kind.
VARIANT_KEYS = {
    "machine": "printer_extruder_variant",
    "filament": "filament_extruder_variant",
    "process": "print_extruder_variant",
}

# Keys that only mean something inside Orca's own preset database.
DROP_KEYS = ("instantiation", "setting_id")


def bbl_profile_dir():
    """The BBL vendor tree inside the installed Orca, Linux or macOS layout."""
    tools = orca_bin().parent
    linux = tools / "squashfs-root" / "resources" / "profiles" / "BBL"
    macos = tools / "OrcaSlicer.app" / "Contents" / "Resources" / "profiles" / "BBL"
    for candidate in (linux, macos):
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError(f"no Orca profile tree at {linux} or {macos}; run `make install`")


def library_profile_dir():
    """Orca's filament library, the BBL tree's sibling, which BBL filaments inherit from."""
    return bbl_profile_dir().parent / "OrcaFilamentLibrary"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build_name_index(roots, kind):
    """Index every `root/kind/**/*.json` by its `name` field.

    Two files with one name inside one root fail the build. Across roots the
    earlier root wins: BBL.json registers its own copy of each filament the
    library also has, so the BBL file is the one Orca loads for a BBL printer.
    Returns (index, the number of later-root names shadowed).
    """
    index, shadowed = {}, 0
    for root in roots:
        local = {}
        base = Path(root) / kind
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.json")):
            name = _read(path).get("name")
            if not name:
                continue
            if name in local:
                raise ValueError(f"two {kind} profiles named '{name}' in {root}: {local[name]} and {path}")
            local[name] = path
        for name, path in local.items():
            if name in index:
                shadowed += 1
            else:
                index[name] = path
    return index, shadowed


def _roots(profile_dir):
    """The BBL tree, then the library beside it when there is one."""
    library = Path(profile_dir).parent / "OrcaFilamentLibrary"
    return [Path(profile_dir)] + ([library] if library.is_dir() else [])


def flatten_indexed(index, kind, name, provenance=None, library=None):
    """Resolve `name` through `index` into one dict, child keys over parent keys. A parent `index`
    lacks is looked up in the index `library`, and so is everything above it.

    When `provenance` is a dict it is filled with key -> the profile in the
    chain whose value won, which is what the audit reports.
    """
    chain = []
    current = name
    seen = set()
    while current:
        if current in seen:
            raise ValueError(f"inheritance loop at '{current}' under {kind}")
        seen.add(current)
        if current not in index and library is not None:
            index, library = library, None
        if current not in index:
            raise FileNotFoundError(f"{kind} profile '{current}' not found (wanted for '{name}')")
        data = _read(index[current])
        chain.append(data)
        current = data.get("inherits", "")
    merged = {}
    for data in reversed(chain):
        merged.update(data)
        if provenance is not None:
            for key in data:
                provenance[key] = data.get("name", "?")
    merged["inherits"] = ""
    merged["from"] = "system"
    for key in DROP_KEYS:
        merged.pop(key, None)
    return merged


def flatten_profile(profile_dir, subdir, name, provenance=None):
    """Resolve `name` from the tree at `profile_dir` (and the library beside it)."""
    index, _ = build_name_index(_roots(profile_dir), subdir)
    return flatten_indexed(index, subdir, name, provenance=provenance)


def apply_selections(subdir, flat, provenance=None):
    """Write the two choices no vendor profile carries into the machine profile."""
    if subdir != "machine":
        return flat
    flat["nozzle_volume_type"] = [NOZZLE_VOLUME_TYPE]
    flat["curr_bed_type"] = BED_TYPE
    flat["default_bed_type"] = BED_TYPE_ENUM
    if provenance is not None:
        for key in ("nozzle_volume_type", "curr_bed_type", "default_bed_type"):
            provenance[key] = "flatten_orca_profiles.py"
    return flat


def variant_index(subdir, flat):
    """The index EXTRUDER_VARIANT occupies in this profile's variant array.

    Raises when the profile has no variant array or does not offer the variant,
    because every variant-aware value would then silently resolve to index 0.
    """
    key = VARIANT_KEYS[subdir]
    variants = flat.get(key)
    if not isinstance(variants, list) or not variants:
        raise ValueError(f"{flat.get('name', '?')}: no {key}; cannot select {EXTRUDER_VARIANT}")
    if EXTRUDER_VARIANT not in variants:
        raise ValueError(f"{flat.get('name', '?')}: {key} has no {EXTRUDER_VARIANT!r}, only {variants}")
    return variants.index(EXTRUDER_VARIANT)


def check_selection(profiles):
    """Fail unless all three profiles resolve EXTRUDER_VARIANT to the same index."""
    indexes = {}
    for stem, (subdir, _name) in PROFILE_SOURCES.items():
        indexes[stem] = variant_index(subdir, profiles[stem])
    if len(set(indexes.values())) != 1:
        raise ValueError(f"{EXTRUDER_VARIANT} sits at different indexes per profile: {indexes}")
    machine = profiles["printer"]
    if machine.get("nozzle_volume_type") != [NOZZLE_VOLUME_TYPE]:
        raise ValueError("the machine profile does not select the nozzle volume type")
    if machine.get("extruder_type") != [EXTRUDER_TYPE]:
        raise ValueError(f"extruder_type is {machine.get('extruder_type')}, not [{EXTRUDER_TYPE!r}]")
    return next(iter(indexes.values()))


def build_profiles(profile_dir, sources=PROFILE_SOURCES):
    """Flatten every source, apply the selections, and return (profiles, provenance)."""
    profiles, provenance, indexes = {}, {}, {}
    for stem, (subdir, name) in sources.items():
        if subdir not in indexes:
            indexes[subdir], _ = build_name_index(_roots(profile_dir), subdir)
        prov = {}
        flat = flatten_indexed(indexes[subdir], subdir, name, provenance=prov)
        apply_selections(subdir, flat, provenance=prov)
        profiles[stem], provenance[stem] = flat, prov
    return profiles, provenance


def _json_text(data):
    return json.dumps(data, indent=4, ensure_ascii=False, sort_keys=True) + "\n"


def dump_profiles(profiles, out_dir):
    """Write already-built profiles as sorted, indented JSON."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for stem, flat in profiles.items():
        (out_dir / f"{stem}.json").write_text(_json_text(flat), encoding="utf-8")


def profile_file_stem(name):
    """A profile name as a file stem: anything outside [A-Za-z0-9._-] becomes `_`."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def _orca_version():
    stamp = orca_bin().parent / "VERSION"
    return stamp.read_text().split()[0] if stamp.is_file() else "unknown"


def _own_fault(path, name, fault):
    return ValueError(f"own filament profile '{name}' ({path}): {fault}")


def _form(value):
    """The form of a profile value in words: a text, or a list of so many texts."""
    if isinstance(value, list):
        return f"a list of {len(value)} text{'' if len(value) == 1 else 's'}"
    return "a text"


def _same_form(value, parent):
    if isinstance(parent, list):
        return (isinstance(value, list) and len(value) == len(parent)
                and all(isinstance(entry, str) for entry in value))
    return isinstance(value, str)


def own_filament_profile(path, own, filaments, fits, orca_names):
    """The catalog file of the own filament profile `own` (read from `path`): its parent's
    flattened profile with the replaced settings, the name and the printers written over it.

    `filaments` holds the Orca filament profiles of the catalog by name, `fits` the pairs
    (printer, nozzle_flow) each fits, and `orca_names` every filament profile name of Orca's
    tree. An own filament profile fits the High Flow nozzle of each of its printers, as it was
    built for (OWN_FLOW), and its parent must fit each of those. Each rule of an
    own filament profile that is broken raises ValueError naming the fault.
    """
    if not isinstance(own, dict):
        raise ValueError(f"own filament profile {path}: not a JSON object")
    missing, unknown = OWN_FIELDS - set(own), set(own) - OWN_FIELDS
    if missing or unknown:
        raise ValueError(f"own filament profile {path}: fields missing {sorted(missing)}, "
                         f"fields not known {sorted(unknown)}; it holds {sorted(OWN_FIELDS)}")
    for field in ("name", "parent", "source"):
        if not isinstance(own[field], str):
            raise ValueError(f"own filament profile {path}: '{field}' must be a text, not {own[field]!r}")
    if not isinstance(own["settings"], dict):
        raise ValueError(f"own filament profile {path}: 'settings' must be an object")
    printers = own["compatible_printers"]
    if not isinstance(printers, list) or not all(isinstance(p, str) for p in printers):
        raise ValueError(f"own filament profile {path}: 'compatible_printers' must be a list of texts")
    name, parent_name, settings = own["name"], own["parent"], own["settings"]
    if not name.strip():
        raise ValueError(f"own filament profile {path}: its name is empty")
    if not printers:
        raise _own_fault(path, name, "'compatible_printers' is empty")
    for printer in printers:
        if printers.count(printer) > 1:
            raise _own_fault(path, name, f"'compatible_printers' names '{printer}' twice")
    if name in orca_names:
        raise _own_fault(path, name, f"'{name}' is the name of an Orca filament profile")
    if parent_name not in filaments:
        raise _own_fault(path, name, f"its parent '{parent_name}' is not a filament profile of the catalog")
    for printer in own["compatible_printers"]:
        if (printer, OWN_FLOW) not in fits[parent_name]:
            raise _own_fault(path, name, f"its parent '{parent_name}' does not fit the printer '{printer}'")
    parent = filaments[parent_name]
    for key, value in settings.items():
        if key in OWN_WRITTEN:
            raise _own_fault(path, name, f"'{key}' is written from the file's own field, not a replaced setting")
        if key in BUILD_WRITTEN:
            raise _own_fault(path, name, f"'{key}' is written by the build, not a replaced setting")
        if key not in parent:
            raise _own_fault(path, name, f"'{key}' is not a setting of its parent '{parent_name}'")
        if not _same_form(value, parent[key]):
            raise _own_fault(path, name, f"'{key}' must be {_form(parent[key])}, as in its parent, not {value!r}")
        if value == parent[key]:
            raise _own_fault(path, name, f"'{key}' equals its parent's value {value!r}: the file holds differences only")
    flat = {**parent, **settings, "name": name, "compatible_printers": list(printers)}
    own_id = flat.get("filament_id")
    if isinstance(own_id, str) and not own_id.strip():
        raise _own_fault(path, name, "its filament_id is empty")
    for orca_name, orca in sorted(filaments.items()):
        if _same_id(own_id, orca.get("filament_id")):
            raise _own_fault(path, name, f"filament_id '{own_id}' is the id of the Orca "
                                         f"filament profile '{orca_name}'")
    return flat


def _same_id(one, other):
    """Two filament profile ids the relay takes for one: equal after trimming and upper-casing."""
    return (isinstance(one, str) and isinstance(other, str)
            and one.strip().upper() == other.strip().upper())


def add_own_filaments(own_dir, catalog, orca_names):
    """Write every own filament profile of `own_dir` into the catalog being built: each its
    own catalog filament, fitting the High Flow nozzle of each of its printers."""
    filaments = dict(catalog["filaments"])
    fits = {name: {(f["printer"], f["nozzle_flow"]) for f in entry} for name, entry in catalog["fits"].items()}
    orca_aliases = {alias_of(name) for name in filaments}
    for path in sorted(Path(own_dir).glob("*.json")):
        try:
            own = _read(path)
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError(f"own filament profile {path}: not JSON ({exc})") from exc
        flat = own_filament_profile(path, own, filaments, fits, orca_names)
        if flat["name"] in catalog["filaments"]:
            raise _own_fault(path, flat["name"], "another own filament profile has this name")
        if alias_of(flat["name"]) in orca_aliases:
            raise _own_fault(path, flat["name"], f"'{alias_of(flat['name'])}' is a catalog filament of Orca's")
        catalog["filaments"][flat["name"]] = flat
        catalog["fits"][flat["name"]] = [{"printer": p, "nozzle_flow": OWN_FLOW} for p in own["compatible_printers"]]
        catalog["own"].add(flat["name"])


# The flow an own filament profile fits: the High Flow nozzle it was made for.
OWN_FLOW = "high_flow"


def _first(value):
    return value[0] if isinstance(value, list) and value else value


def _number(value):
    number = float(_first(value))
    return int(number) if number == int(number) else number


def _corners(area, name):
    """Orca's area ("0x0", "340x0", ... or one text of them joined by commas) as corners."""
    if isinstance(area, str):
        area = area.split(",")
    try:
        return [[_number(v.strip()) for v in corner.strip().split("x")] for corner in area]
    except (AttributeError, ValueError):
        raise ValueError(f"printer {name}: cannot read its area {area!r}") from None


def main_extruder(flat):
    """The index of the main extruder: master_extruder_id counts from 1; 0 when absent."""
    try:
        return max(0, int(_first(flat.get("master_extruder_id", "1"))) - 1)
    except (TypeError, ValueError):
        return 0


def printer_entry(name, flat):
    """The index's entry of a machine profile the build takes, or (None, reason) when it has
    no flow: its model, nozzle diameter, flows (from printer_extruder_variant, a 0.2 mm
    nozzle standard only), usable area and height (the main extruder's where Orca gives one,
    else the printer's) and default Orca print settings."""
    main, main_type = main_extruder(flat), _main_type(flat)
    variants = flat.get("printer_extruder_variant") or []
    diameter = float(_first(flat.get("nozzle_diameter")))
    flows = [flow for flow in FLOWS if f"{main_type} {FLOW_VARIANT_WORDS[flow]}" in variants]
    if is_standard_only(diameter):
        flows = [flow for flow in flows if flow == "standard"]
    if not flows:
        return None, f"no flow of its main extruder {main_type!r} in printer_extruder_variant {variants}"
    areas, heights = flat.get("extruder_printable_area") or [], flat.get("extruder_printable_height") or []
    area = areas[main] if main < len(areas) and str(areas[main]).strip() else flat.get("printable_area")
    height = heights[main] if main < len(heights) and str(heights[main]).strip() else flat.get("printable_height")
    return {"name": name, "model": flat.get("printer_model"), "nozzle_diameter_mm": _number(diameter),
            "nozzle_flows": flows, "usable_area": _corners(area, name), "usable_height": _number(height),
            "default_process": flat.get("default_print_profile")}, None


def _variant_strings(printer):
    return {flow: f"{printer['main_type']} {FLOW_VARIANT_WORDS[flow]}" for flow in printer["nozzle_flows"]}


def profile_fits(kind, flat, printers):
    """The pairs (printer, nozzle_flow) a filament profile or Orca print settings fit, among
    the machine profiles `printers` it names: a filament profile every flow, marked
    `no_high_flow_form` where its variant list lacks the flow's string; Orca print settings a
    flow only with its string present."""
    variants = flat.get(VARIANT_KEYS[kind]) or []
    fits = []
    for name in flat.get("compatible_printers") or []:
        printer = printers.get(name)
        if printer is None:
            continue
        for flow, string in _variant_strings(printer).items():
            if string in variants:
                fits.append({"printer": name, "nozzle_flow": flow})
            elif kind == "filament" and flow == "high_flow":
                fits.append({"printer": name, "nozzle_flow": flow, "no_high_flow_form": True})
    return fits


def standard_speeds_on_high_flow(flat):
    """Whether Orca print settings hold another speed for the High Flow nozzle than for the
    standard one (a setting ending in "speed" whose two variant values differ), which Orca
    2.4.2 does not use (print_options_with_variant holds no speed)."""
    variants = flat.get("print_extruder_variant") or []
    standard = [i for i, v in enumerate(variants) if v.endswith(" Standard")]
    high = [i for i, v in enumerate(variants) if v.endswith(" High Flow")]
    if not standard or not high:
        return False
    for key, value in flat.items():
        if key.endswith("speed") and isinstance(value, list) and len(value) == len(variants):
            if value[standard[0]] != value[high[0]]:
                return True
    return False


def family(process_name):
    """The family of Orca print settings: the words between "mm " and " @"."""
    head = process_name.split(" @", 1)[0]
    return head.split("mm ", 1)[1] if "mm " in head else head


def layers_row(printer, candidates, heights, default):
    """One row of the table of layers (the profiles design's rule): `candidates` are the
    general-purpose Orca print settings of the catalog that fit `printer` and are offered,
    `heights` every catalog process's layer height, `default` the printer profile's
    default_print_profile. Raises ValueError when there is no candidate."""
    if not candidates:
        raise ValueError(f"printer {printer}: no general-purpose Orca print settings fit it")
    default_family = family(default) if default else None
    by_height = {}
    for name in sorted(candidates, key=lambda n: (family(n) != default_family, n)):
        by_height.setdefault(heights[name], name)
    levels = sorted(by_height)
    if default in candidates:
        medium_height = heights[default]
    else:
        wanted = heights.get(default)
        if wanted is None:
            raise ValueError(f"printer {printer}: its default Orca print settings {default!r} are not in the catalog")
        medium_height = min(levels, key=lambda h: (abs(h - wanted), h))
    if len(levels) == 3:
        thin, medium, thick = levels
    else:
        medium = medium_height
        thinner = [h for h in levels if h < medium]
        thicker = [h for h in levels if h > medium]
        thin = thinner[-1] if thinner else medium
        thick = thicker[0] if thicker else medium
    return {"thin": by_height[thin], "medium": by_height[medium], "thick": by_height[thick],
            "thin_as_medium": thin == medium, "thick_as_medium": thick == medium}


def layers_table(printers, processes, fits, heights, not_offered=(), orca_version=None):
    """The table of layers: a row for each printer profile of `printers` (name -> entry),
    from the Orca print settings `processes` (names) with their `fits` and layer `heights`."""
    rows = {}
    for name in sorted(printers):
        candidates = [p for p in processes
                      if p not in not_offered and family(p) not in NOT_GENERAL_PURPOSE
                      and any(f["printer"] == name for f in fits[p])]
        rows[name] = layers_row(name, candidates, heights, printers[name]["default_process"])
    return {"orca_version": orca_version, "rows": rows}


def group(profiles):
    """(shared, {name: own}): the settings every profile of `profiles` holds with one value,
    and each profile's others. A shared part updated by a profile's own is the profile."""
    names = sorted(profiles)
    shared = {}
    for key, value in profiles[names[0]].items():
        if all(key in profiles[n] and profiles[n][key] == value for n in names[1:]):
            shared[key] = value
    own = {n: {k: v for k, v in profiles[n].items() if k not in shared or shared[k] != v} for n in names}
    return shared, own


def condition_holds(condition, machine):
    """Whether the machine profile `machine` meets Orca's `compatible_printers_condition`, of
    the forms the vendors' Orca print settings use: a regular expression that `printer_notes`
    meets or does not, a nozzle diameter, and one filament at a time, joined by `and`. Any
    other form raises ValueError."""
    notes, diameter = str(_first(machine.get("printer_notes"))), float(_first(machine["nozzle_diameter"]))
    holds = True
    for term in condition.split(" and "):
        notes_term = re.fullmatch(r"printer_notes(=~|!~)/([^/]*)/", term.strip())
        diameter_term = re.fullmatch(r"nozzle_diameter\[0\]==([\d.]+)", term.strip())
        if notes_term:
            found = re.fullmatch(notes_term[2], notes, re.DOTALL) is not None
            holds &= found == (notes_term[1] == "=~")
        elif diameter_term:
            holds &= diameter == float(diameter_term[1])
        elif term.strip() == "single_extruder_multi_material":
            holds &= _first(machine.get(term.strip())) == "1"
        else:
            raise ValueError(f"a condition of a form the build does not read: {term.strip()!r} in {condition!r}")
    return holds


def in_todays_names(flat):
    """A profile of another maker with the old names and values it holds written as Orca 2.4.2
    reads them (PrintConfigDef::handle_legacy), for the table of settings and the page read
    them by today's."""
    flat = dict(flat)
    order = flat.pop("wall_infill_order", "")
    if order == "infill/outer wall/inner wall":
        # Outer wall first, Orca ignores the precise wall and warns at each slice while it is
        # on, its default: off, it prints the same.
        flat.update(wall_sequence="outer wall/inner wall", precise_outer_wall="0")
    for old, new in (("chamber_temperatures", "chamber_temperature"), ("sparse_infill_anchor", "infill_anchor")):
        if old in flat:
            flat.setdefault(new, flat.pop(old))
            flat.pop(old, None)
    if isinstance(flat.get("infill_anchor"), str):
        flat["infill_anchor"] = flat["infill_anchor"].replace(",", ".")
    for name in NO_PERCENT:         # Orca drops such a value and slices with its default
        if "%" in str(_first(flat.get(name))):
            del flat[name]
    return {name: "rectilinear" if name.endswith("_pattern") and value == "zig-zag" else value
            for name, value in flat.items()}


def plastic_word(material):
    """The word a Prusa knows for Orca's `material`: FLEX for TPU, the part before the dash
    without digits for a filled plastic (PA6-CF is PA), or `material` where it has none."""
    word = re.sub(r"\d", "", material.split("-")[0])
    word = "FLEX" if word == "TPU" else word
    return word if word in PLASTIC_WORDS else material


def _with_start_lines(machine, model):
    """`machine` with the START_LINES of its model in its start G-code."""
    if model not in START_LINES:
        return machine
    after, lines = START_LINES[model]
    gcode = _first(machine["machine_start_gcode"]).split("\n")
    if gcode.count(after) != 1 or any(line.split(";")[0].strip() in text for line in lines for text in gcode):
        raise ValueError(f"{model}: its start G-code no longer lacks {lines} after the line {after!r}")
    place = gcode.index(after) + 1
    return {**machine, "machine_start_gcode": "\n".join([*gcode[:place], *lines, *gcode[place:]])}


# The settings that take no percentage today, of those older profiles write one for.
NO_PERCENT = ("initial_layer_print_height", "initial_layer_speed", "internal_solid_infill_speed", "top_surface_speed",
              "support_interface_speed", "outer_wall_speed", "support_object_xy_distance")


class _OtherMaker:
    """The tree of a maker other than Bambu Lab with Orca's filament library, flattened once:
    its machine profiles, its Orca print settings, its own filament profiles and the library's.

    Both trees have bases of one name (fdm_filament_pla). As Orca 2.4.2 loads them
    (PresetBundle.cpp, load_system_presets_from_json and parse_subfile): the library first and
    alone, then each maker's, whose profiles find a parent among the maker's own, else in the
    library as it was loaded."""

    def __init__(self, vendor_dir, library_dir):
        self._machines = build_name_index([vendor_dir], "machine")[0]
        self.processes = self._flattened("process", vendor_dir)
        self.own = self._flattened("filament", vendor_dir, library_dir)
        self.library = {name: flat for name, flat in self._flattened("filament", library_dir).items()
                        if name not in self.own}
        # A value the maker's files write as a bare text where the library's hold a list.
        lists = {key for flat in self.library.values() for key, value in flat.items() if isinstance(value, list)}
        for flat in (*self.library.values(), *self.own.values()):
            flat.update({key: [flat[key]] for key in lists & set(flat) if not isinstance(flat[key], list)})

    @staticmethod
    def _flattened(kind, root, library=None):
        index, _ = build_name_index([root], kind)
        above = build_name_index([library], kind)[0] if library else None
        return {name: in_todays_names(flatten_indexed(index, kind, name, library=above))
                for name, path in sorted(index.items()) if _read(path).get("instantiation") == "true"}

    def machine(self, name):
        return flatten_indexed(self._machines, "machine", name)

    def processes_for(self, orca_name, machine):
        """The Orca print settings that fit: those naming the machine profile where any does,
        else those whose condition it meets."""
        naming = [name for name, flat in self.processes.items() if orca_name in (flat.get("compatible_printers") or [])]
        fitting = naming or [name for name, flat in self.processes.items()
                             if not flat.get("compatible_printers")
                             and condition_holds(flat.get("compatible_printers_condition") or "", machine)]
        return [name for name in fitting if family(name).upper() not in OTHER_LEFT_OUT]

    def own_for(self, orca_name):
        """{catalog filament: the maker's own filament profile} for a machine profile. Of two of
        one catalog filament, the one named for the printer (" @") wins."""
        found = {}
        for name, flat in sorted(self.own.items(), key=lambda item: (" @" not in item[0], item[0])):
            alias = alias_of(name)
            if orca_name not in (flat.get("compatible_printers") or []) or alias.endswith(OWN_LEFT_OUT):
                continue
            if alias.startswith(OWN_GENERIC):
                alias = OUR_GENERIC + alias.removeprefix(OWN_GENERIC)
            found.setdefault(SAME_FILAMENT.get(alias, alias), name)
        return found


def _for_another_maker(flat, flow):
    """A filament profile as a printer of another maker takes it: the textured plate, which the
    slice service slices for, as hot as the smooth one, the printer's word for the plastic and
    the flow its values are for."""
    return {**flat, "filament_type": [plastic_word(_first(flat["filament_type"]))],
            "filament_extruder_variant": [f"Direct Drive {FLOW_VARIANT_WORDS[flow]}"],
            **{f"textured_plate_temp{part}": flat[f"hot_plate_temp{part}"] for part in ("", "_initial_layer")}}


def _with_printer_values(flat, own):
    """The library filament profile `flat` with what belongs to the printer (TAKEN, FLOW_LIMIT)
    from `own`, the maker's own filament profile of the same plastic."""
    taken = {key: own.get(key, absent) for key, absent in TAKEN.items() if own.get(key, absent) is not None}
    return {**flat, **taken, FLOW_LIMIT: min(flat[FLOW_LIMIT], own[FLOW_LIMIT], key=lambda v: float(_first(v)))}


def _other_filaments(maker, rows, catalog):
    """Write the filament profiles of `rows` into the catalog being built (add_other_printers)."""
    ids = {alias_of(name): flat.get("filament_id") for name, flat in catalog["filaments"].items()}
    library_ids = {alias_of(name): flat.get("filament_id") for name, flat in maker.library.items()}
    materials = {alias_of(name): _first(flat["filament_type"]) for name, flat in maker.library.items()}
    # Of a catalog filament the library lacks, the maker's own word, the longest of its profiles'
    # (Prusament PC-CF is PC on one printer and PC-CF on another).
    own_materials = {}
    for name, flat in maker.own.items():
        own_materials[alias_of(name)] = max(own_materials.get(alias_of(name), ""), _first(flat["filament_type"]), key=len)

    def add(name, flat, material, own=None):
        alias = alias_of(name)
        filament_id = ids.get(alias) or library_ids.get(alias)
        flat = {key: value for key, value in flat.items() if key != "filament_id"}
        catalog["filaments"][name] = {**flat, "name": name, **({"filament_id": filament_id} if filament_id else {}),
                                      "compatible_printers": [fit["printer"] for fit in catalog["fits"][name]]}
        catalog["other"][name] = {"material": material, "with": own}

    shared = {}         # (library profile, the maker's own it takes from) -> fits
    for row in rows:
        fit = {"printer": row["name"], "nozzle_flow": row["flow"]}
        own = maker.own_for(row["filaments_of"])
        for alias, orca_name in own.items():
            name = f"{alias} @{row['name']}"
            catalog["fits"][name] = [fit]
            add(name, _for_another_maker(maker.own[orca_name], row["flow"]),
                materials.get(alias) or own_materials[alias_of(orca_name)])
        standard = {**fit, "no_high_flow_form": True} if row["flow"] == "high_flow" else fit
        for name, flat in maker.library.items():
            if alias_of(name) in own:
                continue
            material = _first(flat["filament_type"])
            same = [OUR_GENERIC + word for word in (material, re.sub(r"\d", "", material.split("-")[0]))]
            taken_from = next((own[alias] for alias in same if alias in own), None)
            shared.setdefault((name, taken_from), []).append(standard)
    for (orca_name, taken_from), fits in shared.items():
        flat, ending = _for_another_maker(maker.library[orca_name], "standard"), "System"
        if taken_from:
            flat = _with_printer_values(flat, maker.own[taken_from])
            ending = taken_from.split(" @", 1)[1] if " @" in taken_from else rows[0]["vendor"]
        name = f"{alias_of(orca_name)} @{ending}"
        if name in catalog["filaments"]:
            raise ValueError(f"filament profile '{name}': made twice, from '{orca_name}' and another")
        catalog["fits"][name] = fits
        add(name, flat, materials[alias_of(orca_name)], taken_from)


def _height_in_name(process):
    return float(re.match(r"([\d.]+)mm", process)[1])


def add_other_printers(rows, profiles_dir, library_dir, catalog, entries):
    """Write the rows of OTHER_PRINTERS into the catalog being built, under our names, by Orca's
    rule for what fits (Preset.cpp at v2.4.2): a profile that lists printers fits those, one with
    a condition alone the printers that meet it, and one with neither, every printer. What a
    Bambu Lab profile says and these leave out is written in: one direct drive with the row's
    flow, in each of the three kinds.

    A filament profile of the maker wins over the library's of the same catalog filament. A
    library profile takes what belongs to the printer from the maker's own of the same plastic
    (_with_printer_values); its High Flow fits are marked `no_high_flow_form`. A default set of
    Orca print settings that does not fit the printer, or that the tree does not hold, is replaced
    by the fitting one of the nearest height, of the same family where there is one."""
    makers = {vendor: _OtherMaker(profiles_dir / vendor, library_dir) for vendor in {row["vendor"] for row in rows}}
    process_fits = {}
    for row in rows:
        maker, name = makers[row["vendor"]], row["name"]
        machine = {**_with_start_lines(maker.machine(row["profile"]), row["model"]), "extruder_type": ["Direct Drive"],
                   VARIANT_KEYS["machine"]: [f"Direct Drive {FLOW_VARIANT_WORDS[row['flow']]}"],
                   "name": name, "printer_model": row["model"]}
        catalog["printers"][name] = machine
        entry = entries[name] = {**printer_entry(name, machine)[0], "printer_file": row["printer_file"]}
        fitting = maker.processes_for(row["profile"], machine)
        if entry["default_process"] not in fitting:
            wanted, words = _height_in_name(entry["default_process"]), family(entry["default_process"])
            entry["default_process"] = min(
                fitting, key=lambda p: (abs(_height_in_name(p) - wanted), family(p) != words, p))
        for process in fitting:
            process_fits.setdefault((row["vendor"], process), []).append(
                {"printer": name, "nozzle_flow": row["flow"]})

    for (vendor, process), fits in process_fits.items():
        flat = dict(makers[vendor].processes[process])
        flows = [flow for flow in FLOWS if any(fit["nozzle_flow"] == flow for fit in fits)]
        flat[VARIANT_KEYS["process"]] = [f"Direct Drive {FLOW_VARIANT_WORDS[flow]}" for flow in flows]
        catalog["processes"][process] = {**flat, "compatible_printers": [fit["printer"] for fit in fits]}
        catalog["fits"][process] = fits
        catalog["other_processes"].add(process)

    for vendor, maker in makers.items():
        catalog["with"].update({name: maker.own[name] for name in maker.own})
        _other_filaments(maker, [row for row in rows if row["vendor"] == vendor], catalog)


def _two_fits(alias, names, fits):
    """A fault when two filament profiles of one catalog filament fit one printer profile."""
    seen = {}
    for name in sorted(names):
        for printer in {f["printer"] for f in fits[name]}:
            if printer in seen:
                raise ValueError(f"catalog filament {alias!r}: '{seen[printer]}' and '{name}' both fit {printer}")
            seen[printer] = name


def build_catalog(bbl_dir, library_dir, orca_version=None, own_filaments=None, offered=None,
                  two_nozzle_models=TWO_NOZZLE_MODELS, other_printers=OTHER_PRINTERS):
    """The catalog from the BBL tree at `bbl_dir` and the library beside it, the printers of
    other makers in `other_printers` from their trees beside it, the own filament
    profiles of the folder `own_filaments` (none when None) and the offered list `offered`
    (an empty one when None). Raises ValueError naming any fault. Returns {'printers':
    {name: flat}, 'filaments': {name: flat}, 'processes': {name: flat}, 'fits': {name: fits},
    'own': names, 'other': {name: a filament profile's material and the maker's own profile it
    takes values from} for the printers of other makers, 'index': the index.json content, 'files': {path: content}, 'layers': the
    table of layers, 'shadowed': {kind: count}}."""
    bbl_dir = Path(bbl_dir)
    roots = [bbl_dir, Path(library_dir)]
    offered = offered if offered is not None else {"format": 1, "not_offered": [], "removed": []}
    orca_version = orca_version or _orca_version()
    skipped, shadowed = [], {}

    machines, shadowed["printer"] = build_name_index(roots, "machine")
    printers, entries, left_out = {}, {}, set()
    for name, path in sorted(machines.items()):
        if not path.is_relative_to(bbl_dir) or _read(path).get("instantiation") != "true":
            continue
        flat = flatten_indexed(machines, "machine", name)
        if flat.get("printer_model") in two_nozzle_models:
            left_out.add(name)
            skipped.append({"kind": "printer", "name": name, "reason": "a model with two nozzles"})
            continue
        entry, reason = printer_entry(name, flat)
        if entry is None:
            left_out.add(name)
            skipped.append({"kind": "printer", "name": name, "reason": reason})
            continue
        # the printer's model, a file of its own beside its profiles, names what it does not take
        model = machines.get(flat.get("printer_model"))
        entry["build_plates"] = taken_by(_read(model).get("not_support_bed_type") if model else None)
        printers[name], entries[name] = flat, entry
    lookup = {name: {**entry, "main_type": _main_type(printers[name])} for name, entry in entries.items()}

    catalog = {"printers": printers, "filaments": {}, "processes": {}, "fits": {}, "own": set(),
               "other": {}, "other_processes": set(), "with": {}}
    tree_names = {}
    for kind, list_name in (("filament", "filaments"), ("process", "processes")):
        names, shadowed[kind] = build_name_index(roots, kind)
        tree_names[kind] = set(names)
        for name, path in sorted(names.items()):
            if not path.is_relative_to(bbl_dir) or _read(path).get("instantiation") != "true":
                continue
            flat = flatten_indexed(names, kind, name)
            compatible = flat.get("compatible_printers") or []
            if not any(p in printers for p in compatible):
                if any(p in left_out for p in compatible):
                    skipped.append({"kind": kind, "name": name, "reason": "fits only printers the build leaves out"})
                continue
            flat["compatible_printers"] = [p for p in compatible if p in printers]
            fits = profile_fits(kind, flat, lookup)
            if not fits:
                skipped.append({"kind": kind, "name": name, "reason": "fits no flow of the printers it names"})
                continue
            catalog[list_name][name] = flat
            catalog["fits"][name] = fits

    if own_filaments is not None:
        add_own_filaments(own_filaments, catalog, tree_names["filament"])
    add_other_printers(other_printers, bbl_dir.parent, Path(library_dir), catalog, entries)

    pairs = [(name, flow) for name, entry in entries.items() for flow in entry["nozzle_flows"]]
    aliases = {alias_of(name) for name in catalog["filaments"]}
    problems = offered_problems(offered, pairs, aliases, catalog["processes"])
    if problems:
        raise ValueError("the offered list: " + "; ".join(problems))
    _remove(catalog, entries, offered_names(offered, "removed"))

    return _assemble(catalog, entries, skipped, shadowed, orca_version,
                     offered_names(offered, "not_offered")["process"])


def _main_type(flat):
    types = flat.get("extruder_type") or []
    main = main_extruder(flat)
    return types[main] if main < len(types) else _first(types)


def _remove(catalog, entries, removed):
    """Leave the offered list's `removed` entries out of the catalog being built."""
    for name, flow in removed["printer type and nozzle"]:
        entries[name]["nozzle_flows"] = [f for f in entries[name]["nozzle_flows"] if f != flow]
    for name in [n for n, e in entries.items() if not e["nozzle_flows"]]:
        del entries[name], catalog["printers"][name]
    for kind in ("filaments", "processes"):
        for name in list(catalog[kind]):
            gone = (kind == "filaments" and alias_of(name) in removed["filament"]) or (
                kind == "processes" and name in removed["process"])
            fits = [f for f in catalog["fits"][name]
                    if f["printer"] in entries and f["nozzle_flow"] in entries[f["printer"]]["nozzle_flows"]]
            if gone or not fits:
                del catalog[kind][name], catalog["fits"][name]
                catalog["own"].discard(name)
            else:
                catalog["fits"][name] = fits


def _stem_files(kind, names):
    """{name: file} for one kind, failing when two names share a file stem."""
    files, stems = {}, {}
    for name in sorted(names):
        stem = profile_file_stem(name)
        if stem in stems:
            raise ValueError(f"{kind} '{stems[stem]}' and '{name}' share the file stem {stem}")
        stems[stem] = name
        files[name] = f"{kind}/{stem}.json"
    return files


def _assemble(catalog, entries, skipped, shadowed, orca_version, not_offered_processes):
    """The grouped files, the index and the table of layers of a built catalog."""
    files = {}
    models = {}
    for name in catalog["printers"]:
        models.setdefault(entries[name]["model"], []).append(name)
    model_files = _stem_files("printer", models)
    for model, names in models.items():
        shared, own = group({n: catalog["printers"][n] for n in names})
        files[model_files[model]] = {"format": CATALOG_FORMAT, "model": model, "shared": shared, "profiles": own}
        for name in names:
            entries[name]["file"] = model_files[model]

    heights = {name: float(_first(flat.get("layer_height"))) for name, flat in catalog["processes"].items()}
    layers = layers_table(entries, catalog["processes"], catalog["fits"], heights, not_offered_processes,
                          orca_version)
    # Of another maker's Orca print settings, those a row or a printer profile's default names:
    # no page can reach the others.
    named = {row[word] for row in layers["rows"].values() for word in LAYERS} | {
        entry["default_process"] for entry in entries.values()}
    for name in catalog["other_processes"] - named:
        catalog["processes"].pop(name, None)

    by_alias, other_by_alias = {}, {}
    for name in catalog["filaments"]:
        (other_by_alias if name in catalog["other"] else by_alias).setdefault(alias_of(name), []).append(name)
    aliases = {}
    alias_files = _stem_files("filament", by_alias)
    for alias, names in sorted(by_alias.items()):
        first = catalog["filaments"][sorted(names)[0]]
        shared, own = group({n: catalog["filaments"][n] for n in names})
        files[alias_files[alias]] = {
            "format": CATALOG_FORMAT, "alias": alias, "vendor": _first(first.get("filament_vendor")),
            "material": _first(first.get("filament_type")), "shared": shared,
            "profiles": {n: {"fits": catalog["fits"][n], "settings": own[n]} for n in sorted(names)}}
        aliases[alias] = {"alias": alias, "file": alias_files[alias]}
    alias_files, taken_from = _stem_files("other", other_by_alias), {}
    for alias, names in sorted(other_by_alias.items()):
        files[alias_files[alias]] = _other_file(alias, sorted(names), catalog, taken_from)
        aliases.setdefault(alias, {"alias": alias})["other_file"] = alias_files[alias]
    if other_by_alias:
        files[OTHER_WITH_FILE] = {"format": CATALOG_FORMAT, "profiles": taken_from}
    for alias in aliases:
        _two_fits(alias, by_alias.get(alias, []) + other_by_alias.get(alias, []), catalog["fits"])

    process_files = _stem_files("process", catalog["processes"])
    processes = []
    for name in sorted(catalog["processes"]):
        flat = catalog["processes"][name]
        files[process_files[name]] = flat
        processes.append({"name": name, "layer_height": _number(heights[name]), "fits": catalog["fits"][name],
                          "standard_speeds_on_high_flow": standard_speeds_on_high_flow(flat),
                          "file": process_files[name]})

    index = {"format": CATALOG_FORMAT, "orca_version": orca_version,
             "printers": [entries[n] for n in sorted(entries)],
             "aliases": [aliases[a] for a in sorted(aliases)],
             "processes": processes, "skipped": skipped}
    return {**catalog, "index": index, "files": files, "layers": layers, "shadowed": shadowed}


def _other_file(alias, names, catalog, taken_from):
    """The file of a catalog filament's profiles for printers of other makers: as a Bambu Lab
    one, but for the `name` and `compatible_printers` a reader makes from the profile's name
    and fits, and the values it took from one of the maker's own, which `with` names; each of
    those is written into `taken_from`."""
    settings = {}
    for name in names:
        flat, own = catalog["filaments"][name], catalog["other"][name]["with"]
        if own:
            taken_from[own] = {key: flat[key] for key, absent in TAKEN.items()
                               if catalog["with"][own].get(key, absent) is not None}
        settings[name] = {key: value for key, value in flat.items()
                          if key not in ("name", "compatible_printers", *(taken_from[own] if own else ()))}
    shared, own_settings = group(settings)
    first = catalog["filaments"][names[0]]
    return {"format": CATALOG_FORMAT, "alias": alias, "vendor": _first(first.get("filament_vendor")),
            "material": catalog["other"][names[0]]["material"], "shared": shared,
            "profiles": {name: {"fits": catalog["fits"][name], "settings": own_settings[name],
                                **({"with": catalog["other"][name]["with"]} if catalog["other"][name]["with"] else {})}
                         for name in names}}


def _grouped_text(data):
    return json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def catalog_texts(catalog):
    """{path relative to the catalog folder: text} of every file of a built catalog."""
    texts = {"index.json": _grouped_text(catalog["index"])}
    for path, data in catalog["files"].items():
        texts[path] = _json_text(data) if path.startswith("process/") else _grouped_text(data)
    return texts


def write_catalog(catalog, out_dir, layers_path=None):
    """Write the catalog's files and index.json, removing files no longer in it, and the
    table of layers to `layers_path` when given."""
    out_dir = Path(out_dir)
    texts = catalog_texts(catalog)
    for kind in ("printer", "filament", "other", "process"):
        (out_dir / kind).mkdir(parents=True, exist_ok=True)
    for rel, text in texts.items():
        (out_dir / rel).write_text(text, encoding="utf-8")
    for stale in out_dir.glob("*/*.json"):
        if stale.relative_to(out_dir).as_posix() not in texts:
            stale.unlink()
    if layers_path is not None:
        Path(layers_path).write_text(_grouped_text(catalog["layers"]), encoding="utf-8")


def write_profiles(profile_dir, out_dir, sources=PROFILE_SOURCES):
    """Flatten every entry of `sources`, check the selection, write it to `out_dir`."""
    profiles, _ = build_profiles(profile_dir, sources)
    if sources is PROFILE_SOURCES:
        check_selection(profiles)
    dump_profiles(profiles, out_dir)
    return profiles


def _at(value, index):
    """The variant-aware element of `value`, or the value itself when it is scalar."""
    if isinstance(value, list):
        if len(value) > index:
            return value[index]
        if len(value) == 1:
            return value[0]
    return value


def audit_rows(profiles, provenance, index):
    """The (field, value, source) rows the audit prints, in reading order."""
    machine, filament, process = profiles["printer"], profiles["filament"], profiles["process"]
    mprov, fprov, pprov = provenance["printer"], provenance["filament"], provenance["process"]
    variants = machine["printer_extruder_variant"]

    def row(label, value, source):
        return (label, "null" if value is None else str(value), source)

    return [
        row("nozzle diameter", _at(machine.get("nozzle_diameter"), 0) + " mm", mprov.get("nozzle_diameter")),
        row("nozzle type", _at(machine.get("nozzle_type"), index), mprov.get("nozzle_type")),
        row("nozzle volume type", _at(machine.get("nozzle_volume_type"), 0), mprov.get("nozzle_volume_type")),
        row("extruder variant", f"{variants[index]}  (index {index} of {len(variants)})",
            mprov.get("printer_extruder_variant")),
        row("nozzle volume", _at(machine.get("nozzle_volume"), index) + " mm3", mprov.get("nozzle_volume")),
        row("layer height", _at(process.get("layer_height"), 0) + " mm", pprov.get("layer_height")),
        row("initial layer height", _at(process.get("initial_layer_print_height"), 0) + " mm",
            pprov.get("initial_layer_print_height")),
        row("filament", _at(filament.get("filament_type"), 0), fprov.get("filament_type")),
        row("filament MVS", _at(filament.get("filament_max_volumetric_speed"), index) + " mm3/s",
            fprov.get("filament_max_volumetric_speed")),
        row("nozzle temperature", _at(filament.get("nozzle_temperature"), index) + " C",
            fprov.get("nozzle_temperature")),
        row("nozzle temperature, initial layer",
            _at(filament.get("nozzle_temperature_initial_layer"), index) + " C",
            fprov.get("nozzle_temperature_initial_layer")),
        row("filament flow ratio", _at(filament.get("filament_flow_ratio"), index),
            fprov.get("filament_flow_ratio")),
        row("bed type", machine.get("curr_bed_type"), mprov.get("curr_bed_type")),
        row("textured plate temperature", _at(filament.get("textured_plate_temp"), 0) + " C",
            fprov.get("textured_plate_temp")),
        row("textured plate temperature, initial layer",
            _at(filament.get("textured_plate_temp_initial_layer"), 0) + " C",
            fprov.get("textured_plate_temp_initial_layer")),
    ]


def print_audit(profiles, provenance, index, out=sys.stdout):
    """Print the resolved values and the profile each one came from."""
    rows = audit_rows(profiles, provenance, index)
    width = max(len(label) for label, _v, _s in rows)
    vwidth = max(len(value) for _l, value, _s in rows)
    print(f"\nSelected variant: {EXTRUDER_VARIANT} (index {index})", file=out)
    print(f"{'field'.ljust(width)}  {'value'.ljust(vwidth)}  from", file=out)
    print(f"{'-' * width}  {'-' * vwidth}  {'-' * 40}", file=out)
    for label, value, source in rows:
        print(f"{label.ljust(width)}  {value.ljust(vwidth)}  {source}", file=out)

    differing = []
    for stem, (subdir, _name) in PROFILE_SOURCES.items():
        vkey = VARIANT_KEYS[subdir]
        count = len(profiles[stem].get(vkey, []))
        for key, value in sorted(profiles[stem].items()):
            if key != vkey and isinstance(value, list) and len(value) == count > 1 and len(set(value)) > 1:
                differing.append((stem, key, value))
    print("\nVariant-aware values that actually differ between Standard and High Flow:", file=out)
    if not differing:
        print("  (none: every variant-aware value is the same for both nozzles)", file=out)
    for stem, key, value in differing:
        chosen = value[index]
        print(f"  {stem}.{key}: {value} -> {chosen}", file=out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--profile-dir", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=PKG / "profiles")
    parser.add_argument("--catalog-out", type=Path, default=CATALOG_OUT)
    parser.add_argument("--own-filaments", type=Path, default=OWN_FILAMENT_DIR,
                        help="the folder of own filament profiles")
    parser.add_argument("--offered", type=Path, default=OFFERED_PATH, help="the offered list")
    parser.add_argument("--layers-out", type=Path, default=LAYERS_PATH, help="the table of layers")
    parser.add_argument("--no-catalog", action="store_true", help="write the three defaults only")
    parser.add_argument("--audit-only", action="store_true", help="print the audit, write nothing")
    args = parser.parse_args(argv)
    profile_dir = args.profile_dir or bbl_profile_dir()

    profiles, provenance = build_profiles(profile_dir)
    index = check_selection(profiles)
    if not args.audit_only:
        dump_profiles(profiles, args.out)
        for stem, (subdir, name) in PROFILE_SOURCES.items():
            print(f"{stem}.json <- {subdir}/{name}")
    print_audit(profiles, provenance, index)
    if not args.no_catalog and not args.audit_only:
        catalog = build_catalog(profile_dir, Path(profile_dir).parent / "OrcaFilamentLibrary",
                                own_filaments=args.own_filaments, offered=_read(args.offered))
        write_catalog(catalog, args.catalog_out, args.layers_out)
        print_catalog_log(catalog)
    return 0


def print_catalog_log(catalog, out=sys.stdout):
    """The build log: counts, the shadowed names, the size, and every row of the table of
    layers whose default is not a candidate or that has a word as Medium."""
    idx = catalog["index"]
    pairs = sum(len(p["nozzle_flows"]) for p in idx["printers"])
    models = len({p["model"] for p in idx["printers"]})
    print(f"\nCatalog: {models} printer types, {len(idx['printers'])} printer profiles, {pairs} printer types and "
          f"nozzles, {len(idx['aliases'])} catalog filaments of {len(catalog['filaments'])} filament profiles "
          f"({len(catalog['own'])} own), {len(idx['processes'])} sets of Orca print settings", file=out)
    texts = catalog_texts(catalog)
    print(f"Files: {len(texts)}, {sum(len(t.encode('utf-8')) for t in texts.values()):,} bytes, the largest "
          f"{max(len(t.encode('utf-8')) for t in texts.values()):,}", file=out)
    shadowed = ", ".join(f"{kind} {count}" for kind, count in catalog["shadowed"].items())
    print(f"Library names shadowed by the BBL tree: {shadowed}", file=out)
    kinds = {}
    for entry in idx["skipped"]:
        kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
    print(f"Skipped: {kinds}", file=out)
    printers = {p["name"]: p for p in idx["printers"]}
    for name, row in catalog["layers"]["rows"].items():
        notes = [f"{word} as Medium" for word in ("thin", "thick") if row[f"{word}_as_medium"]]
        if printers[name]["default_process"] != row["medium"]:
            notes.append(f"Medium {row['medium']!r}, not the default {printers[name]['default_process']!r}")
        if notes:
            print(f"  layers {name}: {'; '.join(notes)}", file=out)


if __name__ == "__main__":
    sys.exit(main())
