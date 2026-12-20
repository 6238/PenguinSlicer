"""A profile's screen, its advanced settings and Add a profile in Chromium, inside the configuration
area (profiles an Onshape group makes for itself, "A profile's screen and its advanced settings"):
what only the real frame, the real page's wiring and a browser show. A profile opens from its
filament's section, one step below it, titled by its name over "Profile of" its filament; Edit
advanced settings puts the tabs' sections in the list's place from 480 px and in the band's menu
below it, with advanced settings' own rows: a setting kept for each flow as two fields, layer height
read-only, a figure past the table's bound refused in the row, a change marked and counted with
"Changes not saved" in the foot, and the frame's Save writing it into the differences; Add a profile
adds by one save and opens the new profile; Remove this profile asks in place of the foot. Every
sentence and rule is tested on Node (tests/profiles-*.test.js); this file shows the screens and the
frame (unit 2W1's area, unit 3A's wiring) agree against a front server that keeps the
configuration."""
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.test_panel import no_sideways_scroll


@pytest.fixture
def kept_server():
    with FakeFrontServer(DIST, keeps_configuration=True) as server:
        yield server


def on_profile(page, server, width, profile="dpetgstruct"):
    """The wizard at `width` with the area open on PETG's section, then on one of its profiles."""
    w = Wizard(page, server, width, 720)
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-section='filament_dpetg']")
    else:
        w.page.click("#cfg-nav [data-section='filament_dpetg']")
    w.page.click(f"#cfg-body .cfg-row[data-profile='{profile}']")
    w.page.wait_for_selector("#cfg-profile-name")
    return w


def saves(server):
    return [json.loads(body) for (method, path, body) in server.bodies if method == "PUT" and path.startswith("/api/configuration")]


def structural_change(save):
    [petg] = [c for c in save["differences"]["filaments"]["changed"] if c["id"] == "dpetg"]
    [entry] = [c for c in petg["profiles"]["changed"] if c["id"] == "dpetgstruct"]
    return entry


def choose_group(w, width, group):
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click(f"#cfg-menu [data-group='{group}']")
    else:
        w.page.click(f"#cfg-nav [data-group='{group}']")


@pytest.mark.parametrize("width", [320, 640])
def test_a_profiles_advanced_settings_change_a_flows_value_and_save_it(page, kept_server, width):
    w = on_profile(page, kept_server, width)
    text = w.page.locator("#config").inner_text()
    for expected in ["Structural", "Profile of PETG", "Name", "What it is for", "Layers", "What it changes", "Edit advanced settings",
                     "For example, on ", "Remove this profile"]:
        assert expected in text
    assert w.page.locator("#config .cfg-back:visible").inner_text() == "‹ PETG"
    assert no_sideways_scroll(w.page) == []

    w.page.click("#cfg-profile-advanced")
    w.page.wait_for_selector("#padv-kind-filament")
    # the title, then its line naming the profile and its filament, at either width
    lines = [t for t in w.page.locator("#config").inner_text().split("\n") if t.strip()]
    assert lines[lines.index("Advanced settings") + 1] == "Profile Structural of PETG"
    assert w.page.locator("#config .cfg-back:visible").inner_text() == "‹ Structural"
    if width >= 480:
        # the tabs' sections stand in the list's place, the area's sections gone
        assert w.page.locator("#cfg-nav [data-group]").count() > 0
        assert w.page.locator("#cfg-nav [data-section]").count() == 0
    # layer height follows the nozzle and the layers: Orca's value, no control
    assert w.page.locator("#padv-layer_height").evaluate("e => e.tagName") == "SPAN"

    choose_group(w, width, "filament:Filament")
    high = "#padv-nozzle_temperature-high_flow"
    w.page.wait_for_selector(high)
    assert w.page.locator("#padv-nozzle_temperature-standard").count() == 1
    assert w.page.locator("#cfg-save").is_disabled()
    # a figure past the table's bound is refused in the row, and changes nothing
    w.page.fill(high, "2400")
    w.page.press(high, "Tab")
    w.page.wait_for_selector("#padv-row-nozzle_temperature .bad:has-text('must be at most 350, not 2400.')")
    assert w.page.locator("#cfg-save").is_disabled()
    w.page.fill(high, "260")
    w.page.press(high, "Tab")
    w.page.wait_for_selector("#padv-row-nozzle_temperature.changed")
    assert w.page.locator("#padv-row-nozzle_temperature .bad").count() == 0
    assert "Orca's value" in w.page.locator("#padv-row-nozzle_temperature .was").inner_text()
    assert w.page.locator("#padv-kind-filament").inner_text() == "Filament · 1 changed"
    assert w.page.locator("#config .cfg-dirty").inner_text() == "Changes not saved"
    if width >= 480:
        assert w.page.locator("#cfg-nav [data-group='filament:Filament'] .cfg-n").inner_text() == "1"
    assert no_sideways_scroll(w.page) == []

    w.until("return !document.querySelector('#cfg-save').disabled;")
    w.page.click("#cfg-save")
    w.page.wait_for_selector("#config [role=status]:has-text('Changed the settings of Structural of PETG.')")
    assert structural_change(saves(kept_server)[-1])["filament_overrides"] == {"nozzle_temperature": {"high_flow": "260"}}
    # saved: the advanced settings stay, nothing left to save; back to the profile, which lists it
    w.page.wait_for_selector(f"{high}.differs")
    assert w.page.locator("#cfg-save").is_disabled()
    w.page.locator("#config .cfg-back:visible").click()
    w.page.wait_for_selector("#cfg-profile-name")
    assert "260 °C on a High Flow nozzle" in w.page.locator("#cfg-body .cfg-changes").inner_text()


