"""The front server with printer delivery's real relay, `penguin_delivery_relay`, in place of
the stand-in (README-details.md, "Phase 5: the printer", item 10; contracts/relay-caller.md,
"Tests on each side").

Everything here runs on the fake clock and the folder form of the state bucket, in the
front server's process, with the daemon played over HTTP by the test (`Daemon`): through the
application's test client, or over waitress on a port the system chooses for the tests that
need real request threads (a held sync, a stop). The stand-in relay's tests
(`test_relay_fake.py` and the rest) hold each of the front server's answers to every example
file; these hold that the real relay meets the same seam."""

import hashlib
import io
import json
import threading

import httpx
import pytest

import penguin_delivery_relay as real
import secret_watch
from front_fakes import BACKSTOP_S, FakeClock
from front_helpers import DEV_GROUP, KEY, Lines, environ, shut, sign_in
from penguin_delivery_relay.testing import store_tests
from penguin_front import sliced
from penguin_front.__main__ import parse_args
from penguin_front.app import create_app
from penguin_front.buckets import FolderBucket
from penguin_front.cookie import COOKIE_NAME, CookieKey, Identity
from penguin_front.records import write_record
from penguin_front.relay_store import RelayStore
from penguin_front.relaying import SlicedFiles
from penguin_front.server import serve, stop_server
from penguin_front.settings import Settings
from sliced_helpers import ENDED_AT, FILE, GROUP, JOB, SUMMARY, USER, Failing, done

AGENT = {"User-Agent": "penguincam-printer/1.1.0"}
#: The idle status a daemon syncs with, as the daemon's printer link reads one.
IDLE = {"state": "idle", "file": "", "percent": None, "remaining_min": None, "layer": 0,
        "layers": 0, "error": None,
        "printer": {"model": "H2S", "name": "Shop H2S", "serial": "01P00A"}}
CODE = "B6MQ-DN77"
DAEMON = "d3f8a61c09b27e45"
INSTANCE = "shop-pc-4182-1732816300"
DESCRIPTION = "3 instances of Bracket"


def running(file, percent, *, state="running"):
    return dict(IDLE, state=state, file=file, job_name=file, percent=percent,
                remaining_min=0 if percent == 100 else 30, layer=percent, layers=100,
                stage="printing", stage_label="Printing")


class Daemon:
    """A daemon, played by the test over HTTP through `http` (a test client of the front
    server's application, or an `httpx.Client` on the running server)."""

    def __init__(self, http, daemon=DAEMON, code=CODE):
        self.http = http
        self.daemon = daemon
        self.code = code
        self.token = None

    def _json(self, answer):
        return answer.get_json() if hasattr(answer, "get_json") else answer.json()

    def offer(self):
        answer = self.http.post("/printer/daemon/pair", json={
            "code": self.code, "daemon": self.daemon, "printer_name": "Shop H2S",
            "printer_model": "H2S"}, headers=AGENT)
        if answer.status_code == 200:
            self.token = self._json(answer)["token"]
        return answer

    def headers(self):
        return dict(AGENT, Authorization=f"Bearer {self.token}")

    def sync(self, snapshot=IDLE, progress=None, hold=False):
        body = dict(snapshot)
        if progress is not None:
            body["job_progress"] = progress
        if hold:
            body["hold"] = True
        return self.http.post("/printer/daemon/sync", json=body, headers=self.headers())

    def start(self, job):
        return self.http.post(f"/printer/daemon/jobs/{job}/start", json={"instance": INSTANCE},
                              headers=self.headers())

    def ack(self, job, ok=True):
        return self.http.post(f"/printer/daemon/jobs/{job}/ack", json={"ok": ok},
                              headers=self.headers())


def stored(bucket, job=JOB, *, data=FILE):
    """A stored sliced file of the development identity's group, with its SHA-256 and its
    description, as the following writes it."""
    bucket.put(sliced.file_name(USER, job), data)
    record = {"slice": job, "group": GROUP, "state": "stored", "file": SUMMARY["file"],
              "size_bytes": len(data), "summary": SUMMARY, "slice_ended_at": ENDED_AT,
              "stored_at": ENDED_AT, "report": done(job, 41),
              "sha256": hashlib.sha256(data).hexdigest(), "description": DESCRIPTION}
    write_record(bucket, sliced.record_name(USER, job), sliced.KIND, record)
    return record


# The command and the store.

