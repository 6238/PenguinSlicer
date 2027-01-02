"""Files for Claude's tools: an upload address and its one PUT, the file exchange with its states, a
file Claude names being its person's alone, and the address of a sliced file."""

import json
import threading

import pytest

from claude_case import Case, StandInEngine, document
from claude_helpers import BEN
from claude_standin import FILES, REFUSED_BY_WORKSPACE, RpcError, file_argument
from penguin_front import claude_files, server
from sliced_helpers import FILE, JOB, write_stored

STL = b"solid hook" * 50


@pytest.fixture
def case(tmp_path):
    made = Case(tmp_path, PENGUIN_CLAUDE_FILES="on", engine=StandInEngine(
        add_parts=lambda files, **_: {"lines": [], "files": [[n, d, len(b)] for n, d, b in files]}))
    made.engine.does["import_slicer_files"] = made.engine.does["add_parts"]
    made.ctx["claude_plates"].save("person-a", "p1", document())
    yield made
    made.close()


def whats(case):
    return [line["what"] for line in case.log.events("claude_file")]


def code_of(result):
    assert result["isError"], result
    return result["structuredContent"]["error"]["code"]


def put(case, address, data=STL):
    claude = case.connected()
    status, body = claude.send_file(address, data)
    return status, json.loads(body)


# Route 1.

def test_a_file_sent_to_an_address_is_taken_by_the_tool_as_often_as_it_is_named(case):
    claude = case.connected()
    upload = claude.add_file("hook.stl", STL)
    for _ in range(2):
        result = claude.call("add_parts", {"plate": "p1", "upload": upload})
        [[name, _digest, size]] = result["structuredContent"]["files"]
        assert (name, size) == ("hook.stl", len(STL))
    several = claude.call("import_slicer_files", {"uploads": [upload, claude.add_file("b.json", b"{}")]})
    assert [f[0] for f in several["structuredContent"]["files"]] == ["hook.stl", "b.json"]
    arrived = [line for line in case.log.events("claude_file") if line["what"] == "arrived"][0]
    assert (arrived["upload"], arrived["route"], arrived["bytes"]) == (upload, "address", len(STL))


def test_the_answer_to_make_upload_address_says_all_claude_needs(case):
    made = case.connected().call("make_upload_address", {"file_name": "hook.stl"})["structuredContent"]
    assert made["method"] == "PUT" and made["max_bytes"] == 7_864_320
    assert made["good_until"] == "2026-11-27T14:44:05-08:00"
    assert "403" in made["if_refused"] and "127.0.0.1" in made["if_refused"]


def test_a_workspace_that_may_not_reach_the_address_leaves_its_upload_empty(case):
    claude = case.connected(workspace_reaches=False)
    made = claude.call("make_upload_address", {"file_name": "a.stl"})["structuredContent"]
    assert claude.send_file(made["address"], STL) == REFUSED_BY_WORKSPACE
    assert code_of(claude.call("add_parts", {"plate": "p1", "upload": made["upload"]})) \
        == "claude.no_upload"
    assert whats(case) == ["address_made"]


def test_an_address_takes_one_file_and_for_half_an_hour(case):
    files = case.ctx["claude_files"]
    _upload, address, _until = files.make("person-a", "a.stl")
    _late, late, _until = files.make("person-a", "b.stl")
    assert put(case, address)[0] == 201
    status, report = put(case, address, b"another")
    assert (status, report["code"]) == (409, "claude.no_upload") and "already" in report["message"]
    case.clock.advance(claude_files.GOOD_S)
    status, report = put(case, late)
    assert (status, report["code"]) == (410, "claude.no_upload")
    assert put(case, case.base + "/claude/files/made-up")[0] == 404


def test_a_file_too_large_is_refused_by_the_address_and_by_the_web_server_alike(case):
    upload, address, _until = case.ctx["claude_files"].make("person-a", "a.stl")
    status, report = put(case, address, b"x" * (claude_files.MAX_BYTES + 1))
    assert status == 413 and "7.5 MB" in report["message"]
    at_the_door = server.large_body_refusal("PUT", "/claude/files/abc", claude_files.MAX_BYTES + 1)
    assert at_the_door == (413, report | {"detail": at_the_door[1]["detail"]})
    # nothing was stored: the address still takes a file
    assert put(case, address, b"x" * claude_files.MAX_BYTES)[0] == 201
    assert case.ctx["claude_files"].taken("person-a", upload)[0] == "a.stl"


