"""The timing of requests (the Sentry design's details, "Slow requests"): one `slow_request`
line for each request or call past its type's threshold, never with a path's ids, a query
string or a host; a `request_summary` line for each type every `SUMMARY_S`; the early warning
`requests-slow`. Time passes on the fake clock, moved by the handler or the transport the
test gives."""

import httpx
import pytest
from flask import request

import relay_fake
from front_helpers import Lines, front, sign_in
from front_lines_helpers import buffered, context_of
from onshape_standin import OnshapeStandIn
from penguin_front import requests_timing
from penguin_front.identity import signed_in
from penguin_front.r2 import R2Bucket
from penguin_front.requests_timing import Timing
from penguin_front.settings import SENTRY_SLOW_S_DEFAULTS
from penguin_front.slice_client import SliceClient, SliceUnreachable

SLOW_FIELDS = {"event", "direction", "type", "route", "method", "status", "duration_s",
               "bytes", "in_flight", "threads_in_use"}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    app = buffered(front(tmp_path, clock, log))

    @app.get("/test/slow/<thing>")
    def slow(thing):
        signed_in()
        clock.advance(float(request.args.get("s", "2")))
        return {"thing": thing}

    @app.get("/test/unsigned")
    def unsigned():
        clock.advance(float(request.args.get("s", "2")))
        return {}

    @app.get("/test/status/<int:status>")
    def status(status):
        signed_in()
        clock.advance(float(request.args.get("s", "0")))
        return {}, status

    return app


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def timing_of(app):
    return context_of(app)["requests_timing"]


# What each request is.

@pytest.mark.parametrize("method, route, kind", [
    ("GET", "/", "entry"), ("GET", "/app", "entry"), ("GET", "/signin", "entry"), ("GET", "/signin/callback", "entry"),
    ("POST", "/api/parts", "transfer"), ("GET", "/api/slices/<slice>/file", "transfer"),
    ("GET", "/api/slices/<slice>/events", "stream_first"),
    ("GET", "/api/printer/deliveries/<delivery>/events", "stream_first"),
    ("GET", "/api/me", "page"), ("POST", "/api/slices", "page"),
    ("GET", "/assets/<file>", "page"), ("GET", "/health", None),
    ("GET", "/health/joints", None),
    ("GET", "/api/printer/printers/<printer>/pictures/<picture>", None)])
def test_each_request_of_the_page_has_its_type(method, route, kind):
    assert requests_timing.front_type(method, route) == kind


@pytest.mark.parametrize("method, path, kind, route", [
    ("POST", "/printer/connector/telemetry", "connector", "/printer/connector/telemetry"),
    ("POST", "/printer/connector/pair", "connector", "/printer/connector/pair"),
    ("POST", "/printer/connector/jobs/d-123/ack", "connector",
     "/printer/connector/jobs/<job_id>/ack"),
    ("GET", "/printer/download/d-123/s3cr3t", "connector_fetch",
     "/printer/download/<delivery_id>/<download>"),
    ("POST", "/printer/connector/sync", None, "/printer/connector/sync"),
    ("GET", "/printer/elsewhere/x", "connector", "GET /printer")])
def test_each_request_of_the_connector_has_its_type_and_route(method, path, kind, route):
    assert requests_timing.connector_type(method, path) == (kind, route)


def test_the_thresholds_are_the_settings():
    timing = Timing(clock=None, log=Lines(), slow_s={**SENTRY_SLOW_S_DEFAULTS, "page": 0.5})
    assert timing.slow_s["page"] == 0.5 and timing.slow_s["onshape"] == 5.0


# Slow lines.

def test_a_request_past_its_threshold_gives_one_line_with_its_template_and_no_ids(
        client, log):
    answer = client.get("/test/slow/abc123?s=1.5&secret=planted")
    [line] = log.events("slow_request")
    assert set(line) == SLOW_FIELDS | {"user_key"}
    assert line == {"event": "slow_request", "direction": "in", "type": "page",
                    "route": "/test/slow/<thing>", "method": "GET", "status": 200,
                    "duration_s": 1.5, "bytes": len(answer.get_data()), "in_flight": 1,
                    "threads_in_use": 1, "user_key": "dev-user"}
    assert "abc123" not in str(line) and "planted" not in str(line)


def test_a_request_under_its_threshold_gives_none(client, log):
    client.get("/test/slow/x?s=1.0")
    assert log.events("slow_request") == []


def test_a_request_with_no_sign_in_gives_no_line_but_is_counted(app, log):
    app.test_client().get("/test/unsigned?s=3")
    assert log.events("slow_request") == []
    timing_of(app).summarise()
    [summary] = log.events("request_summary")
    assert (summary["type"], summary["count"]) == ("page", 1)


