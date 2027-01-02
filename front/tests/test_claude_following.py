"""Following a print for Claude: nothing is said until there is news, the news is said once and stays,
and any front server answers for it. A Claude that cannot be answered later is held instead."""

import threading

import pytest

from claude_case import Case, StandInEngine
from claude_helpers import BEN
from claude_standin import RpcError
from penguin_front import claude_following
from penguin_front.claude_engine import Done


def printing(**more):
    return {"lines": [{"kind": "ok", "text": "Printing, layer 3 of 90."}], "print": "d1",
            "state": "printing", "needs_person": False, "warning": None, "ending": None,
            "stale": False, **more}


WARNED = printing(needs_person=True, warning={"id": "w1"})
ENDED = printing(state="finished", ending={"how": "finished"})


class Printer:
    """What `see_print` says of the print now, or the refusal it meets."""

    def __init__(self):
        self.now, self.error = printing(), None

    def __call__(self, input, **_):
        if self.error is not None:
            return Done(None, error=self.error)
        waits = input.get("until") == "news" and not self.now["ending"]
        return Done(dict(self.now),
                    wait={"for": "print", "id": "d1", "seen": None} if waits else None)


@pytest.fixture
def printer():
    return Printer()


@pytest.fixture
def case(tmp_path, printer):
    made = Case(tmp_path, engine=StandInEngine(see_print=printer))
    yield made
    made.close()


def follow(claude):
    task = claude.call("see_print", {"print": "d1", "until": "news"})
    assert (task["resultType"], task["status"]) == ("task", "working")
    return task


def test_the_end_of_a_print_is_told_once_it_comes_and_then_always(case, printer):
    claude = case.connected()
    task = follow(claude)
    assert task["statusMessage"] == "Printing, layer 3 of 90."
    assert (task["pollIntervalMs"], task["ttlMs"]) == (30_000, 7 * 86_400_000)
    waits = []

    def pause(seconds):
        waits.append(seconds)
        case.clock.advance(seconds)
        if len(waits) == 3:
            printer.now = ENDED

    over = claude.follow(task, pause)
    assert waits == [30, 30, 30] and over["resultType"] == "complete"
    assert over["status"] == "completed"
    assert over["result"]["structuredContent"]["ending"] == {"how": "finished"}
    printer.now = printing()                         # the answer is kept: nothing is read again
    assert claude.ask("tasks/get", {"taskId": task["taskId"]})["result"] == over["result"]
    assert case.log.events("claude_tool_call")[1]["outcome"] == "task"


@pytest.mark.parametrize("seen, now, news", [
    (printing(), printing(layer=9), False),
    (printing(), WARNED, True),
    (WARNED, WARNED, False),
    (WARNED, printing(needs_person=True, warning={"id": "w2"}), True),
    (WARNED, printing(), True),                      # answered: the need is over
    (printing(), ENDED, True),
    (printing(), {**WARNED, "stale": True}, False),  # from before the printer fell silent
])
def test_what_is_news(seen, now, news):
    assert claude_following.is_news(claude_following.seen_of(seen), now) is news


def test_something_that_does_not_answer_is_no_news_and_a_print_that_is_gone_is(case, printer):
    claude = case.connected()
    task = follow(claude)
    ask = lambda: claude.ask("tasks/get", {"taskId": task["taskId"]})  # noqa: E731
    printer.error = {"code": "front.state_bucket_unreachable", "message": "m", "remedy": "r",
                     "retryable": True}
    assert ask()["status"] == "working"
    printer.error = {"code": "claude.not_found", "message": "m", "remedy": "r", "retryable": False}
    over = ask()
    assert over["status"] == "completed" and over["result"]["isError"] is True


def test_a_following_is_ended_by_claude(case):
    claude = case.connected()
    task = follow(claude)
    assert claude.ask("tasks/cancel", {"taskId": task["taskId"]})["resultType"] == "complete"
    assert claude.ask("tasks/get", {"taskId": task["taskId"]})["status"] == "cancelled"
    assert claude.ask("tasks/update", {"taskId": task["taskId"], "inputResponses": {}})[
        "resultType"] == "complete"


def test_a_following_of_another_or_none_or_too_old_is_not_found(case):
    claude = case.connected()
    task = follow(claude)
    case.clock.advance(60)

    def refused(who, method, id):
        with pytest.raises(RpcError) as caught:
            who.ask(method, {"taskId": id})
        assert caught.value.code == -32602

    other = case.connected(BEN)
    for method in ("tasks/get", "tasks/cancel"):
        refused(other, method, task["taskId"])
        for id in ("follow.none", "follow.../x", "up_1"):
            refused(claude, method, id)
    assert claude.ask("tasks/get", {"taskId": task["taskId"]})["status"] == "working"
    case.clock.advance(claude_following.TTL_S)
    refused(claude, "tasks/get", task["taskId"])


def test_a_claude_that_cannot_be_answered_later_is_held_for_the_news(case, printer):
    claude, came = case.connected(extensions={}), []
    thread = threading.Thread(target=lambda: came.append(
        claude.call("see_print", {"print": "d1", "until": "news"})))
    thread.start()
    case.clock.wait_for_sleepers(1)
    printer.now = WARNED
    case.clock.advance(2)
    thread.join()
    assert came[0]["resultType"] == "complete"
    assert came[0]["structuredContent"]["warning"] == {"id": "w1"}
    assert case.ctx["state_bucket"].list(claude_following.PREFIX) == []


def test_a_print_already_over_is_answered_at_once(case, printer):
    printer.now = ENDED
    result = case.connected().call("see_print", {"print": "d1", "until": "news"})
    assert result["structuredContent"]["ending"] == {"how": "finished"}


def test_two_answers_at_once_leave_one(case):
    followings = case.ctx["claude_followings"]
    following, _record = followings.begin("person-a", "d1", {"needs_person": False, "warning": None})
    assert followings.answer("person-a", following, {"n": 1})["answer"] == {"n": 1}
    assert followings.answer("person-a", following, {"n": 2})["answer"] == {"n": 1}
    assert "cancelled" not in followings.cancel("person-a", following)
