"""The printer routes of several printers (contracts/wizard-front-server.md, "Several printers
and other Bambu Lab models"; contracts/relay-caller.md, "The calls for a
page's requests"), against the stand-in relay: `GET /api/printers` (with `slice`), the six
writes and the fetch of a printer's three values, each reaching its call with the asker and
answering the relay's answer unchanged; every body of another shape, field not listed or id
not of its form refused `400 front.bad_request` without calling the relay; the send naming a
printer. All on a fake clock; none waits."""

import json

import pytest

import relay_fake
from printer_helpers import (ASKER, app, bucket, calls, client, log, open_,  # noqa: F401
                             relay)
from sliced_helpers import JOB, write_stored
from test_plate_needs import PLATE

EXAMPLES = relay_fake.EXAMPLES
CONNECTOR = "d3f8a61c09b27e450"
PRINTER = "p2179899153f1b1a3"
ADDITION = "c4b8e1d0a93f2c756"
SAVE = "k7p2x9m4q1w8n3b6v0zc"
PAIRING = "2026-11-28T18:12:30Z"
PICTURE = "i7c1e9a04b6d2f835"
#: An addition's values: not the example's, whose access code "12345678" is also part of the
#: examples' Onshape group id, which the secret watch would then find in an answer.
VALUES = {"serial": "0938TESTSERIAL01", "address": "192.0.2.141", "access_code": "TESTCODE9"}


def example(name):
    return json.loads((EXAMPLES / name).read_text())


#: Each route: its call, method, path, body (None: no body) and what the call is given beside
#: the asker.
ROUTES = {
    "printers": ("GET", "/api/printers", None, {"plate": None}),
    "pair_connector": ("POST", "/api/printer/connectors",
                       example("printer-connector-pair-request.json"),
                       {"code": "b6mq dn77", "name": "Alex's house"}),
    "rename_connector": ("PATCH", f"/api/printer/connectors/{CONNECTOR}",
                         example("printer-connector-rename-request.json"),
                         {"connector": CONNECTOR, "name": "Workshop"}),
    "remove_connector": ("DELETE", f"/api/printer/connectors/{CONNECTOR}?pairing={PAIRING}",
                         None, {"connector": CONNECTOR, "pairing": PAIRING}),
    "add_printer": ("POST", "/api/printer/printers",
                    dict(example("printer-add-request.json"), values=VALUES),
                    {"connector": CONNECTOR, "name": "Garage H2S", "values": VALUES,
                     "addition": ADDITION, "kind": "bambu"}),
    "update_printer": ("PATCH", f"/api/printer/printers/{PRINTER}",
                       example("printer-update-request.json"),
                       {"printer": PRINTER, "save": SAVE, "name": "Garage H2S",
                        "nozzles_added": [{"diameter_mm": 0.4, "flow": "standard"}],
                        "nozzles_removed": [{"diameter_mm": 0.6, "flow": "standard"}]}),
    "remove_printer": ("DELETE", f"/api/printer/printers/{PRINTER}", None,
                       {"printer": PRINTER}),
    "printer_values": ("GET", f"/api/printer/printers/{PRINTER}/values", None,
                       {"printer": PRINTER}),
    "ask_picture": ("POST", f"/api/printer/printers/{PRINTER}/pictures", None,
                    {"printer": PRINTER}),
    "picture": ("GET", f"/api/printer/printers/{PRINTER}/pictures/{PICTURE}", None,
                {"printer": PRINTER, "picture": PICTURE}),
}
STAGE_2_ANSWERS = sorted((call, file) for call, file in relay_fake.STAGE_2_ANSWERS
                         if call in ROUTES)


def ask(client, call, body=None, path=None):
    method, default_path, default_body, _given = ROUTES[call]
    body = default_body if body is None else body
    data = None if body is None else (body if isinstance(body, (bytes, str))
                                      else json.dumps(body))
    return open_(client, method, path or default_path, data=data)


#: The routes of several printers, as the front server registers them.
SEVERAL = {("GET", "/api/printers"), ("POST", "/api/printer/connectors"),
           ("PATCH", "/api/printer/connectors/<connector>"),
           ("DELETE", "/api/printer/connectors/<connector>"), ("POST", "/api/printer/printers"),
           ("PATCH", "/api/printer/printers/<printer>"),
           ("DELETE", "/api/printer/printers/<printer>"),
           ("GET", "/api/printer/printers/<printer>/values")}
#: A camera picture's (the contract's "A camera picture").
CAMERA = {("POST", "/api/printer/printers/<printer>/pictures"),
          ("GET", "/api/printer/printers/<printer>/pictures/<picture>")}


