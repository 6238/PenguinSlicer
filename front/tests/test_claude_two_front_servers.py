"""Two front servers on one state bucket, as during a deploy: what Claude began at one goes on at the
other, since nothing of it is in either's memory."""

import pytest

from claude_case import Case, StandInEngine, document
from claude_standin import FILES, file_argument, in_process
from penguin_front.claude_engine import Done

STL = b"solid hook"
RUNNING = {"lines": [{"kind": "ok", "text": "Printing."}], "print": "d1", "needs_person": False,
           "warning": None, "ending": None}


@pytest.fixture
def two(tmp_path):
    def engine():
        return StandInEngine(
            add_parts=lambda files, plate, **_: Done({"lines": [], "files": [f[0] for f in files]},
                                                     plate=(document(parts=[{"name": "Hook"}]), [])),
            see_print=lambda input, **_: Done(RUNNING, wait={"for": "print", "id": "d1", "seen": None}
                                              if input.get("until") == "news" else None))

    first = Case(tmp_path, engine=engine(), PENGUIN_CLAUDE_FILES="on")
    second = Case(tmp_path, engine=engine(), clock=first.clock, PENGUIN_CLAUDE_FILES="on")
    yield first, second
    first.close()
    second.close()


def test_what_was_begun_at_one_goes_on_at_the_other(two):
    first, second = two
    claude = first.connected()
    first.ctx["claude_plates"].save("person-a", "p1", document())
    upload = claude.call("make_upload_address", {"file_name": "hook.stl"})["structuredContent"]
    arguments = {"plate": "p1", "file": file_argument("hook.stl", STL)}
    asked = claude.ask("tools/call", {"name": "add_parts", "arguments": arguments})
    following = claude.call("see_print", {"print": "d1", "until": "news"})

    claude.send = in_process(second.app)
    assert claude.send_file(upload["address"], STL)[0] == 201
    added = claude.call("add_parts", {"plate": "p1", "upload": upload["upload"]})
    assert added["structuredContent"]["files"] == ["hook.stl"]
    [target] = asked["_meta"][FILES]["uploads"]
    assert claude.send_file(target["url"], STL)[0] == 201
    again = claude.ask("tools/call", {"name": "add_parts", "arguments": arguments,
                                      "requestState": asked["requestState"]})
    assert again["structuredContent"]["files"] == ["hook.stl"]
    assert claude.ask("tasks/get", {"taskId": following["taskId"]})["status"] == "working"
    claude.renew()

    claude.send = in_process(first.app)              # and what the second wrote, the first reads
    [plate] = claude.call("see_plate")["structuredContent"]["plates"]
    assert plate["parts"] == ["Hook"]
