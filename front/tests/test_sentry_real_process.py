"""The real front server under waitress, on a port the system chooses, sending to the fake
ingest (docs/specs/2026-12-15-sentry-design-details.md, "The real-process test").

What this shows that no fake sender can: the real library, its transport and its batcher of
log lines, and waitress's threads, together. A request that raises, with planted values in its
query string, a header, a cookie and its body, reaches the ingest as an error with none of
them and no `request`; a line written from a background thread after the answer reaches it
through the batcher, at the interval `PENGUIN_SENTRY_LOG_FLUSH_S` gives (0.05 s, never the
library's 5 s); and an ingest that never answers holds no request. Every wait is on an event;
the bound on each is a hang guard only."""

import threading

import httpx

from sentry_ingest import KEY, FakeIngest
from test_stopping import running_server

PLANTED = {"query": "PLANTEDQUERY7f3a", "header": "PLANTEDTOKEN7f3a",
           "cookie": "PLANTEDCOOKIE7f3a", "body": "solid PLANTEDSTL7f3a"}


def _raising(app):
    def boom():
        raise RuntimeError("a fault while answering")

    app.add_url_rule("/api/boom", "boom", boom, methods=["POST"])


def _ask(port):
    return httpx.post(f"http://127.0.0.1:{port}/api/boom?part={PLANTED['query']}",
                      headers={"Authorization": f"Bearer {PLANTED['header']}",
                               "Cookie": f"penguin={PLANTED['cookie']}",
                               "X-PenguinSlicer-Wizard": "1"},
                      content=PLANTED["body"].encode(), timeout=10)


def test_the_error_and_a_background_line_reach_the_ingest_with_nothing_planted(
        tmp_path, clock, monkeypatch):
    ingest = FakeIngest()
    ingest.start()
    try:
        with running_server(tmp_path, clock, monkeypatch, PENGUIN_SENTRY_DSN=ingest.dsn,
                            PENGUIN_SENTRY_LOG_FLUSH_S="0.05",
                            PENGUIN_SENTRY_SUMMARY_S="0.05") as (port, app, _stop, _lines):
            _raising(app)
            assert _ask(port).status_code == 500
            ingest.wait_for(lambda items: any(h.get("type") == "event" for h, _ in items))
            # A line written from a background thread once the answer is out.
            log = app.extensions["penguin_front"]["log"]
            writer = threading.Thread(target=lambda: log.write(
                "request_summary", type="page", count=1, p50_s=0.01))
            writer.start()
            writer.join()
            ingest.wait_for(lambda items: any(
                h.get("type") == "log" and any(i["body"].startswith("summary")
                                               for i in p["items"])
                for h, p in items))
        [event] = [e for e in ingest.of_type("event")
                   if e.get("tags", {}).get("code_or_event") == "front.unexpected"]
        assert "request" not in event
        assert event["exception"]["values"][0]["type"] == "RuntimeError"
        raw = repr(ingest.items) + repr(ingest.requests)
        for where, planted in PLANTED.items():
            assert planted not in raw, where
        assert KEY not in repr(ingest.items)
    finally:
        ingest.stop()


def test_an_ingest_that_never_answers_holds_no_request(tmp_path, clock, monkeypatch):
    ingest = FakeIngest(hold=True)
    ingest.start()
    try:
        with running_server(tmp_path, clock, monkeypatch, PENGUIN_SENTRY_DSN=ingest.dsn,
                            PENGUIN_SENTRY_LOG_FLUSH_S="0.05") as (port, app, _stop, _lines):
            _raising(app)
            assert _ask(port).status_code == 500
            assert ingest.received.wait(10)                    # its send is held there
            answers = [_ask(port).status_code for _ in range(3)]
            assert answers == [500, 500, 500]
            assert httpx.get(f"http://127.0.0.1:{port}/health", timeout=10).status_code == 200
            ingest.release()
    finally:
        ingest.stop()
