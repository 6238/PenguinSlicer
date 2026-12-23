"""Pieces of the Python connector, read from its own files, so that the two are held to each
other. Its dependencies need not be installed: the settings' writer (`tomli_w`) is never
called here, and the lock is lifted out of its module."""

import ast
import os
import sys
import types
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2] / "connector"


def config():
    """The Python connector's `config` module."""
    sys.modules.setdefault("tomli_w", types.ModuleType("tomli_w"))
    if str(PACKAGE) not in sys.path:
        sys.path.insert(0, str(PACKAGE))
    from penguin_delivery_connector import config as module

    return module


def run_lock():
    """The Python connector's `RunLock`, with the system's calls it takes the lock by."""
    source = (PACKAGE / "penguin_delivery_connector" / "pairing.py").read_text(encoding="utf-8")
    wanted = ("RunLock", "_lock", "_unlock")
    tree = ast.parse(source)
    tree.body = [node for node in tree.body if getattr(node, "name", None) in wanted]
    assert len(tree.body) == len(wanted), "pairing.py no longer holds the lock as it did"
    names = {"os": os, "fcntl": None, "msvcrt": None}
    for module in ("fcntl", "msvcrt"):
        try:
            names[module] = __import__(module)
        except ImportError:
            pass
    exec(compile(tree, "pairing.py", "exec"), names)
    return names["RunLock"]
