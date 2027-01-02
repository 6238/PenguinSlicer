"""The table of settings in its two formats (contracts/settings-table.md): format 1 served from
the copy kept for pages of before, format 2 made from the stored table and the catalog, and the
process values the slice service works out at its start (the wider profile catalog's details,
"The process values")."""
import gzip
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import catalog_routes, settings_table
from penguin_slice.catalog import (Catalog, CatalogError, load_catalog, process_values, process_values_of,
                                   setting_defaults, table_printers)
from penguin_slice.settings_table import FORMAT_1_PATH
from test_web import app_with, assert_error_report, work  # noqa: F401 - a fixture

EXAMPLE_2 = json.loads((CONTRACTS / "examples" /"settings-table-2.json").read_text())
H2S_06 = "Bambu Lab H2S 0.6 nozzle"


@pytest.fixture
def client(work):  # noqa: F811
    return app_with(work, upload_box=False)[0]


class TestFormat1:
    @pytest.mark.parametrize("query", ["", "?format=1"])
    def test_it_is_the_kept_copy_byte_for_byte(self, client, query):
        answer = client.get(f"/settings-table{query}")
        assert answer.status_code == 200 and answer.data == FORMAT_1_PATH.read_bytes()
        zipped = client.get(f"/settings-table{query}", headers={"Accept-Encoding": "gzip"})
        assert gzip.decompress(zipped.data) == FORMAT_1_PATH.read_bytes()

    def test_the_kept_copy_still_names_only_the_h2s_and_its_process_values(self):
        table = json.loads(FORMAT_1_PATH.read_text())
        assert table["format"] == 1
        assert {p["name"] for p in table["catalog"]["printers"]} <= set(load_catalog().printer_names())
        assert all(name.startswith("Bambu Lab H2S") for name in (p["name"] for p in table["catalog"]["printers"]))
        assert len(table["process_values"]) == 16


class TestFormat2:
    def test_it_has_the_examples_fields_and_no_values_of_any_profile(self, client):
        answer = client.get("/settings-table?format=2")
        assert answer.status_code == 200 and answer.mimetype == "application/json"
        table = json.loads(answer.data)
        assert list(table) == list(EXAMPLE_2)
        assert (table["format"], table["orca_version"]) == (2, load_catalog().orca_version)
        assert list(table["catalog"]) == ["printers"]
        assert {key for p in table["catalog"]["printers"] for key in p} == {
            key for p in EXAMPLE_2["catalog"]["printers"] for key in p}

    def test_its_settings_are_the_stored_tables_whole_with_the_slicers_defaults(self, client):
        # the wizard's tests read the stored table as what the page gets, and the import from
        # another slicer needs the defaults: a preset that leaves a setting out means them
        stored = json.loads(settings_table.TABLE_PATH.read_text())
        table = json.loads(client.get("/settings-table?format=2").data)
        assert table["settings"] == stored["settings"]
        assert table["filament_settings"] == stored["filament_settings"]
        assert all("default" in entry for entry in table["filament_settings"])
        assert {e["name"] for e in table["settings"] if "default" not in e} == {
            "layer_height", "reduce_crossing_wall", "raft_layers"}

    def test_every_printer_type_and_nozzle_of_the_catalog_sorted_by_name_then_flow(self, client):
        catalog = load_catalog()
        printers = json.loads(client.get("/settings-table?format=2").data)["catalog"]["printers"]
        assert [(p["name"], p["nozzle_flow"]) for p in printers] == sorted(
            catalog.pairs, key=lambda pair: (pair[0], pair[1] != "standard"))
        assert next(p for p in printers if (p["name"], p["nozzle_flow"]) == (H2S_06, "high_flow")) == {
            "name": H2S_06, "nozzle_flow": "high_flow", "model": "Bambu Lab H2S", "nozzle_diameter_mm": 0.6,
            "usable_area": [[0, 0], [340, 0], [340, 320], [0, 320]], "usable_height": 340,
            "default_process": "0.30mm Standard @BBL H2S 0.6 nozzle", "offered": True,
            "build_plates": ["textured_plate", "hot_plate", "eng_plate", "supertack_plate"]}

    def test_the_five_printer_types_that_keep_their_front_left_corner_clear_say_so(self):
        """The sentence of a part there names the front left corner, so no other area may come
        with a new catalog unseen."""
        corner = [[0, 0], [18, 0], [18, 28], [0, 28]]
        printers = table_printers(load_catalog())
        assert {p["model"] for p in printers if "keep_clear" in p} == {
            f"Bambu Lab {model}" for model in ("P1P", "P1S", "X1", "X1 Carbon", "X1E")}
        assert all(p["keep_clear"] == corner and p["usable_area"][0] == [0, 0]
                   for p in printers if "keep_clear" in p)
        models = {p["model"] for p in printers if "keep_clear" in p}
        assert all("keep_clear" in p for p in printers if p["model"] in models)

    def test_a_pair_the_offered_list_names_is_not_offered(self):
        catalog = Catalog.load()                   # its own, not the process's
        catalog.not_offered_pairs = {(H2S_06, "standard")}
        offered = {(p["name"], p["nozzle_flow"]): p["offered"] for p in table_printers(catalog)}
        assert offered[(H2S_06, "standard")] is False and offered[(H2S_06, "high_flow")] is True

    @pytest.mark.parametrize("accept", ["gzip", "*"])
    def test_compressed_when_the_request_accepts_it(self, client, accept):
        plain = client.get("/settings-table?format=2").data
        answer = client.get("/settings-table?format=2", headers={"Accept-Encoding": accept})
        assert answer.headers["Content-Encoding"] == "gzip" and gzip.decompress(answer.data) == plain

    @pytest.mark.parametrize("wanted", ["3", "0", "two", "", "1 "])
    def test_any_other_format_is_a_bad_request(self, client, wanted):
        answer = client.get("/settings-table", query_string={"format": wanted})
        assert answer.status_code == 400
        body = answer.get_json()
        assert_error_report(body, "slice.bad_request")
        assert body["detail"].endswith(f"GET /settings-table with format {wanted!r}")


