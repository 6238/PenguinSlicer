"""No secret in any log line or answer (README-details.md, "The log", its tests; the guide's
"How it is tested").

The search itself runs after every test of the fast suite (tests/conftest.py,
tests/secret_watch.py). These tests show that it finds a secret where one is written, in each
place it watches, and that it does not take the cookie, which an answer carries by design in
`Set-Cookie`, as a leak."""

import io
import json

import pytest

import secret_watch
from front_helpers import DEV_GROUP, KEY, Lines, front, sign_in
from penguin_front.buckets import FolderBucket
from penguin_front.cookie import COOKIE_NAME, CookieKey
from penguin_front.log import Log


@pytest.fixture
def watch():
    """The watch of this test, emptied after it: these tests write secrets on purpose."""
    found = secret_watch.current
    yield found
    found.texts.clear()


def test_a_cookie_key_given_to_the_front_server_is_watched(tmp_path, clock, watch):
    front(tmp_path, clock)
    assert KEY in watch.secrets


def test_a_cookie_key_made_at_start_is_watched_in_each_form_it_could_be_written(watch):
    CookieKey(bytes(range(32)))
    assert bytes(range(32)).hex() in watch.secrets
    assert "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8" in watch.secrets


def test_a_key_line_in_the_log_is_found(tmp_path, clock, watch):
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock))
    CookieKey(KEY)
    log.write("leak", detail=f"the key is {KEY}")
    assert watch.leaks() == [("the log", KEY[:6] + "…")]


def test_a_sealed_cookie_in_a_gathered_line_is_found(tmp_path, clock, watch):
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock))
    cookie = CookieKey(KEY).seal_fields({"a": 1})
    log.gather([{"component": "slice", "event": "leak", "detail": cookie}])
    assert ("the log's gathered lines", cookie[:6] + "…") in watch.leaks()


def test_a_secret_in_a_tests_stand_in_for_the_log_is_found(watch):
    watch.secret("a-token-only-this-test-uses")
    Lines().write("leak", token="a-token-only-this-test-uses")
    assert watch.leaks()


def test_a_secret_in_an_answer_is_found_and_the_cookie_in_set_cookie_is_not(tmp_path, clock,
                                                                           watch):
    app = front(tmp_path, clock)

    @app.get("/api/test-leak")
    def leak():
        return {"key": KEY}

    client = app.test_client()
    sign_in(client)
    assert client.get_cookie(COOKIE_NAME).value in watch.secrets
    assert watch.leaks() == []
    client.get("/api/test-leak", headers=DEV_GROUP)
    assert watch.leaks() == [("the answer to GET /api/test-leak", KEY[:6] + "…")]


def test_a_token_the_stand_in_for_onshape_issues_is_watched(watch):
    import httpx

    from onshape_standin import CLIENT_ID, CLIENT_SECRET, OnshapeStandIn

    onshape = OnshapeStandIn()
    url = onshape.start()
    try:
        approval = httpx.get(f"{url}/oauth/authorize", params={
            "response_type": "code", "client_id": CLIENT_ID,
            "redirect_uri": "http://127.0.0.1/cb", "state": "s"}, follow_redirects=False)
        code = approval.headers["Location"].split("code=")[1].split("&")[0]
        tokens = httpx.post(f"{url}/oauth/token", auth=(CLIENT_ID, CLIENT_SECRET), data={
            "grant_type": "authorization_code", "code": code,
            "redirect_uri": "http://127.0.0.1/cb"}).json()
    finally:
        onshape.stop()
    assert tokens["access_token"] in watch.secrets and tokens["refresh_token"] in watch.secrets


def test_the_signed_query_of_an_exports_redirect_is_watched_and_found_in_a_line(watch):
    # Phase 4: a redirect's query is as good as a token while it lasts; the export's lines
    # hold its host and path only (tests/test_pick_lines.py), and a line holding the query
    # fails the test that wrote it.
    from onshape_standin import OnshapeStandIn

    onshape = OnshapeStandIn()
    with onshape.app.test_request_context("/"):
        _status, _body, headers = onshape._redirect("5f0c2a9e1b7d4c3a8e6f0001", 1)
    signature = headers["Location"].split("signature=")[1]
    assert signature in watch.secrets
    Lines().write("onshape_answer", location=headers["Location"])
    assert watch.leaks() and watch.leaks()[0][0] == "a test's log"


def test_a_pairing_code_the_page_types_is_watched_in_each_form_it_could_be_written(
        tmp_path, clock, watch):
    from printer_helpers import open_, printer_app
    from slice_standin import SliceStandIn

    standin = SliceStandIn(clock)
    standin.start()
    app = printer_app(tmp_path, clock, Lines(), standin,
                      FolderBucket(tmp_path / "state", clock))
    try:
        client = app.test_client()
        sign_in(client)
        assert open_(client, "POST", "/api/printer/connectors",
                     json={"code": "b6mq-dn77", "name": "Shop"}).status_code == 201
    finally:
        from front_helpers import shut

        shut(app, standin)
    assert {"b6mq-dn77", "B6MQDN77", "B6MQ DN77"} <= watch.secrets
    Lines().write("leak", detail="the code was B6MQ DN77")
    assert watch.leaks() == [("a test's log", "B6MQ D…")]


def test_a_connectors_token_reaching_the_relay_is_watched(tmp_path, clock, watch):
    import relay_fake

    relay = relay_fake.Relay(store=None, sliced_files=None, clock=clock, log=None,
                             secret_keys=relay_fake.SecretKeys(current=bytes(32)),
                             settings=relay_fake.RelaySettings())
    environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/printer/connector/sync",
               "HTTP_AUTHORIZATION": "Bearer a-connector-token-only-this-test-uses",
               "wsgi.input": io.BytesIO(b"")}
    relay.connector_app(environ, lambda status, headers: None)
    assert "a-connector-token-only-this-test-uses" in watch.secrets


def test_a_short_value_is_not_searched_for(watch):
    watch.secret("abc")
    watch.text("somewhere", json.dumps({"x": "abc"}))
    assert watch.leaks() == []
