"""Pairing and unpairing in Chromium (wizard/README-details.md, "By phase", phase 5 item 4; "Pairing
a printer"): the pairing form in the printer details with each answer, a code being typed kept
through the answers of GET /api/printer, the rate limit's wait on the page's fake clock, and Unpair
this printer with its confirmation, off during a print PenguinSlicer follows, and its refusal. The
fake front server answers the printer's requests from the contract's example files
(`printer=True`). The answers' handling without a browser, the recovery after a lost answer among
them, is in tests/pairing.test.js."""
import json

import pytest

from tests_browser.conftest import DIST
from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.test_panel import no_sideways_scroll
from tests_browser.test_printer_icon import example, icon, open_with

PAIRED = "Paired with Shop H2S. Everyone in 6238 (Popcorn Penguins) can now send to it."
WRONG = "No printer connector is showing that code right now. Check the code and try again in a moment."
QUESTION = "Unpair Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is paired again."


@pytest.fixture
def printer_server():
    # (a front server of stage 1, whose page pairs in the printer details and reads GET /api/printer
    # as the one printer)
    with FakeFrontServer(DIST, printer=True, printers_before=True) as server:
        yield server


def open_details(w):
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")


def pairings(server):
    return [json.loads(b) for (m, p, b) in server.bodies if m == "POST" and p == "/api/printer/pairing"]


def unpairings(server):
    return [p for (m, p, _) in server.bodies if m == "DELETE" and p == "/api/printer/pairing"]


