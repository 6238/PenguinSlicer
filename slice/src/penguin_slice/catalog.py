"""The profile catalog as the slice service holds it: Orca's printer profiles of every
single-nozzle Bambu Lab model and of eight Prusa models with the flows each is built for, its
filament profiles grouped by catalog filament, its Orca print settings, the offered list and the table of layers
(the wider profile catalog's details, "How it is stored", "The offered list"; the profiles
design's "The table of layers").

The catalog is written by scripts/flatten_orca_profiles.py into profiles/catalog/:
`index.json`, one file for each printer type in `printer/` and each catalog filament in
`filament/` (a `shared` part and each profile's own settings), and one flattened file for each
set of Orca print settings in `process/`. The filament profiles for the printers of other makers
than Bambu Lab are in files of their own, one for each catalog filament in `other/`, where a
profile's `with` names the values it shares with others in `other-with.json`: beside the Bambu
Lab ones they would leave little to share. Read, a catalog filament holds both. Beside it, profiles/offered.json names what is not
offered and what the build leaves out, and profiles/layers-table.json holds a row of three Orca
print settings for each printer profile.

The slice service loads it all once, at its start (`load_catalog`), and keeps it in memory. A
printer profile is assembled for one printer type and nozzle (`printer`, `nozzle_flow`) with
`nozzle_volume_type` written for that flow, and a filament profile from its catalog filament's
file; Orca reads each from a file this process writes once (`profile_path`). An offered list
that breaks its rules stops the load, so the service does not start.
"""
import atexit
import functools
import gzip
import hashlib
import json
import os
import shutil
import tempfile
import threading
from pathlib import Path

from .build_plates import BUILD_PLATES, TEXTURED_PEI, temperatures
from .printable_area import keep_clear_area
from .scratch import PROFILES_PREFIX, STALE_PROFILES_RE, clean_stale_scratch, make_scratch

PKG = Path(__file__).resolve().parent
PROFILES_DIR = PKG / "profiles"
CATALOG_DIR = PROFILES_DIR / "catalog"
OFFERED_PATH = PROFILES_DIR / "offered.json"
LAYERS_PATH = PROFILES_DIR / "layers-table.json"
#: The values that filament profiles for other makers' printers share, by the name `with` gives.
OTHER_WITH_FILE = "other-with.json"

#: The two flows, in the words of the sliced file's summary, and Orca's word for each in a
#: variant string ("Direct Drive High Flow").
FLOWS = ("standard", "high_flow")
FLOW_VARIANT_WORDS = {"standard": "Standard", "high_flow": "High Flow"}
#: A nozzle of this diameter is standard only (Orca's Plater.cpp at v2.4.2, read on the web;
#: believed).
STANDARD_ONLY_MM = 0.2
DIAMETER_TOLERANCE_MM = 0.01     # printer delivery's tolerance for two nozzle diameters

#: The layers of a row of the table of layers.
LAYERS = ("thin", "medium", "thick")

OFFERED_FORMAT = 1
OFFERED_LISTS = ("not_offered", "removed")
#: An entry of the offered list names one of three kinds, by these fields, with a reason.
OFFERED_KINDS = {"printer type and nozzle": ("printer", "nozzle_flow"), "filament": ("alias",),
                 "process": ("process",)}


class CatalogError(ValueError):
    """The catalog's files cannot be read, or the offered list breaks its rules: the slice
    service does not start."""


def flow_of_variant(flow):
    """Orca's word for a flow in a variant string."""
    return FLOW_VARIANT_WORDS[flow]


def alias_of(name):
    """A filament profile's catalog filament: its name before " @" (Orca's Preset::label)."""
    return name.split(" @", 1)[0]


def is_standard_only(diameter_mm):
    return diameter_mm is not None and abs(diameter_mm - STANDARD_ONLY_MM) < DIAMETER_TOLERANCE_MM / 2


# --- The offered list ---------------------------------------------------------------------

