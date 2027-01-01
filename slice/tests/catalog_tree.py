"""A made-up Orca profile tree for the catalog's build (scripts/flatten_orca_profiles.py):
three models of a made-up maker, every case the build's rules name.

- "Maker H2": two flows, nozzles 0.2 (standard only), 0.4 and 0.6 mm, 340 x 320 x 340 mm.
- "Maker A": standard only, one 0.4 mm nozzle; its main extruder's area (180 x 180 x 180 mm)
  is smaller than its printable area, and its default Orca print settings are a "Strength" set.
- "Maker D": two nozzles (TWO), left out with its own filament profile and Orca print settings.

The Orca print settings of the H2's 0.4 mm nozzle are more than three, with other family words,
a tie at 0.20 mm, a "High Quality" and a "Strength" set and one set for the standard nozzle
only; its 0.6 mm nozzle has exactly three with the default the thickest; its 0.2 mm nozzle two.
"""
import json
from pathlib import Path

STD, HF = "Direct Drive Standard", "Direct Drive High Flow"
H2_02, H2_04, H2_06 = "Maker H2 0.2 nozzle", "Maker H2 0.4 nozzle", "Maker H2 0.6 nozzle"
A_04, D_04 = "Maker A 0.4 nozzle", "Maker D 0.4 nozzle"
TWO = ("Maker D",)
ORCA_VERSION = "9.9.9"


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def machine(name, **fields):
    return {"type": "machine", "name": name, "from": "system", "instantiation": "true", "setting_id": "GM0", **fields}


def filament(name, compatible, **fields):
    return {"type": "filament", "name": name, "from": "system", "instantiation": "true", "setting_id": "GF0",
            "compatible_printers": compatible, **fields}


def process(name, compatible, height, **fields):
    return {"type": "process", "name": name, "from": "system", "instantiation": "true", "inherits": "fdm_process_common",
            "layer_height": height, "compatible_printers": compatible, **fields}


H2_04_PROCESSES = {
    "0.08mm High Quality @Maker H2": "0.08", "0.12mm Optimal @Maker H2": "0.12",
    "0.16mm Standard @Maker H2": "0.16", "0.20mm Balanced Quality @Maker H2": "0.20",
    "0.20mm Standard @Maker H2": "0.20", "0.20mm Strength @Maker H2": "0.20",
    "0.24mm Draft @Maker H2": "0.24", "0.28mm Extra Draft @Maker H2": "0.28",
}
H2_06_PROCESSES = {"0.18mm Balanced Quality @Maker H2 0.6 nozzle": "0.18",
                   "0.24mm Balanced Quality @Maker H2 0.6 nozzle": "0.24",
                   "0.30mm Standard @Maker H2 0.6 nozzle": "0.30"}
H2_02_PROCESSES = {"0.08mm High Quality @Maker H2 0.2 nozzle": "0.08",
                   "0.10mm Standard @Maker H2 0.2 nozzle": "0.10",
                   "0.12mm Balanced Quality @Maker H2 0.2 nozzle": "0.12"}
A_PROCESSES = {"0.18mm Fine @Maker A": "0.18", "0.24mm Standard @Maker A": "0.24",
               "0.26mm Strength @Maker A": "0.26", "0.28mm Standard @Maker A": "0.28",
               "0.32mm Draft @Maker A": "0.32"}


