"""A plate configuration's build plate with the real Orca, through the HTTP interface.

Protects what no fake shows: that Orca takes the bed temperature, the height correction of the
printer's start G-code (`G29.1`) and its own word (`bed_type`) from the build plate the slice
service writes into the printer profile."""
import json
import re
import zipfile

import pytest

from penguin_slice.slicer import SAMPLE_STL
from test_catalog_nozzles import sample_plate
from test_orca import through_the_http_interface

CORRECTION = re.compile(r"^ *G29\.1 Z(-?[\d.]+) ; for", re.MULTILINE)
BED = re.compile(r"^M190 S(\d+)", re.MULTILINE)
P1P = ("Bambu Lab P1P 0.4 nozzle", "standard", "Generic PETG @BBL P1P", "0.20mm Standard @BBL P1P")
H2S = ("Bambu Lab H2S 0.4 nozzle", "standard", "Generic PLA @BBL H2S", "0.20mm Standard @BBL H2S")


@pytest.mark.parametrize("profiles, build_plate, bed, correction", [
    (P1P, None, "80", ["-0.04"]), (P1P, "eng_plate", "70", []),
    (H2S, None, "55", ["-0.01"]), (H2S, "supertack_plate", "45", []),
])
def test_the_build_plate_sets_the_bed_temperature_and_the_height_correction(tmp_path, profiles, build_plate, bed,
                                                                            correction):
    configuration = sample_plate(*profiles) | ({"build_plate": build_plate} if build_plate else {})
    _stages, report, data, summary = through_the_http_interface(tmp_path / "work", configuration,
                                                                [SAMPLE_STL.read_bytes()])
    assert report["state"] == "done", report
    path = tmp_path / "sliced.3mf"
    path.write_bytes(data)
    with zipfile.ZipFile(path) as zf:
        gcode = zf.read("Metadata/plate_1.gcode").decode()
        word = json.loads(zf.read("Metadata/plate_1.json"))["bed_type"]
    assert (BED.findall(gcode)[0], CORRECTION.findall(gcode)) == (bed, correction)
    assert summary["build_plate"] == word == (build_plate or "textured_plate")
