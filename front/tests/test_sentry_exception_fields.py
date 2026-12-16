"""The exception's fields on the front server's failure lines (docs/specs/2026-12-15-sentry-
design-details.md, "Exceptions on the line"): `exception_class`, `exception_message` and
`frames` beside the `trace` text, on `front.unexpected`, `relay_start_failed`, `loop_failed`
and `relay_stop_failed`, so the router never parses a trace."""

import io
import json

import relay_fake
from front_helpers import Lines, environ, front
from penguin_front.__main__ import parse_args
from penguin_front.every import Every
from penguin_front.relaying import stop_relay
from penguin_front.server import serve


def _has_fields(line, cls, message, function):
    assert line["exception_class"] == cls
    assert line["exception_message"] == message
    assert line["frames"][-1]["function"] == function
    assert set(line["frames"][-1]) == {"file", "line", "function"}
    assert cls in line["trace"]                          # the trace text stays beside them


def test_front_unexpected_carries_the_exceptions_fields(tmp_path, clock):
    log = Lines()
    app = front(tmp_path, clock, log)

    def boom():
        raise KeyError("PLANTED-PART-7f3a")

    app.add_url_rule("/boom", "boom", boom)
    assert app.test_client().get("/boom").status_code == 500
    [line] = log.events("error")
    _has_fields(line, "KeyError", "'PLANTED-PART-7f3a'", "boom")


def test_loop_failed_carries_the_exceptions_fields(clock):
    log = Lines()

    def fail():
        raise RuntimeError("the round failed")

    loop = Every(clock, 60, fail, log, "load")
    loop.start()
    loop.wait_for_runs(1)
    loop.stop()
    _has_fields(log.events("loop_failed")[0], "RuntimeError", "the round failed", "fail")


def test_relay_stop_failed_carries_the_exceptions_fields():
    log = Lines()

    class Relay:
        def stop(self):
            raise RuntimeError("the relay's stop failed")

    stop_relay(Relay(), log)
    _has_fields(log.events("relay_stop_failed")[0], "RuntimeError", "the relay's stop failed",
                "stop")


def test_relay_start_failed_carries_the_exceptions_fields(tmp_path, clock, monkeypatch):
    def start(self):
        raise RuntimeError("the relay's start failed")

    monkeypatch.setattr(relay_fake.Relay, "start", start)
    stdout = io.StringIO()
    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                   stderr=io.StringIO(), clock=clock, relay_package=relay_fake)
    assert status == 1
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()
              if json.loads(text)["event"] == "relay_start_failed"]
    _has_fields(line, "RuntimeError", "the relay's start failed", "start")
