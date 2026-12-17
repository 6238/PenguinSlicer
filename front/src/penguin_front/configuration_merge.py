"""The merge of the built-in default with an Onshape group's differences (format 2), in the
front server only: the wizard never merges (docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "An Onshape group's differences, format 2"; contracts/
configuration.md, "To be built: format 2, an Onshape group's differences").

- **The built-in default** is `default_configuration_2.json`, read once (`DEFAULT_2`); its
  `default_version` is derived from its `changes` (`default_version_of`), which the fast
  suite recomputes.
- **The merge** (`merged`): start from the default's `filaments`; drop the ids in `removed`;
  apply `changed` at the grain of a field (`overrides` and `filament_overrides` name by name,
  a per-flow value flow by flow, a name mapped to null removing the default's change of it);
  add `added`; bring back an entry of `dropped` the differences change or add a profile under,
  or whose leaving would leave no filament or a filament with no profile, marked
  `no_longer_offered`; settle names in one place; sort the filaments by name after case
  folding. An id of `removed` or `changed` the default no longer holds, even in `dropped`, is
  ignored.
- **Names in one place** (the filaments, or one filament's profiles): an item **holds
  differences** when it is added, or a default's item the differences change. Of items of one
  name, those holding none are left out when one holding differences has that name; of those
  left that hold differences, one whose name is the default's (not given by the group: not
  added, not renamed) carries `display_suffix` " (PenguinSlicer)" when another of that name
  is shown.

Nothing here reads the catalog or the table of settings.
"""

import copy
import json
from pathlib import Path

DEFAULT_2_BYTES = Path(__file__).with_name("default_configuration_2.json").read_bytes()
DEFAULT_2 = json.loads(DEFAULT_2_BYTES)
#: The printer type and nozzle an Onshape group with no printer and none for download slices
#: for: the H2S with its 0.6 mm High Flow nozzle (the several printers design's rule). The
#: built-in default holds no printer, so this is the one place it is named.
DEFAULT_PRINTER = {"printer": "Bambu Lab H2S 0.6 nozzle", "nozzle_flow": "high_flow"}
DISPLAY_SUFFIX = " (PenguinSlicer)"
#: The fields of a profile merged name by name.
MAPS = ("overrides", "filament_overrides")


def default_version_of(changes):
    """The built-in default's version: the `at` of the last item of `changes`, a full stop
    and the number of items."""
    return f"{changes[-1]['at']}.{len(changes)}"


def sort_key(name):
    return name.casefold()


def merged(default, differences):
    """The merged configuration: `default` (the built-in default) with `differences` (an
    Onshape group's format 2 document, already held to the rules, or None). Neither argument
    is changed."""
    differences = differences or {}
    wanted = differences.get("filaments") or {}
    removed = set(wanted.get("removed") or ())
    changed = {item["id"]: item for item in wanted.get("changed") or ()}
    dropped_filaments = {item["id"]: item for item in default.get("dropped") or ()
                         if "id" in item}
    dropped_profiles = {}
    for item in default.get("dropped") or ():
        if "profile" in item:
            dropped_profiles.setdefault(item["filament"], {})[item["profile"]["id"]] = \
                item["profile"]

    filaments = []
    for source in default["filaments"]:
        if source["id"] not in removed:
            filaments.append(_filament(source, changed.get(source["id"]), dropped_profiles))
    for filament_id, source in dropped_filaments.items():
        change = changed.get(filament_id)
        if filament_id not in removed and change is not None and _uses(change):
            filaments.append(_filament(source, change, dropped_profiles, dropped=True))
    for source in wanted.get("added") or ():
        filaments.append(_entry_filament(source, holds=True, own_name=True))
    if not filaments:
        # Its leaving would leave no filament: every dropped filament comes back, marked.
        filaments = [_filament(source, None, dropped_profiles, dropped=True)
                     for filament_id, source in dropped_filaments.items()
                     if filament_id not in removed] or \
                    [_filament(source, None, dropped_profiles, dropped=True)
                     for source in dropped_filaments.values()]
    filaments = _settle_names(filaments)
    for item in filaments:
        item["profiles"] = [_shown(p) for p in _settle_names(item["profiles"])]
    filaments.sort(key=lambda f: (sort_key(f["name"]), f["id"]))
    return {"format": 2,
            "upload_units": differences.get("upload_units", default["upload_units"]),
            "download_printers": copy.deepcopy(differences.get("download_printers") or []),
            "filaments": [_shown(f) for f in filaments]}


