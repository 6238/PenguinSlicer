"""The printer in the browser (wizard/README-details.md, "By phase", phase 5 item 9): the real
wizard in Chromium over the real front server running printer delivery's real relay, the real
slice service with the stand-in Orca, the real connector as its own process and the simulated
printer, each started by its own start command on ports the system chooses, with fresh folders.

The walk a user takes, from a wizard with no printer paired to the card of the last print, and the
front server restarted during a print. A test acts as a user does (the icon and its printer
details, the pairing form, Send, the print card's buttons) and reads the wizard's state only to
know when something has settled. Every other case of the printer's page (a busy printer, Cancel
sending, a refresh, a print gone quiet, a failed print, unpairing) is held by the wizard's own
suites against the fake front server, and the relay's rules by printer delivery's.

Every wait is on an event behind the suite's backstop, and every interval waited on is tens of
milliseconds: the page asks the printer's status every 50 ms (the front server's
`PENGUIN_PRINTER_POLL_S`, `joined.servers.FRONT_INTERVALS`), so the icon follows a print at
that rhythm; the print card follows the delivery job's progress stream. The simulated printer
plays its print one status document every tenth of a second (`joined.printer.STEP_S`, several
of the connector's looks at the printer, `joined.printer.CONNECTOR_INTERVALS`), and reads an
upload at a pace (`upload_rate`) on the plate whose sliced file is padded to a size
(`pad_sliced_files`), so that its share sent is seen on its way. The connector offers its
pairing code every 50 ms (`joined.printer.OFFER_S`)."""

import pytest

from joined.page import Page
from joined.plates import CLAMP_PLATE, PULLEY
from joined.wizard_printer import (PAIRED, close_details, last_print_note, open_details,
                                   pair_in_the_details, press_send, seen, sliced_to_send,
                                   wait_card, wait_icon, watch)

#: The padded sliced file and the pace of the simulated printer's upload: about a quarter of a
#: second on its way, several of the page's asks of the printer's status and of the connector's
#: syncs of a delivery job's progress (each 50 ms apart), and a file larger than the kernel's
#: buffers on loopback hold, so the share sent rises.
PADDED_BYTES = 8 * 1024 * 1024
PACE = 32 * 1024 * 1024


def kinds(cards):
    """The print card's kinds in the order shown, each once."""
    out = []
    for entry in cards:
        kind = entry.split("|", 1)[0]
        if not out or out[-1] != kind:
            out.append(kind)
    return out


