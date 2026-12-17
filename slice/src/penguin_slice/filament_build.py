"""A slice job's own filament profile: the catalog's filament profile with a plate's checked
`filament_overrides` written over it (contracts/plate-configuration.md, "The nozzle's flow and the filament's changes": how the
slice service builds the filament).

The file is written in the slice job's scratch folder under a name of this module's own
(FILAMENT_FILE), never one made of what a caller sent, by a JSON writer, so no typed text is
written as anything but a JSON string. Each value replaces the profile's: a `per_variant`
setting's (the table's filament_settings) as a list of the profile's variant count, so Orca
slices the one value on every nozzle; any other in the profile's own form, a list of one where
the profile holds a list (or holds nothing, every filament setting of Orca's being a list), a
text where it holds a text (`filament_id`). Every other field, `name`, `filament_settings_id`,
`compatible_printers` and `inherits` among them, is left as the profile's, so the sliced file
names the catalog's filament profile.

What the summary reads from the filament profile (print_config.plate_needs: `material`,
`filament_id`, `filament_profile`) is read from this file when the slice job slices with it:
`filament_id` is then the built-in default's where its profile sets one (G-Flex PETG's
PMPE20), the rest the catalog filament profile's.
"""
import json
from pathlib import Path

from . import profile_check
from .slicer import SliceProfiles

FILAMENT_FILE = "filament.json"
# The only names written as a text when the profile holds none: Orca keeps them once.
SCALAR_NAMES = ("filament_id",)


def built_profile(profile, overrides):
    """The filament profile `profile` (a dict, as the catalog's file holds it) with `overrides`
    (checked by profile_check.plate_filament_overrides) written over it; a new dict."""
    built = dict(profile)
    per_variant = {name for name, entry in profile_check.filament_entries().items() if entry.get("per_variant")}
    variants = len(profile.get("filament_extruder_variant") or []) or 1
    for name, value in overrides.items():
        held = profile.get(name)
        if name in per_variant:
            built[name] = [value] * variants
        elif isinstance(held, list) or (held is None and name not in SCALAR_NAMES):
            built[name] = [value]
        else:
            built[name] = value
    return built


def write_filament(profile_path, overrides, scratch):
    """The slice job's filament profile, written to `scratch`/FILAMENT_FILE from the catalog's
    file `profile_path`; its path."""
    with open(profile_path, encoding="utf-8") as fh:
        profile = json.load(fh)
    out = Path(scratch) / FILAMENT_FILE
    out.write_text(json.dumps(built_profile(profile, overrides), indent=4, ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    return out


def profiles_with_filament(profiles, overrides, scratch):
    """`profiles` (slicer.SliceProfiles) with the slice job's own filament profile in place of
    the catalog's when `overrides` is not empty; `profiles` as they are otherwise."""
    if not overrides:
        return profiles
    return SliceProfiles(profiles.printer, write_filament(profiles.filament, overrides, scratch), profiles.process)
