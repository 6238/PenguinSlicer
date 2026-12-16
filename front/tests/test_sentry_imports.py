"""One door to Sentry (docs/specs/2026-12-15-sentry-design-details.md, "Each sender"):
`sentry.py` alone imports the library, and inside it only the two senders the gate calls
reach the library's capture; the page and the printer connector load no Sentry library."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "front" / "src" / "penguin_front"
CAPTURES = {"capture_event", "capture_exception", "capture_message"}


def _modules():
    return sorted(PACKAGE.rglob("*.py"))


def _imports_sentry(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "sentry_sdk"
                                                for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == \
                "sentry_sdk":
            return True
    return False


def test_sentry_py_is_the_only_module_that_imports_the_library():
    found = [path.name for path in _modules()
             if _imports_sentry(ast.parse(path.read_text()))]
    assert found == ["sentry.py"]


def _calls_outside(tree, allowed):
    """(function, call) for each call of the library's capture or logger outside the
    functions named `allowed`."""
    found = []

    def visit(node, function):
        for child in ast.iter_child_nodes(node):
            name = function
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = child.name
            if isinstance(child, ast.Attribute):
                text = ast.unparse(child)
                if child.attr in CAPTURES or re.search(r"\bsentry_sdk\.logger\b", text):
                    if name not in allowed:
                        found.append((name, text))
            visit(child, name)

    visit(tree, None)
    return found


def test_no_code_outside_the_gates_two_senders_calls_the_librarys_capture_or_logger():
    for path in _modules():
        allowed = {"_capture_error", "_capture_line"} if path.name == "sentry.py" else set()
        assert _calls_outside(ast.parse(path.read_text()), allowed) == [], path.name


def test_the_page_and_the_printer_connector_name_no_sentry_library():
    """Read as text: an import, a script's source or an address naming Sentry, in the
    page's code, the Onshape integration's and the printer connector's."""
    pattern = re.compile(r"sentry", re.IGNORECASE)
    found = []
    for folder in ("wizard/src", "onshape/src", "delivery/connector"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in (".js", ".mjs", ".py", ".html", ".toml",
                                                  ".json", ".css"):
                if pattern.search(path.read_text(errors="replace")):
                    found.append(str(path.relative_to(ROOT)))
    assert found == []
