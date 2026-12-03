#!/usr/bin/env python3
"""Pictures of the screens the owner's phase 2 review changed on the Parts step, the Settings step
and in advanced settings (feedback items 1 to 9 and 27), at 320 and 680 px: the built page
(wizard/dist/, served by the fake front server), whole panel, written to
docs/orchestration/phase-2-feedback/look/panel-1/ with an index.html that shows each state at both
widths. The README.md beside them, written by hand, says what each shows.

Not a test: a person looks at them. Each step waits on an event, never on a duration.

Usage: make -C wizard look-panel-feedback (builds first).
"""
import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer, example  # noqa: E402
from tests_browser.test_parts_step import box_stl  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "phase-2-feedback" / "look" / "panel-1"
REAL_TABLE = WIZARD.parent / "slice" / "src" / "penguin_slice" / "settings" / "table.json"
NOT_OFFERED = {"sparse_infill_rotate_template", "solid_infill_rotate_template", "extra_solid_infills", "notes"}
WIDTHS = [320, 680]
HEIGHT = 760
FRAMES = "await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));"
STATES = [
    ("parts-holds", "The Parts step: the two messages that hold the user, in one style at the top (items 2, 3)"),
    ("remove-all", "Remove all parts and its confirmation (item 1)"),
    ("settings-step", "The Settings step: one column of menus, at most 480 px, each chevron with room (items 4, 5, 6)"),
    ("settings-changed", "Two changes: the caution, the changes box and its Advanced settings button (items 4, 9)"),
    ("advanced-top", "Advanced settings opened on the real table less the four not offered (items 8, 9, 27)"),
    ("advanced-scrolled", "Advanced settings scrolled into Speed: the section's name pinned, every control on one right edge (items 7, 8)"),
    ("layout-holds", "The Layout step: its red message under the toolbar, above the view, in the Parts step's style (item 2)"),
    ("layout-beside", "The Layout step: an instance laid down with no free spot left waits beside the plate, and a red message says why Next is held (item 2)"),
]


def new_page(browser):
    page = browser.new_page()
    page.set_default_timeout(10_000)            # a bound on each wait for an event
    return page


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.mouse.move(1, 1)
    page.evaluate("() => { if (!document.activeElement.closest('.confirm-pop')) document.activeElement.blur(); }")
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


def real_table():
    table = json.loads(REAL_TABLE.read_text(encoding="utf-8"))
    table["settings"] = [s for s in table["settings"] if s["name"] not in NOT_OFFERED]
    return table


def choose(w, files):
    w.page.set_input_files("#f-upload", [{"name": n, "mimeType": "application/octet-stream", "buffer": b} for n, b in files])


def settled(w, count):
    w.until(f"return wizard.parts.rows().length === {count} && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")


def parts_pictures(browser, server, width):
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    choose(w, [(f"Part {i + 1}.stl", box_stl(f"part {i}".encode())) for i in range(25)])
    settled(w, 25)
    first = w.page.locator("#parts-list .part-qty").nth(0)
    first.fill("130")
    first.press("Tab")
    choose(w, [("Gusset Plate.stl", box_stl(b"gusset"))])
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 2;")
    w.run("document.getElementById('wiz-body').scrollTop = 0;")
    shoot(page, f"{width}-parts-holds.png")
    page.close()

    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    choose(w, [("Outer Clamp.stl", box_stl(b"clamp", (40.0, 20.0, 6.0))),
               ("Elevator Block Carriage.stl", box_stl(b"carriage", (60.0, 30.0, 12.0))),
               ("Elevator Block Top.stl", box_stl(b"top", (60.0, 30.0, 8.0)))])
    settled(w, 3)
    w.page.click("section.step[data-step=parts] .remove-all .btn")
    w.page.wait_for_selector(".confirm-pop")
    shoot(page, f"{width}-remove-all.png")
    page.close()


