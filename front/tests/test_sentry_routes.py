"""Every event has a row (docs/specs/2026-12-15-sentry-design-details.md, "Every event has a
row"): every literal event the front server and the relay pass to a write is read with `ast`,
and each must have a row of `sentry.ROUTES`; an event with no row at run time is counted in
`unrouted` and sent nowhere."""

import ast
import re
from pathlib import Path

import penguin_delivery_relay
from penguin_delivery_relay import telemetry

from penguin_front import sentry
from sentry_helpers import routed

FRONT = Path(sentry.__file__).resolve().parent
RELAY = Path(penguin_delivery_relay.__file__).resolve().parent
EVENT = re.compile(r"[a-z][a-z0-9_]*")


def _literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str) \
            and EVENT.fullmatch(node.value):
        return node.value
    return None


def _written(folder, *, relay):
    """(component, event) for each literal event passed to a write in `folder`'s code."""
    found = set()
    for path in sorted(folder.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.args):
                continue
            name, first = node.func.attr, _literal(node.args[0])
            if name == "write_as" and len(node.args) > 1 and first:
                if _literal(node.args[1]):
                    found.add((first, _literal(node.args[1])))
            elif name == "_log_function" and len(node.args) > 1 and first:
                if _literal(node.args[1]):
                    found.add((first, _literal(node.args[1])))
            elif first is None:
                continue
            elif not relay and name == "write":
                found.add(("front", first))
            elif relay and name in ("log", "log_fields"):
                found.add(("relay", first))
            elif relay and name == "log_connector":
                found.add(("connector", first))
    return found


def test_every_literal_event_written_has_a_row_in_sentry_routes():
    events = _written(FRONT, relay=False) | _written(RELAY, relay=True)
    assert len(events) > 100                     # the reading finds the writes
    missing = sorted(f"{component} {event}" for component, event in events
                     if sentry.row_of(component, event) is None)
    assert missing == [], ("give the event a row in `sentry.ROUTES`: " + ", ".join(missing))


def test_every_event_of_the_connectors_telemetry_has_its_row():
    for event in [*telemetry.EVENTS, "printer_message"]:
        assert sentry.row_of("connector", event) is sentry.CONNECTOR


def test_an_event_with_no_row_is_sent_nowhere_and_counted(tmp_path, clock, sentry_sent,
                                                           sentry_lines):
    sender, log, _said = routed(tmp_path, clock)
    log.write("an_event_no_one_wrote_before", detail="x")
    log.write_as("relay", "nor_this_one")
    assert (sentry_sent, sentry_lines, sender.unrouted) == ([], [], 2)
