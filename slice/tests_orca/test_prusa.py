"""The Prusa MK3S+ with the real Orca: each PETG profile of the built-in default slices the sample
part for it, worked out as the page does (the table of layers, the filament changes of the
standard nozzle), through the HTTP interface.

Protects: what no fake shows, that Orca takes this maker's profiles with what the catalog's
build wrote into them, and that the G-code heats the plate and the nozzle to PETG's values."""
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
    path = tmp_path / summary["file"]
    path.write_bytes(data)
    with zipfile.ZipFile(path) as zf:
        gcode = zf.read("Metadata/plate_1.gcode").decode("ascii")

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
