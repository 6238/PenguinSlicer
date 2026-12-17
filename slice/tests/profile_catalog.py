"""A small profile catalog for the tests of profile_check.py and profile_routes.py: the real
H2S 0.6 mm printer profile and Generic PETG's and Generic PLA's H2S filament profiles, copied
from the catalog,
beside a made-up Bambu Lab A1 0.4 mm printer (standard nozzle only, an acceleration limit of
12000, as Orca's A1 0.4 nozzle profile has) with a Generic PETG filament profile that fits it.
The contract's examples of POST /profiles/check name the A1."""
import json
import shutil

from penguin_slice.print_config import CATALOG_DIR, Catalog

A1 = "Bambu Lab A1 0.4 nozzle"
H2S_06 = "Bambu Lab H2S 0.6 nozzle"
PETG_H2S = "Generic PETG @BBL H2S"
PETG_A1 = "Generic PETG @BBL A1"
PLA_H2S = "Generic PLA @BBL H2S"          # fits the H2S only

A1_PROFILE = {"name": A1, "printer_model": "Bambu Lab A1", "nozzle_diameter": ["0.4"],
              "extruder_type": ["Direct Drive"], "printer_extruder_variant": ["Direct Drive Standard"],
              "nozzle_volume_type": ["Standard"], "machine_max_acceleration_extruding": ["12000", "12000"],
              "max_layer_height": ["0.28"], "printable_area": ["0x0", "256x0", "256x256", "0x256"],
              "printable_height": "256"}


def small_catalog(folder):
    """The catalog written under `folder`: a print_config.Catalog."""
    for kind in ("printer", "filament"):
        (folder / kind).mkdir(parents=True, exist_ok=True)
    real = Catalog.load()
    shutil.copy(real.profile_path("printer", H2S_06), folder / "printer" / "h2s06.json")
    shutil.copy(real.profile_path("filament", PETG_H2S), folder / "filament" / "petg_h2s.json")
    shutil.copy(real.profile_path("filament", PLA_H2S), folder / "filament" / "pla_h2s.json")
    (folder / "printer" / "a1.json").write_text(json.dumps(A1_PROFILE))
    petg = json.loads(real.profile_path("filament", PETG_H2S).read_text())
    petg.update(name=PETG_A1, compatible_printers=[A1], filament_extruder_variant=["Direct Drive Standard"],
                nozzle_temperature=["250"])
    (folder / "filament" / "petg_a1.json").write_text(json.dumps(petg))
    index = {"orca_version": real.orca_version,
             "printers": [{"name": A1, "file": "printer/a1.json"}, {"name": H2S_06, "file": "printer/h2s06.json"}],
             "filaments": [{"name": PETG_H2S, "file": "filament/petg_h2s.json", "compatible_printers": [H2S_06]},
                           {"name": PETG_A1, "file": "filament/petg_a1.json", "compatible_printers": [A1]},
                           {"name": PLA_H2S, "file": "filament/pla_h2s.json", "compatible_printers": [H2S_06]}],
             "processes": []}
    (folder / "index.json").write_text(json.dumps(index))
    assert folder != CATALOG_DIR
    return Catalog.load(folder)
