"""A walk through stage 3 before other Onshape groups in Chromium, against the fake front server that
keeps the Onshape group's configuration (unit 3J): a filament added from the catalog, a profile
added to it with its Layers, one print setting and one filament setting changed, that profile chosen
on the Settings step and sliced with (the plate configuration carrying `filament_overrides`), another
user's change to the profile read while the parts are sliced (the line "The configuration changed
after these parts were sliced." with Slice again on the result), an earlier configuration put back
from History, and an entry downloaded.

What it shows that no unit's own test can: the stage 3 screens agree with each other through the
saved configuration, each reading what another wrote (Add a filament's filament on a filament's
section, a profile's screen and advanced settings writing what the Settings step offers and the
plate configuration sends, History putting back what the profile's screen saved). The user's own
save is taken at once (the editing design's "A plate that is open"), so the waiting line is
reached by another user's save. Time is the page's fake clock."""
import copy
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer, progress_event, stream, version_event
from tests_browser.test_parts_step import choose, no_sideways_scroll
from tests_browser.test_preview_step import EVENTS, PARTS, submissions
from tests_browser.test_result_send import done


@pytest.fixture
def kept_server():
    with FakeFrontServer(DIST, keeps_configuration=True) as server:
        yield server


def sliced(server):
    server.script("GET", EVENTS, stream(version_event(server.version), progress_event(done())))


def saves(server):
    return [json.loads(b) for m, p, b in server.bodies if m == "PUT" and p.split("?")[0] == "/api/configuration"]


def status(w, text):
    w.page.wait_for_selector(f"#config [role=status]:has-text(\"{text}\")")


def open_section(w, section):
    w.page.click(f"#cfg-nav [data-section='{section}']")


