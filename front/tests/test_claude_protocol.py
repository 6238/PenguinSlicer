"""PenguinSlicer's address for Claude as the fake Claude meets it: signing in, the list, a tool call
and its refusals, in both versions of the protocol."""

import json
import re
import sys
import threading
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "contracts" / "scripts"))
import check_user_words as words_check  # noqa: E402
from claude_case import Case, StandInEngine, document
from claude_helpers import ANNA, BEN, browser, new_code
from claude_standin import OLD_VERSION, VERSION, RpcError, in_process
from front_helpers import front
from penguin_front import claude_calls, claude_codes
from penguin_front.claude_engine import Done, EngineStopped, TookTooLong
from penguin_front.errors import CLAUDE_REPORTS


CONNECT = "connect_to_penguinslicer"


@pytest.fixture
def make(tmp_path):
    made = []

    def case(**more):
        made.append(Case(tmp_path, **more))
        return made[-1]

    yield case
    for one in made:
        one.close()


def error_of(result):
    assert result["isError"] is True
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    return result["structuredContent"]["error"]


@pytest.mark.parametrize("version", [VERSION, OLD_VERSION])
def test_claude_finds_connects_lists_and_calls(make, version):
    case = make(engine=StandInEngine(see_printers=lambda user, **_: Done(
        structured={"lines": [], "user": user}, pictures=[({"mime_type": "image/png"}, b"png")])))
    claude = case.connected(version=version)
    about = claude.discover()
    assert about["capabilities"]["extensions"] == {"io.modelcontextprotocol/tasks": {}}
    assert len(about["instructions"]) < 2000 and "make_plate" in about["instructions"]
    tools = claude.tools()
    assert list(tools) == [CONNECT, *(tool["name"] for tool in case.engine.definitions)]
    assert tools["add_parts"]["annotations"] == {
        "title": "Add parts", "readOnlyHint": False, "destructiveHint": True,
        "idempotentHint": False, "openWorldHint": False}
    result = claude.call("see_printers")
    assert result["isError"] is False
    assert result["structuredContent"]["user"] == {
        "id": "person-a", "name": "Person A", "time_zone": "America/Los_Angeles",
        "configurations": [{"id": "person-a", "name": "Only me"}, {"id": "group-1", "name": "Group One"},
                           {"id": "group-2", "name": "Group Two"}]}
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    assert result["content"][1] == {"type": "image", "mimeType": "image/png", "data": "cG5n"}
    line = case.last()
    assert (line["tool"], line["client"], line["user_key"], line["outcome"]) == (
        "see_printers", "claude", "person-a", "ok")


def test_the_list_is_private_and_says_nothing_of_a_person(make):
    case = make()
    anna, ben = case.connected(), case.connected(BEN)
    listed = anna.ask("tools/list")
    assert listed["cacheScope"] == "private" and listed["resultType"] == "complete"
    assert ben.ask("tools/list") == listed
    assert case.engine.calls == []


def test_the_official_client_reads_every_answer(make):
    """The fake Claude is ours: here the protocol's own client reads the list and a result."""
    import asyncio

    import httpx
    from mcp.client.session import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    case = make(engine=StandInEngine(see_printers=lambda **_: {"lines": [], "printers": []}))
    claude = case.connected()
    import waitress
    server = waitress.create_server(case.app, host="127.0.0.1", port=0, threads=4)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    async def talk():
        async with httpx.AsyncClient(headers={
                "Authorization": f"Bearer {claude.tokens['access_token']}"}) as http, \
                streamable_http_client(f"http://127.0.0.1:{server.effective_port}/mcp",
                                       http_client=http) as streams, \
                ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            return await session.list_tools(), await session.call_tool("see_printers", {})

    try:
        tools, result = asyncio.run(talk())
    finally:
        from penguin_front.server import stop_server
        stop_server(server)
        thread.join()
    assert [tool.name for tool in tools.tools][:2] == [CONNECT, "see_printers"]
    assert result.structured_content == {"lines": [], "printers": []}


