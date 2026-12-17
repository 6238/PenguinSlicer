"""The checked-in table's filament settings and the settings that follow the nozzle, as the
profiles design fixes them, and the shared values at their bounds (settings-at-bounds.json's
`filament_tries`) accepted by the slice service's check of a plate's filament changes exactly
when the contract's rule takes them: the wizard's suite holds its reading of what a user types
to the same tries. No Orca run."""
import importlib.util
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import profile_check, settings_table

_SPEC = importlib.util.spec_from_file_location("make_settings_bounds",
                                               CONTRACTS / "scripts" / "make_settings_bounds.py")
bounds = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(bounds)

TABLE = settings_table.load().data
FILAMENT = {e["name"]: e for e in TABLE["filament_settings"]}
SHARED = json.loads((CONTRACTS / "examples" / "settings-at-bounds.json").read_text(encoding="utf-8"))
PLATES = ["cool_plate_temp", "textured_cool_plate_temp", "eng_plate_temp", "hot_plate_temp", "textured_plate_temp",
          "supertack_plate_temp"]


class TestTheFilamentSettings:
    def test_the_programmatic_and_the_text_settings_are_not_offered(self):
        assert not set(FILAMENT) & {
            "filament_start_gcode", "filament_end_gcode", "filament_change_extrusion_role_gcode", "filament_type",
            "compatible_printers", "compatible_printers_condition", "compatible_prints", "compatible_prints_condition",
            "inherits", "filament_extruder_variant", "filament_notes", "filament_vendor", "default_filament_colour",
            "volumetric_speed_coefficients", "adaptive_pressure_advance_model", "filament_ramming_parameters",
            "nozzle_temperature_range_low", "nozzle_temperature_range_high", "filament_flush_temp",
            "filament_flush_volumetric_speed", "filament_id", "filament_settings_id"}
        assert {e["kind"] for e in FILAMENT.values()} <= {"number", "choice"}

    def test_the_bounds_penguinslicer_adds(self):
        for name in ("nozzle_temperature", "nozzle_temperature_initial_layer", "idle_temperature",
                     "filament_tower_interface_print_temp"):
            assert FILAMENT[name]["max"] == 350, name
        for name in PLATES + [p + "_initial_layer" for p in PLATES]:
            assert FILAMENT[name]["max"] == 120, name
        assert FILAMENT["chamber_temperature"]["max"] == FILAMENT["chamber_minimal_temperature"]["max"] == 70
        assert (FILAMENT["filament_diameter"]["min"], FILAMENT["filament_diameter"].get("min_exclusive")) == (1, None)
        for name in ("filament_max_volumetric_speed", "filament_flow_ratio"):
            assert (FILAMENT[name]["min"], FILAMENT[name]["min_exclusive"]) == (0, True), name

    def test_per_variant_and_nil(self):
        for name in ("nozzle_temperature", "filament_flow_ratio", "filament_retraction_length", "filament_wipe"):
            assert FILAMENT[name]["per_variant"] is True, name
        assert (FILAMENT["filament_wipe"]["nil_allowed"], FILAMENT["filament_wipe"]["nil_label"]) == (True, "printer")
        assert FILAMENT["filament_ironing_flow"]["nil_label"] == "process"
        assert all(e.get("nil_allowed") is None for e in FILAMENT.values() if e["section"] != "Setting Overrides")

    def test_the_settings_that_follow_the_nozzle(self):
        follows = {e["name"] for e in TABLE["settings"] if e.get("follows_nozzle")}
        assert "layer_height" in follows and {n for n in settings_table.load().entries if n.endswith("line_width")} <= follows
        default = json.loads((CONTRACTS / "examples" / "to-be-built" / "configuration-default-2.json").read_text())
        assert not follows & {name for f in default["filaments"] for p in f["profiles"] for name in p["overrides"]}


class TestTheSharedValuesOfTheFilamentSettings:
    def test_made_from_the_table_this_service_supplies(self):
        assert bounds.OUT.read_text(encoding="utf-8") == bounds.expected_text()
        assert [s["name"] for s in SHARED["filament_settings"]] == list(FILAMENT)
        assert {t["name"] for t in SHARED["filament_tries"]} == set(FILAMENT)

    def test_every_try_is_accepted_exactly_when_the_contracts_rule_takes_it(self):
        disagree = [t for t in SHARED["filament_tries"]
                    if (not profile_check.filament_problems({t["name"]: t["value"] if t["value"] is not None
                                                             else t["text"]})) != (t["value"] is not None)]
        assert disagree == [], disagree[:10]

    @pytest.mark.parametrize("name, text, taken", [("filament_wipe", "nil", "nil"), ("filament_wipe", "NIL", None),
                                                   ("filament_max_volumetric_speed", "0", None),
                                                   ("filament_diameter", "1", "1"), ("filament_diameter", "0", None)])
    def test_the_tries_of_nil_and_of_an_exclusive_bound(self, name, text, taken):
        assert {"name": name, "text": text, "value": taken} in SHARED["filament_tries"]
