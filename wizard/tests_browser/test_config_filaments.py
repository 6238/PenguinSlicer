"""A filament's section and Add a filament in Chromium, inside the configuration area (the editing
design's "A filament's section", the wider profile catalog's "In the configuration area"): what only
the real frame, the real page's wiring and a browser show. The filaments stand in the list under
Filaments; a filament's screen renames through the frame's Save and the front server, and asks
before removing in place of the foot; Add a filament reads the offered catalog filaments, adds the
ticked rows in one save and opens the first new filament with each one's green line; no screen
scrolls sideways at 320 or 640 px. Every sentence and rule is tested on Node
(tests/filaments-*.test.js); this file shows the sections and the frame (unit 2W1's area, unit 3A's
wiring) agree against a front server that keeps the configuration."""
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.test_panel import no_sideways_scroll


@pytest.fixture
def kept_server():
    with FakeFrontServer(DIST, keeps_configuration=True) as server:
        yield server


def opened(page, server, width, section=None):
    """The wizard at `width` with the area open, on a section when named (its row clicked in the
    list from 480 px, or chosen from the band's menu below)."""
    w = Wizard(page, server, width, 720)
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    if section:
        if width < 480:
            w.page.click("#cfg-menu-btn")
            w.page.click(f"#cfg-menu [data-section='{section}']")
        else:
            w.page.click(f"#cfg-nav [data-section='{section}']")
    return w


def saves(server):
    return [json.loads(body) for (method, path, body) in server.bodies if method == "PUT" and path.startswith("/api/configuration")]


@pytest.mark.parametrize("width", [320, 640])
def test_a_filaments_section_renames_and_asks_before_removing(page, kept_server, width):
    w = opened(page, kept_server, width, "filament_dpetg")
    w.page.wait_for_selector("#cfg-body .cfg-filament")
    if width >= 480:
        listed = w.page.locator("#cfg-nav").inner_text().split("\n")
        assert listed[listed.index("FILAMENTS") + 1:listed.index("Add a filament")] == ["G-Flex PETG", "PETG", "PLA"]
    body = w.page.locator("#cfg-body").inner_text()
    for expected in ["Profiles", "Structural", "Add a profile", "This filament", "From PenguinSlicer's catalog", "Generic PETG", "Remove this filament"]:
        assert expected in body
    assert w.page.locator("#cfg-save").is_disabled()
    assert no_sideways_scroll(w.page) == []
    w.page.fill("#cfg-filament-name", "PLA")
    w.page.wait_for_selector("#cfg-body .cfg-bad:text('Another filament is already named PLA.')")
    assert w.page.locator("#cfg-save").is_disabled()
    w.page.fill("#cfg-filament-name", "Black PETG")
    w.until("return !document.querySelector('#cfg-save').disabled;")
    w.page.click("#cfg-save")
    w.page.wait_for_selector("#config [role=status]:has-text('Renamed the filament PETG to Black PETG.')")
    assert saves(kept_server)[-1]["differences"]["filaments"]["changed"] == [{"id": "dpetg", "name": "Black PETG"}]
    menu = "#cfg-nav" if width >= 480 else "#cfg-menu-btn"
    assert "Black PETG" in w.page.locator(menu).inner_text()
    # Remove asks in place of the foot, naming every profile
    w.page.click("#config .cfg-rm")
    w.page.wait_for_selector("#config .cfg-confirm:has-text('Remove Black PETG and its profiles Structural, Pulley, Mount and Draft?')")
    assert w.page.locator("#cfg-save").count() == 0
    w.page.click("#config [data-confirm=no]")
    w.page.wait_for_selector("#cfg-save")
    assert no_sideways_scroll(w.page) == []


@pytest.mark.parametrize("width", [320, 640])
def test_add_a_filament_adds_the_ticked_rows_in_one_save_and_opens_the_first(page, kept_server, width):
    w = opened(page, kept_server, width, "add_filament")
    w.page.wait_for_selector("#cfg-body .cfg-result")
    text = w.page.locator("#config").inner_text()
    assert "Filaments from PenguinSlicer's catalog, for" in text
    assert w.page.locator("#cfg-task-button").is_disabled()
    assert no_sideways_scroll(w.page) == []
    w.page.fill("#cfg-body input[type=search]", "pla")
    w.page.wait_for_selector("#cfg-body .cfg-count:has-text('shown.')")
    w.page.locator("#cfg-body .cfg-result", has_text="Generic PLA").locator("input").check()
    w.page.fill("#cfg-body input[type=search]", "")
    w.page.locator("#cfg-body .cfg-result", has_text="Bambu PETG HF").locator("input").check()
    w.until("return !document.querySelector('#cfg-task-button').disabled;")
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#config [role=status]:has-text('Added the filament Bambu PETG HF, with the profile Standard. "
                             "Added the filament Generic PLA, with the profile Standard.')")
    [save] = saves(kept_server)
    added = save["differences"]["filaments"]["added"]
    assert [(f["name"], f["catalog_filament"], [p["name"] for p in f["profiles"]]) for f in added] == [
        ("Bambu PETG HF", "Bambu PETG HF", ["Standard"]), ("Generic PLA", "Generic PLA", ["Standard"])]
    # the first new filament's section is open, and the offered list was asked once
    w.page.wait_for_selector("#cfg-body .cfg-filament")
    assert w.page.locator("#cfg-filament-name").input_value() == "Bambu PETG HF"
    assert sum(1 for (m, p, _) in kept_server.bodies if p == "/api/catalog/offered") <= 1
    assert no_sideways_scroll(w.page) == []


def test_leaving_add_a_filament_with_a_box_ticked_asks_first(page, kept_server):
    w = opened(page, kept_server, 640, "add_filament")
    w.page.wait_for_selector("#cfg-body .cfg-result")
    w.page.locator("#cfg-body .cfg-result input").first.check()
    w.page.click("#cfg-nav [data-section='printers']")
    w.page.wait_for_selector("#config .cfg-ask:has-text('Leave Add a filament? What you ticked is not kept.')")
    w.page.click("#config [data-ask=leave]")
    w.page.wait_for_selector("#cfg-body .cfg-conn, #cfg-body .cfg-download")
