"""The catalog's build (scripts/flatten_orca_profiles.py, build_catalog) on a made-up Orca tree
(catalog_tree.py), and the checked-in catalog's files (the wider profile catalog's details,
"What the build takes" and "How it is stored")."""
import json

import pytest

from catalog_tree import A_04, D_04, H2_02, H2_04, H2_06, ORCA_VERSION, build
from flatten_orca_profiles import MAX_CATALOG_FILE_BYTES, catalog_texts, write_catalog
from penguin_slice.catalog import CATALOG_DIR, LAYERS_PATH, OFFERED_PATH, offered_problems


@pytest.fixture
def catalog(tmp_path):
    return build(tmp_path / "tree")


def fits_of(catalog, name):
    return sorted((f["printer"], f["nozzle_flow"], f.get("no_high_flow_form", False)) for f in catalog["fits"][name])


def test_each_printer_profile_has_the_flows_of_its_variant_list_and_a_0_2_mm_nozzle_is_standard_only(catalog):
    flows = {p["name"]: p["nozzle_flows"] for p in catalog["index"]["printers"]}
    assert flows == {H2_02: ["standard"], H2_04: ["standard", "high_flow"], H2_06: ["standard", "high_flow"],
                     A_04: ["standard"]}


def test_a_model_with_two_nozzles_is_left_out_and_listed_with_what_fits_only_it(catalog):
    skipped = {(s["kind"], s["name"]) for s in catalog["index"]["skipped"]}
    assert skipped == {("printer", D_04), ("filament", "Duo PLA @Maker D"), ("process", "0.20mm Standard @Maker D")}
    assert D_04 not in catalog["printers"]
    # A profile that also names it keeps its other printers, and loses the left-out name.
    assert catalog["filaments"]["Maker PLA @Maker H2"]["compatible_printers"] == [H2_02, H2_04, H2_06]


def test_the_index_entry_of_a_printer_profile(catalog):
    entries = {p["name"]: p for p in catalog["index"]["printers"]}
    assert entries[H2_04] == {
        "name": H2_04, "model": "Maker H2", "nozzle_diameter_mm": 0.4, "nozzle_flows": ["standard", "high_flow"],
        "usable_area": [[0, 0], [340, 0], [340, 320], [0, 320]], "usable_height": 340,
        "default_process": "0.20mm Standard @Maker H2", "file": "printer/Maker_H2.json"}
    # The main extruder's area where Orca gives one, else the printer's.
    assert entries[A_04]["usable_area"] == [[0, 0], [180, 0], [180, 180], [0, 180]]
    assert entries[A_04]["usable_height"] == 180


def test_a_filament_profile_fits_every_flow_marking_a_high_flow_nozzle_it_has_no_form_for(catalog):
    assert fits_of(catalog, "Plain PETG @Maker H2") == [(H2_04, "high_flow", True), (H2_04, "standard", False)]
    assert fits_of(catalog, "Maker PLA @Maker H2") == [
        (H2_02, "standard", False), (H2_04, "high_flow", False), (H2_04, "standard", False),
        (H2_06, "high_flow", False), (H2_06, "standard", False)]
    assert fits_of(catalog, "Maker PLA @Maker A") == [(A_04, "standard", False)]


def test_orca_print_settings_fit_a_flow_only_with_its_variant_string(catalog):
    assert fits_of(catalog, "0.16mm Standard @Maker H2") == [(H2_04, "standard", False)]
    assert fits_of(catalog, "0.20mm Standard @Maker H2") == [(H2_04, "high_flow", False), (H2_04, "standard", False)]


def test_a_library_profile_that_names_no_printer_stays_out(catalog):
    assert "Lib PLA @System" not in catalog["filaments"]


