"""The page's entry module (src/main.js) joins stage 2's modules to the request module, the page's
reports, the storage, the layout and the configuration area, as the wizard units asked (the build
records of 2W2, 2W3 and 2W4). Each module's behaviour is tested on Node with fakes in place of
these; what only the built page shows is that main.js hands each one over: the Settings step's
check of the profile through POST /api/profiles/check and its page line printer_type_none; on
the Send step the check of another printer type with the plate's changes, the fit of the
instances as laid out on the other plate, the page line printer_chosen and the user's last
printer kept after a send; and "How to pair a printer" opening Add a printer connector, whose
pairing asks the printers list again. Time is the page's fake clock; each wait is on an event."""
import json
import time

import pytest

from tests_browser import fake_front_server
from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer, built_in_default_answer, example, printers_example
from tests_browser.test_parts_step import choose
from tests_browser.test_preview_step import PARTS
from tests_browser.test_result_send import sliced_stream

HF6 = {"diameter_mm": 0.6, "flow": "high_flow"}
X1C = {"printer": "Bambu Lab X1 Carbon 0.6 nozzle", "nozzle_flow": "high_flow"}
HANG_GUARD_S = 60   # a hang guard: each request is an event, never waited out


def lines(server, what):
    return [b for b in (json.loads(body) for (m, p, body) in list(server.bodies) if m == "POST" and p == "/api/reports/failure")
            if b["what"] == what]


def posted(server, path):
    return [json.loads(body) for (m, p, body) in list(server.bodies) if m == "POST" and p.split("?")[0] == path]


def until_sent(w, read):
    """Waits, a round trip to the page at a time, until `read()` gives something."""
    guard = time.monotonic() + HANG_GUARD_S
    while not (found := read()):
        if time.monotonic() > guard:
            raise AssertionError("the request never came")
        w.page.wait_for_timeout(0)
    return found


@pytest.fixture
def server():
    with FakeFrontServer(DIST, printer=True) as s:
        yield s


def test_the_settings_step_asks_the_check_and_writes_printer_type_none(page, server):
    a1 = {"id": "p3d8b0f6a21e7c94d", "name": "Garage A1", "state": "free", "current": None, "model": "Bambu Lab A1",
          "model_standing": "seen", "nozzle": HF6, "nozzles": [HF6]}
    refusal = {"problems": [{**example("slice-http/profiles-check.json")["problems"][1],
                             "printer": "Bambu Lab H2S 0.6 nozzle", "nozzle_flow": "high_flow"}]}
    server.script("POST", "/api/profiles/check", *[(200, refusal)] * 50)
    w = Wizard(page, server, 640)
    shop = next(p for p in printers_example("printers.json")["printers"] if p["name"] == "Shop H2S")
    w.set({"printers": {"printers": [shop, a1], "connectors": [], "additions": [], "removed": [], "answeredAt": 0}})
    w.set({"step": "settings"})
    w.until("return !document.querySelector('#p-settings-held').hidden;")
    assert "A Bambu Lab H2S takes at most 12000" in page.locator("#p-settings-held").text_content()
    assert page.locator("#btn-next").is_disabled()
    body = posted(server, "/api/profiles/check")[0]
    assert (body["printer"], body["nozzle_flow"]) == ("Bambu Lab H2S 0.6 nozzle", "high_flow")
    [line] = until_sent(w, lambda: lines(server, "printer_type_none"))
    assert {k: line[k] for k in ("printer", "model", "diameter_mm", "flow", "reason")} == {
        "printer": a1["id"], "model": "Bambu Lab A1", "diameter_mm": 0.6, "flow": "high_flow", "reason": "nozzle_not_in_catalog"}
    assert w.problems == []


