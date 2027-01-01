"""Signing in with Onshape outside Onshape, and signing out (README-details.md, "Signing in",
"Signing out", "Calls to Onshape"; contracts/wizard-front-server.md, "Signing in and signing
out"), against the stand-in for Onshape, on a fake clock."""

from urllib.parse import quote, urlsplit

import pytest

from front_fakes import loopback_client
from front_helpers import KEY, RELAY_KEY, Lines, front
from onshape_standin import CLIENT_ID, OnshapeStandIn, query_of
from penguin_front.cookie import COOKIE_NAME, COOKIE_SIZE_LINE_BYTES, CookieKey
from penguin_front.errors import FRONT_REPORTS
from penguin_front.signing_in import SIGNIN_TRIP_S, TRIP_COOKIE

#: Werkzeug warns of a cookie past the browsers' 4 KB, which one test makes on purpose.
too_large = pytest.mark.filterwarnings("ignore:The 'penguinslicer' cookie is too large")
BASE = "http://127.0.0.1:8600"
HOSTED = "https://penguinslicer.popcornpenguins.com"
HOSTED_COOKIE = "__Host-" + COOKIE_NAME
HOSTED_TRIP = "__Host-" + TRIP_COOKIE


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


def signing_in_app(tmp_path, clock, log, onshape, **extra):
    """A front server with signing in with Onshape on, pointed at the stand-in."""
    return front(tmp_path, clock, log, PENGUIN_DEV_IDENTITY=None,
                 PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, **onshape.settings(), **extra)


@pytest.fixture
def app(tmp_path, clock, log, onshape):
    return signing_in_app(tmp_path, clock, log, onshape)


@pytest.fixture
def client(app):
    return app.test_client()


def set_cookie(answer, name):
    found = [v for v in answer.headers.getlist("Set-Cookie") if v.startswith(name + "=")]
    assert len(found) <= 1
    return found[0] if found else None


def begin(client, return_to=None):
    """`/signin`, and the address of Onshape's approval page it sends the browser to."""
    path = "/signin" if return_to is None else "/signin?return=" + quote(return_to, safe="")
    answer = client.get(path)
    assert answer.status_code == 302
    return answer, answer.headers["Location"]


def approve(onshape, approval):
    """The browser at Onshape's approval page: the query Onshape sends it back with."""
    with loopback_client(onshape.url) as http:
        answer = http.get(approval[len(onshape.url):])
    assert answer.status_code == 302
    back = answer.headers["Location"]
    assert back.startswith(BASE + "/signin/callback?")
    return query_of(back)


def callback(client, query):
    return client.get("/signin/callback", query_string=query)


def trip(client, onshape, return_to=None):
    """A whole trip: the callback's answer."""
    _answer, approval = begin(client, return_to)
    return callback(client, approve(onshape, approval))


def report_on(page, code):
    """The failed sign-in page holds the report's sentences between the guide's two."""
    text = page.get_data(as_text=True)
    entry = FRONT_REPORTS[code]
    for sentence in ("PenguinSlicer could not sign you in with Onshape.", entry["message"],
                     entry["remedy"], "Your parts, layout and settings are kept in this "
                     "browser.", "Sign in with Onshape"):
        assert sentence.replace("'", "&#x27;") in text, sentence
    assert "<script" not in text and "/assets/" not in text
    return text


# The start of the trip.

def test_signin_sends_the_browser_to_onshapes_approval_page_with_a_fresh_value(client,
                                                                               onshape):
    answer, approval = begin(client, "/?plate=2")
    assert approval.startswith(onshape.url + "/oauth/authorize?")
    query = query_of(approval)
    assert query["response_type"] == "code" and query["client_id"] == CLIENT_ID
    assert query["redirect_uri"] == BASE + "/signin/callback"
    assert len(query["state"]) >= 43
    trip_cookie = set_cookie(answer, TRIP_COOKIE)
    assert "HttpOnly" in trip_cookie and "Path=/signin" in trip_cookie
    assert f"Max-Age={SIGNIN_TRIP_S}" in trip_cookie
    assert query["state"] not in trip_cookie
    _again, second = begin(client)
    assert query_of(second)["state"] != query["state"]
    assert onshape.calls == []


