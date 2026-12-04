"""The printer in the browser (wizard/README-details.md, "By phase", phase 5 item 9): the real
wizard in Chromium over the real front server running printer delivery's real relay, the real
slice service with the stand-in Orca, the real connector as its own process and the simulated
printer, each started by its own start command on ports the system chooses, with fresh folders.

The walk a user takes, from a wizard with no printer paired to the last-print note, and the
common cases around it: a send refused because the printer has become busy, Cancel sending in
time and too late, a refresh during a print, the front server restarted during a print, the
connector switched off during a print, a print the printer reports failed, and unpairing. A test acts as a user does (the icon and its
printer details, the pairing form, Send, the print card's buttons) and reads the wizard's state
only to know when something has settled.

Every wait is on an event behind the suite's backstop. The page asks the printer's status every
10 s (`PRINTER_POLL_S`), so the icon follows a print at that rhythm; the print card follows the
delivery job's progress stream. The simulated printer plays its print one status document every
few seconds (`printer_step`), and reads an upload at a pace (`upload_rate`) on the plates whose
sliced file is padded to a size (`pad_sliced_files`), so that a plate's share sent is seen on its
way. The connector offers its pairing code every 6 s (`joined.printer.OFFER_S`)."""

import pytest

from joined.page import Page
from joined.plates import CLAMP_PLATE, PULLEY, clamp_plate
from joined.wizard_printer import (PAIRED, QUIET_BACKSTOP_MS, card, close_details, icon,
                                   last_print_note, notices, open_details, pair_in_the_details,
                                   press_send, seen, sliced_to_send, wait_card, wait_icon,
                                   watch)

#: The padded sliced file and the pace of the simulated printer's upload: about sixteen
#: seconds on its way, longer than the page's ten between asks of the printer's status, and a
#: file larger than the kernel's buffers on loopback hold, so the share sent rises.
PADDED_BYTES = 8 * 1024 * 1024
PACE = 512 * 1024


def kinds(cards):
    """The print card's kinds in the order shown, each once."""
    out = []
    for entry in cards:
        kind = entry.split("|", 1)[0]
        if not out or out[-1] != kind:
            out.append(kind)
    return out


@pytest.mark.printer_step(3.0)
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
    assert name in said
    slice_service.pad_sliced_files(PADDED_BYTES)
    details = sliced_to_send(w, [CLAMP_PLATE, PULLEY])
    assert w.page.locator("#btn-do").inner_text().startswith(f"Send to {name}")
    assert "Check that the plate is clear" in w.page.locator("#send-printer").inner_text()
    delivery = press_send(w)
    # On its way: the card's share sent rises, and the icon says the share too.
    wait_card(w, "c && c.kind === 'sending' && c.pct !== '' && c.pct !== '0%'", "the share sent on the card")
    wait_icon(w, "/^Sending \\d+%$/.test(t)", "the icon saying the share sent")
    # Then the print, to its end: no card, the last-print note, the icon Free.
    note = last_print_note(w)
    assert note.startswith("Your print finished at "), note
    wait_icon(w, "t === 'Free'", "the icon Free after the print")
    shown = seen(w)
    # The card's kinds in order, from no card before the send to no card after the print, through
    # every stage of the delivery job: Sending, Starting (the start command sent, the printer not
    # yet showing it), Heating (the simulated printer's first print step heats the bed) and
    # Printing. The relay reports `printing` as soon as the connector acknowledges the start, before
    # the printer's first report; the card keeps that moment under Starting, never lighting
    # Printing before Heating.
    shown_kinds = kinds(shown["card"])
    assert shown_kinds == ["none", "sending", "starting", "heating", "printing", "none"], (shown_kinds, shown["card"])
    # The icon, from before the pairing to after the print: No printer, the grey dot while the
    # pairing finishes, Free, then Sending (with its share), Printing, and Free again.
    icons = shown["icon"]
    assert icons[0] in ("…", "No printer"), icons
    sending = next(i for i, t in enumerate(icons) if t.startswith("Sending"))
    assert "Free" in icons[:sending], icons
    assert any(t.startswith("Sending ") and t.endswith("%") for t in icons[sending:]), icons
    assert any(t.startswith("Printing") or t == "Heating" for t in icons[sending:]), icons
    assert icons[-1] == "Free", icons
    # The printer received the plate's own bytes.
    [(file_name, data)] = simulated_printer.received().items()
    assert delivery in file_name
    assert len(data) == PADDED_BYTES == details["size_bytes"]
    # The details after the print: nothing printing, and the last print with "(you)".
    open_details(w)
    text = w.page.locator("#pstat-pop").inner_text()
    assert "Nothing is printing." in text and "(you)" in text, text
    assert w.problems == []


