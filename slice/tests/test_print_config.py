"""print_config.py: the profile choice against the catalog, and the overrides written over
the process profile. No Orca run."""
import json
from pathlib import Path
from unittest import mock

import pytest

from helpers import pinned_orca_version
from penguin_slice import print_config
from penguin_slice.print_config import (CHOOSE_PROFILES_MESSAGE, UNKNOWN_PRINTER_MESSAGE, Catalog, OverrideError,
                                        ProfileError,
                                        choose_profiles, default_names, load_catalog, plate_needs, printer_profile,
                                        validate_overrides, write_process_with_overrides)
from penguin_slice.slicer import DEFAULT_PROFILES, SliceProfiles

#: The contract's table of filament profile names, which the catalog fills.
FILAMENT_PROFILE_NAMES = (Path(__file__).resolve().parents[2] / "contracts" / "examples"
                          / "filament-profile-names.json")

P4 = "Bambu Lab H2S 0.4 nozzle"
PLA = "Bambu PLA Basic @BBL H2S"
PETG_HF = "Bambu PETG HF @BBL H2S"
STANDARD = "0.20mm Standard @BBL H2S"
HIGH_QUALITY = "0.16mm High Quality @BBL H2S"
DEFAULTS = ("Bambu Lab H2S 0.6 nozzle", "Generic PETG @BBL H2S", "0.24mm Balanced Quality @BBL H2S 0.6 nozzle")


@pytest.fixture(scope="module")
def catalog():
    return Catalog.load()


class TestChooseProfiles:
    def test_default_names_come_from_the_default_files(self):
        assert default_names() == DEFAULTS

    @pytest.mark.parametrize("filament, process", [(None, None), (DEFAULTS[1], None), (None, DEFAULTS[2]),
                                                   DEFAULTS[1:]])
    def test_no_printer_is_the_default_set(self, catalog, filament, process):
        assert choose_profiles(None, filament, process, catalog) == DEFAULT_PROFILES

    @pytest.mark.parametrize("filament, process", [(PLA, None), (None, STANDARD), (PLA, STANDARD)])
    def test_default_set_refuses_other_profiles(self, catalog, filament, process):
        with pytest.raises(ProfileError) as caught:
            choose_profiles(None, filament, process, catalog)
        assert caught.value.message == CHOOSE_PROFILES_MESSAGE
        assert caught.value.details.endswith("is not offered with the default set")

    def test_catalog_choice_gives_the_three_files(self, catalog):
        profiles = choose_profiles(P4, PETG_HF, HIGH_QUALITY, catalog)
        assert json.loads(profiles.printer.read_text())["name"] == P4
        assert json.loads(profiles.filament.read_text())["name"] == PETG_HF
        assert json.loads(profiles.process.read_text())["name"] == HIGH_QUALITY
        assert printer_profile(profiles)["name"] == P4

    @pytest.mark.parametrize("printer, shown", [("Bambu Lab H2Z 0.4 nozzle", "Bambu Lab H2Z 0.4 nozzle"),
                                                (7, "7")])
    def test_unknown_printer_fails_closed(self, catalog, printer, shown):
        with pytest.raises(ProfileError) as caught:
            choose_profiles(printer, PLA, STANDARD, catalog)
        assert caught.value.message == f"The printer '{shown}' is not one the slicer knows."
        assert caught.value.message == UNKNOWN_PRINTER_MESSAGE.format(name=shown)
        assert caught.value.error_code == "slice.unknown_printer"
        assert caught.value.details == f"printer {printer!r} is not in the catalog"
        assert isinstance(caught.value, ValueError)      # as the original refusal was

    @pytest.mark.parametrize("filament, process, which", [
        ("No Such Filament", STANDARD, "filament 'No Such Filament'"),     # not in the catalog
        (PLA, "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",                # in the catalog, not for this printer
         "process '0.24mm Balanced Quality @BBL H2S 0.6 nozzle'"),
        (None, STANDARD, "filament None"), (PLA, None, "process None"), (["list"], STANDARD, "filament ['list']"),
    ])
    def test_filament_or_process_that_does_not_fit_is_refused(self, catalog, filament, process, which):
        with pytest.raises(ProfileError) as caught:
            choose_profiles(P4, filament, process, catalog)
        assert caught.value.message == CHOOSE_PROFILES_MESSAGE
        assert caught.value.details == f"{which} not offered for printer {P4!r} with nozzle_flow 'high_flow'"

    def test_catalog_is_read_once_per_process(self):
        load_catalog.cache_clear()
        try:
            with mock.patch.object(Catalog, "load", wraps=Catalog.load) as spy:
                first = choose_profiles(P4, PLA, STANDARD)
                second = choose_profiles(P4, PLA, STANDARD)
            assert spy.call_count == 1
            assert first == second
        finally:
            load_catalog.cache_clear()

    def test_catalog_knows_its_orca_version_and_rejects_non_string_names(self, catalog):
        # The catalog was regenerated from the pinned Orca's own profiles.
        assert catalog.orca_version == pinned_orca_version()
        assert not catalog.has_printer(None)
        assert not catalog.compatible("filament", None, P4)

    def test_every_catalog_entry_has_its_file(self, catalog):
        index = json.loads((print_config.CATALOG_DIR / "index.json").read_text())
        for list_name, key, field in (("printers", "name", None), ("aliases", "alias", "alias"),
                                      ("processes", "name", "name")):
            assert index[list_name], list_name
            for entry in index[list_name]:
                files = [entry[name] for name in ("file", "other_file") if name in entry]
                assert files, entry
                for file in files:
                    data = json.loads((print_config.CATALOG_DIR / file).read_text())
                    if field is None:
                        assert entry[key] in data["profiles"] and data["model"] == entry["model"]
                    else:
                        assert data[field] == entry[key]


