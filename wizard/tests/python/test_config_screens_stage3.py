"""The list of stage 3's screens (tests_browser/config_screens_stage3.py, unit 3A) is true to the
section interface and the mockup: every section and screen it names is one src/config/sections.js
names, every picture it names is in the mockup's folder at 320 and 640 px, every unit of stage 3 has
its own look list, and no two rows share a name."""
import importlib
import re
from pathlib import Path

from tests_browser.config_screens_stage3 import SCREENS, UNITS

WIZARD = Path(__file__).resolve().parents[2]
SECTIONS_JS = (WIZARD / "src" / "config" / "sections.js").read_text(encoding="utf-8")
PICTURES = WIZARD.parent / "docs" / "mockups" / "before-other-groups" / "screens"


def names_of(constant):
    """The values of one frozen object of sections.js: `export const NAME = Object.freeze({...})`."""
    found = re.search(rf"export const {constant} = Object\.freeze\(\{{([^}}]*)\}}\)", SECTIONS_JS)
    assert found, constant
    return set(re.findall(r"'([a-z_]+)'", found.group(1)))


SCREEN_IDS = {
    "filament": names_of("FILAMENT_SCREENS"),
    "add_filament": names_of("ADD_FILAMENT_SCREENS"),
    "slicer_import": names_of("SLICER_IMPORT_SCREENS"),
    "history": names_of("HISTORY_SCREENS"),
}


def test_every_section_and_screen_named_is_the_section_interfaces():
    sections = names_of("STAGE_3_SECTIONS")
    for unit, name, section, screen, _mockup, _what in SCREENS:
        assert unit in UNITS, name
        if section is None:
            assert screen is None, name
            continue
        assert section == "filament" or section in sections, name
        assert screen.split(":")[0] in SCREEN_IDS[section], name


def test_every_picture_named_is_the_mockups_at_both_widths():
    for _unit, name, _section, _screen, mockup, _what in SCREENS:
        if mockup is not None:
            for width in (320, 640):
                assert (PICTURES / f"{mockup}-{width}.png").is_file(), f"{name}: {mockup}-{width}.png"


def test_each_unit_has_its_own_look_list_and_no_two_rows_share_a_name():
    for unit in UNITS:
        module = importlib.import_module(f"tests_browser.look_configuration_{unit}")
        assert isinstance(module.SCREENS, list), unit
    names = [row[1] for row in SCREENS]
    assert len(names) == len(set(names))
