#!/usr/bin/env python3
"""Pictures of the screens the final review's round 1 for the wizard changed, at 320 and 680 px:
the Layout step's status line at the top in the red message's style with the red messages under
the view (after a drag, while a drag is held, and the messages brought into sight), the line that
the plate was not sliced, and the Parts step's red message kept in sight over a scrolled list. The
built page (wizard/dist/, served by the fake front server), whole panel, written to
docs/orchestration/phase-2-feedback/look/wizard-r1/ with an index.html that shows each state at
both widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-wizard-r1 (builds first).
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
from tests_browser.test_parts_step import box_stl  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "wizard-r1"
WIDTHS = [320, 680]
HEIGHT = 760
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
STATES = [
    ("layout-problem", "Layout: two instances too close after a drag; the status line at the top in the red message's style, the view where it was, the red message under the view"),
    ("layout-held", "Layout: the same while the drag is still held; the words at the top and under the view already say it"),
    ("layout-messages", "Layout: a click on the red status line brings the messages under the view into sight"),
    ("layout-fixed", "Layout: Arrange pressed; the status line green, the same height, and \"Arranged 3 instances.\" under the view"),
    ("layout-not-sliced", "Layout: back from the Preview step on a plate the check holds; \"Not sliced: the layout needs a change first.\" with the red message"),
    ("parts-scrolled", "Parts: eight parts, the list scrolled to its end and the last quantity raised to 150; the red message stays in sight at the top"),
]


def new_page(browser):
    page = browser.new_page()
    page.set_default_timeout(10_000)            # a bound on each wait for an event
    return page


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def plate_at(w, x, y):
    return w.run("return wizard.layoutStep.view().plateAt(arg[0], arg[1]);", [x, y])


def layout_pictures(browser, server, width):
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": "Spacer.stl", "mimeType": "application/octet-stream",
                                          "buffer": (PARTS / "spacer.stl").read_bytes()}])
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.run("wizard.parts.setQuantity(wizard.parts.rows()[0].key, 3);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 3 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle(); wizard.layoutStep.view().topView(); " + FRAMES)
    a, b, _c = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    # held: pressed on b and moved onto a, not let go
    start = plate_at(w, b["x"], b["y"])
    end = plate_at(w, a["x"] + 20, a["y"] + 5)
    page.mouse.move(start["x"], start["y"])
    page.mouse.down()
    for k in range(1, 9):
        page.mouse.move(start["x"] + (end["x"] - start["x"]) * k / 8, start["y"] + (end["y"] - start["y"]) * k / 8)
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run(FRAMES + " wizard.layoutStep.view().invalidate(); " + FRAMES)
    shoot(page, f"{width}-layout-held.png")
    page.mouse.up()
    w.run("await wizard.layout.idle(); wizard.layoutStep.view().invalidate(); " + FRAMES)
    page.mouse.move(1, 1)
    shoot(page, f"{width}-layout-problem.png")
    w.run("document.querySelector('#layout-alert').click(); wizard.layoutStep.view().invalidate(); " + FRAMES)
    shoot(page, f"{width}-layout-messages.png")
    w.run("document.querySelector('#btn-arrange').click();")
    w.until("return wizard.layout.model().problems.length === 0 && wizard.layout.model().notes.length === 1;")
    w.run("await wizard.layout.idle(); document.getElementById('wiz-body').scrollTop = 0; wizard.layoutStep.view().invalidate(); " + FRAMES)
    shoot(page, f"{width}-layout-fixed.png")
    # back from the Preview step: the line that the plate was not sliced, beside the problem
    a, b, _c = w.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    w.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag(); await wizard.layout.idle(); "
          "wizard.layout.notSliced('Not sliced: the layout needs a change first.');", [b["id"], a["x"] + 8, a["y"] + 4])
    w.until("return wizard.layout.model().problems.length === 1;")
    w.run(FRAMES + " document.getElementById('wiz-body').scrollTop = 0; document.querySelector('#layout-alert').click(); "
          "wizard.layoutStep.view().invalidate(); " + FRAMES)
    shoot(page, f"{width}-layout-not-sliced.png")
    page.close()


def parts_picture(browser, server, width):
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    w.page.set_input_files("#f-upload", [{"name": f"Part {n + 1}.stl", "mimeType": "application/octet-stream",
                                          "buffer": box_stl(f"p{n}".encode())} for n in range(8)])
    w.until("return wizard.parts.rows().length === 8 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.run("const b = document.getElementById('wiz-body'); b.scrollTop = b.scrollHeight;")
    last = page.locator("#parts-list .part-qty").nth(7)
    last.fill("150")
    last.press("Tab")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    w.run("document.activeElement && document.activeElement.blur(); " + FRAMES)
    page.mouse.move(1, 1)
    shoot(page, f"{width}-parts-scrolled.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The final review, round 1: the wizard</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The final review, round 1: the wizard's changed screens</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-wizard-r1</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                with FakeFrontServer(DIST) as server:
                    layout_pictures(browser, server, width)
                with FakeFrontServer(DIST) as server:
                    parts_picture(browser, server, width)
                print(f"look-wizard-r1: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-wizard-r1: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
