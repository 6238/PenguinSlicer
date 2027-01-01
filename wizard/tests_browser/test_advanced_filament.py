"""Advanced settings' two tabs, the Filament tab and Save as profile, in Chromium (unit 3W2;
profiles an Onshape group makes for itself, "Advanced settings" and "Save as profile"): what only
the drawn page shows, over the fake front server keeping the configuration. The rules themselves
(the values for a flow, the notes, the save's documents, Save again's cases) are the Node suite's
(tests/advanced-rules.test.js, tests/settings-filament.test.js, tests/save-as-profile.test.js); this
file shows that the page draws them and that a press reaches the front server. Time is the page's
fake clock; each wait is on an event."""
import pytest

from tests_browser.test_panel import no_sideways_scroll


@pytest.fixture
def adv(front_server, wizard):
    """The page on the Settings step over the configuration kept (the built-in default, PETG ·
    Structural first), advanced settings open on the tab given."""
    def open_at(width=640, tab="print", differences=None):
        front_server.keep_configuration(differences)
        w = wizard(width)
        w.set({"step": "settings"})
        w.until("return document.querySelectorAll('#p-filament ~ .pick-list .pick-item').length > 0;")
        w.page.click("#btn-advanced:visible, #adv-effect-btn:visible")
        w.page.wait_for_selector("#advanced:not([hidden])")
        if tab == "filament":
            w.page.click("#adv-kind-filament")
            w.page.wait_for_selector("#advanced .adv-area .adv-row")
        return w
    return open_at


def typed(page, selector, text):
    page.fill(selector, text)
    page.press(selector, "Tab")


def test_the_two_tabs_with_their_counts_and_first_lines_and_the_filament_values(adv, front_server):
    w = adv()
    page = w.page
    assert page.locator(".adv-tab").all_inner_texts() == ["Print settings", "Filament"]
    assert page.locator(".adv-based").inner_text().startswith("Based on ")
    assert page.locator("#adv-save-as").is_disabled()
    page.click("#adv-kind-filament")
    page.wait_for_selector("#adv-row-nozzle_temperature")
    assert page.locator(".adv-based").inner_text() == "Based on Generic PETG"
    # the values the slice service gave for the plate's catalog filament, printer type and flow
    assert [p for p in front_server.requests if p.startswith("/api/filament-values")] == [
        "/api/filament-values?alias=Generic%20PETG&printer=Bambu%20Lab%20H2S%200.6%20nozzle&nozzle_flow=high_flow"]
    assert page.locator("#adv-nozzle_temperature").input_value() == "255"
    typed(page, "#adv-nozzle_temperature", "280")
    page.wait_for_selector("#adv-row-nozzle_temperature.changed")
    assert page.locator("#adv-row-nozzle_temperature .flow-note").inner_text() == (
        "For a High Flow nozzle. Set the standard nozzle's in Structural's advanced settings in the configuration.")
    assert page.locator("#adv-row-nozzle_temperature .temp-note").inner_text() == (
        "280 °C is outside the 220 to 270 °C that Generic PETG recommends.")
    assert page.locator(".adv-tab").all_inner_texts() == ["Print settings", "Filament · 1 changed"]
    assert page.locator("#adv-save-as").is_enabled()
    assert no_sideways_scroll(page) == []
    # the changes box marks the filament setting, and its line opens the Filament tab at it
    page.click("#adv-done")
    assert page.locator("#adv-effect li").all_inner_texts() == ["Filament › Other layers: 280 °C (profile 255 °C) (filament)"]
    page.click("#chg-line-nozzle_temperature")
    page.wait_for_selector("#adv-kind-filament.on")
    assert w.problems == []


def test_a_figure_past_the_ceiling_is_refused_as_typed_and_someone_elses_value_can_be_chosen(adv):
    w = adv(tab="filament")
    page = w.page
    typed(page, "#adv-nozzle_temperature", "2400")
    assert page.locator("#adv-row-nozzle_temperature .bad").inner_text() == "Other layers must be at most 350, not 2400."
    assert w.run("return wizard.settings.changes();") == []
    # Wipe while retracting may be left to the printer's value
    page.click("#adv-tab-Setting-Overrides")
    options = page.locator("#adv-filament_wipe option").all_inner_texts()
    assert options[0] == "Printer's value"
    page.select_option("#adv-filament_wipe", "nil")
    assert {"name": "filament_wipe", "value": "nil"} in w.run("return wizard.settings.changes();")


def test_the_filament_tab_that_cannot_be_read_says_the_services_words_and_offers_nothing_to_change(adv, front_server):
    front_server.filament_values_fail = True
    w = adv()
    w.page.click("#adv-kind-filament")
    w.page.wait_for_selector("#advanced .msg.error")
    assert w.page.locator("#advanced .msg.error .what").inner_text() == "Something went wrong inside PenguinSlicer."
    assert w.page.locator("#advanced .adv-area .adv-row").count() == 0
    # the Print settings tab is as it was
    w.page.click("#adv-kind-print")
    w.page.wait_for_selector("#advanced .adv-area .adv-row")


