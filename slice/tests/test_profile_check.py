"""profile_check.py: the one check of a profile's changes, each refusal producing its code with
the setting, the value and the limit the page's sentence needs, the problems answer of
POST /profiles/check held to its contract example, and a plate's `filament_overrides` refused
at its first problem. The catalog is tests/profile_catalog.py's small one, which holds the A1
the contract's example names. No Orca run."""
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import profile_check
from penguin_slice.catalog import load_catalog
from penguin_slice.errors import error_report
from penguin_slice.profile_check import FilamentOverrideError, check_profiles, filament_problems, override_problems
from profile_catalog import A1, H2S_06, small_catalog

SLICE_HTTP = CONTRACTS / "examples" / "slice-http"


@pytest.fixture
def catalog(tmp_path):
    return small_catalog(tmp_path / "catalog")


def one(problems):
    assert len(problems) == 1, problems
    return problems[0]


class TestAFilamentChange:
    @pytest.mark.parametrize("name, why", [
        ("filament_start_gcode", "programmatic"), ("filament_type", "not offered"),
        ("nozzle_temprature", "not a filament setting of this Orca"), ("name", "not a filament setting of this Orca"),
        ("inherits", "not offered"), ("filament_settings_id", "not a filament setting of this Orca")])
    def test_a_name_outside_the_filament_settings_is_not_offered(self, name, why):
        problem = one(filament_problems({name: "1"}))
        assert (problem.code, problem.message) == (
            "slice.bad_filament_overrides", f"The filament setting {name} cannot be changed here.")
        assert problem.detail == f"filament_overrides: {name} is not in the table's filament_settings ({why})"

    def test_a_name_the_built_in_default_holds_only_with_its_value(self):
        assert filament_problems({"filament_vendor": "Polymaker", "filament_id": "PMPE20", "hole_coef_2": "-0.0042"}) == []
        for name, value in (("filament_vendor", "Acme"), ("filament_id", "GFG99"), ("hole_coef_2", "1")):
            problem = one(filament_problems({name: value}))
            assert problem.message == f"The filament setting {name} cannot be changed here."
            assert "its value is none a profile of the built-in default holds" in problem.detail

    def test_a_value_past_the_tables_bound_names_the_setting_by_its_full_label(self):
        problem = one(filament_problems({"nozzle_temperature": "2400"}))
        assert (problem.message, problem.setting, problem.value, problem.limit) == (
            "Nozzle temperature must be at most 350, not 2400.", "nozzle_temperature", "2400", "350")
        assert problem.detail == "filament_overrides: nozzle_temperature 2400 is above the table's max 350"

    def test_below_the_least_value(self):
        problem = one(filament_problems({"filament_diameter": "0.5"}))
        assert (problem.message, problem.limit) == ("Diameter must be at least 1, not 0.5.", "1")

    def test_at_an_exclusive_bound(self):
        problem = one(filament_problems({"filament_max_volumetric_speed": "0"}))
        assert (problem.message, problem.limit) == ("Max volumetric speed must be more than 0, not 0.", "0")
        assert "is not above the table's exclusive min 0" in problem.detail
        assert filament_problems({"filament_max_volumetric_speed": "0.01"}) == []

    @pytest.mark.parametrize("value, form", [("hot", "a whole number"), ("240.5", "a whole number"), ("", "a whole number")])
    def test_a_value_of_the_wrong_form(self, value, form):
        problem = one(filament_problems({"nozzle_temperature": value}))
        assert problem.message == f"Nozzle temperature must be {form}, not {value!r}."

    def test_a_choice_not_offered(self):
        problem = one(filament_problems({"filament_z_hop_types": "Spiral Lift?"}))
        assert problem.message == "Z-hop type cannot be 'Spiral Lift?'."

    def test_nil_only_where_allowed(self):
        assert filament_problems({"filament_wipe": "nil", "filament_ironing_flow": "nil"}) == []
        problem = one(filament_problems({"nozzle_temperature": "nil"}))
        assert problem.message == "Nozzle temperature needs a value of its own here."

    def test_a_value_that_is_not_text(self):
        problem = one(filament_problems({"nozzle_temperature": 240}))
        assert problem.message == "Nozzle temperature must be given as text, not 240."

    def test_a_profile_gives_a_per_variant_setting_one_value_for_each_flow(self):
        assert filament_problems({"nozzle_temperature": {"standard": "230", "high_flow": "245"},
                                  "filament_wipe": {"standard": "nil"}}, per_flow=True) == []
        problem = one(filament_problems({"nozzle_temperature": {"standard": "230", "high_flow": "2450"}},
                                        per_flow=True))
        assert problem.message == "Nozzle temperature must be at most 350, not 2450."
        assert problem.detail.startswith("filament_overrides (high_flow): ")

    def test_a_per_flow_object_on_a_plain_setting(self):
        problem = one(filament_problems({"fan_max_speed": {"standard": "50"}}, per_flow=True))
        assert problem.message == "Fan speed takes one value for every nozzle, not one for each kind of nozzle."

    @pytest.mark.parametrize("value", [{}, {"standard": "230", "hardened": "240"}])
    def test_a_per_flow_object_of_other_flows(self, value):
        problem = one(filament_problems({"nozzle_temperature": value}, per_flow=True))
        assert problem.message == ("Nozzle temperature must be given for the standard nozzle, the High Flow nozzle "
                                   "or both.")

    def test_a_profile_gives_a_per_variant_setting_by_flow_never_one_plain_value(self):
        # contracts/configuration.md, `filament_overrides` and rule 10: a plain string for a
        # per_variant setting is refused in a profile, which serves every nozzle flow.
        problem = one(filament_problems({"nozzle_temperature": "240"}, per_flow=True))
        assert problem.message == ("Nozzle temperature must be given for the standard nozzle, the High Flow nozzle "
                                   "or both.")
        assert problem.detail == ("filament_overrides: nozzle_temperature is one value, and a profile gives it "
                                  "for each nozzle flow")

    def test_a_plate_never_gives_one_value_for_each_flow(self):
        problem = one(filament_problems({"nozzle_temperature": {"standard": "230"}}))
        assert problem.message.startswith("Nozzle temperature must be given as text, not {")

    def test_a_value_equal_to_the_catalog_filaments_is_kept_as_typed(self):
        assert filament_problems({"nozzle_temperature": "255", "fan_max_speed": "90"}) == []


