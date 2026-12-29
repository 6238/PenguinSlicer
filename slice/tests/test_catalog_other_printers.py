"""The printers of other makers in the catalog's build (scripts/flatten_orca_profiles.py,
add_other_printers) on a made-up maker beside the made-up Bambu Lab tree of catalog_tree.py, how
the catalog reads them back (catalog.py), and what the checked-in catalog holds for each."""
import collections

import pytest

import flatten_orca_profiles as build_script
from catalog_tree import HF, STD, _write, build_from, filament, machine, process, write_tree
from flatten_orca_profiles import condition_holds, in_todays_names, plastic_word, write_catalog
from penguin_slice.catalog import Catalog, alias_of, load_catalog

ONE, ONE_HF, TWO = "Our One+ 0.4 nozzle", "Our One+ HF 0.4 nozzle", "Our Two 0.4 nozzle"
ROWS = tuple({"vendor": "Other", "profile": orca, "name": name, "model": model, "flow": flow, "printer_file": "gcode",
              "filaments_of": orca}
             for orca, name, model, flow in (("One 0.4", ONE, "Our One+", "standard"),
                                             ("One HF 0.4", ONE_HF, "Our One+", "high_flow"),
                                             ("Two 0.4", TWO, "Our Two", "standard")))
FIT_ONE = {"printer": ONE, "nozzle_flow": "standard"}
FIT_ONE_HF = {"printer": ONE_HF, "nozzle_flow": "high_flow"}
FIT_TWO = {"printer": TWO, "nozzle_flow": "standard"}


