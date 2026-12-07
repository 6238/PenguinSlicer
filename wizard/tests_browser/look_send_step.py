#!/usr/bin/env python3
"""The look of the Send step as the owner asked after his testing (Sat 2026-12-05): pictures of the
built page (wizard/dist/, served by the fake front server answering the printer's requests) at 320
and 900 px, of every state of the step: before sending (one filament source, several, several with a
spool's warning, none), each kind of message (the nozzle, Offline, not heard from yet, a refused
send, the rate limit's red message, the expired plate), sending, starting, preparing, printing with
the printer's figures and with only the estimate, waiting for a person with its fault, Stop print's
question, a print gone quiet, each ending just after it ended (finished, failed with the printer's
sentence, stopped by you, stopped at the printer, ended while the printer waited, a send that failed
before the print), each of three endings on coming back later (a reload), another user's print and
no printer paired. Written as PNG files into the folder given (by default
docs/orchestration/printer/look/send-step-redesign/), with index.html beside them.

Not a test: a person looks at the pictures. The page draws a real sliced file of two real parts
(2 h 43 min); the delivery job's reports are the contract's examples, fed one by one. The page runs
on Playwright's fake clock, moved by the script; every wait is for an event.

Usage: make -C wizard look-send-step [OUT=<folder>] (builds first).
"""
import copy
import datetime
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIZARD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIZARD))

import tests_browser.fake_printer as fake_printer  # noqa: E402
from tests_browser.conftest import DIST, START  # noqa: E402
from tests_browser.fake_front_server import FakeFrontServer  # noqa: E402
from tests_browser.look_print_card import DONE, FIGURES_OFF, KEPT, PRINTING, STAGES  # noqa: E402
from tests_browser.look_printer import body_of, example  # noqa: E402
from tests_browser.look_result_send import JOB, wizard_sliced  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else WIZARD.parent / "docs" / "orchestration" / "printer" / "look" / "send-step-redesign"
WIDTHS = [320, 900]
HEIGHT = 1200
CAMERA = {"code": "0500-8086", "kind": "print_error",
          "message": "Toolhead Camera is dirty, which affects the AI function; please clean the lens surface."}
THERE = "Fix the error showing on the printer's screen, then resume the print from the printer's screen. To stop the print instead, press Stop print."

# (name, what it shows, which of the owner's points it answers)
PICTURES = [
    ("01-before-one-source", "Before sending, one filament source: the one card with Print from as its last row, the spool's warning and the plate-clear line in one style", "1"),
    ("02-before-several-sources", "Before sending, several filament sources: the preselected one checked, an empty slot greyed", "1"),
    ("03-before-several-warning", "Before sending, a spool of another material chosen: its warning above the plate-clear line", "1"),
    ("04-before-no-sources", "Before sending, a printer that reports no filament sources: the plate-clear line naming the filament", "1"),
    ("05-note-nozzle", "A plate sliced for another nozzle: the relay's sentence, Send off", "1"),
    ("06-note-offline", "The printer offline: the message with Download", "1"),
    ("07-note-not-heard", "The printer not heard from yet: one grey line", "1"),
    ("08-note-refused", "A send refused because the printer became busy: printer delivery's sentence, the other print's card, the line", "1"),
    ("09-note-rate-limited", "A send refused by the rate limit: the red message where the button is", "1"),
    ("10-sending", "Sending: the file halfway to the printer", "3"),
    ("11-starting", "Starting: the estimate from the slice's print time, marked as an estimate, never three placeholders", "3"),
    ("12-preparing", "Preparing (the printer heating): the printer gives no figures yet, so the estimate", "3"),
    ("13-printing-estimate", "Printing with only an estimate: the printer gives a percent of 0 and no time left", "3"),
    ("14-printing-figures", "Printing with the printer's figures: layer, time left, expected finish", "3"),
    ("15-waiting", "Waiting for a person: the printer's own sentence, quoted and marked as the printer's, what to do, Stop print", "3, 4"),
    ("16-stop-question", "Stop print keeps its confirmation", "4"),
    ("17-quiet", "A print gone quiet: its figures greyed, the quiet line in the step's one message style, Stop following", "1, 3"),
    ("20-ended-finished", "Just finished: the card of the last print first, sending again under its own heading with a secondary button", "2"),
    ("21-ended-failed", "Just failed: the printer's sentence, the layer reached, Details", "2"),
    ("22-ended-stopped-by-you", "Just stopped by the user from the page", "2"),
    ("23-ended-stopped-at-printer", "Just stopped at the printer's screen", "2"),
    ("24-ended-while-waiting", "Ended while the printer waited for a person, with the printer's sentence", "2"),
    ("25-ended-before-print", "A send that failed before the print: printer delivery's own sentences", "2"),
    ("30-back-finished", "Coming back later (a reload) after a print finished", "2"),
    ("31-back-failed", "Coming back later after a print failed", "2"),
    ("32-back-stopped-at-printer", "Coming back later after a print was stopped at the printer", "2"),
    ("33-back-other-step", "Coming back on another step: the one line of how it ended, as before", "2"),
    ("40-anothers", "Another user's print: its card, the line that nothing queues", "1, 3"),
    ("41-no-printer", "No printer paired: the message with its link, Download alone", "1"),
    ("42-expired", "The sliced plate expired: the message in place of Send", "1"),
]