def test_a_token_that_is_none_is_told_where_to_sign_in(make):
    case = make()
    claude = case.connected()
    send = in_process(case.app)
    for token in (None, "made-up", claude.tokens["refresh_token"]):
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        status, answered, _body = send("POST", case.base + "/mcp", headers, b"{}")
        assert status == 401
        assert answered["www-authenticate"].startswith(
            f'Bearer resource_metadata="{case.base}/.well-known/oauth-protected-resource/mcp"')


@pytest.mark.parametrize("method", ["GET", "DELETE", "PUT"])
def test_only_a_post_is_answered(make, method):
    case = make()
    status, headers, _body = in_process(case.app)(method, case.base + "/mcp", {}, None)
    assert (status, headers["allow"]) == (405, "POST")


def test_there_is_no_address_without_an_engine_or_anybody_let_in(tmp_path):
    from front_fakes import FakeClock
    for n, settings in enumerate(({"PENGUIN_CLAUDE_USERS": "person-a"}, {"PENGUIN_ENGINE": "/node"})):
        app = front(tmp_path / str(n), FakeClock(), **settings)
        for path in ("/mcp", "/claude/files/abc", "/.well-known/oauth-protected-resource/mcp"):
            assert app.test_client().post(path).status_code == 404


def test_a_sign_in_connected_to_nobody_is_given_the_list_and_runs_no_tool(make):
    case = make()
    claude, code = case.claude()
    claude.sign_in()
    assert CONNECT in claude.discover()["instructions"]
    assert list(claude.tools())[0] == CONNECT
    for tool in case.engine.definitions:
        # what it is given is not looked at: not a plate, an upload or a file
        assert error_of(claude.call(tool["name"], {"plate": "p1", "upload": "up_1"}))["code"] \
            == "claude.not_connected", tool["name"]
    for method in ("tasks/get", "tasks/update", "tasks/cancel"):
        with pytest.raises(RpcError) as caught:
            claude.ask(method, {"taskId": "follow.0123456789abcdef"})
        assert "not connected" in caught.value.message
    assert case.engine.calls == []
    assert claude.connect(code) is None
    assert claude.call("see_printers")["isError"] is False
    assert [name for name, _input in case.engine.calls] == ["see_printers"]   # and no code


def test_a_wrong_code_is_counted_for_the_address_it_came_from(make):
    case = make()
    claude, _code = case.claude()
    claude.sign_in()
    for _ in range(claude_codes.WRONG_PER_ADDRESS):
        case.ctx["claude_wrong_codes_address"].take("127.0.0.1")
    assert claude.connect("W2W2-W2W2")["code"] == "claude.too_many_codes"


def test_an_ended_connection_is_connected_again_by_a_new_code(make):
    case = make()
    claude = case.connected()
    case.clock.advance(3601)
    before = claude.tokens["access_token"]
    claude.tools()
    assert claude.tokens["access_token"] != before    # past its time, renewed on the way
    page = browser(case.app, ANNA)
    [connection] = page.get("/api/claude").get_json()["connections"]
    page.delete(f"/api/claude/connections/{connection['id']}")
    assert error_of(claude.call("see_printers"))["code"] == "claude.not_connected"
    assert claude.connect(new_code(page)) is None
    assert claude.call("see_printers")["isError"] is False


def test_a_person_no_longer_let_in_or_long_away_is_told_by_each_tool(make):
    case = make()
    claude = case.connected()
    # (the access token lives an hour: thirty days away, it is renewed on the way)
    case.clock.advance(30 * 86_400)
    assert error_of(claude.call("see_printers"))["code"] == "claude.open_penguinslicer"
    assert list(claude.tools())                      # the list is anybody's
    case.ctx["settings"] = replace(case.ctx["settings"], claude_users=("person-b",))
    assert error_of(claude.call("see_printers"))["code"] == "claude.not_let_in"
    assert case.engine.calls == []


def test_a_state_bucket_that_does_not_answer_is_no_end_of_the_connection(make, monkeypatch):
    from penguin_front.buckets import BucketUnavailable
    case = make()
    claude = case.connected()

    def down(*_args):
        raise BucketUnavailable("down")

    monkeypatch.setattr(case.ctx["state_bucket"], "get", down)
    with pytest.raises(RpcError) as caught:
        claude.tools()
    assert caught.value.status == 503