def write_other(root):
    """The maker "Other" and more of the library, beside the made-up tree. Orca print settings of
    the One name no printer but a condition; those of the Two name it, so conditions do not count
    there."""
    bbl, library = write_tree(root)
    other = bbl.parent / "Other"
    area = {"printable_height": "210", "printable_area": ["0x0", "250x0", "250x210", "0x210"]}
    for name, notes, default in (("One 0.4", "MODEL_ONE", "0.20mm SPEED @One"),
                                 ("One HF 0.4", "MODEL_ONE\nHF_NOZZLE", "0.20mm SPEED @One"),
                                 ("Two 0.4", "MODEL_TWO", "0.19mm Speed @Gone")):
        _write(other / "machine" / f"{name}.json", machine(
            name, printer_model="Orca's", nozzle_diameter=["0.4"], printer_notes=notes, default_print_profile=default,
            **area))
    base = {"filament_vendor": ["Other"], "filament_id": "OTH00", "hot_plate_temp": "85",
            "hot_plate_temp_initial_layer": ["80"], "filament_max_volumetric_speed": ["12"]}
    for name, printers, fields in (
            ("Prusa Generic PLA @One", ["One 0.4"], {"filament_type": ["PLA"], "filament_start_gcode": ["M900 K1"]}),
            ("Prusa Generic PLA @One HF", ["One HF 0.4"], {
                "filament_type": ["PLA"], "enable_pressure_advance": ["1"], "pressure_advance": ["0.03"],
                "filament_max_volumetric_speed": ["30"]}),
            ("Prusa Generic PLA HF", ["One 0.4"], {"filament_type": ["PLA"]}),
            ("Prusa Generic FLEX", ["Two 0.4"], {"filament_type": ["FLEX"]}),
            ("Prusa Generic PA", ["Two 0.4"], {"filament_type": ["PA"], "nozzle_temperature": ["1"]}),
            ("Prusa Generic PA @Two", ["Two 0.4"], {
                "filament_type": ["PA"], "nozzle_temperature": ["2"], "inherits": "fdm_filament_common"}),
            ("Prusament PLA", ["Two 0.4"], {
                "filament_type": ["PLA-CF"], "inherits": "Brand PA @base"})):
        _write(other / "filament" / f"{name}.json", filament(name, printers, **{**base, **fields}))
    lib = {"hot_plate_temp": ["60"], "hot_plate_temp_initial_layer": ["65"], "filament_max_volumetric_speed": ["21"],
           "filament_start_gcode": ["M106 P3"], "pressure_advance": ["0.05"], "enable_pressure_advance": ["1"]}
    (library / "filament" / "Lib PLA @System.json").unlink()
    for name, material, filament_id in (("Maker PLA", "PLA-CF", "LIB01"), ("Generic TPU", "TPU", "LIB02"),
                                        ("Brand PA6 @System", "PA6-CF", "LIB03")):
        _write(library / "filament" / f"{name}.json", filament(
            name, [], filament_type=[material], filament_vendor=["Brand"], filament_id=filament_id,
            inherits="fdm_filament_common", **lib))
    # One base name in both trees, as nine of Prusa's are, and a base only the library has above it.
    for root, ratio in ((other, "1"), (library, "0.98")):
        _write(root / "filament" / "base.json", {"name": "fdm_filament_common", "instantiation": "false",
                                                 "filament_flow_ratio": [ratio]})
    _write(library / "filament" / "pa.json", {"name": "Brand PA @base", "instantiation": "false",
                                              "inherits": "fdm_filament_common"})
    _write(other / "process" / "common.json", {"name": "fdm_process_common", "instantiation": "false"})
    one = 'printer_notes=~/.*MODEL_ONE.*/ and nozzle_diameter[0]==0.4'
    for name, height, condition in (("0.10mm SPEED @One", "0.10", one), ("0.20mm SPEED @One", "0.20",
                                     f"{one} and printer_notes!~/.*HF_NOZZLE.*/"),
                                    ("0.20mm SPEED @One HF", "0.20", f"{one} and printer_notes=~/.*HF_NOZZLE.*/"),
                                    ("0.30mm DRAFT @One", "0.30", one), ("0.40mm SOLUBLE FULL @One", "0.40", one),
                                    ("0.50mm Any @All", "0.50", "nozzle_diameter[0]==0.4")):
        _write(other / "process" / f"{name}.json", process(
            name, [], height, compatible_printers_condition=condition,
            wall_infill_order="infill/outer wall/inner wall"))
    for height in ("0.12", "0.16", "0.20", "0.24", "0.28"):
        name = f"{height}mm Speed @Two"
        _write(other / "process" / f"{name}.json", process(name, ["Two 0.4", "Another"], height))
    return bbl, library


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return build_from(*write_other(tmp_path_factory.mktemp("other") / "tree"), other_printers=ROWS)


def test_a_printer_of_another_maker_is_taken_under_our_names_with_its_flow(built):
    entries = {p["name"]: p for p in built["index"]["printers"]}
    assert entries[ONE] == {
        "name": ONE, "model": "Our One+", "nozzle_diameter_mm": 0.4, "nozzle_flows": ["standard"],
        "usable_area": [[0, 0], [250, 0], [250, 210], [0, 210]], "usable_height": 210,
        "default_process": "0.20mm SPEED @One", "printer_file": "gcode", "file": "printer/Our_One_.json"}
    assert (entries[ONE_HF]["model"], entries[ONE_HF]["nozzle_flows"]) == ("Our One+", ["high_flow"])
    held = built["printers"][ONE_HF]
    assert (held["extruder_type"], held["printer_extruder_variant"], held["printer_model"], held["printer_notes"]) == (
        ["Direct Drive"], [HF], "Our One+", "MODEL_ONE\nHF_NOZZLE")


