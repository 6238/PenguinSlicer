"""The reader's table for a pick and the readings of Onshape's answers about it, at the
lowest level (README-details.md, "A pick into a part"; penguin_front.pick_reading). The
answers are the fake Onshape's files, contracts/examples/onshape-interface/."""

import struct

import pytest

from onshape_standin import SPACER, _example
from penguin_front import pick_reading as reading
from penguin_front.pick_reading import Unusable

DOCUMENT = "5f0c2a9e1b7d4c3a8e6f0001"
WORKSPACE = "5f0c2a9e1b7d4c3a8e6f0002"
DEFINITION = _example("assembly-definition.json")


@pytest.mark.parametrize("pick, found", [
    ({"partId": "JHD", "bodyId": "X", "selectionId": "Y"}, ("JHD", "partId")),
    ({"bodyId": "JHD", "selectionId": "Y"}, ("JHD", "bodyId")),
    ({"selectionId": "JHD", "entityId": "Y"}, ("JHD", "selectionId")),
    ({"entityId": "JHD"}, ("JHD", "entityId")),
    ({"partId": "a/b", "bodyId": "JHD"}, ("JHD", "bodyId")),
    ({"partId": "", "bodyId": 7}, (None, None)),
    ({"partId": "x" * 101}, (None, None)),
    ({"partId": "J_:+=-9"}, ("J_:+=-9", "partId")),
    ({}, (None, None)),
])
def test_the_part_id_is_found_under_each_believed_name_in_order(pick, found):
    part_id, part_from, _path, _from = reading.read_pick(pick)
    assert (part_id, part_from) == found


@pytest.mark.parametrize("pick, found", [
    ({"occurrencePath": ["A", "B"], "path": ["C"]}, (["A", "B"], "occurrencePath")),
    ({"occurrence": {"path": ["A"]}}, (["A"], "occurrence.path")),
    ({"path": ["A"]}, (["A"], "path")),
    ({"occurrencePath": []}, (None, None)),
    ({"occurrencePath": ["A", 3]}, (None, None)),
    ({"occurrencePath": "A"}, (None, None)),
    ({"occurrencePath": ["A"] * 33}, (None, None)),
    ({"occurrence": "A"}, (None, None)),
])
def test_the_occurrence_path_is_found_under_each_believed_name_in_order(pick, found):
    _part, _from, path, path_from = reading.read_pick(pick)
    assert (path, path_from) == found


@pytest.mark.parametrize("instance_id, read", [
    ("MQx7Kp2Lr9vB4sT/3", True),            # the form SEEN Sun 2026-12-06
    ("MBomRibInstance/1", True),
    ("A/b_:+=-", True),
    # SEEN Sun 2026-12-06 (made-up ids of the shapes seen): a slash after the first letter, a
    # slash and a plus in one id, and an id beginning with I
    ("M/BqZ3kP9xW2rT7vD", True), ("M/Qp+7rX2nR1sV6wC", True), ("IBp7Lm2Qx9Rt4Vz8K", True),
    # nothing about an id's characters is assumed: ids go into no address, only compared
    ("/9", True), ("A//9", True), ("A.9", True), ("A 9", True), ("A%2F9", True),
    ("", False), ("x" * (reading.MAX_INSTANCE_ID + 1), False),
])
def test_an_instance_id_is_any_text_of_1_to_200_characters(instance_id, read):
    _part, _from, path, _path_from = reading.read_pick({"partId": "JHD",
                                                        "occurrencePath": [instance_id]})
    assert (path == [instance_id]) is read


def test_the_seen_paths_refused_before_are_read():
    # the shapes the reader refused on Sun 2026-12-06 08:47 PT, made-up ids: four ids, the
    # first with a slash and the last beginning with I; three, the middle one with a slash
    # and a plus and the last beginning with I
    for path in (["M/BqZ3kP9xW2rT7vD", "MbN4cX8vZ1qW5eR9t", "MhJ6kL2mN8pQ4rS0u", "IBp7Lm2Qx9Rt4Vz8K"],
                 ["MbN4cX8vZ1qW5eR9t", "M/Qp+7rX2nR1sV6wC", "Ib3Hg7Fd2Sa9Pq5Lm"]):
        assert reading.read_pick({"selectionId": "JHD", "occurrencePath": path})[2:] == \
            (path, "occurrencePath")


def test_a_part_id_still_holds_no_slash():
    assert reading.read_pick({"partId": "JHD/9"})[0] is None


BOM = _example("assembly-bom.json")


