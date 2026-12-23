"""The fake ingest: a receiver of the envelopes the real Sentry library posts, on loopback at a
port the system chooses (docs/plans/2026-12-16-sentry-plan.md, "Terms of this plan").

It answers, refuses (`status`), or holds each request until the test releases it (`hold`). It
records each item it receives and wakes whoever waits on it, so a test waits on an event,
never on a duration. It models no part of Sentry's acceptance: it only receives."""

import gzip
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

#: The fake ingest's key, made up: 32 hexadecimal digits, as a DSN's key is.
KEY = "5e" * 16
#: The longest a held request waits for its release: a hang guard only.
HOLD_GUARD_S = 10


class FakeIngest:
    def __init__(self, *, status=200, hold=False):
        self.status = status
        self.hold = hold
        self.items = []                      # (item header, payload) in order received
        self.requests = []                   # each request's headers and path
        self.received = threading.Event()    # set at the first request
        self._released = threading.Event()
        self._changed = threading.Condition()
        self._server = None

    @property
    def dsn(self):
        return f"http://{KEY}@127.0.0.1:{self._server.server_address[1]}/1"

    def start(self):
        ingest = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass                             # quiet

            def do_POST(self):  # noqa: N802 - the standard library's name
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                ingest._took(self.path, dict(self.headers), body)
                if ingest.hold:
                    ingest._released.wait(HOLD_GUARD_S)
                self.send_response(ingest.status)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # `poll_interval`: how long a stop may wait, half a second by default.
        threading.Thread(target=self._server.serve_forever, kwargs={"poll_interval": 0.01},
                         daemon=True).start()

    def _took(self, path, headers, body):
        items = parse_envelope(body)
        with self._changed:
            self.requests.append({"path": path, "headers": headers})
            self.items.extend(items)
            self._changed.notify_all()
        self.received.set()

    def release(self):
        self._released.set()

    def wait_for(self, predicate, guard_s=HOLD_GUARD_S):
        """Block until `predicate(items)` holds; the bound is a hang guard only."""
        with self._changed:
            if not self._changed.wait_for(lambda: predicate(self.items), guard_s):
                raise AssertionError(f"the fake ingest never received what was waited for; "
                                     f"it holds {[h.get('type') for h, _ in self.items]}")

    def of_type(self, kind):
        with self._changed:
            return [payload for header, payload in self.items if header.get("type") == kind]

    def stop(self):
        self._released.set()
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()


def parse_envelope(body):
    """[(item header, payload)] of an envelope: its header line, then each item's header and
    payload (of its `length`, or to the line's end), the payload read as JSON."""
    items = []
    _envelope_header, _, rest = body.partition(b"\n")
    while rest.strip():
        header_line, _, rest = rest.partition(b"\n")
        header = json.loads(header_line)
        length = header.get("length")
        if length is None:
            payload, _, rest = rest.partition(b"\n")
        else:
            payload, rest = rest[:length], rest[length:].lstrip(b"\n")
        try:
            items.append((header, json.loads(payload)))
        except ValueError:
            items.append((header, payload.decode("utf-8", "replace")))
    return items