def test_print_settings_fit_by_condition_or_where_any_names_the_printer_by_name_alone(built):
    rows = built["layers"]["rows"]
    assert [rows[ONE][w] for w in ("thin", "medium", "thick")] == [
        "0.10mm SPEED @One", "0.20mm SPEED @One", "0.30mm DRAFT @One"]
    assert rows[ONE_HF]["medium"] == "0.20mm SPEED @One HF"
    assert [rows[TWO][w] for w in ("thin", "medium", "thick")] == [
        "0.16mm Speed @Two", "0.20mm Speed @Two", "0.24mm Speed @Two"]
    # One flow's variant for one flow, both for settings both use.
    held = built["processes"]
    assert held["0.20mm SPEED @One HF"]["print_extruder_variant"] == [HF]
    assert held["0.10mm SPEED @One"]["print_extruder_variant"] == [STD, HF]
    assert built["fits"]["0.10mm SPEED @One"] == [FIT_ONE, FIT_ONE_HF]
    assert held["0.10mm SPEED @One"]["compatible_printers"] == [ONE, ONE_HF]


def test_only_print_settings_a_row_or_a_default_names_are_kept_and_a_default_that_does_not_fit_is_replaced(built):
    others = {name for name in built["processes"] if "@One" in name or "@Two" in name or "@All" in name}
    assert others == {"0.10mm SPEED @One", "0.20mm SPEED @One", "0.20mm SPEED @One HF", "0.30mm DRAFT @One",
                      "0.16mm Speed @Two", "0.20mm Speed @Two", "0.24mm Speed @Two"}
    defaults = {p["name"]: p["default_process"] for p in built["index"]["printers"]}
    assert defaults[ONE_HF] == "0.20mm SPEED @One HF"        # Orca's names the standard nozzle's
    assert defaults[TWO] == "0.20mm Speed @Two"              # Orca's does not exist


def test_the_makers_own_filament_profile_wins_and_a_library_one_fits_every_printer_without_it(built):
    fits = {name: built["fits"][name] for name in built["other"]}
    marked = {**FIT_ONE_HF, "no_high_flow_form": True}
    assert fits == {
        f"Generic PLA @{ONE}": [FIT_ONE], f"Generic PLA @{ONE_HF}": [FIT_ONE_HF],
        f"Generic TPU @{TWO}": [FIT_TWO], f"Generic PA @{TWO}": [FIT_TWO], f"Prusament PLA @{TWO}": [FIT_TWO],
        "Maker PLA @One": [FIT_ONE], "Maker PLA @One HF": [marked], "Maker PLA @System": [FIT_TWO],
        "Generic TPU @System": [FIT_ONE, marked], "Brand PA6 @System": [FIT_ONE, marked], "Brand PA6 @Two": [FIT_TWO]}
    assert built["filaments"][f"Generic PA @{TWO}"]["nozzle_temperature"] == ["2"]    # the one named for the printer


def test_a_base_name_both_trees_hold_is_each_trees_own(built):
    ratios = {name: built["filaments"][name].get("filament_flow_ratio") for name in built["other"]}
    assert ratios["Maker PLA @One"] == ratios["Brand PA6 @System"] == ["0.98"]      # a library profile
    assert ratios[f"Generic PA @{TWO}"] == ["1"]                                    # one of the maker's
    assert ratios[f"Prusament PLA @{TWO}"] == ["0.98"]      # the maker's, above it a base of the library's


def test_the_makers_own_profile_is_written_for_the_textured_plate_with_the_printers_word(built):
    assert built["filaments"][f"Generic TPU @{TWO}"] == {
        "name": f"Generic TPU @{TWO}", "type": "filament", "inherits": "", "from": "system",
        "compatible_printers": [TWO], "filament_type": ["FLEX"], "filament_vendor": ["Other"], "filament_id": "LIB02",
        "filament_extruder_variant": [STD], "filament_max_volumetric_speed": ["12"],
        "hot_plate_temp": ["85"], "hot_plate_temp_initial_layer": ["80"],
        "textured_plate_temp": ["85"], "textured_plate_temp_initial_layer": ["80"]}
    assert built["filaments"][f"Generic PLA @{ONE_HF}"]["filament_extruder_variant"] == [HF]
    # Of a catalog filament neither Bambu Lab nor the library has, no id: Orca's is the generic one's.
    assert "filament_id" not in built["filaments"][f"Prusament PLA @{TWO}"]