def write_tree(root):
    """Write the tree under `root`: (the BBL tree, the filament library beside it)."""
    root = Path(root)
    bbl, library = root / "BBL", root / "OrcaFilamentLibrary"
    _write(bbl / "machine" / "fdm_machine_common.json", {
        "type": "machine", "name": "fdm_machine_common", "from": "system", "instantiation": "false",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"], "printable_height": "250", "gcode_flavor": "marlin",
        "extruder_type": ["Direct Drive"], "master_extruder_id": "1", "extruder_printable_area": [],
        "extruder_printable_height": [], "nozzle_volume": ["100"]})
    _write(bbl / "machine" / f"{H2_04}.json", machine(
        H2_04, inherits="fdm_machine_common", printer_model="Maker H2", nozzle_diameter=["0.4"],
        printer_extruder_variant=[STD, HF], printable_area=["0x0", "340x0", "340x320", "0x320"],
        printable_height="340", default_print_profile="0.20mm Standard @Maker H2", nozzle_volume=["145", "148"]))
    _write(bbl / "machine" / f"{H2_02}.json", machine(
        H2_02, inherits=H2_04, nozzle_diameter=["0.2"], default_print_profile="0.10mm Standard @Maker H2 0.2 nozzle"))
    _write(bbl / "machine" / f"{H2_06}.json", machine(
        H2_06, inherits=H2_04, nozzle_diameter=["0.6"], default_print_profile="0.30mm Standard @Maker H2 0.6 nozzle"))
    _write(bbl / "machine" / f"{A_04}.json", machine(
        A_04, inherits="fdm_machine_common", printer_model="Maker A", nozzle_diameter=["0.4"],
        printer_extruder_variant=[STD], extruder_printable_area=["0x0,180x0,180x180,0x180"],
        extruder_printable_height=["180"], default_print_profile="0.26mm Strength @Maker A"))
    _write(bbl / "machine" / f"{D_04}.json", machine(
        D_04, inherits="fdm_machine_common", printer_model="Maker D", nozzle_diameter=["0.4", "0.4"],
        extruder_type=["Direct Drive", "Direct Drive"], master_extruder_id="2",
        printer_extruder_variant=[STD, HF, STD, HF], default_print_profile="0.20mm Standard @Maker D"))

    _write(bbl / "machine" / "Maker A.json", {"type": "machine_model", "name": "Maker A",
                                               "not_support_bed_type": "Smooth Cool Plate;Engineering Plate"})

    _write(bbl / "filament" / "fdm_filament_common.json", {
        "type": "filament", "name": "fdm_filament_common", "from": "system", "instantiation": "false",
        "filament_type": ["PLA"], "nozzle_temperature": ["200"], "filament_density": ["1.24"]})
    _write(bbl / "filament" / "Maker" / "Maker PLA @base.json", {
        "type": "filament", "name": "Maker PLA @base", "inherits": "fdm_filament_common", "from": "system",
        "instantiation": "false", "filament_vendor": ["Maker"], "filament_id": "MKP00",
        "nozzle_temperature": ["210", "215"], "filament_extruder_variant": [STD, HF]})
    _write(bbl / "filament" / "Maker" / "Maker PLA @Maker H2.json", filament(
        "Maker PLA @Maker H2", [H2_02, H2_04, H2_06, D_04], inherits="Maker PLA @base",
        filament_flow_ratio=["0.98", "0.95"]))
    _write(bbl / "filament" / "Maker" / "Maker PLA @Maker A.json", filament(
        "Maker PLA @Maker A", [A_04], inherits="Maker PLA @base", filament_extruder_variant=[STD],
        nozzle_temperature=["212"]))
    _write(bbl / "filament" / "Plain PETG @Maker H2.json", filament(
        "Plain PETG @Maker H2", [H2_04], inherits="fdm_filament_common", filament_type=["PETG"],
        filament_vendor=["Plain"], filament_id="PLP00", filament_extruder_variant=[STD], nozzle_temperature=["240"]))
    _write(bbl / "filament" / "Duo PLA @Maker D.json", filament(
        "Duo PLA @Maker D", [D_04], inherits="Maker PLA @base"))
    _write(library / "filament" / "Lib PLA @System.json", {
        "type": "filament", "name": "Lib PLA @System", "from": "system", "instantiation": "true",
        "compatible_printers": [], "filament_type": ["PLA"]})

    _write(bbl / "process" / "fdm_process_common.json", {
        "type": "process", "name": "fdm_process_common", "from": "system", "instantiation": "false",
        "layer_height": "0.2", "wall_loops": "2", "print_extruder_variant": [STD, HF],
        "outer_wall_speed": ["200", "200"]})
    for names, printer in ((H2_04_PROCESSES, H2_04), (H2_06_PROCESSES, H2_06), (H2_02_PROCESSES, H2_02)):
        for name, height in names.items():
            _write(bbl / "process" / f"{name}.json", process(name, [printer], height))
    _write(bbl / "process" / "0.16mm Standard @Maker H2.json", process(
        "0.16mm Standard @Maker H2", [H2_04], "0.16", print_extruder_variant=[STD], outer_wall_speed=["200"]))
    _write(bbl / "process" / "0.30mm Standard @Maker H2 0.6 nozzle.json", process(
        "0.30mm Standard @Maker H2 0.6 nozzle", [H2_06], "0.30", outer_wall_speed=["200", "300"]))
    for name, height in A_PROCESSES.items():
        _write(bbl / "process" / f"{name}.json", process(name, [A_04], height, print_extruder_variant=[STD],
                                                          outer_wall_speed=["150"]))
    _write(bbl / "process" / "0.20mm Standard @Maker D.json", process("0.20mm Standard @Maker D", [D_04], "0.20"))
    return bbl, library


def build(root, **kwargs):
    """The catalog of the made-up tree written under `root`."""
    return build_from(*write_tree(root), **kwargs)


def build_from(bbl, library, **kwargs):
    """The catalog of a made-up tree already written."""
    from flatten_orca_profiles import build_catalog
    kwargs.setdefault("two_nozzle_models", TWO)
    kwargs.setdefault("other_printers", ())
    kwargs.setdefault("orca_version", ORCA_VERSION)
    return build_catalog(bbl, library, **kwargs)
