"""Tests for scripts/flatten_orca_profiles.py against a tiny fake profile tree."""
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from catalog_tree import H2_02, H2_04, H2_06, build, write_tree
from flatten_orca_profiles import (
    CATALOG_OUT, EXTRUDER_VARIANT, OWN_FILAMENT_DIR, PROFILE_SOURCES, apply_selections, audit_rows,
    build_name_index, check_selection, flatten_indexed, flatten_profile, print_audit,
    print_catalog_log, profile_file_stem, variant_index, write_catalog, write_profiles,
)
from helpers import FIXTURES

FAKE_TREE = FIXTURES / "orca_tree"
P4, P8 = "Bambu Lab H2S 0.4 nozzle", "Bambu Lab H2S 0.8 nozzle"


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


class FlattenProfileTest(unittest.TestCase):
    def setUp(self):
        self.tree = Path(tempfile.mkdtemp(prefix="orca-profiles-"))
        self.addCleanup(shutil.rmtree, self.tree, ignore_errors=True)
        _write(self.tree / "machine" / "fdm_machine_common.json",
               {"name": "fdm_machine_common", "type": "machine", "instantiation": "false",
                "printable_height": "100", "gcode_flavor": "marlin", "printable_area": ["0x0", "100x0", "100x100", "0x100"]})
        _write(self.tree / "machine" / "Family.json",
               {"name": "Family", "type": "machine", "inherits": "fdm_machine_common", "instantiation": "false",
                "printable_height": "250", "setting_id": "GM000"})
        _write(self.tree / "machine" / "Leaf 0.4 nozzle.json",
               {"name": "Leaf 0.4 nozzle", "type": "machine", "inherits": "Family", "from": "system",
                "instantiation": "true", "setting_id": "GM001", "nozzle_diameter": ["0.4"],
                "extruder_type": ["Direct Drive"],
                "printer_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow"],
                "nozzle_volume": ["145", "148"]})

    def test_child_keys_win_over_parent_keys(self):
        flat = flatten_profile(self.tree, "machine", "Leaf 0.4 nozzle")
        self.assertEqual(flat["printable_height"], "250")   # Family over common
        self.assertEqual(flat["gcode_flavor"], "marlin")     # inherited from the root
        self.assertEqual(flat["nozzle_diameter"], ["0.4"])   # leaf
        self.assertEqual(flat["name"], "Leaf 0.4 nozzle")

    def test_result_is_self_contained_system_profile(self):
        flat = flatten_profile(self.tree, "machine", "Leaf 0.4 nozzle")
        self.assertEqual(flat["inherits"], "")
        self.assertEqual(flat["from"], "system")
        self.assertNotIn("instantiation", flat)
        self.assertNotIn("setting_id", flat)

    def test_missing_profile_raises_with_its_name(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            flatten_profile(self.tree, "machine", "No Such Printer")
        self.assertIn("No Such Printer", str(ctx.exception))

    def test_write_profiles_writes_sorted_indented_json(self):
        _write(self.tree / "filament" / "F.json", {"name": "F", "type": "filament", "filament_density": ["1.26"]})
        _write(self.tree / "process" / "P.json", {"name": "P", "type": "process", "layer_height": "0.2"})
        out = self.tree / "out"
        sources = {"printer": ("machine", "Leaf 0.4 nozzle"), "filament": ("filament", "F"), "process": ("process", "P")}
        write_profiles(self.tree, out, sources)
        text = (out / "printer.json").read_text()
        self.assertTrue(text.endswith("}\n"))
        expected = apply_selections("machine", flatten_profile(self.tree, "machine", "Leaf 0.4 nozzle"))
        self.assertEqual(json.loads(text), expected)
        self.assertEqual(list(json.loads(text).keys()), sorted(json.loads(text).keys()))
        self.assertIn('"layer_height": "0.2"', (out / "process.json").read_text())

    def test_default_sources_are_the_h2s_0_6_set(self):
        self.assertEqual(PROFILE_SOURCES["printer"], ("machine", "Bambu Lab H2S 0.6 nozzle"))
        self.assertEqual(PROFILE_SOURCES["filament"], ("filament", "Generic PETG @BBL H2S"))
        self.assertEqual(PROFILE_SOURCES["process"],
                         ("process", "0.24mm Balanced Quality @BBL H2S 0.6 nozzle"))


class SelectionTest(unittest.TestCase):
    """The High Flow nozzle and the textured plate, which no vendor profile carries."""

    def test_apply_selections_writes_the_two_choices_into_the_machine(self):
        flat = apply_selections("machine", {"name": "M"})
        self.assertEqual(flat["nozzle_volume_type"], ["High Flow"])
        self.assertEqual(flat["curr_bed_type"], "Textured PEI Plate")
        self.assertEqual(flat["default_bed_type"], "4")   # atoi()-safe, see the script

    def test_apply_selections_leaves_filament_and_process_alone(self):
        for subdir in ("filament", "process"):
            self.assertEqual(apply_selections(subdir, {"name": "X"}), {"name": "X"})

    def test_variant_index_finds_high_flow(self):
        flat = {"name": "M", "printer_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]}
        self.assertEqual(variant_index("machine", flat), 1)

    def test_variant_index_refuses_a_profile_without_the_variant(self):
        flat = {"name": "Single", "printer_extruder_variant": ["Direct Drive Standard"]}
        with self.assertRaises(ValueError) as ctx:
            variant_index("machine", flat)
        self.assertIn(EXTRUDER_VARIANT, str(ctx.exception))
        self.assertIn("Single", str(ctx.exception))

    def test_variant_index_refuses_a_profile_with_no_variant_array(self):
        with self.assertRaises(ValueError):
            variant_index("filament", {"name": "F"})

    def test_check_selection_rejects_a_mismatched_index(self):
        profiles = {
            "printer": {"name": "M", "extruder_type": ["Direct Drive"],
                        "nozzle_volume_type": ["High Flow"],
                        "printer_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]},
            "filament": {"name": "F", "filament_extruder_variant": [EXTRUDER_VARIANT, "Direct Drive Standard"]},
            "process": {"name": "P", "print_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]},
        }
        with self.assertRaises(ValueError) as ctx:
            check_selection(profiles)
        self.assertIn("different indexes", str(ctx.exception))


class AuditTest(unittest.TestCase):
    def test_audit_reports_the_high_flow_element_and_its_source(self):
        profiles = {
            "printer": {"name": "M", "nozzle_diameter": ["0.6"],
                        "nozzle_type": ["hardened_steel", "hardened_steel"],
                        "nozzle_volume_type": ["High Flow"], "nozzle_volume": ["145", "148"],
                        "curr_bed_type": "Textured PEI Plate",
                        "printer_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]},
            "filament": {"name": "F", "filament_type": ["PETG"],
                         "filament_max_volumetric_speed": ["12", "12"],
                         "nozzle_temperature": ["250", "255"],
                         "nozzle_temperature_initial_layer": ["250", "255"],
                         "filament_flow_ratio": ["0.95", "0.95"],
                         "textured_plate_temp": ["70"], "textured_plate_temp_initial_layer": ["70"],
                         "filament_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]},
            "process": {"name": "P", "layer_height": "0.24", "initial_layer_print_height": "0.3",
                        "print_extruder_variant": ["Direct Drive Standard", EXTRUDER_VARIANT]},
        }
        provenance = {"printer": {"nozzle_volume": "Machine Base"}, "filament": {}, "process": {}}
        rows = dict((label, (value, source)) for label, value, source in audit_rows(profiles, provenance, 1))
        self.assertEqual(rows["nozzle volume"], ("148 mm3", "Machine Base"))   # index 1, not 145
        self.assertEqual(rows["nozzle temperature"][0], "255 C")
        self.assertEqual(rows["filament MVS"][0], "12 mm3/s")
        self.assertEqual(rows["bed type"][0], "Textured PEI Plate")
        self.assertEqual(rows["nozzle diameter"][0], "0.6 mm")
        self.assertIn("index 1 of 2", rows["extruder variant"][0])


class NameIndexTest(unittest.TestCase):
    """The name index over tests/fixtures/orca_tree, a BBL tree and a filament library. The
    catalog's build is tested over a made-up tree of its own (test_catalog_build.py)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="orca-catalog-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.tree = self.tmp / "profiles"
        shutil.copytree(FAKE_TREE, self.tree)
        self.bbl, self.library = self.tree / "BBL", self.tree / "OrcaFilamentLibrary"

    def test_index_walks_subfolders_and_library(self):
        index, _shadowed = build_name_index([self.bbl, self.library], "filament")
        self.assertEqual(index["AliZ PLA @BBL H2S"], self.bbl / "filament" / "AliZ" / "AliZ PLA @BBL H2S.json")
        self.assertEqual(index["AliZ PLA @base"], self.library / "filament" / "base" / "AliZ PLA @base.json")
        self.assertIn("Generic PETG @System", index)

    def test_duplicate_inside_one_tree_fails(self):
        _write(self.bbl / "filament" / "Copy" / "again.json",
               {"type": "filament", "name": "Generic PLA @base", "instantiation": "false"})
        with self.assertRaises(ValueError) as ctx:
            build_name_index([self.bbl, self.library], "filament")
        self.assertIn("Generic PLA @base.json", str(ctx.exception))
        self.assertIn("again.json", str(ctx.exception))

    def test_bbl_name_shadows_library_name(self):
        index, shadowed = build_name_index([self.bbl, self.library], "filament")
        self.assertEqual(index["Bambu ABS @base"], self.bbl / "filament" / "Bambu ABS @base.json")
        self.assertEqual(shadowed, 2)          # Bambu ABS @base and fdm_filament_common
        flat = flatten_indexed(index, "filament", "Bambu ABS @BBL H2S")
        self.assertEqual(flat["nozzle_temperature"], ["260"])   # the BBL copy, not the library's 250
        self.assertEqual(flat["filament_density"], ["1.24"])

    def test_bbl_filament_inherits_library_base(self):
        index, _ = build_name_index([self.bbl, self.library], "filament")
        flat = flatten_indexed(index, "filament", "AliZ PLA @BBL H2S")
        self.assertEqual(flat["nozzle_temperature"], ["215"])  # from the library base
        self.assertEqual(flat["filament_vendor"], ["AliZ"])
        self.assertEqual(flat["inherits"], "")
        self.assertEqual(flat["from"], "system")
        self.assertNotIn("instantiation", flat)
        self.assertNotIn("setting_id", flat)

    def test_inheritance_loop_refused(self):
        _write(self.bbl / "filament" / "Loop" / "a.json", {"type": "filament", "name": "Loop A", "inherits": "Loop B"})
        _write(self.bbl / "filament" / "Loop" / "b.json", {"type": "filament", "name": "Loop B", "inherits": "Loop A"})
        index, _ = build_name_index([self.bbl, self.library], "filament")
        with self.assertRaises(ValueError) as ctx:
            flatten_indexed(index, "filament", "Loop A")
        self.assertIn("inheritance loop at 'Loop A'", str(ctx.exception))


class CatalogOverTheMadeUpTreeTest(unittest.TestCase):
    """The file stems and the build's log, over the catalog's made-up tree (catalog_tree.py)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="orca-catalog-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_profile_file_stem_and_collisions(self):
        self.assertEqual(profile_file_stem("0.20mm Standard @BBL H2S"), "0.20mm_Standard__BBL_H2S")
        bbl, _library = write_tree(self.tmp / "tree")
        _write(bbl / "process" / "clash.json",
               {"type": "process", "name": "0.20mm_Standard @Maker H2", "inherits": "fdm_process_common",
                "instantiation": "true", "compatible_printers": [H2_04]})
        with self.assertRaises(ValueError) as ctx:
            build(self.tmp / "tree")
        self.assertIn("0.20mm_Standard__Maker_H2", str(ctx.exception))

    def test_catalog_log_counts_and_names_each_row_of_the_table_of_layers_to_look_at(self):
        out = io.StringIO()
        print_catalog_log(build(self.tmp / "tree"), out=out)
        text = out.getvalue()
        self.assertIn("Catalog: 2 printer types, 4 printer profiles, 6 printer types and nozzles, 2 catalog "
                      "filaments of 3 filament profiles (0 own), 19 sets of Orca print settings", text)
        self.assertIn("Skipped: {'printer': 1, 'filament': 1, 'process': 1}", text)
        self.assertIn(f"layers {H2_02}: thin as Medium", text)
        self.assertIn("layers Maker A 0.4 nozzle: Medium '0.24mm Standard @Maker A', not the default "
                      "'0.26mm Strength @Maker A'", text)


OWN = "Own PLA @Maker H2"
PARENT = "Maker PLA @Maker H2"


class OwnFilamentTest(unittest.TestCase):
    """Own filament profiles over the catalog's made-up tree: a parent of the catalog, the
    settings it replaces, the name and the printers written over it, its own catalog filament
    fitting the High Flow nozzle of its printers, and every refusal naming its fault."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="orca-own-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.bbl, self.library = write_tree(self.tmp / "tree")
        self.own = self.tmp / "own"
        self.own.mkdir()

    def own_file(self, **changes):
        data = {"name": OWN, "parent": PARENT, "compatible_printers": [H2_04],
                "source": "a made-up maker's page, read Mon 2026-12-14",
                "settings": {"nozzle_temperature": ["205", "215"], "filament_flow_ratio": ["1", "0.95"],
                             "filament_id": "MKPL01"}}
        data.update(changes)
        _write(self.own / "maker.json", data)
        return data

    def catalog(self):
        return build(self.tmp / "tree", own_filaments=self.own)

    def refused(self, **changes):
        self.own_file(**changes)
        with self.assertRaises(ValueError) as ctx:
            self.catalog()
        return str(ctx.exception)

    def test_an_own_filament_profile_is_its_parent_with_the_settings_name_and_printers_written_over(self):
        own = self.own_file()
        catalog = self.catalog()
        parent = catalog["filaments"][PARENT]
        expected = {**parent, **own["settings"], "name": OWN, "compatible_printers": [H2_04]}
        self.assertEqual(catalog["filaments"][OWN], expected)
        self.assertEqual(parent["nozzle_temperature"], ["210", "215"])     # the parent is left as it was
        # Its own catalog filament, fitting the High Flow nozzle of its printers only.
        self.assertEqual(catalog["fits"][OWN], [{"printer": H2_04, "nozzle_flow": "high_flow"}])
        self.assertEqual(catalog["own"], {OWN})
        entry = next(e for e in catalog["index"]["aliases"] if e["alias"] == "Own PLA")
        self.assertEqual(entry, {"alias": "Own PLA", "file": "filament/Own_PLA.json"})
        out = self.tmp / "catalog"
        write_catalog(catalog, out)
        data = json.loads((out / entry["file"]).read_text())
        self.assertEqual({**data["shared"], **data["profiles"][OWN]["settings"]}, expected)

    def test_no_folder_or_an_empty_one_gives_the_orca_filament_profiles_only(self):
        orca_only = build(self.tmp / "tree")
        self.assertEqual(build(self.tmp / "tree", own_filaments=self.own), orca_only)
        self.assertNotIn(OWN, orca_only["filaments"])

    def test_a_setting_the_parent_lacks_is_refused_by_name(self):
        message = self.refused(settings={"filament_id": "MKPL01", "nozzle_temprature": ["210"]})
        self.assertIn(f"'nozzle_temprature' is not a setting of its parent '{PARENT}'", message)
        self.assertIn(OWN, message)

    def test_a_value_of_the_wrong_form_or_length_is_refused(self):
        for value, setting, wanted in (
                ([210, 215], "nozzle_temperature", "a list of 2 texts"),
                ("210", "nozzle_temperature", "a list of 2 texts"),
                (["1"], "filament_flow_ratio", "a list of 2 texts"),
                (["1", "0.98", "0.98"], "filament_flow_ratio", "a list of 2 texts"),
                (["MKPL01"], "filament_id", "a text")):
            with self.subTest(setting=setting, value=value):
                settings = {"filament_id": "MKPL01", setting: value}
                message = self.refused(settings=settings)
                self.assertIn(f"'{setting}' must be {wanted}, as in its parent", message)

    def test_a_value_equal_to_the_parents_is_refused(self):
        message = self.refused(settings={"filament_id": "MKPL01", "filament_flow_ratio": ["0.98", "0.95"]})
        self.assertIn("'filament_flow_ratio' equals its parent's value", message)

    def test_the_name_of_an_orca_filament_profile_or_catalog_filament_is_refused(self):
        message = self.refused(name="Plain PETG @Maker H2")
        self.assertIn("'Plain PETG @Maker H2' is the name of an Orca filament profile", message)
        message = self.refused(name="Maker PLA @Maker H2 own")
        self.assertIn("'Maker PLA' is a catalog filament of Orca's", message)

    def test_the_filament_id_of_an_orca_filament_profile_is_refused(self):
        message = self.refused(settings={"nozzle_temperature": ["205", "215"], "filament_id": "PLP00"})
        self.assertIn("filament_id 'PLP00' is the id of the Orca filament profile 'Plain PETG @Maker H2'", message)
        # Left out, the id is the parent's own, an Orca filament profile's too.
        message = self.refused(settings={"nozzle_temperature": ["205", "215"]})
        self.assertIn("filament_id 'MKP00' is the id of the Orca filament profile", message)

    def test_a_missing_parent_is_refused(self):
        for parent in ("No Such PLA @Maker H2", "Maker PLA @base"):    # nowhere; in the tree, not the catalog
            with self.subTest(parent=parent):
                message = self.refused(parent=parent)
                self.assertIn(f"its parent '{parent}' is not a filament profile of the catalog", message)

    def test_a_printer_the_parent_does_not_fit_at_its_high_flow_nozzle_is_refused(self):
        # The 0.2 mm nozzle is standard only; the A is no printer of the parent.
        for printer in (H2_02, "Maker A 0.4 nozzle"):
            with self.subTest(printer=printer):
                message = self.refused(compatible_printers=[H2_04, printer])
                self.assertIn(f"its parent '{PARENT}' does not fit the printer '{printer}'", message)
        self.own_file(compatible_printers=[H2_04, H2_06])
        self.assertEqual(len(self.catalog()["fits"][OWN]), 2)

    def test_a_file_missing_a_field_or_holding_an_unknown_one_is_refused(self):
        data = self.own_file()
        del data["source"]
        _write(self.own / "maker.json", data)
        with self.assertRaises(ValueError) as ctx:
            self.catalog()
        self.assertIn("maker.json", str(ctx.exception))
        self.assertIn("source", str(ctx.exception))
        self.assertIn("'sources'", self.refused(sources="x"))
        self.assertIn("'name' is written from the file's own field", self.refused(
            settings={"filament_id": "MKPL01", "name": "Other"}))

    def test_each_fault_of_a_field_is_refused_naming_the_file_and_the_fault(self):
        settings = {"nozzle_temperature": ["205", "215"], "filament_id": "MKPL01"}
        for changes, fault in (
                ({"name": ""}, "its name is empty"),
                ({"name": "   "}, "its name is empty"),
                ({"name": 7}, "'name' must be a text"),
                ({"parent": [PARENT]}, "'parent' must be a text"),
                ({"source": None}, "'source' must be a text"),
                ({"settings": []}, "'settings' must be an object"),
                ({"compatible_printers": H2_04}, "'compatible_printers' must be a list of texts"),
                ({"compatible_printers": [H2_04, 4]}, "'compatible_printers' must be a list of texts"),
                ({"compatible_printers": []}, "'compatible_printers' is empty"),
                ({"compatible_printers": [H2_04, H2_04]}, f"'compatible_printers' names '{H2_04}' twice"),
                ({"settings": {**settings, "filament_id": ""}}, "its filament_id is empty"),
                ({"settings": {**settings, "filament_id": "  "}}, "its filament_id is empty"),
                # The relay compares ids after trimming and upper-casing.
                ({"settings": {**settings, "filament_id": " plp00 "}},
                 "filament_id ' plp00 ' is the id of the Orca filament profile 'Plain PETG @Maker H2'"),
                ({"settings": {**settings, "inherits": "Generic PLA"}},
                 "'inherits' is written by the build, not a replaced setting"),
                ({"settings": {**settings, "from": "User"}},
                 "'from' is written by the build, not a replaced setting"),
                ({"settings": {**settings, "type": "process"}},
                 "'type' is written by the build, not a replaced setting")):
            with self.subTest(changes=changes):
                message = self.refused(**changes)
                self.assertIn("maker.json", message)
                self.assertIn(fault, message)

    def test_a_file_that_is_not_a_json_object_is_refused_naming_the_file(self):
        for text, fault in (("{not json", "not JSON"), ("[1, 2]", "not a JSON object"),
                            ('"Maker PLA"', "not a JSON object")):
            with self.subTest(text=text):
                (self.own / "maker.json").write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError) as ctx:
                    self.catalog()
                self.assertIn("maker.json", str(ctx.exception))
                self.assertIn(fault, str(ctx.exception))


class CheckedInOwnFilamentTest(unittest.TestCase):
    """The own filament profiles checked in, held to the checked-in catalog from the files alone:
    no value of an own filament profile is typed again here."""

    def test_every_own_filament_profile_is_its_parents_catalog_profile_with_the_own_file_written_over(self):
        from penguin_slice.catalog import Catalog
        catalog = Catalog.load(CATALOG_OUT)
        own_files = sorted(OWN_FILAMENT_DIR.glob("*.json"))
        self.assertTrue(own_files)
        for path in own_files:
            own = json.loads(path.read_text())
            with self.subTest(own=own["name"]):
                parent = catalog.filament_profile(own["parent"])
                self.assertEqual(catalog.filament_profile(own["name"]),
                                 {**parent, **own["settings"], "name": own["name"],
                                  "compatible_printers": own["compatible_printers"]})
                self.assertEqual(catalog.fit_entries(own["name"]),
                                 [{"printer": p, "nozzle_flow": "high_flow"} for p in own["compatible_printers"]])


class PrintAuditTest(unittest.TestCase):
    def test_audit_lists_the_variant_values_that_differ(self):
        variants = ["Direct Drive Standard", EXTRUDER_VARIANT]
        profiles = {
            "printer": {"name": "M", "nozzle_diameter": ["0.6"], "nozzle_type": ["hardened_steel"],
                        "nozzle_volume_type": ["High Flow"], "nozzle_volume": ["145", "148"],
                        "curr_bed_type": "Textured PEI Plate", "printer_extruder_variant": variants},
            "filament": {"name": "F", "filament_type": ["PETG"], "filament_max_volumetric_speed": ["12", "12"],
                         "nozzle_temperature": ["250", "255"], "nozzle_temperature_initial_layer": ["250", "255"],
                         "filament_flow_ratio": ["0.95"], "textured_plate_temp": ["70"],
                         "textured_plate_temp_initial_layer": ["70"], "filament_extruder_variant": variants},
            "process": {"name": "P", "layer_height": "0.24", "initial_layer_print_height": "0.3",
                        "print_extruder_variant": variants},
        }
        out = io.StringIO()
        print_audit(profiles, {"printer": {}, "filament": {}, "process": {}}, 1, out=out)
        text = out.getvalue()
        self.assertIn(f"Selected variant: {EXTRUDER_VARIANT} (index 1)", text)
        self.assertIn("printer.nozzle_volume: ['145', '148'] -> 148", text)
        self.assertIn("filament.nozzle_temperature: ['250', '255'] -> 255", text)
        self.assertNotIn("filament_max_volumetric_speed:", text)       # the same for both nozzles

    def test_check_selection_refuses_a_machine_without_the_choices(self):
        variants = ["Direct Drive Standard", EXTRUDER_VARIANT]
        good = {"printer": {"name": "M", "extruder_type": ["Direct Drive"], "nozzle_volume_type": ["High Flow"],
                            "printer_extruder_variant": variants},
                "filament": {"name": "F", "filament_extruder_variant": variants},
                "process": {"name": "P", "print_extruder_variant": variants}}
        self.assertEqual(check_selection(good), 1)
        for key, value, message in (("nozzle_volume_type", ["Standard"], "does not select the nozzle volume type"),
                                    ("extruder_type", ["Bowden"], "extruder_type is ['Bowden']")):
            profiles = json.loads(json.dumps(good))
            profiles["printer"][key] = value
            with self.assertRaises(ValueError) as ctx:
                check_selection(profiles)
            self.assertIn(message, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
