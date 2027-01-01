"""A page of before against a front server of several printers (the plan before other Onshape
groups, "Stage boundaries", stage 2; contracts/wizard-front-server.md, "Old and new, for several
printers"), against the stand-in relay: `GET /api/printer` kept, giving the relay's first
supported printer and writing the line of a kept route; a send without `printer` handed to the
relay naming none; `POST` and `DELETE /api/printer/pairing` retired, `404 front.no_such_request`
as the contract's example, never reaching the relay. All on a fake clock; none waits."""

import json

import pytest

import relay_fake
from printer_helpers import (ASKER, app, bucket, calls, client, example, log,  # noqa: F401
                             open_, relay)
from sliced_helpers import JOB, write_stored

RETIRED = json.loads((relay_fake.EXAMPLES / "printer-pairing-retired.json").read_text())


def test_the_printers_status_of_before_answers_the_relays_first_supported_printer(
        client, relay, log):
    answer = open_(client, "GET", "/api/printer")
    assert answer.status_code == 200
    assert answer.get_json() == example("printer-no-printer.json")
    assert calls(relay, "printer") == [{"asker": ASKER, "plate": None}]
    assert [(line["route"], line["status"]) for line in log.events("kept_route_request")] == \
        [("printer_status", 200)]


def test_the_page_of_before_gets_the_answers_it_had(client, relay):
    # A page that knows no configuration asks without `configurations`: the relay is asked for
    # the group of the header alone, as before.
    assert open_(client, "GET", "/api/printers").get_json() == example("printers.json")
    assert open_(client, "GET", "/api/printer/mine").status_code == 200
    assert calls(relay, "printers") == [{"asker": ASKER, "plate": None}]
    assert calls(relay, "mine") == [{"asker": ASKER}]


def test_the_printers_list_of_now_writes_no_line_of_a_kept_route(client, log):
    assert open_(client, "GET", "/api/printers").status_code == 200
    assert log.events("kept_route_request") == []


def test_a_send_of_before_names_no_printer(client, relay, bucket):
    write_stored(bucket)
    answer = open_(client, "POST", "/api/printer/deliveries", data=json.dumps({"slice": JOB}))
    assert answer.status_code == 202
    assert "printer" not in calls(relay, "send")[0]


def test_a_pairing_of_before_is_retired_as_the_contracts_example(client, relay):
    answer = open_(client, "POST", "/api/printer/pairing",
                   data=json.dumps({"code": "b6mq dn77"}))
    report = answer.get_json()
    assert answer.status_code == 404
    assert {k: v for k, v in report.items() if k != "detail"} == \
        {k: v for k, v in RETIRED.items() if k != "detail"}
    # The front server's every detail puts its code's own sentence on a line of its own; the
    # example joins the two with a space.
    assert report["detail"].replace("\n", " ") == RETIRED["detail"]
    assert calls(relay, "pair") == []


def test_an_unpairing_of_before_is_retired_too(client, relay):
    answer = open_(client, "DELETE", "/api/printer/pairing")
    report = answer.get_json()
    assert (answer.status_code, report["code"]) == (404, "front.no_such_request")
    assert "DELETE /api/printer/pairing was retired" in report["detail"]
    assert calls(relay, "unpair") == []


@pytest.mark.parametrize("method", ["POST", "DELETE"])
def test_a_retired_pairing_without_a_cookie_is_refused_as_every_printer_request(app, method):
    answer = app.test_client().open("/api/printer/pairing", method=method)
    assert (answer.status_code, answer.get_json()["code"]) == (401, "front.not_signed_in")
