"""Every filament profile of the checked-in catalog for every Prusa nozzle holds Orca's own values.

What no faster test can show: that the catalog agrees with the profile files of the Orca that is
installed. The values are worked out here a second time, by the way Orca 2.4.2 loads them
(PresetBundle.cpp, load_vendor_configs_from_json), and not by the code that built the catalog: each
tree's list of files in order, a parent among those already read of the same tree, else in the
library. Slices nothing."""
import collections
import json
import re

import pytest

from flatten_orca_profiles import OTHER_PRINTERS, bbl_profile_dir
from penguin_slice.catalog import load_catalog

#: Not a setting of the filament: names, kinds and Orca's bookkeeping.
NOT_VALUES = {"name", "type", "from", "inherits", "instantiation", "setting_id", "filament_settings_id",
              "compatible_printers", "compatible_printers_condition", "compatible_prints",
              "compatible_prints_condition", "renamed_from", "description", "is_custom_defined", "version"}
#: What the design has written otherwise than Orca (docs/specs/2026-12-29-prusa-filaments-and-models-filaments.md).
ON_EVERY_ONE = {"textured_plate_temp", "textured_plate_temp_initial_layer", "filament_type", "filament_id",
                "filament_extruder_variant"}
#: What a library profile takes from Prusa's own of the same plastic, with what it is where Prusa's
#: leaves it out (None: the library's stands).
FROM_PRUSA = {"filament_start_gcode": [""], "enable_pressure_advance": ["0"], "pressure_advance": ["0"],
              "chamber_temperature": None, "idle_temperature": None}
LIMIT = "filament_max_volumetric_speed"
NEW_NAMES = {"chamber_temperatures": "chamber_temperature"}


def loaded(vendor, library=None):
    """{name: (its values, whether it can be chosen)} of a tree's filament profiles, as Orca loads them."""
    root = bbl_profile_dir().parent
    found = {}
    for entry in json.loads((root / f"{vendor}.json").read_text(encoding="utf-8"))["filament_list"]:
        data = json.loads((root / vendor / entry["sub_path"]).read_text(encoding="utf-8"))
        parent = data.get("inherits")
        above = {} if not parent else found[parent][0] if parent in found else library[parent][0]
        found[entry["name"]] = ({**above, **data}, data.get("instantiation") == "true")
    return found


def values(flat):
    """The settings of a profile, a bare text as the list of one it is to Orca."""
    return {NEW_NAMES.get(k, k): v if isinstance(v, list) else [v] for k, v in flat.items() if k not in NOT_VALUES}


@pytest.fixture(scope="module")
def trees():
    library = loaded("OrcaFilamentLibrary")
    return library, loaded("Prusa", library)


def alias(name):
    return name.split(" @", 1)[0]


def ours(name):
    """The catalog filament of one of Prusa's own profiles."""
    return {"Prusa Generic FLEX": "Generic TPU"}.get(alias(name), alias(name).replace("Prusa Generic", "Generic"))


def expected(orca, own):
    """A library profile's values with what it takes from Prusa's `own` profiles of a printer."""
    material = orca["filament_type"][0]
    plastics = (material, re.sub(r"\d", "", material.split("-")[0]))
    same = next((own[f"Generic {p}"] for p in plastics if f"Generic {p}" in own), None)
    if same is None:
        return orca
    same = values(same)
    taken = {key: same.get(key, absent) for key, absent in FROM_PRUSA.items() if same.get(key, absent)}
    return {**orca, **taken, LIMIT: min(orca[LIMIT], same[LIMIT], key=lambda v: float(v[0]))}


def test_every_filament_of_every_prusa_nozzle_holds_orcas_values_but_for_what_the_design_lists(trees):
    library, prusa = trees
    catalog = load_catalog()
    by_alias = {alias(name): flat for name, (flat, chosen) in library.items() if chosen}
    held = collections.defaultdict(dict)        # printer -> {catalog filament: its profile}
    profiles = {name: catalog.filament_profile(name) for name in catalog.filament_names()}
    for name, flat in profiles.items():
        for fit in catalog.fit_entries(name):
            held[fit["printer"]][alias(name)] = flat

    differs, wrong, compared = collections.Counter(), collections.Counter(), collections.Counter()
    for row in OTHER_PRINTERS:
        own = {}
        for name in sorted(prusa):              # "X @printer" after "X": the one named for the printer wins
            flat, chosen = prusa[name]
            if chosen and row["filaments_of"] in flat.get("compatible_printers", []) and not alias(name).endswith(" HF"):
                own[ours(name)] = flat
        assert set(held[row["name"]]) == set(by_alias) | set(own), row["name"]
        for filament, flat in held[row["name"]].items():
            whose = "own" if filament in own else "library"
            orca, catalogs = values(own.get(filament) or by_alias[filament]), values(flat)
            compared[whose] += 1
            wanted = expected(orca, own) if whose == "library" else orca
            for key in orca.keys() | catalogs.keys() | wanted.keys():
                if orca.get(key) != catalogs.get(key):
                    differs[whose, key] += 1
                if wanted.get(key) != catalogs.get(key) and key not in ON_EVERY_ONE:
                    wrong[whose, key, str(wanted.get(key)), str(catalogs.get(key))] += 1
            for part in ("", "_initial_layer"):
                assert catalogs[f"textured_plate_temp{part}"] == orca[f"hot_plate_temp{part}"], (row["name"], filament)
    print(dict(compared), *(f"{n} {whose} {key}" for (whose, key), n in sorted(differs.items())), sep="\n")
    assert not wrong, wrong.most_common(20)
