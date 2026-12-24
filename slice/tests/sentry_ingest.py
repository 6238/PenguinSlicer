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

import sentry_sdk
from sentry_sdk.envelope import Envelope

import no_real_limits
from penguin_slice import sentry
from slow_and_stuck import waiting_for

KEY = "0123456789abcdef0123456789abcdef"      # an invented DSN key: 32 hexadecimal digits


def close_library():
    """Close the library once all it holds is sent, or lost, and counted: a line still in its
    sending thread's hands would be counted as lost in whichever test runs next."""
    client = sentry_sdk.get_client()
    flusher = client.log_batcher and client.log_batcher._flusher
    if flusher:
        client.log_batcher.kill()
        flusher.join()
    client.close(timeout=1)                 # no limit in this suite (no_real_limits.py)
    sentry_sdk.get_global_scope().set_client(None)
    sentry._secrets_in_hand = ()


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
                    ingest._released.wait()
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

    def wait_for(self, predicate):
        """The first item for which predicate holds, waiting on the items' event."""
        with self._changed, waiting_for(lambda: "an item at the fake ingest, which has "
                                                f"{[i['type'] for i in self.items]}"):
            self._changed.wait_for(lambda: any(predicate(i) for i in self.items))
            return next(i for i in self.items if predicate(i))

    def wait_for_requests(self, count):
        with self._changed, waiting_for("a request at the fake ingest"):
            self._changed.wait_for(lambda: self.requests >= count)

    def release(self):
        no_real_limits.held[0] = False
        self._released.set()

    def errors(self):
        with self._changed:
            return [i["payload"] for i in self.items if i["type"] == "event"]

    def log_items(self):
        with self._changed:
            return [line for i in self.items if i["type"] == "log" for line in i["payload"]["items"]]

    def __enter__(self):
        no_real_limits.held[0] = self.mode == "hold"
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self.release()
        self._server.shutdown()
        self._server.server_close()
