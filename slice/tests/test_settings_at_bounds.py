"""The shared values of every setting at its bounds (contracts/examples/settings-at-bounds.json,
written by contracts/scripts/make_settings_bounds.py from this service's real table of
settings): the slice service accepts exactly the values the wizard takes. The wizard's suite
holds its own reading of what a user types to the same tries
(wizard/tests/settings-at-bounds.test.js), so the two checks agree on every setting of the
real table without a browser or a second process.
"""
import importlib.util
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import settings_table
from penguin_slice.settings_table import OverrideError, validate_overrides

_SPEC = importlib.util.spec_from_file_location("make_settings_bounds",
                                               CONTRACTS / "scripts" / "make_settings_bounds.py")
bounds = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(bounds)

SHARED = json.loads((CONTRACTS / "examples" / "settings-at-bounds.json").read_text(encoding="utf-8"))


def test_the_shared_values_are_made_from_the_table_this_service_supplies():
    # The script reads the checked-in table; this holds that it is the one the service loads
    # and that the shared file is what the script writes from it now.
    assert bounds.TABLE == settings_table.TABLE_PATH
    assert bounds.OUT.read_text(encoding="utf-8") == bounds.expected_text()
    assert [s["name"] for s in SHARED["settings"]] == list(settings_table.load().entries)
    assert {t["name"] for t in SHARED["tries"]} == set(settings_table.load().entries)


def test_every_setting_at_its_bounds_is_accepted_exactly_when_the_wizard_takes_it():
    disagree = []
    for t in SHARED["tries"]:
        sent = t["value"] if t["value"] is not None else t["text"]
        try:
            validate_overrides({t["name"]: sent})
            accepted = True
        except OverrideError:
            accepted = False
        if accepted != (t["value"] is not None):
            disagree.append(t)
    assert disagree == [], f"{len(disagree)} of {len(SHARED['tries'])} disagree: {disagree[:10]}"


@pytest.mark.parametrize("kind", ["choice", "number"])
def test_the_shared_values_hold_tries_accepted_and_refused_of_each_kind(kind):
    names = {s["name"] for s in SHARED["settings"] if s["kind"] == kind}
    tries = [t for t in SHARED["tries"] if t["name"] in names]
    assert any(t["value"] is None for t in tries) and any(t["value"] is not None for t in tries)