FAILURES = [
    (TookTooLong(), "see_printers", "refused", "claude.took_too_long", "gave up"),
    (EngineStopped(), "see_printers", "refused", "claude.engine_stopped", "as they were"),
    (EngineStopped(), "start_print", "refused", "claude.engine_stopped", "starting the print"),
    (ValueError("secret detail"), "see_printers", "failed", "claude.unexpected", "")]


@pytest.mark.parametrize("raised, tool, outcome, code, words", FAILURES)
def test_every_failure_is_a_result_and_a_line(make, raised, tool, outcome, code, words):
    def fail(**_):
        raise raised

    case = make(engine=StandInEngine(**{tool: fail}))
    case.ctx["claude_plates"].save("person-a", "p1", document())
    error = error_of(case.connected().call(tool, {"plate": "p1"} if tool == "start_print" else {}))
    assert error["code"] == code and words in error["message"]
    assert "detail" not in error and "secret detail" not in json.dumps(error)
    line = case.last()
    assert (line["outcome"], line["code"]) == (outcome, code)
    if outcome == "failed":
        assert line["incident"] == error["incident"] and "secret detail" in line["trace"]


def test_a_refusal_of_the_engines_passes_with_its_fix_and_without_its_detail(make):
    refusal = {"code": "slice.busy", "message": "m", "remedy": "r", "retryable": True, "detail": "d",
               "fix": {"tool": "see_slice", "arguments": {}}}
    case = make(engine=StandInEngine(see_printers=lambda **_: Done(None, error=refusal)))
    error = error_of(case.connected().call("see_printers"))
    assert error == {name: value for name, value in refusal.items() if name != "detail"}


def test_a_tool_that_is_not_there_is_the_protocols_error(make):
    claude = make().connected()
    with pytest.raises(RpcError) as caught:
        claude.call("no_such_tool")
    assert caught.value.code == -32602


def test_past_the_calls_taken_at_once_the_next_is_told_to_wait(make, monkeypatch):
    monkeypatch.setattr(claude_calls, "IN_HAND_OF_ONE", 2)
    monkeypatch.setattr(claude_calls, "IN_HAND", 3)
    held, go = threading.Semaphore(0), threading.Event()

    def hold(**_):
        held.release()
        go.wait()
        return {"lines": []}

    case = make(engine=StandInEngine(see_printers=hold))
    anna, ben = case.connected(), case.connected(BEN)

    def begin(claude):
        thread = threading.Thread(target=claude.call, args=("see_printers",))
        thread.start()
        held.acquire()
        return thread

    another = type(anna)(anna.send, anna.address)
    another.tokens = anna.tokens
    threads = [begin(anna), begin(another)]
    assert error_of(case.connected().call("see_printers"))["code"] == "claude.busy"
    threads.append(begin(ben))                       # another person's is taken, and is the last
    other = type(ben)(ben.send, ben.address)
    other.tokens = ben.tokens
    assert error_of(other.call("see_printers"))["code"] == "claude.busy"
    go.set()
    for thread in threads:
        thread.join()
    assert other.call("see_printers")["isError"] is False


def test_the_engine_asks_as_the_person_and_only_what_the_page_asks(make):
    def look(ask, **_):
        answers = [ask("GET", "/api/me", {}, b""), ask("GET", "/api/claude", {}, b""),
                   ask("GET", "/api/configuration?shape=new", {"X-PenguinSlicer-Group": "group-1"}, b""),
                   ask("GET", "/api/configuration?shape=new", {"X-PenguinSlicer-Group": "group-3"}, b"")]
        return {"lines": [], "statuses": [a[0] for a in answers], "me": json.loads(answers[0][2])}

    case = make(engine=StandInEngine(see_printers=look))
    seen = case.connected().call("see_printers")["structuredContent"]
    assert seen["statuses"] == [200, 404, 200, 403]
    assert seen["me"]["user"] == {"id": "person-a", "name": "Person A"}


# The plate of a call.

