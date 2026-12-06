"""Running hosted (README-details.md, "Running hosted"): the buckets in the form the settings
give, the health route, the client's address behind Railway's edge and the public scheme."""

import io
import json
import socket
import threading
from contextlib import contextmanager

import pytest

import relay_fake
from front_helpers import VERSION, Lines, environ, front
from penguin_front import hosting
from penguin_front.buckets import FolderBucket
from penguin_front.connector_routes import client_of
from penguin_front.r2 import R2Bucket
from penguin_front.settings import DEFAULT_LOG_DIR, DEFAULT_STATE_DIR, Settings, SettingError

R2_SETTINGS = {"PENGUIN_R2_ENDPOINT": "https://account.r2.example",
               "PENGUIN_R2_ACCESS_KEY_ID": "made-up-key-id",
               "PENGUIN_R2_SECRET_ACCESS_KEY": "made-up-secret-7d2f",
               "PENGUIN_STATE_BUCKET": "penguin-state", "PENGUIN_LOG_BUCKET": "penguin-log"}
HOSTED = {"PENGUIN_BASE_URL": "https://penguinslicer.example"}


def hosted_environ(tmp_path, **extra):
    """A hosted front server's settings at R2: no folder for either bucket."""
    return environ(tmp_path, **{"PENGUIN_STATE_DIR": None, "PENGUIN_LOG_DIR": None,
                                **HOSTED, **R2_SETTINGS, **extra})


# The buckets in the form the settings give.

def test_on_one_machine_with_no_r2_setting_the_buckets_are_the_folders_of_the_table():
    settings = Settings.from_environ({"PENGUIN_DEV_IDENTITY": "1"})
    assert (settings.state_dir, settings.log_dir, settings.r2) == (DEFAULT_STATE_DIR,
                                                                   DEFAULT_LOG_DIR, None)


def test_hosted_with_the_folders_unset_both_buckets_are_at_r2(tmp_path, clock):
    settings = Settings.from_environ(hosted_environ(tmp_path))
    assert settings.state_dir is None and settings.log_dir is None
    assert (settings.r2.endpoint, settings.r2.state_bucket, settings.r2.log_bucket) == (
        "https://account.r2.example", "penguin-state", "penguin-log")
    state, log = hosting.state_bucket(settings, clock), hosting.log_bucket(settings, clock)
    assert isinstance(state, R2Bucket) and isinstance(log, R2Bucket)
    assert (state.bucket, log.bucket) == ("penguin-state", "penguin-log")
    assert "made-up-secret-7d2f" not in repr(settings) and "made-up-key-id" not in repr(settings)
    assert "made-up-secret-7d2f" not in repr(state)


def test_the_running_front_server_is_built_on_r2_and_keeps_no_log_folder(tmp_path, clock):
    from penguin_front.server import build

    app, log = build(Settings.from_environ(hosted_environ(tmp_path, PENGUIN_COOKIE_KEY="6b" * 32)),
                     clock=clock, stdout=io.StringIO())
    ctx = app.extensions["penguin_front"]
    assert isinstance(ctx["state_bucket"], R2Bucket) and isinstance(log.bucket, R2Bucket)
    # Hosted, the log bucket's own rule removes old files; the sweep keeps only a folder.
    assert ctx["sweeper"]._log_to_trim is None


def test_hosted_with_both_folders_given_no_r2_setting_is_needed(tmp_path):
    settings = Settings.from_environ(environ(tmp_path, **HOSTED))
    assert settings.r2 is None and settings.state_dir == tmp_path / "state"


def test_on_one_machine_an_r2_setting_given_puts_the_unset_buckets_at_r2(tmp_path):
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_STATE_DIR=None, **R2_SETTINGS))
    assert settings.state_dir is None and settings.log_dir == tmp_path / "log"
    assert settings.r2.state_bucket == "penguin-state" and settings.r2.log_bucket is None


@pytest.mark.parametrize("missing", sorted(R2_SETTINGS))
def test_a_bucket_at_r2_missing_a_setting_stops_the_start_naming_it(tmp_path, missing):
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(hosted_environ(tmp_path, **{missing: None}))
    assert refused.value.setting == missing
    assert str(refused.value).startswith(f"{missing}: is needed for the state bucket and the "
                                         "log bucket at R2")
    assert "made-up-secret-7d2f" not in str(refused.value)


