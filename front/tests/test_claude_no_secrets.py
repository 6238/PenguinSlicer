"""The state bucket, the log and Sentry hold no connection code, authorization code or token that
could be used, not even when a request that carries one fails (the whole suite's secret watch,
secret_watch.py, holds the same for every other test)."""

import io
import json

import pytest

from claude_helpers import (ANNA, BEN, answer_of, ask_tokens, browser, claude_front, connect_path,
                            context_of, exchange, new_code, renew, type_code)
from penguin_front import claude_signin, claude_tokens, sentry
from penguin_front.buckets import FolderBucket
from penguin_front.claude_users import add_connection
from penguin_front.log import Log, held_here
from penguin_front.reduced_log import Record
from sentry_helpers import kept_lines, routed


def everything(tmp_path):
    return b"\n".join(str(path).encode() + b"\n" + path.read_bytes()
                      for path in (tmp_path / "state").rglob("*") if path.is_file()).decode()


@pytest.fixture
def signing(tmp_path, clock):
    """(the front server with a real log routed to Sentry, the log)."""
    _sender, log, _said = routed(tmp_path, clock)
    return claude_front(tmp_path, clock, log, users="everyone"), log


def test_a_whole_connection_leaves_none(tmp_path, signing, sentry_sent, sentry_lines):
    app, log = signing
    code = new_code(browser(app, ANNA))
    type_code(app, "00000000")
    authorization = answer_of(type_code(app, code))["code"]
    type_code(app, code)
    first = exchange(app, authorization).get_json()
    second = renew(app, first["refresh_token"]).get_json()
    renew(app, second["refresh_token"][:-3] + "abc")
    held = [code, f"{code[:4]}-{code[4:]}", authorization] + [
        tokens[name] for tokens in (first, second) for name in ("access_token", "refresh_token")]
    places = {"the state bucket": everything(tmp_path), "the log": json.dumps(kept_lines(log))
              + log.stdout.getvalue(), "Sentry": json.dumps([sentry_sent, sentry_lines])}
    assert "claude/users/person-a.json" in places["the state bucket"]
    for place, text in places.items():
        assert [one for one in held if one.lower() in text.lower()] == [], place


def test_nor_does_a_failure_that_quotes_what_was_sent(signing, sentry_sent, monkeypatch):
    app, log = signing

    def quoting(*given, **_more):
        raise RuntimeError(f"planted by the test: {given[1:]}")

    code = new_code(browser(app, ANNA))
    monkeypatch.setattr(claude_signin.claude_codes, "take", quoting)
    monkeypatch.setattr(claude_tokens, "renew", quoting)
    monkeypatch.setattr(claude_tokens, "exchange", quoting)
    sent = {"refresh_token": "made-up-renewal-token", "code": "made-up-authorization-code",
            "code_verifier": "made-up-verifier"}
    assert type_code(app, code).status_code == 500
    assert renew(app, sent["refresh_token"]).status_code == 500
    assert exchange(app, sent["code"], code_verifier=sent["code_verifier"]).status_code == 500
    written = json.dumps([kept_lines(log), sentry_sent]) + log.stdout.getvalue()
    assert written.count("planted by the test") >= 3
    assert [one for one in (code, *sent.values()) if one in written] == []


def test_what_a_request_held_is_let_go_when_it_ends(signing):
    # With no relay as with one: the next request of the thread is another person's.
    app, _log = signing
    first = exchange(app, answer_of(type_code(app, new_code(browser(app, ANNA))))["code"])
    renew(app, first.get_json()["refresh_token"])
    assert context_of(app)["relay"] is None and held_here() == []


def test_a_program_not_known_is_one_error_in_sentry(signing, sentry_sent):
    app, _log = signing
    for address in ("https://claude.ai/oauth/a-new-address", "https://other.example/x"):
        app.test_client().get(connect_path(address))
    app.test_client().get(connect_path(redirect_uri="https://claude.ai/another"))
    [event] = sentry_sent
    assert event["fingerprint"] == ["front", "claude_signin_refused", "client"]
    assert "a-new-address" in event["extra"]["detail"]


@pytest.mark.parametrize("code, sent", [
    ("claude.unexpected", True), ("claude.engine_stopped", True), ("claude.part_too_heavy", True),
    ("claude.busy", False), ("wizard.no_parts", False), (None, False)])
def test_a_tool_call_that_failed_inside_the_service_is_an_error_without_its_inputs(
        signing, sentry_sent, code, sent):
    _app, log = signing
    log.write("claude_tool_call", tool="add_parts", connection="cc_1", client="claude", code=code,
              user_key="person-a", group="group-1", inputs={"name": "Gusset Plate"})
    assert [event["fingerprint"] for event in sentry_sent] == (
        [["front", code, "add_parts"]] if sent else [])
    assert "Gusset" not in json.dumps(sentry_sent)


def test_sentry_drops_the_fields_that_could_hold_one():
    assert {"connection_code", "pairing_code", "access_token", "refresh_token",
            "authorization_code", "upload_address", "download_address", "requestState",
            "inputs"} <= sentry.NEVER_FIELDS


def test_the_reduced_lines_keep_what_a_look_needs_and_no_name_or_input(tmp_path, clock):
    record = Record(())
    call = {"component": "front", "event": "claude_tool_call", "time": "2027-01-02T10:00:00Z",
            "tool": "start_print", "connection": "cc_0123456789abcdef", "client": "claude_code",
            "user_key": "u1", "group": "g1", "plate": "p-17", "slice": "5e2b8c19",
            "delivery": "0a1b2c3d", "printer": "r0123", "following": "follow.0123456789abcdef",
            "ms": 41, "outcome": "refused", "code": "claude.not_found", "via": "claude"}
    assert record.kept({**call, "user_name": "Kim Lee", "inputs": {"name": "Gusset"}}) == {
        **call, "reduced": True}
    refused = {"component": "front", "event": "claude_signin_refused", "why": "client",
               "client_id": "https://claude.ai/oauth/a-new-address", "redirect_host": "claude.ai"}
    assert record.kept(dict(refused)) == {**refused, "reduced": True}
    read = {"component": "front", "event": "claude_design_read", "kind": "3mf", "parts": 3,
            "not_added": 1, "placed": True, "program": "BambuStudio-02.05.00.66",
            "settings_not_taken": ["wall_loops"], "settings_not_known": 2}
    assert record.kept(dict(read)) == {**read, "reduced": True}
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock), record=record)
    app = claude_front(tmp_path, clock, log, users="everyone")
    add_connection(context_of(app), {"user": BEN.user_id, "name": "Kim Lee", "time_zone": "UTC",
                                     "reach_read_at": None, "configurations": []}, "claude")
    ask_tokens(app)
    assert kept_lines(log)[-1]["what"] == "refused"
