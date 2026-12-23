"""The camera view in Chromium (wizard/README-details.md, "The camera view"), what only a browser
shows of it: the browser's own decoder takes the bytes a printer's camera gives and the picture is
drawn whole; the view keeps its picture and its focus while the printer details are drawn afresh at
each answer of the printers list; it stands under the plate-clear line on the Send step with Send
left on; and it fits the panel at each width. Its behaviour is tests/camera-view.test.js's, the ask
tests/camera.test.js's."""
import copy

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer, camera_picture, held, printers_example
from tests_browser.look_printer_choice import listed
from tests_browser.test_panel import no_sideways_scroll
from tests_browser.test_send_choice import open_send

H2S = "p2179899153f1b1a3"
PICTURE = f"/api/printer/printers/{H2S}/pictures/i7c1e9a04b6d2f835"


@pytest.fixture
def printer_server():
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


def one_h2s():
    """The printers list with the H2S alone, free: its camera is offered."""
    body = printers_example("printers.json")
    h2s = copy.deepcopy(next(p for p in body["printers"] if p["id"] == H2S))
    return {**body, "printers": [h2s]}


def details_open(w):
    listed(w)
    w.page.click("#pstat")
    w.page.click(f"#pstat-pop .pp-row-btn[data-printer={H2S}]")


def pixel(w, x, y):
    """The colour of the shown picture at a share of its width and height."""
    return w.run("""const img = document.querySelector('#wizard .camera-frame img');
        const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
        const g = c.getContext('2d'); g.drawImage(img, 0, 0);
        return [img.naturalWidth, img.naturalHeight, ...g.getImageData(Math.floor(arg[0] * c.width), Math.floor(arg[1] * c.height), 1, 1).data];""", [x, y])


SHOWN = "const i = document.querySelector('#wizard .camera-frame img'); return i !== null && i.complete && i.naturalWidth > 0;"


@pytest.mark.parametrize("width", [320, 640])
def test_the_browser_decodes_the_picture_in_the_printer_details(page, printer_server, width):
    printer_server.script("GET", "/api/printers", *[(200, one_h2s())] * 400)
    w = Wizard(page, printer_server, width, 720)
    details_open(w)
    w.page.click("#pstat-pop .camera-show")
    w.until(SHOWN)
    wide, high, *corner = pixel(w, 0.02, 0.02)
    middle = pixel(w, 0.5, 0.6)[2:]
    assert wide / high == pytest.approx(16 / 9, abs=0.02)
    assert corner != middle                                    # a picture, not one flat colour
    fits = w.run("""const img = document.querySelector('.camera-frame').getBoundingClientRect();
        const pop = document.getElementById('pstat-pop').getBoundingClientRect();
        return img.left >= pop.left && img.right <= pop.right && Math.abs(img.width / img.height - 16 / 9) < 0.05;""")
    assert fits is True
    assert no_sideways_scroll(w.page) == []
    # an answer of the printers list draws the details afresh: the picture and the focus stay
    w.page.focus("#pstat-pop .camera-again")
    w.run("wizard.store.set({ printers: { ...wizard.store.get().printers } });")
    assert w.run(SHOWN) is True
    assert w.run("return document.activeElement.classList.contains('camera-again');") is True
    # in a panel too short for the details they scroll inside themselves
    w.width(width, 360)
    w.page.locator("#pstat-pop .camera-again").scroll_into_view_if_needed()
    assert w.run("""const at = (s) => document.querySelector(s).getBoundingClientRect().bottom;
        return at('#pstat-pop') <= innerHeight && at('#pstat-pop .camera-again') <= at('#pstat-pop');""") is True
    w.width(width, 720)
    # closing the details closes the camera
    w.page.click("#pstat-pop .pp-close")
    w.page.click("#pstat")
    assert w.page.locator("#pstat-pop .camera-show").is_visible()
    assert w.page.locator("#pstat-pop .camera-frame").is_hidden()


def test_the_send_step_shows_the_camera_under_the_plate_clear_line_with_send_left_on(page, printer_server):
    printer_server.script("GET", "/api/printers", *[(200, one_h2s())] * 400)
    gate = held(200, camera_picture(light="off"))
    printer_server.script("GET", PICTURE, gate)
    w = open_send(page, printer_server, width=320)
    w.page.wait_for_selector("#send-camera .camera-show")
    order = w.run("""const y = (s) => document.querySelector(s).getBoundingClientRect().top;
        return y('#send-camera .camera-show') > y('#send-printer .msg:last-child');""")
    assert order is True
    w.page.click("#send-camera .camera-show")
    w.page.wait_for_selector("#send-camera .camera-taking")
    assert w.page.locator("#btn-do").is_enabled()              # a picture on its way holds nothing
    gate.release()
    w.until(SHOWN)
    assert "The printer's light is off, so the picture may be dark." in w.page.locator("#send-camera").inner_text()
    assert w.page.locator("#btn-do").is_enabled()
    assert no_sideways_scroll(w.page) == []
