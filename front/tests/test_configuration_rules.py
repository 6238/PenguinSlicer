"""The rules a format 2 document (an Onshape group's differences) is held to: rules 1 to 4
and 6 as format 1's, and rules 7 to 12 (contracts/configuration.md, "Format 2, an Onshape group's differences",
"Rules added to 'When a document is invalid'"), each broken on purpose with its path; and the
answer a save breaking one gets, `422 front.configuration_invalid`, a failure of the service
with `where.path` (contracts/wizard-front-server.md, "`PUT /api/configuration`, format 2")."""

import copy
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, sign_in
from penguin_front.configuration_formats import parse_differences
from penguin_front.errors import SERVICE_MESSAGE, SERVICE_REMEDY

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
DIFFERENCES = json.loads((EXAMPLES / "configuration-differences.json").read_text())
INVALID_EXAMPLE = json.loads((EXAMPLES / "wizard-front" / "configuration-invalid.json")
                             .read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
SAVE = "w2n8k4q7x1m5c9v3b6zt"


def changed(document, path, value):
    """`document` with the field at `path` (keys and list indexes) set to `value`, or removed
    when `value` is `REMOVE`."""
    document = copy.deepcopy(document)
    *into, last = path
    at = document
    for key in into:
        at = at[key]
    if value is REMOVE:
        del at[last]
    else:
        at[last] = value
    return document


REMOVE = object()
ADDED = ("filaments", "added", 0)
ADDED_PROFILE = ADDED + ("profiles", 0)
CHANGED = ("filaments", "changed", 0)
CHANGED_PROFILE = CHANGED + ("profiles", "changed", 0)

#: (rule, path named, the change that breaks it)
BROKEN = [
    (1, "", b"not json"),
    (1, "", b"[1, 2]"),
    (1, "", b'{"format": 2, "note": "' + b"x" * 262_144 + b'"}'),
    (2, "format", (("format",), REMOVE)),
    (2, "format", (("format",), 1)),
    (2, "format", (("format",), 3)),
    (2, "format", (("format",), "2")),
    (4, "upload_units", (("upload_units",), "cm")),
    (4, "filaments.added[0].name", (ADDED + ("name",), "")),
    (4, "filaments.added[0].name", (ADDED + ("name",), "n" * 41)),
    (4, "filaments.added[0].profiles", (ADDED + ("profiles",), [])),
    (4, "filaments.added[0].profiles[0].purpose", (ADDED_PROFILE + ("purpose",), "")),
    (4, "filaments.changed[0].name", (CHANGED + ("name",), 7)),
    (4, "filaments.changed[0].profiles.changed[1].purpose",
     (CHANGED + ("profiles", "changed", 1, "purpose"), "p" * 121)),
    (3, "filaments.added[0].catalog_filament", ((ADDED + ("catalog_filament",)), REMOVE)),
    (7, "filaments.changed[0].id", (CHANGED + ("id",), REMOVE)),
    (6, "filaments.added[0].profiles[0].overrides.wall_loops",
     (ADDED_PROFILE + ("overrides", "wall_loops"), 4)),
    (6, "filaments.changed[0].profiles.changed[1].overrides." + "w" * 101,
     (CHANGED + ("profiles", "changed", 1, "overrides"), {"w" * 101: "1"})),
    (7, "filaments.added[0].id", (ADDED + ("id",), "K3V9Q2MA")),
    (7, "filaments.added[0].id", (ADDED + ("id",), "dpetgxyz1")),
    (7, "filaments.added[0].id", (ADDED + ("id",), "")),
    (7, "filaments.added[0].profiles[0].id", (ADDED_PROFILE + ("id",), REMOVE)),
    (7, "filaments.added[0].profiles[0].id", (ADDED_PROFILE + ("id",), "dshort")),
    (7, "filaments.removed[0]", (("filaments", "removed", 0), "d/pla")),
    (7, "filaments.changed[0].profiles.added[0].id",
     (CHANGED + ("profiles", "added", 0, "id"), "x" * 17)),
    (8, "download_printers", (("download_printers",), {"printer": "x"})),
    (8, "download_printers[0].nozzle_flow",
     (("download_printers", 0, "nozzle_flow"), "fast")),
    (8, "download_printers[0].printer", (("download_printers", 0, "printer"), "")),
    (8, "download_printers[0].colour", (("download_printers", 0, "colour"), "red")),
    (8, "download_printers[1]", (("download_printers",), [
        {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"},
        {"printer": "Bambu Lab X1 Carbon 0.6 nozzle", "nozzle_flow": "high_flow"}])),
    (8, "download_printers", (("download_printers",), [
        {"printer": f"Bambu Lab M{n} 0.4 nozzle", "nozzle_flow": "standard"}
        for n in range(11)])),
    (9, "filaments.added[0].profiles[0].layers", (ADDED_PROFILE + ("layers",), REMOVE)),
    (9, "filaments.changed[0].profiles.changed[0].layers",
     (CHANGED_PROFILE + ("layers",), "fine")),
    (10, "filaments.added[0].profiles[0].filament_overrides",
     (ADDED_PROFILE + ("filament_overrides",), ["fan"])),
    (10, "filaments.added[0].profiles[0].filament_overrides.nozzle_temperature",
     (ADDED_PROFILE + ("filament_overrides", "nozzle_temperature"), {"fast": "250"})),
    (10, "filaments.added[0].profiles[0].filament_overrides.nozzle_temperature",
     (ADDED_PROFILE + ("filament_overrides", "nozzle_temperature"), {})),
    (10, "filaments.added[0].profiles[0].filament_overrides.nozzle_temperature",
     (ADDED_PROFILE + ("filament_overrides", "nozzle_temperature"), 250)),
    (10, "filaments.added[0].profiles[0].filament_overrides.nozzle_temperature",
     (ADDED_PROFILE + ("filament_overrides", "nozzle_temperature"), None)),
    (10, "filaments.added[0].profiles[0].filament_overrides." + "f" * 101,
     (ADDED_PROFILE + ("filament_overrides",), {"f" * 101: "1"})),
    (11, "filaments", (("filaments",), [])),
    (11, "filaments.added", (("filaments", "added"), {})),
    (11, "filaments.added[0].catalog_filament",
     (ADDED + ("catalog_filament",), "Generic PETG @BBL H2S")),
    (11, "filaments.added[0].catalog_filament", (ADDED + ("catalog_filament",), "g" * 81)),
    (11, "filaments.added[0].colour", (ADDED + ("colour",), "#202020")),
    (11, "order", (("order",), ["dpetg"])),
    (11, "filaments.added[0].profiles[0].processes",
     (ADDED_PROFILE + ("processes",), ["0.20mm Standard @BBL H2S"])),
    (11, "filaments.changed[0].profiles.changed[0].note",
     (CHANGED_PROFILE + ("note",), "a note")),
    (12, "saved", (("saved",), "yesterday")),
    (12, "saved.save", (("saved", "save"), "short")),
    (12, "saved.by", (("saved", "by"), {"name": ""})),
    (12, "saved.at", (("saved", "at"), "2026-12-15 23:32")),
    (12, "saved.when", (("saved", "when"), "now")),
]


def raw_of(case):
    if isinstance(case, bytes):
        return case
    path, value = case
    return json.dumps(changed(DIFFERENCES, path, value)).encode()


def case_id(case):
    return f"rule{case[0]}-{case[1] or 'document'}"[:80]


def test_the_contracts_differences_are_valid():
    assert parse_differences(json.dumps(DIFFERENCES).encode()) == (DIFFERENCES, None)


def test_the_least_differences_are_valid():
    assert parse_differences(b'{"format": 2}')[1] is None


@pytest.mark.parametrize("rule, path, case", BROKEN, ids=[case_id(c) for c in BROKEN])
def test_each_rule_broken_on_purpose_is_named_with_its_path(rule, path, case):
    document, broken = parse_differences(raw_of(case))
    assert document is None
    assert (broken.rule, broken.path) == (rule, path), broken


def test_a_document_of_exactly_256_kb_breaks_no_rule_and_one_byte_more_does():
    head = b'{"format": 2'
    exact = head + b" " * (262_144 - len(head) - 1) + b"}"
    assert len(exact) == 262_144 and parse_differences(exact)[1] is None
    assert parse_differences(exact + b" ")[1].rule == 1


def test_a_changed_entry_may_map_a_name_or_a_flow_to_null():
    document = changed(DIFFERENCES, CHANGED_PROFILE + ("filament_overrides",),
                       {"fan_max_speed": None, "nozzle_temperature": {"standard": None}})
    assert parse_differences(json.dumps(document).encode())[1] is None


def test_an_added_entry_may_not_map_a_name_to_null():
    document = changed(DIFFERENCES, ADDED_PROFILE + ("overrides",), {"wall_loops": None})
    assert parse_differences(json.dumps(document).encode())[1].rule == 6


def test_two_added_filaments_of_one_name_break_rule_4():
    document = copy.deepcopy(DIFFERENCES)
    twin = copy.deepcopy(document["filaments"]["added"][0])
    twin["id"] = "k3v9q2mb"
    document["filaments"]["added"].append(twin)
    broken = parse_differences(json.dumps(document).encode())[1]
    assert (broken.rule, broken.path) == (4, "filaments.added[1].name")


def test_a_repeated_id_breaks_rule_7():
    document = copy.deepcopy(DIFFERENCES)
    document["filaments"]["changed"].append({"id": "dpetg", "name": "Again"})
    broken = parse_differences(json.dumps(document).encode())[1]
    assert (broken.rule, broken.path) == (7, "filaments.changed[1].id")


def test_the_lowest_rule_broken_is_the_one_named():
    document = changed(DIFFERENCES, ADDED_PROFILE + ("layers",), "fine")
    document = changed(document, ("format",), 3)
    assert parse_differences(json.dumps(document).encode())[1].rule == 2


# The answer a save gets.

@pytest.fixture
def client(tmp_path, clock):
    client = front(tmp_path, clock, Lines()).test_client()
    sign_in(client)
    return client


def test_a_save_breaking_a_rule_is_a_failure_of_the_service_with_its_path(client, tmp_path):
    document = changed(DIFFERENCES, CHANGED_PROFILE + ("layers",), "fine")
    answer = client.put("/api/configuration", headers=GROUP,
                        json={"differences": document, "based_on": None, "save": SAVE})
    assert answer.status_code == 422
    report = answer.get_json()
    assert set(report) == set(INVALID_EXAMPLE)
    assert (report["code"], report["message"], report["remedy"], report["retryable"]) == \
        ("front.configuration_invalid", SERVICE_MESSAGE, SERVICE_REMEDY, False)
    assert report["where"] == INVALID_EXAMPLE["where"]
    assert "rule 9" in report["detail"] and '"fine"' in report["detail"]
    assert not (tmp_path / "state" / "config-2").exists()


def put(client, differences):
    return client.put("/api/configuration", headers=GROUP,
                      json={"differences": differences, "based_on": None, "save": SAVE})


# Rule 4's "no filament, a filament with no profile", held on the merged configuration at
# every save and preview (the review of the whole of stage 1, finding 2): the screens prevent
# both, a request made by hand or a file must not leave the Onshape group with a
# configuration the page refuses.

def test_a_save_removing_every_filament_is_refused_by_rule_4_and_writes_nothing(
        client, tmp_path):
    answer = put(client, {"format": 2,
                          "filaments": {"removed": ["dpetg", "dpla", "dgflex"]}})
    assert answer.status_code == 422
    report = answer.get_json()
    assert (report["code"], report["where"]) == ("front.configuration_invalid",
                                                 {"path": "filaments"})
    assert report["detail"].endswith(
        "rule 4, at filaments: the configuration holds no filament")
    assert not (tmp_path / "state" / "config-2").exists()


def test_a_save_removing_every_profile_of_a_filament_is_refused_by_rule_4_with_its_path(
        client, tmp_path):
    answer = put(client, {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "name": "Black PETG"},
        {"id": "dpla", "profiles": {"removed": ["dplastd"]}}]}})
    assert answer.status_code == 422
    report = answer.get_json()
    assert report["where"] == {"path": "filaments.changed[1].profiles"}
    assert report["detail"].endswith(
        'rule 4, at filaments.changed[1].profiles: the filament "PLA" holds no profile')
    assert not (tmp_path / "state" / "config-2").exists()


