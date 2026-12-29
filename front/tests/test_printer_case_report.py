"""The page's line when it first shows a case (contracts/wizard-front-server.md, "A printer
that cannot be connected to", "The page's line when it shows a case"):
`POST /api/reports/failure` takes the `what` `printer_case_shown` with its field
`printer_case`, required with it and dropped with any other `what`."""

import json
from pathlib import Path

import pytest

from penguin_front import reports
from test_reports import PAGE_VERSION, client, log, send, written  # noqa: F401

#: The contract's example.
EXAMPLE = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                      "wizard-front" / "report-failure-printer-case.json").read_text())


def test_the_line_of_a_case_shown_is_the_examples(client, log):
    assert send(client, "failure", EXAMPLE).status_code == 204
    [line] = written(log, "failure_report")
    assert line == {"event": "failure_report", "component": "wizard", "user_key": "dev-user",
                    "group": "dev-group", "page_version": PAGE_VERSION, **EXAMPLE}


@pytest.mark.parametrize("case", reports.PRINTER_CASES)
def test_each_of_the_cases_is_taken(client, log, case):
    assert send(client, "failure", dict(EXAMPLE, printer_case=case)).status_code == 204
    assert written(log, "failure_report")[0]["printer_case"] == case


def test_the_cases_are_the_designs():
    assert reports.PRINTER_CASES == (
        "connector_offline", "access_code_rejected", "connected_no_status",
        "connector_computer_moved", "other_device", "blocked_on_computer",
        "printer_not_accepting", "no_answer", "not_known",
        # the tenth, of several printers (contracts/wizard-front-server.md, "To be built:
        # several printers and other Bambu Lab models")
        "connector_needs_restart",
        # a Prusa's two
        "connector_lacks_kind", "prusalink_without_printer")


@pytest.mark.parametrize("case", [None, "the printer is haunted", 7, ["no_answer"]])
def test_a_case_shown_without_one_of_the_cases_is_refused(client, log, case):
    body = {k: v for k, v in EXAMPLE.items() if k != "printer_case"}
    if case is not None:
        body["printer_case"] = case
    answer = send(client, "failure", body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert not written(log, "failure_report")


def test_a_case_beside_another_what_is_dropped(client, log):
    body = dict(EXAMPLE, what="page_failed", printer_case="no_answer")
    assert send(client, "failure", body).status_code == 204
    [line] = written(log, "failure_report")
    assert "printer_case" not in line and line["what"] == "page_failed"