class TestAPlatesFilamentChanges:
    def test_accepted_as_sent(self):
        assert profile_check.plate_filament_overrides({"nozzle_temperature": "240"}) == {"nozzle_temperature": "240"}
        assert profile_check.plate_filament_overrides(None) == {}

    def test_refused_at_the_first_problem_with_every_one_in_the_detail(self):
        with pytest.raises(FilamentOverrideError) as caught:
            profile_check.plate_filament_overrides({"filament_start_gcode": "G28", "nozzle_temperature": "999"})
        report = error_report(caught.value)
        assert report == {
            "code": "slice.bad_filament_overrides", "message": "The filament setting filament_start_gcode cannot be "
                                                               "changed here.",
            "where": {"stage": "checking"},
            "remedy": "Change that setting to a value it takes, or back to the profile's, and slice again.",
            "action": "choose_profiles", "retryable": False,
            "detail": "filament_overrides: filament_start_gcode is not in the table's filament_settings (programmatic); "
                      "filament_overrides: nozzle_temperature 999 is above the table's max 350"}

    def test_the_contracts_example_of_a_setting_not_offered(self):
        example = json.loads((SLICE_HTTP / "bad-filament-overrides.json").read_text())
        with pytest.raises(FilamentOverrideError) as caught:
            profile_check.plate_filament_overrides({"filament_start_gcode": "G28"})
        assert error_report(caught.value) == example

    def test_not_an_object(self):
        with pytest.raises(FilamentOverrideError) as caught:
            profile_check.plate_filament_overrides(["nozzle_temperature"])
        assert caught.value.message == "The filament settings could not be read."


class TestAProfilesOverrides:
    def test_a_setting_that_follows_the_nozzle_is_refused_in_a_profile(self):
        problem = one(override_problems({"layer_height": "0.2"}))
        assert (problem.code, problem.setting) == ("slice.bad_overrides", "layer_height")
        assert problem.message == "A profile cannot change Layer height (Quality, Layer height), which follows the nozzle."
        assert one(override_problems({"outer_wall_line_width": "0.42"})).setting == "outer_wall_line_width"

    def test_a_value_out_of_the_tables_bounds_keeps_its_sentence_and_gains_its_limit(self):
        problem = one(override_problems({"wall_loops": "1001"}))
        assert (problem.code, problem.message, problem.limit) == (
            "slice.bad_overrides", "Wall loops (Strength, Walls) must be at most 1000, not 1001.", "1000")
        assert problem.detail == "overrides: override 'wall_loops' is 1001, above max 1000"

    def test_the_built_in_defaults_changes_pass(self):
        default = json.loads((CONTRACTS / "examples" / "configuration-default-2.json").read_text())
        for filament in default["filaments"]:
            for profile in filament["profiles"]:
                assert override_problems(profile["overrides"]) == [], profile["id"]
                assert filament_problems(profile["filament_overrides"], per_flow=True) == [], profile["id"]


def request(printers=(), **profile):
    return {"printers": [{"printer": p, "nozzle_flow": f} for p, f in printers],
            "profiles": [{"path": "filaments[0].profiles[2]", "alias": "Generic PETG", **profile}]}


