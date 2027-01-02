"""The running front server and its plate engine: the engine is started with it, a tool call goes from
the real web server to the engine's process, and a stop answers what waits and ends the engine. The
engine is `engine_standin.py`."""

import sys
import threading
from pathlib import Path

from claude_helpers import ANNA, browser, context_of, new_code
from claude_standin import Claude, in_process, over_http
from front_fakes import FakeClock
from penguin_front import app as app_module
from penguin_front import claude_calls, claude_files
from test_stopping import running_server


def test_a_call_is_answered_and_a_stop_answers_what_waits_and_ends_the_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "ENGINE_MAIN", Path(__file__).with_name("engine_standin.py"))
    # The slice waited for has not moved on, whatever the clock does.
    monkeypatch.setattr(claude_calls.Calls, "_slice_moved", lambda *_args: False)
    # and a call is held for it without end, so that what ends the hold is what the test does
    monkeypatch.setattr(claude_calls, "HOLD_S", 1e9)
    clock = FakeClock()
    with running_server(tmp_path, clock, monkeypatch, PENGUIN_CLAUDE_USERS="person-a",
                        PENGUIN_ENGINE=sys.executable) as (port, app, stop, lines):
        # Signed in at the address the settings give; the calls then go over the real connection.
        claude = Claude(in_process(app), context_of(app)["settings"].base_url + "/mcp")
        assert claude.connect(new_code(browser(app, ANNA))) is None
        claude.send, claude.address = over_http, f"http://127.0.0.1:{port}/mcp"
        assert list(claude.tools()) == ["connect_to_penguinslicer", "echo", "wait"]
        echoed = claude.call("echo", {"a": 1})["structuredContent"]
        assert echoed["input"] == {"a": 1} and echoed["user"]["id"] == "person-a"

        # a file too large is refused before it is read, and answered
        status, _headers, body = over_http(
            "PUT", f"http://127.0.0.1:{port}/claude/files/abc",
            {"Content-Length": str(claude_files.MAX_BYTES + 1)}, None)
        assert status == 413 and b"claude.no_upload" in body

        # Claude leaves while its call waits for a slice: the call is held no longer
        held, left, real = threading.Semaphore(0), threading.Event(), claude_calls.Calls._hold

        def hold(self, call, done):
            held.release()
            assert not call.gone()
            try:
                return real(self, call, done)
            finally:
                if call.gone():
                    left.set()

        monkeypatch.setattr(claude_calls.Calls, "_hold", hold)
        claude.leave("tools/call", {"name": "wait", "arguments": {}}, held.acquire)
        while not left.wait(0.01):
            clock.advance(0.01)

        came = []
        waits = threading.Thread(target=lambda: came.append(claude.call("wait")))
        waits.start()
        held.acquire()
        stop()
        waits.join()
        assert came[0]["structuredContent"] == {"lines": []}
    events = [(line["event"], line.get("what")) for line in lines()]
    assert ("claude_engine", "started") in events
    assert "stop_background_cut" not in [event for event, _what in events]

