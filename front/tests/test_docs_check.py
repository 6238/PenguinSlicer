"""The documentation check (contracts/scripts/check_docs.py) finds every fault it plants in its own
fixture tree, `contracts/scripts/fixtures/docs/`, and passes that tree clean; and the whole
documentation of this checkout passes it. Each run's time is printed, so drift is seen without
failing a test for it (the design's details, "The documentation check").

Beside it, the render check: every rendered page under `docs_pages/` and the wizard's help texts'
module equal, byte for byte, what `docs/user/render.py` makes of their sources, so a page or a help
text edited by hand (or taken from one side of a merge) fails here. The renderer parses with the
Markdown library pinned in `docs/user/`'s own environment, which this project's does not hold, so it
runs there, as `make -C docs/user render-check` does."""

import importlib.util
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS_USER_PYTHON = ROOT / "docs" / "user" / ".venv" / "bin" / "python"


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


def test_every_rendered_page_and_the_help_texts_module_equal_their_sources(capsys):
    assert DOCS_USER_PYTHON.exists(), (
        f"{DOCS_USER_PYTHON} is missing: run make -C docs/user install, which the render check needs")
    start = time.perf_counter()
    run = subprocess.run([str(DOCS_USER_PYTHON), str(ROOT / "docs" / "user" / "render.py"), "--check"],
                         capture_output=True, text=True, timeout=120)  # a hang guard only
    took = time.perf_counter() - start
    with capsys.disabled():
        print(f"\nrender.py --check: {took:.2f} s")
    assert run.returncode == 0, run.stdout + run.stderr
