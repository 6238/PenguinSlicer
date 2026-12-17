"""The merge of the built-in default with an Onshape group's differences
(docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md, "An Onshape group's
differences, format 2", "Merging" and "Names in one place"; contracts/configuration.md, "To
be built: format 2"). Pure functions: each test builds its default and differences."""

import copy
import json
from pathlib import Path

import pytest

from penguin_front import configuration_merge
from penguin_front.configuration_merge import DEFAULT_2, merged

TO_BE_BUILT = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "to-be-built"
DIFFERENCES = json.loads((TO_BE_BUILT / "configuration-differences.json").read_text())
NEW = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-new.json").read_text())


def profile(id, name, layers="medium", **extra):
    return {"id": id, "name": name, "purpose": f"for {name}", "layers": layers, **extra}


def filament(id, name, profiles, catalog="Generic PETG"):
    return {"id": id, "name": name, "catalog_filament": catalog, "profiles": profiles}


def default(*filaments, dropped=(), changes=()):
    return {"format": 2, "default_version": "2026-12-14.1", "upload_units": "mm",
            "filaments": list(filaments), "dropped": list(dropped), "changes": list(changes)}


PETG = filament("dpetg", "PETG", [profile("dpetgs", "Structural",
                                          overrides={"wall_loops": "6", "enable_support": "1"}),
                                  profile("dpetgd", "Draft", "thick")])
PLA = filament("dpla", "PLA", [profile("dplas", "Standard")], "Generic PLA")
DEFAULT = default(PETG, PLA)


def names(configuration):
    return [f["name"] for f in configuration["filaments"]]


def find(configuration, filament_id, profile_id=None):
    found = next(f for f in configuration["filaments"] if f["id"] == filament_id)
    if profile_id is None:
        return found
    return next(p for p in found["profiles"] if p["id"] == profile_id)


def test_the_contracts_differences_merge_to_the_contracts_merged_configuration():
    assert merged(DEFAULT_2, DIFFERENCES) == NEW["configuration"]


def test_no_differences_give_the_built_in_default_with_no_printer_for_download():
    result = merged(DEFAULT_2, None)
    assert result["format"] == 2 and result["download_printers"] == []
    assert result["upload_units"] == DEFAULT_2["upload_units"]
    assert {f["id"] for f in result["filaments"]} == {f["id"] for f in DEFAULT_2["filaments"]}
    assert "dropped" not in result and "changes" not in result \
        and "default_version" not in result


def test_filaments_are_sorted_by_name_after_case_folding():
    result = merged(default(filament("db", "beta", [profile("dbs", "S")]),
                            filament("da", "Alpha", [profile("das", "S")]),
                            filament("dc", "Gamma", [profile("dcs", "S")])), None)
    assert names(result) == ["Alpha", "beta", "Gamma"]


def test_an_entry_added_to_the_default_reaches_a_group_with_no_differences_or_others():
    later = default(PETG, PLA, filament("dnew", "PA6-CF", [profile("dnews", "Standard")]))
    assert "PA6-CF" in names(merged(later, None))
    other = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "White PLA"}]}}
    assert "PA6-CF" in names(merged(later, other))
    removed = {"format": 2, "filaments": {"removed": ["dnew"]}}
    assert "PA6-CF" not in names(merged(later, removed))


def test_a_changed_field_is_kept_over_a_default_change_and_an_unchanged_one_follows():
    ours = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgs", "purpose": "our words"}]}}]}}
    later = copy.deepcopy(DEFAULT)
    structural = later["filaments"][0]["profiles"][0]
    structural["purpose"], structural["layers"] = "new words", "thin"
    got = find(merged(later, ours), "dpetg", "dpetgs")
    assert got["purpose"] == "our words" and got["layers"] == "thin"


