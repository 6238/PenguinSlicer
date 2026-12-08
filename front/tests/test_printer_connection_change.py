"""`POST /api/printer/connection-change` (README-details.md, "A printer that cannot be
connected to: the front server's half"; contracts/wizard-front-server.md and
contracts/relay-caller.md, "A printer that cannot be connected to"): the route reaches the
relay's `connection_change` with the asker, the printer, the values and, sent again, the
change's id and age; a body of another shape is `400` `front.bad_request` without calling the
relay; and no line the front server writes, no error report and no answer to a page holds the
access code.

Against the stand-in relay, whose answers are the contract's examples, and once through
printer delivery's real relay, for what only the real one shows: that its own lines, written
through the front server's log, hold no access code either. Every access code is made up at
run time; the watch (tests/secret_watch.py) fails any test whose lines or answers hold one."""

import json
import secrets

import pytest

import penguin_delivery_relay as real
import relay_fake
from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front.app import create_app
from penguin_front.settings import Settings
from printer_helpers import ASKER, app, bucket, calls, client, log, open_, relay  # noqa: F401
from test_rules import offered

PATH = "/api/printer/connection-change"


def example(name):
    """The contract's example of that name (contracts/examples/wizard-front/)."""
    return json.loads((relay_fake.EXAMPLES / name).read_text())


def made_up_code():
    """An access code made up at run time, long enough for the watch to look for it."""
    return secrets.token_hex(6)


def post(client, body, headers=None):
    data = body if isinstance(body, (bytes, str)) else json.dumps(body)
    return open_(client, "POST", PATH, data=data, headers=headers or {})


def test_the_route_is_offered_with_a_relay(app):
    assert ("POST", PATH) in offered(app)


def test_the_route_reaches_the_relay(client, relay):
    code = made_up_code()
    body = example("printer-connection-change-request.json")
    body["values"]["access_code"] = code
    answer = post(client, body)
    assert answer.status_code == 202
    assert answer.get_json() == example("printer-connection-change-accepted.json")
    assert calls(relay, "connection_change") == [{
        "asker": ASKER, "printer": "p7c21e0b94a5d3f86", "values": {"access_code": code},
        "change": None, "entered_age_s": 0}]
    again = example("printer-connection-change-again-request.json")
    again["values"] = {"access_code": code, "address": "192.168.1.57"}
    assert post(client, again).status_code == 202
    assert calls(relay, "connection_change")[1] == {
        "asker": ASKER, "printer": "p7c21e0b94a5d3f86",
        "values": {"access_code": code, "address": "192.168.1.57"},
        "change": "c4e1a9b07d2f3c681", "entered_age_s": 74}


GOOD = {"printer": "p7c21e0b94a5d3f86", "values": {"address": "192.168.1.57"}}


