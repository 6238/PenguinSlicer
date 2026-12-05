#!/usr/bin/env python3
"""The look of the Send step with a printer, and of pairing and unpairing, beside the mockup's:
pictures of the whole panel of the mockup (docs/mockups/print-wizard, version 8, standalone, its
Printer menu set to each state) and of the built page (wizard/dist/, served by the fake front
server answering the printer's requests, set to the same states with the mockup's names) at 320,
480, 520 and 680 px, on the Send step with a sliced plate: a free printer, with the caret's menu
open; another user's print; another user's print waiting for a person; offline; no printer paired.
Then the screens the mockup never drew, the built page's alone: a printer not heard from yet, out
of the connector's reach, a state not understood, a print started at the printer, a plate sliced
for another nozzle, "Print from" (with the relay's preselection, and with a warning), a send
refused, the pairing form in the printer details (empty, and after a wrong code), and Unpair this printer with
its confirmation and while a followed print goes on. Written in pairs to
docs/orchestration/printer/look/wizard-p2-pairing-send/, with index.html, which shows each pair side
by side.

Not a test: a person looks at the pairs. The built page draws a real sliced file of two real parts,
the mockup its own fake slice, so the card's figures differ. Both pages run on Playwright's fake
clock, moved by the script; every wait is for an event.

Usage: make -C wizard look-pairing-send (builds first).
"""
import copy
import datetime
import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST, START  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402
from tests_browser.look_printer import body_of, example  # noqa: E402
from tests_browser.look_result_send import mockup_sliced, wizard_sliced  # noqa: E402

# The printer objects with a verdict on a plate: the contract's examples.
PLATE = {name: example(file) for name, file in (
    ("for_plate", "printer-free-for-plate.json"),
    ("nozzle_refused", "printer-free-for-plate-nozzle-refused.json"))}
OUT = WIZARD.parent / "docs" / "orchestration" / "printer" / "look" / "wizard-p2-pairing-send"
WIDTHS = [320, 480, 520, 680]
MOCKUP_STATES = [
    ("idle", "A free printer: the printer's name, the plate-clear line and Send with its caret"),
    ("menu", "The caret's menu open"),
    ("other_printing", "Another user's print: the busy card, Send off"),
    ("other_waiting", "Another user's print waiting for a person: the busy card with what to do at the printer"),
    ("offline", "Offline: the amber message with Download, Send off"),
    ("unpaired", "No printer paired: the message with its link to the pairing instructions, Download alone (the guide departs from the mockup here)"),
]
BUILT_ONLY = [
    ("paired", "Not heard from yet, just after pairing: the line, Send off"),
    ("unreachable", "Out of the connector's reach: the amber message"),
    ("not-understood", "A state not understood: the amber message"),
    ("at-the-printer", "A print started at the printer: the busy card with no sender"),
    ("pair-form", "The printer details with no printer paired: the pairing form"),
    ("pair-wrong", "The pairing form after a wrong code"),
    ("unpair", "The printer details of a free printer: Unpair this printer"),
    ("unpair-confirm", "Unpair's confirmation"),
    ("unpair-off", "Unpair off while a followed print goes on, with its line"),
    ("nozzle", "The plate sliced for another nozzle than the printer reports: the relay's sentence, Send off"),
    ("print-from", "Print from: the printer's filament sources, the relay's preselection checked, an empty slot"),
    ("print-from-warning", "Print from with a spool of another material chosen: its warning, Send on"),
    # last: a refusal stands until the printer can take a plate again
    ("refused", "A send refused (the printer became busy): printer delivery's sentence above the busy card"),
]


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


# ---- the mockup

def mockup_pictures(browser, width):
    page = mockup_sliced(browser, width)
    page.click("#btn-next")
    page.clock.run_for(500)
    for kind, _ in MOCKUP_STATES:
        if kind == "menu":
            page.select_option("#sc-printer", "idle")
            page.clock.run_for(300)
            page.click("#btn-do-caret")
            shoot(page, f"{width}-menu-mockup.png")
            page.keyboard.press("Escape")
            page.mouse.click(2, 2)
            continue
        page.select_option("#sc-printer", kind)
        page.clock.run_for(300)
        page.mouse.move(1, 1)
        shoot(page, f"{width}-{kind}-mockup.png")
    page.close()


# ---- the built page