def test_the_form_is_in_the_details_with_no_printer_and_pairs_with_the_code_in_small_letters(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    pop = w.page.locator("#pstat-pop")
    assert pop.locator(".pp-pair-label").inner_text() == "Pairing code"
    assert pop.locator("#pp-code").is_visible()
    pair = pop.locator(".pp-pair button")
    assert pair.inner_text() == "Pair"
    assert pair.is_disabled(), "Pair is off while the field is empty"
    assert pop.locator(".pp-unpair").is_hidden()
    assert no_sideways_scroll(w.page) == []
    w.page.fill("#pp-code", "b6mq dn77")
    assert not pair.is_disabled()
    w.page.press("#pp-code", "Enter")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert w.page.locator("#notices .n-what").inner_text() == PAIRED
    assert pairings(printer_server) == [{"code": "b6mq dn77"}]
    # the form goes; the icon shows the grey dot and "…" until the connector first reports
    assert pop.locator(".pp-pair").is_hidden()
    assert icon(w)["text"] == "…"
    assert "Pairing is not finished" in pop.inner_text()
    assert pop.locator(".pp-unpair-link").inner_text() == "Unpair this printer"
    # unpaired in the same page, the form comes back with its field emptied and Pair off
    printer_server.set_printer(example("printer-free.json"))
    w.page.clock.run_for(10_000)
    w.until("return wizard.store.get().printerStatus.printer.state === 'free';")
    w.page.click("#pstat-pop .pp-unpair-link")
    w.page.locator(".confirm-pop .btn", has_text="Unpair").click()
    w.until("return wizard.store.get().printerStatus.printer.state === 'no_printer';")
    assert pop.locator(".pp-pair").is_visible()
    assert w.page.locator("#pp-code").input_value() == ""
    assert pair.is_disabled()
    assert w.problems == []


def test_the_field_takes_the_code_in_capitals_with_its_hyphen(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    w.page.fill("#pp-code", "B6MQ-DN77")
    w.page.click("#pstat-pop .pp-pair button")
    w.until("return wizard.store.get().printerStatus.printer.state === 'not_heard_from';")
    assert pairings(printer_server) == [{"code": "B6MQ-DN77"}]


def is_danger_red(w, selector):
    """Whether the element's colour is the panel's red, its --danger."""
    return w.page.evaluate("""(selector) => { const probe = document.createElement('span'); probe.style.color = 'var(--danger)';
        document.getElementById('wizard').append(probe); const red = getComputedStyle(probe).color; probe.remove();
        return getComputedStyle(document.querySelector(selector)).color === red; }""", selector)


def test_a_wrong_code_is_the_sentence_in_red_under_the_field_which_typing_takes_away(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    w.page.fill("#pp-code", "ZZZZ-ZZZZ")
    w.page.press("#pp-code", "Enter")
    error = w.page.locator("#pstat-pop .pp-error")
    error.wait_for(state="visible")
    assert error.inner_text() == WRONG
    # in the panel's red, its --danger
    assert w.page.evaluate("""() => { const probe = document.createElement('span'); probe.style.color = 'var(--danger)';
        document.getElementById('wizard').append(probe); const red = getComputedStyle(probe).color; probe.remove();
        return getComputedStyle(document.querySelector('#pstat-pop .pp-error')).color === red; }""")
    assert w.page.locator("#pp-code").get_attribute("aria-describedby") == "pp-code-error"
    assert w.page.locator("#pp-code").input_value() == "ZZZZ-ZZZZ", "the code stays to be corrected"
    assert w.page.evaluate("document.activeElement.id") == "pp-code", "the field keeps its focus"
    w.page.keyboard.press("Backspace")
    assert w.page.locator("#pp-code").input_value() == "ZZZZ-ZZZ"
    assert error.is_hidden()
    assert no_sideways_scroll(w.page) == []


def test_already_paired_shows_the_sentence_and_the_status_asked_shows_the_printer(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    printer_server.refuse("pair", "delivery.already_paired")
    w.page.fill("#pp-code", "b6mq dn77")
    printer_server.set_printer(example("printer-free.json"))
    w.page.press("#pp-code", "Enter")
    w.until("return wizard.store.get().printerStatus.printer.state === 'free';")
    assert icon(w)["text"] == "Free"
    assert "Unpair this printer" in w.page.locator("#pstat-pop").inner_text()


def test_too_many_wrong_codes_turn_the_field_and_pair_off_for_the_wait(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    printer_server.refuse("pair", "delivery.rate_limited", retry_after=41)
    w.page.fill("#pp-code", "ZZZZ-ZZZZ")
    w.page.press("#pp-code", "Enter")
    error = w.page.locator("#pstat-pop .pp-error")
    error.wait_for(state="visible")
    assert error.inner_text() == "Too many wrong codes. Wait a minute, then try again."
    assert w.page.locator("#pp-code").is_disabled()
    assert w.page.locator("#pstat-pop .pp-pair button").is_disabled()
    w.page.clock.run_for(40_000)
    assert w.page.locator("#pp-code").is_disabled()
    w.page.clock.run_for(1_000)
    w.until("return !document.getElementById('pp-code').disabled;")
    assert error.is_hidden()
    assert not w.page.locator("#pstat-pop .pp-pair button").is_disabled()


def test_a_code_being_typed_and_its_focus_outlive_the_answers_of_the_status(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    w.page.click("#pp-code")
    w.page.keyboard.type("b6mq")
    shown = w.run("return wizard.store.get().printerStatus.answeredAt;")
    w.page.clock.run_for(10_000)
    # the next answer of GET /api/printer has been shown, and the details drawn afresh from it
    w.until("return wizard.store.get().printerStatus.answeredAt > arg;", shown)
    assert w.page.locator("#pp-code").input_value() == "b6mq"
    assert w.page.evaluate("document.activeElement && document.activeElement.id") == "pp-code"
    w.page.keyboard.type(" dn77")
    assert w.page.locator("#pp-code").input_value() == "b6mq dn77"


def test_from_the_send_step_with_no_printer_pairing_is_in_the_printer_details(page, printer_server):
    # The Send step's message links to the page of instructions (feedback item 17); pairing itself
    # stays in the printer details, reached from the printer-status icon on every step.
    from tests_browser.test_send_printer import open_send_with  # the Send step with a sliced plate
    w = open_send_with(page, printer_server, example("printer-no-printer.json"))
    assert w.page.locator("#send-printer button.linkish").count() == 0
    open_details(w)
    assert w.page.locator("#pstat-pop #pp-code").is_visible()
    w.page.fill("#pp-code", "b6mq dn77")
    w.page.press("#pp-code", "Enter")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert pairings(printer_server) == [{"code": "b6mq dn77"}]


# ---- unpairing

def test_unpair_asks_and_keep_changes_nothing(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    open_details(w)
    link = w.page.locator("#pstat-pop .pp-unpair-link")
    assert not link.is_disabled()
    link.click()
    box = w.page.locator(".confirm-pop")
    box.wait_for(state="visible")
    assert box.locator("p").inner_text() == QUESTION
    assert box.locator(".btn").all_inner_texts() == ["Keep", "Unpair"]
    assert no_sideways_scroll(w.page) == []
    box.locator(".btn", has_text="Keep").click()
    assert box.count() == 0
    assert w.page.locator("#pstat-pop").is_visible(), "a click in the confirmation does not close the details"
    assert unpairings(printer_server) == []
    # Escape in the confirmation keeps, and leaves the details open
    link.click()
    box.wait_for(state="visible")
    w.page.keyboard.press("Escape")
    assert box.count() == 0
    assert w.page.locator("#pstat-pop").is_visible()
    assert unpairings(printer_server) == []


def test_unpair_confirmed_leaves_no_printer_and_the_form_comes_back(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    open_details(w)
    w.page.click("#pstat-pop .pp-unpair-link")
    w.page.locator(".confirm-pop .btn", has_text="Unpair").click()
    w.until("return wizard.store.get().printerStatus.printer.state === 'no_printer';")
    assert unpairings(printer_server) == ["/api/printer/pairing"]
    assert icon(w)["text"] == "No printer"
    assert w.page.locator("#pstat-pop .pp-pair").is_visible()
    assert w.page.locator("#pstat-pop .pp-unpair").is_hidden()
    assert w.problems == []


def test_unpair_is_off_with_its_line_while_a_followed_print_goes_on(page, printer_server):
    w = open_with(page, printer_server, example("printer-printing-yours.json"))
    open_details(w)
    link = w.page.locator("#pstat-pop .pp-unpair-link")
    assert link.is_disabled()
    assert w.page.locator("#pstat-pop .pp-unpair-line").inner_text() == "Shop H2S is printing; unpair it when the print has ended."
    assert not is_danger_red(w, "#pstat-pop .pp-unpair-line"), "the line of a print going on is not a refusal"
    # a print started at the printer is not PenguinSlicer's to follow
    printer_server.set_printer(example("printer-busy-at-the-printer.json"))
    w.page.clock.run_for(10_000)
    w.until("return wizard.store.get().printerStatus.printer.current.from_penguinslicer === false;")
    assert not link.is_disabled()
    assert w.page.locator("#pstat-pop .pp-unpair-line").is_hidden()


def test_an_unpairing_refused_shows_its_sentence_under_the_link_which_stays_off(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    open_details(w)
    printer_server.refuse("unpair", "delivery.unpair_while_printing")
    w.page.click("#pstat-pop .pp-unpair-link")
    w.page.locator(".confirm-pop .btn", has_text="Unpair").click()
    line = w.page.locator("#pstat-pop .pp-unpair-line")
    line.wait_for(state="visible")
    assert line.inner_text() == ("Shop H2S is printing a plate that PenguinSlicer is following, so it cannot be unpaired now. "
                                 "Unpair it when the print has ended.")
    assert w.page.locator("#pstat-pop .pp-unpair-link").is_disabled()
    assert is_danger_red(w, "#pstat-pop .pp-unpair-line"), "a refusal is in the panel's red"
    # closed and opened again, the details offer it as the printer's status allows
    w.page.click("#pstat-pop .pp-close")
    open_details(w)
    assert not w.page.locator("#pstat-pop .pp-unpair-link").is_disabled()


def test_the_form_and_the_link_fit_the_details_at_each_width(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    open_details(w)
    for width in (320, 480, 520, 680):
        w.width(width)
        pop = w.page.locator("#pstat-pop").bounding_box()
        for selector in ("#pp-code", "#pstat-pop .pp-pair button"):
            b = w.page.locator(selector).bounding_box()
            assert b["x"] >= pop["x"] and b["x"] + b["width"] <= pop["x"] + pop["width"] + 0.5, (selector, width)
        assert no_sideways_scroll(w.page) == [], width
    text = w.page.locator("#pstat-pop").inner_text().lower()
    assert "student" not in text and "mentor" not in text and "team" not in text
