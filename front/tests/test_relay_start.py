"""The relay's secret keys, and the relay made at start and stopped at a stop
(README-details.md, "Running the relay, from phase 5", "Secrets and settings", "Stopping" and
"Phase 5: the printer", item 3; contracts/relay-caller.md, "Making the relay" and "Start,
restart and stop")."""

import io
import json
import threading

import pytest

import relay_fake
import secret_watch
from front_fakes import BACKSTOP_S
from front_helpers import RELAY_KEY, Lines, environ, front
from penguin_front.app import create_app
from penguin_front.relay_store import RelayStore
from penguin_front.relaying import SlicedFiles, relay_log
from penguin_front.server import serve, stop_server
from penguin_front.__main__ import parse_args
from penguin_front.settings import Settings, SettingError

#: A previous relay key only the tests use; never a real one.
RELAY_KEY_PREVIOUS = "c3" * 32
COOKIE_KEY = "a-cookie-key-only-the-tests-use-7f3a"
OFF = {"PENGUIN_COOKIE_KEY": COOKIE_KEY}


# The two settings.

def test_the_relays_key_is_read_as_its_32_bytes():
    s = Settings.from_environ(dict(OFF, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY))
    assert s.relay_key == bytes.fromhex(RELAY_KEY) and len(s.relay_key) == 32
    assert s.relay_key_previous is None


def test_the_previous_key_is_read_beside_the_current_one():
    s = Settings.from_environ(dict(OFF, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                                   PENGUIN_RELAY_SECRET_KEY_PREVIOUS=RELAY_KEY_PREVIOUS))
    assert s.relay_key_previous == bytes.fromhex(RELAY_KEY_PREVIOUS)


def test_upper_case_hexadecimal_digits_are_taken():
    s = Settings.from_environ(dict(OFF, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY.upper()))
    assert s.relay_key == bytes.fromhex(RELAY_KEY)


def test_without_the_relays_key_and_with_the_development_identity_off_the_start_stops():
    for env in (OFF, dict(OFF, PENGUIN_RELAY_SECRET_KEY="")):
        with pytest.raises(SettingError) as refused:
            Settings.from_environ(env)
        assert refused.value.setting == "PENGUIN_RELAY_SECRET_KEY"
        assert str(refused.value).startswith("PENGUIN_RELAY_SECRET_KEY: ")


def test_with_the_development_identity_on_no_relay_key_is_needed():
    s = Settings.from_environ({"PENGUIN_DEV_IDENTITY": "1"})
    assert s.relay_key is None and s.relay_key_previous is None


@pytest.mark.parametrize("name", ["PENGUIN_RELAY_SECRET_KEY",
                                  "PENGUIN_RELAY_SECRET_KEY_PREVIOUS"])
@pytest.mark.parametrize("value", ["5a" * 31, "5a" * 33, "5a" * 31 + "zz", "5a" * 32 + " ",
                                   " " + "5a" * 32, "0x" + "5a" * 31, "٣" * 64])
def test_a_key_not_of_64_hexadecimal_digits_stops_the_start_naming_it_never_quoting_it(
        name, value):
    env = dict(OFF, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    env[name] = value
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(env)
    assert refused.value.setting == name
    assert value.strip() not in str(refused.value)
    assert "64 hexadecimal digits" in str(refused.value)


def test_a_previous_key_without_a_current_one_stops_the_start():
    with pytest.raises(SettingError) as refused:
        Settings.from_environ({"PENGUIN_DEV_IDENTITY": "1",
                               "PENGUIN_RELAY_SECRET_KEY_PREVIOUS": RELAY_KEY_PREVIOUS})
    assert refused.value.setting == "PENGUIN_RELAY_SECRET_KEY_PREVIOUS"
    assert RELAY_KEY_PREVIOUS not in str(refused.value)


def test_neither_key_is_in_the_settings_printed_form():
    s = Settings.from_environ(dict(OFF, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                                   PENGUIN_RELAY_SECRET_KEY_PREVIOUS=RELAY_KEY_PREVIOUS))
    for text in (repr(s), str(s)):
        for key in (RELAY_KEY, RELAY_KEY_PREVIOUS):
            assert key not in text and repr(bytes.fromhex(key)) not in text


def test_a_missing_relay_key_stops_the_command_with_a_line_naming_it(tmp_path):
    from penguin_front.__main__ import main

    stderr, stdout = io.StringIO(), io.StringIO()
    assert main(["serve", "--port", "0"], environ=dict(OFF), stdout=stdout,
                stderr=stderr) == 2
    assert stderr.getvalue().startswith("penguin_front serve: PENGUIN_RELAY_SECRET_KEY: ")
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert (line["event"], line["setting"]) == ("start_refused", "PENGUIN_RELAY_SECRET_KEY")


# The relay made by the application.

def made(tmp_path, clock, log=None, **extra):
    app = create_app(Settings.from_environ(environ(tmp_path, **extra)), clock=clock,
                     log=log if log is not None else Lines(), version="20261127T221405Z-1a2b3c4",
                     relay_package=relay_fake)
    return app, app.extensions["penguin_front"]["relay"]


def test_the_relay_is_made_once_with_what_the_front_server_supplies(tmp_path, clock):
    app, relay = made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                      PENGUIN_RELAY_SECRET_KEY_PREVIOUS=RELAY_KEY_PREVIOUS)
    ctx = app.extensions["penguin_front"]
    given = relay.made_with
    assert isinstance(relay, relay_fake.Relay)
    assert isinstance(given["store"], RelayStore)
    assert given["store"]._bucket is ctx["state_bucket"]
    assert given["store"]._relay is relay_fake
    assert given["clock"] is clock
    assert given["secret_keys"] == relay_fake.SecretKeys(
        current=bytes.fromhex(RELAY_KEY), previous=bytes.fromhex(RELAY_KEY_PREVIOUS))
    assert isinstance(given["sliced_files"], SlicedFiles)
    assert given["sliced_files"]._bucket is ctx["state_bucket"]
    # Made, not started: the running server starts it.
    assert relay.calls == [] and not relay.started


