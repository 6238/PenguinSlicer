"""Nested parts with the real Orca: the spacing rule measures shadows (contracts/plate-configuration.md,
"The spacing rule: shadows"), so instances nested by hand pass the placement check, and the
pinned Orca must slice what it passes.

Each shared plate of nested parts that just passes (contracts/examples/placement/, every
shadow 0.01 mm over its figure) goes through the HTTP interface with the real Orca and must
come back as a sliced file of both instances; and two of the real Elevator Block Tops nested
like bricks, their shadows 12.01 mm apart with supports on (the tightest nest
docs/orchestration/phase-2-feedback/records/measure-nesting.md measured with no support
touching the other part), pass and slice, while 11.99 mm apart they are refused before Orca
runs.

Protects: plate.SPACING_MM and SPACING_SUPPORTS_MM measured on shadows. A new Orca that
refuses nested instances the rule passes fails here, not in front of a user.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

import frc_parts
from helpers import CONTRACTS, Parts
from penguin_slice.errors import error_report
from penguin_slice.service import PlateConfigurationRefused
from test_orca import through_the_http_interface

PLACEMENT = CONTRACTS / "examples" / "placement"
PARTS = CONTRACTS / "examples" / "parts"
NESTED_PASSING = ["nested-pass.json", "nested-supports-pass.json", "ring-pass.json", "overhang-pass.json"]
TRIALS = Path(__file__).resolve().parent.parent / "trials" / "nesting"


def parts_of(configuration):
    by_hash = {hashlib.sha256(p.read_bytes()).hexdigest(): p.read_bytes() for p in PARTS.glob("*.stl")}
    return [by_hash[part["sha256"]] for part in configuration["parts"].values()]


@pytest.mark.parametrize("name", NESTED_PASSING)
def test_each_nested_plate_that_just_passes_slices(tmp_path, name):
    configuration = json.loads((PLACEMENT / name).read_text())["plate_configuration"]
    stages, report, data, summary = through_the_http_interface(tmp_path, configuration, parts_of(configuration))
    print(f"\n[orca] {name}: {report['state']}, warnings {(summary or {}).get('warnings')}")
    assert report["state"] == "done", report
    assert data and summary["instances"] == len(configuration["instances"])


def bricked_tops(gap):
    """Two Elevator Block Tops nested like bricks, their shadows `gap` apart, supports on."""
    if str(TRIALS) not in sys.path:
        sys.path.insert(0, str(TRIALS))
    import measure_nesting
    placed = measure_nesting.plate_real_brick("elevator-block-top", gap)
    configuration = frc_parts.plate_configuration(
        [frc_parts.instance(ref, x, y, angle) for _, ref, _, angle, x, y in placed])
    configuration["overrides"] = {"enable_support": "1", "support_type": "tree(auto)"}
    return configuration


def test_two_real_blocks_nested_12_mm_apart_with_supports_slice(tmp_path):
    configuration = bricked_tops(12.01)
    stages, report, data, summary = through_the_http_interface(tmp_path, configuration,
                                                               frc_parts.files_for(configuration))
    print(f"\n[orca] bricked Tops 12.01 mm, supports on: {report['state']}, warnings {(summary or {}).get('warnings')}")
    assert report["state"] == "done", report
    assert data and summary["instances"] == 2


def test_two_real_blocks_nested_under_12_mm_apart_with_supports_are_refused(tmp_path):
    configuration = bricked_tops(11.99)
    parts = Parts(tmp_path)
    for data in frc_parts.files_for(configuration):
        parts.add(data)
    with pytest.raises(PlateConfigurationRefused) as refused:
        parts.read(configuration)
    report = error_report(refused.value)
    assert report["code"] == "slice.placement_too_close"
    assert (report["where"]["instance"], report["where"]["other_instance"]) == \
        ("Elevator_Block_Top #1", "Elevator_Block_Top #2")
