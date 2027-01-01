"""The printer in the browser (wizard/README-details.md, "By phase", phase 5 item 9): the real
wizard in Chromium over the real front server running printer delivery's real relay, the real
slice service with the stand-in Orca, the real connector as its own process and the simulated
printer, each started by its own start command on ports the system chooses, with fresh folders.

The walk a user takes, from a wizard with no printer paired to the card of the last print, the
front server restarted during a print, a printer connector moved to Only me, and a second printer
added from the page taking a send while the first prints. A test acts as a user does (the icon and its printer details, the
Printers section's Add a printer connector and Add a printer, Send and the printer choice, the
print card's buttons) and reads the wizard's state only to
know when something has settled. Every other case of the printer's page (a busy printer, Cancel
sending, a refresh, a print gone quiet, a failed print, unpairing) is held by the wizard's own
suites against the fake front server, and the relay's rules by printer delivery's.

Every wait is on an event, and every interval waited on is a
fraction of a second: the page asks the printer's status every 0.2 s (the front server's
`PENGUIN_PRINTER_POLL_S`, `joined.servers.FRONT_INTERVALS`), so the icon follows a print at
that rhythm; the print card follows the delivery job's progress stream. The simulated printer
plays its print one status document every tenth of a second (`joined.printer.STEP_S`, several
of the connector's looks at the printer, `joined.printer.CONNECTOR_INTERVALS`), and reads an
upload at a pace (`upload_rate`) on the plate whose sliced file is padded to a size
(`pad_sliced_files`), so that its share sent is seen on its way. The connector offers its
pairing code every 0.2 s (`joined.printer.OFFER_S`)."""

import json

import pytest

from joined.page import Page
from joined.plates import CLAMP_PLATE, PULLEY
from joined.printer import SimulatedPrinter
from joined.wizard_printer import (NOT_SHOWN, add_in_the_printers_section, close_details, close_printers,
                                   follow_to_printing, last_print_note, open_details, open_printers,
                                   pair_and_add, pair_in_the_printers_section, press_send, seen, sliced_to_send, wait_card, wait_icon, watch)

