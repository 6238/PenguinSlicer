"""scripts/make_settings_table.py's filament settings, the settings that follow the nozzle and
each entry's default, on the small stand-in for Orca's source (tests/fixtures/orca_source/):
the filament settings with their pages, `per_variant` from Orca's variant set, `nil_allowed` and
`nil_label` from the nullable type and the overrides page's group, the bounds PenguinSlicer
adds, and every refusal (a setting classified nowhere, a text setting offered, a setting on no
page, a name in both lists, an added bound looser than Orca's)."""
import json

import pytest

from helpers import FIXTURES
from make_settings_table import (TableError, build_table, read_filament_options, read_filament_pages,
                                 read_filament_variant_options, read_override_keys)

SOURCE = FIXTURES / "orca_source"
CATALOG = FIXTURES / "settings_catalog"
CLASSIFICATION = SOURCE / "classification.json"


def table(source=SOURCE, catalog=CATALOG, classification=CLASSIFICATION, **kw):
    return build_table(source, catalog, classification, **kw)


def filament(name, built=None):
    built = built or table()
    found = [e for e in built["filament_settings"] if e["name"] == name]
    assert len(found) == 1, name
    return found[0]


def edited(tmp_path, change):
    data = json.loads(CLASSIFICATION.read_text())
    change(data)
    path = tmp_path / "classification.json"
    path.write_text(json.dumps(data))
    return path


class TestReadingTheFilamentSource:
    def test_the_filament_options_in_orcas_order_without_the_commented(self):
        text = (SOURCE / "src/libslic3r/Preset.cpp").read_text()
        assert read_filament_options(text) == [
            "bed_temperature", "filament_type", "filament_diameter", "flow_ratio", "nozzle_temp", "fan_on",
            "fan_threshold", "fil_start_gcode", "filament_retraction_length", "filament_wipe",
            "filament_ironing_flow", "flush_temp", "nozzle_temp_range_low"]

    def test_the_filament_options_kept_for_each_variant(self):
        text = (SOURCE / "src/libslic3r/PrintConfig.cpp").read_text()
        assert read_filament_variant_options(text) == {"flow_ratio", "filament_retraction_length", "filament_wipe"}

    def test_the_overrides_of_the_printers_settings_made_in_a_loop(self):
        text = (SOURCE / "src/libslic3r/PrintConfig.cpp").read_text()
        assert read_override_keys(text) == ["filament_retraction_length", "filament_wipe"]

    def test_the_filament_pages_with_the_overrides_page_where_build_adds_it(self):
        text = (SOURCE / "src/slic3r/GUI/Tab.cpp").read_text()
        assert read_filament_pages(text) == [
            ("Filament", "Basic information", "filament_type"),
            ("Filament", "Basic information", "filament_diameter"),
            ("Filament", "Basic information", "nozzle_temp_range_low"),
            ("Filament", "Flow ratio", "flow_ratio"),
            ("Filament", "Temperature", "bed_temperature"),
            ("Filament", "Temperature", "nozzle_temp"),
            ("Cooling", "Part cooling fan", "fan_on"),
            ("Cooling", "Part cooling fan", "fan_threshold"),
            ("Setting Overrides", "Retraction", "filament_retraction_length"),
            ("Setting Overrides", "Retraction", "filament_wipe"),
            ("Setting Overrides", "Ironing", "filament_ironing_flow"),
            ("Advanced", "Filament start G-code", "fil_start_gcode")]

    def test_a_tab_without_the_filament_pages_is_refused(self):
        with pytest.raises(TableError, match=r"TabFilament::build"):
            read_filament_pages("void TabPrint::build()\n{\n}\n")


