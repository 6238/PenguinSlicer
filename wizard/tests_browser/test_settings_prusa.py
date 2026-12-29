"""A printer of another maker on the Settings, Layout and Preview steps in Chromium: PETG laid out
for the H2S, changed to the Prusa MK3S+ and back. What it shows that no faster test can: the
printer's name with its "+" goes through every request and step of the drawn page, and the layer
preview reads the G-code the real Orca wrote for the Prusa. The Prusa's rows of the table and of the
catalog entries are the slice service's own. The page runs on the browser's own clock, since the
views draw frame by frame; each wait is on an event."""
import json
from pathlib import Path

import pytest

from tests_browser import fake_front_server
from tests_browser.conftest import DIST, Wizard
from tests_browser.fake_front_server import SLICED, FakeFrontServer, printers_example
from tests_browser.test_layout_step import settle, spacer
from tests_browser.test_parts_step import choose
from tests_browser.test_result_send import FILE, sliced_stream
from tests_browser.test_settings_printer import pick, rows, summary

PROFILES = Path(__file__).resolve().parents[2] / "slice" / "src" / "penguin_slice" / "profiles"
MK3S = {"printer": "Prusa MK3S+ 0.4 nozzle", "nozzle_flow": "standard"}
STD4 = {"diameter_mm": 0.4, "flow": "standard"}


def a_prusa_too(monkeypatch):
    """The fake's table and catalog entries with the slice service's rows of the Prusa MK3S+."""
    entries, table = fake_front_server.catalog_entries_for, fake_front_server.settings_table_2
    layers = json.loads((PROFILES / "layers-table.json").read_text())["rows"][MK3S["printer"]]
    [machine] = [json.loads(p.read_text())["shared"] for p in (PROFILES / "catalog" / "printer").glob("Prusa*.json")]

    def entries_too(request):
        answer = entries(request)
        for f in answer["filaments"]:
            if f["alias"] == "Generic PETG":
                f["profiles"].append({"name": f"Generic PETG @{MK3S['printer']}", "fits": [MK3S]})
        if any(p["printer"] == MK3S["printer"] for p in request["printers"]):
            answer["layers"][MK3S["printer"]] = layers
            answer["lost"]["printers"] = [p for p in answer["lost"]["printers"] if p != MK3S["printer"]]
            for name in (layers["thin"], layers["medium"], layers["thick"]):
                [own] = (PROFILES / "catalog" / "process").glob(name.replace(" ", "_").replace("@", "_") + ".json")
                answer["process_values"][name] = {k: v for k, v in json.loads(own.read_text()).items() if isinstance(v, str)}
        return answer

    def table_too():
        answer = table()
        answer["catalog"]["printers"].append({
            "name": MK3S["printer"], "nozzle_flow": "standard", "model": "Prusa MK3S+", "nozzle_diameter_mm": 0.4,
            "usable_area": [[float(v) for v in corner.split("x")] for corner in machine["printable_area"]],
            "usable_height": float(machine["printable_height"]), "default_process": layers["medium"], "offered": True})
        return answer
    monkeypatch.setattr(fake_front_server, "catalog_entries_for", entries_too)
    monkeypatch.setattr(fake_front_server, "settings_table_2", table_too)


@pytest.fixture
def front_server():
    with FakeFrontServer(DIST, printer=True) as server:
        yield server


