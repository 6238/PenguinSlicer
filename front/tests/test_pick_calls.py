"""The calls of a part: 4 the first time in an element, 1 after, a kept list asked again once
for a part it lacks, and what is kept forgotten after its ten minutes (README-details.md,
"A pick into a part"; the design's "Calls for each part")."""

import pytest

from panel_helpers import pick_body, post_pick, signed_in
from penguin_front.picks import KEPT_S
from pick_fixtures import *  # noqa: F403 - the fixtures


def steps(onshape):
    return [r["step"] for r in onshape.requests]


def assembly():
    return pick_body("pick-request-assembly.json")


def test_the_first_part_of_a_part_studio_costs_four_calls_and_each_further_one(client,
                                                                            onshape, log):
    assert post_pick(client).status_code == 200
    # 4, and the download after the export's redirect, counted apart.
    assert steps(onshape) == ["kind", "parts", "units", "export", "download"]
    onshape.requests.clear()
    assert post_pick(client).status_code == 200
    assert steps(onshape) == ["export", "download"]
    first, second = log.events("pick")
    assert (first["calls"], first["kept"]) == (5, [])
    assert (second["calls"], second["kept"]) == (2, ["kind", "parts", "units"])


def test_the_first_part_of_an_assembly_costs_four_calls(client, onshape):
    assert post_pick(client, assembly()).status_code == 200
    assert steps(onshape) == ["kind", "definition", "units", "export", "download"]
    onshape.requests.clear()
    assert post_pick(client, assembly()).status_code == 200
    assert steps(onshape) == ["export", "download"]


def test_a_part_not_in_a_kept_list_asks_for_the_list_again_once(client, onshape, log):
    post_pick(client)
    onshape.requests.clear()
    onshape.parts = onshape.parts + [{"partId": "JNW", "name": "New Part",
                                      "bodyType": "solid"}]
    body = pick_body()
    body["pick"]["partId"] = "JNW"
    answer = post_pick(client, body)
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "New%20Part"
    assert steps(onshape) == ["parts", "export", "download"]
    assert log.events("pick")[-1]["kept"] == ["kind", "units"]


def test_a_part_missing_from_a_list_asked_again_is_unreadable_after_one_more_call(client,
                                                                                onshape):
    post_pick(client)
    onshape.requests.clear()
    body = pick_body()
    body["pick"]["partId"] = "NOPE"
    assert post_pick(client, body).get_json()["code"] == "onshape.pick_unreadable"
    assert steps(onshape) == ["parts"]


def test_a_path_not_in_a_kept_definition_asks_for_it_again_once(client, onshape):
    post_pick(client, assembly())
    onshape.requests.clear()
    body = assembly()
    body["pick"]["occurrencePath"] = ["MNewInstance"]
    assert post_pick(client, body).get_json()["code"] == "onshape.path_not_followed"
    assert steps(onshape) == ["definition"]


def test_after_ten_minutes_the_lists_and_units_are_asked_again_and_the_kind_is_kept(
        client, onshape, clock):
    post_pick(client)
    onshape.requests.clear()
    clock.advance(KEPT_S)
    post_pick(client)
    assert steps(onshape) == ["parts", "units", "export", "download"]


def test_at_most_256_answers_of_a_kind_are_kept_the_oldest_dropped(clock):
    from penguin_front.picks import KEPT_ENTRIES, Memory

    memory = Memory(clock)
    for n in range(KEPT_ENTRIES + 1):
        memory.put("parts", n, [n])
    assert memory.get("parts", 0) is None and memory.get("parts", 1) == [1]
    assert memory.get("parts", KEPT_ENTRIES) == [KEPT_ENTRIES]


def test_picks_at_once_share_one_call_of_the_same_answer(clock):
    # Parts fetched several at a time: while one pick asks Onshape for an answer, another
    # asking for the same answer waits and reads what the first kept; a failed fetch leaves
    # nothing kept, and the next to ask fetches.
    import threading

    from penguin_front.picks import Memory

    memory = Memory(clock)
    calls, release, started = [], threading.Event(), threading.Event()

    def fetch():
        calls.append(1)
        started.set()
        release.wait(30)  # hang guard only: the test releases it
        memory.put("bom", "k", {"rows": []}, 10)
        return {"rows": []}

    results = []
    first = threading.Thread(target=lambda: results.append(memory.shared("bom", "k", fetch)))
    first.start()
    assert started.wait(30)
    second = threading.Thread(target=lambda: results.append(memory.shared("bom", "k", fetch)))
    second.start()
    release.set()
    first.join(30)
    second.join(30)
    assert len(calls) == 1
    assert sorted(kept for _value, kept in results) == [False, True]

    def failing():
        raise RuntimeError("no answer")
    with pytest.raises(RuntimeError):
        memory.shared("parts", "p", failing)
    assert memory.shared("parts", "p", lambda: "asked again") == ("asked again", False)


