"""default_profile_values.json, the slice service's own copy of the built-in default's values for
filament settings the page does not offer, held equal to the contract's example of the built-in
default (decision 24 of the plan before other Onshape groups): no component reads another's
files. And G-Flex PETG's entry holds every value its own filament profile's file replaces. No
Orca run."""
import json

from helpers import CONTRACTS
from penguin_slice import profile_check, settings_table
from penguin_slice.print_config import PKG

DEFAULT_2 = CONTRACTS / "examples" / "to-be-built" / "configuration-default-2.json"
G_FLEX_OWN = PKG / "profiles" / "own" / "filament" / "Polymaker_G-Flex_PETG__BBL_H2S.json"


def _values(value):
    return list(value.values()) if isinstance(value, dict) else [value]


def test_the_copy_equals_the_built_in_defaults_values_outside_the_filament_settings():
    default = json.loads(DEFAULT_2.read_text())
    offered = {e["name"] for e in settings_table.load().data["filament_settings"]}
    expected = {}
    for filament in default["filaments"]:
        for profile in filament["profiles"]:
            for name, value in profile.get("filament_overrides", {}).items():
                if name not in offered:
                    expected.setdefault(name, set()).update(_values(value))
    copy = json.loads(profile_check.DEFAULT_VALUES_PATH.read_text())
    assert {name: set(values) for name, values in copy["values"].items()} == expected
    assert copy["default_version"] == default["default_version"]
    assert {name: set(values) for name, values in profile_check.held_values().items()} == expected


def test_g_flex_petgs_entry_holds_every_value_its_own_profile_replaces():
    """The built-in default's G-Flex PETG Standard against the own filament profile's file:
    all 29, a value kept for each variant as {standard, high_flow} from the file's two."""
    default = json.loads(DEFAULT_2.read_text())
    entry = next(f for f in default["filaments"] if f["id"] == "dgflex")["profiles"][0]["filament_overrides"]
    own = json.loads(G_FLEX_OWN.read_text())["settings"]
    as_entry = {name: ({"standard": v[0], "high_flow": v[1]} if isinstance(v, list) and len(v) == 2
                       else v[0] if isinstance(v, list) else v) for name, v in own.items()}
    assert entry == as_entry and len(entry) == 29 and entry["filament_id"] == "PMPE20"
