"""The slice service's ceilings a UTC day (details, "Long work", "Ceilings"): 17,280 progress
lines, 4,000 start and finish lines and 1,000 other lines. Past the progress ceiling only
progress is held, and a finish line is never lost to it; each held line is counted and the
first past each ceiling printed once."""
import pytest

from penguin_slice import sentry
from sentry_helpers import finished, made_sender

PROGRESS = {"event": "slice_job_progress", "job": "j1", "stage": "slicing", "elapsed_s": 5.0}


def test_the_ceilings_of_a_day():
    assert sentry.CEILINGS == {"run": ("SLICE_RUN_LINES_PER_DAY", 4_000),
                               "progress": ("SLICE_PROGRESS_LINES_PER_DAY", 17_280),
                               "other": ("SLICE_OTHER_LINES_PER_DAY", 1_000)}


@pytest.fixture
def low(monkeypatch):
    """Each ceiling a hundredth of its figure or less, so that a test passes it in a few lines."""
    for ceiling, figure in {"run": 40, "progress": 50, "other": 10}.items():
        monkeypatch.setitem(sentry.CEILINGS, ceiling, (sentry.CEILINGS[ceiling][0], figure))


def test_past_the_progress_ceiling_only_progress_is_held(tmp_path, sentry_lines, capsys, low):
    sender, _log, _buffer = made_sender(tmp_path)
    for _ in range(50 + 5):
        sender.route(PROGRESS)
    sender.route(finished(state="done"))
    sender.route({"event": "slice_service_started"})
    events = [line["attributes"].get("event") for line in sentry_lines]
    assert events.count("progress") == 50
    assert events[-2] == "finish" and sentry_lines[-1]["kind"] == "container"
    assert sender.counts["lines_held"] == 5
    printed = capsys.readouterr().err.splitlines()
    assert printed == [line for line in printed if "SLICE_PROGRESS_LINES_PER_DAY (50)" in line] and len(printed) == 1


def test_start_and_finish_lines_have_their_own_ceiling(tmp_path, sentry_lines, low):
    sender, _log, _buffer = made_sender(tmp_path)
    for n in range(40 // 2 + 1):
        sender.route(finished(job=f"j{n}", state="queued"))
        sender.route(finished(job=f"j{n}", state="done"))
    assert len(sentry_lines) == 40
    sender.route(PROGRESS)
    assert sentry_lines[-1]["attributes"]["event"] == "progress"            # progress has its own
    sender.clock.advance(86_400)                                            # a new UTC day
    sender.route(finished(job="next", state="queued"))
    assert sentry_lines[-1]["attributes"]["job"] == "next"


def test_other_lines_stop_at_their_ceiling(tmp_path, sentry_lines, low):
    sender, _log, _buffer = made_sender(tmp_path)
    for _ in range(10 + 10):
        sender.route({"event": "slice_service_started"})
    assert len(sentry_lines) == 10
    sender.route(finished(state="done"))
    assert sentry_lines[-1]["kind"] == "run"
    assert sender.counts["lines_held"] == 10