def test_every_grouped_file_assembles_to_the_flattened_profile(catalog):
    files = catalog["files"]
    aliases = {a["alias"]: a["file"] for a in catalog["index"]["aliases"]}
    assert set(aliases) == {"Maker PLA", "Plain PETG"}
    for name, flat in catalog["filaments"].items():
        data = files[aliases[name.split(" @")[0]]]
        assert {**data["shared"], **data["profiles"][name]["settings"]} == flat, name
        assert data["profiles"][name]["fits"] == catalog["fits"][name]
    maker = files[aliases["Maker PLA"]]
    assert (maker["alias"], maker["vendor"], maker["material"]) == ("Maker PLA", "Maker", "PLA")
    assert maker["shared"]["filament_id"] == "MKP00" and "nozzle_temperature" not in maker["shared"]
    printers = {p["name"]: p["file"] for p in catalog["index"]["printers"]}
    for name, flat in catalog["printers"].items():
        data = files[printers[name]]
        assert {**data["shared"], **data["profiles"][name]} == flat, name
    assert files["printer/Maker_H2.json"]["model"] == "Maker H2"
    assert "nozzle_volume_type" not in catalog["printers"][H2_04]       # written at assembly, never stored


def test_the_index_entry_of_orca_print_settings(catalog):
    entries = {p["name"]: p for p in catalog["index"]["processes"]}
    assert entries["0.30mm Standard @Maker H2 0.6 nozzle"] == {
        "name": "0.30mm Standard @Maker H2 0.6 nozzle", "layer_height": 0.3,
        "fits": [{"printer": H2_06, "nozzle_flow": "standard"}, {"printer": H2_06, "nozzle_flow": "high_flow"}],
        "standard_speeds_on_high_flow": True, "file": "process/0.30mm_Standard__Maker_H2_0.6_nozzle.json"}
    assert not entries["0.24mm Balanced Quality @Maker H2 0.6 nozzle"]["standard_speeds_on_high_flow"]
    assert catalog["index"]["orca_version"] == catalog["layers"]["orca_version"] == ORCA_VERSION


def test_two_filament_profiles_of_one_catalog_filament_fitting_one_printer_fail_the_build(tmp_path):
    from catalog_tree import _write, filament, write_tree
    bbl, _library = write_tree(tmp_path / "tree")
    _write(bbl / "filament" / "Maker PLA @Maker H2 again.json",
           filament("Maker PLA @Maker H2 0.4", [H2_04], inherits="Maker PLA @base"))
    with pytest.raises(ValueError, match="'Maker PLA @Maker H2' and 'Maker PLA @Maker H2 0.4' both fit Maker H2 0.4"):
        build(tmp_path / "tree")