def test_the_bill_of_materials_row_of_a_linked_sub_assembly_is_read():
    row = reading.bom_row(BOM, "MLinkedAssembly01")
    assert row == {"kind": "sub_assembly", "name": "Linked Bracket Assembly",
                   "standard_content": False, "part_id": None,
                   "document_id": "5f0c2a9e1b7d4c3a8e6f0d01", "wvm": "v",
                   "wvm_id": "5f0c2a9e1b7d4c3a8e6f0d02",
                   "element_id": "5f0c2a9e1b7d4c3a8e6f0d03", "configuration": "default"}


def test_the_bill_of_materials_row_of_a_part_is_read_and_one_of_no_instance_is_none():
    row = reading.bom_row(BOM, "MBomRibInstance/1")
    assert (row["kind"], row["part_id"], row["name"], row["wvm"]) == \
        ("part", "JHD", "Shooter Hood Rib", "w")
    assert reading.bom_row(BOM, "MNoSuchInstance01") is None


def test_a_row_without_a_name_is_named_by_its_part_id_and_a_standard_row_says_so():
    rows = [{**row, "headerIdToValue": {}, "itemSource": {**row["itemSource"],
                                                          "isStandardContent": True}}
            for row in BOM["rows"]]
    row = reading.bom_row({**BOM, "rows": rows}, "MBomRibInstance/1")
    assert (row["name"], row["standard_content"]) == ("JHD", True)
    assert reading.bom_row({**BOM, "rows": rows}, "MLinkedAssembly01")["name"] is None


@pytest.mark.parametrize("bom", [
    [], {"rows": "none"}, {"rows": [{"relatedOccurrences": ["MLinkedAssembly01"]}]},
])
def test_a_bill_of_materials_of_another_shape_is_unusable(bom):
    with pytest.raises(Unusable):
        reading.bom_row(bom, "MLinkedAssembly01")


@pytest.mark.parametrize("change", [
    {"documentId": "../../x"}, {"wvmId": 7}, {"elementId": "e"}, {"wvmType": "x"},
    {"partId": "a/b"},
])
def test_a_rows_source_of_another_form_is_unusable(change):
    rows = [{**row, "itemSource": {**row["itemSource"], **change}} for row in BOM["rows"]]
    with pytest.raises(Unusable):
        reading.bom_row({**BOM, "rows": rows}, "MBomRibInstance/1")


@pytest.mark.parametrize("header_id", [["a"], {"a": 1}, 7, None])
def test_a_name_header_whose_id_is_not_text_leaves_the_row_unnamed(header_id):
    headers = [{**h, "id": header_id} if h.get("propertyName") == "name" else h
               for h in BOM["headers"]]
    assert reading.bom_row({**BOM, "headers": headers}, "MBomRibInstance/1")["name"] == "JHD"


def test_rows_and_entries_that_are_not_objects_are_passed_over():
    rows = ["x", {"relatedOccurrences": "MBomRibInstance/1"}] + BOM["rows"]
    assert reading.bom_row({**BOM, "rows": rows, "headers": ["x"]},
                           "MBomRibInstance/1")["name"] == "JHD"


def test_the_element_kind_is_read_from_the_list_of_elements():
    elements = _example("elements-part-studio.json") + _example("elements-assembly.json")
    assert reading.element_kind(elements, "5f0c2a9e1b7d4c3a8e6f0003") == "PARTSTUDIO"
    assert reading.element_kind(elements, "5f0c2a9e1b7d4c3a8e6f0004") == "ASSEMBLY"
    assert reading.element_kind(elements, "5f0c2a9e1b7d4c3a8e6f0099") is None
    assert reading.element_kind([{"id": "e", "elementType": 3}], "e") is None
    with pytest.raises(Unusable):
        reading.element_kind({"items": []}, "e")


def test_a_part_is_read_from_a_part_studios_list():
    parts = _example("parts.json")
    assert reading.part_in_studio(parts, "JHD") == {"name": "Shooter Hood Rib",
                                                    "body_type": "solid"}
    assert reading.part_in_studio(parts, "JHF")["body_type"] == "sheet"
    assert reading.part_in_studio(parts, "NOPE") is None
    assert reading.part_in_studio([{"partId": "P", "name": " "}], "P")["name"] == "P"
    with pytest.raises(Unusable):
        reading.part_in_studio({"parts": parts}, "JHD")