def test_a_changed_setting_leaves_the_defaults_later_change_to_another_setting():
    ours = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
        {"id": "dpetgs", "layers": "thick", "overrides": {"wall_loops": "3"},
         "filament_overrides": {"fan_max_speed": "50"}}]}}]}}
    later = copy.deepcopy(DEFAULT)
    later["filaments"][0]["profiles"][0]["overrides"]["sparse_infill_density"] = "25%"
    got = find(merged(later, ours), "dpetg", "dpetgs")
    assert got["overrides"] == {"wall_loops": "3", "enable_support": "1",
                                "sparse_infill_density": "25%"}
    assert got["layers"] == "thick" and got["filament_overrides"] == {"fan_max_speed": "50"}


def test_a_name_mapped_to_null_removes_the_defaults_change_and_a_flow_merges_flow_by_flow():
    base = copy.deepcopy(DEFAULT)
    base["filaments"][0]["profiles"][0]["filament_overrides"] = {
        "nozzle_temperature": {"standard": "230", "high_flow": "245"}, "fan_min_speed": "10"}
    ours = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
        {"id": "dpetgs", "overrides": {"enable_support": None},
         "filament_overrides": {"nozzle_temperature": {"high_flow": "250"},
                                "fan_min_speed": None}}]}}]}}
    got = find(merged(base, ours), "dpetg", "dpetgs")
    assert got["overrides"] == {"wall_loops": "6"}
    assert got["filament_overrides"] == {"nozzle_temperature": {"standard": "230",
                                                                "high_flow": "250"}}


def test_profiles_keep_the_defaults_order_with_the_groups_added_after_in_the_order_added():
    ours = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"added": [
        profile("zzzzzzz1", "Zeta"), profile("aaaaaaa1", "Alpha")]}}]}}
    assert [p["name"] for p in find(merged(DEFAULT, ours), "dpetg")["profiles"]] == \
        ["Structural", "Draft", "Zeta", "Alpha"]


def test_every_profile_carries_both_maps_of_changes():
    got = find(merged(DEFAULT, None), "dpetg", "dpetgd")
    assert got["overrides"] == {} and got["filament_overrides"] == {}


def test_an_id_the_default_no_longer_holds_is_ignored():
    ours = {"format": 2, "filaments": {"removed": ["dgone"], "changed": [
        {"id": "dgone2", "name": "X"},
        {"id": "dpetg", "profiles": {"removed": ["dpetgx"], "changed": [{"id": "dpetgy",
                                                                         "name": "Y"}]}}]}}
    assert merged(DEFAULT, ours) == merged(DEFAULT, None)


DROPPED_FILAMENT = filament("dold", "Old PETG", [profile("dolds", "Standard")])
DROPPED_PROFILE = {"filament": "dpetg", "profile": profile("dpetgold", "Old way")}
WITH_DROPPED = default(PETG, PLA, dropped=[DROPPED_FILAMENT, DROPPED_PROFILE])


def test_a_dropped_entry_is_gone_for_a_group_that_did_not_use_it():
    result = merged(WITH_DROPPED, None)
    assert "Old PETG" not in names(result)
    assert "Old way" not in [p["name"] for p in find(result, "dpetg")["profiles"]]


def test_a_dropped_filament_the_group_changed_is_kept_and_marked():
    ours = {"format": 2, "filaments": {"changed": [{"id": "dold", "name": "Our old PETG"}]}}
    got = find(merged(WITH_DROPPED, ours), "dold")
    assert got["no_longer_offered"] is True and got["name"] == "Our old PETG"


def test_a_dropped_filament_the_group_added_a_profile_under_is_kept_and_marked():
    ours = {"format": 2, "filaments": {"changed": [
        {"id": "dold", "profiles": {"added": [profile("k3v9q2mz", "Ours")]}}]}}
    got = find(merged(WITH_DROPPED, ours), "dold")
    assert got["no_longer_offered"] is True
    assert [p["name"] for p in got["profiles"]] == ["Standard", "Ours"]


