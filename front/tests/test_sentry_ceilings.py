"""The front server's line ceilings (docs/specs/2026-12-15-sentry-design-details.md,
"Ceilings"): run lines, run progress lines, slow lines and other lines, each held past its
day's figure, printed once and counted in `lines_held`; a new UTC day starts each again."""

import pytest

from penguin_front import sentry
from sentry_helpers import routed


def test_the_figures_are_the_designs():
    assert sentry.CEILINGS == {"run": 3000, "progress": 10000, "slow": 2000, "other": 3000}


WRITES = {
    "run": lambda log, n: log.write("sweep_started", run=f"{n:012x}"),
    "progress": lambda log, n: log.write_as("relay", "delivery_progress", delivery=f"d{n}"),
    "slow": lambda log, n: log.write("slow_request", direction="in", type="page",
                                     duration_s=3, n=n),
    "other": lambda log, n: log.write("start", version=f"v{n}"),
}


@pytest.mark.parametrize("ceiling", sorted(WRITES))
def test_each_kind_of_line_is_held_past_its_ceiling_printed_once_and_counted(
        tmp_path, clock, sentry_lines, monkeypatch, ceiling):
    monkeypatch.setitem(sentry.CEILINGS, ceiling, 3)
    sender, log, said = routed(tmp_path, clock)
    for n in range(5):
        WRITES[ceiling](log, n)
    assert len(sentry_lines) == 3
    assert sender.total["lines_held"] == 2
    assert sender.total["slow_lines_held"] == (2 if ceiling == "slow" else 0)
    assert said == [f"sentry: lines held: {ceiling} lines past 3 today"]
    clock.advance(86400)                                  # a new UTC day
    WRITES[ceiling](log, 9)
    assert len(sentry_lines) == 4


def test_a_finish_line_is_never_held_by_the_progress_ceiling(tmp_path, clock, sentry_lines,
                                                             monkeypatch):
    monkeypatch.setitem(sentry.CEILINGS, "progress", 1)
    _sender, log, _said = routed(tmp_path, clock)
    for n in range(4):
        log.write_as("relay", "delivery_progress", delivery="d1", n=n)
    log.write_as("relay", "delivery_ended", delivery="d1", ended="done")
    assert [line["attributes"]["event"] for line in sentry_lines] == ["progress", "finish"]
