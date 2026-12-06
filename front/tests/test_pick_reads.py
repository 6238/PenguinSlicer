"""One pick, one read, however many requests carry it (README-details.md, "A pick into a
part"; contracts/onshape-front-server.md, "Still reading"): every `POST /api/onshape/parts`
answers within `PICK_ANSWER_WITHIN_S` (90 s, under Cloudflare's 100 s for a request that has
sent no byte); a pick still being read then answers `onshape.still_reading`, and the page's
repeat of the same pick (the same user, page id, message id and pick number) joins the read
under way rather than starting another, so a failing bill of materials is tried five times
for one click, never more."""

import threading

from panel_helpers import pick_body, post_pick
from pick_fixtures import *  # noqa: F403 - the fixtures
from penguin_front import picks

LINKED = ["MLinkedAssembly01", "MLinkedGusset0000001"]


def assembly(pick_number=2):
    body = pick_body("pick-request-assembly.json", pick_number=pick_number)
    body["pick"]["occurrencePath"] = LINKED
    return body


def steps(onshape):
    return [r["step"] for r in onshape.requests]


def in_thread(client, body):
    """A request made in a thread of its own: (the thread, a list that will hold its answer)."""
    answers = []
    thread = threading.Thread(target=lambda: answers.append(post_pick(client, body)))
    thread.start()
    return thread, answers


def test_a_pick_still_read_after_90_s_answers_still_reading_and_its_repeat_joins_the_read(
        client, onshape, clock, log):
    onshape.definition_fails = True
    held = threading.Event()
    reached = threading.Event()

    def hold():
        reached.set()
        held.wait(30)  # hang guard only: the test releases it

    onshape.on_call["bom"] = hold
    thread, answers = in_thread(client, assembly())
    assert reached.wait(30)
    clock.wait_for_sleepers(1)                # the request waits on its read
    clock.advance(picks.PICK_ANSWER_WITHIN_S)
    thread.join(30)
    report = answers[0].get_json()
    assert (answers[0].status_code, report["code"]) == (503, "onshape.still_reading")
    assert report["retryable"] is True
    # the page sends the same pick again: it joins the read, which then ends with the part
    again, answers = in_thread(client, assembly())
    clock.wait_for_sleepers(1)
    held.set()
    again.join(30)
    assert answers[0].status_code == 200, answers[0].get_json()
    assert steps(onshape).count("bom") == 1 and steps(onshape).count("definition") == 1
    assert len(log.events("pick")) == 1


def test_a_read_that_ended_while_no_request_waited_is_handed_to_the_next_repeat_once(
        client, onshape, clock, log):
    held = threading.Event()
    reached = threading.Event()

    def hold():
        reached.set()
        held.wait(30)  # hang guard only: the test releases it

    # only a pick on the second route outlives 90 s: any other ends within its 60
    onshape.definition_fails = True
    onshape.on_call["bom"] = hold
    thread, answers = in_thread(client, assembly())
    assert reached.wait(30)
    clock.wait_for_sleepers(1)
    clock.advance(picks.PICK_ANSWER_WITHIN_S)
    thread.join(30)
    assert answers[0].get_json()["code"] == "onshape.still_reading"
    del onshape.on_call["bom"]
    held.set()
    log.wait_for("pick")                      # the read ended, its answer not yet taken
    onshape.requests.clear()
    again = post_pick(client, assembly())
    assert again.status_code == 200 and onshape.requests == []
    # taken once: the same pick sent again after that is a new click of the same part
    assert post_pick(client, assembly()).status_code == 200
    assert "export" in steps(onshape)


def test_another_pick_number_is_its_own_read(client, onshape):
    assert post_pick(client, pick_body(pick_number=2)).status_code == 200
    onshape.requests.clear()
    assert post_pick(client, pick_body(pick_number=3)).status_code == 200
    assert "export" in steps(onshape)
