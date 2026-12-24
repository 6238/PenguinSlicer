"""The History section in Chromium (the editing design's "The history"; unit 3W4), for what only a real
browser shows: Download is a real download through the plain link, named as the History says it was
saved; a file chosen through the real file input is read by the browser, previewed, put back with
`from_file` and shown in the area's green message, and the press writes the page line
config_file_chosen through the page's reports; and each of unit 3W4's screens, reached as the look
target and the navigation test reach them, holds no sideways scroll and no error on the page. What
each screen says, and every refusal, is tested on Node (tests/history.test.js,
tests/history-file.test.js). Time is the page's fake clock."""
import json

import pytest

from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import FakeFrontServer
from tests_browser.look_configuration_3W4 import FIRST, GROUP, OWN_FILE, choose_file, history, history_put_back
from tests_browser.test_panel import no_sideways_scroll


@pytest.fixture
def printer_server():
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


def test_download_saves_the_entrys_file_under_the_name_the_history_shows(page, printer_server):
    w = Wizard(page, printer_server, 640, 720)
    history(w, 640)
    with w.page.expect_response(lambda r: r.url.split("?")[0].endswith("/api/reports/failure")), \
            w.page.expect_download() as got:
        w.page.click(f"#cfg-body [data-entry={FIRST}] [data-act=download]")
    name = got.value.suggested_filename
    assert name == f"penguinslicer-{GROUP}-2026-12-16.json"
    assert w.page.locator(f"#cfg-body [data-entry={FIRST}] .cfg-saved").inner_text() == f"Saved {name} to this computer."
    assert json.loads(open(got.value.path(), encoding="utf-8").read())["entry"] == FIRST
    # the press's page line, sent through the page's reports (answered above), with the entry's id alone
    lines = [json.loads(b) for m, p, b in printer_server.bodies if p == "/api/reports/failure"]
    downloaded = [{k: v for k, v in line.items() if k in ("what", "entry")} for line in lines
                  if line.get("what") == "config_history_downloaded"]
    assert downloaded == [{"what": "config_history_downloaded", "entry": FIRST}]
    assert w.problems == []


def test_a_file_chosen_through_the_file_input_is_put_back_and_its_press_written(page, printer_server):
    w = Wizard(page, printer_server, 640, 720)
    history(w, 640)
    choose_file(w, "penguinslicer-6238-2026-12-15.json", json.dumps(OWN_FILE).encode())
    w.page.wait_for_selector("#cfg-body .cfg-fromfile [data-act=yes]")
    assert "holds the configuration of 6238 (Popcorn Penguins)" in w.page.locator("#cfg-body .cfg-fromfile").inner_text()
    w.page.click("#cfg-body .cfg-fromfile [data-act=yes]")
    w.page.wait_for_selector("#cfg-body .cfg-top .msg")
    assert w.page.locator("#cfg-body .cfg-top .msg").inner_text().strip() == \
        "Put back this Onshape group's changes from the file penguinslicer-6238-2026-12-15.json."
    saves = [json.loads(b) for m, p, b in printer_server.bodies if m == "PUT" and p.split("?")[0] == "/api/configuration"]
    assert saves[-1]["from_file"]["file_name"] == "penguinslicer-6238-2026-12-15.json"
    bodies = printer_server.until_body(lambda m, p, b: p == "/api/reports/failure" and b"config_file_chosen" in b)
    lines = [json.loads(b) for m, p, b in bodies if p == "/api/reports/failure"]
    chosen = [line for line in lines if line.get("what") == "config_file_chosen"]
    assert [(c["chooser"], c["file_read"], c["file_bytes"]) for c in chosen] == \
        [("file", "configuration", len(json.dumps(OWN_FILE).encode()))]
    assert w.problems == []


def test_a_save_in_a_filaments_section_after_put_back_is_based_on_the_put_back(page, printer_server):
    """The History saves with its own request and has the area read again; the filament's form, the
    area's own save, then meets no 409 naming the user's own Put back."""
    w = Wizard(page, printer_server, 640, 720)
    history_put_back(w, 640)
    w.page.click(f"#cfg-body [data-entry={FIRST}] .cfg-put-back [data-act=yes]")
    w.page.wait_for_selector("#cfg-body .cfg-top .msg >> text=Put back this Onshape group")
    w.answered()                         # the area's own reading of what was put back
    w.page.click("#cfg-nav [data-section=filament_dpetg]")
    w.page.wait_for_selector("#cfg-filament-name")
    assert w.page.locator("#cfg-filament-name").input_value() == "Black PETG"
    w.page.fill("#cfg-filament-name", "Orange PETG")
    w.until("return !document.querySelector('#cfg-save').disabled;")
    w.page.click("#cfg-save")
    w.page.wait_for_selector("#config [role=status]:has-text('Renamed the filament Black PETG to Orange PETG.')")
    puts = [json.loads(b) for m, p, b in printer_server.bodies if m == "PUT" and p.split("?")[0] == "/api/configuration"]
    assert [("put_back" in s) for s in puts] == [True, False]
    assert w.page.locator("#config .msg.warn").count() == 0
    assert w.problems == []


def test_the_history_is_reached_by_the_bands_menu_at_320_px_with_no_sideways_scroll(page, printer_server):
    """By the band's menu, below 480 px; each screen of the History at 320 px, among the other
    widths, is test_config_area_navigation.py's (`test_every_stage_3_screen_holds_the_six_rules`)."""
    w = Wizard(page, printer_server, 320, 720)
    history(w, 320)
    assert no_sideways_scroll(w.page) == []
    assert w.problems == []
