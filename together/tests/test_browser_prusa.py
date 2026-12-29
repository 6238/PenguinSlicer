"""A Prusa in the browser: the real wizard, front server, relay, slice service and printer connector,
with a simulated H2S and a simulated PrusaLink. The page adds the Prusa beside the H2S, a plate of PETG
goes from the H2S to it, and it is sent, followed and stopped.

What only this shows: that the real printer connector takes the G-code out of the sliced file the real
slice service stored, that the relay and the connector agree on `prusa_link` from an addition to a stop,
and that the page's printer types, the slice service's catalog and the relay's models name the MK3S+
alike. Only the Rust connector can (`make -C together test CONNECTOR=<path>`)."""

import io
import json
import zipfile

import pytest

from joined.page import Page
from joined.plates import CLAMP_PLATE
from joined.printer import PROGRAM, SimulatedPrusa
from joined.wizard_printer import (add_in_the_printers_section, close_printers, last_print_note, open_printers,
                                   pair_and_add, press_send, wait_card, wait_icon)

pytestmark = [pytest.mark.skipif(not PROGRAM, reason="the run was given no executable (CONNECTOR)"),
              pytest.mark.scenario("nozzle_new_form")]
#: The steps its print has left while it prints at 12 % (simulator/prusalink_scenarios/whole_print.json).
AT_12_PERCENT = 2


@pytest.fixture
def prusa(tmp_path):
    printer = SimulatedPrusa(tmp_path / "prusa")
    try:
        yield printer.start()
    finally:
        printer.close()


def test_a_prusa_is_added_and_a_petg_plate_goes_from_the_h2s_to_it_printed_and_stopped(
        wizard, wizard_front, wizard_connector, simulated_printer, prusa):
    w = wizard()
    pair_and_add(w, wizard_front, wizard_connector, simulated_printer, name="Bench H2S")
    open_printers(w)
    prusa_id = add_in_the_printers_section(w, wizard_front, "Shop", prusa, "Bench MK3S+", kind="Prusa MK3S+")
    close_printers(w)
    w.add_parts([CLAMP_PLATE])
    w.next("settings")
    w.until("return document.querySelector('#p-printer .pick-label')?.textContent === 'Bench H2S';", what="the H2S chosen")
    w.page.click("#p-printer")
    w.page.locator("#p-printer ~ .pick-list .pick-item", has_text="Bench MK3S+").first.click()
    w.until("return (document.querySelector('#p-orca-line')?.textContent ?? '').includes('MK3S');", what="the Prusa's print settings")
    assert w.page.locator("#p-filament .pick-label").inner_text() == "PETG"
    w.next("layout")
    w.layout_settled(1)
    assert w.page.locator("#layout-info").inner_text().startswith("250 × 210 mm")
    w.next("preview")
    details = w.sliced()
    w.next("send")
    assert w.page.locator("#btn-do").inner_text() == "Send to Bench MK3S+"

    prusa.hold_print(AT_12_PERCENT)
    press_send(w)
    wait_card(w, "c && c.kind === 'printing' && c.pct === '12%'", "the card printing at 12 %")
    wait_icon(w, "/^Printing/.test(t)", "the icon saying the print goes on")
    # The printer has the G-code of the stored sliced file, and nothing else.
    stored = Page(wizard_front).sign_in()
    try:
        sliced, _headers = stored.download(details["slice"])
    finally:
        stored.close()
    with zipfile.ZipFile(io.BytesIO(sliced)) as archive:
        gcode = archive.read("Metadata/plate_1.gcode")
    [(file_name, data)] = prusa.received().items()
    assert file_name.endswith(".gcode") and data == gcode
    assert simulated_printer.received() == {}

    w.until("const b = document.querySelector('#send-live .pc-halt'); return b && !b.disabled;", what="Stop print")
    w.page.click("#send-live .pc-halt")
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop print").click()
    prusa.wait_for(r"DELETE /api/v1/job/\d+: 204", "PrusaLink's word that it stopped the print")
    assert last_print_note(w).startswith("Stopped by you at ")
    assert w.problems == []

    # Stopped, the connector and the front server write what they hold into the log folder.
    mark = wizard_front.running.mark()
    assert wizard_connector.stop() == 0
    wizard_front.running.wait_for_event("connector_request", since=mark)
    wizard_front.stop()
    lines = wizard_front.gathered()
    [send] = [line for line in lines if (line["component"], line["event"]) == ("relay", "send")]
    assert (send["printer"], send["kind"]) == (prusa_id, "prusa")
    texts = [*map(json.dumps, lines), *wizard_connector.screen()]
    assert not [text for text in texts if prusa.password in text or prusa.serial in text], \
        "a password or a serial number in the log folder or on the connector's screen"
