"""The planted-values test (docs/specs/2026-12-15-sentry-design-details.md, "The
planted-values test"), at the lowest level of the front server's sender: on every event of
`sentry.ROUTES` written through the log, on a request that raises with a cookie, an
`Authorization` header and a query string planted, on the page's failure report and on the
printer connector's telemetry, each value is planted as a field (in a never field by its
name, and in an ordinary text field) and in an exception's message; the serial number and the
access code are given to the gate as the relay's values in hand. None of them is in any
payload, but the part name in free text (the known limit) and the serial number's last four.

It must be able to fail for each kind: with the gate's replacement turned off it names each
secret, the serial number and both addresses; with the never fields kept it names the part
name as a field and the file contents.

The secret watch (tests/secret_watch.py) is off for this file alone: its values are planted
to be written into the log on purpose, and are registered with the gate instead."""

import dataclasses
import io
import json

import pytest

from front_helpers import front, sign_in
from penguin_front import sentry
from penguin_front.log import Log
from penguin_front.settings import R2

DSN_KEY = "7f3a" * 8
PLANTED = {
    "the part name": "PLANTED-PART-7f3a",
    "the file contents": "solid PLANTEDSTL7f3a",
    "the access code": "PLANTEDCODE01",
    "the token": "PLANTEDTOKEN7f3a",
    "the cookie": "PLANTEDCOOKIE7f3a",
    "the serial number": "0938PLANTEDSNQZXW",
    "the IPv4 address": "192.0.2.77",
    "the IPv6 address": "2001:db8::77",
    "the cookie key": "PLANTEDKEY7f3a-cookie",
    "the R2 key id": "PLANTEDKEY7f3a-r2-id",
    "the R2 secret": "PLANTEDKEY7f3a-r2-secret",
    "the Onshape app's secret": "PLANTEDKEY7f3a-onshape",
    "the DSN's key": DSN_KEY,
}
#: Planted only as a field of its own name: never in free text, so never allowed.
FIELD_ONLY = {"the file contents"}
#: A request's own values: in a text only on the paths of a request that carries them, where
#: the gate holds them in hand (a line written outside a request has no cookie or token to
#: know them by, and the design names no other holder).
REQUEST_ONLY = {"the token", "the cookie"}
TEXT = " ".join(value for name, value in PLANTED.items() if name not in FIELD_ONLY)
BACKGROUND_TEXT = " ".join(value for name, value in PLANTED.items()
                           if name not in FIELD_ONLY | REQUEST_ONLY)
NEVER_AS_FIELDS = {
    "parts": [{"name": PLANTED["the part name"]}], "part": PLANTED["the part name"],
    "where": {"part": PLANTED["the part name"]}, "body": PLANTED["the file contents"],
    "access_code": PLANTED["the access code"], "token": PLANTED["the token"],
    "cookie": PLANTED["the cookie"], "serial": PLANTED["the serial number"],
    "printer_serial": PLANTED["the serial number"],
    "address": PLANTED["the IPv4 address"], "printer_address": PLANTED["the IPv6 address"],
}
#: The fields each row needs to make what it makes.
NEEDED = {"code": "front.state_bucket_unreachable", "user_key": "u-1", "run": "0123456789ab",
          "delivery": "d1", "job": "j1", "what": "page_failed", "step": "parts",
          "verified": True, "level": "error", "warning": "memory-high",
          "rate_limit_remaining": 1, "kind": "ValueError", "work": "sweep",
          "connector": "c1", "ended": "failed"}


@pytest.fixture(autouse=True)
def _no_secret_written():
    """The suite's secret watch, off for this file alone (its docstring says why)."""
    yield


class Relay:
    def values_in_hand(self):
        return frozenset({PLANTED["the serial number"], PLANTED["the access code"],
                          PLANTED["the IPv4 address"]})


def _planted_settings(settings):
    return dataclasses.replace(
        settings, cookie_key=PLANTED["the cookie key"],
        onshape_client_secret=PLANTED["the Onshape app's secret"],
        r2=R2(endpoint="http://127.0.0.1:9", access_key_id=PLANTED["the R2 key id"],
              secret_access_key=PLANTED["the R2 secret"], state_bucket="s", log_bucket="l"),
        sentry_dsn=f"http://{DSN_KEY}@127.0.0.1:9/1")


