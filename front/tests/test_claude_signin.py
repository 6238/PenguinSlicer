"""Claude's sign-in follows the protocol: metadata, the sign-in made at once, the exchange, the
renewal, and every refusal; and the Claude screen's requests."""

import json
from pathlib import Path

import pytest

from claude_helpers import (ANNA, BEN, CALLBACK, CLAUDE, CLAUDE_CODE, HOSTED, answer_of,
                            ask_tokens, authorization, browser, claude_front, connect_path,
                            connected, context_of, end, exchange, new_code, renew, signed_in, use)
from front_helpers import Lines, front
from penguin_front import claude_page, claude_signin
from penguin_front.buckets import BucketUnavailable

BASE = "http://127.0.0.1:8600"
PATHS = [("GET", "/.well-known/oauth-protected-resource/mcp"),
         ("GET", "/.well-known/oauth-protected-resource"),
         ("GET", "/.well-known/oauth-authorization-server"), ("GET", connect_path()),
         ("POST", "/claude/token"), ("POST", "/mcp"), ("GET", "/api/claude"),
         ("POST", "/api/claude/code"), ("DELETE", "/api/claude/connections/cc_x")]


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return claude_front(tmp_path, clock, log)


# Who is let in.

@pytest.mark.parametrize("settings", [{}, {"PENGUIN_ENGINE": "/usr/bin/node"},
                                      {"PENGUIN_CLAUDE_USERS": "everyone"}])
def test_nothing_is_offered_while_a_setting_has_no_value(tmp_path, clock, settings):
    client = browser(front(tmp_path, clock, **settings), ANNA)
    for method, path in PATHS:
        answer = client.open(path, method=method)
        assert (answer.status_code, answer.get_json()["code"]) == (404, "front.no_such_request")
    assert "claude" not in client.get("/api/me").get_json()


def test_the_screens_requests_exist_for_the_people_named_alone(app):
    anna, ben = browser(app, ANNA), browser(app, BEN)
    assert anna.get("/api/me").get_json()["claude"] is True
    assert "claude" not in ben.get("/api/me").get_json()
    for method, path in PATHS[6:]:
        assert ben.open(path, method=method).get_json()["code"] == "front.no_such_request"
        assert app.test_client().open(path, method=method).get_json()["code"] \
            == "front.not_signed_in"


# Metadata.

def test_the_metadata(app):
    client = app.test_client()
    about = client.get(claude_signin.RESOURCE_METADATA).get_json()
    assert about == client.get("/.well-known/oauth-protected-resource").get_json() == {
        "resource": BASE + "/mcp", "resource_name": "PenguinSlicer",
        "authorization_servers": [BASE], "scopes_supported": ["print"],
        "bearer_methods_supported": ["header"]}
    assert client.get("/.well-known/oauth-authorization-server").get_json() == {
        "issuer": BASE, "authorization_endpoint": BASE + "/claude/connect",
        "token_endpoint": BASE + "/claude/token", "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["none"],
        "client_id_metadata_document_supported": True,
        "authorization_response_iss_parameter_supported": True,
        "scopes_supported": ["print", "offline_access"]}
    assert claude_signin.challenge(context_of(app)["settings"]) == (
        f'Bearer resource_metadata="{BASE}/.well-known/oauth-protected-resource/mcp", '
        'scope="print"')


def test_the_clients_are_those_of_the_recorded_documents():
    recorded = json.loads((Path(__file__).parent / "claude_clients.json").read_text())["documents"]
    assert {one["client_id"]: (one["client_name"], one["redirect_uris"]) for one in recorded} == {
        address: (client.name, list(client.redirect_uris))
        for address, client in claude_signin.CLIENTS.items()}


# Making a Claude sign-in.

def test_a_sign_in_is_made_at_once_reaches_nobody_and_writes_nothing(app):
    """Also in the browser of somebody signed in to PenguinSlicer: it is not theirs."""
    answer = browser(app, ANNA).get(connect_path(resource=BASE + "/mcp"))
    back = answer_of(answer)
    assert answer.headers["Location"].startswith(CALLBACK + "?") and not answer.data
    assert (back["state"], back["iss"]) == ("a state/&", BASE)
    assert "Set-Cookie" not in answer.headers
    tokens = exchange(app, back["code"]).get_json()
    assert use(app, tokens) == "not_connected"
    assert list(context_of(app)["state_bucket"].list("claude/")) == []


def test_an_answer_carries_no_state_when_none_was_sent(app):
    assert set(answer_of(app.test_client().get(connect_path(state=None)))) == {"code", "iss"}


@pytest.mark.parametrize("address", ["http://localhost/callback", "http://localhost:51234/callback",
                                     "http://127.0.0.1:8/callback"])
