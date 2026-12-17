"""The checked-in table of layers (profiles/layers-table.json), held to the checked-in catalog
and the offered list (the profiles design's "The table of layers", "Checked")."""
import json

import pytest

from flatten_orca_profiles import NOT_GENERAL_PURPOSE, family
from penguin_slice.catalog import LAYERS_PATH, Catalog


@pytest.fixture(scope="module")
def catalog():
    return Catalog.load()


@pytest.fixture(scope="module")
def table():
    return json.loads(LAYERS_PATH.read_text())


#: The four H2S rows, written by hand from Orca 2.4.2's files (the profiles design, seen Thu
#: 2026-12-17).
H2S_ROWS = {
    "Bambu Lab H2S 0.2 nozzle": {
        "thin": "0.10mm Standard @BBL H2S 0.2 nozzle", "medium": "0.10mm Standard @BBL H2S 0.2 nozzle",
        "thick": "0.12mm Balanced Quality @BBL H2S 0.2 nozzle", "thin_as_medium": True, "thick_as_medium": False},
    "Bambu Lab H2S 0.4 nozzle": {
        "thin": "0.16mm Standard @BBL H2S", "medium": "0.20mm Standard @BBL H2S", "thick": "0.24mm Standard @BBL H2S",
        "thin_as_medium": False, "thick_as_medium": False},
    "Bambu Lab H2S 0.6 nozzle": {
        "thin": "0.18mm Balanced Quality @BBL H2S 0.6 nozzle", "medium": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
        "thick": "0.30mm Standard @BBL H2S 0.6 nozzle", "thin_as_medium": False, "thick_as_medium": False},
    "Bambu Lab H2S 0.8 nozzle": {
        "thin": "0.24mm Balanced Quality @BBL H2S 0.8 nozzle", "medium": "0.32mm Balanced Quality @BBL H2S 0.8 nozzle",
        "thick": "0.40mm Standard @BBL H2S 0.8 nozzle", "thin_as_medium": False, "thick_as_medium": False},
}


def test_the_four_h2s_rows_are_the_hand_written_ones(table):
    assert {name: table["rows"][name] for name in H2S_ROWS} == H2S_ROWS


def test_there_is_a_row_for_every_printer_profile_and_its_orca_version_is_the_catalogs(catalog, table):
    assert set(table["rows"]) == set(catalog.printer_names())
    assert table["orca_version"] == catalog.orca_version


def test_every_row_names_three_offered_general_purpose_sets_fitting_every_flow_of_its_printer(catalog, table):
    for printer, row in table["rows"].items():
        for word in ("thin", "medium", "thick"):
            name = row[word]
            assert catalog.has_process(name), (printer, word, name)
            assert family(name) not in NOT_GENERAL_PURPOSE, (printer, word, name)
            assert name not in catalog.not_offered_processes, (printer, word, name)
            for flow in catalog.printer(printer)["nozzle_flows"]:
                assert catalog.fits(name, printer, flow), (printer, flow, word, name)


def test_thin_is_below_medium_and_thick_above_unless_its_flag_holds(catalog, table):
    for printer, row in table["rows"].items():
        height = {word: catalog.process_entry(row[word])["layer_height"] for word in ("thin", "medium", "thick")}
        if row["thin_as_medium"]:
            assert row["thin"] == row["medium"], printer
        else:
            assert height["thin"] < height["medium"], printer
        if row["thick_as_medium"]:
            assert row["thick"] == row["medium"], printer
        else:
            assert height["thick"] > height["medium"], printer
