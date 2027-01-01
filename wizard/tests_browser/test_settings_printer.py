"""The Settings step's printer and nozzle in Chromium (unit 2W3; several printers' details, "Which
printer a plate starts on (the wizard)"): the menus in the order Printer, Nozzle, Build plate, Filament,
Profile; the Printer menu's headings; a printer chosen from the wizard's own menu of rows with its fitted nozzle marked and
chosen; the summary's third line following each choice; Printer type with no supported printer;
a printer type no filament fits, with its sentence holding Next; the quiet line; and the Layout
step's figures for the printer type chosen. The printers list is set in the page's store, as the
printers list of the Send step's unit fills it. What the menus' rows hold, case by case, is
tests/settings-choice.test.js's; this file shows that the step draws them and that a press reaches
the plate. Time is the page's fake clock; each wait is on an event."""
import json

import pytest

from tests_browser.fake_front_server import built_in_default_answer

HF6 = {"diameter_mm": 0.6, "flow": "high_flow"}
STD4 = {"diameter_mm": 0.4, "flow": "standard"}
ONLY_ME, POPCORN = "5f0c2a9e1b7d4c3a8e6f1234", "61a9c0d2e4b7f80012345678"      # configurations of me.json
X1C = {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}


def printer(pid, name, **more):
    return {"id": pid, "name": name, "state": "free", "current": None, "model": "Bambu Lab H2S", "model_standing": "seen",
            "nozzle": HF6, "nozzles": [HF6, STD4], **more}


def printers(*listed):
    return {"printers": list(listed), "connectors": [], "additions": [], "removed": [], "answeredAt": 0}


@pytest.fixture
def step(front_server, wizard):
    """The page on the Settings step, with a printers list and printer types for download."""
    def open_at(width=320, listed=None, downloads=()):
        answer = built_in_default_answer()
        answer["configuration"]["download_printers"] = list(downloads)
        front_server.configuration_new = answer
        w = wizard(width)
        w.set({"step": "settings"})
        if listed is not None:
            w.set({"printers": printers(*listed)})
        w.until("return document.querySelectorAll('#p-filament ~ .pick-list .pick-item').length > 0;")
        return w
    return open_at


def summary(w):
    return w.page.locator("#wiz-summary .sum-line").all_inner_texts()


def pick(page, menu, text):
    page.click(menu)
    page.locator(f"{menu} ~ .pick-list .pick-item", has_text=text).first.click()


def rows(page, menu):
    """Each row of a menu, open or closed: its label and state, then " / " and its line."""
    return page.locator(f"{menu} ~ .pick-list .pick-item").evaluate_all(
        "items => items.map((i) => [i.querySelector('.pick-top').textContent, i.querySelector('.pick-line')?.textContent].filter(Boolean).join(' / '))")


@pytest.mark.parametrize("px", [320, 640])
def test_the_menus_stand_in_the_order_printer_nozzle_filament_profile_and_the_summary_names_the_printer(step, px):
    w = step(px, [printer("p1", "Shop H2S"), printer("p2", "Spare H2S", nozzle=STD4)])
    tops = [w.page.locator(m).bounding_box()["y"] for m in ("#p-printer", "#p-nozzle", "#p-build-plate", "#p-filament", "#p-profile")]
    assert tops == sorted(tops)
    w.until("return document.querySelector('#wiz-summary .sum-target') !== null;")
    assert summary(w)[2] == "Shop H2S · 0.6 mm High Flow nozzle · Textured PEI"
    width = w.page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert width
    assert w.problems == []


def test_a_printer_chosen_takes_its_fitted_nozzle_marked_on_it_now_and_the_choice_is_kept(step):
    w = step(320, [printer("p1", "Shop H2S"), printer("p2", "Spare H2S", nozzle=STD4)])
    page = w.page
    assert rows(page, "#p-printer") == ["Shop H2S / Free · 0.6 mm High Flow nozzle", "Spare H2S / Free · 0.4 mm standard nozzle"]
    pick(page, "#p-printer", "Spare H2S")
    w.until("return document.querySelector('#p-printer .pick-label').textContent === 'Spare H2S';")
    assert page.locator("#p-nozzle .pick-label").inner_text() == "0.4 mm standard"
    assert rows(page, "#p-nozzle") == ["0.6 mm High Flow", "0.4 mm standard · on Spare H2S now"]
    assert summary(w)[2] == "Spare H2S · 0.4 mm standard nozzle · Textured PEI"
    pick(page, "#p-nozzle", "0.6 mm High Flow")
    w.until("return document.querySelector('#wiz-summary .sum-target').textContent === 'Spare H2S · 0.6 mm High Flow nozzle · Textured PEI';")
    kept = w.run("return wizard.storage.plateTarget();")
    assert kept["target"] == {"printer": "p2", "name": "Spare H2S", "model": "Bambu Lab H2S"}
    assert kept["nozzle"] == HF6
    assert w.problems == []


