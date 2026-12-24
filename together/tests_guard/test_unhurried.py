"""The limits of time taken out of the components for a joined run (joined/unhurried.py)."""

import pytest

from joined import unhurried
from joined.paths import DELIVERY, FRONT, ROOT, SLICE

SOURCES = {"penguin_slice": SLICE / "src", "penguin_front": FRONT / "src",
           "penguin_delivery_connector": DELIVERY / "connector", "penguin_delivery_relay": DELIVERY / "relay",
           unhurried.PAGE: ROOT / "wizard" / "src"}


@pytest.mark.parametrize("module", unhurried.LIMITS)
def test_each_limit_is_in_its_module_and_is_taken_out(module):
    path = SOURCES[module.split(".")[0]] / (module.replace(".", "/") + (".js" if module == unhurried.PAGE else ".py"))
    source = path.read_text(encoding="utf-8")
    without = unhurried.without_limits(module, source)
    changed = [(a, b) for a, b in zip(source.splitlines(), without.splitlines(), strict=True) if a != b]
    assert len(changed) == len(unhurried.LIMITS[module]), changed
    assert all(str(unhurried.NEVER_S) in line for _, line in changed)


def test_a_limit_gone_from_its_module_stops_the_start():
    with pytest.raises(ImportError, match="no limit SIGHT_SECONDS"):
        unhurried.without_limits("penguin_delivery_connector.print_sighting", "OTHER = 1")
