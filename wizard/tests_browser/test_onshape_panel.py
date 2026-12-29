"""The page inside the fake Onshape's page, in Chromium (wizard/README-details.md, "Inside Onshape's
panel"; contracts/onshape-front-server.md), against the fake front server, phase 4. Each test shows
what the Node tests (tests/panel-*.test.js, onshape/tests/) cannot: the real page in a real frame
of another origin, messages crossing the two origins both ways, a real small window opened by a
real click and telling a real opener, the Connect page's own script on its markup, the page's
lines reaching the front server, and the Parts step drawn in Onshape's panel. They run on the real
clock, every wait for an event; the fake front server's lines come every 50 ms.
"""
import functools
import json
import threading
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from slow_and_stuck import waiting_for
from tests_browser.conftest import DIST, NO_LONG_TIMERS, main_module, until_true
from tests_browser.fake_front_server import FakeFrontServer, error_report, example

FAKE = Path(__file__).resolve().parents[2] / "onshape" / "fake"
USER = "5f0c2a9e1b7d4c3a8e6f1234"
COMPANY = "61a9c0d2e4b7f80012345678"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture
def fake_onshape():
    """The fake Onshape's page, served as static files on a port of its own: another origin than
    the front server's, on the same loopback host."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(FAKE)))
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


@pytest.fixture
def panel_server(fake_onshape):
    with FakeFrontServer(DIST, extra_origin=fake_onshape, panel_lines_s="0.05") as server:
        yield server


class Panel:
    """The fake Onshape's page with the page in its right panel."""

    def __init__(self, page, server, origin, kind="partstudio", user=USER, company=COMPANY, signed_in=True):
        self.page = page
        self.server = server
        self.problems = []
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        page.add_init_script(NO_LONG_TIMERS)
        page.set_viewport_size({"width": 1000, "height": 760})
        query = {"panel": server.url + "?in=onshape", "kind": kind}
        if user:
            query["user"] = user
        if company:
            query["company"] = company
        page.goto(f"{origin}/index.html?{urllib.parse.urlencode(query)}")
        self.main = main_module()
        if signed_in:
            self.wait_opened()

    @property
    def frame(self):
        return self.page.frame(name="panel")

    def wait_opened(self):
        self.page.frame_locator("#panel").locator('html[data-opened="true"]').wait_for(state="attached")

    def run(self, body, arg=None):
        return self.frame.evaluate(
            f"async ([url, arg]) => {{ const {{ wizard }} = await import(url); return (async (wizard, arg) => {{ {body} }})(wizard, arg); }}",
            [self.main, arg])

    def until(self, condition, arg=None):
        until_true(self.frame, self.main, condition, arg)

    def heard(self):
        """The messages the fake Onshape's page heard, in order."""
        return [json.loads(t) for t in self.page.locator("#fake-heard li").all_inner_texts()]

    def wait_heard(self, count):
        self.page.wait_for_function(f"document.querySelectorAll('#fake-heard li').length >= {count}")

    def lines(self):
        with self.server.lock:
            return [line for _headers, batch in self.server.lines for line in batch["lines"]]

    def wait_line(self, kind, **fields):
        """Waits until the front server has a line of `kind` with `fields`: each batch arriving is
        an event the fake tells (its `lines_arrived`)."""
        def found():
            return [line for _h, batch in self.server.lines for line in batch["lines"]
                    if line["kind"] == kind and all(line.get(k) == v for k, v in fields.items())]
        with waiting_for(f"a line {kind} {fields}"), self.server.lines_arrived:
            return self.server.lines_arrived.wait_for(found)


