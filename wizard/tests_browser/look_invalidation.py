#!/usr/bin/env python3
"""Pictures of the screens the review of item 22 of the owner's phase 2 review changed (no change to
the inputs leaves an old sliced file on offer), at 320 and 680 px: the built page (wizard/dist/,
served by the fake front server), whole panel, written to
docs/orchestration/phase-2-feedback/look/invalidation-review/ with an index.html that shows each
state at both widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-invalidation (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST  # noqa: E402
from tests_browser.fake_front_server import (  # noqa: E402
    FakeFrontServer, example, held, part_record_of, progress_event, stream, version_event)
from tests_browser.test_parts_step import choose  # noqa: E402
from tests_browser.test_preview_step import EVENTS, PARTS, open_preview, running  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "invalidation-review"
WIDTHS = [320, 680]
DONE = example("wizard-front/slice-done.json")["progress"]
STATES = [
    ("waiting-parts", "The Preview step entered while a part is still arriving: the slicing card waits for it"),
    ("held-send", "A slice that ended after an instance moved on the Layout step: the Send tab is held"),
    ("configuration-read-again", "The configuration read again on the Send step: the page is on the Preview step, slicing the plate as it now stands"),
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


def waiting_parts(browser, server, width):
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    ring = (PARTS / "ring.stl").read_bytes()
    upload = held(201, part_record_of("/api/parts?units=mm", ring))
    server.script("POST", "/api/parts", upload)
    choose(w, ("Ring.stl", ring))
    upload.arrived.wait(10)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';")
    w.page.clock.run_for(3000)
    shoot(page, f"{width}-waiting-parts.png")
    upload.release()
    page.close()


def held_send(browser, server, width):
    first = stream(version_event(server.version), progress_event(running()), hold=True)
    server.script("GET", EVENTS, first, stream(version_event(server.version), progress_event(DONE)))
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'card';")
    w.page.click("#btn-back")
    w.until("return wizard.store.get().step === 'layout';")
    w.run("const [a] = wizard.layout.model().instances; wizard.layout.place([{ id: a.id, x: a.x + 5, y: a.y }]); "
          "await wizard.layout.endDrag(); await wizard.layout.idle();")
    first.release()
    for _ in range(200):
        if w.run("return wizard.slicing.model().kind === 'changed';"):
            break
        w.page.clock.run_for(500)
    w.page.click("#stepbar li[data-step=send]")
    w.page.wait_for_selector("#step-why:not([hidden])")
    shoot(page, f"{width}-held-send.png")
    page.close()


def configuration_read_again(browser, server, width):
    page = new_page(browser)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")
    edited = example("configuration-default.json")
    for profile in edited["filaments"][0]["profiles"]:
        profile["overrides"] = {**(profile.get("overrides") or {}), "wall_loops": "5"}
    server.script("GET", "/api/configuration",
                  (200, {"configuration": edited, "source": "group", "name": "6238 (Popcorn Penguins)", "revision": "r-2"}))
    server.script("GET", EVENTS, stream(version_event(server.version), progress_event(running()), hold=True))
    w.page.evaluate("() => document.getElementById('config-refresh').click()")
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card' "
            "&& wizard.slicing.model().card.pct === '42%';")
    shoot(page, f"{width}-configuration-read-again.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The owner's phase 2 review: item 22</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The owner's phase 2 review, item 22: no old sliced file on offer</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-invalidation</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                for picture in (waiting_parts, held_send, configuration_read_again):
                    with FakeFrontServer(DIST) as server:
                        picture(browser, server, width)
                print(f"look-invalidation: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-invalidation: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
