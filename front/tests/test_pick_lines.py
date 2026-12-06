"""The lines a pick writes: `pick`, `onshape_call` and `onshape_answer` hold what the contract
lists, the two hashes among it, and no token, cookie or signed query of a redirect
(contracts/onshape-front-server.md, "The log lines"). The search for secrets of every test
(tests/conftest.py) holds the tokens, the cookie and each redirect's signature as well."""

import hashlib
import json
import secrets

import flask
import secret_watch
from onshape_standin import SPACER
from panel_helpers import OTHER_PAGE_ID, example, pick_body, post_pick
from pick_fixtures import *  # noqa: F403 - the fixtures

PICK_FIELDS = {"event", "page_id", "user_key", "group", "pick_number", "message_id",
               "context", "pick", "pick_cut", "outcome", "element_kind", "read", "part",
               "configuration_unfilled", "units", "units_why", "bytes", "triangles", "sha256",
               "sha256_after_header", "calls", "kept", "ms", "second_route"}


def test_a_picks_line_holds_every_field_the_contract_lists(client, log, onshape):
    assert post_pick(client).status_code == 200
    [line] = log.events("pick")
    assert set(line) == PICK_FIELDS
    request = example("pick-request-part-studio.json")
    assert line["context"] == request["context"]
    assert json.loads(line["pick"]) == request["pick"] and line["pick_cut"] is False
    assert (line["page_id"], line["user_key"], line["group"]) == (
        OTHER_PAGE_ID, onshape.user["id"], "c0ffee0000000000000000aa")
    assert (line["pick_number"], line["message_id"], line["outcome"]) == (
        1, "penguinslicer-1", "part")
    assert line["element_kind"] == "PARTSTUDIO"
    assert line["read"] == {"part_id_from": "partId", "path_from": None}
    assert line["part"] == {"name": "Shooter Hood Rib", "part_id": "JHD",
                            "document_id": "5f0c2a9e1b7d4c3a8e6f0001", "wvm": "w",
                            "wvm_id": "5f0c2a9e1b7d4c3a8e6f0002",
                            "element_id": "5f0c2a9e1b7d4c3a8e6f0003",
                            "link_document_id": None, "configuration": "none"}
    assert line["configuration_unfilled"] is False
    assert (line["units"], line["units_why"]) == ("in", "inch")
    assert (line["bytes"], line["triangles"]) == (len(SPACER), 12)
    assert line["sha256"] == hashlib.sha256(SPACER).hexdigest()
    assert line["sha256_after_header"] == hashlib.sha256(SPACER[80:]).hexdigest()
    assert (line["calls"], line["kept"]) == (5, [])
    assert line["second_route"] is None


def test_a_refused_picks_line_holds_its_code_and_what_was_found(client, log):
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = ["MScrewInstance00000004"]
    post_pick(client, body)
    [line] = log.events("pick")
    assert line["outcome"] == "onshape.standard_content"
    assert line["configuration_unfilled"] is True
    assert line["element_kind"] == "ASSEMBLY" and line["part"] is None
    assert "sha256" not in line


def test_a_long_pick_is_cut_in_its_line(client, log):
    body = pick_body()
    body["pick"]["extra"] = "x" * 20_000
    post_pick(client, body)
    line = log.events("pick")[0]
    assert len(line["pick"]) == 16_384 and line["pick_cut"] is True


def test_every_call_of_a_pick_names_its_step_hop_count_left_and_pick(client, log):
    post_pick(client)
    calls = [line for line in log.events("onshape_call") if line.get("pick_number") == 1]
    assert [(c["step"], c.get("hop")) for c in calls] == [
        ("kind", None), ("parts", None), ("units", None), ("export", 0), ("download", 1)]
    for call in calls:
        assert call["page_id"] == OTHER_PAGE_ID and call["status"] in (200, 307)
        assert isinstance(call["rate_limit_remaining"], int)
        assert "?" not in call["endpoint"]
    assert calls[-1]["endpoint"].startswith("/documents/d/5f0c2a9e1b7d4c3a8e6f0001/"
                                            "externaldata/")


