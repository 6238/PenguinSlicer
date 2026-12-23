"""The fake ingest: a small HTTP server on loopback, port 0, that takes the envelopes the real
`sentry_sdk` posts (the plan's "fake ingest"). It answers, refuses, or holds a request until
the test releases it; it records what it receives and sets an event for each item, so a test
waits on that event and never on a duration. It models no part of Sentry's acceptance: it
only receives.

    with FakeIngest() as ingest:
        environ["PENGUIN_SENTRY_DSN"] = ingest.dsn
        ...
        error = ingest.wait_for(lambda item: item["type"] == "event")
"""
import gzip
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from sentry_sdk.envelope import Envelope

from helpers import FAILSAFE_S

KEY = "0123456789abcdef0123456789abcdef"      # an invented DSN key: 32 hexadecimal digits


class FakeIngest:
    """`mode`: "answer" (200), "refuse" (500) or "hold" (each request waits until release()).
    `items` holds every item received, each {"type", "payload"} (the payload parsed as JSON),
    and `raw` every body received, decompressed."""

    def __init__(self, mode="answer"):
        self.mode = mode
        self.items, self.raw, self.requests = [], [], 0
        self._changed = threading.Condition()
        self._released = threading.Event()
        ingest = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if self.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                with ingest._changed:
                    ingest.requests += 1
                    ingest._changed.notify_all()
                if ingest.mode == "hold":
                    ingest._released.wait(FAILSAFE_S)
                if ingest.mode == "refuse":
                    self.send_response(500)
                    self.end_headers()
                    return
                ingest._take(body)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *args):         # quiet: a passing run prints nothing
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)     # its request threads end with the test
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True,
                                        kwargs={"poll_interval": 0.01})     # a stop waits that long

    @property
    def dsn(self):
        return f"http://{KEY}@127.0.0.1:{self._server.server_port}/1"

    def _take(self, body):
        envelope = Envelope.deserialize(body)
        with self._changed:
            self.raw.append(body.decode("utf-8", "replace"))
            for item in envelope.items:
                payload = item.payload.json if item.payload.json is not None else \
                    json.loads(item.payload.bytes or b"null")
                self.items.append({"type": item.type, "payload": payload})
            self._changed.notify_all()

    def wait_for(self, predicate, seconds=FAILSAFE_S):
        """The first item for which predicate holds, waiting on the items' event (a hang guard
        of FAILSAFE_S, met only by a failing test)."""
        with self._changed:
            assert self._changed.wait_for(lambda: any(predicate(i) for i in self.items), seconds), \
                f"the fake ingest never received the item; it has {[i['type'] for i in self.items]}"
            return next(i for i in self.items if predicate(i))

    def wait_for_requests(self, count, seconds=FAILSAFE_S):
        with self._changed:
            assert self._changed.wait_for(lambda: self.requests >= count, seconds), "no request reached the ingest"

    def release(self):
        self._released.set()

    def errors(self):
        with self._changed:
            return [i["payload"] for i in self.items if i["type"] == "event"]

    def log_items(self):
        with self._changed:
            return [line for i in self.items if i["type"] == "log" for line in i["payload"]["items"]]

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._released.set()
        self._server.shutdown()
        self._server.server_close()