def test_the_bucket_a_folder_stands_for_needs_no_name(tmp_path):
    settings = Settings.from_environ(hosted_environ(
        tmp_path, PENGUIN_STATE_DIR=str(tmp_path / "state"), PENGUIN_STATE_BUCKET=None))
    assert settings.r2.state_bucket is None and settings.r2.log_bucket == "penguin-log"
    with pytest.raises(SettingError, match="PENGUIN_LOG_BUCKET: is needed for the log bucket "
                                           "at R2: the front server is hosted"):
        Settings.from_environ(hosted_environ(
            tmp_path, PENGUIN_STATE_DIR=str(tmp_path / "state"), PENGUIN_LOG_BUCKET=None))


@pytest.mark.parametrize("name, value, said", [
    ("PENGUIN_R2_ENDPOINT", "ftp://account.r2.example", "is not an address"),
    ("PENGUIN_R2_ENDPOINT", "https://account.r2.example/path", "is not an address"),
    ("PENGUIN_R2_ACCESS_KEY_ID", "a key id", "not printable without spaces"),
    ("PENGUIN_R2_SECRET_ACCESS_KEY", "a secret with spaces", "not printable without spaces"),
    ("PENGUIN_STATE_BUCKET", "Penguin_State", "is not a bucket's name"),
    ("PENGUIN_LOG_BUCKET", "-log", "is not a bucket's name"),
    ("PENGUIN_LOG_BUCKET", "penguin-state", "names the state bucket")])
def test_an_r2_setting_of_the_wrong_form_stops_the_start(tmp_path, name, value, said):
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(hosted_environ(tmp_path, **{name: value}))
    assert refused.value.setting == name and said in str(refused.value)
    assert "a secret with spaces" not in str(refused.value)


def test_the_r2_endpoint_on_one_machine_may_be_plain_http_for_a_fake_of_r2(tmp_path):
    settings = Settings.from_environ(environ(
        tmp_path, PENGUIN_STATE_DIR=None, PENGUIN_LOG_DIR=None,
        **dict(R2_SETTINGS, PENGUIN_R2_ENDPOINT="http://127.0.0.1:9")))
    assert settings.r2.endpoint == "http://127.0.0.1:9" and not settings.hosted


# The health route.

def test_the_health_route_answers_the_version_with_no_sign_in_and_no_store(tmp_path, clock):
    client = front(tmp_path, clock).test_client()
    answer = client.get("/health")
    assert answer.status_code == 200 and answer.get_json() == {"version": VERSION}
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"
    assert answer.headers["Content-Type"] == "application/json"
    assert "Set-Cookie" not in answer.headers
    assert client.head("/health").status_code == 200


def test_the_health_route_is_refused_by_no_host_or_origin_check(tmp_path, clock):
    # Railway's health check asks with its own Host; hosted, every check is on.
    app = front(tmp_path, clock, PENGUIN_BASE_URL="https://penguinslicer.example",
                PENGUIN_DEV_IDENTITY=None, PENGUIN_RELAY_SECRET_KEY="5a" * 32)
    answer = app.test_client().get("/health", headers={
        "Host": "healthcheck.railway.app", "Origin": "https://elsewhere.example",
        "Sec-Fetch-Site": "cross-site", "User-Agent": "RailwayHealthCheck/1.0"})
    assert answer.status_code == 200 and answer.get_json() == {"version": VERSION}


def test_the_health_route_reads_no_bucket_and_asks_nothing_of_the_slice_service(tmp_path,
                                                                               clock):
    log = Lines()
    app = front(tmp_path, clock, log, PENGUIN_STATE_DIR=str(tmp_path / "missing" / "x"))
    blocker = tmp_path / "missing"
    blocker.write_bytes(b"")   # the state folder cannot exist: every read of it fails
    assert app.test_client().get("/health").status_code == 200
    assert log.lines == []


def test_the_health_route_collides_with_no_request_of_the_contract():
    from test_rules import contract_requests

    # The report of the joints is the health route's own neighbour (joints.py).
    paths = {path for _method, path in contract_requests()} - {hosting.HEALTH_PATH,
                                                                "/health/joints"}
    assert not any(hosting.HEALTH_PATH == path or path.startswith(hosting.HEALTH_PATH + "/")
                   for path in paths)
    assert not hosting.HEALTH_PATH.startswith(("/api/", "/assets/", "/printer/"))