def test_with_a_relay_of_several_printers_their_routes_are_offered_beside_the_built(app):
    from test_rules import BUILT, contract_requests, offered

    phase_5 = {request for request, phase in contract_requests().items()
               if phase in ("5", "connector version")}
    assert offered(app) == BUILT | phase_5 | SEVERAL | CAMERA
    assert {(method, f"/api{path}") for method, path in _contract_paths()} == \
        {(method, path.replace("<connector>", "<id>").replace("<printer>", "<id>"))
         for method, path in SEVERAL}


def _contract_paths():
    """The method and path of each row of the contract's table of the requests of several
    printers that is a route of several printers (the send, the kept status and the retired
    pairing apart, which are built before)."""
    import re

    text = (EXAMPLES.parents[1] / "wizard-front-server.md").read_text()
    table = text.split("### The requests of several printers", 1)[1].split("\n### ", 1)[0]
    rows = re.findall(r"^\| `([A-Z]+)` \| `/api([^`?]+)[^`]*`[^|]*\|", table, re.M)
    return {(method, path) for method, path in rows
            if path not in ("/printer/deliveries", "/printer", "/printer/pairing")}


@pytest.mark.parametrize("call", sorted(ROUTES))
def test_each_route_reaches_its_call_with_the_asker_and_what_the_page_sent(client, relay,
                                                                          call):
    answer = ask(client, call)
    assert answer.status_code < 300, answer.get_json()
    [arguments] = calls(relay, call)
    assert arguments == {"asker": ASKER, **ROUTES[call][3]}


@pytest.mark.parametrize("call, file", STAGE_2_ANSWERS)
def test_each_route_answers_the_relays_answer_unchanged(client, relay, call, file):
    relay.answer(call, file)
    answer = ask(client, call)
    assert answer.status_code == relay_fake.STAGE_2_ANSWERS[(call, file)]
    assert answer.get_json() == example(file)
    assert answer.headers["Cache-Control"] == "no-store"


# Every configuration, and a move to another (the contract's "Choosing a printer"). The
# development user's configurations are Only me and the one Onshape group.

def test_all_configurations_are_the_cookies_alone(client, relay):
    relay.answer("printers", "printers-every-configuration.json")
    relay.answer("mine", "printer-mine-every-configuration.json")
    for call, path in (("printers", "/api/printers"), ("mine", "/api/printer/mine")):
        answer = open_(client, "GET", f"{path}?configurations=all&group=dev-group")
        assert answer.get_json() == example(relay._scripts[call])
        [given] = calls(relay, call)
        assert given["configurations"] == ["dev-user", "dev-group"]


def move(client, **body):
    return open_(client, "PATCH", f"/api/printer/connectors/{CONNECTOR}", data=json.dumps(body))


@pytest.mark.parametrize("name", [{}, {"name": "Workshop"}])
def test_a_move_reaches_the_relay_with_both_configurations_names(client, relay, name):
    answer = move(client, configuration="dev-user", **name)
    assert (answer.status_code, answer.get_json()) == (200, example("printer-connector-moved.json"))
    assert calls(relay, "move_connector") == [{
        "asker": ASKER, "connector": CONNECTOR, "to": "dev-user", "name": name.get("name"),
        "from_name": "Development Group", "to_name": "Only me"}]
    assert calls(relay, "rename_connector") == []


@pytest.mark.parametrize("file", ["printer-connector-unknown.json",
                                  "printer-connector-name-taken.json", "printer-name-taken.json",
                                  "printer-too-many-connectors.json"])
def test_a_moves_refusals_are_answered_unchanged(client, relay, file):
    relay.answer("move_connector", file)
    answer = move(client, configuration="dev-user")
    assert answer.status_code == relay_fake.STAGE_2_ANSWERS[("move_connector", file)]
    assert answer.get_json() == example(file)


def test_a_move_to_a_configuration_of_someone_else_is_refused(client, relay, log):
    answer = move(client, configuration="another-user", name="Workshop")
    assert (answer.status_code, answer.get_json()["code"]) == (403, "front.group_not_allowed")
    assert calls(relay, "move_connector") == calls(relay, "rename_connector") == []
    [line] = log.events("refused")
    assert line["configuration"] == "another-user"


def test_the_configuration_it_is_in_is_a_rename_alone(client, relay):
    assert move(client, configuration="dev-group", name="Workshop").status_code == 200
    assert calls(relay, "rename_connector") == [
        {"asker": ASKER, "connector": CONNECTOR, "name": "Workshop"}]
    answer = move(client, configuration="dev-group")
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert calls(relay, "move_connector") == []