def test_the_health_routes_are_neither_lined_nor_counted(app, log, clock):
    client = app.test_client()
    client.get("/health")
    client.get("/health/joints")
    timing_of(app).summarise()
    assert log.events("request_summary") == [] and log.events("slow_request") == []


def test_a_request_no_route_matches_is_named_by_its_prefix_or_other(app):
    assert requests_timing.unmatched_route("GET", "/api/nothing/here") == "GET /api"
    assert requests_timing.unmatched_route("POST", "/whatever/9") == "other"


def test_the_connectors_requests_are_timed_with_the_rest(tmp_path, clock):
    log = Lines()
    app = buffered(front(tmp_path, clock, log, relay_package=relay_fake))
    relay = context_of(app)["relay"]
    relay.on_connector_request = lambda _request: clock.advance(1.5)
    client = app.test_client()
    client.post("/printer/connector/telemetry", data=b"{}")
    client.get("/printer/download/d-1/a-secret-of-the-download")
    client.post("/printer/connector/sync", data=b"{}")          # the held sync: never
    routes = [(line["type"], line["route"]) for line in log.events("slow_request")]
    assert routes == [("connector", "/printer/connector/telemetry")]
    clock_s = {**SENTRY_SLOW_S_DEFAULTS}
    assert clock_s["connector_fetch"] == 30.0                   # the fetch was not slow
    relay.on_connector_request = lambda _request: clock.advance(31)
    client.get("/printer/download/d-1/a-secret-of-the-download")
    assert log.events("slow_request")[-1]["route"] == "/printer/download/<delivery_id>/<download>"
    assert "a-secret" not in str(log.lines)


def test_a_connector_refused_its_token_gives_no_line(tmp_path, clock):
    log = Lines()
    app = buffered(front(tmp_path, clock, log, relay_package=relay_fake))
    relay = context_of(app)["relay"]
    relay.connector_answer = ("401 Unauthorized", [("Content-Type", "application/json")], b"{}")
    relay.on_connector_request = lambda _request: clock.advance(5)
    app.test_client().post("/printer/connector/telemetry", data=b"{}")
    assert log.events("slow_request") == []


def test_a_progress_stream_is_measured_to_its_first_report(clock):
    log = Lines()
    timing = Timing(clock=clock, log=log, slow_s=SENTRY_SLOW_S_DEFAULTS)

    def stream(environ, start_response):
        start_response("200 OK", [])

        def reports():
            clock.advance(2.5)
            yield b"event: progress\n\n"
            clock.advance(100)
            yield b"event: progress\n\n"
        return reports()

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/api/slices/j1/events",
               "penguin.timing": {"route": "/api/slices/<slice>/events", "user_key": "u"}}
    body = timing.front(stream)(environ, lambda *a: None)
    list(body)
    body.close()
    [line] = log.events("slow_request")
    assert (line["type"], line["duration_s"]) == ("stream_first", 2.5)


# Summaries.

def test_a_summary_for_each_type_with_requests_with_its_buckets_and_figures(client, app,
                                                                             log):
    for seconds in ("0.05", "0.2", "0.3", "0.7", "1.5", "3", "7", "20", "40", "0"):
        client.get(f"/test/slow/x?s={seconds}")
    client.get("/test/status/503")
    client.get("/test/status/404")
    timing_of(app).summarise()
    # The sign-in before them is the entry type's (`/signin`), summarised apart.
    summary, entry = log.events("request_summary")
    assert (entry["type"], entry["count"]) == ("entry", 1)
    assert summary == {"event": "request_summary", "type": "page", "count": 12,
                       "b_0_1": 4, "b_0_25": 1, "b_0_5": 1, "b_1": 1, "b_2": 1, "b_5": 1,
                       "b_10": 1, "b_30": 1, "b_inf": 1, "p50_s": 0.3, "p90_s": 20.0,
                       "max_s": 40.0, "status_5xx": 1, "status_4xx": 1, "threads_max": 1}
    timing_of(app).summarise()                      # an interval with no request: no line
    assert len(log.events("request_summary")) == 2


