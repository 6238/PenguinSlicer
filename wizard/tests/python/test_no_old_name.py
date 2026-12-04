"""The standing check that the printer connector's name of before its rename is in no tracked
file (contracts/scripts/check_no_old_name.py), run in every fast suite: the wizard runs no
other contract script in pytest, so it runs this one here."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _check_no_old_name():
    spec = importlib.util.spec_from_file_location(
        "check_no_old_name", ROOT / "contracts" / "scripts" / "check_no_old_name.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NO_OLD_NAME = _check_no_old_name()


def test_no_tracked_file_holds_the_connectors_name_of_before_the_rename():
    assert NO_OLD_NAME.check(ROOT) == []


def test_the_check_of_the_old_name_fails_on_each_name_it_plants():
    assert NO_OLD_NAME.self_test() == []
