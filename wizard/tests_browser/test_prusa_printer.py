"""A Prusa in Chromium, from Add a printer to a print stopped from the page (the design of Prusa
printers): what only the drawn page shows, that the kind chosen draws its own fields, that a printer
connector that comes back able brings them with nothing pressed, and that one plate goes from the
Settings step to a Prusa and to a downloaded G-code file. Each sentence and rule is tested on Node
(tests/printer-prusa.test.js). The fake front server's list is the contract's example, changed in
place as the printer goes on."""
import copy
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import EXAMPLES, FakeFrontServer, example
from tests_browser.test_config_printers import row
from tests_browser.test_panel import no_sideways_scroll, sideways_scroll_at
from tests_browser.test_print_card import ID, card, printing_status, report, stop_prints, waiting
from tests_browser.test_preview_step import open_preview
from tests_browser.test_result_send import FILE, SUMMARY, sliced_stream
from tests_browser.test_settings_prusa import a_prusa_too

LOOK = "Look at the printer's screen."


def prusa_example(name):
    """An example of a Prusa printer: from the folder of shapes not yet built while it is there,
    then from its as-built place (the Node fake's prusaExample)."""
    waiting_there = f"to-be-built/{name}"
    return example(waiting_there if (EXAMPLES / waiting_there).exists() else name)


@pytest.fixture
def server():
    with FakeFrontServer(DIST, printer=True) as s:
        s.printers = {**prusa_example("wizard-front/printers-prusa.json"), "additions": []}
        # every ask of the list is answered with the list as it stands then
        s.script("GET", "/api/printers", *[(200, s.printers)] * 2000)
        yield s


def adds(server, name, **fields):
    connectors = copy.deepcopy(server.printers["connectors"])
    next(c for c in connectors if c["name"] == name).update(fields)
    server.printers["connectors"] = connectors


def labels(w):
    return w.page.locator("#cfg-body label").all_inner_texts()


def test_a_prusa_is_added_once_its_printer_connector_can(page, server):
    adds(server, "Shop", adds={"prusa": "restart"})
    w = Wizard(page, server, 640, 720)
    w.open_configuration(".cfg-conn")
    page.locator("#cfg-body .cfg-add", has_text="Add a printer to Shop").click()
    page.select_option("#cfg-body select", label="Prusa MK3S+")
    # the four texts, each as the list brings it, none with a field
    for word, system, text, link in [
        ("restart", "Windows", "Restart it on its computer: it then brings itself up to date.", "How to restart the printer connector"),
        ("not_out", "macOS", "The printer connector for a Mac that can add one is not out yet", None),
        ("other_program", "Windows", "Download the printer connector again and run it in place of this one.", "How to run it"),
        ("not_known", None, "If this line is still here after that, the printer connector that can add one is not out yet", None),
    ]:
        adds(server, "Shop", adds={"prusa": word}, connector_os=system)
        w.move_until("return document.querySelector('#cfg-body .cfg-lacks')?.textContent.includes(arg);".replace("arg", json.dumps(text)), 1000)
        assert labels(w) == ["Kind of printer"], word
        assert page.locator("#cfg-body .cfg-lacks a").all_inner_texts() == ([link] if link else []), word
        assert sideways_scroll_at(w, [320, 640]) == {}, word
    # it comes back able: its fields are there with nothing pressed
    adds(server, "Shop", adds={"prusa": "yes"}, connector_os="Windows")
    w.move_until("return document.querySelectorAll('#cfg-body input').length === 4;", 1000)
    assert labels(w) == ["Kind of printer", "Name", "IP address", "Username", "Password"]
    asked = prusa_example("wizard-front/printer-add-request-prusa.json")
    for i, text in enumerate(["Third MK3S+", *asked["values"].values()]):
        page.locator("#cfg-body input").nth(i).fill(text)
    assert sideways_scroll_at(w, [320, 640]) == {}
    page.click("#cfg-task-button")
    [sent] = [json.loads(b) for (m, p, b) in server.until_body(lambda m, p, b: (m, p) == ("POST", "/api/printer/printers"))
              if (m, p) == ("POST", "/api/printer/printers")]
    assert {k: sent[k] for k in ("kind", "name", "connector", "values")} == {
        "kind": "prusa", "name": "Third MK3S+", "connector": asked["connector"], "values": asked["values"]}
    accepted = example("wizard-front/printer-add-accepted.json")
    server.printers["printers"] = [*server.printers["printers"], {
        **server.printers["printers"][0], "id": accepted["printer"], "name": "Third MK3S+", "serial_end": "9A1C"}]
    w.move_until("return document.querySelector('#config').textContent.includes('Third MK3S+ is added.');", 1000)
    # its screen shows the three values
    server.script("GET", f"/api/printer/printers/{accepted['printer']}/values", (200, prusa_example("wizard-front/printer-values-prusa.json")))
    row(w, "Third MK3S+").click()
    w.until("return document.querySelectorAll('#cfg-body .cfg-sec-val').length === 3 "
            "&& [...document.querySelectorAll('#cfg-body .cfg-sec-val')].every((n) => n.textContent);")
    assert page.locator("#cfg-body .cfg-sec-val").all_inner_texts() == list(asked["values"].values())
    assert no_sideways_scroll(page) == []
    assert w.problems == []


