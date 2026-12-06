"""The export: binary, in the document's units, the two tolerances as sent and the `Accept`
value on every hop; the part id encoded; the token only to an Onshape host over `https` or
the interface's own origin; at most three redirects; reading stopped past 7.5 MB
(README-details.md, "A pick into a part")."""

import struct

import httpx
import pytest

import secret_watch
from onshape_standin import SPACER
from panel_helpers import pick_body, post_pick
from penguin_front.onshape import Answer
from penguin_front.picks import MAX_STL_BYTES, may_follow, takeable, token_may_go
from pick_fixtures import *  # noqa: F403 - the fixtures

API = "https://cad.onshape.com/api/v13"


def hops(onshape):
    return [r for r in onshape.requests if r["step"] in ("export", "download")]


def test_the_export_and_each_hop_ask_binary_in_the_units_with_the_accept_value(client,
                                                                              onshape):
    onshape.redirects = 3
    assert post_pick(client).status_code == 200
    export, *downloads = hops(onshape)
    assert export["query"] == {"mode": "binary", "units": "inch",
                               "chordTolerance": "0.00005", "angleTolerance": "0.1309"}
    assert len(downloads) == 3
    for hop in [export, *downloads]:
        assert hop["accept"] == "application/vnd.onshape.v1+octet-stream"
        assert hop["token"] is True


def test_the_part_id_is_percent_encoded_as_one_segment(client, onshape, log):
    onshape.parts = [{"partId": "J:+=-_9", "name": "Odd", "bodyType": "solid"}]
    body = pick_body()
    body["pick"]["partId"] = "J:+=-_9"
    assert post_pick(client, body).status_code == 200
    [export] = [line for line in log.events("onshape_call") if line["step"] == "export"]
    assert export["endpoint"].endswith("/partid/J%3A%2B%3D-_9/stl")


def test_more_than_three_redirects_are_not_followed(client, onshape, log):
    onshape.redirects = 4
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed"
    assert "more than 3 times" in report["detail"]
    assert len(hops(onshape)) == 4


def test_a_redirect_to_an_address_that_is_not_https_is_not_followed(client, onshape):
    onshape.redirect_location = lambda d, hop: "http://127.0.0.2:9/stl?x=1"
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed" and "not https" in report["detail"]
    assert len(hops(onshape)) == 1


@pytest.mark.parametrize("location", [
    "https://evil.example\\@cad.onshape.com/x?signature=abcdefgh12345678",
    "https://someone@cad.onshape.com/x?signature=abcdefgh12345678",
])
def test_a_redirect_to_an_address_the_client_cannot_take_fails_the_export(client, onshape,
                                                                          log, location):
    secret_watch.current.secret("abcdefgh12345678")
    onshape.redirect_location = lambda d, hop: location
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed"
    assert "cannot be followed" in report["detail"]
    assert len(hops(onshape)) == 1 and log.events("error")[0]["code"] == \
        "onshape.export_failed"


@pytest.mark.parametrize("url", ["https://cad.onshape.com/x\x01y", "https://cad.onshape.com/a b",
                                 "https://cad.onshape.com\\x", "https://u:p@cad.onshape.com/x",
                                 "https://cad.onshape.com:99999/x", "https://[::1/x"])
def test_an_address_with_a_control_character_backslash_user_part_or_bad_port_is_not_takeable(
        url):
    # The stand-in's server cannot send these in a header, so they are held here, below the
    # export's loop.
    assert not takeable(url)
    assert takeable("https://cad.onshape.com/api/v13/x?signature=a%20b")


def test_a_location_the_http_client_refuses_to_read_fails_the_export(app, client, onshape):
    # httpx reads a redirect's `Location` itself and refuses some (here a broken IPv6 host)
    # before the export's loop sees it; the stand-in's server cannot send such a header, so
    # the hop of the export is answered by a transport of httpx's own.
    real = app.extensions["penguin_front"]["onshape"]
    real._client()
    kept = real._http
    real._http = httpx.Client(follow_redirects=False, transport=httpx.MockTransport(
        lambda request: httpx.Response(307, headers={"Location": "https://[::1/x?s=1"})
        if request.url.path.endswith("/stl") else kept.send(request)))
    try:
        report = post_pick(client).get_json()
    finally:
        real._http = kept
    assert report["code"] == "onshape.export_failed"
    assert "cannot be followed" in report["detail"]


