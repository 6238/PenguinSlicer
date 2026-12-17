#!/usr/bin/env python3
"""The look of the printer choice beside the mockup "before other Onshape groups": pictures of the
Settings step (its Filament, Printer, Nozzle and Profile, a printer's menu open, no printer), the
Send step's printer choice and its lines (several printers, the menu open, a printer type with no
High Flow nozzle, a printer type for download), the Layout step's line of figures and its line
after Lay out for, and the printer-status icon with its details for several printers and for none,
each of the built page (wizard/dist/, served by the fake front server with the printer's requests,
its printers list a stage 2 front server's) at 320 and 640 px, written to
docs/orchestration/before-other-teams/look/printer-choice/ with index.html, which shows each beside
the mockup's own picture of the nearest screen (docs/mockups/before-other-groups/screens/).

Not a test: a person looks at the pairs, and nothing passes or fails. Each step waits on an event,
never on a duration; the page's clock is moved only to draw frames.

Usage: make -C wizard look-printer-choice (builds first).
"""
import copy
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, Wizard  # noqa: E402
from tests_browser import fake_front_server  # noqa: E402
from tests_browser.fake_front_server import (  # noqa: E402
    FakeFrontServer, built_in_default_answer, printers_example,
)
from tests_browser.test_parts_step import choose  # noqa: E402
from tests_browser.test_preview_step import PARTS  # noqa: E402
from tests_browser.test_result_send import sliced_stream  # noqa: E402

ROOT = WIZARD.parent
OUT = ROOT / "docs" / "orchestration" / "before-other-teams" / "look" / "printer-choice"
MOCKUP = ROOT / "docs" / "mockups" / "before-other-groups" / "screens"
WIDTHS = [320, 640]
HEIGHT = 720
X1C = {"printer": "Bambu Lab X1 Carbon 0.6 nozzle", "nozzle_flow": "high_flow"}
HF6 = {"diameter_mm": 0.6, "flow": "high_flow"}
NONE = {"printers": [], "connectors": [], "additions": [], "removed": []}


def several():
    """printers.json with a second H2S on the other printer connector and an A1 (named last, so that
    a plate starts on an H2S, the only printer type the fake catalog's filaments fit)."""
    body = printers_example("printers.json")
    shop = next(p for p in body["printers"] if p["name"] == "Shop H2S")
    garage = copy.deepcopy(shop)
    garage.update(id="p0c6f2a8e4d19b735", name="Garage H2S", serial_end="7Q2X", last_print=None,
                  printer_connector={"id": body["connectors"][0]["id"], "name": body["connectors"][0]["name"]})
    a1 = copy.deepcopy(shop)
    a1.update(id="p3d8b0f6a21e7c94d", name="Workshop A1", serial_end="2B9C", model="Bambu Lab A1", last_print=None,
              nozzle={"diameter_mm": 0.4, "flow": "standard"}, nozzles=[{"diameter_mm": 0.4, "flow": "standard"}])
    body["printers"] = [a1, garage] + body["printers"]
    return body


def with_x1c_fits():
    """The fake's catalog entries with every filament fitting the X1 Carbon too, so that a printer
    type for download can be chosen."""
    entries = fake_front_server.catalog_entries_for

    def fits(request):
        answer = entries(request)
        for f in answer["filaments"]:
            for p in f["profiles"]:
                p["fits"] = p["fits"] + [X1C]
        # its row of layers, the H2S's of the same nozzle (the fake's table has none of its own)
        h2s = answer["layers"].get("Bambu Lab H2S 0.6 nozzle")
        if h2s:
            answer["layers"][X1C["printer"]] = h2s
        return answer
    return fits


def with_x1c_row():
    """The fake's table with an X1 Carbon of a 0.6 mm High Flow nozzle, the nozzle a plate starts
    on, so that choosing it for download keeps the nozzle chosen."""
    table = fake_front_server.settings_table_2

    def rows():
        answer = table()
        answer["catalog"]["printers"].append({
            "name": X1C["printer"], "nozzle_flow": "high_flow", "model": "Bambu Lab X1 Carbon", "nozzle_diameter_mm": 0.6,
            "usable_area": [[0, 0], [256, 0], [256, 256], [0, 256]], "usable_height": 250, "offered": True})
        return answer
    return rows


def setup(server, printers):
    server.script("GET", "/api/printers", *[(200, printers)] * 400)
    answer = built_in_default_answer()
    answer["configuration"]["download_printers"] = [X1C]
    server.configuration_new = answer


def listed(w):
    w.until("return wizard.store.get().printers !== null && wizard.store.get().plate.target !== undefined && wizard.store.get().plate.target !== null;")


def settings_step(w, width):
    listed(w)
    w.set({"step": "settings"})
    w.page.wait_for_selector("#p-filament")


def settings_printer_open(w, width):
    settings_step(w, width)
    w.page.click("#p-printer")
    w.page.wait_for_selector("#p-printer ~ .pick-list:not([hidden])")


def sliced(w):
    """One spacer on the plate, sliced, on the Send step."""
    sliced_stream(w.server)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    listed(w)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send' && document.querySelector('#send-printer-choice') !== null;")


def send_step(w, width):
    sliced(w)


def send_menu(w, width):
    sliced(w)
    w.page.click("#send-printer-choice")
    w.page.wait_for_selector("#send-summary .pick-list:not([hidden])")


def pick(w, name):
    w.page.click("#send-printer-choice")
    w.page.locator("#send-summary .pick-item", has_text=name).first.click()


