"""A small fake front server for the browser tests: it serves the built page from wizard/dist/
as the contract says the front server does (`GET /` with the version filled in and the
content security policy, `GET /assets/<file>` as found), and answers the contract's requests in
the contract's shapes, its default answers taken whole from contracts/examples/ (but for an
upload, answered with the record of the bytes sent), on a port the system chooses. Every answer carries `X-PenguinSlicer-Version`; every answer but the page
files carries `Cache-Control: no-store`.

A test sets what the next requests to a path meet with `script(method, path, *answers)`: each
answer is `(status, body)` or `(status, body, headers)`, the body a dict sent as JSON, bytes sent
as they are (a sliced file; the default answer of `GET /api/slices/<slice>/file` is a real one), or a
progress stream, `stream(text, ...)`: server-sent events written at once, then the stream closed,
or with `hold=True` left open until the test calls `release()` or the server stops (the default
answer of `GET /api/slices/<slice>/events` is the contract's example of a stream, closed); or
`held(status, body)`, an answer that waits until `release()`. The
requests are recorded with their headers and their bodies. `files` maps a path to bytes that a
test's own code fetches (a part's STL file, which in use comes from the user's disk).

The printer's requests of phase 5 are answered only with `printer=True` (tests_browser/fake_printer.py,
the twin of the Node fake's): without it the fake is a front server of phase 2, which answers each
of them 404 front.no_such_request, so that the phase 2 tests meet the page as a phase 2 front server
shows it. With it, `set_printer`, `set_mine`, `set_delivery`, `feed_delivery`, `refuse` and
`restart` drive the printer's answers as the Node fake's methods of those names do.
"""
import hashlib
import json
import queue
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tests_browser.fake_printer import FINAL, PRINTER_CODES, FakePrinter  # noqa: F401 (PRINTER_CODES for the tests)

PLACEHOLDER = "__PENGUINSLICER_VERSION__"
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html; charset=utf-8",
         ".woff2": "font/woff2", ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json"}
EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
# The front server's signed-out page, as plain as the contract describes it: the header's first
# line, the one sentence and Sign in with Onshape. The fake's own, standing in for the real one.
SIGNED_OUT_PAGE = (b'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title></head>'
                   b'<body><div class="brand">PenguinSlicer</div><p id="signed-out">You are signed out of PenguinSlicer.</p>'
                   b'<a href="/signin">Sign in with Onshape</a></body></html>')
# The sliced file answered by default for `GET /api/slices/<slice>/file`: a real one, made by Orca
# through the slice service (wizard/tests/sliced/README.md), under the example details' name.
SLICED = Path(__file__).resolve().parents[1] / "tests" / "sliced" / "spacer-1.gcode.3mf"


def example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


class stream:
    """A progress stream's answer: `chunks` (texts of server-sent events) written at once; then the
    stream is closed, or with `hold` left open until `release()` or the server's stop."""

    def __init__(self, *chunks, hold=False):
        self.chunks = chunks
        self.hold = hold
        self.released = threading.Event()

    def release(self):
        self.released.set()


class held:
    """An answer `(status, body)` that waits, unanswered, until `release()` or the server's stop:
    `arrived` is set when the request reaches the fake, so that a test sees the page while its
    request is on its way."""

    def __init__(self, status, body, headers=None):
        self.answer = (status, body, headers or {})
        self.arrived = threading.Event()
        self.released = threading.Event()

    def release(self):
        self.released.set()


def progress_event(report):
    return f"event: progress\nid: {report['sequence']}\ndata: {json.dumps(report)}\n\n"


def version_event(version):
    return f"event: version\ndata: {json.dumps({'version': version})}\n\n"


EXAMPLE_EVENTS = (EXAMPLES / "wizard-front" / "slice-events.txt").read_text(encoding="utf-8")


def error_report(code, **fields):
    """An error report in the contract's shape, with sentences the test makes up."""
    return {"code": code, "message": f"The fake front server's sentence of what happened for {code}.",
            "remedy": f"The fake front server's sentence of what to do for {code}.",
            "retryable": False, "detail": f"fake detail for {code}, never shown", **fields}


def part_record_of(path, body):
    """The part's record a front server answers for an upload: the example's, with the hash of the
    bytes sent and the units label of the query, and no warning; a test that wants a warning or a
    refusal scripts it."""
    units = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("units", [None])[0]
    return {**example("wizard-front/part-record.json"), "sha256": hashlib.sha256(body).hexdigest(),
            "units": units, "warnings": []}


