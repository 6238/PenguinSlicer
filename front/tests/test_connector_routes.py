"""Routing the connector's requests to the relay (README-details.md, "Running the relay, from
phase 5" and "Phase 5: the printer", item 4; contracts/relay-caller.md, "The connector's
requests").

Every path beginning `/printer/` reaches the relay's `connector_app` with its method, path,
query, headers and body unchanged, with `REMOTE_ADDR` and `wsgi.url_scheme` set, and none of
the rules of a page's request; its answer comes back unchanged but for the version and
`Cache-Control: no-store`. No other path reaches it."""

import io
import json
import socket
import threading

import pytest

import relay_fake
from front_helpers import VERSION, Lines, environ, shut, sign_in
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
@pytest.mark.parametrize("path", ["/printer/connector/sync", "/printer/download/0f3a9b",
                                  "/printer/connector/telemetry", "/printer/",
                                  "/printer/a//b", "/printer/anything/the/relay/may/add"])
def test_every_path_under_printer_reaches_connector_app_unchanged_without_a_sign_in(
        client, relay, method, path):
    body = b'{"connector": "d0123456789abcdef", "\xc3\xa9": 1}'
    answer = client.open(path, method=method, query_string="since=41&x=%2F", data=body,
                         headers={"Authorization": "Bearer a-token-of-the-connectors",
                                  "User-Agent": "penguin-delivery-connector/1.1.0",
                                  "Content-Type": "application/json"})
    assert answer.status_code == 200 and answer.get_json() == {"stand_in": "connector_app"}
    [seen] = relay.connector_requests
    assert (seen.method, seen.path, seen.query, seen.body) == (method, path,
                                                               "since=41&x=%2F", body)
    assert seen.headers["Authorization"] == "Bearer a-token-of-the-connectors"
    assert seen.headers["User-Agent"] == "penguin-delivery-connector/1.1.0"
    assert seen.headers["Content-Type"] == "application/json"
    assert seen.remote_addr == "127.0.0.1" and seen.url_scheme == "http"


def test_a_head_request_reaches_connector_app_as_a_head(client, relay):
    client.head("/printer/connector/sync")
    assert relay.connector_requests[0].method == "HEAD"


def test_the_answer_is_the_relays_unchanged_but_for_the_two_headers_every_answer_has(
        client, relay):
    relay.connector_answer = ("401 Unauthorized",
                           [("Content-Type", "application/json"), ("X-Relay-Own", "kept"),
                            ("Cache-Control", "max-age=600"),
                            ("X-PenguinSlicer-Version", "the relay's own")],
                           b'{"error": "repair"}')
    answer = client.post("/printer/connector/sync")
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
    answer = client.post("/printer/connector/sync", headers={"Origin": "https://elsewhere.example",
                                                           "X-PenguinSlicer-Group": "nobody"})
    assert answer.status_code == 200
    assert "Set-Cookie" not in answer.headers
    assert relay.connector_requests[0].headers["Origin"] == "https://elsewhere.example"
    assert "Cookie" in relay.connector_requests[0].headers
    assert log.lines[before:] == []


@pytest.mark.parametrize("path", ["/printer", "/printers/x", "/api/printer", "/x/printer/y",
                                  "/Printer/connector/sync", "/api/printer/deliveries"])
def test_no_other_path_reaches_connector_app(client, relay, path):
    answer = client.get(path)
    assert answer.status_code in (401, 404)
    assert relay.connector_requests == []


def test_without_a_relay_a_path_under_printer_is_not_offered(tmp_path, clock):
    from front_helpers import front

    answer = front(tmp_path, clock).test_client().post("/printer/connector/sync")
    assert answer.status_code == 404 and answer.get_json()["code"] == "front.no_such_request"


def test_an_exception_escaping_connector_app_is_a_500_error_report_with_its_trace_in_the_log(
        client, relay, log):
    relay.connector_answer = RuntimeError("escaped the relay")
    answer = client.post("/printer/connector/sync")
    assert answer.status_code == 500
    report = answer.get_json()
    assert report["code"] == "front.unexpected" and report["retryable"] is True
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"
    [line] = log.events("error")
    assert (line["code"], line["status"], line["method"], line["path"]) == \
        ("front.unexpected", 500, "POST", "/printer/connector/sync")
    assert "RuntimeError: escaped the relay" in line["trace"]
    assert line["incident"] in report["detail"]