def _entry_kind(entry):
    """The kind an offered list entry names, by its fields, or None."""
    names = set(entry) - {"reason"}
    for kind, fields in OFFERED_KINDS.items():
        if names == set(fields):
            return kind
    return None


def _entry_key(entry, kind):
    return (kind,) + tuple(entry[field] for field in OFFERED_KINDS[kind])


def _entry_name(entry):
    return ", ".join(f"{key} {entry[key]!r}" for key in sorted(entry) if key != "reason") or repr(entry)


def offered_problems(offered, pairs, aliases, processes):
    """Every rule of the offered list `offered` broken, in words naming the entry: a field
    not listed, an empty reason, a name the catalog (before `removed`) does not hold, an
    entry twice, an entry in both lists. `pairs` are the catalog's (printer, nozzle_flow),
    `aliases` and `processes` its catalog filaments and Orca print settings."""
    if not isinstance(offered, dict):
        return ["the offered list is not a JSON object"]
    problems = []
    unknown = sorted(set(offered) - {"format", *OFFERED_LISTS})
    if unknown:
        problems.append(f"the offered list has fields not listed: {unknown}")
    if offered.get("format") != OFFERED_FORMAT:
        problems.append(f"the offered list's format is {offered.get('format')!r}, not {OFFERED_FORMAT}")
    held = {"printer type and nozzle": set(pairs), "filament": set(aliases), "process": set(processes)}
    seen = {}
    for list_name in OFFERED_LISTS:
        entries = offered.get(list_name)
        if not isinstance(entries, list):
            problems.append(f"the offered list's {list_name} is not a list")
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                problems.append(f"{list_name}: an entry is not an object: {entry!r}")
                continue
            kind = _entry_kind(entry)
            if kind is None or not all(isinstance(entry[f], str) for f in entry):
                problems.append(f"{list_name}: {_entry_name(entry)}: its fields are not those of a printer type "
                                f"and nozzle (printer, nozzle_flow), a filament (alias) or a process (process), "
                                f"each a text, with a reason")
                continue
            if not entry.get("reason", "").strip():
                problems.append(f"{list_name}: {_entry_name(entry)}: its reason is empty")
            key = _entry_key(entry, kind)
            name = key[1:] if len(key) > 2 else key[1]
            if name not in held[kind]:
                problems.append(f"{list_name}: {_entry_name(entry)}: no {kind} of the catalog")
            if key in seen:
                where = "twice" if seen[key] == list_name else "in both lists"
                problems.append(f"{list_name}: {_entry_name(entry)}: listed {where}")
            seen[key] = list_name
    return problems


def offered_names(offered, list_name):
    """{kind: set of names} of one list of a checked offered list."""
    names = {kind: set() for kind in OFFERED_KINDS}
    for entry in offered.get(list_name, []):
        kind = _entry_kind(entry)
        key = _entry_key(entry, kind)
        names[kind].add(key[1:] if len(key) > 2 else key[1])
    return names


# --- Reading and assembling ---------------------------------------------------------------

def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise CatalogError(f"{path}: {type(exc).__name__}: {exc}"[:500]) from None


def _catalog_filaments(directory, index):
    """{alias: {alias, vendor, material, profiles}} of every catalog filament of `index`, each
    profile its `fits` and the `parts` it is assembled from, later ones over earlier ones; one
    for a printer of another maker also `material`, the catalog's word for its plastic, its own
    `filament_type` being the printer's."""
    taken = _read_json(directory / OTHER_WITH_FILE)["profiles"] if any(
        "other_file" in entry for entry in index["aliases"]) else {}
    filaments = {}
    for entry in index["aliases"]:
        read = [_read_json(directory / entry[field]) for field in ("file", "other_file") if field in entry]
        profiles = {}
        for data, other in zip(read, ["file" not in entry, True]):
            for name, held in data["profiles"].items():
                parts = [data["shared"], held["settings"]]
                profiles[name] = {"fits": held["fits"], "parts": parts}
                if other:
                    parts += [taken[held["with"]]] if "with" in held else []
                    parts.append({"name": name, "compatible_printers": [fit["printer"] for fit in held["fits"]]})
                    profiles[name]["material"] = read[0]["material"]
        filaments[entry["alias"]] = {**{field: read[0][field] for field in ("alias", "vendor", "material")},
                                     "profiles": profiles}
    return filaments


