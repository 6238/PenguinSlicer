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


def test_the_library_is_started_bare(tmp_path, monkeypatch):
    """Each option of `init_sdk` that keeps the library from capturing or adding anything by
    itself: with one of them changed, the library's own integrations (threads, logging),
    local variables, a server name or a long wait at exit would come back."""
    from sentry_sdk.integrations.atexit import AtexitIntegration

    from front_helpers import environ
    from penguin_front import sentry
    from penguin_front.settings import Settings

    given = {}
    monkeypatch.setattr(sentry.sentry_sdk, "init", lambda **options: given.update(options))
    for name in ("SENDER", "LINE_SENDER", "CURRENT"):
        monkeypatch.setattr(sentry, name, getattr(sentry, name))
    settings = Settings.from_environ(environ(
        tmp_path, PENGUIN_SENTRY_DSN="http://0123456789abcdef0123456789abcdef@127.0.0.1:9/1"))
    assert sentry.init_sdk(settings, release="r" * 40)
    assert given["default_integrations"] is False
    assert given["auto_enabling_integrations"] is False
    assert [type(i) for i in given["integrations"]] == [AtexitIntegration]
    assert given.get("send_default_pii", False) is False               # no personal data
    assert given["include_local_variables"] is False
    assert given["attach_stacktrace"] is False
    assert given["server_name"] == ""
    assert given["shutdown_timeout"] == 0
    assert given["max_breadcrumbs"] == 0
    assert given["enable_logs"] is True
    assert given["before_send"] is sentry.before_send
    assert given["before_send_log"] is sentry.before_send_log


def test_the_page_and_the_printer_connector_name_no_sentry_library():
    """Read as text: an import, a script's source or an address naming Sentry, in the
    page's code, the Onshape integration's and the printer connector's."""
    pattern = re.compile(r"sentry", re.IGNORECASE)
    found = []
    for folder in ("wizard/src", "onshape/src", "delivery/connector-rust/src"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in (".js", ".mjs", ".py", ".rs", ".html",
                                                  ".json", ".css"):
                if pattern.search(path.read_text(errors="replace")):
                    found.append(str(path.relative_to(ROOT)))
    assert found == []
    assert not pattern.search((ROOT / "delivery/connector-rust/Cargo.lock").read_text())