def test_a_build_plate_chosen_is_in_the_summary_and_kept_with_the_plate(step):
    w = step(320, [printer("p1", "Shop H2S")])
    pick(w.page, "#p-build-plate", "Cool SuperTack")
    w.until("return document.querySelector('#wiz-summary .sum-target').textContent === 'Shop H2S · 0.6 mm High Flow nozzle · Cool SuperTack';")
    assert w.page.locator("#p-build-plate .pick-label").inner_text() == "Cool SuperTack"
    assert w.run("return wizard.storage.buildPlate();") == "supertack_plate"
    assert w.problems == []


def test_with_no_printer_the_field_is_printer_type_with_its_line(step):
    w = step(320, [])
    page = w.page
    assert page.locator("#p-printer-field > span").inner_text() == "Printer type"
    assert page.locator("#p-printer-line").inner_text() == "For a download. You have no printer yet."
    assert [r.split(" / ")[0] for r in rows(page, "#p-printer")] == ["Bambu Lab A1", "Bambu Lab H2S", "Bambu Lab X1 Carbon"]
    assert summary(w)[2] == "Bambu Lab H2S · 0.6 mm High Flow nozzle · Textured PEI"


def test_one_printer_is_a_plain_line_and_the_quiet_line_names_the_orca_print_settings(step):
    w = step(320, [printer("p1", "Shop H2S")])
    page = w.page
    assert page.locator("#p-printer-plain").inner_text() == "Shop H2S"
    assert page.locator("#p-printer").is_hidden()
    assert page.locator("#p-orca-line").inner_text() == "Print settings: Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes."


@pytest.mark.parametrize("px", [320, 640])
def test_the_printer_menu_has_a_heading_over_each_configurations_printers_and_none_is_greyed(step, px):
    w = step(px, [printer("p1", "Home P1S", configuration=ONLY_ME), printer("p2", "Shop H2S", configuration=POPCORN)], downloads=[X1C])
    page = w.page
    w.until("return document.querySelectorAll('#p-printer ~ .pick-list .pick-item').length === 3;")
    assert page.locator("#p-printer ~ .pick-list .pick-head").evaluate_all("e => e.map((h) => h.textContent)") == ["Only me", "6238 (Popcorn Penguins)"]
    assert rows(page, "#p-printer")[-1] == "Bambu Lab X1 Carbon / For download"
    assert page.locator("#p-printer ~ .pick-list .pick-item.off").count() == 0
    page.click("#p-printer")
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    # a printer of another configuration: that configuration is read and comes into use
    page.locator("#p-printer ~ .pick-list .pick-item", has_text="Shop H2S").click()
    w.until("return wizard.store.get().configurationOf === arg && wizard.store.get().group === arg;", POPCORN)
    assert w.problems == []


def test_a_printer_type_no_filament_fits_greys_every_filament_holds_next_and_the_layout_follows_its_size(step):
    w = step(320, [])
    page = w.page
    pick(page, "#p-printer", "Bambu Lab X1 Carbon")
    w.until("return !document.querySelector('#p-settings-held').hidden;")
    assert page.locator("#p-settings-held").text_content() == (
        "⚠None of the filaments in this configuration fits Bambu Lab X1 Carbon. Add one with Add a filament in the configuration.")
    assert page.locator("#btn-next").is_disabled()
    page.click("#p-filament")
    assert all("Not for this printer" in r for r in rows(page, "#p-filament"))
    # the panel's tooltips take the title as data-tip (panel/tooltips.js)
    first = page.locator("#p-filament ~ .pick-list .pick-item.off").first
    assert (first.get_attribute("data-tip") or first.get_attribute("title")) == "Generic PETG cannot be printed on a Bambu Lab X1 Carbon."
    page.click("#p-filament")
    w.answered()                       # the printer type's plate, which an empty Layout step in sight is not told of
    w.set({"step": "layout"})
    w.until("return document.querySelector('#layout-info').textContent.startsWith('256');")
    assert page.locator("#layout-info").inner_text().startswith("256 × 256 mm, up to 250 mm tall, ")
    assert summary(w)[2] == "Bambu Lab X1 Carbon · 0.4 mm standard nozzle · Textured PEI"
    assert json.dumps(w.problems) == "[]"