def test_a_plate_is_opened_kept_and_listed(make):
    def make_plate(plate, **_):
        assert plate is None
        return Done({"lines": [], "plate": "p1"}, plate=(document(parts=[{"name": "Hook"}]),
                                                         [("ab" * 32, "mm", b"part")]))

    def see_plate(plate, part, **_):
        return {"lines": [], "plate": plate, "part": part("ab" * 32, "mm")[2].decode(),
                "gone": part("cd" * 32, "mm")[0]}

    case = make(engine=StandInEngine(make_plate=make_plate, see_plate=see_plate))
    claude = case.connected()
    claude.call("make_plate")
    seen = claude.call("see_plate", {"plate": "p1"})["structuredContent"]
    assert seen == {"lines": [], "plate": document(parts=[{"name": "Hook"}]), "part": "part", "gone": 503}
    listed = claude.call("see_plate")["structuredContent"]
    assert listed["plates"] == [{"plate": "p1", "last_used": "2026-11-27T14:14:05-08:00",
                                 "parts": ["Hook"]}]


class Moving:
    """An engine on whose plate another call is always a step ahead, `times` times."""

    def __init__(self, case, times, *, sends_slice=False):
        self.case, self.left, self.sends_slice, self.runs = case, times, sends_slice, 0

    def __call__(self, plate, ask, **_):
        self.runs += 1
        plates = self.case.ctx["claude_plates"]
        opened = plates.open("person-a", "p1")
        if self.left:
            self.left -= 1
            plates.save("person-a", "p1", document(n=opened.document["stored"]["n"] + 1), (), opened)
        if self.sends_slice:
            ask("POST", "/api/slices", {"X-PenguinSlicer-Group": "group-1"}, b"{}")
        return Done({"lines": [], "saw": plate["stored"]["n"]}, plate=(document(n=100), []))


@pytest.mark.parametrize("tool, times, sends, runs, kept", [
    ("add_parts", 3, False, 4, 100),          # made again on the newer plate, three times at most
    ("add_parts", 4, False, 4, None),
    ("slice_plate", 1, True, 1, None),        # a slice asked for is never asked for twice
    ("see_slice", 1, True, 2, 100),           # but see_slice sends again what was sent before
])
def test_a_plate_changed_meanwhile(make, tool, times, sends, runs, kept):
    case = make()
    case.ctx["claude_plates"].save("person-a", "p1", document(n=0))
    moving = case.engine.does[tool] = Moving(case, times, sends_slice=sends)
    case.engine.does["see_plate"] = lambda plate, **_: {"lines": [], "n": plate["stored"]["n"]}
    result = case.connected().call(tool, {"plate": "p1"})
    assert moving.runs == runs
    now = case.ctx["claude_plates"].open("person-a", "p1").document["stored"]["n"]
    if kept is None:
        assert error_of(result)["code"] == "claude.plate_changed"
        assert result["structuredContent"]["n"] == now == times     # the newer plate beside it
    else:
        assert now == kept and result["structuredContent"]["saw"] == times


def test_a_print_started_is_answered_though_the_plate_moved(make):
    case = make()
    case.ctx["claude_plates"].save("person-a", "p1", document(n=0))
    moving = case.engine.does["start_print"] = Moving(case, 1)
    result = case.connected().call("start_print", {"plate": "p1"})
    assert moving.runs == 1 and result["isError"] is False


def test_a_refused_call_leaves_the_plate_as_it_was(make):
    refused = Done(None, plate=(document(n=5), []), error={"code": "x", "message": "m", "remedy": "r"})
    case = make(engine=StandInEngine(add_parts=lambda **_: refused))
    case.ctx["claude_plates"].save("person-a", "p1", document(n=0))
    case.connected().call("add_parts", {"plate": "p1"})
    assert case.ctx["claude_plates"].open("person-a", "p1").document["stored"]["n"] == 0


# Waiting for a slice.

