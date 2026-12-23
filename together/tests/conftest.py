"""The joined suite's fixtures, and its target for each test.

The tests that stop or restart no server share one slice service and one front server serving
the wizard's build, started once for the run: `shared_slice_service`, `shared_front`, with
`shared_page` (the front server over HTTP, as the wizard drives it) and `shared_wizard` (a tab
of a fresh browser profile on it). Such a test sets what it needs of the shared stand-in Orca
(`shared_slice_service` sets its mode to `ok` and no padding before each test) and reads the
servers' lines and files from where it began, never whole.

A test that stops or restarts a server has its own, started from their start commands on ports
the system chooses with fresh folders: `slice_service`, `front_server` and `page`, and for the
browser `wizard_front` and `wizard`; beside them the simulated printer and the connector. A test
that needs a setting of the slice service's own marks itself `@pytest.mark.slice_env(NAME=
"value")`, and one of the front server's own `@pytest.mark.front_env(NAME="value")`; one that
compares a download with what the stand-in Orca made marks itself `@pytest.mark.keep_sliced`.

No test passes or fails by how long it took. A test that took longer than the target for one
test (`TEST_TARGET_S`), its setup included, is named in one line at the end of the run as a
finding to confirm on a quiet machine, never as a failure. The shared servers' and Chromium's
start falls in whichever test runs first: it is reported on a line of its own and left out of
that test's time.
"""

import time

import pytest
from playwright.sync_api import sync_playwright

from joined.browser import WIZARD_DIST, Wizard
from joined.page import Page
from joined.servers import FrontServer, SliceService

#: The target for one joined test, its own servers' start-ups included. The slowest tests of the
#: run, the browser's two printer walks, took about 4 s each on an aarch64 Linux machine of 8
#: processors (Fri 2026-12-04, three runs), nearly all of it processes starting and Chromium
#: drawing. A test that waits through one of the components' own intervals at its default (the
#: relay's 55 s hold, the page's 10 s poll, the connector's 5 s first wait after a failure) is
#: over it at once; one of a second or two may not be, so the ten slowest the run prints are
#: read too. A test over the target still passes: a busy machine is not a fault of the test.
TEST_TARGET_S = 10
#: What the run says of a test over the target, after its time and name.
OVER_TARGET = ("is over the joined suite's target of {target} s for one test. A finding, not a "
               "failure: confirm it on a quiet machine (make -C together test alone); if it holds "
               "there, find the wait and give its component a setting (together/README.md, "
               "\"No real waits\").")


def pytest_configure(config):
    config.addinivalue_line("markers", "slice_env(**settings): settings of the slice service's own")
    config.addinivalue_line("markers", "front_env(**settings): settings of the front server's own")
    config.addinivalue_line("markers", "keep_sliced: keep a copy of each sliced file the stand-in "
                                       "Orca writes (SliceService.sliced_files)")
    config.addinivalue_line("markers", "scenario(name): the simulated printer's scenario")
    config.addinivalue_line("markers", "printer_step(seconds): the simulated printer's seconds "
                                       "between the status documents of a print")
    config.addinivalue_line("markers", "upload_rate(bytes_per_second): the simulated printer "
                                       "reads an upload no faster")
    config.addinivalue_line("markers", "draws: the 3D views draw for real (DRAWS_NOTHING)")
    config.addinivalue_line("markers", "printer_camera: the simulated printer has a camera")


#: Each test over TEST_TARGET_S, its time with its setup and its name, in the order they ended.
_over_target = []
#: The seconds the run's shared starts took (the shared servers, Chromium), whichever test's setup
#: they fell in: counted apart, never in that test's time against the target.
_shared_start = {"s": 0.0}


