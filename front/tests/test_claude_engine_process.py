"""The plate engine's process as the front server runs it (claude_engine.py): its messages, the calls
it loses when it ends, and its being started again. The process is `engine_standin.py`."""

import base64
import io
import json
import os
import sys
import threading
from pathlib import Path

import pytest

from front_fakes import FakeClock
from front_helpers import Lines
from penguin_front import claude_engine
from penguin_front.claude_engine import Engine, EngineStopped, TookTooLong

STANDIN = [sys.executable, "-S", str(Path(__file__).with_name("engine_standin.py"))]
EXAMPLES = Path(__file__).parents[2] / "contracts" / "examples" / "plate-engine"
USER = {"id": "u1", "name": "A Person", "time_zone": "America/Los_Angeles", "configurations": []}


def no_ask(*_request):
    raise AssertionError("the engine asked for something")


class Ran:
    def __init__(self, tmp_path, command=STANDIN):
        self.clock, self.log = FakeClock(), Lines()
        self.engine = Engine([*command, str(tmp_path)], clock=self.clock, log=self.log)

    def call(self, tool, input=None, *, ask=no_ask, part=no_ask, **more):
        return self.engine.call(tool, input or {}, USER, ask=ask, part=part, **more)

    def whats(self):
        return [line["what"] for line in self.log.events("claude_engine")]


@pytest.fixture
def ran(tmp_path):
    made = Ran(tmp_path)
    yield made
    made.engine.stop()


def test_a_call_carries_its_input_person_plate_and_files_and_no_environment(ran):
    ran.engine.start()
    plate = {"stored": {"plate_id": "p1"}, "numbers": {"given": [], "next": 1}, "files": []}
    body = bytes(range(256)) * 400
    import hashlib
    sha = hashlib.sha256(body).hexdigest()
    done = ran.call("echo", {"wörds": "è"}, plate=plate, files=[("a.stl", sha, body), ("b", "x", b"")])
    empty = hashlib.sha256(b"").hexdigest()
    assert done.structured["input"] == {"wörds": "è"} and done.structured["user"] == USER
    assert done.structured["plate"] == plate
    assert done.structured["files"] == [["a.stl", sha, sha], ["b", "x", empty]]
    # nothing of the front server's own environment, its keys among it, reaches the engine
    assert not [name for name in done.structured["environment"] if name not in ("LC_CTYPE",)]
    assert done.plate is None and done.wait is None and done.error is None


def test_the_engines_requests_are_made_one_after_another_on_the_calls_thread(ran):
    ran.engine.start()
    asked = []

    def ask(method, path, headers, body):
        asked.append((method, path, headers, body, threading.current_thread()))
        return 200 + len(asked), {"X-A": "b"}, b"answer" if len(asked) == 1 else b""

    done = ran.call("ask", {"requests": [["GET", "/api/me", ""], ["POST", "/api/x", "{}"]]}, ask=ask)
    assert done.structured["answers"] == [[1, 201, {"X-A": "b"}, "answer"], [2, 202, {"X-A": "b"}, ""]]
    here = threading.current_thread()
    assert asked == [("GET", "/api/me", {"X-Asked": "1"}, b"", here),
                     ("POST", "/api/x", {"X-Asked": "1"}, b"{}", here)]


def test_a_changed_plate_its_new_parts_the_pictures_and_the_wait_come_back(ran):
    ran.engine.start()
    done = ran.call("draw", part=lambda sha, units: (200, {}, f"{sha[:2]}.{units}".encode()))
    assert done.pictures == [({"mime_type": "image/png"}, b"a picture")]
    assert done.plate == ({"stored": {"n": 2}}, [("cd" * 32, "in", b"ab.mm!")])
    assert done.wait == {"for": "slice", "id": "j1", "seen": "running"}


def test_the_contracts_message_is_the_bytes_this_side_writes_and_reads():
    wire = json.loads((EXAMPLES / "wire.json").read_text())
    data, head = base64.b64decode(wire["wire"]), wire["head"]
    bodies = [base64.b64decode(body) for body in wire["bodies"]]
    assert claude_engine.read_message(io.BytesIO(data)) == (head, bodies)
    assert claude_engine.read_message(io.BytesIO(claude_engine.encode(head, bodies))) == (head, bodies)