def test_the_command_serves_with_printer_deliverys_real_relay(monkeypatch):
    from penguin_front import __main__ as command
    import penguin_front.server as server_module

    given = []
    monkeypatch.setattr(server_module, "serve", lambda *a, **k: given.append(k) or 0)
    assert command.main(["serve", "--port", "0"], environ={}, stdout=io.StringIO(),
                        stderr=io.StringIO()) == 0
    assert given[0]["relay_package"] is real


@pytest.mark.parametrize("name", sorted(store_tests))
def test_the_front_servers_store_passes_the_relays_own_store_tests(name, tmp_path, clock):
    store_tests[name](RelayStore(FolderBucket(tmp_path / "state", clock), real))


# The relay made, and the page's requests through it.

@pytest.fixture
def bucket(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log, state_bucket=bucket,
                     version="20261127T221405Z-ab12cd3", relay_package=real)
    relay = app.extensions["penguin_front"]["relay"]
    relay.start()
    yield app
    relay.stop()
    shut(app, standin)


@pytest.fixture
def relay(app):
    return app.extensions["penguin_front"]["relay"]


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


@pytest.fixture
def daemon(app):
    return Daemon(app.test_client())


def page(client, method, path, **kwargs):
    return client.open(path, method=method, headers={**DEV_GROUP, **kwargs.pop("headers", {})},
                       **kwargs)


def test_the_relay_made_is_the_real_one_with_what_the_front_server_supplies(app, relay):
    ctx = app.extensions["penguin_front"]
    assert isinstance(relay, real.Relay)
    assert isinstance(relay.store, RelayStore) and isinstance(relay.sliced_files, SlicedFiles)
    assert relay.settings == real.RelaySettings(dev=True)
    assert relay.clock is ctx["clock"]


def paired(client, daemon):
    """The development identity's group paired with the daemon, its token collected and its
    first sync made."""
    assert daemon.offer().status_code == 404      # now on offer, no record yet
    answer = page(client, "POST", "/api/printer/pairing", json={"code": CODE.lower()})
    assert answer.status_code == 201, answer.get_json()
    assert answer.get_json()["printer"]["pairing"] == "awaiting_daemon"
    assert daemon.offer().status_code == 200
    assert daemon.sync().status_code == 200


def test_a_walk_from_pairing_to_a_finished_print_through_the_front_server(
        client, daemon, bucket, relay, log, clock):
    answer = page(client, "GET", "/api/printer")
    assert (answer.status_code, answer.get_json()["printer"]["state"]) == (200, "no_printer")
    paired(client, daemon)
    assert page(client, "GET", "/api/printer").get_json()["printer"]["state"] == "free"
    stored(bucket)
    sent = page(client, "POST", "/api/printer/deliveries", json={"slice": JOB})
    assert sent.status_code == 202, sent.get_json()
    delivery = sent.get_json()["delivery"]
    assert delivery["slice"] == JOB
    record = json.loads(bucket.get(f"printer/deliveries/{GROUP}/{delivery['id']}.json")[0])
    assert (record["description"], record["size_bytes"]) == (DESCRIPTION, len(FILE))
    job = daemon.sync().get_json()["job"]
    assert job["id"] == delivery["id"] and job["sha256"] == hashlib.sha256(FILE).hexdigest()
    fetched = daemon.http.get(job["download_path"])
    assert fetched.status_code == 200 and fetched.data == FILE
    assert daemon.start(job["id"]).get_json()["start"] is True
    assert daemon.ack(job["id"]).status_code == 200
    file = f"Bracket-{job['id']}.gcode.3mf"
    assert daemon.sync(running(file, 40)).status_code == 200
    progress = page(client, "GET", f"/api/printer/deliveries/{job['id']}").get_json()["progress"]
    assert (progress["state"], progress["stage"]) == ("running", "printing")
    assert daemon.sync(running(file, 100, state="finished")).status_code == 200
    progress = page(client, "GET", f"/api/printer/deliveries/{job['id']}").get_json()["progress"]
    assert progress["state"] == "done"
    assert progress["sliced_file_kept"]["slice"] == JOB
    mine = page(client, "GET", "/api/printer/mine").get_json()
    assert mine["live"] is None and mine["last_print"]["id"] == job["id"]
    relay_lines = [line for line in log.lines if line.get("component") == "relay"]
    assert "delivery_ended" in [line["event"] for line in relay_lines]
    assert [line["event"] for line in log.events("sliced_file_served")] == ["sliced_file_served"]


def test_an_unknown_delivery_job_of_the_real_relay_is_the_front_servers_404(client):
    answer = page(client, "GET", "/api/printer/deliveries/j00000000")
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.delivery_unknown"