def test_an_exception_after_the_relay_began_its_answer_is_raised_to_the_web_server(
        client, relay):
    def app(environ, start_response):
        start_response("200 OK", [("Content-Type", "application/json")])
        raise RuntimeError("after the answer began")

    relay.connector_app = app
    with pytest.raises(RuntimeError):
        client.get("/printer/connector/sync")


def test_a_relays_header_of_the_front_servers_names_in_any_case_is_replaced(client, relay):
    relay.connector_answer = ("200 OK", [("cache-control", "max-age=600"),
                                      ("x-penguinslicer-version", "the relay's own")], b"{}")
    answer = client.post("/printer/connector/sync")
    assert answer.headers.getlist("Cache-Control") == ["no-store"]
    assert answer.headers.getlist("X-PenguinSlicer-Version") == [VERSION]


def test_the_abilities_header_passes_through_unchanged_in_both_directions(client, relay):
    # Whatever either half lists, names the other does not know included, passes as sent: each
    # half reads the other's list itself (contracts/connector-relay.md, "Every request").
    relay.connector_answer = ("200 OK", [("Content-Type", "application/json"),
                                         ("X-PenguinSlicer-Abilities", "printer_messages,zz")],
                              b"{}")
    answer = client.post("/printer/connector/sync",
                         headers={"X-PenguinSlicer-Abilities": "fault_codes,printer_messages,zz"})
    [seen] = relay.connector_requests
    # The stand-in names each header as WSGI's environment spells it, case aside.
    heard = {name.lower(): value for name, value in seen.headers.items()}
    assert heard["x-penguinslicer-abilities"] == "fault_codes,printer_messages,zz"
    assert answer.headers.getlist("X-PenguinSlicer-Abilities") == ["printer_messages,zz"]


def test_the_abilities_header_reaches_the_relay_and_the_connector_through_the_front_server(
        tmp_path, clock, standin):
    # Printer delivery's real relay behind the front server: the connector's list reaches the
    # relay, which then holds the connector able, and the relay's list reaches the connector on
    # every answer, a refusal included.
    import penguin_delivery_relay as real
    from test_real_relay import CONNECTOR, Connector, paired

    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=Lines(), version=VERSION, relay_package=real)
    relay = app.extensions["penguin_front"]["relay"]
    relay.start()
    try:
        page = app.test_client()
        sign_in(page)
        connector = Connector(app.test_client())
        listed = real.abilities.write(real.abilities.RELAYS)
        connector.headers = lambda: {"User-Agent": "penguinslicer-connector/1.1.0",
                                     "Authorization": f"Bearer {connector.token}",
                                     real.abilities.HEADER: listed}
        paired(page, connector)
        answer = connector.sync()
        assert answer.status_code == 200
        assert answer.headers.getlist(real.abilities.HEADER) == [listed]
        assert relay.connector_can(CONNECTOR, "printer_messages")
        refused = connector.http.post("/printer/connector/sync", json={},
                                      headers={"Authorization": "Bearer not-a-token"})
        assert refused.status_code == 401
        assert refused.headers.getlist(real.abilities.HEADER) == [listed]
        # The same connector, now listing none, is held to none.
        connector.headers = lambda: {"User-Agent": "penguinslicer-connector/1.1.0",
                                     "Authorization": f"Bearer {connector.token}"}
        assert connector.sync().status_code == 200
        assert not relay.connector_can(CONNECTOR, "printer_messages")
    finally:
        relay.stop()
        shut(app, standin)


def test_a_request_that_reached_the_front_server_over_https_reaches_the_relay_as_https(
        app, relay):
    app.test_client().get("/printer/connector/sync", base_url="https://localhost")
    assert relay.connector_requests[0].url_scheme == "https"


# Through the front server as it runs (`server.serve`), as the connector reaches it.

