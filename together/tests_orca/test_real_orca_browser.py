"""Phase 2's "Done when" with the real Orca, in a browser: a small real part added from its STL
file in the wizard, laid out by the wizard, one setting changed in advanced settings, the plate
configuration the page made sliced by the pinned Orca through the slice service with the
built-in default's supports on, the layer
preview drawing the real sliced file and the layer bar changing it, and the file downloaded
from the Send step. Under the real-Orca lock (`make -C together test-orca`)."""

import io
import json
import re
import zipfile

import pytest

from joined.plates import PULLEY

#: The real Orca's slice of one small part takes about a second; this bounds the wait for it,
#: inside pytest-timeout's 180 s for the whole test (pyproject.toml), so that it is this
#: backstop, naming what was awaited and the page's state, that ends a slice that never ends.
SLICE_BACKSTOP_MS = 120_000


@pytest.mark.keep_sliced
def test_a_plate_the_page_made_is_sliced_by_the_real_orca_and_drawn_and_downloaded(wizard, slice_service):
    # At 320 px advanced settings lists every section in one column.
    w = wizard(width=320, height=900)
    w.add_parts([PULLEY])
    w.next("settings")
    w.page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    w.page.wait_for_selector("#advanced:not([hidden])")
    w.page.fill("#adv-sparse_infill_density", "35")
    w.page.locator("#adv-sparse_infill_density").dispatch_event("change")
    assert w.page.locator("#advanced .bad").count() == 0
    w.page.click("#adv-done")
    w.next("layout")
    w.layout_settled(1)
    w.next("preview")
    w.until("const m = wizard.slicing.model(); return (m.kind === 'done' && m.details) "
            "|| ['failed', 'busy', 'expired'].includes(m.kind);", what="the real Orca's slice",
            backstop_ms=SLICE_BACKSTOP_MS)
    details = w.sliced()
    summary = details["summary"]
    assert re.fullmatch(r"pulley-v3-\d{8}-\d{4}\.gcode\.3mf", details["file"]), details["file"]
    assert summary["instances"] == 1 and summary["layer_count"] > 1

    # The layer preview draws the real sliced file: its top layer first, the bar going down.
    first = w.layer_preview_drawn()
    assert first.startswith(f"{summary['layer_count']} / {summary['layer_count']} · "), first
    w.page.click("#btn-layer-down")
    assert w.readout().startswith(f"{summary['layer_count'] - 1} / {summary['layer_count']} · ")

    w.next("send")
    download, body = w.download()
    assert download.suggested_filename == details["file"]
    assert len(body) == details["size_bytes"]
    # The bytes downloaded are the ones the real Orca made through the slice service.
    made = slice_service.sliced_files()
    assert len(made) == 1 and body == made[0]
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        assert archive.testzip() is None
        used = json.loads(archive.read("Metadata/project_settings.config"))
        objects = json.loads(archive.read("Metadata/plate_1.json"))["bbox_objects"]
        gcode = archive.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    # The setting changed in advanced settings is the one the real Orca sliced with.
    assert used["sparse_infill_density"] == "35%"
    # The built-in default's profile turns supports on, and the real Orca laid supports with it.
    assert used["enable_support"] == "1"
    assert "; FEATURE: Support" in gcode
    assert [o["name"] for o in objects] == ["pulley-v3 #1"]
    assert w.problems == []