def send_no_high_flow(w, width):
    sliced(w)
    pick(w, "Workshop A1")
    w.until("return document.querySelector('section.step[data-step=send]').textContent.includes('has no High Flow nozzle');")


def send_download(w, width):
    sliced(w)
    pick(w, "Bambu Lab X1 Carbon")
    w.until("return document.querySelector('section.step[data-step=send]').textContent.includes('Bambu Lab X1 Carbon');")


def layout_line(w, width):
    listed(w)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 1 && wizard.layout.model().status.ok;")


def layout_laid_out_for(w, width):
    layout_line(w, width)
    target = w.run("return wizard.store.get().plate.target;")
    w.run("wizard.store.set({ plate: { laidOutFor: { name: 'Bambu Lab X1 Carbon', fromName: arg.name, from: { target: arg, nozzle: wizard.store.get().plate.nozzle } } } });", target)
    # the step is drawn at most once a frame of the page's clock
    for _ in range(400):
        if w.run("return document.querySelector('section.step[data-step=layout]').textContent.includes('Laid out for');"):
            return
        w.page.clock.run_for(16)
    raise AssertionError("the Layout step never drew its line")


def icon(w, width):
    listed(w)
    w.page.wait_for_selector("#pstat .ptext")


def icon_details(w, width):
    icon(w, width)
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop .pp-row-btn")


def icon_none(w, width):
    listed(w)
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop .pp-how-to-pair")


def icon_none_pair(w, width):
    icon_none(w, width)
    w.page.click("#pstat-pop .pp-how-to-pair")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-task-button")


# (name, the mockup's nearest picture, what it shows, the printers list, reach)
SCREENS = [
    ("settings", "several-settings", "The Settings step: Filament, Printer, Nozzle and Profile, the quiet line", several, settings_step),
    ("settings-printer-open", "several-settings-printer-open", "The Settings step with the Printer menu open", several, settings_printer_open),
    ("settings-none", "none-settings", "The Settings step with no printer: Printer type and its line", lambda: NONE, settings_step),
    ("send", "several-send-free", "The Send step's printer choice with the nozzle's lines", several, send_step),
    ("send-menu", "several-send-menu", "The Send step's printer choice, its menu open", several, send_menu),
    ("send-no-hf", "several-send-no-hf", "A printer type with no High Flow nozzle chosen: its line, Change settings and Go back", several, send_no_high_flow),
    ("send-download", "several-send-download", "A printer type for download of another plate size chosen: the page moves the parts at once and slices again on the Preview step (unit 2J2's record, doubts)", several, send_download),
    ("layout-line", "several-layout-line", "The Layout step's line of figures, the sizes only", several, layout_line),
    ("layout-laid-out-for", "several-layout-redrawn", "The Layout step after Lay out for: its line and Go back", several, layout_laid_out_for),
    ("icon", "several-settings", "The printer-status icon for several printers (the mockup's header)", several, icon),
    ("icon-details", None, "The printer details for several printers: a row a printer", several, icon_details),
    ("icon-none", "none-icon-none", "No printer: the details with How to pair a printer", lambda: NONE, icon_none),
    ("icon-none-pair", "none-icon-none-pair", "How to pair a printer pressed: the task Add a printer connector", lambda: NONE, icon_none_pair),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fake_front_server.catalog_entries_for = with_x1c_fits()
    fake_front_server.settings_table_2 = with_x1c_row()
    rows = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for name, mockup, what, printers, reach in SCREENS:
                for width in WIDTHS:
                    with FakeFrontServer(DIST, printer=True) as server:
                        setup(server, printers())
                        context = browser.new_context()
                        page = context.new_page()
                        page.set_default_timeout(60_000)    # a hang guard on each wait for an event
                        w = Wizard(page, server, width, HEIGHT)
                        reach(w, width)
                        page.clock.run_for(50)              # frames for what was just drawn
                        picture = f"{name}-{width}.png"
                        page.screenshot(path=str(OUT / picture), clip={"x": 0, "y": 0, "width": width, "height": HEIGHT})
                        context.close()
                    theirs = MOCKUP / f"{mockup}-{width}.png" if mockup else None
                    rows.append((name, what, width, picture, theirs if theirs and theirs.exists() else None))
        finally:
            browser.close()
    write_index(rows)
    print(f"look-printer-choice: wrote {len(rows)} pictures and index.html to {OUT}")


def write_index(rows):
    cells = []
    for name, what, width, picture, theirs in rows:
        mockup = (f'<img src="{html.escape(str(Path("../../../../mockups/before-other-groups/screens") / theirs.name))}" alt="the mockup">'
                  if theirs else "<p>The mockup draws no picture of this screen.</p>")
        cells.append(f"<section><h2>{html.escape(name)} at {width} px</h2><p>{html.escape(what)}</p>"
                     f'<div class="pair"><figure><img src="{html.escape(picture)}" alt="the built page"><figcaption>Built</figcaption></figure>'
                     f"<figure>{mockup}<figcaption>Mockup</figcaption></figure></div></section>")
    page = ("<!doctype html><meta charset=utf-8><title>The printer choice beside the mockup</title>"
            "<style>body{font:14px system-ui;margin:16px} .pair{display:flex;gap:16px;align-items:flex-start} "
            "img{border:1px solid #ccc} figure{margin:0}</style>"
            "<h1>The printer choice beside the mockup</h1>" + "".join(cells))
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