@pytest.fixture
def running(tmp_path, clock, monkeypatch):
    """Serve with the stand-in relay on a port the system chooses; gives (port, relay, the
    lines written), and stops the server (and its threads) after the test."""
    import penguin_front.server as server_module
    from penguin_front.__main__ import parse_args

    built, listening, servers, result = [], threading.Event(), [], []
    real_build = server_module.build

    def keep(*args, **kwargs):
        app, log = real_build(*args, **kwargs)
        built.append(app)
        return app, log

    monkeypatch.setattr(server_module, "build", keep)

    def ready(server):
        servers.append(server)
        listening.set()

    stdout = io.StringIO()
    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", "0"]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2", PENGUIN_VERSION=VERSION),
        stdout=stdout, stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_fake)))
    thread.start()
    assert listening.wait(10)
    try:
        yield (int(servers[0].effective_port), built[0].extensions["penguin_front"]["relay"],
               lambda: [json.loads(line) for line in stdout.getvalue().splitlines()])
    finally:
        stop_server(servers[0])
        thread.join(10)
    assert result == [0]


@pytest.fixture
def served(running):
    return running[0]


@pytest.fixture
def served_relay(running):
    return running[1]


def send(port, head, body=b""):
    with socket.create_connection(("127.0.0.1", port), timeout=10) as connection:
        connection.sendall(head.encode("latin-1") + body)
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    head, _, rest = answer.partition(b"\r\n\r\n")
    return int(head.split()[1]), rest


def head_only(port, method, path, length):
    """Send a request's head stating `length` bytes of body and none of the body; give the
    answer's status, headers (lower-cased) and JSON body, once the server has closed."""
    with socket.create_connection(("127.0.0.1", port), timeout=10) as connection:
        connection.sendall(f"{method} {path} HTTP/1.1\r\nHost: h\r\n"
                           f"Content-Length: {length}\r\n\r\n".encode("latin-1"))
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    head, _, body = answer.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    headers = dict(line.split(": ", 1) for line in lines[1:])
    return int(lines[0].split()[1]), {k.lower(): v for k, v in headers.items()}, json.loads(body)


def test_over_http_the_relay_sees_the_sockets_address_and_plain_http(served, served_relay):
    status, _ = send(served, "GET /printer/connector/sync HTTP/1.1\r\nHost: h\r\n"
                             "X-Forwarded-For: 203.0.113.9\r\nX-Forwarded-Proto: https\r\n"
                             "Connection: close\r\n\r\n")
    assert status == 200
    [seen] = served_relay.connector_requests
    # A client's own claim of its address or scheme is never believed: the web server drops
    # the proxy headers of a client it does not trust before any application sees them.
    assert (seen.remote_addr, seen.url_scheme) == ("127.0.0.1", "http")
    assert "X-Forwarded-For" not in seen.headers and "X-Forwarded-Proto" not in seen.headers


def test_over_http_the_relay_may_replace_its_answer_before_it_is_sent(served, served_relay):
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

    served_relay.connector_app = app
    status, body = send(served, "GET /printer/connector/sync HTTP/1.1\r\nHost: h\r\n"
                                "Connection: close\r\n\r\n")
    # Sent chunked, as every answer without a length of its own is through `serve`.
    assert (status, body) == (500, b'15\r\n{"error": "internal"}\r\n0\r\n\r\n')