def test_the_authorization_asks_three_permissions_and_none_to_write(client):
    _answer, approval = begin(client)
    scopes = query_of(approval)["scope"].split()
    assert scopes == ["OAuth2ReadPII", "OAuth2Read"]
    assert not any(word in scope for scope in scopes
                   for word in ("Write", "Delete", "Purchase", "Share"))


@pytest.mark.parametrize("given", ["//other.example/", "https://other.example/", "x"])
def test_a_return_that_is_not_a_path_of_this_site_comes_back_to_the_app(client, onshape, given):
    assert trip(client, onshape, given).headers["Location"] == "/app"


def test_the_hosted_trip_cookie_is_secure_and_of_the_embedded_kind(tmp_path, clock, log,
                                                                   onshape):
    app = signing_in_app(tmp_path, clock, log, onshape, PENGUIN_BASE_URL=HOSTED)
    answer, approval = begin(app.test_client())
    parts = [p.strip() for p in set_cookie(answer, HOSTED_TRIP).split(";")]
    # The prefix's rule: Secure, Path=/ and no Domain, or a browser drops it.
    assert "Secure" in parts and "SameSite=None" in parts and "HttpOnly" in parts
    assert "Path=/" in parts and not any(p.lower().startswith("domain=") for p in parts)
    assert set_cookie(answer, TRIP_COOKIE) is None
    assert query_of(approval)["redirect_uri"] == HOSTED + "/signin/callback"


def test_a_hosted_sign_in_sets_the_host_only_cookie_and_reads_no_other(tmp_path, clock, log,
                                                                      onshape):
    # Hosted, both cookies' names carry __Host-, so no other site of popcornpenguins.com can
    # set either for the whole zone (the hosting design's "Cloudflare"; spec review S4).
    app = signing_in_app(tmp_path, clock, log, onshape, PENGUIN_BASE_URL=HOSTED)
    client = app.test_client()
    answer, approval = begin(client, "/?plate=2")
    with loopback_client(onshape.url) as http:
        back = http.get(approval[len(onshape.url):]).headers["Location"]
    assert back.startswith(HOSTED + "/signin/callback?")
    answer = client.get("/signin/callback", query_string=query_of(back))
    assert answer.status_code == 302 and answer.headers["Location"] == "/app?plate=2"
    parts = [p.strip() for p in set_cookie(answer, HOSTED_COOKIE).split(";")]
    assert {"Secure", "HttpOnly", "Path=/", "SameSite=None"} <= set(parts)
    assert not any(p.lower().startswith("domain=") for p in parts)
    assert set_cookie(answer, COOKIE_NAME) is None
    removed = set_cookie(answer, HOSTED_TRIP)
    assert "Path=/" in removed and ("Max-Age=0" in removed or "1970" in removed)
    # The cookie's size, and so the groups it keeps, counts the name it is set under.
    value = parts[0].split("=", 1)[1]
    assert log.events("sign_in")[0]["cookie_bytes"] == len(HOSTED_COOKIE) + 1 + len(value)
    assert client.get("/api/me").status_code == 200
    # The same value under the name without the prefix, as another site of the zone could
    # set it, is no sign-in when hosted.
    other = app.test_client()
    other.set_cookie(COOKIE_NAME, value)
    assert other.get("/api/me").status_code == 401