def settings_pictures(browser, server, width):
    table = real_table()
    config = example("configuration-default.json")
    answer = (200, {"configuration": config, "source": "group", "name": "6238 (Popcorn Penguins)", "revision": "r1"})
    server.script("GET", "/api/configuration", answer, answer, answer)
    server.script("GET", "/api/settings-table", (200, table), (200, table), (200, table))
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    choose(w, [("Gusset Plate.stl", box_stl(b"gusset", (50.8, 50.8, 6.35)))])
    settled(w, 1)
    w.page.click("#stepbar li[data-step=settings]")
    w.page.wait_for_selector("section.step[data-step=settings]:not([hidden])")
    w.until("return document.querySelector('#p-filament').options.length > 0;")
    shoot(page, f"{width}-settings-step.png")
    w.page.select_option("#ov-walls", "5")
    w.page.select_option("#ov-infill", "20%")
    shoot(page, f"{width}-settings-changed.png")
    w.page.click("#adv-effect-btn")
    w.page.wait_for_selector("#advanced:not([hidden])")
    w.page.wait_for_selector("#advanced.wide" if width >= 480 else "#advanced:not(.wide)", state="attached")
    if width >= 480:
        w.page.click("#adv-tab-Strength")
    w.run("document.activeElement.blur();")
    shoot(page, f"{width}-advanced-top.png")
    if width >= 480:
        w.page.click("#adv-tab-Speed")
        pinned = ".adv-col-top"
    else:
        for section in ("Quality", "Strength"):
            w.page.click(f"#adv-sec-{section}")
        pinned = "#adv-sec-Speed"
    # scrolled deep into Speed, its first rows 300 px above the list's top, so that the section's
    # heading (below 480 px) or the column's (from 480 px) is pinned over rows that scroll under it
    w.run("const l = document.querySelector('#adv-body .adv-list'); const r = document.querySelector('#adv-row-initial_layer_speed');"
          " l.scrollTop += r.getBoundingClientRect().top - l.getBoundingClientRect().top + 300;")
    gap =w.run("const l = document.querySelector('#adv-body .adv-list').getBoundingClientRect();"
                " const h = document.querySelector(arg).getBoundingClientRect(); return h.top - l.top;", pinned)
    initial = w.run("const l = document.querySelector('#adv-body .adv-list').getBoundingClientRect();"
                    " return document.querySelector('#adv-row-initial_layer_speed').getBoundingClientRect().top - l.top;")
    if abs(gap) > 0.5 or initial > -100:
        raise SystemExit(f"look-panel-feedback: {pinned} is not pinned at {width} px (gap {gap}, first row at {initial})")
    w.run("document.activeElement.blur();")
    shoot(page, f"{width}-advanced-scrolled.png")
    page.close()


def layout_pictures(browser, server, width):
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    choose(w, [("Outer Clamp.stl", box_stl(b"clamp", (40.0, 20.0, 6.0))),
               ("Gusset Plate.stl", box_stl(b"gusset", (50.8, 50.8, 6.35)))])
    settled(w, 2)
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle();")
    w.run("const [a, b] = wizard.layout.model().instances; const ad = a.bounds[3] - a.bounds[1], bd = b.bounds[3] - b.bounds[1]; "
          "wizard.layout.place([{ id: b.id, x: a.x, y: a.y + ad / 2 + bd / 2 + 2 }]); await wizard.layout.endDrag();")
    w.run("await wizard.layout.idle();")
    w.page.wait_for_selector("#layout-errors .msg.error")
    w.run(f"wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")
    w.run("document.getElementById('wiz-body').scrollTop = 0;")
    shoot(page, f"{width}-layout-holds.png")
    page.close()

    # an instance laid down on a face with no free spot left: it waits beside the plate, no problem
    # names it, and its own red message says why Next is held, above the amber note
    page = new_page(browser)
    w = Wizard(page, server, width=width, height=HEIGHT, fake_clock=False)
    w.run("wizard.store.set({configName: '6238 (Popcorn Penguins)'});")
    w.page.check("#upload-units input[value=mm]")
    choose(w, [("Slab.stl", box_stl(b"slab", (10.0, 250.0, 200.0)))])
    settled(w, 1)
    w.run("wizard.parts.setQuantity(wizard.parts.rows()[0].key, 2);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layoutStep.view() && wizard.layout.model().instances.length === 2 && wizard.layout.model().instances.every((i) => i.bounds);")
    w.run("await wizard.layout.idle(); wizard.layout.selectAll(); await wizard.layout.model().link.run(); await wizard.layout.idle();")
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place([{ id: arg[0], x: 170, y: 160 }, { id: arg[1], x: 240, y: 160 }]); "
          "await wizard.layout.endDrag(); await wizard.layout.idle();", ids)
    w.run("await wizard.layout.layOnNormal(arg, [-1, 0, 0]); await wizard.layout.idle(); wizard.layout.select([], 'set');", ids[1])
    w.page.wait_for_selector("#layout-errors .msg.error")
    w.run(f"wizard.layoutStep.view().invalidate(); {FRAMES} {FRAMES}")
    w.run("document.getElementById('wiz-body').scrollTop = 0;")
    shoot(page, f"{width}-layout-beside.png")
    page.close()


def write_index():
    rows = []
    for state, says in STATES:
        cells = "".join(f'<figure><img src="{width}-{state}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{state}.png").exists())
        rows.append(f'<h2>{html.escape(says)}</h2><div class="pair">{cells}</div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The owner's phase 2 review: the panel</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h2{font-size:15px;margin:28px 0 8px}</style></head><body>"
        "<h1>The owner's phase 2 review: the Parts step, the Settings step and advanced settings</h1>"
        "<p>The built page at 320 and 680 px. Made by <code>make -C wizard look-panel-feedback</code>.</p>"
        + "".join(rows) + "</body></html>", encoding="utf-8")


def main():
    with sync_playwright() as playwright, FakeFrontServer(DIST) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                parts_pictures(browser, server, width)
                settings_pictures(browser, server, width)
                layout_pictures(browser, server, width)
                print(f"look-panel-feedback: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-panel-feedback: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
