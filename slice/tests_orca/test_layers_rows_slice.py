"""Each row's three Orca print settings of the table of layers slice the sample part, on one
nozzle of each printer type, with the real Orca (the profiles design's "The table of layers",
"Checked").

Protects: what no fake shows, that every set the table of layers gives a printer profile is one
Orca slices with on it. The nozzle of each printer type is its 0.4 mm one, at its first flow
(standard), with the filament profile of Generic PLA High Speed that fits it (a catalog
filament with a form for every Bambu Lab printer type and nozzle)."""
import pytest

from penguin_slice.catalog import load_catalog
from test_catalog_nozzles import sample_plate, sliced

FILAMENT = "Generic PLA High Speed"


def _cases():
    catalog = load_catalog()
    cases = []
    for model in sorted({catalog.printer(n)["model"] for n in catalog.printer_names()}):
        printer = next(n for n in sorted(catalog.printer_names())
                       if catalog.printer(n)["model"] == model and catalog.printer(n)["nozzle_diameter_mm"] == 0.4)
        flow = catalog.printer(printer)["nozzle_flows"][0]
        row = catalog.layers["rows"][printer]
        filament = next((n for n in sorted(catalog.alias(FILAMENT)["profiles"]) if catalog.fits(n, printer, flow)), None)
        if filament is None:        # the Prusa MK3S+, whose row test_prusa.py slices with its one filament
            continue
        for process in dict.fromkeys(row[word] for word in ("thin", "medium", "thick")):
            cases.append((printer, flow, filament, process))
    return cases


CASES = _cases()


@pytest.mark.parametrize("printer, flow, filament, process", CASES, ids=[f"{c[0]}-{c[3]}" for c in CASES])
def test_each_set_of_a_row_slices_on_its_printer(tmp_path, printer, flow, filament, process):
    configuration = sample_plate(printer, flow, filament, process)
    area = load_catalog().printer(printer)["usable_area"]
    for instance in configuration["instances"]:
        instance["x"] = (min(c[0] for c in area) + max(c[0] for c in area)) / 2
        instance["y"] = (min(c[1] for c in area) + max(c[1] for c in area)) / 2
    summary, settings = sliced(tmp_path, configuration)
    assert summary["layer_count"] > 0
    assert settings["print_settings_id"] in (process, [process])
