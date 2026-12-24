"""The page in Onshape's panel, phase 4: the wizard's real build in Chromium, embedded in the
fake Onshape's page (`onshape/fake/`, served on a port of its own: another origin, the same
site), over the real front server signing in and calling Onshape's interface through the
joined suite's stand-in for Onshape (joined/onshape.py, answering from the files of
`contracts/examples/onshape-interface/`).

What only this shows, and no fast test can: the three real parts agree across two origins and
a second window. The Onshape integration's and the wizard's fast tests run the page against a
fake front server, and the front server's run its routes against a test client; here the real
front server's Connect page runs the real small script built from `onshape/src/open/`, a real
second window makes the trip through the real front server and its last page tells a real
opener, the page loads again as the wizard in the frame with the cookie the window set, a real
message crosses from the fake Onshape's page into the frame and back, the page's request for
the pick meets the real front server's reading of it, the front server's calls meet the
stand-in's answers, and the bytes come back as a part on the Parts step with its name and
units. The same click again raises that part's quantity from the click's memory, kept beside
the part the real front server sent, and no second request reaches the real front server,
which keeps the page's line of it. Then the front server's own log folder holds the panel's
story, as the story command
prints it, with no token, code, cookie or secret in any line. Every wait is for an event; the
page's lines are sent every 50 ms (`PENGUIN_PANEL_LINES_S`) rather than every 2 s.
"""

import functools
import secrets
import socket
import subprocess
import threading
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import Error as PlaywrightError

from joined.browser import NO_LIMIT, WIZARD_DIST, main_module
from joined.onshape import COMPANY, USER, OnshapeStandIn
from joined.paths import FRONT_PYTHON, ROOT
from joined.servers import FrontServer

FAKE_PAGE = ROOT / "onshape" / "fake"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):     # quiet: a passing run prints little
        pass


@pytest.fixture
def fake_onshape_page():
    """The fake Onshape's page, static files on a port the system chooses."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0),
                                functools.partial(Quiet, directory=str(FAKE_PAGE)))
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


@pytest.fixture
def onshape():
    standin = OnshapeStandIn("joined-client-id", "joined-client-secret-" + secrets.token_hex(4))
    standin.start()
    try:
        yield standin
    finally:
        standin.stop()


@pytest.fixture
def panel_front(tmp_path, shared_slice_service, onshape, fake_onshape_page):
    """The front server serving the wizard's build, the development identity off, signing in
    and calling Onshape through the stand-in, framed by the fake Onshape's page's origin. Its
    public address must be known before it starts, since the callback names it."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    front = FrontServer(tmp_path / "front", shared_slice_service.url, wizard_dist=WIZARD_DIST,
                        env={"PENGUIN_DEV_IDENTITY": "", **onshape.settings(),
                             "PENGUIN_BASE_URL": f"http://127.0.0.1:{port}",
                             "PENGUIN_ONSHAPE_EXTRA_ORIGIN": fake_onshape_page,
                             "PENGUIN_PANEL_LINES_S": "0.05"})
    front.port = port
    try:
        yield front.start()
    finally:
        front.close()


def _of(lines, event, **fields):
    return [line for line in lines if line.get("event") == event
            and all(line.get(k) == v for k, v in fields.items())]


