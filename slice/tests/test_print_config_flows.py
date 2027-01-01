"""Which printer type and nozzle a plate configuration is sliced for (the wider profile catalog's
details, "What the slice service checks"): `choose_profiles` with `nozzle_flow`, the printer
profile assembled for the flow, each refusal with its code and the flow in its detail, and the
summary's `printer_model`. The real checked-in catalog; no Orca run."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from penguin_slice import catalog as catalog_module
from penguin_slice.catalog import Catalog
from penguin_slice.print_config import (CHOOSE_PROFILES_MESSAGE, UNKNOWN_PRINTER_MESSAGE, ProfileError,
                                        choose_profiles, plate_needs)
from penguin_slice.scratch import clean_stale_scratch
from test_service import base, plate_configuration  # noqa: F401 - a fixture

H2S_02, H2S_04, H2S_06 = "Bambu Lab H2S 0.2 nozzle", "Bambu Lab H2S 0.4 nozzle", "Bambu Lab H2S 0.6 nozzle"
A1_04 = "Bambu Lab A1 0.4 nozzle"
PETG_H2S, PETG_A1 = "Generic PETG @BBL H2S", "Generic PETG @BBL A1"
H2S_04_STANDARD = "0.20mm Standard @BBL H2S"
A1_04_STANDARD = "0.20mm Standard @BBL A1"


@pytest.fixture(scope="module")
def catalog():
    return Catalog.load()


def _read(path):
    return json.loads(path.read_text())


@pytest.mark.parametrize("flow, word", [("standard", "Standard"), ("high_flow", "High Flow")])
def test_the_printer_profile_is_written_for_the_flow_asked(catalog, flow, word):
    profiles = choose_profiles(H2S_04, PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow=flow)
    printer = _read(profiles.printer)
    assert printer["name"] == H2S_04
    assert printer["nozzle_volume_type"] == [word]
    assert (printer["curr_bed_type"], printer["default_bed_type"]) == ("Textured PEI Plate", "4")
    assert plate_needs(profiles)["nozzle_flow"] == flow


@pytest.mark.parametrize("printer, filament, process, flow", [
    (H2S_06, PETG_H2S, "0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "high_flow"),
    (H2S_02, "Generic PETG @BBL H2S 0.2 nozzle", "0.10mm Standard @BBL H2S 0.2 nozzle", "standard"),
    ("Prusa MK3S+ 0.4 nozzle", "Generic PETG @Prusa MK3S+ 0.4 nozzle", "0.20mm Speed @MK3S 0.4", "standard"),
])
def test_nozzle_flow_left_out_is_high_flow_but_standard_where_there_is_no_high_flow_nozzle(catalog, printer, filament,
                                                                                           process, flow):
    assert plate_needs(choose_profiles(printer, filament, process, catalog))["nozzle_flow"] == flow


def test_the_summary_names_the_printer_type_sliced_for(catalog):
    needs = plate_needs(choose_profiles(A1_04, PETG_A1, A1_04_STANDARD, catalog, nozzle_flow="standard"))
    assert needs == {"material": "PETG", "nozzle_diameter_mm": 0.4, "nozzle_flow": "standard",
                     "printer_model": "Bambu Lab A1", "build_plate": "textured_plate", "filament_id": "GFG99",
                     "filament_profile": "Generic PETG"}


def test_the_summary_names_the_plastic_as_a_user_reads_it_where_the_file_has_the_printers_word(catalog):
    profiles = choose_profiles("Prusa XL 0.4 nozzle", "Generic TPU @Prusa XL 0.4 nozzle",
                               catalog.layers["rows"]["Prusa XL 0.4 nozzle"]["medium"], catalog)
    assert _read(profiles.filament)["filament_type"] == ["FLEX"]
    assert plate_needs(profiles)["material"] == "TPU"


@pytest.mark.parametrize("printer, flow", [
    (A1_04, "high_flow"),          # an A1 has no High Flow nozzle
    (H2S_02, "high_flow"),         # a 0.2 mm nozzle is standard only
])
def test_a_printer_type_and_nozzle_the_catalog_lacks_is_an_unknown_printer(catalog, printer, flow):
    with pytest.raises(ProfileError) as caught:
        choose_profiles(printer, PETG_A1, A1_04_STANDARD, catalog, nozzle_flow=flow)
    assert caught.value.error_code == "slice.unknown_printer"
    assert caught.value.message == UNKNOWN_PRINTER_MESSAGE.format(name=printer)
    assert caught.value.details == f"printer {printer!r} with nozzle_flow 'high_flow' is not in the catalog"


def test_an_unknown_printer_names_no_flow(catalog):
    with pytest.raises(ProfileError) as caught:
        choose_profiles("Bambu Lab H2Z 0.4 nozzle", PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow="standard")
    assert caught.value.error_code == "slice.unknown_printer"
    assert caught.value.details == "printer 'Bambu Lab H2Z 0.4 nozzle' is not in the catalog"


@pytest.mark.parametrize("filament, process, which", [
    (PETG_A1, H2S_04_STANDARD, "filament 'Generic PETG @BBL A1'"),
    (PETG_H2S, A1_04_STANDARD, "process '0.20mm Standard @BBL A1'"),
    (PETG_A1, A1_04_STANDARD, "filament 'Generic PETG @BBL A1' and process '0.20mm Standard @BBL A1'"),
    ("No Such PETG", None, "filament 'No Such PETG' and process None"),
])
def test_a_filament_or_process_not_fitting_is_refused_naming_which_and_the_flow(catalog, filament, process, which):
    """Orca print settings that fit only the standard nozzle of a two-flow printer are in no
    real catalog at Orca 2.4.2; the made-up tree's build holds that they fit no High Flow
    nozzle (test_catalog_build.py)."""
    flow = "high_flow"
    with pytest.raises(ProfileError) as caught:
        choose_profiles(H2S_04, filament, process, catalog, nozzle_flow=flow)
    assert caught.value.error_code == "slice.profiles_not_offered"
    assert caught.value.message == CHOOSE_PROFILES_MESSAGE
    assert caught.value.details == f"{which} not offered for printer {H2S_04!r} with nozzle_flow {flow!r}"


def test_a_filament_with_no_high_flow_form_is_sliced_on_a_high_flow_nozzle(catalog):
    """Offered with its standard values (the one-off slice's record shows what Orca does)."""
    name = next(n for n in catalog.filament_names()
                if any(f.get("no_high_flow_form") for f in catalog.fit_entries(n) if f["printer"] == H2S_04))
    profiles = choose_profiles(H2S_04, name, H2S_04_STANDARD, catalog, nozzle_flow="high_flow")
    assert _read(profiles.filament)["name"] == name


def test_the_assembled_files_are_written_once_and_are_the_catalogs_profiles(catalog):
    first = choose_profiles(H2S_04, PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow="standard")
    again = choose_profiles(H2S_04, PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow="standard")
    assert first == again
    assert _read(first.filament) == catalog.filament_profile(PETG_H2S)
    assert _read(first.process) == catalog.process_profile(H2S_04_STANDARD)


@pytest.mark.parametrize("flow", ["standard", "high_flow"])
def test_the_slice_jobs_line_names_the_flow_chosen(base, flow):  # noqa: F811
    """The plate configuration's `nozzle_flow` reaches the slice job's line, so a slice's
    printer type and nozzle are read from the log."""
    job = base.read(plate_configuration(printer=H2S_04, filament=PETG_H2S, process=H2S_04_STANDARD, nozzle_flow=flow))
    assert (job.describe()["printer_profile"], job.describe()["nozzle_flow"]) == (H2S_04, flow)


def test_the_folder_of_assembled_files_goes_when_the_process_ends():
    script = ("from penguin_slice.catalog import load_catalog\n"
              "print(load_catalog().profile_path('printer', 'Bambu Lab H2S 0.4 nozzle').parent)\n")
    done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=None, check=True)
    folder = Path(done.stdout.strip())
    assert folder.name.startswith("penguin-slice-profiles-") and not folder.exists()