class TestTheFilamentSettings:
    def test_only_the_parameters_in_orcas_page_order(self):
        assert [e["name"] for e in table()["filament_settings"]] == [
            "filament_diameter", "flow_ratio", "nozzle_temp", "fan_on", "fan_threshold",
            "filament_retraction_length", "filament_wipe", "filament_ironing_flow"]

    def test_a_list_takes_its_elements_kind_and_an_exclusive_bound_added(self):
        assert filament("filament_diameter") == {
            "name": "filament_diameter", "kind": "number", "label": "Diameter", "section": "Filament",
            "group": "Basic information", "explanation": "Filament diameter is used to calculate extrusion.",
            "unit": "mm", "per_variant": False, "number_form": "decimal", "min": 0, "min_exclusive": True,
            "default": "1.75"}

    def test_a_greatest_value_added_below_orcas_and_the_full_label_kept(self):
        entry = filament("nozzle_temp")
        assert (entry["max"], entry["min"], entry["number_form"]) == (350, 0, "integer")
        assert (entry["label"], entry["full_label"], entry["unit"], entry["default"]) == (
            "Other layers", "Nozzle temperature", "℃", "200")
        assert "full_label" not in filament("filament_diameter")

    def test_per_variant_from_orcas_variant_set(self):
        assert filament("flow_ratio")["per_variant"] is True
        assert filament("nozzle_temp")["per_variant"] is False

    def test_a_nullable_setting_off_the_overrides_page_takes_no_nil(self):
        entry = filament("flow_ratio")
        assert "nil_allowed" not in entry and "nil_label" not in entry and entry["default"] == "1"

    def test_a_choice_of_on_and_off_and_a_choice_of_orcas_enum(self):
        assert filament("fan_on")["choices"] == [{"value": "0", "label": "Off"}, {"value": "1", "label": "On"}]
        assert filament("fan_on")["default"] == "0"
        threshold = filament("fan_threshold")
        assert threshold["choices"] == [{"value": "0%", "label": "0%"}, {"value": "50%", "label": "50%"},
                                        {"value": "bridge", "label": "Bridge"}]
        assert threshold["default"] == "50%" and threshold["kind"] == "choice"

    def test_an_override_of_the_printers_retraction_takes_the_printers_definition(self):
        assert filament("filament_retraction_length") == {
            "name": "filament_retraction_length", "kind": "number", "label": "Length",
            "full_label": "Retraction length", "section": "Setting Overrides", "group": "Retraction",
            "explanation": "How far the filament is pulled back.", "unit": "mm", "per_variant": True,
            "nil_allowed": True, "nil_label": "printer", "number_form": "decimal", "min": 0, "default": "0.8"}
        wipe = filament("filament_wipe")
        assert (wipe["kind"], wipe["nil_label"], wipe["per_variant"], wipe["default"]) == ("choice", "printer", True, "0")

    def test_an_ironing_override_leaves_nil_to_the_print_settings(self):
        entry = filament("filament_ironing_flow")
        assert (entry["nil_allowed"], entry["nil_label"], entry["number_form"], entry["default"]) == (
            True, "process", "percent", "nil")

    def test_nothing_programmatic_or_not_offered(self):
        names = {e["name"] for e in table()["filament_settings"]}
        assert not names & {"fil_start_gcode", "filament_type", "bed_temperature", "flush_temp",
                            "nozzle_temp_range_low"}


class TestTheProcessSettingsGainTheirDefaultAndFollowsNozzle:
    def test_the_settings_that_follow_the_nozzle(self):
        settings = {e["name"]: e for e in table()["settings"]}
        assert settings["layer_height"]["follows_nozzle"] is True
        assert settings["first_line_width"]["follows_nozzle"] is True
        assert "follows_nozzle" not in settings["wall_loops"]

    def test_every_entry_carries_orcas_default(self):
        settings = {e["name"]: e["default"] for e in table()["settings"]}
        assert settings == {"layer_height": "0.2", "first_line_width": "0", "wall_loops": "2",
                            "wall_order": "inner_outer", "infill_pattern": "grid", "infill_density": "15%",
                            "template_text": "", "solid_pattern": "lines", "outer_speed": "60",
                            "variant_speed": "30", "support_on": "0"}


class TestTheStoredFormat2:
    def test_without_the_parts_of_format_1_no_catalog_is_read(self, tmp_path):
        built = table(catalog=tmp_path / "no-catalog", format_1_parts=False)
        assert list(built) == ["format", "orca_version", "settings", "filament_settings"]
        assert (built["format"], built["orca_version"]) == (2, "9.9.9")
        template = next(e for e in built["settings"] if e["name"] == "template_text")
        assert template["max_length"] == 1          # the default's length, never less than one

    def test_with_them_the_table_is_format_1_with_the_filament_settings_added(self):
        built = table()
        assert list(built) == ["format", "orca_version", "settings", "filament_settings", "process_values",
                               "catalog"]
        assert built["format"] == 1


