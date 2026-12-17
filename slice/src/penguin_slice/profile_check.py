"""The one check of a profile's changes, and one catalog filament's values for one printer type
and nozzle (contracts/slice-http-interface.md, "The wider catalog and profiles": POST /profiles/check
and GET /filament-values; contracts/plate-configuration.md, "The nozzle's flow and the
filament's changes": `filament_overrides`).

**A profile's changes** are its `overrides` (Orca print settings' values, checked against the
table of settings' `settings`) and its `filament_overrides` (the filament profile's values,
checked against the table's `filament_settings`). The check holds, whatever the printer:

- a filament setting's name is one of `filament_settings`, or, outside them, a name with a
  value a profile of the built-in default holds for it (default_profile_values.json, the slice
  service's own copy of the built-in default's values), so no typed text reaches Orca;
- each value fits its entry: a choice is one of its values, a number is of its form and
  within its least and greatest values (the least itself refused with `min_exclusive`), `nil`
  only with `nil_allowed`; a profile may give a `per_variant` filament setting one value for
  each nozzle flow (`{"standard", "high_flow"}`), a plate never (its values are resolved for
  its nozzle already);
- a profile's `overrides` hold no setting that follows the nozzle (`follows_nozzle`), which
  the Layers and the nozzle set; a plate may still change one.

**For one printer type and nozzle** it also holds each value against the limits of that
printer profile it holds (PRINTER_LIMITS), where the profile's catalog filament fits it; a
catalog filament that does not fit is skipped there, not refused.

POST /profiles/check (profile_routes.py) answers every problem, at most MAX_PROBLEMS; a plate's
`filament_overrides` (plate_filament_overrides) is refused at its first problem with
slice.bad_filament_overrides. Both run the same functions.

**The catalog.** The two functions catalog_filament and printer_profile are this module's only
readers of the profile catalog: which filament profile of a catalog filament fits a printer
type and nozzle, and that printer profile's values.
"""
import functools
import json
import math
from dataclasses import dataclass
from pathlib import Path

from . import settings_table
from .print_config import load_catalog, short_profile_name
from .settings_table import FORM_WORDS, FORMS, INT_RANGE, MAX_NUMBER_CHARS, OverrideError, validate_overrides

PKG = Path(__file__).resolve().parent
DEFAULT_VALUES_PATH = PKG / "default_profile_values.json"

FLOWS = ("standard", "high_flow")
# The words of a printer profile's extruder variants for each nozzle flow ("Direct Drive High Flow").
FLOW_VARIANT_WORDS = {"standard": "Standard", "high_flow": "High Flow"}
NIL = "nil"
MAX_PROBLEMS = 50            # problems in one answer of POST /profiles/check, at most (*proposed* figure)
SHOWN_CHARS = 120            # a value a caller sent, as a sentence or a detail shows it, at most
# The two filament settings GET /filament-values answers beside filament_settings: the page's
# note on a typed temperature reads them, and they are not offered.
RANGE_SETTINGS = ("nozzle_temperature_range_low", "nozzle_temperature_range_high")

# The limits of a printer profile the check holds, each a key of Orca's printer profile (its
# first value) with the settings it bounds. A limit enters only where a real-Orca slice under
# the lock showed what Orca does past it (tests_orca/test_filament_changes.py, the printer's
# limits): past machine_max_acceleration_extruding Orca writes the asked acceleration into the
# G-code unchanged (M204 S30000 on the H2S, whose limit is 20000), and past max_layer_height of
# the 0.2 mm nozzle (0.14) it refuses the plate. A speed past machine_max_speed_x never reached
# the G-code (Orca's volumetric limit slows it first), so no speed limit is held; no bed
# temperature limit either, since none has a source. A value written as a percentage is of
# another setting and is not compared.
PRINTER_LIMITS = {
    "machine_max_acceleration_extruding": (
        "default_acceleration", "outer_wall_acceleration", "inner_wall_acceleration", "top_surface_acceleration",
        "initial_layer_acceleration", "bridge_acceleration", "sparse_infill_acceleration",
        "internal_solid_infill_acceleration"),
    "max_layer_height": ("layer_height",),
}

