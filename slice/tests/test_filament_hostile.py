"""Typed filament values cannot reach Orca as text: every offered filament setting refuses a
G-code line, Orca's template braces, `;`, a line break, U+0085, U+2028, a path, a NUL and a
41-digit figure, as a plate's change and as a profile's; a name made of hostile text is refused
too; and the slice job's filament file keeps its own name whatever is sent. No Orca run."""
import pytest

from penguin_slice import filament_build, profile_check, settings_table
from penguin_slice.print_config import load_catalog

HOSTILE = ["M104 S999", "{nozzle_temperature}", "1;M104 S999", "1\nM104 S999", "1\u0085M104", "1 M104",
           "../../etc", "1\x00", "1" * 41, "nil\n", "0x10", "1e3", "１２"]
ENTRIES = settings_table.load().data["filament_settings"]


@pytest.mark.parametrize("value", HOSTILE)
def test_every_offered_filament_setting_refuses_each_hostile_value(value):
    accepted = [e["name"] for e in ENTRIES if not profile_check.filament_problems({e["name"]: value})]
    assert accepted == []
    as_profile = [e["name"] for e in ENTRIES if e["per_variant"]
                  and not profile_check.filament_problems({e["name"]: {"standard": value}}, per_flow=True)]
    assert as_profile == []


def test_a_figure_of_39_digits_is_accepted_only_where_no_greatest_value_applies():
    figure = "1" * 39
    accepted = {e["name"] for e in ENTRIES if not profile_check.filament_problems({e["name"]: figure})}
    assert accepted and all("max" not in e for e in ENTRIES if e["name"] in accepted)
    assert all(e["kind"] == "number" and e["number_form"] != "integer" for e in ENTRIES if e["name"] in accepted)


@pytest.mark.parametrize("name", ["../../filament", "name", "filament_start_gcode\n", "{name}", "", "a" * 300_000])
def test_a_hostile_name_is_refused(name):
    problems = profile_check.filament_problems({name: "1"})
    assert len(problems) == 1 and problems[0].code == "slice.bad_filament_overrides"
    assert len(problems[0].message) < 200 and len(problems[0].detail) < 400


def test_the_vendor_or_id_of_another_maker_is_refused():
    assert profile_check.filament_problems({"filament_vendor": "Polymaker\nM104"})
    assert profile_check.filament_problems({"filament_id": "../GFG99"})


def test_the_filament_files_own_name_never_changes(tmp_path):
    path = load_catalog().profile_path("filament", "Generic PETG @BBL H2S")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    written = filament_build.write_filament(path, {"nozzle_temperature": "240"}, scratch)
    assert [p.name for p in scratch.iterdir()] == [filament_build.FILAMENT_FILE] == [written.name]
