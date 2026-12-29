"""Prusa printers with the real Orca, through the HTTP interface: each PETG profile of the built-in
default slices the sample part for the MK3S+, worked out as the page does (the table of layers, the
filament changes of the standard nozzle), and the G-code of an XL and of a High Flow nozzle says
what the printer compares before it starts.

Protects: what no fake shows, that Orca takes this maker's profiles with what the catalog's
build wrote into them, and that the G-code heats the plate and the nozzle to PETG's values."""
import io
import json
import re
import zipfile

import pytest

from helpers import CONTRACTS
from penguin_slice.catalog import load_catalog
from penguin_slice.slicer import SAMPLE_STL
from test_catalog_nozzles import sample_plate
from test_filament_changes import resolved
from test_orca import through_the_http_interface

PRINTER = "Prusa MK3S+ 0.4 nozzle"
DEFAULT_2 = json.loads((CONTRACTS / "examples" / "configuration-default-2.json").read_text())
PROFILES = [(f["name"], p) for f in DEFAULT_2["filaments"] if f["catalog_filament"] == "Generic PETG"
            for p in f["profiles"]]


def _gcode(data):
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        return zf.read("Metadata/plate_1.gcode").decode("ascii")


@pytest.mark.parametrize("filament, profile", PROFILES, ids=[f"{f}-{p['name']}" for f, p in PROFILES])
def test_each_built_in_petg_profile_slices_for_the_mk3s_plus(tmp_path, filament, profile):
    layers = load_catalog().layers["rows"][PRINTER]
    configuration = {**sample_plate(PRINTER, "standard", f"Generic PETG @{PRINTER}", layers[profile["layers"]]),
                     "overrides": profile["overrides"],
                     "filament_overrides": resolved(profile["filament_overrides"], "standard")}
    _stages, report, data, summary = through_the_http_interface(tmp_path / "work", configuration,
                                                                 [SAMPLE_STL.read_bytes()])
    assert report["state"] == "done", report
    assert summary["warnings"] == []
    assert summary["printer_file"] == "gcode"
    gcode = _gcode(data)

    def temperatures(command):
        """Every temperature the G-code sets with `command`, in order, but for the end's 0."""
        return [int(t) for t in re.findall(rf"^{command} S(\d+)", gcode, re.MULTILINE) if t != "0"]
    assert set(temperatures("M1[49]0")) == {85}
    nozzle = temperatures("M10[49]")
    assert (nozzle[0], nozzle[-1]) == (230, 230 if filament == "G-Flex PETG" else 240)
    assert set(nozzle) == {nozzle[0], nozzle[-1]}
    # the comments the layer preview reads (wizard/src/preview/gcode.js), of other names than a Bambu Lab printer's
    for comment in (";LAYER_CHANGE\n;Z:", ";HEIGHT:", ";TYPE:Outer wall\n", ";WIDTH:"):
        assert f"\n{comment}" in gcode, comment


@pytest.mark.parametrize("printer, flow, filament, material, lines", [
    ("Prusa XL 0.4 nozzle", "standard", "Generic TPU @Prusa XL 0.4 nozzle", "TPU",
     ['M862.3 P "XL"', "M862.5 P2 ", 'M862.6 P"Input shaper"', "M862.1 P0.4", "; filament_type = FLEX"]),
    ("Prusa CORE One HF 0.6 nozzle", "high_flow", "Bambu PLA Basic @CORE One HF 0.6", "PLA",
     ['M862.3 P "COREONE"', "M862.1 P0.6 A0 F1", "; filament_type = PLA"]),
])
def test_the_g_code_says_what_the_printer_compares(tmp_path, printer, flow, filament, material, lines):
    catalog = load_catalog()
    area = catalog.printer(printer)["usable_area"]
    configuration = sample_plate(printer, flow, filament, catalog.layers["rows"][printer]["medium"])
    for instance in configuration["instances"]:
        instance["x"], instance["y"] = (max(corner[axis] for corner in area) / 2 for axis in (0, 1))
    _stages, report, data, summary = through_the_http_interface(tmp_path / "work", configuration,
                                                                 [SAMPLE_STL.read_bytes()])
    assert report["state"] == "done", report
    assert (summary["material"], summary["nozzle_flow"], summary["printer_file"]) == (material, flow, "gcode")
    gcode = _gcode(data)
    assert [line for line in lines if f"\n{line}" not in gcode] == []