def test_a_state_bucket_that_fails_under_the_real_relay_is_the_front_servers_503(
        client, bucket):
    bucket.refuse_reads = True
    answer = page(client, "GET", "/api/printer")
    assert answer.status_code == 503
    assert answer.get_json()["code"] == "front.state_bucket_unreachable"


def test_the_watch_knows_every_code_token_and_download_address_of_the_real_relay(
        client, daemon, bucket, _no_secret_written):
    paired(client, daemon)
    stored(bucket)
    assert page(client, "POST", "/api/printer/deliveries", json={"slice": JOB}).status_code == 202
    job = daemon.sync().get_json()["job"]
    watched = _no_secret_written.secrets
    download = job["download_path"].rsplit("/", 1)[1]
    assert {daemon.token, CODE.replace("-", ""), download} <= watched


# The running server: a held sync at a stop.

def run_with_real_relay(tmp_path, clock, use, **extra):
    """Serve on a port the system chooses with the real relay, call `use(port, app)`, stop;
    gives the lines on standard output and the exit status."""
    import penguin_front.server as server_module

    built, stdout, listening, servers, result = [], io.StringIO(), threading.Event(), [], []
    real_build = server_module.build

    def keep(*args, **kwargs):
        made = real_build(*args, **kwargs)
        built.append(made[0])
        return made

    server_module.build = keep
    try:
        thread = threading.Thread(target=lambda: result.append(serve(
            parse_args(["serve", "--port", "0"]),
            environ=environ(tmp_path, **{"PENGUIN_FRONT_THREADS": "8", **extra}),
            stdout=stdout,
            stderr=io.StringIO(), clock=clock,
            on_listening=lambda s: (servers.append(s), listening.set()),
            relay_package=real)))
        thread.start()
        assert listening.wait(BACKSTOP_S)
        try:
            use(int(servers[0].effective_port), built[0], servers[0])
        finally:
            stop_server(servers[0])
            thread.join(BACKSTOP_S)
    finally:
        server_module.build = real_build
    return [json.loads(line) for line in stdout.getvalue().splitlines()], result


def collected_token(relay, daemon, group, user, code=CODE):
    """A daemon of `group` paired and holding its token, through the relay's own calls."""
    offer = {"code": code, "daemon": daemon, "printer_name": "Shop H2S",
             "printer_model": "H2S"}
    relay.offer(offer, AGENT["User-Agent"])
    asker = real.Asker(user_key=user, user_name=f"User {user}", group=group)
    assert relay.pair(asker, offer["code"]).status == 201
    token, _daemon, _group = relay.offer(offer, AGENT["User-Agent"])
    assert token
    secret_watch.current.secret(token)
    return token


def held(relay):
    """An event set each time the relay begins a held wait."""
    began = threading.Event()
    real_begin = relay.hold_begin

    def hold_begin(daemon):
        event = real_begin(daemon)
        began.set()
        return event

    relay.hold_begin = hold_begin
    return began


def test_a_held_sync_is_answered_at_a_stop_before_the_front_server_ends(tmp_path, clock):
    answers, threads = [], []

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        token = collected_token(relay, DAEMON, "dev-group", USER)
        began = held(relay)

        def sync():
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=BACKSTOP_S) as http:
                answer = http.post("/printer/daemon/sync", json=dict(IDLE, hold=True),
                                   headers=dict(AGENT, Authorization=f"Bearer {token}"))
                answers.append((answer.status_code, answer.json()))

        threads.append(threading.Thread(target=sync, daemon=True))
        threads[0].start()
        assert began.wait(BACKSTOP_S)
        assert answers == []

    lines, result = run_with_real_relay(tmp_path, clock, use)
    threads[0].join(BACKSTOP_S)
    assert result == [0]
    assert answers == [(200, {"job": None, "holds": True, "stopping": True})]
    events = [line["event"] for line in lines]
    assert events.index("relay_stopped") < events.index("stop")
    assert "stop_daemon_answers_cut" not in events


class _Jumping(FakeClock):
    """The fake clock, moving ten seconds at each reading once `jump` is set: the stop's
    bound on the daemons' answers then passes at its first look."""

    jump = False
    readings = 0
    #: Called at the second reading after the jump, the stop's look that finds its bound
    #: passed: a test lets its held request go then, so the stop need not wait for it.
    on_second = None

    def now(self):
        if self.jump:
            self.advance(10)
            self.readings += 1
            if self.readings == 2 and self.on_second is not None:
                self.on_second()
        return super().now()


