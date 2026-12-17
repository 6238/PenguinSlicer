"""The limit on failed sign-ins (the security review's F4; README-details.md, "Signing in"):
counted by the client's address (an IPv6 address by its /64) and for the whole service, so a
script cannot make the front server send Onshape token exchanges without end. Against the
stand-in for Onshape, on a fake clock."""

import pytest

from front_helpers import RELAY_KEY, Lines, front
from onshape_standin import OnshapeStandIn
from penguin_front.ratelimit import WINDOW_S, address_key
from penguin_front.signing_in import (SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE,
                                      SIGN_IN_FAILURES_PER_MINUTE)
from test_signing_in import approve, begin, report_on

PER_ADDRESS = SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, onshape):
    return front(tmp_path, clock, log, PENGUIN_DEV_IDENTITY=None,
                 PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, **onshape.settings())


def failed(client, address):
    """A callback that fails (no trip begun in this browser) from `address`."""
    return client.get("/signin/callback", query_string={"state": "x", "code": "garbage"},
                      environ_overrides={"REMOTE_ADDR": address})


def trip_from(client, onshape, address):
    _answer, approval = begin(client)
    return client.get("/signin/callback", query_string=approve(onshape, approval),
                      environ_overrides={"REMOTE_ADDR": address})


def test_the_figures_are_far_above_what_a_person_meets():
    # A person makes one trip, and a second after a mistake.
    assert (PER_ADDRESS, SIGN_IN_FAILURES_PER_MINUTE) == (10, 100)


def test_past_its_failures_an_address_is_refused_before_onshape_is_asked(app, onshape, log,
                                                                       clock):
    client = app.test_client()
    for _ in range(PER_ADDRESS):
        assert failed(client, "203.0.113.7").status_code == 401
    refused = trip_from(client, onshape, "203.0.113.7")
    assert refused.status_code == 429 and refused.headers["Retry-After"] == str(WINDOW_S)
    report_on(refused, "front.sign_in_limited")
    assert onshape.exchanges == []                      # no exchange made, ever
    [line] = [l for l in log.events("error") if l["code"] == "front.sign_in_limited"]
    assert line["status"] == 429 and "address" in line["detail"]
    assert "203.0.113.7" not in line["detail"]
    # The trip's cookie is removed by the refusal, as by every answer of the callback.
    assert any(c.startswith("penguinslicer_trip=;") for c in refused.headers.getlist("Set-Cookie"))
    # Another address is not held back; and a minute later, this one is not either.
    assert trip_from(client, onshape, "203.0.113.8").status_code == 302
    clock.advance(WINDOW_S)
    assert trip_from(client, onshape, "203.0.113.7").status_code == 302


def test_a_refused_callback_is_not_counted(app, onshape, clock):
    client = app.test_client()
    for _ in range(PER_ADDRESS):
        failed(client, "203.0.113.7")
    clock.advance(WINDOW_S - 1)
    for _ in range(5):
        assert failed(client, "203.0.113.7").status_code == 429
    clock.advance(1)                                   # the first ten leave the window
    assert trip_from(client, onshape, "203.0.113.7").status_code == 302


def test_sign_ins_that_succeed_are_never_counted(app, onshape):
    client = app.test_client()
    for _ in range(PER_ADDRESS * 2):
        assert trip_from(client, onshape, "203.0.113.7").status_code == 302


def test_past_the_whole_services_failures_every_address_is_refused(app, onshape, clock):
    client = app.test_client()
    for n in range(SIGN_IN_FAILURES_PER_MINUTE):
        assert failed(client, f"198.51.{n // 200}.{n % 200 + 1}").status_code == 401
    refused = trip_from(client, onshape, "192.0.2.1")
    assert refused.status_code == 429
    report_on(refused, "front.sign_in_limited")
    clock.advance(WINDOW_S)
    # The address refused for the whole service was not counted against itself.
    for _ in range(PER_ADDRESS):
        assert failed(client, "192.0.2.1").status_code == 401


def test_an_ipv6_client_is_counted_by_its_64(app, onshape):
    # The security review's F9: one machine with a /64 has as many addresses as it wants.
    client = app.test_client()
    for n in range(PER_ADDRESS):
        assert failed(client, f"2001:db8:1:2::{n + 1:x}").status_code == 401
    assert trip_from(client, onshape, "2001:db8:1:2:ffff::1").status_code == 429
    assert trip_from(client, onshape, "2001:db8:1:3::1").status_code == 302


def test_behind_railways_edge_the_edges_address_is_counted(tmp_path, clock, onshape):
    app = front(tmp_path, clock, Lines(), PENGUIN_DEV_IDENTITY=None,
                PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, PENGUIN_BEHIND_RAILWAY_EDGE="1",
                **onshape.settings())
    client = app.test_client()
    for n in range(PER_ADDRESS):
        # One edge address for all: the client's own, from X-Real-IP, is what counts.
        client.get("/signin/callback", query_string={"state": "x"},
                   headers={"X-Real-IP": f"203.0.113.{n + 1}"},
                   environ_overrides={"REMOTE_ADDR": "100.64.0.1"})
    assert failed(client, "100.64.0.1").status_code == 401


@pytest.mark.parametrize("absent", ["PENGUIN_ONSHAPE_CLIENT_SECRET", "PENGUIN_ONSHAPE_CLIENT_ID"])
def test_in_the_reduced_form_a_sign_in_answers_at_once_and_a_cookie_still_works(
        tmp_path, clock, onshape, absent):
    # The owner's decision of Sat 2026-12-05: hosted, it starts without the Onshape app's
    # values; a trip is answered at once, a failure of the service, and nothing reaches
    # Onshape; a browser already signed in goes on.
    from front_helpers import sign_in

    log = Lines()
    app = front(tmp_path, clock, log, PENGUIN_BASE_URL="https://penguinslicer.example",
                PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, **dict(onshape.settings(), **{absent: None}))
    client = app.test_client()
    for path in ("/signin?return=%2F", "/signin/callback?state=x&code=y"):
        answer = client.get(path)
        assert answer.status_code == 503
        text = answer.get_data(as_text=True)
        # A failure of the service: the service's two sentences, on the failed page.
        for sentence in ("PenguinSlicer could not sign you in with Onshape.",
                         "Something went wrong inside PenguinSlicer.",
                         "Tell PenguinSlicer developers what you were doing when it happened."):
            assert sentence in text, sentence
    assert onshape.approvals == [] and onshape.exchanges == []
    lines = [l for l in log.events("error") if l["code"] == "front.sign_in_unavailable"]
    assert [l["path"] for l in lines] == ["/signin", "/signin/callback"]
    sign_in(client)                                  # a cookie the front server set
    assert client.get("/api/me").status_code == 200


@pytest.mark.parametrize("address, key", [
    ("203.0.113.7", "203.0.113.7"),
    ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
    ("2001:DB8:1:2::9", "2001:db8:1:2::/64"),
    ("::ffff:203.0.113.7", "203.0.113.7"),
    ("::1", "::/64"),
    ("unknown", "unknown"), ("", ""), (None, None)])
def test_an_address_is_counted_by_its_key(address, key):
    assert address_key(address) == key
