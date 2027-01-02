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
    clock = FakeClock()
    with running_server(tmp_path, clock, monkeypatch, PENGUIN_CLAUDE_USERS="person-a",
                        PENGUIN_ENGINE=sys.executable) as (port, app, stop, lines):
        # Signed in at the address the settings give; the calls then go over the real connection.
        claude = Claude(in_process(app), context_of(app)["settings"].base_url + "/mcp")
        assert claude.connect(new_code(browser(app, ANNA))) is None
        claude.send, claude.address = over_http, f"http://127.0.0.1:{port}/mcp"
        assert list(claude.tools()) == ["echo", "wait"]
        echoed = claude.call("echo", {"a": 1})["structuredContent"]
        assert echoed["input"] == {"a": 1} and echoed["user"]["id"] == "person-a"

        # a file too large is refused before it is read, and answered
        status, _headers, body = over_http(
            "PUT", f"http://127.0.0.1:{port}/claude/files/abc",
            {"Content-Length": str(claude_files.MAX_BYTES + 1)}, None)
        assert status == 413 and b"claude.no_upload" in body

        # Claude gone while its call waits: the web server says so, and the call ends
        gone = threading.Event()
        real = claude_calls.Calls._hold
        held = threading.Semaphore(0)

        def hold(self, call, done):
            held.release()
            result = real(self, call, done)
            if call.gone():
                gone.set()
            return result

        monkeypatch.setattr(claude_calls.Calls, "_hold", hold)
        leave_while_it_waits(claude, port, held)
        while not gone.wait(0.01):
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


def leave_while_it_waits(claude, port, held):
    """Make a call and close the connection while it is being answered."""
    import socket

    sent = []
    claude.send = lambda method, url, headers, body: sent.append((headers, body)) or (500, {}, b"{}")
    try:
        claude.ask("tools/call", {"name": "wait", "arguments": {}})
    except Exception:
        pass
    claude.send = over_http
    [(headers, body)] = sent
    with socket.create_connection(("127.0.0.1", port)) as connection:
        head = "".join(f"{name}: {value}\r\n" for name, value in headers.items())
        connection.sendall(f"POST /mcp HTTP/1.1\r\nHost: 127.0.0.1\r\n{head}"
                           f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        held.acquire()
