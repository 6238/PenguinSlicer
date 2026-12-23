"""The browser tests' fake front server answers the printer's requests (wizard/README-details.md,
"By phase", phase 5 item 1) as the Node fake does: case by case from tests/fakes/printer-cases.json,
which the Node fake's test reads too, every code of the shared table on demand, a delivery job's
stream fed report by report, and a restart. Without `printer=True` it is a front server of
phase 2, which answers every printer request 404 front.no_such_request."""
import json
import re
import socket
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from tests_browser.fake_front_server import EXAMPLES, FakeFrontServer, PRINTER_CODES, progress_event, version_event

FAKES = Path(__file__).resolve().parents[1] / "fakes"
CASES = json.loads((FAKES / "printer-cases.json").read_text(encoding="utf-8"))["cases"]
VERSION_META = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'


def example(name):
    return json.loads((EXAMPLES / "wizard-front" / name).read_text(encoding="utf-8"))


def dist(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text(f"<html>{VERSION_META}</html>")
    return tmp_path


@pytest.fixture
def server(tmp_path):
    # a front server of stage 1, whose printer's model answers the pairing routes a front server
    # of now has retired (the Node twin, tests/printer-fakes.test.js, does the same)
    with FakeFrontServer(dist(tmp_path), printer=True, printers_before=True) as running:
        yield running


def ask(server, method, path, body=None, group=True):
    headers = {"X-PenguinSlicer-Group": "g"} if group else {}
    if method != "GET":
        headers["X-PenguinSlicer-Wizard"] = "1"     # the wizard's mark, as the page sends it
    data = None if body is None else json.dumps(body).encode("utf-8")
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(server.url.rstrip("/") + path, method=method, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            status, headers, raw = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        status, headers, raw = error.code, error.headers, error.read()
    return status, headers, json.loads(raw) if raw else None


def setup(server, given):
    if "printer" in given:
        body = example(given["printer"])
        server.set_printer({"printer": {**body["printer"], **given.get("printer_with", {})}})
    if "mine" in given:
        server.set_mine(example(given["mine"]))
    for code in given.get("offered", []):
        server.offer_code(code)
    for delivery, named in given.get("deliveries", {}).items():
        if isinstance(named, str):
            server.set_delivery(delivery, example(named)["progress"])
        else:
            server.set_delivery(delivery, named["report"], slice=named.get("slice"), kept=named.get("kept"))


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_the_python_fake_answers_as_the_example_files(server, case):
    setup(server, case.get("setup", {}))
    for request in case["requests"]:
        body = example(request["body"]) if "body" in request else request.get("send_json")
        status, headers, got = ask(server, request["method"], request["path"], body, group=not request.get("no_group"))
        where = f"{request['method']} {request['path']}"
        assert status == request["status"], where
        if "file" in request:
            assert got == example(request["file"]), where
        elif "code" in request:
            assert got["code"] == request["code"], where
        else:
            assert got == request["body_json"], where
        assert headers["X-PenguinSlicer-Version"] == server.version
        assert headers["Cache-Control"] == "no-store"


OF_KIND = {
    "status": ("GET", "/api/printer", None),
    "mine": ("GET", "/api/printer/mine", None),
    "pair": ("POST", "/api/printer/pairing", {"code": "b6mq dn77"}),
    "unpair": ("DELETE", "/api/printer/pairing", None),
    "send": ("POST", "/api/printer/deliveries", {"slice": "5e2b8c19"}),
    "delivery": ("GET", "/api/printer/deliveries/j5b20e7c4", None),
    "events": ("GET", "/api/printer/deliveries/j5b20e7c4/events", None),
    "cancel": ("POST", "/api/printer/deliveries/j5b20e7c4/cancel", None),
    "stop_following": ("POST", "/api/printer/deliveries/j5b20e7c4/stop-following", None),
    "print_stop": ("POST", "/api/printer/print-stop", {"print": "j5b20e7c4"}),
    "warning_answer": ("POST", "/api/printer/warning-answer", {"print": "j8c03a5f1", "warning": "q5d0c3b7a91e2f486", "answer": "ignore"}),
    "connection_change": ("POST", "/api/printer/connection-change",
                          {"printer": "p7c21e0b94a5d3f86", "values": {"address": "192.168.1.57"}}),
}
EXAMPLE_REFUSALS = [(e, kind) for e in PRINTER_CODES["examples"] for kind in e["kinds"]]


@pytest.mark.parametrize("entry, kind", EXAMPLE_REFUSALS, ids=[f"{e['code']}-{k}" for e, k in EXAMPLE_REFUSALS])
def test_on_demand_a_code_with_an_example_file_is_that_file(server, entry, kind):
    server.refuse(kind, entry["code"], retry_after=entry.get("retry_after"))
    status, headers, got = ask(server, *OF_KIND[kind])
    assert status == PRINTER_CODES["codes"][entry["code"]]["status"]
    assert got == example(entry["file"])
    # the file is one of this code: the table cannot lend a code another code's answer
    assert got["code"] == entry["code"]
    assert headers.get("Retry-After") == (None if entry.get("retry_after") is None else str(entry["retry_after"]))
    assert server.refusals == []


@pytest.mark.parametrize("kind", ["send", "pair", "cancel"])
@pytest.mark.parametrize("wait, remedy", [(1, "Wait 1 second, then try again."),
                                          (7, "Wait 7 seconds, then try again."),
                                          (45, "Wait a minute, then try again.")])
def test_a_rate_limited_refusal_names_the_wait_its_header_gives(server, kind, wait, remedy):
    # a test's own Retry-After never leaves a file's sentence naming another wait
    server.refuse(kind, "delivery.rate_limited", retry_after=wait)
    status, headers, got = ask(server, *OF_KIND[kind])
    assert status == 429
    assert headers.get("Retry-After") == str(wait)
    assert got["remedy"] == remedy


@pytest.mark.parametrize("code", sorted(PRINTER_CODES["codes"]))
def test_on_demand_every_code_is_refused_with_its_status_and_retryable(server, code):
    known = PRINTER_CODES["codes"][code]
    server.refuse("send", code)
    status, _, got = ask(server, *OF_KIND["send"])
    assert status == known["status"]
    assert got["code"] == code
    assert got["retryable"] == known["retryable"]
    if "action" in known:
        assert got["action"] == known["action"]
    assert all(isinstance(got[f], str) for f in ("message", "remedy", "detail"))


def example_reports():
    text = (EXAMPLES / "wizard-front" / "printer-delivery-events.txt").read_text(encoding="utf-8")
    return [json.loads(m) for m in re.findall(r"^event: progress\nid: \d+\ndata: (.*)$", text, re.M)]


class Events:
    """A delivery job's stream read by a plain socket, so that the test reads each event as the
    fake writes it and sees the stream end or be cut."""

    def __init__(self, server, path):
        host, port = server.httpd.server_address[:2]
        self.sock = socket.create_connection((host, port), timeout=10)
        self.sock.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nX-PenguinSlicer-Group: g\r\n\r\n".encode())
        self.file = self.sock.makefile("rb")
        self.status = int(self.file.readline().split()[1])
        self.headers = {}
        while (line := self.file.readline().decode()) not in ("\r\n", "\n", ""):
            name, value = line.split(":", 1)
            self.headers[name.strip().lower()] = value.strip()

    def event(self):
        """The text of the next event (to its blank line), or '' when the stream has ended."""
        lines = []
        while True:
            line = self.file.readline().decode()
            if line == "":
                return "".join(lines)
            lines.append(line)
            if line == "\n":
                return "".join(lines)

    def close(self):
        self.file.close()
        self.sock.close()


def test_a_delivery_jobs_stream_sends_the_version_and_the_latest_report_then_each_report_fed_and_ends(server):
    reports = example_reports()
    server.set_delivery("j5b20e7c4", reports[0])
    stream = Events(server, "/api/printer/deliveries/j5b20e7c4/events")
    try:
        assert stream.status == 200
        assert stream.headers["content-type"] == "text/event-stream"
        assert stream.event() == version_event(server.version)
        assert stream.event() == progress_event(reports[0])
        for report in reports[1:]:
            server.feed_delivery("j5b20e7c4", report)
            assert stream.event() == progress_event(report)
        assert stream.event() == ""
    finally:
        stream.close()
    assert ask(server, *OF_KIND["delivery"])[2] == {"progress": reports[-1]}


FINAL_BY_REQUEST = [
    ("stop following: accepted for a stale", "/api/printer/deliveries/j5b20e7c4/stop-following", "printer-stop-following.json"),
    ("cancel: a queued delivery job", "/api/printer/deliveries/j7d03a9e5/cancel", "printer-cancel-cancelled.json"),
]


@pytest.mark.parametrize("prefix, path, file", FINAL_BY_REQUEST, ids=["stop-following", "cancel-at-once"])
def test_a_final_report_by_request_is_sent_on_the_open_stream_which_then_ends(server, prefix, path, file):
    case = next(c for c in CASES if c["name"].startswith(prefix))
    setup(server, case["setup"])
    delivery_id, given = next(iter(case["setup"]["deliveries"].items()))
    stream = Events(server, f"/api/printer/deliveries/{delivery_id}/events")
    try:
        assert stream.event() == version_event(server.version)
        assert stream.event() == progress_event(given["report"])
        status, _, got = ask(server, "POST", path)
        assert (status, got) == (200, example(file))
        final = example(file)["progress"]
        last = re.fullmatch(r"event: progress\nid: (\d+)\ndata: (.*)\n\n", stream.event())
        assert last, "the final report's event"
        assert (int(last.group(1)), json.loads(last.group(2))) == (final["sequence"], final)
        assert stream.event() == ""
    finally:
        stream.close()


def test_a_restart_cuts_every_stream_and_lowers_the_sequence_leaving_the_figures_out(server):
    # The figures and the printer's word are left out, as the real relay rebuilds a print under
    # way from its record (Relay.restore): `printing`, none of the printer's word until a sync.
    printing = example("printer-delivery-printing.json")["progress"]
    server.set_delivery("j5b20e7c4", printing)
    stream = Events(server, "/api/printer/deliveries/j5b20e7c4/events")
    try:
        stream.event()
        stream.event()
        server.restart(sequence=40)
        assert stream.event() == ""
    finally:
        stream.close()
    kept = {k: v for k, v in printing.items() if k not in ("percent", "layer", "total_layers", "remaining_min", "expected_s", "fraction",
                                                       "printer_stage", "printer_stage_label")}
    assert ask(server, *OF_KIND["delivery"])[2] == {"progress": {**kept, "sequence": 40}}
    again = Events(server, "/api/printer/deliveries/j5b20e7c4/events")
    try:
        again.event()
        assert again.event() == progress_event({**kept, "sequence": 40})
    finally:
        again.close()


def test_without_the_printer_it_is_a_front_server_of_phase_2(tmp_path):
    with FakeFrontServer(dist(tmp_path)) as phase_2:
        for method, path, body in OF_KIND.values():
            status, _, got = ask(phase_2, method, path, body)
            assert (status, got["code"]) == (404, "front.no_such_request"), path
