"""A small profile catalog for the tests of profile_check.py and profile_routes.py, in the
catalog's own grouped form (catalog.py): the real H2S 0.6 mm printer profile and Generic PETG's
and Generic PLA's H2S filament profiles, copied from the catalog, beside a made-up Bambu Lab A1
0.4 mm printer (standard nozzle only, an acceleration limit of 12000, as Orca's A1 0.4 nozzle
profile has) with a Generic PETG filament profile that fits it. The contract's examples of
POST /profiles/check name the A1."""
import json

from penguin_slice.print_config import CATALOG_DIR, Catalog

A1 = "Bambu Lab A1 0.4 nozzle"
H2S_06 = "Bambu Lab H2S 0.6 nozzle"
PETG_H2S = "Generic PETG @BBL H2S"
PETG_A1 = "Generic PETG @BBL A1"
PLA_H2S = "Generic PLA @BBL H2S"          # fits the H2S only

A1_PROFILE = {"name": A1, "printer_model": "Bambu Lab A1", "nozzle_diameter": ["0.4"],
              "extruder_type": ["Direct Drive"], "printer_extruder_variant": ["Direct Drive Standard"],
              "machine_max_acceleration_extruding": ["12000", "12000"],
              "max_layer_height": ["0.28"], "printable_area": ["0x0", "256x0", "256x256", "0x256"],
              "printable_height": "256"}
A1_ENTRY = {"name": A1, "model": "Bambu Lab A1", "nozzle_diameter_mm": 0.4, "nozzle_flows": ["standard"],
            "usable_area": [[0, 0], [256, 0], [256, 256], [0, 256]], "usable_height": 256,
            "default_process": "0.20mm Standard @BBL A1", "file": "printer/a1.json"}


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _both_flows(printer):
    return [{"printer": printer, "nozzle_flow": flow} for flow in ("standard", "high_flow")]


def small_catalog(folder):
    """The catalog written under `folder`: a catalog.Catalog."""
    assert folder != CATALOG_DIR
    real = Catalog.load()
    h2s_entry = dict(real.printer(H2S_06), file="printer/h2s.json")
    h2s_file = real._printer_files[h2s_entry["model"]]
    _write(folder / "printer" / "h2s.json", {"format": 1, "model": h2s_entry["model"], "shared": h2s_file["shared"],
                                              "profiles": {H2S_06: h2s_file["profiles"][H2S_06]}})
    _write(folder / "printer" / "a1.json", {"format": 1, "model": "Bambu Lab A1", "shared": {},
                                             "profiles": {A1: A1_PROFILE}})
    petg, pla = real.alias("Generic PETG"), real.alias("Generic PLA")
    petg_a1 = dict(petg["profiles"][PETG_H2S]["settings"], name=PETG_A1, compatible_printers=[A1],
                   filament_extruder_variant=["Direct Drive Standard"], nozzle_temperature=["250"])
    _write(folder / "filament" / "petg.json", {
        "format": 1, "alias": "Generic PETG", "vendor": petg["vendor"], "material": petg["material"],
        "shared": petg["shared"],
        "profiles": {PETG_H2S: {"fits": _both_flows(H2S_06), "settings": petg["profiles"][PETG_H2S]["settings"]},
                     PETG_A1: {"fits": [{"printer": A1, "nozzle_flow": "standard"}], "settings": petg_a1}}})
    _write(folder / "filament" / "pla.json", {
        "format": 1, "alias": "Generic PLA", "vendor": pla["vendor"], "material": pla["material"],
        "shared": pla["shared"],
        "profiles": {PLA_H2S: {"fits": _both_flows(H2S_06), "settings": pla["profiles"][PLA_H2S]["settings"]}}})
    _write(folder / "index.json", {
        "format": 1, "orca_version": real.orca_version, "printers": [A1_ENTRY, h2s_entry],
        "aliases": [{"alias": "Generic PETG", "file": "filament/petg.json"},
                    {"alias": "Generic PLA", "file": "filament/pla.json"}],
        "processes": [], "skipped": []})
    _write(folder / "offered.json", {"format": 1, "not_offered": [], "removed": []})
    _write(folder / "layers-table.json", {"orca_version": real.orca_version, "rows": {}})
    return Catalog.load(folder, folder / "offered.json", folder / "layers-table.json")