def test_every_answer_but_the_stls_bytes_is_kept_and_a_redirect_without_its_query(client, log):
    post_pick(client)
    answers = log.events("onshape_answer")
    assert [(a["step"], a.get("hop")) for a in answers] == [
        ("kind", None), ("parts", None), ("units", None), ("export", 0)]
    kind = answers[0]
    assert json.loads(kind["body"])[0]["elementType"] == "PARTSTUDIO"
    assert kind["cut"] is False and kind["bytes"] == len(kind["body"])
    assert "Shooter Hood Rib" in answers[1]["body"]
    redirect = answers[3]
    assert redirect["status"] == 307 and redirect["location_host"] == "127.0.0.1"
    assert redirect["location_path"].startswith("/api/v13/documents/d/")
    assert "signature" not in json.dumps(answers)


def test_an_answer_over_64_kb_is_cut_and_marked(client, log, onshape):
    onshape.parts = onshape.parts + [{"partId": f"P{n}", "name": "N" * 100,
                                      "bodyType": "solid"} for n in range(700)]
    post_pick(client)
    parts = [a for a in log.events("onshape_answer") if a["step"] == "parts"][0]
    assert len(parts["body"]) == 65_536 and parts["cut"] is True
    assert parts["bytes"] > 65_536


def test_a_429s_answer_holds_its_wait(client, log, onshape):
    onshape.plan("kind", 429, {"message": "slow down"}, headers={"Retry-After": "7"})
    post_pick(client)
    assert log.events("onshape_answer")[0]["retry_after"] == "7"


def test_a_redirect_keeps_no_body_so_a_body_repeating_its_address_writes_no_signature(
        client, log, onshape):
    # Many servers write the address of a redirect into its body as well: the signed query
    # must reach no line by that road either. The signature is noted as a secret, so the
    # suite's watch fails the test should it be written.
    def plant():
        signature = secrets.token_urlsafe(24)
        secret_watch.current.secret(signature)
        location = (f"{onshape.url}/api/v13/documents/d/5f0c2a9e1b7d4c3a8e6f0001/externaldata/"
                    f"0123456789abcdef01234561?hop=1&signature={signature}")
        onshape.plan("export", 307, f'<a href="{location}">{location}</a>'.encode(),
                     headers={"Location": location})
    onshape.on_call["export"] = plant
    assert post_pick(client).status_code == 200
    [redirect] = [a for a in log.events("onshape_answer") if a["step"] == "export"]
    assert redirect["body"] == "" and redirect["bytes"] > 0
    assert redirect["location_path"].endswith("/externaldata/0123456789abcdef01234561")


def test_a_kept_body_never_holds_the_users_tokens_or_an_addresss_query(client, log, onshape):
    # A refusal that repeats the request's `Authorization`, or names an address with a query,
    # is kept with the token and the query replaced.
    def plant():
        bearer = flask.request.headers["Authorization"]
        onshape.plan("kind", 403, {"message": "Forbidden", "request": {
            "Authorization": bearer, "see": "https://cad.onshape.com/help?token=abcdefgh12345678"}})
    secret_watch.current.secret("abcdefgh12345678")
    onshape.on_call["kind"] = plant
    assert post_pick(client).get_json()["code"] == "onshape.document_not_readable"
    [kind] = [a for a in log.events("onshape_answer") if a["step"] == "kind"]
    assert "Bearer [access token]" in kind["body"]
    assert "https://cad.onshape.com/help?[query]" in kind["body"]


def test_a_failed_downloads_answer_is_kept(client, log, onshape):
    onshape.plan("download", 500, b"the store failed")
    post_pick(client)
    download = log.events("onshape_answer")[-1]
    assert (download["step"], download["hop"], download["body"]) == (
        "download", 1, "the store failed")