def test_g_flex_petgs_filament_settings_the_page_does_not_offer_are_listed_under_also_set_by(adv):
    w = adv(width=320)
    page = w.page
    page.click("#adv-done")
    page.click("#p-filament")
    page.locator("#p-filament ~ .pick-list .pick-item", has_text="G-Flex PETG").first.click()
    page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    page.click("#adv-kind-filament")
    page.wait_for_selector("#adv-also-set")
    # (a capital label: its words are read from the text, not as drawn in capitals)
    assert page.locator("#adv-also-set .adv-sub").text_content().strip() == "Also set by Standard"
    assert page.locator("#adv-also-set .adv-row").count() > 0
    assert no_sideways_scroll(page) == []


def test_save_as_profile_saves_a_new_profile_that_the_plate_then_uses(adv, front_server):
    w = adv(tab="filament")
    page = w.page
    typed(page, "#adv-nozzle_temperature", "250")
    page.wait_for_selector("#adv-row-nozzle_temperature.changed")
    page.click("#adv-save-as")
    page.wait_for_selector("#adv-save-dialog:not([hidden])")
    assert page.locator("#adv-save-dialog .sd-choice").all_inner_texts() == ["New profile for PETG", "Replace Structural"]
    assert page.locator("#adv-save-dialog .sd-lines").inner_text() == "Filament settings are saved for a High Flow nozzle."
    assert page.locator("#adv-save-go").is_disabled()
    page.fill("#adv-save-name", "Draft")
    assert page.locator("#adv-save-taken").inner_text() == "PETG already has a profile named Draft. Choose another name."
    # counted in characters as the front server counts them, invisible ones dropped (review N2, N3)
    page.fill("#adv-save-name", "\U0001F9F5" * 41)
    assert page.eval_on_selector("#adv-save-name", "e => [...e.value].length") == 40
    page.fill("#adv-save-name", "Wa\u200brm")
    assert page.input_value("#adv-save-name") == "Warm"
    page.fill("#adv-save-purpose", "a warmer nozzle")
    page.click("#adv-save-go")
    page.wait_for_selector("#advanced .msg.ok")
    # with no printer the configuration in use is Only me: no word of everyone
    assert page.locator("#advanced .msg.ok .what").inner_text() == "Saved Warm for PETG."
    assert page.locator("#adv-save-dialog").count() == 0 or page.locator("#adv-save-dialog").is_hidden()
    w.until("return wizard.store.get().plate.profile === 'Warm' && wizard.settings.changes().length === 0;")
    assert page.locator("#adv-sub").inner_text() == "Warm, no changes"
    petg = next(f for f in front_server.kept.answer()["configuration"]["filaments"] if f["id"] == "dpetg")
    warm = next(p for p in petg["profiles"] if p["name"] == "Warm")
    assert warm["filament_overrides"] == {"nozzle_temperature": {"high_flow": "250"}}
    page.click("#adv-done")
    assert "Warm" in page.locator("#p-profile option").all_inner_texts()
    assert w.problems == []


def test_save_as_profile_after_another_users_save_offers_save_again_and_leave_without_saving(adv, front_server):
    w = adv()
    page = w.page
    page.click("#adv-tab-Strength")
    typed(page, "#adv-wall_loops", "5")
    page.click("#adv-save-as")
    page.wait_for_selector("#adv-save-dialog:not([hidden])")
    page.click("#adv-save-replace")
    w.until("return wizard.api.pending() === 0;")
    front_server.save_first({"format": 2}, by="Sam Rivera")
    page.click("#adv-save-go")
    page.wait_for_selector("#adv-save-dialog .msg.warn")
    assert page.locator("#adv-save-dialog .msg.warn .todo").inner_text() == (
        "Save again to add your change to theirs, or leave without saving.")
    assert page.locator("#adv-save-dialog .msg.warn button").all_inner_texts() == ["Save again", "Leave without saving"]
    page.click("#adv-save-dialog .msg.warn button:has-text('Save again')")
    page.wait_for_selector("#advanced .msg.ok")
    assert page.locator("#advanced .msg.ok .what").inner_text() == "Saved the new settings of Structural."
    structural = next(p for f in front_server.kept.answer()["configuration"]["filaments"] if f["id"] == "dpetg"
                      for p in f["profiles"] if p["id"] == "dpetgstruct")
    assert structural["overrides"]["wall_loops"] == "5"
    # (the browser's own line for the 409 answered to the first save is the conflict, not a problem)
    assert [p for p in w.problems if "409 (Conflict)" not in p] == []


def test_save_as_profile_refused_by_the_slice_services_check_is_a_failure_of_the_service(adv, front_server):
    w = adv(width=320)
    page = w.page
    # (below 480 px every section stands open in the accordion)
    typed(page, "#adv-wall_loops", "5")
    page.click("#adv-save-as")
    page.fill("#adv-save-name", "Thick walls")
    page.fill("#adv-save-purpose", "stronger parts")
    front_server.refuse_configuration("PUT", "/api/configuration", "configuration-invalid.json")
    page.click("#adv-save-go")
    page.wait_for_selector("#adv-save-dialog .msg.error")
    assert page.locator("#adv-save-dialog .msg.error .what").inner_text() == "Something went wrong inside PenguinSlicer."
    # Cancel leaves the changes as they were
    page.click("#adv-save-cancel")
    assert w.run("return wizard.settings.changes();") == [{"name": "wall_loops", "value": "5"}]
    assert no_sideways_scroll(page) == []