class TestOverrides:
    """The overrides' check is settings_table.py's (tests/test_settings_table.py); here, that
    the plate's checks use it and how the overrides are written over the process profile."""

    def test_the_plate_checks_take_the_table_check(self):
        from penguin_slice import settings_table
        assert validate_overrides is settings_table.validate_overrides
        assert OverrideError is settings_table.OverrideError

    def test_the_four_settings_as_built_are_refused_now(self):
        # Once the only overrides; now they are no setting of Orca's.
        with pytest.raises(OverrideError) as caught:
            validate_overrides({"infill": 20})
        assert caught.value.message == "The setting infill cannot be changed here."

    def test_write_process_with_overrides(self, tmp_path):
        out = write_process_with_overrides(DEFAULT_PROFILES.process, {"wall_loops": "4"}, tmp_path / "process.json")
        assert out == tmp_path / "process.json"
        text = out.read_text()
        merged = json.loads(text)
        assert merged == dict(json.loads(DEFAULT_PROFILES.process.read_text()), wall_loops="4")
        assert list(merged) == sorted(merged) and text.endswith("}\n")


def _profiles_with(tmp_path, printer=None, filament=None):
    """The default profiles, with the printer's or the filament's keys replaced (a value of
    `_GONE` removes the key)."""
    def written(kind, source, changes):
        if changes is None:
            return source
        profile = json.loads(source.read_text())
        for key, value in changes.items():
            if value is _GONE:
                profile.pop(key, None)
            else:
                profile[key] = value
        path = tmp_path / f"{kind}.json"
        path.write_text(json.dumps(profile))
        return path
    return SliceProfiles(written("printer", DEFAULT_PROFILES.printer, printer),
                         written("filament", DEFAULT_PROFILES.filament, filament), DEFAULT_PROFILES.process)


_GONE = object()


