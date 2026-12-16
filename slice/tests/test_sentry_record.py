"""The record of faults sent, `<work>/sentry/sent.json` (details, "The records of faults sent"):
written at most once a minute on the load line's thread, at once in the excepthook and at a
failure at start; a write that waits leaves a request answered; a record that cannot be read
starts empty."""
import json
import threading

from helpers import FAILSAFE_S, USER_KEY
from penguin_slice import sentry
from penguin_slice.limits import SettingError
from penguin_slice.web import create_app
from sentry_helpers import Clock, made_sender, refused, settings

LOAD = {"event": "slice_service_load", "memory_kb": 1, "running": 0, "waiting": 0}


def test_written_at_most_once_a_minute_on_the_load_lines_thread(tmp_path, monkeypatch):
    writes = []
    real = sentry._write_json
    monkeypatch.setattr(sentry, "_write_json", lambda path, doc: writes.append(path.name) or real(path, doc))
    sender, log, _buffer = made_sender(tmp_path)
    log(refused("slice.no_user_key", event="slice_job"))      # a request's line changes the record...
    assert writes == []                                       # ...and writes nothing
    log(LOAD)
    assert writes == ["sent.json"]
    sender.clock.advance(30)
    log(refused("slice.bad_units", event="slice_job"))
    log(LOAD)
    assert writes == ["sent.json"]                            # within the minute: not again
    sender.clock.advance(31)
    log(LOAD)
    assert writes == ["sent.json"] * 2
    sender.clock.advance(120)
    log(LOAD)
    assert writes == ["sent.json"] * 2                        # nothing changed: nothing written
    stored = json.loads(sender.sent_path.read_text())
    assert set(stored) == {"format", "day", "errors_today", "release_started", "faults"}
    assert stored["errors_today"] == 2 and stored["release_started"].startswith(sender.release + "@")
    entry = next(iter(stored["faults"].values()))
    assert set(entry) == {"first", "last", "sent", "held", "once"}


def test_written_at_once_by_the_excepthook(tmp_path, monkeypatch, sentry_sent):
    monkeypatch.setattr(sentry, "flush", lambda seconds: None)
    sender, _log, _buffer = made_sender(tmp_path)
    handed = []
    try:
        raise OSError("the disk went away")
    except OSError as exc:
        sender.excepthook(lambda *args: handed.append(args[0]))(type(exc), exc, exc.__traceback__)
    assert handed == [OSError]                                # Python's own hook still runs
    assert sentry_sent[0]["message"].startswith("Unexpected failure: OSError in ")
    assert list(json.loads(sender.sent_path.read_text())["faults"])[0].startswith("slice|OSError|")


def test_written_at_once_at_a_failure_at_start(tmp_path, monkeypatch, sentry_sent):
    flushed = []
    monkeypatch.setattr(sentry, "flush", flushed.append)
    (tmp_path / "work").mkdir()
    sender = sentry.Sender(tmp_path / "work", settings(), release="r", clock=Clock())
    sender.start_failed(SettingError("The setting PENGUIN_SLICE_TIME_LIMIT_S is 'abc', which is not ..."))
    (error,) = sentry_sent
    assert error["message"] == "Slice service failed at start: PENGUIN_SLICE_TIME_LIMIT_S (slice service)"
    assert error["fingerprint"] == ["slice", "start_failed", "PENGUIN_SLICE_TIME_LIMIT_S"]
    assert error["extra"]["setting"] == "PENGUIN_SLICE_TIME_LIMIT_S"
    assert flushed == [sentry.SENTRY_FLUSH_S]
    assert json.loads(sender.sent_path.read_text())["errors_today"] == 1


def test_a_write_that_waits_leaves_a_request_answered(tmp_path, monkeypatch):
    entered, release = threading.Event(), threading.Event()

    def waiting_write(path, document):
        entered.set()
        release.wait(FAILSAFE_S)
    monkeypatch.setattr(sentry, "_write_json", waiting_write)
    app = create_app(tmp_path / "work", start_sweeper=False)
    log = app.extensions["penguin_slice_log"]
    log(refused("slice.no_user_key", event="slice_job"))
    load_thread = threading.Thread(target=log, args=(LOAD,), daemon=True)
    load_thread.start()
    assert entered.wait(FAILSAFE_S)                           # the load line's thread waits on the folder
    client = app.test_client()
    assert client.get("/slices/j1").status_code == 400        # a request's line meanwhile: answered
    assert client.get("/slices", headers={"X-Penguin-User-Key": USER_KEY}).status_code == 200
    release.set()
    load_thread.join(FAILSAFE_S)
    assert not load_thread.is_alive()


def test_a_record_that_cannot_be_read_starts_empty(tmp_path, sentry_sent):
    (tmp_path / "sentry").mkdir()
    (tmp_path / "sentry" / "sent.json").write_text("{not json")
    sender, log, _buffer = made_sender(tmp_path)
    assert sender._record["faults"] == {}
    log(refused("slice.no_user_key", event="slice_job"))
    assert len(sentry_sent) == 1


def test_a_record_that_cannot_be_written_is_said_and_kept_for_the_next_write(tmp_path, capsys):
    sender, log, _buffer = made_sender(tmp_path)
    (tmp_path / "sentry").write_text("a file where the folder goes")
    log(refused("slice.no_user_key", event="slice_job"))
    sender.write_record(force=True)
    assert "sentry: record not written: FileExistsError" in capsys.readouterr().err
    assert sender._dirty                                       # tried again at the next write
