"""Put back from a file: the save with `from_file` and the file's preview,
`POST /api/configuration/file-preview`, with hostile files (docs/specs/2026-12-15-editing-a-
groups-configuration-design-details.md, "Put back from a file"; contracts/wizard-front-
server.md, "`POST /api/configuration/file-preview`")."""

import copy
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front import configuration_history

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
WIZARD_FRONT = EXAMPLES / "wizard-front"


def example(name):
    return json.loads((WIZARD_FRONT / name).read_text())


FROM_FILE_REQUEST = example("configuration-save-from-file-request.json")
INVALID_RULE = example("configuration-file-invalid-rule.json")
INVALID_VALUE = example("configuration-file-invalid-value.json")
PREVIEW_REQUEST = example("configuration-file-preview-request.json")
PREVIEW = example("configuration-file-preview.json")
CHECK_PROBLEMS = json.loads((EXAMPLES /"slice-http" / "profiles-check.json").read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
STORED = Path("state") / "config-2" / "dev-group.json"
FILE_NAME = FROM_FILE_REQUEST["from_file"]["file_name"]
HOT = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
    {"id": "dpetgstruct", "filament_overrides": {"nozzle_temperature": "2400"}}]}}]}}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def recorded(monkeypatch):
    calls = []
    monkeypatch.setattr(configuration_history, "record_save",
                        lambda bucket, log, **kwargs: calls.append(kwargs))
    return calls


@pytest.fixture
def app(tmp_path, clock, log, standin, recorded):
    app = front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def from_file(**changes):
    return {**FROM_FILE_REQUEST["from_file"], **changes}


def save_file(client, differences=None, chosen=None, based_on=None):
    return client.put("/api/configuration", headers=GROUP, json={
        "differences": FROM_FILE_REQUEST["differences"] if differences is None else differences,
        "based_on": based_on, "save": FROM_FILE_REQUEST["save"],
        "from_file": chosen or from_file()})


def preview(client, differences=None, group="6238"):
    return client.post("/api/configuration/file-preview", headers=GROUP, json={
        "differences": PREVIEW_REQUEST["differences"] if differences is None else differences,
        "from_file": {"group": group, "entry": PREVIEW_REQUEST["from_file"]["entry"]}})


def refused_where_the_check_said(standin):
    """The slice service's check answers the contract's problem, at the path of the file's
    one changed profile."""
    problem = dict(CHECK_PROBLEMS["problems"][0], path="filaments.changed[0].profiles.changed[0]")
    standin.answer_next("POST", "/profiles/check", 200, {"problems": [problem]})


def test_a_file_of_another_onshape_group_is_taken_and_says_it_replaced(client, tmp_path,
                                                                       recorded, log):
    answer = save_file(client)
    assert answer.status_code == 200
    [call] = recorded
    assert call["from_file"] == {"group": "6238", "entry": FROM_FILE_REQUEST["from_file"]["entry"]}
    assert call["lines"][0] == {"what": "replaced_from_file", "how": "changed",
                                "name": "Development Group", "value": "6238 (Popcorn Penguins)",
                                "file_name": FILE_NAME}
    [line] = log.events("configuration_edited")
    assert (line["from_file_group"], line["from_file_entry"]) == \
        ("6238", FROM_FILE_REQUEST["from_file"]["entry"])
    assert FILE_NAME not in json.dumps(log.lines)


def test_a_file_of_this_onshape_group_is_put_back(client, recorded):
    assert save_file(client, chosen=from_file(group="dev-group")).status_code == 200
    assert recorded[0]["lines"][0] == {"what": "put_back_file", "how": "changed",
                                       "name": "Development Group", "file_name": FILE_NAME}


def test_a_file_breaking_rule_11_is_refused_as_the_contract_shows(client, tmp_path):
    differences = {"format": 2, "filaments": {"added": [
        {"id": "k3v9q2ma", "name": "Orange", "catalog_filament": "Generic PETG",
         "colour": "#ff8800", "profiles": [{"id": "r8t2w5nc", "name": "S", "purpose": "p",
                                            "layers": "medium"}]}]}}
    answer = save_file(client, differences)
    assert answer.status_code == 422
    report = answer.get_json()
    assert {k: report[k] for k in ("code", "message", "remedy", "retryable", "where")} == \
        {k: INVALID_RULE[k] for k in ("code", "message", "remedy", "retryable", "where")}
    assert "rule 11" in report["detail"]
    assert not (tmp_path / STORED).exists()


