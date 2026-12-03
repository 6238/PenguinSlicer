#!/usr/bin/env python3
"""Pictures of the screens whose words the final review's round 1 for the slice service changed
("print the rest later" in place of "a new plate", items 1 and 2 of the owner's phase 2 review), at
320 and 680 px: the built page (wizard/dist/, served by the fake front server), whole panel, written
to docs/orchestration/phase-2-feedback/look/final-slice/ with an index.html that shows each state at
both widths. The README.md beside them, written by hand, says what each shows.

The two failures carry the slice service's own sentences, written out here as
slice/src/penguin_slice/ has them (this environment cannot import the slice service).

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-final-slice (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import (  # noqa: E402
    FakeFrontServer, error_report, progress_event, stream, version_event)
from tests_browser.test_parts_step import box_stl  # noqa: E402
from tests_browser.test_preview_step import EVENTS, open_preview, running  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "final-slice"
WIDTHS = [320, 680]
HEIGHT = 760
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
# The slice service's sentences (slice/src/penguin_slice/plate.py and errors.py).
TOO_CLOSE = {"message": "Bracket #1 and Spacer #1 are closer than 12 mm, the room supports need between instances.",
             "remedy": "Spread the instances out (or press Arrange), turn supports off, or remove some and print "
                       "them later; then slice again.",
             "action": "arrange", "where": {"stage": "slicing", "instance": 0, "other_instance": 1}}
TOO_LARGE = {"message": "The sliced file of this plate is larger than the 50 MB a sliced file may be.",
             "remedy": "Remove some instances, print them later, and slice again.",
             "where": {"stage": "saving"}}
STATES = [
    ("too-close-supports", "Preview: two instances too close with supports on, the slice service's sentence and its remedy \"remove some and print them later\""),
    ("output-too-large", "Preview: a sliced file over 50 MB, the slice service's remedy \"Remove some instances, print them later, and slice again.\""),
    ("layout-beside", "Layout: an instance laid down where no spot is free waits beside the plate (words unchanged, for comparison)"),
    ("arrange-partial", "Layout: Arrange fits one of two, and its note says \"Lower some quantities and print the rest later, ...\""),
]


def new_page(browser):
    page = browser.new_page()
    page.set_default_timeout(10_000)            # a bound on each wait for an event
    return page


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.mouse.move(1, 1)
    page.evaluate("() => document.activeElement && document.activeElement.blur()")
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def failure_picture(browser, server, width, code, fields, name):
    error = error_report(code, **fields)
    server.script("GET", EVENTS, stream(version_event(server.version), progress_event(running(state="failed", error=error, sequence=20))))
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'failed';")
    w.page.wait_for_selector("#preview-errors .msg.error")
    shoot(page, f"{width}-{name}.png")
    page.close()


def beside_picture(browser, server, width):
    # an instance laid down on a face with no free spot left: it waits beside the plate
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": "Slab.stl", "mimeType": "application/octet-stream",
                                          "buffer": box_stl(b"slab", (10.0, 250.0, 200.0))}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.run("wizard.parts.setQuantity(wizard.parts.rows()[0].key, 2);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle(); wizard.layout.selectAll(); await wizard.layout.model().link.run(); await wizard.layout.idle();")
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place([{ id: arg[0], x: 170, y: 160 }, { id: arg[1], x: 240, y: 160 }]); "
          "await wizard.layout.endDrag(); await wizard.layout.idle();", ids)
    w.run("await wizard.layout.layOnNormal(arg, [-1, 0, 0]); await wizard.layout.idle(); wizard.layout.select([], 'set');", ids[1])
    w.page.wait_for_selector("#layout-errors .msg.error")
    shoot(page, f"{width}-layout-beside.png")
    # both laid flat, then Arrange: one fits, the other waits beside, and the note says what to do
    w.run("await wizard.layout.layOnNormal(arg, [-1, 0, 0]); await wizard.layout.idle(); wizard.layout.select([], 'set');", ids[0])
    w.page.click("#btn-arrange")
    w.page.wait_for_function("() => document.querySelector('#wizard').innerText.includes('print the rest later')")
    w.run(f"wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")
    w.run("document.getElementById('wiz-body').scrollTop = 0;")
    shoot(page, f"{width}-arrange-partial.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The final review, round 1: the slice service's words</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The final review, round 1: \"print the rest later\" in the slice service's and the Layout step's words</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-final-slice</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                with FakeFrontServer(DIST) as server:
                    failure_picture(browser, server, width, "slice.orca_too_close", TOO_CLOSE, "too-close-supports")
                with FakeFrontServer(DIST) as server:
                    failure_picture(browser, server, width, "slice.output_too_large", TOO_LARGE, "output-too-large")
                with FakeFrontServer(DIST) as server:
                    beside_picture(browser, server, width)
                print(f"look-final-slice: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-final-slice: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