class shared_start:
    """`with shared_start():` around a start that the whole run shares, so its time is reported
    on its own line and left out of the test whose setup it fell in."""

    def __enter__(self):
        self.began = time.monotonic()
        return self

    def __exit__(self, *_exc):
        _shared_start["s"] += time.monotonic() - self.began
        return False


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    item.joined_shared_before_s = _shared_start["s"]
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Notes a test that took longer than TEST_TARGET_S, its setup included but for a shared
    start made during it. Its outcome is left as it was."""
    yield
    if call.when == "setup":
        shared = _shared_start["s"] - getattr(item, "joined_shared_before_s", _shared_start["s"])
        item.joined_setup_s = max(0.0, call.duration - shared)
    elif call.when == "call":
        took = getattr(item, "joined_setup_s", 0.0) + call.duration
        if took > TEST_TARGET_S:
            _over_target.append((took, item.nodeid))


@pytest.hookimpl(trylast=True)
def pytest_terminal_summary(terminalreporter):
    """The shared starts' time on one line, then one line for each test over the target, at the
    end of the run, after the slowest."""
    if _shared_start["s"] > 0:
        terminalreporter.write_line(
            f"The shared servers and Chromium took {_shared_start['s']:.1f} s to start, left out "
            "of the time of the test whose setup started them.")
    for took, nodeid in _over_target:
        terminalreporter.write_line(
            f"{nodeid} took {took:.1f} s and " + OVER_TARGET.format(target=TEST_TARGET_S))


# The servers the tests that stop or restart none share.

@pytest.fixture(scope="session")
def shared_servers(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shared")
    service = SliceService(folder / "slice", keep_sliced=True)
    front = None
    try:
        with shared_start():
            service.start()
            front = FrontServer(folder / "front", service.url, wizard_dist=WIZARD_DIST)
            front.start()
        yield service, front
    finally:
        if front is not None:
            front.close()
        service.close()


@pytest.fixture
def shared_slice_service(shared_servers):
    service, _front = shared_servers
    service.orca_mode("ok")
    service.pad_sliced_files(None)
    return service


@pytest.fixture
def shared_front(shared_servers):
    return shared_servers[1]


@pytest.fixture
def shared_page(shared_front, shared_slice_service):
    page = Page(shared_front).sign_in()
    try:
        yield page
    finally:
        page.close()


@pytest.fixture
def shared_wizard(request, browser, shared_front, shared_slice_service):
    """`shared_wizard(width=…)`: a tab of a fresh browser profile with the wizard opened on the
    shared front server."""
    yield from _tabs(request, browser, shared_front)


# A test's own servers.

@pytest.fixture
def slice_service(tmp_path, request):
    marker = request.node.get_closest_marker("slice_env")
    service = SliceService(tmp_path / "slice", env=marker.kwargs if marker else None,
                           keep_sliced=request.node.get_closest_marker("keep_sliced") is not None)
    try:
        yield service.start()
    finally:
        service.close()


@pytest.fixture
def front_server(tmp_path, slice_service, request):
    marker = request.node.get_closest_marker("front_env")
    front = FrontServer(tmp_path / "front", slice_service.url,
                        env=marker.kwargs if marker else None)
    try:
        yield front.start()
    finally:
        front.close()


@pytest.fixture
def page(front_server):
    page = Page(front_server).sign_in()
    try:
        yield page
    finally:
        page.close()


@pytest.fixture
def simulated_printer(tmp_path, request):
    """The simulated printer, from its start command, on ports the system chooses. A test
    marked `@pytest.mark.scenario("name")` plays that scenario (whole_print otherwise)."""
    from joined.printer import STEP_S, SimulatedPrinter

    marker = request.node.get_closest_marker("scenario")
    step = request.node.get_closest_marker("printer_step")
    rate = request.node.get_closest_marker("upload_rate")
    printer = SimulatedPrinter(tmp_path / "printer", *(marker.args if marker else ()),
                               step_s=step.args[0] if step else STEP_S,
                               upload_rate=rate.args[0] if rate else None,
                               camera=request.node.get_closest_marker("printer_camera") is not None)
    try:
        yield printer.start()
    finally:
        printer.close()


@pytest.fixture
def connector(tmp_path, front_server, simulated_printer):
    """A connector beside the simulated printer, its home a fresh folder, relaying to the front
    server; not yet paired or started."""
    from joined.printer import Connector

    connector = Connector(tmp_path / "connector-home", front_server.url, simulated_printer)
    try:
        yield connector
    finally:
        connector.close()


@pytest.fixture
def wizard_connector(tmp_path, wizard_front, simulated_printer):
    """A connector beside the simulated printer relaying to the front server that serves the
    wizard's build; not yet paired or started."""
    from joined.printer import Connector

    connector = Connector(tmp_path / "connector-home", wizard_front.url, simulated_printer)
    try:
        yield connector
    finally:
        connector.close()


@pytest.fixture(scope="session")
def browser():
    if not (WIZARD_DIST / "index.html").is_file():
        pytest.fail(f"the wizard is not built at {WIZARD_DIST}: make -C wizard build "
                    "(make -C together test runs it first)")
    with sync_playwright() as playwright:
        with shared_start():
            browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def wizard_front(tmp_path, slice_service):
    """The front server serving the wizard's build, with the development identity."""
    front = FrontServer(tmp_path / "front", slice_service.url, wizard_dist=WIZARD_DIST)
    try:
        yield front.start()
    finally:
        front.close()


@pytest.fixture
def wizard(request, browser, wizard_front):
    """`wizard(width=…)`: a tab of a fresh browser profile with the wizard opened in it. A
    second call opens a second tab in the same profile."""
    yield from _tabs(request, browser, wizard_front)


#: WebGL's draw calls made to do nothing. Chromium draws in software here, and each page's first
#: drawing takes about two seconds of a processor; what the 3D views draw is tested in the wizard's
#: browser tests. They still open, lay out and count their frames.
DRAWS_NOTHING = """for (const context of [WebGLRenderingContext, WebGL2RenderingContext]) {
  for (const name of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements']) {
    if (name in context.prototype) context.prototype[name] = () => {};
  }
}"""


def _tabs(request, browser, front):
    context = browser.new_context(accept_downloads=True)
    if not request.node.get_closest_marker("draws"):
        context.add_init_script(DRAWS_NOTHING)

    def open_tab(**size):
        return Wizard(context, front, **size).open()

    try:
        yield open_tab
    finally:
        context.close()