@pytest.mark.parametrize("dev, expected", [("1", True), (None, False)])
def test_the_relays_settings_are_its_defaults_but_dev_the_development_identity(
        tmp_path, clock, dev, expected):
    _app, relay = made(tmp_path, clock, PENGUIN_DEV_IDENTITY=dev,
                       PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    assert relay.made_with["settings"] == relay_fake.RelaySettings(dev=expected)
    assert relay.made_with["settings"].printer_messages is True


def test_the_setting_off_reaches_the_relay(tmp_path, clock):
    _app, relay = made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                       PENGUIN_PRINTER_MESSAGES="off")
    assert relay.made_with["settings"] == relay_fake.RelaySettings(dev=True,
                                                                   printer_messages=False)


def test_the_relays_intervals_given_reach_the_relay(tmp_path, clock):
    _app, relay = made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                       PENGUIN_RELAY_HELD_WAIT_S="1.5", PENGUIN_RELAY_STALE_AFTER_S="4")
    assert relay.made_with["settings"] == relay_fake.RelaySettings(
        dev=True, held_wait_s=1.5, stale_after_s=4.0)


def test_the_relays_rate_limits_given_reach_the_relay(tmp_path, clock):
    _app, relay = made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
                       PENGUIN_RELAY_RATE_LIMITS="syncs_per_minute=6000,status_per_minute=7000")
    assert relay.made_with["settings"] == relay_fake.RelaySettings(
        dev=True, syncs_per_minute=6000, status_per_minute=7000)


def test_a_rate_limit_the_relay_does_not_have_stops_the_start_naming_the_setting(tmp_path, clock):
    with pytest.raises(SettingError) as refused:
        made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
             PENGUIN_RELAY_RATE_LIMITS="hugs_per_minute=5")
    assert str(refused.value).startswith("PENGUIN_RELAY_RATE_LIMITS: ")
    assert "hugs_per_minute" in str(refused.value)


def test_with_the_development_identity_on_and_no_key_a_key_of_32_bytes_is_made_at_start(
        tmp_path, clock):
    app, relay = made(tmp_path, clock)
    keys = relay.made_with["secret_keys"]
    assert len(keys.current) == 32 and keys.previous is None
    assert app.extensions["penguin_front"]["relay_key_made"] is True
    _again, other = made(tmp_path, clock)
    assert other.made_with["secret_keys"].current != keys.current  # a restart: a new key


def test_a_key_given_is_not_a_key_made(tmp_path, clock):
    app, _relay = made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    assert app.extensions["penguin_front"]["relay_key_made"] is False


def test_without_a_relay_package_no_relay_is_made(tmp_path, clock):
    app = front(tmp_path, clock)
    assert app.extensions["penguin_front"]["relay"] is None


def test_the_relays_key_is_watched_as_a_secret(tmp_path, clock):
    made(tmp_path, clock, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY,
         PENGUIN_RELAY_SECRET_KEY_PREVIOUS=RELAY_KEY_PREVIOUS)
    assert {RELAY_KEY, RELAY_KEY_PREVIOUS} <= secret_watch.current.secrets


def test_a_key_made_at_start_is_watched_as_a_secret(tmp_path, clock):
    _app, relay = made(tmp_path, clock)
    assert relay.made_with["secret_keys"].current.hex() in secret_watch.current.secrets