def _fit(printer, flow, **extra):
    return {"printer": printer, "nozzle_flow": flow, **extra}


_ASSEMBLED = {"dir": None, "root": None}
_ASSEMBLED_LOCK = threading.Lock()


def assemble_under(root):
    """Put this process's folder of assembled profiles under `root` (the slice service's work
    folder) when it is made, instead of the temporary folder; one already made stays."""
    with _ASSEMBLED_LOCK:
        _ASSEMBLED["root"] = os.path.abspath(root)


def _assembled_folder():
    """A new folder for this process's assembled profiles, removed when the process ends. One
    ended by a signal removes nothing: what such processes left beside the new folder goes
    first, and what they left in a work folder also goes at the next service's start
    (scratch.clean_stale_scratch)."""
    root = _ASSEMBLED["root"] or tempfile.gettempdir()
    clean_stale_scratch(root, STALE_PROFILES_RE)
    folder = make_scratch(root, prefix=PROFILES_PREFIX)
    atexit.register(shutil.rmtree, folder, True)
    return folder


def _assembled_file(kind, profile):
    """The path of a file holding `profile`, written once by this process into a folder of
    its own (made at the first call, again if it went), named by the hash of its text."""
    text = json.dumps(profile, indent=4, ensure_ascii=False, sort_keys=True) + "\n"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
    with _ASSEMBLED_LOCK:
        folder = _ASSEMBLED["dir"]
        if folder is None or not folder.is_dir():
            folder = _ASSEMBLED["dir"] = _assembled_folder()
        path = folder / f"{kind}-{digest}.json"
        if not path.is_file():
            partial = folder / f".{path.name}.{os.getpid()}.{threading.get_ident()}"
            partial.write_text(text, encoding="utf-8")
            os.replace(partial, path)
    return path


