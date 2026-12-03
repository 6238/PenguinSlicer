#!/usr/bin/env python3
"""Pictures of the screens the final review's round 3 for the wizard changed, at 320 and 680 px:
the Layout step with two instances too close, before a click on the Preview tab, and after it,
with the panel line drawn over the top of the step (the header and the view where they were),
and the same line with a reason of several lines. The built page (wizard/dist/, served by the fake front server), whole panel, written to
docs/orchestration/phase-2-feedback/look/wizard-r3/ with an index.html that shows each state at
both widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-wizard-r3 (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402
from tests_browser.test_layout_step import PARTS  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "wizard-r3"
WIDTHS = [320, 680]
HEIGHT = 760
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
STATES = [
    ("layout-held-before", "Layout: two instances too close, before the click on the Preview tab"),
    ("layout-held-line", "Layout: after the click on the Preview tab, the panel line drawn over the top of the step; the header, the status line and the view where they were"),
    ("layout-held-long", "Layout: the same line with a reason of three lines, still over the step, nothing under it moved"),
]


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def part(name):
    return {"name": f"{name.capitalize()}.stl", "mimeType": "application/octet-stream", "buffer": (PARTS / f"{name}.stl").read_bytes()}


def pictures(browser, server, width):
    page = browser.new_page()
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [part("spacer"), part("bracket")])
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle(); wizard.layoutStep.view().topView(); " + FRAMES)
    a, b = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag(); await wizard.layout.idle();", [b["id"], a["x"] + 2, a["y"] + 2])
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run("await wizard.layout.idle(); wizard.layoutStep.view().invalidate(); " + FRAMES)
    page.mouse.move(1, 1)
    shoot(page, f"{width}-layout-held-before.png")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return !document.querySelector('#step-why').hidden;")
    w.run("wizard.layoutStep.view().invalidate(); " + FRAMES)
    page.mouse.move(1, 1)
    shoot(page, f"{width}-layout-held-line.png")
    w.run("const p = document.querySelector('#step-why'); p.textContent = p.textContent + ' ' + p.textContent; " + FRAMES)
    shoot(page, f"{width}-layout-held-long.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The final review, round 3: the wizard</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The final review, round 3: the wizard's changed screens</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-wizard-r3</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                with FakeFrontServer(DIST) as server:
                    pictures(browser, server, width)
                print(f"look-wizard-r3: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-wizard-r3: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
