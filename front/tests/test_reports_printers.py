"""The page's lines of several printers and the wider catalog (contracts/wizard-front-server.md,
"Several printers and other Bambu Lab models", the page's lines): `printer_chosen`,
`printer_case_shown`'s `printer`, `catalog_lost_shown` and `printer_type_none`, and the camera's
`camera_picture_not_shown`, read from the
page's examples."""

import json
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, front, sign_in
from penguin_front import reports

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "wizard-front"


def _example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


CHOSEN = _example("report-failure-printer-chosen.json")
CASE = _example("report-failure-printer-case-printer.json")
LOST = _example("report-failure-catalog-lost-shown.json")
NONE = _example("report-failure-printer-type-none.json")
NOT_SHOWN = _example("report-failure-camera-picture-not-shown.json")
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


def the_line(body):
    return {"event": "failure_report", "component": "wizard", "user_key": "dev-user",
            "group": "dev-group", "page_version": PAGE_VERSION, **body}


def refused(answer, log, field):
    assert answer.status_code == 400
    report = answer.get_json()
    assert report["code"] == "front.bad_request" and field in report["detail"]
    assert not written(log)


@pytest.mark.parametrize("body", [
    CHOSEN, LOST, NONE, CASE, NOT_SHOWN,
    dict(CHOSEN, to="download", fitted=None, slice=None, outcome="download_only"),
    dict(CHOSEN, **{"from": "download"}, where="settings", outcome="redrawn"),
    dict(CHOSEN, fitted={"diameter_mm": 0.4, "flow": None}, outcome="wait_for_swap"),
    dict(NONE, printer=None, model=None, reason="model_not_known"),
    dict(LOST, lost={"printers": ["Bambu Lab X1 Carbon 0.4 nozzle"], "filaments": []}),
])
def test_each_line_is_written_with_exactly_its_fields(client, log, body):
    assert send(client, body).status_code == 204
    [line] = written(log)
    assert line == the_line(body)


def test_a_case_line_of_a_page_of_before_has_no_printer(client, log):
    body = {k: v for k, v in CASE.items() if k != "printer"}
    assert send(client, body).status_code == 204
    [line] = written(log)
    assert line == the_line(body)


def test_the_tenth_case_is_one_a_case_line_may_name():
    assert "connector_needs_restart" in reports.PRINTER_CASES


def test_a_case_lines_printer_of_a_bad_form_is_dropped(client, log):
    assert send(client, dict(CASE, printer="Shop H2S")).status_code == 204
    [line] = written(log)
    assert "printer" not in line


@pytest.mark.parametrize("body, field", [
    *[({k: v for k, v in CHOSEN.items() if k != name}, name)
      for name in ("where", "from", "to", "nozzle", "fitted", "outcome", "slice")],
    (dict(CHOSEN, where="layout"), "where"),
    (dict(CHOSEN, to="Shop H2S"), "to"),
    (dict(CHOSEN, **{"from": "p123"}), "from"),
    (dict(CHOSEN, nozzle={"diameter_mm": 0.4}), "nozzle"),
    (dict(CHOSEN, nozzle={"diameter_mm": 0.4, "flow": "fast"}), "nozzle"),
    (dict(CHOSEN, nozzle={"diameter_mm": 0, "flow": "standard"}), "nozzle"),
    (dict(CHOSEN, nozzle={"diameter_mm": True, "flow": "standard"}), "nozzle"),
    (dict(CHOSEN, nozzle={"diameter_mm": 0.4, "flow": "standard", "serial": "x"}), "nozzle"),
    (dict(CHOSEN, outcome="printed"), "outcome"),
    (dict(CHOSEN, slice="a/b"), "slice"),
    ({k: v for k, v in LOST.items() if k != "lost"}, "lost"),
    (dict(LOST, lost={"printers": []}), "lost"),
    (dict(LOST, lost={"printers": [3], "filaments": []}), "lost"),
    (dict(LOST, lost={"printers": ["x"] * 51, "filaments": []}), "lost"),
    *[({k: v for k, v in NONE.items() if k != name}, name)
      for name in ("printer", "model", "diameter_mm", "flow", "reason")],
    (dict(NONE, reason="no_reason"), "reason"),
    (dict(NONE, diameter_mm=3), "diameter_mm"),
])
def test_a_line_missing_a_field_or_of_a_bad_form_is_refused(client, log, body, field):
    refused(send(client, body), log, field)


def test_a_lines_fields_beside_another_what_are_dropped(client, log):
    other = dict(_example_base(), **{k: v for k, v in CHOSEN.items() if k not in _BASE},
                 lost=LOST["lost"], reason="model_not_known", printer="p2179899153f1b1a3")
    assert send(client, other).status_code == 204
    [line] = written(log)
    assert not {"where", "from", "to", "nozzle", "fitted", "outcome", "slice", "lost",
                "reason", "printer", "model", "diameter_mm", "flow"} & set(line)


def test_a_lost_name_is_cut_to_its_length(client, log):
    assert send(client, dict(LOST, lost={"printers": [], "filaments": ["y" * 500]})) \
        .status_code == 204
    [line] = written(log)
    assert line["lost"]["filaments"] == ["y" * reports.LOST_NAME_CHARS]


_BASE = ("page", "what", "step", "browser", "browser_version", "software_3d")


def _example_base():
    base = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                       "wizard-front" / "report-failure-request.json").read_text())
    return base