def x1c_fits(monkeypatch):
    """The fake's table with an X1 Carbon of a 0.6 mm High Flow nozzle, the nozzle chosen (so that
    the change is to another printer type with the same nozzle, never the Send step's line of a
    nozzle it lacks), and its catalog entries with every filament fitting it."""
    entries, table = fake_front_server.catalog_entries_for, fake_front_server.settings_table_2

    def with_x1c(request):
        answer = entries(request)
        for f in answer["filaments"]:
            for p in f["profiles"]:
                p["fits"] = p["fits"] + [X1C]
        return answer

    def table_with_x1c():
        answer = table()
        answer["catalog"]["printers"].append({
            "name": X1C["printer"], "nozzle_flow": "high_flow", "model": "Bambu Lab X1 Carbon", "nozzle_diameter_mm": 0.6,
            "usable_area": [[0, 0], [256, 0], [256, 256], [0, 256]], "usable_height": 250, "offered": True})
        return answer
    monkeypatch.setattr(fake_front_server, "catalog_entries_for", with_x1c)
    monkeypatch.setattr(fake_front_server, "settings_table_2", table_with_x1c)


def test_the_send_step_checks_another_printer_type_with_the_changes_and_the_fit_and_writes_its_line(page, server, monkeypatch):
    x1c_fits(monkeypatch)
    answer = built_in_default_answer()
    answer["configuration"]["download_printers"] = [X1C]
    server.configuration_new = answer
    sliced_stream(server)
    w = Wizard(page, server, 640)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.run("wizard.settings.set('sparse_infill_density', '25%');")
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 1 && wizard.layout.model().status.ok;")
    # at the H2S plate's right, inside it, and past the X1 Carbon's once moved by the two centres
    w.run("await wizard.layout.idle(); const [i] = wizard.layout.model().instances; wizard.layout.place([{ id: i.id, x: 300, y: 160 }]); await wizard.layout.endDrag(); await wizard.layout.idle();")
    w.until("return wizard.layout.model().status.ok && wizard.layout.model().instances[0].x === 300;")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send' && document.querySelector('#send-printer-choice') !== null;")
    page.click("#send-printer-choice")
    page.locator("#send-summary .pick-item", has_text="Bambu Lab X1 Carbon").click()
    w.until("return document.querySelector('section.step[data-step=send]').textContent.includes('do not fit on');")
    assert "1 of 1 instances do not fit on Bambu Lab X1 Carbon (256 × 256 mm) as they are laid out." in page.inner_text("section.step[data-step=send]")
    check = [b for b in posted(server, "/api/profiles/check") if b["printer"] == X1C["printer"]][-1]
    assert check["plate_overrides"] == {"sparse_infill_density": "25%"}
    [line] = until_sent(w, lambda: lines(server, "printer_chosen"))
    assert (line["where"], line["to"], line["outcome"]) == ("send", "download", "lay_out")
    assert w.problems == []


def test_an_accepted_send_keeps_the_users_last_printer(page, server):
    # the fake printer's model, which answers the send, holds a free printer
    server.set_printer(example("wizard-front/printer-free.json"))
    sliced_stream(server)
    w = Wizard(page, server, 640)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return document.querySelector('#btn-do') !== null && document.querySelector('#btn-do').textContent.startsWith('Send to ') && !document.querySelector('#btn-do').disabled;")
    page.click("#btn-do")
    sent = until_sent(w, lambda: posted(server, "/api/printer/deliveries"))
    kept = until_sent(w, lambda: w.run("return await wizard.storage.lastPrinter(wizard.store.get().group);"))
    assert kept == sent[-1]["printer"]


def test_how_to_pair_opens_add_a_printer_connector_whose_pairing_asks_the_list_again(page, server):
    server.script("GET", "/api/printers", *[(200, {"printers": [], "connectors": [], "additions": [], "removed": []})] * 400)
    w = Wizard(page, server, 640)
    w.until("return wizard.store.get().printers !== null;")
    page.click("#pstat")
    page.click("#pstat-pop .pp-how-to-pair")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-task-button")
    assert page.locator("#cfg-task-button").inner_text() == "Pair"
    asked = sum(1 for (m, p, _) in list(server.bodies) if m == "GET" and p.split("?")[0] == "/api/printers")
    inputs = page.locator("#cfg-body input")
    inputs.nth(0).fill("7K2 9QX")
    inputs.nth(1).fill("Garage")
    w.until("return !document.querySelector('#cfg-task-button').disabled;")
    page.click("#cfg-task-button")
    until_sent(w, lambda: posted(server, "/api/printer/connectors"))
    until_sent(w, lambda: sum(1 for (m, p, _) in list(server.bodies) if m == "GET" and p.split("?")[0] == "/api/printers") > asked)
    assert w.problems == []
