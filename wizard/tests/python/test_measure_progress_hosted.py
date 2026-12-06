"""The measurement of progress through the hosts (scripts/measure_progress_hosted.py), against a fake
front server on loopback: the run signs in with the cookie, sends the page's headers and the
wizard's mark, uploads its part, submits one instance with the group's first profile, and follows
the slice job by its stream (chunked, as a host sends it, and reopened when it closes early) and by
asking; the verdict's rule on its own. The fake never waits on time: its slice job moves on one
report each time it is asked about, and a held stream sends nothing until the job has ended."""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from scripts import measure_progress_hosted as measure

GROUP = "61a9c0d2e4b7f80012345678"
PROFILE = {"name": "Standard", "printer": "Bambu Lab H2S 0.6 nozzle", "filament": "Generic PETG @BBL H2S",
           "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "overrides": {"enable_support": "1"}}
REPORTS = 6


class FakeHosted:
    """A front server whose slice job moves on one report each time it is asked about; its stream
    sends each report as it is made (`held` False) or all of them only once the job has ended, and
    closes once early, after its first report, so that the run must open it again."""

    def __init__(self, held):
        self.held = held
        self.requests = []
        self.made = 0
        self.changed = threading.Condition()
        self.stream_opened = 0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def send_json(self, status, body):
                data = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def handle_any(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                fake.requests.append((method, self.path, dict(self.headers), body))
                if self.headers.get("Cookie") != "penguinslicer=made-up-cookie":
                    return self.send_json(401, {"code": "front.not_signed_in"})
                if method != "GET" and self.headers.get("X-PenguinSlicer-Wizard") != "1":
                    return self.send_json(403, {"code": "front.not_from_wizard"})
                if self.path == "/api/me":
                    return self.send_json(200, {"user": {"id": "u", "name": "U"}, "groups": [{"id": GROUP, "name": "G"}]})
                if self.path == "/api/configuration":
                    return self.send_json(200, {"configuration": {"filaments": [{"name": "PETG", "profiles": [PROFILE]}]},
                                                "source": "group", "name": "G", "revision": 1})
                if self.path == "/api/parts?units=mm":
                    return self.send_json(201, {"sha256": "a" * 64, "units": "mm", "measurements": {}, "warnings": []})
                if self.path == "/api/slices":
                    return self.send_json(202, {"slice": {"id": "j1", "progress": fake.report(0)}})
                if self.path == "/api/slices/j1":
                    with fake.changed:
                        fake.made = min(fake.made + 1, REPORTS)
                        fake.changed.notify_all()
                        return self.send_json(200, {"progress": fake.report(fake.made)})
                if self.path == "/api/slices/j1/events":
                    return self.stream()
                return self.send_json(404, {"code": "front.no_such_request"})

            def chunk(self, text):
                data = text.encode("utf-8")
                self.wfile.write(f"{len(data):x}\r\n".encode() + data + b"\r\n")
                self.wfile.flush()

            def stream(self):
                fake.stream_opened += 1
                first = fake.stream_opened == 1
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                self.chunk('event: version\ndata: {"version": "v"}\n\n: keep-alive\n\n')
                sent = 0
                while True:
                    with fake.changed:
                        while not (fake.made > sent and (not fake.held or fake.made == REPORTS)):
                            fake.changed.wait()
                        made = fake.made
                    for n in range(sent + 1, made + 1):
                        report = fake.report(n)
                        self.chunk(f"event: progress\nid: {n}\ndata: {json.dumps(report)}\n\n")
                    sent = made
                    if first or sent == REPORTS:
                        break
                self.wfile.write(b"0\r\n\r\n")
                self.close_connection = True

            def do_GET(self):
                self.handle_any("GET")

            def do_POST(self):
                self.handle_any("POST")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)

    @staticmethod
    def report(n):
        state = "done" if n == REPORTS else "queued" if n == 0 else "running"
        return {"job": "j1", "state": state, "stage": f"stage_{n}", "sequence": n + 1}

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        with self.changed:
            self.made = REPORTS
            self.changed.notify_all()
        self.httpd.shutdown()
        self.httpd.server_close()


class Clock:
    """The run's clock: one second for each read, so that the order of the reads is the time."""

    def __init__(self):
        self.now = 0.0
        self.lock = threading.Lock()

    def __call__(self):
        with self.lock:
            self.now += 1.0
            return self.now


def arguments(base, held_after_s):
    return argparse.Namespace(base=base, group=None, part=str(measure.PART), poll_s=0.001, held_after_s=held_after_s,
                              limit_s=60.0, timeout_s=30.0)


def test_a_stream_that_brings_every_report_is_unheld_and_the_run_asks_as_the_page_asks():
    lines = []
    with FakeHosted(held=False) as fake:
        # with no bound on the lag, the run shows only that every report came by the stream
        assert measure.run(arguments(fake.base, held_after_s=1e9), "made-up-cookie", out=lines.append, clock=Clock()) == 0
    assert lines[-1].startswith("Verdict: unheld")
    assert fake.stream_opened >= 2, "the stream that closed early was opened again"
    sent = {(m, p): h for (m, p, h, b) in fake.requests}
    assert sent[("POST", "/api/slices")]["X-PenguinSlicer-Wizard"] == "1"
    assert sent[("POST", "/api/slices")]["X-PenguinSlicer-Group"] == GROUP
    assert "X-PenguinSlicer-Wizard" not in sent[("GET", "/api/slices/j1")]
    plate = json.loads([b for (m, p, h, b) in fake.requests if p == "/api/slices"][0])
    assert (plate["printer"], plate["filament"], plate["process"], plate["overrides"]) == (
        PROFILE["printer"], PROFILE["filament"], PROFILE["process"], PROFILE["overrides"])
    assert plate["instances"] == [{"ref": "p1", "orientation": "+z", "angle": 0, "x": 100.0, "y": 100.0}]
    assert not any("made-up-cookie" in line for line in lines), "the cookie is never printed"


def test_a_stream_held_until_the_end_is_held():
    lines = []
    with FakeHosted(held=True) as fake:
        assert measure.run(arguments(fake.base, held_after_s=1.0), "made-up-cookie", out=lines.append, clock=Clock()) == 1
    assert lines[-1].startswith("Verdict: held")


def test_a_cookie_the_front_server_does_not_read_ends_the_run_saying_so():
    lines = []
    with FakeHosted(held=False) as fake:
        assert measure.run(arguments(fake.base, 1.0), "stale", out=lines.append, clock=Clock()) == 2
    assert lines == ["GET /api/me answered 401: front.not_signed_in. Is the cookie current?"]


def test_a_hosted_address_sends_the_cookie_under_its_hosted_name():
    # Hosted, the front server names its cookie with the prefix __Host-.
    hosted = measure.Front("https://penguinslicer.popcornpenguins.com", "made-up-cookie", 1.0)
    assert hosted.headers("GET")["Cookie"] == "__Host-penguinslicer=made-up-cookie"


def test_without_the_cookie_in_the_environment_the_run_names_the_variable(monkeypatch, capsys):
    monkeypatch.delenv(measure.COOKIE_VARIABLE, raising=False)
    assert measure.main(["--base", "http://127.0.0.1:9"]) == 2
    assert "PENGUINSLICER_COOKIE is not set" in capsys.readouterr().err


@pytest.mark.parametrize("seen, result", [
    ({1: {"state": "running", "stage": "a", "asking": 1.0, "stream": 1.9}}, "unheld"),
    ({1: {"state": "running", "stage": "a", "asking": 1.0, "stream": 2.1}}, "held"),
    ({1: {"state": "running", "stage": "a", "asking": 1.0, "stream": None}}, "held"),
    ({1: {"state": "running", "stage": "a", "asking": None, "stream": 5.0}}, "unheld"),
    ({1: {"state": "running", "stage": "a", "asking": 3.0, "stream": 1.0}}, "unheld"),
])
def test_the_verdict_holds_a_report_held_when_the_stream_brings_it_late_or_never(seen, result):
    assert measure.verdict(seen, 1.0)[0] == result
