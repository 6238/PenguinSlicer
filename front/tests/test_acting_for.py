"""Nothing but the front server itself can act for a person without a cookie, and what it asks
so reaches no more than the person's own page would (acting.py)."""

import json

import pytest

import relay_fake
from claude_helpers import ANNA, BEN, ENGINE, HOSTED, browser, claude_front
from front_helpers import Lines, environ
from penguin_front import from_wizard
from penguin_front.acting import ALLOWED, Acting, acting_now, ask
from penguin_front.app import create_app
from penguin_front.identity import signed_in
from penguin_front.settings import Settings

FOR_ANNA = Acting(ANNA, "claude", "cc_0000000000000000")
#: The requests under `/api/` that are never asked for a person: signing out, the Claude
#: screen's, Onshape's, the page's reports, a printer's typed values, every write of a
#: configuration, a printer or a printer connector with the look at a file before one, the two
#: of before that answer nobody, and an entry of the History alone, which no tool reads.
REFUSED = {
    ("signout", "POST"), ("claude_read", "GET"), ("claude_code", "POST"),
    ("claude_end", "DELETE"), ("onshape_lines", "POST"), ("onshape_parts", "POST"),
    ("report_drawing", "POST"), ("report_failure", "POST"), ("printer_values", "GET"),
    ("configuration_write", "PUT"), ("configuration_file_preview", "POST"),
    ("printer_connection_change", "POST"), ("printer_connector_pair", "POST"),
    ("printer_connector_rename", "PATCH"), ("printer_connector_remove", "DELETE"),
    ("printer_add", "POST"), ("printer_update", "PATCH"), ("printer_remove", "DELETE"),
    ("printer_pair", "POST"), ("printer_unpair", "DELETE"),
    ("configuration_history_entry", "GET"), ("configuration_history_file", "GET")}


def asked_under_api(app):
    """(the rule, its method) of every request under `/api/`."""
    return [(rule, method) for rule in app.url_map.iter_rules() if rule.rule.startswith("/api/")
            for method in sorted(rule.methods - {"HEAD", "OPTIONS"})]


@pytest.fixture
def app(tmp_path, clock):
    """With a relay, so that every request of the page's is offered."""
    env = environ(tmp_path, PENGUIN_CLAUDE_USERS="everyone", PENGUIN_ENGINE=ENGINE)
    return create_app(Settings.from_environ(env), clock=clock, log=Lines(),
                      relay_package=relay_fake)


def body_of(answer):
    return json.loads(answer[2])


def test_the_front_server_asks_as_the_person_and_no_cookie_is_set(app, clock):
    status, headers, body = ask(app, FOR_ANNA, "GET", "/api/me")
    me = json.loads(body)
    assert (status, me["user"]) == (200, {"id": "person-a", "name": "Person A"})
    assert [group["id"] for group in me["groups"]] == ["group-1", "group-2"]
    assert "Set-Cookie" not in headers


@pytest.mark.parametrize("name", ["penguin.acting", "Penguin-Acting", "Penguin.Acting",
                                  "X-Penguin-Acting", "HTTP_penguin.acting"])
def test_a_request_from_the_network_cannot_say_so(app, name):
    for value in ("claude", json.dumps({"identity": "person-a"})):
        assert app.test_client().get("/api/me", headers={name: value}).status_code == 401


def test_every_request_under_api_is_named_as_asked_for_a_person_or_never(app):
    routes = {(rule.endpoint, method) for rule, method in asked_under_api(app)}
    assert ALLOWED | REFUSED == routes and not ALLOWED & REFUSED


def test_the_rest_answers_as_if_it_did_not_exist(app):
    refused = [(rule, method) for rule, method in asked_under_api(app)
               if (rule.endpoint, method) in REFUSED]
    for rule, method in refused:
        path = rule.rule.replace("<", "").replace(">", "")
        answer = ask(app, FOR_ANNA, method, path, body=b"{}")
        assert (answer[0], body_of(answer)["code"]) == (404, "front.no_such_request"), path
    assert len(refused) == len(REFUSED)


