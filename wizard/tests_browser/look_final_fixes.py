#!/usr/bin/env python3
"""The look of the screens the final review's fixes changed (batch printer-fixes-wizard), beside the
mockup's nearest screen: pictures of the whole panel of the mockup (docs/mockups/print-wizard,
version 8, standalone) and of the built page (wizard/dist/, served by the fake front server
answering the printer's requests, its delivery job's stream fed report by report) at 320 and 680
px: the wait after the upload (bar full, "The file is on the printer."), the print card just after a
restart of the front server (its last figures kept), the Send step of a plate while the user's
other plate prints (the busy card in the user's own words), the Send step after Unpair (no
last-print note), and the Send step of a new pairing with a printer named "Bambu Lab printer"
(Send alone at 320 px, no "Last print finished" line of the earlier pairing in the details).
Written in pairs to docs/orchestration/printer/look/final-fixes/, with index.html, which shows
each pair side by side.

Not a test: a person looks at the pairs. The built page draws a real sliced file of two real parts
and the example files' figures, the mockup its own fake slice and its clock-driven print, so the
figures and the times differ. Both pages run on Playwright's fake clock, moved by the script; every
wait is for an event.

Usage: make -C wizard look-final-fixes (builds first).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

from tests_browser.conftest import DIST  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402
from tests_browser.look_preview_step import run_until  # noqa: E402
from tests_browser.look_print_card import mockup_sent, state_text  # noqa: E402
from tests_browser.look_printer import example  # noqa: E402
from tests_browser.look_result_send import mockup_sliced, wizard_sliced  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "printer" / "look" / "final-fixes"
WIDTHS = [320, 680]
# (the built page's screen, what it shows, how the mockup's nearest screen is reached)
SCREENS = [
    ("after-upload", "The wait after the upload: the bar full at 100%, \"The file is on the printer.\" before printer "
     "delivery's words (the mockup: its plate on its way)", ("card", "Sending to")),
    ("restart", "Just after a restart of the front server: the print card keeps its last figures (the mockup: printing)",
     ("card", "Printing")),
    ("other-plate", "The Send step of a plate while the user's other plate prints, sent from another tab: the busy card "
     "in the user's own words (the mockup: another user's print)", ("printer", "other_printing")),
    ("unpaired", "The Send step after Unpair: no last-print note above the message (the mockup: no printer paired)",
     ("printer", "unpaired")),
    ("repaired", "Paired again with a printer named \"Bambu Lab printer\": Send alone where the whole label does not fit, "
     "no note of the earlier pairing's print (the mockup: a free printer)", ("printer", "idle")),
    ("repaired-details", "The printer details then: no \"Last print finished\" line of the earlier pairing's print", None),
]


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


# ---- the mockup

def mockup_pictures(browser, width):
    page = mockup_sent(browser, width)
    for screen, _, how in SCREENS:
        if how and how[0] == "card":
            run_until(page, f"{state_text(page)}.startsWith({how[1]!r})", step=100)
            shoot(page, f"{width}-{screen}-mockup.png")
    page.close()
    page = mockup_sliced(browser, width)
    page.click("#btn-next")
    page.clock.run_for(500)
    for screen, _, how in SCREENS:
        if how and how[0] == "printer":
            page.select_option("#sc-printer", how[1])
            page.clock.run_for(300)
            page.mouse.move(1, 1)
            shoot(page, f"{width}-{screen}-mockup.png")
    page.close()


# ---- the built page

PRINTING = example("printer-delivery-printing.json")["progress"]
DONE = example("printer-delivery-done.json")["progress"]
KEPT = {"slice": "3f9a1c2b", "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200}
FIGURES_OFF = dict(percent=None, layer=None, total_layers=None, remaining_min=None, expected_s=None,
                   fraction=None, printer_stage=None, printer_stage_label=None)


def wizard_pictures(browser, server, width):
    server.set_printer(example("printer-free.json"))
    w = wizard_sliced(browser, server, width)
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")

    def still():
        w.run("if (document.activeElement) document.activeElement.blur();")
        w.page.mouse.move(1, 1)

    def status(body):
        server.set_printer(body)
        w.run("await wizard.printerStatus.refresh();")

    def feed(delivery, report, until):
        server.feed_delivery(delivery, {**report, "job": delivery})
        w.until(until)
        still()

    def yours(state, **current):
        body = example("printer-printing-yours.json")
        body["printer"]["state"] = state
        body["printer"]["current"].update(current)
        return body

    w.until("return !document.getElementById('btn-do').disabled;")
    w.page.click("#btn-do")
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    delivery = w.run("return wizard.printing.model().card.id;")
    off = dict(percent=None, layer=None, total_layers=None, remaining_min=None, delivery=delivery)
    status(yours("sending", **off))
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 6, "stage": "uploading", "stage_label": "Sending the file to the printer",
                    "bytes_sent": 9437184, "bytes_total": 9437184},
         "return document.querySelector('#send-live .pc-pct')?.textContent === '100%';")
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 7, "stage": "waiting_for_printer",
                    "stage_label": "Waiting for the printer to answer"},
         "return document.querySelector('#send-live .pc-stage')?.textContent.startsWith('The file is on the printer.');")
    shoot(w.page, f"{width}-after-upload-wizard.png")
    status(yours("printing", delivery=delivery))
    feed(delivery, {**PRINTING, "sequence": 57}, "return document.querySelector('#send-live .pc-pct')?.textContent === '38%';")
    # waiting for a person when the front server restarts: the relay rebuilds it as `printing`
    # with none of the printer's word, which the card's head shows
    feed(delivery, {**PRINTING, "sequence": 60, "stage": "waiting_for_person", "stage_label": "The printer is waiting for someone",
                    "printer_stage": "paused_filament_runout", "waiting_for": "paused_filament_runout",
                    "waiting_label": "Filament ran out", "at_the_printer": "Load new filament, then resume the print on the printer's screen."},
         "return document.querySelector('#send-live .print-card.waiting') !== null;")
    server.restart(50)
    w.until("return document.querySelector('#send-live .pc-state')?.textContent === 'Printing';")
    still()
    shoot(w.page, f"{width}-restart-wizard.png")
    finished = example("printer-free.json")
    finished["printer"]["last_print"].update(sender={"name": "Alex Chen", "you": True}, delivery=delivery,
                                             ended_at=w.run("return new Date().toISOString();"))
    server.set_printer(finished)
    feed(delivery, {**DONE, "sequence": 141, "sliced_file_kept": KEPT},
         "return document.querySelector('#send-live .print-card') === null && !document.getElementById('last-print').hidden;")
    # the user's other plate, sent from another tab, prints: this page never followed it
    other = yours("printing", delivery="jfeedbeef")
    status(other)
    w.until("return document.querySelector('#send-printer .busy-card .bc-title') !== null;")
    still()
    shoot(w.page, f"{width}-other-plate-wizard.png")
    w.page.clock.run_for(60_000)
    status(example("printer-unpaired.json"))
    w.until("return document.getElementById('last-print').hidden;")
    still()
    shoot(w.page, f"{width}-unpaired-wizard.png")
    w.page.clock.run_for(60_000)
    finished["printer"]["name"] = "Bambu Lab printer"
    status(finished)
    w.until("return !document.getElementById('btn-do').disabled;")
    still()
    shoot(w.page, f"{width}-repaired-wizard.png")
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-repaired-details-wizard.png")
    w.page.close()


def write_index():
    rows = []
    for width in WIDTHS:
        rows.append(f"<h2>{width} px</h2>")
        for screen, says, _ in SCREENS:
            mock = f"{width}-{screen}-mockup.png"
            mine = f"{width}-{screen}-wizard.png"
            left = f'<img src="{mock}" alt="the mockup">' if (OUT / mock).exists() else "<p>The mockup has none.</p>"
            rows.append(f'<h3>{html.escape(says)}</h3><div class="pair"><figure>{left}<figcaption>Mockup, version 8</figcaption></figure>'
                        f'<figure><img src="{mine}" alt="the wizard"><figcaption>The wizard, as built</figcaption></figure></div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The final review's fixes beside the mockup</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h3{font-size:14px;margin:24px 0 8px}</style></head><body>"
        "<h1>The wizard's printer half after the final review's fixes, beside the mockup</h1>"
        "<p>Each pair is the mockup's whole panel (left), at its nearest screen, and the built page's (right) at the same "
        "width. The mockup never drew these screens as such; the built page shows the example files' figures and the mockup "
        "its own clock-driven print, so the figures and times differ. Made by <code>make -C wizard look-final-fixes</code>.</p>"
        + "".join(rows) + "</body></html>",
        encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                mockup_pictures(browser, width)
                with FakeFrontServer(DIST, printer=True) as server:
                    wizard_pictures(browser, server, width)
                print(f"look-final-fixes: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-final-fixes: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
