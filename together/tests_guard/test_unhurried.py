"""The limits of time taken out of the components for a joined run (joined/unhurried.py)."""

import shutil
import subprocess

import pytest

from joined import unhurried
from joined.paths import DELIVERY, FRONT, ROOT, SLICE

SOURCES = {"penguin_slice": SLICE / "src", "penguin_front": FRONT / "src",
           "penguin_delivery_relay": DELIVERY / "relay",
           unhurried.PAGE: ROOT / "wizard" / "src", unhurried.ENGINE: ROOT / "wizard" / "engine"}


@pytest.mark.parametrize("module", unhurried.LIMITS)
def test_each_limit_is_in_its_module_and_is_taken_out(module):
    path = SOURCES[module.split(".")[0]] / (module.replace(".", "/") + (".js" if module in (unhurried.PAGE, unhurried.ENGINE) else ".py"))
    source = path.read_text(encoding="utf-8")
    without = unhurried.without_limits(module, source)
    changed = [(a, b) for a, b in zip(source.splitlines(), without.splitlines(), strict=True) if a != b]
    assert len(changed) == len(unhurried.LIMITS[module]), changed
    assert all(str(unhurried.NEVER_S) in line for _, line in changed)


def test_the_plate_engine_reads_its_files_without_the_limits(tmp_path):
    engine = unhurried.engine_without_limits(shutil.which("node"), ROOT / "wizard", tmp_path)
    (tmp_path / "told.mjs").write_text(f"""
        import {{ LIMIT_MS, THREADS }} from '{(ROOT / "wizard/engine/geometry-pool.js").as_uri()}';
        import {{ ATTEMPT_TIMEOUT_S }} from '{(ROOT / "wizard/src/page-constants.js").as_uri()}';
        console.log(LIMIT_MS, ATTEMPT_TIMEOUT_S, THREADS);""")
    told = subprocess.run([engine, tmp_path / "told.mjs"], env={}, capture_output=True, text=True, check=True)
    assert told.stdout == "1000000000 1000000 4\n"


def test_a_limit_gone_from_its_module_stops_the_start():
    with pytest.raises(ImportError, match="no limit STALE_AFTER_SECONDS"):
        unhurried.without_limits("penguin_delivery_relay.deliveries", "OTHER = 1")