def test_a_file_holding_a_value_the_check_refuses_is_refused_as_the_contract_shows(
        client, standin, tmp_path):
    refused_where_the_check_said(standin)
    answer = save_file(client, HOT)
    assert answer.status_code == 422
    report = answer.get_json()
    assert {k: report[k] for k in ("code", "message", "remedy", "retryable", "where")} == \
        {k: INVALID_VALUE[k] for k in ("code", "message", "remedy", "retryable", "where")}
    assert "slice.bad_filament_overrides" in report["detail"]
    assert not (tmp_path / STORED).exists()


def test_a_file_whose_differences_are_over_256_kb_is_refused_by_rule_1(client):
    differences = {"format": 2, "filaments": {"removed": ["dpla"] * 50_000}}
    assert len(json.dumps(differences)) > 262_144
    report = save_file(client, differences).get_json()
    assert (report["code"], report["where"]["why"]) == ("front.configuration_file_invalid",
                                                        "rule")
    assert "rule 1" in report["detail"]


@pytest.mark.parametrize("field, value", [
    ("file_name", "evil‮name.json"), ("file_name", "line\nbreak.json"),
    ("file_name", ""), ("file_name", "   "), ("file_name", "n" * 121),
    ("group_name", "6238‏"), ("entry", "../../config/dev-group"), ("entry", "a" * 21),
    ("group", "a/b"), ("at", "yesterday"), ("by", {"name": "x\u0000"}), ("by", "Alex"),
])
def test_a_file_whose_record_breaks_its_form_is_front_bad_request(client, tmp_path, field,
                                                                  value):
    answer = save_file(client, chosen=from_file(**{field: value}))
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert not (tmp_path / STORED).exists()


def test_the_file_of_penguinslicers_own_entry_is_taken_with_its_date_alone(client, recorded):
    """The file of PenguinSlicer's entry carries its `at` as the date alone (the file route's own
    form), and the page sends `from_file` copied from the file."""
    chosen = from_file(group="dev-group", entry="default2026121400001", at="2026-12-14",
                       by={"name": "PenguinSlicer"})
    assert save_file(client, chosen=chosen).status_code == 200
    assert recorded[0]["from_file"] == {"group": "dev-group", "entry": "default2026121400001"}


@pytest.mark.parametrize("at", ["2026-12-1", "2026-12-14T", "2026-12-14 08:00:00Z", "20261214"])
def test_a_file_whose_at_is_neither_a_time_in_utc_nor_a_date_is_front_bad_request(client, at):
    answer = save_file(client, chosen=from_file(at=at))
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")


def test_a_file_name_is_kept_trimmed(client, recorded):
    assert save_file(client, chosen=from_file(file_name="  robot.json  ")).status_code == 200
    assert recorded[0]["lines"][0]["file_name"] == "robot.json"


def test_a_from_file_save_with_a_field_more_is_front_bad_request(client):
    answer = save_file(client, chosen=dict(from_file(), colour="red"))
    assert answer.status_code == 400


# The preview.

def test_the_preview_answers_the_names_and_the_count_from_the_differences(client, tmp_path):
    answer = preview(client)
    assert answer.status_code == 200 and answer.get_json() == PREVIEW
    assert not (tmp_path / STORED).exists()


def test_the_preview_shows_only_what_the_differences_give_whatever_the_files_heading_says(
        client):
    answer = client.post("/api/configuration/file-preview", headers=GROUP, json={
        "differences": {"format": 2}, "from_file": PREVIEW_REQUEST["from_file"]})
    assert answer.get_json() == {"filaments": ["G-Flex PETG", "PETG", "PLA"], "profiles": 6}


def test_the_preview_refuses_as_the_save_would(client, standin, tmp_path):
    broken = copy.deepcopy(PREVIEW_REQUEST["differences"])
    broken["order"] = ["dpetg"]
    report = preview(client, broken).get_json()
    assert (report["code"], report["where"]) == ("front.configuration_file_invalid",
                                                 {"why": "rule", "path": "order"})
    refused_where_the_check_said(standin)
    report = preview(client, HOT).get_json()
    assert report["where"]["why"] == "value"
    assert report["where"]["problem"] == INVALID_VALUE["where"]["problem"]
    standin.profiles_check = "unreachable"
    assert preview(client, HOT).status_code == 503
    assert not (tmp_path / STORED).exists()


@pytest.mark.parametrize("body", [
    {}, {"differences": {"format": 2}},
    {"differences": {"format": 2}, "from_file": {"group": "6238"}},
    {"differences": {"format": 2}, "from_file": {"group": "6238", "entry": "x/y"}},
    {"differences": {"format": 2}, "from_file": {"group": "6238", "entry": "a" * 20},
     "file_name": "f.json"},
])
def test_a_preview_of_the_wrong_form_is_front_bad_request(client, body):
    answer = client.post("/api/configuration/file-preview", headers=GROUP, json=body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
