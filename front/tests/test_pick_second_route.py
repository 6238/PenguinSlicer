"""The second route for a pick in an assembly whose definition Onshape cannot give: on a `5xx`
from the definition, the bill of materials' top level, then the sub-assembly's definition
(README-details.md, "A pick into a part"; contracts/onshape-front-server.md, "The second
route for an assembly")."""

import pytest

from onshape_standin import DEFINITION_ERROR, SUB_DOCUMENT
from panel_helpers import pick_body, post_pick, post_pick_to_its_end
from pick_fixtures import *  # noqa: F403 - the fixtures

OPEN_DOCUMENT = "5f0c2a9e1b7d4c3a8e6f0001"
LINKED = ["MLinkedAssembly01", "MLinkedGusset0000001"]
PART_ROW = ["MBomRibInstance/1"]


def steps(onshape):
    return [r["step"] for r in onshape.requests]


def assembly(path):
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = path
    return body


@pytest.fixture
def failing(onshape):
    onshape.definition_fails = True
    return onshape


def test_a_part_in_a_linked_sub_assembly_is_found_through_the_bill_of_materials(client,
                                                                              failing, log):
    answer = post_pick(client, assembly(LINKED))
    assert answer.status_code == 200, answer.get_json()
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "Linked%20Gusset"
    assert steps(failing) == ["kind", "definition", "bom", "sub_definition", "units", "export",
                              "download"]
    bom, sub = failing.stepped("bom")[0], failing.stepped("sub_definition")[0]
    assert bom["path"].endswith(f"/assemblies/d/{OPEN_DOCUMENT}/w/5f0c2a9e1b7d4c3a8e6f0002/e/"
                                "5f0c2a9e1b7d4c3a8e6f0004/bom")
    assert bom["query"] == {"indented": "true", "multiLevel": "false"}
    assert sub["path"].endswith(f"/assemblies/d/{SUB_DOCUMENT}/v/5f0c2a9e1b7d4c3a8e6f0d02/e/"
                                "5f0c2a9e1b7d4c3a8e6f0d03")
    assert sub["query"] == {"configuration": "default", "linkDocumentId": OPEN_DOCUMENT}
    export = failing.stepped("export")[0]
    assert export["path"].endswith(f"/parts/d/{SUB_DOCUMENT}/v/5f0c2a9e1b7d4c3a8e6f0d02/e/"
                                   "5f0c2a9e1b7d4c3a8e6f0d04/partid/JKG/stl")
    assert export["query"]["linkDocumentId"] == OPEN_DOCUMENT
    [line] = log.events("pick")
    assert line["second_route"] == {"definition_status": 500, "row": "sub_assembly",
                                    "failed_step": None, "bom_tries": 1}
    assert line["part"]["link_document_id"] == OPEN_DOCUMENT
    [definition] = [a for a in log.events("onshape_answer") if a["step"] == "definition"]
    assert definition["status"] == 500 and "support code" in definition["body"]
    assert {a["step"] for a in log.events("onshape_answer")} >= {"bom", "sub_definition"}
    assert {c["step"] for c in log.events("onshape_call")} >= {"bom", "sub_definition"}


def test_a_part_row_with_a_path_of_one_id_is_the_part(client, failing, log):
    answer = post_pick(client, assembly(PART_ROW))
    assert answer.status_code == 200, answer.get_json()
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "Shooter%20Hood%20Rib"
    assert steps(failing) == ["kind", "definition", "bom", "units", "export", "download"]
    export = failing.stepped("export")[0]
    assert export["path"].endswith(f"/parts/d/{OPEN_DOCUMENT}/w/5f0c2a9e1b7d4c3a8e6f0002/e/"
                                   "5f0c2a9e1b7d4c3a8e6f0003/partid/JHD/stl")
    assert "linkDocumentId" not in export["query"]
    assert log.events("pick")[0]["second_route"]["row"] == "part"


def test_both_answers_and_the_failing_definition_are_kept_so_a_second_pick_asks_nothing(client,
                                                                              failing, log):
    post_pick(client, assembly(LINKED))
    failing.requests.clear()
    assert post_pick(client, assembly(LINKED)).status_code == 200
    assert steps(failing) == ["export", "download"]
    assert log.events("pick")[-1]["kept"] == ["kind", "definition_fails", "bom",
                                              "sub_definition", "units"]


def test_a_row_missing_from_a_kept_bill_of_materials_asks_for_it_again_once(client, failing):
    post_pick(client, assembly(PART_ROW))
    failing.requests.clear()
    assert post_pick(client, assembly(["MNoSuchInstance01"])).get_json()["code"] == \
        "onshape.pick_unreadable"
    assert steps(failing) == ["bom"]


def unreadable(client, path, step):
    answer = post_pick(client, assembly(path))
    report = answer.get_json()
    assert (answer.status_code, report["code"]) == (422, "onshape.pick_unreadable")
    assert f"its {step} step" in report["detail"]
    return report


@pytest.mark.parametrize("plan", [(404, {}), (402, {}),
                                  (200, b"<html>"), (200, {"rows": "none"})])