@pytest.mark.printer_step(3.0)
@pytest.mark.upload_rate(PACE // 4)
def test_a_send_refused_because_another_users_plate_got_there_first_shows_the_busy_card(
        wizard, wizard_front, wizard_connector, slice_service):
    w = wizard()
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    second = Page(wizard_front, cookie=wizard_front.second_user_cookie())
    try:
        slice_service.pad_sliced_files(PADDED_BYTES)
        accepted = second.submit(clamp_plate(second))
        assert second.follow(accepted["id"])[-1]["state"] == "done"
        # The page has just asked the printer's status and found it free; the second user's
        # send is accepted in the ten seconds before it asks again, and this user's Send meets
        # printer delivery's refusal: another plate is on its way.
        asked = w.run("return wizard.store.get().printerStatus.answeredAt;")
        w.until("return wizard.store.get().printerStatus.answeredAt !== arg;", arg=asked,
                what="the page's next ask of the printer's status")
        status, body, _ = second.send(accepted["id"])
        assert status == 202, body
        assert icon(w) == "Free"
        w.page.click("#btn-do")
        w.until("return wizard.sending.model().refusal !== null;", what="the refusal of the send")
        refusal = w.run("return wizard.sending.model().refusal;")
        assert refusal == ("Another print is already on its way to the printer. Wait until that "
                           "print has started, then send this one."), refusal
        # Its action: the page asks the printer's status at once, and the busy card stands in
        # place of Send, naming the other user's plate, with Send off.
        w.until("return wizard.sending.model().view.kind === 'busy';", what="the busy card")
        busy = w.page.locator("#send-printer .busy-card").inner_text()
        assert f"{name} is busy: receiving a plate from Second User." in busy, busy
        assert w.page.locator("#btn-do").is_disabled()
        assert card(w) is None, "no print card: the plate was never sent"
    finally:
        second.close()
    assert w.problems == []


@pytest.mark.printer_step(3.0)
@pytest.mark.upload_rate(PACE // 8)
def test_cancel_sending_in_time_leaves_nothing_printed_and_send_back(
        wizard, wizard_front, wizard_connector, simulated_printer, slice_service):
    w = wizard()
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    slice_service.pad_sliced_files(PADDED_BYTES)
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    wait_card(w, "c && c.kind === 'sending' && c.cancel.offered && c.pct !== ''", "the upload under way")
    w.page.click("#send-live .pc-cancel")
    wait_card(w, "c === null", "the card gone after the cancel", backstop_ms=QUIET_BACKSTOP_MS)
    assert f"Sending cancelled. Nothing reached {name} and nothing will print." in notices(w)
    w.until("return !document.querySelector('#btn-do').disabled;", what="Send back")
    assert not any("command: project_file" in line.text for line in simulated_printer.running.lines)
    assert w.problems == []


@pytest.mark.printer_step(3.0)
def test_cancel_sending_pressed_once_the_start_has_gone_is_too_late_and_the_card_goes_on(
        wizard, wizard_front, wizard_connector, slice_service):
    # The page's stream is held, as on a slow network, so the card still offers Cancel
    # sending while the real delivery job goes past its start; the user's press then meets
    # printer delivery's refusal.
    w = wizard()
    pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    held = []
    w.page.route("**/api/printer/deliveries/*/events", lambda route: held.append(route))
    delivery = press_send(w)
    wait_card(w, "c && c.cancel.offered", "Cancel sending offered")
    mine = Page(wizard_front).sign_in()        # the same user, over HTTP
    try:
        stream = mine.delivery_stream(delivery)
        stream.wait_for_stage("printing")
        w.page.click("#send-live .pc-cancel")
        wait_card(w, "c && c.refusal !== null", "the refusal on the card")
        refused = card(w)
        assert refused["refusal"]["what"] == ("The start command for this print has already been "
                                              "sent to the printer, so it can no longer be "
                                              "cancelled from here."), refused
        assert refused["cancel"]["offered"] is False, "Cancel sending goes"
        # The stream comes back (the held request is let through) and the card follows the
        # print to its end.
        assert held, "the page's stream was held"
        w.page.unroute("**/api/printer/deliveries/*/events")
        assert last_print_note(w).startswith("Your print finished at ")
        stream.wait_closed()
    finally:
        mine.close()
    assert w.problems == []


@pytest.mark.printer_step(3.0)
def test_a_page_refreshed_during_a_print_comes_back_to_its_print_card(
        wizard, wizard_front, wizard_connector):
    w = wizard()
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    delivery = press_send(w)
    wait_card(w, "c && c.kind === 'printing'", "the card printing")
    w.reload()
    w.until("return wizard.store.get().step === 'send';", what="the Send step after the refresh")
    wait_card(w, f"c && c.id === {delivery!r} && ['printing', 'heating', 'starting'].includes(c.kind)",
              "the print card back after the refresh")
    assert last_print_note(w).startswith("Your print finished at ")
    assert w.problems == []


@pytest.mark.printer_step(3.0)
def test_the_front_server_restarted_during_a_print_the_pages_stream_comes_back_and_it_goes_on(
        wizard, wizard_front, wizard_connector, simulated_printer):
    w = wizard()
    watch(w)
    pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    delivery = press_send(w)
    wait_card(w, "c && c.kind === 'printing' && c.pct !== ''", "the card printing, with a percent")
    before = len(seen(w)["card"])
    wizard_front.stop()
    wizard_front.restart()
    # The page's stream was closed with no final report; it reopens by itself, and the card
    # follows the same print to its end.
    assert last_print_note(w).startswith("Your print finished at ")
    # The first report after the restart names the print with none of the printer's figures
    # (the relay has none until the connector's next sync): the card never goes back past a stage
    # it has shown, so it stays on Printing, never back to Starting or Heating.
    cards = seen(w)["card"]
    shown_kinds = kinds(cards)
    assert shown_kinds == ["none", "sending", "starting", "heating", "printing", "none"], (
        shown_kinds, cards)
    # And it keeps its figures across the restart: from the percent shown before the stop to the
    # end of the print, every Printing card the page drew has a percent, the kept one until the
    # connector's next sync brings new ones (the architecture's restart table).
    after = [entry for entry in cards[before - 1:] if entry.startswith("printing|")]
    assert after and all(entry.split("|")[2] != "" for entry in after), cards
    assert len([line for line in simulated_printer.running.lines
                if "command: project_file" in line.text]) == 1
    _ = delivery
    assert w.problems == []


@pytest.mark.scenario("lost_mid_print")
@pytest.mark.printer_step(3.0)
def test_a_printer_that_comes_back_idle_mid_print_shows_the_print_gone_quiet_at_once(
        wizard, wizard_front, wizard_connector):
    # The final review's finding 4 on the wizard: the card showed a fresh "Printing 0%" for about
    # a minute after the printer came back idle. Now the relay marks the report stale at the
    # first report that no longer shows the print, so the card keeps the last percent, greyed,
    # with the line of a print gone quiet, and never a fresh Printing without it.
    w = wizard()
    watch(w)
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    # The connector reports the printer's status at its own rhythm, so which of the print's percents
    # it saw before the printer came back idle varies; the card keeps the last one it showed.
    # The relay's own rule of two minutes ends the print as vanished; the backstop here is
    # shorter, so the card is seen gone quiet before that, as the relay's first idle report
    # makes it.
    wait_card(w, "c && c.stale !== null", "the print gone quiet once the printer reports idle")
    stale = card(w)
    assert stale["stale"].startswith(f"No news from {name} since "), stale
    assert w.page.locator("#send-live .print-card.stale").count() == 1
    cards = seen(w)["card"]
    shown = [entry.split("|")[2] for entry in cards if entry.startswith("printing|")]
    assert shown and shown[-1] not in ("", "0%") and stale["pct"] == shown[-1], (stale, cards)
    assert w.problems == []


@pytest.mark.printer_step(12.0)
def test_the_connector_switched_off_during_a_print_goes_quiet_and_its_sender_stops_following(
        wizard, wizard_front, wizard_connector):
    w = wizard()
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    wait_card(w, "c && c.kind === 'printing'", "the card printing")
    assert wizard_connector.stop() == 0
    # Forty seconds without word from the connector (the relay's real timer): the print has gone
    # quiet. The card keeps its figures, greyed, says since when, and offers Stop following;
    # the icon still says the print, since the connector has not been silent two minutes.
    wait_card(w, "c && c.stale !== null && c.stop.offered", "the print gone quiet",
              backstop_ms=QUIET_BACKSTOP_MS)
    assert card(w)["stale"].startswith(f"No news from {name} since "), card(w)
    assert w.page.locator("#send-live .print-card.stale").count() == 1
    assert icon(w).startswith("Printing") or icon(w) == "Heating", icon(w)
    w.page.click("#send-live .pc-stop")
    w.page.locator(".confirm-pop").get_by_role("button", name="Stop following").click()
    wait_card(w, "c === null", "the card gone after Stop following")
    assert f"Stopped following your print on {name}." in notices(w)
    assert w.page.locator("#last-print").is_hidden(), "never shown as a finished print"
    assert w.problems == []


@pytest.mark.scenario("error_mid_print")
@pytest.mark.printer_step(3.0)
def test_a_print_the_printer_reports_failed_shows_its_details_folded_and_send_comes_back(
        wizard, wizard_front, wizard_connector):
    # The simulated printer's print fails partway on an error code of its own (the scenario
    # error_mid_print, 0x07008011): the card says so in printer delivery's sentences, and its
    # folded Details hold what the printer reported (`failure_details`).
    w = wizard()
    pair_in_the_details(w, wizard_front, wizard_connector)
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    wait_card(w, "c && c.kind === 'failed'", "the failed print card")
    failure = card(w)["failure"]
    assert failure["what"] == "The print failed partway through: the filament ran out.", failure
    assert failure["details"] == ("The printer reported error 0700 8011. The printer's screen "
                                  "shows the fault and its own help for it."), failure
    folded = w.page.locator("#send-live .print-card details")
    assert folded.locator("summary").inner_text() == "Details"
    folded.locator("summary").click()
    assert failure["details"] in folded.inner_text()
    w.until("return !document.querySelector('#btn-do').disabled;", what="Send back for the same plate")
    assert w.problems == []


def test_unpairing_in_the_details_leaves_no_printer_and_the_connector_says_so(
        wizard, wizard_front, wizard_connector):
    w = wizard()
    name, _said = pair_in_the_details(w, wizard_front, wizard_connector)
    open_details(w)
    w.page.click("#pstat-pop .pp-unpair-link")
    w.page.locator(".confirm-pop .btn", has_text="Unpair").click()
    wait_icon(w, "t === 'No printer'", "the icon saying No printer")
    assert w.page.locator("#pp-code").is_visible(), "the pairing form is back"
    wizard_connector.wait_for(r"has been unpaired in PenguinSlicer", "the connector's word that it was unpaired")
    _ = name
    assert w.problems == []
