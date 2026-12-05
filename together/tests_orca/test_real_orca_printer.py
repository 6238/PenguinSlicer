"""The printer's walk with the real Orca, in a browser (wizard/README-details.md, "By phase",
phase 5 item 9): the wizard paired with the simulated printer through the printer details, a
small real part sliced by the pinned Orca through the slice service, sent from the Send step,
and followed on the print card through the real relay inside the front server, the real connector
and the simulated printer to a finished print and the card of the last print; the printer receives the
real Orca's bytes. Under the real-Orca lock (`make -C together test-orca`)."""

import pytest

from joined.plates import PULLEY
from joined.printer import Connector, SimulatedPrinter
from joined.wizard_printer import (last_print_note, pair_in_the_details, press_send, seen,
                                   wait_card, wait_icon, watch)

SLICE_BACKSTOP_MS = 120_000


@pytest.fixture
def printer(tmp_path):
    # The run's step (joined.printer.STEP_S), as in the browser's printer walk: several of the
    # connector's looks at the printer long, so no real time is waited on.
    printer = SimulatedPrinter(tmp_path / "printer")
    try:
        yield printer.start()
    finally:
        printer.close()


@pytest.mark.keep_sliced
def test_a_plate_sliced_by_the_real_orca_is_sent_and_followed_to_a_finished_print(
        wizard, slice_service, printer, tmp_path):
    w = wizard(width=480, height=900)
    front = w.front
    connector = Connector(tmp_path / "connector-home", front.url, printer)
    try:
        watch(w)
        wait_icon(w, "t === 'No printer'", "the icon saying No printer")
        name, _said = pair_in_the_details(w, front, connector)
        w.add_parts([PULLEY])
        w.next("settings")
        w.next("layout")
        w.layout_settled(1)
        w.next("preview")
        w.until("const m = wizard.slicing.model(); return (m.kind === 'done' && m.details) "
                "|| ['failed', 'busy', 'expired'].includes(m.kind);", what="the real Orca's slice",
                backstop_ms=SLICE_BACKSTOP_MS)
        details = w.sliced()
        w.next("send")
        assert w.page.locator("#btn-do").inner_text().startswith(f"Send to {name}")
        delivery = press_send(w)
        wait_card(w, "c && ['printing', 'heating'].includes(c.kind)", "the print card printing")
        assert last_print_note(w).startswith("Your print finished at ")
        wait_icon(w, "t === 'Free'", "the icon Free after the print")
        icons = seen(w)["icon"]
        assert icons[-1] == "Free" and any(t.startswith("Printing") or t == "Heating" for t in icons), icons
        [(file_name, data)] = printer.received().items()
        assert delivery in file_name
        [made] = slice_service.sliced_files()
        assert data == made and len(data) == details["size_bytes"]
        assert w.problems == []
    finally:
        connector.close()