def test_a_slice_waited_for_is_answered_once_it_has_ended(make, monkeypatch):
    state = ["queued"]
    asked, asks = [], threading.Semaphore(0)
    real = claude_calls.acting.ask

    def ask(app, acting, method, path, headers, body=None):
        if not path.startswith("/api/slices/"):
            return real(app, acting, method, path, headers, body)
        asked.append((method, path, headers))
        asks.release()
        return 200, {}, json.dumps({"progress": {"state": state[0]}}).encode()

    monkeypatch.setattr(claude_calls.acting, "ask", ask)

    def see_slice(ask, **_):
        ask("GET", "/api/slices/j1", {"X-PenguinSlicer-Group": "group-1"}, b"")
        return Done({"lines": [], "slice": "j1", "state": state[0]},
                    wait={"for": "slice", "id": "j1", "seen": state[0]}
                    if state[0] in ("queued", "running") else None)

    case = make(engine=StandInEngine(see_slice=see_slice))
    case.ctx["claude_plates"].save("person-a", "p1", document())
    claude, given = case.connected(), []

    def call():
        given.append(claude.call("see_slice", {"plate": "p1", "wait": True})["structuredContent"])

    for moves in (True, False):
        state[0] = "queued"
        asked.clear()
        thread = threading.Thread(target=call)
        thread.start()
        asks.acquire()
        case.clock.wait_for_sleepers(1)
        if moves:
            state[0] = "running"                     # begun is not ended: the wait goes on
            case.clock.advance(2)
            asks.acquire()
            case.clock.wait_for_sleepers(1)
            state[0] = "done"
            case.clock.advance(2)
        else:                                        # the time is over, in steps of two seconds
            for _ in range(22):
                case.clock.advance(2)
                asks.acquire()
                case.clock.wait_for_sleepers(1)
            case.clock.advance(1)
        thread.join()
        while asks.acquire(blocking=False):
            pass
        assert given[-1]["state"] == state[0]
        assert asked[1] == ("GET", "/api/slices/j1", {"X-PenguinSlicer-Group": "group-1"})
    assert len(asked) == 25                          # the tool, 23 looks, and the tool again
    assert case.last()["slice"] == "j1"
    # a stop of the front server answers at once
    thread = threading.Thread(target=call)
    thread.start()
    case.clock.wait_for_sleepers(1)
    case.ctx["claude_mcp"].halt()
    thread.join()
    assert given[-1]["state"] == "queued"


def test_a_slice_that_fails_while_slice_plate_waits_is_told_and_not_submitted_again(make, monkeypatch):
    state, ran = ["running"], []

    def tool(name):
        def run(**_):
            ran.append(name)
            return Done({"lines": [], "slice": "j1", "state": state[0]}, wait={
                "for": "slice", "id": "j1", "seen": "running"} if state[0] == "running" else None)
        return run

    case = make(engine=StandInEngine(slice_plate=tool("slice_plate"), see_slice=tool("see_slice")))
    case.ctx["claude_plates"].save("person-a", "p1", document())
    claude, given = case.connected(), []
    monkeypatch.setattr(claude_calls.acting, "ask", lambda *_, **__: (
        200, {}, json.dumps({"progress": {"state": state[0]}}).encode()))
    thread = threading.Thread(target=lambda: given.append(
        claude.call("slice_plate", {"plate": "p1"})["structuredContent"]))
    thread.start()
    case.clock.wait_for_sleepers(1)
    state[0] = "failed"
    case.clock.advance(2)
    thread.join()
    assert given[0]["state"] == "failed" and ran == ["slice_plate", "see_slice"]


# The words.

def test_every_sentence_of_claudes_codes_follows_the_rules_of_the_error_report():
    texts = []
    for entry in CLAUDE_REPORTS.values():
        for words in (entry, *entry.get("cases", {}).values()):
            texts += [words[name] for name in ("message", "remedy") if name in words]
    assert len(texts) >= 24
    for text in texts:
        for pattern in (words_check.NEVER_READ_RE, words_check.NOT_THE_CONNECTORS_WORDS_RE,
                        words_check.RETIRED_PHRASES_RE, words_check.CONTRACTION_RE,
                        words_check.GROUP_RE, words_check.QUOTED_RE, re.compile(r"\bplate\b", re.I)):
            assert not pattern.search(text), text