class TestPlateNeeds:
    def test_the_default_profiles(self):
        assert plate_needs(DEFAULT_PROFILES) == {"material": "PETG", "nozzle_diameter_mm": 0.6,
                                                 "nozzle_flow": "high_flow", "printer_model": "Bambu Lab H2S",
                                                 "build_plate": "textured_plate", "filament_id": "GFG99", "filament_profile": "Generic PETG"}

    def test_the_0_4_mm_printer(self, catalog):
        assert plate_needs(choose_profiles(P4, PLA, STANDARD, catalog)) == \
            {"material": "PLA", "nozzle_diameter_mm": 0.4, "nozzle_flow": "high_flow",
             "printer_model": "Bambu Lab H2S", "build_plate": "textured_plate", "filament_id": "GFA00",
             "filament_profile": "Bambu PLA Basic"}

    @pytest.mark.parametrize("value", [_GONE, "", "  ", None, ["Bambu Lab H2S"], 7])
    def test_an_unreadable_printer_model_reads_null(self, tmp_path, value):
        assert plate_needs(_profiles_with(tmp_path, printer={"printer_model": value}))["printer_model"] is None

    @pytest.mark.parametrize("value", [_GONE, "", "  ", None, ["GFG99"], 60])
    def test_an_unreadable_filament_id_reads_null(self, tmp_path, value):
        assert plate_needs(_profiles_with(tmp_path, filament={"filament_id": value}))["filament_id"] is None

    @pytest.mark.parametrize("value, short", [("Generic PETG @BBL H2S 0.4 nozzle", "Generic PETG"),
                                              ("My PETG", "My PETG"), (" @BBL H2S", None), ("", None),
                                              (_GONE, None), (["Generic PETG"], None)])
    def test_the_filament_profile_is_its_name_without_the_printer(self, tmp_path, value, short):
        assert plate_needs(_profiles_with(tmp_path, filament={"name": value}))["filament_profile"] == short

    def test_standard_reads_standard(self, tmp_path):
        profiles = _profiles_with(tmp_path, printer={"nozzle_volume_type": ["Standard"]})
        assert plate_needs(profiles)["nozzle_flow"] == "standard"

    def test_a_number_reads_as_a_number(self, tmp_path):
        assert plate_needs(_profiles_with(tmp_path, printer={"nozzle_diameter": [0.4]}))["nozzle_diameter_mm"] == 0.4

    @pytest.mark.parametrize("value", ["Hardened", _GONE, [], "High Flow", ["standard"], [None], {}])
    def test_any_other_flow_reads_null(self, tmp_path, value):
        assert plate_needs(_profiles_with(tmp_path, printer={"nozzle_volume_type": value}))["nozzle_flow"] is None

    @pytest.mark.parametrize("value", [["0.6mm"], ["abc"], ["0"], ["-0.4"], ["nan"], ["inf"], [True], _GONE, [],
                                       "0.6", 0.6, [None]])
    def test_an_unreadable_diameter_reads_null(self, tmp_path, value):
        profiles = _profiles_with(tmp_path, printer={"nozzle_diameter": value})
        assert plate_needs(profiles)["nozzle_diameter_mm"] is None

    @pytest.mark.parametrize("value", [_GONE, [], "PLA", [""], [None], [3], {}])
    def test_an_unreadable_material_reads_null(self, tmp_path, value):
        assert plate_needs(_profiles_with(tmp_path, filament={"filament_type": value}))["material"] is None

    def test_an_unreadable_profile_file_reads_null_never_a_failure(self, tmp_path):
        (tmp_path / "printer.json").write_text("[1, 2")
        (tmp_path / "filament.json").write_text("[]")
        profiles = SliceProfiles(tmp_path / "printer.json", tmp_path / "filament.json", DEFAULT_PROFILES.process)
        assert plate_needs(profiles) == {"material": None, "nozzle_diameter_mm": None, "nozzle_flow": None,
                                         "printer_model": None, "filament_id": None, "filament_profile": None}

    def test_the_contracts_table_of_filament_profile_names_is_the_catalogs(self):
        """The table the relay names a printer's spool by (contracts/sliced-file.md, "Filament
        profile names") is this catalog's ids and short names; written by
        scripts/write_filament_profile_names.py when the catalog changes."""
        written = json.loads(FILAMENT_PROFILE_NAMES.read_text())
        assert written == print_config.filament_profile_names(), \
            "run: uv run --project slice python slice/scripts/write_filament_profile_names.py"
        assert written["GFG99"] == "Generic PETG"

    def test_every_filled_petg_profile_reports_a_material_other_than_petg(self, catalog):
        """For a Bambu Lab printer the relay compares materials only (a spool of the plate's
        material and another profile is a match), so a carbon- or glass-filled PETG must not say plain `PETG`."""
        filled = {}
        for name in catalog.filament_names():
            if catalog.filament_material(name) is None and "PETG" in name.upper() and any(f in name.upper() for f in ("-CF", "-GF", " CF", " GF")):
                filled[name] = catalog.filament_profile(name)["filament_type"][0]
        assert "Bambu PETG-CF @BBL H2S" in filled and "Generic PETG-CF @BBL H2S" in filled
        assert {name: material for name, material in filled.items() if material == "PETG"} == {}

    def test_one_id_with_two_names_is_refused(self, tmp_path):
        (tmp_path / "filament").mkdir()
        for i, name in enumerate(["A PETG @BBL H2S", "B PETG @BBL H2S"]):
            (tmp_path / "filament" / f"{i}.json").write_text(json.dumps(
                {"shared": {"filament_id": "GFX01"}, "profiles": {name: {"fits": [], "settings": {"name": name}}}}))
        with pytest.raises(ValueError):
            print_config.filament_profile_names(tmp_path)

    def test_one_id_of_several_profiles_of_one_catalog_filament_is_one_name(self, tmp_path):
        (tmp_path / "filament").mkdir()
        (tmp_path / "filament" / "a.json").write_text(json.dumps(
            {"shared": {"filament_id": "GFX01"},
             "profiles": {n: {"fits": [], "settings": {"name": n}} for n in ("A PETG @BBL H2S", "A PETG @BBL A1")}}))
        assert print_config.filament_profile_names(tmp_path) == {"GFX01": "A PETG"}

    def test_every_catalog_printer_has_a_nozzle_diameter_and_a_volume_type(self, catalog):
        for name in catalog.printer_names():
            profile = json.loads(catalog.profile_path("printer", name).read_text())
            needs = plate_needs(SliceProfiles(catalog.profile_path("printer", name), DEFAULT_PROFILES.filament,
                                              DEFAULT_PROFILES.process))
            assert needs["nozzle_diameter_mm"] is not None and needs["nozzle_flow"] is not None, (name, profile.get(
                "nozzle_diameter"), profile.get("nozzle_volume_type"))

    @pytest.mark.parametrize("share", range(12))
    def test_every_catalog_filament_has_a_type(self, catalog, share):
        for name in sorted(catalog.filament_names())[share::12]:
            needs = plate_needs(SliceProfiles(DEFAULT_PROFILES.printer, catalog.profile_path("filament", name),
                                              DEFAULT_PROFILES.process))
            assert needs["material"] is not None, name