def test_over_http_a_body_larger_than_the_relays_limit_reaches_it_whole(served, served_relay):
    body = bytes(range(256)) * 300  # 76,800 bytes: the relay refuses over 65,536 itself
    status, _ = send(served, f"POST /printer/connector/telemetry?a=1 HTTP/1.1\r\nHost: h\r\n"
                             f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n", body)
    assert status == 200
    assert served_relay.connector_requests[0].body == body
    assert served_relay.connector_requests[0].query == "a=1"


def test_over_http_a_body_just_under_the_web_servers_bound_reaches_the_relay_whole(
        served, served_relay):
    from penguin_front.server import MAX_BODY_BYTES

    body = b"x" * (MAX_BODY_BYTES - 1)
    status, _ = send(served, f"POST /printer/connector/telemetry HTTP/1.1\r\nHost: h\r\n"
                             f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n", body)
    assert status == 200 and len(served_relay.connector_requests[0].body) == len(body)


@pytest.mark.parametrize("length", [7_864_321, 7_864_330, 1_000_000_000])
def test_over_http_a_body_over_the_web_servers_bound_is_refused_before_the_relay(
        running, length):
    # The one limit of the front server's own a connector's request meets: the web server's
    # bound on any request's body, past which waitress would spool to disk for anyone.
    port, relay, lines = running
    status, headers, report = head_only(port, "POST", "/printer/connector/telemetry", length)
    assert (status, report["code"]) == (400, "front.bad_request")
    assert "relay" in report["detail"] and f"{length:,}" in report["detail"]
    assert headers["x-penguinslicer-version"] == VERSION
    assert relay.connector_requests == []
    [error] = [line for line in lines() if line["event"] == "error"]
    assert (error["code"], error["path"]) == ("front.bad_request", "/printer/connector/telemetry")


@pytest.mark.parametrize("target", ["/printer/download/j7d03a9e5/Zq3x9secretpart",
                                    "/printer/%64ownload/j7d03a9e5/Zq3x9secretpart"])
def test_over_http_the_large_bodys_error_line_never_holds_a_download_address_secret(
        running, target):
    # The web server's refusal of a body over its bound writes its own `error` line, outside
    # the relay's routing: it too names the download's route alone (contracts/relay-caller.md).
    from penguin_front.server import MAX_BODY_BYTES

    port, relay, lines = running
    status, _, _ = head_only(port, "POST", target, MAX_BODY_BYTES + 1)
    assert status in (400, 413)
    [error] = [line for line in lines() if line["event"] == "error"]
    assert error["path"] == "/printer/download/…", error
    assert "Zq3x9secretpart" not in json.dumps(lines())


@pytest.mark.parametrize("target", ["//printer/connector/sync", "/printer%2Fconnector/sync",
                                    "/printer%2fconnector"])
def test_over_http_a_target_not_beginning_printer_as_sent_does_not_reach_the_relay(
        served, served_relay, target):
    status, body = send(served, f"GET {target} HTTP/1.1\r\nHost: h\r\nConnection: close\r\n\r\n")
    assert status == 404 and json.loads(body)["code"] == "front.no_such_request"
    assert served_relay.connector_requests == []


def test_over_http_an_absolute_target_under_printer_reaches_the_relay(served, served_relay):
    status, _ = send(served, "GET http://h/printer/connector/sync?b=2 HTTP/1.1\r\nHost: h\r\n"
                             "Connection: close\r\n\r\n")
    assert status == 200 and served_relay.connector_requests[0].path == "/printer/connector/sync"


def test_the_backstops_line_never_holds_a_download_address_secret(client, relay, log):
    # The download's last part is a secret of the log (contracts/relay-caller.md): the line
    # names the route and leaves out the delivery job's id and the secret.
    relay.connector_answer = RuntimeError("escaped the relay")
    client.get("/printer/download/j7d03a9e5/Zq3x9secretpart")
    [line] = log.events("error")
    assert line["path"] == "/printer/download/…"
    assert "Zq3x9secretpart" not in json.dumps(log.lines)


@pytest.mark.parametrize("target", ["/printer/%64ownload/j7d03a9e5/Zq3x9secretpart",
                                    "/printer/download%2Fj7d03a9e5/Zq3x9secretpart",
                                    "/printer//download/j7d03a9e5/Zq3x9secretpart"])
def test_the_backstops_line_hides_a_download_whose_target_is_encoded_or_doubled(
        client, relay, log, target):
    # The target as sent begins `/printer/`, so it reaches the relay, which reads the decoded
    # path: whatever spelling reaches the download's route, the line holds no secret.
    relay.connector_answer = RuntimeError("escaped the relay")
    client.get(target)
    [line] = log.events("error")
    assert line["path"] == "/printer/download/…", line
    assert "Zq3x9secretpart" not in json.dumps(log.lines)


def test_the_backstops_line_cuts_a_long_path_to_200_characters(client, relay, log):
    relay.connector_answer = RuntimeError("escaped the relay")
    client.post("/printer/" + "a" * 500)
    [line] = log.events("error")
    assert line["path"] == ("/printer/" + "a" * 500)[:200]
