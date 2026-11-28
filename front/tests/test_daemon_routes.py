"""Routing the daemon's requests to the relay (README-details.md, "Running the relay, from
phase 5" and "Phase 5: the printer", item 4; contracts/relay-caller.md, "The daemon's
requests").

Every path beginning `/printer/` reaches the relay's `daemon_app` with its method, path,
query, headers and body unchanged, with `REMOTE_ADDR` and `wsgi.url_scheme` set, and none of
the rules of a page's request; its answer comes back unchanged but for the version and
`Cache-Control: no-store`. No other path reaches it."""

import json
import socket
import threading

import pytest
import waitress

import relay_fake
from front_helpers import VERSION, Lines, environ, sign_in
from penguin_front.app import create_app
from penguin_front.server import stop_server
from penguin_front.settings import Settings


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return create_app(Settings.from_environ(environ(tmp_path)), clock=clock, log=log,
                      version=VERSION, relay_package=relay_fake)


@pytest.fixture
def relay(app):
    return app.extensions["penguin_front"]["relay"]


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
@pytest.mark.parametrize("path", ["/printer/daemon/sync", "/printer/download/0f3a9b",
                                  "/printer/daemon/telemetry", "/printer/",
                                  "/printer/a//b", "/printer/anything/the/relay/may/add"])
def test_every_path_under_printer_reaches_daemon_app_unchanged_without_a_sign_in(
        client, relay, method, path):
    body = b'{"daemon": "d0123456789abcdef", "\xc3\xa9": 1}'
    answer = client.open(path, method=method, query_string="since=41&x=%2F", data=body,
                         headers={"Authorization": "Bearer a-token-of-the-daemons",
                                  "User-Agent": "penguin-delivery-daemon/1.1.0",
                                  "Content-Type": "application/json"})
    assert answer.status_code == 200 and answer.get_json() == {"stand_in": "daemon_app"}
    [seen] = relay.daemon_requests
    assert (seen.method, seen.path, seen.query, seen.body) == (method, path,
                                                               "since=41&x=%2F", body)
    assert seen.headers["Authorization"] == "Bearer a-token-of-the-daemons"
    assert seen.headers["User-Agent"] == "penguin-delivery-daemon/1.1.0"
    assert seen.headers["Content-Type"] == "application/json"
    assert seen.remote_addr == "127.0.0.1" and seen.url_scheme == "http"


def test_a_head_request_reaches_daemon_app_as_a_head(client, relay):
    client.head("/printer/daemon/sync")
    assert relay.daemon_requests[0].method == "HEAD"


def test_the_answer_is_the_relays_unchanged_but_for_the_two_headers_every_answer_has(
        client, relay):
    relay.daemon_answer = ("401 Unauthorized",
                           [("Content-Type", "application/json"), ("X-Relay-Own", "kept"),
                            ("Cache-Control", "max-age=600"),
                            ("X-PenguinSlicer-Version", "the relay's own")],
                           b'{"error": "repair"}')
    answer = client.post("/printer/daemon/sync")
    assert answer.status_code == 401 and answer.data == b'{"error": "repair"}'
    assert answer.headers["Content-Type"] == "application/json"
    assert answer.headers["X-Relay-Own"] == "kept"
    assert answer.headers.getlist("Cache-Control") == ["no-store"]
    assert answer.headers.getlist("X-PenguinSlicer-Version") == [VERSION]


def test_none_of_the_rules_of_a_pages_request_is_applied(client, relay, log):
    # No current group, no wizard's mark, an origin of another site, a cookie it does not
    # read: the relay gets it all, and the front server writes no line of its own.
    sign_in(client)
    before = len(log.lines)
    answer = client.post("/printer/daemon/sync", headers={"Origin": "https://elsewhere.example",
                                                           "X-PenguinSlicer-Group": "nobody"})
    assert answer.status_code == 200
    assert "Set-Cookie" not in answer.headers
    assert relay.daemon_requests[0].headers["Origin"] == "https://elsewhere.example"
    assert "Cookie" in relay.daemon_requests[0].headers
    assert log.lines[before:] == []


@pytest.mark.parametrize("path", ["/printer", "/printers/x", "/api/printer", "/x/printer/y",
                                  "/Printer/daemon/sync", "/api/printer/deliveries"])
def test_no_other_path_reaches_daemon_app(client, relay, path):
    answer = client.get(path)
    assert answer.status_code in (401, 404)
    assert relay.daemon_requests == []


def test_without_a_relay_a_path_under_printer_is_not_offered(tmp_path, clock):
    from front_helpers import front

    answer = front(tmp_path, clock).test_client().post("/printer/daemon/sync")
    assert answer.status_code == 404 and answer.get_json()["code"] == "front.no_such_request"


