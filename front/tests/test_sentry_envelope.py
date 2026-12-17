"""The allowed envelope (docs/specs/2026-12-15-sentry-design-details.md, "The allowed
envelope" and "What a log line needs"): a real `sentry_sdk` with an in-memory transport, an
exception raised in a function whose local variable holds the planted part name; every key at
every depth is within the allowed envelope and the value appears nowhere. `before_send_log`
keeps exactly the library's seven keys and every `sentry.*` attribute."""

import io
import json

import sentry_sdk
from sentry_sdk.transport import Transport

from front_helpers import environ
from penguin_front import errors, sentry
from penguin_front.log import Log
from penguin_front.settings import Settings
from sentry_helpers import RELEASE
from sentry_ingest import KEY

PLANTED = "PLANTED-PART-7f3a"
EXCEPTION_KEYS = {"type", "value", "stacktrace"}
FRAME_KEYS = {"filename", "lineno", "function", "in_app"}


class Memory(Transport):
    """The library's transport, keeping each envelope in memory."""

    kept = []

    def capture_envelope(self, envelope):
        Memory.kept.append(envelope)


def _raise_with_a_local():
    part_name = PLANTED  # noqa: F841 - a local the envelope must never carry
    raise KeyError("the part is missing")


def test_every_key_of_an_error_is_within_the_allowed_envelope(tmp_path, clock):
    Memory.kept = []
    settings = Settings.from_environ(environ(
        tmp_path, PENGUIN_SENTRY_DSN=f"http://{KEY}@127.0.0.1:9/1"))
    log = Log(clock, io.StringIO(), None)
    sender = sentry.Sender(settings, clock, release=RELEASE, version="v")
    sender.record_read = True
    log.sentry = sender
    assert sentry.init_sdk(settings, release=RELEASE, sender=sender, transport=Memory)
    try:
        try:
            _raise_with_a_local()
        except KeyError as exc:
            log.write("error", code="front.unexpected", status=500, trace="t",
                      **errors.frames_of(exc))
        log.write("start", version="v")
        sentry.flush(2)
    finally:
        sentry.shutdown()
    events = [item.get_event() for envelope in Memory.kept for item in envelope.items
              if item.get_event() is not None]
    assert len(events) == 1
    event = events[0]
    assert set(event) <= sentry.ENVELOPE_KEYS, set(event) - sentry.ENVELOPE_KEYS
    assert set(event.get("contexts", {})) <= {"runtime", "trace"}
    assert set(event.get("user", {})) <= {"id", "username"}
    for value in event["exception"]["values"]:
        assert set(value) <= EXCEPTION_KEYS
        for frame in value["stacktrace"]["frames"]:
            assert set(frame) <= FRAME_KEYS
    assert "request" not in event
    whole = b"".join(envelope.serialize() for envelope in Memory.kept)
    assert PLANTED.encode() not in whole
    assert b'"part_name"' not in whole


def test_forty_exceptions_in_threads_send_no_more_than_the_days_share_and_nothing_planted(
        tmp_path, clock, monkeypatch):
    """Through the real library: forty threads fail, each with the DSN's key and an address in
    its message. Only the gate's excepthook reaches Sentry, so the day's share and the
    repeating rule hold and the replacement applies; were the library's own thread
    integration on, each failure would leave whole beside them."""
    import threading

    Memory.kept = []
    settings = Settings.from_environ(environ(
        tmp_path, PENGUIN_SENTRY_DSN=f"http://{KEY}@127.0.0.1:9/1"))
    log = Log(clock, io.StringIO(), None)
    sender = sentry.Sender(settings, clock, release=RELEASE, version="v")
    sender.record_read = True
    log.sentry = sender
    monkeypatch.setattr(threading, "excepthook", lambda args: None)     # Python's own: quiet
    monkeypatch.setattr(sentry, "flush", lambda timeout_s: None)
    assert sentry.init_sdk(settings, release=RELEASE, sender=sender, transport=Memory)
    restore = sentry.install_hooks(log, sender)
    try:
        for n in range(40):
            def fail(n=n):
                raise RuntimeError(f"failure {n} with {KEY} at 192.0.2.61")

            thread = threading.Thread(target=fail, name=f"following-j{n}")
            thread.start()
            thread.join()
        sentry_sdk.get_client().flush(timeout=2)
    finally:
        restore()
        sentry.shutdown()
    events = [item.get_event() for envelope in Memory.kept for item in envelope.items
              if item.get_event() is not None]
    assert 1 <= len(events) <= sentry.SENTRY_ERRORS_PER_DAY
    # The items only: the envelope's own header names the DSN, which is how the library
    # authenticates, not something sent inside an error.
    whole = b"".join(item.payload.get_bytes() for envelope in Memory.kept
                     for item in envelope.items)
    assert KEY.encode() not in whole and b"192.0.2.61" not in whole


