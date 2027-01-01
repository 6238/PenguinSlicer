"""The page's line `slicer_presets_read` (contracts/wizard-front-server.md, "The page's line when
presets are read"): written with exactly its fields, read from the contract's example, and a field
that could hold anything but counts, a version and names of settings refused, so that no text of a
user's file reaches the log."""

import json
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, front, sign_in

EXAMPLE = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                      "wizard-front" /
                      "report-failure-slicer-presets-read.json").read_text(encoding="utf-8"))
PAGE_VERSION = "20261127T221405Z-1a2b3c4"


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def client(tmp_path, clock, log):
    client = front(tmp_path, clock, log).test_client()
    sign_in(client)
    return client


def send(client, body):
    return client.post("/api/reports/failure", data=json.dumps(body),
                       headers={**DEV_GROUP, "X-PenguinSlicer-Page": PAGE_VERSION})


def written(log):
    return [line for line in log.lines if line["event"] == "failure_report"]


@pytest.mark.parametrize("body", [
    EXAMPLE,
    dict(EXAMPLE, file_kinds={"other": 1}, file_faults={"kind": 1}, program=None,
         program_version=None, presets={}, offered={}, refused={}, not_taken=[], not_taken_unknown=0),
])
def test_the_line_is_written_with_exactly_its_fields(client, log, body):
    assert send(client, body).status_code == 204
    [line] = written(log)
    assert line == {"event": "failure_report", "component": "wizard", "user_key": "dev-user",
                    "group": "dev-group", "page_version": PAGE_VERSION, **body}


@pytest.mark.parametrize("field, value", [
    ("file_kinds", {"My presets.zip": 1}), ("file_kinds", {"json": "two"}),
    ("file_kinds", {"json": True}), ("file_kinds", ["json"]), ("file_faults", {"lost": 1}),
    ("program", "Another program"), ("program_version", "2.4 by a user"),
    ("program_version", 2.4), ("presets", {"Workshop PETG": 1}), ("offered", {"printer": 1}),
    ("refused", {"parent": -1}), ("not_taken", ["A note of the user's"]),
    ("not_taken", ["wall_loops"] * 101), ("not_taken", "wall_loops"), ("not_taken", [7]),
    ("not_taken_unknown", -1), ("not_taken_unknown", True), ("not_taken_unknown", "my_own_setting"),
    ("not_taken_unknown", ["my_own_setting"]), ("not_taken_unknown", None),
])
def test_a_field_of_a_bad_form_is_refused(client, log, field, value):
    answer = send(client, dict(EXAMPLE, **{field: value}))
    assert answer.status_code == 400
    report = answer.get_json()
    assert report["code"] == "front.bad_request" and field in report["detail"]
    assert not written(log)
