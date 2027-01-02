"""The settings of one part (contracts/plate-configuration.md, "The settings of one part"): what
a part's own `overrides` may hold, how they stand over the plate's in the placement check, the
estimates, the files Orca is given and the sentences a user reads. No Orca runs: the real one's
answer to them is tests_orca/test_part_settings.py's."""
import hashlib
import json
import zipfile
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

import pytest

from helpers import CONTRACTS, Parts, box_stl, phase_2, write_names_archive
from penguin_slice import limits, plate_configuration, service
from penguin_slice.errors import error_report
from penguin_slice.plate import TOO_CLOSE_RAFT_REMEDY, TOO_CLOSE_REMEDY, TOO_CLOSE_SUPPORTS_REMEDY
from penguin_slice.plate_3mf import MODEL_ENTRY, SETTINGS_ENTRY
from penguin_slice.slicer import (TOO_CLOSE_PAIR_MESSAGE, TOO_CLOSE_SUPPORTS_CLAUSE, SliceError, SliceResult,
                                  say_supports_meet)

BOX = box_stl(20.0, 20.0, 10.0)
TALL = box_stl(10.0, 10.0, 339.0)
SUPPORTS, NO_SUPPORTS = {"enable_support": "1"}, {"enable_support": "0"}
RAFT = {"raft_layers": "3"}


def at(ref, x, y=100.0):
    return {"ref": ref, "orientation": "+z", "angle": 0, "x": x, "y": y}


def plate_of(first, second=None, gap=50.0, overrides=NO_SUPPORTS, stl=BOX):
    """A plate of a Bracket and a Spacer, both 20 mm boxes, `gap` mm apart, each with the own
    overrides given (None: no field); the Bracket may be another shape."""
    half = 10.0 if stl is BOX else 5.0
    plate = phase_2({"bracket": ("Bracket", stl), "spacer": ("Spacer", BOX)},
                    [at("bracket", 100.0), at("spacer", 100.0 + half + gap + 10.0)], overrides=overrides)
    for ref, own in (("bracket", first), ("spacer", second)):
        if own is not None:
            plate["parts"][ref]["overrides"] = own
    return plate


@pytest.fixture
def read(tmp_path):
    parts = Parts(tmp_path)
    for stl in (BOX, TALL):
        parts.add(stl)
    return lambda data: service.read_plate_configuration(data, parts.find())


def refusal(read, data):
    with pytest.raises(Exception) as caught:
        read(data)
    return error_report(caught.value)


class TestWhatAPartMayHold:
    def test_the_contracts_example_is_read(self, tmp_path):
        data = json.loads((CONTRACTS / "examples" / "plate-configuration-part-settings.json").read_text())
        parts = Parts(tmp_path)
        for name in ("bracket", "spacer"):
            parts.add((CONTRACTS / "examples" / "parts" / f"{name}.stl").read_bytes())
        configuration = service.read_plate_configuration(data, parts.find())
        assert configuration.parts["bracket"].overrides == data["parts"]["bracket"]["overrides"]
        assert configuration.parts["spacer"].overrides == {}

    @pytest.mark.parametrize("own, message", [
        ({"wall_loops": "-1"}, "Bracket has a setting that cannot be used. Wall loops (Strength, Walls) must be at "
                               "least 0, not -1."),
        ({"no_such_setting": "1"}, "Bracket has a setting that cannot be used. The setting no_such_setting cannot be "
                                   "changed here."),
        ([], "Bracket has a setting that cannot be used. The print settings could not be read."),
        ({"wall_loops": "4", "skirt_loops": "2"},
         "Bracket cannot have its own Skirt loops (Others, Skirt), which applies to everything printed together."),
    ])
    def test_a_refusal_names_the_part_and_the_setting(self, read, own, message):
        report = refusal(read, plate_of(own))
        assert (report["code"], report["message"]) == ("slice.bad_overrides", message)
        assert report["where"]["part"] == "Bracket"
        assert "Bracket" in report["detail"]

    def test_the_plates_own_are_checked_first_and_a_part_not_on_the_plate_too(self, read):
        both = plate_of({"wall_loops": "-1"}, overrides={"wall_loops": "-2"})
        assert "part" not in refusal(read, both)["where"]
        unused = plate_of({"wall_loops": "-1"})
        unused["instances"] = unused["instances"][1:]
        assert refusal(read, unused)["where"]["part"] == "Bracket"