class Catalog:
    """The catalog's files, by kind and name, with the offered list and the table of layers."""

    def __init__(self, directory, index, printer_files, filaments, process_files, offered, layers):
        self.directory = Path(directory)
        self.index = index
        self.orca_version = index.get("orca_version")
        self.offered = offered
        self.layers = layers
        self._printers = {entry["name"]: entry for entry in index["printers"]}
        self._printer_files = printer_files                   # model -> {model, shared, profiles}
        self._catalog_filaments = filaments                   # alias -> {alias, vendor, material, profiles}
        self._filaments = {}                                  # filament profile -> alias
        for alias, data in filaments.items():
            for name in data["profiles"]:
                self._filaments[name] = alias
        self._processes = {entry["name"]: entry for entry in index["processes"]}
        self._process_files = process_files                   # name -> flattened profile
        self._fits = {name: {(f["printer"], f["nozzle_flow"]) for f in fits}
                      for name, fits in self._all_fits()}
        not_offered = offered_names(offered, "not_offered")
        self.not_offered_pairs = not_offered["printer type and nozzle"]
        self.not_offered_aliases = not_offered["filament"]
        self.not_offered_processes = not_offered["process"]
        self.pairs = [(name, flow) for name, entry in self._printers.items() for flow in entry["nozzle_flows"]]

    def _all_fits(self):
        for data in self._catalog_filaments.values():
            for name, profile in data["profiles"].items():
                yield name, profile["fits"]
        for name, entry in self._processes.items():
            yield name, entry["fits"]

    @classmethod
    def load(cls, directory=CATALOG_DIR, offered_path=OFFERED_PATH, layers_path=LAYERS_PATH):
        """Read every file of the catalog, the offered list and the table of layers. Raises
        CatalogError naming the file or the broken rule."""
        directory = Path(directory)
        index = _read_json(directory / "index.json")
        try:
            printer_files = {}
            for entry in index["printers"]:
                data = printer_files.get(entry["file"]) or _read_json(directory / entry["file"])
                printer_files[entry["file"]] = data
            printer_files = {data["model"]: data for data in printer_files.values()}
            filaments = _catalog_filaments(directory, index)
            process_files = {entry["name"]: _read_json(directory / entry["file"]) for entry in index["processes"]}
        except (KeyError, TypeError) as exc:
            raise CatalogError(f"{directory / 'index.json'}: not a catalog index ({type(exc).__name__}: {exc})") \
                from None
        offered = _read_json(offered_path)
        layers = _read_json(layers_path)
        pairs = [(e["name"], flow) for e in index["printers"] for flow in e["nozzle_flows"]]
        problems = offered_problems(offered, pairs, filaments, process_files)
        if problems:
            raise CatalogError(f"{offered_path}: " + "; ".join(problems[:20]))
        return cls(directory, index, printer_files, filaments, process_files, offered, layers)

    # --- Printers

    def printer_names(self):
        return list(self._printers)

    def printer(self, name):
        return self._printers.get(name) if isinstance(name, str) else None

    def has_printer(self, name):
        return self.printer(name) is not None

    def has_pair(self, name, flow):
        entry = self.printer(name)
        return entry is not None and flow in entry["nozzle_flows"]

    def default_flow(self, name):
        """The flow a plate configuration that leaves `nozzle_flow` out slices for: High Flow,
        but standard where the printer has no High Flow nozzle."""
        return "high_flow" if self.has_pair(name, "high_flow") else "standard"

    def printer_profile(self, name, flow, build_plate=None):
        """Orca's printer profile `name` assembled for `flow`: its type's shared settings, its
        own, `nozzle_volume_type` for every extruder and the build plate (Textured PEI when
        None), which no vendor profile carries (flatten_orca_profiles.py says why both)."""
        entry = self._printers[name]
        data = self._printer_files[entry["model"]]
        profile = {**data["shared"], **data["profiles"][name]}
        extruders = profile.get("extruder_type")
        count = len(extruders) if isinstance(extruders, list) and extruders else 1
        profile["nozzle_volume_type"] = [FLOW_VARIANT_WORDS[flow]] * count
        plate = BUILD_PLATES[build_plate or TEXTURED_PEI]
        profile["curr_bed_type"], profile["default_bed_type"] = plate.name, plate.number
        return profile

    def build_plates(self, name):
        """The words of the build plates the printer profile `name` takes; None for one whose
        profiles make no difference between them (a Prusa), or that the catalog lacks."""
        return (self.printer(name) or {}).get("build_plates")

    # --- Filaments and processes

    def filament_names(self):
        return list(self._filaments)

    def has_filament(self, name):
        return isinstance(name, str) and name in self._filaments

    def process_names(self):
        return list(self._processes)

    def has_process(self, name):
        return isinstance(name, str) and name in self._processes

    def fits(self, name, printer, flow):
        """Whether the filament profile or Orca print settings `name` fit the printer type and nozzle."""
        return isinstance(name, str) and (printer, flow) in self._fits.get(name, ())

    def fit_entries(self, name):
        """The fits of a filament profile or Orca print settings, as the catalog lists them."""
        if name in self._filaments:
            return self._catalog_filaments[self._filaments[name]]["profiles"][name]["fits"]
        return self._processes[name]["fits"]

    def compatible(self, kind, name, printer):
        """Whether a filament profile or Orca print settings fit the printer profile at any flow."""
        if not isinstance(name, str) or (kind == "filament" and name not in self._filaments) or (
                kind == "process" and name not in self._processes):
            return False
        return any(p == printer for p, _flow in self._fits.get(name, ()))

    def filament_profile(self, name):
        profile = {}
        for part in self._catalog_filaments[self._filaments[name]]["profiles"][name]["parts"]:
            profile.update(part)
        return profile

    def filament_material(self, name):
        """The plastic of a filament profile as a user reads it (TPU, PLA-CF), else None. The
        profile's own `filament_type` is the word for the printer, which a Prusa's differs in."""
        if not self.has_filament(name):
            return None
        return self._catalog_filaments[self._filaments[name]]["profiles"][name].get("material")

    def process_profile(self, name):
        return self._process_files[name]

    def aliases(self):
        return list(self._catalog_filaments)

    def alias(self, alias):
        return self._catalog_filaments.get(alias) if isinstance(alias, str) else None

    def process_entry(self, name):
        return self._processes.get(name) if isinstance(name, str) else None

    def profile_path(self, kind, name, flow=None, build_plate=None):
        """The file Orca reads for a profile: the process's own file in the catalog, or the
        assembled printer profile (for `flow`, its default when None, and `build_plate`) or
        filament profile, written once by this process."""
        if kind == "process":
            return self.directory / self._processes[name]["file"]
        if kind == "printer":
            return _assembled_file("printer", self.printer_profile(name, flow or self.default_flow(name),
                                                                    build_plate))
        return _assembled_file("filament", self.filament_profile(name))


