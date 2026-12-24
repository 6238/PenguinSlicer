"""The panel in a browser that keeps other sites' cookies from a page embedded in another site, as
Safari, Firefox and Brave do (contracts/onshape-front-server.md, "A browser that keeps the sign-in
from the panel"): Chromium with the setting that blocks them, against the fake front server. Each
test shows what the Node tests (onshape/tests/onshape-open-pages.test.js) cannot: a real browser
withholding a real cookie, its real Storage Access API refusing or granting, and the access carried
over the page's own reload to the wizard's page, its modules and its requests."""
import json

import pytest
from playwright.sync_api import Error

from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.conftest import DIST, NO_LIMIT
from tests_browser.test_onshape_panel import Panel, fake_onshape, until_closed  # noqa: F401

MESSAGE = "#connect-message:not([hidden])"


@pytest.fixture
def blocking(browser, tmp_path):
    """A page of a Chromium whose user blocks other sites' cookies: a setting of the profile."""
    (tmp_path / "Default").mkdir()
    (tmp_path / "Default" / "Preferences").write_text(json.dumps({"profile": {"cookie_controls_mode": 1}}))
    context = browser.browser_type.launch_persistent_context(tmp_path, channel="chromium", headless=True, timeout=NO_LIMIT)
    context.set_default_timeout(NO_LIMIT)
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture
def server(fake_onshape):  # noqa: F811
    with FakeFrontServer(DIST, extra_origin=fake_onshape, panel_lines_s="0.05") as server:
        # another site than the fake Onshape's (127.0.0.1), where a browser takes a Secure cookie
        server.url = server.url.replace("127.0.0.1", "localhost")
        server.same_site = "SameSite=None; Secure"
        server.new_cookie_key()
        yield server


def connect_by_the_window(p):
    page, frame = p.page, p.page.frame_locator("#panel")
    p.wait_line("storage_access", when="start", outcome="refused")     # the page has asked the browser
    with page.expect_popup() as popup:
        frame.locator("#connect").click()
    p.wait_line("signin_window", state="message", outcome="signed_in")  # the window's script has run
    try:
        popup.value.locator("#window-end-continue").click()
    except Error as closed:
        # the press closes the window, at times before Playwright has heard that the press was made
        if "has been closed" not in closed.message:
            raise
    until_closed(popup.value)
    frame.locator(MESSAGE).wait_for()
    assert frame.locator(MESSAGE).inner_text() == "Your browser keeps this panel signed out."
    return frame


def test_refused_the_panel_says_so_and_its_tab_opens_the_wizard(blocking, server, fake_onshape):  # noqa: F811
    p = Panel(blocking, server, fake_onshape, signed_in=False)
    frame = connect_by_the_window(p)
    frame.locator("#connect").click()
    frame.locator(MESSAGE, has_text="does not let PenguinSlicer sign in inside Onshape").wait_for()
    p.wait_line("storage_access", when="press", outcome="refused")
    with blocking.expect_popup() as tab:
        frame.locator("#connect-tab").click()
    tab.value.wait_for_selector('html[data-opened="true"]', state="attached")


def test_granted_the_panel_opens_the_wizard_and_a_later_panel_needs_no_press(blocking, server, fake_onshape):  # noqa: F811
    p = Panel(blocking, server, fake_onshape, signed_in=False)
    frame = connect_by_the_window(p)
    # the user's answer to the browser's question
    blocking.context.new_cdp_session(blocking).send("Browser.setPermission", {
        "permission": {"name": "storage-access"}, "setting": "granted",
        "origin": fake_onshape, "embeddedOrigin": server.url.rstrip("/")})
    frame.locator("#connect").click()
    p.wait_opened()
    p.wait_line("storage_access", when="press", outcome="signed_in")
    blocking.reload()
    p.wait_opened()
    p.wait_line("storage_access", when="start", outcome="signed_in")
    assert p.problems == []