def default_answer(method, path, body=b""):
    route = path.split("?")[0]
    if method == "GET" and route == "/api/me":
        return 200, example("wizard-front/me.json")
    if method == "GET" and route == "/api/configuration":
        return 200, {"configuration": example("configuration-default.json"), "source": "default",
                     "name": "PenguinSlicer default", "revision": None}
    if method == "PUT" and route == "/api/configuration":
        return 200, example("wizard-front/configuration-written.json")
    if method == "GET" and route == "/api/settings-table":
        return 200, example("settings-table.json")
    if method == "POST" and route == "/api/parts":
        return 201, part_record_of(path, body)
    if method == "POST" and route == "/api/slices":
        return 202, example("wizard-front/slice-accepted.json")
    if method == "GET" and route.startswith("/api/slices/") and route.endswith("/summary"):
        return 200, example("wizard-front/slice-summary.json")
    if method == "GET" and route.startswith("/api/slices/") and route.endswith("/file"):
        name = example("wizard-front/slice-summary.json")["sliced_file"]["file"]
        return 200, SLICED.read_bytes(), {"Content-Disposition": f'attachment; filename="{name}"'}
    if method == "GET" and route.startswith("/api/slices/") and route.count("/") == 3:
        return 200, example("wizard-front/slice-done.json")
    if method == "POST" and route in ("/api/reports/failure", "/api/reports/drawing"):
        return 204, None
    return 404, error_report("front.no_such_request")