def test_a_printer_of_another_maker_is_taken_under_our_names_and_leaves_the_others_as_they_were(tmp_path, catalog):
    from catalog_tree import STD, _write, filament, machine, process, write_tree
    other = write_tree(tmp_path / "tree")[0].parent / "Other"
    theirs, ours = "Other One 0.4 nozzle", "Other One+ 0.4 nozzle"
    _write(other / "machine" / "one.json", machine(
        theirs, printer_model="Other One", nozzle_diameter=["0.4"], printable_height="210",
        printable_area=["0x0", "250x0", "250x210", "0x210"], default_print_profile="0.20mm Speed @One"))
    for name in ("Other PETG", "Other PLA"):
        _write(other / "filament" / f"{name}.json", filament(
            name, [theirs, "Other Two 0.4 nozzle"], filament_type=["PETG"], filament_vendor=["Plain"],
            filament_id="OTH00", hot_plate_temp=["85"], hot_plate_temp_initial_layer=["80"]))
    _write(other / "process" / "common.json", {"name": "fdm_process_common", "instantiation": "false"})
    for name, printer, height in (("0.15mm Quality @One", theirs, "0.15"), ("0.20mm Speed @One", theirs, "0.20"),
                                  ("0.30mm Draft @One", theirs, "0.30"), ("0.20mm Speed @Two", "Other Two", "0.20")):
        _write(other / "process" / f"{name}.json", process(name, [printer], height,
                                                             wall_infill_order="infill/outer wall/inner wall"))

    built = build(tmp_path / "tree", other_printers=(
        {"vendor": "Other", "profile": theirs, "name": ours, "model": "Other One+", "printer_file": "gcode",
         "filaments": {"Other PETG": ("Plain PETG", "PLP00")}},))

    assert next(p for p in built["index"]["printers"] if p["name"] == ours) == {
        "name": ours, "model": "Other One+", "nozzle_diameter_mm": 0.4, "nozzle_flows": ["standard"],
        "usable_area": [[0, 0], [250, 0], [250, 210], [0, 210]], "usable_height": 210,
        "default_process": "0.20mm Speed @One", "printer_file": "gcode", "file": "printer/Other_One_.json"}
    petg = f"Plain PETG @{ours}"
    assert set(built["filaments"]) - set(catalog["filaments"]) == {petg}
    assert built["filaments"][petg] == {
        "name": petg, "type": "filament", "inherits": "", "from": "system", "compatible_printers": [ours],
        "filament_type": ["PETG"], "filament_vendor": ["Plain"], "filament_id": "PLP00",
        "filament_extruder_variant": [STD], "hot_plate_temp": ["85"], "hot_plate_temp_initial_layer": ["80"],
        "textured_plate_temp": ["85"], "textured_plate_temp_initial_layer": ["80"]}
    assert fits_of(built, petg) == [(ours, "standard", False)]
    assert built["layers"]["rows"][ours] == {
        "thin": "0.15mm Quality @One", "medium": "0.20mm Speed @One", "thick": "0.30mm Draft @One",
        "thin_as_medium": False, "thick_as_medium": False}
    speed = built["processes"]["0.20mm Speed @One"]
    assert (speed["wall_sequence"], speed["precise_outer_wall"], speed["compatible_printers"]) == (
        "outer wall/inner wall", "0", [ours])
    assert "wall_infill_order" not in speed
    for kind in ("printers", "filaments", "processes"):
        assert {name: built[kind][name] for name in catalog[kind]} == catalog[kind]


def test_write_catalog_writes_every_file_and_the_table_of_layers_and_removes_the_stale(tmp_path, catalog):
    out = tmp_path / "catalog"
    (out / "filament").mkdir(parents=True)
    (out / "filament" / "Gone.json").write_text("{}")
    write_catalog(catalog, out, tmp_path / "layers-table.json")
    written = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.json"))
    assert written == sorted(catalog_texts(catalog))
    assert json.loads((tmp_path / "layers-table.json").read_text()) == catalog["layers"]
    index = json.loads((out / "index.json").read_text())
    assert index == catalog["index"]


# --- The checked-in catalog, read from its files ---------------------------------------------

def _checked_in_index():
    return json.loads((CATALOG_DIR / "index.json").read_text())


def test_no_file_of_the_checked_in_catalog_is_over_256_kb():
    """A size check, not a time check: the owner's "no very large files"."""
    sizes = {p.relative_to(CATALOG_DIR).as_posix(): p.stat().st_size for p in CATALOG_DIR.rglob("*.json")}
    sizes.update({p.name: p.stat().st_size for p in (OFFERED_PATH, LAYERS_PATH)})
    assert {name: size for name, size in sizes.items() if size > MAX_CATALOG_FILE_BYTES} == {}


def test_every_file_of_the_checked_in_catalog_is_listed_and_every_listed_file_is_there():
    index = _checked_in_index()
    listed = {"index.json"} | {p["file"] for p in index["printers"]} | {a["file"] for a in index["aliases"]} | {
        p["file"] for p in index["processes"]}
    assert listed == {p.relative_to(CATALOG_DIR).as_posix() for p in CATALOG_DIR.rglob("*.json")}


def test_the_checked_in_offered_list_keeps_its_rules_against_the_checked_in_catalog():
    index = _checked_in_index()
    pairs = [(p["name"], flow) for p in index["printers"] for flow in p["nozzle_flows"]]
    offered = json.loads(OFFERED_PATH.read_text())
    assert offered_problems(offered, pairs, [a["alias"] for a in index["aliases"]],
                            [p["name"] for p in index["processes"]]) == []
