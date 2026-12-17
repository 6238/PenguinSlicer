"""The wider catalog with the real Orca: a printer type and nozzle other than the H2S's 0.6 mm
High Flow one sliced through the HTTP interface, the summary naming the nozzle and the printer
type, and Orca slicing with the flow the plate configuration chose.

Protects: what no fake shows, that Orca takes a printer profile assembled for a flow (its
`nozzle_volume_type` written by the slice service) and slices for that nozzle: the H2S's 0.4 mm
standard nozzle (the owner's) and the A1's 0.4 mm nozzle (a model of one flow)."""
import json
import zipfile

import pytest

from helpers import PLATE_ID, SUBMISSION_ID, sha256
from penguin_slice.slicer import SAMPLE_STL
from test_orca import through_the_http_interface


def sample_plate(printer, flow, filament, process):
    data = SAMPLE_STL.read_bytes()
    return {"plate_id": PLATE_ID, "submission_id": SUBMISSION_ID,
            "parts": {"s": {"name": "Sample", "sha256": sha256(data), "units": "mm"}},
            "instances": [{"ref": "s", "orientation": "+z", "angle": 0, "x": 120.0, "y": 120.0}],
            "printer": printer, "nozzle_flow": flow, "filament": filament, "process": process, "overrides": {}}


def sliced(tmp_path, configuration):
    """(summary, the settings Orca sliced with) of one slice through the HTTP interface."""
    _stages, report, data, summary = through_the_http_interface(tmp_path / "work", configuration,
                                                                 [SAMPLE_STL.read_bytes()])
    assert report["state"] == "done", report
    path = tmp_path / summary["file"]
    path.write_bytes(data)
    with zipfile.ZipFile(path) as zf:
        return summary, json.loads(zf.read("Metadata/project_settings.config"))


@pytest.mark.parametrize("printer, flow, filament, process, model, variant", [
    ("Bambu Lab H2S 0.4 nozzle", "standard", "Generic PETG @BBL H2S", "0.20mm Standard @BBL H2S", "Bambu Lab H2S",
     "Standard"),
    ("Bambu Lab A1 0.4 nozzle", "standard", "Generic PLA @BBL A1", "0.20mm Standard @BBL A1", "Bambu Lab A1",
     "Standard"),
])
def test_a_printer_type_and_nozzle_of_the_wider_catalog_slices(tmp_path, printer, flow, filament, process, model,
                                                               variant):
    summary, settings = sliced(tmp_path, sample_plate(printer, flow, filament, process))
    assert (summary["nozzle_diameter_mm"], summary["nozzle_flow"], summary["printer_model"]) == (0.4, flow, model)
    assert settings["nozzle_volume_type"] == [variant]
    assert settings["printer_settings_id"] in (printer, [printer])
