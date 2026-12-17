"""filament_build.py: the slice job's own filament profile is the catalog's filament profile with
each checked change written over it, every other field untouched, under a file name of its
own; the summary's plate needs read from it. No Orca run."""
import json

from penguin_slice import filament_build
from penguin_slice.print_config import load_catalog, plate_needs
from penguin_slice.slicer import SliceProfiles

PETG = "Generic PETG @BBL H2S"


def catalog_petg():
    path = load_catalog().profile_path("filament", PETG)
    return path, json.loads(path.read_text())


def test_the_written_file_is_the_profile_with_the_changes_over_it(tmp_path):
    path, profile = catalog_petg()
    changes = {"nozzle_temperature": "240", "fan_max_speed": "50", "filament_vendor": "Polymaker",
               "filament_id": "PMPE20", "hole_coef_2": "-0.0042", "filament_wipe": "nil"}
    written = filament_build.write_filament(path, changes, tmp_path)
    assert written == tmp_path / filament_build.FILAMENT_FILE
    built = json.loads(written.read_text())
    assert built["nozzle_temperature"] == ["240", "240"]          # per variant: one for each of the two
    assert built["filament_wipe"] == ["nil", "nil"]
    assert built["fan_max_speed"] == ["50"]                       # a list of one where the profile holds a list
    assert built["filament_vendor"] == ["Polymaker"]
    assert built["filament_id"] == "PMPE20"                       # a text where it holds a text
    assert built["hole_coef_2"] == ["-0.0042"]
    untouched = {k: v for k, v in built.items() if k not in changes}
    assert untouched == {k: v for k, v in profile.items() if k not in changes}
    assert (built["name"], built["filament_settings_id"], built["inherits"]) == (
        PETG, profile["filament_settings_id"], profile["inherits"])


def test_a_setting_the_profile_does_not_hold(tmp_path):
    path, profile = catalog_petg()
    assert "chamber_temperature" not in profile and "filament_ironing_flow" not in profile
    built = json.loads(filament_build.write_filament(
        path, {"chamber_temperature": "40", "filament_ironing_flow": "10%"}, tmp_path).read_text())
    assert built["chamber_temperature"] == ["40"] and built["filament_ironing_flow"] == ["10%", "10%"]


def test_no_change_slices_with_the_catalogs_file(tmp_path):
    catalog = load_catalog()
    profiles = SliceProfiles(catalog.profile_path("printer", "Bambu Lab H2S 0.6 nozzle"),
                             catalog.profile_path("filament", PETG), catalog.profile_path("process", "0.20mm Standard @BBL H2S"))
    assert filament_build.profiles_with_filament(profiles, {}, tmp_path) is profiles
    assert not (tmp_path / filament_build.FILAMENT_FILE).exists()


def test_the_summarys_needs_come_from_the_built_file(tmp_path):
    """G-Flex PETG as the built-in default's entry: the material and the short name are
    Generic PETG's, the filament id the entry's PMPE20."""
    catalog = load_catalog()
    profiles = SliceProfiles(catalog.profile_path("printer", "Bambu Lab H2S 0.6 nozzle"),
                             catalog.profile_path("filament", PETG), catalog.profile_path("process", "0.20mm Standard @BBL H2S"))
    built = filament_build.profiles_with_filament(profiles, {"filament_id": "PMPE20"}, tmp_path)
    assert (built.printer, built.process) == (profiles.printer, profiles.process)
    assert built.filament == tmp_path / filament_build.FILAMENT_FILE
    needs = plate_needs(built)
    assert (needs["material"], needs["filament_id"], needs["filament_profile"]) == ("PETG", "PMPE20", "Generic PETG")