#: The padded sliced file and the pace of the simulated printer's upload: about a quarter of a
#: second on its way, several of the connector's syncs of a delivery job's progress (each 50 ms
#: apart), and a file larger than the kernel's buffers on loopback hold, so the share sent
#: rises.
PADDED_BYTES = 8 * 1024 * 1024
PACE = 32 * 1024 * 1024
#: The simulated printer's whole print, reporting its nozzle as the H2S does (a 0.6 mm High
#: Flow nozzle in `device.nozzle.info`): a printer whose nozzle is not known keeps Send off.
NOZZLE_REPORTED = "nozzle_new_form"
pytestmark = pytest.mark.scenario(NOZZLE_REPORTED)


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
    name, _printer_id = pair_and_add(w, wizard_front, wizard_connector, simulated_printer)
    slice_service.pad_sliced_files(PADDED_BYTES)
    details = sliced_to_send(w, [CLAMP_PLATE, PULLEY])
    assert w.page.locator("#btn-do").inner_text().startswith(f"Send to {name}")
    assert f"Check that the plate of {name} is clear" in w.page.locator("#send-printer").inner_text()
    simulated_printer.hold_upload(PADDED_BYTES // 2)
    simulated_printer.hold_print(NOT_SHOWN)
    delivery = press_send(w)
    # On its way: the card's share sent rises, and the icon says the share too.
    wait_card(w, "c && c.kind === 'sending' && c.pct !== '' && c.pct !== '0%'", "the share sent on the card")
    wait_icon(w, "/^Sending \\d+%$/.test(t)", "the icon saying the share sent")
    simulated_printer.let_upload()
    follow_to_printing(w, simulated_printer)
    wait_icon(w, "/^Printing/.test(t)", "the icon saying the print goes on")
    simulated_printer.let_end()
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
    # the details list the printers: the printer's row opens its own details
    open_details(w)
    w.page.locator("#pstat-pop .pp-row-btn").first.click()
    w.until("return document.querySelector('#pstat-pop').innerText.includes('Nothing is printing.');",
            what="the printer's own details")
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
    pair_and_add(w, wizard_front, wizard_connector, simulated_printer)
    sliced_to_send(w, [CLAMP_PLATE])
    # The print's end waits for the test: its few steps are shorter than a restart of the
    # front server, and a print that ended while no front server ran ends "before" a time,
    # as it should, never "at" one.
    simulated_printer.hold_print(NOT_SHOWN)
    press_send(w)
    follow_to_printing(w, simulated_printer)
    before = len(seen(w)["card"])
    wizard_front.stop()
    wizard_front.restart()
    # The page's stream was closed with no final report; it reopens by itself, and once the
    # connector's sync of the print going and the page's stream reach the new front server,
    # the print may end, and the card follows it to its end.
    # (a sync of several printers names how many printers it carries, the printing one among them)
    wizard_front.running.wait_for_event("connector_request", route="sync", status=200, printers=1)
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


def test_a_printer_connector_moved_to_only_me_prints(
        wizard, wizard_front, wizard_connector, simulated_printer):
    """What only real processes show: that the real page, front server, relay and printer connector
    agree on a move. The printer connector goes on by itself with the token it is given for the
    other configuration, and a send made there reaches the printer. Each half's rules of a move are
    held by the fast suites."""
    w = wizard()
    watch(w)
    [_only_me, (group, group_name)] = w.run(
        "return wizard.store.get().configurations.map((c) => [c.id, c.name]);")
    pair_in_the_printers_section(w, wizard_front, wizard_connector, configuration=group_name)
    printer_id = add_in_the_printers_section(w, wizard_front, "Shop", simulated_printer, "Shop H2S")
    close_printers(w)
    wait_icon(w, "t === 'Free'", "the icon saying Free")
    where = "return wizard.store.get().printers.printers.find((p) => p.id === arg)?.configuration;"
    assert w.run(where, printer_id) == group
    user = w.run("return wizard.store.get().user.id;")
    # the printer connector's own screen: another configuration chosen, then Save
    open_printers(w)
    mark = wizard_front.running.mark()
    w.page.locator("#cfg-body .cfg-conn").first.click()
    w.page.locator("#cfg-body select[aria-label=Configuration]").select_option(label="Only me")
    w.page.click("#cfg-save")
    w.page.get_by_text("Moved the printer connector Shop to Only me.").wait_for()
    close_printers(w)
    wizard_front.running.wait_for_event("connector_request", route="sync", status=200, printers=1,
                                        group=user, since=mark)
    w.until("return wizard.store.get().printers.printers.some((p) => p.id === arg[0] && p.configuration === arg[1]);",
            arg=[printer_id, user], what="the printer listed in Only me")
    sliced_to_send(w, [CLAMP_PLATE])
    press_send(w)
    assert last_print_note(w).startswith("Your print finished at ")
    assert len(simulated_printer.received()) == 1
    assert w.problems == []


@pytest.fixture
def second_printer(tmp_path):
    """A second simulated printer, from its own start command, on ports of its own."""
    printer = SimulatedPrinter(tmp_path / "printer-2", NOZZLE_REPORTED, serial="0930SIM00000002")
    try:
        yield printer.start()
    finally:
        printer.close()


def test_a_second_printer_added_from_the_page_takes_a_send_while_the_first_prints(
        wizard, wizard_front, wizard_connector, simulated_printer, second_printer):
    """What only real processes show: that the real page, front server, relay and printer
    connector agree on which printer a send goes to, one printer connector holding two printers;
    and that a serial number typed in Chromium reaches the printer connector's settings file and
    no state bucket record or front server line, with no access code in any file of the log
    folder or on the printer connector's screen. Each half's rules of several printers are held
    by the fast suites against fakes of the other, and their orderings by printer delivery's."""
    w = wizard()
    watch(w)
    bench, bench_id = pair_and_add(w, wizard_front, wizard_connector, simulated_printer, name="Bench H2S")
    sliced_to_send(w, [CLAMP_PLATE])
    assert w.page.locator("#btn-do").inner_text().startswith(f"Send to {bench}")
    # The first printer's print goes on until the test lets it end.
    simulated_printer.hold_end()
    press_send(w)
    wait_card(w, "c && c.kind === 'printing'", "the card printing on the first printer")
    # A second printer, on the same printer connector, added from the Printers section.
    open_printers(w)
    shop_id = add_in_the_printers_section(w, wizard_front, "Shop", second_printer, "Shop H2S")
    close_printers(w)
    assert f'printer_serial = "{second_printer.serial}"' in wizard_connector.config_text()
    # The Send step's printer choice: the second printer, free, takes the same sliced plate.
    w.until("return (wizard.store.get().printers.printers || []).some((p) => p.id === arg && p.state === 'free');",
            arg=shop_id, what="the second printer listed free")
    w.page.click("#send-printer-choice")
    w.page.locator("#send-summary .pick-item", has_text="Shop H2S").first.click()
    w.until("const b = document.querySelector('#btn-do'); return b.textContent.startsWith('Send to Shop H2S') && !b.disabled;",
            what="Send to the second printer")
    w.page.click("#btn-do")
    second_printer.wait_for(r"received \S+", "the second printer's word that it received the file")
    assert len(second_printer.received()) == 1 and len(simulated_printer.received()) == 1
    w.until("return wizard.store.get().printers.printers.some((p) => p.id === arg && p.state === 'printing');",
            arg=bench_id, what="the first printer still printing")
    simulated_printer.let_end()
    # Stopped, the connector and the front server write what they hold into the log folder.
    mark = wizard_front.running.mark()
    assert wizard_connector.stop() == 0
    wizard_front.running.wait_for_event("connector_request", since=mark)
    wizard_front.stop()
    lines = wizard_front.gathered()
    sends = [line for line in lines if (line["component"], line["event"]) == ("relay", "send")]
    assert [line.get("printer") for line in sends] == [bench_id, shop_id], sends
    texts = [json.dumps(line) for line in lines]
    for code in (simulated_printer.access_code, second_printer.access_code):
        assert not [text for text in texts if code in text], "an access code in the log folder"
        assert not [text for text in wizard_connector.screen() if code in text], \
            "an access code on the connector's screen"
    # The serial number typed: in no front server line (the connector's `printer_certificate`
    # tells the simulated printer's self-signed issuer reduced to its last four characters) and
    # in no state bucket record.
    assert not [text for text in texts if second_printer.serial in text], "the serial number in the log folder"
    records = [path for path in wizard_front.state.rglob("*") if path.is_file()]
    assert records and not [path for path in records if second_printer.serial.encode() in path.read_bytes()], \
        "the serial number in a state bucket record"
    assert w.problems == []