FILAMENT_NOT_OFFERED_MESSAGE = "The filament setting {name} cannot be changed here."
NOT_TEXT_MESSAGE = "{setting} must be given as text, not {value}."
CHOICE_MESSAGE = "{setting} cannot be {value}."
FORM_MESSAGE = "{setting} must be {form}, not {value}."
BELOW_MESSAGE = "{setting} must be at least {bound}, not {value}."
NOT_ABOVE_MESSAGE = "{setting} must be more than {bound}, not {value}."
ABOVE_MESSAGE = "{setting} must be at most {bound}, not {value}."
NIL_MESSAGE = "{setting} needs a value of its own here."
PER_FLOW_MESSAGE = "{setting} takes one value for every nozzle, not one for each kind of nozzle."
FLOWS_MESSAGE = "{setting} must be given for the standard nozzle, the High Flow nozzle or both."
FOLLOWS_NOZZLE_MESSAGE = "A profile cannot change {setting}, which follows the nozzle."
PAST_LIMIT_MESSAGE = "{setting} must be at most {limit} on a {model} with a {diameter} mm nozzle, not {value}."
UNKNOWN_PRINTER_MESSAGE = "The printer {name} is not one the slicer knows."
LOST_FILAMENT_MESSAGE = "PenguinSlicer no longer has the filament {alias}."
UNKNOWN_FILAMENT_MESSAGE = "PenguinSlicer does not have the filament {alias} for this printer."


class FilamentOverrideError(Exception):
    """A plate configuration's `filament_overrides` the slice service will not use: `message`
    names the first setting and says why, `details` lists every problem for the log."""

    error_code = "slice.bad_filament_overrides"

    def __init__(self, message, details=""):
        super().__init__(message)
        self.message = message
        self.details = details


class UnknownFilament(Exception):
    """GET /filament-values for a catalog filament the catalog lacks, or that has no filament
    profile for the printer type and nozzle."""

    error_code = "slice.unknown_filament"

    def __init__(self, alias, details):
        self.message = UNKNOWN_FILAMENT_MESSAGE.format(alias=_shown(alias, quoted=False))
        super().__init__(self.message)
        self.details = details


@dataclass
class Problem:
    """One thing wrong with one profile: the setting, the value and the limit for the page's
    sentence, the error report's code, sentence and detail; `printer` and `nozzle_flow` when it
    holds only for that printer type and nozzle."""
    code: str
    message: str
    detail: str
    setting: str | None = None
    value: str | None = None
    limit: str | None = None
    printer: str | None = None
    nozzle_flow: str | None = None


def _shown(value, quoted=True):
    """A value a caller sent, for a sentence or a detail: its repr (its text when not
    `quoted` and it is a printable text), cut to SHOWN_CHARS, whatever its size or depth."""
    try:
        text = value if (not quoted and isinstance(value, str) and value.isprintable()) else repr(value)
    except RecursionError:
        return "a value nested too deeply"
    return text if len(text) <= SHOWN_CHARS else text[:SHOWN_CHARS] + "..."


def _figure(value):
    """A bound as the sentences write it: 350, 0.5."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def _bound(entry, value):
    return _figure(value) + ("%" if entry.get("number_form") == "percent" else "")


def filament_entries():
    """The table's filament settings, by name."""
    return {entry["name"]: entry for entry in settings_table.load().data.get("filament_settings", [])}


@functools.lru_cache(maxsize=1)
def held_values():
    """{name: set of values} a profile of the built-in default holds for a filament setting the
    page does not offer (default_profile_values.json)."""
    data = json.loads(DEFAULT_VALUES_PATH.read_text(encoding="utf-8"))
    return {name: frozenset(values) for name, values in data["values"].items()}


