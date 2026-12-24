"""What a raft changes in the slice service's own checks (slice/README-details.md, "Rafts"):
how far it lifts an instance, the height and the room it leaves, and a part on an edge over a
raft. The shared plates `spacing-raft-*` and `height-raft-*` hold the two placement rules."""
import json

import pytest

from helpers import box_stl, install_fake_orca, part_entry
from penguin_slice import plate, slicer
from penguin_slice.errors import error_report
from penguin_slice.mesh import MeshError
from penguin_slice.print_config import raft_lift_mm
from penguin_slice.service import PlateConfigurationRefused
from penguin_slice.slicer import DEFAULT_PROFILES, SliceProfiles, default_printer_profile
from test_errors import ON_AN_EDGE, SPACED, TWO, Scene, plate_configuration

RAFT = {"enable_support": "0", "raft_layers": "3"}


@pytest.fixture
def scene(tmp_path, monkeypatch):
    return Scene(tmp_path, monkeypatch)


# (the process profile's values, the overrides, the nozzle, the lift the pinned Orca's G-code showed)
SEEN = [
    ({"layer_height": "0.1", "initial_layer_print_height": "0.1"}, {}, "0.2", 0.5),
    ({"layer_height": "0.2", "initial_layer_print_height": "0.2"}, {"raft_contact_distance": "0.2"}, "0.4", 1.0),
    ({"layer_height": "0.24", "initial_layer_print_height": "0.3"}, {}, "0.6", 1.3),
    ({"layer_height": "0.4", "initial_layer_print_height": "0.4"}, {"raft_contact_distance": "0.2"}, "0.8", 1.8),
    ({"layer_height": "0.24", "initial_layer_print_height": "0.3"}, {"support_top_z_distance": "0"}, "0.6", 1.2),
]


@pytest.mark.parametrize("own, overrides, nozzle, lift", SEEN)
def test_a_raft_of_three_layers_lifts_an_instance_as_orca_was_seen_to(tmp_path, own, overrides, nozzle, lift):
    process = tmp_path / "process.json"
    process.write_text(json.dumps({"raft_layers": "0", "raft_contact_distance": "0.1", **own}))
    profiles = SliceProfiles(DEFAULT_PROFILES.printer, DEFAULT_PROFILES.filament, process)
    printer = {"nozzle_diameter": [nozzle]}
    assert raft_lift_mm(profiles, {"raft_layers": "3", **overrides}, printer) == pytest.approx(lift)
    assert raft_lift_mm(profiles, overrides, printer) == 0


def test_a_raft_the_process_profile_carries_is_a_raft_too(tmp_path):
    process = tmp_path / "process.json"
    process.write_text(json.dumps({"raft_layers": "1", "initial_layer_print_height": "0.3"}))
    profiles = SliceProfiles(DEFAULT_PROFILES.printer, DEFAULT_PROFILES.filament, process)
    assert raft_lift_mm(profiles, {}, {"nozzle_diameter": ["0.6"]}) == pytest.approx(0.4)
    assert raft_lift_mm(profiles, {"raft_layers": "0"}, {"nozzle_diameter": ["0.6"]}) == 0


def test_the_plate_with_a_raft_is_lower_by_the_lift_and_its_instances_further_apart():
    off = plate.plate_from_printer(default_printer_profile(), raft_lift=1.3)
    on = plate.plate_from_printer(default_printer_profile(), supports=True, raft_lift=1.3)
    assert (off["height"], off["spacing"], off["raft"]) == (338.7, plate.SPACING_RAFT_MM, True)
    assert (on["height"], on["spacing"], on["raft"]) == (338.7, plate.SPACING_SUPPORTS_MM, True)
    tall = {"p": {"name": "Post", "footprints": {"+z": {"hull": [[0, 0], [9, 0], [9, 9]], "height": 339,
                                                       "offset": [0, 0, 0]}}}}
    at = [{"ref": "p", "orientation": "+z", "angle": 0, "x": 100.0, "y": 100.0}]
    assert [p["message"] for p in plate.check_placement(at, tall, off)] == [
        "Post #1 is taller than the printer can print on a raft (338.7 mm)."]


def test_two_instances_too_close_for_their_rafts_are_refused_before_orca_runs(scene):
    apart_7 = [TWO[0], dict(TWO[1], x=77.0)]            # 20 mm boxes, footprints 7 mm apart
    with pytest.raises(PlateConfigurationRefused) as caught:
        scene.read(plate_configuration(instances=apart_7, overrides=RAFT))
    report = error_report(caught.value)
    assert (report["code"], report["action"]) == ("slice.placement_too_close", "arrange")
    assert report["message"] == "Box #1 and Box #2 are closer than 8 mm, the room rafts need between instances."
    assert report["remedy"] == ("Spread the instances out (or press Arrange), choose another Bed adhesion than Raft, "
                                "or remove some and print them later; then slice again.")
    scene.read(plate_configuration(instances=SPACED, overrides=RAFT))                       # 10 mm


def test_a_part_that_would_fit_the_printer_but_for_the_raft_says_so(scene):
    tall = box_stl(330, 310, 339.5)
    scene.upload(tall)
    data = plate_configuration(instances=[dict(TWO[0], x=170.0, y=160.0)], overrides=RAFT)
    data["parts"]["box"] = part_entry("Box", tall)
    with pytest.raises(MeshError) as caught:
        scene.read(data)
    report = error_report(caught.value)
    assert report["code"] == "slice.part_too_large"
    assert "larger than the printer can print on a raft in any orientation (340.0 x 320.0 x 338.7 mm)" in \
        report["message"]


class TestAnEdgeOnARaft:
    """Orca prints the raft under a part on its edge, then finds nothing in the part's own
    first layers, and says "empty layer between ..." with heights that count the raft."""

    def slice(self, scene, layers):
        install_fake_orca(scene.tmp, scene.monkeypatch, "empty_layers")        # a gap from 9.9 mm
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance], overrides=dict(RAFT, raft_layers=layers)))
        return error_report(caught.value)

    def test_a_gap_in_the_raft_itself_is_the_edge(self, scene):
        report = self.slice(scene, "25")                                      # lifts 11.2 mm
        assert report["code"] == "slice.rests_on_an_edge"
        assert report["message"].startswith("Box #1 touches the plate only along an edge")
        assert report["remedy"] == "Lay the part on one of its own flat faces, or turn Supports on, and slice again."
        assert "height_mm" not in report["where"] and "orca_sentence" not in report

    def test_a_gap_above_the_raft_is_the_parts_own(self, scene):
        report = self.slice(scene, "3")                                       # lifts 1.3 mm
        assert (report["code"], report["where"]["height_mm"]) == ("slice.empty_layers", 9.9)