def _every_text_of(key):
    """The texts the relay might write a key as, each placed with no `=` after it."""
    import base64
    standard = base64.b64encode(key).decode()
    url_safe = base64.urlsafe_b64encode(key).decode()
    return {"hex": key.hex(), "HEX": key.hex().upper(), "bytes": key, "standard": standard,
            "url_safe": url_safe, "standard_bare": f"k={standard.rstrip('=')}&x=1",
            "url_safe_bare": f"k={url_safe.rstrip('=')}&x=1"}


def _assert_withheld(lines, key):
    import base64
    text = json.dumps(lines)
    for form in (key.hex(), key.hex().upper(), repr(key)[2:-1],
                 base64.b64encode(key).decode().rstrip("="),
                 base64.urlsafe_b64encode(key).decode().rstrip("=")):
        assert form not in text, form


@pytest.mark.parametrize("given", ["current and previous", "made at start"])
def test_the_relay_made_withholds_each_of_its_keys_in_its_lines(tmp_path, clock, given):
    # Through `make_relay`, not `relay_log` called by hand: the keys the relay is given are
    # the keys its log withholds, the previous one too.
    lines = Lines()
    extra = {} if given == "made at start" else dict(
        PENGUIN_RELAY_SECRET_KEY=RELAY_KEY, PENGUIN_RELAY_SECRET_KEY_PREVIOUS=RELAY_KEY_PREVIOUS)
    _app, relay = made(tmp_path, clock, log=lines, **extra)
    keys = relay.made_with["secret_keys"]
    held = [key for key in (keys.current, keys.previous) if key is not None]
    assert len(held) == (1 if given == "made at start" else 2)
    for key in held:
        relay.write("relay", "oops", _every_text_of(key))
    written = [line for line in lines.lines if line["event"] == "oops"]
    assert len(written) == len(held)
    for line in written:
        assert set(line["withheld"]) == set(_every_text_of(b"x"))
    for key in held:
        _assert_withheld(written, key)


# What the front server supplies, as far as this batch builds it.

def test_the_relays_log_writes_a_line_of_the_relays_component_with_its_fields():
    lines = Lines()
    write = relay_log(lines)
    write("relay", "pair", {"group": "g6238", "status": 201})
    write("connector", "printer_connect_failed", {"connector": "d0123456789abcdef"})
    assert lines.lines == [
        {"component": "relay", "event": "pair", "group": "g6238", "status": 201},
        {"component": "connector", "event": "printer_connect_failed",
         "connector": "d0123456789abcdef"}]


def test_the_relays_log_never_raises():
    class Broken:
        def write_as(self, *args, **kwargs):
            raise RuntimeError("the log failed")

    relay_log(Broken())("relay", "x", {})
    relay_log(Lines())("relay", "x", None)  # not a dict: still never raises


# The running server: start before serving, stop when asked to stop.

@pytest.fixture
def run(monkeypatch):
    """Serve on a port the system chooses with the stand-in relay, call `use(port, relay)`,
    stop; gives the lines on standard output, the exit status and the relay made."""
    import penguin_front.server as server_module

    built = []
    real_build = server_module.build

    def keep(*args, **kwargs):
        app, log = real_build(*args, **kwargs)
        built.append(app)
        return app, log

    monkeypatch.setattr(server_module, "build", keep)

    def running(tmp_path, clock, environment, use=lambda port, relay, app: None,
                relay_package=relay_fake, stdout=None):
        return _run(built, tmp_path, clock, environment, use, relay_package, stdout)

    return running


def _run(built, tmp_path, clock, environment, use, relay_package, stdout):
    stdout = stdout if stdout is not None else io.StringIO()
    listening, servers, result = threading.Event(), [], []

    def ready(server):
        servers.append(server)
        listening.set()

    thread = threading.Thread(target=lambda: result.append(serve(
        parse_args(["serve", "--port", "0"]), environ=environment, stdout=stdout,
        stderr=io.StringIO(), clock=clock, on_listening=ready,
        relay_package=relay_package)))
    thread.start()
    assert listening.wait(BACKSTOP_S)
    relay = built[0].extensions["penguin_front"]["relay"]
    try:
        use(int(servers[0].effective_port), relay, built[0])
    finally:
        stop_server(servers[0])
        thread.join(BACKSTOP_S)
    return [json.loads(line) for line in stdout.getvalue().splitlines()], result, relay


def test_the_relay_is_started_before_the_first_request_is_served(tmp_path, clock, run):
    seen = []

    def use(_port, relay, _app):
        seen.append((relay.started, relay.started_at, relay.stopped))

    lines, result, relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"),
                               use)
    assert result == [0]
    assert seen == [(True, clock.now(), False)]
    assert relay.calls[0] == ("start", {})


