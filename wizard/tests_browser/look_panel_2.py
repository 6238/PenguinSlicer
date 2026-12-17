#!/usr/bin/env python3
"""Pictures of the screens the owner's phase 2 review changed in batch panel-2 (feedback items 15,
17, 20 and 21), at 320 and 680 px: the built page (wizard/dist/, served by the fake front server),
whole panel, written to docs/orchestration/phase-2-feedback/look/panel-2/ with an index.html that
shows each state at both widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-panel-2 (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import (  # noqa: E402
    FakeFrontServer, error_report, example, progress_event, stream, version_event)
from tests_browser.test_parts_step import box_stl, choose  # noqa: E402
from tests_browser.test_preview_step import EVENTS, open_preview, running  # noqa: E402
from tests_browser.test_result_send import DONE, SUMMARY, sliced_stream  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "panel-2"
WIDTHS = [320, 680]
HEIGHT = 760
SERVICE = {"message": "Something went wrong inside PenguinSlicer.",
           "remedy": "Tell PenguinSlicer developers what you were doing when it happened."}
STATES = [
    ("slicing-late", "The slicing card far past the seconds expected: the time taken only, no time left, nothing late (item 15)"),
    ("slicing-news", "The slicing card with no news: the time taken and, in amber, \"no news since\" (item 15)"),
    ("service-failure", "A slice ended by a failure of the service: the service's words, Slice again because it is retryable, no Details (item 21)"),
    ("over-size", "A part one byte over 7.5 MB, refused by the page: \"7.6 MB\" against \"up to 7.5 MB\", no triangle count (item 20)"),
    ("downloaded", "Download of a sliced file at its 50 MB limit: the notification reads \"(50 MB)\" (item 20)"),
    ("no-printer", "The Send step with no printer paired: the owner's heading and the one sentence that links to the instructions (item 17)"),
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


def slicing_pictures(browser, server, width):
    # far past the 75 s expected: 6:40 taken, 98 %, writing the sliced file
    # every later opening of the stream held open and silent too, so that the card goes on waiting
    server.script("GET", EVENTS, stream(version_event(server.version), progress_event(running(
        stage="exporting", stage_label="Writing the sliced file", fraction=0.98, elapsed_s=400, sequence=31)), hold=True),
        *[stream(version_event(server.version), hold=True) for _ in range(20)])
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.pct === '98%';")
    w.page.clock.run_for(1000)
    shoot(page, f"{width}-slicing-late.png")
    # no news: the stream silent past its limit, so the figures stop and the amber line shows
    for _ in range(200):
        if w.run("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.stalled;"):
            break
        w.page.clock.run_for(1000)
    w.until("return wizard.slicing.model().kind === 'card' && wizard.slicing.model().card.stalled;")
    shoot(page, f"{width}-slicing-news.png")
    page.close()


def failure_picture(browser, server, width):
    error = error_report("slice.orca_killed", retryable=True, **SERVICE)
    server.script("GET", EVENTS, stream(version_event(server.version), progress_event(running(state="failed", error=error, sequence=20))))
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'failed';")
    w.page.wait_for_selector("#preview-errors .msg.error")
    shoot(page, f"{width}-service-failure.png")
    page.close()


def over_size_picture(browser, server, width):
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    choose(w, ("Gusset Plate.stl", box_stl(b"gusset", (50.8, 50.8, 6.35))))
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    choose(w, ("bracket.stl", b"\x00" * 7_864_321))
    w.page.wait_for_selector("#notices .notice.error")
    shoot(page, f"{width}-over-size.png")
    page.close()


def downloaded_picture(browser, server, width):
    sliced_stream(server)
    server.script("GET", SUMMARY, (200, {"sliced_file": {**DONE["sliced_file"], "size_bytes": 52_428_800}}))
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")
    with w.page.expect_download():
        w.page.click("#btn-do")
    w.page.wait_for_selector("#notices .notice .n-what")
    shoot(page, f"{width}-downloaded.png")
    page.close()


def no_printer_picture(browser, width):
    with FakeFrontServer(DIST, printer=True) as server:
        server.set_printer(example("wizard-front/printer-no-printer.json"))
        sliced_stream(server)
        page = new_page(browser)
        w = open_preview(page, server, width=width)
        w.until("return wizard.slicing.model().kind === 'done';")
        w.page.click("#btn-next")
        w.until("return wizard.store.get().step === 'send' && wizard.store.get().printerStatus !== null;")
        w.page.wait_for_selector("#send-printer .msg.warn .todo a")
        shoot(page, f"{width}-no-printer.png")
        page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The owner's phase 2 review: panel-2</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The owner's phase 2 review: the slicing card, sizes, the service's words and the Send step</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-panel-2</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                for picture in (slicing_pictures, failure_picture, over_size_picture, downloaded_picture):
                    with FakeFrontServer(DIST) as server:
                        picture(browser, server, width)
                no_printer_picture(browser, width)
                print(f"look-panel-2: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-panel-2: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