def test_a_redirect_with_no_address_fails_the_export(client, onshape):
    onshape.plan("export", 307, b"")
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed" and "no address" in report["detail"]


def test_a_relative_redirect_is_followed_on_the_same_host(client, onshape):
    onshape.redirect_location = lambda d, hop: f"/api/v13/documents/d/{d}/externaldata/x?hop=1"
    assert post_pick(client).status_code == 200
    assert hops(onshape)[1]["path"].endswith("/externaldata/x")


@pytest.mark.parametrize("url, token", [
    ("https://cad.onshape.com/api/v13/documents/d/x/externaldata/y", True),
    ("https://acme.onshape.com/x", True),
    ("https://files.example/x", False), ("https://onshape.com.evil.example/x", False),
    ("http://cad.onshape.com/x", False), ("https://cad.onshape.com:8443/x", True),
])
def test_the_token_goes_only_to_onshapes_hosts_over_https(url, token):
    assert token_may_go(url, API) is token


def test_on_one_machine_the_interfaces_own_origin_takes_the_token_over_http():
    assert token_may_go("http://127.0.0.1:5000/x", "http://127.0.0.1:5000/api/v13")
    assert not token_may_go("http://127.0.0.1:5001/x", "http://127.0.0.1:5000/api/v13")
    assert may_follow("http://127.0.0.1:5000/x", "http://127.0.0.1:5000/api/v13")
    assert not may_follow("http://127.0.0.1:5001/x", "http://127.0.0.1:5000/api/v13")
    assert may_follow("https://files.example/x", API)


def test_a_hop_to_a_host_outside_onshape_is_asked_without_the_token(app, client, onshape):
    # The suite reaches only loopback, so the hop to the outside host is answered by a
    # recorder in place of the client's `ask`; every other call goes to the stand-in.
    outside = "https://files.example/stl/0123?signature=abc"
    onshape.redirect_location = lambda d, hop: outside
    real = app.extensions["penguin_front"]["onshape"]
    real_ask, asked = real.ask, []

    def recorder(target, tokens, **kwargs):
        if target != outside:
            return real_ask(target, tokens, **kwargs)
        asked.append(kwargs["authorised"])
        return Answer(200, {}, SPACER, False, real.endpoint_of(target))

    real.ask = recorder
    try:
        assert post_pick(client).get_data() == SPACER
    finally:
        real.ask = real_ask
    assert asked == [False]
    assert hops(onshape)[0]["token"] is True


def test_reading_stops_past_7_5_mb(client, onshape, log):
    onshape.stl = b"\0" * (MAX_STL_BYTES + 100_000)
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.part_too_detailed"
    assert "Shooter Hood Rib is too detailed" in report["message"]
    assert log.events("pick")[0]["outcome"] == "onshape.part_too_detailed"


def test_a_part_of_exactly_the_limit_is_taken(client, onshape):
    triangles = (MAX_STL_BYTES - 84) // 50
    onshape.stl = b"\0" * 80 + struct.pack("<I", triangles) + b"\0" * (50 * triangles)
    answer = post_pick(client)
    assert answer.status_code == 200 and len(answer.get_data()) <= MAX_STL_BYTES


def test_bytes_that_are_not_a_binary_stl_fail_the_export(client, onshape):
    onshape.stl = b"solid ascii\nendsolid\n"
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed" and "not a binary STL" in report["detail"]


def test_a_download_answering_401_fails_the_export_without_a_renewal(client, onshape, log):
    onshape.plan("download", 401, {"message": "Unauthorized"})
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.export_failed" and "401 at hop 1" in report["detail"]
    assert log.events("onshape_renewal") == []


def test_the_bytes_are_answered_as_onshape_gave_them(client, onshape):
    assert post_pick(client).get_data() == SPACER
