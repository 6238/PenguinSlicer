"""After Send in Chromium (wizard/README-details.md, "By phase", phase 5 items 6, 7 and 8; "After
Send", "A print that has gone quiet", "The user's last print", "When a user comes back"): the print
card at the top of the Send step on its track, its figures following the delivery job's reports,
Cancel sending by pointer and by keyboard, waiting for a person, a failure with Send back under the
plate-clear line, a print gone quiet greyed with Stop following and its confirmation, Stop following
in the printer details, the last-print note, and a refresh that comes back to the running print.
The fake front server answers the printer's requests from the contract's example files
(`printer=True`) and feeds the delivery job's stream report by report; time is the page's fake
clock. The model without a browser is in tests/printing.test.js."""
import json
import re
import time

import pytest

from tests_browser.fake_front_server import camera_picture
from tests_browser.test_panel import no_sideways_scroll
from tests_browser.test_printer_icon import example
from tests_browser.test_result_send import JOB
from tests_browser.test_send_printer import CLEAR, open_send_with, printer_server, text_of  # noqa: F401

ACCEPTED = example("printer-send-accepted.json")["delivery"]
ID = ACCEPTED["id"]
PRINTING = example("printer-delivery-printing.json")["progress"]
KEPT = {"slice": JOB, "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200}


def report(sequence, **fields):
    return {**PRINTING, "job": ID, "sequence": sequence, **fields}


def sent(page, server, width=320):
    """The Send step with a free printer, the plate sent and its print card shown."""
    w = open_send_with(page, server, example("printer-free.json"), width=width)
    w.page.click("#btn-do")
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    return w


def card(w):
    return w.page.locator("#send-live .print-card")


def track(w):
    return [(li.inner_text(), li.get_attribute("class") or "") for li in card(w).locator(".pc-track li").all()]


@pytest.mark.parametrize("width", [320, 480, 520, 680])
def test_an_accepted_send_shows_the_print_card_on_its_track_with_cancel_sending(page, printer_server, width):
    w = sent(page, printer_server, width=width)
    c = card(w)
    assert c.locator(".pc-state").inner_text() == "Sending to Shop H2S"
    assert c.locator(".pc-file").inner_text() == "2 instances, on Shop H2S"
    assert track(w) == [("Sending", "now"), ("Starting", ""), ("Preparing", ""), ("Printing", ""), ("Done", "")]
    assert c.locator(".pc-stage").inner_text() == ACCEPTED["progress"]["stage_label"]
    cells = [t.replace("\n", "") for t in c.locator(".pc-grid > div").all_inner_texts()]
    assert len(cells) == 1 and cells[0].endswith("sent at")
    assert c.locator(".pc-cancel").inner_text() == "Cancel sending"
    assert text_of(w, "#btn-do") == "Sending…"
    assert w.page.locator("#btn-do").is_disabled()
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    # the card is at the top of the step, above the card of what will be printed
    assert c.bounding_box()["y"] < w.page.locator("#send-summary .card").bounding_box()["y"]
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_the_card_follows_the_reports_and_cancel_sending_is_not_replaced_under_the_pointer(page, printer_server):
    w = sent(page, printer_server)
    printer_server.feed_delivery(ID, report(6, stage="uploading", stage_label="Sending the file to the printer",
                                          bytes_sent=1, bytes_total=4, percent=None, layer=None, total_layers=None,
                                          remaining_min=None, printer_stage=None, printer_stage_label=None))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '25%';")
    button = card(w).locator(".pc-cancel")
    button.evaluate("b => { b.dataset.mark = 'kept'; }")
    printer_server.feed_delivery(ID, report(7, stage="uploading", stage_label="Sending the file to the printer",
                                          bytes_sent=3, bytes_total=4, percent=None, layer=None, total_layers=None,
                                          remaining_min=None, printer_stage=None, printer_stage_label=None))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '75%';")
    assert card(w).locator(".pc-cancel").get_attribute("data-mark") == "kept", "only the figures changed"
    printer_server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    assert card(w).locator(".pc-state").inner_text() == "Printing"
    assert track(w)[3] == ("Printing", "now")
    assert card(w).locator(".pc-cancel").count() == 0
    cells = [t.replace("\n", "") for t in card(w).locator(".pc-grid > div").all_inner_texts()]
    assert cells[:2] == ["76 of 200layer", "33 mintime left"]
    assert cells[2].endswith("expected finish") and cells[3].endswith("sent at")
    assert text_of(w, "#btn-do") == "Printing…"
    assert w.problems == []


def test_cancel_sending_by_keyboard_leaves_the_notification_and_send_back(page, printer_server):
    w = sent(page, printer_server)
    card(w).locator(".pc-cancel").focus()
    w.page.keyboard.press("Enter")
    w.until("return document.querySelector('#send-live .print-card') === null;")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert w.page.locator("#notices .n-what").inner_text() == "Sending cancelled. Nothing reached Shop H2S and nothing will print."
    assert w.page.locator("#notices .n-todo").inner_text() == "Your sliced plate is still here."
    w.until("return document.getElementById('btn-do').textContent === 'Send to Shop H2S';")
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == CLEAR
    # sent again: the notification goes
    w.page.click("#btn-do")
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    assert w.page.locator("#notices .n-what").count() == 0
    assert w.problems == []


def test_a_cancel_too_late_shows_printer_deliverys_sentence_on_the_card_which_goes_on(page, printer_server):
    w = sent(page, printer_server)
    printer_server.refuse("cancel", "delivery.cancel_too_late")
    card(w).locator(".pc-cancel").click()
    w.until("return document.querySelector('#send-live .print-card .msg.warn') !== null;")
    too_late = example("printer-cancel-too-late.json")
    assert card(w).locator(".msg.warn .what").inner_text() == too_late["message"]
    assert card(w).locator(".pc-cancel").count() == 0
    printer_server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    assert card(w).locator(".msg.warn .what").inner_text() == too_late["message"]
    # the browser's own line for the 409, and nothing of the page's
    assert all(p.startswith("Failed to load resource") and "409" in p for p in w.problems)


FAULT = {"code": "0500-8061", "message": "No print plate detected. Please make sure it is placed correctly.", "kind": "print_error"}
THERE = "Fix the error showing on the printer's screen, then resume the print from the printer's screen."
STAGES = ["heating_bed", "leveling_bed", "heating_nozzle", "printing"]


def waiting(sequence, **fields):
    """The contract's waiting report (to be built in PR-9), on this delivery job."""
    bare = dict(percent=None, layer=None, total_layers=None, remaining_min=None, printer_stage=None, printer_stage_label=None,
                expected_s=None, fraction=None)
    given = {"printer_stages_seen": ["heating_bed"], "printer_fault": FAULT, "at_the_printer": THERE, **bare, **fields}
    r = report(sequence, stage="waiting_for_person", stage_label="The printer is waiting for someone", **given)
    return {k: v for k, v in r.items() if v is not None}


@pytest.mark.parametrize("width", [320, 680])
def test_waiting_for_a_person_and_a_failure_with_send_back_under_the_plate_clear_line(page, printer_server, width):
    w = sent(page, printer_server, width=width)
    printer_server.feed_delivery(ID, waiting(60))
    w.until("return document.querySelector('#send-live .print-card.waiting') !== null;")
    assert card(w).locator(".pc-state").inner_text() == "Waiting for a person"
    assert card(w).locator(".msg.warn .what").inner_text() == f'The printer says: "{FAULT["message"]}" (0500-8061)'
    assert card(w).locator(".msg.warn .todo").inner_text() == THERE
    assert track(w)[2:4] == [("Preparing", "done"), ("Printing", "wait")]
    cells = cells_of(w)
    assert cells == ["6:12 pmsent at"], "a figure the printer has not given is left out, and no estimate while it waits"
    assert text_of(w, "#btn-do") == "Waiting for a person…"
    failed = {**report(70, printer_stages_seen=STAGES, printer_fault=FAULT), "state": "failed", "layer": 51, "total_layers": 134,
              "sliced_file_kept": KEPT,
              "error": {"code": "delivery.print_failed", "retryable": True, "detail": "printer error",
                        "message": "The print failed.", "remedy": "Look at the printer and clear its screen, then send the print again."}}
    printer_server.feed_delivery(ID, failed)
    # the live card goes; the card of the last print is the first thing on the step, with no red box
    w.until("return document.querySelector('#send-live .print-card') === null;")
    w.until("return document.querySelector('#send-ended .print-card') !== null;")
    ended = w.page.locator("#send-ended .print-card")
    assert ended.locator(".pc-state").inner_text() == "Print failed"
    assert ended.locator(".msg.warn .what").inner_text() == f'The printer says: "{FAULT["message"]}" (0500-8061)'
    assert w.page.locator(".msg.error").count() == 0
    assert w.page.locator("#last-print").is_hidden(), "on the Send step the card, not the line"
    assert "51 of 134layer reached" in [t.replace("\n", "") for t in ended.locator(".pc-grid > div").all_inner_texts()]
    # the stages and the code under a folded Details, opened by a click
    folded = ended.locator("details")
    assert folded.count() == 1 and folded.get_attribute("open") is None
    assert folded.locator("summary").inner_text() == "Details"
    folded.locator("summary").click()
    assert folded.get_attribute("open") is not None
    assert "Stages: heating bed, leveling bed, heating nozzle, printing" in folded.inner_text()
    assert "Code: 0500-8061" in folded.inner_text()
    # sending again under its own heading, below the card
    assert w.page.locator("#send-again").inner_text() == "Print it again"
    assert ended.bounding_box()["y"] < w.page.locator("#send-again").bounding_box()["y"] < w.page.locator("#send-summary .card").bounding_box()["y"]
    w.until("return ['Send to Shop H2S', 'Send'].includes(document.getElementById('btn-do').textContent);")
    assert not w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == CLEAR
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_a_fault_message_and_hint_holding_a_tag_are_shown_as_their_characters_the_hint_on_its_own_line(
        page, printer_server):
    w = sent(page, printer_server)
    hostile = '<img src=x onerror="window.hit=1"><b>plate</b>'
    printer_server.feed_delivery(ID, waiting(60, printer_fault={**FAULT, "message": hostile, "hint": hostile}))
    w.until("return document.querySelector('#send-live .print-card.waiting') !== null;")
    what = card(w).locator(".msg.warn .what")
    assert what.inner_text() == f'The printer says: "{hostile}" (0500-8061)'
    hint = card(w).locator(".msg.warn .ours")
    assert hint.inner_text() == f"PenguinSlicer's note: {hostile}"
    # Under the printer's sentence, apart from it, and above what to do at the printer.
    assert w.run("const m = document.querySelector('#send-live .msg.warn');"
                 "return [...m.children].map((n) => n.className).join(' ');") == "what ours todo"
    assert card(w).locator(".msg.warn img, .msg.warn b").count() == 0
    assert w.run("return window.hit === undefined;")
    assert w.problems == []


def test_a_print_stopped_at_the_printer_is_one_line_never_sending_cancelled(page, printer_server):
    w = sent(page, printer_server)
    printer_server.feed_delivery(ID, report(57, printer_stages_seen=STAGES))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    stopped = {**report(80, printer_stages_seen=STAGES, printer_fault=None), "state": "cancelled", "stopped_by": {"kind": "printer"},
               "sliced_file_kept": KEPT}
    printer_server.feed_delivery(ID, stopped)
    w.until("return document.querySelector('#send-ended .print-card') !== null;")
    assert w.page.locator("#send-ended .pc-state").inner_text() == "Stopped at the printer"
    assert w.page.locator("#send-ended .print-card").get_attribute("class") == "print-card ended stopped"
    assert w.page.locator("#notices .n-what").count() == 0, "never Sending cancelled"
    assert w.problems == []


def test_a_print_gone_quiet_greys_the_card_and_stop_following_asks_first(page, printer_server):
    w = sent(page, printer_server)
    printer_server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    printer_server.feed_delivery(ID, report(58, stale=True, stale_age_s=41))
    w.until("return document.querySelector('#send-live .print-card.stale') !== null;")
    line = card(w).locator(".pc-quiet").inner_text()
    assert re.fullmatch(r"No news from Shop H2S since \d{1,2}:\d\d [ap]m\. The print may still be running; these figures are from then\.", line)
    assert card(w).locator(".pc-pct").inner_text() == "38%", "the last figures kept"
    stop = card(w).locator(".pc-stop")
    assert stop.inner_text() == "Stop following"
    # Keep following changes nothing
    stop.click()
    confirm = w.page.locator(".confirm-pop")
    assert confirm.locator("p").inner_text() == (
        "Stop following this print? PenguinSlicer will no longer show its progress and cannot say how it ended. "
        "The print itself goes on.")
    confirm.get_by_role("button", name="Keep following").click()
    assert card(w).count() == 1
    assert not [p for (m, p, b) in printer_server.bodies if p.endswith("/stop-following")]
    card(w).locator(".pc-stop").click()
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop following").click()
    w.until("return document.querySelector('#send-live .print-card') === null;")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert w.page.locator("#notices .n-what").inner_text() == "Stopped following your print on Shop H2S."
    assert w.page.locator("#notices .n-todo").inner_text() == "How it ended is not known."
    assert w.page.locator("#last-print").is_hidden(), "never shown as a finished print"
    assert w.problems == []


def test_stop_following_in_the_printer_details_for_the_sender_only(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-gone-quiet.json"))
    printer_server.set_delivery(ID, report(58, stale=True, stale_age_s=154), slice="another")
    w.page.click("#pstat")
    stop = w.page.locator("#pstat-pop .pp-stop")
    assert stop.is_visible()
    stop.click()
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop following").click()
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert w.page.locator("#notices .n-what").inner_text() == "Stopped following your print on Shop H2S."
    assert [p for (m, p, b) in printer_server.bodies if p.endswith("/stop-following")] == [f"/api/printer/deliveries/{ID}/stop-following"]
    assert w.page.locator("#pstat-pop").is_visible(), "a click in the confirmation does not close the details"
    # another user's print gone quiet: no link
    other = example("printer-gone-quiet.json")
    other["printer"]["current"].update(sender={"name": "Sam Rivera", "you": False}, delivery=None)
    printer_server.set_printer(other)
    w.page.clock.run_for(10_000)
    w.until("return wizard.store.get().printerStatus.printer.current.delivery === null;")
    assert w.page.locator("#pstat-pop .pp-stop").is_hidden()
    assert w.problems == []


def test_stop_following_in_the_printer_details_refused_by_the_rate_limit_says_so_where_the_link_is(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-gone-quiet.json"))
    printer_server.set_delivery(ID, report(58, stale=True, stale_age_s=154), slice="another")
    printer_server.refuse("stop_following", "delivery.rate_limited", retry_after=30)
    w.page.click("#pstat")
    stop = w.page.locator("#pstat-pop .pp-stop")
    stop.click()
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop following").click()
    w.until("return !document.querySelector('#pstat-pop .pp-stop-error').hidden;")
    line = w.page.locator("#pstat-pop .pp-stop-error")
    assert line.inner_text().strip() != ""
    assert line.get_attribute("role") == "alert"
    assert stop.is_disabled(), "off for the wait"
    assert len([p for (m, p, b) in printer_server.bodies if p.endswith("/stop-following")]) == 1
    w.page.clock.run_for(30_000)
    w.until("return document.querySelector('#pstat-pop .pp-stop-error').hidden;")
    assert not stop.is_disabled()
    assert no_sideways_scroll(w.page) == []
    assert all(p.startswith("Failed to load resource") and "429" in p for p in w.problems)


FINISHED = "return document.querySelector('#send-ended .print-card') !== null;"
GONE = "return document.querySelector('#send-ended .print-card') === null;"


@pytest.mark.parametrize("width", [320, 900])
def test_a_finished_print_is_the_first_thing_on_the_step_and_sending_again_is_secondary(page, printer_server, width):
    w = sent(page, printer_server, width=width)
    printer_server.feed_delivery(ID, {**example("printer-delivery-done.json")["progress"], "job": ID, "sequence": 141, "sliced_file_kept": KEPT})
    w.until("return document.querySelector('#send-live .print-card') === null;")
    w.until(FINISHED)
    ended = w.page.locator("#send-ended .print-card")
    assert ended.locator(".pc-state").inner_text() == "Print finished"
    assert ended.locator(".pc-mark").is_visible()
    assert re.fullmatch(r"\d{1,2}:\d\d [ap]mfinished at", ended.locator(".pc-grid > div").first.inner_text().replace("\n", ""))
    assert w.page.locator("#last-print").is_hidden()
    # the card first, under the step's title; sending again under its heading, then the plate-clear line
    y = lambda s: w.page.locator(s).bounding_box()["y"]  # noqa: E731
    assert y("#send-ended .print-card") < y("#send-again") < y("#send-summary .card") < y("#send-printer .plate-clear-line")
    w.until("return ['Send to Shop H2S', 'Send'].includes(document.getElementById('btn-do').textContent);")
    assert not w.page.locator("#btn-do").is_disabled()
    # Send drawn as a secondary button: white, its words blue (the pointer away from it)
    w.page.mouse.move(1, 1)
    colours = w.page.locator("#btn-do").evaluate("b => [getComputedStyle(b).backgroundColor, getComputedStyle(b).color]")
    assert colours == ["rgb(255, 255, 255)", "rgb(47, 129, 247)"]
    assert no_sideways_scroll(w.page) == []
    # on another step it does not show; back on the Send step it does
    w.page.click("#btn-back")
    w.until("return wizard.store.get().step === 'preview';")
    assert w.page.locator("#last-print").is_hidden()
    w.page.click("#btn-next")
    w.until(FINISHED)
    # 12 hours after the print finished it goes, and Send is primary again
    # (a jump, firing each due timer once: running every ten-second ask of 12 hours would hold the
    # browser shared with the next test)
    w.page.clock.fast_forward(12 * 3600 * 1000)
    w.until(GONE)
    assert w.page.locator("#send-again").is_hidden()
    assert w.page.locator("#btn-do").evaluate("b => getComputedStyle(b).backgroundColor") == "rgb(47, 129, 247)"
    assert w.problems == []


def test_a_refresh_comes_back_to_the_running_print_on_the_send_step(page, printer_server):
    w = sent(page, printer_server)
    printer_server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    mine = example("printer-mine.json")
    printer_server.set_mine({"live": {**mine["live"], "slice": JOB}, "last_print": None})
    w.run("wizard.store.set({ step: 'layout' }); await wizard.storage.flush?.();")
    w.reload()
    w.until("return wizard.store.get().step === 'send';")
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert w.page.locator("#notices .n-what").inner_text() == \
        "Back where you were. You had sent your plate to Shop H2S before you left; its progress is below."
    assert text_of(w, "#btn-do") == "Printing…"
    assert w.problems == []


def cells_of(w):
    return [t.replace("\n", "") for t in card(w).locator(".pc-grid > div").all_inner_texts()]


@pytest.mark.parametrize("width", [320, 680])
def test_a_restart_of_the_front_server_keeps_the_cards_last_figures_until_a_report_brings_new_ones(page, printer_server, width):
    w = sent(page, printer_server, width=width)
    printer_server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '38%';")
    printing = cells_of(w)
    assert printing[2].endswith("expected finish")
    # a print waiting for a person when the front server restarts: the relay rebuilds it as
    # `printing` with none of the printer's word, which the card shows by its head. The pause's
    # report comes 30 s later and the restart 40 s after it (each shorter than the stream's
    # silence), across a minute: the expected finish stays as of the kept figures' arrival
    w.page.clock.run_for(30_000)
    printer_server.feed_delivery(ID, report(60, stage="waiting_for_person", stage_label="The printer is waiting for someone",
                                          printer_stage="paused_filament_runout", waiting_label="Filament ran out",
                                          at_the_printer="Load new filament."))
    w.until("return document.querySelector('#send-live .pc-state').textContent.startsWith('Waiting for a person');")
    w.page.clock.run_for(40_000)
    printer_server.restart(50)
    w.until("return document.querySelector('#send-live .pc-state').textContent === 'Printing';")
    assert card(w).locator(".pc-pct").inner_text() == "38%", "the last figures kept"
    assert card(w).locator(".pc-bar > div").evaluate("d => d.style.width") == "38%"
    assert cells_of(w) == printing, "layer, time left, expected finish and sent at, as before"
    assert card(w).locator(".pc-quiet").count() == 0
    assert card(w).locator(".pc-stage").count() == 0, "no word of the pause shown as news"
    assert text_of(w, "#btn-do") == "Printing…"
    # the connector's next sync: the new figures replace the kept ones
    printer_server.feed_delivery(ID, report(51, percent=40, layer=80, remaining_min=30))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '40%';")
    assert cells_of(w)[0] == "80 of 200layer"
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_the_wait_after_the_upload_keeps_the_bar_full_and_says_the_file_is_on_the_printer(page, printer_server, width):
    w = sent(page, printer_server, width=width)
    bare = dict(percent=None, layer=None, total_layers=None, remaining_min=None, printer_stage=None, printer_stage_label=None)
    printer_server.feed_delivery(ID, report(6, stage="uploading", stage_label="Sending the file to the printer",
                                          bytes_sent=4, bytes_total=4, **bare))
    w.until("return document.querySelector('#send-live .pc-pct').textContent === '100%';")
    printer_server.feed_delivery(ID, report(7, stage="waiting_for_printer", stage_label="Waiting for the printer to answer", **bare))
    w.until("return document.querySelector('#send-live .pc-stage').textContent.startsWith('The file is on the printer.');")
    assert card(w).locator(".pc-stage").inner_text() == "The file is on the printer. Waiting for the printer to answer"
    assert card(w).locator(".pc-pct").inner_text() == "100%"
    assert card(w).locator(".pc-state").inner_text() == "Sending to Shop H2S"
    assert card(w).locator(".pc-cancel").inner_text() == "Cancel sending"
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_the_send_step_while_the_users_other_plate_prints_shows_its_print_card_sent_by_you(page, printer_server, width):
    # sent from another tab: this page never followed it
    w = open_send_with(page, printer_server, example("printer-printing-yours.json"), width=width)
    w.until("return document.querySelector('#send-live .print-card .pc-file')?.textContent === '8 instances of Gusset Plate, sent by you';")
    assert card(w).locator(".pc-pct").inner_text() == "38%"
    assert "Send comes back when the printer is free; nothing queues." in text_of(w, "#send-printer")
    assert w.page.locator("#send-printer .busy-card").count() == 0
    assert w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#btn-do") in ("Send to Shop H2S", "Send")
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_unpairing_drops_the_last_print_note_and_a_new_pairing_never_brings_it_back(page, printer_server):
    w = sent(page, printer_server)
    printer_server.feed_delivery(ID, {**example("printer-delivery-done.json")["progress"], "job": ID, "sequence": 141, "sliced_file_kept": KEPT})
    w.until(FINISHED)
    now = w.run("return Date.now();")
    ended_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now // 1000))
    free = example("printer-free.json")
    free["printer"]["last_print"].update(sender={"name": "Alex Chen", "you": True}, delivery=ID, ended_at=ended_at)
    printer_server.set_printer(free)
    w.run("await wizard.printerStatus.refresh();")
    w.until(FINISHED)
    w.page.clock.run_for(60_000)
    printer_server.set_printer(example("printer-unpaired.json"))
    w.run("await wizard.printerStatus.refresh();")
    w.until(GONE)
    # paired again: the front server's last_print still names the print of the earlier pairing
    w.page.clock.run_for(60_000)
    printer_server.set_printer(free)
    w.run("await wizard.printerStatus.refresh();")
    w.until(GONE)
    assert w.page.locator("#last-print").is_hidden()
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    assert "Last print finished" not in w.page.locator("#pstat-pop").inner_text()
    assert "Nothing is printing." in w.page.locator("#pstat-pop").inner_text()
    assert w.problems == []


# ---- Stop print (the contract's "Stopping a print", to be built in PR-11: its shapes built here
# from its examples, not read)

def printing_status(state="printing", **current):
    """The user's own print in `state`, as the status gives it with the fields of a print stop."""
    body = example("printer-printing-yours.json")
    body["printer"]["state"] = state
    body["printer"]["current"].update({"print": ID, "stop_offered": state != "sending", "print_stop": None, **current})
    return body


def stop_prints(server):
    return [json.loads(b) for (m, p, b) in server.bodies if m == "POST" and p == "/api/printer/print-stop"]


def printing_with_stop(page, server, width=320, **current):
    w = sent(page, server, width=width)
    server.set_printer(printing_status(**current))
    server.feed_delivery(ID, report(57))
    w.until("return document.querySelector('#send-live .pc-halt') !== null "
            "&& !document.querySelector('#send-live .pc-halt').disabled;")
    return w


@pytest.mark.parametrize("width", [320, 680])
def test_stop_print_asks_first_keep_printing_changes_nothing_then_stopping(page, printer_server, width):
    w = printing_with_stop(page, printer_server, width=width)
    assert card(w).locator(".pc-cancel").count() == 0, "never both"
    halt = card(w).locator(".pc-halt")
    assert halt.inner_text() == "Stop print"
    halt.click()
    confirm = w.page.locator(".confirm-pop")
    assert confirm.locator("p").inner_text() == "Stop your print of 8 instances of Gusset Plate? This cannot be undone."
    confirm.get_by_role("button", name="Keep printing").click()
    assert stop_prints(printer_server) == []
    assert card(w).locator(".pc-halt").inner_text() == "Stop print"
    card(w).locator(".pc-halt").click()
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop print").click()
    w.until("return document.querySelector('#send-live .pc-halt')?.textContent === 'Stopping…';")
    assert card(w).locator(".pc-halt").is_disabled()
    assert stop_prints(printer_server) == [{"print": ID}]
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_a_print_stop_that_lapsed_shows_the_relays_sentences_in_amber_and_stop_print_comes_back(page, printer_server):
    lapsed = {"state": "lapsed", "by": {"name": "Alex Chen", "you": True}, "asked_at": "2026-11-28T18:40:02Z",
              "error": {"code": "delivery.print_stop_lapsed", "message": "The print could not be stopped from here.",
                        "remedy": "Stop it on the printer's screen.", "retryable": True, "detail": "lapsed"}}
    w = printing_with_stop(page, printer_server, print_stop=lapsed)
    w.until("return document.querySelector('#send-live .msg.warn') !== null;")
    assert card(w).locator(".msg.warn .what").inner_text() == "The print could not be stopped from here."
    assert card(w).locator(".msg.warn .todo").inner_text() == "Stop it on the printer's screen."
    assert card(w).locator(".pc-halt").inner_text() == "Stop print"
    assert not card(w).locator(".pc-halt").is_disabled()
    assert w.problems == []


def test_another_user_stops_a_print_from_its_card(page, printer_server):
    body = printing_status(sender={"name": "Sam Rivera", "you": False})
    printer_server.set_delivery(ID, report(57), slice="another")
    w = open_send_with(page, printer_server, body)
    w.until("return document.querySelector('#send-live .pc-halt') !== null;")
    card(w).locator(".pc-halt").click()
    confirm = w.page.locator(".confirm-pop")
    assert confirm.locator("p").inner_text() == "Stop Sam Rivera's print of 8 instances of Gusset Plate? This cannot be undone."
    confirm.get_by_role("button", name="Stop print").click()
    w.until("return document.querySelector('#send-live .pc-halt')?.textContent === 'Stopping…';")
    assert stop_prints(printer_server) == [{"print": ID}]
    assert w.problems == []


# ---- a warning answered from the card (the contract's "Answering a warning"): what the built page
# draws and sends; its rules are tests/pause-warning.test.js's

@pytest.mark.parametrize("width", [320, 680])
def test_a_camera_warning_is_ignored_from_the_users_own_card_after_its_question(page, printer_server, width):
    shown = example("printer-waiting-with-hint.json")["printer"]["current"]
    w = sent(page, printer_server, width=width)
    printer_server.set_printer(printing_status("waiting_for_person", **{
        key: shown[key] for key in ("printer_fault", "at_the_printer", "pause_warning")}))
    printer_server.feed_delivery(ID, waiting(57, printer_fault=shown["printer_fault"]))
    w.until("return document.querySelectorAll('#send-live .pc-answer').length === 2;")
    buttons = card(w).locator(".pc-answer")
    assert buttons.all_inner_texts() == ["Try again", "Ignore and continue"]
    assert no_sideways_scroll(w.page) == []
    buttons.nth(1).click()
    confirm = w.page.locator(".confirm-pop")
    assert shown["pause_warning"]["risk"] in confirm.locator("p").inner_text()
    confirm.get_by_role("button", name="Ignore and continue").click()
    w.until("return document.querySelector('#send-live .pc-warning-lines') !== null;")
    assert card(w).locator(".pc-warning-lines").inner_text() == "You pressed Ignore and continue. Waiting for the printer."
    assert card(w).locator(".pc-answer").count() == 0
    assert [json.loads(b) for (m, p, b) in printer_server.bodies if p == "/api/printer/warning-answer"] == [
        {"print": ID, "warning": shown["pause_warning"]["id"], "answer": "ignore"}]
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 680])
def test_a_failed_prints_card_has_the_steps_one_camera_button_and_its_picture_fits(page, printer_server, width):
    asked = example("printer-picture-asked.json")
    pictures = f"/api/printer/printers/{asked['printer']}/pictures"
    printer_server.script("POST", pictures, (202, asked))
    printer_server.script("GET", f"{pictures}/{asked['picture']}", (200, camera_picture()))
    w = sent(page, printer_server, width=width)
    free = example("printer-free-news-failed.json")
    free["printer"].update(id=asked["printer"], camera={"can_ask": True, "why": None})
    for ending in (free["printer"]["last_ending"], free["printer"]["last_print"]):
        ending.update(delivery=ID, sender={"name": "Alex Chen", "you": True})
    printer_server.set_printer(free)
    printer_server.feed_delivery(ID, {
        **report(70, printer_stages_seen=STAGES, printer_fault=FAULT), "state": "failed", "sliced_file_kept": KEPT,
        "error": {"code": "delivery.print_failed", "retryable": True, "detail": "printer error", "message": "The print failed.",
                  "remedy": "Look at the printer and clear its screen, then send the print again."}})
    w.until("return document.querySelector('#send-ended .pc-take') !== null;")
    camera = w.page.locator("#send-camera .camera-show")
    assert camera.count() == 1 and camera.is_hidden(), "one camera button on the step"
    w.page.locator("#send-ended .pc-take").click()
    w.until("const i = document.querySelector('#send-ended .pc-picture img'); return i !== null && i.complete && i.naturalWidth > 0;")
    assert w.page.locator("#send-ended .pc-answers button").all_inner_texts() == ["Take a new picture", "Close the camera"]
    assert no_sideways_scroll(w.page) == []
    w.page.locator("#send-ended .pc-close").click()
    assert w.run("return document.activeElement.textContent;") == "Take a picture"
    assert w.problems == []


@pytest.mark.parametrize("width", [320, 480, 800])
def test_a_bed_warnings_picture_fits_the_card_and_its_buttons_never_wait_for_it(page, printer_server, width):
    shown = example("printer-warning-bed.json")["printer"]["current"]
    asked = example("printer-picture-asked.json")
    pictures = f"/api/printer/printers/{asked['printer']}/pictures"
    printer_server.script("POST", pictures, (202, asked))
    printer_server.script("GET", f"{pictures}/{asked['picture']}", (200, camera_picture()))
    w = sent(page, printer_server, width=width)
    status = printing_status("waiting_for_person", **{
        key: shown[key] for key in ("printer_fault", "at_the_printer", "pause_warning")})
    status["printer"].update(id=asked["printer"], camera={"can_ask": True, "why": None})
    printer_server.set_printer(status)
    printer_server.feed_delivery(ID, waiting(57, printer_fault=shown["printer_fault"]))
    w.until("return document.querySelectorAll('#send-live .pc-answer').length === 2;")
    ignore = card(w).get_by_role("button", name="Ignore and continue")
    assert not ignore.is_disabled()
    card(w).get_by_role("button", name="Take a picture").click()
    w.until("const i = document.querySelector('#send-live .pc-picture img'); return i !== null && i.complete && i.naturalWidth > 0;")
    assert not ignore.is_disabled()
    assert no_sideways_scroll(w.page) == []
    assert w.run("""const img = document.querySelector('#send-live .pc-picture img').getBoundingClientRect();
        const card = document.querySelector('#send-live .print-card').getBoundingClientRect();
        return img.left >= card.left && img.right <= card.right && Math.abs(img.width / img.height - 14 / 9) < 0.05;""") is True
    # a picture the browser stops being able to show goes, and leaves the buttons
    w.run("document.querySelector('#send-live .pc-picture img').src = 'data:image/png;base64,AAAA';")
    w.until("return document.querySelector('#send-live .pc-picture') === null;")
    ignore.click()
    confirm = w.page.locator(".confirm-pop")
    assert confirm.locator("p").inner_text() == f"Is the build plate in place and clear? {shown['pause_warning']['risk']}"
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []
