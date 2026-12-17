"""The front server's seams of unit 1A of the plan before other Onshape groups
(docs/plans/2026-12-17-before-other-groups-plan.md, "1A Contracts, seams and the words"):
the formats of `records.FORMATS` with today's format 1 read unchanged (its write retired by
unit 1F); the three functions of `configuration_history`, with their signatures, filled by 1H;
the two routes modules registered through `app.py`'s one tuple; and the Sentry row of
`configuration_history_failed`."""

import inspect
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, sign_in
from penguin_front import catalog_routes, configuration_history, history_routes
from penguin_front.buckets import FolderBucket
from penguin_front.records import FORMATS
from sentry_helpers import routed

GROUP = {"X-PenguinSlicer-Group": "dev-group"}
HAND_WRITTEN = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                           "configuration-hand-written.json").read_text())


# The formats.

def test_the_formats_of_the_configuration_and_its_history():
    assert FORMATS["configuration"] == 2
    assert FORMATS["configuration_history"] == 1


@pytest.fixture
def client(tmp_path, clock):
    client = front(tmp_path, clock).test_client()
    sign_in(client)
    return client


def test_todays_write_refuses_a_format_2_document_by_rule_2(client, tmp_path):
    answer = client.put("/api/configuration", headers=GROUP, json={
        "based_on": None, "configuration": dict(HAND_WRITTEN, format=2)})
    assert answer.status_code == 422
    report = answer.get_json()
    assert report["code"] == "front.configuration_invalid"
    assert "\nrule 2, at format:" in report["detail"]
    assert not (tmp_path / "state" / "config" / "dev-group.json").exists()


def test_a_format_1_document_is_no_longer_written(client, tmp_path):
    # Unit 1F: `config/<group>.json` is never written; a body of format 1 breaks rule 2.
    answer = client.put("/api/configuration", headers=GROUP,
                        json={"based_on": None, "configuration": HAND_WRITTEN})
    assert answer.status_code == 422
    assert not (tmp_path / "state" / "config" / "dev-group.json").exists()


def test_todays_read_serves_the_default_for_a_stored_format_2_document(client, tmp_path):
    path = tmp_path / "state" / "config" / "dev-group.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(dict(HAND_WRITTEN, format=2)))
    answer = client.get("/api/configuration", headers=GROUP)
    assert answer.status_code == 200 and answer.get_json()["source"] == "default"


# The history's three functions: their signatures, and what they return.

SAVE = {"group": "dev-group", "entry": "a" * 20, "user": {"id": "u-1", "name": "A User"},
        "revision": "r2", "based_on": "r1", "default_version": "2026-12-14.1",
        "put_back": None, "from_file": None, "lines": [], "differences": {"format": 2},
        "unusable": None}
PRINTERS = {"group": "dev-group", "user": {"id": "u-1", "name": "A User"},
            "entry": "b" * 20, "lines": []}


def _parameters(function):
    return [(p.name, p.kind) for p in inspect.signature(function).parameters.values()]


def test_the_history_functions_have_their_signatures():
    positional, keyword = inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY
    assert _parameters(configuration_history.record_save) == \
        [("bucket", positional), ("log", positional)] + [(name, keyword) for name in SAVE]
    assert _parameters(configuration_history.lines_between) == \
        [("old", positional), ("new", positional)]
    assert _parameters(configuration_history.record_printers) == \
        [("bucket", positional), ("log", positional)] + [(name, keyword) for name in PRINTERS]


def test_the_history_functions_answer_as_their_seam_says(tmp_path, clock):
    # Filled by unit 1H (test_configuration_history.py holds what each writes): both writers
    # return None, and two configurations with nothing in them differ by no line.
    bucket, log = FolderBucket(tmp_path / "state", clock), Lines()
    assert configuration_history.record_save(bucket, log, **SAVE) is None
    assert configuration_history.record_printers(bucket, log, **PRINTERS) is None
    assert configuration_history.lines_between({"filaments": []}, {"filaments": []}) == []
    assert log.lines == []


# The two routes modules.

def test_the_catalog_and_history_routes_modules_are_registered(tmp_path, clock, monkeypatch):
    registered = []
    for module in (catalog_routes, history_routes):
        monkeypatch.setattr(module, "register", lambda app, m=module: registered.append(m))
    front(tmp_path, clock)
    assert sorted(m.__name__ for m in registered) == ["penguin_front.catalog_routes",
                                                      "penguin_front.history_routes"]


# Sentry.

@pytest.mark.parametrize("event", ["configuration_history_failed", "configuration_invalid",
                                   "configuration_converted_left_out"])
def test_a_configuration_line_the_front_server_cannot_do_without_is_an_error(
        tmp_path, clock, sentry_sent, sentry_lines, event):
    _sender, log, _said = routed(tmp_path, clock)
    log.write(event, group="g-1")
    assert [tuple(e["fingerprint"]) for e in sentry_sent] == [("front", event, event)]
    assert sentry_lines == []