def test_a_filament_and_its_profile_made_in_the_area_are_sliced_with_changed_put_back_and_downloaded(page, kept_server):
    w = Wizard(page, kept_server, 640, 720)
    w.page.check("#upload-units input[value=mm]")
    choose(w, ("Bracket.stl", (PARTS / "bracket.stl").read_bytes()), ("Spacer.stl", (PARTS / "spacer.stl").read_bytes()))
    w.until("return wizard.parts.rows().length === 2 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")

    # ---- Add a filament: Generic PETG from the catalog, in one save, its section opened
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    open_section(w, "add_filament")
    w.page.locator("#cfg-body .cfg-result", has_text="Generic PETG").locator("input").check()
    w.page.click("#cfg-task-button")
    status(w, "Added the filament Generic PETG, with the profile Standard.")
    w.page.wait_for_selector("#cfg-body .cfg-filament")
    [added] = saves(kept_server)[-1]["differences"]["filaments"]["added"]
    filament = added["id"]
    assert w.page.locator("#cfg-filament-name").input_value() == "Generic PETG"

    # ---- Add a profile to it, then its Layers, a print setting and a filament setting
    w.page.click("#cfg-body button:text-is('Add a profile')")
    w.page.fill("#cfg-add-profile-name", "Strong")
    w.page.fill("#cfg-add-profile-purpose", "Stiff parts")
    w.until("return !document.querySelector('#cfg-task-button').disabled;")
    w.page.click("#cfg-task-button")
    status(w, "Added the profile Strong of Generic PETG.")
    w.page.wait_for_selector("#cfg-profile-name")
    [entry] = [f for f in saves(kept_server)[-1]["differences"]["filaments"]["added"] if f["id"] == filament]
    [profile] = [p for p in entry["profiles"] if p["name"] == "Strong"]
    profile = profile["id"]
    w.page.select_option("#cfg-profile-layers", "thin")
    w.page.click("#cfg-profile-advanced")
    w.page.wait_for_selector("#padv-kind-filament")
    w.page.click("#cfg-nav [data-group='print:Strength']")
    w.page.fill("#padv-wall_loops", "6")
    w.page.press("#padv-wall_loops", "Tab")
    w.page.wait_for_selector("#padv-row-wall_loops.changed")
    w.page.click("#cfg-nav [data-group='filament:Filament']")
    w.page.fill("#padv-nozzle_temperature-high_flow", "260")
    w.page.press("#padv-nozzle_temperature-high_flow", "Tab")
    w.page.wait_for_selector("#padv-row-nozzle_temperature.changed")
    # back to the profile with every change kept, then one Save
    w.page.locator("#config .cfg-back:visible").click()
    w.page.wait_for_selector("#cfg-profile-name")
    assert w.page.locator("#config .cfg-dirty").inner_text() == "Changes not saved"
    assert w.page.locator("#cfg-profile-layers").input_value() == "thin"
    w.page.click("#cfg-save")
    w.page.wait_for_selector("#config [role=status]")
    [entry] = [f for f in saves(kept_server)[-1]["differences"]["filaments"]["added"] if f["id"] == filament]
    [strong] = [p for p in entry["profiles"] if p["id"] == profile]
    assert (strong["layers"], strong["overrides"]["wall_loops"], strong["filament_overrides"]) == \
        ("thin", "6", {"nozzle_temperature": {"high_flow": "260"}})
    w.page.click("#cfg-close")
    w.page.wait_for_selector("#config", state="hidden")

    # ---- the Settings step offers it; the slice carries its changes
    w.page.click("#stepbar li[data-step=settings]")
    w.until("return document.querySelectorAll('#p-filament ~ .pick-list .pick-item').length > 0;")
    w.page.click("#p-filament")
    w.page.locator("#p-filament ~ .pick-list .pick-item", has_text="Generic PETG").first.click()
    w.page.select_option("#p-profile", label="Strong")
    w.until("return wizard.store.get().plate.profile === 'Strong' && wizard.store.get().plate.filament === 'Generic PETG';")
    assert "Generic PETG · Strong" in w.page.locator("#wiz-summary").inner_text()
    w.page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 2 "
            "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    w.run("await wizard.layout.idle();")
    sliced(kept_server)
    w.page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done';")
    [first] = submissions(kept_server)
    assert (first["config_filament_id"], first["config_profile_id"]) == (filament, profile)
    assert first["filament_overrides"] == {"nozzle_temperature": "260"}
    assert first["overrides"]["wall_loops"] == "6"
    thin = w.run(f"return wizard.store.get().configuration.filaments.find((f) => f.id === '{filament}').profiles.find((p) => p.id === '{profile}').process;")
    assert thin and first["process"] == thin

    # ---- another user changes the profile while the parts are sliced: the line, then Slice again
    theirs = copy.deepcopy(kept_server.kept.differences)
    theirs.pop("saved", None)
    [mine] = [f for f in theirs["filaments"]["added"] if f["id"] == filament]
    [mine_profile] = [p for p in mine["profiles"] if p["id"] == profile]
    mine_profile["overrides"]["wall_loops"] = "7"
    kept_server.save_first(theirs, by="Sam Rivera")
    w.run("await wizard.panel.reloadConfiguration();")
    w.page.wait_for_selector("#preview-stats .config-changed")
    assert w.page.locator("#preview-stats .config-changed").inner_text() == \
        "The configuration changed after these parts were sliced. Slice again"
    assert len(submissions(kept_server)) == 1, "the sliced file stays while the newer configuration waits"
    sliced(kept_server)
    w.page.click("#preview-stats .config-slice-again")
    w.until("return wizard.slicing.model().kind === 'done' && wizard.store.get().configurationWaiting === null;")
    second = submissions(kept_server)[1]
    assert second["overrides"]["wall_loops"] == "7"
    assert second["filament_overrides"] == {"nozzle_temperature": "260"}

    # ---- History: the configuration as the user's own last save put back, then an entry downloaded
    sliced(kept_server)
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    open_section(w, "history")
    w.page.wait_for_selector("#cfg-body .cfg-entry")
    entries = w.page.locator("#cfg-body .cfg-entry")
    assert entries.first.inner_text().startswith("Sam Rivera")
    mine_entry = entries.nth(1)
    mine_entry.locator("[data-act=put-back]").click()
    mine_entry.locator(".cfg-put-back [data-act=yes]").click()
    w.page.wait_for_selector("#config .cfg-top .msg >> text=Put back this Onshape group")
    put = saves(kept_server)[-1]
    assert put["put_back"]
    [entry] = [f for f in put["differences"]["filaments"]["added"] if f["id"] == filament]
    assert [p for p in entry["profiles"] if p["id"] == profile][0]["overrides"]["wall_loops"] == "6"
    # the user's own save taken at once: the plate slices again with the profile put back
    w.until("return wizard.store.get().configurationWaiting === null && "
            f"wizard.store.get().configuration.filaments.find((f) => f.id === '{filament}').profiles.find((p) => p.id === '{profile}').overrides.wall_loops === '6';")
    with w.page.expect_download() as got:
        w.page.locator("#cfg-body .cfg-entry").first.locator("[data-act=download]").click()
    saved = json.loads(open(got.value.path(), encoding="utf-8").read())
    assert saved["kind"] == "penguinslicer_configuration"
    assert no_sideways_scroll(w.page) == []
    w.page.click("#cfg-close")
    w.until("return wizard.slicing.model().kind === 'done' && wizard.store.get().sliced;")
    third = submissions(kept_server)[-1]
    assert len(submissions(kept_server)) == 3 and third["overrides"]["wall_loops"] == "6"
    assert w.problems == []
