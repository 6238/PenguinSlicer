"""The seams of stage 1 of the build "before other Onshape groups" (unit 1A), which later units
fill: the stored table of settings kept in its format 1 for pages of before
(settings/table-format-1.json); `settings_table.validate_overrides` checking against an array of
entries it is given; the two route modules `create_app` registers (catalog_routes,
profile_routes); and a plate configuration's `nozzle_flow` and `filament_overrides`, accepted
by their form only."""
import json

import pytest

from penguin_slice import catalog_routes, profile_routes, settings_table, web
from penguin_slice.errors import error_report
from penguin_slice.jobs import SERVICE_MESSAGE, SERVICE_REMEDY
from penguin_slice.settings_table import OverrideError, validate_overrides
from test_service import base, plate_configuration, refused  # noqa: F401 - a fixture
from test_web import app_with, work  # noqa: F401 - a fixture

CATALOG = {"printer": "Bambu Lab H2S 0.4 nozzle", "filament": "Bambu PLA Basic @BBL H2S",
           "process": "0.20mm Standard @BBL H2S"}
FORMAT_1_PATH = settings_table.PKG / "settings" / "table-format-1.json"


class TestTheTableInFormat1:
    def test_it_parses_and_has_format_1_with_its_parts(self):
        table = json.loads(FORMAT_1_PATH.read_bytes())
        assert table["format"] == 1
        assert {"settings", "process_values", "catalog"} <= set(table)


class TestValidateOverridesAgainstEntries:
    ENTRIES = [{"name": "a_later_number", "kind": "number", "number_form": "integer", "label": "A later number",
                "section": "Others", "group": "Notes", "explanation": "", "per_variant": False, "min": 0, "max": 9}]

    def test_none_checks_against_the_tables_settings_as_today(self):
        assert validate_overrides({"wall_loops": "4"}, None) == {"wall_loops": "4"}
        assert validate_overrides(None) == {} and validate_overrides(None, self.ENTRIES) == {}
        with pytest.raises(OverrideError) as caught:
            validate_overrides({"a_later_number": "3"})
        assert caught.value.message == "The setting a_later_number cannot be changed here."

    def test_a_name_in_the_entries_given_is_accepted_and_checked_against_its_entry(self):
        assert validate_overrides({"a_later_number": "3"}, self.ENTRIES) == {"a_later_number": "3"}
        with pytest.raises(OverrideError) as caught:
            validate_overrides({"a_later_number": "10"}, self.ENTRIES)
        assert caught.value.message == "A later number (Others, Notes) must be at most 9, not 10."

    def test_a_name_only_in_the_table_is_refused_against_the_entries_given(self):
        with pytest.raises(OverrideError) as caught:
            validate_overrides({"wall_loops": "4"}, self.ENTRIES)
        assert (caught.value.error_code, caught.value.message) == (
            "slice.bad_overrides", "The setting wall_loops cannot be changed here.")


class TestTheRouteModules:
    def test_create_app_registers_both_and_only_the_catalogs_adds_the_table_route(self, work, monkeypatch):  # noqa: F811
        """GET /settings-table lives in catalog_routes, so 1B serves format 2 there without
        editing web.py; profile_routes adds the profiles' two routes (unit 1C)."""
        called = []
        for module in (catalog_routes, profile_routes):
            real = module.register
            monkeypatch.setattr(module, "register",
                                lambda app, log, real=real, name=module.__name__: called.append(name) or real(app, log))
        rules = {rule.rule for rule in app_with(work, upload_box=False)[0].application.url_map.iter_rules()}
        assert called == ["penguin_slice.catalog_routes", "penguin_slice.profile_routes"]
        assert "/settings-table" in rules
        monkeypatch.setattr(profile_routes, "register", lambda app, log: None)
        assert {rule.rule for rule in app_with(work, upload_box=False)[0].application.url_map.iter_rules()} == (
            rules - {"/profiles/check", "/filament-values"})
        monkeypatch.setattr(catalog_routes, "register", lambda app, log: None)
        assert {rule.rule for rule in app_with(work, upload_box=False)[0].application.url_map.iter_rules()} == (
            rules - {"/settings-table", "/profiles/check", "/filament-values",
                     "/catalog/entries", "/catalog/offered"})
        assert web.catalog_routes is catalog_routes and web.profile_routes is profile_routes