def _uses(change):
    """Whether a changed entry of a filament changes anything: a field, or its profiles."""
    return any(key != "id" for key in change)


def _filament(source, change, dropped_profiles, dropped=False):
    """A default filament (or a dropped one) with its change, its profiles merged."""
    item = _entry_filament(source, holds=change is not None and _uses(change),
                           own_name=change is not None and "name" in change)
    if dropped:
        item["no_longer_offered"] = True
    if change is None:
        return item
    if "name" in change:
        item["name"] = change["name"]
    profiles_change = change.get("profiles") or {}
    removed = set(profiles_change.get("removed") or ())
    changed = {p["id"]: p for p in profiles_change.get("changed") or ()}
    profiles = []
    for profile in item["profiles"]:
        if profile["id"] in removed:
            continue
        profiles.append(_changed_profile(profile, changed.get(profile["id"])))
    for profile_id, profile in dropped_profiles.get(source["id"], {}).items():
        if profile_id not in removed and profile_id in changed:
            back = _changed_profile(_entry_profile(profile), changed[profile_id])
            back["no_longer_offered"] = True
            profiles.append(back)
    for profile in profiles_change.get("added") or ():
        added = _entry_profile(profile)
        added["_holds"], added["_own_name"] = True, True
        profiles.append(added)
    if not profiles:
        # Its leaving would leave a filament with no profile: its dropped profiles come back.
        for profile in dropped_profiles.get(source["id"], {}).values():
            back = _entry_profile(profile)
            back["no_longer_offered"] = True
            profiles.append(back)
    item["profiles"] = profiles
    return item


def _entry_filament(source, holds, own_name):
    item = {key: copy.deepcopy(value) for key, value in source.items() if key != "profiles"}
    item["profiles"] = [_entry_profile(p) for p in source["profiles"]]
    item["_holds"], item["_own_name"] = holds, own_name
    return item


def _entry_profile(source):
    item = copy.deepcopy(source)
    for key in MAPS:
        item.setdefault(key, {})
    item["_holds"], item["_own_name"] = False, False
    return item


def _changed_profile(profile, change):
    if change is None or not any(key != "id" for key in change):
        return profile
    profile["_holds"] = True
    for key in ("name", "purpose", "layers"):
        if key in change:
            profile[key] = change[key]
    profile["_own_name"] = "name" in change
    for key in MAPS:
        for name, value in (change.get(key) or {}).items():
            profile[key] = _put(profile[key], name, value)
    return profile


def _put(values, name, value):
    values = dict(values)
    if value is None:
        values.pop(name, None)
    elif isinstance(value, dict):
        base = values.get(name)
        flows = dict(base) if isinstance(base, dict) else {}
        for flow, flow_value in value.items():
            if flow_value is None:
                flows.pop(flow, None)
            else:
                flows[flow] = flow_value
        if flows:
            values[name] = flows
        else:
            values.pop(name, None)
    else:
        values[name] = value
    return values


def _settle_names(items):
    """Names in one place: the items kept, in their order, with `display_suffix` where two of
    one name both hold differences and one's name is the default's."""
    by_name = {}
    for item in items:
        by_name.setdefault(item["name"], []).append(item)
    kept = []
    for item in items:
        same = by_name[item["name"]]
        holding = [other for other in same if other["_holds"]]
        if holding and not item["_holds"]:
            continue
        if len(holding) > 1 and item["_holds"] and not item["_own_name"]:
            item["display_suffix"] = DISPLAY_SUFFIX
        kept.append(item)
    return kept


def _shown(item):
    return {key: value for key, value in item.items() if not key.startswith("_")}