def test_every_attribute_the_gate_gives_a_line_reaches_the_ingest_through_the_real_library(
        tmp_path, clock, monkeypatch):
    """The fast suite's fake sender sits before the library; these lines go on through the
    real pinned library's own processing (`before_send_log`, the batcher, the transport) to the
    fake ingest on loopback, so an attribute the library or its hook drops (`kind`, which the
    reading commands select by, or a printer's `state`) is seen here."""
    from sentry_ingest import FakeIngest

    handed = []

    def line_sender(line):
        handed.append(line)
        sentry._capture_line(line)

    ingest = FakeIngest()
    ingest.start()
    try:
        settings = Settings.from_environ(environ(tmp_path, PENGUIN_SENTRY_DSN=ingest.dsn,
                                                 PENGUIN_SENTRY_LOG_FLUSH_S="0.05"))
        log = Log(clock, io.StringIO(), None)
        sender = sentry.Sender(settings, clock, release=RELEASE, version="v")
        sender.record_read = True
        log.sentry = sender
        # Noted before the library starts, so that the end of the test puts back the sender
        # of before it, never the library's own door that `init_sdk` sets (which left the
        # next test's library sending).
        monkeypatch.setattr(sentry, "LINE_SENDER", sentry.LINE_SENDER)
        assert sentry.init_sdk(settings, release=RELEASE, sender=sender)
        monkeypatch.setattr(sentry, "LINE_SENDER", line_sender)
        try:
            log.write("start", version="v")
            log.write_as("relay", "printer_outage", connector="c1", state="lost", since=1.0)
            assert len(handed) == 2
            ingest.wait_for(lambda items: sum(len(payload.get("items", []))
                                              for header, payload in items
                                              if header.get("type") == "log") >= 2)
        finally:
            sentry.shutdown()
        received = [line for payload in ingest.of_type("log") for line in payload["items"]]
    finally:
        ingest.stop()
    for given in handed:
        (arrived,) = [line for line in received if line["body"] == given["body"]]
        attributes = arrived["attributes"]
        assert set(given["attributes"]) <= set(attributes), \
            set(given["attributes"]) - set(attributes)
        for name, value in given["attributes"].items():
            if isinstance(value, (str, bool, int, float)):
                assert attributes[name]["value"] == value, name


def test_before_send_log_keeps_the_seven_keys_and_every_library_attribute(tmp_path, clock):
    settings = Settings.from_environ(environ(tmp_path))
    sender = sentry.Sender(settings, clock, release=RELEASE)
    log_line = {"severity_text": "info", "severity_number": 9, "body": "at 192.0.2.77",
                "time_unix_nano": 1, "trace_id": "0" * 32, "span_id": None,
                "attributes": {"sentry.release": RELEASE, "sentry.sdk.name": "x",
                               "sentry.message.template": "at 192.0.2.77",
                               "address": "192.0.2.9", "detail": "at 192.0.2.77"},
                "an_added_key": 1}
    previous, sentry.CURRENT = sentry.CURRENT, sender
    try:
        kept = sentry.before_send_log(log_line, {})
    finally:
        sentry.CURRENT = previous
    assert set(kept) == sentry.LOG_KEYS
    assert kept["attributes"]["sentry.release"] == RELEASE
    assert kept["attributes"]["sentry.message.template"] == "at 192.0.2.77"   # the library's
    assert "address" not in kept["attributes"]
    assert kept["attributes"]["detail"] == "at [address]" and kept["body"] == "at [address]"
    assert json.dumps(kept)
