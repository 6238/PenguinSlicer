"""The front server's client for Onshape on its own (README-details.md, "Calls to Onshape"),
against the stand-in: what it asks, what it counts, and how it reads an answer it did not
expect."""

import io

import httpx
import pytest

from front_helpers import Lines
from onshape_standin import CLIENT_ID, CLIENT_SECRET, OnshapeStandIn, query_of
from penguin_front import onshape as onshape_module
from penguin_front.__main__ import main
from penguin_front.onshape import Onshape, OnshapeRefused, OnshapeUnreachable


@pytest.fixture
def standin():
    s = OnshapeStandIn()
    s.start()
    yield s
    s.stop()


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def client(standin, log, clock):
    return Onshape(client_id=CLIENT_ID, client_secret=CLIENT_SECRET,
                   redirect_uri="http://127.0.0.1:1/signin/callback", log=log, clock=clock,
                   authorize_url=standin.url + "/oauth/authorize",
                   token_url=standin.url + "/oauth/token", api_url=standin.url + "/api/v13")


def tokens_from(standin, client):
    import httpx

    back = httpx.get(client.approval_address("s"), follow_redirects=False).headers["Location"]
    return client.exchange(query_of(back)["code"])


def test_a_client_id_ending_in_an_equals_sign_reaches_onshape_intact(client, standin):
    # The PenguinSlicer app's id ends in `=` (registered Sat 2026-12-05): encoded as %3D in
    # the approval address, and whole in HTTP Basic; the stand-in compares both.
    from urllib.parse import parse_qs, urlsplit

    assert CLIENT_ID.endswith("=")
    address = client.approval_address("s")
    assert "client_id=" + CLIENT_ID[:-1] + "%3D&" in address
    assert parse_qs(urlsplit(address).query)["client_id"] == [CLIENT_ID]
    assert tokens_from(standin, client)["access"]


def test_onshapes_addresses_are_those_seen_working_unless_a_setting_replaces_them(log, clock):
    # SEEN working in PenguinCAM: cad.onshape.com, the credentials in HTTP Basic. The
    # documented host is what the settings switch to.
    client = Onshape(client_id="i", client_secret="s", redirect_uri="https://x/signin/callback",
                     log=log, clock=clock)
    assert client.authorize_url == "https://cad.onshape.com/oauth/authorize"
    assert client.token_url == "https://cad.onshape.com/oauth/token"
    assert onshape_module.DOCUMENTED_AUTHORIZE_URL == "https://oauth.onshape.com/oauth/authorize"
    assert onshape_module.DOCUMENTED_TOKEN_URL == "https://oauth.onshape.com/oauth/token"
    documented = Onshape(client_id="i", client_secret="s", redirect_uri="https://x/cb", log=log,
                         clock=clock, authorize_url=onshape_module.DOCUMENTED_AUTHORIZE_URL,
                         token_url=onshape_module.DOCUMENTED_TOKEN_URL)
    assert documented.approval_address("st").startswith(
        "https://oauth.onshape.com/oauth/authorize?")
    assert documented.token_url == "https://oauth.onshape.com/oauth/token"
    assert client.api_url == "https://cad.onshape.com/api/v13"
    assert onshape_module.SCOPES == "OAuth2ReadPII OAuth2Read"
    query = query_of(client.approval_address("st"))
    assert query == {"response_type": "code", "client_id": "i",
                     "redirect_uri": "https://x/signin/callback",
                     "scope": "OAuth2ReadPII OAuth2Read", "state": "st"}


def test_an_answer_without_expires_in_or_a_refresh_token_is_read_with_the_defaults(standin,
                                                                                    client):
    standin.next_exchange = (200, {"access_token": "a" * 30, "expires_in": True})
    assert client.exchange("any") == {"access": "a" * 30, "refresh": None, "expires_in": 3600}


def test_a_renewal_answer_that_is_not_json_or_has_no_token_is_a_refusal(standin, client,
                                                                        log):
    standin.app.view_functions["token"] = lambda: ("<html>not json</html>", 200)
    with pytest.raises(OnshapeRefused, match="no access token"):
        client.renew("r")
    standin.next_exchange = None
    standin.app.view_functions["token"] = lambda: ({"refresh_token": "x"}, 200)
    with pytest.raises(OnshapeRefused, match="no access token"):
        client.renew("r")
    assert [line["grant"] for line in log.events("onshape_token")] == ["refresh_token"] * 2


def test_a_renewal_is_read_with_the_defaults(standin, client):
    standin.app.view_functions["token"] = lambda: ({"access_token": "a" * 30,
                                                    "expires_in": "soon"}, 200)
    assert client.renew("r") == {"access": "a" * 30, "refresh": None, "expires_in": 3600}


def test_a_call_named_by_its_endpoint_never_holds_a_query(client):
    assert client.endpoint_of(client.api_url + "/parts/d/x?signature=s") == "/parts/d/x"
    assert client.endpoint_of("https://files.example/a/b?signature=s#f") == \
        "files.example/a/b"


def test_a_call_made_without_the_token_carries_none(standin, client, log):
    answer = client.ask("/users/sessioninfo", {"access": "never-sent-token"}, step="who",
                        authorised=False)
    assert answer.status == 401
    assert log.events("onshape_call")[0]["user_key"] is None