def assert_refused(data, base, problem):  # noqa: F811
    """The whole error report a caller sees for a plate configuration refused for `problem`: a
    failure of the service, the slice service's own sentence leading the detail."""
    sentence = f"This plate configuration could not be read: {problem}."
    assert error_report(refused(data, base)) == {
        "code": "slice.bad_plate_configuration", "message": SERVICE_MESSAGE, "where": {"stage": "checking"},
        "remedy": SERVICE_REMEDY, "retryable": False, "detail": f"{sentence}\n{problem}"}


class TestNozzleFlowAndFilamentOverridesByForm:
    def test_a_nozzle_flow_with_a_printer_is_accepted_and_high_flow_is_its_meaning_when_left_out(self, base):  # noqa: F811
        """Unit 1B gave the field its meaning (tests/test_print_config_flows.py): the printer
        profile is written for the flow; left out, a 0.4 mm nozzle's is High Flow."""
        plain = base.read(plate_configuration(**CATALOG))
        job = base.read(plate_configuration(**CATALOG, nozzle_flow="high_flow"))
        assert (job.profiles, job.overrides, job.printer) == (plain.profiles, plain.overrides, plain.printer)
        standard = base.read(plate_configuration(**CATALOG, nozzle_flow="standard"))
        assert standard.profiles.printer != plain.profiles.printer
        assert json.loads(standard.profiles.printer.read_text())["nozzle_volume_type"] == ["Standard"]

    @pytest.mark.parametrize("overrides", [{}, {"nozzle_temperature": "245", "filament_flow_ratio": "0.95"}])
    def test_filament_overrides_of_strings_are_accepted_and_change_nothing(self, base, overrides):  # noqa: F811
        plain = base.read(plate_configuration())
        job = base.read(plate_configuration(filament_overrides=overrides))
        assert (job.profiles, job.overrides) == (plain.profiles, plain.overrides)

    def test_a_plate_configuration_of_before_is_accepted_as_today(self, base):  # noqa: F811
        assert base.read(plate_configuration()).overrides == {}

    @pytest.mark.parametrize("flow, shown", [("High Flow", "'High Flow'"), ("", "''"), (None, "None"), (1, "1"),
                                             (["standard"], "['standard']")])
    def test_a_nozzle_flow_that_is_not_one_of_the_two_words_is_refused(self, base, flow, shown):  # noqa: F811
        assert_refused(plate_configuration(**CATALOG, nozzle_flow=flow), base,
                       f'its nozzle_flow is not "standard" or "high_flow" (got {shown})')

    def test_a_nozzle_flow_without_a_printer_is_refused(self, base):  # noqa: F811
        assert_refused(plate_configuration(nozzle_flow="standard"), base, "its nozzle_flow is given without a printer")

    @pytest.mark.parametrize("overrides, problem", [
        ("hot", "its filament_overrides are not an object (got 'hot')"),
        (["nozzle_temperature"], "its filament_overrides are not an object (got ['nozzle_temperature'])"),
        (None, "its filament_overrides are not an object (got None)"),
        ({"nozzle_temperature": 245}, "its filament_overrides give nozzle_temperature a value that is not text "
                                      "(got 245)"),
        ({"nozzle_temperature": None}, "its filament_overrides give nozzle_temperature a value that is not text "
                                       "(got None)"),
        ({7: "245"}, "its filament_overrides have a name that is not text (got 7)"),
        ({"a\nb": 245}, "its filament_overrides give 'a\\nb' a value that is not text (got 245)"),
    ])
    def test_filament_overrides_that_are_not_an_object_of_strings_are_refused(self, base, overrides,  # noqa: F811
                                                                              problem):
        assert_refused(plate_configuration(filament_overrides=overrides), base, problem)

    def test_a_nozzle_flow_nested_too_deeply_to_print_is_still_a_refusal(self, base):  # noqa: F811
        deep = []
        for _ in range(100_000):
            deep = [deep]
        assert_refused(plate_configuration(**CATALOG, nozzle_flow=deep), base,
                       'its nozzle_flow is not "standard" or "high_flow" (got a value nested too deeply)')

    def test_a_long_name_in_filament_overrides_gives_a_short_detail(self, base):  # noqa: F811
        report = error_report(refused(plate_configuration(filament_overrides={"n" * 300_000: 1}), base))
        assert report["code"] == "slice.bad_plate_configuration" and len(report["detail"]) < 600
