"""container/smoke_slice.py, the slice container's real slice check, with the fake Orca: its
two slices and their lines. The image's build and its checks run it with the real Orca, Orca
as its own user (slice/README-details.md, "The slice container's checks"); here it shows only
that the script is wired to the slice service's code as built."""
import importlib.util
import json
from pathlib import Path

from helpers import install_fake_orca
from penguin_slice.slicer import SliceResult

SMOKE = Path(__file__).resolve().parents[1] / "container" / "smoke_slice.py"


def smoke_module():
    spec = importlib.util.spec_from_file_location("smoke_slice", SMOKE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_slices_the_sample_part_and_a_plate_with_the_catalogs_assembled_profiles(tmp_path, monkeypatch, capsys):
    install_fake_orca(tmp_path, monkeypatch, "ok")
    monkeypatch.delenv("PENGUIN_SLICE_ORCA_USER", raising=False)
    work = tmp_path / "work"
    work.mkdir()
    smoke = smoke_module()
    # The fake Orca slices plates only; the sample part's slice (slice_stl) is the real Orca's.
    monkeypatch.setattr(smoke, "slice_stl", lambda *args, **kwargs: SliceResult(
        output_path=tmp_path / "sample.gcode.3mf", print_time_s=1.0, filament_m=0.1, filament_g=0.3, layer_count=5,
        warnings=[]))
    assert smoke.main(["--work", str(work)]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [(line["event"], line["ok"]) for line in lines] == [("smoke_slice", True), ("smoke_slice_plate", True)]
    plate = lines[1]
    assert (plate["printer"], plate["nozzle_flow"]) == ("Bambu Lab H2S 0.6 nozzle", "high_flow")
    assert list(work.iterdir()) == []          # nothing of either slice is left


def test_a_plate_that_fails_is_exit_status_1_with_its_code(tmp_path, monkeypatch, capsys):
    install_fake_orca(tmp_path, monkeypatch, "abort")
    monkeypatch.delenv("PENGUIN_SLICE_ORCA_USER", raising=False)
    assert smoke_module().main(["--work", str(tmp_path)]) == 1
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [line["ok"] for line in lines] == [False, False]
    assert lines[1]["error_code"] == "slice.orca_crashed"