class TestThePlacement:
    @pytest.mark.parametrize("own, overrides, spacing, remedy", [
        (SUPPORTS, NO_SUPPORTS, 12.0, TOO_CLOSE_SUPPORTS_REMEDY),
        (RAFT, NO_SUPPORTS, 8.0, TOO_CLOSE_RAFT_REMEDY),
        (NO_SUPPORTS, SUPPORTS, 12.0, TOO_CLOSE_SUPPORTS_REMEDY),       # the other part still has them
    ])
    @pytest.mark.parametrize("which", ["first", "second"])
    def test_the_larger_spacing_holds_between_two_instances(self, read, own, overrides, spacing, remedy, which):
        pair = (own, None) if which == "first" else (None, own)
        read(plate_of(*pair, gap=spacing + 0.01, overrides=overrides))
        report = refusal(read, plate_of(*pair, gap=spacing - 0.01, overrides=overrides))
        assert report["code"] == "slice.placement_too_close"
        assert f"closer than {spacing:g} mm" in report["message"] and report["remedy"] == remedy

    def test_two_parts_that_turn_the_plates_supports_off_need_only_the_plain_spacing(self, read):
        plate = plate_of(NO_SUPPORTS, NO_SUPPORTS, gap=5.01, overrides=SUPPORTS)
        assert read(plate).describe()["supports"] is False
        report = refusal(read, plate_of(NO_SUPPORTS, NO_SUPPORTS, gap=4.99, overrides=SUPPORTS))
        assert "closer than 5 mm" in report["message"] and report["remedy"] == TOO_CLOSE_REMEDY

    def test_pairs_with_different_spacings_on_one_plate_are_each_judged_by_their_own(self, read):
        """Two brackets 6 mm apart, a spacer with supports 11 mm from the second: only the later
        pair is too close, though it is the farther apart."""
        plate = plate_of(None, SUPPORTS)
        plate["instances"] = [at("bracket", 50.0), at("bracket", 76.0), at("spacer", 107.0)]
        report = refusal(read, plate)
        assert (report["where"]["instance"], report["where"]["other_instance"]) == ("Bracket #2", "Spacer #1")
        assert "1 more" not in report["detail"] and report["detail"].count("closer than") == 1

    def test_only_a_part_on_a_raft_loses_its_lift_from_the_height(self, read):
        read(plate_of(None, RAFT, stl=TALL))
        report = refusal(read, plate_of(RAFT, None, stl=TALL))
        assert report["code"] in ("slice.part_too_large", "slice.placement_too_tall")
        assert "raft" in report["message"] and report["where"]["part"] == "Bracket"
        read(plate_of({"raft_layers": "0"}, None, stl=TALL, overrides=RAFT))

    def test_the_estimates_count_supports_when_any_part_has_them(self, read):
        plain, own, whole = (read(plate) for plate in (
            plate_of(None), plate_of(None, SUPPORTS), plate_of(None, overrides=SUPPORTS)))
        volumes = [4000.0, 4000.0]
        assert own.expected_s == whole.expected_s == limits.estimate_seconds(volumes, True)
        assert own.estimated_peak_mb == whole.estimated_peak_mb
        assert plain.expected_s == limits.estimate_seconds(volumes, False)


# The bytes of the plate's 3MF, entry by entry, as the slice service wrote them before parts had
# settings of their own (taken from commit 4fc9a5a9's code).
BEFORE = "465ca6a694990f320f6a0c1220248360648a5eb8a01bb3acfd9ad8f782a7135d"


def entries_digest(path):
    digest = hashlib.sha256()
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            digest.update(info.filename.encode() + b"\0" + zf.read(info))
    return digest.hexdigest()


def run(configuration, scratch):
    """run_plate_configuration with Orca's run replaced; the files it was given are in `scratch`."""
    def sliced(model, profiles, output_dir, **_kwargs):
        Path(output_dir).mkdir()
        archive = Path(output_dir) / "plate.gcode.3mf"
        write_names_archive(archive, configuration.labels)
        return SliceResult(output_path=archive, print_time_s=60.0, filament_m=1.0, filament_g=3.0, layer_count=40,
                           warnings=[])
    scratch.mkdir()
    with mock.patch.object(plate_configuration, "slice_plate", sliced):
        plate_configuration.run_plate_configuration(configuration, scratch)
    return scratch