def test_each_message_of_the_engines_in_the_contract_is_taken_as_it_says(ran):
    told = [one for one in json.loads((EXAMPLES / "messages.json").read_text())
            if one["from"] == "engine" and one["head"]["kind"] != "ready"]
    asking = [one for one in told if one["head"]["kind"] != "done"]
    answers = [one for one in told if one["head"]["kind"] == "done"]
    assert {one["head"]["kind"] for one in asking} == {"request", "part"} and len(answers) > 2
    ran.engine.start()
    asked = []

    def ask(method, path, headers, body):
        asked.append({"method": method, "path": path, "headers": headers, "body": body})
        return 200, {}, b""

    def part(sha256, units):
        asked.append({"sha256": sha256, "units": units})
        return 200, {}, b""

    for answer in answers:
        asked.clear()
        done = ran.call("example", {"messages": [
            [one["head"], [base64.b64decode(body).hex() for body in one["bodies"]]]
            for one in (*asking, answer)]}, ask=ask, part=part)
        assert asked == [
            {key: value for key, value in one["head"].items() if key not in ("kind", "call", "request")}
            | ({"body": b"".join(map(base64.b64decode, one["bodies"]))} if one["head"]["kind"] == "request" else {})
            for one in asking]
        head, bodies = answer["head"], [base64.b64decode(body) for body in answer["bodies"]]
        assert (done.structured, done.error, done.wait) == (
            head["structured"], head.get("error"), head.get("wait")), answer["what"]
        assert done.pictures == list(zip(head["pictures"], bodies))
        if "plate" in head:
            [new] = head["plate"]["new_parts"]
            assert done.plate == (head["plate"]["document"], [(new["sha256"], new["units"], bodies[-1])])


def test_a_call_is_ended_after_its_time_and_the_engine_told(ran):
    ran.engine.start()
    ran.engine.tools(1)
    raised = []

    def call():
        try:
            ran.call("silent")
        except TookTooLong as exc:
            raised.append(exc)

    thread = threading.Thread(target=call)
    thread.start()
    ran.clock.wait_for_sleepers(1)
    ran.clock.advance(claude_engine.CALL_S - 1)
    ran.clock.wait_for_sleepers(1)
    assert not raised
    ran.clock.advance(1)
    thread.join()
    assert raised
    # the engine goes on: the call was given up, not the process
    assert ran.call("echo").structured["input"] == {}


@pytest.mark.parametrize("tool, exit_code", [("die", 3), ("garble", -9)])
def test_a_process_lost_ends_its_calls_and_is_started_again_at_once(ran, tool, exit_code):
    ran.engine.start()
    with pytest.raises(EngineStopped):
        ran.call(tool)
    # no time passes on the clock: the next call waits only for the process to be ready
    assert ran.call("echo").structured["input"] == {}
    stopped = ran.log.events("claude_engine")[ran.whats().index("stopped")]
    assert (stopped["calls"], stopped["exit_code"]) == (1, exit_code) and stopped["memory_mb"] > 0
    assert ("trace" in stopped) == (tool == "garble")
    if tool == "die":
        said = [line for line in ran.log.events("claude_engine") if line["what"] == "said"]
        assert said[0]["detail"] == "the stand-in was told to die"


def test_a_process_that_keeps_ending_is_started_again_with_growing_waits(ran, tmp_path):
    (tmp_path / "fail").touch()
    ran.engine.start()
    for run, wait in ((2, 1.0), (3, 1.414)):
        ran.clock.wait_for_sleepers(1)
        assert ran.whats() == ["stopped"] * run
        if run == 3:
            (tmp_path / "fail").unlink()
        ran.clock.advance(wait)
        if run == 2:
            # the third run has ended once its line is written
            with ran.log._written:
                ran.log._written.wait_for(lambda: len(ran.log.lines) == 3)
    assert ran.call("echo").structured["input"] == {}


def test_the_list_waits_a_little_for_an_engine_that_is_starting(ran, tmp_path):
    os.mkfifo(tmp_path / "hold")
    ran.engine.start()
    given = []
    thread = threading.Thread(target=lambda: given.append(ran.engine.tools(1.5)))
    thread.start()
    ran.clock.wait_for_sleepers(1)
    ran.clock.advance(1.5)
    thread.join()
    assert given == [None]
    (tmp_path / "hold").write_bytes(b"")          # the engine reads the end of the pipe
    assert ran.call("echo").structured["input"] == {}
    assert [tool["name"] for tool in ran.engine.tools()] == ["echo", "wait"]


def test_a_program_that_cannot_be_started_is_said_and_tried_again(tmp_path):
    ran = Ran(tmp_path, command=[str(tmp_path / "no-node")])
    ran.engine.start()
    ran.clock.wait_for_sleepers(1)
    assert ran.whats() == ["not_started"] * 2
    assert ran.engine.stop(5) is True


def test_a_stop_ends_the_process_by_itself_and_starts_none_again(ran):
    ran.engine.start()
    ran.call("echo")
    assert ran.engine.stop(5) is True
    assert ran.whats() == ["started", "stopped"]
    assert ran.log.events("claude_engine")[-1]["exit_code"] == 0