def test_a_daemons_request_still_in_flight_at_the_stops_bound_is_cut_with_a_line(tmp_path):
    clock = _Jumping()
    entered, release, threads = threading.Event(), threading.Event(), []
    clock.on_second = release.set

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        real_app, real_stop = relay.daemon_app, relay.stop

        def daemon_app(environ, start_response):
            entered.set()
            release.wait(BACKSTOP_S)
            return real_app(environ, start_response)

        def stop():
            real_stop()
            clock.jump = True

        relay.daemon_app, relay.stop = daemon_app, stop

        def fetch():
            try:
                httpx.get(f"http://127.0.0.1:{port}/printer/daemon/ping", timeout=BACKSTOP_S)
            except httpx.HTTPError:
                pass            # cut by the stop, as the test means
        threads.append(threading.Thread(target=fetch, daemon=True))
        threads[0].start()
        assert entered.wait(BACKSTOP_S)

    try:
        lines, result = run_with_real_relay(tmp_path, clock, use)
    finally:
        release.set()
        threads[0].join(BACKSTOP_S)
    assert result == [0]
    [cut] = [line for line in lines if line["event"] == "stop_daemon_answers_cut"]
    assert (cut["bound_s"], cut["in_flight"]) == (5, 1)
    events = [line["event"] for line in lines]
    assert events.index("relay_stopped") < events.index("stop_daemon_answers_cut") \
        < events.index("stop")


# Fifty held syncs beside forty progress streams.

#: The target of the front server's guide ("Capacity" in printer delivery's guide): fifty
#: idle daemons' held syncs, beside the forty pages following a slice job of
#: test_users_at_once.py (ten users of four streams, so ten followings), with short
#: requests still answered by the threads left over.
HELD, SPARE = 50, 7


def test_fifty_held_syncs_beside_forty_progress_streams_leave_short_requests_answered(
        tmp_path, clock, standin):
    from test_users_at_once import PER_USER, SHORT, STREAMS, USERS, cookie, open_stream
    from sliced_helpers import running as slicing

    users = [f"user-{n}" for n in range(USERS)]
    for user in users:
        standin.add_job(f"j{user[-1]}", user, "p", "s", slicing(f"j{user[-1]}", 5),
                        file=b"sliced")
    held_answers, held_threads, opened, short_answers = [], [], [], []

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        began, count = threading.Condition(), [0]
        real_begin = relay.hold_begin

        def hold_begin(daemon):
            event = real_begin(daemon)
            with began:
                count[0] += 1
                began.notify_all()
            return event

        relay.hold_begin = hold_begin
        for n in range(HELD):
            token = collected_token(relay, f"d{n:016x}", f"group-{n}", f"owner-{n}",
                                    code=f"{n:04d}ABCD")

            def sync(token=token):
                with httpx.Client(base_url=f"http://127.0.0.1:{port}",
                                  timeout=BACKSTOP_S) as http:
                    answer = http.post("/printer/daemon/sync", json=dict(IDLE, hold=True),
                                       headers=dict(AGENT, Authorization=f"Bearer {token}"))
                    held_answers.append((answer.status_code, answer.json()))
            held_threads.append(threading.Thread(target=sync, daemon=True))
            held_threads[-1].start()
        with began:
            assert began.wait_for(lambda: count[0] == HELD, BACKSTOP_S)
        ctx = app.extensions["penguin_front"]
        try:
            for user in users:
                for _ in range(PER_USER):
                    opened.append(open_stream(port, clock, user, f"j{user[-1]}"))
            assert ctx["streams"].count() == STREAMS
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=BACKSTOP_S,
                              cookies={COOKIE_NAME: cookie(clock, users[0])}) as short:
                for n in range(SHORT):
                    path = "/api/me" if n % 2 else "/api/printer"
                    short_answers.append(short.get(path, headers=DEV_GROUP).status_code)
            assert held_answers == []     # every sync still held
        finally:
            for page_client, answer in opened:
                answer.close()
                page_client.close()

    lines, result = run_with_real_relay(
        tmp_path, clock, use, PENGUIN_FRONT_THREADS=str(HELD + STREAMS + USERS + SPARE),
        PENGUIN_COOKIE_KEY=KEY, PENGUIN_SLICE_URL=standin.url)
    for thread in held_threads:
        thread.join(BACKSTOP_S)
    assert result == [0]
    assert short_answers == [200] * SHORT
    # At the stop, every held sync was answered at once, and the answers were sent.
    assert held_answers == [(200, {"job": None, "holds": True, "stopping": True})] * HELD
    assert "stop_daemon_answers_cut" not in [line["event"] for line in lines]
