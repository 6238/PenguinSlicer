"""The documentation check (contracts/scripts/check_docs.py) finds every fault it plants in its own
fixture tree, `contracts/scripts/fixtures/docs/`, and passes that tree clean. Its time is printed,
so drift is seen without failing a test for it (the design's details, "The documentation check").

The run over the whole documentation is added once every page is written."""

import importlib.util
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _check_docs():
    spec = importlib.util.spec_from_file_location(
        "check_docs", ROOT / "contracts" / "scripts" / "check_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK_DOCS = _check_docs()


def test_the_documentation_check_finds_every_fault_it_plants(capsys):
    start = time.perf_counter()
    wrong = CHECK_DOCS.self_test()
    took = time.perf_counter() - start
    with capsys.disabled():
        print(f"\ncheck_docs.py --self-test: {took:.2f} s")
    assert wrong == []
