"""The calls of a part: 4 the first time in an element, 1 after, a kept list asked again once
for a part it lacks, and what is kept forgotten after its ten minutes (README-details.md,
"A pick into a part"; the design's "Calls for each part")."""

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
    assert post_pick(client, body).get_json()["code"] == "onshape.pick_unreadable"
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


def test_what_one_user_asked_is_not_given_to_another(app, client, onshape):
    post_pick(client)
    onshape.user = {**onshape.user, "id": "5f1e0c2a9b3d4e6f7a8b9c0e", "name": "Sam"}
    other = signed_in(app, onshape)
    assert post_pick(other).status_code == 200
    assert steps(onshape) == ["kind", "parts", "units", "export", "download"]
