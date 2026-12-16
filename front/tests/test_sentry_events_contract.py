"""The front server's kinds and attributes against the contract (contracts/sentry-events.md,
with contracts/examples/sentry-events.json), both ways: the kinds its builders send and the
names its code holds are exactly those the example gives the front server, no more and no
fewer."""

import json
from pathlib import Path
from types import SimpleNamespace

from penguin_front import sentry
from sentry_helpers import routed
from test_sentry_rows import ROWS

EXAMPLE = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                      "sentry-events.json").read_text())


def test_the_common_names_the_error_only_names_and_the_tags_are_the_contracts():
    assert list(sentry.COMMON) == EXAMPLE["common"]
    assert list(sentry.ERROR_ONLY) == EXAMPLE["error_only"]
    assert list(sentry.TAGS) == EXAMPLE["tags"]
    assert set(sentry.COMPONENTS.values()) | {"connector"} <= set(EXAMPLE["components"])


def test_the_front_servers_kinds_and_each_ones_attributes_are_the_contracts():
    assert sorted(sentry.KINDS) == sorted(EXAMPLE["senders"]["front"]["kinds"])
    for kind, (_level, attributes) in sentry.KINDS.items():
        assert list(attributes) == EXAMPLE["kinds"][kind], kind


def test_the_run_figures_of_the_front_servers_work_are_the_contracts():
    for work, figures in sentry.RUN_FIGURES.items():
        assert work in EXAMPLE["work"]
        assert list(figures) == EXAMPLE["run_figures"][work], work


def test_the_kinds_the_builders_send_are_every_kind_the_contract_gives_the_front_server(
        tmp_path, clock, sentry_sent, sentry_lines):
    """Read from the builders, not typed again: every row's line routed, and a repeat."""
    sender, log, _said = routed(tmp_path, clock)
    sender.hosted = True
    for component, event, fields, _expected in ROWS:
        log.write_as(component, event, **fields)
        clock.advance(61)
    log.write("following_failed", slice="j1")               # again: a repeat line
    # Six faults of one connector, each its own class: the sixth is a `connector` line.
    classes = [f"Error{n}" for n in range(sentry.SENTRY_ERRORS_PER_CONNECTOR_DAY + 1)]
    sender.connector = SimpleNamespace(known_functions=frozenset(),
                                       known_classes=frozenset(classes))
    sender._record["errors_today"] = 0
    for kind in classes:
        log.write_as("connector", "error", verified=True, connector="c9", level="error",
                     kind=kind, message="m")
    assert [line["attributes"]["exception_class"] for line in sentry_lines
            if line["attributes"]["kind"] == "connector"
            and line["attributes"]["connector"] == "c9"] == ["Error5"]
    sent = {"error"} if sentry_sent else set()
    sent |= {line["attributes"]["kind"] for line in sentry_lines}
    assert sent == set(EXAMPLE["senders"]["front"]["kinds"])
    assert EXAMPLE["line_only"] == ["kind"]           # every log line names its kind
    for line in sentry_lines:
        assert line["attributes"]["kind"] in sentry.KINDS
        if line["attributes"]["kind"] == "early_warning":
            assert line["attributes"]["warning"] in EXAMPLE["warnings"]
        if line["attributes"]["kind"] == "run":
            assert line["attributes"]["work"] in EXAMPLE["work"]
            assert line["attributes"]["event"] in EXAMPLE["run_events"]
            assert line["attributes"].get("outcome", "running") in EXAMPLE["outcomes"]
    for event in sentry_sent:
        assert set(sentry.TAGS) >= set(event["tags"])
        assert {"title", "incident"} <= set(event["extra"])