@pytest.mark.upload_rate(PACE)
def test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note(
        wizard, wizard_front, wizard_connector, simulated_printer, slice_service):
    w = wizard()
    watch(w)
    # No printer paired: the icon says so, and the details hold the pairing form.
    wait_icon(w, "t === 'No printer'", "the icon saying No printer")
    open_details(w)
    assert "PenguinSlicer needs to be paired with a printer." in w.page.locator("#pstat-pop").inner_text()
    close_details(w)
    name, said = pair_in_the_details(w, wizard_front, wizard_connector)
    assert PAIRED.match(said), said
    # The connector, paired by the printer's address, offered no model, so the pairing names
    # the printer as its record does; the status then names its model, which the relay reads
    # from the serial number the connector's syncs carry.
    assert "Bambu Lab printer" in said and name == "Bambu Lab H2S", (said, name)
    slice_service.pad_sliced_files(PADDED_BYTES)
    details = sliced_to_send(w, [CLAMP_PLATE, PULLEY])
    assert w.page.locator("#btn-do").inner_text().startswith(f"Send to {name}")
    assert "Check that the plate is clear" in w.page.locator("#send-printer").inner_text()
    delivery = press_send(w)
    # On its way: the card's share sent rises, and the icon says the share too.
    wait_card(w, "c && c.kind === 'sending' && c.pct !== '' && c.pct !== '0%'", "the share sent on the card")
    wait_icon(w, "/^Sending \\d+%$/.test(t)", "the icon saying the share sent")
    # Then the print, to its end: no print card, the card of the last print, the icon Free.
    note = last_print_note(w)
    assert note.startswith("Your print finished at "), note
    wait_icon(w, "t === 'Free'", "the icon Free after the print")
    shown = seen(w)
    # The card's kinds in order, from no card before the send to no card after the print, through
    # every stage of the delivery job: Sending, Starting (the start command sent, the printer not
    # yet showing it), Preparing (from the connector's acknowledgement of the start, through the
    # simulated printer's stages of its preparation) and Printing, once the printer's stage says
    # it prints.
    shown_kinds = kinds(shown["card"])
    assert shown_kinds == ["none", "sending", "starting", "preparing", "printing", "none"], (shown_kinds, shown["card"])
    # The icon, from before the pairing to after the print: No printer, the grey dot while the
    # pairing finishes, Free, then Sending (with its share), Printing, and Free again.
    icons = shown["icon"]
    assert icons[0] in ("…", "No printer"), icons
    sending = next(i for i, t in enumerate(icons) if t.startswith("Sending"))
    assert "Free" in icons[:sending], icons
    assert any(t.startswith("Sending ") and t.endswith("%") for t in icons[sending:]), icons
    assert any(t.startswith("Printing") or t == "Preparing" for t in icons[sending:]), icons
    assert icons[-1] == "Free", icons
    # The printer received the plate's own bytes: those the front server stored for the slice,
    # fetched by the real connector through the real front server and uploaded.
    [(file_name, data)] = simulated_printer.received().items()
    assert delivery in file_name
    assert len(data) == PADDED_BYTES == details["size_bytes"]
    stored = Page(wizard_front).sign_in()
    try:
        sliced, _headers = stored.download(details["slice"])
    finally:
        stored.close()
    assert data == sliced
    # The last ending as the real relay made it reaches the real page: the icon Free with the
    # finish's badge, the user not having seen it yet; the details tell the ending in the
    # design's words, and opening them counts as seeing it, so the badge goes.
    w.until("const b = document.querySelector('#pstat .pbadge');"
            " return !!b && !b.hidden && b.classList.contains('b-done');",
            what="the finish's badge on the icon")
    open_details(w)
    text = w.page.locator("#pstat-pop").inner_text()
    assert "Nothing is printing." in text, text
    assert "Your print of " in text and " finished at " in text, text
    assert "Check the plate before the next print." in text, text
    w.until("const b = document.querySelector('#pstat .pbadge'); return !!b && b.hidden;",
            what="the badge gone once seen")
    assert w.problems == []


def test_the_front_server_restarted_during_a_print_the_pages_stream_comes_back_and_it_goes_on(
        wizard, wizard_front, wizard_connector, simulated_printer):
    w = wizard()
    watch(w)
    pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    # The print's end waits for the test: its few steps are shorter than a restart of the
    # front server, and a print that ended while no front server ran ends "before" a time,
    # as it should, never "at" one.
    simulated_printer.hold_end()
    press_send(w)
    wait_card(w, "c && c.kind === 'printing' && c.pct !== ''", "the card printing, with a percent")
    before = len(seen(w)["card"])
    wizard_front.stop()
    wizard_front.restart()
    # The page's stream was closed with no final report; it reopens by itself, and once the
    # connector's sync of the print going and the page's stream reach the new front server,
    # the print may end, and the card follows it to its end.
    wizard_front.running.wait_for_event("connector_request", route="sync", status=200,
                                        state="running")
    wizard_front.running.wait_for_event("stream_opened")
    simulated_printer.let_end()
    assert last_print_note(w).startswith("Your print finished at ")
    # The first report after the restart names the print with none of the printer's figures
    # (the relay has none until the connector's next sync): the card never goes back past a stage
    # it has shown, so it stays on Printing, never back to Starting or Preparing.
    cards = seen(w)["card"]
    shown_kinds = kinds(cards)
    assert shown_kinds == ["none", "sending", "starting", "preparing", "printing", "none"], (
        shown_kinds, cards)
    # And it keeps its figures across the restart: from the percent shown before the stop to the
    # end of the print, every Printing card the page drew has a percent, the kept one until the
    # connector's next sync brings new ones (the architecture's restart table).
    after = [entry for entry in cards[before - 1:] if entry.startswith("printing|")]
    assert after and all(entry.split("|")[2] != "" for entry in after), cards
    assert len([line for line in simulated_printer.running.lines
                if "command: project_file" in line.text]) == 1
    assert w.problems == []