def test_the_page_says_hello_asks_for_one_solid_body_and_a_click_becomes_a_part(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    p.wait_heard(2)
    init, ask = p.heard()[:2]
    assert init == {"messageName": "applicationInit", "documentId": "5f0c2a9e1b7d4c3a8e6f0001",
                    "workspaceId": "5f0c2a9e1b7d4c3a8e6f0002", "elementId": "5f0c2a9e1b7d4c3a8e6f0003"}
    assert ask["messageName"] == "requestSelection" and ask["entityTypeSpecifier"] == ["BODY"]
    frame = page.frame_locator("#panel")
    assert frame.locator("#select-status").inner_text() == "Click a part in Onshape."
    assert not frame.locator("#parts-upload").is_visible()
    page.click('button[data-fake-pick="part"]')
    p.until("return wizard.parts.rows().length === 1 && !wizard.parts.rows()[0].arriving;")
    assert frame.locator("#parts-list .name").inner_text() == "Shooter Hood Rib"
    [(_, _, headers)] = [r for r in panel_server.request_headers if r[0] == "POST" and r[1] == "/api/onshape/parts"]
    assert headers["x-penguinslicer-in"] == "onshape"
    assert headers["x-penguinslicer-page-id"] == panel_server.page_ids[-1]
    assert headers["x-penguinslicer-onshape-user"] == USER
    [(_, _, body)] = [b for b in panel_server.bodies if b[1] == "/api/onshape/parts"]
    sent = json.loads(body)
    assert sent["pick"] == example("onshape-front/selection-answer-part-studio.json")["selections"][0]
    assert sent["pick_number"] == 1 and sent["message_id"] == "penguinslicer-1"
    assert [b[1] for b in panel_server.bodies if b[1].startswith("/api/parts")] == ["/api/parts?units=in"]
    p.wait_line("pick_ended", outcome="part")
    kinds = [line["kind"] for line in p.lines()]
    for kind in ("opened", "message_sent", "message_heard", "group_chosen", "pick_heard", "pick_sent", "pick_ended"):
        assert kind in kinds, kind
    [opened] = [line for line in p.lines() if line["kind"] == "opened"]
    assert (opened["home"], opened["framed"], opened["target"], opened["target_origin"], opened["ancestor_origin"]) == (
        "wizard", True, "ancestor", fake_onshape, fake_onshape)
    assert all(h["x-penguinslicer-page-id"] == panel_server.page_ids[-1] for h, _ in panel_server.lines)
    assert page.locator("#fake-refusals li").count() == 0, page.locator("#fake-refusals").inner_text()
    assert p.problems == []


def picks_sent(server):
    return [b for b in server.bodies if b[1] == "/api/onshape/parts"]


def test_a_second_click_on_the_part_raises_its_quantity_and_flashes_its_row_with_no_request(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    p.wait_heard(2)
    page.click('button[data-fake-pick="part"]')
    p.until("return wizard.parts.rows().length === 1 && !wizard.parts.rows()[0].arriving;")
    p.wait_heard(3)
    page.click('button[data-fake-pick="part"]')
    p.until("return wizard.parts.rows()[0].quantity === 2;")
    assert page.frame_locator("#panel").locator("#parts-list .part-item.flash").count() == 1
    assert len(picks_sent(panel_server)) == 1
    p.wait_line("pick_repeat", pick_number=2)
    # the same part changed in Onshape: another microversion, a new click, exported
    p.wait_heard(4)
    page.click('button[data-fake-pick="part-changed"]')
    p.until("return wizard.parts.rows()[0].quantity === 3;")
    assert len(picks_sent(panel_server)) == 2


def test_leaving_the_parts_step_stops_the_request_and_its_two_answers_bring_no_pick(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    p.wait_heard(2)
    p.run("wizard.store.set({step: 'settings'}); return true;")
    p.wait_heard(3)
    assert p.heard()[2]["messageName"] == "stopRequest"
    [stopped] = p.wait_line("pick_heard", status="STOPPED")
    assert stopped["picks"] == 0
    assert [m["messageName"] for m in p.heard()] == ["applicationInit", "requestSelection", "stopRequest"]
    assert p.run("return wizard.parts.rows().length;") == 0


def until_closed(window):
    """Waits for the small window's close. A window whose last page closes it at once may be closed
    before the wait begins (on a busy machine), and Playwright's wait for a close already past never
    ends: so a window already closed is not waited for (unit 2J2)."""
    if not window.is_closed():
        window.wait_for_event("close")


def connect_place(page):
    """Where Connect and its sentences sit in the panel: the button's and the sentences' boxes and
    the step area's (the panel's body), in the frame's pixels."""
    return page.frame_locator("#panel").locator("#wizard").evaluate("""w => {
        const box = (e) => { const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height}; };
        return {button: box(w.querySelector('#in-place .msg button')), what: box(w.querySelector('#in-place .msg .what')),
                area: box(w.querySelector('#wiz-body')), scroll: w.scrollWidth - w.clientWidth};
    }""")


@pytest.mark.parametrize("width", [320, 680])
def test_the_sign_in_is_checked_at_opening_connect_shown_centred_and_no_click_asked_before(page, panel_server, fake_onshape, width):
    """The opening GET /api/me refused: Connect at once, centred in the step's area with its
    sentence above it, and Onshape's page asked for no click until the opening answers 200."""
    panel_server.withhold_cookie = True
    p = Panel(page, panel_server, fake_onshape, signed_in=False)
    page.evaluate(f"document.getElementById('panel').style.width = '{width}px'")
    frame = page.frame_locator("#panel")
    button = frame.locator("#in-place .msg button", has_text="Connect")
    button.wait_for()
    place = connect_place(page)
    area, at, what = place["area"], place["button"], place["what"]
    assert abs((at["x"] + at["w"] / 2) - (area["x"] + area["w"] / 2)) <= 1, place
    assert abs((at["y"] + at["h"] / 2) - (area["y"] + area["h"] / 2)) <= area["h"] / 4, place
    assert what["y"] + what["h"] <= at["y"], "the sentence is above the button"
    assert place["scroll"] == 0
    p.wait_heard(1)
    assert [m["messageName"] for m in p.heard()] == ["applicationInit"], "no click asked before the sign-in answers"
    panel_server.withhold_cookie = False
    with page.expect_popup() as popup:
        button.click()
    until_closed(popup.value)
    p.wait_opened()
    p.wait_heard(2)
    assert p.heard()[1]["messageName"] == "requestSelection"
    assert p.problems == []


def test_a_message_from_another_origin_is_heard_recorded_and_not_taken(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    p.wait_heard(2)
    page.click('button[data-fake-pick="other-origin"]')
    [line] = p.wait_line("message_heard", accepted=False)
    assert line["why_not"] == "not_parent"
    assert p.run("return wizard.parts.rows().length;") == 0
    assert not [b for b in panel_server.bodies if b[1] == "/api/onshape/parts"]


def test_a_refused_pick_takes_its_row_away_and_shows_the_refusal(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    report = example("onshape-front/pick-not-a-solid.json")
    panel_server.script("POST", "/api/onshape/parts", (422, report))
    p.wait_heard(2)
    page.click('button[data-fake-pick="part"]')
    frame = page.frame_locator("#panel")
    frame.locator("#notices .notice.error").wait_for()
    assert frame.locator("#notices .n-what").inner_text() == report["message"]
    assert p.run("return wizard.parts.rows().length;") == 0


def test_the_connect_page_makes_the_trip_in_a_real_small_window_and_opens_the_wizard(page, panel_server, fake_onshape):
    """No sign-in: the Connect page, its line sent without one; Connect opens the small window,
    whose last page tells this page and closes; the page loads again as the wizard."""
    panel_server.new_cookie_key()
    p = Panel(page, panel_server, fake_onshape, signed_in=False)
    frame = page.frame_locator("#panel")
    frame.locator("#connect").wait_for()
    # Connect centred under the header, as in place of a step
    middle = frame.locator("body").evaluate("""b => {
        const r = b.querySelector('#connect').getBoundingClientRect();
        return [r.x + r.width / 2 - document.documentElement.clientWidth / 2,
                (r.y + r.height / 2) - (b.querySelector('header').getBoundingClientRect().bottom + innerHeight) / 2];
    }""")
    assert abs(middle[0]) <= 1 and abs(middle[1]) <= 20, middle
    connect_id = panel_server.page_ids[-1]
    p.wait_line("opened", home="connect")
    with page.expect_popup() as popup:
        frame.locator("#connect").click()
    until_closed(popup.value)
    p.wait_opened()
    assert any(r.startswith(f"/signin?window=1&page={connect_id}&return=%2F") for r in panel_server.requests)
    wizard_load = [r for r in panel_server.requests if r.startswith("/?") and f"after={connect_id}" in r]
    assert wizard_load, panel_server.requests
    p.wait_line("signin_check", outcome="signed_in")
    states = [line["state"] for line in p.lines() if line["kind"] == "signin_window"]
    assert states[:3] == ["pressed", "opened", "message"]


def test_a_failed_trip_shows_its_sentences_on_the_connect_page(page, panel_server, fake_onshape):
    panel_server.new_cookie_key()
    report = error_report("front.sign_in_refused")
    panel_server.window_report = report
    Panel(page, panel_server, fake_onshape, signed_in=False)
    frame = page.frame_locator("#panel")
    frame.locator("#connect").wait_for()
    with page.expect_popup() as popup:
        frame.locator("#connect").click()
    until_closed(popup.value)
    frame.locator("#connect-message:not([hidden])").wait_for()
    assert frame.locator("#connect-message").inner_text() == report["message"]
    assert frame.locator("#connect-remedy").inner_text() == report["remedy"]


def test_a_blocked_window_says_so_on_the_connect_page(page, panel_server, fake_onshape):
    page.add_init_script("if (location.search.includes('in=onshape')) window.open = () => null;")
    panel_server.new_cookie_key()
    Panel(page, panel_server, fake_onshape, signed_in=False)
    frame = page.frame_locator("#panel")
    frame.locator("#connect").click()
    frame.locator("#connect-message:not([hidden])").wait_for()
    assert frame.locator("#connect-message").inner_text() == "Your browser blocked the sign-in window."


def test_an_open_page_refused_shows_connect_in_place_and_goes_on_after_the_trip(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    panel_server.new_cookie_key()
    p.run("wizard.api.get('/api/configuration'); return true;")
    frame = page.frame_locator("#panel")
    button = frame.locator("#in-place .msg button", has_text="Connect")
    button.wait_for()
    assert not frame.locator("#stepbar").is_visible()
    with page.expect_popup() as popup:
        button.click()
    until_closed(popup.value)
    frame.locator("#stepbar").wait_for()
    assert not frame.locator("#sign-out").is_visible(), "no Sign out inside Onshape's panel"
    assert not frame.locator("#site-bar").is_visible(), "no bar of the site's inside Onshape's panel"
    assert frame.locator("#wizard").evaluate("w => w.getBoundingClientRect().top") == 0


def test_a_page_opened_without_a_document_says_so_and_asks_onshape_for_nothing(page, front_server):
    page.goto(front_server.url + "?in=onshape")
    page.wait_for_selector('html[data-opened="true"]', state="attached")
    status = page.locator("#parts-onshape .msg")
    assert status.locator(".what").inner_text() == "PenguinSlicer was opened without a document."
    assert status.locator(".todo").inner_text() == "Close this panel and open it from a Part Studio or an Assembly in Onshape."
    assert not page.locator("#parts-upload").is_visible()


def test_the_panel_dragged_wider_and_a_fault_of_the_page_are_lines(page, panel_server, fake_onshape):
    p = Panel(page, panel_server, fake_onshape)
    page.evaluate("document.getElementById('panel').style.width = '600px'")
    p.wait_line("width", width_px=600)
    p.frame.evaluate("setTimeout(() => { throw new TypeError('planted for the test'); })")
    [fault] = p.wait_line("script_fault", where="browser_half")
    assert fault["detail"] == "TypeError: planted for the test"
