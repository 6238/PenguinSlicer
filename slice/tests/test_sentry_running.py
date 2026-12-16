"""The record of running, `<work>/sentry/running.json` (details, "Slice service restarted
without a stop"): one error naming the slice jobs of a process that never stopped, none after a
stop, a line for a record that cannot be read; kept up to date at each slice job's start and
end and given `stopped_at` at the stop; left alone by the scratch cleanup."""
import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from penguin_slice import sentry
from penguin_slice.service import clean_stale_scratch
from penguin_slice.web import create_app
from sentry_helpers import RELEASE, START, Clock, finished, made_sender, settings


def record(work, **fields):
    (work / "sentry").mkdir(parents=True)
    document = {"format": 1, "process": "p0ld", "release": "c" * 40, "started_at": 1, "refreshed_at": 2,
                "jobs": [], "stopped_at": None, **fields}
    (work / "sentry" / "running.json").write_text(json.dumps(document))


def started_on(work, clock=None):
    sender = sentry.Sender(work, settings(), release=RELEASE, clock=clock or Clock(), memory_limit=0)
    return sender, create_app(work, start_sweeper=False, sentry=sender)


def test_a_record_never_stopped_gives_one_error_naming_its_two_slice_jobs(tmp_path, sentry_sent):
    work = tmp_path / "work"
    seen = int((START - 3600) * 1000)                          # an hour before this start
    record(work, jobs=["j1", "j2"], refreshed_at=seen)
    started_on(work)
    (error,) = sentry_sent
    hhmm = datetime.fromtimestamp(seen / 1000, timezone.utc).astimezone(ZoneInfo("America/Los_Angeles"))
    assert error["message"] == \
        f"Slice service restarted without a stop: not seen since {hhmm:%H:%M} (slice service)"
    assert error["fingerprint"] == ["slice", "restarted_without_stop"]
    assert (error["extra"]["jobs"], error["extra"]["previous_process"], error["extra"]["since"]) == \
        (["j1", "j2"], "p0ld", seen)


def test_a_record_seen_on_another_day_shows_its_day(tmp_path, sentry_sent):
    work = tmp_path / "work"
    record(work, refreshed_at=int((START - 3 * 86_400) * 1000))
    started_on(work)
    assert "not seen since " in sentry_sent[0]["message"]
    words = sentry_sent[0]["message"].split("not seen since ")[1]
    assert words[3] == " " and words[6] == "-"               # "Ddd MM-DD HH:MM"


def test_a_record_with_stopped_at_gives_none(tmp_path, sentry_sent):
    work = tmp_path / "work"
    record(work, jobs=["j1"], stopped_at=5)
    started_on(work)
    assert sentry_sent == []


def test_a_record_that_cannot_be_read_is_a_line_and_is_written_over(tmp_path, sentry_sent, sentry_lines):
    work = tmp_path / "work"
    (work / "sentry").mkdir(parents=True)
    (work / "sentry" / "running.json").write_text("{cut off")
    sender, app = started_on(work)
    lines = app.test_client().get("/log?after=0").get_json()["lines"]
    assert [line["event"] for line in lines] == ["running_record_unreadable"]
    assert sentry_sent == [] and [line["kind"] for line in sentry_lines] == ["container"]
    rewritten = json.loads(sender.running_path.read_text())
    assert (rewritten["format"], rewritten["stopped_at"], rewritten["process"]) == \
        (1, None, app.extensions["penguin_slice_log_buffer"].process)


def test_this_process_keeps_its_record_up_to_date_and_marks_its_stop(tmp_path):
    sender, log, buffer = made_sender(tmp_path / "work", running_record=True)
    first = json.loads(sender.running_path.read_text())
    assert first == {"format": 1, "process": buffer.process, "release": RELEASE, "started_at": first["started_at"],
                     "refreshed_at": first["refreshed_at"], "jobs": [], "stopped_at": None}
    log(finished(job="j1", state="queued"))
    log(finished(job="j2", state="queued"))
    sender.wait_records()
    assert json.loads(sender.running_path.read_text())["jobs"] == ["j1", "j2"]
    log(finished(job="j1", state="done"))
    sender.wait_records()
    assert json.loads(sender.running_path.read_text())["jobs"] == ["j2"]
    sender.clock.advance(60)
    log({"event": "slice_service_load", "memory_kb": 1, "running": 1, "waiting": 0})
    assert json.loads(sender.running_path.read_text())["refreshed_at"] == int((START + 60) * 1000)
    log({"event": "slice_service_stopped", "how": "drained", "files_lost": []})
    assert json.loads(sender.running_path.read_text())["stopped_at"] == int((START + 60) * 1000)


def test_the_scratch_cleanup_leaves_the_records_alone(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path, running_record=True)
    sender.write_record(force=True)
    clean_stale_scratch(tmp_path)
    assert sender.running_path.is_file() and sender.sent_path.is_file()