def test_an_upload_past_its_hour_is_no_upload(case):
    claude = case.connected()
    upload = claude.add_file("a.stl", STL)
    case.clock.advance(claude_files.KEPT_S)
    assert code_of(claude.call("add_parts", {"plate": "p1", "upload": upload})) == "claude.no_upload"


@pytest.mark.parametrize("upload", ["up_0000000000000000", "../users/person-a", "", 7, None, "ü"])
def test_an_upload_that_is_none_is_no_upload(case, upload):
    result = case.connected().call("add_parts", {"plate": "p1", "upload": upload})
    assert code_of(result) == "claude.no_upload" and case.engine.calls == []


def test_no_line_holds_an_address_however_it_is_spelled(case):
    address = case.ctx["claude_files"].make("person-a", "a.stl")[1]
    secret = address.rsplit("/", 1)[1]
    client = case.app.test_client()
    for path, method in ((f"/claude/files/{secret}", "POST"), (f"/claude//files/{secret}", "PUT"),
                         (f"/claude/%66iles/{secret}", "DELETE"), (f"/claude/files/{secret}/", "PUT")):
        answer = client.open(path, method=method)
        assert answer.status_code == 404 and secret not in answer.get_data(as_text=True)
    assert secret not in json.dumps(case.log.lines)


# Route 2.

def with_file(data=STL, name="hook.stl"):
    return {"plate": "p1", "file": file_argument(name, data)}


def test_a_file_named_in_the_call_is_sent_and_the_same_call_runs_the_tool(case):
    claude = case.connected(first_call_twice=True)
    result = claude.call("add_parts", with_file(), {"file-1": STL})
    [[name, _digest, size]] = result["structuredContent"]["files"]
    assert (name, size) == ("hook.stl", len(STL)) and len(case.engine.calls) == 1
    assert whats(case) == ["address_made", "address_made", "arrived"]
    assert case.log.events("claude_file")[-1]["route"] == "with_call"


def asked_for(claude, arguments, tool="add_parts"):
    answer = claude.ask("tools/call", {"name": tool, "arguments": arguments})
    assert answer["resultType"] == "input_required"
    targets = answer["_meta"][FILES]["uploads"]
    assert all(t["credentials"] == "omit" and t["url"].startswith(claude.base) for t in targets)
    return answer["requestState"], targets


def again(claude, arguments, state, tool="add_parts"):
    return claude.ask("tools/call", {"name": tool, "arguments": arguments, "requestState": state})


def test_a_state_is_good_for_its_call_its_person_its_hour_and_once(case):
    claude, other = case.connected(), case.connected(BEN)
    arguments = with_file()
    state, [target] = asked_for(claude, arguments)
    assert claude.send_file(target["url"], STL)[0] == 201
    for who, tool, given, with_state in (
            (claude, "add_parts", {**arguments, "plate": "p2"}, state),
            (claude, "add_parts", with_file(STL + b"!"), state),
            (claude, "import_slicer_files", {"files": [arguments["file"]]}, state),
            (other, "add_parts", arguments, state), (claude, "add_parts", arguments, state[:-1] + "x")):
        with pytest.raises(RpcError) as caught:
            again(who, given, with_state, tool)
        assert caught.value.code == -32602
    assert case.engine.calls == []
    # the order of the members is no difference
    reordered = {"file": dict(reversed(arguments["file"].items())), "plate": "p1"}
    assert again(claude, reordered, state)["isError"] is False
    with pytest.raises(RpcError) as caught:
        again(claude, arguments, state)
    assert caught.value.code == -32602 and len(case.engine.calls) == 1
    late, [target] = asked_for(claude, arguments)
    claude.send_file(target["url"], STL)
    case.clock.advance(claude_files.KEPT_S)
    with pytest.raises(RpcError):
        again(claude, arguments, late)


