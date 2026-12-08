#!/usr/bin/env python3
"""The look of the Send step after Send beside the mockup's: pictures of the whole panel of the
mockup (docs/mockups/print-wizard, version 8, standalone, a plate sent to a free printer, its armed
errors for a print that waits for a person and one that fails) and of the built page (wizard/dist/,
served by the fake front server answering the printer's requests, its delivery job's stream fed
report by report) at 320, 480, 520 and 680 px: the print card while the plate is on its way with
Cancel sending, starting, heating, printing, waiting for a person, failed with Send back under the
plate-clear line, and the last-print note after a print that finished. Then the screens the mockup
never drew, the built page's alone: the plate halfway uploaded, a print gone quiet with Stop
following, its confirmation, Stop print's question, "Stopping…" and a print stop that lapsed, a
cancel answered too late, Stop following in the printer details, and
a returning page's "Back where you were". Written in pairs to
docs/orchestration/printer/look/wizard-p3-after-send-quiet-last-print-whole/, with index.html,
which shows each pair side by side.

Not a test: a person looks at the pairs. The built page draws a real sliced file of two real parts
and the example files' figures, the mockup its own fake slice and its clock-driven print, so the
figures and the times differ. Both pages run on Playwright's fake clock, moved by the script; every
wait is for an event.

Usage: make -C wizard look-print-card (builds first).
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
from tests_browser.look_printer import example  # noqa: E402
from tests_browser.look_result_send import mockup_sliced, wizard_sliced  # noqa: E402

OUT = WIZARD.parent / "docs" / "orchestration" / "printer" / "look" / "wizard-p3-after-send-quiet-last-print-whole"
WIDTHS = [320, 480, 520, 680]
MOCKUP_STATES = [
    ("sending", "On its way: the print card with Sending lit, Cancel sending, the button off saying Sending…", "Sending to"),
    ("starting", "Starting: no Cancel sending from the moment the start is allowed", "Starting the print"),
    ("heating", "Heating in the mockup, Preparing in the built page: the button saying Preparing…", "Heating the bed"),
    ("printing", "Printing: the figures, the button saying Printing…", "Printing"),
    ("waiting", "Waiting for a person: the card amber, the printer's own sentence with its code, then what to do at the printer", "Waiting for a person"),
    ("failed", "Failed: no card, one line where the last-print note stands with the printer's sentence and Details opened, "
               "Send back under the plate-clear line", "Print stopped"),
    ("finished", "Finished: no card, the last-print note at the top of the step", None),
]
BUILT_ONLY = [
    ("uploading", "The file halfway to the printer: the share sent"),
    ("quiet", "A print gone quiet: the last figures greyed, the amber line, Stop following"),
    ("quiet-confirm", "Stop following's confirmation"),
    ("print-stop-confirm", "Stop print's question, on a print waiting for a person"),
    ("stopping", "Stop print pressed: the button reading Stopping…, off"),
    ("stop-lapsed", "A print stop that lapsed: printer delivery's sentences in amber, Stop print back"),
    ("anothers", "Another user's print: its card where the busy card was, sent by Sam Rivera"),
    ("stopped", "A print stopped at the printer's screen: its one line, never \"Sending cancelled\""),
    ("too-late", "A cancel answered too late: printer delivery's sentence on the card, Cancel sending gone"),
    ("details-stop", "The printer details of the user's own print gone quiet, at an Offline printer: Stop following"),
    ("back", "A returning page: the Send step with \"Back where you were\" and the print card"),
]


def shoot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.locator("#wizard").screenshot(path=str(OUT / name), animations="disabled")


# ---- the mockup

def mockup_sent(browser, width, armed=None):
    page = mockup_sliced(browser, width)
    if armed:
        page.select_option("#sc-error", armed)
        page.click("#sc-arm")
    page.click("#btn-next")
    page.clock.run_for(500)
    page.click("#btn-do")
    page.mouse.move(1, 1)
    return page


def state_text(page):
    return "(() => { const s = document.querySelector('#send-live .pc-state'); return s ? s.textContent : ''; })()"


def mockup_pictures(browser, width):
    page = mockup_sent(browser, width)
    for kind, _, head in MOCKUP_STATES:
        if kind in ("waiting", "failed"):
            continue
        if head:
            run_until(page, f"{state_text(page)}.startsWith({head!r})", step=100)
        else:
            run_until(page, "!document.getElementById('last-print').hidden", step=500)
        shoot(page, f"{width}-{kind}-mockup.png")
    page.close()
    for kind, armed, head in (("waiting", "print_wait", "Waiting for a person"), ("failed", "print_fail", "Print stopped")):
        page = mockup_sent(browser, width, armed)
        run_until(page, f"{state_text(page)}.startsWith({head!r})", step=500)
        shoot(page, f"{width}-{kind}-mockup.png")
        page.close()


# ---- the built page

PRINTING = example("printer-delivery-printing.json")["progress"]
DONE = example("printer-delivery-done.json")["progress"]
KEPT = {"slice": "3f9a1c2b", "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200}
FIGURES_OFF = dict(percent=None, layer=None, total_layers=None, remaining_min=None, expected_s=None,
                   fraction=None, printer_stage=None, printer_stage_label=None)
# the shapes of PR-9 and PR-10 (contracts/wizard-front-server.md, "To be built")
STAGES = ["heating_bed", "leveling_bed", "heating_nozzle", "printing"]
FAULT = {"code": "0500-8061", "message": "No print plate detected. Please make sure it is placed correctly.", "kind": "print_error"}
THERE = "Fix the error showing on the printer's screen, then resume the print from the printer's screen."


def anothers():
    """Another user's print, as every user of the group sees it (printer-printing-anothers.json, PR-10)."""
    body = example("printer-printing-yours.json")
    body["printer"]["current"].update(sender={"name": "Sam Rivera", "you": False}, delivery="j0e4d27b1",
                                      printer_stages_seen=STAGES, printer_fault=None)
    return body