def test_the_three_values_are_answered_with_no_store(client, relay):
    answer = ask(client, "printer_values")
    assert answer.status_code == 200
    assert answer.get_json() == example("printer-values.json")
    assert answer.headers["Cache-Control"] == "no-store"


def test_a_write_the_store_refuses_is_the_services_503(client, relay):
    relay.fail("add_printer", relay_fake.StoreUnavailable("the state bucket did not answer"))
    answer = ask(client, "add_printer")
    assert (answer.status_code, answer.get_json()["code"]) == \
        (503, "front.state_bucket_unreachable")


# `GET /api/printers` with `slice`.

def test_printers_with_a_slice_hands_the_relay_what_that_plate_needs(client, relay, bucket):
    write_stored(bucket)
    relay.answer("printers", "printers-for-plate.json")
    answer = open_(client, "GET", f"/api/printers?slice={JOB}")
    assert answer.get_json() == example("printers-for-plate.json")
    assert calls(relay, "printers")[-1]["plate"] == PLATE


def test_printers_with_a_slice_that_cannot_be_sent_is_asked_without_a_plate(client, relay):
    assert open_(client, "GET", "/api/printers?slice=nothing-stored").status_code == 200
    assert calls(relay, "printers")[-1]["plate"] is None


# Every 400 without calling the relay.

NOT_AN_OBJECT = [b"[]", b'"x"', b"7", b"null", b"not json"]


def refused(client, relay, call, body=None, path=None):
    answer = ask(client, call, body=body, path=path)
    report = answer.get_json()
    assert (answer.status_code, report["code"]) == (400, "front.bad_request"), report
    assert calls(relay, call) == []
    return report


def with_(file, /, **changes):
    body = dict(example(file), **changes)
    return {k: v for k, v in body.items() if v is not _GONE}


_GONE = object()


@pytest.mark.parametrize("call", ["pair_connector", "rename_connector", "add_printer",
                                  "update_printer"])
@pytest.mark.parametrize("body", NOT_AN_OBJECT)
def test_a_body_that_is_not_an_object_is_refused(client, relay, call, body):
    refused(client, relay, call, body=body)


@pytest.mark.parametrize("call, body", [
    ("pair_connector", with_("printer-connector-pair-request.json", code=_GONE)),
    ("pair_connector", with_("printer-connector-pair-request.json", name=_GONE)),
    ("pair_connector", with_("printer-connector-pair-request.json", code=7)),
    ("pair_connector", with_("printer-connector-pair-request.json", name=None)),
    ("pair_connector", with_("printer-connector-pair-request.json", other=1)),
    ("rename_connector", {}),
    ("rename_connector", {"name": ["Shop"]}),
    ("rename_connector", {"name": "Shop", "revision": 2}),
    ("add_printer", with_("printer-add-request.json", connector="d3f8")),
    ("add_printer", with_("printer-add-request.json", connector="p" + "0" * 16)),
    ("add_printer", with_("printer-add-request.json", connector=_GONE)),
    ("add_printer", with_("printer-add-request.json", name=7)),
    ("add_printer", with_("printer-add-request.json", addition="c" + "A" * 16)),
    ("add_printer", with_("printer-add-request.json", addition=_GONE)),
    ("add_printer", with_("printer-add-request.json", values=_GONE)),
    ("add_printer", with_("printer-add-request.json", values=["a", "b", "c"])),
    ("add_printer", with_("printer-add-request.json",
                          values={"serial": "0938FE000000001", "address": "192.0.2.41"})),
    ("add_printer", with_("printer-add-request.json", values=dict(VALUES, port="8883"))),
    ("add_printer", with_("printer-add-request.json", values=dict(VALUES, access_code=12))),
    ("add_printer", with_("printer-add-request.json",
                          values=dict(VALUES, serial="S" * 257))),
    ("add_printer", with_("printer-add-request.json", printer=PRINTER)),
    ("update_printer", with_("printer-update-request.json", save=_GONE)),
    ("update_printer", with_("printer-update-request.json", save="short")),
    ("update_printer", with_("printer-update-request.json", save="K7P2X9M4Q1W8N3B6V0ZC")),
    ("update_printer", with_("printer-update-request.json", name=40)),
    ("update_printer", with_("printer-update-request.json", nozzles_added="0.4")),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_added=[{"diameter_mm": 0.4, "flow": "standard"}] * 9)),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_removed=[{"diameter_mm": "0.4", "flow": "standard"}])),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_added=[{"diameter_mm": True, "flow": "standard"}])),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_added=[{"diameter_mm": 0.4, "flow": None}])),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_added=[{"diameter_mm": 0.4, "flow": "hardened"}])),
    ("update_printer", with_("printer-update-request.json",
                             nozzles_added=[{"diameter_mm": 0.4, "flow": "standard",
                                             "fitted": True}])),
    ("update_printer", with_("printer-update-request.json", nozzles_added=[0.4])),
    ("update_printer", with_("printer-update-request.json", revision=3)),
])
def test_a_body_of_another_shape_is_refused(client, relay, call, body):
    refused(client, relay, call, body=body)