def test_a_trip_cookie_without_the_prefix_ends_no_hosted_callback(tmp_path, clock, log,
                                                                  onshape):
    app = signing_in_app(tmp_path, clock, log, onshape, PENGUIN_BASE_URL=HOSTED)
    planted = app.test_client()
    answer, approval = begin(app.test_client())
    trip_value = set_cookie(answer, HOSTED_TRIP).split(";", 1)[0].split("=", 1)[1]
    planted.set_cookie(TRIP_COOKIE, trip_value, path="/signin")
    with loopback_client(onshape.url) as http:
        back = http.get(approval[len(onshape.url):]).headers["Location"]
    refused = planted.get("/signin/callback", query_string=query_of(back))
    assert refused.status_code == 401 and set_cookie(refused, HOSTED_COOKIE) is None
    report_on(refused, "front.sign_in_failed")


# A sign-in.

def test_a_sign_in_makes_two_calls_sets_the_cookie_and_goes_back_to_return(
        tmp_path, client, onshape, log, clock):
    answer = trip(client, onshape, "/?plate=2")
    assert answer.status_code == 302 and answer.headers["Location"] == "/app?plate=2"
    assert set_cookie(answer, COOKIE_NAME) is not None
    removed = set_cookie(answer, TRIP_COOKIE)
    assert "Path=/signin" in removed and ("Max-Age=0" in removed or "Expires=Thu, 01 Jan 1970"
                                          in removed)
    assert onshape.calls == [("GET", "/api/v13/users/sessioninfo"),
                             ("GET", "/api/v13/companies")]
    calls = log.events("onshape_call")
    assert [line["endpoint"] for line in calls] == ["/users/sessioninfo", "/companies"]
    assert all(line["status"] == 200 and line["user_key"] == onshape.user["id"]
               for line in calls)
    assert len(log.events("onshape_token")) == 1 and len(onshape.exchanges) == 1
    [line] = log.events("sign_in")
    assert line["user_key"] == onshape.user["id"] and line["user_name"] == "Pat Example"
    assert line["groups"] == [{"id": "c0ffee0000000000000000aa", "name": "Example Robotics"}]
    assert line["dev_identity"] is False and line["onshape_calls"] == 2
    assert line["groups_kept"] == 1 and line["cookie_bytes"] < COOKIE_SIZE_LINE_BYTES
    # It reads nothing from the state bucket: no configuration is read at a sign-in.
    state = tmp_path / "state"
    assert not state.exists() or not any(state.rglob("*"))
    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.get_json() == {"user": {"id": onshape.user["id"], "name": "Pat Example"},
                             "groups": [{"id": "c0ffee0000000000000000aa",
                                         "name": "Example Robotics"}],
                             "configurations": [{"id": onshape.user["id"], "name": "Only me"},
                                                {"id": "c0ffee0000000000000000aa",
                                                 "name": "Example Robotics"}],
                             "last_printer": None}
    assert len(onshape.calls) == 2


def test_the_cookie_holds_onshapes_two_tokens_and_when_the_access_token_runs_out(
        client, onshape, clock):
    answer = trip(client, onshape)
    value = set_cookie(answer, COOKIE_NAME).split(";", 1)[0].split("=", 1)[1]
    identity = CookieKey(KEY).open(value, clock.now())
    assert set(identity.tokens) == {"access", "refresh", "expires_at"}
    assert len(identity.tokens["access"]) == onshape.access_chars
    assert identity.tokens["expires_at"] == int(clock.now()) + 3600


def test_a_user_in_no_company_or_classroom_is_a_group_of_one(client, onshape):
    onshape.companies = []
    trip(client, onshape)
    assert client.get("/api/me").get_json()["groups"] == [
        {"id": onshape.user["id"], "name": "Pat Example"}]


def test_several_groups_keep_onshapes_order_and_unusable_items_are_left_out(client, onshape):
    onshape.companies = [{"id": "b-second", "name": "Second"}, {"name": "no id"}, "text",
                         {"id": "a-first", "name": ""}, {"id": "b-second", "name": "Again"}]
    trip(client, onshape)
    assert client.get("/api/me").get_json()["groups"] == [
        {"id": "b-second", "name": "Second"}, {"id": "a-first", "name": "a-first"}]


