"""The Send step with a printer in Chromium (wizard/README-details.md, "By phase", phase 5 item 5;
"The Send step", "When Send is not offered"): the card with the printer's name, the plate-clear
line above Send to the printer's name with its caret and menu (by pointer and by keyboard), Send
and what it sends, every state in which Send is not offered (the busy card, the amber messages
with Download, the line of a printer not heard from, the message of no printer paired with its
link), and the refusals of a send in their places. The fake front server answers the printer's
requests from the contract's example files (`printer=True`); time is the page's fake clock. The
answers' handling without a browser is in tests/sending.test.js; the step against a front server
of phase 2, Download alone, is in tests_browser/test_result_send.py."""
import copy
import json
from pathlib import Path

import pytest

from tests_browser.conftest import DIST
from tests_browser.fake_front_server import FakeFrontServer, held
from tests_browser.test_panel import no_sideways_scroll
from tests_browser.test_printer_icon import example
from tests_browser.test_result_send import JOB, sliced_stream
from tests_browser.test_preview_step import open_preview, until_drawn

# The plate's filament is where a new plate starts, the built-in default's PETG.
CLEAR = "Check that the plate is clear and PETG is loaded. Send starts the print at once."


@pytest.fixture
def printer_server():
    # (a front server of stage 1: the Send step with the one printer GET /api/printer gives; the
    # printer choice of several printers is in test_send_choice.py)
    with FakeFrontServer(DIST, printer=True, printers_before=True) as server:
        yield server


def open_send_with(page, server, body, width=320):
    """The wizard on the Send step with the contract's sliced plate, the printer's status `body`."""
    server.set_printer(body)
    sliced_stream(server)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send' && wizard.store.get().printerStatus !== null;")
    return w


def sends(server):
    return [json.loads(b) for (m, p, b) in server.bodies if m == "POST" and p == "/api/printer/deliveries"]


def text_of(w, selector):
    return w.page.locator(selector).inner_text()


def mine_sending():
    body = example("printer-printing-yours.json")
    body["printer"]["state"] = "sending"
    body["printer"]["current"].update(percent=None, layer=None, remaining_min=None)
    return body


@pytest.mark.parametrize("width,name,shown", [
    (320, "Bambu Lab printer", "Send"),
    (680, "Bambu Lab printer", "Send to Bambu Lab printer"),
    (320, "Bambu Lab printer in the north shop", "Send"),
    (680, "Bambu Lab printer in the north shop", "Send to Bambu Lab printer in the north shop"),
    (320, "Shop H2S", "Send to Shop H2S"),
])
def test_send_whose_label_does_not_fit_says_send_alone_never_a_cut_name(page, printer_server, width, name, shown):
    # Found joined: a printer found by its typed address is "Bambu Lab printer", and at 320 px
    # "Send to Bambu Lab printer" pushed the caret past the panel's edge; then, cut with an
    # ellipsis, it read "Send to Bambu Lab p…". The card above names the printer, so a label that
    # does not fit says Send alone, and a screen reader still hears the whole.
    body = example("printer-free.json")
    body["printer"]["name"] = name
    w = open_send_with(page, printer_server, body, width=width)
    assert no_sideways_scroll(w.page) == []
    group = w.page.locator("#final-action").bounding_box()
    caret = w.page.locator("#final-action .split-caret").bounding_box()
    assert caret["x"] + caret["width"] <= width - 14 + 0.5, (caret, width)
    assert group["x"] + group["width"] <= width - 14 + 0.5, (group, width)
    label = w.page.locator("#btn-do")
    assert label.inner_text() == shown
    assert label.evaluate("(b) => b.scrollWidth <= b.clientWidth"), "nothing cut"
    # the whole label is the accessible name only where the button is shortened; a label that fits
    # is its own name
    assert label.get_attribute("aria-label") == (f"Send to {name}" if shown == "Send" else None)
    assert w.page.locator("#send-summary .card dd").nth(0).inner_text() == name
    # the menu keeps the whole name
    w.page.click("#btn-do-caret")
    assert w.page.locator("#do-menu [role=menuitem]").first.inner_text() == f"Send to {name}"
    assert w.problems == []


