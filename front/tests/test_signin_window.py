"""The small window's trip: `window` and `page` on `/signin`, kept in the trip's cookie, and
the small window's last page in place of every ending (contracts/onshape-front-server.md,
"The small window's last page"; contracts/wizard-front-server.md, `GET /signin`,
`GET /signin/callback`)."""

import json
import re

import pytest

from front_fakes import loopback_client
from front_helpers import RELAY_KEY, Lines, front
from onshape_standin import OnshapeStandIn, query_of
from panel_helpers import PAGE_ID, panel_app

WINDOW = f"/signin?window=1&page={PAGE_ID}&return=/"
SIGNED_IN = ('<body data-penguinslicer-page="window-end" data-outcome="signed_in">\n'
             "<header><h1>PenguinSlicer</h1></header>\n"
             "<main><p>You are signed in to PenguinSlicer. This window closes by itself.</p>"
             "</main>\n"
             '<script type="module" src="/open/window-end.js"></script>\n'
             "</body></html>\n")


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


def through_onshape(client, onshape, start=WINDOW):
    answer = client.get(start)
    assert answer.status_code == 302
    with loopback_client(onshape.url) as http:
        back = http.get(answer.headers["Location"][len(onshape.url):])
    return client.get("/signin/callback", query_string=query_of(back.headers["Location"]))


def report_in(page):
    found = re.search(r'<script type="application/json" id="window-end-report">(.*?)</script>',
                      page.get_data(as_text=True), re.S)
    return None if found is None else found.group(1)


def assert_window_end(answer, outcome):
    text = answer.get_data(as_text=True)
    assert text.startswith('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                           "<title>PenguinSlicer</title>\n"
                           '<link rel="stylesheet" href="/open/open.css"></head>\n')
    assert f'data-penguinslicer-page="window-end" data-outcome="{outcome}"' in text
    assert answer.headers["Content-Security-Policy"].startswith("default-src 'self'")
    assert '<script type="module" src="/open/window-end.js"></script>' in text


def test_with_the_development_identity_the_window_ends_signed_in_at_once(tmp_path, clock, log):
    client = front(tmp_path, clock, log).test_client()
    answer = client.get(WINDOW)
    assert answer.status_code == 200
    assert_window_end(answer, "signed_in")
    assert answer.get_data(as_text=True).endswith(SIGNED_IN)
    assert report_in(answer) is None
    assert any(v.startswith("penguinslicer=") for v in answer.headers.getlist("Set-Cookie"))
    [line] = log.events("sign_in")
    assert (line["window"], line["page_id"], line["dev_identity"]) == (True, PAGE_ID, True)
    assert client.get("/api/me").status_code == 200


def test_without_window_the_trip_is_as_before(tmp_path, clock, log):
    client = front(tmp_path, clock, log).test_client()
    assert client.get(f"/signin?page={PAGE_ID}").status_code == 302
    assert "window" not in log.events("sign_in")[0]


def test_a_trip_in_the_window_ends_in_its_last_page_signed_in(tmp_path, clock, log, onshape):
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = through_onshape(client, onshape)
    assert answer.status_code == 200
    assert answer.get_data(as_text=True).endswith(SIGNED_IN)
    [trip] = log.events("sign_in_trip")
    assert (trip["window"], trip["page_id"]) == (True, PAGE_ID)
    [signed] = log.events("sign_in")
    assert (signed["window"], signed["page_id"]) == (True, PAGE_ID)
    assert log.events("onshape_token")[0]["grant"] == "authorization_code"
    assert [line["step"] for line in log.events("onshape_call")] == ["who", "groups"]
    assert client.get("/api/me").status_code == 200


def test_a_page_not_of_a_page_ids_form_is_ignored(tmp_path, clock, log, onshape):
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    through_onshape(client, onshape, "/signin?window=1&page=not-a-page-id")
    assert "page_id" not in log.events("sign_in_trip")[0]
    assert "page_id" not in log.events("sign_in")[0] and log.events("sign_in")[0]["window"]


def test_a_refused_trip_in_the_window_ends_in_its_last_page_with_the_report(tmp_path, clock,
                                                                         log, onshape):
    onshape.refuse_approval = True
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = through_onshape(client, onshape)
    assert answer.status_code == 401
    assert_window_end(answer, "sign_in_failed")
    report = json.loads(report_in(answer))
    assert report["code"] == "front.sign_in_refused"
    text = answer.get_data(as_text=True)
    for sentence in ("PenguinSlicer could not sign you in with Onshape.",
                     "Your parts, layout and settings are kept in this browser."):
        assert f"<p>{sentence}</p>" in text
    [error] = log.events("error")
    assert (error["code"], error["window"], error["page_id"]) == (
        "front.sign_in_refused", True, PAGE_ID)


def test_the_report_in_the_page_cannot_end_its_element(tmp_path, clock, log, onshape):
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = client.get(WINDOW)
    state = query_of(answer.headers["Location"])["state"]
    page = client.get("/signin/callback", query_string={
        "state": state, "error": "</script><script>alert(1)</script>"})
    data = report_in(page)
    assert "<" not in data and "\\u003c/script>" in data
    assert json.loads(data)["detail"].startswith("Onshape answered the error '</script>")


def test_a_trip_whose_cookie_is_lost_ends_on_the_failed_sign_in_page(tmp_path, clock, log,
                                                                    onshape):
    # Without the trip's cookie the front server cannot know the trip was the window's.
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = client.get("/signin/callback", query_string={"state": "x", "code": "y"})
    assert answer.status_code == 401
    assert b"window-end" not in answer.get_data()
    assert log.events("error")[0]["window"] is False


def test_signing_in_not_set_up_ends_the_window_at_once(tmp_path, clock, log):
    client = front(tmp_path, clock, log, PENGUIN_DEV_IDENTITY=None,
                   PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                   PENGUIN_ONSHAPE_CLIENT_ID=None).test_client()
    answer = client.get(WINDOW)
    assert answer.status_code == 503
    assert_window_end(answer, "sign_in_failed")
    assert json.loads(report_in(answer))["code"] == "front.sign_in_unavailable"
    assert log.events("error")[0]["page_id"] == PAGE_ID


PRESS = ("<main><p>You are signed in to PenguinSlicer. Press Continue to go back to Onshape.</p>"
         '<p><button id="window-end-continue" type="button">Continue</button></p></main>')


def test_asked_for_a_press_the_signed_in_window_has_continue(tmp_path, clock, log, onshape):
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = through_onshape(client, onshape, WINDOW + "&press=1")
    assert_window_end(answer, "signed_in")
    assert PRESS in answer.get_data(as_text=True)
    signed_at_once = front(tmp_path / "dev", clock, log).test_client().get(WINDOW + "&press=1")
    assert PRESS in signed_at_once.get_data(as_text=True)


def test_asked_for_a_press_a_refused_trip_ends_as_any_other(tmp_path, clock, log, onshape):
    onshape.refuse_approval = True
    client = panel_app(tmp_path, clock, log, onshape).test_client()
    answer = through_onshape(client, onshape, WINDOW + "&press=1")
    assert_window_end(answer, "sign_in_failed")
    assert b"window-end-continue" not in answer.get_data()