def test_a_listing_without_items_reads_as_no_group(client, onshape):
    onshape.companies = None
    trip(client, onshape)
    assert client.get("/api/me").get_json()["groups"] == [
        {"id": onshape.user["id"], "name": "Pat Example"}]


def test_a_user_without_a_name_is_named_by_their_id(client, onshape):
    onshape.user = {"id": "5f1e0c2a9b3d4e6f7a8b9c0d"}
    onshape.companies = []
    trip(client, onshape)
    assert client.get("/api/me").get_json()["user"] == {"id": "5f1e0c2a9b3d4e6f7a8b9c0d",
                                                        "name": "5f1e0c2a9b3d4e6f7a8b9c0d"}


@too_large
def test_long_tokens_and_many_groups_keep_the_first_groups_under_the_line(client, onshape, log):
    onshape.token_chars = 1200
    onshape.companies = [{"id": f"{n:024x}", "name": "N" * 80} for n in range(40)]
    trip(client, onshape)
    [line] = log.events("sign_in")
    assert 1 <= line["groups_kept"] < 40 and line["cookie_bytes"] < COOKIE_SIZE_LINE_BYTES
    [dropped] = log.events("groups_dropped")
    assert dropped["kept"] == line["groups_kept"]
    groups = client.get("/api/me").get_json()["groups"]
    assert [g["id"] for g in groups] == [f"{n:024x}" for n in range(line["groups_kept"])]


def test_a_signed_in_browser_makes_the_trip_again_as_another_person(client, onshape):
    trip(client, onshape)
    onshape.user = {"id": "aaaaaaaaaaaaaaaaaaaaaaaa", "name": "Sam Other"}
    trip(client, onshape)
    assert client.get("/api/me").get_json()["user"]["name"] == "Sam Other"


# Each failure of the trip, its page and its report.

def test_a_value_other_than_the_one_sent_out_is_refused(client, onshape, log):
    _answer, approval = begin(client, "/?plate=2")
    query = approve(onshape, approval)
    answer = callback(client, {**query, "state": query["state"][:-1] + "x"})
    assert answer.status_code == 401 and answer.mimetype == "text/html"
    text = report_on(answer, "front.sign_in_failed")
    assert 'href="/signin?return=%2Fapp%3Fplate%3D2"' in text
    [line] = log.events("error")
    assert line["code"] == "front.sign_in_failed" and line["status"] == 401
    assert line["path"] == "/signin/callback" and "not the one sent out" in line["detail"]
    assert onshape.exchanges == [] and onshape.calls == []
    assert "Max-Age=0" in set_cookie(answer, TRIP_COOKIE) or \
        "1970" in set_cookie(answer, TRIP_COOKIE)


def test_a_callback_used_a_second_time_finds_its_value_spent(client, onshape):
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    assert callback(client, query).status_code == 302
    again = callback(client, query)
    assert again.status_code == 401
    report_on(again, "front.sign_in_failed")
    assert len(onshape.exchanges) == 1


def test_a_callback_in_a_browser_that_never_began_the_trip_is_refused(app, onshape):
    _answer, approval = begin(app.test_client())
    answer = callback(app.test_client(), approve(onshape, approval))
    assert answer.status_code == 401
    text = report_on(answer, "front.sign_in_failed")
    assert 'href="/signin"' in text


@pytest.mark.parametrize("seconds, status", [(SIGNIN_TRIP_S - 1, 302), (SIGNIN_TRIP_S, 401)])
def test_a_trip_longer_than_ten_minutes_is_refused(client, onshape, clock, seconds, status):
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    clock.advance(seconds)
    assert callback(client, query).status_code == status


def test_a_user_who_refuses_onshapes_request_is_told_so(client, onshape, log):
    onshape.refuse_approval = True
    answer = trip(client, onshape, "/?plate=2")
    assert answer.status_code == 401
    report_on(answer, "front.sign_in_refused")
    assert log.events("error")[0]["code"] == "front.sign_in_refused"
    assert onshape.exchanges == []


