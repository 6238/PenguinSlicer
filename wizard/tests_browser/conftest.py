"""The browser tests drive Playwright's Chromium, headless, against the built page in
wizard/dist/ (`make -C wizard test-browser` builds it first) served by the fake front server.

Time in the page is Playwright's fake clock (`page.clock`), installed before the page loads, so
a test moves it (`page.clock.run_for(ms)`) and never waits a number of seconds. The page's one
random figure, the spread of the retry waits, is held at its middle, so the waits are exact.
The running wizard is reached as the page's own entry module exports it
(`(await import(<main.js>)).wizard`), never through a global."""
import datetime
import re
import time
import urllib.parse
from pathlib import Path

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from tests_browser.fake_front_server import FakeFrontServer

DIST = Path(__file__).resolve().parent.parent / "dist"
START = datetime.datetime(2026, 11, 28, 20, 0, tzinfo=datetime.timezone.utc)
#: The deadline on a wait for an event (each of Playwright's waits, and `Wizard.until`): a hang
#: guard, never a check of speed. A wait ends when its event comes, in well under a second on a
#: quiet machine; on a busy one the page and the fake front server are slower, and only a page
#: that never gets there should meet this. Under pytest-timeout's 120 s for one test.
HANG_GUARD_S = 60
#: The page's fetches whose answer has not begun to arrive, counted by a wrapper put round
#: `window.fetch` before the page loads (a stream counts until its first bytes): what Wizard waits
#: to be none before it moves the page's clock on.
FETCHES_IN_FLIGHT_NAME = "__penguinTestFetchesInFlight"
FETCHES_IN_FLIGHT = f"""(() => {{
  const fetch = window.fetch.bind(window);
  window.{FETCHES_IN_FLIGHT_NAME} = 0;
  window.fetch = (...args) => {{
    window.{FETCHES_IN_FLIGHT_NAME} += 1;
    const settle = () => {{ window.{FETCHES_IN_FLIGHT_NAME} -= 1; }};
    const answer = fetch(...args);
    answer.then(settle, settle);
    return answer;
  }};
}})();"""


def stop_clock_where_it_is(page):
    """Pauses the page's running fake clock a second ahead of where it is, firing only the timers
    due in that second. The clock runs on while Playwright is asked, and on a loaded machine the
    asking can take longer than the second; Playwright then refuses to go back, and the pause is
    asked again from the clock's new time, until the hang guard."""
    guard = time.monotonic() + HANG_GUARD_S
    while True:
        try:
            # (Playwright for Python reads a number as Unix time in seconds; the page's in ms)
            page.clock.pause_at((page.evaluate("Date.now()") + 1000) / 1000)
            return
        except PlaywrightError as e:
            if "to the past" not in str(e) or time.monotonic() > guard:
                raise


@pytest.fixture(scope="session")
def browser():
    if not (DIST / "index.html").is_file():
        pytest.fail("wizard/dist/ is not built: run make -C wizard test-browser, which builds it first")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def front_server():
    with FakeFrontServer(DIST) as server:
        yield server


@pytest.fixture
def page(browser):
    context = browser.new_context()
    page = context.new_page()
    # File-chooser interception on for the page's whole life. Playwright for Python turns it on
    # at the first 'filechooser' listener and off at the last one's removal (the end of every
    # `expect_file_chooser`), each time without waiting for the browser; a key pressed just after
    # could reach Chromium with interception off, and its chooser then opened unseen. A chooser
    # no test asks for is left unanswered, as a user leaves a dialog open.
    page.on("filechooser", lambda chooser: None)
    page.set_default_timeout(HANG_GUARD_S * 1000)   # each of Playwright's waits for an event: a hang guard
    try:
        yield page
    finally:
        context.close()


def main_module():
    """The built address of the page's entry module."""
    html = (DIST / "index.html").read_text(encoding="utf-8")
    return re.search(r'src="(/assets/main\.[0-9a-f]{12}\.js)"', html).group(1)