class TestWhatOrcaIsGiven:
    @pytest.mark.parametrize("own", [None, {}])
    def test_a_plate_without_part_settings_is_written_as_before_to_the_byte(self, read, tmp_path, own):
        assert entries_digest(run(read(plate_of(own)), tmp_path / "s") / "plate.3mf") == BEFORE

    def test_a_parts_own_settings_are_on_each_of_its_objects_alone(self, read, tmp_path):
        own = {"sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"}
        plate = plate_of(own)
        plate["instances"].append(at("bracket", 250.0))
        plain = run(read(plate_of(None)), tmp_path / "plain")
        scratch = run(read(plate), tmp_path / "own")
        with zipfile.ZipFile(scratch / "plate.3mf") as zf:
            root = ElementTree.fromstring(zf.read(SETTINGS_ENTRY))
            model = ElementTree.fromstring(zf.read(MODEL_ENTRY))
        written = {o.get("id"): {m.get("key"): m.get("value") for m in o.findall("metadata")}
                   for o in root.findall("object")}
        assert written == {"1": {"name": "Bracket #1", **own}, "2": {"name": "Spacer #1"},
                           "3": {"name": "Bracket #2", **own}}
        assert sorted(written) == sorted(o.get("id") for o in model.iter() if o.tag.endswith("}object"))
        # The plate's own process does not change with a part's settings.
        assert (scratch / "process.json").read_bytes() == (plain / "process.json").read_bytes()

    def test_the_log_counts_them_and_gives_them_by_part(self, read):
        described = read(plate_of({"wall_loops": "4", **SUPPORTS})).describe()
        assert (described["override_count"], described["part_override_count"], described["supports"]) == (1, 2, True)
        assert described["parts"]["bracket"]["overrides"] == {"wall_loops": "4", "enable_support": "1"}
        assert "overrides" not in described["parts"]["spacer"]
        assert read(plate_of(None)).describe()["part_override_count"] == 0


class TestWhatAFailureSays:
    def explained(self, configuration, exc):
        plate_configuration._fit_to_plate(exc, configuration)
        return error_report(exc)

    def test_the_settings_orca_refuses_are_named_with_their_part(self, read):
        configuration = read(plate_of({"wall_loops": "7", "enable_support": "0"}, overrides={"wall_loops": "6"}))
        report = self.explained(configuration, SliceError("Orca refused these settings.", "", -51,
                                                          error_code="slice.bad_overrides"))
        assert "This plate changes Wall loops" in report["message"] and "Wall loops for Bracket" in report["message"]
        assert "for Spacer" not in report["message"]

    @pytest.mark.parametrize("label, code", [("Bracket #1", "slice.empty_layers_with_supports"),
                                             ("Spacer #1", "slice.empty_layers")])
    def test_a_gap_offers_supports_only_where_the_part_has_none(self, read, label, code):
        exc = SliceError("A gap.", "", -100, error_code="slice.empty_layers",
                         where={"instance": label, "height_mm": 5.0})
        assert self.explained(read(plate_of(SUPPORTS)), exc)["code"] == code

    def test_orcas_too_close_names_supports_by_the_two_instances(self, read):
        def failed():
            return SliceError(TOO_CLOSE_PAIR_MESSAGE.format(first="Bracket #1", second="Spacer #1"), "", -101,
                              error_code="slice.orca_too_close",
                              where={"instance": "Bracket #1", "other_instance": "Spacer #1"})
        own = self.explained(read(plate_of(SUPPORTS)), failed())
        assert TOO_CLOSE_SUPPORTS_CLAUSE in own["message"] and own["remedy"] == TOO_CLOSE_SUPPORTS_REMEDY
        exc = failed()
        say_supports_meet(exc, True)                # as slicer.py says it for a plate with supports
        none = self.explained(read(plate_of(NO_SUPPORTS, NO_SUPPORTS, overrides=SUPPORTS)), exc)
        assert none["message"] == TOO_CLOSE_PAIR_MESSAGE.format(first="Bracket #1", second="Spacer #1")
        assert none["remedy"] == TOO_CLOSE_REMEDY

    @pytest.mark.parametrize("own, raft_offered, supports_offered", [
        (None, True, True), (SUPPORTS, True, False)])
    def test_an_instance_on_an_edge_is_offered_what_its_own_part_lacks(self, read, own, raft_offered,
                                                                       supports_offered):
        plate = plate_of(own)
        plate["instances"][0] = {"ref": "bracket", "rotation": [0.9238795325112867, 0.3826834323650898, 0.0, 0.0],
                                 "angle": 0, "x": 100.0, "y": 100.0}
        report = self.explained(read(plate), SliceError("Slicing failed.", "", -100, error_code="slice.orca_failed"))
        assert (report["code"], report["where"]["instance"]) == ("slice.rests_on_an_edge", "Bracket #1")
        assert ("Raft" in report["remedy"], "turn Supports on" in report["remedy"]) == (raft_offered,
                                                                                       supports_offered)

    def test_a_gap_within_a_parts_own_raft_is_the_edge_it_rests_on(self, read):
        plate = plate_of(RAFT)
        plate["instances"][0] = {"ref": "bracket", "rotation": [0.9238795325112867, 0.3826834323650898, 0.0, 0.0],
                                 "angle": 0, "x": 100.0, "y": 100.0}
        report = self.explained(read(plate), SliceError("A gap.", "", -100, error_code="slice.empty_layers",
                                                        where={"instance": "Bracket #1", "height_mm": 1.0}))
        assert report["code"] == "slice.rests_on_an_edge" and "turn Supports on" in report["remedy"]