@pytest.mark.parametrize("path", ["/claude/token", "/signin", "/", "/printer/connector/sync",
                                  "api/me", "http://127.0.0.1/api/me", "//api/me"])
def test_only_the_pages_requests_can_be_asked(app, path):
    with pytest.raises(ValueError):
        ask(app, FOR_ANNA, "GET", path)


@pytest.mark.parametrize("path", ["/api/../signin", "/api/%2e%2e/claude/token", "/api//me"])
def test_a_path_that_leads_elsewhere_is_no_request(app, path):
    assert ask(app, FOR_ANNA, "GET", path)[0] == 404


def test_another_persons_configuration_is_refused_as_the_pages_is(app):
    for group, status in (("group-1", 200), ("person-a", 200), ("group-3", 403), ("person-b", 403)):
        answer = ask(app, FOR_ANNA, "GET", "/api/configuration?shape=new",
                     {"X-PenguinSlicer-Group": group})
        assert answer[0] == status, group
    assert body_of(answer)["code"] == "front.group_not_allowed"


def test_hosted_it_needs_no_mark_of_the_page_which_the_network_still_does(tmp_path, clock):
    app = claude_front(tmp_path, clock, **HOSTED)
    me = {"X-PenguinSlicer-Group": "group-1"}
    asked = ("POST", "/api/profiles/check")
    answer = ask(app, FOR_ANNA, *asked, {**me, "Content-Type": "application/json"}, b"[]")
    assert body_of(answer)["code"] == "front.bad_request"          # past that check
    refused = browser(app, ANNA).open(asked[1], method=asked[0], headers=me, json=[])
    assert refused.status_code == 403


def test_only_a_person_can_pass_over_a_printers_warning(app):
    relay = app.extensions["penguin_front"]["relay"]

    def answering(answer):
        body = json.dumps({"print": "w0000000000000001", "warning": "p1", "answer": answer})
        return ask(app, FOR_ANNA, "POST", "/api/printer/warning-answer",
                   {"X-PenguinSlicer-Group": "group-1"}, body.encode())

    def asked():
        return [arguments["answer"] for name, arguments in relay.calls if name == "answer_warning"]

    refused = answering("ignore")
    assert (refused[0], body_of(refused)["code"]) == (404, "front.no_such_request")
    assert asked() == []
    answering("try_again")
    assert asked() == ["try_again"]
    browser(app, ANNA).post("/api/printer/warning-answer", headers={
        "X-PenguinSlicer-Group": "group-1"}, json={
            "print": "w0000000000000001", "warning": "p1", "answer": "ignore"})
    assert asked() == ["try_again", "ignore"]


def test_asked_while_another_persons_request_is_answered_neither_sees_the_other(app):
    seen = []

    def nested():
        seen.append(signed_in().user_id)
        seen.append(body_of(ask(app, FOR_ANNA, "GET", "/api/me"))["user"]["id"])
        seen.extend([signed_in().user_id, acting_now()])
        return {}

    app.add_url_rule("/test-nested", view_func=nested)
    assert browser(app, BEN).get("/test-nested").status_code == 200
    assert seen == ["person-b", "person-a", "person-b", None]


def test_an_answer_that_streams_is_read_whole_and_closed(app, monkeypatch):
    closed = []

    def streaming():
        def reports():
            try:
                yield "one "
                yield "two"
            finally:
                closed.append(True)
        return reports()

    app.add_url_rule("/api/test-stream", "test_stream", streaming)
    monkeypatch.setattr(from_wizard, "ALLOWED", ALLOWED | {("test_stream", "GET")})
    assert ask(app, FOR_ANNA, "GET", "/api/test-stream")[2] == b"one two"
    assert closed == [True]


def test_a_failure_inside_is_an_answer_with_its_line(tmp_path, clock, monkeypatch):
    log = Lines()
    app = claude_front(tmp_path, clock, log)
    monkeypatch.setitem(app.view_functions, "me", lambda: 1 / 0)
    assert body_of(ask(app, FOR_ANNA, "GET", "/api/me"))["code"] == "front.unexpected"
    assert log.events("error")[0]["path"] == "/api/me"
