"""The second route's waits, tries and memory (README-details.md, "A pick into a part"; the
fixes after the second use in real Onshape, Sun 2026-12-06): the bill of materials waits
`BOM_TIMEOUT_S` and is tried `BOM_TRIES` times on the retry policy's waits, its tries spent
being `onshape.took_too_long`; a sub-assembly's definition waits `SUB_DEFINITION_TIMEOUT_S`,
and its no-answer is `onshape.unreachable`, which the page tries again; a definition that
answered `5xx` is remembered for the element at its microversion, so that the next pick goes
straight to the second route."""

import pytest

from panel_helpers import pick_body, post_pick, post_pick_to_its_end
from pick_fixtures import *  # noqa: F403 - the fixtures
from penguin_front import picks, retrying

LINKED = ["MLinkedAssembly01", "MLinkedGusset0000001"]
MICROVERSION = "5f0c2a9e1b7d4c3a8e6f00a1"


def steps(onshape):
    return [r["step"] for r in onshape.requests]


def assembly(path=LINKED, microversion=MICROVERSION):
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = path
    if microversion is None:
        body["pick"].pop("workspaceMicroversionId", None)
    else:
        body["pick"]["workspaceMicroversionId"] = microversion
    return body


@pytest.fixture
def failing(onshape):
    onshape.definition_fails = True
    return onshape


@pytest.fixture
def pauses(app, clock):
    """The waits between a step's tries, each passed on the test's clock at once."""
    waited = []

    def pause(seconds):
        waited.append(seconds)
        clock.advance(seconds)

    app.extensions["penguin_front"]["onshape_pause"] = pause
    return waited


@pytest.fixture
def timeouts(app, monkeypatch):
    """Each call's own time-out by step, and `silent[step]`, how many of the next calls of
    a step time out at once, as httpx's time-out would."""
    from penguin_front.onshape import OnshapeUnreachable

    client = app.extensions["penguin_front"]["onshape"]
    real = client.ask
    seen = {"silent": {}}

    def ask(target, tokens, *, step, **kwargs):
        seen.setdefault(step, []).append(kwargs.get("timeout_s"))
        if seen["silent"].get(step, 0) > 0:
            seen["silent"][step] -= 1
            raise OnshapeUnreachable(target, "no answer from Onshape: ReadTimeout",
                                     timed_out=True)
        return real(target, tokens, step=step, **kwargs)

    monkeypatch.setattr(client, "ask", ask)
    return seen


def test_the_bill_of_materials_and_a_sub_assemblys_definition_wait_longer(client, failing,
                                                                          timeouts):
    assert post_pick(client, assembly()).status_code == 200
    assert timeouts["bom"] == [picks.BOM_TIMEOUT_S] == [60]
    assert timeouts["sub_definition"] == [picks.SUB_DEFINITION_TIMEOUT_S] == [30]
    assert timeouts["definition"] == [picks.CALL_TIMEOUT_S]


def test_a_bill_of_materials_that_does_not_answer_is_tried_again_on_the_policys_waits(
        client, failing, timeouts, pauses, log):
    timeouts["silent"]["bom"] = retrying.BOM_TRIES - 1
    answer = post_pick(client, assembly())
    assert answer.status_code == 200, answer.get_json()
    assert steps(failing).count("bom") == 1          # the stand-in heard only the last try
    assert len(timeouts["bom"]) == retrying.BOM_TRIES == 5
    assert pauses == [round(retrying.unspread(n), 3) for n in range(retrying.BOM_TRIES - 1)]
    assert log.events("pick")[0]["second_route"]["bom_tries"] == 5


def test_a_bill_of_materials_answering_5xx_is_tried_again_too(client, failing, pauses):
    failing.plan("bom", 503, {}, times=2)
    assert post_pick(client, assembly()).status_code == 200
    assert steps(failing).count("bom") == 3 and len(pauses) == 2


def test_a_bill_of_materials_whose_tries_are_spent_took_too_long_and_is_not_tried_again(
        client, failing, timeouts, pauses, log):
    timeouts["silent"]["bom"] = 99
    answer = post_pick(client, assembly())
    report = answer.get_json()
    assert (answer.status_code, report["code"]) == (504, "onshape.took_too_long")
    assert report["message"] == ("Onshape took too long to answer about the part you clicked, "
                                 "so it was not added.")
    assert "bill of materials" in report["detail"] and "5 tries" in report["detail"]
    assert len(timeouts["bom"]) == 5
    assert log.events("pick")[0]["second_route"]["failed_step"] == "bom"


def test_the_bills_tries_end_within_the_second_routes_bound(client, failing, clock, pauses):
    def slow():
        clock.advance(picks.BOM_TIMEOUT_S)
    failing.on_call["bom"] = slow
    failing.plan("bom", 500, {}, times=99)
    # past 90 s the request answers still_reading; the page's repeats join the one read, so
    # the bill of materials is tried five times for the click, not five a request
    report = post_pick_to_its_end(client, assembly()).get_json()
    assert report["code"] == "onshape.took_too_long"
    assert picks.SECOND_ROUTE_BOUND_S == 300
    assert steps(failing).count("bom") == 5 and len(pauses) == 4


def test_a_sub_assemblys_definition_that_does_not_answer_is_unreachable_and_the_bill_kept(
        client, failing, timeouts):
    timeouts["silent"]["sub_definition"] = 1
    assert post_pick(client, assembly()).get_json()["code"] == "onshape.unreachable"
    failing.requests.clear()
    assert post_pick(client, assembly()).status_code == 200
    assert "bom" not in steps(failing)


def test_a_definition_that_failed_is_remembered_at_its_microversion(client, failing, log):
    assert post_pick(client, assembly()).status_code == 200
    failing.requests.clear()
    assert post_pick(client, assembly()).status_code == 200
    assert steps(failing) == ["export", "download"]
    assert "definition_fails" in log.events("pick")[-1]["kept"]
    assert log.events("pick")[-1]["second_route"]["definition_status"] == 500
    # another microversion: the definition is asked again
    failing.requests.clear()
    assert post_pick(client, assembly(microversion="5f0c2a9e1b7d4c3a8e6f00a2")).status_code == 200
    assert steps(failing)[0] == "definition"


def test_without_a_microversion_a_failed_definition_is_remembered_for_the_kept_time(
        client, failing, clock):
    assert post_pick(client, assembly(microversion=None)).status_code == 200
    failing.requests.clear()
    assert post_pick(client, assembly(microversion=None)).status_code == 200
    assert "definition" not in steps(failing)
    clock.advance(picks.KEPT_S)
    failing.requests.clear()
    assert post_pick(client, assembly(microversion=None)).status_code == 200
    assert steps(failing)[0] == "definition"