def test_a_dropped_profile_the_group_changed_is_kept_and_marked():
    ours = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgold", "layers": "thin"}]}}]}}
    got = find(merged(WITH_DROPPED, ours), "dpetg", "dpetgold")
    assert got["no_longer_offered"] is True and got["layers"] == "thin"
    assert "no_longer_offered" not in find(merged(WITH_DROPPED, ours), "dpetg")


def test_a_dropped_filament_comes_back_when_its_leaving_would_leave_no_filament():
    ours = {"format": 2, "filaments": {"removed": ["dpetg", "dpla"]}}
    result = merged(WITH_DROPPED, ours)
    assert names(result) == ["Old PETG"] and result["filaments"][0]["no_longer_offered"]


def test_a_dropped_profile_comes_back_when_its_leaving_would_leave_its_filament_empty():
    ours = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"removed": ["dpetgs", "dpetgd"]}}]}}
    got = find(merged(WITH_DROPPED, ours), "dpetg")
    assert [(p["name"], p.get("no_longer_offered")) for p in got["profiles"]] == \
        [("Old way", True)]


# Names in one place: one test for each order of a clash.

def test_the_group_renames_then_the_default_adds_that_name():
    ours = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "PA6-CF"}]}}
    later = default(PETG, PLA, filament("dpa", "PA6-CF", [profile("dpas", "S")]))
    result = merged(later, ours)
    assert [(f["id"], f["name"]) for f in result["filaments"] if f["name"] == "PA6-CF"] == \
        [("dpla", "PA6-CF")]
    assert all("display_suffix" not in f for f in result["filaments"])


def test_the_default_renames_one_to_a_name_the_groups_renamed_one_holds():
    ours = {"format": 2, "filaments": {"changed": [
        {"id": "dpla", "name": "Black PETG"},
        {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgs", "layers": "thin"}]}}]}}
    later = copy.deepcopy(DEFAULT)
    later["filaments"][0]["name"] = "Black PETG"
    shown = [(f["id"], f.get("display_suffix")) for f in merged(later, ours)["filaments"]]
    assert sorted(shown) == [("dpetg", " (PenguinSlicer)"), ("dpla", None)]


def test_the_default_renames_one_the_group_changed_to_a_name_its_added_one_holds():
    ours = {"format": 2, "filaments": {
        "added": [filament("k3v9q2ma", "Tough PETG", [profile("r8t2w5nc", "S")])],
        "changed": [{"id": "dpetg", "profiles": {"changed": [{"id": "dpetgs",
                                                              "layers": "thin"}]}}]}}
    later = copy.deepcopy(DEFAULT)
    later["filaments"][0]["name"] = "Tough PETG"
    result = merged(later, ours)
    shown = {f["id"]: f.get("display_suffix") for f in result["filaments"]}
    assert shown == {"dpetg": " (PenguinSlicer)", "k3v9q2ma": None, "dpla": None}


def test_a_default_profile_holding_no_differences_gives_way_to_an_added_one_of_its_name():
    ours = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"added": [
        profile("k3v9q2ma", "Draft", "thin")]}}]}}
    got = find(merged(DEFAULT, ours), "dpetg")
    assert [(p["id"], p["name"]) for p in got["profiles"]] == \
        [("dpetgs", "Structural"), ("k3v9q2ma", "Draft")]


def test_the_merge_never_changes_what_it_was_given():
    before = (copy.deepcopy(DEFAULT_2), copy.deepcopy(DIFFERENCES))
    merged(DEFAULT_2, DIFFERENCES)
    assert (DEFAULT_2, DIFFERENCES) == before


@pytest.mark.parametrize("changes, version", [
    ([{"at": "2026-12-14", "lines": []}], "2026-12-14.1"),
    ([{"at": "2026-12-14", "lines": []}, {"at": "2027-01-03", "lines": []}], "2027-01-03.2")])
def test_default_version_is_derived_from_changes(changes, version):
    assert configuration_merge.default_version_of(changes) == version