class TestTheCheckOfProfiles:
    def test_the_contracts_example_for_the_settings_step(self, catalog):
        """profiles-check-request.json and profiles-check.json: a value past the table's bound,
        whatever the printer, and one past the A1's acceleration, each report with its stage."""
        body = json.loads((SLICE_HTTP / "profiles-check-request.json").read_text())
        example = json.loads((SLICE_HTTP / "profiles-check.json").read_text())
        assert {"problems": check_profiles(body, catalog)} == example

    def test_a_plain_value_of_a_per_flow_setting_is_refused_at_a_save_and_read_as_the_flows_with_one(
            self, catalog):
        body = request(filament_overrides={"nozzle_temperature": "240"})
        problem = one(check_profiles(body, catalog))
        assert (problem["setting"], problem["value"], problem["report"]["code"], problem["report"]["message"]) == (
            "nozzle_temperature", "240", "slice.bad_filament_overrides",
            "Nozzle temperature must be given for the standard nozzle, the High Flow nozzle or both.")
        # The Settings step names the printer type and nozzle: one value is that flow's.
        body["printers"] = [{"printer": H2S_06, "nozzle_flow": "high_flow"}]
        assert check_profiles(body, catalog) == []

    def test_at_a_save_no_printers_limit(self, catalog):
        assert check_profiles(request(overrides={"default_acceleration": "15000"}), catalog) == []

    def test_a_value_past_a_limit_on_one_printer_type_only(self, catalog):
        answer = check_profiles(request([(A1, "standard"), (H2S_06, "high_flow")],
                                        overrides={"default_acceleration": "15000"}), catalog)
        assert [(p["printer"], p["nozzle_flow"], p["setting"], p["value"], p["limit"]) for p in answer] == [
            (A1, "standard", "default_acceleration", "15000", "12000")]

    def test_a_layer_height_past_the_printers_greatest(self, catalog):
        # A plate's change on top of the profile: the Settings step sends both together.
        answer = check_profiles(request([(A1, "standard")], overrides={"layer_height": "0.3"}), catalog)
        assert [(p["report"]["code"], p["setting"], p["limit"]) for p in answer] == [
            ("slice.bad_overrides", "layer_height", None),            # follows the nozzle: not a profile's
            ("slice.setting_past_printer_limit", "layer_height", "0.28")]

    def test_the_prusas_own_limits_as_the_built_catalog_holds_them(self):
        answer = check_profiles(request([("Prusa MK3S+ 0.4 nozzle", "standard")],
                                        overrides={"default_acceleration": "2500", "layer_height": "0.35"}), load_catalog())
        assert [(p["setting"], p["value"], p["limit"]) for p in answer
                if p["report"]["code"] == "slice.setting_past_printer_limit"] == [
            ("default_acceleration", "2500", "2000"), ("layer_height", "0.35", "0.3")]

    def test_a_percentage_is_not_held_to_a_limit(self, catalog):
        assert check_profiles(request([(A1, "standard")], overrides={"sparse_infill_acceleration": "150%"}),
                              catalog) == []

    def test_an_alias_that_does_not_fit_is_skipped_not_refused(self, catalog):
        body = request([(A1, "standard")], overrides={"default_acceleration": "15000"})
        body["profiles"][0]["alias"] = "Generic PLA"          # the H2S's only
        assert check_profiles(body, catalog) == []

    def test_a_lost_catalog_filament(self, catalog):
        body = request()
        body["profiles"][0]["alias"] = "Northwind PETG"
        problem = one(check_profiles(body, catalog))
        assert (problem["report"]["code"], problem["report"]["message"], problem["printer"]) == (
            "slice.profiles_not_offered", "PenguinSlicer no longer has the filament Northwind PETG.", None)

    def test_an_unknown_printer_type_or_a_flow_it_lacks(self, catalog):
        answer = check_profiles(request([("Bambu Lab Q9 0.4 nozzle", "standard"), (A1, "high_flow")]), catalog)
        assert [(p["report"]["code"], p["report"]["message"]) for p in answer] == [
            ("slice.unknown_printer", "The printer Bambu Lab Q9 0.4 nozzle is not one the slicer knows."),
            ("slice.unknown_printer", "The printer Bambu Lab A1 0.4 nozzle is not one the slicer knows.")]

    def test_at_most_fifty_problems(self, catalog):
        body = request(filament_overrides={f"bad_{i}": "1" for i in range(80)})
        assert len(check_profiles(body, catalog)) == profile_check.MAX_PROBLEMS == 50


class TestTheFormOfABody:
    @pytest.mark.parametrize("body, problem", [
        ([], "the body is not a JSON object"),
        ({"printers": [], "profiles": [], "extra": 1}, "the body has fields it does not take: ['extra']"),
        ({"printers": [], "profiles": {}}, "printers and profiles must each be a list"),
        ({"printers": [{"printer": "x"}], "profiles": []},
         "printers[0] is not an object of printer and nozzle_flow, each a text"),
        ({"printers": [{"printer": "x", "nozzle_flow": "turbo"}], "profiles": []},
         "printers[0]'s nozzle_flow is not standard or high_flow"),
        ({"printers": [], "profiles": [{"path": "p"}]},
         "profiles[0] is not an object of path, alias, overrides and filament_overrides"),
        ({"printers": [], "profiles": [{"path": 1, "alias": "a"}]}, "profiles[0]'s path and alias must each be a text"),
        ({"printers": [], "profiles": [{"path": "p", "alias": "a", "overrides": []}]},
         "profiles[0]'s overrides is not an object"),
    ])
    def test_each_form_refused(self, body, problem):
        assert profile_check.body_problem(body) == problem

    def test_the_contracts_example_is_of_the_form(self):
        assert profile_check.body_problem(json.loads((SLICE_HTTP / "profiles-check-request.json").read_text())) is None
