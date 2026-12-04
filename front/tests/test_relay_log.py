"""The relay's log lines and the connectors' telemetry, written through the `log` the front
server supplies (README-details.md, "Running the relay, from phase 5", "The log" and "Phase
5: the printer", item 9; contracts/relay-caller.md, "The log" of what the front server
supplies and "The log").

The relay calls `log(component, event, fields)` for each of its own lines (`relay`) and for
each connector telemetry report it accepts (`connector`). The front server adds `time`,
`component` and `event` first, writes the line to standard output and keeps it for the
minute's file in the log bucket, as for its own lines; it never raises, and never calls the
relay."""

import io
import json
import sys
import threading

import pytest

import relay_fake
import secret_watch
from front_fakes import FakeClock, loopback_client
from front_helpers import RELAY_KEY, Lines, environ
from penguin_front.buckets import FolderBucket
from penguin_front.log import MAX_DEPTH, Log
from penguin_front.relaying import RELAY_COMPONENTS, WITHHELD, relay_log
from penguin_front.server import serve, stop_server
from penguin_front.__main__ import parse_args

EXAMPLES = relay_fake.EXAMPLES.parent / "relay-caller"
#: The moments of the two examples' lines (2026-11-28T18:02:10.204Z and 15:58:00.412Z),
#: half a millisecond on, so that the float's last digit cannot round the millisecond down.
TELEMETRY_AT = 1_795_888_930.204 + 0.0005
DELIVERY_ENDED_AT = 1_795_881_480.412 + 0.0005


def example(name):
    return json.loads((EXAMPLES / name).read_text())


@pytest.fixture
def stdout():
    return io.StringIO()


def written(stdout):
    return [json.loads(line) for line in stdout.getvalue().splitlines()]


def a_log(tmp_path, clock, stdout):
    return Log(clock, stdout, FolderBucket(tmp_path / "log", clock))


def files(tmp_path):
    folder = tmp_path / "log"
    return sorted(p for p in folder.rglob("*.jsonl")) if folder.is_dir() else []


def file_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


# The contract's two examples, line for line.

@pytest.mark.parametrize("name, at", [("log-line-telemetry.json", TELEMETRY_AT),
                                      ("log-line-delivery-ended.json", DELIVERY_ENDED_AT)])
def test_the_line_written_is_the_contracts_example_field_for_field_in_its_order(
        tmp_path, stdout, name, at):
    given = example(name)
    clock = FakeClock(at)
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)(given["component"], given["event"], given["fields"])
    [line] = written(stdout)
    assert line == given["line"]
    assert list(line) == list(given["line"])  # the order too: time, component, event first


@pytest.mark.parametrize("name, at", [("log-line-telemetry.json", TELEMETRY_AT),
                                      ("log-line-delivery-ended.json", DELIVERY_ENDED_AT)])
def test_the_line_reaches_the_minutes_file_under_its_day_in_utc(tmp_path, stdout, name, at):
    given = example(name)
    clock = FakeClock(at)
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)(given["component"], given["event"], given["fields"])
    log.write("beside", detail="a line of the front server's own")
    name_written = log.flush()
    assert name_written.startswith("2026/11/28/")
    [path] = files(tmp_path)
    assert file_lines(path) == [given["line"]] + written(stdout)[1:]


def test_the_two_components_are_relay_and_connector():
    assert RELAY_COMPONENTS == ("relay", "connector")


# A line of another form: still written, never as another component's.

@pytest.mark.parametrize("component", ["front", "slice", "wizard", "", None, 5, "Relay"])
def test_a_line_naming_another_component_is_written_as_the_relays_with_the_name_it_gave(
        tmp_path, clock, stdout, component):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)(component, "start", {"group": "g"})
    [line] = written(stdout)
    assert line["component"] == "relay" and line["event"] == "start"
    assert line["component_named"] == (component if isinstance(component, str) or
                                       component is None else str(component))
    assert line["group"] == "g"


