"""Only sentry.py imports sentry_sdk, and nothing outside its gate captures: no other code of
the slice service calls the library's capture_event, capture_exception or logger, read with
ast (details, "Each sender"). The library's own capture is off: no integration but atexit."""
import ast

import pytest

from helpers import SLICE_ROOT
from penguin_slice import sentry

PACKAGE = SLICE_ROOT / "src" / "penguin_slice"
SOURCES = sorted(PACKAGE.rglob("*.py"))
CAPTURES = {"capture_event", "capture_exception", "capture_message", "logger"}


def imports_of(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            yield node.module


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_only_the_sender_imports_the_library(path):
    imported = [name for name in imports_of(ast.parse(path.read_text())) if name.split(".")[0] == "sentry_sdk"]
    if path.name == "sentry.py":
        assert imported
    else:
        assert imported == [], f"{path.name} imports {imported}: only sentry.py may"


def test_only_the_two_sending_functions_call_the_librarys_captures():
    tree = ast.parse((PACKAGE / "sentry.py").read_text())
    callers = set()
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef):
            continue
        for node in ast.walk(function):
            if isinstance(node, ast.Attribute) and node.attr in CAPTURES \
                    and isinstance(node.value, ast.Name) and node.value.id in ("sentry_sdk", "sentry_logger"):
                callers.add(function.name)
            if isinstance(node, ast.Attribute) and node.value.__class__ is ast.Name \
                    and node.value.id == "sentry_logger":
                callers.add(function.name)
    assert callers == {"_sdk_send_error", "_sdk_send_line"}


def test_the_library_is_started_bare(monkeypatch):
    given = {}
    monkeypatch.setattr(sentry.sentry_sdk, "init", lambda **options: given.update(options) or None)
    sentry.init_sdk("http://0123456789abcdef0123456789abcdef@127.0.0.1:9/1", "r", log_flush_s=0.05)
    assert given["default_integrations"] is False and given["auto_enabling_integrations"] is False
    assert [type(i).__name__ for i in given["integrations"]] == ["AtexitIntegration"]
    assert "send_default_pii" not in given or given["send_default_pii"] is False     # no personal data
    assert (given["include_local_variables"], given["attach_stacktrace"], given["server_name"],
            given["shutdown_timeout"], given["enable_logs"]) == (False, False, "", 0, True)
    assert given["before_send"] is sentry.before_send and given["before_send_log"] is sentry.before_send_log