class TestProcessValues:
    def test_worked_out_at_start_they_equal_the_kept_copys_for_the_16_h2s_sets(self):
        kept = json.loads(FORMAT_1_PATH.read_text())["process_values"]
        values = process_values()
        assert {name: values[name] for name in kept} == kept

    def test_every_set_of_the_catalog_has_a_value_for_every_setting(self):
        settings = list(settings_table.load().entries)
        values = process_values()
        assert set(values) == set(load_catalog().process_names())
        assert all(list(row) == settings for row in values.values())

    def test_a_default_the_stored_table_gives_is_used_and_a_list_reads_its_first(self):
        catalog = load_catalog()
        name = catalog.process_names()[0]
        entries = [{"name": "made_up_setting"}, {"name": "print_extruder_variant"}]
        defaults = setting_defaults([{"name": "made_up_setting", "default": "7"}], {}, catalog)
        row = process_values_of(catalog, entries, defaults)[name]
        assert row == {"made_up_setting": "7",
                       "print_extruder_variant": catalog.process_profile(name)["print_extruder_variant"][0]}

    def test_a_setting_left_out_with_no_default_known_stops_the_start(self):
        with pytest.raises(CatalogError, match="leaves out made_up_setting, whose Orca default is not known"):
            process_values_of(load_catalog(), [{"name": "made_up_setting"}], {})


def test_the_routes_answer_the_servers_failure_when_the_tables_cannot_be_read(work, monkeypatch, tmp_path):  # noqa: F811
    broken = tmp_path / "table.json"
    broken.write_text("{not a table")
    for name in ("TABLE_PATH", "FORMAT_1_PATH"):
        monkeypatch.setattr(settings_table, name, broken)
    for cached in (settings_table.load, settings_table.load_format_1, catalog_routes.served):
        cached.cache_clear()
    from penguin_slice import catalog as catalog_module
    catalog_module.process_values.cache_clear()
    try:
        client = app_with(work, upload_box=False)[0]          # the service starts
        for path in ("/settings-table", "/settings-table?format=2", "/catalog/offered"):
            answer = client.get(path)
            assert answer.status_code == 500 and answer.get_json()["code"] == "slice.profile_unreadable", path
    finally:
        for cached in (settings_table.load, settings_table.load_format_1, catalog_routes.served,
                       catalog_module.process_values):
            cached.cache_clear()
