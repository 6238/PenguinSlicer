"""A stand-in for the hosted front server, as the walk meets it, on a port of the loopback
the system chooses: every request the walk makes, answered as contracts/wizard-front-server.md
says, each of which a test can break. Python's standard library only.

Its answers are the contract's: the shapes of `contracts/examples/wizard-front/` (SEEN in
the front server's own suite, which holds the front server to those examples). How a hosted
front server answers through Cloudflare and Railway's edge (the headers kept, a progress
stream passed on as it is written) is BELIEVED until the walk has run against the hosted
address; the stream held back (`stream="held"`) is the failure the walk is there to catch.

The test's clock (`Clock`) is moved by the walk's sleeps and, through `Ticking`, by ten
seconds at each keep-alive comment the walk reads, so the walk's bounds are reached with no
real wait and in an order the test fixes.
"""

import io
import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from penguin_deploy.walk import Front

VERSION = "20261206T040000Z-1a2b3c4"
COOKIE_NAME = "__Host-penguinslicer"
USER = {"id": "penguinslicer-walk", "name": "PenguinSlicer's deploy walk (a made-up user, not a person)"}
GROUPS = [{"id": "penguinslicer-walk-group", "name": "The deploy walk's own group (made up)"}]
PROFILE = {"name": "Standard", "printer": "Bambu Lab H2S 0.6 nozzle",
           "filament": "Generic PETG @BBL H2S",
           "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
           "overrides": {"enable_support": "1"}}
FILE_NAME = "deploy-walk-20261206-0400.gcode.3mf"