def _sent_everywhere(tmp_path, clock, sent, lines, *, replacing=True, dropping=True):
    """Every path's payloads, as JSON text."""
    log = Log(clock, io.StringIO(), None)
    app = front(tmp_path, clock, log)
    sender = app.extensions["penguin_front"]["sentry"]
    sender.settings = _planted_settings(sender.settings)
    sender._secrets = sentry._process_secrets(sender.settings)
    sender.relay = Relay()
    sender.record_read = True
    sender.replacing, sender.dropping = replacing, dropping
    frames = [{"file": "penguin_front/x.py", "line": 1, "function": "f"}]
    # Every event of every row, through the log.
    for component, events in sentry.ROUTES.items():
        for event in events:
            sender._record["errors_today"] = 0
            log.write_as(component, event, **NEEDED, **NEVER_AS_FIELDS,
                         detail=BACKGROUND_TEXT, why=BACKGROUND_TEXT, message=BACKGROUND_TEXT,
                         exception_class="ValueError", exception_message=BACKGROUND_TEXT,
                         frames=frames, trace=BACKGROUND_TEXT)
            clock.advance(8 * 86400)                   # each a new fault
    # A request that raises, with the cookie, Authorization and the query string planted.
    def boom():
        raise RuntimeError(f"failed with {TEXT}")

    app.add_url_rule("/api/boom", "boom", boom, methods=["POST"])
    client = app.test_client()
    client.set_cookie("penguin", PLANTED["the cookie"])
    sender._record["errors_today"] = 0
    client.post(f"/api/boom?part={PLANTED['the part name']}&code={PLANTED['the access code']}",
                headers={"Authorization": f"Bearer {PLANTED['the token']}",
                         "X-PenguinSlicer-Wizard": "1"},
                data=PLANTED["the file contents"].encode())
    # The page's failure report, every value in its detail, the token and a cookie planted
    # in its request too.
    sign_in(client)
    client.post("/api/reports/failure",
                headers={"X-PenguinSlicer-Wizard": "1",
                         "Authorization": f"Bearer {PLANTED['the token']}"},
                json={"page": "p-1", "what": "page_failed", "step": "layout",
                      "browser": "b", "browser_version": "1", "software_3d": False,
                      "detail": TEXT[:1000]})
    # The printer connector's telemetry, every value in every field.
    clock.advance(8 * 86400)
    log.write_as("connector", "error", verified=True, connector="c1", level="error",
                 kind=PLANTED["the part name"], message=BACKGROUND_TEXT,
                 doing=BACKGROUND_TEXT,
                 **{**NEVER_AS_FIELDS, "where": PLANTED["the part name"]},
                 trace=" > ".join(["PLANTED-PART-7f3a:run:12",
                                   "penguin_delivery_connector.sync:Bracket7f3a:3"]))
    return json.dumps([sent, lines])


def _leaks(text):
    """The kinds planted that are in `text` where they may not be: every kind anywhere but
    the part name, which may be in free text only, never as a never field's value."""
    found = {name for name, value in PLANTED.items()
             if name != "the part name" and value in text}
    payloads = json.loads(text)
    if _never_field_holds(payloads, PLANTED["the part name"]):
        found.add("the part name as a field")
    if PLANTED["the file contents"] in text:
        found.add("the file contents")
    return found


def _never_field_holds(value, planted):
    if isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in sentry.NEVER_FIELDS and planted in json.dumps(item):
                return True
            if _never_field_holds(item, planted):
                return True
    if isinstance(value, list):
        return any(_never_field_holds(item, planted) for item in value)
    return False


def test_nothing_planted_reaches_any_payload_on_any_path(tmp_path, clock, sentry_sent,
                                                         sentry_lines):
    text = _sent_everywhere(tmp_path, clock, sentry_sent, sentry_lines)
    assert len(sentry_sent) > 40 and len(sentry_lines) > 20
    assert _leaks(text) == set()
    assert "QZXW" in text                                 # the serial number's last four


def test_with_the_replacement_turned_off_it_names_each_secret_the_serial_and_both_addresses(
        tmp_path, clock, sentry_sent, sentry_lines):
    found = _leaks(_sent_everywhere(tmp_path, clock, sentry_sent, sentry_lines,
                                    replacing=False))
    for kind in ("the cookie key", "the R2 key id", "the R2 secret", "the Onshape app's secret",
                 "the DSN's key", "the serial number", "the IPv4 address",
                 "the IPv6 address", "the access code", "the token", "the cookie"):
        assert kind in found, kind


def test_with_the_never_fields_kept_it_names_the_part_name_as_a_field_and_the_file_contents(
        tmp_path, clock, sentry_sent, sentry_lines):
    found = _leaks(_sent_everywhere(tmp_path, clock, sentry_sent, sentry_lines,
                                    dropping=False))
    assert {"the part name as a field", "the file contents"} <= found