def test_a_shared_read_that_fails_fails_its_waiters_too_with_one_call(clock):
    # three picks at once with a failing answer: its tries are counted once, not once a pick
    import threading

    from penguin_front.picks import Memory

    memory = Memory(clock)
    calls, release, started = [], threading.Event(), threading.Event()

    def failing():
        calls.append(1)
        started.set()
        release.wait(30)  # hang guard only: the test releases it
        raise RuntimeError("the bill of materials gave no answer in 5 tries")

    outcomes = []

    def pick():
        try:
            outcomes.append(memory.shared("bom", "k", failing))
        except RuntimeError as exc:
            outcomes.append(str(exc))

    first = threading.Thread(target=pick)
    first.start()
    assert started.wait(30)
    waiters = [threading.Thread(target=pick) for _ in range(2)]
    for waiter in waiters:
        waiter.start()
    assert memory.waiting("bom", "k", 2, 30)
    release.set()
    for thread in [first, *waiters]:
        thread.join(30)
    assert len(calls) == 1
    assert outcomes == ["the bill of materials gave no answer in 5 tries"] * 3


def test_a_shared_value_not_kept_is_handed_to_its_waiters(clock):
    # the units: a failed read gives millimetres and keeps nothing, and a pick waiting on it
    # takes the same answer rather than asking again
    import threading

    from penguin_front.picks import Memory

    memory = Memory(clock)
    calls, release, started = [], threading.Event(), threading.Event()

    def units():
        calls.append(1)
        started.set()
        release.wait(30)  # hang guard only
        return ("mm", "failed")

    outcomes = []
    first = threading.Thread(target=lambda: outcomes.append(memory.shared("units", "k", units)))
    first.start()
    assert started.wait(30)
    second = threading.Thread(target=lambda: outcomes.append(memory.shared("units", "k", units)))
    second.start()
    assert memory.waiting("units", "k", 1, 30)
    release.set()
    first.join(30)
    second.join(30)
    assert len(calls) == 1
    assert sorted(outcomes) == [(("mm", "failed"), False), (("mm", "failed"), True)]


def test_answers_past_their_ten_minutes_are_dropped_at_the_next_keeping(clock):
    # An entry no one reads again is not kept until 256 newer push it out.
    from penguin_front.picks import Memory

    memory = Memory(clock)
    memory.put("parts", "a", [1], size=10)
    memory.put("kind", "k", "PARTSTUDIO")
    clock.advance(KEPT_S)
    memory.put("parts", "b", [2], size=10)
    assert memory.held("parts") == (1, 10)
    assert memory.held("kind") == (1, 0)


def test_the_answers_of_a_kind_are_bounded_by_their_bytes_the_oldest_dropped(clock):
    from penguin_front.picks import KEPT_BYTES, Memory

    memory = Memory(clock)
    third = KEPT_BYTES // 3
    for key in "abcd":
        memory.put("definition", key, [key], size=third)
    assert memory.get("definition", "a") is None
    assert memory.held("definition") == (3, 3 * third)
    memory.put("definition", "huge", ["x"], size=KEPT_BYTES + 1)
    assert memory.get("definition", "huge") is None
    assert memory.held("definition") == (3, 3 * third)


def test_a_json_answer_past_its_limit_is_unreadable_and_not_read_whole(client, onshape, log,
                                                                      monkeypatch):
    from penguin_front import onshape as onshape_module

    monkeypatch.setattr(onshape_module, "MAX_JSON_BYTES", 200)
    onshape.parts = onshape.parts + [{"partId": f"P{n}", "name": "N" * 100,
                                      "bodyType": "solid"} for n in range(50)]
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.pick_unreadable"
    assert "200 bytes" in report["detail"]
    [parts] = [a for a in log.events("onshape_answer") if a["step"] == "parts"]
    assert parts["cut"] is True and parts["bytes"] == 201


def test_what_one_user_asked_is_not_given_to_another(app, client, onshape):
    post_pick(client)
    onshape.user = {**onshape.user, "id": "5f1e0c2a9b3d4e6f7a8b9c0e", "name": "Sam"}
    other = signed_in(app, onshape)
    assert post_pick(other).status_code == 200
    assert steps(onshape) == ["kind", "parts", "units", "export", "download"]


@pytest.mark.parametrize("step, status", [("kind", 500), ("parts", 503), ("export", 502),
                                          ("download", 500)])
def test_an_onshape_5xx_is_a_failure_of_that_call_made_once_per_request(client, onshape,
                                                                       step, status):
    # The tries are the page's (three): one request makes the failing call once.
    onshape.plan(step, status, {"message": "An internal error has occurred"})
    answer = post_pick(client)
    assert (answer.status_code, answer.get_json()["code"]) == (503, "onshape.unreachable")
    assert steps(onshape).count(step) == 1


def test_a_part_id_with_a_slash_is_read_and_sent_escaped(client, onshape):
    # SEEN Mon 2026-12-21: a click on a part of a configured Part Studio carried
    # selectionId "J/D"; the export's address must carry it as one segment.
    onshape.parts = onshape.parts + [{"partId": "J/D", "name": "Slashed",
                                      "bodyType": "solid"}]
    body = pick_body()
    body["pick"] = {"selectionType": "BODY", "selectionId": "J/D",
                    "workspaceMicroversionId": "6cb878604ce2ec295cce48ff"}
    answer = post_pick(client, body)
    assert answer.status_code == 200, answer.get_json()
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "Slashed"