def test_a_library_profile_takes_what_belongs_to_the_printer_from_the_makers_own_of_the_same_plastic(built):
    keys = ("filament_start_gcode", "enable_pressure_advance", "pressure_advance", "filament_max_volumetric_speed")

    def values(name):
        return [built["filaments"][name].get(key) for key in keys]
    assert values("Maker PLA @One") == [["M900 K1"], ["0"], ["0"], ["12"]]        # set in its start commands
    assert values("Maker PLA @One HF") == [[""], ["1"], ["0.03"], ["21"]]         # the lower flow limit
    assert values("Brand PA6 @System") == [["M106 P3"], ["1"], ["0.05"], ["21"]]  # no own of its plastic
    brand = built["filaments"]["Maker PLA @One"]
    assert (brand["textured_plate_temp"], brand["filament_type"], brand["filament_id"]) == (["60"], ["PLA"], "MKP00")


def test_the_bambu_lab_part_is_as_without_the_other_printers(built, tmp_path):
    alone = build_from(*write_other(tmp_path / "tree"))
    for path, data in alone["files"].items():
        assert built["files"][path] == data, path
    assert "other-with.json" not in alone["files"]
    index = {a["alias"]: a for a in built["index"]["aliases"]}
    assert index["Maker PLA"] == {"alias": "Maker PLA", "file": "filament/Maker_PLA.json",
                                  "other_file": "other/Maker_PLA.json"}
    assert index["Generic TPU"] == {"alias": "Generic TPU", "other_file": "other/Generic_TPU.json"}


def test_the_catalog_reads_back_every_profile_as_it_was_built(built, tmp_path):
    write_catalog(built, tmp_path / "catalog", tmp_path / "layers.json")
    offered = tmp_path / "offered.json"
    offered.write_text('{"format": 1, "not_offered": [], "removed": []}')
    catalog = Catalog.load(tmp_path / "catalog", offered, tmp_path / "layers.json")
    assert set(catalog.filament_names()) == set(built["filaments"])
    for name, flat in built["filaments"].items():
        assert catalog.filament_profile(name) == flat, name
        assert catalog.fit_entries(name) == built["fits"][name], name
    # The plastic a user reads; the printer's word stays in the profile.
    assert catalog.filament_material("Generic TPU @System") == "TPU"
    assert catalog.filament_material("Brand PA6 @Two") == "PA6-CF"
    assert catalog.filament_material(f"Prusament PLA @{TWO}") == "PLA-CF"
    assert catalog.filament_profile(f"Prusament PLA @{TWO}")["filament_type"] == ["PLA"]
    assert catalog.filament_material("Maker PLA @One") == catalog.alias("Maker PLA")["material"] == "PLA"
    assert catalog.filament_material("Maker PLA @Maker H2") is None and catalog.filament_material(None) is None


@pytest.mark.parametrize("condition, holds", [
    ("printer_notes=~/.*ONE.*/", True), ("printer_notes=~/ONE/", False), ("printer_notes!~/.*TWO.*/", True),
    ("printer_notes=~/.*ONE.*/ and nozzle_diameter[0]==0.6", False), ("nozzle_diameter[0]==0.4", True),
    ("single_extruder_multi_material", False),
])
def test_each_form_of_a_condition(condition, holds):
    printer = {"printer_notes": "MODEL_ONE\nMORE", "nozzle_diameter": ["0.4"], "single_extruder_multi_material": "0"}
    assert condition_holds(condition, printer) is holds


@pytest.mark.parametrize("condition", ["nozzle_diameter[0]>0.4", "printer_notes=~/A/ or printer_notes=~/B/", ""])
def test_a_condition_of_another_form_is_refused(condition):
    with pytest.raises(ValueError, match="a condition of a form the build does not read"):
        condition_holds(condition, {"nozzle_diameter": ["0.4"]})