@functools.lru_cache(maxsize=1)
def load_catalog():
    """The catalog, read once per process: it is committed and changes only with a release."""
    return Catalog.load()


# --- The values of Orca print settings ----------------------------------------------------

def setting_defaults(entries, kept, catalog):
    """{setting: Orca's default as written in a profile}: from each entry of the stored table
    that carries its `default`; for the others, from the table kept in format 1 (`kept`),
    whose process values hold Orca's default for every setting a process profile leaves out."""
    defaults = {entry["name"]: entry["default"] for entry in entries if "default" in entry}
    for name, values in sorted(kept.get("process_values", {}).items()):
        if not catalog.has_process(name):
            continue
        profile = catalog.process_profile(name)
        for setting, value in values.items():
            if setting not in profile:
                defaults.setdefault(setting, value)
    return defaults


def process_values_of(catalog, entries, defaults):
    """{Orca print settings: {setting: value}} for every set of the catalog and every setting
    of `entries`: the profile's own value (its first for a list, Orca 2.4.2 reading a setting
    held for each variant as one value but for the two variant settings), else Orca's default.
    Raises CatalogError naming a setting left out of a profile with no default known."""
    values = {}
    for name in catalog.process_names():
        profile = catalog.process_profile(name)
        row = {}
        for entry in entries:
            setting = entry["name"]
            value = profile.get(setting)
            if value is None:
                if setting not in defaults:
                    raise CatalogError(f"{name} leaves out {setting}, whose Orca default is not known")
                value = defaults[setting]
            elif isinstance(value, list):
                value = value[0] if value else ""
            row[setting] = str(value)
        values[name] = row
    return values


@functools.lru_cache(maxsize=1)
def process_values():
    """Every set of Orca print settings' value of every setting of the table, worked out once
    per process (at the slice service's start, catalog_routes.register)."""
    from . import settings_table
    catalog = load_catalog()
    entries = list(settings_table.load().entries.values())
    defaults = setting_defaults(entries, settings_table.load_format_1().data, catalog)
    return process_values_of(catalog, entries, defaults)


# --- The answers of the catalog's routes ---------------------------------------------------

def table_printers(catalog):
    """The format 2 table's `catalog.printers`: every printer type and nozzle, sorted by name
    then flow, standard first."""
    printers = []
    for name in sorted(catalog.printer_names()):
        entry = catalog.printer(name)
        keep_clear = keep_clear_area(catalog.printer_profile(name, catalog.default_flow(name)))
        for flow in FLOWS:
            if flow in entry["nozzle_flows"]:
                printers.append({"name": name, "nozzle_flow": flow, "model": entry["model"],
                                 "nozzle_diameter_mm": entry["nozzle_diameter_mm"],
                                 "usable_area": entry["usable_area"], "usable_height": entry["usable_height"],
                                 **({"keep_clear": keep_clear} if keep_clear else {}),
                                 "default_process": entry["default_process"],
                                 "offered": (name, flow) not in catalog.not_offered_pairs,
                                 **({"build_plates": entry["build_plates"]} if "build_plates" in entry else {})})
    return printers


