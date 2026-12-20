"""The gate (docs/specs/2026-12-15-sentry-design-details.md, "What never goes to Sentry"): the
never fields dropped by name at any depth and every other field copied; each text cut at
`SENTRY_TEXT_CHARS` with `cut` true; in every string the secrets the process holds, the
request's cookie, `Authorization` and Onshape tokens, the relay's values in hand and anything
shaped like an address replaced, each counted in `values_replaced`."""

import json
from pathlib import Path

import pytest

from front_helpers import RELAY_KEY, front
from penguin_front import sentry
from sentry_helpers import routed

DSN_KEY = "0123456789abcdef0123456789abcdef"


class Relay:
    def __init__(self, *values):
        self.values = frozenset(values)

    def values_in_hand(self):
        return self.values


def test_the_never_fields_are_dropped_by_name_at_any_depth_and_every_other_field_goes(
        tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("following_failed", slice="j1", odd_field_of_its_own=7,
              parts=[{"name": "p"}], deep={"inner": {"access_code": "x", "serial": "y",
                                                     "kept": 1}},
              address="a", printer_address="b", token="t", cookie="c", sha256="d" * 64,
              where={"part": "p"}, picks=[1])
    extra = sentry_sent[0]["extra"]
    for never in ("parts", "address", "printer_address", "token", "cookie", "sha256",
                  "where", "picks"):
        assert never not in extra
    assert extra["deep"] == {"inner": {"kept": 1}}
    assert extra["odd_field_of_its_own"] == 7 and extra["slice"] == "j1"


def test_a_parts_name_is_dropped_on_its_upload_and_the_pairing_code_on_a_pairing():
    assert sentry.Sender._never("name", "part_uploaded")
    assert not sentry.Sender._never("name", "following_failed")
    # A sliced file's description ("3 instances of Bracket") names the parts, on any line.
    assert sentry.Sender._never("description", "following_failed")
    assert sentry.Sender._never("code", "pair")
    assert not sentry.Sender._never("code", "error")


def test_each_text_is_cut_with_cut_true(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("following_failed", slice="j1", detail="d" * (sentry.SENTRY_TEXT_CHARS + 5),
              why="short")
    extra = sentry_sent[0]["extra"]
    assert len(extra["detail"]) == sentry.SENTRY_TEXT_CHARS and extra["cut"] is True
    assert extra["why"] == "short"


def test_a_line_with_no_long_text_carries_no_cut(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("following_failed", slice="j1", detail="short")
    assert "cut" not in sentry_sent[0]["extra"]


def test_the_process_secrets_are_replaced_in_every_string(tmp_path, clock, sentry_sent):
    secret = "PLANTEDONSHAPESECRET7f3a"
    # The development identity off, so the Onshape app's secret is held.
    sender, log, _said = routed(
        tmp_path, clock, PENGUIN_DEV_IDENTITY=None, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
        PENGUIN_ONSHAPE_CLIENT_SECRET=secret,
        PENGUIN_SENTRY_DSN=f"http://{DSN_KEY}@127.0.0.1:9/1")
    log.write("following_failed", slice="j1", detail=f"secret {secret} key {DSN_KEY}",
              nested={"list": [f"in {secret}"]})
    text = repr(sentry_sent)
    assert secret not in text and DSN_KEY not in text
    assert sentry_sent[0]["extra"]["detail"] == "secret [removed] key [removed]"
    assert sender.counts()["values_replaced"] == 3


def test_the_relays_values_in_hand_are_replaced(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock,
                                 relay=Relay("0938PLANTEDSNQZXW", "PLANTEDCODE01"))
    log.write_as("relay", "tick_failed", error="serial 0938PLANTEDSNQZXW code PLANTEDCODE01")
    assert sentry_sent[0]["extra"]["error"] == "serial [removed] code [removed]"


def across_the_cut(value):
    """A text over SENTRY_TEXT_CHARS with `value` starting before the cut and ending after."""
    return "x" * (sentry.SENTRY_TEXT_CHARS - len(value) // 2) + value + " and after"


def test_a_held_value_across_the_cut_leaves_in_no_part(tmp_path, clock, sentry_sent):
    secret = "PLANTEDONSHAPESECRET7f3a"
    serial = "0938PLANTEDSNQZXW"
    _sender, log, _said = routed(
        tmp_path, clock, relay=Relay(serial), PENGUIN_DEV_IDENTITY=None,
        PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, PENGUIN_ONSHAPE_CLIENT_SECRET=secret,
        PENGUIN_SENTRY_DSN=f"http://{DSN_KEY}@127.0.0.1:9/1")
    log.write("following_failed", slice="j1", first=across_the_cut(serial),
              second=across_the_cut(secret), third=across_the_cut(DSN_KEY))
    (event,) = sentry_sent
    for name, value in (("first", serial), ("second", secret), ("third", DSN_KEY)):
        sent = event["extra"][name]
        assert len(sent) <= sentry.SENTRY_TEXT_CHARS and event["extra"]["cut"] is True
        assert value[:len(value) // 2] not in sent, name


ADDRESS_CASES = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                           "sentry-addresses.json").read_text())["cases"]


@pytest.mark.parametrize("case", ADDRESS_CASES, ids=lambda case: case["text"])
def test_anything_shaped_like_an_address_is_replaced(tmp_path, clock, case):
    """The shared table of contracts/examples/sentry-addresses.json, which the slice service's
    and the deploy command's suites read too."""
    sender, _log, _said = routed(tmp_path, clock)
    assert sender.scrub(case["text"]) == case["sent"]
    assert sender.counts().get("values_replaced", 0) == case["replaced"]


def test_a_thread_working_for_a_request_holds_the_users_tokens_in_hand(
        tmp_path, clock, sentry_sent):
    # Outside a request the gate knows no token, but what the thread holds (`holding`).
    _sender, log, _said = routed(tmp_path, clock)
    with sentry.holding(lambda: ["PLANTEDACCESS7f3a", 7]):
        log.write("following_failed", slice="j1", detail="PLANTEDACCESS7f3a")
    clock.advance(8 * 86400)
    log.write("following_failed", slice="j1", detail="PLANTEDACCESS7f3a")
    held, unheld = (repr(event) for event in sentry_sent)
    assert "PLANTEDACCESS7f3a" not in held and "PLANTEDACCESS7f3a" in unheld


def test_an_access_code_of_four_characters_in_hand_is_replaced(tmp_path, clock, sentry_sent):
    # The relay takes an access code of 4 to 32 characters, so the gate looks for a value in
    # hand from 4 (the stage 2 review's F13).
    assert sentry.SHORTEST_IN_HAND == 4
    _sender, log, _said = routed(tmp_path, clock)
    with sentry.holding(lambda: ["Ab3$"]):
        log.write("following_failed", slice="j1", detail="failed with Ab3$")
    [held] = (repr(event) for event in sentry_sent)
    assert "Ab3$" not in held


def test_a_picks_read_holds_the_users_tokens_in_hand_in_its_own_thread(
        tmp_path, clock, sentry_sent):
    import threading
    from types import SimpleNamespace

    from penguin_front import picks

    _sender, log, _said = routed(tmp_path, clock)
    app = front(tmp_path, clock)
    renewed = SimpleNamespace(tokens={"access": "PLANTEDRENEWED7f3a"})
    identity = SimpleNamespace(tokens={"access": "PLANTEDACCESS7f3a", "expires": 1})

    class Pick:
        calls = SimpleNamespace(identity=renewed)
        ctx = {"clock": clock}

        def make(self):
            log.write("following_failed", slice="j1",
                      detail="PLANTEDACCESS7f3a PLANTEDRENEWED7f3a")
            raise RuntimeError("stop here")

        def end(self, _code):
            pass

    read = SimpleNamespace(done=threading.Event(), renewed=None, error=None)
    thread = threading.Thread(target=picks._read_pick, args=(app, Pick(), identity, read))
    thread.start()
    thread.join(10)                                  # a hang guard only
    text = repr(sentry_sent)
    assert sentry_sent and "PLANTEDACCESS7f3a" not in text and "PLANTEDRENEWED7f3a" not in text


def test_the_requests_cookie_authorization_and_onshape_tokens_are_replaced(
        tmp_path, clock, sentry_sent, monkeypatch):
    sender, log, _said = routed(tmp_path, clock)
    app = front(tmp_path, clock)
    with app.test_request_context("/api/me", headers={
            "Cookie": "penguin=PLANTEDCOOKIE7f3a", "Authorization": "Bearer PLANTEDTOKEN7f3a"}):
        from flask import g

        from penguin_front.cookie import Identity

        g.penguin_identity = Identity("u-1", "A User", (), {"access": "PLANTEDACCESS7f3a",
                                                            "refresh": "PLANTEDREFRESH7f3a"},
                                      1)
        log.write("error", code="front.state_bucket_unreachable", status=503, user_key="u-1",
                  detail="PLANTEDCOOKIE7f3a PLANTEDTOKEN7f3a PLANTEDACCESS7f3a "
                         "PLANTEDREFRESH7f3a")
    text = repr(sentry_sent)
    for planted in ("PLANTEDCOOKIE7f3a", "PLANTEDTOKEN7f3a", "PLANTEDACCESS7f3a",
                    "PLANTEDREFRESH7f3a"):
        assert planted not in text
    assert sentry_sent[0]["user"] == {"id": "u-1", "username": "A User"}
    assert sentry_sent[0]["tags"]["subject"] == "/api/me"


# The planted rows of the fetch of a printer's three values, and of an addition (several
# printers' details, "The three values fetched for a printer's screen"): the gate replaces
# them in free text while their request runs, and drops `serial`, `address` and
# `access_code` at any depth.

FETCHED = {"serial": "0938PLANTFETCH71", "address": "198.51.100.71",
           "access_code": "PLANTFETCH"}
PRINTER = "p2179899153f1b1a3"


def printer_front(tmp_path, clock, standin):
    """The front server's application with the stand-in relay, its real log routed to a
    sender to Sentry: (app, client signed in, sender)."""
    import relay_fake
    from front_helpers import environ, sign_in
    from penguin_front.app import create_app
    from penguin_front.settings import Settings

    sender, log, _said = routed(tmp_path, clock)
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log, relay_package=relay_fake, sentry_sender=sender)

    @app.after_request
    def a_fault_after_the_answer(response):
        # A fault inside the request, after the relay answered, naming every value in free
        # text and as fields of their own names.
        if response.status_code < 300 and request_path().endswith("/values"):
            log.write("following_failed", slice="j1",
                      detail=f"fetched {FETCHED['serial']} {FETCHED['address']} "
                             f"{FETCHED['access_code']}",
                      deep={"values": [dict(FETCHED)], **FETCHED})
        return response

    client = app.test_client()
    sign_in(client)
    return app, client, sender


def request_path():
    from flask import request
    return request.path


def test_the_fetched_values_leave_in_no_event_of_their_request(tmp_path, clock, standin,
                                                               sentry_sent):
    import relay_fake
    from front_helpers import DEV_GROUP, shut

    app, client, _sender = printer_front(tmp_path, clock, standin)
    try:
        app.extensions["penguin_front"]["relay"].answer_with(
            "printer_values", relay_fake.Answer(200, dict(FETCHED)))
        answer = client.get(f"/api/printer/printers/{PRINTER}/values", headers=DEV_GROUP)
        assert answer.get_json() == FETCHED
    finally:
        shut(app, standin)
    [event] = sentry_sent
    text = repr(event)
    for value in FETCHED.values():
        assert value not in text
    deep = event["extra"]["deep"]
    assert "serial" not in deep and "address" not in deep and "access_code" not in deep
    assert deep["values"] == [{}]


def test_an_additions_values_leave_in_no_event_of_a_fault_inside_its_request(
        tmp_path, clock, standin, sentry_sent):
    import relay_fake
    from front_helpers import DEV_GROUP, shut

    app, client, _sender = printer_front(tmp_path, clock, standin)
    try:
        app.extensions["penguin_front"]["relay"].fail(
            "add_printer", RuntimeError(f"failed with {FETCHED!r}"))
        answer = client.post("/api/printer/printers", headers=DEV_GROUP, data=json.dumps({
            "connector": "d3f8a61c09b27e450", "name": "Garage H2S", "values": FETCHED,
            "addition": "c4b8e1d0a93f2c756"}))
        assert answer.status_code == 500
    finally:
        shut(app, standin)
    assert sentry_sent, "the fault reached the gate"
    text = repr(sentry_sent)
    for value in FETCHED.values():
        assert value not in text
