"""Every profile of the built-in default meets the one check of a profile's changes
(profile_check.check_profiles) on every printer type and nozzle of the real catalog that its
catalog filament fits: its `overrides`, its `filament_overrides` (one value for each flow) and
the printer limits of each such printer profile. A stage 2 page lets a user choose any of them,
so a built-in default that failed its own check on one would be refused there (the plan before
other Onshape groups, unit 1J)."""
import json

import pytest

from helpers import CONTRACTS
from penguin_slice.catalog import load_catalog
from penguin_slice.profile_check import check_profiles

DEFAULT_2 = json.loads((CONTRACTS / "examples" / "to-be-built" / "configuration-default-2.json").read_text())
PROFILES = [(filament, profile) for filament in DEFAULT_2["filaments"] for profile in filament["profiles"]]


def fitted_pairs(catalog, alias):
    """Every (printer profile, flow) of the catalog that a filament profile of `alias` fits."""
    data = catalog.alias(alias)
    return sorted({(fit["printer"], fit["nozzle_flow"]) for profile in data["profiles"].values()
                   for fit in profile["fits"]})


@pytest.mark.parametrize("filament, profile", PROFILES, ids=[f"{f['name']}-{p['name']}" for f, p in PROFILES])
def test_each_built_in_default_profile_meets_the_check_wherever_its_filament_fits(filament, profile):
    catalog = load_catalog()
    pairs = fitted_pairs(catalog, filament["catalog_filament"])
    assert ("Bambu Lab H2S 0.6 nozzle", "high_flow") in pairs and len(pairs) > 1
    body = {"printers": [{"printer": printer, "nozzle_flow": flow} for printer, flow in pairs],
            "profiles": [{"path": f"filaments.{filament['id']}.profiles.{profile['id']}",
                          "alias": filament["catalog_filament"], "overrides": profile["overrides"],
                          "filament_overrides": profile["filament_overrides"]}]}
    problems = check_profiles(body, catalog)
    assert [(p["printer"], p["nozzle_flow"], p["setting"], p["report"]["message"]) for p in problems] == []