@contextmanager
def serving(tmp_path, clock, monkeypatch, *, relay_package=None, host=None, **extra):
    """The running front server on a port the system chooses: (port, the application, the
    lines written so far). Stopped after the block."""
    import penguin_front.server as server_module
    from penguin_front.__main__ import parse_args

    built, listening, servers, result, stdout = [], threading.Event(), [], [], io.StringIO()
    real_build = server_module.build

    def keep(*args, **kwargs):
        built.append(real_build(*args, **kwargs))
        return built[-1]

    monkeypatch.setattr(server_module, "build", keep)

    def ready(server):
        servers.append(server)
        listening.set()

    thread = threading.Thread(target=lambda: result.append(server_module.serve(
        parse_args(["serve", "--port", "0", *(["--host", host] if host else [])]),
        environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2", PENGUIN_VERSION=VERSION, **extra),
        stdout=stdout, stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_package)))
    thread.start()
    assert listening.wait(10)
    try:
        yield (int(servers[0].effective_port), built[0][0],
               lambda: [json.loads(line) for line in stdout.getvalue().splitlines()])
    finally:
        server_module.stop_server(servers[0])
        thread.join(10)
    assert result == [0]


def http(port, head, address="127.0.0.1"):
    with socket.create_connection((address, port), timeout=10) as connection:
        connection.sendall(head.encode("latin-1"))
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    head, _, body = answer.partition(b"\r\n\r\n")
    return int(head.split()[1]), body


def test_the_health_route_answers_only_once_the_start_has_run_to_its_end(tmp_path, clock,
                                                                         monkeypatch):
    # A request sent while the start runs (here, while the relay starts) is answered only
    # after it: the web server reads no request before the start's end.
    import penguin_front.server as server_module

    real_begin, asked = server_module._begin, {}

    def begin(args, settings, app, log, ctx, server, on_listening, stderr):
        connection = socket.create_connection(("127.0.0.1", int(server.effective_port)),
                                              timeout=10)
        connection.sendall(b"GET /health HTTP/1.1\r\nHost: healthcheck.railway.app\r\n"
                           b"Connection: close\r\n\r\n")
        connection.setblocking(False)
        try:
            asked["before"] = connection.recv(1)
        except BlockingIOError:
            asked["before"] = None
        connection.setblocking(True)
        asked["connection"] = connection
        real_begin(args, settings, app, log, ctx, server, on_listening, stderr)

    monkeypatch.setattr(server_module, "_begin", begin)
    with serving(tmp_path, clock, monkeypatch, relay_package=relay_fake):
        connection = asked["connection"]
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
        connection.close()
    assert asked["before"] is None
    assert answer.startswith(b"HTTP/1.1 200 ")
    assert json.loads(answer.partition(b"\r\n\r\n")[2]) == {"version": VERSION}


@pytest.mark.parametrize("host", ["::", "[::]"])
def test_listening_on_every_address_takes_both_ipv4_and_ipv6(tmp_path, clock, monkeypatch,
                                                             host):
    # Railway's edge comes over IPv4, its health check over IPv6. Given a socket, waitress
    # still reads its default address, 0.0.0.0, which no network is asked about: the suite's
    # guard on name lookups lets that one through here.
    guarded = socket.getaddrinfo
    monkeypatch.setattr(socket, "getaddrinfo", lambda name, *rest, **kw: (
        guarded("127.0.0.1", *rest, **kw) if name == "0.0.0.0" else guarded(name, *rest, **kw)))
    with serving(tmp_path, clock, monkeypatch, host=host) as (port, _app, lines):
        request = "GET /health HTTP/1.1\r\nHost: healthcheck.railway.app\r\nConnection: close\r\n\r\n"
        assert http(port, request)[0] == 200
        assert http(port, request, "::1")[0] == 200
        assert lines()[0]["host"] == host


def test_an_address_of_both_families_already_taken_stops_the_start(monkeypatch):
    from penguin_front.server import listening_on

    with socket.socket(socket.AF_INET6) as taken:
        taken.bind(("::", 0))
        taken.listen()
        with pytest.raises(OSError):
            listening_on("::", taken.getsockname()[1])
    assert listening_on("127.0.0.1", 0) == {"host": "127.0.0.1", "port": 0}


# The client's address and the scheme.

def settings_of(tmp_path, **extra):
    return Settings.from_environ(environ(tmp_path, **extra))


@pytest.mark.parametrize("reported, seen", [
    ("198.51.100.7", "198.51.100.7"), (" 2001:db8::7 ", "2001:db8::7"),
    ("", "10.0.0.5"), ("not an address", "10.0.0.5"), ("198.51.100.7, 10.1.1.1", "10.0.0.5")])
def test_behind_railway_edge_the_address_is_the_edges_x_real_ip_when_it_is_an_address(
        tmp_path, reported, seen):
    settings = settings_of(tmp_path, PENGUIN_BEHIND_RAILWAY_EDGE="1")
    environ_ = {"REMOTE_ADDR": "10.0.0.5", "wsgi.url_scheme": "http"}
    if reported:
        environ_["HTTP_X_REAL_IP"] = reported
    assert client_of(environ_, settings)[0] == seen