def test_petg_goes_from_the_h2s_to_the_prusa_and_back_with_its_profile_and_changes(page, front_server, monkeypatch):
    a_prusa_too(monkeypatch)
    answer = printers_example("printers.json")
    shop = next(p for p in answer["printers"] if p["name"] == "Shop H2S")
    prusa = {**shop, "id": "p2f6a90c4d7e81b35", "name": "Spare Prusa", "model": "Prusa MK3S+", "model_standing": "believed",
             "nozzle": STD4, "nozzles": [STD4]}
    front_server.script("GET", "/api/printers", *[(200, {**answer, "printers": [shop, prusa]})] * 400)
    sliced_stream(front_server)
    front_server.script("GET", FILE, (200, SLICED.with_name("spacer-1-prusa.gcode.3mf").read_bytes(), {}))
    w = Wizard(page, front_server, width=640, fake_clock=False)
    page.check("#upload-units input[value=mm]")
    choose(w, spacer())
    w.until("return wizard.parts.rows().length === 1 && wizard.parts.rows().every((r) => !r.arriving && r.drawn);")
    page.click("#stepbar li[data-step=settings]")
    w.until("return document.querySelector('#p-printer .pick-label')?.textContent === 'Shop H2S';")
    page.select_option("#p-profile", label="Draft")
    w.run("wizard.settings.set('sparse_infill_density', '25%');")
    page.click("#stepbar li[data-step=layout]")
    w.until("return wizard.layout.model().instances.length === 1 && wizard.layout.model().status.ok;")
    # near the H2S plate's right edge, past the Prusa's once moved by the two centres
    w.run("const [i] = wizard.layout.model().instances; wizard.layout.place([{ id: i.id, x: 315, y: 160 }]); await wizard.layout.endDrag();")
    settle(w)
    assert w.run("return wizard.layout.model().status.ok;")

    page.click("#stepbar li[data-step=settings]")
    pick(page, "#p-printer", "Spare Prusa")
    w.until("return (document.querySelector('#p-orca-line')?.textContent ?? '').includes('MK3S');")
    assert page.locator("#p-orca-line").inner_text() == "Print settings: Orca's 0.30mm Draft @MK3S 0.4, with Draft's changes."
    assert page.locator("#p-profile option:checked").inner_text() == "Draft"
    assert rows(page, "#p-nozzle") == ["0.4 mm standard · on Spare Prusa now"]
    assert summary(w)[2] == "Spare Prusa · 0.4 mm standard nozzle"
    assert [c["name"] for c in w.run("return wizard.settings.changes();")] == ["sparse_infill_density"]
    assert [r for r in rows(page, "#p-filament") if "Not for this printer" in r] == ["PLA / Not for this printer"]

    page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    page.click("#adv-kind-filament")
    page.wait_for_selector("#adv-row-nozzle_temperature")
    assert ("/api/filament-values?alias=Generic%20PETG&printer=Prusa%20MK3S%2B%200.4%20nozzle&nozzle_flow=standard"
            in front_server.requests)
    page.click("#adv-done")

    page.click("#stepbar li[data-step=layout]")
    w.until("return document.querySelector('#layout-info').textContent.startsWith('250');")
    settle(w)
    assert page.locator("#layout-info").inner_text().startswith("250 × 210 mm, up to 210 mm tall, ")
    assert page.locator("#layout-errors .msg.error .what").inner_text() == (
        "Spacer #1 is not fully on the plate: it crosses the right edge.")
    page.click("#layout-errors .msg.error .acts .btn")
    settle(w)
    assert w.run("return wizard.layout.model().status.ok;")

    page.click("#stepbar li[data-step=preview]")
    w.until("return wizard.slicing.model().kind === 'done' && !document.getElementById('btn-layer-up').disabled;")
    assert page.locator("#layer-readout").inner_text().startswith("16 / 16 · ")
    [sent] = [json.loads(body) for (m, p, body) in front_server.bodies if m == "POST" and p == "/api/slices"]
    assert {k: sent[k] for k in ("printer", "nozzle_flow", "filament", "process")} == {
        **MK3S, "filament": f"Generic PETG @{MK3S['printer']}", "process": "0.30mm Draft @MK3S 0.4"}
    assert sent["overrides"]["sparse_infill_density"] == "25%"

    page.click("#stepbar li[data-step=settings]")
    pick(page, "#p-printer", "Shop H2S")
    w.until("return (document.querySelector('#p-orca-line')?.textContent ?? '').includes('H2S');")
    assert page.locator("#p-orca-line").inner_text() == (
        "Print settings: Orca's 0.30mm Standard @BBL H2S 0.6 nozzle, with Draft's changes.")
    assert [c["name"] for c in w.run("return wizard.settings.changes();")] == ["sparse_infill_density"]
    # with PLA the Prusa is greyed
    pick(page, "#p-filament", "PLA")
    w.until("return document.querySelector('#p-filament .pick-label').textContent === 'PLA';")
    assert rows(page, "#p-printer")[1] == "Spare Prusa · Not for PLA / Generic PLA cannot be printed on a Prusa MK3S+."
    page.click("#stepbar li[data-step=layout]")
    w.until("return document.querySelector('#layout-info').textContent.startsWith('340');")
    settle(w)
    assert w.run("return wizard.layout.model().status.ok;")
    assert w.problems == []