def test_page_requests_running_slow_warn_once_while_they_stand(client, app, log):
    timing = timing_of(app)

    def interval(seconds, count=10):
        for _ in range(count):
            client.get(f"/test/slow/x?s={seconds}")
        timing.summarise()

    interval("5.5", count=9)                         # fewer than ten: no warning
    assert log.events("early_warning") == []
    interval("5.5")
    assert log.events("early_warning") == [
        {"event": "early_warning", "warning": "requests-slow", "subject": "page",
         "share": 1.1, "limit": 5.0, "p90_s": 5.5, "count": 10}]
    interval("6")                                    # still standing: not again
    assert len(log.events("early_warning")) == 1
    interval("0.5")                                  # no longer
    interval("6")
    assert len(log.events("early_warning")) == 2


# Calls out.

def slow_transport(clock, seconds, status=200, content=b"{}", headers=None):
    def handle(_request):
        clock.advance(seconds)
        return httpx.Response(status, stream=httpx.ByteStream(content), headers=headers or {})
    return httpx.MockTransport(handle)


def test_a_call_to_the_slice_service_is_timed_around_the_call(clock):
    log = Lines()
    timing = Timing(clock=clock, log=log, slow_s=SENTRY_SLOW_S_DEFAULTS)
    client = SliceClient("http://127.0.0.1:9", transport=slow_transport(clock, 2.5))
    client.timer = timing.out
    client.send("GET", "/slices", again=True)
    client.send("GET", "/slices/j-77/summary", again=True)
    [first, second] = log.events("slow_request")
    assert first == {"event": "slow_request", "direction": "out", "type": "call",
                     "route": "slice:list", "method": "GET", "status": 200, "duration_s": 2.5,
                     "bytes": 2, "in_flight": 0, "threads_in_use": 0}
    assert second["route"] == "slice:summary"


def test_a_call_that_fails_is_timed_with_no_status(clock):
    log = Lines()
    timing = Timing(clock=clock, log=log, slow_s=SENTRY_SLOW_S_DEFAULTS)

    def refuse(_request):
        clock.advance(3)
        raise httpx.ConnectError("refused, by the test")

    client = SliceClient("http://127.0.0.1:9", transport=httpx.MockTransport(refuse))
    client.timer = timing.out
    with pytest.raises(SliceUnreachable):
        client.send("POST", "/slices", again=False, content=b"{}")
    [line] = log.events("slow_request")
    assert (line["route"], line["status"], line["duration_s"]) == ("slice:submit", None, 3)


@pytest.mark.parametrize("operation, route, kind", [
    (lambda b: b.put("sliced/u/j1.json", b"{}"), "r2:put_record", "call"),
    (lambda b: b.put("sliced/u/j1.gcode.3mf", b"x"), "r2:put_file", "store"),
    (lambda b: b.delete("sliced/u/j1.json"), "r2:delete", "call")])
def test_a_call_to_r2_is_timed_as_a_record_or_a_store(clock, operation, route, kind):
    log = Lines()
    timing = Timing(clock=clock, log=log, slow_s=SENTRY_SLOW_S_DEFAULTS)
    bucket = R2Bucket("https://r2.example", "penguinslicer-state", "id", "secret", clock,
                      transport=slow_transport(clock, 12, headers={"etag": '"abc"'}))
    bucket.timer = timing.out
    operation(bucket)
    [line] = log.events("slow_request")
    assert (line["route"], line["type"], line["status"]) == (route, kind, 200)
    assert "penguinslicer-state" not in str(line) and "r2.example" not in str(line)


def test_each_call_to_onshape_is_timed(tmp_path, clock):
    log = Lines()
    timing = Timing(clock=clock, log=log, slow_s=SENTRY_SLOW_S_DEFAULTS)
    standin = OnshapeStandIn()
    app = front(tmp_path, clock, Lines(), PENGUIN_DEV_IDENTITY=None,
                PENGUIN_RELAY_SECRET_KEY="5a" * 32, **standin.settings())
    onshape = context_of(app)["onshape"]
    onshape._http = httpx.Client(transport=slow_transport(clock, 6, content=b'{"id": "u"}'))
    onshape.timer = timing.out
    onshape.ask("/users/sessioninfo", {"access": "t"}, step="who")
    [line] = log.events("slow_request")
    assert (line["type"], line["route"], line["status"]) == ("onshape", "onshape:who", 200)
    assert "sessioninfo" not in str(line)


# The wiring.

def test_the_application_times_its_calls_and_summarises_on_its_interval(tmp_path, clock):
    app = front(tmp_path, clock, Lines(), PENGUIN_SENTRY_SUMMARY_S="0.05")
    ctx = context_of(app)
    timing = ctx["requests_timing"]
    [loop] = [loop for loop in ctx["loops"] if loop.name == "request_summary"]
    assert loop.seconds == 0.05
    assert timing.summarise in ctx["at_drain_end"]
    assert ctx["slice"].timer == timing.out
