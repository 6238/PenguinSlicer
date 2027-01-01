"""The Printers section in Chromium, inside the configuration area (several printers' details, "The
Printers section"): what only the real frame and a browser show of it. The rows open each screen;
a printer's screen asks its printer connector for the three values and shows them whole, with one
foot (Save, Revert, Remove this printer at the right) and the area's back button; the tasks' one
button is the foot's; no screen scrolls sideways at 320 or 640 px. Every sentence and rule is tested
on Node (tests/printers-*.test.js, tests/printer-screen-values.test.js); this file shows the section
and the frame (unit 2W1's area) agree. The printers list is put in the page's state as the printers
list would put it, since unit 2W4 fills that list."""
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer, example
from tests_browser.test_panel import no_sideways_scroll

LIST = example("wizard-front/printers.json")
VALUES = example("wizard-front/printer-values.json")


@pytest.fixture
def printer_server():
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


def opened(page, server, width):
    """The wizard at `width` with the printers list in its state and the area open on Printers."""
    w = Wizard(page, server, width, 720)
    w.run("wizard.store.set({printers: {...arg, answeredAt: Date.now()}});", LIST)
    w.open_configuration(".cfg-conn")
    return w


def row(w, name):
    return w.page.locator("#cfg-body .cfg-row", has_text=name).first


@pytest.mark.parametrize("width", [320, 640])
def test_the_rows_and_a_printers_screen_with_its_three_values(page, printer_server, width):
    w = opened(page, printer_server, width)
    body = w.page.locator("#cfg-body").inner_text()
    for expected in ["Alex's house", "Printer connectors", "Bambu Lab H2S · Free · 2 nozzles", "On Shop", "Add a printer to Shop", "Add a printer connector"]:
        assert expected in body
    # below 480 px the band already says Printers above the list: the heading is a screen reader's alone
    heading = w.page.get_by_role("heading", name="Printers", exact=True).bounding_box()
    assert (heading["width"] > 1) == (width >= 480)
    assert '"' not in body
    assert no_sideways_scroll(w.page) == []
    row(w, "Shop H2S").click()
    w.page.wait_for_selector(f"#cfg-body .cfg-whole:text('{VALUES['serial']}')")
    text = w.page.locator("#config").inner_text()
    for expected in [VALUES["address"], VALUES["access_code"], "Printer on Shop · Bambu Lab H2S · Free", "Nozzles for this printer", "On Shop H2S now", "Remove this printer"]:
        assert expected in text
    assert "Serial number ending" not in text
    assert w.page.locator("#cfg-save").is_disabled()
    assert no_sideways_scroll(w.page) == []
    # the name typed: Save turns on; the back button names Printers
    w.page.locator("#cfg-body input.cfg-in").first.fill("Lab H2S")
    w.until("return !document.querySelector('#cfg-save').disabled;")
    w.page.click("#cfg-save")
    w.page.wait_for_selector("#config [role=status]:has-text('Renamed the printer Shop H2S')")
    patches = [json.loads(b) for (m, p, b) in printer_server.bodies if m == "PATCH"]
    assert [p["name"] for p in patches] == ["Lab H2S"]
    # the values were asked once, and appear on no other screen
    assert sum(1 for (m, p, _) in printer_server.bodies if p.endswith("/values")) <= 1
    back = "#cfg-head .cfg-back" if width >= 480 else "#cfg-line .cfg-back"
    w.page.click(back)
    w.page.wait_for_selector("#cfg-body .cfg-conn")
    assert VALUES["serial"] not in w.page.locator("#wizard").inner_text()


def test_a_task_has_the_foots_one_button(page, printer_server):
    w = opened(page, printer_server, 640)
    w.page.locator("#cfg-body .cfg-add", has_text="Add a printer connector").click()
    w.page.wait_for_selector("#cfg-task-button")
    assert w.page.locator("#cfg-task-button").inner_text() == "Pair"
    assert w.page.locator("#cfg-task-button").is_disabled()
    inputs = w.page.locator("#cfg-body input")
    inputs.nth(0).fill("7K2 9QX")
    inputs.nth(1).fill("Garage")
    w.until("return !document.querySelector('#cfg-task-button').disabled;")
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#config :text('The printer connector Garage is paired. Add its printers next.')")
    assert no_sideways_scroll(w.page) == []
