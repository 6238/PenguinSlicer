"""When Sentry, or the gate itself, fails (docs/specs/2026-12-15-sentry-design-details.md, "When
Sentry fails"): a builder that raises leaves the answer and the logged line unchanged, prints
once a minute and counts `route_faults`; drops the transport reports are counted and printed
once each; and a stuck Sentry holds no request and no sweep."""

import io
import threading

from front_helpers import environ, front, sign_in
from penguin_front import sentry
from penguin_front.log import Log
from penguin_front.settings import Settings
from sentry_helpers import kept_lines, routed

#: The longest the stuck-Sentry test waits for anything: it guards only a broken test, and is
#: never a time the test relies on.
HANG_S = 10


def test_a_builder_that_raises_leaves_the_answer_and_the_line_unchanged(
        tmp_path, clock, sentry_sent, monkeypatch, capsys):
    log = Log(clock, io.StringIO(), None)
    app = front(tmp_path, clock, log)
    client = app.test_client()
    sign_in(client)

    def broken(_sender, _line):
        raise ZeroDivisionError("a builder's fault")

    monkeypatch.setitem(sentry.ROUTES["front"], "error", sentry.Row(broken, "broken"))
    answers = [client.get("/api/nothing-at-all") for _ in range(3)]
    assert {a.status_code for a in answers} == {404}
    assert [line["code"] for line in kept_lines(log) if line["event"] == "error"] == \
        ["front.no_such_request"] * 3
    sender = app.extensions["penguin_front"]["sentry"]
    assert sender.total["route_faults"] == 3
    printed = capsys.readouterr().err
    assert printed.count("sentry: not sent: ZeroDivisionError building error") == 1
    clock.advance(sentry.FAULT_PRINT_S)
    client.get("/api/nothing-at-all")
    assert capsys.readouterr().err.count("building error") == 1     # once a minute at most


def test_drops_the_transport_reports_are_counted_and_printed_once_each(tmp_path, clock):
    sender, _log, said = routed(tmp_path, clock)
    transport = sentry.CountingTransport.__new__(sentry.CountingTransport)
    transport.sender = sender
    transport.options = {"send_client_reports": False}
    for _ in range(3):
        transport.record_lost_event("ratelimit_backoff", "error")
    transport.record_lost_event("network_error", "log_item")
    transport.record_lost_event("network_error", "log_byte", quantity=900)   # bytes: not one
    assert sender.total["sentry_drops"] == 4
    assert said == ["sentry: not sent: ratelimit_backoff (error)",
                    "sentry: not sent: network_error (log_item)"]


def test_a_stuck_sentry_holds_no_request_and_no_sweep(tmp_path, clock, monkeypatch):
    from sentry_ingest import FakeIngest

    ingest = FakeIngest(hold=True)
    ingest.start()
    try:
        settings = Settings.from_environ(environ(tmp_path, PENGUIN_SENTRY_DSN=ingest.dsn,
                                                 PENGUIN_SENTRY_LOG_FLUSH_S="0.05"))
        log = Log(clock, io.StringIO(), None)
        from penguin_front.app import create_app

        app = create_app(settings, clock=clock, log=log, version="v")
        sender = app.extensions["penguin_front"]["sentry"]
        assert sentry.init_sdk(settings, release="r", sender=sender)
        client = app.test_client()
        sign_in(client)
        log.write("following_failed", slice="j1")         # an error: its send is held
        assert ingest.received.wait(HANG_S)
        answers = [client.get("/api/me").status_code for _ in range(3)]
        assert answers == [200, 200, 200]
        done = threading.Event()
        worker = threading.Thread(target=lambda: (app.extensions["penguin_front"]
                                                  ["sweeper"].sweep(), done.set()),
                                  daemon=True)
        worker.start()
        assert done.wait(HANG_S)
    finally:
        ingest.release()
        # What the library still holds goes to the ingest before it stops, so no send fails
        # after the test (and prints) on a closed port.
        sentry.flush(HANG_S)
        sentry.shutdown()
        ingest.stop()
