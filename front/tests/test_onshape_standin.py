"""The stand-in for Onshape answers as Onshape's OAuth and its user and company calls do, as
far as PenguinCAM's working code and Onshape's documentation show them, and counts the calls
it receives (README-details.md, "The fast suite"). No test calls Onshape: the guards of
conftest.py refuse any address beyond loopback."""

from urllib.parse import parse_qs, urlsplit

import pytest

from front_fakes import loopback_client
from onshape_standin import CLIENT_ID, CLIENT_SECRET, OnshapeStandIn

REDIRECT = "http://127.0.0.1:1/signin/callback"
AUTH = (CLIENT_ID, CLIENT_SECRET)


@pytest.fixture
def onshape():
    s = OnshapeStandIn()
    s.start()
    yield s
    s.stop()


@pytest.fixture
def http(onshape):
    with loopback_client(onshape.url) as client:
        yield client


def approve(http, state="st4te", client_id=CLIENT_ID):
    answer = http.get("/oauth/authorize", params={
        "response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT,
        "scope": "OAuth2ReadPII OAuth2Read", "state": state})
    assert answer.status_code == 302
    location = urlsplit(answer.headers["Location"])
    assert f"{location.scheme}://{location.netloc}{location.path}" == REDIRECT
    return {k: v[0] for k, v in parse_qs(location.query).items()}


def exchange(http, code, auth=AUTH, redirect_uri=REDIRECT):
    return http.post("/oauth/token", auth=auth, data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri})


def test_a_whole_sign_in_counts_two_calls(onshape, http):
    returned = approve(http)
    assert returned["state"] == "st4te"
    tokens = exchange(http, returned["code"]).json()
    assert tokens["token_type"] == "bearer" and tokens["expires_in"] == 3600
    assert (len(tokens["access_token"]), len(tokens["refresh_token"])) == (24, 32)   # as real Onshape's
    bearer = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert http.get("/api/v13/users/sessioninfo", headers=bearer).json() == onshape.user
    listing = http.get("/api/v13/companies", params={"activeOnly": "true"}, headers=bearer)
    assert listing.json()["items"] == onshape.companies
    assert onshape.calls == [("GET", "/api/v13/users/sessioninfo"),
                             ("GET", "/api/v13/companies")]
    assert len(onshape.exchanges) == 1 and onshape.approvals[0]["state"] == "st4te"


def test_tokens_of_a_chosen_length_are_issued(onshape, http):
    onshape.token_chars = 1200
    tokens = exchange(http, approve(http)["code"]).json()
    assert len(tokens["access_token"]) == len(tokens["refresh_token"]) == 1200


def test_a_user_who_refuses_is_sent_back_with_access_denied(onshape, http):
    onshape.refuse_approval = True
    assert approve(http) == {"error": "access_denied", "state": "st4te"}


def test_an_unknown_client_is_sent_back_with_invalid_client(http):
    assert approve(http, client_id="another")["error"] == "invalid_client"


def test_a_code_is_spent_once_and_a_made_up_code_is_refused(http):
    code = approve(http)["code"]
    assert exchange(http, code).status_code == 200
    assert exchange(http, code).status_code == 400
    assert exchange(http, "made-up").json() == {"error": "invalid_grant"}


def test_the_exchange_needs_the_clients_credentials_and_the_same_redirect(http):
    code = approve(http)["code"]
    assert exchange(http, code, auth=(CLIENT_ID, "wrong")).status_code == 401
    assert http.post("/oauth/token", data={"grant_type": "authorization_code",
                                           "code": code}).status_code == 401
    assert exchange(http, code, redirect_uri="http://127.0.0.1:1/else").status_code == 400


def test_a_refused_code_and_a_bad_token(onshape, http):
    onshape.refuse_codes = True
    assert exchange(http, approve(http)["code"]).status_code == 400
    answer = http.get("/api/v13/users/sessioninfo", headers={"Authorization": "Bearer nope"})
    assert answer.status_code == 401


def test_a_planted_answer_is_given_once(onshape, http):
    onshape.next_call = (503, {"message": "busy"})
    onshape.next_exchange = (500, {"error": "server_error"})
    assert http.get("/api/v13/companies").status_code == 503
    assert http.get("/api/v13/companies").status_code == 401
    assert exchange(http, "x").status_code == 500
    assert exchange(http, "x").status_code == 400


