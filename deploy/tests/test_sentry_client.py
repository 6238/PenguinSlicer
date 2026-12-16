"""The shared Sentry module (penguin_deploy/sentry.py): the client's reading of answers, the DSN,
the project's key, the replacement."""

import io
import json
import socket
import urllib.error

import pytest

from fakes import DSN_KEY, PROJECT_DSN, FakeSentry, filled_settings
from penguin_deploy import config, sentry, sentry_send

SETTINGS = filled_settings()


class Answer:
    def __init__(self, raw, kind="application/json", status=200):
        self.status, self.headers, self._raw = status, {"content-type": kind}, raw

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_every_call_names_itself_carries_the_token_and_has_a_timeout():
    seen = []

    def opener(request, timeout):
        seen.append((request, timeout))
        return Answer(b'{"ok": true}')

    api = sentry.SentryApi("https://sentry.example.test/", "made-up-token", opener=opener)
    assert api.call("GET", "organizations/x/", query={"a": ["1", "2"]}) == (200, {"ok": True})
    request, timeout = seen[0]
    assert request.full_url == "https://sentry.example.test/api/0/organizations/x/?a=1&a=2"
    assert request.get_header("Authorization") == "Bearer made-up-token"
    assert request.get_header("User-agent") == "penguinslicer-deploy/1" and timeout == 30


@pytest.mark.parametrize("answer, expected", [
    (Answer(b"not json", "application/json"), (200, "not json")),
    (Answer(b"<html>", "text/html"), (200, "<html>")),
    (Answer(b"", "application/json"), (200, ""))])
def test_an_answer_that_is_not_json_is_its_text(answer, expected):
    api = sentry.SentryApi("https://s.example.test", "t", opener=lambda r, timeout: answer)
    assert api.call("GET", "x/") == expected


@pytest.mark.parametrize("error, words", [
    (urllib.error.URLError("refused"), "URLError: refused"),
    (socket.timeout("timed out"), "timed out")])
def test_nothing_answering_is_none_and_the_reason(error, words):
    def opener(request, timeout):
        raise error

    status, reason = sentry.SentryApi("https://s.example.test", "t", opener=opener).call("GET",
                                                                                         "x/")
    assert status is None and words in reason


def test_a_refusal_is_said_by_its_detail_or_its_fields():
    assert sentry.detail(403, {"detail": "no"}) == "403: no"
    assert sentry.detail(400, {"slug": ["taken"]}) == "400: slug: ['taken']"
    assert sentry.detail(None, "") == "nothing answered: no reason given"


def test_a_dsn_is_read_from_its_form_only():
    dsn = sentry.parse_dsn(PROJECT_DSN)
    assert (dsn.key, dsn.project) == (DSN_KEY, "103")
    assert dsn.envelope_url == "https://o1.ingest.example.test/api/103/envelope/"
    for text in ("", None, "https://short@x/1", f"ftp://{DSN_KEY}@x/1", f"https://{DSN_KEY}@x/a"):
        assert sentry.parse_dsn(text) is None


def test_the_dsn_read_is_the_newest_active_keys_or_a_plain_refusal():
    fake = FakeSentry(project=True)
    api = sentry.SentryApi(fake.host, "t", opener=fake)
    assert sentry.read_dsn(api, SETTINGS.sentry) == PROJECT_DSN
    fake.keys["penguinslicer"][0]["isActive"] = False
    with pytest.raises(sentry.SentryRefused, match="no active client key"):
        sentry.read_dsn(api, SETTINGS.sentry)
    fake.refuse[("GET", "projects/made-up-org/penguinslicer/keys/")] = 403
    with pytest.raises(sentry.SentryRefused, match="keys answered 403"):
        sentry.read_dsn(api, SETTINGS.sentry)
    fake.refuse[("GET", "projects/made-up-org/penguinslicer/")] = 500
    with pytest.raises(sentry.SentryRefused, match="answered 500"):
        sentry.read_dsn(api, SETTINGS.sentry)
    with pytest.raises(sentry.SentryRefused, match="does not exist"):
        sentry.read_dsn(sentry.SentryApi(fake.host, "t", opener=FakeSentry()), SETTINGS.sentry)


def test_the_replacement_takes_long_values_dsn_keys_and_address_shapes_only():
    redactor = sentry.Redactor(["short", "PLANTEDTOKEN7f3a", None, PROJECT_DSN])
    text = redactor.text(f"short PLANTEDTOKEN7f3a {DSN_KEY} 192.0.2.77 2001:db8::77 "
                         "999.1.1.1 12:30:45 version 2.4.2")
    assert text == ("short [removed] [removed] [address] [address] 999.1.1.1 12:30:45 "
                    "version 2.4.2")
    assert redactor.replaced == 4
    assert redactor.walk({"k PLANTEDTOKEN7f3a": [1, "192.0.2.77", None]}) == {
        "k [removed]": [1, "[address]", None]}


ADDRESS_CASES = json.loads((config.REPOSITORY / "contracts" / "examples" /
                           "sentry-addresses.json").read_text())["cases"]


@pytest.mark.parametrize("case", ADDRESS_CASES, ids=lambda case: case["text"])
def test_the_address_replacement_is_the_shared_tables(case):
    """The shared table of contracts/examples/sentry-addresses.json, which the front server's
    and the slice service's suites read too."""
    redactor = sentry.Redactor()
    assert redactor.text(case["text"]) == case["sent"]
    assert redactor.replaced == case["replaced"]


def test_a_send_that_failed_is_named_by_its_reason():
    assert sentry_send._reason(urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO())) == \
        "HTTP 429"
    assert sentry_send._reason(TimeoutError()) == "timeout"
    assert sentry_send._reason(ValueError("x")) == "ValueError"
