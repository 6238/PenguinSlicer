"""The page's printer requests, each answered by its call of the relay with the asker
(README-details.md, "Running the relay, from phase 5", item 5; contracts/wizard-front-server.md,
"The printer, from phase 5"; contracts/relay-caller.md, "The calls for a page's requests"),
against the stand-in relay, whose answers are the page's example files.

The pairing routes of one printer are retired (test_printer_routes_before.py) and the routes
of several printers offered (test_printer_routes.py); these are the requests kept from
before them."""

import json
import re

import pytest

import relay_fake
from front_helpers import DEV_GROUP, KEY, Lines, front, shut
from penguin_front.cookie import COOKIE_NAME, CookieKey, Identity
from printer_helpers import (ASKER, EXAMPLES, VERSION, bucket, calls, client,  # noqa: F401
                             example, log, open_, printer_app, relay)
from test_rules import BUILT, contract_requests, offered


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = printer_app(tmp_path, clock, log, standin, bucket)
    yield app
    shut(app, standin)

#: Each page's request: its method, path (with a delivery job's id), body, and its call.
REQUESTS = {
    "printer": ("GET", "/api/printer", None),
    "delivery": ("GET", "/api/printer/deliveries/j5b20e7c4", None),
    "cancel": ("POST", "/api/printer/deliveries/j5b20e7c4/cancel", None),
    "stop_following": ("POST", "/api/printer/deliveries/j5b20e7c4/stop-following", None),
    "mine": ("GET", "/api/printer/mine", None),
    "stop_print": ("POST", "/api/printer/print-stop", {"print": "j5b20e7c4"}),
    "answer_warning": ("POST", "/api/printer/warning-answer",
                       {"print": "j5b20e7c4", "warning": "q5d0c3b7a91e2f486",
                        "answer": "ignore"}),
}
#: What each call is given beside the asker.
ARGUMENTS = {"printer": {"plate": None},
             "delivery": {"delivery_id": "j5b20e7c4"},
             "cancel": {"delivery_id": "j5b20e7c4"},
             "stop_following": {"delivery_id": "j5b20e7c4"},
             "stop_print": {"print_id": "j5b20e7c4"},
             "answer_warning": {"print_id": "j5b20e7c4", "warning": "q5d0c3b7a91e2f486",
                                "answer": "ignore", "picture": None, "bed_checked": False}}
#: The calls that name a delivery job, or a print, and so may raise `UnknownDelivery`.
NAMING = ["delivery", "cancel", "stop_following", "stop_print"]
#: Every answer of the examples' README that a call of these requests may give.
ANSWERS = sorted((call, file) for call, file in relay_fake.example_answers()
                 if call in REQUESTS)


def ask(client, call, headers=None, **kwargs):
    method, path, body = REQUESTS[call]
    if body is not None:
        kwargs.setdefault("data", json.dumps(body))
    return open_(client, method, path, headers=headers or {}, **kwargs)


# Offered only with a relay.

def test_with_a_relay_every_phase_2_and_phase_5_request_of_the_contract_is_offered(app):
    # The page's twelve printer requests, the warning answer and the connection change the last,
    # and the printer connector's file and its code.
    phase_5 = {request for request, phase in contract_requests().items() if phase == "5"}
    assert len({(m, p) for m, p in phase_5 if p.startswith("/api/printer")}) == 12
    assert ("POST", "/api/printer/print-stop") in phase_5
    assert ("POST", "/api/printer/warning-answer") in phase_5
    assert ("POST", "/api/printer/connection-change") in phase_5
    assert phase_5 - {(m, p) for m, p in phase_5 if p.startswith("/api/printer")} == {
        ("GET", "/connector.py"), ("GET", "/connector/<wheel>")}
    # Beside the routes of several printers (test_printer_routes.py holds the whole list).
    assert BUILT | phase_5 <= offered(app)


def test_without_a_relay_no_printer_request_is_offered(tmp_path, clock):
    client = front(tmp_path, clock).test_client()
    answer = client.get("/api/printer", headers=DEV_GROUP)
    assert (answer.status_code, answer.get_json()["code"]) == (404, "front.no_such_request")


# Each request reaches its call, with the asker, and answers the relay's answer unchanged.

@pytest.mark.parametrize("call, file", ANSWERS)
def test_each_request_answers_the_relays_answer_unchanged(client, relay, call, file):
    relay.answer(call, file)
    status, headers = relay_fake.example_answers()[(call, file)]
    answer = ask(client, call)
    assert answer.status_code == status
    assert answer.get_json() == example(file)
    assert answer.headers["Content-Type"] == "application/json"
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"
    assert answer.headers.get("Retry-After") == headers.get("Retry-After")
    [arguments] = calls(relay, call)
    assert arguments == {"asker": ASKER, **ARGUMENTS.get(call, {})}