@functools.lru_cache(maxsize=1)
def _filament_classification():
    try:
        data = json.loads(settings_table.CLASSIFICATION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data.get("filament", {}) if isinstance(data, dict) else {}


def _not_offered_why(name):
    """Why a filament setting name is not offered, for a detail."""
    classification = _filament_classification()
    for group in ("programmatic", "not_offered"):
        if name in classification.get(group, {}):
            return group.replace("_", " ")
    return "not a filament setting of this Orca"


def _named(entry):
    """A filament setting as its sentences name it: Orca's full label where it has one."""
    return entry.get("full_label") or entry["label"]


def _value_problem(name, value, entry, setting, where):
    """What is wrong with one text `value` of the setting `entry` (named `setting` in a
    sentence), or None. `where` begins the detail ("filament_overrides")."""
    if not isinstance(value, str):
        shown = _shown(value)
        return Problem("", NOT_TEXT_MESSAGE.format(setting=setting, value=shown),
                       f"{where}: {name} is {shown}, not a string", name, shown)
    if value == NIL:
        if entry.get("nil_allowed"):
            return None
        return Problem("", NIL_MESSAGE.format(setting=setting), f"{where}: {name} is nil, which it does not allow",
                       name, value)
    shown = _shown(value)
    if entry["kind"] == "choice":
        allowed = [choice["value"] for choice in entry["choices"]]
        if value not in allowed:
            return Problem("", CHOICE_MESSAGE.format(setting=setting, value=shown),
                           f"{where}: {name} is {shown}, not one of {allowed}"[:600], name, value[:SHOWN_CHARS])
        return None
    if entry["kind"] != "number":
        return Problem("", FILAMENT_NOT_OFFERED_MESSAGE.format(name=name),
                       f"{where}: {name} is of the kind {entry['kind']}, which no change may give", name,
                       value[:SHOWN_CHARS])
    form = entry["number_form"]
    if len(value) > MAX_NUMBER_CHARS or not FORMS[form].fullmatch(value) or (
            form == "integer" and not INT_RANGE[0] <= int(value) <= INT_RANGE[1]):
        return Problem("", FORM_MESSAGE.format(setting=setting, form=FORM_WORDS[form], value=shown),
                       f"{where}: {name} is {shown}, not of the form {form}", name, value[:SHOWN_CHARS])
    number = float(value[:-1] if value.endswith("%") else value)
    if not math.isfinite(number):
        return Problem("", FORM_MESSAGE.format(setting=setting, form=FORM_WORDS[form], value=shown),
                       f"{where}: {name} is {shown}, not a finite number", name, value)
    if "min" in entry and entry.get("min_exclusive") and number <= entry["min"]:
        bound = _bound(entry, entry["min"])
        return Problem("", NOT_ABOVE_MESSAGE.format(setting=setting, bound=bound, value=value),
                       f"{where}: {name} {value} is not above the table's exclusive min {bound}", name, value, bound)
    if "min" in entry and number < entry["min"]:
        bound = _bound(entry, entry["min"])
        return Problem("", BELOW_MESSAGE.format(setting=setting, bound=bound, value=value),
                       f"{where}: {name} {value} is below the table's min {bound}", name, value, bound)
    if "max" in entry and number > entry["max"]:
        bound = _bound(entry, entry["max"])
        return Problem("", ABOVE_MESSAGE.format(setting=setting, bound=bound, value=value),
                       f"{where}: {name} {value} is above the table's max {bound}", name, value, bound)
    return None


def _filament_problem(name, value, entries, per_flow, flow_known=False):
    """What is wrong with the filament change `name` = `value`, or None."""
    where = "filament_overrides"
    entry = entries.get(name) if isinstance(name, str) else None
    plain = isinstance(name, str) and len(name) <= SHOWN_CHARS and name.isprintable()
    shown_name = name if plain else _shown(name)
    if entry is None:
        held = held_values().get(name) if isinstance(name, str) else None
        values = list(value.values()) if per_flow and isinstance(value, dict) and value else [value]
        if held is not None and all(isinstance(v, str) and v in held for v in values):
            return None
        why = "its value is none a profile of the built-in default holds" if held is not None \
            else _not_offered_why(name)
        return Problem("", FILAMENT_NOT_OFFERED_MESSAGE.format(name=shown_name),
                       f"{where}: {shown_name} is not in the table's filament_settings ({why})", shown_name,
                       value[:SHOWN_CHARS] if isinstance(value, str) else None)
    setting = _named(entry)
    if per_flow and isinstance(value, dict):
        if not entry.get("per_variant"):
            return Problem("", PER_FLOW_MESSAGE.format(setting=setting),
                           f"{where}: {name} is given for each nozzle flow, and Orca keeps one value of it", name)
        if not value or set(value) - set(FLOWS):
            return Problem("", FLOWS_MESSAGE.format(setting=setting),
                           f"{where}: {name} is given for {_shown(sorted(map(str, value)))}, not standard and/or "
                           f"high_flow", name)
        for flow in FLOWS:
            if flow in value:
                problem = _value_problem(name, value[flow], entry, setting, f"{where} ({flow})")
                if problem:
                    return problem
        return None
    if per_flow and not flow_known and entry.get("per_variant"):
        # A profile serves every nozzle flow: a setting Orca keeps for each flow is given by
        # flow, never as one plain value (contracts/configuration.md, rule 10).
        return Problem("", FLOWS_MESSAGE.format(setting=setting),
                       f"{where}: {name} is one value, and a profile gives it for each nozzle flow", name,
                       value[:SHOWN_CHARS] if isinstance(value, str) else None)
    return _value_problem(name, value, entry, setting, where)


def filament_problems(raw, per_flow=False, flow_known=False):
    """Every problem of a profile's (`per_flow`) or a plate's `filament_overrides`. With
    `flow_known`, a profile's changes with a plate's on top checked for a named printer type
    and nozzle (the Settings step's check), one plain value of a per-flow setting is that
    flow's; otherwise a profile's must be given by flow."""
    if raw is None:
        return []
    if not isinstance(raw, dict):
        shown = _shown(raw)
        return [Problem("slice.bad_filament_overrides", "The filament settings could not be read.",
                        f"filament_overrides is not an object: {shown}")]
    entries = filament_entries()
    problems = []
    for name, value in raw.items():
        problem = _filament_problem(name, value, entries, per_flow, flow_known)
        if problem:
            problem.code = "slice.bad_filament_overrides"
            problems.append(problem)
    return problems


def plate_filament_overrides(raw):
    """A plate configuration's `filament_overrides`, checked (checks step 3): {name: value},
    each exactly as sent. Raises FilamentOverrideError naming the first problem, every one in
    its detail."""
    problems = filament_problems(raw)
    if problems:
        detail = "; ".join(p.detail for p in problems[:settings_table.DETAIL_PROBLEMS])
        if len(problems) > settings_table.DETAIL_PROBLEMS:
            detail += f"; and {len(problems) - settings_table.DETAIL_PROBLEMS} more"
        raise FilamentOverrideError(problems[0].message, detail)
    return dict(raw or {})


def _limit_of(entry, value):
    """The table's bound a number `value` passes, as text, or None."""
    if entry is None or entry.get("kind") != "number" or not isinstance(value, str):
        return None
    try:
        number = float(value[:-1] if value.endswith("%") else value)
    except ValueError:
        return None
    if "min" in entry and number < entry["min"]:
        return _bound(entry, entry["min"])
    if "max" in entry and number > entry["max"]:
        return _bound(entry, entry["max"])
    return None


def override_problems(raw):
    """Every problem of a profile's `overrides`: each as a plate's (validate_overrides), and no
    setting that follows the nozzle."""
    if raw is None:
        return []
    if not isinstance(raw, dict):
        try:
            validate_overrides(raw)
        except OverrideError as exc:
            return [Problem("slice.bad_overrides", exc.message, f"overrides: {exc.details}")]
    entries = settings_table.load().entries
    problems = []
    for name, value in raw.items():
        try:
            validate_overrides({name: value})
        except OverrideError as exc:
            problems.append(Problem("slice.bad_overrides", exc.message, f"overrides: {exc.details}",
                                    name if isinstance(name, str) else _shown(name),
                                    value[:SHOWN_CHARS] if isinstance(value, str) else None,
                                    _limit_of(entries.get(name), value)))
            continue
        entry = entries[name]
        if entry.get("follows_nozzle"):
            problems.append(Problem("slice.bad_overrides",
                                    FOLLOWS_NOZZLE_MESSAGE.format(setting=f"{entry['label']} ({entry['section']}, "
                                                                          f"{entry['group']})"),
                                    f"overrides: {name} follows the nozzle, which a profile's changes never hold",
                                    name, value))
    return problems


# --- The catalog ---------------------------------------------------------------------------

def _first(value):
    return value[0] if isinstance(value, list) and value else value


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def printer_profile(printer, nozzle_flow, catalog=None):
    """The printer profile `printer` assembled for `nozzle_flow` as a dict, when the catalog
    holds that printer type and nozzle (catalog.Catalog.has_pair: its flows come from the
    variant list, a 0.2 mm nozzle standard only), else None."""
    catalog = catalog or load_catalog()
    if nozzle_flow not in FLOWS or not catalog.has_pair(printer, nozzle_flow):
        return None
    return catalog.printer_profile(printer, nozzle_flow)


def catalog_has(alias, catalog=None):
    """Whether the catalog holds the catalog filament `alias`."""
    catalog = catalog or load_catalog()
    return catalog.alias(alias) is not None


def catalog_filament(alias, printer, nozzle_flow, catalog=None):
    """The filament profile of the catalog filament `alias` that fits the printer type and
    nozzle (`printer`, `nozzle_flow`), by the catalog's fits: (its name, the profile as a
    dict), or None."""
    catalog = catalog or load_catalog()
    data = catalog.alias(alias)
    if data is None or printer_profile(printer, nozzle_flow, catalog) is None:
        return None
    for name in sorted(data["profiles"]):
        if catalog.fits(name, printer, nozzle_flow):
            return name, catalog.filament_profile(name)
    return None


def variant_index(variants, extruder, nozzle_flow):
    """The place of the extruder variant of `nozzle_flow` in a filament profile's `variants`
    (0, Orca's standard values, where the profile has no form for the flow)."""
    wanted = f"{extruder} {FLOW_VARIANT_WORDS[nozzle_flow]}"
    return variants.index(wanted) if wanted in variants else 0


# --- One printer type and nozzle -------------------------------------------------------------

def _limit_problems(overrides, printer, nozzle_flow, profile):
    entries = settings_table.load().entries
    model = profile.get("printer_model") or printer
    diameter = str(_first(profile.get("nozzle_diameter")))
    problems = []
    for key, bounded in PRINTER_LIMITS.items():
        try:
            limit = float(str(_first(profile.get(key))))
        except (TypeError, ValueError):
            continue
        for name in bounded:
            value = overrides.get(name)
            if not isinstance(value, str) or not FORMS["decimal"].fullmatch(value) or float(value) <= limit:
                continue
            entry = entries.get(name, {"label": name})
            limit_text = _figure(int(limit) if limit == int(limit) else limit)
            problems.append(Problem(
                "slice.setting_past_printer_limit",
                PAST_LIMIT_MESSAGE.format(setting=entry["label"], limit=limit_text, model=model, diameter=diameter,
                                          value=value),
                f"overrides: {name} {value} is above {key} {limit_text} of {printer}", name, value, limit_text,
                printer, nozzle_flow))
    return problems


def check_profiles(body, catalog=None):
    """The answer to POST /profiles/check for a body of the right form (body_problem): every
    problem of every profile, at most MAX_PROBLEMS, as {"problems": [...]} of Problem."""
    catalog = catalog or load_catalog()
    problems = []
    for profile in body["profiles"]:
        found = []
        overrides = profile.get("overrides") or {}
        found += [(p, None) for p in override_problems(overrides)]
        found += [(p, None) for p in filament_problems(profile.get("filament_overrides"), per_flow=True,
                                                       flow_known=bool(body["printers"]))]
        alias = profile["alias"]
        if not catalog_has(alias, catalog):
            found.append((Problem("slice.profiles_not_offered", LOST_FILAMENT_MESSAGE.format(alias=_shown(alias, False)),
                                  f"profiles: the catalog does not hold the alias {_shown(alias)}"), None))
        for pair in body["printers"]:
            printer, flow = pair["printer"], pair["nozzle_flow"]
            printer_values = printer_profile(printer, flow, catalog)
            if printer_values is None:
                found.append((Problem("slice.unknown_printer",
                                      UNKNOWN_PRINTER_MESSAGE.format(name=_shown(printer, quoted=False)),
                                      f"printers: {_shown(printer)} {_shown(flow)} is not in the catalog",
                                      printer=printer, nozzle_flow=flow), None))
                continue
            if catalog_filament(alias, printer, flow, catalog) is None:
                continue                # skipped there, not refused
            found += [(p, None) for p in _limit_problems(overrides, printer, flow, printer_values)]
        problems += [(profile["path"], p) for p, _ in found]
        if len(problems) >= MAX_PROBLEMS:
            break
    return [_answer(path, problem) for path, problem in problems[:MAX_PROBLEMS]]


def _answer(path, problem):
    from .errors import report_for_code       # errors imports this module
    report = report_for_code(problem.code, problem.message, problem.detail)
    return {"path": path, "printer": problem.printer, "nozzle_flow": problem.nozzle_flow,
            "setting": problem.setting, "value": problem.value, "limit": problem.limit, "report": report}


def body_problem(body):
    """What is wrong with the form of a POST /profiles/check body, or None."""
    if not isinstance(body, dict):
        return "the body is not a JSON object"
    unknown = sorted(set(body) - {"printers", "profiles"})
    if unknown:
        return f"the body has fields it does not take: {_shown(unknown)}"
    printers, profiles = body.get("printers"), body.get("profiles")
    if not isinstance(printers, list) or not isinstance(profiles, list):
        return "printers and profiles must each be a list"
    for i, pair in enumerate(printers):
        if not (isinstance(pair, dict) and set(pair) == {"printer", "nozzle_flow"}
                and isinstance(pair["printer"], str) and isinstance(pair["nozzle_flow"], str)):
            return f"printers[{i}] is not an object of printer and nozzle_flow, each a text"
        if pair["nozzle_flow"] not in FLOWS:
            return f"printers[{i}]'s nozzle_flow is not standard or high_flow"
    for i, profile in enumerate(profiles):
        if not isinstance(profile, dict) or not {"path", "alias"} <= set(profile) or \
                set(profile) - {"path", "alias", "overrides", "filament_overrides"}:
            return f"profiles[{i}] is not an object of path, alias, overrides and filament_overrides"
        if not isinstance(profile["path"], str) or not isinstance(profile["alias"], str):
            return f"profiles[{i}]'s path and alias must each be a text"
        for field in ("overrides", "filament_overrides"):
            if profile.get(field) is not None and not isinstance(profile[field], dict):
                return f"profiles[{i}]'s {field} is not an object"
    return None


# --- One catalog filament's values ------------------------------------------------------------

def filament_values(alias, printer, nozzle_flow, catalog=None):
    """The answer to GET /filament-values: the catalog filament's filament profile for the
    printer type and nozzle, its extruder variants, and its value of every filament setting
    and of the two range settings (a list in the order of `variants` for a `per_variant`
    setting; the table's default where the profile holds none; a range setting the profile
    does not hold is left out). Raises UnknownFilament."""
    catalog = catalog or load_catalog()
    found = catalog_filament(alias, printer, nozzle_flow, catalog)
    if found is None:
        why = "the catalog does not hold the alias" if not catalog_has(alias, catalog) else \
            "the alias has no filament profile for that printer type and nozzle"
        raise UnknownFilament(alias, f"filament-values: no filament profile of the alias {_shown(alias, False)} fits "
                                     f"{_shown(printer, False)} {_shown(nozzle_flow, False)}; {why}")
    name, profile = found
    variants = [v for v in (profile.get("filament_extruder_variant") or []) if isinstance(v, str)]
    count = max(1, len(variants))
    values = {}
    for entry in settings_table.load().data.get("filament_settings", []):
        held = profile.get(entry["name"])
        if held is None:
            held = entry.get("default", "")
        if entry.get("per_variant"):
            held = held if isinstance(held, list) else [held]
            values[entry["name"]] = [str(v) for v in held] if len(held) == count else [str(held[0])] * count
        else:
            values[entry["name"]] = str(_first(held))
    for range_name in RANGE_SETTINGS:
        if range_name in profile:
            values[range_name] = str(_first(profile[range_name]))
    return {"format": 1, "orca_version": catalog.orca_version, "alias": alias, "filament_profile": name,
            "variants": variants, "values": values}