def wizard_pictures(browser, server, width):
    now = START + datetime.timedelta(minutes=10)
    server.set_printer(example("printer-free.json"))
    w = wizard_sliced(browser, server, width)
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")

    def show(body):
        server.set_printer(body)
        w.run("await wizard.printerStatus.refresh();")
        # Escape out of the caret's menu leaves the focus on the caret, as it should; the
        # mockup's pictures have no focus, so neither do these
        w.run("if (document.activeElement) document.activeElement.blur();")
        w.page.mouse.move(1, 1)

    for kind, _ in MOCKUP_STATES + BUILT_ONLY:
        name = f"{width}-{kind}-wizard.png"
        if kind == "menu":
            show(body_of("idle", {}, now))
            w.page.click("#btn-do-caret")
            shoot(w.page, name)
            w.page.keyboard.press("Escape")
        elif kind == "refused":
            show(body_of("idle", {}, now))
            server.refuse("send", "delivery.printer_busy")
            server.set_printer(example("printer-busy-at-the-printer.json"))
            w.page.click("#btn-do")
            w.until("return wizard.sending.model().refusalReport !== null && wizard.sending.model().view.kind === 'busy';")
            w.page.mouse.move(1, 1)
            shoot(w.page, name)
        elif kind in ("pair-form", "pair-wrong", "unpair", "unpair-confirm", "unpair-off"):
            show(example("printer-printing-yours.json") if kind == "unpair-off"
                 else example("printer-no-printer.json") if kind.startswith("pair-") else body_of("idle", {}, now))
            w.page.click("#pstat")
            w.page.wait_for_selector("#pstat-pop:not([hidden])")
            if kind == "pair-wrong":
                w.page.fill("#pp-code", "B6MQ-DN78")
                w.page.press("#pp-code", "Enter")
                w.page.wait_for_selector("#pstat-pop .pp-error:not([hidden])")
            if kind == "unpair-confirm":
                w.page.click("#pstat-pop .pp-unpair-link")
                w.page.wait_for_selector(".confirm-pop")
            shoot(w.page, name)
            if kind == "unpair-confirm":
                w.page.keyboard.press("Escape")
            w.page.click("#pstat-pop .pp-close")
            w.page.wait_for_selector("#pstat-pop", state="hidden")
        elif kind in ("nozzle", "print-from", "print-from-warning"):
            # the status is asked with the plate on this step, so the verdict comes with it
            show(copy.deepcopy(PLATE["nozzle_refused" if kind == "nozzle" else "for_plate"]))
            if kind == "print-from-warning":
                w.page.locator("#send-printer label.source").nth(2).click()
                w.page.mouse.move(1, 1)
            shoot(w.page, name)
        else:
            # the mockup's names, and its waiting line, from look-printer's states
            show(body_of(kind, {kind: {"notes": [], "grid": {"Done": "30%", "Time left": "1 h 42 min"}}}, now))
            shoot(w.page, name)
    w.page.close()


def write_index():
    rows = []
    for width in WIDTHS:
        rows.append(f"<h2>{width} px</h2>")
        for state, says in MOCKUP_STATES + BUILT_ONLY:
            mock = f"{width}-{state}-mockup.png"
            mine = f"{width}-{state}-wizard.png"
            left = f'<img src="{mock}" alt="the mockup">' if (OUT / mock).exists() else "<p>The mockup has none.</p>"
            rows.append(f'<h3>{html.escape(says)}</h3><div class="pair"><figure>{left}<figcaption>Mockup, version 8</figcaption></figure>'
                        f'<figure><img src="{mine}" alt="the wizard"><figcaption>The wizard, as built</figcaption></figure></div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The Send step with a printer and pairing beside the mockup</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h3{font-size:14px;margin:24px 0 8px}</style></head><body>"
        "<h1>The Send step with a printer, and pairing and unpairing, beside the mockup</h1>"
        "<p>Each pair is the mockup's whole panel (left) and the built page's (right) at the same width, in the same state, "
        "on the Send step with a sliced plate. The built page draws a real sliced file of two real parts and the mockup its own "
        "fake slice, so the card's figures differ; the busy card's figures are the example files'. The mockup never drew the "
        "pairing form, Unpair this printer or a refused send. Made by <code>make -C wizard look-pairing-send</code>.</p>"
        + "".join(rows) + "</body></html>",
        encoding="utf-8")


def main():
    with sync_playwright() as playwright, FakeFrontServer(DIST, printer=True) as server:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                mockup_pictures(browser, width)
                wizard_pictures(browser, server, width)
                print(f"look-pairing-send: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-pairing-send: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