def test_what_a_process_ended_by_a_signal_left_goes_at_the_next_ones_first_profile(tmp_path):
    """SIGKILL lets a process remove nothing: its folder goes when another process makes its
    own, and the folder of a process still running stays."""
    script = ("import os, sys\n"
              "from penguin_slice.catalog import load_catalog\n"
              "print(load_catalog().profile_path('printer', 'Bambu Lab H2S 0.4 nozzle').parent, flush=True)\n"
              "if sys.argv[1] == 'killed': os.kill(os.getpid(), 9)\n"
              "sys.stdin.read()\n")

    def start(how):
        process = subprocess.Popen([sys.executable, "-c", script, how], text=True, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, env={**os.environ, "TMPDIR": str(tmp_path)})
        return process, Path(process.stdout.readline().strip())

    running, kept = start("running")
    try:
        killed, left = start("killed")
        killed.communicate()
        assert killed.returncode == -9 and left.parent == tmp_path and left.is_dir()
        last, _own = start("running")
        assert not left.exists() and kept.is_dir()
        last.communicate()
    finally:
        running.communicate()
    assert list(tmp_path.glob("penguin-slice-profiles-*")) == []


def test_the_slice_service_keeps_its_assembled_files_in_its_work_folder(tmp_path, monkeypatch, catalog):
    """Where the next service's start removes what a killed one left (web.create_app)."""
    monkeypatch.setitem(catalog_module._ASSEMBLED, "dir", None)
    catalog_module.assemble_under(tmp_path)
    folder = catalog.profile_path("printer", H2S_04).parent
    assert folder.parent == tmp_path and folder.name.startswith("penguin-slice-profiles-")
    left = tmp_path / "penguin-slice-profiles-999999999-5-abc"
    left.mkdir()
    assert clean_stale_scratch(tmp_path) == [left.name] and folder.is_dir()


def test_an_assembled_file_removed_while_running_is_written_again(catalog):
    profiles = choose_profiles(H2S_04, PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow="standard")
    profiles.printer.unlink()
    again = choose_profiles(H2S_04, PETG_H2S, H2S_04_STANDARD, catalog, nozzle_flow="standard")
    assert _read(again.printer)["name"] == H2S_04