def test_connect_a_click_in_onshape_and_the_part_on_the_parts_step_with_the_panels_story(
        browser, panel_front, onshape, fake_onshape_page):
    context = browser.new_context()
    try:
        page = context.new_page()
        page.set_default_timeout(NO_LIMIT)
        page.set_viewport_size({"width": 1000, "height": 760})
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        query = {"panel": panel_front.url + "/?in=onshape", "kind": "partstudio",
                 "user": USER["id"], "company": COMPANY["id"]}
        page.goto(f"{fake_onshape_page}/index.html?{urllib.parse.urlencode(query)}")
        frame = page.frame_locator("#panel")

        # No cookie: the front server's Connect page, its script the Onshape integration's.
        frame.locator("body[data-penguinslicer-page=connect] #connect").wait_for()
        with page.expect_popup() as popup:
            frame.locator("#connect").click()
        # (a window already closed is not waited for: Playwright's wait for a close already past
        # never ends, and the small window may close before the wait begins on a busy machine)
        if not popup.value.is_closed():
            popup.value.wait_for_event("close")

        # Signed in, the Connect page loads its own address again: now the wizard, which says
        # hello to Onshape's page and asks it for one solid body.
        frame.locator('html[data-opened="true"]').wait_for(state="attached")
        page.wait_for_function("[...document.querySelectorAll('#fake-heard li')]"
                               ".some((li) => li.textContent.includes('requestSelection'))")
        assert frame.locator("#select-status").inner_text() == "Click a part in Onshape."

        # A click on a part in the fake Onshape's page becomes a part on the Parts step.
        page.click('button[data-fake-pick="part"]')
        # The running wizard is bound on the frame's window first: a condition must be a plain
        # function, since the promise an async one gives is always true.
        panel = page.frame(name="panel")
        panel.evaluate("async (url) => { window.__joinedWizard = (await import(url)).wizard; }",
                       main_module())
        try:
            panel.wait_for_function(
                "() => { const rows = window.__joinedWizard.parts.rows(); "
                "return rows.length === 1 && !rows[0].arriving && rows[0].drawn; }",
                timeout=NO_LIMIT, polling=50)
        except PlaywrightError as exc:
            state = panel.evaluate("() => JSON.stringify({rows: window.__joinedWizard.parts.rows(), "
                                   "notices: [...document.querySelectorAll('#notices .notice')]"
                                   ".map((n) => n.innerText)})")
            said = [line for line in panel_front.running.events()
                    if line.get("event") in ("pick", "error", "panel_pick_ended")]
            raise AssertionError(f"the click never became a part: {exc.message.splitlines()[0]}"
                                 f"\nthe page: {state}\nthe front server: {said}"
                                 f"\nproblems: {problems}") from None
        row = panel.evaluate("() => { const [r] = window.__joinedWizard.parts.rows(); "
                             "return {name: r.name, units: r.units, source: r.source, "
                             "quantity: r.quantity}; }")
        assert row == {"name": "Shooter Hood Rib", "units": "mm", "source": "onshape",
                       "quantity": 1}
        assert frame.locator("#parts-list .name").inner_text() == "Shooter Hood Rib"
        assert page.locator("#fake-refusals li").count() == 0, \
            page.locator("#fake-refusals").inner_text()
        # The page's line of the pick's end reaches the front server, which prints it as well.
        panel_front.running.wait_for_event("panel_pick_ended", outcome="part")

        # The same click again, once the page has asked Onshape's page for the next one: the
        # wizard's memory of the click (kept beside the real part the real front server sent)
        # raises the quantity, and no request reaches the front server; its log folder shows
        # one pick (read below).
        page.wait_for_function("[...document.querySelectorAll('#fake-heard li')]"
                               ".filter((li) => li.textContent.includes('requestSelection'))"
                               ".length >= 2")
        page.click('button[data-fake-pick="part"]')
        panel.wait_for_function("() => window.__joinedWizard.parts.rows()[0].quantity === 2",
                                timeout=NO_LIMIT, polling=50)
        panel_front.running.wait_for_event("panel_pick_repeat")
        cookies = [c["value"] for c in context.cookies()]
        assert problems == []
    finally:
        context.close()

    # The calls the pick made, as the stand-in received them: the element's kind, its parts,
    # the units, the export and the download its redirect pointed to.
    pick_calls = [p for p in onshape.calls() if "/users/" not in p and "/companies" not in p]
    assert len(pick_calls) == 5, pick_calls
    assert pick_calls[0].endswith("/elements") and pick_calls[1].startswith("/api/v13/parts/d/")
    assert pick_calls[2].endswith("/unitinfo") and pick_calls[3].endswith("/partid/JHD/stl")
    assert "/externaldata/" in pick_calls[4]

    # The panel's story in the front server's log folder, read after its stop.
    panel_front.stop()
    lines = panel_front.gathered()
    [connect_load] = _of(lines, "panel_page", answer="connect")
    [wizard_load] = _of(lines, "panel_page", answer="wizard")
    connect_id, wizard_id = connect_load["page_id"], wizard_load["page_id"]
    assert wizard_load["after"] == connect_id and wizard_load["cookie"] == "read"
    assert _of(lines, "panel_opened", page_id=connect_id)[0]["home"] == "connect"
    states = [line["state"] for line in _of(lines, "panel_signin_window", page_id=connect_id)]
    assert states[:3] == ["pressed", "opened", "message"], states
    assert _of(lines, "sign_in_trip", page_id=connect_id, window=True)
    assert _of(lines, "sign_in", page_id=connect_id)

    mine = [line for line in lines if line.get("page_id") == wizard_id]
    events = {line["event"] for line in mine}
    for event in ("panel_opened", "panel_message_sent", "panel_message_heard",
                  "panel_group_chosen", "panel_pick_heard", "panel_pick_sent",
                  "panel_pick_ended", "pick", "onshape_call", "onshape_answer"):
        assert event in events, (event, sorted(events))
    [opened] = _of(mine, "panel_opened")
    assert (opened["home"], opened["framed"], opened["target"], opened["target_origin"]) == (
        "wizard", True, "ancestor", fake_onshape_page)
    assert _of(mine, "panel_group_chosen")[0]["how"] == "company"
    [pick] = _of(mine, "pick")
    assert (pick["outcome"], pick["part"]["name"], pick["units"], pick["read"]["part_id_from"]) \
        == ("part", "Shooter Hood Rib", "mm", "selectionId")   # the click's shape seen Sun 2026-12-06
    assert pick["calls"] == 5 and pick["group"] == COMPANY["id"]
    assert [line["step"] for line in _of(mine, "onshape_call")] == [
        "kind", "parts", "units", "export", "download"]
    assert _of(mine, "panel_pick_ended")[0]["outcome"] == "part"
    # The repeat click: kept by the front server as the page wrote it, and no second request
    # of a pick (the front server writes one `pick` line for each, held above as one).
    assert [line["pick_number"] for line in _of(mine, "panel_pick_repeat")] == [2]
    assert len(_of(mine, "panel_pick_sent")) == 1
    assert all(line["accepted"] for line in _of(mine, "panel_message_heard")), \
        "every message heard came from the fake Onshape's page"

    # No token, code of a trip, cookie or secret in any line of the log folder.
    texts = [path.read_text() for path in panel_front.log_dir.rglob("*") if path.is_file()]
    for secret in [*onshape.secrets_given, *cookies, panel_front.cookie_key,
                   panel_front.relay_key]:
        assert not any(secret in text for text in texts), "a secret is in the log folder"

    # The story command reads the same folder: one heading for each page, the
    # wizard's naming the Connect page's, and the calls counted.
    story = subprocess.run(
        [FRONT_PYTHON, "-m", "penguin_front", "log", "--folder", str(panel_front.log_dir),
         "--report", "panel", "--since", "1h"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    # (the pages' order is by the lines' `time`, held by front/tests/test_log_reading.py: here the
    # machine's clock may step back between the two)
    headings = {text.split()[1].rstrip(":"): text for text in story.splitlines()
                if text.startswith("page ")}
    assert set(headings) == {connect_id, wizard_id}, story
    assert "4 calls to Onshape and 1 download" in headings[wizard_id], story
    assert f"loaded after the Connect page {connect_id}" in headings[wizard_id], story
