"""The configurations of contracts/examples/ against the slice service's own checks: every
profile they offer names Orca profiles the pinned catalog holds, fitting its printer, and
overrides the slice service accepts; and every profile of the built-in default slices with
supports on, placed automatically (the owner's condition of Sat 2026-12-05).

The front server checks a configuration's form and the wizard reads it; neither checks the
Orca names or the overrides, which are the slice service's business
(contracts/configuration.md, "When a document is invalid"), so a mistake in the built-in
default would otherwise be found only by a user's refused slice.
"""
import json

import pytest

from helpers import CONTRACTS
from penguin_slice.print_config import choose_profiles, supports_on
from penguin_slice.settings_table import validate_overrides

EXAMPLES = CONTRACTS / "examples"
CONFIGURATIONS = ("configuration-default.json", "configuration-hand-written.json",
                  "wizard-front/configuration-write-request.json")
DEFAULT = json.loads((EXAMPLES / "configuration-default.json").read_text())
AUTOMATIC_SUPPORT_TYPES = {"tree(auto)", "normal(auto)"}
# Supports standing only on the plate, or only under critical regions, leave most overhangs
# bare: the owner asked for supports, so neither may be turned on.
LIMITING = ("support_on_build_plate_only", "support_critical_regions_only")


def profiles(configuration):
    return [(f["name"], p) for f in configuration["filaments"] for p in f["profiles"]]


def configuration_of(name):
    data = json.loads((EXAMPLES / name).read_text())
    return data.get("configuration", data)          # the write request carries it under `configuration`


def supports_problems(configuration):
    """Each profile of `configuration` that would not slice with automatic supports
    everywhere they are needed, as "<filament> · <profile>: <why>"."""
    problems = []
    for filament, profile in profiles(configuration):
        where = f"{filament} · {profile['name']}"
        overrides = profile.get("overrides", {})
        chosen = choose_profiles(profile["printer"], profile["filament"], profile["process"])
        process = json.loads(chosen.process.read_text())
        if not supports_on(chosen, overrides):
            problems.append(f"{where}: supports off")
        # A manual type lays supports only where a user painted them, which nobody can here.
        if overrides.get("support_type", process["support_type"]) not in AUTOMATIC_SUPPORT_TYPES:
            problems.append(f"{where}: supports not placed automatically")
        problems += [f"{where}: {name}" for name in LIMITING if overrides.get(name, process.get(name, "0")) != "0"]
    return problems


@pytest.mark.parametrize("name", CONFIGURATIONS)
def test_every_profile_names_catalog_profiles_and_overrides_the_slice_service_accepts(name):
    configuration = configuration_of(name)
    assert profiles(configuration)
    for filament, profile in profiles(configuration):
        where = f"{name}: {filament} · {profile['name']}"
        assert profile["printer"] == configuration["printer"], where
        choose_profiles(profile["printer"], profile["filament"], profile["process"])
        assert validate_overrides(profile.get("overrides")) == profile.get("overrides", {}), where


def test_every_profile_of_the_built_in_default_slices_with_automatic_supports():
    assert supports_problems(DEFAULT) == []


@pytest.mark.parametrize("change", [{"enable_support": "0"}, {"support_type": "tree(manual)"},
                                    {"support_type": "normal(manual)"}, {"support_on_build_plate_only": "1"},
                                    {"support_critical_regions_only": "1"}])
def test_a_profile_that_takes_supports_away_is_found(change):
    for position in (0, -1):
        broken = json.loads(json.dumps(DEFAULT))
        profile = broken["filaments"][0]["profiles"][position]
        profile.setdefault("overrides", {}).update(change)
        assert supports_problems(broken) == [f"PETG · {profile['name']}: " + {
            "enable_support": "supports off", "support_type": "supports not placed automatically"}.get(
            next(iter(change)), next(iter(change)))]