def test_another_error_from_onshape_is_a_failed_sign_in(client, onshape):
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    answer = callback(client, {"state": query["state"], "error": "invalid_scope"})
    assert answer.status_code == 401
    report_on(answer, "front.sign_in_failed")


def test_a_return_without_a_code_is_a_failed_sign_in(client, onshape):
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    answer = callback(client, {"state": query["state"]})
    assert answer.status_code == 401


def test_onshape_refusing_the_code_is_a_failed_sign_in(client, onshape, log):
    onshape.refuse_codes = True
    answer = trip(client, onshape)
    assert answer.status_code == 401
    report_on(answer, "front.sign_in_failed")
    assert log.events("onshape_token")[0]["status"] == 400
    assert log.events("onshape_call") == [] and onshape.calls == []
    assert set_cookie(answer, COOKIE_NAME) is None


def test_an_exchange_answering_no_access_token_is_a_failed_sign_in(client, onshape):
    onshape.next_exchange = (200, {"token_type": "Bearer"})
    assert trip(client, onshape).status_code == 401


def test_an_onshape_that_does_not_answer_is_a_quiet_retry_page(client, onshape, log):
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    onshape.unreachable()
    answer = callback(client, query)
    assert answer.status_code == 503
    report_on(answer, "front.onshape_unreachable")
    assert FRONT_REPORTS["front.onshape_unreachable"]["retryable"] is True
    [token] = log.events("onshape_token")
    assert token["status"] is None and "no answer" in token["detail"]


@pytest.mark.parametrize("where", ["exchange", "call"])
@pytest.mark.parametrize("status", [429, 500, 503])
def test_an_onshape_answering_busy_or_failing_is_unreachable(client, onshape, where, status,
                                                            log):
    setattr(onshape, "next_exchange" if where == "exchange" else "next_call",
            (status, {"message": "planted"}))
    answer = trip(client, onshape)
    assert answer.status_code == 503
    report_on(answer, "front.onshape_unreachable")
    if where == "call":
        [line] = log.events("onshape_call")
        assert line["status"] == status and line["endpoint"] == "/users/sessioninfo"


def test_a_call_refused_by_onshape_is_a_failed_sign_in(client, onshape, log):
    onshape.next_call = (403, {"message": "insufficient scope"})
    answer = trip(client, onshape)
    assert answer.status_code == 401
    assert log.events("onshape_call")[0]["status"] == 403
    assert "403" in log.events("error")[0]["detail"]


def test_an_answer_of_a_sign_in_past_its_limit_is_a_failed_sign_in(client, onshape, log,
                                                                   monkeypatch):
    from penguin_front import onshape as onshape_module

    monkeypatch.setattr(onshape_module, "MAX_JSON_BYTES", 20)
    assert trip(client, onshape).status_code == 401
    assert "more than 20 bytes" in log.events("error")[0]["detail"]


def test_a_session_without_a_user_id_is_a_failed_sign_in(client, onshape):
    onshape.user = {"name": "Pat Example"}
    assert trip(client, onshape).status_code == 401


def test_a_listing_refused_after_the_user_is_known_names_the_user_in_its_line(client, onshape,
                                                                              log):
    trip(client, onshape)
    onshape.companies = []
    _answer, approval = begin(client)
    query = approve(onshape, approval)
    # The second call of the next sign-in answers 401, as for a token Onshape no longer takes.
    real = onshape.app.view_functions["companies"]
    onshape.app.view_functions["companies"] = lambda: ({"message": "Unauthorized"}, 401)
    try:
        assert callback(client, query).status_code == 401
    finally:
        onshape.app.view_functions["companies"] = real
    assert log.events("onshape_call")[-1] == {
        "event": "onshape_call", "endpoint": "/companies", "status": 401,
        "ms": log.events("onshape_call")[-1]["ms"], "user_key": onshape.user["id"],
        "step": "groups", "rate_limit_remaining": None}


