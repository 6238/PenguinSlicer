"""`python -m penguin_slice <arguments>` with no limit of real time on the hand-over to the
fake ingest (test_support/no_real_limits.py): on a slow machine the one second a process gives
it at its end would lose what these tests look for.

    python without_limits.py <arguments>
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "test_support"))
import no_real_limits  # noqa: E402

no_real_limits.install()
if __name__ == "__main__":
    runpy.run_module("penguin_slice", run_name="__main__", alter_sys=True)
