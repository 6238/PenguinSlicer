"""The documentation check (contracts/scripts/check_docs.py) finds every fault it plants in its own
fixture tree, `contracts/scripts/fixtures/docs/`, and passes that tree clean; and the whole
documentation of this checkout passes it. Each run's time is printed, so drift is seen without
failing a test for it (the design's details, "The documentation check")."""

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


def test_the_whole_documentation_passes_the_check(capsys):
    start = time.perf_counter()
    faults = CHECK_DOCS.check(ROOT)
    took = time.perf_counter() - start
    with capsys.disabled():
        print(f"\ncheck_docs.py: {took:.2f} s")
    assert [str(f) for f in faults] == []
