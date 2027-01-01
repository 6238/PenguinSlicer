"""The build plate of a plate configuration: what the catalog says a printer takes and a filament
supports, the printer profile written for it, the refusals and the summary's word. What Orca makes of
it is the real-Orca suite's (tests_orca/test_build_plate.py)."""
import json

import pytest

from penguin_slice import build_plates
from penguin_slice.catalog import entries_answer, format_2_table, load_catalog
from penguin_slice.plate_configuration import form_only_problem
from penguin_slice.print_config import (
    BUILD_PLATE_NOT_SUPPORTED_MESSAGE, BUILD_PLATE_NOT_TAKEN_MESSAGE, ProfileError, check_build_plate,
    choose_profiles, plate_needs,
)
from penguin_slice.profile_check import filament_entries

P1P, H2S, A1_MINI = "Bambu Lab P1P 0.4 nozzle", "Bambu Lab H2S 0.4 nozzle", "Bambu Lab A1 mini 0.4 nozzle"
MK4S = "Prusa MK4S 0.4 nozzle"
SETS = {P1P: "0.20mm Standard @BBL P1P", H2S: "0.20mm Standard @BBL H2S"}
ALL = ["textured_plate", "hot_plate", "eng_plate", "cool_plate", "textured_cool_plate", "supertack_plate"]


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


def chosen(catalog, printer, filament, build_plate, filament_overrides=None):
    profiles = choose_profiles(printer, filament, SETS[printer], catalog, nozzle_flow="standard",
                               build_plate=build_plate)
    check_build_plate(profiles, filament_overrides or {})
    return profiles


@pytest.mark.parametrize("printer, lacks", [
    (P1P, []), (H2S, ["cool_plate", "textured_cool_plate"]), (A1_MINI, ["eng_plate", "cool_plate"])])
def test_the_table_lists_the_build_plates_a_printer_takes(catalog, printer, lacks):
    rows = format_2_table(catalog, {"settings": []})["catalog"]["printers"]
    row = next(r for r in rows if r["name"] == printer)
    assert row["build_plates"] == [word for word in ALL if word not in lacks]


def test_a_prusa_lists_no_build_plates(catalog):
    rows = format_2_table(catalog, {"settings": []})["catalog"]["printers"]
    assert all(("build_plates" in row) == row["name"].startswith("Bambu Lab") for row in rows)


def test_the_entries_give_the_temperatures_each_filament_profile_states(catalog):
    answer = entries_answer(catalog, {"printers": [], "filaments": ["Generic PETG", "Bambu ASA"]}, {})
    profiles = {p["name"]: p for f in answer["filaments"] for p in f["profiles"]}
    assert profiles["Generic PETG @BBL H2S"]["build_plates"] == {
        "textured_plate": [70, 70], "hot_plate": [70, 70], "eng_plate": [70, 70], "cool_plate": [0, 0],
        "supertack_plate": [70, 70]}
    assert "build_plates" not in profiles["Generic PETG @Prusa MK4S 0.4 nozzle"]
    # a typing mistake of Orca's: its first layer on Textured PEI is the letter V
    assert profiles["Bambu ASA @BBL X1 0.6 nozzle"]["build_plates"]["textured_plate"][0] is None


@pytest.mark.parametrize("build_plate, name, number, word", [
    (None, "Textured PEI Plate", "4", "textured_plate"), ("textured_plate", "Textured PEI Plate", "4", "textured_plate"),
    ("hot_plate", "High Temp Plate", "3", "hot_plate"), ("supertack_plate", "Supertack Plate", "6", "supertack_plate")])
def test_the_printer_profile_is_written_for_the_build_plate(catalog, build_plate, name, number, word):
    profiles = chosen(catalog, P1P, "Generic PETG @BBL P1P", build_plate)
    printer = json.loads(profiles.printer.read_text())
    assert (printer["curr_bed_type"], printer["default_bed_type"]) == (name, number)
    assert plate_needs(profiles)["build_plate"] == word


def test_the_summary_of_a_prusa_names_no_build_plate(catalog):
    profiles = choose_profiles(MK4S, "Generic PETG @Prusa MK4S 0.4 nozzle", catalog.printer(MK4S)["default_process"],
                               catalog)
    assert "build_plate" not in plate_needs(profiles)


@pytest.mark.parametrize("printer, filament, build_plate, overrides, message", [
    (H2S, "Generic PLA @BBL H2S", "cool_plate", {}, BUILD_PLATE_NOT_TAKEN_MESSAGE),
    (P1P, "Generic PETG @BBL P1P", "cool_plate", {}, BUILD_PLATE_NOT_SUPPORTED_MESSAGE),
    (P1P, "Generic PETG @BBL P1P", "textured_cool_plate", {}, BUILD_PLATE_NOT_SUPPORTED_MESSAGE),
    (P1P, "Generic PETG @BBL P1P", "hot_plate", {"hot_plate_temp": "0"}, BUILD_PLATE_NOT_SUPPORTED_MESSAGE),
    (P1P, "Generic PETG @BBL P1P", "cool_plate", {"cool_plate_temp": "40"}, BUILD_PLATE_NOT_SUPPORTED_MESSAGE),
])
def test_a_build_plate_that_cannot_be_used_is_refused(catalog, printer, filament, build_plate, overrides, message):
    with pytest.raises(ProfileError) as caught:
        chosen(catalog, printer, filament, build_plate, overrides)
    assert (caught.value.error_code, caught.value.message) == ("slice.profiles_not_offered", message)
    assert build_plate in caught.value.details


def test_a_prusa_takes_no_build_plate(catalog):
    with pytest.raises(ProfileError) as caught:
        choose_profiles(MK4S, "Generic PETG @Prusa MK4S 0.4 nozzle", catalog.printer(MK4S)["default_process"],
                        catalog, build_plate="hot_plate")
    assert caught.value.message == BUILD_PLATE_NOT_TAKEN_MESSAGE


def test_temperatures_the_user_set_make_a_build_plate_supported(catalog):
    overrides = {"cool_plate_temp": "40", "cool_plate_temp_initial_layer": "45"}
    chosen(catalog, P1P, "Generic PETG @BBL P1P", "cool_plate", overrides)


def test_every_temperature_of_a_build_plate_is_in_the_table_of_settings():
    settings = {plate.setting + end for plate in build_plates.BUILD_PLATES.values()
                for end in ("", build_plates.FIRST_LAYER)}
    assert settings <= set(filament_entries())


@pytest.mark.parametrize("value", ["High Temp Plate", "", 3, None, ["hot_plate"]])
def test_a_build_plate_that_is_none_of_the_words_is_refused(value):
    problem = form_only_problem({"printer": P1P, "build_plate": value})
    assert problem.startswith("its build_plate is not one of textured_plate, hot_plate,")


def test_a_build_plate_without_a_printer_is_refused():
    assert form_only_problem({"build_plate": "hot_plate"}) == "its build_plate is given without a printer"


def test_a_model_that_names_a_build_plate_not_known_stops_the_catalogs_build():
    with pytest.raises(ValueError, match="Glass Plate"):
        build_plates.taken_by("Smooth Cool Plate;Glass Plate")