def test_claude_code_is_answered_on_this_computer_at_any_port(app, address):
    answer = app.test_client().get(connect_path(CLAUDE_CODE, address))
    assert answer.headers["Location"].startswith(address + "?")
    tokens = exchange(app, answer_of(answer)["code"], client_id=CLAUDE_CODE, redirect_uri=address)
    assert tokens.status_code == 200


@pytest.mark.parametrize("client_id, redirect_uri, why", [
    ("https://claude.ai/oauth/another", CALLBACK, "client"),
    (CLAUDE + "/", CALLBACK, "client"), ("", CALLBACK, "client"), (None, None, "client"),
    (CLAUDE, None, "redirect_uri"), (CLAUDE, "https://claude.ai.example/api/mcp/auth_callback", "redirect_uri"),
    (CLAUDE, CALLBACK + "?x=1", "redirect_uri"), (CLAUDE, CALLBACK + "\n", "redirect_uri"),
    (CLAUDE, "http://localhost/callback", "redirect_uri"), (CLAUDE, "http://[", "redirect_uri"),
    (CLAUDE, "https://claude.ai:443/api/mcp/auth_callback", "redirect_uri"),
    (CLAUDE_CODE, CALLBACK, "redirect_uri"),
    (CLAUDE_CODE, "http://localhost:1@other.example/callback", "redirect_uri"),
    (CLAUDE_CODE, "http://localhost:80:80/callback", "redirect_uri"),
    (CLAUDE_CODE, "http://localhost:٣/callback", "redirect_uri"),
    (CLAUDE_CODE, "https://localhost:80/callback", "redirect_uri")])
def test_a_program_or_an_address_not_in_the_table_is_never_answered(app, log, client_id, redirect_uri,
                                                                    why):
    answer = app.test_client().get(connect_path(client_id, redirect_uri))
    assert answer.status_code == 400 and "Location" not in answer.headers
    assert claude_page.UNKNOWN_CLIENT[0] in answer.get_data(as_text=True)
    policy = answer.headers["Content-Security-Policy"]
    assert "default-src 'none'" in policy and "frame-ancestors 'none'" in policy
    (line,) = log.events("claude_signin_refused")
    assert (line["why"], line["client_id"]) == (why, client_id or "")


def test_an_address_named_twice_is_never_answered(app, log):
    path = connect_path() + "&redirect_uri=https%3A%2F%2Fother.example%2F"
    assert app.test_client().get(path).status_code == 400
    assert log.events("claude_signin_refused")[0]["why"] == "repeated"


def test_a_line_of_a_refusal_holds_no_more_than_200_characters_of_each(app, log):
    app.test_client().get(connect_path("x" * 5000, "https://" + "y" * 5000 + "/"))
    (line,) = log.events("claude_signin_refused")
    assert (line["client_id"], line["redirect_host"]) == ("x" * 200, "y" * 200)


@pytest.mark.parametrize("marks, made", [
    ({"Sec-Fetch-Dest": "document", "Sec-Fetch-Site": "cross-site"}, True),   # from claude.ai
    ({}, True),                                                               # an older browser
    ({"Sec-Fetch-Dest": "image", "Sec-Fetch-Site": "cross-site"}, False),
    ({"Sec-Fetch-Dest": "iframe"}, False), ({"Sec-Fetch-Dest": "frame"}, False),
    ({"Sec-Fetch-Dest": "empty"}, False), ({"Sec-Fetch-Dest": ""}, False)])
def test_hosted_a_sign_in_is_made_for_a_page_of_the_browsers_own_alone(
        tmp_path, clock, log, marks, made):
    app = claude_front(tmp_path, clock, log, **HOSTED)
    answer = app.test_client().get(connect_path(), headers=marks)
    if made:
        assert exchange(app, answer_of(answer)["code"]).status_code == 200   # Claude's own: no mark
    else:
        assert answer.status_code == 403 and "Location" not in answer.headers
        assert claude_page.NOT_A_PAGE[0] in answer.get_data(as_text=True)
        assert log.events("claude_signin_refused")[0]["why"] == "not_a_page"


@pytest.mark.parametrize("changed, error", [
    ({"response_type": "token"}, "unsupported_response_type"),
    ({"response_type": None}, "unsupported_response_type"),
    ({"code_challenge": None}, "invalid_request"), ({"code_challenge": "short"}, "invalid_request"),
    ({"code_challenge_method": None}, "invalid_request"),
    ({"code_challenge_method": "plain"}, "invalid_request"),
    ({"resource": "https://other.example/mcp"}, "invalid_target")])
def test_another_fault_goes_back_to_claude(app, changed, error):
    answer = answer_of(app.test_client().get(connect_path(**changed)))
    assert (answer["error"], answer["state"], answer["iss"]) == (error, "a state/&", BASE)
    assert "code" not in answer