class FakeFrontServer:
    def __init__(self, dist, version="20261127T221405Z-0000000", printer=False):
        # the printer's requests (phase 5), and each delivery job's open streams: a queue each,
        # fed the job's reports, ended by the final one, by a restart or by the stop
        self.printer = FakePrinter(error_report) if printer else None
        self.delivery_streams = {}
        if self.printer:
            self.printer.on_report = self._to_streams
        self.dist = Path(dist)
        self.version = version
        self.page = (self.dist / "index.html").read_text(encoding="utf-8").replace(PLACEHOLDER, version)
        self.requests = []
        self.request_headers = []
        self.bodies = []                # (method, path, the request's body as bytes)
        self.files = {}                 # path: bytes, served to a test's own fetch (a part's STL file)
        self.scripts = {}
        self.lock = threading.Lock()
        self.stopping = threading.Event()        # set at the stop, which ends every stream held open
        self.held = []
        self.printer_gate = None                 # hold_printer_status(): the next GET /api/printer waits on it
        # True once a deploy has replaced the page files: this release's assets are answered 404,
        # as the new front server answers a name it does not have
        self.assets_gone = False
        # The sign-in, as the real front server keeps it: off until a test turns it on with
        # `new_cookie_key()`, which makes every cookie set before unreadable, as a front server
        # restarted on one machine with no cookie key given does. Then a request without the
        # current cookie is answered 401 front.not_signed_in (`/` sends the browser on the trip),
        # and `/signin` sets the cookie and sends the browser back to `return`.
        self.sign_in_required = False
        self.cookie = "0"
        # The cookie reaches the page's own loading but none of its requests (a browser that sends it
        # with the tab's navigation and withholds it from the page's fetches): every /api/ request is
        # answered 401 front.not_signed_in, while `/signin` and the page load as usual, so the page's
        # trip comes back still not signed in.
        self.withhold_cookie = False
        # The front server's check of the wizard's mark, from phase 3: a changing request without
        # `X-PenguinSlicer-Wizard: 1` is answered 403 front.not_from_wizard. BELIEVED: the
        # contract's rule, built by the front server's own lane; the joined run shows it.
        self.checks_mark = True
        server = self

        class Handler(BaseHTTPRequestHandler):
            def handle_any(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                with server.lock:
                    server.requests.append(self.path)
                    server.request_headers.append((method, self.path, {k.lower(): v for k, v in self.headers.items()}))
                    server.bodies.append((method, self.path, body))
                    # a request refused for its sign-in never reaches the route, so it takes no
                    # scripted answer: the answer waits for the request made again after the trip
                    refused = server.sign_in_required and not self.signed_in() and not self.path.startswith("/signin")
                    queue = None if refused else server.scripts.get((method, self.path.split("?")[0]))
                    scripted = queue.pop(0) if queue else None
                    test_file = server.files.get(self.path) if method == "GET" else None
                if test_file is not None:
                    self.answer(200, "application/octet-stream", test_file)
                    return
                if method == "GET" and self.path.startswith("/signin"):
                    # The development identity's trip: its cookie at once, and back to `return`.
                    back = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("return", ["/"])[0]
                    cookie = server.cookie
                    self.answer(302, "text/plain", b"", headers={
                        "Location": back if back.startswith("/") and not back.startswith("//") else "/",
                        "Set-Cookie": f"penguinslicer={cookie}; HttpOnly; Path=/; SameSite=Lax"})
                    return
                if method == "GET" and self.path == "/signed-out":
                    # The front server's plain page after Sign out (the contract's `GET /signed-out`).
                    self.answer(200, TYPES[".html"], SIGNED_OUT_PAGE, page=True)
                    return
                if method == "POST" and self.path == "/api/signout":
                    # Ends the sign-in, signed in or not: the cookie removed.
                    if server.checks_mark and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                        self.json(403, error_report("front.not_from_wizard"))
                        return
                    self.json(200, example("wizard-front/signout.json"), {
                        "Set-Cookie": "penguinslicer=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"})
                    return
                if server.checks_mark and method in ("POST", "PUT", "DELETE") and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                    self.json(403, error_report("front.not_from_wizard"))
                    return
                if server.withhold_cookie and self.path.startswith("/api/"):
                    self.json(401, error_report("front.not_signed_in"))
                    return
                if server.sign_in_required and not self.signed_in():
                    if method == "GET" and self.path.split("?")[0] == "/":
                        self.answer(302, "text/plain", b"", headers={
                            "Location": "/signin?return=" + urllib.parse.quote(self.path, safe="")})
                    else:
                        self.json(401, error_report("front.not_signed_in"))
                    return
                if method == "GET" and self.path == "/":
                    self.answer(200, TYPES[".html"], server.page.encode("utf-8"), page=True)
                    return
                if method == "GET" and self.path.startswith("/assets/"):
                    name = self.path.removeprefix("/assets/")
                    asset = server.dist / "assets" / name
                    if "/" not in name and asset.is_file() and not server.assets_gone:
                        self.answer(200, TYPES.get(asset.suffix, "application/octet-stream"), asset.read_bytes(),
                                    cache="private, max-age=31536000, immutable")
                    else:
                        self.json(404, error_report("front.no_such_request"))
                    return
                route = self.path.split("?")[0]
                if scripted is None and server.printer and route.startswith("/api/printer"):
                    gate = None
                    if method == "GET" and route == "/api/printer":
                        with server.lock:
                            gate, server.printer_gate = server.printer_gate, None
                            if gate is not None:
                                server.held.append(gate)
                                if server.stopping.is_set():
                                    gate.release()
                    if gate is not None:
                        gate.arrived.set()
                        gate.released.wait()
                    lower = {k.lower(): v for k, v in self.headers.items()}
                    with server.lock:
                        printer = server.printer.answer(method, self.path, lower, body)
                    if printer and printer[0] == "stream":
                        self.delivery_stream(printer[1])
                        return
                    if printer:
                        self.json(printer[1], printer[2], printer[3])
                        return
                if scripted is None and method == "GET" and route.startswith("/api/slices/") and route.endswith("/events"):
                    scripted = stream(EXAMPLE_EVENTS)
                if isinstance(scripted, stream):
                    self.stream(scripted)
                    return
                if isinstance(scripted, held):
                    with server.lock:
                        server.held.append(scripted)
                        if server.stopping.is_set():
                            scripted.release()
                    scripted.arrived.set()
                    scripted.released.wait()
                    scripted = scripted.answer
                answer = scripted if scripted is not None else default_answer(method, self.path, body)
                status, content, *rest = answer
                if isinstance(content, bytes):
                    self.answer(status, "application/octet-stream", content, headers=rest[0] if rest else {})
                else:
                    self.json(status, content, rest[0] if rest else {})

            def signed_in(self):
                cookies = [c.strip() for c in (self.headers.get("Cookie") or "").split(";")]
                return f"penguinslicer={server.cookie}" in cookies

            def stream(self, answer):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    for chunk in answer.chunks:
                        self.wfile.write(chunk.encode("utf-8"))
                        self.wfile.flush()
                    if answer.hold:
                        with server.lock:
                            server.held.append(answer)
                            if server.stopping.is_set():
                                answer.release()
                        answer.released.wait()
                except (BrokenPipeError, ConnectionResetError):
                    pass
                self.close_connection = True

            def delivery_stream(self, delivery_id):
                """A delivery job's stream: the version and its latest report at once, then each
                report fed, until the final one, a restart or the stop."""
                with server.lock:
                    report = server.printer.snapshot(delivery_id)
                    feed = None
                    if report["state"] not in FINAL and not server.stopping.is_set():
                        feed = queue.Queue()
                        server.delivery_streams.setdefault(delivery_id, []).append(feed)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    self.wfile.write((version_event(server.version) + progress_event(report)).encode("utf-8"))
                    self.wfile.flush()
                    while feed is not None:
                        item = feed.get()
                        if item[0] != "report":
                            break
                        self.wfile.write(progress_event(item[1]).encode("utf-8"))
                        self.wfile.flush()
                        if item[1]["state"] in FINAL:
                            break
                except (BrokenPipeError, ConnectionResetError):
                    pass
                finally:
                    if feed is not None:
                        with server.lock:
                            open_ = server.delivery_streams.get(delivery_id, [])
                            if feed in open_:
                                open_.remove(feed)
                self.close_connection = True

            def do_GET(self):
                self.handle_any("GET")

            def do_POST(self):
                self.handle_any("POST")

            def do_PUT(self):
                self.handle_any("PUT")

            def do_DELETE(self):
                self.handle_any("DELETE")

            def json(self, status, body, headers=None):
                data = b"" if body is None else json.dumps(body).encode("utf-8")
                self.answer(status, "application/json", data, headers=headers or {})

            def answer(self, status, content_type, body, page=False, cache="no-store", headers=None):
                self.send_response(status)
                if body or status != 204:
                    self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-PenguinSlicer-Version", server.version)
                self.send_header("Cache-Control", "private, no-cache" if page else cache)
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                if page:
                    self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/"
        # A short poll, so that shutting the server down at the end of a test is quick.
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)

    def new_cookie_key(self):
        """Every cookie set so far becomes unreadable, and the sign-in is required from now on."""
        with self.lock:
            self.sign_in_required = True
            self.cookie = str(int(self.cookie) + 1)

    def script(self, method, path, *answers):
        with self.lock:
            self.scripts.setdefault((method, path), []).extend(answers)

    # ---- the printer (with printer=True)

    def set_printer(self, body):
        """The body GET /api/printer answers ({"printer": …}), until a pairing or an unpairing sets it."""
        with self.lock:
            self.printer.printer = body

    def hold_printer_status(self):
        """The next GET /api/printer waits, unanswered, until the gate this returns is released (or
        the server stops); it then answers the body set at that moment. The gate's `arrived` is set
        when the request reaches the fake."""
        gate = stream(hold=True)
        gate.arrived = threading.Event()
        with self.lock:
            self.printer_gate = gate
        return gate

    def set_mine(self, body):
        """The body GET /api/printer/mine answers ({"live", "last_print"})."""
        with self.lock:
            self.printer.mine = body

    def set_delivery(self, delivery_id, report, slice=None, sent_at="2026-11-28T18:12:30Z", kept=None):
        """A delivery job known to the fake, with its latest report; `slice` the slice job it uses,
        and `kept` the sliced_file_kept its final report names (by default, one the fake makes up)."""
        with self.lock:
            self.printer.deliveries[delivery_id] = {"report": report, "slice": slice, "sent_at": sent_at, "kept": kept}

    def offer_code(self, code):
        """A pairing code a connector offers, besides the example files' B6MQDN77."""
        with self.lock:
            self.printer.offered.add(code)

    def feed_delivery(self, delivery_id, report):
        """A delivery job's new report, sent on each of its open streams; a final one ends them."""
        with self.lock:
            self.printer.feed(delivery_id, report)

    def refuse(self, kind, code, retry_after=None):
        """The next request of `kind` (printer-codes.json's kinds) is refused with `code`."""
        with self.lock:
            self.printer.refusals.append((kind, code, retry_after))

    @property
    def refusals(self):
        with self.lock:
            return list(self.printer.refusals)

    def restart(self, sequence):
        """A restart of the front server: every progress stream held open is ended, and each
        delivery job's report goes on from `sequence`, its print's figures left out."""
        with self.lock:
            for feeds in self.delivery_streams.values():
                for feed in feeds:
                    feed.put(("cut",))
            self.delivery_streams = {}
            for answer in self.held:
                answer.release()
            self.held = []
            self.printer.restart(sequence)

    def _to_streams(self, delivery_id, report):
        # told under the lock, by the model, of each new report
        for feed in self.delivery_streams.get(delivery_id, []):
            feed.put(("report", report))

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        with self.lock:
            self.stopping.set()
            for feeds in self.delivery_streams.values():
                for feed in feeds:
                    feed.put(("end",))
            for answer in self.held:
                answer.release()
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join()
