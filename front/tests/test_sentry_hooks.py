"""The front server's own excepthooks (docs/specs/2026-12-15-sentry-design-details.md,
"Exceptions the library would catch itself go to the gate"): `sys.excepthook` and
`threading.excepthook` write `unexpected_exit` or `thread_failed`, pass the gate, write the
record of faults sent at once, flush for at most SENTRY_FLUSH_S, and hand on to Python's
hook."""

import sys
import threading

from penguin_front import sentry
from sentry_helpers import routed


def _raised(message):
    try:
        raise RuntimeError(message)
    except RuntimeError as exc:
        return exc


def test_the_main_threads_hook_writes_the_line_sends_records_flushes_and_prints_nothing_more(
        tmp_path, clock, sentry_sent, monkeypatch):
    sender, log, _said = routed(tmp_path, clock)
    handed, flushed = [], []
    monkeypatch.setattr(sys, "excepthook", lambda *args: handed.append(args))
    monkeypatch.setattr(sentry, "flush", lambda timeout_s: flushed.append(timeout_s))
    restore = sentry.install_hooks(log, sender)
    try:
        exc = _raised("the main thread failed")
        sys.excepthook(RuntimeError, exc, exc.__traceback__)
    finally:
        restore()
    [event] = sentry_sent
    assert event["fingerprint"][:2] == ["front", "RuntimeError"]
    assert event["message"].startswith("Unexpected failure: RuntimeError in _raised")
    assert event["extra"]["event"] == "unexpected_exit"
    assert (tmp_path / "state" / sentry.RECORD_NAME).is_file()     # written at once
    assert flushed == [sentry.SENTRY_FLUSH_S] and sentry.SENTRY_FLUSH_S <= 2
    assert handed == []            # Python's own hook would print the exception whole


def test_a_threads_hook_names_the_thread_and_prints_nothing_more(
        tmp_path, clock, sentry_sent, monkeypatch):
    sender, log, _said = routed(tmp_path, clock)
    handed = []
    monkeypatch.setattr(threading, "excepthook", handed.append)
    monkeypatch.setattr(sentry, "flush", lambda timeout_s: None)
    restore = sentry.install_hooks(log, sender)
    try:
        def fail():
            raise ValueError("in a thread")

        thread = threading.Thread(target=fail, name="following-j1")
        thread.start()
        thread.join()
    finally:
        restore()
    [event] = sentry_sent
    assert event["extra"]["event"] == "thread_failed"
    assert event["extra"]["thread"] == "following-j1"
    assert event["fingerprint"][1] == "ValueError"
    assert handed == []


def test_a_thousand_threads_failing_alike_are_one_error_and_repeats(tmp_path, clock,
                                                                   sentry_sent, monkeypatch):
    sender, log, _said = routed(tmp_path, clock)
    monkeypatch.setattr(threading, "excepthook", lambda args: None)
    monkeypatch.setattr(sentry, "flush", lambda timeout_s: None)
    restore = sentry.install_hooks(log, sender)
    try:
        for n in range(1000):
            def fail(n=n):
                raise RuntimeError(f"failure number {n}")    # a fault's name holds no text

            thread = threading.Thread(target=fail, name="following-j")
            thread.start()
            thread.join()
    finally:
        restore()
    assert len(sentry_sent) == 1
    assert len(sentry_sent) <= sentry.SENTRY_ERRORS_PER_DAY


def test_restoring_puts_pythons_hooks_back(tmp_path, clock):
    sender, log, _said = routed(tmp_path, clock)
    before = (sys.excepthook, threading.excepthook)
    restore = sentry.install_hooks(log, sender)
    assert (sys.excepthook, threading.excepthook) != before
    restore()
    assert (sys.excepthook, threading.excepthook) == before
