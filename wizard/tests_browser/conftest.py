"""The browser tests drive Playwright's Chromium, headless, against the built page in
wizard/dist/ (`make -C wizard test-browser` builds it first) served by the fake front server.

Time in the page is Playwright's fake clock (`page.clock`), installed before the page loads, so
a test moves it (`page.clock.run_for(ms)`) and never waits a number of seconds. The page's one
random figure, the spread of the retry waits, is held at its middle, so the waits are exact.
The running wizard is reached as the page's own entry module exports it
(`(await import(<main.js>)).wizard`), never through a global."""
import datetime
import os
import re
import urllib.parse
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from slow_and_stuck import waiting_for
from tests_browser.fake_front_server import FakeFrontServer

#: The site's bar above the panel in a browser tab (css/site-bar.css): a test's height is the
#: panel's, so the window is taller by this.
SITE_BAR_H = 48

DIST = Path(__file__).resolve().parent.parent / "dist"
START = datetime.datetime(2026, 11, 28, 20, 0, tzinfo=datetime.timezone.utc)
#: The page's time once it has opened, and how long its clock moves from the page's load to there:
#: the rhythm of the longest ask of the opening (the printer's status, 10 s), whose second ask is
#: then answered as a test begins, and the next due 10 s on.
OPENED_AT = START + datetime.timedelta(minutes=10)
OPENING_MS = 10_000
#: Playwright's word for no limit. No wait of these tests has one: a slow machine makes a test slow,
#: never wrong. Every wait is for an event that must come, and a test in which nothing can move any
#: more is ended by test_support/slow_and_stuck.py, which does not judge it by how long it took.
NO_LIMIT = 0
#: How often a page waited for (`Wizard.until`) looks whether it is there yet.
UNTIL_LOOK_MS = 10
#: The page's fetches on their way, counted by a wrapper put round `window.fetch` before the page
#: loads: from the request to its answer's first bytes, and while the page reads the answer whole (a
#: stream is not read whole). What Wizard waits to be none before it moves the page's clock on.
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
  for (const whole of ['arrayBuffer', 'blob', 'bytes', 'json', 'text']) {{
    const read = Response.prototype[whole];
    if (!read) continue;
    Response.prototype[whole] = function (...args) {{
      window.{FETCHES_IN_FLIGHT_NAME} += 1;
      const settle = () => {{ window.{FETCHES_IN_FLIGHT_NAME} -= 1; }};
      const content = read.apply(this, args);
      content.then(settle, settle);
      return content;
    }};
  }}
}})();"""


#: The most a page's clock moves in one go in `Wizard.move`: well under an attempt's 15 s.
MOVE_STEP_MS = 5000

#: For a page left on the browser's own clock: a timer of LONG_MS or more never fires. Each such timer
#: of the page is a limit (an attempt's 15 s, a stream silent for 45 s, a message shown for 8 s), and
#: beside a test on a slow machine one that ran out would change what the test sees. The page's rules
#: of time are tested on the fake clock.
LONG_MS = 2000
NO_LONG_TIMERS = f"""(() => {{
  const set = window.setTimeout.bind(window);
  window.setTimeout = (run, ms, ...args) => set(run, ms >= {LONG_MS} ? 2 ** 31 - 1 : ms, ...args);
}})();"""


#: The 3D views' draw calls made to draw nothing. Chromium draws WebGL in software on a machine
#: without a graphics card, and compiles the view's shaders to machine code at the first draw of
#: each page: up to two seconds of the processor for a picture that most tests of the Layout step
#: never look at. Everything else of the view runs as in use (its context, shaders handed over,
#: buffers, camera, picking, frames, overlays). A test that looks at what is drawn is marked
#: `@pytest.mark.draws`; one that reads the pixels without the mark finds an empty view and fails.
DRAWS_NOTHING = """for (const context of [WebGLRenderingContext, WebGL2RenderingContext]) {
  for (const name of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements']) {
    if (name in context.prototype) context.prototype[name] = () => {};
  }
}"""


def pytest_configure(config):
    config.addinivalue_line("markers", "draws: the 3D views draw for real, for a test that looks at the pixels")


def pytest_xdist_auto_num_workers(config):
    """How many tests run side by side with `-n auto` (`make test-browser` without WORKERS): half
    of the processors this container may use, so that the machine's other work goes on. The count
    is the container's own limit where it has one, since the operating system reports the machine's."""
    cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            cpus = min(cpus, int(quota) // int(period))
    except (OSError, ValueError):
        pass
    return max(1, cpus // 2)


@pytest.fixture(scope="session")
def browser():
    if not (DIST / "index.html").is_file():
        pytest.fail("wizard/dist/ is not built: run make -C wizard test-browser, which builds it first")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, timeout=NO_LIMIT)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def front_server():
    with FakeFrontServer(DIST) as server:
        yield server


@pytest.fixture
def page(browser, request):
    context = browser.new_context()
    page = context.new_page()
    if request.node.get_closest_marker("draws") is None:
        page.add_init_script(DRAWS_NOTHING)
    # File-chooser interception on for the page's whole life. Playwright for Python turns it on
    # at the first 'filechooser' listener and off at the last one's removal (the end of every
    # `expect_file_chooser`), each time without waiting for the browser; a key pressed just after
    # could reach Chromium with interception off, and its chooser then opened unseen. A chooser
    # no test asks for is left unanswered, as a user leaves a dialog open.
    page.on("filechooser", lambda chooser: None)
    page.set_default_timeout(NO_LIMIT)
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


def until_true(frame, main, condition, arg, limit_s=None):
    """Waits until `condition`, the body of a function of (wizard, arg), is true in `frame` (a page
    or a frame of one), whose main module is `main`. The page is asked once and looks for itself
    every UNTIL_LOOK_MS, by the browser's own timer, which the page's fake clock does not hold:
    asked again and again from here, the asking took a good part of a processor from the page it
    waited for. The function is no async one: Playwright takes a promise for true, whatever it
    comes to, and the wait would end at once. `limit_s` is for a tool run by hand, outside pytest."""
    with waiting_for(f"the page to reach: {condition}"):
        frame.wait_for_function(
            f"""([url, arg]) => {{
                const wizard = window.__untilWizard;
                if (!wizard) {{ import(url).then((m) => {{ window.__untilWizard = m.wizard; }}, () => {{}}); return false; }}
                return Boolean((() => {{ {condition} }})());
            }}""",
            arg=[main, arg], polling=UNTIL_LOOK_MS, timeout=NO_LIMIT if limit_s is None else limit_s * 1000)


class Wizard:
    """The page with the wizard loaded at a width, its clock faked."""

    def __init__(self, page, server, width=320, height=720, fake_clock=True):
        """`fake_clock` False leaves the page on the browser's clock, without its long timers
        (NO_LONG_TIMERS), for a test that measures how long the main thread is held while it waits
        for an event, or whose drawing goes on by itself."""
        self.page = page
        self.server = server
        self.fake_clock = fake_clock
        self.problems = []
        page.on("console", lambda m: self.problems.append(m.text) if m.type == "error" and not self.phase_2_printer(m) else None)
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        page.add_init_script("Math.random = () => 0.5;")
        page.add_init_script(FETCHES_IN_FLIGHT)
        if fake_clock:
            # Time in the page moves only when a test moves it, from before the page loads, so no
            # request of the opening grows old however long it takes.
            page.clock.install(time=START)
            page.clock.pause_at(OPENED_AT - datetime.timedelta(milliseconds=OPENING_MS))
        else:
            page.add_init_script(NO_LONG_TIMERS)
        page.set_viewport_size({"width": width, "height": height + SITE_BAR_H})
        page.goto(server.url + "app")
        self.wait_opened()
        self.main = main_module()
        if fake_clock:
            # What the opening left due: its first frames, and the first ask of a rhythm.
            self.move(OPENING_MS)
            self.answered()
        self.opening_requests = len(server.request_headers)            # the requests the opening made

    def phase_2_printer(self, message):
        """Whether a console error is the browser's line for the 404 front.no_such_request a front
        server of phase 2 answers to the page's one ask for the printer's status: the answer that
        hides the icon, not a problem of the page. Likewise the 404 a front server of before stage
        2 answers to the page's first ask for the printers list (GET /api/printers), after which
        the page reads GET /api/printer as built and asks the list no more; and the 404 either
        answers to GET /api/configurations, which neither knows."""
        url = (message.location or {}).get("url", "")
        path = urllib.parse.urlsplit(url).path
        if path == "/api/configurations":
            return self.server.before or self.server.printers_before
        if path == "/api/printers":
            return self.server.printer is None or self.server.before or self.server.printers_before
        return self.server.printer is None and path == "/api/printer"

    def wait_opened(self):
        """Until the page has started and opened: who the user is, the tab's plate, the
        configuration and the table of settings. A page that never does says how far it came."""
        with waiting_for(lambda: f"the page to open; the server was asked {len(self.server.requests)} times, last for "
                                 f"{list(self.server.requests)[-8:]}; the page's problems: {self.problems}"):
            self.page.wait_for_selector('html[data-started="true"]', state="attached")
            self.page.wait_for_selector('html[data-opened="true"]', state="attached")

    def reload(self):
        """A refresh of the tab: its sessionStorage kept, its locks released by the browser."""
        self.page.reload()
        self.wait_opened()

    def until(self, condition, arg=None, limit_s=None):
        """Waits until `condition`, the body of a function of (wizard, arg), is true (`until_true`),
        and on a page with the browser's own clock until the next frame is drawn: a step draws what
        its model tells on the next frame, so the page read before it still shows the old state."""
        with waiting_for(lambda: f"the page, whose problems are {self.problems}"):
            until_true(self.page, self.main, condition, arg, limit_s)
            if not self.fake_clock:
                self.page.evaluate("() => new Promise((drawn) => { requestAnimationFrame(() => drawn()); })")

    def answered(self):
        """Waits until every request the page has made is answered: a move of the clock past an
        attempt's limit would abort one still on its way."""
        self.until(f"return window.{FETCHES_IN_FLIGHT_NAME} === 0;")

    def move(self, ms):
        """Moves the page's clock on by `ms`, MOVE_STEP_MS at a time, each once every request is
        answered: moved past an attempt's limit in one go, with an ask the page makes on the way
        (the printer's status, every 10 s), the page would give up an answer that was coming."""
        for step in [MOVE_STEP_MS] * (ms // MOVE_STEP_MS) + [ms % MOVE_STEP_MS]:
            self.answered()
            self.page.clock.run_for(step)

    def move_until(self, condition, step_ms):
        """Moves the page's clock on by `step_ms`, again and again, until `condition` is true, as
        `until` has it: for what the page does on its clock (a frame, a closed stream opened again).
        The steps are not counted, since what else it needs (the geometry worker, an answer) comes
        after as many as the machine makes in the meantime; no step is made while a request is on
        its way."""
        with waiting_for(lambda: f"the page, its clock moving, to reach: {condition}; its problems: {self.problems}"):
            while not self.run(f"return Boolean((() => {{ {condition} }})());"):
                self.answered()
                self.page.clock.run_for(step_ms)

    def open_configuration(self, shows=""):
        """Opens the configuration area by its gear, and waits until its reading of the configuration
        is answered and its body holds `shows` (a selector). Until the answer the area shows what it
        last held."""
        self.page.click("#config-open")
        self.answered()
        self.page.wait_for_selector(f"#config:not([hidden]) #cfg-body {shows}".rstrip())

    def run(self, body, arg=None):
        """Runs `body`, the text of an async function of (wizard, arg), against the running wizard."""
        return self.page.evaluate(
            f"async ([url, arg]) => {{ const {{ wizard }} = await import(url); return (async (wizard, arg) => {{ {body} }})(wizard, arg); }}",
            [self.main, arg])

    def set(self, patch):
        self.run("wizard.store.set(arg);", patch)

    def width(self, width, height=720):
        """Resizes the window, and waits until the page has followed. The page moves what it places
        itself (the printer details among them) in its listeners for the window's size and its
        ResizeObservers, which the browser calls on its next frame: read before that frame, a
        place is still the old width's. An observer made last is called after all of those."""
        self.page.set_viewport_size({"width": width, "height": height + SITE_BAR_H})
        self.page.evaluate("""(width) => new Promise((followed) => {
            const last = new ResizeObserver(() => {
                if (window.innerWidth !== width) return;
                last.disconnect();
                followed();
            });
            last.observe(document.documentElement);
        })""", width)


OVER_TARGET = "over_target"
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
            # carried by the test's report, which reaches the process that prints the summary
            request.node.user_properties.append((OVER_TARGET, (what, figure_ms, target_ms)))
    return check


def pytest_runtest_logreport(report):
    if report.when == "teardown":
        _over_target.extend((report.nodeid, *value) for name, value in report.user_properties if name == OVER_TARGET)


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