@pytest.mark.parametrize("body", [
    b"", b"not json", b"[1]", b'"a string"', b"{}",
    dict(GOOD, printer=7), dict(GOOD, printer=None), {"values": GOOD["values"]},
    dict(GOOD, values=None), dict(GOOD, values=[]), dict(GOOD, values={}),
    dict(GOOD, values={"address": "192.168.1.57", "serial": "01P00A00004F2A"}),
    dict(GOOD, values={"access_code": 12345678}),
    dict(GOOD, values={"address": None}),
    dict(GOOD, values={"access_code": "x" * 257}),
    dict(GOOD, id="c4e1a9b07d2f3c681"),
    dict(GOOD, id="c4e1a9b07d2f3c681", entered_age_s=601),
    dict(GOOD, id="c4e1a9b07d2f3c681", entered_age_s=-1),
    dict(GOOD, id="c4e1a9b07d2f3c681", entered_age_s=7.5),
    dict(GOOD, id="c4e1a9b07d2f3c681", entered_age_s=True),
    dict(GOOD, id="C4E1A9B07D2F3C681", entered_age_s=7),
    dict(GOOD, id="j5b20e7c4", entered_age_s=7),
    dict(GOOD, entered_age_s=7),
])
def test_each_bad_body(client, relay, log, body):
    answer = post(client, body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert calls(relay, "connection_change") == []
    [line] = log.events("error")
    assert line["code"] == "front.bad_request"


def test_a_value_of_256_characters_reaches_the_relay_which_judges_it(client, relay):
    assert post(client, dict(GOOD, values={"access_code": "x" * 256})).status_code == 202


def test_a_change_without_a_printer_is_the_examples_bad_request(client, relay):
    answer = post(client, {"values": {"address": "192.168.1.57"}})
    assert (answer.status_code, answer.get_json()) == \
        (400, example("printer-connection-change-bad-request.json"))
    assert relay.calls == []


def test_a_group_the_cookie_does_not_list_or_no_cookie_never_reaches_the_relay(app, client,
                                                                               relay):
    answer = post(client, GOOD, headers={"X-PenguinSlicer-Group": "not-mine"})
    assert (answer.status_code, answer.get_json()["code"]) == (403, "front.group_not_allowed")
    answer = post(app.test_client(), GOOD)
    assert (answer.status_code, answer.get_json()["code"]) == (401, "front.not_signed_in")
    assert relay.calls == []


@pytest.mark.parametrize("status, code, file", [
    (404, "delivery.printer_unknown", "printer-connection-change-printer-unknown.json"),
    (409, "delivery.connection_change_unavailable", "printer-connection-change-unavailable.json"),
    (422, "delivery.access_code_invalid", "printer-connection-change-access-code-invalid.json"),
    (422, "delivery.address_invalid", "printer-connection-change-address-invalid.json")])
def test_each_of_the_relays_refusals_reaches_the_page_as_it_is(client, relay, log, status,
                                                               code, file):
    report = example(file)
    assert report["code"] == code
    relay.answer("connection_change", file)
    answer = post(client, GOOD)
    assert (answer.status_code, answer.get_json()) == (status, report)
    [line] = log.events("error")
    assert (line["code"], line["status"]) == (code, status)


def test_the_relays_exceptions_are_the_front_servers_reports(client, relay):
    relay.fail("connection_change", relay_fake.StoreUnavailable("the store, by the test"))
    answer = post(client, GOOD)
    assert (answer.status_code, answer.get_json()["code"]) == \
        (503, "front.state_bucket_unreachable")


def test_the_access_code_is_in_no_line_and_no_answer(client, relay, log):
    """Through the stand-in: a good body, a body refused for its shape (its value in every
    place a fault could quote it), a refusal of the relay's, and the error line of each. The
    watch notes each access code the relay is handed; the ones refused before it are searched
    here."""
    sent = []
    for body in (dict(GOOD, values={"access_code": made_up_code()}),
                 dict(GOOD, values={"access_code": made_up_code(), "extra": made_up_code()}),
                 dict(GOOD, values={"access_code": made_up_code() * 30}),
                 dict(GOOD, values={"access_code": made_up_code()}, id="bad id",
                      entered_age_s=3)):
        sent.append(body["values"]["access_code"])
        answer = post(client, body)
        assert sent[-1] not in answer.get_data(as_text=True)
    relay.answer("connection_change", "printer-connection-change-access-code-invalid.json")
    body = dict(GOOD, values={"access_code": made_up_code()})
    sent.append(body["values"]["access_code"])
    post(client, body)
    text = json.dumps(log.lines)
    for code in sent:
        assert code not in text


# -- through printer delivery's real relay --------------------------------------------------------

CODE = "B6MQ-DN77"
CONNECTOR = "d3f8a61c09b27e450"
AGENT = {"User-Agent": "penguinslicer-connector/fd9f31483dc2",
         "X-PenguinSlicer-Abilities": ",".join(sorted(real.abilities.RELAYS))}
UNREACHABLE = {"state": "unreachable", "file": "", "percent": None, "remaining_min": None,
               "layer": 0, "layers": 0, "error": None, "boot": "b71c0e2a", "os": "Windows",
               "printer": {"model": "H2S", "name": None, "serial": "01P00A00004F2A",
                           "address": "192.168.1.40", "found_by": "typed",
                           "found_age_s": None},
               "outage": {"case": "access_code_rejected", "last_message_age_s": 16,
                          "last_message_from": "run", "tries": 3, "last_reason": "access_code",
                          "rejected_age_s": 0},
               "followed": None}


@pytest.fixture
def real_app(tmp_path, clock, standin):
    lines = Lines()
    application = create_app(Settings.from_environ(environ(tmp_path,
                                                           PENGUIN_SLICE_URL=standin.url)),
                             clock=clock, log=lines, version="20261127T221405Z-ab12cd3",
                             relay_package=real)
    application.extensions["penguin_front"]["relay"].start()
    yield application, lines
    application.extensions["penguin_front"]["relay"].stop()
    shut(application, standin)


def test_a_change_through_the_real_relay_holds_no_access_code_in_any_line(real_app):
    """The page enters an access code, the connector collects it and reports it rejected,
    and the printer object says so: the real relay's lines, written through the front
    server's log, and every answer to the page hold no access code. Only the sync answer to
    the connector carries it."""
    application, lines = real_app
    page = application.test_client()
    sign_in(page)
    connector = application.test_client()
    offer = {"code": CODE, "connector": CONNECTOR, "printer_name": "Shop H2S",
             "printer_model": "H2S"}
    assert connector.post("/printer/connector/pair", json=offer, headers=AGENT).status_code == 404
    assert page.post("/api/printer/pairing", json={"code": CODE},
                     headers=DEV_GROUP).status_code == 201
    token = connector.post("/printer/connector/pair", json=offer,
                           headers=AGENT).get_json()["token"]
    headers = dict(AGENT, Authorization=f"Bearer {token}")
    assert connector.post("/printer/connector/sync", json=UNREACHABLE,
                          headers=headers).status_code == 200
    printer = page.get("/api/printer", headers=DEV_GROUP).get_json()["printer"]
    assert printer["outage"]["case"] == "access_code_rejected"
    code = made_up_code()
    answer = page.post(PATH, json={"printer": printer["id"], "values": {"access_code": code}},
                       headers=DEV_GROUP)
    assert answer.status_code == 202, answer.get_json()
    change = answer.get_json()["printer"]["connection_change"]
    assert change["state"] == "sending"
    given = connector.post("/printer/connector/sync", json=UNREACHABLE,
                           headers=headers).get_json()["connection_change"]
    assert given["values"] == {"access_code": code}
    reported = dict(UNREACHABLE, connection_change={
        "id": change["id"], "results": {"access_code": "rejected"}, "other_serial_end": None})
    assert connector.post("/printer/connector/sync", json=reported,
                          headers=headers).status_code == 200
    printer = page.get("/api/printer", headers=DEV_GROUP).get_json()["printer"]
    assert (printer["connection_change"]["state"],
            printer["connection_change"]["results"]) == ("done", {"access_code": "rejected"})
    refused = page.post(PATH, json={"printer": printer["id"],
                                    "values": {"access_code": code + " x"}},
                        headers=DEV_GROUP)
    assert refused.get_json()["code"] == "delivery.access_code_invalid"
    events = [line["event"] for line in lines.lines if line.get("component") == "relay"]
    assert events.count("connection_change") >= 3
    assert code not in json.dumps(lines.lines)
