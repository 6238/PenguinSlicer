"""The printer-status icon and the printer details in Chromium (wizard/README-details.md, "By
phase", phase 5 item 3; "The printer-status icon"): every state of the contract drawn on the icon,
the details of the example files, their opening on rest and closing after the pointer leaves, a
click that pins them and each way of closing them, the asking every PRINTER_POLL_S, the icon in
advanced settings, and a front server of phase 2, against which the icon is hidden. The fake front
server answers the printer's requests from the contract's example files (`printer=True`); time is
the page's fake clock."""
import copy
import json
from pathlib import Path

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import EXAMPLES, FakeFrontServer
from tests_browser.test_panel import no_sideways_scroll


#: Answers of a front server of before, whose examples the contract no longer holds (the state
#: `failed`, retired with the last print's ending).
BEFORE = Path(__file__).resolve().parents[1] / "tests" / "fakes" / "before"


def example(name):
    before = BEFORE / name
    path = before if before.exists() else EXAMPLES / "wizard-front" / name
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def printer_server():
    # (a front server of stage 1: the icon of the one printer GET /api/printer gives; the icon for
    # several printers is in test_send_choice.py)
    with FakeFrontServer(DIST, printer=True, printers_before=True) as server:
        yield server


def open_with(page, server, body=None, width=320):
    if body is not None:
        server.set_printer(body)
    w = Wizard(page, server, width)
    w.until("return wizard.store.get().printerStatus !== null;")
    return w


def show(w, body):
    """The page told `body`, the front server's answer to its next ask of the printer's status, asked
    at once: the page opened once shows one status after another, as a page left open does."""
    w.server.set_printer(body)
    w.run("await wizard.printerStatus.refresh();")


def icon(w):
    return w.page.evaluate("""() => { const b = document.getElementById('pstat');
        return {cls: b.className, text: b.querySelector('.ptext').textContent, label: b.getAttribute('aria-label'),
                hidden: b.hidden, title: b.getAttribute('title'), expanded: b.getAttribute('aria-expanded')}; }""")


def details_text(w):
    return w.page.locator("#pstat-pop").inner_text()


def in_state(state, **current):
    body = example("printer-printing-yours.json")
    body["printer"]["state"] = state
    body["printer"]["current"].update(current)
    return body


STATES = [
    ("printer-free.json", None, "s-idle", "Free"),
    ("printer-printing-yours.json", None, "s-printing", "Printing 38%"),
    ("printer-busy-at-the-printer.json", None, "s-printing", "Printing 12%"),
    ("printer-waiting-for-person.json", None, "s-waiting", "Waiting"),
    ("printer-gone-quiet.json", None, "s-offline", "Not connected"),
    ("printer-offline-at-least.json", None, "s-offline", "Not connected"),
    # a front server of before the last ending: read as free, never Failed
    ("printer-failed.json", None, "s-idle", "Free"),
    ("printer-not-followed.json", None, "s-offline", "Not connected"),
    ("printer-paired.json", None, "s-pending", "…"),
    ("printer-no-printer.json", None, "s-none", "No printer"),
    (None, ("sending", {"percent": None}), "s-sending", "Sending"),
    (None, ("starting", {"percent": None}), "s-printing", "Printing"),
    (None, ("preparing", {"percent": 0}), "s-printing", "Preparing"),
    # a front server of before `preparing`
    (None, ("heating", {"percent": 0}), "s-printing", "Preparing"),
    (None, ("unreachable", {}), "s-offline", "Not connected"),
    (None, ("not_understood", {}), "s-unknown", "?"),
]