def test_a_bill_of_materials_that_fails_ends_unreadable_naming_its_step(client, failing, log,
                                                                       plan):
    failing.plan("bom", *plan)
    unreadable(client, LINKED, "bom")
    assert log.events("pick")[0]["second_route"]["failed_step"] == "bom"
    assert steps(failing) == ["kind", "definition", "bom"]


@pytest.mark.parametrize("path", [["MNoSuchInstance01"], ["MBomRibInstance/1", "MMore"],
                                  ["MLinkedAssembly01"]])
def test_no_row_or_a_row_that_does_not_fit_the_path_is_unreadable_at_the_bom_step(client,
                                                                                 failing,
                                                                                 path):
    unreadable(client, path, "bom")


@pytest.mark.parametrize("plan", [(500, DEFINITION_ERROR), (403, {}), (200, [])])
def test_a_sub_assemblys_definition_that_fails_ends_unreadable_naming_its_step(client,
                                                                              failing, log,
                                                                              plan):
    failing.plan("sub_definition", *plan)
    unreadable(client, LINKED, "sub_definition")
    assert log.events("pick")[0]["second_route"]["failed_step"] == "sub_definition"


@pytest.mark.parametrize("path", [["MLinkedAssembly01", "MNoSuchInstance01"],
                                  ["MLinkedAssembly01", "MLinkedGusset0000001", "MMore"]])
def test_a_path_the_sub_assemblys_definition_does_not_hold_is_not_followed(client, failing,
                                                                          path, log):
    report = post_pick(client, assembly(path)).get_json()
    assert report["code"] == "onshape.path_not_followed"
    assert "the sub-assembly's definition" in report["detail"]
    assert log.events("pick")[0]["second_route"]["failed_step"] == "sub_definition"


def sub_instance(failing, **change):
    root = failing.sub_definition["rootAssembly"]
    failing.sub_definition = {**failing.sub_definition, "rootAssembly": {
        **root, "instances": [{**root["instances"][0], **change}]}}


def test_an_instance_in_the_sub_assembly_of_another_form_is_unreadable_at_its_step(
        client, failing, log):
    sub_instance(failing, documentId="../../x")
    unreadable(client, LINKED, "sub_definition")
    assert log.events("pick")[0]["second_route"]["failed_step"] == "sub_definition"


def test_standard_content_in_the_sub_assembly_is_refused_as_any(client, failing, log):
    sub_instance(failing, isStandardContent=True)
    report = post_pick(client, assembly(LINKED)).get_json()
    assert report["code"] == "onshape.standard_content"
    assert log.events("pick")[0]["second_route"]["failed_step"] is None


def test_the_routes_calls_are_held_to_the_routes_300_seconds(client, failing, clock):
    from penguin_front.picks import SECOND_ROUTE_BOUND_S

    failing.on_call["bom"] = lambda: clock.advance(SECOND_ROUTE_BOUND_S + 1)
    # past 90 s the request answers still_reading, and the page's repeat joins the read
    assert post_pick_to_its_end(client, assembly(LINKED)).get_json()["code"] == \
        "onshape.took_too_long"


def test_a_row_of_standard_content_is_refused_as_any_standard_content(client, failing):
    failing.bom = {**failing.bom, "rows": [
        {**row, "itemSource": {**row["itemSource"], "isStandardContent": True}}
        for row in failing.bom["rows"]]}
    report = post_pick(client, assembly(PART_ROW)).get_json()
    assert report["code"] == "onshape.standard_content"


def test_a_sub_assembly_in_the_open_document_is_read_at_the_pages_place(client, failing):
    failing.bom = {**failing.bom, "rows": [
        {**row, "itemSource": {**row["itemSource"], "documentId": OPEN_DOCUMENT,
                               "wvmType": "w", "wvmId": "5f0c2a9e1b7d4c3a8e6f0002"}}
        for row in failing.bom["rows"]]}
    answer = post_pick(client, assembly(LINKED))
    assert answer.status_code == 200, answer.get_json()
    sub = failing.stepped("sub_definition")[0]
    assert sub["path"].endswith(f"/assemblies/d/{OPEN_DOCUMENT}/w/5f0c2a9e1b7d4c3a8e6f0002/e/"
                                "5f0c2a9e1b7d4c3a8e6f0d03")
    assert sub["query"] == {"configuration": "default"}
    # The part is of another document than the open one: its microversion, linked.
    export = failing.stepped("export")[0]
    assert f"/parts/d/{SUB_DOCUMENT}/m/5f0c2a9e1b7d4c3a8e6f0d05/" in export["path"]
    assert export["query"]["linkDocumentId"] == OPEN_DOCUMENT


def test_a_definition_that_does_not_answer_is_still_unreachable(app, client, onshape,
                                                                monkeypatch):
    from test_pick_refusals import time_out_at

    time_out_at(app, monkeypatch, "definition")
    assert post_pick(client, assembly(LINKED)).get_json()["code"] == "onshape.unreachable"
    assert "bom" not in steps(onshape)
