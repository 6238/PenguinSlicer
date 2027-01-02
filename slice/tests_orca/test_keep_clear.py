"""The area a printer keeps clear, with the real Orca: a part just outside the margin of the
P1S's front left corner slices, and one on that corner is refused by Orca itself.

Protects: what no fake shows, that Orca refuses the area its printer profile names and nothing
beside it, so the placement check refuses no plate Orca would slice but for the 3 mm margin,
and lets through none that Orca refuses for the corner."""
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import service
from test_nested_plates import parts_of
from test_orca import through_the_http_interface

PASSING = json.loads((CONTRACTS / "examples" / "placement" / "keep-clear-pass.json").read_text())[
    "plate_configuration"]


def sliced(work, configuration):
    _stages, report, data, _summary = through_the_http_interface(work, configuration, parts_of(configuration))
    return report, data


@pytest.mark.parametrize("supports", ["0", "1"])
def test_a_part_just_beside_the_corner_slices(tmp_path, supports):
    report, data = sliced(tmp_path, {**PASSING, "overrides": {"enable_support": supports}})
    assert report["state"] == "done", report
    assert data


def test_orca_refuses_a_part_on_the_corner(tmp_path, monkeypatch):
    """The placement check is told of no corner, so the plate reaches Orca."""
    whole_plate = service.plate_from_printer
    monkeypatch.setattr(service, "plate_from_printer", lambda *args: {
        key: value for key, value in whole_plate(*args).items() if key != "keep_clear"})
    on_it = {**PASSING, "instances": [{**PASSING["instances"][0], "x": 25.0, "y": 25.0}]}
    report, data = sliced(tmp_path, on_it)
    assert report["state"] == "failed" and data is None, report
    print(f"\n[orca] {report['error']}")
    assert "exclusion area" in json.dumps(report["error"])