def test_each_state_gives_its_icon(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    for name, built, cls, text in STATES:
        at = name or built[0]
        show(w, example(name) if name else in_state(built[0], **built[1]))
        got = icon(w)
        assert got["cls"] == f"pstat {cls}", at
        assert got["text"] == text, at
        assert got["title"] is None, f"the icon has no tooltip: {at}"
        assert got["label"], at
        w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        assert no_sideways_scroll(w.page) == [], at
        w.page.keyboard.press("Escape")
        w.page.wait_for_selector("#pstat-pop", state="hidden")
        assert w.problems == [], at


def test_the_icon_sits_at_the_right_of_the_header_with_the_mockups_look(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    box = w.page.locator("#pstat").bounding_box()
    row = w.page.locator("#wiz-header .brand-row").bounding_box()
    assert abs((box["x"] + box["width"]) - (row["x"] + row["width"])) < 1
    dot = w.page.evaluate("getComputedStyle(document.querySelector('#pstat .pdot')).backgroundColor")
    assert dot == "rgb(26, 127, 55)"            # the mockup's --ok green for Free
    assert icon(w)["label"] == "Shop H2S is free"


DETAILS = [
    ("printer-free.json", ["Shop H2S", "Nothing is printing."]),
    ("printer-printing-yours.json", ["Sent by", "Alex Chen (you)", "Done", "38%", "Time left", "33 min", "Expected finish"]),
    ("printer-busy-at-the-printer.json", ["Started at the printer, not from PenguinSlicer.", "12%"]),
    # the printer's own sentence for the fault with its code, then what to do at the printer;
    # a wait is never joined to a stage's name, and no figure is shown before it is this print's
    ("printer-waiting-for-person.json", ["Sam Rivera",
                                         'The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061)',
                                         "To stop the print instead, press Stop print."]),
    ("printer-gone-quiet.json", ["Alex Chen (you)", "61%", "No news since"]),
    ("printer-offline-at-least.json", ["The printer connector is offline. PenguinSlicer has not heard from it for at least 3 minutes.",
                                       "What to do", "Check that this computer is on, awake and connected to the internet."]),
    ("printer-failed.json", ["Nothing is printing."]),
    ("printer-not-followed.json", ["The printer connector is offline. PenguinSlicer last heard from it at"]),
    ("printer-paired.json", ["Pairing is not finished. The printer connector has not connected yet. Check that it is still running."]),
    ("printer-no-printer.json", ["No printer", "PenguinSlicer needs to be paired with a printer.", "How to pair a printer"]),
]


def test_the_details_of_each_example(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    for name, says in DETAILS:
        show(w, example(name))
        w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        text = details_text(w)
        for part in says:
            assert part in text, (name, part, text)
        assert "student" not in text.lower() and "mentor" not in text.lower() and "team" not in text.lower(), name
        w.page.keyboard.press("Escape")
        w.page.wait_for_selector("#pstat-pop", state="hidden")


UNREACHABLE = EXAMPLES / "wizard-front"


def unreachable(name):
    return json.loads((UNREACHABLE / name).read_text(encoding="utf-8"))


def test_not_connected_fits_at_320_px_beside_the_badge(page, printer_server):
    """Whether the longer word fits the header is a matter of laid-out widths, which only a browser
    gives. Here the icon is measured beside the brand, whose row it shares; the word beside the
    badge is `test_the_badge_at_320_px_beside_each_word`'s."""
    w = open_with(page, printer_server, unreachable("printer-unreachable-no-answer.json"), width=320)
    assert icon(w)["text"] == "Not connected"
    fit = w.page.evaluate("""() => {
        const b = document.getElementById('pstat'), t = b.querySelector('.ptext');
        const brand = document.querySelector('#wiz-header .brand').getBoundingClientRect();
        const row = document.querySelector('#wiz-header .brand-row').getBoundingClientRect();
        const box = b.getBoundingClientRect();
        return {cut: t.scrollWidth > t.clientWidth || b.scrollWidth > b.clientWidth,
                inside: box.left >= row.left - 0.5 && box.right <= row.right + 0.5,
                clear: box.left >= brand.right, oneLine: box.height <= 24};
    }""")
    assert fit == {"cut": False, "inside": True, "clear": True, "oneLine": True}
    assert no_sideways_scroll(w.page) == []


LAST_ENDING = example("printer-free-news-failed.json")["printer"]["last_ending"]


def with_news(body):
    """`body` with the last ending of the copy of the contract's example "news, failed" (ten minutes
    old on the page's clock, so news) and no printer notice."""
    body = copy.deepcopy(body)
    body["printer"]["last_ending"] = copy.deepcopy(LAST_ENDING)
    body["printer"]["printer_notice"] = None
    return body


BADGE_WORDS = [
    ("printer-free.json", None, "Free", "b-failed"),
    ("printer-unreachable-no-answer.json", None, "Not connected", "b-failed"),
    ("printer-offline-at-least.json", None, "Not connected", "b-failed"),
    # a print going, or no answer the badge can sit beside: no badge
    ("printer-printing-yours.json", None, "Printing 38%", None),
    ("printer-waiting-for-person.json", None, "Waiting", None),
    (None, ("sending", {"percent": None, "sent_percent": 40}), "Sending 40%", None),
    (None, ("preparing", {"percent": 0}), "Preparing", None),
    ("printer-no-printer.json", None, "No printer", None),
]


def test_the_badge_at_320_px_beside_each_word(page, printer_server):
    """Whether the badge and the icon's word fit the header together is a matter of laid-out
    widths, which only a browser gives: at 320 px the icon keeps one line, stays clear of the
    brand and inside its row, and the badge sits on the glyph, left of the dot and the word."""
    w = open_with(page, printer_server, example("printer-free.json"), width=320)
    for name, built, word, badge in BADGE_WORDS:
        at = name or built[0]
        body = example(name) if name else in_state(built[0], **built[1])
        if body["printer"]["state"] != "no_printer":
            body = with_news(body)
        show(w, body)
        assert icon(w)["text"] == word, at
        fit = w.page.evaluate("""() => {
            const b = document.getElementById('pstat'), t = b.querySelector('.ptext');
            const badge = b.querySelector('.pbadge'), dot = b.querySelector('.pdot'), glyph = b.querySelector('svg');
            const brand = document.querySelector('#wiz-header .brand').getBoundingClientRect();
            const row = document.querySelector('#wiz-header .brand-row').getBoundingClientRect();
            const box = b.getBoundingClientRect(), on = badge.getBoundingClientRect(), g = glyph.getBoundingClientRect();
            return {cut: t.scrollWidth > t.clientWidth || b.scrollWidth > b.clientWidth,
                    inside: box.left >= row.left - 0.5 && box.right <= row.right + 0.5,
                    clear: box.left >= brand.right, oneLine: box.height <= 24,
                    badge: badge.hidden ? null : badge.className.replace('pbadge ', ''),
                    onGlyph: badge.hidden || (on.left >= g.left && on.left < g.right && on.right <= dot.getBoundingClientRect().left + 0.5
                                              && on.top >= box.top - 0.5)};
        }""")
        assert fit == {"cut": False, "inside": True, "clear": True, "oneLine": True, "badge": badge, "onGlyph": True}, at
        assert no_sideways_scroll(w.page) == [], at
        if badge:
            assert icon(w)["label"].endswith("Alex Chen's print failed at 3:12 pm.") or "Alex Chen's print failed" in icon(w)["label"], at


def test_the_badge_goes_once_seen(page, printer_server):
    """That opening the details on a real click takes the badge away on the drawn icon, and that the
    seen ending is kept in the browser's real storage across a reload, only a browser shows; the
    rules themselves are tests/printer-news.test.js's."""
    # The ending arrives at the page's next ask after the opening, not during it: Wizard pauses the
    # page's clock ten minutes on once the page has opened, and a last_ending_badge_shown report
    # still in flight then met its attempt's time limit, so the page took it as refused and, as it
    # must, sent no ending line again, last_ending_seen among them (seen under a load of 10: 1 run
    # in 10; the review of the whole build met it once in 17 runs). The badge is drawn, and its
    # report sent, on the paused clock.
    w = open_with(page, printer_server, example("printer-free.json"), width=320)
    printer_server.set_printer(with_news(example("printer-free.json")))
    w.move(10_000)
    visible = "() => !document.querySelector('#pstat .pbadge').hidden"
    w.until("return !document.querySelector('#pstat .pbadge').hidden;")
    assert w.page.evaluate(visible) is True
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    assert "failed at" in details_text(w)
    w.until("return document.querySelector('#pstat .pbadge').hidden;")
    # the page tells the redraw that hides the badge before its last_ending_seen report reaches the
    # server (seen-endings.js, acted: the line waits on the reports' limit, then is sent), so the
    # report is waited for as it arrives; read at once, it failed once in 17 runs of the review
    reported = lambda method, path, body: (method == "POST" and path == "/api/reports/failure"
                                           and json.loads(body)["what"] == "last_ending_seen")
    bodies = printer_server.until_body(reported)
    lines = [json.loads(body) for method, path, body in bodies if method == "POST" and path == "/api/reports/failure"]
    assert [line["what"] for line in lines if line["what"].startswith("last_ending")] == ["last_ending_badge_shown", "last_ending_seen"]
    # the report leaves before the ending is written to the browser's storage: a reload in between
    # loses it, so the record is waited for (each look is a read of the storage, no time)
    w.run("while (!(await wizard.storage.seenEndings())?.entries.some((e) => e.seen_ms !== null)) { /* read again */ }")
    # a reload of the page: the browser's storage keeps the ending seen; the badge, drawn before the
    # record is read, goes once it is
    w.page.reload()
    w.wait_opened()
    w.until("return document.getElementById('pstat').classList.contains('s-idle');")
    w.until("return document.querySelector('#pstat .pbadge').hidden;")
    assert w.page.evaluate(visible) is False


def test_a_case_is_drawn_at_320_px_with_the_mockups_list_grey_block_and_small_form(page, printer_server):
    """The numbered list, the grey block and the fields' layout inside a 320 px panel, and the
    access code's field open from the start, are drawn things that only a browser shows; the words
    are tested on Node (tests/printer-cases.test.js)."""
    w = open_with(page, printer_server, unreachable("printer-unreachable-no-answer.json"), width=320)
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    pop = w.page.locator("#pstat-pop")
    assert pop.locator(".pp-sub").inner_text() == "Serial number ending in 4F2A · IP address 192.168.1.40"
    assert pop.locator("ol.pp-steps > li").count() == 4
    trouble = pop.locator(".pp-trouble")
    assert trouble.is_visible()
    assert trouble.inner_text().startswith("Troubleshooting details")
    grey = w.page.evaluate("getComputedStyle(document.querySelector('#pstat-pop .pp-trouble')).backgroundColor")
    assert grey not in ("rgba(0, 0, 0, 0)", "transparent")
    # the two fields closed, each opened by its link; the fields come before the grey block
    toggles = pop.locator(".pp-change-toggle")
    assert toggles.all_inner_texts() == ["Change the access code", "Change the IP address"]
    assert pop.locator(".pp-change-form:visible").count() == 0
    order = w.page.evaluate("""() => { const c = document.querySelector('#pstat-pop .pp-change'), t = document.querySelector('#pstat-pop .pp-trouble');
        return Boolean(c.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING); }""")
    assert order is True
    toggles.nth(1).click()
    form = pop.locator(".pp-field-address .pp-change-form")
    assert form.is_visible()
    assert form.locator("label").inner_text() == "New IP address"
    assert form.locator(".pp-change-where").inner_text() == "The IP address is on the printer's screen under Settings, then LAN Only."
    assert form.locator("button[type=submit]").is_disabled()
    form.locator("input").fill("192.168.1.57")
    assert form.locator("button[type=submit]").is_enabled()
    box = pop.bounding_box()
    panel = w.page.locator("#wizard").bounding_box()
    assert box["x"] >= panel["x"] - 0.5 and box["x"] + box["width"] <= panel["x"] + panel["width"] + 0.5
    assert no_sideways_scroll(w.page) == []
    w.page.keyboard.press("Escape")
    # the printer rejected the access code: its field open from the start
    printer_server.set_printer(unreachable("printer-unreachable-access-code-rejected.json"))
    w.move(10_000)
    w.until("return wizard.store.get().printerStatus.printer.outage.case === 'access_code_rejected';")
    w.page.click("#pstat")
    assert pop.locator(".pp-field-access_code .pp-change-form").is_visible()
    assert pop.locator(".pp-field-address .pp-change-form").is_hidden()


def test_the_details_of_an_old_connector_carry_its_line_and_link(page, printer_server):
    body = example("printer-free.json")
    body["printer"]["connector"] = {"version": "1.0.3", "outdated": True}
    w = open_with(page, printer_server, body)
    w.page.click("#pstat")
    link = w.page.locator("#pstat-pop a", has_text="How to update it")
    assert "is out of date." in details_text(w)
    # a relative address of the documentation (src/docs-links.js)
    assert link.get_attribute("href") == "/docs/run-the-printer-connector#bringing-the-printer-connector-up-to-date"
    assert link.get_attribute("target") == "_blank"


def test_the_details_open_at_150_ms_of_rest_and_close_300_ms_after_leaving(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.hover("#pstat")
    w.page.clock.run_for(149)
    assert w.page.locator("#pstat-pop").is_hidden()
    w.page.clock.run_for(1)
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    assert icon(w)["expanded"] == "true"
    # over the details it stays open
    w.page.hover("#pstat-pop .pp-title")
    w.page.clock.run_for(1000)
    assert w.page.locator("#pstat-pop").is_visible()
    w.page.mouse.move(2, 700)
    w.page.clock.run_for(299)
    assert w.page.locator("#pstat-pop").is_visible()
    w.page.clock.run_for(1)
    w.page.wait_for_selector("#pstat-pop", state="hidden")
    assert icon(w)["expanded"] == "false"


def test_a_pointer_passing_over_opens_nothing(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.hover("#pstat")
    w.page.clock.run_for(100)
    w.page.mouse.move(2, 700)
    w.page.clock.run_for(1000)
    assert w.page.locator("#pstat-pop").is_hidden()


def test_a_click_pins_them_until_a_click_elsewhere_escape_the_cross_or_a_second_click(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    pop = w.page.locator("#pstat-pop")
    for close in ("elsewhere", "escape", "cross", "again"):
        w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        w.page.mouse.move(2, 700)
        w.page.clock.run_for(1000)
        assert pop.is_visible(), f"pinned, before {close}"
        if close == "elsewhere":
            w.page.mouse.click(2, 700)
        elif close == "escape":
            w.page.keyboard.press("Escape")
        elif close == "cross":
            w.page.click("#pstat-pop .pp-close")
        else:
            w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop", state="hidden")


def test_a_touch_pointer_resting_on_the_icon_never_opens_the_details(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.evaluate("""() => { const b = document.getElementById('pstat');
        b.dispatchEvent(new PointerEvent('pointerenter', {pointerType: 'touch'})); }""")
    w.page.clock.run_for(1000)
    assert w.page.locator("#pstat-pop").is_hidden()
    # the same rest by a mouse opens them, so that the test above proves the touch is told apart
    w.page.evaluate("""() => { const b = document.getElementById('pstat');
        b.dispatchEvent(new PointerEvent('pointerenter', {pointerType: 'mouse'})); }""")
    w.page.clock.run_for(150)
    w.page.wait_for_selector("#pstat-pop:not([hidden])")


def test_escape_meant_for_another_box_leaves_the_details_open(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    # a dialog of its own with the focus in it: its Escape is its own
    w.page.evaluate("""() => { const d = document.createElement('div'); d.setAttribute('role', 'dialog'); d.id = 'other-box';
        const b = document.createElement('button'); b.id = 'other-button'; b.textContent = 'x'; d.append(b);
        document.getElementById('wizard').append(d); b.focus(); }""")
    w.page.keyboard.press("Escape")
    assert w.page.locator("#pstat-pop").is_visible()
    # a box that takes Escape for itself, as a confirmation does, opened after the details
    w.page.evaluate("""() => { document.getElementById('other-box').remove();
        document.addEventListener('keydown', (e) => { if (e.key === 'Escape') e.stopPropagation(); }, {capture: true, once: true});
        document.getElementById('pstat').focus(); }""")
    w.page.keyboard.press("Escape")
    assert w.page.locator("#pstat-pop").is_visible()
    # Escape anywhere else closes them
    w.page.keyboard.press("Escape")
    w.page.wait_for_selector("#pstat-pop", state="hidden")


def test_a_click_on_details_the_pointer_opened_pins_them(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.hover("#pstat")
    w.page.clock.run_for(150)
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    w.page.click("#pstat-pop .pp-title")
    w.page.mouse.move(2, 700)
    w.page.clock.run_for(1000)
    assert w.page.locator("#pstat-pop").is_visible()


def test_enter_on_the_icon_is_a_click(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.focus("#pstat")
    w.page.keyboard.press("Enter")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")


def test_the_details_are_joined_to_the_icon_and_kept_inside_the_panel(page, printer_server):
    for width in (320, 480, 680):
        w = open_with(page, printer_server, example("printer-waiting-for-person.json"), width)
        w.page.click("#pstat")
        w.page.wait_for_selector("#pstat-pop:not([hidden])")
        pop = w.page.locator("#pstat-pop").bounding_box()
        button = w.page.locator("#pstat").bounding_box()
        panel = w.page.locator("#wizard").bounding_box()
        assert abs((pop["x"] + pop["width"]) - (button["x"] + button["width"])) < 1, width
        assert abs(pop["y"] - (button["y"] + button["height"] - 1)) < 1.5, width
        assert pop["x"] >= panel["x"] + 8 - 0.5, width
        assert pop["width"] <= 340.5, width
        assert no_sideways_scroll(w.page) == [], width


def test_opening_the_details_closes_the_change_details(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"), 480)
    w.set({"step": "settings", "plate": {"parts": 1, "instances": 1, "filament": "PETG", "filamentFull": "PETG", "profile": "Structural",
           "changes": [{"section": "Others", "label": "Bed adhesion", "value": "Off", "profile": "Auto"}]}})
    w.page.click("#chg-chip")
    w.page.wait_for_selector("#chg-pop:not([hidden])")
    w.page.hover("#pstat")
    w.page.clock.run_for(150)
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    assert w.page.locator("#chg-pop").is_hidden()


def test_the_status_is_asked_every_10_seconds_and_the_icon_and_open_details_follow(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.page.click("#pstat")
    asked = sum(1 for p in printer_server.requests if p.split("?")[0] == "/api/printer")
    printer_server.set_printer(example("printer-printing-yours.json"))
    w.page.clock.run_for(9_000)
    assert icon(w)["text"] == "Free"
    w.page.clock.run_for(1_000)
    w.until("return document.querySelector('#pstat .ptext').textContent === 'Printing 38%';")
    assert "Alex Chen (you)" in details_text(w)
    assert sum(1 for p in printer_server.requests if p.split("?")[0] == "/api/printer") == asked + 1
    headers = [h for m, p, h in printer_server.request_headers if p.split("?")[0] == "/api/printer"]
    assert all(h.get("x-penguinslicer-group") for h in headers)


def test_after_a_pairing_the_status_is_asked_every_second_until_the_connector_is_heard(page, printer_server):
    w = open_with(page, printer_server, example("printer-no-printer.json"))
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    w.page.fill("#pp-code", "b6mq dn77")
    w.page.press("#pp-code", "Enter")
    w.until("return document.querySelector('#notices .n-what') !== null;")
    assert icon(w)["text"] == "…"
    w.answered()                    # the ask at once after the pairing: its answer sets the next one's second
    printer_server.set_printer(example("printer-free.json"))
    w.page.clock.run_for(1_000)
    w.until("return document.querySelector('#pstat .ptext').textContent === 'Free';")
    # heard from: back to every 10 seconds
    asked = sum(1 for p in printer_server.requests if p.split("?")[0] == "/api/printer")
    printer_server.set_printer(example("printer-printing-yours.json"))
    w.page.clock.run_for(9_000)
    assert icon(w)["text"] == "Free"
    w.page.clock.run_for(1_000)
    w.until("return document.querySelector('#pstat .ptext').textContent === 'Printing 38%';")
    assert sum(1 for p in printer_server.requests if p.split("?")[0] == "/api/printer") == asked + 1


def test_in_advanced_settings_the_icon_moves_into_its_name_line_and_back(page, printer_server):
    w = open_with(page, printer_server, example("printer-free.json"))
    w.set({"step": "settings", "advanced": True})
    w.until("return document.querySelector('#adv-brand #pstat') !== null;")
    assert w.page.locator("#adv-brand #pstat-pop").count() == 1
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")
    assert no_sideways_scroll(w.page) == []
    w.set({"advanced": False})
    w.until("return document.querySelector('#wiz-header .brand-row #pstat') !== null;")
    assert w.page.locator("#wiz-header > #pstat-pop").count() == 1
    assert w.page.locator("#pstat-pop").is_hidden()


def test_a_hostile_name_and_sender_are_shown_as_text(page, printer_server):
    body = copy.deepcopy(example("printer-printing-yours.json"))
    body["printer"]["name"] = "<img src=x onerror=\"window.__hit=1\">"
    body["printer"]["current"]["sender"]["name"] = "<b>bold</b>"
    w = open_with(page, printer_server, body)
    w.page.click("#pstat")
    assert w.page.locator("#pstat-pop .pp-title").inner_text() == "<img src=x onerror=\"window.__hit=1\">"
    assert "<b>bold</b> (you)" in details_text(w)
    assert w.page.evaluate("window.__hit") is None
    assert w.page.locator("#pstat-pop img, #pstat-pop b").count() == 0


def test_against_a_front_server_of_phase_2_the_icon_is_hidden_and_not_asked_again(wizard, front_server):
    w = wizard(320)
    w.until("return wizard.store.get().printerStatus !== null;")
    assert icon(w)["hidden"] is True
    asked = sum(1 for p in front_server.requests if p.split("?")[0] == "/api/printer")
    w.move(60_000)
    assert sum(1 for p in front_server.requests if p.split("?")[0] == "/api/printer") == asked == 1