@pytest.mark.parametrize("call, path", [
    ("rename_connector", "/api/printer/connectors/d3f8a61c09b27e45"),
    ("rename_connector", "/api/printer/connectors/p2179899153f1b1a3"),
    ("rename_connector", "/api/printer/connectors/D3F8A61C09B27E450"),
    ("remove_connector", f"/api/printer/connectors/x3f8a61c09b27e450?pairing={PAIRING}"),
    ("update_printer", "/api/printer/printers/d3f8a61c09b27e450"),
    ("update_printer", "/api/printer/printers/p2179899153f1b1a3x"),
    ("remove_printer", "/api/printer/printers/p217"),
    ("printer_values", "/api/printer/printers/P2179899153F1B1A3/values"),
    ("ask_picture", "/api/printer/printers/p217/pictures"),
    ("picture", f"/api/printer/printers/p217/pictures/{PICTURE}"),
    ("picture", f"/api/printer/printers/{PRINTER}/pictures/i7C1E9A04B6D2F835"),
])
def test_an_id_not_of_its_form_is_refused(client, relay, call, path):
    refused(client, relay, call, path=path)


@pytest.mark.parametrize("query", ["", "?pairing=", "?pairing=" + "x" * 65,
                                   "?pairing=2026-11-28T18:12:30Z&pairing=other"])
def test_a_connectors_removal_without_one_pairing_is_refused(client, relay, query):
    refused(client, relay, "remove_connector",
            path=f"/api/printer/connectors/{CONNECTOR}{query}")


@pytest.mark.parametrize("call", ["remove_connector", "remove_printer", "ask_picture"])
def test_a_removal_or_a_pictures_ask_with_a_body_is_refused(client, relay, call):
    refused(client, relay, call, body={"removed": True})


def test_a_nozzles_list_of_eight_and_a_form_of_the_name_alone_are_taken(client, relay):
    eight = [{"diameter_mm": d, "flow": "standard"} for d in (0.2, 0.4, 0.6, 0.8, 1, 1.2,
                                                                1.4, 1.6)]
    assert ask(client, "update_printer", body={"save": SAVE, "nozzles_added": eight,
                                               "nozzles_removed": []}).status_code == 200
    assert ask(client, "update_printer", body={"save": SAVE, "name": "Lab"}).status_code == 200
    first, second = calls(relay, "update_printer")
    assert (first["nozzles_added"], first["nozzles_removed"], first["name"]) == (eight, [], None)
    assert (second["name"], second["nozzles_added"], second["nozzles_removed"]) == \
        ("Lab", None, None)


def test_a_refusal_names_the_fault_never_a_typed_value(client, relay):
    report = refused(client, relay, "add_printer",
                     body=with_("printer-add-request.json",
                                values=dict(VALUES, access_code=["12345678"])))
    text = json.dumps(report)
    for value in VALUES.values():
        assert value not in text


# The send naming a printer.

def send(client, **body):
    return open_(client, "POST", "/api/printer/deliveries", data=json.dumps(body))


def test_a_send_naming_a_printer_hands_the_relay_that_printer(client, relay, bucket):
    write_stored(bucket)
    request = example("printer-send-request-printer.json")
    assert send(client, slice=JOB, printer=request["printer"]).status_code == 202
    [arguments] = calls(relay, "send")
    assert arguments["printer"] == request["printer"]


def test_a_send_without_a_printer_names_none(client, relay, bucket):
    write_stored(bucket)
    assert send(client, slice=JOB).status_code == 202
    [arguments] = calls(relay, "send")
    assert "printer" not in arguments


@pytest.mark.parametrize("printer", [None, 7, "d3f8a61c09b27e450", "p217", ""])
def test_a_send_naming_a_printer_not_of_its_form_is_refused(client, relay, bucket, printer):
    write_stored(bucket)
    answer = send(client, slice=JOB, printer=printer)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert calls(relay, "send") == []


@pytest.mark.parametrize("file", ["printer-was-removed.json",
                                  "printer-send-printer-not-named.json"])
def test_a_sends_new_refusals_are_answered_unchanged(client, relay, bucket, file):
    write_stored(bucket)
    relay.answer("send", file)
    answer = send(client, slice=JOB, printer=PRINTER)
    assert answer.get_json() == example(file)