def test_the_layer_preview_out_of_sight_asks_for_no_frames_while_the_send_step_shows(page, printer_server):
    # Found by the review of the batch printer-fixes-wizard: behind the Send step the layer preview
    # went on asking for a frame every frame, each a little drawing work, for as long as the page's
    # frames ran (in a browser test, every frame of each move of its clock), so that the work piled
    # up on the graphics side and the next page could not draw for seconds.
    w = open_send_with(page, printer_server, example("printer-free.json"))
    w.page.evaluate("""() => {
        window.__asked = 0;
        const ask = window.requestAnimationFrame;
        window.requestAnimationFrame = (fn) => { window.__asked += 1; return ask(fn); };
    }""")
    w.page.clock.run_for(5_000)
    assert w.page.evaluate("() => window.__asked") == 0
    # back on the Preview step it draws: its first layer is drawn and its bar shown
    w.page.click("#stepbar li[data-step=preview]")
    until_drawn(w)
    assert w.problems == []


def test_send_says_its_whole_label_again_when_the_panel_is_widened(page, printer_server):
    body = example("printer-free.json")
    body["printer"]["name"] = "Bambu Lab printer"
    w = open_send_with(page, printer_server, body, width=320)
    assert w.page.locator("#btn-do").inner_text() == "Send"
    w.page.set_viewport_size({"width": 680, "height": 900})
    w.until("return document.getElementById('btn-do').textContent === 'Send to Bambu Lab printer';")
    assert w.page.locator("#btn-do").get_attribute("aria-label") is None
    w.page.set_viewport_size({"width": 320, "height": 900})
    w.until("return document.getElementById('btn-do').textContent === 'Send';")
    # Download chosen from the menu is never shortened
    w.page.click("#btn-do-caret")
    w.page.locator("#do-menu [role=menuitem]", has_text="Download").click()
    assert w.page.locator("#btn-do").inner_text() == "Download the sliced file"
    assert w.page.locator("#btn-do").get_attribute("aria-label") is None
    assert w.problems == []