def test_a_state_bucket_that_does_not_answer_ends_no_sign_in(app, monkeypatch):
    client, tokens = browser(app, ANNA), connected(app)

    def unreachable(*_args, **_kwargs):
        raise BucketUnavailable("planted by the test")

    monkeypatch.setattr(context_of(app)["state_bucket"], "get", unreachable)
    for answer in (renew(app, tokens["refresh_token"]), exchange(app, authorization(app))):
        assert (answer.status_code, answer.get_json()) == (503, {"error": "temporarily_unavailable"})
    assert client.get("/api/claude").get_json()["code"] == "front.state_bucket_unreachable"


# The exchange and the renewal.

def test_the_exchange_gives_the_two_tokens(app, log):
    tokens = signed_in(app)
    assert set(tokens) == {"access_token", "token_type", "expires_in", "refresh_token", "scope"}
    assert (tokens["token_type"], tokens["expires_in"], tokens["scope"]) == ("Bearer", 3600, "print")
    (made,) = log.events("claude_connection")
    assert (made["what"], made["client"], made["connection"][:3]) == ("signed_in", "claude", "cc_")
    assert made.get("user_key") is None


@pytest.mark.parametrize("changed", [
    {"client_id": CLAUDE_CODE}, {"client_id": "https://other.example"}, {"client_id": "claude"},
    {"redirect_uri": "https://other.example/"}, {"code_verifier": "b" * 50},
    {"code_verifier": "é" * 50}, {"resource": "https://other.example/mcp"}])
def test_a_code_sent_by_another_or_with_something_else_gives_nothing_and_stays_good(app, log, changed):
    code = authorization(app)
    answer = exchange(app, code, **changed)
    assert (answer.status_code, answer.get_json()) == (400, {"error": "invalid_grant"})
    assert log.events("claude_connection")[-1]["what"] == "refused"
    assert exchange(app, code).status_code == 200


def test_an_altered_code_and_what_is_no_code_give_nothing(app):
    code = authorization(app)
    for other in (code[:-3] + ("AAA" if code[-3:] != "AAA" else "BBB"), code[:40], "x", "é", code * 99):
        assert exchange(app, other).get_json() == {"error": "invalid_grant"}


def test_a_code_past_its_minute_gives_nothing(app, clock):
    code = authorization(app)
    clock.advance(60)
    assert exchange(app, code).get_json() == {"error": "invalid_grant"}


def test_a_request_for_tokens_that_is_none(app):
    client = app.test_client()
    assert ask_tokens(app).get_json() == {"error": "unsupported_grant_type"}
    assert ask_tokens(app, grant_type="password").get_json() == {"error": "unsupported_grant_type"}
    assert ask_tokens(app, grant_type="refresh_token").get_json() == {"error": "invalid_request"}
    assert exchange(app, "x", client_id="").get_json() == {"error": "invalid_request"}
    assert exchange(app, "x", code_verifier="").get_json() == {"error": "invalid_request"}
    assert client.post("/claude/token", data=b"\xff" * 70_000).status_code == 400


# The Claude screen.

def test_the_screen_lists_and_ends_a_persons_own_connections(tmp_path, clock, log):
    app = claude_front(tmp_path, clock, log, users="everyone")
    anna, ben = browser(app, ANNA), browser(app, BEN)
    assert anna.get("/api/claude").get_json() == {
        "address": BASE + "/mcp", "code": None, "connections": []}
    tokens = connected(app)
    clock.advance(600)
    renew(app, tokens["refresh_token"])
    connected(app)
    signed_in(app)                          # reaches nobody: on nobody's list
    shown = anna.get("/api/claude").get_json()
    assert shown["code"] is None
    newer, older = shown["connections"]
    assert older == {"id": older["id"], "client": "claude", "made_at": "2026-11-27T22:14:05Z",
                     "last_used_at": "2026-11-27T22:24:05Z", "ended": None}
    path = "/api/claude/connections/" + older["id"]
    assert ben.get("/api/claude").get_json()["connections"] == []
    assert ben.delete(path).status_code == 204            # unknown to them, and nothing ended
    assert anna.get("/api/claude").get_json()["connections"] == [newer, older]
    for _ in range(2):                                     # also when it is gone
        answer = anna.delete(path)
        assert (answer.status_code, answer.get_data()) == (204, b"")
    assert anna.get("/api/claude").get_json()["connections"] == [newer]
    (line,) = [line for line in log.events("claude_connection") if line["what"] == "ended"]
    assert (line["connection"], line["user_key"]) == (older["id"], "person-a")


def test_a_connection_made_again_after_end_is_listed_as_new(app, clock):
    tokens = connected(app)
    end(app, tokens)
    clock.advance(600)
    connected(app, tokens=tokens)
    (again,) = browser(app, ANNA).get("/api/claude").get_json()["connections"]
    assert again["made_at"] == again["last_used_at"] == "2026-11-27T22:24:05Z"


def test_a_code_that_is_good_is_said_with_its_time_alone(app):
    client = browser(app, ANNA)
    new_code(client)
    assert client.get("/api/claude").get_json()["code"] == {"good_until": "2026-11-27T22:29:05Z"}