def test_a_calls_time_limit_bounds_the_whole_answer_not_each_read(client, log, clock):
    # An answer that arrives in slow pieces, each well within the time limit of one read,
    # is a time-out once the call's own limit on the clock has passed.
    def pieces():
        for _ in range(10):
            clock.advance(0.1)
            yield b"[" if _ == 0 else b" "

    client._http = httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, content=pieces())))
    with pytest.raises(OnshapeUnreachable) as caught:
        client.ask("/parts/d/x", {"access": "t" * 20}, step="parts", timeout_s=0.3)
    assert caught.value.timed_out
    assert log.events("onshape_call")[0]["status"] is None


def test_an_answer_that_is_not_json_is_a_refusal(standin, client, log):
    tokens = tokens_from(standin, client)
    standin.app.view_functions["sessioninfo"] = lambda: ("<html>not json</html>", 200)
    with pytest.raises(OnshapeRefused, match="no JSON"):
        client.who(tokens)
    assert log.events("onshape_call")[-1]["status"] == 200


def test_a_listing_that_is_not_an_object_reads_as_no_group(standin, client):
    tokens = tokens_from(standin, client)
    standin.app.view_functions["companies"] = lambda: ("[1, 2]", 200,
                                                       {"Content-Type": "application/json"})
    assert client.groups(tokens, "u") == []


def test_each_call_writes_one_line_naming_it_and_the_exchange_one_of_its_own(standin, client,
                                                                             log):
    tokens = tokens_from(standin, client)
    client.who(tokens)
    client.groups(tokens, "u1")
    assert [(line["endpoint"], line["user_key"]) for line in log.events("onshape_call")] == [
        ("/users/sessioninfo", standin.user["id"]), ("/companies", "u1")]
    assert [line["status"] for line in log.events("onshape_token")] == [200]
    assert len(standin.calls) == 2


def test_the_calibration_command_is_a_command_of_its_own(tmp_path):
    stdout = io.StringIO()
    status = main(["onshape-calibration", "--port", "0", "--out", str(tmp_path / "r.json")],
                  environ={}, stdout=stdout, stderr=io.StringIO())
    # The settings file's client identifier (empty until the owner gives it) or the secret
    # is missing here: the command says which, and serves nothing.
    assert status == 2 and "onshape-calibration: stopped: PENGUIN" in stdout.getvalue()


# A refusal of the token address may echo what was sent: its reason, kept in the line
# `onshape_renewal`, never holds a secret in any form.
RENEWAL_TOKEN = "rT0k-en/with+odd=chars.0123456789"
ACCESS_TOKEN = "aCc3ss-T0ken-0123456789abcdef"
SECRET = "cl1ent-S3cret+/=0123456789"
KNOWN = {"refresh": RENEWAL_TOKEN, "access": ACCESS_TOKEN, "secret": SECRET}


@pytest.mark.parametrize("echo, gone", [
    (f"token {RENEWAL_TOKEN} spent", RENEWAL_TOKEN),
    ("token " + RENEWAL_TOKEN.replace("/", "%2F").replace("+", "%2B").replace("=", "%3D"),
     "%2Fwith%2Bodd%3Dchars"),
    (f"access {ACCESS_TOKEN} wrong", ACCESS_TOKEN),
    (f"client {SECRET} wrong", SECRET),
    ("client " + SECRET.replace("+", "%2B").replace("/", "%2F").replace("=", "%3D"),
     "0123456789"),
    ("grant_type=authorization_code&code=Zq9xUnknownCode77", "Zq9xUnknownCode77"),
    ("sent token=Unknown0tok3n and more", "Unknown0tok3n"),
    ("refresh_token=Other0Refresh9&x=1", "Other0Refresh9"),
    ("access_token=Other0Access9", "Other0Access9"),
    ("client_secret=Other0Secret9 refused", "Other0Secret9"),
])
def test_a_renewals_reason_hides_every_secret_it_echoes(echo, gone):
    reason = onshape_module.reason_of({"error": "invalid_grant", "error_description": echo},
                                      KNOWN)
    assert gone not in reason, reason
    assert reason.startswith("invalid_grant: ")


def test_a_short_value_is_not_taken_for_a_secret():
    # every token and secret Onshape gives is long: a value under eight characters is never
    # hidden, so a short one in a test can not hide ordinary words
    assert onshape_module.reason_of({"error": "invalid_grant"}, {"secret": "s"}) == \
        "invalid_grant"


def test_a_refused_renewal_hides_the_access_token_and_the_clients_secret(standin, client):
    standin.app.view_functions["token"] = lambda: (
        {"error": "invalid_client", "error_description":
         f"{CLIENT_SECRET} and {ACCESS_TOKEN} and {RENEWAL_TOKEN}"}, 400)
    with pytest.raises(OnshapeRefused) as caught:
        client.renew(RENEWAL_TOKEN, access=ACCESS_TOKEN)
    for secret in (CLIENT_SECRET, ACCESS_TOKEN, RENEWAL_TOKEN):
        assert secret not in caught.value.reason