def test_an_occurrence_path_is_walked_through_a_sub_assembly():
    found = reading.walk(DEFINITION, ["MSubAssembly1Instance00", "MGussetInstance0000002"])
    assert found["partId"] == "JHH"
    assert reading.walk(DEFINITION, ["MRibInstance000000001"])["partId"] == "JHD"
    assert reading.walk(DEFINITION, ["MissingInstance"]) is None
    # Through an instance that is no sub-assembly, or past the last.
    assert reading.walk(DEFINITION, ["MRibInstance000000001", "MGussetInstance0000002"]) \
        is None
    assert reading.walk(DEFINITION, ["MSubAssembly1Instance00", "Nope"]) is None
    assert reading.walk(DEFINITION, []) is None


SUB = {"documentId": DOCUMENT, "elementId": "5f0c2a9e1b7d4c3a8e6f00e1",
       "documentMicroversion": "5f0c2a9e1b7d4c3a8e6f00e2", "configuration": "default"}
PART = {"documentId": DOCUMENT, "elementId": "5f0c2a9e1b7d4c3a8e6f0003", "partId": "JHD"}
#: A made-up definition with patterns (BELIEVED: Onshape's assembly definition gives a level's
#: patterns as `patterns`, each with `seedToPatternInstances`, and leaves the instances a
#: pattern made out of `instances`; a path through one names the instance of its seed). The
#: shapes SEEN Sun 2026-12-06: a path whose last id begins with I, and a path M, M, I, M.
PATTERNED = {
    "rootAssembly": {
        "instances": [{"id": "MTopSub00000000001", "type": "Assembly", **SUB},
                      {"id": "MTopRib00000000001", "type": "Part", **PART}],
        "patterns": [{"id": "FPat1", "seedToPatternInstances": {"MTopRib00000000001": ["ITopRibCopy000001"]}}],
        "occurrences": [{"path": ["MTopSub00000000001"]}, {"path": ["ITopRibCopy000001"]}],
    },
    "subAssemblies": [{**SUB, "instances": [
        {"id": "MInnerSub000000001", "type": "Assembly", **SUB},
        {"id": "MInnerRib000000001", "type": "Part", **PART}],
        "patterns": [{"id": "FPat2", "seedToPatternInstances": {"MInnerSub000000001": ["IInnerSubCopy0001"]}}]}],
}


def test_a_path_through_an_instance_a_pattern_made_names_its_seeds_instance():
    assert reading.walk(PATTERNED, ["ITopRibCopy000001"])["id"] == "MTopRib00000000001"
    found = reading.walk(PATTERNED, ["MTopSub00000000001", "IInnerSubCopy0001", "MInnerRib000000001"])
    assert found["partId"] == "JHD"
    assert reading.walk(PATTERNED, ["MTopSub00000000001", "INoSuchCopy000001"]) is None


def test_where_a_walk_stopped_is_told_for_the_line():
    trace = reading.walk_trace(PATTERNED, ["MTopSub00000000001", "INoSuchCopy000001", "MInnerRib000000001"])
    assert trace == {
        "matched": 1, "types": ["Assembly"], "occurrences": 2, "unmatched_in_occurrences": False,
        "level_letters": {"M": 2}, "level_patterns": 1, "unmatched_letter": "I",
    }
    assert reading.walk_trace(PATTERNED, ["ITopRibCopy000001", "MMore"])["types"] == ["Part"]


def test_a_sub_assembly_of_another_configuration_is_not_the_instances():
    changed = {**DEFINITION, "subAssemblies": [{**DEFINITION["subAssemblies"][0],
                                                "fullConfiguration": "Other=1"}]}
    assert reading.walk(changed, ["MSubAssembly1Instance00", "MGussetInstance0000002"]) is None
    bare = {**DEFINITION, "subAssemblies": [
        {k: v for k, v in DEFINITION["subAssemblies"][0].items() if k != "fullConfiguration"}]}
    assert reading.walk(bare, ["MSubAssembly1Instance00", "MGussetInstance0000002"]) \
        is not None


@pytest.mark.parametrize("definition", [[], {"rootAssembly": []},
                                        {"rootAssembly": {"instances": {}}},
                                        {"rootAssembly": {"instances": []}, "subAssemblies": 3}])
def test_a_definition_of_another_shape_is_unusable(definition):
    with pytest.raises(Unusable):
        reading.walk(definition, ["A"])


def test_the_body_type_is_read_from_the_definitions_parts():
    rib = reading.walk(DEFINITION, ["MRibInstance000000001"])
    assert reading.body_type_in_definition(DEFINITION, rib) == "solid"
    assert reading.body_type_in_definition({"parts": None}, rib) is None


