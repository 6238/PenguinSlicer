"""A plate configuration's `filament_overrides` reach the slice: checked when the plate
configuration is read (profile_check.plate_filament_overrides), written into the slice job's own
filament profile (filament_build) that Orca is given, and read back into the sliced file's
summary. Through the HTTP interface with a fake Orca, and at run_plate_configuration with a
fake slice_plate that keeps the filament profile Orca was given."""
import json
from pathlib import Path
from unittest import mock

from helpers import install_fake_orca
from penguin_slice import plate_configuration as plate_module
from penguin_slice.filament_build import FILAMENT_FILE
from penguin_slice.plate_configuration import run_plate_configuration
from penguin_slice.print_config import short_profile_name
from penguin_slice.slicer import DEFAULT_PROFILES, SliceResult
from test_plate_configuration import configuration, scratch  # noqa: F401 - fixtures
from test_web import HEADERS, app_with, plate_configuration, submit, work  # noqa: F401 - work, a fixture
from helpers import write_names_archive

H2S_06 = "Bambu Lab H2S 0.6 nozzle"
PETG = "Generic PETG @BBL H2S"
H2S_PETG = {"printer": H2S_06, "nozzle_flow": "high_flow", "filament": PETG,
            "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle"}
DEFAULT_2 = Path(__file__).resolve().parents[2] / "front" / "src" / "penguin_front" / "default_configuration_2.json"


def gflex_filament_overrides():
    """G-Flex PETG's filament changes in the built-in default, as the page sends them for the
    H2S's High Flow nozzle: a per-flow value resolved for high_flow."""
    data = json.loads(DEFAULT_2.read_text())
    gflex = next(f for f in data["filaments"] if f["id"] == "dgflex")
    profile = gflex["profiles"][0]
    resolved = {}
    for name, value in profile["filament_overrides"].items():
        resolved[name] = value["high_flow"] if isinstance(value, dict) else value
    return gflex["catalog_filament"], resolved


def summary_of(client, body):
    return client.get(f"/slices/{body['job']}/summary", headers=HEADERS).get_json()


class TestThroughTheHttpInterface:
    def test_the_sliced_files_summary_reads_the_filament_profile_sliced_with(self, tmp_path, monkeypatch, work):
        install_fake_orca(tmp_path, monkeypatch, "ok")
        client, _pool, _logs = app_with(work)
        alias, overrides = gflex_filament_overrides()
        assert alias == "Generic PETG" and overrides["filament_id"] == "PMPE20"
        plain = submit(client, plate_configuration(**H2S_PETG))
        changed = submit(client, plate_configuration(**H2S_PETG, filament_overrides=overrides))
        assert plain.status_code == changed.status_code == 202
        assert summary_of(client, plain.get_json())["filament_id"] == "GFG99"
        summary = summary_of(client, changed.get_json())
        assert (summary["filament_id"], summary["filament_profile"], summary["material"]) == \
            ("PMPE20", "Generic PETG", "PETG")

    def test_a_change_that_breaks_the_table_refuses_the_plate_configuration(self, tmp_path, monkeypatch, work):
        install_fake_orca(tmp_path, monkeypatch, "ok")
        client, _pool, _logs = app_with(work)
        refused = submit(client, plate_configuration(**H2S_PETG, filament_overrides={"nozzle_temperature": "2400"}))
        assert refused.status_code == 422
        report = refused.get_json()
        assert report["code"] == "slice.bad_filament_overrides"
        assert report["message"] == "Nozzle temperature must be at most 350, not 2400."


def kept_filament(calls):
    def fake(model_3mf, profiles, output_dir, *args, **kwargs):
        calls.append((profiles.filament, json.loads(Path(profiles.filament).read_text())))
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        archive = Path(output_dir) / "plate.gcode.3mf"
        write_names_archive(archive, ["Peg #1", "Box #2", "Box #1"])
        return SliceResult(output_path=archive, print_time_s=60.0, filament_m=1.0, filament_g=3.0, layer_count=40,
                           warnings=[])
    return fake


def test_orca_is_given_the_slice_jobs_own_filament_profile(configuration, scratch):  # noqa: F811
    configuration.filament_overrides = {"nozzle_temperature": "240", "filament_id": "PMPE20"}
    calls = []
    with mock.patch.object(plate_module, "slice_plate", kept_filament(calls)):
        result = run_plate_configuration(configuration, scratch)
    path, given = calls[0]
    assert path == scratch / FILAMENT_FILE
    original = json.loads(DEFAULT_PROFILES.filament.read_text())
    variants = len(original["filament_extruder_variant"])          # a per_variant setting, one value each
    assert given == dict(original, nozzle_temperature=["240"] * variants, filament_id="PMPE20")
    assert result.plate_needs["filament_id"] == "PMPE20"


def test_without_changes_orca_is_given_the_catalogs_filament_profile(configuration, scratch):  # noqa: F811
    calls = []
    with mock.patch.object(plate_module, "slice_plate", kept_filament(calls)):
        result = run_plate_configuration(configuration, scratch)
    path, given = calls[0]
    assert path == scratch / FILAMENT_FILE         # the slice job's own copy, which Orca's user can read
    name = json.loads(DEFAULT_PROFILES.filament.read_text())["name"]
    assert given == json.loads(DEFAULT_PROFILES.filament.read_text())
    assert result.plate_needs["filament_profile"] == short_profile_name(name)