def test_a_field_cannot_replace_the_time_the_component_or_the_event(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("connector", "boot", {"time": "then", "component": "front", "event": "x",
                                      "n": 1})
    [line] = written(stdout)
    assert (line["component"], line["event"], line["n"]) == ("connector", "boot", 1)
    assert line["time"] != "then"


@pytest.mark.parametrize("fields, kept", [
    (None, {}),
    ({}, {}),
    ({1: "a", ("t",): "b"}, {"1": "a", "('t',)": "b"}),
    (["not", "a", "mapping"], {"fields_unreadable": "list"}),
    ("text", {"fields_unreadable": "str"}),
])
def test_fields_of_any_form_still_write_one_line(tmp_path, clock, stdout, fields, kept):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", "odd", fields)
    [line] = written(stdout)
    assert {k: v for k, v in line.items() if k not in ("time", "component", "event")} == kept


def test_an_event_that_is_not_text_is_written_as_its_text(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", 42, {})
    assert written(stdout)[0]["event"] == "42"


def test_a_mapping_whose_items_cannot_be_read_still_writes_one_line(tmp_path, clock, stdout):
    class Unreadable(dict):
        def items(self):
            raise RuntimeError("no items")

    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", "odd", Unreadable(a=1))
    relay_log(log)("relay", "odder", {"inner": Unreadable(token="t0k3n-inside-it"), "n": 2})
    first, second = written(stdout)
    assert first["fields_unreadable"] == "Unreadable"
    assert second["inner"] == "<Unreadable that cannot be read>" and second["n"] == 2
    assert "t0k3n-inside-it" not in stdout.getvalue()


# No secret in any line.

@pytest.mark.parametrize("name", ["token", "Token", "access_code", "pairing_code",
                                  "secret_key", "download", "authorization", "cookie",
                                  "password"])
def test_a_field_only_a_secret_fills_is_withheld_and_named(tmp_path, clock, stdout, name):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", "sync", {"connector": "d0123456789abcdef", name: "s3cr3t-value-42"})
    [line] = written(stdout)
    assert line[name] == WITHHELD and line["withheld"] == [name]
    assert "s3cr3t-value-42" not in stdout.getvalue()


def test_a_field_only_a_secret_fills_is_withheld_at_any_depth(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", "sync", {"request": {"headers": {"Authorization": "Bearer x9y8z7w6"}},
                                     "tries": [{"token": "t0k3n-abcdef"}]})
    [line] = written(stdout)
    assert line["request"]["headers"]["Authorization"] == WITHHELD
    assert line["tries"][0]["token"] == WITHHELD
    assert line["withheld"] == ["request.headers.Authorization", "tries.0.token"]
    assert "x9y8z7w6" not in stdout.getvalue() and "t0k3n" not in stdout.getvalue()


def test_the_relays_secret_key_in_any_text_of_a_line_is_withheld(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    key = bytes.fromhex(RELAY_KEY)
    secret_watch.current.secret(key)
    relay_log(log, keys=[key, None])("relay", "oops", {
        "detail": f"signed with {RELAY_KEY} by mistake",
        "upper": RELAY_KEY.upper(), "nested": [{"k": RELAY_KEY}]})
    [line] = written(stdout)
    assert line["detail"] == f"signed with {WITHHELD} by mistake"
    assert line["upper"] == WITHHELD and line["nested"][0]["k"] == WITHHELD
    assert line["withheld"] == ["detail", "upper", "nested.0.k"]


class Shows:
    """An object whose text is what it was given."""

    def __init__(self, text):
        self.text = text

    def __str__(self):
        return self.text


@pytest.mark.parametrize("place", ["event", "component", "field name", "nested field name",
                                   "set", "object", "tuple key"])
def test_the_relays_secret_key_is_withheld_in_every_text_the_line_holds(tmp_path, clock,
                                                                        stdout, place):
    log = a_log(tmp_path, clock, stdout)
    key = bytes.fromhex(RELAY_KEY)
    secret_watch.current.secret(key)
    component, event, fields = "relay", "oops", {}
    if place == "event":
        event = f"oops {RELAY_KEY}"
    elif place == "component":
        component = f"r-{RELAY_KEY}"
    elif place == "field name":
        fields = {RELAY_KEY: 1}
    elif place == "nested field name":
        fields = {"a": {RELAY_KEY.upper(): 1}}
    elif place == "set":
        fields = {"a": {RELAY_KEY}}
    elif place == "object":
        fields = {"a": Shows(f"it is {RELAY_KEY}")}
    else:
        fields = {(RELAY_KEY, 1): "v"}
    relay_log(log, keys=[key])(component, event, fields)
    [line] = written(stdout)
    text = stdout.getvalue()
    assert RELAY_KEY not in text and RELAY_KEY.upper() not in text
    assert WITHHELD in text and line["withheld"]
    assert RELAY_KEY not in " ".join(line["withheld"])
    expected = {"event": ["event"], "component": ["component_named"],
                "field name": [WITHHELD], "nested field name": [f"a.{WITHHELD}"],
                "set": ["a"], "object": ["a"], "tuple key": [f"('{WITHHELD}', 1)"]}[place]
    assert line["withheld"] == expected


def _key_texts(key):
    """Every text the key's bytes are known to be written as."""
    import base64
    return [key.hex(), key.hex().upper(), repr(key)[2:-1],
            base64.b64encode(key).decode().rstrip("="),
            base64.urlsafe_b64encode(key).decode().rstrip("=")]


#: A key whose bytes include both quotes, a backslash and the bytes base64 writes as `+`
#: and `/`, so that its Python text and its two base64 forms differ from one another.
ODD_KEY = bytes([0x27, 0x22, 0x5C, 0xFB, 0xFF, 0xBF]) + bytes(range(26))


@pytest.mark.parametrize("key", [bytes.fromhex(RELAY_KEY), ODD_KEY], ids=["key", "odd key"])
@pytest.mark.parametrize("place", ["bytes value", "bytes field name", "bytes in a list",
                                   "bytearray", "text of the bytes", "base64",
                                   "url-safe base64", "base64 without its padding",
                                   "url-safe base64 without its padding",
                                   "inside an object's text"])
def test_the_relays_secret_key_handed_over_as_bytes_or_base64_is_withheld(
        tmp_path, clock, stdout, place, key):
    import base64
    log = a_log(tmp_path, clock, stdout)
    secret_watch.current.secret(key)
    fields = {"bytes value": {"k": key}, "bytes field name": {key: 1},
              "bytes in a list": {"k": [1, key]}, "bytearray": {"k": bytearray(key)},
              "text of the bytes": {"k": f"key={key!r}"},
              "base64": {"k": base64.b64encode(key).decode()},
              "url-safe base64": {"k": base64.urlsafe_b64encode(key).decode()},
              # No `=` after the key, so that only the unpadded form can match.
              "base64 without its padding":
                  {"k": f"k={base64.b64encode(key).decode().rstrip('=')}&x=1"},
              "url-safe base64 without its padding":
                  {"k": f"k={base64.urlsafe_b64encode(key).decode().rstrip('=')}&x=1"},
              "inside an object's text": {"k": Shows(f"holder({key!r})")}}[place]
    relay_log(log, keys=(key, None))("relay", "e", fields)
    [line] = written(stdout)
    if place in ("base64", "url-safe base64"):  # the padding goes with the key
        assert line["k"] == WITHHELD
    if place.endswith("without its padding"):
        assert line["k"] == f"k={WITHHELD}&x=1"
    texts = list(_texts(line))
    for text in _key_texts(key):
        assert not any(text in held for held in texts), (text, line)
    assert line["withheld"] == ["k.1" if place == "bytes in a list" else
                                f"b'{WITHHELD}'" if place == "bytes field name" else "k"]


def _texts(value):
    """Every text a written line holds, its fields' names included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _texts(item)
    elif isinstance(value, dict):
        for name, item in value.items():
            yield name
            yield from _texts(item)


def test_two_fields_that_withholding_makes_alike_are_both_written(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    key = bytes.fromhex(RELAY_KEY)
    secret_watch.current.secret(key)
    relay_log(log, keys=[key])("relay", "e", {RELAY_KEY: 1, WITHHELD: 2,
                                              "a": {RELAY_KEY.upper(): 3, WITHHELD: 4}})
    [line] = written(stdout)
    kept = {k: v for k, v in line.items() if k not in ("time", "component", "event",
                                                         "withheld")}
    assert sorted(kept.values(), key=str) == [1, 2, {WITHHELD: 4, f"{WITHHELD} 2": 3}]
    assert kept[WITHHELD] == 2 and kept[f"{WITHHELD} 2"] == 1
    assert line["withheld"] == [f"{WITHHELD} 2", f"a.{WITHHELD} 2"]


def test_several_changed_names_in_one_object_each_take_a_free_number(
        tmp_path, clock, stdout):
    # Two names in one object that withholding changes to the same text, beside a field
    # already called `<name> 2`: the second takes `<name> 3`, and no value is lost.
    log = a_log(tmp_path, clock, stdout)
    key = bytes.fromhex(RELAY_KEY)
    secret_watch.current.secret(key)
    relay_log(log, keys=[key])("relay", "e", {
        "a": {RELAY_KEY: 1, RELAY_KEY.upper(): 2, f"{WITHHELD} 2": 3},
        "b": {"x" + RELAY_KEY: 4, "x" + RELAY_KEY.upper(): 5}})
    [line] = written(stdout)
    assert line["a"] == {WITHHELD: 1, f"{WITHHELD} 3": 2, f"{WITHHELD} 2": 3}
    assert line["b"] == {f"x{WITHHELD}": 4, f"x{WITHHELD} 2": 5}
    assert line["withheld"] == [f"a.{WITHHELD}", f"a.{WITHHELD} 3",
                                f"b.x{WITHHELD}", f"b.x{WITHHELD} 2"]
    assert len(set(line["withheld"])) == len(line["withheld"])


def test_a_line_holding_itself_twice_is_written_with_its_notes_without_blocking(
        tmp_path, clock, stdout):
    looped = {"a": 1}
    looped["x"] = looped
    looped["y"] = looped
    shared = [looped, looped]
    log = a_log(tmp_path, clock, stdout)
    done = threading.Event()

    def write():
        relay_log(log)("relay", "odd", {"looped": looped, "shared": shared})
        done.set()

    thread = threading.Thread(target=write, daemon=True)
    thread.start()
    assert done.wait(10), "the line was never written"
    [line] = written(stdout)
    note = "<dict holding itself>"
    assert line["looped"] == {"a": 1, "x": note, "y": note}
    assert line["shared"] == [{"a": 1, "x": note, "y": note}] * 2


def test_a_line_nested_past_the_interpreters_limit_is_written_with_the_logs_note(
        tmp_path, clock, stdout):
    deep = cursor = {}
    for _ in range(sys.getrecursionlimit() + 100):
        cursor["d"] = {}
        cursor = cursor["d"]
    cursor["s"] = "deep-s3cr3t-value"
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)("relay", "odd", {"deep": deep, "n": 1})
    [line] = written(stdout)
    assert line["n"] == 1
    cursor, levels = line["deep"], 1
    while isinstance(cursor, dict):
        cursor, levels = cursor["d"], levels + 1
    assert cursor == f"<dict nested past {MAX_DEPTH} levels>"
    # The note stands where the log's own writer puts it: the line is level 0.
    assert levels == MAX_DEPTH
    assert "deep-s3cr3t-value" not in stdout.getvalue()


@pytest.mark.parametrize("component", ["relay", "front"])
def test_the_relay_cannot_supply_the_front_servers_own_fields(tmp_path, clock, stdout,
                                                              component):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log)(component, "e", {"component_named": "relay", "withheld": ["x"], "n": 1})
    [line] = written(stdout)
    assert line["n"] == 1 and "withheld" not in line
    assert line.get("component_named") == (None if component == "relay" else "front")


def test_a_line_with_nothing_secret_carries_no_withheld_field(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    relay_log(log, keys=[bytes.fromhex(RELAY_KEY)])("relay", "pair", {"code": None,
                                                                      "status": 201})
    assert "withheld" not in written(stdout)[0]


# Never raises, never calls the relay, safe from many threads.

def test_the_log_never_raises():
    class Broken:
        def write_as(self, *args, **kwargs):
            raise RuntimeError("the log failed")

    relay_log(Broken())("relay", "x", {})


def test_writing_a_line_calls_nothing_of_the_relay(clock):
    lines = Lines()
    relay = relay_fake.Relay(store=None, sliced_files=None, clock=clock,
                             log=relay_log(lines), secret_keys=relay_fake.SecretKeys(
                                 current=bytes(32)), settings=relay_fake.RelaySettings())
    relay.write("relay", "tick", {"swept": 0})
    assert relay.calls == []
    assert lines.lines == [{"component": "relay", "event": "tick", "swept": 0}]


def test_lines_from_many_threads_at_once_each_reach_the_file_whole(tmp_path, clock, stdout):
    log = a_log(tmp_path, clock, stdout)
    write = relay_log(log)
    begin = threading.Barrier(8)

    def many(t):
        begin.wait()
        for n in range(100):
            write("connector" if n % 2 else "relay", "line", {"thread": t, "n": n})

    threads = [threading.Thread(target=many, args=(t,)) for t in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    log.flush()
    [path] = files(tmp_path)
    lines = file_lines(path)
    assert sorted((line["thread"], line["n"]) for line in lines) == \
        [(t, n) for t in range(8) for n in range(100)]
    assert len(written(stdout)) == 800


# The running front server: a connector's telemetry over HTTP, gathered with every other line.

def test_a_connectors_telemetry_and_the_relays_own_lines_reach_the_log_folder_once(tmp_path,
                                                                                stdout):
    import penguin_front.server as server_module

    clock = FakeClock(TELEMETRY_AT)
    given = example("log-line-telemetry.json")
    token = "tok-only-this-test-uses-7c1e9a"
    built, listening, servers, result = [], threading.Event(), [], []
    real_build = server_module.build

    def keep(*args, **kwargs):
        app, log = real_build(*args, **kwargs)
        built.append(app)
        return app, log

    def ready(server):
        servers.append(server)
        listening.set()

    server_module.build = keep
    try:
        thread = threading.Thread(target=lambda: result.append(serve(
            parse_args(["serve", "--port", "0"]),
            environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2"), stdout=stdout,
            stderr=io.StringIO(), clock=clock, on_listening=ready,
            relay_package=relay_fake)))
        thread.start()
        assert listening.wait(10)
    finally:
        server_module.build = real_build
    relay = built[0].extensions["penguin_front"]["relay"]
    # As the real relay does for a report it accepts: one `connector` line, on the request's
    # thread; and a line of its own from a thread of its own.
    relay.on_connector_request = lambda request: relay.write(
        "connector", given["event"], given["fields"])
    try:
        with loopback_client(f"http://127.0.0.1:{servers[0].effective_port}") as client:
            answer = client.post("/printer/connector/telemetry",
                                 headers={"Authorization": f"Bearer {token}"},
                                 json={"reports": [{"event": given["event"]}]})
        assert answer.status_code == 200
        own = threading.Thread(target=relay.write,
                               args=("relay", "tick_swept", {"records": 2}))
        own.start()
        own.join()
    finally:
        stop_server(servers[0])
        thread.join(10)
    assert result == [0]
    assert token in secret_watch.current.secrets  # a connector's token is watched
    printed = written(stdout)
    connector_lines = [line for line in printed if line["component"] == "connector"]
    assert connector_lines == [given["line"]]
    in_files = [line for path in files(tmp_path) for line in file_lines(path)]
    assert [line for line in in_files if line["component"] == "connector"] == [given["line"]]
    assert [line["event"] for line in in_files if line["component"] == "relay"] == \
        ["tick_swept"]
    assert {line["event"] for line in in_files} >= {"start", "stop"}
