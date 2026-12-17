"""The printer-status icon and the Send step with several printers in Chromium (several printers'
details, "The printer choice at the Send step" and "The printer-status icon"): what only a browser
shows, the drawing of what the Node tests give (tests/sending-several.test.js,
tests/printer-icon-several.test.js): the icon's count of free printers, the printer details as a
list whose row opens one printer's details with its second line, the Send step's printer choice as
the wizard's menu of rows with the nozzle's lines under it, a pick that changes the printer Send
names and sends to, and the plate-clear line naming the printer connector. The fake front server
answers GET /api/printers with a list of two H2S printers on two printer connectors."""
import copy
import json
import time

import pytest

from tests_browser.conftest import DIST
from tests_browser.fake_front_server import FakeFrontServer, printers_example
from tests_browser.test_result_send import sliced_stream
from tests_browser.test_preview_step import open_preview

GARAGE = "p0c6f2a8e4d19b735"


def two_printers():
    """printers.json with its Shop H2S and a second H2S, Garage H2S, on the other printer connector."""
    body = printers_example("printers.json")
    shop = next(p for p in body["printers"] if p["name"] == "Shop H2S")
    garage = copy.deepcopy(shop)
    garage.update(id=GARAGE, name="Garage H2S", serial_end="7Q2X", last_print=None,
                  printer_connector={"id": body["connectors"][0]["id"], "name": body["connectors"][0]["name"]})
    body["printers"] = [garage, shop]
    return body


@pytest.fixture
def server():
    with FakeFrontServer(DIST, printer=True) as s:
        # every ask of the list answers the two printers (a hang guard of answers, never all used)
        s.script("GET", "/api/printers", *[(200, two_printers())] * 400)
        yield s


def open_send(page, server, width=640):
    sliced_stream(server)
    w = open_preview(page, server, width=width)
    w.until("return wizard.slicing.model().kind === 'done';")
    w.page.click("#btn-next")
    w.until("return wizard.store.get().step === 'send' && wizard.store.get().printers !== null;")
    return w


def test_the_icon_counts_the_free_printers_and_its_details_list_them(page, server):
    w = open_send(page, server)
    w.until("return document.querySelector('#pstat .ptext').textContent === '2 of 2 free';")
    assert page.get_attribute("#pstat", "aria-label") == "2 of 2 printers are free."
    page.click("#pstat")
    rows = page.locator("#pstat-pop .pp-row-btn")
    assert rows.count() == 2
    assert page.locator("#pstat-pop .pp-title").inner_text() == "Printers"
    assert [rows.nth(i).locator(".pp-name").inner_text() for i in range(2)] == ["Garage H2S", "Shop H2S"]
    rows.nth(0).click()
    sub = page.locator("#pstat-pop .pp-detail .pp-sub").inner_text()
    assert sub.startswith("Bambu Lab H2S with a 0.6 mm High Flow nozzle · Printer connector: ")
    assert sub.endswith("Serial number ending 7Q2X")
    # no pairing form, Unpair or connection fields in the list
    assert page.locator("#pstat-pop .pp-tail").is_hidden()


def test_the_send_step_picks_a_printer_from_the_menu_and_sends_to_it(page, server):
    w = open_send(page, server)
    w.until("return document.querySelector('#send-printer-choice') !== null;")
    w.until("return document.querySelector('#btn-do').textContent === 'Send to Garage H2S';")
    nozzle = page.locator("#send-summary .send-nozzle").inner_text()
    assert "Nozzle chosen: 0.6 mm High Flow" in nozzle
    assert "On Garage H2S now: 0.6 mm High Flow" in nozzle
    # two printer connectors: the plate-clear line names the printer's
    w.until("return document.querySelector('#send-printer .plate-clear-line') !== null;")
    assert "(printer connector " in page.locator("#send-printer .plate-clear-line").inner_text()
    page.click("#send-printer-choice")
    page.locator("#send-summary .pick-item", has_text="Shop H2S").click()
    w.until("return document.querySelector('#btn-do').textContent === 'Send to Shop H2S';")
    page.click("#btn-do")
    sent = []
    guard = time.monotonic() + 60   # a hang guard: the request is an event, never waited out
    while not sent and time.monotonic() < guard:
        sent = [json.loads(b) for (m, p, b) in list(server.bodies) if m == "POST" and p == "/api/printer/deliveries"]
        page.wait_for_timeout(0)
    shop = next(p for p in two_printers()["printers"] if p["name"] == "Shop H2S")
    assert sent[-1]["printer"] == shop["id"]
