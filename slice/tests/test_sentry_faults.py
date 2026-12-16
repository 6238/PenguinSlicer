"""When Sentry fails (details, "When Sentry fails"): the router's own fault changes no answer and
no logged line, is printed at most once a minute and counted; a send that raises and a send
the library drops are counted in sentry_drops and printed; a stuck Sentry holds no request;
with no DSN the gate runs and nothing reaches the library."""
import contextlib
import threading

import pytest
import sentry_sdk

from helpers import FAILSAFE_S, USER_KEY
from penguin_slice import sentry
from penguin_slice.web import create_app
from sentry_helpers import made_sender, refused
from sentry_ingest import FakeIngest

HANG_S = 10      # guards only a broken test: a wait on the fake ingest that never comes


@contextlib.contextmanager
def real_library(dsn, monkeypatch):
    """The real library started on `dsn` with the real senders, closed after."""
    monkeypatch.setattr(sentry, "SENDER", sentry._sdk_send_error)
    monkeypatch.setattr(sentry, "LINE_SENDER", sentry._sdk_send_line)
    sentry.init_sdk(dsn, "e" * 40, log_flush_s=0.05)
    try:
        yield
    finally:
        sentry_sdk.get_client().close(timeout=0)
        sentry_sdk.get_global_scope().set_client(None)
        sentry._secrets_in_hand = ()


def test_the_routers_own_fault_changes_no_answer_and_no_line_and_is_said_once_a_minute(tmp_path, monkeypatch,
                                                                                       capsys):
    app = create_app(tmp_path / "work", start_sweeper=False)
    sender = app.extensions["penguin_slice_sentry"]
    client = app.test_client()
    before = client.get("/slices/j1").get_json()
    monkeypatch.setitem(sentry.ROUTES, "slice_http_refused", lambda line: [{"kind": "error"}])   # a broken builder
    after = [client.get("/slices/j1").get_json() for _ in range(3)]
    assert after == [before] * 3
    lines = [line for line in client.get("/log?after=0").get_json()["lines"]]
    assert [line["event"] for line in lines] == ["slice_http_refused"] * 4
    assert {line["error_code"] for line in lines} == {"slice.no_user_key"}
    assert sender.counts["route_faults"] == 3
    assert capsys.readouterr().err.splitlines() == ["sentry: not sent: KeyError building slice_http_refused"]


def test_a_send_that_raises_is_a_drop_printed_and_counted(tmp_path, monkeypatch, capsys):
    def refusing(event):
        raise ConnectionError("down")
    monkeypatch.setattr(sentry, "SENDER", refusing)
    _sender, log, _buffer = made_sender(tmp_path)
    before = sentry.drops()
    log(refused("slice.no_user_key", event="slice_job"))
    assert sentry.drops() == before + 1
    assert "sentry: not sent: ConnectionError (error)" in capsys.readouterr().err


def test_drops_the_library_reports_are_counted(tmp_path, monkeypatch, capsys):
    with FakeIngest("refuse") as ingest, real_library(ingest.dsn, monkeypatch):
        sender, log, _buffer = made_sender(tmp_path, dsn=ingest.dsn)
        before = sentry.drops()
        log(refused("slice.no_user_key", event="slice_job"))
        ingest.wait_for_requests(1)
        sentry.flush(HANG_S)
        assert sentry.drops() > before
    assert "sentry: not sent: " in capsys.readouterr().err


def test_a_stuck_sentry_holds_no_request(tmp_path, monkeypatch):
    with FakeIngest("hold") as ingest, real_library(ingest.dsn, monkeypatch):
        app = create_app(tmp_path / "work", start_sweeper=False)
        client = app.test_client()
        assert client.get("/slices/j1").status_code == 400          # an error, sent to a Sentry that holds it
        ingest.wait_for_requests(1)                                 # the library's thread now waits on Sentry
        answered = [client.get("/slices/j2").status_code,
                    client.get("/slices", headers={"X-Penguin-User-Key": USER_KEY}).status_code]
        assert answered == [400, 200]                               # answered meanwhile
        ingest.release()
        error = ingest.wait_for(lambda item: item["type"] == "event", HANG_S)
        assert error["payload"]["fingerprint"] == ["slice", "slice.no_user_key", "/slices/<job>"]


def test_with_no_dsn_the_gate_runs_and_the_library_gets_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(sentry, "SENDER", sentry._sdk_send_error)
    monkeypatch.setattr(sentry, "LINE_SENDER", sentry._sdk_send_line)
    assert not sentry_sdk.get_client().is_active()
    sender, log, _buffer = made_sender(tmp_path)
    before = sentry.drops()
    log(refused("slice.no_user_key", event="slice_job"))
    log({"event": "slice_service_started"})
    assert sender.errors_today() == 1 and sentry.drops() == before


@pytest.mark.parametrize("raising", ["prepare", "after"])
def test_a_hook_that_raises_never_stops_a_line(tmp_path, monkeypatch, raising):
    sender, log, buffer = made_sender(tmp_path)
    monkeypatch.setattr(sentry, "outputs_of", lambda line: 1 / 0)
    log({"event": "slice_service_started"})
    assert [line["event"] for line in buffer.read(0)["lines"]] == ["slice_service_started"]
    assert log.failures == 0 and sender.counts["route_faults"] == 1


def test_one_flush_at_a_time(monkeypatch):
    entered, release, calls = threading.Event(), threading.Event(), []

    def slow_flush(timeout):
        calls.append(timeout)
        entered.set()
        release.wait(FAILSAFE_S)
    monkeypatch.setattr(sentry.sentry_sdk, "flush", slow_flush)
    first = threading.Thread(target=sentry.flush, args=(5,), daemon=True)
    first.start()
    assert entered.wait(FAILSAFE_S)
    sentry.flush(0)                     # a second flush meanwhile waits no longer than its own seconds
    release.set()
    first.join(FAILSAFE_S)
    assert len(calls) == 1