class TestTheFilamentRefusals:
    def test_a_filament_setting_classified_nowhere_fails_naming_it(self, tmp_path):
        path = edited(tmp_path, lambda d: d["filament"]["parameters"].remove("fan_on"))
        with pytest.raises(TableError, match=r"filament settings of this Orca classified nowhere.*fan_on"):
            table(classification=path)

    def test_a_classified_filament_setting_orca_does_not_have_fails(self, tmp_path):
        path = edited(tmp_path, lambda d: d["filament"]["not_offered"].update(old_setting="gone"))
        with pytest.raises(TableError, match=r"not a filament setting of this Orca.*old_setting"):
            table(classification=path)

    def test_a_filament_setting_classified_twice_fails(self, tmp_path):
        path = edited(tmp_path, lambda d: d["filament"]["not_offered"].update(fan_on="twice"))
        with pytest.raises(TableError, match=r"classified more than once.*fan_on"):
            table(classification=path)

    def test_a_text_filament_setting_offered_fails_whatever_its_page(self, tmp_path):
        def change(d):
            d["filament"]["not_offered"].pop("filament_type")
            d["filament"]["parameters"].append("filament_type")
        with pytest.raises(TableError, match=r"filament_type: Orca holds it as text \(coStrings\)"):
            table(classification=edited(tmp_path, change))

    def test_a_filament_parameter_on_no_page_fails(self, tmp_path):
        def change(d):
            d["filament"]["not_offered"].pop("flush_temp")
            d["filament"]["parameters"].append("flush_temp")
        with pytest.raises(TableError, match=r"flush_temp: on no page of Orca's filament settings"):
            table(classification=edited(tmp_path, change))

    def test_a_filament_parameter_with_an_unreadable_definition_fails(self, tmp_path):
        def change(d):
            d["filament"]["not_offered"].pop("bed_temperature")
            d["filament"]["parameters"].append("bed_temperature")
        with pytest.raises(TableError, match=r"bed_temperature: cannot read its max"):
            table(classification=edited(tmp_path, change))

    def test_a_name_in_both_lists_fails(self, tmp_path, monkeypatch):
        import make_settings_table
        real = make_settings_table.read_filament_options
        monkeypatch.setattr(make_settings_table, "read_filament_options", lambda text: real(text) + ["wall_loops"])
        path = edited(tmp_path, lambda d: d["filament"]["not_offered"].update(wall_loops="a process setting"))
        with pytest.raises(TableError, match=r"both a process and a filament setting.*wall_loops"):
            table(classification=path)

    def test_an_added_bound_looser_than_orcas_fails(self, tmp_path):
        path = edited(tmp_path, lambda d: d["filament"]["bounds"].update(flow_ratio={"max": 3, "reason": "x"}))
        with pytest.raises(TableError, match=r"flow_ratio: the added max 3 is looser than Orca's 2"):
            table(classification=path)

    def test_an_added_bound_needs_its_reason_and_a_parameter(self, tmp_path):
        path = edited(tmp_path, lambda d: d["filament"]["bounds"].update(fan_on={"max": 1}))
        with pytest.raises(TableError, match=r"fan_on: an added bound needs a reason"):
            table(classification=path)
        path = edited(tmp_path, lambda d: d["filament"]["bounds"].update(flush_temp={"max": 1, "reason": "x"}))
        with pytest.raises(TableError, match=r"flush_temp: a bound is added only to a filament parameter"):
            table(classification=path)

    def test_follows_nozzle_names_only_process_parameters_with_reasons(self, tmp_path):
        path = edited(tmp_path, lambda d: d["follows_nozzle"].update(ironing_inset="x"))
        with pytest.raises(TableError, match=r"ironing_inset: follows_nozzle names only process parameters"):
            table(classification=path)
        path = edited(tmp_path, lambda d: d["follows_nozzle"].update(wall_loops=""))
        with pytest.raises(TableError, match=r"wall_loops: no reason given for follows_nozzle"):
            table(classification=path)

    def test_a_choice_whose_default_is_none_of_its_values_fails(self, tmp_path):
        import shutil
        source = tmp_path / "source"
        shutil.copytree(SOURCE, source)
        config = source / "src/libslic3r/PrintConfig.cpp"
        config.write_text(config.read_text().replace("(int)Fan_threshold_half", "(int)ptGrid"))
        with pytest.raises(TableError, match=r"fan_threshold: its default 'grid' is none of its choices"):
            table(source=source)

    def test_a_default_named_by_a_constant_of_a_header_is_left_out(self):
        from make_settings_table import Definition, _default_if_read
        assert _default_if_read(Definition("layer_height", "coFloat",
                                           default="new ConfigOptionFloat(INITIAL_LAYER_HEIGHT)"), {}) is None
        with pytest.raises(TableError, match=r"x: cannot read its default"):
            _default_if_read(Definition("x", "coFloat", default="new ConfigOptionFloat(bed_limit())"), {})

    def test_a_nullable_setting_on_an_overrides_group_of_unknown_meaning_fails(self, tmp_path):
        source = tmp_path / "source"
        import shutil
        shutil.copytree(SOURCE, source)
        tab = source / "src/slic3r/GUI/Tab.cpp"
        tab.write_text(tab.read_text().replace('new_optgroup(L("Ironing")', 'new_optgroup(L("Smoothing")'))
        with pytest.raises(TableError, match=r"filament_ironing_flow: nil on the group Smoothing"):
            table(source=source)