def test_a_preview_of_a_file_leaving_no_filament_is_refused_as_the_files(client):
    answer = client.post("/api/configuration/file-preview", headers=GROUP, json={
        "differences": {"format": 2, "filaments": {"removed": ["dpetg", "dpla", "dgflex"]}},
        "from_file": {"group": "6238", "entry": SAVE}})
    assert answer.status_code == 422
    report = answer.get_json()
    assert report["code"] == "front.configuration_file_invalid"
    assert report["where"] == {"why": "rule", "path": "filaments"}


def test_stored_differences_leaving_no_filament_read_as_unusable(client, tmp_path):
    stored = tmp_path / "state" / "config-2" / "dev-group.json"
    stored.parent.mkdir(parents=True)
    stored.write_text(json.dumps({"format": 2, "filaments": {
        "removed": ["dpetg", "dpla", "dgflex"]}}))
    answer = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    assert answer["unusable"] == {"why": "the configuration holds no filament (rule 4)"}
    assert answer["differences"] is None
    assert [f["id"] for f in answer["configuration"]["filaments"]] == \
        ["dgflex", "dpetg", "dpla"]


def test_a_format_1_document_sent_as_a_page_of_before_would_is_refused_by_rule_2(
        client, tmp_path):
    hand_written = json.loads((EXAMPLES / "configuration-hand-written.json")
                              .read_text())
    answer = client.put("/api/configuration", headers=GROUP,
                        json={"configuration": hand_written, "based_on": None})
    assert answer.status_code == 422
    report = answer.get_json()
    assert report["code"] == "front.configuration_invalid" and "rule 2" in report["detail"]
    assert not (tmp_path / "state" / "config").exists()
    assert not (tmp_path / "state" / "config-2").exists()
