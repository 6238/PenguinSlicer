"""The examples of an import from Bambu Studio or Orca Slicer (contracts/examples/slicer-import/),
held to the real catalog: the three answers the page reads are this slice service's own, and the
changes the page makes of the two made-up presets, which the wizard's suite holds to
`profiles-check-request.json` (wizard/tests/slicer-import-values.test.js), pass the check every save
and every slice runs. The two suites together show that an imported profile slices.

When a new Orca changes an answer, write the three files again from the answers this test compares,
then run the wizard's test."""
import json

import pytest

from helpers import CONTRACTS
from test_web import app_with, work  # noqa: F401 - a fixture

EXAMPLES = CONTRACTS / "examples" / "slicer-import"
PRINTER = "Bambu Lab H2S 0.4 nozzle"


def example(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def client(work):  # noqa: F811
    return app_with(work, upload_box=False)[0]


def test_the_answers_the_page_reads_are_the_slice_services_own(client):
    lost = "0.20mm Standard @BBL H2D"
    asked = {"printers": [], "filaments": ["Generic PETG"],
             "process_names": [example("process-preset")["inherits"], lost]}
    assert client.post("/catalog/entries", json=asked).get_json() == example("entries-by-name")
    asked = {"printers": [{"printer": PRINTER, "nozzle_flow": "standard"}], "filaments": []}
    assert client.post("/catalog/entries", json=asked).get_json() == example("entries-by-printer")
    values = client.get("/filament-values", query_string={
        "alias": "Generic PETG", "printer": PRINTER, "nozzle_flow": "standard"}).get_json()
    assert values == example("filament-values")
    assert values["filament_profile"] == example("filament-preset")["inherits"]


def test_the_imported_profile_passes_the_check_at_the_save_and_for_its_printer(client):
    request = example("profiles-check-request")
    assert client.post("/profiles/check", json=request).get_json() == {"problems": []}
    for flow in ("standard", "high_flow"):
        request["printers"] = [{"printer": PRINTER, "nozzle_flow": flow}]
        assert client.post("/profiles/check", json=request).get_json() == {"problems": []}
