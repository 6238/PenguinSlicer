#!/usr/bin/env python3
"""Pictures of the front server's own sentences as the built page shows them, at 320 and 680 px,
for batch front-1 of the owner's phase 2 feedback (items 20 and 21). Not a test: a person looks.

The page is the wizard as built (wizard/dist/), served by the wizard's fake front server
(wizard/tests_browser/fake_front_server.py), whose answers are scripted here with the front
server's own error reports, taken from front/src/penguin_front/errors.py (loaded by its path: it
needs nothing but the standard library) and from the contract's example that the front server's
suite holds its part refusal to:

- a sliced file over 50 MB, `front.sliced_file_too_large`, as the `error` of a `failed` report;
- a failure of the service the front server writes, `front.bad_request`, answering a submission;
- a part refused for its size before it is read, `slice.part_too_detailed`, which the front
  server writes in the slice service's name ("larger than 7.5 MB").

Usage, from the repository's root, after `make -C wizard install build`:
    wizard/.venv/bin/python docs/orchestration/phase-2-feedback/look/front-1/make_pictures.py
"""
import importlib.util
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[5]
WIZARD = ROOT / "wizard"
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer, progress_event, stream, version_event  # noqa: E402
from tests_browser.test_parts_step import box_stl  # noqa: E402

OUT = Path(__file__).resolve().parent
PARTS = ROOT / "contracts" / "examples" / "parts"
WIDTHS = [320, 680]
HEIGHT = 900
JOB = "3f9a1c2b"
EVENTS = f"/api/slices/{JOB}/events"


def front_errors():
    spec = importlib.util.spec_from_file_location(
        "front_errors", ROOT / "front" / "src" / "penguin_front" / "errors.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ERRORS = front_errors()
TOO_LARGE = ERRORS.error_report(
    "front.sliced_file_too_large",
    f"slice {JOB}: the sliced file passed 52,428,800 bytes; not stored")
BAD_REQUEST = ERRORS.error_report("front.bad_request", "the body is not JSON")
PART_OVER_SIZE = json.loads((ROOT / "contracts" / "examples" / "error-report-part-over-size.json")
                            .read_text(encoding="utf-8"))


def shoot(page, name):
    page.mouse.move(1, 1)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def running(**fields):
    return {"job": JOB, "state": "running", "stage": "generating_infill",
            "stage_label": "Generating infill", "fraction": 0.42, "elapsed_s": 31.5,
            "expected_s": 75, "sequence": 17, **fields}


def opened(browser, server, width):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    return w


def with_parts(browser, server, width):
    w = opened(browser, server, width)
    gusset = box_stl(b"gusset", (50.8, 50.8, 6.35))
    w.page.set_input_files("#f-upload", [
        {"name": "L Bracket.stl", "mimeType": "application/octet-stream",
         "buffer": (PARTS / "bracket.stl").read_bytes()},
        {"name": "Gusset Plate.stl", "mimeType": "application/octet-stream", "buffer": gusset},
    ])
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    return w


def pictures(browser, server, width):
    v = version_event(server.version)

    server.script("GET", EVENTS, stream(v, progress_event(running(state="failed", error=TOO_LARGE, sequence=20))))
    w = with_parts(browser, server, width)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'failed';")
    shoot(w.page, f"{width}-sliced-file-too-large.png")
    w.page.close()

    server.script("POST", "/api/slices", (400, BAD_REQUEST))
    w = with_parts(browser, server, width)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'failed';")
    shoot(w.page, f"{width}-service-failure.png")
    w.page.close()
    server.scripts.pop(("POST", "/api/slices"), None)

    w = opened(browser, server, width)
    server.script("POST", "/api/parts", (413, PART_OVER_SIZE))
    w.page.set_input_files("#f-upload", [
        {"name": "Shooter Hood Rib.stl", "mimeType": "application/octet-stream",
         "buffer": box_stl(b"rib")}])
    w.page.wait_for_selector("#notices .notice.error")
    shoot(w.page, f"{width}-part-over-size.png")
    w.page.close()


def main():
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                pictures(browser, server, width)
                print(f"front-1 pictures: {width} px done")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