def test_a_free_printer_shows_its_name_the_plate_clear_line_and_send_with_its_caret(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    card = w.page.locator("#send-summary .card")
    assert card.locator("dt").all_inner_texts() == ["Printer", "Instances", "Print time", "Filament"]
    assert card.locator("dd").nth(0).inner_text() == "Shop H2S"
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == CLEAR
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    assert not w.page.locator("#btn-do").is_disabled()
    caret = w.page.locator("#btn-do-caret")
    assert caret.is_visible() and caret.get_attribute("aria-label") == "Choose action"
    # the button and its caret are one split button, and Back keeps the narrow width of its word
    # beside it (the mockup's footer on the Send step), the caret taking nothing from it
    do = w.page.locator("#btn-do").bounding_box()
    c = caret.bounding_box()
    assert abs(do["y"] - c["y"]) < 1 and abs((do["x"] + do["width"]) - c["x"]) < 1
    back = w.page.locator("#btn-back").bounding_box()
    assert back["width"] < do["width"]
    assert w.page.evaluate("(() => { const b = document.getElementById('btn-back'); return b.scrollWidth <= b.clientWidth; })()")
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_the_caret_menu_changes_what_the_button_does_and_never_acts(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    w.page.click("#btn-do-caret")
    menu = w.page.locator("#do-menu")
    assert menu.is_visible()
    assert menu.locator("[role=menuitem]").all_inner_texts() == ["Send to Shop H2S", "Download the sliced file"]
    assert w.page.locator("#btn-do-caret").get_attribute("aria-expanded") == "true"
    menu.locator("[role=menuitem]", has_text="Download").click()
    assert menu.is_hidden()
    assert text_of(w, "#btn-do") == "Download the sliced file"
    assert sends(printer_server) == []
    assert w.page.evaluate("document.activeElement.id") == "btn-do"
    with w.page.expect_download():
        w.page.click("#btn-do")
    assert sends(printer_server) == []
    # a click elsewhere closes an open menu, and so does Escape with the focus still on the caret
    w.page.click("#btn-do-caret")
    w.page.click("#send-summary")
    assert menu.is_hidden()
    w.page.click("#btn-do-caret")
    assert menu.is_visible()
    w.page.keyboard.press("Escape")
    assert menu.is_hidden()
    assert w.page.locator("#btn-do-caret").get_attribute("aria-expanded") == "false"


def test_the_caret_menu_by_keyboard(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    w.page.focus("#btn-do-caret")
    w.page.keyboard.press("Enter")
    assert w.page.locator("#do-menu").is_visible()
    assert w.page.evaluate("document.activeElement.id") == "do-print"
    w.page.keyboard.press("ArrowDown")
    assert w.page.evaluate("document.activeElement.textContent") == "Download the sliced file"
    w.page.keyboard.press("ArrowDown")
    assert w.page.evaluate("document.activeElement.id") == "do-print"
    w.page.keyboard.press("ArrowUp")
    w.page.keyboard.press("Escape")
    assert w.page.locator("#do-menu").is_hidden()
    assert w.page.evaluate("document.activeElement.id") == "btn-do-caret"
    assert text_of(w, "#btn-do") == "Send to Shop H2S", "Escape chose nothing"


def test_send_sends_the_slice_job_at_once_and_the_button_follows_the_users_plate(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().sent !== null || wizard.sending.model().view.kind === 'mine' || !wizard.sending.model().busy;")
    assert sends(printer_server) == [{"slice": JOB}]
    headers = [h for (m, p, h) in printer_server.request_headers if m == "POST" and p == "/api/printer/deliveries"][0]
    assert headers["x-penguinslicer-wizard"] == "1"
    # the printer's status then shows the user's plate on its way: the button is off and says so
    printer_server.set_printer(mine_sending())
    w.page.clock.run_for(10_000)
    w.until("return wizard.sending.model().view.kind === 'mine';")
    assert text_of(w, "#btn-do") == "Sending…"
    assert w.page.locator("#btn-do").is_disabled()
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    assert w.problems == []


def test_the_plate_clear_line_goes_while_sending_shows_and_comes_back_when_the_printer_can_take_a_plate(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    assert w.page.locator("#send-printer .plate-clear-line").count() == 1
    # the status asked after the 202 is held, so the step stays between the 202 and its answer
    gate = printer_server.hold_printer_status()
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().sent !== null;")
    assert gate.arrived.wait(timeout=30), "the status is asked at once after the 202"
    assert text_of(w, "#btn-do") == "Sending…"
    assert w.page.locator("#btn-do").is_disabled()
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    # the status answers that the printer is still free: the line stays away while the user's own
    # plate is on its way (the print card follows it), and comes back with Send once it has ended
    gate.release()
    w.until("return wizard.sending.model().sent === null;")
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    assert text_of(w, "#btn-do") == "Sending…"
    accepted = example("printer-send-accepted.json")["delivery"]
    printer_server.feed_delivery(accepted["id"], {
        **accepted["progress"], "state": "cancelled", "sequence": 2,
        "sliced_file_kept": {"slice": accepted["slice"], "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200},
    })
    w.until("return wizard.printing.live() === null;")
    w.until("return document.querySelector('#send-printer .plate-clear-line') !== null;")
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == CLEAR
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    assert w.problems == []


def test_the_plate_clear_line_stays_while_the_send_awaits_its_answer_and_goes_with_sending_when_no_print_card_follows(page, printer_server):
    # The guide ("The Send button"): the line goes once the send is accepted, while the button says
    # "Sending…", until the printer's status next answers. Before the answer nothing is accepted, so
    # the line stays above a button that is off. A 202 whose delivery job the page cannot read
    # follows no print card, so only the rule of "Sending…" keeps the line away until the status
    # answers.
    w = open_send_with(page, printer_server, example("printer-free.json"))
    post = held(202, {})
    printer_server.script("POST", "/api/printer/deliveries", post)
    gate = printer_server.hold_printer_status()
    w.page.click("#btn-do")
    assert post.arrived.wait(timeout=30), "the send reaches the front server"
    w.until("return wizard.sending.model().busy === true;")
    assert w.page.locator("#send-printer .plate-clear-line").count() == 1
    assert w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    post.release()
    w.until("return wizard.sending.model().sent !== null;")
    assert gate.arrived.wait(timeout=30), "the status is asked at once after the 202"
    w.until("return wizard.printing.live() === null;")
    assert text_of(w, "#btn-do") == "Sending…"
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    gate.release()
    w.until("return wizard.sending.model().sent === null;")
    w.until("return document.querySelector('#send-printer .plate-clear-line') !== null;")
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    assert w.problems == []


BUSY = [
    ("printer-waiting-for-person.json", "Waiting for a person", "12 instances: Gusset Plate and L Bracket, sent by Sam Rivera",
     # (a figure the printer has not given is left out, never a placeholder)
     ["6:02 pmsent at"]),
    ("printer-busy-at-the-printer.json", "Printing", "Started at the printer, not from PenguinSlicer.",
     ["9 of 160layer", "1 h 35 mintime left"]),
]


@pytest.mark.parametrize("name, head, file, cells", BUSY, ids=[b[0] for b in BUSY])
def test_a_busy_printer_shows_the_print_card_where_the_busy_card_was_and_send_is_off(page, printer_server, name, head, file, cells):
    w = open_send_with(page, printer_server, example(name))
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    card = w.page.locator("#send-live .print-card")
    assert card.locator(".pc-state").inner_text() == head
    assert card.locator(".pc-file").inner_text() == file
    got = [t.replace("\n", "") for t in card.locator(".pc-grid > div").all_inner_texts()]
    assert got[:2] == cells
    assert card.locator(".pc-cancel").count() == 0
    assert w.page.locator("#send-printer .printer-line.msg.info .what").inner_text() == "Send comes back when the printer is free; nothing queues."
    assert w.page.locator("#send-printer .busy-card").count() == 0
    assert w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    assert no_sideways_scroll(w.page) == []


def test_cancel_sending_from_a_user_who_did_not_send_the_print(page, printer_server):
    # another user's plate on its way, its delivery job named to every user of the group (PR-10)
    job = "j5b20e7c4"
    sending = example("printer-sending.json")
    sending["printer"]["current"]["delivery"] = job
    w = open_send_with(page, printer_server, sending)
    printer_server.set_delivery(job, {**example("printer-delivery-printing.json")["progress"], "job": job,
                                      "stage": "uploading", "stage_label": "Sending the file to the printer"}, slice="another")
    w.until("return document.querySelector('#send-live .print-card .pc-cancel') !== null;")
    assert w.page.locator("#send-live .pc-file").inner_text() == "4 instances of L Bracket, sent by Sam Rivera"
    assert w.page.locator("#send-live .pc-pct").inner_text() == "40%"
    w.page.locator("#send-live .pc-cancel").click()
    w.until(f"return wizard.printing.model().card === null || wizard.printing.model().card.cancel.label === 'Cancelling…';")
    assert [p for (m, p, b) in printer_server.bodies if p.endswith("/cancel")] == [f"/api/printer/deliveries/{job}/cancel"]
    assert no_sideways_scroll(w.page) == []


def test_send_stays_off_beside_a_busy_printer_at_any_other_change_of_the_store(page, printer_server):
    # the panel turns the button on with the sliced plate at each change of the store; the step
    # puts its own state back after it, so that Send never turns on beside a busy printer
    w = open_send_with(page, printer_server, example("printer-busy-at-the-printer.json"))
    assert w.page.locator("#btn-do").is_disabled()
    w.run("wizard.store.set({ advanced: !wizard.store.get().advanced });")
    assert w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#btn-do") == "Send to Shop H2S"


def other(state):
    body = example("printer-free.json")
    body["printer"]["state"] = state
    return body


def offline_exact():
    body = example("printer-offline-at-least.json")
    body["printer"].update(silent_for_s=420, silent_at_least=False)
    return body


# Each case's four lines are tested on Node (tests/sending.test.js); this shows them drawn, in order,
# with Download, and that the third line opens the printer details, which only a browser shows.
MESSAGES = [
    (offline_exact, "The printer connector is offline.",
     ["Send is off until the printer connector is online again.", "Open the printer details to see what to do."]),
    (lambda: other("unreachable"), "PenguinSlicer cannot connect to the printer.",
     ["Send is off until the printer is connected.", "Open the printer details to see what to do."]),
    (lambda: other("not_understood"), "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet.",
     ["Look at the printer's screen; your sliced plate stays ready. Or download the file."]),
]


@pytest.mark.parametrize("make, what, todo", MESSAGES, ids=["offline", "unreachable", "not_understood"])
def test_a_printer_that_cannot_take_a_plate_shows_its_amber_message_with_download(page, printer_server, make, what, todo):
    w = open_send_with(page, printer_server, make())
    box = w.page.locator("#send-printer .msg.warn")
    assert box.locator(".what").inner_text() == what
    lines = box.locator(".todo").all_inner_texts()
    assert lines[:len(todo)] == todo
    if len(todo) == 2:
        assert len(lines) == 3 and lines[2].endswith("You can download the file now.")
    assert w.page.locator("#btn-do").is_disabled()
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    with w.page.expect_download():
        box.locator(".btn", has_text="Download the sliced file").click()
    assert sends(printer_server) == []
    assert no_sideways_scroll(w.page) == []
    if len(todo) == 2:
        box.locator("button.open-details").click()
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        assert "What to do" in w.page.locator("#pstat-pop").inner_text()


def test_a_printer_not_heard_from_yet_shows_its_line_and_send_is_off(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-paired.json"))
    assert text_of(w, "#send-printer .printer-line.msg.info .what") == "Waiting to hear from Shop H2S."
    assert w.page.locator("#btn-do").is_disabled()
    assert w.page.locator("#btn-do-caret").is_visible()


def test_no_printer_paired_names_no_printer_and_offers_download_and_the_link(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-no-printer.json"))
    box = w.page.locator("#send-printer .msg.warn")
    assert box.locator(".what").inner_text() == "Sliced file cannot be sent directly to printer."
    assert box.locator(".todo").inner_text() == "Follow these instructions to pair a printer with PenguinSlicer."
    # the whole sentence is the link, to the page of instructions on GitHub, in a new tab (item 17)
    link = box.locator(".todo a")
    assert link.inner_text() == "Follow these instructions to pair a printer with PenguinSlicer."
    assert link.get_attribute("href") == "https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md"
    assert link.get_attribute("target") == "_blank"
    assert link.get_attribute("rel") == "noopener"
    assert "Orca" not in box.inner_text() and "Bambu" not in box.inner_text()
    assert w.page.locator("#final-action button").all_inner_texts() == ["Download the sliced file"]
    assert w.page.locator("#btn-do-caret").count() == 0
    assert w.page.locator(".plate-clear-line").count() == 0
    assert w.page.locator("#send-summary dt").all_inner_texts() == ["Instances", "Print time", "Filament"]
    step = w.page.locator("section.step[data-step=send]").inner_text().lower()
    assert "send to" not in step and "shop h2s" not in step
    with w.page.expect_download():
        w.page.click("#btn-do")
    assert no_sideways_scroll(w.page) == []


def test_a_send_refused_shows_printer_deliverys_sentence_in_place_of_send_beside_the_state_that_follows(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    printer_server.refuse("send", "delivery.printer_busy")
    printer_server.set_printer(example("printer-busy-at-the-printer.json"))
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().view.kind === 'busy';")
    box = w.page.locator("#send-printer .msg.warn")
    assert box.locator(".what").inner_text() == "The printer is busy printing L_Bracket-20261128-1625, 38 percent done."
    assert box.locator(".todo").inner_text() == "Wait for that print to finish, then send this one."
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    assert w.page.locator("#btn-do").is_disabled()
    # never sent again by itself
    w.page.clock.run_for(60_000)
    assert len(sends(printer_server)) == 1


def test_a_send_refused_as_expired_shows_the_expired_message_in_place_of_send(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    printer_server.refuse("send", "front.sliced_file_expired")
    w.page.click("#btn-do")
    w.until("return wizard.slicing.model().kind === 'expired';")
    box = w.page.locator("#send-printer .msg.info")
    assert box.locator(".what").inner_text() == example("printer-send-expired.json")["message"]
    assert box.locator(".btn", has_text="Slice again").is_visible()
    assert not w.page.locator("#final-action").is_visible()


def test_a_send_refused_by_the_rate_limit_shows_its_sentence_where_the_button_is_for_the_wait(page, printer_server):
    w = open_send_with(page, printer_server, example("printer-free.json"))
    printer_server.refuse("send", "delivery.rate_limited", retry_after=12)
    w.page.click("#btn-do")
    error = w.page.locator("#send-errors .msg.error")
    error.wait_for(state="visible")
    assert w.page.locator("#btn-do").is_disabled()
    w.page.clock.run_for(12_000)
    w.until("return !document.getElementById('btn-do').disabled;")
    assert error.count() == 0


@pytest.mark.parametrize("width", [320, 480, 520, 680])
def test_the_send_step_with_a_printer_fits_each_width(page, printer_server, width):
    w = open_send_with(page, printer_server, example("printer-waiting-for-person.json"), width=width)
    assert no_sideways_scroll(w.page) == []
    printer_server.set_printer(example("printer-free.json"))
    w.page.clock.run_for(10_000)
    w.until("return wizard.sending.model().view.kind === 'ready';")
    assert no_sideways_scroll(w.page) == []
    text = w.page.locator("#wizard").inner_text().lower()
    assert "student" not in text and "mentor" not in text and "team" not in text


# ---- the nozzle turns Send off, and "Print from"
#
# The printer objects of the contract's examples asked with a sliced plate; the fake answers
# `for_plate` only to the status asked with the plate's slice job, which the Send step asks.
_EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "wizard-front"
PLATE = {name: json.loads((_EXAMPLES / file).read_text(encoding="utf-8")) for name, file in (
    ("for_plate", "printer-free-for-plate.json"),
    ("nozzle_refused", "printer-free-for-plate-nozzle-refused.json"))}


def plate(name):
    return copy.deepcopy(PLATE[name])


def open_send_for_plate(page, server, body, width=320):
    w = open_send_with(page, server, body, width=width)
    w.until("return wizard.store.get().printerStatus.slice === wizard.slicing.model().slice;")
    return w


def test_the_relays_verdict_on_the_nozzle_turns_send_off_with_its_sentence(page, printer_server):
    w = open_send_for_plate(page, printer_server, plate("nozzle_refused"))
    refusal = PLATE["nozzle_refused"]["printer"]["for_plate"]["refusal"]
    box = w.page.locator("#send-printer .msg.warn")
    assert box.count() == 1
    assert box.locator(".what").inner_text() == refusal["message"]
    assert box.locator(".todo").inner_text() == refusal["remedy"]
    assert w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#btn-do") == "Send to Shop H2S"
    assert w.page.locator("#send-summary .print-from").count() == 0
    assert w.page.locator("#send-printer .plate-clear-line").count() == 0
    # Download, from the caret's menu, is still on
    w.page.click("#btn-do-caret")
    w.page.click("#do-menu [data-action=download]")
    assert not w.page.locator("#btn-do").is_disabled()
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_a_send_refused_for_the_nozzle_shows_the_relays_sentence_once_in_place_of_send(page, printer_server):
    # the status said nothing of the nozzle when Send was pressed; the refusal and the status that
    # follows it say the same sentence, which shows once
    refused = plate("nozzle_refused")
    w = open_send_with(page, printer_server, example("printer-free.json"))
    printer_server.set_printer(refused)
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().view.kind === 'nozzle';")
    assert w.page.locator("#send-printer .msg.warn").count() == 1
    assert w.page.locator("#send-printer .msg.warn .what").inner_text() == refused["printer"]["for_plate"]["refusal"]["message"]
    assert w.page.locator("#btn-do").is_disabled()
    w.page.clock.run_for(60_000)
    assert len(sends(printer_server)) == 1


def test_print_from_lists_each_source_on_one_line_with_the_relays_preselection_and_sends_the_choice(page, printer_server):
    body = plate("for_plate")
    sources = body["printer"]["filament_sources"]
    sources[1]["name"] = "<img src=x onerror=alert(1)>"
    sources[2]["colour"] = "red;background:url(https://example.invalid/x)"
    w = open_send_for_plate(page, printer_server, body)
    group = w.page.locator("#send-summary fieldset.print-from")
    # Print from is the summary card's last row, the group named by it
    assert w.page.locator("#send-summary dt").all_inner_texts()[-1] == "Print from"
    assert group.get_attribute("aria-label") == "Print from"
    lines = group.locator("label.source")
    assert lines.count() == 5
    assert [lines.nth(i).inner_text().replace("\n", " ").strip() for i in range(5)] == [
        "External spool PolyLite PLA Not read from the spool",
        "AMS 1, slot 1 Bambu PLA Basic · <img src=x onerror=alert(1)>",
        "AMS 1, slot 2 Bambu PETG HF",
        "AMS 1, slot 3 Bambu PLA Basic",
        "AMS 1, slot 4 empty",
    ]
    # Only a browser lays out: the mark of a spool whose tag was not read is a quiet line of its
    # own, under the source's words, in the muted colour, its fuller sentence the panel's tooltip
    # (which source gets it, and the words, are the Node suite's).
    mark = group.locator(".not-read")
    assert mark.count() == 1
    assert mark.get_attribute("data-tip").startswith("The printer could not read this spool.")
    assert mark.bounding_box()["y"] > lines.nth(0).locator(".where").bounding_box()["y"]
    assert mark.evaluate("(m) => getComputedStyle(m).color") != \
        lines.nth(0).locator(".where").evaluate("(m) => getComputedStyle(m).color")
    assert group.locator("img").count() == 0, "a name is its characters, never markup"
    # the colours: #RRGGBB reaches the swatch; any other form never reaches a style
    swatches = group.locator(".swatch")
    assert swatches.nth(0).evaluate("(s) => getComputedStyle(s).backgroundColor") == "rgb(26, 26, 26)"
    assert swatches.nth(2).get_attribute("style") is None
    assert "none" in swatches.nth(2).get_attribute("class")
    # the relay's preselection is checked, the empty slot cannot be chosen, Send is on
    assert group.locator("input:checked").get_attribute("value") == "ams:0:2"
    assert group.locator("input[value='ams:0:3']").is_disabled()
    assert not w.page.locator("#btn-do").is_disabled()
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == "Check that the plate is clear. Send starts the print at once."
    assert w.page.locator("#send-printer .source-warning .msg").count() == 0
    # a source with a warning: shown under the card, above the plate-clear line, Send stays on
    lines.nth(2).click()
    assert w.page.locator("#send-printer .source-warning .msg.warn .what").inner_text() == "The printer reports this spool as PETG, but the plate was sliced for PLA. Load PLA, or correct the material on the printer's screen."
    warning = w.page.locator("#send-printer .source-warning").bounding_box()
    assert warning["y"] > w.page.locator("#send-summary .card").bounding_box()["y"]
    assert warning["y"] < w.page.locator("#send-printer .plate-clear-line").bounding_box()["y"]
    assert not w.page.locator("#btn-do").is_disabled()
    # the choice stands across the status's next answer, the same radio still in the page
    radio = group.locator("input[value='ams:0:1']").element_handle()
    w.page.clock.run_for(10_000)
    w.until("return wizard.store.get().printerStatus.answeredAt > 0;")
    assert radio.evaluate("(r) => r.isConnected && r.checked")
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().sent !== null || wizard.printing.live() !== null;")
    assert sends(printer_server) == [{"slice": JOB, "print_from": {"kind": "ams", "unit": 0, "slot": 1}}]
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []


def test_print_from_with_nothing_preselected_waits_for_a_choice_and_moves_by_the_arrow_keys(page, printer_server):
    body = plate("for_plate")
    body["printer"]["for_plate"]["print_from"] = None
    unnamable = "The printer connector cannot start a print from this unit."
    body["printer"]["filament_sources"].append({
        "place": {"kind": "ams", "unit": 128, "slot": 0}, "material": "PLA", "colour": "#00AA00", "name": None,
        "identified": True, "loaded": False, "empty": False, "choosable": False, "reason": unnamable})
    w = open_send_for_plate(page, printer_server, body)
    group = w.page.locator("#send-summary fieldset.print-from")
    assert group.locator("input:checked").count() == 0
    assert w.page.locator("#btn-do").is_disabled()
    last = group.locator("label.source").nth(5)
    assert last.inner_text().replace("\n", " ") == f"AMS HT 1 PLA {unnamable}"
    assert group.locator("input[value='ams:128:0']").is_disabled()
    # by keyboard: a radio chosen, then the arrow keys move the choice past the empty slot
    group.locator("input[value='ams:0:2']").focus()
    w.page.keyboard.press("Space")
    w.until("return wizard.sending.model().choice === 'ams:0:2';")
    assert not w.page.locator("#btn-do").is_disabled()
    w.page.keyboard.press("ArrowDown")
    w.until("return wizard.sending.model().choice === 'external';")
    assert w.page.evaluate("() => document.activeElement.value") == "external"
    assert w.problems == []


def test_with_no_filament_sources_reported_the_step_and_the_send_are_as_before(page, printer_server):
    body = plate("for_plate")
    body["printer"]["filament_sources"] = None
    body["printer"]["for_plate"].update(print_from=None, warnings=[])
    w = open_send_for_plate(page, printer_server, body)
    assert w.page.locator("#send-summary .print-from").count() == 0
    assert text_of(w, "#send-printer .plate-clear-line").replace("\n", " ") == CLEAR
    w.page.click("#btn-do")
    w.until("return wizard.sending.model().sent !== null || wizard.printing.live() !== null;")
    assert sends(printer_server) == [{"slice": JOB}]


def test_after_the_print_has_ended_the_choice_stands_above_the_send_button(page, printer_server):
    w = open_send_for_plate(page, printer_server, plate("for_plate"))
    w.page.locator("#send-summary label.source").nth(1).click()
    w.page.click("#btn-do")
    w.until("return wizard.printing.live() !== null;")
    assert w.page.locator("#send-summary .print-from").count() == 0, "gone while the plate is on its way"
    accepted = example("printer-send-accepted.json")["delivery"]
    printer_server.feed_delivery(accepted["id"], {
        **accepted["progress"], "state": "cancelled", "sequence": 2,
        "sliced_file_kept": {"slice": accepted["slice"], "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200},
    })
    w.until("return wizard.printing.live() === null;")
    w.until("return document.querySelector('#send-summary .print-from') !== null;")
    group = w.page.locator("#send-summary .print-from")
    assert group.locator("input:checked").get_attribute("value") == "ams:0:0"
    # (the step scrolls above the footer: brought into view, the whole list sits above Send)
    group.scroll_into_view_if_needed()
    assert group.bounding_box()["y"] + group.bounding_box()["height"] <= w.page.locator("#btn-do").bounding_box()["y"]
    assert not w.page.locator("#btn-do").is_disabled()
    assert no_sideways_scroll(w.page) == []