def test_an_error_report_of_the_relay_writes_the_error_line_with_its_code_and_status(
        client, relay, log):
    relay.answer("printer", "printer-rate-limited.json")
    ask(client, "printer")
    [line] = log.events("error")
    assert (line["code"], line["status"], line["group"], line["user_key"]) == \
        ("delivery.rate_limited", 429, "dev-group", "dev-user")


def test_a_success_writes_no_error_line(client, relay, log):
    ask(client, "printer")
    assert log.events("error") == []


def test_the_asker_carries_the_cookies_user_and_the_checked_group_never_the_cookie(
        client, relay):
    ask(client, "printer")
    [arguments] = calls(relay, "printer")
    assert arguments["asker"] == relay_fake.Asker("dev-user", "Development User", "dev-group")
    assert COOKIE_NAME not in repr(relay.calls)


def test_a_get_may_name_the_group_in_the_query(client, relay):
    answer = client.get("/api/printer?group=dev-group")
    assert answer.status_code == 200 and calls(relay, "printer")[0]["asker"] == ASKER


# Refused before the relay.

@pytest.mark.parametrize("call", sorted(REQUESTS) + ["send", "subscribe"])
def test_a_group_the_cookie_does_not_list_never_reaches_the_relay(client, relay, call):
    method, path, body = REQUESTS.get(call) or {
        "send": ("POST", "/api/printer/deliveries", {"slice": "3f9a1c2b"}),
        "subscribe": ("GET", "/api/printer/deliveries/j5b20e7c4/events", None)}[call]
    for headers in ({"X-PenguinSlicer-Group": "not-mine"}, {}):
        answer = client.open(path, method=method, headers=headers,
                             data=json.dumps(body) if body else None)
        assert (answer.status_code, answer.get_json()["code"]) == \
            (403, "front.group_not_allowed")
    assert relay.calls == []


@pytest.mark.parametrize("call", sorted(REQUESTS))
def test_without_a_cookie_no_request_reaches_the_relay(app, relay, call):
    answer = ask(app.test_client(), call)
    assert (answer.status_code, answer.get_json()["code"]) == (401, "front.not_signed_in")
    assert relay.calls == []


@pytest.mark.parametrize("path, field", [("/api/printer/deliveries", "slice"),
                                         ("/api/printer/print-stop", "print")])
@pytest.mark.parametrize("body", [b"", b"not json", b"[1]", b'"a string"', b"{}",
                                  b'{"code": 7, "slice": 7, "print": 7}',
                                  b'{"code": null, "slice": null, "print": null}',
                                  b'{"code": ["x"], "slice": {"a": 1}, "print": true}'])
def test_a_malformed_body_is_front_bad_request_and_never_reaches_the_relay(
        client, relay, path, field, body):
    answer = open_(client, "POST", path, data=body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert relay.calls == []


# The relay's two exceptions, and any other.

@pytest.mark.parametrize("call", NAMING)
def test_unknown_delivery_is_front_delivery_unknown_as_the_contracts_example(
        client, relay, call):
    relay.fail(call, relay_fake.UnknownDelivery("by the test"))
    answer = ask(client, call)
    assert answer.status_code == 404
    expected = example("printer-delivery-unknown.json")
    got = answer.get_json()
    assert {k: v for k, v in got.items() if k != "detail"} == \
        {k: v for k, v in expected.items() if k != "detail"}
    # A delivery job is its group's: the detail names the group, never a sender
    # (contracts/wizard-front-server.md, "A delivery job is its group's").
    assert got["detail"] == "no delivery job j5b20e7c4 in group dev-group"


@pytest.mark.parametrize("call", sorted(REQUESTS))
def test_store_unavailable_is_front_state_bucket_unreachable(client, relay, call):
    relay.fail(call, relay_fake.StoreUnavailable("the store, by the test"))
    answer = ask(client, call)
    assert (answer.status_code, answer.get_json()["code"]) == \
        (503, "front.state_bucket_unreachable")
    assert answer.get_json()["retryable"] is True


def test_any_other_exception_of_the_relay_is_front_unexpected_with_its_trace(
        client, relay, log):
    relay.fail("printer", RuntimeError("a fault of the relay, by the test"))
    answer = ask(client, "printer")
    assert (answer.status_code, answer.get_json()["code"]) == (500, "front.unexpected")
    [line] = log.events("error")
    assert "a fault of the relay" in line["trace"]


def another_user(app, clock):
    """A client signed in as Sam Rivera, another user of the development group."""
    other = app.test_client()
    other.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(Identity(
        "u-sam", "Sam Rivera", (("dev-group", "Development Group"),), None,
        int(clock.now()))))
    return other


