"""Phase 2's "Done when" in a browser: a user opens the wizard, adds parts from STL files, lays
them out, slices them through the slice service, inspects the preview and downloads the sliced
file from the Send step. The real wizard in Chromium, the real front server serving it with the
development identity, the real slice service with the stand-in Orca: the run's shared servers
(`shared_wizard`), which the walk stops neither."""

import re

from joined.plates import CLAMP_PLATE, PULLEY


def test_a_user_adds_parts_lays_them_out_slices_inspects_the_preview_and_downloads(
        shared_wizard, shared_slice_service, shared_front):
    slice_service, wizard_front = shared_slice_service, shared_front
    made_before = len(slice_service.sliced_files())
    reports_before = len(wizard_front.running.events("failure_report"))
    w = shared_wizard()
    # Who the user is and the configuration, as the front server answers them: the development
    # identity, and the built-in default, which the header names.
    assert w.run("return wizard.store.get().user;") == {"id": "dev-user", "name": "Development User"}
    assert w.run("return wizard.store.get().group;") == "dev-group"
    table = w.run("return wizard.store.get().settingsTable.settings.length;")
    assert table > 300, "the real table of settings, not the hand-written example"
    # The page read the table in format 2 and the configuration with `shape=new` through the real
    # front server, and the Orca print settings' values from the catalog's entries passed through
    # it from the real slice service (format 2 holds none of its own).
    assert w.run("return wizard.store.get().settingsTable.format;") == 2
    assert w.run("return Object.keys(wizard.store.get().settingsTable.process_values).length;") >= 3
    assert w.run("return wizard.store.get().configuration.filaments.map((f) => f.id).sort();") == \
        ["dgflex", "dpetg", "dpla"]

    w.add_parts([CLAMP_PLATE, PULLEY])
    # Each part's row shows the name it was given from its file.
    names = sorted(w.page.locator("#parts-list li.part-item .name").all_inner_texts())
    assert names == ["clamp-plate-inner", "pulley-v3"], names
    w.next("settings")
    w.next("layout")
    w.layout_settled(2)
    slice_service.orca_mode("gate")
    w.next("preview")
    # While it slices, the slicing card shows the percentage, the stage and the time elapsed,
    # and no time left nor any word of an expected time (the owner's feedback on the phase 2
    # review, item 15), though every report the slice service sends carries its seconds
    # expected.
    w.card_stage("Slicing the parts into layers")
    assert re.fullmatch(r"\d+%", w.page.locator("#slice-pct").inner_text())
    assert re.fullmatch(r"\d+:\d\d", w.page.locator("#slice-elapsed").inner_text())
    assert w.page.locator("#slice-expected").inner_text() == ""
    card = w.page.locator("#slice-card").inner_text().lower()
    for words in ("left", "expected", "finishing", "longer"):
        assert words not in card, card
    assert all(line["expected_s"] > 0 for line in slice_service.lines("slice_job")
               if line["state"] == "queued")
    slice_service.release_orca()
    details = w.sliced()
    assert details["summary"]["instances"] == 2

    # The layer preview draws the sliced file, and the layer bar changes the layer shown.
    first = w.layer_preview_drawn()
    w.page.click("#btn-layer-down")
    lower = w.readout()
    assert lower != first, (first, lower)
    top, _, total = first.partition(" · ")[0].partition(" / ")
    assert lower.startswith(f"{int(top) - 1} / {total}"), (first, lower)

    w.next("send")
    # No printer: the Send step says so in its heading and the two lines of several printers'
    # design, which point to the printer-status icon (the page reads the printers list of the real
    # front server, which holds none).
    send = w.page.locator("#send-printer")
    w.until("return document.querySelector('#send-printer').innerText.includes('This Onshape group has no printer yet.');",
            what="the Send step's lines of no printer")
    text = send.inner_text()
    assert "Sliced file cannot be sent directly to printer." in text, text
    assert "To add one, press No printer at the top of the panel." in text, text
    assert "Orca Slicer" not in text and "Bambu Studio" not in text, text
    download, body = w.download()
    assert download.suggested_filename == details["file"]
    # The bytes downloaded are the ones the slice service's Orca made, and the front server's.
    made = slice_service.sliced_files()[made_before:]
    assert len(made) == 1 and body == made[0]
    assert len(body) == details["size_bytes"]
    w.page.wait_for_selector("#notices .notice")
    # A report the page makes about itself, in the form its reports module writes it, is taken
    # by the front server and written as one line with the page's version. (A drawing summary
    # is sent only for a use of a view whose frames were measured, which this walk does not
    # make: the wizard's own browser suite drives the views.)
    assert w.run("return wizard.reports.failure('page_failed', { detail: 'the joined suite' });") is True
    [line] = wizard_front.running.events("failure_report")[reports_before:]
    assert (line["what"], line["step"], line["detail"], line["user_key"]) == \
        ("page_failed", "send", "the joined suite", "dev-user")
    assert line["page_version"] == wizard_front.version
    history_round_trip(w)
    assert w.problems == []


def history_round_trip(w):
    """Stage 3's History through the real front server: a save from a filament's section, its entry
    in the history list, the entry's file downloaded under the name the History says, and that file
    put back through its preview and the save with `from_file`. What only the real front server and
    the page together show: they agree on the history list, the entry's file and its name, the
    file's preview and the save with `from_file`, whose shapes the page's own tests meet only in
    the fakes. PETG's name is put back as it was, for the run's other tests on the shared front
    server."""
    page = w.page

    def rename(name):
        page.click("#cfg-nav [data-section='filament_dpetg']")
        page.wait_for_selector("#cfg-filament-name")
        was = page.input_value("#cfg-filament-name")
        page.fill("#cfg-filament-name", name)
        page.click("#cfg-save")
        page.wait_for_selector(f"#config [role=status]:has-text('Renamed the filament {was} to {name}.')")

    page.click("#config-open")
    page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    rename("Black PETG")
    page.click("#cfg-nav [data-section=history]")
    page.wait_for_selector("#cfg-body .cfg-entry [data-act=download]")
    assert "Renamed the filament PETG to Black PETG." in page.locator("#cfg-body .cfg-entry").first.inner_text()
    with page.expect_download() as got:
        page.locator("#cfg-body .cfg-entry").first.locator("[data-act=download]").click()
    name = got.value.suggested_filename
    page.wait_for_selector(f"#cfg-body .cfg-saved:has-text('Saved {name} to this computer.')")
    body = open(got.value.path(), "rb").read()
    with page.expect_file_chooser() as chooser:
        page.click("#cfg-file-open")
    chooser.value.set_files([{"name": name, "mimeType": "application/json", "buffer": body}])
    page.wait_for_selector("#cfg-body .cfg-fromfile [data-act=yes]")
    page.click("#cfg-body .cfg-fromfile [data-act=yes]")
    page.wait_for_selector(f"#config .cfg-top .msg:has-text('Put back this Onshape group\\'s changes from the file {name}.')")
    rename("PETG")
    page.click("#cfg-close")
