"""Every literal event the slice service writes has a row in sentry.ROUTES (details, "Every
event has a row"): read from the package with ast, so a new event with no row fails here. An
event with no row at run time is sent nowhere and counted (`unrouted`)."""
import ast

from helpers import SLICE_ROOT
from penguin_slice import sentry
from sentry_helpers import made_sender

PACKAGE = SLICE_ROOT / "src" / "penguin_slice"


def literal_events():
    """Every {"event": "<name>", ...} written in the package, with where it is."""
    found = {}
    for path in sorted(PACKAGE.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and key.value == "event" \
                            and isinstance(value, ast.Constant) and isinstance(value.value, str):
                        found.setdefault(value.value, f"{path.name}:{node.lineno}")
    return found


def test_every_literal_event_has_a_row():
    events = literal_events()
    assert "slice_job" in events and "slice_service_load" in events          # the reading works
    missing = {event: where for event, where in events.items() if event not in sentry.ROUTES}
    assert not missing, f"give the event a row in `sentry.ROUTES`: {missing}"


def test_an_event_with_no_row_is_sent_nowhere_and_counted(tmp_path, sentry_sent, sentry_lines):
    sender, log, _buffer = made_sender(tmp_path)
    log({"event": "an_event_with_no_row", "detail": "x"})
    assert (sentry_sent, sentry_lines, sender.counts["unrouted"]) == ([], [], 1)