def test_the_failed_page_carries_the_pages_policy(tmp_path, clock, log, onshape):
    app = signing_in_app(tmp_path, clock, log, onshape,
                         PENGUIN_BASE_URL="https://penguinslicer.popcornpenguins.com")
    answer = callback(app.test_client(), {"state": "x", "code": "y"})
    policy = answer.headers["Content-Security-Policy"]
    assert policy.endswith("frame-ancestors https://onshape.com https://*.onshape.com")
    assert answer.headers["Cache-Control"] == "no-store"


def test_no_line_holds_a_token_a_code_or_the_query(client, onshape, log):
    # The watch of conftest.py fails the test on any token or code the stand-in issued; the
    # error line names the path alone.
    onshape.refuse_codes = True
    trip(client, onshape)
    assert all("?" not in line.get("path", "") for line in log.lines)


def test_with_the_development_identity_on_the_callback_is_not_offered(tmp_path, clock, log):
    answer = front(tmp_path, clock, log).test_client().get("/signin/callback?code=x&state=y")
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"


# Signing out.

def test_sign_out_removes_the_cookie_and_calls_no_one(client, onshape, log):
    trip(client, onshape)
    calls = list(onshape.calls)
    answer = client.post("/api/signout", headers={"X-PenguinSlicer-Wizard": "1"})
    assert answer.status_code == 200 and answer.get_json() == {}
    removed = set_cookie(answer, COOKIE_NAME)
    assert removed.startswith(COOKIE_NAME + "=;") and "Path=/" in removed
    assert "Max-Age=0" in removed or "1970" in removed
    assert onshape.calls == calls
    assert client.get("/api/me").status_code == 401
    assert log.events("sign_out")[-1]["user_key"] == onshape.user["id"]


def test_a_sign_out_with_a_cookie_due_to_move_on_only_removes_it(client, onshape, clock):
    # The cookie read is due to move its thirty days on, but the answer already removes it:
    # no second Set-Cookie of the same name brings it back.
    trip(client, onshape)
    clock.advance(2 * 86_400)
    answer = client.post("/api/signout", headers={"X-PenguinSlicer-Wizard": "1"})
    assert set_cookie(answer, COOKIE_NAME).startswith(COOKIE_NAME + "=;")
    assert client.get("/api/me").status_code == 401


def test_a_second_sign_out_or_one_without_a_cookie_answers_the_same(client, log):
    for _ in range(2):
        answer = client.post("/api/signout")
        assert answer.status_code == 200 and answer.get_json() == {}
        assert set_cookie(answer, COOKIE_NAME) is not None
    assert log.events("sign_out")[-1]["user_key"] is None


def test_the_hosted_sign_out_removes_the_cookie_of_the_embedded_kind(tmp_path, clock, log):
    app = front(tmp_path, clock, log,
                PENGUIN_BASE_URL="https://penguinslicer.popcornpenguins.com")
    answer = app.test_client().post("/api/signout", headers={
        "X-PenguinSlicer-Wizard": "1", "Origin": "https://penguinslicer.popcornpenguins.com"})
    parts = [p.strip() for p in set_cookie(answer, HOSTED_COOKIE).split(";")]
    assert "Secure" in parts and "SameSite=None" in parts and "Path=/" in parts
    assert set_cookie(answer, COOKIE_NAME) is None


def test_the_signed_out_page_holds_its_sentence_and_the_link_and_no_wizard_code(client):
    answer = client.get("/signed-out")
    assert answer.status_code == 200 and answer.mimetype == "text/html"
    text = answer.get_data(as_text=True)
    assert "You are signed out of PenguinSlicer." in text and "<h1>PenguinSlicer</h1>" in text
    assert '<a href="/signin">Sign in with Onshape</a>' in text
    assert "<script" not in text and "/assets/" not in text
    assert "Content-Security-Policy" in answer.headers
