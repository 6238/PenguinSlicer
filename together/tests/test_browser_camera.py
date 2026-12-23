"""The printer's camera across real processes (docs/specs/2026-12-22-printer-camera-design.md):
the real wizard in Chromium over the real front server running printer delivery's real relay,
the real printer connector as its own process, and the simulated printer with its camera.

What this shows that no faster test can: a browser decodes and draws the very bytes the real
printer connector takes out of a camera's video and sends through the relay. The fast suites
hold each half to the contract, and none of them runs both the camera's reader and a browser's
decoder. The same run shows the light switched on at the printer for the picture and off again,
and nothing of the picture, nor the access code, in the front server's log folder.

The connector waits a second for the camera to settle once the light is on: the one real wait.

The second test walks a warning about the build plate, answered from the page after a look at
such a picture (docs/specs/2026-12-22-printer-warnings-design.md)."""

import json

import pytest

from joined.plates import CLAMP_PLATE
from joined.wizard_printer import (last_print_note, open_details, pair_and_add, press_send,
                                   sliced_to_send, wait_card)

#: The simulated printer reporting its nozzle as the H2S does, so that it reads Free.
pytestmark = [pytest.mark.scenario("nozzle_new_form"), pytest.mark.printer_camera]

DRAWN = """const img = document.querySelector(arg);
    return img !== null && img.complete && img.naturalWidth > 0;"""

#: Whether the drawn picture holds more than one colour: a decoder that gave up draws one flat.
COLOURS = """const img = document.querySelector('#pstat-pop .camera-frame img');
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    const at = (x, y) => [...g.getImageData(Math.floor(x * c.width), Math.floor(y * c.height), 1, 1).data].join();
    return new Set([at(0.02, 0.02), at(0.5, 0.6), at(0.5, 0.04)]).size;"""


def chamber_lights(value):
    """Every state of the chamber light named anywhere in a line, in order."""
    if isinstance(value, dict):
        if value.get("node") == "chamber_light" and "mode" in value:
            yield value["mode"]
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from chamber_lights(item)


def test_the_browser_shows_the_picture_the_printer_connector_took(
        wizard, wizard_front, wizard_connector, simulated_printer):
    w = wizard()
    pair_and_add(w, wizard_front, wizard_connector, simulated_printer)
    open_details(w)
    w.page.locator("#pstat-pop .pp-row-btn").first.click()
    w.page.click("#pstat-pop .camera-show")
    w.until(DRAWN, arg="#pstat-pop .camera-frame img", what="the camera picture drawn")
    assert w.run(COLOURS) > 1
    assert "Taken at" in w.page.locator("#pstat-pop").inner_text()
    # a stop puts back a light not yet put back
    assert wizard_connector.stop() == 0
    wizard_front.stop()
    lines = wizard_front.gathered()
    [ended] = [line for line in lines if line["event"] == "picture_ended"]
    assert ended["light"] == "turned_on", ended
    lights = [mode for line in lines if line["event"] == "printer_message"
              for mode in chamber_lights(line)]
    assert "on" in lights and lights[-1] == "off", lights
    assert not [line for line in lines if simulated_printer.access_code in json.dumps(line)]
    assert max(len(json.dumps(line)) for line in lines if line["event"].startswith("picture_")) < 2000
    assert w.problems == []


@pytest.mark.scenario("bed_warning_answered")
def test_a_bed_warning_is_ignored_after_a_look_at_a_picture_and_the_print_goes_on(
        wizard, wizard_front, wizard_connector, simulated_printer):
    """What this shows that no faster test can: the real parts agree on one picture and one
    pause. The id the real relay gave the page for a picture the real printer connector took is
    the one the page sends back with the answer, the relay finds it newer than the pause it read
    from the printer's own report, and the simulated printer goes on from the message that
    follows. Each fast suite stands in for at least one of these."""
    w = wizard()
    pair_and_add(w, wizard_front, wizard_connector, simulated_printer)
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    wait_card(w, "c && c.warning && c.warning.buttons.length === 2", "the warning's two buttons")
    card = w.page.locator("#send-live .print-card")
    ignore = card.get_by_role("button", name="Ignore and continue")
    assert ignore.is_disabled()
    card.get_by_role("button", name="Take a picture").click()
    w.until(DRAWN, arg="#send-live .pc-picture img", what="the build plate's picture on the card")
    ignore.click()
    w.page.locator(".confirm-pop").get_by_role("button", name="Ignore and continue").click()
    assert last_print_note(w).startswith("Your print finished at ")
    wizard_front.stop()
    lines = wizard_front.gathered()
    [given] = [line for line in lines if line["event"] == "picture_given"]
    [asked] = [line for line in lines if line["event"] == "warning_answer_asked"]
    assert asked["picture"] == given["picture"], (asked, given)
    assert [line for line in lines if line["event"] == "warning_answer_worked"]
    assert w.problems == []