@pytest.mark.parametrize("call", NAMING)
def test_another_user_of_the_group_reaches_the_relay_for_a_delivery_job(app, relay, clock,
                                                                         call):
    # Any user of the group may follow, cancel, stop following and stop any delivery job of
    # the group: the front server asks the relay with the other user's asker and passes its
    # answer, deciding nothing of the sender itself.
    answer = ask(another_user(app, clock), call)
    assert answer.status_code < 300
    [arguments] = calls(relay, call)
    assert arguments["asker"] == relay_fake.Asker("u-sam", "Sam Rivera", "dev-group")


def test_the_front_server_applies_no_limit_of_its_own_to_these_requests(client, relay):
    for _ in range(300):
        assert ask(client, "printer").status_code == 200
    assert len(calls(relay, "printer")) == 300


def test_the_examples_detail_of_delivery_unknown_has_the_form_the_front_server_writes():
    detail = example("printer-delivery-unknown.json")["detail"]
    assert re.fullmatch(r"no delivery job j[0-9a-f]{8} in group \S+", detail)


def but_detail(report):
    return {k: v for k, v in report.items() if k != "detail"}


@pytest.mark.parametrize("call", sorted(REQUESTS))
def test_store_unavailable_is_the_examples_answer_its_detail_naming_the_call(client, relay,
                                                                              call):
    relay.fail(call, relay_fake.StoreUnavailable("the store, by the test"))
    got = ask(client, call).get_json()
    expected = example("printer-state-bucket-unreachable.json")
    assert but_detail(got) == but_detail(expected)
    # A failure of the service: its own sentence first, then the evidence, as in the example.
    own = "The server could not reach the store where it keeps configurations and sliced files."
    assert got["detail"] == \
        f"{own}\nthe relay's {call}: StoreUnavailable: the store, by the test"
    assert re.fullmatch(re.escape(own) + r"\nthe relay's printer: StoreUnavailable: .+",
                        expected["detail"])


def test_a_print_stop_without_a_print_is_the_examples_bad_request(client, relay):
    answer = ask(client, "stop_print", data=json.dumps({"delivery": "j5b20e7c4"}))
    assert (answer.status_code, answer.get_json()) == \
        (400, example("printer-print-stop-bad-request.json"))
    assert relay.calls == []


def test_a_print_stop_passes_a_watchs_id_as_the_page_sent_it(client, relay):
    # The page treats `current.print` as opaque: a watch's id reaches the relay unchanged,
    # and the relay alone decides whether it names the print going on.
    ask(client, "stop_print", data=json.dumps({"print": "w2b7e40c9d1a85f36"}))
    assert calls(relay, "stop_print") == [{"asker": ASKER, "print_id": "w2b7e40c9d1a85f36"}]


@pytest.mark.parametrize("change, named", [
    ({"answer": "resume"}, "'answer'"), ({"warning": 5}, "'warning'"), ({"print": None}, "'print'"),
    ({"picture": 7}, "'picture'"), ({"bed_checked": "yes"}, "'bed_checked'")])
def test_a_warning_answer_of_another_form_never_reaches_the_relay(client, relay, change, named):
    body = {**REQUESTS["answer_warning"][2], **change}
    answer = ask(client, "answer_warning", data=json.dumps(body))
    assert answer.status_code == 400 and named in answer.get_json()["detail"]
    if change == {"answer": "resume"}:
        assert answer.get_json() == example("printer-warning-answer-bad-request.json")
    assert relay.calls == []


def test_a_warning_answer_passes_the_picture_and_the_users_word(client, relay):
    ask(client, "answer_warning", data=json.dumps({
        **REQUESTS["answer_warning"][2], "picture": "c1", "bed_checked": True}))
    (given,) = calls(relay, "answer_warning")
    assert (given["picture"], given["bed_checked"]) == ("c1", True)


def test_the_last_ending_passes_through(client, relay):
    """The printer object's `last_ending` and `printer_notice` (contracts/wizard-front-server.md,
    "The last print's ending and the printer's state") reach the page as the relay gives
    them: the front server reads neither. The body is the free printer's example with the
    `last_ending` of `printer-free-news-failed.json` and the `printer_notice` of
    `printer-free-notice.json`."""
    body = example("printer-free.json")
    body["printer"]["last_ending"] = example("printer-free-news-failed.json")["printer"]["last_ending"]
    body["printer"]["printer_notice"] = example("printer-free-notice.json")["printer"]["printer_notice"]
    assert body["printer"]["last_ending"] and body["printer"]["printer_notice"]
    relay.answer_with("printer", relay_fake.Answer(200, body, {}))
    answer = ask(client, "printer")
    assert (answer.status_code, answer.get_json()) == (200, body)
