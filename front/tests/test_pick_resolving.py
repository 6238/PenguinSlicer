"""Resolving a pick in a Part Studio and in an Assembly, through `POST /api/onshape/parts`
against the fake Onshape's interface (README-details.md, "A pick into a part";
contracts/onshape-front-server.md, `POST /api/onshape/parts`). The readings themselves are
tested in tests/test_pick_reading.py; this shows which call each resolving makes."""

import hashlib
from urllib.parse import unquote

from onshape_standin import SPACER
from panel_helpers import pick_body, post_pick
from pick_fixtures import *  # noqa: F403 - the fixtures

DOCUMENT = "5f0c2a9e1b7d4c3a8e6f0001"
WORKSPACE = "5f0c2a9e1b7d4c3a8e6f0002"


def assembly_pick(path, part_id="JHD", **context):
    body = pick_body("pick-request-assembly.json")
    body["pick"] = {**body["pick"], "partId": part_id, "occurrencePath": path}
    body["context"] = {**body["context"], **context}
    return body


def exported(onshape):
    [export] = onshape.stepped("export")
    return export


def test_a_part_studios_pick_answers_the_parts_bytes_name_units_and_hash(client, onshape):
    answer = post_pick(client)
    assert answer.status_code == 200, answer.get_json()
    assert answer.get_data() == SPACER
    assert answer.headers["Content-Type"] == "application/octet-stream"
    assert int(answer.headers["Content-Length"]) == len(SPACER)
    assert unquote(answer.headers["X-PenguinSlicer-Part-Name"]) == "Shooter Hood Rib"
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "Shooter%20Hood%20Rib"
    assert answer.headers["X-PenguinSlicer-Part-Units"] == "in"
    assert answer.headers["X-PenguinSlicer-Part-Sha256"] == hashlib.sha256(SPACER).hexdigest()
    assert answer.headers["Cache-Control"] == "no-store"
    assert exported(onshape)["path"] == (f"/api/v13/parts/d/{DOCUMENT}/w/{WORKSPACE}/e/"
                                         "5f0c2a9e1b7d4c3a8e6f0003/partid/JHD/stl")
    assert "configuration" not in exported(onshape)["query"]


def test_a_part_studio_is_exported_in_the_panels_configuration(client, onshape, log):
    body = pick_body()
    body["context"]["configuration"] = "Length=2+in"
    assert post_pick(client, body).status_code == 200
    assert onshape.stepped("parts")[0]["query"] == {"configuration": "Length=2+in"}
    assert exported(onshape)["query"]["configuration"] == "Length=2+in"
    assert log.events("pick")[0]["part"]["configuration"] == "panel"


def test_a_part_inside_a_sub_assembly_is_named_without_its_number(client, onshape, log):
    answer = post_pick(client, assembly_pick(["MSubAssembly1Instance00",
                                              "MGussetInstance0000002"], "JHH"))
    assert answer.status_code == 200, answer.get_json()
    assert answer.headers["X-PenguinSlicer-Part-Name"] == "Gusset"
    assert exported(onshape)["path"] == (f"/api/v13/parts/d/{DOCUMENT}/w/{WORKSPACE}/e/"
                                         "5f0c2a9e1b7d4c3a8e6f0003/partid/JHH/stl")
    assert exported(onshape)["query"]["configuration"] == "default"
    assert "linkDocumentId" not in exported(onshape)["query"]
    [definition] = onshape.stepped("definition")
    assert definition["path"].endswith("/e/5f0c2a9e1b7d4c3a8e6f0004")
    line = log.events("pick")[0]
    assert line["element_kind"] == "ASSEMBLY"
    assert line["read"] == {"part_id_from": "partId", "path_from": "occurrencePath"}
    assert line["part"]["configuration"] == "instance"


def test_an_instance_is_exported_with_its_own_configuration_not_the_panels(client, onshape):
    body = assembly_pick(["MConfiguredInstance003"], configuration="Assembly=Big")
    assert post_pick(client, body).status_code == 200
    assert onshape.stepped("definition")[0]["query"] == {"configuration": "Assembly=Big"}
    assert exported(onshape)["query"]["configuration"] == "List_AbCdEfGhIjKl=Long"
    assert exported(onshape)["path"].endswith("/e/5f0c2a9e1b7d4c3a8e6f000b/partid/JHD/stl")


def test_a_part_of_another_document_is_exported_from_its_version_with_the_link(client,
                                                                             onshape):
    assert post_pick(client, assembly_pick(["MLinkedInstance0000005"])).status_code == 200
    assert exported(onshape)["path"] == ("/api/v13/parts/d/5f0c2a9e1b7d4c3a8e6f0006/v/"
                                         "5f0c2a9e1b7d4c3a8e6f0007/e/5f0c2a9e1b7d4c3a8e6f0008/"
                                         "partid/JKD/stl")
    assert exported(onshape)["query"]["linkDocumentId"] == DOCUMENT


def test_a_part_of_another_document_without_a_version_is_exported_from_its_microversion(
        client, onshape, log):
    assert post_pick(client, assembly_pick(["MLinkedNoVersion000006"])).status_code == 200
    assert "/m/5f0c2a9e1b7d4c3a8e6f000c/" in exported(onshape)["path"]
    assert exported(onshape)["query"]["linkDocumentId"] == DOCUMENT
    part = log.events("pick")[0]["part"]
    assert (part["wvm"], part["link_document_id"]) == ("m", DOCUMENT)


def test_the_place_a_part_is_read_from_follows_the_panel_context(client, onshape):
    body = pick_body()
    del body["context"]["workspace_or_version"], body["context"]["workspace_or_version_id"]
    del body["context"]["workspace_id"]
    body["context"]["version_id"] = "5f0c2a9e1b7d4c3a8e6f0007"
    assert post_pick(client, body).status_code == 200
    assert "/v/5f0c2a9e1b7d4c3a8e6f0007/" in exported(onshape)["path"]


def test_a_part_without_a_name_is_named_by_its_id(client, onshape):
    onshape.parts = [{"partId": "JHD", "bodyType": "solid"}]
    assert post_pick(client).headers["X-PenguinSlicer-Part-Name"] == "JHD"


def test_a_long_name_is_cut_to_200_characters_and_encoded_whole(client, onshape):
    onshape.parts = [{"partId": "JHD", "name": "Ä/ " * 100, "bodyType": "solid"}]
    header = post_pick(client).headers["X-PenguinSlicer-Part-Name"]
    assert unquote(header) == ("Ä/ " * 100)[:200]
    assert set(header) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                              "0123456789-._~%")


def test_a_path_through_an_instance_a_pattern_made_exports_its_seeds_part(client, onshape):
    # BELIEVED: an id beginning with I is an instance a pattern made (SEEN Sun 2026-12-06: such
    # ids in paths the definition's instances did not hold); the fake's definition has one
    answer = post_pick(client, assembly_pick(["MSubAssembly1Instance00", "IGussetCopy00000001"],
                                             part_id="JHH"))
    assert answer.status_code == 200, answer.get_json()
    assert unquote(answer.headers["X-PenguinSlicer-Part-Name"]) == "Gusset"
    assert "/partid/JHH/" in onshape.stepped("export")[0]["path"]
