"""The sender's edges: the hooks' own failures, a record of another format, records that cannot
be written, the held error refused, the transport's 429, the library's callbacks on an event
with less in it, and sentry-test in this process with the library stubbed (its subprocess
test, tests/test_sentry_test_command.py, holds what reaches Sentry)."""
import io
import json
import sys
from types import SimpleNamespace

from penguin_slice import __main__ as cli
from penguin_slice import sentry
from sentry_helpers import Clock, made_sender, refused, settings
from sentry_ingest import KEY

LOOPBACK = f"http://{KEY}@127.0.0.1:9/1"


def test_an_excepthook_whose_own_work_fails_still_hands_on_to_pythons(tmp_path, monkeypatch):
    sender, _log, _buffer = made_sender(tmp_path)
    monkeypatch.setattr(sender, "exception_line", lambda *args, **kwargs: 1 / 0)
    handed = []
    sender.excepthook(lambda *args: handed.append("sys"))(ValueError, ValueError("x"), None)
    sender.thread_excepthook(lambda args: handed.append("thread"))(
        SimpleNamespace(exc_type=ValueError, exc_value=ValueError("y"), exc_traceback=None, thread=None))
    assert handed == ["sys", "thread"]


def test_a_thread_hook_with_no_exception_hands_on_and_sends_nothing(tmp_path, sentry_sent):
    sender, _log, _buffer = made_sender(tmp_path)
    handed = []
    sender.thread_excepthook(handed.append)(SimpleNamespace(exc_type=SystemExit, exc_value=None,
                                                            exc_traceback=None, thread=None))
    assert len(handed) == 1 and sentry_sent == []


def test_an_exception_before_any_log_is_routed_straight(tmp_path, sentry_sent, monkeypatch):
    monkeypatch.setattr(sentry, "flush", lambda seconds: None)
    sender = sentry.Sender(tmp_path, settings(), release="r", clock=Clock(), memory_limit=0)
    monkeypatch.setattr(sys, "excepthook", lambda *args: None)          # Python's own, quiet
    sender.install_hooks()                                              # conftest puts both back after
    sys.excepthook(KeyError, KeyError("early"), None)
    assert [e["extra"]["exception_class"] for e in sentry_sent] == ["KeyError"]


def test_a_record_of_running_of_another_format_is_unreadable(tmp_path, sentry_lines):
    (tmp_path / "sentry").mkdir()
    (tmp_path / "sentry" / "running.json").write_text(json.dumps({"format": 2}))
    _sender, _log, buffer = made_sender(tmp_path, running_record=True)
    assert [line["event"] for line in buffer.read(0)["lines"]] == ["running_record_unreadable"]


def test_a_record_of_running_that_cannot_be_written_is_said(tmp_path, capsys):
    (tmp_path / "sentry").write_text("a file where the folder goes")
    made_sender(tmp_path, running_record=True)
    assert "sentry: record of running not written: " in capsys.readouterr().err


def test_sentry_tests_sender_writes_no_record(tmp_path):
    sender = sentry.Sender(tmp_path / "work", settings(), release="r", clock=Clock(), memory_limit=0, test=True)
    sender._dirty = True
    sender.write_record(force=True)
    sender.write_running()
    assert not (tmp_path / "work").exists()


def test_a_held_error_refused_is_a_drop(tmp_path, monkeypatch, capsys):
    def refusing(event):
        raise ConnectionError("down")
    monkeypatch.setattr(sentry, "SENDER", refusing)
    sender, _log, _buffer = made_sender(tmp_path)
    before = sentry.drops()
    for n in range(sentry.SENTRY_ERRORS_PER_DAY + 1):
        sender.decide(["slice", f"f{n}"])
    assert sentry.drops() == before + 1


def test_the_transport_counts_a_429_and_no_other_dropped_event(capsys):
    before = sentry.drops()
    sentry._CountingTransport.on_dropped_event(None, "status_429")
    sentry._CountingTransport.on_dropped_event(None, "other")
    assert sentry.drops() == before + 1
    assert capsys.readouterr().err == "sentry: not sent: status_429 (error)\n"


def test_before_send_on_an_event_with_no_contexts_and_an_exception_with_no_frames():
    kept = sentry.before_send({"level": "error", "exception": {"values": [{"type": "T", "value": "v"}]}})
    assert kept == {"level": "error", "exception": {"values": [{"type": "T", "value": "v"}]}}


def test_a_refusal_with_no_code_sends_nothing(tmp_path, sentry_sent, sentry_lines):
    _sender, log, _buffer = made_sender(tmp_path)
    log(refused(None))
    assert (sentry_sent, sentry_lines) == ([], [])


def test_sentry_test_in_this_process(tmp_path, monkeypatch, sentry_sent, sentry_lines):
    started, flushed = [], []
    monkeypatch.setattr(sentry, "init_sdk", lambda *args, **kwargs: started.append(args))
    monkeypatch.setattr(sentry, "flush", flushed.append)
    out = io.StringIO()
    assert sentry.send_test("m1", environ={}, stdout=out) == 1 and "no DSN" in out.getvalue()
    assert sentry.send_test("m1", environ={"PENGUIN_SENTRY_REQUIRED": "x"}, stdout=out) == 2
    monkeypatch.chdir(tmp_path)
    assert sentry.send_test("m1", environ={"PENGUIN_SENTRY_DSN": LOOPBACK}, stdout=out) == 0
    assert started == [(LOOPBACK, None)] and flushed == [sentry.TEST_FLUSH_S]
    (error,) = sentry_sent
    (line,) = sentry_lines
    assert error["message"].endswith(" m1") and line["body"].endswith(" m1")
    assert KEY not in json.dumps([error, line]) and "[address]" in json.dumps(error)


def test_the_command_line_runs_sentry_test(monkeypatch):
    monkeypatch.setattr(sentry, "send_test", lambda mark: f"sent {mark}")
    assert cli.main(["sentry-test", "--mark", "m2"]) == "sent m2"