def sliced_file(gcode="; HEADER_BLOCK_START\n; total layer number: 9\n; HEADER_BLOCK_END\n"
                      "G1 Z0.24 F600\nG1 X100 Y100 E0.1\n"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("Metadata/plate_1.gcode", gcode)
        archive.writestr("Metadata/slice_info.config", "<config/>")
    return out.getvalue()


def report(code, message="Something went wrong.", remedy="Try again.", detail="the detail"):
    return {"code": code, "message": message, "remedy": remedy, "retryable": False,
            "detail": detail}


class Clock:
    """The walk's clock and sleep, moved by the test and by the stand-in."""

    def __init__(self):
        self.now = 1000.0
        self.lock = threading.Lock()

    def __call__(self):
        with self.lock:
            return self.now

    def sleep(self, seconds):
        self.advance(seconds)

    def advance(self, seconds):
        with self.lock:
            self.now += seconds


class Ticking(Front):
    """The walk's own client, the clock moved ten seconds at each keep-alive comment it reads
    on a progress stream, as fifteen seconds of a quiet stream would."""

    def __init__(self, url, limits, clock):
        super().__init__(url, limits)
        self.clock = clock

    def stream(self, path, headers):
        answer, lines = super().stream(path, headers)

        def ticking():
            for line in lines:
                if line.startswith(":"):
                    self.clock.advance(10)
                yield line
        return answer, ticking()


class FrontStandIn:
    """`cookie`: the only cookie value it reads as the test identity. `broken`: a request
    `(method, path)` -> (status, JSON body) answered in place of the contract's. `stream`:
    `ok`, `held`, `queued` (waits for its turn for ever), `hang` (runs for ever), `silent`
    (sends nothing), `failed`, `cancelled`, `closes` (closes once before its final report).
    `busy`: how many submissions are answered `slice.busy` first (-1: every one)."""

    def __init__(self, clock, *, cookie="made-up-cookie-value", stream="ok", busy=0,
                 sliced=None, removes_cookie=True, marks=True, versioned=True, extends=None,
                 failing=()):
        self.clock = clock
        self.failing = list(failing)
        self.cookie = cookie
        self.stream = stream
        self.busy = busy
        self.sliced = sliced if sliced is not None else sliced_file()
        self.removes_cookie = removes_cookie
        self.marks = marks
        self.versioned = versioned
        self.extends = extends
        self.broken = {}
        self.requests = []
        self.streams_opened = 0
        self.server = None
        self.closing = threading.Event()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def __enter__(self):
        standin = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def do_GET(self):
                standin.answer(self)

            def do_POST(self):
                standin.answer(self)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # A short poll, so that the stand-in's shutdown at the end of a test is quick.
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.closing.set()
        self.server.shutdown()
        self.server.server_close()

    # Answering.

    def signed_in(self, handler):
        return f"{COOKIE_NAME}={self.cookie}" in (handler.headers.get("Cookie") or "")

    def answer(self, handler):
        length = int(handler.headers.get("Content-Length") or 0)
        body = handler.rfile.read(length) if length else b""
        path = handler.path
        self.requests.append((handler.command, path, dict(handler.headers), body))
        key = (handler.command, path.split("?")[0])
        if key in self.broken:
            status, answer = self.broken[key]
            if isinstance(answer, bytes):
                return self.raw(handler, status, answer, "text/html")
            return self.json(handler, status, answer)
        if path.endswith("/events") and self.stream == "drop":
            handler.close_connection = True
            return
        if handler.command == "POST" and self.marks \
                and handler.headers.get("X-PenguinSlicer-Wizard") != "1":
            return self.json(handler, 403, report("front.not_from_wizard"))
        if path == "/health/joints":
            # Outside the sign-in rule, as the front server's report of its joints is.
            return self.json(handler, 200, self.joints())
        if path == "/api/signout":
            gone = "=; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Secure; HttpOnly; " \
                   "Path=/; SameSite=None"
            extra = [("Set-Cookie", f"{COOKIE_NAME}_trip{gone}")]
            if self.removes_cookie:
                extra.append(("Set-Cookie", f"{COOKIE_NAME}{gone}"))
            return self.json(handler, 200, {}, extra)
        if not self.signed_in(handler):
            return self.json(handler, 401, report("front.not_signed_in", "Sign in again.",
                                                  "Sign in with Onshape.", "no cookie"))
        if path == "/api/me":
            # A cookie due to be extended is written again with a new value (the front
            # server's thirty days moved on), which the walk then sends.
            extra = [("Set-Cookie", f"{COOKIE_NAME}={self.extends}; Secure; HttpOnly; Path=/")] \
                if self.extends else []
            if self.extends:
                self.cookie = self.extends
            return self.json(handler, 200, {"user": USER, "groups": GROUPS}, extra)
        if path == "/api/configuration":
            return self.json(handler, 200, {
                "configuration": {"format": 1, "filaments": [{"profiles": [PROFILE]}]},
                "source": "default", "name": "PenguinSlicer default", "revision": None})
        if path == "/api/settings-table":
            return self.json(handler, 200, {"format": 1, "orca_version": "2.4.2",
                                            "settings": [{"key": "wall_loops"}]})
        if path == "/app":
            page = (b'<!doctype html><meta name="penguinslicer-version" content="' +
                    VERSION.encode() + b'"><script src="/assets/panel.3f9a1c2b7e04.js">'
                    b"</script>")
            return self.raw(handler, 200, page, "text/html")
        if path.startswith("/assets/"):
            return self.raw(handler, 200, b"console.log('the wizard');", "text/javascript")
        if path.startswith("/api/parts"):
            import hashlib
            return self.json(handler, 201, {"sha256": hashlib.sha256(body).hexdigest(),
                                            "units": "mm", "warnings": [],
                                            "measurements": {"triangles": 12}})
        if path == "/api/slices":
            if self.busy:
                self.busy -= 1 if self.busy > 0 else 0
                return self.json(handler, 503, report("slice.busy", "The slicer is busy with "
                                                      "other plates."))
            self.plate = json.loads(body)
            return self.json(handler, 202, {"slice": {"id": "s1", "progress": {
                "job": "s1", "state": "queued", "ahead": 0, "sequence": 1, "elapsed_s": 0}}})
        if path == "/api/slices/s1/events":
            return self.events(handler)
        if path == "/api/slices/s1/summary":
            return self.json(handler, 200, {"sliced_file": self.details()})
        if path == "/api/slices/s1/file":
            return self.raw(handler, 200, self.sliced, "application/octet-stream",
                            [("Content-Disposition", f'attachment; filename="{FILE_NAME}"')])
        return self.json(handler, 404, report("front.no_such_request"))

    def joints(self):
        """The report of the joints in the contract's form (contracts/wizard-front-server.md,
        `GET /health/joints`), its `failing` the failure check's list: empty when all is well,
        or what the test planted (`failing`)."""
        now = "2026-12-06T02:01:10.250Z"
        written = {"last_write_ok": True, "last_write_at": now, "last_answered_write_at": now}
        return {"version": VERSION, "reduced": [], "now": now, "started_at": now,
                "background_work": True, "state_bucket": dict(written),
                "log_bucket": dict(written),
                "slice_service": {"version": VERSION, "heard_at": now},
                "slice_log_gathered_at": now, "log_file_written_at": now,
                "failing": [dict(f) for f in self.failing]}

    def details(self):
        return {"slice": "s1", "file": FILE_NAME, "size_bytes": len(self.sliced),
                "summary": {"file": FILE_NAME, "instances": 1}, "expires_in_s": 7200}

    def headers(self, handler, status, content_type, length=None, extra=()):
        handler.send_response(status)
        handler.send_header("Content-Type", content_type)
        if self.versioned:
            handler.send_header("X-PenguinSlicer-Version", VERSION)
        for name, value in extra:
            handler.send_header(name, value)
        if length is not None:
            handler.send_header("Content-Length", str(length))
        handler.end_headers()

    def json(self, handler, status, body, extra=()):
        self.raw(handler, status, json.dumps(body).encode(), "application/json", extra)

    def raw(self, handler, status, data, content_type, extra=()):
        self.headers(handler, status, content_type, len(data), extra)
        handler.wfile.write(data)

    def events(self, handler):
        """The progress stream, as `stream` says; closed after it."""
        self.streams_opened += 1
        handler.close_connection = True
        out = handler.wfile
        if self.stream == "broken" and self.streams_opened == 1:
            # Cut off in the middle of a chunk: the walk's reading fails, and it opens the
            # stream again.
            self.headers(handler, 200, "text/event-stream",
                         extra=[("Transfer-Encoding", "chunked")])
            out.write(b"40\r\nevent: version\n")
            out.flush()
            return
        self.headers(handler, 200, "text/event-stream", extra=[("Connection", "close")])

        def send(text):
            out.write(text.encode())
            out.flush()

        def progress(state, sequence, elapsed, **more):
            data = {"job": "s1", "state": state, "sequence": sequence, "elapsed_s": elapsed,
                    **more}
            send(f"event: progress\nid: {sequence}\ndata: {json.dumps(data)}\n\n")

        def keep_alive_for_ever():
            # The walk's side moves the clock as it reads each (`Ticking`), so that every
            # report sent before was read at the moment it was sent.
            for _ in range(10_000):
                send(": keep-alive\n\n")

        try:
            send(f"event: version\ndata: {json.dumps({'version': VERSION})}\n\n")
            if self.stream == "silent":
                self.closing.wait()
                return
            progress("queued", 1, 0, ahead=1)
            if self.stream == "queued":
                return keep_alive_for_ever()
            if self.stream == "closes" and self.streams_opened == 1:
                return
            # Running reports a few milliseconds apart by the slice service's clock, which
            # arrive as fast: too quick to tell held from unheld, as a tiny part may be.
            # Held: reports four seconds apart by its clock, all arriving at once.
            step = 1.0 if self.stream == "held" else 0.001
            for i in range(5):
                progress("running", 2 + i, 0.1 + i * step, stage="slicing_mesh")
            if self.stream == "hang":
                return keep_alive_for_ever()
            if self.stream == "failed":
                return progress("failed", 7, 0.2, error=report(
                    "slice.empty_layers", "The part has a gap with nothing under it.",
                    "Turn on supports."))
            if self.stream == "cancelled":
                return progress("cancelled", 7, 0.2, cancel_reason="shutdown")
            if self.stream == "bare_done":
                return progress("done", 7, 0.2)
            # Events no page can read are passed over: not JSON, or not an object.
            send("event: progress\ndata: not json\n\nevent: progress\ndata: [1]\n\n")
            progress("done", 7, 0.2, sliced_file=self.details())
        except (BrokenPipeError, ConnectionResetError):
            return
