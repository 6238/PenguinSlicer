"""The page's line `config_file_chosen` of stage 3 before other Onshape groups
(contracts/wizard-front-server.md, "To be built: stage 3 of the plan before other Onshape
groups"): written with exactly its fields, read from the example to be built, each field of a bad
form refused, and routed to Sentry as a note, which sends nothing."""

import json
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, front, sign_in
from penguin_front import reports
from sentry_helpers import routed

EXAMPLE = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                      "to-be-built" / "wizard-front" /
                      "report-failure-config-file-chosen.json").read_text(encoding="utf-8"))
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
    dict(EXAMPLE, chooser="cancelled", file_bytes=None, file_read=None),
    dict(EXAMPLE, chooser="no_answer", file_bytes=None, file_read=None),
    dict(EXAMPLE, file_bytes=0, file_read="not_json"),
    dict(EXAMPLE, file_bytes=400_000, file_read="too_large"),
    dict(EXAMPLE, file_read="not_configuration"),
    dict(EXAMPLE, file_read="unreadable"),
])
def test_the_line_is_written_with_exactly_its_fields(client, log, body):
    assert send(client, body).status_code == 204
    [line] = written(log)
    assert line == {"event": "failure_report", "component": "wizard", "user_key": "dev-user",
                    "group": "dev-group", "page_version": PAGE_VERSION, **body}


@pytest.mark.parametrize("body, field", [
    *[({k: v for k, v in EXAMPLE.items() if k != name}, name)
      for name in ("chooser", "file_bytes", "file_read")],
    (dict(EXAMPLE, chooser="opened"), "chooser"),
    (dict(EXAMPLE, file_bytes=-1), "file_bytes"),
    (dict(EXAMPLE, file_bytes=2.5), "file_bytes"),
    (dict(EXAMPLE, file_bytes=True), "file_bytes"),
    (dict(EXAMPLE, file_bytes="2318"), "file_bytes"),
    (dict(EXAMPLE, file_read="penguinslicer-6238-2026-12-15.json"), "file_read"),
])
def test_a_field_missing_or_of_a_bad_form_is_refused(client, log, body, field):
    answer = send(client, body)
    assert answer.status_code == 400
    report = answer.get_json()
    assert report["code"] == "front.bad_request" and field in report["detail"]
    assert not written(log)


def test_its_fields_beside_another_what_are_dropped(client, log):
    other = dict(EXAMPLE, what="storage_refused")
    assert send(client, other).status_code == 204
    [line] = written(log)
    assert not {"chooser", "file_bytes", "file_read"} & set(line)


def test_it_is_a_note_that_sends_nothing_to_sentry(tmp_path, clock, sentry_sent, sentry_lines):
    assert reports.WHAT_KINDS["config_file_chosen"] == reports.KIND_NOTE
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as("wizard", "failure_report", what="config_file_chosen", step="settings",
                 user_key="u-1", chooser="file", file_bytes=2318, file_read="configuration")
    assert sentry_sent == [] and sentry_lines == []