def zoom(page, factor, width, height):
    """The browser zoomed to `factor` on a page `width` by `height` at zoom 1, as Chrome zooms: the
    screen's pixel ratio times `factor` and the window's size in CSS pixels divided by it."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": round(width / factor), "height": round(height / factor),
                                                    "deviceScaleFactor": factor, "mobile": False})


# Whether the drawing buffer of the canvas `arg[0]` is its box in CSS pixels at the pixel ratio `arg[1]`.
DRAWING_BUFFER = ("const c = document.querySelector(arg[0]); "
                  "return c.width === Math.round(c.clientWidth * arg[1]) && c.height === Math.round(c.clientHeight * arg[1]);")


class Wizard:
    """The page with the wizard loaded at a width, its clock faked."""

    def __init__(self, page, server, width=320, height=720, fake_clock=True):
        """`fake_clock` False leaves the page on the real clock, for a test that measures how long
        the main thread is held while it waits for an event."""
        self.page = page
        self.server = server
        self.problems = []
        page.on("console", lambda m: self.problems.append(m.text) if m.type == "error" and not self.phase_2_printer(m) else None)
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        page.add_init_script("Math.random = () => 0.5;")
        if fake_clock:
            page.add_init_script(FETCHES_IN_FLIGHT)
            page.clock.install(time=START)
        page.set_viewport_size({"width": width, "height": height})
        page.goto(server.url)
        self.wait_opened()
        self.main = main_module()
        if fake_clock:
            # From here time moves only when a test moves it. The jump of about ten minutes fires
            # every timer due before it, an attempt's time limit among them, so it waits for every
            # request of the opening to be answered: the clock is first stopped where it is (no
            # timer is due), and the jump comes once no request is on its way. Jumping at once left
            # a request still on its way on a loaded machine timed out (test_printer_icon.py's
            # badge test, its report taken as refused; its open_with, the printer's status never
            # read).
            stop_clock_where_it_is(page)
            self.until(f"return window.{FETCHES_IN_FLIGHT_NAME} === 0;")
            page.clock.pause_at(START + datetime.timedelta(minutes=10))
        self.opening_requests = len(server.request_headers)            # the requests the opening made

    def phase_2_printer(self, message):
        """Whether a console error is the browser's line for the 404 front.no_such_request a front
        server of phase 2 answers to the page's one ask for the printer's status: the answer that
        hides the icon, not a problem of the page. Likewise the 404 a front server of before stage
        2 answers to the page's first ask for the printers list (GET /api/printers), after which
        the page reads GET /api/printer as built and asks the list no more."""
        url = (message.location or {}).get("url", "")
        path = urllib.parse.urlsplit(url).path
        if path == "/api/printers":
            return self.server.printer is None or self.server.before or self.server.printers_before
        return self.server.printer is None and path == "/api/printer"

    def wait_opened(self):
        self.page.wait_for_selector('html[data-started="true"]', state="attached")
        # Opened: who the user is, the tab's plate, the configuration and the table of settings.
        self.page.wait_for_selector('html[data-opened="true"]', state="attached")

    def reload(self):
        """A refresh of the tab: its sessionStorage kept, its locks released by the browser."""
        self.page.reload()
        self.wait_opened()

    def until(self, condition, arg=None, hang_guard_s=HANG_GUARD_S):
        """Asks the page until `condition`, the body of a function of (wizard, arg), is true: each
        ask is a round trip to the page, an event, and no time is waited. The asks go on until the
        hang guard (`hang_guard_s`, longer only for a measurement's own long work), never for a
        number of asks: how many fit before the page gets there depends on how busy the machine
        is."""
        guard = time.monotonic() + hang_guard_s
        while True:
            if self.run(f"return Boolean((() => {{ {condition} }})());", arg):
                return
            if time.monotonic() > guard:
                raise AssertionError(f"the page never reached, in the hang guard's {hang_guard_s} s: {condition}")

    def run(self, body, arg=None):
        """Runs `body`, the text of an async function of (wizard, arg), against the running wizard."""
        return self.page.evaluate(
            f"async ([url, arg]) => {{ const {{ wizard }} = await import(url); return (async (wizard, arg) => {{ {body} }})(wizard, arg); }}",
            [self.main, arg])

    def set(self, patch):
        self.run("wizard.store.set(arg);", patch)

    def width(self, width, height=720):
        self.page.set_viewport_size({"width": width, "height": height})


#: Each figure measured on the real clock that missed its target: (test, what, figure, target).
_over_target = []


@pytest.fixture
def over_target(request):
    """`over_target(what, figure_ms, target_ms)`: a figure of the page's speed measured on the
    real clock (the main thread's longest hold) is held to its target by a report, never by the
    test's outcome: on a busy machine every figure is larger, and failing the test for it would be
    a false failure. A figure at or over its target is named in one line at the end of the run as
    a finding to confirm on a quiet machine."""
    def check(what, figure_ms, target_ms):
        if figure_ms >= target_ms:
            _over_target.append((request.node.nodeid, what, figure_ms, target_ms))
    return check


@pytest.hookimpl(trylast=True)
def pytest_terminal_summary(terminalreporter):
    """One line for each figure over its target, at the end of the run."""
    for nodeid, what, figure, target in _over_target:
        terminalreporter.write_line(
            f"{nodeid}: {what} was {figure:.0f} ms, at or over its target of {target} ms. A finding, not a "
            "failure: confirm it on a quiet machine (make -C wizard test-browser alone); if it holds "
            "there, the slowness is a defect to fix.")


@pytest.fixture
def wizard(page, front_server):
    def open_at(width=320, height=720):
        return Wizard(page, front_server, width, height)
    return open_at
