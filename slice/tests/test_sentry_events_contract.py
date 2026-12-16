"""The slice service's kinds and attributes equal the example's for `slice`, both ways
(contracts/sentry-events.md): the sender's tables against contracts/examples/sentry-events.json,
and every name a routed line or error carries within them."""
import json

from helpers import CONTRACTS
from penguin_slice import sentry
from sentry_helpers import finished, made_sender, refused

EXAMPLE = json.loads((CONTRACTS / "examples" / "sentry-events.json").read_text())


def test_the_kinds_are_the_examples_for_the_slice_service_both_ways():
    assert set(sentry.KINDS) == set(EXAMPLE["senders"]["slice"]["kinds"])


def test_each_kinds_attributes_and_the_slice_jobs_figures_are_the_examples_both_ways():
    for kind in sentry.KINDS:
        assert set(sentry.KIND_ATTRIBUTES[kind]) == set(EXAMPLE["kinds"][kind]), kind
    assert set(sentry.RUN_FIGURES["slice_job"]) == set(EXAMPLE["run_figures"]["slice_job"])
    assert set(sentry.COMMON) == set(EXAMPLE["common"])
    assert set(sentry.ERROR_ONLY) == set(EXAMPLE["error_only"])
    assert set(sentry.LINE_ONLY) == set(EXAMPLE["line_only"])
    assert set(sentry.TAGS) == set(EXAMPLE["tags"])
    assert sentry.COMPONENT in EXAMPLE["components"]
    assert set(sentry.WARNINGS) <= set(EXAMPLE["warnings"])


def corpus():
    """A line for each row that sends something."""
    return [finished(state="queued", part_count=1, plate_bytes=10), {"event": "slice_job_progress", "job": "j1",
                                                                       "stage": "slicing", "elapsed_s": 5.0},
            finished(code="slice.orca_crashed", exit_code=None, signal=11),
            finished(state="cancelled", cancel_reason="requested"), refused("slice.busy", event="slice_job"),
            refused("slice.unknown_job"), refused("slice.no_user_key", user_key=None),
            {"event": "slice_sweeper_error", "traceback": "x"},
            {"event": "slice_near_limit", "job": "j1", "limit": "time", "value": 200, "bound": 240, "share": 0.83},
            {"event": "slice_service_started", "host": "::", "port": 1}, {"event": "slice_service_stopped",
                                                                           "how": "drained"},
            {"event": "slice_service_load", "memory_kb": 900, "running": 0, "waiting": 0}]


def test_every_name_a_routed_line_or_error_carries_is_the_contracts(tmp_path, sentry_sent, sentry_lines):
    sender, log, _buffer = made_sender(tmp_path, memory_limit=1000)
    for line in corpus() * 2:                   # the second time: repeat lines
        log(line)
    sender.clock.advance(120)
    log(finished(code="slice.orca_crashed"))
    produced = {line["kind"] for line in sentry_lines} | ({"error"} if sentry_sent else set())
    assert produced == set(sentry.KINDS)
    allowed_common = set(EXAMPLE["common"])
    for line in sentry_lines:
        assert line["attributes"]["kind"] == line["kind"]        # every log line names its kind
        names = set(EXAMPLE["kinds"][line["kind"]]) | allowed_common | set(EXAMPLE["line_only"])
        if line["kind"] == "run":
            names |= set(EXAMPLE["run_figures"]["slice_job"])
        if line["kind"] == "error":              # an error held, sent as a line
            names |= set(EXAMPLE["error_only"])
        assert set(line["attributes"]) <= names, (line["kind"], set(line["attributes"]) - names)
    for event in sentry_sent:
        names = set(EXAMPLE["kinds"]["error"]) | allowed_common | set(EXAMPLE["error_only"])
        assert set(event["extra"]) <= names, set(event["extra"]) - names
        assert set(event["tags"]) <= set(EXAMPLE["tags"])