def test_an_exception_escaping_daemon_app_is_a_500_error_report_with_its_trace_in_the_log(
        client, relay, log):
    relay.daemon_answer = RuntimeError("escaped the relay")
    answer = client.post("/printer/daemon/sync")
    assert answer.status_code == 500
    report = answer.get_json()
    assert report["code"] == "front.unexpected" and report["retryable"] is True
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"
    [line] = log.events("error")
    assert (line["code"], line["status"], line["method"], line["path"]) == \
        ("front.unexpected", 500, "POST", "/printer/daemon/sync")
    assert "RuntimeError: escaped the relay" in line["trace"]
    assert line["incident"] in report["detail"]


def test_an_exception_after_the_relay_began_its_answer_is_raised_to_the_web_server(
        client, relay):
    def app(environ, start_response):
        start_response("200 OK", [("Content-Type", "application/json")])
        raise RuntimeError("after the answer began")

    relay.daemon_app = app
    with pytest.raises(RuntimeError):
        client.get("/printer/daemon/sync")


# Through the web server itself, as the daemon reaches it.

@pytest.fixture
def served(app):
    server = waitress.create_server(app, host="127.0.0.1", port=0, threads=2, ident="")
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        yield int(server.effective_port)
    finally:
        stop_server(server)
        thread.join(10)


def send(port, head, body=b""):
    with socket.create_connection(("127.0.0.1", port), timeout=10) as connection:
        connection.sendall(head.encode("latin-1") + body)
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    head, _, rest = answer.partition(b"\r\n\r\n")
    return int(head.split()[1]), rest


def test_over_http_the_relay_sees_the_sockets_address_and_plain_http(served, relay):
    status, _ = send(served, "GET /printer/daemon/sync HTTP/1.1\r\nHost: h\r\n"
                             "X-Forwarded-For: 203.0.113.9\r\nX-Forwarded-Proto: https\r\n"
                             "Connection: close\r\n\r\n")
    assert status == 200
    [seen] = relay.daemon_requests
    # A client's own claim of its address or scheme is never believed: the web server drops
    # the proxy headers of a client it does not trust before any application sees them.
    assert (seen.remote_addr, seen.url_scheme) == ("127.0.0.1", "http")
    assert "X-Forwarded-For" not in seen.headers and "X-Forwarded-Proto" not in seen.headers


def test_over_http_the_relay_may_replace_its_answer_before_it_is_sent(served, relay):
    # WSGI lets an application that began its answer replace it, with the failure, before
    # any byte is sent; the relay's own `500` is made so, and passes through as it is.
    def app(environ, start_response):
        start_response("200 OK", [("Content-Type", "application/json")])
        try:
            raise RuntimeError("a fault inside the relay")
        except RuntimeError:
            import sys
            start_response("500 Internal Server Error",
                           [("Content-Type", "application/json")], sys.exc_info())
        return [b'{"error": "internal"}']

    relay.daemon_app = app
    status, body = send(served, "GET /printer/daemon/sync HTTP/1.1\r\nHost: h\r\n"
                                "Connection: close\r\n\r\n")
    assert (status, body) == (500, b'{"error": "internal"}')


def test_over_http_a_body_larger_than_the_relays_limit_reaches_it_whole(served, relay):
    body = bytes(range(256)) * 300  # 76,800 bytes: the relay refuses over 65,536 itself
    status, _ = send(served, f"POST /printer/daemon/telemetry?a=1 HTTP/1.1\r\nHost: h\r\n"
                             f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n", body)
    assert status == 200
    assert relay.daemon_requests[0].body == body
    assert relay.daemon_requests[0].query == "a=1"


@pytest.mark.parametrize("target", ["//printer/daemon/sync", "/printer%2Fdaemon/sync",
                                    "/printer%2fdaemon"])
def test_over_http_a_target_not_beginning_printer_as_sent_does_not_reach_the_relay(
        served, relay, target):
    status, body = send(served, f"GET {target} HTTP/1.1\r\nHost: h\r\nConnection: close\r\n\r\n")
    assert status == 404 and json.loads(body)["code"] == "front.no_such_request"
    assert relay.daemon_requests == []


def test_over_http_an_absolute_target_under_printer_reaches_the_relay(served, relay):
    status, _ = send(served, "GET http://h/printer/daemon/sync?b=2 HTTP/1.1\r\nHost: h\r\n"
                             "Connection: close\r\n\r\n")
    assert status == 200 and relay.daemon_requests[0].path == "/printer/daemon/sync"
