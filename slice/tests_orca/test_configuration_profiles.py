"""The built-in default configuration's profiles with the real Orca: each profile slices a real
part of the Popcorn Penguins' robot through the HTTP interface, Orca slices with every override
the profile sets, and lays supports.

Protects: that the pinned Orca accepts the default's profiles as they are offered, which the
fast suite's check of names and values (tests/test_configuration_profiles.py) cannot show, since
Orca weighs some settings against others only while it slices. The pulley is the part: small,
quick to slice, and with an overhang inside its bore that needs supports at every profile.
"""
import json
import re
import zipfile

import pytest

import frc_parts
from helpers import CONTRACTS
from test_orca import through_the_http_interface

DEFAULT = json.loads((CONTRACTS / "examples" / "configuration-default.json").read_text())
PROFILES = [(f["name"], p) for f in DEFAULT["filaments"] for p in f["profiles"]]
G_FLEX = "Polymaker G-Flex PETG @BBL H2S"
# A nozzle temperature the G-code sets, waited for or not (M109, M104), with its tool or none.
NOZZLE_TEMPERATURE = re.compile(r"^M10[49] S(\d+)", re.MULTILINE)


@pytest.mark.parametrize("profile", [p for _f, p in PROFILES], ids=[f"{f}-{p['name']}" for f, p in PROFILES])
def test_each_profile_of_the_built_in_default_slices_a_real_part_with_its_overrides_and_supports(tmp_path, profile):
    configuration = frc_parts.plate_configuration(frc_parts.ALONE["pulley-v3"])
    configuration.update(printer=profile["printer"], filament=profile["filament"], process=profile["process"],
                         overrides=profile.get("overrides", {}))
    _stages, report, data, summary = through_the_http_interface(tmp_path / "work", configuration,
                                                                 [frc_parts.stl_bytes("pulley-v3")])
    assert report["state"] == "done", report
    # No warning a user would read: none is true of the pulley with supports on, and a profile
    # whose settings Orca ignores (precise wall with inner, outer, inner walls) warns on every slice.
    assert summary["warnings"] == [], summary["warnings"]
    path = tmp_path / summary["file"]
    path.write_bytes(data)
    with zipfile.ZipFile(path) as zf:
        used = json.loads(zf.read("Metadata/project_settings.config"))
        gcode = zf.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    for name, value in profile.get("overrides", {}).items():
        sliced = used[name][0] if isinstance(used[name], list) else used[name]
        assert sliced == value, (name, sliced, value)
    assert used["enable_support"] == "1"
    assert "; FEATURE: Support" in gcode
    if profile["filament"] == G_FLEX:
        # The G-Flex filament profile's High Flow value reaches the printer: the file prints at
        # Polymaker's 245 °C, not its parent's 255 °C. The start code also sets a standby
        # temperature (140) and the end code 0, so the hottest setting is the one that prints.
        temperatures = [int(t) for t in NOZZLE_TEMPERATURE.findall(gcode)]
        assert max(temperatures) == 245, temperatures
        # The first layer and the other layers both print at 245 °C, as the file's own settings
        # block (the G-code's comment lines) records what Orca sliced with, so a wrong
        # other-layers value below 245 fails here though the first layer's is the hottest.
        settings = dict(line[2:].split(" = ", 1) for line in gcode.splitlines()
                        if line.startswith("; ") and " = " in line)
        assert (settings["nozzle_temperature_initial_layer"], settings["nozzle_temperature"]) == (
            "245", "245"), (settings["nozzle_temperature_initial_layer"],
                            settings["nozzle_temperature"])
