"""The offered list (the wider profile catalog's details, "The offered list"): every rule the
build and the slice service hold it to, each failing with the entry's name; `removed` leaving
the catalog; the slice service not starting on a list that breaks a rule."""
import json
import shutil

import pytest

from catalog_tree import A_04, H2_02, H2_04, build
from penguin_slice.catalog import CATALOG_DIR, LAYERS_PATH, OFFERED_PATH, Catalog, CatalogError, offered_problems

PAIRS = [(H2_04, "standard"), (H2_04, "high_flow")]
ALIASES = ["Maker PLA"]
PROCESSES = ["0.20mm Standard @Maker H2"]


def problems(**lists):
    return offered_problems({"format": 1, "not_offered": [], "removed": [], **lists}, PAIRS, ALIASES, PROCESSES)


def test_an_empty_list_and_one_of_each_kind_keep_the_rules():
    assert problems() == []
    assert problems(not_offered=[{"printer": H2_04, "nozzle_flow": "standard", "reason": "r"},
                                 {"alias": "Maker PLA", "reason": "r"}],
                    removed=[{"process": "0.20mm Standard @Maker H2", "reason": "r"}]) == []


@pytest.mark.parametrize("entry, problem", [
    ({"alias": "Other PLA", "reason": "r"}, "not_offered: alias 'Other PLA': no filament of the catalog"),
    ({"printer": H2_04, "nozzle_flow": "turbo", "reason": "r"},
     f"not_offered: nozzle_flow 'turbo', printer '{H2_04}': no printer type and nozzle of the catalog"),
    ({"process": "0.21mm Made Up @Maker H2", "reason": "r"},
     "not_offered: process '0.21mm Made Up @Maker H2': no process of the catalog"),
    ({"alias": "Maker PLA", "reason": "  "}, "not_offered: alias 'Maker PLA': its reason is empty"),
    ({"alias": "Maker PLA"}, "not_offered: alias 'Maker PLA': its reason is empty"),
    ({"alias": "Maker PLA", "reason": "r", "colour": "red"}, "not_offered: alias 'Maker PLA', colour 'red': its "
                                                             "fields are not those"),
    ({"printer": H2_04, "reason": "r"}, f"not_offered: printer '{H2_04}': its fields are not those"),
    ({"alias": ["Maker PLA"], "reason": "r"}, "its fields are not those"),
    ("Maker PLA", "not_offered: an entry is not an object: 'Maker PLA'"),
])
def test_each_broken_rule_names_the_entry(entry, problem):
    found = problems(not_offered=[entry])
    assert len(found) == 1 and problem in found[0], found


def test_an_entry_twice_or_in_both_lists_is_refused():
    entry = {"alias": "Maker PLA", "reason": "r"}
    assert problems(not_offered=[entry, entry]) == ["not_offered: alias 'Maker PLA': listed twice"]
    assert problems(not_offered=[entry], removed=[dict(entry, reason="other")]) == [
        "removed: alias 'Maker PLA': listed in both lists"]


def test_a_list_of_another_shape_is_refused():
    assert offered_problems([], PAIRS, ALIASES, PROCESSES) == ["the offered list is not a JSON object"]
    assert offered_problems({"format": 2, "not_offered": [], "removed": {}, "extra": 1}, PAIRS, ALIASES,
                            PROCESSES) == ["the offered list has fields not listed: ['extra']",
                                           "the offered list's format is 2, not 1",
                                           "the offered list's removed is not a list"]


def test_the_build_fails_on_a_list_that_breaks_a_rule(tmp_path):
    offered = {"format": 1, "not_offered": [{"alias": "Gone PLA", "reason": "r"}], "removed": []}
    with pytest.raises(ValueError, match="the offered list: not_offered: alias 'Gone PLA': no filament"):
        build(tmp_path / "tree", offered=offered)


def test_removed_entries_leave_the_catalog(tmp_path):
    offered = {"format": 1, "not_offered": [], "removed": [
        {"printer": H2_04, "nozzle_flow": "high_flow", "reason": "r"},
        {"printer": A_04, "nozzle_flow": "standard", "reason": "r"},
        {"alias": "Plain PETG", "reason": "r"},
        {"process": "0.12mm Balanced Quality @Maker H2 0.2 nozzle", "reason": "r"}]}
    catalog = build(tmp_path / "tree", offered=offered)
    flows = {p["name"]: p["nozzle_flows"] for p in catalog["index"]["printers"]}
    assert flows[H2_04] == ["standard"] and A_04 not in flows
    assert "Plain PETG @Maker H2" not in catalog["filaments"]
    assert "Maker PLA @Maker A" not in catalog["filaments"]           # it fitted only the A
    assert all(f["nozzle_flow"] == "standard" for f in catalog["fits"]["Maker PLA @Maker H2"] if f["printer"] == H2_04)
    assert "0.12mm Balanced Quality @Maker H2 0.2 nozzle" not in catalog["processes"]
    assert catalog["layers"]["rows"][H2_02]["thick_as_medium"]
    assert A_04 not in catalog["layers"]["rows"]


def test_the_slice_service_does_not_start_on_a_list_that_breaks_a_rule(tmp_path):
    shutil.copytree(CATALOG_DIR, tmp_path / "catalog")
    offered = json.loads(OFFERED_PATH.read_text())
    offered["not_offered"].append({"alias": "No Such Filament", "reason": "a made-up reason"})
    (tmp_path / "offered.json").write_text(json.dumps(offered))
    with pytest.raises(CatalogError, match="not_offered: alias 'No Such Filament': no filament of the catalog"):
        Catalog.load(tmp_path / "catalog", tmp_path / "offered.json", LAYERS_PATH)
