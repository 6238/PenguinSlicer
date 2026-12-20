"""Stage 3's History through the real front server, in Chromium: a save from a filament's section,
its entry in the history list, the entry's file downloaded under the name the History says, and
that file put back through its preview and the save with `from_file`.

What only the real front server and the page together show: they agree on the history list, the
entry's file and its name, the file's preview and the save with `from_file`, whose shapes the
page's own tests meet only in the fakes. The test has its own servers (`wizard`), since it saves the
Onshape group's configuration, which the run's shared walks read as the built-in default."""


def test_an_entrys_file_is_downloaded_from_history_and_put_back_from_the_file(wizard):
    w = wizard()
    page = w.page
    page.click("#config-open")
    page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    page.click("#cfg-nav [data-section='filament_dpetg']")
    page.wait_for_selector("#cfg-filament-name")
    page.fill("#cfg-filament-name", "Black PETG")
    page.click("#cfg-save")
    page.wait_for_selector("#config [role=status]:has-text('Renamed the filament PETG to Black PETG.')")

    page.click("#cfg-nav [data-section=history]")
    page.wait_for_selector("#cfg-body .cfg-entry [data-act=download]")
    newest = page.locator("#cfg-body .cfg-entry").first
    assert "Renamed the filament PETG to Black PETG." in newest.inner_text()
    with page.expect_download() as got:
        newest.locator("[data-act=download]").click()
    name = got.value.suggested_filename
    page.wait_for_selector(f"#cfg-body .cfg-saved:has-text('Saved {name} to this computer.')")
    body = open(got.value.path(), "rb").read()

    with page.expect_file_chooser() as chooser:
        page.click("#cfg-file-open")
    chooser.value.set_files([{"name": name, "mimeType": "application/json", "buffer": body}])
    page.wait_for_selector("#cfg-body .cfg-fromfile [data-act=yes]")
    page.click("#cfg-body .cfg-fromfile [data-act=yes]")
    page.wait_for_selector(f"#config .cfg-top .msg:has-text(\"Put back this Onshape group's changes from the file {name}.\")")
    page.wait_for_selector("#cfg-body .cfg-entry >> text=from the file")
    assert w.problems == []