def test_a_key_made_at_start_is_said_in_a_line_after_the_start_line(tmp_path, clock, run):
    lines, _result, _relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"))
    events = [line["event"] for line in lines]
    assert events.index("relay_key_made") > events.index("start")
    made_line = lines[events.index("relay_key_made")]
    assert "restart" in made_line["detail"] and "connector" in made_line["detail"]


def test_a_key_given_writes_no_line_of_a_key_made(tmp_path, clock, run):
    lines, _result, _relay = run(tmp_path, clock, environ(
        tmp_path, PENGUIN_FRONT_THREADS="2", PENGUIN_RELAY_SECRET_KEY=RELAY_KEY))
    assert "relay_key_made" not in [line["event"] for line in lines]


def test_asked_to_stop_the_relay_is_stopped_first_before_the_streams_and_the_stop_line(
        tmp_path, clock, run):
    stdout = io.StringIO()
    order = []

    def use(_port, relay, app):
        ctx = app.extensions["penguin_front"]
        streams_stop = ctx["streams"].stop
        relay.on_stop = lambda: order.append(
            ("relay", [json.loads(line)["event"] for line in stdout.getvalue().splitlines()]))
        ctx["streams"].stop = lambda: (order.append(("streams", None)), streams_stop())

    lines, result, relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"),
                               use, stdout=stdout)
    assert result == [0] and relay.stopped
    assert [who for who, _ in order] == ["relay", "streams"]
    assert "stop" not in order[0][1]
    assert [line["event"] for line in lines][-1] == "stop"


def test_a_connectors_request_the_relay_holds_is_answered_at_the_stop_and_reaches_the_connector(
        tmp_path, clock, run):
    # The relay answers its held syncs at its stop (contracts/relay-caller.md, "Start,
    # restart and stop"); the front server stops the relay while its web server still holds
    # the connections, and sends those answers before it closes them. The stand-in holds a
    # request as the real relay holds a sync (test_real_relay.py holds the real one).
    import httpx

    answers, threads = [], []

    def use(port, relay, _app):
        relay.hold_connector_requests = True

        def sync():
            answer = httpx.post(f"http://127.0.0.1:{port}/printer/connector/sync", json={},
                                timeout=BACKSTOP_S)
            answers.append((answer.status_code, answer.json()))
        threads.append(threading.Thread(target=sync, daemon=True))
        threads[0].start()
        assert relay.held.wait(BACKSTOP_S)

    lines, result, relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"),
                               use)
    threads[0].join(BACKSTOP_S)
    assert result == [0] and relay.stopped
    assert answers == [(200, {"job": None, "holds": True, "stopping": True})]


def test_a_relay_whose_stop_fails_still_lets_the_stop_finish_with_a_line(tmp_path, clock, run):
    def use(_port, relay, _app):
        def fail():
            raise RuntimeError("the relay's stop failed")
        relay.on_stop = fail

    lines, result, _relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"),
                                use)
    assert result == [0]
    events = [line["event"] for line in lines]
    [failed] = [line for line in lines if line["event"] == "relay_stop_failed"]
    assert "RuntimeError: the relay's stop failed" in failed["trace"]
    assert events[-1] == "stop"


def test_a_relay_whose_start_fails_stops_the_start_with_a_line_and_status_1(
        tmp_path, clock, monkeypatch):
    def fail(self):
        raise RuntimeError("the relay's start failed")

    stopped = []
    monkeypatch.setattr(relay_fake.Relay, "start", fail)
    monkeypatch.setattr(relay_fake.Relay, "stop", lambda self: stopped.append(self))
    stdout, listening = io.StringIO(), []
    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
                   stderr=io.StringIO(), clock=clock, on_listening=listening.append,
                   relay_package=relay_fake)
    assert status == 1 and listening == []  # it never told anyone it listens
    lines = [json.loads(line) for line in stdout.getvalue().splitlines()]
    events = [line["event"] for line in lines]
    [failed] = [line for line in lines if line["event"] == "relay_start_failed"]
    assert "RuntimeError: the relay's start failed" in failed["trace"]
    assert events.index("start") < events.index("relay_start_failed") < events.index("stop")
    assert events[-1] == "stop"
    # A relay that did not start is never stopped (README-details.md, "Start and stop").
    assert stopped == [] and "relay_stop_failed" not in events
    written = [json.loads(text) for path in (tmp_path / "log").rglob("*.jsonl")
               for text in path.read_text().splitlines()]
    assert "relay_start_failed" in [line["event"] for line in written]


def test_without_a_relay_package_the_server_starts_and_stops_as_before(tmp_path, clock, run):
    lines, result, relay = run(tmp_path, clock, environ(tmp_path, PENGUIN_FRONT_THREADS="2"),
                               relay_package=None)
    assert result == [0] and relay is None
    assert "relay_key_made" not in [line["event"] for line in lines]