@pytest.mark.parametrize("material, word", [
    ("PLA", "PLA"), ("TPU", "FLEX"), ("PLA-CF", "PLA"), ("PA6-CF", "PA"), ("PPA-GF", "PPA"), ("PET-CF", "PET-CF"),
    ("PCTG", "PCTG"), ("CoPE", "CoPE")])
def test_the_printers_word_for_a_plastic(material, word):
    assert plastic_word(material) == word


def test_old_names_and_values_are_written_as_orca_reads_them():
    assert in_todays_names({
        "wall_infill_order": "infill/outer wall/inner wall", "support_interface_speed": "75%", "gap_infill_speed": "20%",
        "sparse_infill_pattern": "zig-zag", "sparse_infill_anchor": "2,5", "chamber_temperatures": ["60"]}) == {
        "wall_sequence": "outer wall/inner wall", "precise_outer_wall": "0", "gap_infill_speed": "20%",
        "sparse_infill_pattern": "rectilinear", "infill_anchor": "2.5", "chamber_temperature": ["60"]}
    assert in_todays_names({"wall_infill_order": "inner wall/outer wall/infill"}) == {}


def test_the_lines_a_models_start_g_code_lacks_go_in_and_a_model_that_has_them_is_refused(monkeypatch):
    monkeypatch.setattr(build_script, "START_LINES", {"Our Two": ("M862.3", ("M862.5 P2 ; level", "M862.6"))})
    lacking = {"machine_start_gcode": "M17\nM862.3\nG90"}
    given = build_script._with_start_lines(lacking, "Our Two")
    assert given["machine_start_gcode"] == "M17\nM862.3\nM862.5 P2 ; level\nM862.6\nG90"
    assert build_script._with_start_lines(lacking, "Our One+") == lacking
    for other in (given, {"machine_start_gcode": "M17\nG90"}):
        with pytest.raises(ValueError, match="Our Two: its start G-code no longer lacks"):
            build_script._with_start_lines(other, "Our Two")


# --- The checked-in catalog ------------------------------------------------------------------

def test_every_prusa_model_has_its_nozzles_and_the_filaments_every_nozzle_shares():
    catalog = load_catalog()
    nozzles, filaments = collections.defaultdict(list), {}
    for printer, flow in catalog.pairs:
        entry = catalog.printer(printer)
        if entry.get("printer_file") == "gcode":
            nozzles[entry["model"], flow].append(entry["nozzle_diameter_mm"])
            filaments[printer] = {alias for alias in catalog.aliases()
                                  if any(catalog.fits(name, printer, flow) for name in catalog.alias(alias)["profiles"])}
    four, six, wide = [0.25, 0.4, 0.6, 0.8], [0.25, 0.3, 0.4, 0.5, 0.6, 0.8], [0.4, 0.5, 0.6, 0.8]
    assert nozzles == {
        ("Prusa MK3S+", "standard"): four, ("Prusa MK3.5", "standard"): four, ("Prusa MK4", "standard"): four,
        ("Prusa MINI+", "standard"): four, ("Prusa MK4S", "standard"): six, ("Prusa MK4S", "high_flow"): wide,
        ("Prusa XL", "standard"): six, ("Prusa CORE One", "standard"): six, ("Prusa CORE One", "high_flow"): wide,
        ("Prusa CORE One L", "standard"): wide, ("Prusa CORE One L", "high_flow"): wide}
    everywhere = set.intersection(*filaments.values())
    assert {"Generic PETG", "Generic PLA", "Generic TPU", "Bambu PLA Basic", "Overture PLA"} <= everywhere
    assert {len(names) for names in filaments.values()} == {283, 291}


def test_the_bambu_lab_filament_profiles_name_no_other_makers_printer():
    catalog = load_catalog()
    for name in catalog.filament_names():
        other = catalog.filament_material(name) is not None
        assert all(fit["printer"].startswith("Prusa ") == other for fit in catalog.fit_entries(name)), name
        assert not other or alias_of(name) in catalog.aliases()
