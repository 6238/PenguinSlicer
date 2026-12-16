"""The envelope (details, "The allowed envelope"): the real library with an in-memory transport,
an exception raised in a function whose local holds the planted part name, sent through the
gate with a log line beside it. Every key at every depth is within the allowed envelope, the
value appears nowhere, and before_send_log keeps exactly the seven keys a line needs and every
`sentry.*` attribute."""
import json

import pytest
import sentry_sdk
from sentry_sdk.transport import Transport

from penguin_slice import sentry
from sentry_helpers import PART, made_sender
from sentry_ingest import KEY

DSN = f"http://{KEY}@127.0.0.1:9/1"
ALLOWED_EVENT = set(sentry.EVENT_KEYS)
ALLOWED_LOG = {"timestamp", "level", "body", "attributes", "trace_id", "span_id"}


class MemoryTransport(Transport):
    envelopes = []

    def capture_envelope(self, envelope):
        MemoryTransport.envelopes.append(envelope)

    def flush(self, timeout, callback=None):
        pass


@pytest.fixture
def library(monkeypatch):
    MemoryTransport.envelopes = []
    monkeypatch.setattr(sentry, "SENDER", sentry._sdk_send_error)
    monkeypatch.setattr(sentry, "LINE_SENDER", sentry._sdk_send_line)
    sentry.init_sdk(DSN, "f" * 40, log_flush_s=0.05, transport=MemoryTransport)
    yield MemoryTransport.envelopes
    sentry_sdk.get_client().close(timeout=0)
    sentry_sdk.get_global_scope().set_client(None)
    sentry._secrets_in_hand = ()


def slice_with_a_planted_local():
    part_name = PART          # noqa: F841 - the local the envelope must never hold
    raise ValueError("the slice failed")


def test_every_key_is_within_the_allowed_envelope_and_the_planted_local_is_nowhere(tmp_path, library):
    sender, log, _buffer = made_sender(tmp_path, dsn=DSN)
    try:
        slice_with_a_planted_local()
    except ValueError as exc:
        sender.exception_line("thread_failed", exc, thread="orca-memory")
    log({"event": "slice_service_started", "how": "first"})
    sentry_sdk.get_client().flush(timeout=5)
    items = [(item.type, item.payload.json) for envelope in library for item in envelope.items]
    events = [payload for kind, payload in items if kind == "event"]
    logs = [line for kind, payload in items if kind == "log" for line in payload["items"]]
    assert len(events) == 1 and len(logs) == 1
    (event,) = events
    assert set(event) <= ALLOWED_EVENT, set(event) - ALLOWED_EVENT
    assert set(event.get("contexts", {})) <= {"runtime", "trace"}
    assert set(event.get("user", {})) <= {"id", "username"}
    (value,) = event["exception"]["values"]
    assert set(value) <= {"type", "value", "stacktrace"} and set(value["stacktrace"]) == {"frames"}
    for frame in value["stacktrace"]["frames"]:
        assert set(frame) <= set(sentry.FRAME_KEYS)
    assert value["stacktrace"]["frames"][-1]["function"] == "slice_with_a_planted_local"
    (line,) = logs
    assert set(line) <= ALLOWED_LOG and "trace_id" in line
    for name in line["attributes"]:
        assert name.startswith("sentry.") or name in sentry.SENT_ATTRIBUTES, name
    assert PART not in json.dumps(items)
    assert KEY not in json.dumps(items)


def test_before_send_log_keeps_exactly_the_seven_keys_and_every_sentry_attribute():
    log = {"severity_text": "info", "severity_number": 9, "body": f"key {KEY} from 192.0.2.1",
           "attributes": {"sentry.release": "r", "sentry.message.template": "t", "component": "slice",
                          "detail": "x", "server.address": "machine", "user.email": "someone"},
           "time_unix_nano": 1, "trace_id": "t" * 32, "span_id": None, "added_later": "x"}
    sentry._secrets_in_hand = (KEY,)
    try:
        kept = sentry.before_send_log(log)
    finally:
        sentry._secrets_in_hand = ()
    assert set(kept) == set(sentry.LOG_KEYS) and len(kept) == 7
    assert set(kept["attributes"]) == {"sentry.release", "sentry.message.template", "component", "detail"}
    assert kept["body"] == "key [removed] from [address]"


def test_before_send_keeps_only_the_allowed_envelope():
    event = {"event_id": "e", "level": "error", "message": "m", "request": {"headers": {"Cookie": "x"}},
             "server_name": "machine", "modules": {"x": "1"}, "breadcrumbs": [1], "sdk": {"name": "x"},
             "user": {"id": "u", "ip_address": "192.0.2.1", "email": "e"},
             "contexts": {"runtime": {}, "trace": {}, "os": {"name": "x"}},
             "exception": {"values": [{"type": "T", "value": "v", "module": "m", "mechanism": {},
                                       "stacktrace": {"frames": [{"filename": "f", "lineno": 1, "function": "g",
                                                                  "in_app": True, "vars": {"part": PART},
                                                                  "abs_path": "/home/x/f.py",
                                                                  "context_line": "x"}]}}]}}
    kept = sentry.before_send(event)
    assert set(kept) == {"event_id", "level", "message", "user", "contexts", "exception"}
    assert kept["user"] == {"id": "u"} and set(kept["contexts"]) == {"runtime", "trace"}
    assert kept["exception"]["values"][0] == {"type": "T", "value": "v", "stacktrace": {"frames": [
        {"filename": "f", "lineno": 1, "function": "g", "in_app": True}]}}
