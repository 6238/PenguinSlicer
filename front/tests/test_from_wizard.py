"""Requests from other sites (README-details.md, "Requests from other sites";
contracts/wizard-front-server.md, "The wizard's mark and the origin"): hosted, every changing
request needs the wizard's mark and the front server's own origin; no answer lets another
site read it; only Onshape may frame a page."""

import re

import pytest

import relay_fake
from front_helpers import Lines, front, sign_in
from test_rules import offered

HOSTED = "https://penguinslicer.popcornpenguins.com"
MARK = {"X-PenguinSlicer-Wizard": "1"}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return front(tmp_path, clock, log, PENGUIN_BASE_URL=HOSTED, relay_package=relay_fake)


def changing(app):
    """Every changing request the application offers to a page, enumerated from it. The signature of a
    connector version comes from the owner's script (test_connector_signing.py)."""
    return sorted((method, re.sub(r"<[^>]+>", "x1", rule)) for method, rule in offered(app)
                  if method not in ("GET", "HEAD") and rule != "/connector/waiting")


def test_the_changing_requests_are_the_contracts(app):
    assert {path for _method, path in changing(app)} >= {
        "/api/parts", "/api/slices", "/api/configuration", "/api/signout",
        "/api/reports/failure", "/api/reports/drawing", "/api/printer/pairing",
        "/api/printer/deliveries", "/api/printer/deliveries/x1/cancel",
        "/api/printer/deliveries/x1/stop-following", "/api/printer/print-stop",
        "/api/printer/warning-answer"}


@pytest.mark.parametrize("headers, why", [
    ({"Origin": HOSTED}, "no wizard's mark"),
    ({**MARK, "Origin": "https://evil.example"}, "an Origin other than"),
    ({**MARK, "Origin": "null"}, "an Origin other than"),
    ({**MARK, "Origin": HOSTED + ":443"}, "an Origin other than"),
    ({**MARK, "Sec-Fetch-Site": "cross-site"}, "no Origin"),
    ({**MARK, "Sec-Fetch-Site": "same-site"}, "no Origin"),
    (MARK, "no Origin"),
    ({"X-PenguinSlicer-Wizard": "true", "Origin": HOSTED}, "no wizard's mark"),
])
def test_each_changing_request_refuses_one_not_from_the_wizard(app, log, headers, why):
    client = app.test_client()
    sign_in(client)
    for method, path in changing(app):
        answer = client.open(path, method=method, json={}, headers={
            **headers, "X-PenguinSlicer-Group": "dev-group"})
        assert answer.status_code == 403, (method, path)
        report = answer.get_json()
        assert report["code"] == "front.not_from_wizard"
        assert report["message"] == "Something went wrong inside PenguinSlicer."
        refusal = log.events("refused")[-1]
        assert refusal["reason"] == "not_from_wizard" and why in refusal["why"]
        assert refusal["path"] == path and refusal["method"] == method
    assert len(log.events("refused")) == len(changing(app))


@pytest.mark.parametrize("headers", [{**MARK, "Origin": HOSTED},
                                     {**MARK, "Sec-Fetch-Site": "same-origin"}])
def test_a_changing_request_from_the_wizard_passes_the_check(app, headers):
    client = app.test_client()
    sign_in(client)
    for method, path in changing(app):
        answer = client.open(path, method=method, json={}, headers={
            **headers, "X-PenguinSlicer-Group": "dev-group"})
        assert answer.status_code != 403 or \
            answer.get_json()["code"] != "front.not_from_wizard", (method, path)


def test_the_check_comes_before_the_sign_in(app):
    answer = app.test_client().post("/api/parts", headers={"Origin": "https://evil.example"})
    assert answer.status_code == 403 and answer.get_json()["code"] == "front.not_from_wizard"


def test_a_request_not_offered_is_not_offered_whatever_its_mark(app):
    answer = app.test_client().post("/api/nothing")
    assert answer.status_code == 404


def test_on_one_machine_neither_the_mark_nor_the_origin_is_checked(tmp_path, clock, log):
    client = front(tmp_path, clock, log).test_client()
    sign_in(client)
    answer = client.post("/api/signout", headers={"Origin": "https://evil.example"})
    assert answer.status_code == 200
    assert log.events("refused") == []


def test_no_answer_lets_another_site_read_it_a_preflight_included(app):
    client = app.test_client()
    sign_in(client)
    asked = {"Origin": "https://evil.example", "Access-Control-Request-Method": "POST",
             "Access-Control-Request-Headers": "x-penguinslicer-wizard"}
    for method, rule in offered(app) | {("OPTIONS", rule) for _m, rule in offered(app)}:
        path = re.sub(r"<[^>]+>", "x1", rule)
        answer = client.open(path, method=method, headers=asked)
        assert not any(name.lower().startswith("access-control-")
                       for name in answer.headers.keys()), (method, path)


def test_hosted_only_onshape_may_frame_a_page(app):
    client = app.test_client()
    sign_in(client)
    for path in ("/app", "/signed-out"):
        policy = client.get(path).headers["Content-Security-Policy"]
        assert policy.endswith(
            "; frame-ancestors https://onshape.com https://*.onshape.com"), path