def wizard_pictures(browser, server, width):
    server.set_printer(example("printer-free.json"))
    w = wizard_sliced(browser, server, width)
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")

    def send():
        w.until("return !document.getElementById('btn-do').disabled;")
        w.page.click("#btn-do")
        w.until("return document.querySelector('#send-live .print-card') !== null;")
        w.page.mouse.move(1, 1)
        return w.run("return wizard.printing.model().card.id;")

    def status(state=None, body=None, **current):
        """The printer's status as the real front server would give it beside the report."""
        if body is None:
            body = example("printer-printing-yours.json")
            body["printer"]["state"] = state
            body["printer"]["current"].update(current)
        server.set_printer(body)
        w.run("await wizard.printerStatus.refresh();")

    def feed(delivery, report, until, **printer):
        if printer:
            status(**printer)
        server.feed_delivery(delivery, {**report, "job": delivery})
        w.until(until)
        w.run("if (document.activeElement) document.activeElement.blur();")
        w.page.mouse.move(1, 1)

    off = dict(percent=None, layer=None, total_layers=None, remaining_min=None)
    delivery = send()
    status("sending", **off)
    shoot(w.page, f"{width}-sending-wizard.png")
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 6, "stage": "uploading", "stage_label": "Sending the file to the printer",
                    "bytes_sent": 4718592, "bytes_total": 9437184},
         "return document.querySelector('#send-live .pc-pct')?.textContent === '50%';")
    shoot(w.page, f"{width}-uploading-wizard.png")
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 9, "stage": "starting", "stage_label": "Starting the print"},
         "return document.querySelector('#send-live .pc-state')?.textContent === 'Starting the print';", state="starting", **off)
    shoot(w.page, f"{width}-starting-wizard.png")
    # The mockup's Heating step is the built page's Preparing: the printer's own stage beneath.
    feed(delivery, {**PRINTING, "sequence": 11, "stage": "preparing", "stage_label": "Preparing",
                    "printer_stage": "homing", "printer_stage_label": "Homing",
                    "percent": 0, "layer": 0, "remaining_min": 60},
         "return document.querySelector('#send-live .pc-state')?.textContent === 'Preparing to print';",
         state="preparing", percent=0, layer=0, remaining_min=60)
    shoot(w.page, f"{width}-heating-wizard.png")
    feed(delivery, {**PRINTING, "sequence": 57}, "return document.querySelector('#send-live .pc-pct')?.textContent === '38%';",
         state="printing")
    shoot(w.page, f"{width}-printing-wizard.png")
    feed(delivery, {**PRINTING, "sequence": 58, "stale": True, "stale_age_s": 41},
         "return document.querySelector('#send-live .print-card.stale') !== null;", body=example("printer-gone-quiet.json"))
    shoot(w.page, f"{width}-quiet-wizard.png")
    w.page.click("#send-live .pc-stop")
    w.page.wait_for_selector(".confirm-pop")
    shoot(w.page, f"{width}-quiet-confirm-wizard.png")
    w.page.keyboard.press("Escape")
    # (PR-9's waiting report: the printer's own sentence and code, no expected finish)
    waiting = {k: v for k, v in {**PRINTING, **FIGURES_OFF, "sequence": 60, "stage": "waiting_for_person",
                                 "stage_label": "The printer is waiting for someone", "layer": 30, "total_layers": 134,
                                 "remaining_min": 52, "printer_stages_seen": STAGES, "printer_fault": FAULT,
                                 "at_the_printer": THERE}.items() if v is not None}
    feed(delivery, waiting, "return document.querySelector('#send-live .print-card.waiting') !== null "
         "&& document.querySelector('#send-live .pc-halt') !== null && !document.querySelector('#send-live .pc-halt').disabled;",
         state="waiting_for_person", printer_fault=FAULT, at_the_printer=THERE, print=delivery, stop_offered=True, print_stop=None)
    shoot(w.page, f"{width}-waiting-wizard.png")
    # (PR-11's Stop print: its question, then Stopping…, then a print stop that lapsed)
    w.page.click("#send-live .pc-halt")
    w.page.wait_for_selector(".confirm-pop")
    shoot(w.page, f"{width}-print-stop-confirm-wizard.png")
    w.page.locator(".confirm-pop .btn.primary").click()
    w.until("return document.querySelector('#send-live .pc-halt')?.textContent === 'Stopping…';")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-stopping-wizard.png")
    status("waiting_for_person", printer_fault=FAULT, at_the_printer=THERE, print=delivery, stop_offered=True,
           print_stop={"state": "lapsed", "by": {"name": "Alex Chen", "you": True}, "asked_at": "2026-11-28T18:40:02Z",
                       "error": {"code": "delivery.print_stop_lapsed", "message": "The print could not be stopped from here.",
                                 "remedy": "Stop it on the printer's screen.", "retryable": True, "detail": "lapsed"}})
    w.until("return document.querySelector('#send-live .pc-halt')?.textContent === 'Stop print';")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-stop-lapsed-wizard.png")
    # (PR-10's failed report: one line where the last-print note stands, Details folded and opened here)
    feed(delivery, {**PRINTING, "sequence": 70, "state": "failed", "percent": 38, "layer": 51, "total_layers": 134,
                    "remaining_min": None, "expected_s": None, "sliced_file_kept": KEPT, "printer_stages_seen": STAGES,
                    "printer_fault": FAULT,
                    "error": {"code": "delivery.print_failed", "retryable": True, "detail": "printer error",
                              "message": "The print failed.", "remedy": "Look at the printer and clear its screen, then send the print again."}},
         "return document.querySelector('#send-live .print-card') === null && !document.getElementById('last-print').hidden "
         "&& !document.getElementById('btn-do').disabled;",
         body=example("printer-free-news-failed.json"))
    w.page.click("#last-print details summary")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-failed-wizard.png")
    # another user's print, its card where the busy card was
    status(body=anothers())
    w.until("return document.querySelector('#send-live .pc-file')?.textContent.endsWith('sent by Sam Rivera');")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-anothers-wizard.png")
    server.set_printer(example("printer-free.json"))
    w.run("await wizard.printerStatus.refresh();")
    w.until("return document.querySelector('#send-live .print-card') === null && !document.getElementById('btn-do').disabled;")
    # a send stopped at the printer's screen: its line, never "Sending cancelled"
    delivery = send()
    feed(delivery, {**PRINTING, "sequence": 57, "printer_stages_seen": STAGES},
         "return document.querySelector('#send-live .pc-pct')?.textContent === '38%';", state="printing")
    feed(delivery, {**PRINTING, "sequence": 80, "state": "cancelled", "stopped_by": {"kind": "printer"}, "printer_fault": None,
                    "printer_stages_seen": STAGES, "expected_s": None, "sliced_file_kept": KEPT},
         "return document.querySelector('#send-live .print-card') === null && !document.getElementById('last-print').hidden "
         "&& !document.getElementById('btn-do').disabled;", body=example("printer-free.json"))
    shoot(w.page, f"{width}-stopped-wizard.png")
    # a second send: its cancel answered too late
    delivery = send()
    status("sending", **off)
    server.refuse("cancel", "delivery.cancel_too_late")
    w.page.click("#send-live .pc-cancel")
    w.until("return document.querySelector('#send-live .print-card .msg.warn') !== null;")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-too-late-wizard.png")
    free = example("printer-free.json")
    free["printer"]["last_print"].update(sender={"name": "Alex Chen", "you": True}, delivery=delivery)
    free["printer"]["last_print"]["ended_at"] = "2026-11-28T20:10:00Z"
    feed(delivery, {**DONE, "sequence": 141, "sliced_file_kept": KEPT},
         "return document.querySelector('#send-live .print-card') === null && !document.getElementById('last-print').hidden "
         "&& !document.getElementById('btn-do').disabled;", body=free)
    shoot(w.page, f"{width}-finished-wizard.png")
    # the printer details of the user's own print gone quiet, at an Offline printer
    server.set_printer(example("printer-gone-quiet.json"))
    w.run("await wizard.printerStatus.refresh();")
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop .pp-stop:visible")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-details-stop-wizard.png")
    w.page.click("#pstat-pop .pp-close")
    # a returning page, its plate's print running
    # (the live delivery job's report names that job: a report naming another job is never taken as
    # its, which is what stopped this target before its last picture)
    yours = example("printer-printing-yours.json")
    yours["printer"]["current"]["delivery"] = "jbac0ffee"
    server.set_printer(yours)
    mine = example("printer-mine.json")
    server.set_mine({"live": {**mine["live"], "id": "jbac0ffee", "slice": "3f9a1c2b",
                              "progress": {**mine["live"]["progress"], "job": "jbac0ffee"}}, "last_print": None})
    server.set_delivery("jbac0ffee", {**PRINTING, "job": "jbac0ffee", "sequence": 57}, slice="3f9a1c2b")
    w.reload()
    w.until("return wizard.store.get().step === 'send' && document.querySelector('#send-live .pc-pct')?.textContent === '38%' "
            "&& document.querySelector('#notices .n-what') !== null;")
    w.page.mouse.move(1, 1)
    shoot(w.page, f"{width}-back-wizard.png")
    w.page.close()


