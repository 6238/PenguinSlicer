"""Pieces of the Python connector, read from its own files, so that the two are held to each
other. Its dependencies need not be installed: the settings' writer (`tomli_w`), the requests and
the printer library are never called here, and the lock is lifted out of its module."""

import ast
import importlib
import os
import sys
import types
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2] / "connector"


def _module(name, *without):
    for library in without:
        sys.modules.setdefault(library, types.ModuleType(library))
    if str(PACKAGE) not in sys.path:
        sys.path.insert(0, str(PACKAGE))
    return importlib.import_module(f"penguin_delivery_connector.{name}")


def config():
    """The Python connector's `config` module."""
    return _module("config", "tomli_w")


def printer():
    """The Python connector's `printer` module."""
    return _module("printer", "tomli_w", "requests", "bambulabs_api")


def reports():
    """The Python connector's `telemetry`, `telling`, `printer_messages` and `relay_client` modules."""
    return [_module(name, "requests") for name in ("telemetry", "telling", "printer_messages", "relay_client")]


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


def looking():
    """The Python connector's modules that look at the network, by name."""
    without = ("tomli_w", "requests", "bambulabs_api", "paho", "paho.mqtt", "paho.mqtt.client")
    names = ("looking", "outage", "observe", "certificate", "connection_check", "connection_change", "system_check",
             "last_connection", "config")
    return types.SimpleNamespace(**{name: _module(name, *without) for name in names})
