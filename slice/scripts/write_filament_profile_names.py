#!/usr/bin/env python3
"""Write the contract's table of filament profile names from the profile catalog.

contracts/examples/filament-profile-names.json holds each filament profile id of the catalog
(Orca's `filament_id`, the id a printer reports for a spool as `tray_info_idx`) with its
profile's name without the printer it is for ("GFG99": "Generic PETG"). Printer delivery's
relay names a spool by it (contracts/sliced-file.md, "Filament profile names"). Run it after
the catalog changes (flatten_orca_profiles.py); the slice service's fast suite fails while the
table and the catalog disagree.

Usage:

    uv run --project slice python slice/scripts/write_filament_profile_names.py
"""
import json
from pathlib import Path

from penguin_slice.print_config import filament_profile_names

OUT = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "filament-profile-names.json"


def main():
    OUT.write_text(json.dumps(filament_profile_names(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
