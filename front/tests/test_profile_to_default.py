"""The copy command: a profile made on the page shipped with PenguinSlicer, `python -m
penguin_front profile-to-default` (docs/specs/2026-12-15-group-profiles-design-details.md, "A
profile made on the page, shipped with PenguinSlicer"). Run on a built-in default in a
temporary folder, against the stand-in for the slice service."""

import copy
import io
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front import configuration, profile_to_default
from penguin_front.configuration_formats import default_problem, is_default_id
from penguin_front.configuration_merge import (DEFAULT_2, DEFAULT_2_BYTES, default_version_of,
                                               merged)
from penguin_front.profile_to_default import Refused, copy_profile

TO_BE_BUILT = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "to-be-built"
ENTRIES = json.loads((TO_BE_BUILT / "slice-http" / "catalog-entries.json").read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
TODAY = "2026-12-17"
LOW_FAN = {"id": "m4x7b2qe", "name": "Low fan", "purpose": "tall thin parts that warp",
           "layers": "thick", "overrides": {"enable_support": "1", "wall_loops": "3"},
           "filament_overrides": {"fan_max_speed": "50",
                                  "nozzle_temperature": {"high_flow": "250"}}}
UNDER_PETG = {"format": 2, "filaments": {"changed": [
    {"id": "dpetg", "profiles": {"added": [LOW_FAN]}}]}}
AS_NEW = {"format": 2, "filaments": {"added": [
    {"id": "k3v9q2ma", "name": "PA6-CF", "catalog_filament": "Generic PA6-CF",
     "profiles": [dict(LOW_FAN, id="r8t2w5nc")]}]}}


def catalog(alias, offered=True, lost=False):
    """The slice service's answer to `POST /catalog/entries` for one alias."""
    answer = copy.deepcopy(ENTRIES)
    answer["filaments"] = [] if lost else [dict(ENTRIES["filaments"][0], alias=alias,
                                                offered=offered)]
    answer["lost"]["filaments"] = [alias] if lost else []
    return answer


@pytest.fixture
def app(tmp_path, clock, standin):
    app = front(tmp_path, clock, Lines(), PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def saved_through_put(client, differences):
    answer = client.put("/api/configuration", headers=GROUP, json={
        "differences": differences, "based_on": None, "save": "a" * 20})
    assert answer.status_code == 200, answer.get_json()
    return client.get("/api/configuration?shape=new", headers=GROUP).get_json()["configuration"]


def profile_of(configuration_, filament, profile):
    found = next(f for f in configuration_["filaments"] if f["name"] == filament)
    return next(p for p in found["profiles"] if p["name"] == profile)


@pytest.mark.parametrize("differences, filament, alias", [
    (UNDER_PETG, "PETG", "Generic PETG"), (AS_NEW, "PA6-CF", "Generic PA6-CF")],
    ids=["under-an-existing-filament", "as-a-new-filament"])
def test_a_saved_profile_is_copied_into_the_built_in_default(
        client, differences, filament, alias):
    source = saved_through_put(client, differences)
    new, said = copy_profile(source, DEFAULT_2, filament=filament, profile="Low fan",
                             catalog=catalog(alias), today=TODAY)
    assert default_problem(new) is None
    assert new["changes"][:-1] == DEFAULT_2["changes"]
    [line] = new["changes"][-1]["lines"]
    assert new["changes"][-1]["at"] == TODAY
    assert {k: line[k] for k in ("what", "how", "name", "filament")} == \
        {"what": "profile", "how": "added", "name": "Low fan", "filament": filament}
    assert new["default_version"] == default_version_of(new["changes"]) != \
        DEFAULT_2["default_version"]
    copied = profile_of({"filaments": new["filaments"]}, filament, "Low fan")
    assert copied["id"] == line["id"] and is_default_id(copied["id"])
    every_id = {p["id"] for f in DEFAULT_2["filaments"] for p in f["profiles"]} | \
        {f["id"] for f in DEFAULT_2["filaments"]}
    assert copied["id"] not in every_id
    target = next(f for f in new["filaments"] if f["name"] == filament)
    assert is_default_id(target["id"]) and target["catalog_filament"] == alias
    assert "Low fan" in said and filament in said
    # An Onshape group with no differences reads the same profile from the new default:
    # what a plate configuration takes from it (Layers, overrides, filament changes) is equal.
    original = profile_of(source, filament, "Low fan")
    shipped = profile_of(merged(new, None), filament, "Low fan")
    for key in ("layers", "overrides", "filament_overrides", "purpose"):
        assert shipped[key] == original[key]


def test_the_source_onshape_group_still_sees_its_own_profile_once(client, monkeypatch):
    source = saved_through_put(client, UNDER_PETG)
    new, _ = copy_profile(source, DEFAULT_2, filament="PETG", profile="Low fan",
                          catalog=catalog("Generic PETG"), today=TODAY)
    monkeypatch.setattr(configuration, "DEFAULT_2", new)
    read = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    petg = next(f for f in read["configuration"]["filaments"] if f["id"] == "dpetg")
    assert [p["id"] for p in petg["profiles"] if p["name"] == "Low fan"] == ["m4x7b2qe"]


def test_a_profile_of_that_name_already_under_the_filament_is_refused():
    taken = copy.deepcopy(DEFAULT_2)
    source = {"filaments": [dict(taken["filaments"][0], profiles=[dict(LOW_FAN)])]}
    taken["filaments"][0]["profiles"].append(dict(LOW_FAN, id="dpetglowfan"))
    with pytest.raises(Refused, match=r"^The built-in default already has a profile named "
                                      r"Low fan under PETG\.$"):
        copy_profile(source, taken, filament="PETG", profile="Low fan",
                     catalog=catalog("Generic PETG"), today=TODAY)


def test_a_filament_of_that_name_on_another_catalog_filament_is_refused():
    source = {"filaments": [{"id": "k3v9q2ma", "name": "PETG", "catalog_filament":
                             "Bambu PETG HF", "profiles": [LOW_FAN]}]}
    with pytest.raises(Refused, match=r"^The built-in default already has a filament named "
                                      r"PETG on another catalog filament \(Generic PETG\)\.$"):
        copy_profile(source, DEFAULT_2, filament="PETG", profile="Low fan",
                     catalog=catalog("Bambu PETG HF"), today=TODAY)


@pytest.mark.parametrize("answer, sentence", [
    (catalog("Generic PETG", lost=True),
     "The catalog no longer holds the filament Generic PETG that Low fan prints with."),
    (catalog("Generic PETG", offered=False),
     "The catalog does not offer the filament Generic PETG that Low fan prints with.")])
def test_a_catalog_filament_lost_or_not_offered_is_refused(answer, sentence):
    source = {"filaments": [dict(DEFAULT_2["filaments"][0], profiles=[LOW_FAN])]}
    with pytest.raises(Refused) as refused:
        copy_profile(source, DEFAULT_2, filament="PETG", profile="Low fan", catalog=answer,
                     today=TODAY)
    assert str(refused.value) == sentence


def test_a_result_breaking_a_rule_of_the_built_in_default_is_refused():
    full = copy.deepcopy(DEFAULT_2)
    full["filaments"] += [dict(full["filaments"][1], id=f"dfill{n}", name=f"Fill {n}")
                          for n in range(17)]
    source = {"filaments": [{"id": "k3v9q2ma", "name": "PA6-CF",
                             "catalog_filament": "Generic PA6-CF", "profiles": [LOW_FAN]}]}
    with pytest.raises(Refused, match=r"^The written file would break a rule of the built-in "
                                      r"default: filaments is not a list of 1 to 20"):
        copy_profile(source, full, filament="PA6-CF", profile="Low fan",
                     catalog=catalog("Generic PA6-CF"), today=TODAY)


def test_a_profile_the_onshape_group_does_not_have_is_refused():
    with pytest.raises(Refused, match=r"^The Onshape group has no profile named Low fan "
                                      r"under PETG\.$"):
        copy_profile({"filaments": DEFAULT_2["filaments"]}, DEFAULT_2, filament="PETG",
                     profile="Low fan", catalog=catalog("Generic PETG"), today=TODAY)


# The command.

def run(tmp_path, standin, clock, *args):
    out = io.StringIO()
    default, example = tmp_path / "default.json", tmp_path / "example.json"
    for path in (default, example):
        if not path.exists():
            path.write_bytes(DEFAULT_2_BYTES)
    code = profile_to_default.main(
        ["--group", "dev-group", "--filament", "PETG", "--profile", "Low fan",
         "--state-dir", str(tmp_path / "state"), "--slice-url", standin.url,
         "--default", str(default), "--example", str(example), *args],
        environ={}, stdout=out, stderr=out, clock=clock)
    return code, out.getvalue(), default, example


def test_the_command_writes_the_default_and_its_contract_example_alike(client, tmp_path,
                                                                       standin, clock):
    saved_through_put(client, UNDER_PETG)
    standin.answer_next("POST", "/catalog/entries", 200, catalog("Generic PETG"))
    code, said, default, example = run(tmp_path, standin, clock)
    assert code == 0, said
    assert default.read_bytes() == example.read_bytes() != DEFAULT_2_BYTES
    written = json.loads(default.read_bytes())
    assert default_problem(written) is None
    assert "Low fan" in said and written["default_version"] in said


def test_the_command_without_a_state_bucket_stops_naming_the_setting(tmp_path, clock):
    out = io.StringIO()
    code = profile_to_default.main(["--group", "g", "--filament", "PETG", "--profile", "P",
                                    "--default", str(tmp_path / "unread.json")],
                                   environ={}, stdout=out, stderr=out, clock=clock)
    assert (code, out.getvalue().strip()) == \
        (2, "stopped: PENGUIN_R2_ENDPOINT is not set (or give --state-dir)")


def test_the_command_stops_when_the_slice_service_does_not_answer(client, tmp_path, standin,
                                                                  clock):
    saved_through_put(client, UNDER_PETG)
    standin.unreachable()
    code, said, default, _ = run(tmp_path, standin, clock)
    assert code == 1 and said.startswith("stopped: ")
    assert default.read_bytes() == DEFAULT_2_BYTES


def test_the_command_refusing_says_why_exits_2_and_writes_nothing(client, tmp_path, standin,
                                                                  clock):
    saved_through_put(client, UNDER_PETG)
    standin.answer_next("POST", "/catalog/entries", 200, catalog("Generic PETG", lost=True))
    code, said, default, example = run(tmp_path, standin, clock)
    assert code == 2
    assert said.strip() == ("The catalog no longer holds the filament Generic PETG that Low "
                            "fan prints with.")
    assert default.read_bytes() == example.read_bytes() == DEFAULT_2_BYTES