@pytest.mark.parametrize("name, part_id, expected", [
    ("Gusset <2>", "JHH", "Gusset"), ("Shooter Hood Rib <1>", "JHD", "Shooter Hood Rib"),
    ("Plate", "P", "Plate"), ("<3>", "P", "P"), (None, "P", "P"), ("A <b>", "P", "A <b>")])
def test_an_instances_name_loses_the_number_onshape_adds(name, part_id, expected):
    assert reading.instance_name({"name": name}, part_id) == expected


def instance(path):
    return reading.walk(DEFINITION, path)


def test_a_part_of_the_open_document_is_exported_from_the_page_s_workspace():
    source = reading.instance_source(instance(["MRibInstance000000001"]), DOCUMENT, "w",
                                     WORKSPACE)
    assert source == {"part_id": "JHD", "element_id": "5f0c2a9e1b7d4c3a8e6f0003",
                      "configuration": "default", "document_id": DOCUMENT, "wvm": "w",
                      "wvm_id": WORKSPACE, "link_document_id": None}


def test_a_part_of_another_document_is_exported_from_its_version_else_its_microversion():
    versioned = reading.instance_source(instance(["MLinkedInstance0000005"]), DOCUMENT, "w",
                                        WORKSPACE)
    assert (versioned["document_id"], versioned["wvm"], versioned["wvm_id"],
            versioned["link_document_id"]) == ("5f0c2a9e1b7d4c3a8e6f0006", "v",
                                               "5f0c2a9e1b7d4c3a8e6f0007", DOCUMENT)
    micro = reading.instance_source(instance(["MLinkedNoVersion000006"]), DOCUMENT, "v",
                                    WORKSPACE)
    assert (micro["wvm"], micro["wvm_id"], micro["link_document_id"]) == (
        "m", "5f0c2a9e1b7d4c3a8e6f000c", DOCUMENT)


def test_the_instances_own_configuration_is_cut_to_2000_characters():
    configured = reading.instance_source(instance(["MConfiguredInstance003"]), DOCUMENT, "w",
                                         WORKSPACE)
    assert configured["configuration"] == "List_AbCdEfGhIjKl=Long"
    long = {**instance(["MConfiguredInstance003"]), "configuration": "c" * 2500}
    assert len(reading.instance_source(long, DOCUMENT, "w", WORKSPACE)["configuration"]) == 2000
    bare = {**instance(["MConfiguredInstance003"]), "configuration": ""}
    assert reading.instance_source(bare, DOCUMENT, "w", WORKSPACE)["configuration"] is None


@pytest.mark.parametrize("change", [{"partId": "a/b"}, {"documentId": "x"},
                                    {"elementId": "../e"},
                                    {"documentId": "5f0c2a9e1b7d4c3a8e6f0006",
                                     "documentVersion": None, "documentMicroversion": "m"},
                                    {"documentId": "5f0c2a9e1b7d4c3a8e6f0006",
                                     "documentVersion": "../v", "documentMicroversion": None}])
def test_an_id_not_of_its_form_never_reaches_an_address(change):
    with pytest.raises(Unusable):
        reading.instance_source({**instance(["MRibInstance000000001"]), **change}, DOCUMENT,
                                "w", WORKSPACE)


@pytest.mark.parametrize("body, units", [
    (_example("unitinfo-inch.json"), ("in", "inch")),
    (_example("unitinfo-millimeter.json"), ("mm", "not_inch")),
    ({"defaultUnits": {"units": [{"key": "LENGTH", "value": "inch"}]}}, ("in", "inch")),
    ({"defaultUnits": {"units": [{"key": "LENGTH", "value": "FOOT"}]}}, ("mm", "not_inch")),
    ({"defaultUnits": {"units": [{"key": "LENGTH", "value": 3}]}}, ("mm", "unreadable")),
    ({"defaultUnits": {"units": [{"key": "ANGLE", "value": "DEGREE"}]}}, ("mm", "unreadable")),
    ({"defaultUnits": []}, ("mm", "unreadable")), ([], ("mm", "unreadable")),
    (None, ("mm", "unreadable")),
])
def test_inches_give_in_and_every_other_answer_mm_with_the_reason(body, units):
    assert reading.units_of(body) == units


def test_a_binary_stl_is_told_from_bytes_that_are_not_one():
    assert reading.stl_triangles(SPACER) == 12
    assert reading.stl_triangles(SPACER[:-1]) is None
    assert reading.stl_triangles(b"solid text\n") is None
    assert reading.stl_triangles(b"\0" * 80 + struct.pack("<I", 0)) == 0