def test_back_from_advanced_settings_with_changes_keeps_the_form(page, kept_server):
    """The spec: the advanced settings' back button keeps what changed, so the profile's foot reads
    Changes not saved; leaving the profile's screen then asks."""
    w = on_profile(page, kept_server, 640)
    w.page.fill("#cfg-profile-name", "Strong")
    w.page.click("#cfg-profile-advanced")
    w.page.wait_for_selector("#padv-kind-filament")
    # the move to the advanced settings asked nothing, and the name typed is still not saved there
    assert w.page.locator("#config .cfg-ask").count() == 0
    assert w.page.locator("#config .cfg-dirty").inner_text() == "Changes not saved"
    w.page.locator("#config .cfg-back:visible").click()
    w.page.wait_for_selector("#cfg-profile-name")
    assert w.page.locator("#config .cfg-ask").count() == 0
    assert w.page.locator("#cfg-profile-name").input_value() == "Strong"
    assert w.page.locator("#config .cfg-dirty").inner_text() == "Changes not saved"
    w.page.locator("#config .cfg-back:visible").click()
    w.page.wait_for_selector("#config .cfg-ask:has-text('Structural of PETG has changes that are not saved.')")


def test_add_a_profile_adds_it_in_one_save_and_opens_it(page, kept_server):
    w = Wizard(page, kept_server, 640, 720)
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    w.page.click("#cfg-nav [data-section='filament_dpetg']")
    w.page.click("#cfg-body button:text-is('Add a profile')")
    w.page.wait_for_selector("#cfg-add-profile-name")
    assert "A new profile of PETG" in w.page.locator("#config .cfg-kind").inner_text()
    assert w.page.locator("#cfg-task-button").inner_text() == "Add profile"
    assert w.page.locator("#cfg-task-button").is_disabled()
    w.page.fill("#cfg-add-profile-name", "Quiet")
    w.page.fill("#cfg-add-profile-purpose", "Less noise")
    w.page.select_option("#cfg-add-profile-from", "dpetgpulley")
    assert "starts with the layers and changes of Pulley" in w.page.locator("#cfg-body").inner_text()
    w.until("return !document.querySelector('#cfg-task-button').disabled;")
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#config [role=status]:has-text('Added the profile Quiet of PETG.')")
    w.page.wait_for_selector("#cfg-profile-name")
    assert w.page.locator("#cfg-profile-name").input_value() == "Quiet"
    [petg] = [c for c in saves(kept_server)[-1]["differences"]["filaments"]["changed"] if c["id"] == "dpetg"]
    [added] = petg["profiles"]["added"]
    assert (added["name"], added["purpose"]) == ("Quiet", "Less noise")
    assert no_sideways_scroll(w.page) == []


def test_remove_this_profile_asks_in_place_of_the_foot_and_removes_it(page, kept_server):
    w = on_profile(page, kept_server, 640, "dpetgpulley")
    w.page.click("#config .cfg-rm")
    w.page.wait_for_selector("#config .cfg-confirm:has-text('Remove Pulley from PETG? Parts set to print with it change to Structural, "
                             "the first profile of PETG.')")
    assert w.page.locator("#cfg-save").count() == 0
    w.page.click("#config [data-confirm=yes]")
    w.page.wait_for_selector("#config [role=status]:has-text('Removed the profile Pulley of PETG.')")
    w.page.wait_for_selector("#cfg-body .cfg-filament")
    assert w.page.locator("#cfg-body .cfg-row[data-profile='dpetgpulley']").count() == 0
    [petg] = [c for c in saves(kept_server)[-1]["differences"]["filaments"]["changed"] if c["id"] == "dpetg"]
    assert petg["profiles"]["removed"] == ["dpetgpulley"]