def write_index():
    rows = []
    for width in WIDTHS:
        rows.append(f"<h2>{width} px</h2>")
        for state, says, *_ in MOCKUP_STATES + BUILT_ONLY:
            mock = f"{width}-{state}-mockup.png"
            mine = f"{width}-{state}-wizard.png"
            left = f'<img src="{mock}" alt="the mockup">' if (OUT / mock).exists() else "<p>The mockup has none.</p>"
            rows.append(f'<h3>{html.escape(says)}</h3><div class="pair"><figure>{left}<figcaption>Mockup, version 8</figcaption></figure>'
                        f'<figure><img src="{mine}" alt="the wizard"><figcaption>The wizard, as built</figcaption></figure></div>')
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>After Send beside the mockup</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h3{font-size:14px;margin:24px 0 8px}</style></head><body>"
        "<h1>After Send: the print card, a print gone quiet and the last-print note, beside the mockup</h1>"
        "<p>Each pair is the mockup's whole panel (left) and the built page's (right) at the same width, on the Send step "
        "after a plate was sent. The built page shows the example files' figures and the mockup its own clock-driven print, "
        "so the figures and times differ; the mockup numbers its plate (\"Plate 1\"), which the guide departs from. The mockup "
        "never drew a print gone quiet, Stop following, a cancel answered too late, or a returning page's print. "
        "Made by <code>make -C wizard look-print-card</code>.</p>"
        + "".join(rows) + "</body></html>",
        encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                mockup_pictures(browser, width)
                # a fake of its own for each width: the last pictures leave a delivery job running
                with FakeFrontServer(DIST, printer=True) as server:
                    wizard_pictures(browser, server, width)
                print(f"look-print-card: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-print-card: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