def test_two_copies_of_the_second_call_run_the_tool_once(case, monkeypatch):
    claude = case.connected()
    state, [target] = asked_for(claude, with_file())
    claude.send_file(target["url"], STL)
    both, real = threading.Barrier(2), claude_files.write_record

    def write(bucket, name, kind, record, **condition):
        if record.get("call", {}).get("used"):
            both.wait()                              # each has read the state as unused
        return real(bucket, name, kind, record, **condition)

    monkeypatch.setattr(claude_files, "write_record", write)
    came = []

    def call():
        try:
            came.append(case.ctx["claude_files"].finish("person-a", "add_parts", with_file(), state))
        except claude_files.BadState:
            came.append(None)

    threads = [threading.Thread(target=call) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(one is None for one in came) == [False, True]


def test_a_file_that_did_not_arrive_as_announced_runs_nothing(case):
    claude = case.connected(loses_uploads=True)
    assert code_of(claude.call("add_parts", with_file(), {"file-1": STL})) == "claude.no_upload"
    for sent in (STL[:-1], STL[:-1] + b"?"):         # another size, and the same size changed
        state, [target] = asked_for(claude, with_file())
        claude.send_file(target["url"], sent)
        refused = again(claude, with_file(), state)
        assert "not the one Claude announced" in refused["structuredContent"]["error"]["message"]
    assert case.engine.calls == []


def test_several_files_are_given_longer(case):
    claude = case.connected()
    files = [file_argument("a.json", b"{}", id="1"), file_argument("b.json", b"[]", id="2")]
    state, targets = asked_for(claude, {"files": files}, "import_slicer_files")
    case.clock.advance(claude_files.GOOD_SEVERAL_S - 1)
    for target, data in zip(targets, (b"{}", b"[]")):
        assert claude.send_file(target["url"], data)[0] == 201
    case.clock.advance(claude_files.KEPT_SEVERAL_S - claude_files.GOOD_SEVERAL_S)
    result = again(claude, {"files": files}, state, "import_slicer_files")
    assert [f[0] for f in result["structuredContent"]["files"]] == ["a.json", "b.json"]


def test_what_cannot_be_taken_is_said_before_any_file_is_sent(case):
    claude = case.connected()
    large = {"plate": "p1", "file": {**file_argument("a.stl", STL), "size": claude_files.MAX_BYTES + 1}}
    assert "7.5 MB" in claude.call("add_parts", large)["structuredContent"]["error"]["message"]
    assert code_of(claude.call("add_parts", {**with_file(), "plate": "p9"})) == "claude.not_found"
    same = file_argument("a", b"1", id="1")
    for bad in ({"files": [same, same]}, {"files": [{**same, "data": "MQ=="}]}, {"files": ["x"]},
                {"files": [{**same, "digest": None}]}, {"files": [{**same, "size": "1"}]}):
        with pytest.raises(RpcError) as caught:
            claude.call("import_slicer_files", bad)
        assert caught.value.code == -32602
    assert whats(case) == ["refused"]


def test_a_claude_that_cannot_send_files_is_told_of_the_other_way(case):
    for extensions in ({}, {FILES: {"download": {}}}, {FILES: {"upload": {}, "revision": 9}}):
        with pytest.raises(RpcError) as caught:
            case.connected(extensions=extensions).call("add_parts", with_file())
        error = caught.value
        assert (error.status, error.code) == (400, -32021) and "make_upload_address" in error.message
        assert error.data == {"requiredCapabilities": {"extensions": {FILES: {"upload": {}}}}}


def test_without_the_setting_no_tool_takes_a_file_with_its_call(case, tmp_path):
    assert FILES in case.connected().discover()["capabilities"]["extensions"]
    assert "file" in case.connected().tools()["add_parts"]["inputSchema"]["properties"]
    off = Case(tmp_path / "off")
    try:
        claude = off.connected()
        assert FILES not in claude.discover()["capabilities"]["extensions"]
        tools = claude.tools()
        assert set(tools["add_parts"]["inputSchema"]["properties"]) == {"plate", "upload"}
        assert set(tools["import_slicer_files"]["inputSchema"]["properties"]) == {"uploads"}
        with pytest.raises(RpcError) as caught:
            claude.call("add_parts", with_file())
        assert caught.value.code == -32602 and "make_upload_address" in caught.value.message
    finally:
        off.close()


# A sliced file.

def test_a_finished_slice_is_fetched_from_its_address_for_twenty_minutes(case):
    write_stored(case.ctx["state_bucket"], user="person-a")
    case.engine.does["see_slice"] = lambda ask, **_: (
        ask("GET", f"/api/slices/{JOB}", {"X-PenguinSlicer-Group": "group-1"}, b""),
        {"lines": [], "slice": JOB, "state": "done"})[1]
    claude = case.connected()
    asked = claude.call("see_slice", {"plate": "p1", "download": True})["structuredContent"]
    status, _headers, body = claude.send("GET", asked["download_address"], {}, None)
    assert (status, body) == (200, FILE)
    assert "download_address" not in claude.call("see_slice", {"plate": "p1"})["structuredContent"]
    case.clock.advance(claude_files.DOWNLOAD_S)
    assert claude.send("GET", asked["download_address"], {}, None)[0] == 410
    # an upload's address gives nothing, and a sliced file's takes nothing
    upload = case.ctx["claude_files"].make("person-a", "a.stl")[1]
    assert claude.send("GET", upload, {}, None)[0] == 404
    assert claude.send_file(asked["download_address"], STL)[0] == 404
