"""The project itself: its make targets, its fakes and the guards of the fast suite."""

import re
import socket
import threading
import time
from pathlib import Path

import pytest

from conftest import RealNetworkUsed
from front_fakes import ClockRanAway, FakeClock, START
from sliced_helpers import app, bucket, log  # noqa: F401 - fixtures

FRONT = Path(__file__).resolve().parents[1]
PACKAGE = FRONT / "src" / "penguin_front"


def test_the_make_targets_of_the_details_file_exist():
    lines = re.findall(r"^([a-z][a-z -]*):", (FRONT / "Makefile").read_text(), re.M)
    targets = {target for line in lines for target in line.split()}
    assert {"install", "test", "test-parallel", "coverage"} <= targets


def test_no_code_of_the_front_server_reads_the_real_clock_or_sleeps_but_the_clock():
    forbidden = re.compile(r"\btime\.(time|sleep|monotonic|perf_counter)\(|"
                           r"\bdatetime\.(now|utcnow|today)\(|\bdate\.today\(")
    offenders = [f"{path.name}:{n}" for path in PACKAGE.rglob("*.py") if path.name != "clock.py"
                 for n, line in enumerate(path.read_text().splitlines(), 1)
                 if forbidden.search(line)]
    assert offenders == []


def test_a_connection_beyond_loopback_fails_the_test():
    with pytest.raises(RealNetworkUsed, match="cad.onshape.com"):
        socket.getaddrinfo("cad.onshape.com", 443)
    sock = socket.socket()
    try:
        with pytest.raises(RealNetworkUsed, match="192.0.2.1"):
            sock.connect(("192.0.2.1", 443))
        with pytest.raises(RealNetworkUsed, match="192.0.2.1"):
            sock.connect_ex(("192.0.2.1", 443))
    finally:
        sock.close()


@pytest.mark.parametrize("port", [8600, 8640])
def test_a_connection_to_a_components_default_port_fails_the_test(port):
    import conftest

    sock = socket.socket()
    try:
        with pytest.raises(conftest.FixedPortUsed, match=str(port)):
            sock.connect(("127.0.0.1", port))
        with pytest.raises(conftest.FixedPortUsed, match=str(port)):
            sock.connect_ex(("127.0.0.1", port))
    finally:
        sock.close()
    # Noted too, for a connection made on a thread that swallows the failure; cleared here
    # so that this test, which made them on purpose, passes.
    assert conftest.fixed_ports_used == [port, port]
    conftest.fixed_ports_used.clear()


def test_the_watch_finds_a_part_stored_in_a_bucket_whole_or_cut_short(tmp_path, clock,
                                                                      _no_part_stored):
    import conftest
    from penguin_front.buckets import FolderBucket

    uploaded, roots = _no_part_stored
    part = bytes(range(200)) * 3
    uploaded.append(part)
    state, log = FolderBucket(tmp_path / "state", clock), FolderBucket(tmp_path / "log", clock)
    assert roots[-2:] == [state.root, log.root]
    assert conftest.parts_found(roots, uploaded) == []
    state.put("sliced/u/j1.gcode.3mf", b"G-code, not the part" * 10)
    log.put("2026/11/27/x.jsonl", b'{"event": "part_uploaded"}\n')
    assert conftest.parts_found(roots, uploaded) == []
    cut = tmp_path / "log" / "2026" / ".tmp-0123456789abcdef"
    cut.write_bytes(part[:100])
    assert [where for where, _needle in conftest.parts_found(roots, uploaded)] == [str(cut)]
    state.put("parts/kept", b"before" + part + b"after")
    assert len(conftest.parts_found(roots, uploaded)) == 3  # whole: its start and its end
    # Removed, so this test, which stored them on purpose, passes its own watch.
    state.delete("parts/kept")
    cut.unlink()


def test_a_part_passed_to_the_slice_service_is_watched_and_never_stored(app, standin,
                                                                        _no_part_stored):
    from front_helpers import DEV_GROUP, sign_in

    uploaded, _roots = _no_part_stored
    client = app.test_client()
    sign_in(client)
    part = (Path(__file__).resolve().parents[2] / "contracts" / "examples" / "parts"
            / "real").glob("*.stl")
    body = sorted(part)[0].read_bytes()
    answer = client.post("/api/parts?units=mm", data=body, headers={
        **DEV_GROUP, "Content-Type": "application/octet-stream"})
    assert answer.status_code == 201, answer.get_data(as_text=True)
    assert uploaded == [body]


def test_loopback_is_allowed():
    assert socket.getaddrinfo("127.0.0.1", 80)
    assert socket.getaddrinfo("localhost", 80)
    assert socket.getaddrinfo(b"::1", 80)
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    client, second = socket.socket(), socket.socket()
    try:
        client.connect(server.getsockname())
        assert second.connect_ex(server.getsockname()) == 0
    finally:
        client.close()
        second.close()
        server.close()


def test_sleeping_fails_the_test():
    with pytest.raises(AssertionError, match="no test sleeps"):
        time.sleep(0)


def test_the_fake_clock_starts_at_the_examples_moment_and_moves_only_when_told():
    clock = FakeClock()
    assert clock.now() == START
    clock.advance(60)
    assert clock.now() == START + 60


def test_a_sleeper_wakes_when_the_clock_passes_its_deadline():
    clock = FakeClock()
    woke = threading.Event()

    def sleeper():
        assert clock.sleep(60) is False
        woke.set()

    thread = threading.Thread(target=sleeper)
    thread.start()
    clock.wait_for_sleepers(1)
    clock.advance(59)
    assert clock.sleepers == 1 and not woke.is_set()
    clock.advance(1)
    thread.join()
    assert woke.is_set() and clock.sleepers == 0


def test_a_sleeper_wakes_when_stopped():
    clock = FakeClock()
    stop = threading.Event()
    result = []
    thread = threading.Thread(target=lambda: result.append(clock.sleep(3600, stop)))
    thread.start()
    clock.wait_for_sleepers(1)
    stop.set()
    clock.wake()
    thread.join()
    assert result == [True]


def test_waiting_for_sleepers_that_never_come_fails():
    clock = FakeClock()
    clock_backstop = pytest.MonkeyPatch()
    clock_backstop.setattr("front_fakes.BACKSTOP_S", 0)
    try:
        with pytest.raises(AssertionError, match="1 sleeper"):
            clock.wait_for_sleepers(1)
    finally:
        clock_backstop.undo()


def test_a_clock_moved_without_end_fails():
    clock = FakeClock()
    clock.STEP_LIMIT = 3
    for _ in range(3):
        clock.advance(1)
    with pytest.raises(ClockRanAway):
        clock.advance(1)