# The fake's accepted send names the moment it was sent; the pictures want it to be now, so that
# the estimate and "took" read as they would.
SENT = {"at": None}
_example = fake_printer.example


def _sent_now(name):
    body = _example(name)
    if name == "printer-send-accepted.json" and SENT["at"]:
        body["delivery"]["sent_at"] = SENT["at"]
    return body


fake_printer.example = _sent_now


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def shoot(page, width, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.mouse.move(1, 1)
    page.locator("#wizard").screenshot(path=str(OUT / f"{width}-{name}.png"), animations="disabled")
    print(f"look-send-step: {width}-{name}", flush=True)


def sources(only_external=False):
    body = copy.deepcopy(example("printer-free-for-plate.json"))
    if only_external:
        p = body["printer"]
        p["filament_sources"] = [p["filament_sources"][0]]
        p["filament_sources"][0].update(material=None, name=None)
        p["for_plate"].update(print_from={"kind": "external"}, warnings=[
            {"place": {"kind": "external"}, "message": "The printer reports no material for this spool. The plate was sliced for PLA. Set the spool's material on the printer's screen."}])
    return body


def pictures(browser, server, width):
    now = START + datetime.timedelta(minutes=10)
    server.set_printer(example("printer-free.json"))
    w = wizard_sliced(browser, server, width)
    w.page.set_viewport_size({"width": width, "height": HEIGHT})
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send';")

    def show(body):
        server.set_printer(body)
        w.run("await wizard.printerStatus.refresh();")
        w.run("if (document.activeElement) document.activeElement.blur();")

    def send():
        SENT["at"] = iso(w.run("return Date.now();"))
        w.until("return !document.getElementById('btn-do').disabled;")
        w.page.click("#btn-do")
        w.until("return document.querySelector('#send-live .print-card') !== null;")
        return w.run("return wizard.printing.model().card.id;")

    def status(state, delivery, **current):
        body = example("printer-printing-yours.json")
        body["printer"]["state"] = state
        body["printer"]["current"].update(delivery=delivery, print=delivery,
                                          description="2 instances of Elevator Block Top and Carriage", **current)
        show(body)

    def feed(delivery, report, until):
        server.feed_delivery(delivery, {**report, "job": delivery})
        w.until(until)
        w.run("if (document.activeElement) document.activeElement.blur();")

    def minutes(n):
        # a jump, firing each due timer once: running every frame of an hour would take an hour
        w.page.clock.fast_forward(n * 60_000)

    off = dict(percent=None, layer=None, total_layers=None, remaining_min=None)
    head = "return document.querySelector('#send-live .pc-state')?.textContent === {!r};".format
    ended = ("return document.querySelector('#send-live .print-card') === null "
             "&& document.querySelector('#send-ended .print-card') !== null && !document.getElementById('btn-do').disabled;")

    # ---- before sending
    show(sources(only_external=True))
    shoot(w.page, width, "01-before-one-source")
    show(sources())
    shoot(w.page, width, "02-before-several-sources")
    w.page.locator("#send-summary label.source").nth(2).click()
    shoot(w.page, width, "03-before-several-warning")
    show(example("printer-free.json"))
    shoot(w.page, width, "04-before-no-sources")
    show(copy.deepcopy(example("printer-free-for-plate-nozzle-refused.json")))
    shoot(w.page, width, "05-note-nozzle")
    show(body_of("offline", {}, now))
    shoot(w.page, width, "06-note-offline")
    show(body_of("paired", {}, now))
    shoot(w.page, width, "07-note-not-heard")
    show(body_of("idle", {}, now))
    server.refuse("send", "delivery.printer_busy")
    server.set_printer(example("printer-busy-at-the-printer.json"))
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().refusalReport !== null && wizard.sending.model().view.kind === 'busy';")
    shoot(w.page, width, "08-note-refused")
    show(body_of("idle", {}, now))
    server.refuse("send", "delivery.rate_limited", 60)
    w.page.click("#btn-do")
    w.until("return document.querySelector('#send-errors .msg') !== null;")
    shoot(w.page, width, "09-note-rate-limited")
    w.page.clock.fast_forward(61_000)
    w.until("return document.querySelector('#send-errors .msg') === null;")

    # ---- a print, from the send to its end
    show(example("printer-free.json"))
    delivery = send()
    status("sending", delivery, **off)
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 6, "stage": "uploading", "stage_label": "Sending the file to the printer",
                    "bytes_sent": 4718592, "bytes_total": 9437184},
         "return document.querySelector('#send-live .pc-pct')?.textContent === '50%';")
    shoot(w.page, width, "10-sending")
    status("starting", delivery, **off)
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 9, "stage": "starting", "stage_label": "Starting the print"},
         head("Starting the print"))
    minutes(1)
    show(server.printer.printer)
    shoot(w.page, width, "11-starting")
    status("preparing", delivery, **off)
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 11, "stage": "preparing", "stage_label": "Preparing",
                    "printer_stage": "homing", "printer_stage_label": "Homing",
                    "printer_stages_seen": ["homing"]},
         "return wizard.printing.model().card.kind === 'preparing';")
    minutes(2)
    show(server.printer.printer)
    shoot(w.page, width, "12-preparing")
    status("printing", delivery, percent=0, layer=None, total_layers=None, remaining_min=None)
    feed(delivery, {**PRINTING, **FIGURES_OFF, "sequence": 20, "printer_stage": "printing", "printer_stage_label": "Printing",
                    "percent": 0, "printer_stages_seen": ["heating_bed", "printing"]},
         "return wizard.printing.model().card.kind === 'printing';")
    minutes(5)
    show(server.printer.printer)
    shoot(w.page, width, "13-printing-estimate")
    status("printing", delivery, percent=27, layer=12, total_layers=74, remaining_min=118)
    feed(delivery, {**PRINTING, "sequence": 57, "percent": 27, "layer": 12, "total_layers": 74, "remaining_min": 118,
                    "printer_stages_seen": ["heating_bed", "printing"]},
         "return document.querySelector('#send-live .pc-pct')?.textContent === '27%';")
    shoot(w.page, width, "14-printing-figures")
    waiting = {k: v for k, v in {**PRINTING, **FIGURES_OFF, "sequence": 60, "stage": "waiting_for_person",
                                 "stage_label": "The printer is waiting for someone", "layer": 14, "total_layers": 74,
                                 "printer_stages_seen": ["heating_bed", "printing"], "printer_fault": CAMERA,
                                 "at_the_printer": THERE}.items() if v is not None}
    status("waiting_for_person", delivery, printer_fault=CAMERA, at_the_printer=THERE, stop_offered=True, print_stop=None,
           percent=29, layer=14, total_layers=74, remaining_min=None)
    feed(delivery, waiting, "return document.querySelector('#send-live .print-card.waiting') !== null "
         "&& document.querySelector('#send-live .pc-halt') !== null && !document.querySelector('#send-live .pc-halt').disabled;")
    shoot(w.page, width, "15-waiting")
    w.page.click("#send-live .pc-halt")
    w.page.wait_for_selector(".confirm-pop")
    shoot(w.page, width, "16-stop-question")
    w.page.keyboard.press("Escape")
    status("printing", delivery, percent=40, layer=30, total_layers=74, remaining_min=80, stale=True, stale_age_s=41,
           printer_fault=None, at_the_printer=None)
    feed(delivery, {**PRINTING, "sequence": 70, "percent": 40, "layer": 30, "total_layers": 74, "remaining_min": 80,
                    "stale": True, "stale_age_s": 41, "printer_stages_seen": ["heating_bed", "printing"]},
         "return document.querySelector('#send-live .print-card.stale') !== null;")
    shoot(w.page, width, "17-quiet")
    minutes(160)
    free = example("printer-free.json")
    free["printer"]["last_print"] = None
    server.set_printer(free)
    feed(delivery, {**DONE, "sequence": 141, "sliced_file_kept": KEPT, "printer_stages_seen": ["heating_bed", "printing"]}, ended)
    shoot(w.page, width, "20-ended-finished")

    # ---- each other ending, just after it ended
    endings = [
        ("21-ended-failed", {"state": "failed", "layer": 51, "total_layers": 74, "remaining_min": None, "expected_s": None,
                             "printer_fault": {"code": "0300-4002", "kind": "print_error",
                                               "message": "The extruder may be clogged; check the nozzle and the filament."},
                             "error": {"code": "delivery.print_failed", "retryable": True, "detail": "printer error",
                                       "message": "The print failed.", "remedy": "Look at the printer and clear its screen, then send the print again."}}),
        ("22-ended-stopped-by-you", {"state": "cancelled", "stopped_by": {"kind": "user", "name": "Alex Chen", "you": True},
                                     "printer_fault": None, "expected_s": None}),
        ("23-ended-stopped-at-printer", {"state": "cancelled", "stopped_by": {"kind": "printer"}, "printer_fault": None, "expected_s": None}),
        ("24-ended-while-waiting", {"state": "failed", "layer": 14, "total_layers": 74, "remaining_min": None, "expected_s": None,
                                    "printer_fault": CAMERA,
                                    "error": {"code": "delivery.print_ended_while_waiting", "retryable": True, "detail": "ended while waiting",
                                              "message": "The print ended while the printer waited.", "remedy": "Look at the printer."}}),
        ("25-ended-before-print", {"state": "failed", "stage": "uploading", "stage_label": "Sending the file to the printer",
                                   "percent": None, "layer": None, "total_layers": None, "remaining_min": None, "expected_s": None,
                                   "printer_stage": None, "printer_stage_label": None, "printer_stages_seen": None, "printer_fault": None,
                                   "error": {"code": "delivery.upload_failed", "retryable": True, "detail": "upload failed",
                                             "message": "The file could not be sent to the printer.",
                                             "remedy": "Check that the printer is on and connected to the same network as the computer running the printer connector, and that its storage has room, then send the print again."}}),
    ]
    for i, (name, final) in enumerate(endings):
        delivery = send()
        if name != "25-ended-before-print":
            status("printing", delivery, percent=38, layer=28, total_layers=74, remaining_min=70)
            feed(delivery, {**PRINTING, "sequence": 57, "percent": 38, "layer": 28, "total_layers": 74, "remaining_min": 70,
                            "printer_stages_seen": STAGES}, "return document.querySelector('#send-live .pc-pct')?.textContent === '38%';")
        minutes(21)
        server.set_printer(free)
        feed(delivery, {**PRINTING, "sequence": 80 + i, "printer_stages_seen": STAGES, "sliced_file_kept": KEPT, **final}, ended)
        if name in ("21-ended-failed", "24-ended-while-waiting"):
            w.page.click("#send-ended details summary")
        shoot(w.page, width, name)

    # ---- coming back later, by a reload
    mine = example("printer-mine.json")
    later = w.run("return Date.now();")
    backs = [
        ("30-back-finished", {**mine["last_print"]["progress"]}, "done", None, None),
        ("31-back-failed", {**mine["last_print"]["progress"], **endings[0][1], "percent": 38}, "failed", endings[0][1]["error"],
         endings[0][1]["printer_fault"]),
        ("32-back-stopped-at-printer", {**mine["last_print"]["progress"], "state": "cancelled", "stopped_by": {"kind": "printer"},
                                        "percent": 38, "layer": 28, "total_layers": 74}, "stopped", None, None),
    ]
    for name, progress, how, error, fault in backs:
        last = {**mine["last_print"], "id": "jback0001", "slice": JOB, "sent_at": iso(later - 3 * 3_600_000),
                "ended_at": iso(later - 25 * 60_000), "progress": {**progress, "job": "jback0001", "sliced_file_kept": KEPT}}
        server.set_mine({"live": None, "last_print": last})
        body = example("printer-free.json")
        body["printer"]["last_print"].update(sender={"name": "Alex Chen", "you": True}, delivery="jback0001",
                                             description="2 instances of Elevator Block Top and Carriage", sent_at=last["sent_at"],
                                             ended_at=last["ended_at"], ended=how, error=error, printer_fault=fault,
                                             stopped_by={"kind": "printer"} if how == "stopped" else None,
                                             layer=progress.get("layer"), total_layers=progress.get("total_layers"))
        server.set_printer(body)
        w.reload()
        w.until("return wizard.store.get().step === 'send' && document.querySelector('#send-ended .print-card') !== null "
                "&& document.querySelector('#send-ended .pc-file')?.textContent.startsWith('2 instances of') "
                "&& document.querySelector('#send-summary .card') !== null && !document.getElementById('btn-do').disabled;")
        shoot(w.page, width, name)
    # the last print of another plate: the page opens where the user was, with the one line there
    server.set_mine({"live": None, "last_print": {**last, "slice": "another"}})
    w.page.click("#stepbar li[data-step=parts]")
    w.until("return wizard.store.get().step === 'parts';")
    w.reload()
    try:
        w.until("return wizard.store.get().step !== 'send' && !document.getElementById('last-print').hidden;")
    except AssertionError:
        print(w.run("return JSON.stringify([wizard.store.get().step, wizard.printing.model().note, wizard.printing.model().noteShown]);"))
        raise
    shoot(w.page, width, "33-back-other-step")
    w.page.click("#stepbar li[data-step=send]")
    w.until("return wizard.store.get().step === 'send';")

    # ---- others
    body = example("printer-printing-yours.json")
    body["printer"]["current"].update(sender={"name": "Sam Rivera", "you": False}, delivery="j0e4d27b1", printer_stages_seen=STAGES)
    show(body)
    w.until("return document.querySelector('#send-live .pc-file')?.textContent.endsWith('sent by Sam Rivera');")
    shoot(w.page, width, "40-anothers")
    show(example("printer-no-printer.json"))
    shoot(w.page, width, "41-no-printer")
    show(example("printer-free.json"))
    server.refuse("send", "front.sliced_file_expired")
    w.page.click("#btn-do")
    w.until("return wizard.slicing.model().kind === 'expired';")
    shoot(w.page, width, "42-expired")
    w.page.close()


