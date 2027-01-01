"""Import from Bambu Studio or Orca Slicer in Chromium: what only a browser shows, a real zip archive
picked through the page's file input, unpacked by the browser's own DecompressionStream, and its filament
and profiles saved through the frame and the front server. Every rule of the reading and the screen is
tested on Node (tests/slicer-import*.test.js)."""
import json

import pytest

from tests_browser import slicer_presets
from tests_browser.conftest import DIST
from tests_browser.fake_front_server import FakeFrontServer, example
from tests_browser.test_config_filaments import opened, saves
from tests_browser.test_panel import no_sideways_scroll


@pytest.fixture
def kept_server():
    with FakeFrontServer(DIST, keeps_configuration=True) as server:
        yield server


def test_a_real_zip_ends_as_a_filament_with_its_profiles_saved(page, kept_server):
    w = opened(page, kept_server, 640, "slicer_import")
    slicer_presets.answer_import(kept_server)
    with w.page.expect_file_chooser() as chooser:
        w.page.click("#cfg-import-open")
    assert chooser.value.is_multiple()
    chooser.value.set_files(slicer_presets.good_files())
    w.page.wait_for_selector("#cfg-body .cfg-import .cfg-result")
    assert no_sideways_scroll(w.page) == []
    assert w.page.locator("#cfg-body .cfg-result input[type=checkbox]:checked").count() == 3
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#config [role=status]:has-text('Added the filament Workshop PETG, with the profiles Strong bracket and Fine cover.')")
    assert w.page.locator("#cfg-filament-name").input_value() == "Workshop PETG"
    [save] = saves(kept_server)
    filament = save["differences"]["filaments"]["added"][-1]
    assert [(p["name"], p["layers"]) for p in filament["profiles"]] == [("Strong bracket", "medium"), ("Fine cover", "thin")]
    assert filament["profiles"][0]["overrides"]["wall_loops"] == "5"
    # the fake's table holds a few of the real one's filament settings
    values = example("slicer-import/profiles-check-request.json")["profiles"][0]["filament_overrides"]
    assert filament["profiles"][1]["filament_overrides"] == values
    sent = json.dumps([body.decode() for _m, _p, body in kept_server.bodies])
    assert "made/up/script" not in sent and "made-up note" not in sent and "Workshop PETG.zip" not in sent