def _filament_answer(catalog, name, fits):
    """A filament profile of the entries' answer; for a printer that takes several build plates
    also `build_plates`, the temperatures it states for each."""
    answer = {"name": name, "fits": fits}
    if any(catalog.build_plates(fit["printer"]) for fit in fits):
        answer["build_plates"] = temperatures(catalog.filament_profile(name))
    return answer


def format_2_table(catalog, stored):
    """The table of settings in format 2 from the stored table's data: its settings and its
    filament settings as they are stored, and the catalog's printer types and nozzles."""
    return {"format": 2, "orca_version": stored.get("orca_version", catalog.orca_version),
            "settings": stored["settings"], "filament_settings": stored.get("filament_settings", []),
            "catalog": {"printers": table_printers(catalog)}}


def _process_answer(catalog, name):
    entry = catalog.process_entry(name)
    return {"name": name, "layer_height": entry["layer_height"], "fits": entry["fits"],
            "standard_speeds_on_high_flow": entry["standard_speeds_on_high_flow"]}


def entries_answer(catalog, request, values):
    """The answer of POST /catalog/entries for a checked `request` (printers, filaments and
    process_names), the process values `values` of every set of Orca print settings."""
    pairs = []
    for item in request["printers"]:
        pair = (item["printer"], item["nozzle_flow"])
        if pair not in pairs:
            pairs.append(pair)
    held = [pair for pair in pairs if catalog.has_pair(*pair)]
    filaments, lost_filaments = [], []
    for alias in dict.fromkeys(request["filaments"]):
        data = catalog.alias(alias)
        if data is None:
            lost_filaments.append(alias)
            continue
        filaments.append({"alias": alias, "vendor": data["vendor"], "material": data["material"],
                          "offered": alias not in catalog.not_offered_aliases,
                          "profiles": [_filament_answer(catalog, name, profile["fits"])
                                       for name, profile in sorted(data["profiles"].items())]})
    layers = {}
    for printer, _flow in held:
        layers.setdefault(printer, dict(catalog.layers["rows"][printer]))
    named = sorted({row[word] for row in layers.values() for word in LAYERS})
    asked = list(dict.fromkeys(request.get("process_names", [])))
    named_held = [name for name in asked if catalog.has_process(name)]
    return {"format": 1, "orca_version": catalog.orca_version, "filaments": filaments, "layers": layers,
            "processes": [_process_answer(catalog, name) for name in named],
            "named_processes": [_process_answer(catalog, name) for name in named_held],
            "process_values": {name: values[name] for name in dict.fromkeys(named + named_held)},
            "lost": {"printers": [{"printer": p, "nozzle_flow": f} for p, f in pairs if (p, f) not in held],
                     "filaments": lost_filaments,
                     "processes": [name for name in asked if not catalog.has_process(name)]}}


def offered_answer(catalog):
    """The answer of GET /catalog/offered: every offered catalog filament, sorted by alias,
    each profile's fits as names of printer profiles and, where it has no form for a High Flow
    nozzle it fits, those printer profiles under `no_high_flow_form`."""
    filaments = []
    for alias in sorted(catalog.aliases()):
        if alias in catalog.not_offered_aliases:
            continue
        data = catalog.alias(alias)
        profiles = []
        for name, profile in sorted(data["profiles"].items()):
            answer = {"name": name, "fits": sorted({f["printer"] for f in profile["fits"]})}
            lacking = sorted({f["printer"] for f in profile["fits"] if f.get("no_high_flow_form")})
            if lacking:
                answer["no_high_flow_form"] = lacking
            profiles.append(answer)
        filaments.append({"alias": alias, "vendor": data["vendor"], "material": data["material"],
                          "profiles": profiles})
    return {"format": 1, "orca_version": catalog.orca_version, "filaments": filaments}


def compact(data):
    """JSON as served: compact, UTF-8."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def gzipped(raw):
    return gzip.compress(raw, mtime=0)