def write_index():
    rows = []
    for name, says, points in PICTURES:
        cells = "".join(f'<figure><img src="{width}-{name}.png" alt="{width} px"><figcaption>{width} px</figcaption></figure>'
                        for width in WIDTHS if (OUT / f"{width}-{name}.png").exists())
        rows.append(f"<h3>{html.escape(name)}: {html.escape(says)} (owner's point {html.escape(points)})</h3><div class=\"pair\">{cells}</div>")
    (OUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>The Send step redesigned</title>"
        "<style>body{margin:24px;font:14px/1.45 system-ui,sans-serif;background:#fff;color:#1f2328}"
        ".pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}figure{margin:0}"
        "img{border:1px solid #d0d7de;display:block}figcaption{color:#5a6570;font-size:12px;margin-top:4px}"
        "h3{font-size:14px;margin:24px 0 8px}</style></head><body><h1>The Send step redesigned</h1>"
        "<p>Made by <code>make -C wizard look-send-step</code>.</p>" + "".join(rows) + "</body></html>",
        encoding="utf-8")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in WIDTHS:
                with FakeFrontServer(DIST, printer=True) as server:
                    pictures(browser, server, width)
                print(f"look-send-step: {width} px done")
        finally:
            browser.close()
    write_index()
    print(f"look-send-step: wrote {OUT / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