def test_a_plate_is_sent_to_a_prusa_followed_stopped_and_downloaded(page, server, monkeypatch):
    a_prusa_too(monkeypatch)
    summary = {**example("wizard-front/slice-summary.json")["sliced_file"]["summary"], **{
        k: v for k, v in prusa_example("sliced-file-prusa.json").items() if k in ("printer_file", "printer_model", "nozzle_flow", "material")}}
    sliced_stream(server, summary=summary)
    server.script("GET", SUMMARY, *[(200, {"sliced_file": {**example("wizard-front/slice-summary.json")["sliced_file"], "summary": summary}})] * 9)
    prusa = server.printers["printers"][0]
    server.set_printer({"printer": prusa})
    w = open_preview(page, server, width=640)
    w.until("return wizard.slicing.model().kind === 'done';")
    page.click("#btn-next")
    w.until("return document.getElementById('btn-do').textContent === 'Send to Bench MK3S+' && !document.getElementById('btn-do').disabled;")
    before = page.locator("#wizard").inner_text()
    assert "Show the camera" not in before and "External spool" not in before
    page.click("#btn-do")
    w.until("return document.querySelector('#send-live .print-card') !== null;")
    [sent] = [json.loads(b) for (m, p, b) in server.bodies if (m, p) == ("POST", "/api/printer/deliveries")]
    assert sent["printer"] == prusa["id"] and "print_from" not in sent

    def goes(state, delivery, **current):
        """The printer in `state` with the user's print, and its delivery job's report."""
        now = {**prusa, "state": state, "current": {**printing_status(state)["printer"]["current"], "layer": None, "total_layers": None, **current}}
        server.printers["printers"] = [now]
        server.set_printer({"printer": now})
        server.feed_delivery(ID, delivery)

    goes("printing", report(57, layer=None, total_layers=None, printer_stage=None, printer_stage_label=None))
    w.until("return document.querySelector('#send-live .pc-pct')?.textContent === '38%';")
    assert card(w).locator(".pc-state").inner_text() == "Printing"
    assert "layer" not in card(w).inner_text()
    goes("waiting_for_person", waiting(60, printer_fault=None, at_the_printer=LOOK, printer_stages_seen=[]),
         percent=None, remaining_min=None, printer_fault=None, at_the_printer=LOOK)
    w.until("return document.querySelector('#send-live .print-card.waiting') !== null;")
    assert card(w).locator(".pc-state").inner_text() == "Waiting for a person"
    assert LOOK in card(w).locator(".msg.warn").inner_text()
    assert sideways_scroll_at(w, [320, 640]) == {}
    w.move_until("return document.querySelector('#send-live .pc-halt') !== null && !document.querySelector('#send-live .pc-halt').disabled;", 1000)
    card(w).locator(".pc-halt").click()
    page.locator(".confirm-pop").get_by_role("button", name="Stop print").click()
    server.until_asked("/api/printer/print-stop", 1)
    assert stop_prints(server) == [{"print": ID}]
    w.until("return document.querySelector('#send-live .pc-halt')?.textContent === 'Stopping…';")

    # the front server's answer for a Prusa, its name without .3mf; the layer preview has the archive already
    server.until_asked(FILE, 1)
    server.script("GET", FILE, (200, b"; G-code\n", {"Content-Disposition": 'attachment; filename="Bracket_plus1-20261009-1432.gcode"'}))
    page.click("#btn-do-caret")
    page.locator("#do-menu [role=menuitem]", has_text="Download").click()
    with page.expect_download() as caught:
        page.click("#btn-do")
    assert caught.value.suggested_filename == "Bracket_plus1-20261009-1432.gcode"
    assert f"{FILE}?as=printer&group=" in caught.value.url
    assert w.problems == []