def test_a_refresh_gives_new_tokens(http):
    tokens = exchange(http, approve(http)["code"]).json()
    renewed = http.post("/oauth/token", auth=AUTH, data={
        "grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]})
    assert renewed.status_code == 200
    assert renewed.json()["access_token"] != tokens["access_token"]
    again = http.post("/oauth/token", auth=AUTH, data={
        "grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]})
    assert again.status_code == 400


def test_an_account_with_no_company_gets_an_empty_list(onshape, http):
    onshape.companies = []
    tokens = exchange(http, approve(http)["code"]).json()
    answer = http.get("/api/v13/companies",
                      headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert answer.json()["items"] == []


def test_an_unreachable_onshape_refuses_connections(onshape):
    import httpx

    url = onshape.url
    onshape.unreachable()
    with pytest.raises(httpx.ConnectError):
        httpx.get(f"{url}/oauth/authorize")
    onshape.reachable()
    with loopback_client(onshape.url) as client:
        assert client.get("/api/v13/users/sessioninfo").status_code == 401


# Phase 4: the calls of a pick, from the shared files of contracts/examples/onshape-interface/.

D, W = "5f0c2a9e1b7d4c3a8e6f0001", "5f0c2a9e1b7d4c3a8e6f0002"


def bearer_of(http):
    tokens = exchange(http, approve(http)["code"]).json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_the_calls_of_a_pick_answer_from_the_shared_files(onshape, http):
    from onshape_standin import SPACER, _example

    bearer = bearer_of(http)
    base = f"/api/v13/documents/d/{D}/w/{W}"
    kind = http.get(f"{base}/elements", params={"elementId": "5f0c2a9e1b7d4c3a8e6f0004"},
                    headers=bearer)
    assert kind.json() == _example("elements-assembly.json")
    assert http.get(f"/api/v13/parts/d/{D}/w/{W}/e/x", headers=bearer).json() == \
        _example("parts.json")
    assert http.get(f"/api/v13/assemblies/d/{D}/w/{W}/e/x", headers=bearer).json() == \
        _example("assembly-definition.json")
    assert http.get(f"{base}/unitinfo", headers=bearer).json() == _example("unitinfo-inch.json")
    export = http.get(f"/api/v13/parts/d/{D}/w/{W}/e/x/partid/JHD/stl", headers=bearer)
    assert export.status_code == 307
    location = export.headers["Location"]
    assert location.startswith(onshape.url) and "signature=" in location
    assert http.get(location[len(onshape.url):]).status_code == 401
    assert http.get(location[len(onshape.url):], headers=bearer).content == SPACER
    assert [r["step"] for r in onshape.requests] == [
        "kind", "parts", "definition", "units", "export", "download", "download"]
    remaining = [int(answer.headers["X-Rate-Limit-Remaining"]) for answer in (kind, export)]
    assert remaining[0] > remaining[1]


def test_a_failing_definition_answers_500_and_the_second_routes_calls_answer(onshape, http):
    from onshape_standin import DEFINITION_ERROR, SUB_DOCUMENT, SUB_ELEMENT, _example

    bearer = bearer_of(http)
    onshape.definition_fails = True
    failed = http.get(f"/api/v13/assemblies/d/{D}/w/{W}/e/x", headers=bearer)
    assert (failed.status_code, failed.json()) == (500, DEFINITION_ERROR)
    assert http.get(f"/api/v13/assemblies/d/{D}/w/{W}/e/x/bom", headers=bearer).json() == \
        _example("assembly-bom.json")
    sub = http.get(f"/api/v13/assemblies/d/{SUB_DOCUMENT}/v/{W}/e/{SUB_ELEMENT}",
                   headers=bearer)
    assert sub.json() == _example("sub-assembly-definition.json")
    assert [r["step"] for r in onshape.requests] == ["definition", "bom", "sub_definition"]


def test_each_request_to_the_token_address_is_recorded_by_its_shape(onshape, http):
    exchange(http, approve(http)["code"])
    assert onshape.token_requests == [{
        "path": "/oauth/token", "content_type": "application/x-www-form-urlencoded",
        "basic": True, "fields": ["code", "grant_type", "redirect_uri"]}]


@pytest.mark.parametrize("status", [402, 403, 404, 429])
def test_a_planted_refusal_is_given_once(onshape, http, status):
    bearer = bearer_of(http)
    onshape.plan("kind", status, {"message": "planted"}, headers={"Retry-After": "3"})
    path = f"/api/v13/documents/d/{D}/w/{W}/elements"
    first = http.get(path, headers=bearer)
    assert (first.status_code, first.headers["Retry-After"]) == (status, "3")
    assert http.get(path, headers=bearer).status_code == 200


def test_tokens_whose_hour_is_over_are_refused_and_a_renewal_spends_its_token(onshape, http):
    tokens = exchange(http, approve(http)["code"]).json()
    onshape.expire_tokens()
    path = f"/api/v13/documents/d/{D}/w/{W}/unitinfo"
    assert http.get(path, headers={
        "Authorization": f"Bearer {tokens['access_token']}"}).status_code == 401
    renewed = http.post("/oauth/token", auth=AUTH, data={
        "grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}).json()
    assert http.get(path, headers={
        "Authorization": f"Bearer {renewed['access_token']}"}).status_code == 200
    onshape.refuse_renewals = True
    assert http.post("/oauth/token", auth=AUTH, data={
        "grant_type": "refresh_token",
        "refresh_token": renewed["refresh_token"]}).status_code == 400
    assert onshape.renewals == 2


def test_more_redirects_are_made_when_asked(onshape, http):
    bearer = bearer_of(http)
    onshape.redirects = 2
    first = http.get(f"/api/v13/parts/d/{D}/w/{W}/e/x/partid/JHD/stl", headers=bearer)
    second = http.get(first.headers["Location"][len(onshape.url):], headers=bearer)
    assert second.status_code == 307 and "hop=2" in second.headers["Location"]