def test_cloudflares_header_is_never_believed(tmp_path):
    # Railway's edge serves the public name without Cloudflare too, and passes a forged
    # CF-Connecting-IP unchanged (trial of Sat 2026-12-05, D).
    forged = {"REMOTE_ADDR": "10.0.0.5", "HTTP_CF_CONNECTING_IP": "203.0.113.7"}
    assert client_of(forged, settings_of(tmp_path))[0] == "10.0.0.5"
    assert client_of(forged, settings_of(tmp_path, PENGUIN_BEHIND_RAILWAY_EDGE="1"))[0] == \
        "10.0.0.5"
    assert client_of(dict(forged, HTTP_X_REAL_IP="198.51.100.7"), settings_of(
        tmp_path, PENGUIN_BEHIND_RAILWAY_EDGE="1"))[0] == "198.51.100.7"


def test_not_behind_railway_edge_x_real_ip_is_never_believed(tmp_path):
    settings = settings_of(tmp_path)
    assert client_of({"REMOTE_ADDR": "10.0.0.5", "HTTP_X_REAL_IP": "198.51.100.7"},
                     settings) == ("10.0.0.5", "http")


def test_behind_railway_edge_is_a_flag(tmp_path):
    assert settings_of(tmp_path, PENGUIN_BEHIND_RAILWAY_EDGE="1").behind_railway_edge is True
    assert settings_of(tmp_path).behind_railway_edge is False
    with pytest.raises(SettingError, match="PENGUIN_BEHIND_RAILWAY_EDGE"):
        settings_of(tmp_path, PENGUIN_BEHIND_RAILWAY_EDGE="yes")


def test_hosted_the_scheme_is_https_whatever_the_last_hop_was(tmp_path):
    settings = settings_of(tmp_path, PENGUIN_BASE_URL="https://penguinslicer.example")
    assert settings.hosted
    assert client_of({"REMOTE_ADDR": "10.0.0.5", "wsgi.url_scheme": "http"}, settings)[1] == \
        "https"
    assert client_of({"wsgi.url_scheme": "https"}, settings_of(tmp_path))[1] == "https"


def test_over_http_the_edges_x_real_ip_reaches_the_relay_and_hosted_the_scheme_is_https(
        tmp_path, clock, monkeypatch):
    # The web server drops the proxy headers of a client it does not trust (X-Forwarded-For
    # and the rest); X-Real-IP, which Railway's edge writes itself, is not among them.
    with serving(tmp_path, clock, monkeypatch, relay_package=relay_fake,
                 PENGUIN_BEHIND_RAILWAY_EDGE="1",
                 PENGUIN_BASE_URL="https://penguinslicer.example",
                 PENGUIN_RELAY_SECRET_KEY="5a" * 32) as (port, app, _lines):
        status, _ = http(port, "GET /printer/connector/sync HTTP/1.1\r\nHost: h\r\n"
                               "X-Real-IP: 198.51.100.7\r\nCF-Connecting-IP: 203.0.113.7\r\n"
                               "X-Forwarded-For: 203.0.113.9\r\nConnection: close\r\n\r\n")
        status_page, _ = http(port, "GET /nothing HTTP/1.1\r\nHost: h\r\n"
                                    "Connection: close\r\n\r\n")
        [seen] = app.extensions["penguin_front"]["relay"].connector_requests
    assert status == 200 and status_page == 404
    assert (seen.remote_addr, seen.url_scheme) == ("198.51.100.7", "https")


def test_hosted_the_web_server_gives_the_application_the_https_scheme(tmp_path, clock,
                                                                       monkeypatch):
    schemes = []

    def note():
        from flask import request
        schemes.append(request.scheme)

    with serving(tmp_path, clock, monkeypatch,
                 PENGUIN_BASE_URL="https://penguinslicer.example") as (port, app, _lines):
        app.before_request_funcs.setdefault(None, []).insert(0, note)
        assert http(port, "GET /health HTTP/1.1\r\nHost: h\r\nConnection: close\r\n\r\n")[0] \
            == 200
    with serving(tmp_path, clock, monkeypatch) as (port, app, _lines):
        app.before_request_funcs.setdefault(None, []).insert(0, note)
        http(port, "GET /health HTTP/1.1\r\nHost: h\r\nConnection: close\r\n\r\n")
    assert schemes == ["https", "http"]


def test_the_folder_form_is_still_what_the_watch_for_parts_sees(tmp_path, clock):
    # The watch on every test that no part's bytes are stored reads the folder form's roots;
    # a front server on folders still makes them so.
    app = front(tmp_path, clock)
    assert isinstance(app.extensions["penguin_front"]["state_bucket"], FolderBucket)
