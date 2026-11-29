"""The one-line description of a plate (contracts/wizard-front-server.md, "The one-line
description of a plate"; README-details.md, "Running the relay, from phase 5")."""

import json
from pathlib import Path

import pytest

from penguin_front.description import (MAX_DESCRIPTION_CHARS, describe, describe_bytes,
                                       from_summary)

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"


def plate(*names_and_counts):
    """A plate configuration of parts named and placed so many times, in that order."""
    parts, instances = {}, []
    for index, (name, count) in enumerate(names_and_counts):
        ref = f"p{index}"
        parts[ref] = {"name": name, "sha256": "0" * 64, "units": "mm"}
        instances += [{"ref": ref, "orientation": "+z", "angle": 0, "x": 1.0, "y": 1.0}
                      for _ in range(count)]
    return {"parts": parts, "instances": instances}


# The contract's table, row by row.

def test_one_part_one_instance():
    assert describe(plate(("Gusset Plate", 1))) == "1 instance of Gusset Plate"


def test_one_part_several_instances():
    assert describe(plate(("Gusset Plate", 8))) == "8 instances of Gusset Plate"


def test_two_parts_most_first():
    assert describe(plate(("L Bracket", 4), ("Gusset Plate", 8))) == \
        "12 instances: Gusset Plate and L Bracket"


def test_three_parts_or_more():
    assert describe(plate(("Spacer", 3), ("Gusset Plate", 9), ("L Bracket", 4))) == \
        "16 instances: Gusset Plate and 2 other parts"
    assert describe(plate(("A", 1), ("B", 1), ("C", 1), ("D", 1))) == \
        "4 instances: A and 3 other parts"


def test_the_count_of_a_plate_of_several_parts_reads_as_the_plates_not_the_first_parts():
    # The final review's plate: one instance of each of three parts. "3 instances of
    # clamp-plate-inner and 2 other parts" read as three of the clamp plate.
    text = describe(plate(("clamp-plate-inner", 1), ("pulley-v3", 1), ("outer-clamp", 1)))
    assert text == "3 instances: clamp-plate-inner and 2 other parts"
    assert "instances of" not in text
    assert describe(plate(("pulley-v3", 1), ("inner-spacer", 1))) == \
        "2 instances: pulley-v3 and inner-spacer"


def test_a_tie_keeps_the_order_the_plate_configuration_lists_the_parts():
    assert describe(plate(("L Bracket", 2), ("Gusset Plate", 2))) == \
        "4 instances: L Bracket and Gusset Plate"


def test_parts_are_counted_by_name_so_two_parts_of_one_name_are_one():
    assert describe(plate(("Bracket", 2), ("Bracket", 3))) == "5 instances of Bracket"


def test_a_part_no_instance_names_is_not_counted():
    configuration = plate(("Gusset Plate", 2))
    configuration["parts"]["unused"] = {"name": "Spare", "sha256": "1" * 64, "units": "mm"}
    assert describe(configuration) == "2 instances of Gusset Plate"


@pytest.mark.parametrize("unused", [{"sha256": "1" * 64}, {"name": 7}, {"name": ""}, "x"])
def test_a_part_no_instance_names_is_not_read_so_its_form_does_not_matter(unused):
    # The plate configuration's rule: only the parts an instance names are read.
    configuration = plate(("Gusset Plate", 1))
    configuration["parts"]["unused"] = unused
    assert describe(configuration) == "1 instance of Gusset Plate"


def test_a_name_of_61_characters_is_cut_to_59_and_an_ellipsis():
    name = "N" * 61
    assert describe(plate((name, 2))) == f"2 instances of {'N' * 59}…"
    assert describe(plate(("N" * 60, 1))) == f"1 instance of {'N' * 60}"


def test_two_long_names_stay_within_the_200_characters_the_relay_takes():
    text = describe(plate(("A" * 200, 99_999), ("B" * 200, 99_999)))
    assert len(text) <= MAX_DESCRIPTION_CHARS
    assert text == f"199998 instances: {'A' * 59}… and {'B' * 59}…"


def test_the_contracts_phase_2_plate_configuration():
    configuration = json.loads((EXAMPLES / "plate-configuration-phase-2.json").read_text())
    assert describe(configuration) == "4 instances: Bracket and Spacer"


def contract_table():
    """The contract's table of descriptions, as (what the plate holds, the description)."""
    text = (EXAMPLES.parent / "wizard-front-server.md").read_text()
    section = text.split("#### The one-line description of a plate", 1)[1].split("\n### ", 1)[0]
    return [tuple(cell.strip().strip("`") for cell in row.strip("|").split("|"))
            for row in section.splitlines()
            if row.startswith("| ") and "`" in row]


def test_the_contracts_table_is_what_the_front_server_writes():
    rows = dict(contract_table())
    assert rows == {
        "One part, one instance": describe(plate(("Gusset Plate", 1))),
        "One part, several instances": describe(plate(("Gusset Plate", 8))),
        "Two parts": describe(plate(("Gusset Plate", 8), ("L Bracket", 4))),
        "Three parts or more": describe(plate(("Gusset Plate", 9), ("L Bracket", 4),
                                              ("Spacer", 3))),
    }


def test_every_example_description_of_several_parts_has_the_contracts_form():
    # A description in the examples of the page's and the relay's contracts names one part
    # with "of", or several after a colon: never a count before the first of several.
    found = []
    for path in sorted([*(EXAMPLES / "relay-caller").glob("*.json"),
                        *(EXAMPLES / "wizard-front").glob("printer*.json")]):
        found += [(path.name, text) for text in _descriptions(json.loads(path.read_text()))]
    assert found, "the examples hold descriptions"
    for name, text in found:
        several = " and " in text
        assert (": " in text) == several and (" of " in text) != several, (name, text)


def _descriptions(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "description" and isinstance(item, str):
                yield item
            else:
                yield from _descriptions(item)
    elif isinstance(value, list):
        for item in value:
            yield from _descriptions(item)


# A plate configuration the slice service will judge: never a failure here.

@pytest.mark.parametrize("configuration", [
    [], {}, {"parts": [], "instances": []}, {"parts": {}, "instances": []},
    {"parts": {"a": {"name": "A"}}, "instances": "x"},
    {"parts": {"a": {"name": "A"}}, "instances": [{"ref": "b"}]},
    {"parts": {"a": {"name": "A"}}, "instances": [7]},
    {"parts": {"a": {"name": ""}}, "instances": [{"ref": "a"}]},
    {"parts": {"a": {"name": 3}}, "instances": [{"ref": "a"}]},
    {"parts": {"a": "A"}, "instances": [{"ref": "a"}]},
    {"parts": {"a": {"name": "A"}}, "instances": [{"ref": ["a"]}]},
])
def test_a_plate_configuration_of_another_form_has_no_description(configuration):
    assert describe(configuration) is None


@pytest.mark.parametrize("body", [b"", b"not json", b"\xff\xfe", b"[" * 100_000, b"1e999"])
def test_bytes_that_are_not_a_plate_configuration_have_no_description(body):
    assert describe_bytes(body) is None


def test_bytes_of_a_plate_configuration_are_described():
    assert describe_bytes(json.dumps(plate(("Gusset Plate", 3))).encode()) == \
        "3 instances of Gusset Plate"


# A slice submitted before phase 5: its record has no description.

@pytest.mark.parametrize("summary, expected", [
    ({"instances": 3}, "3 instances"), ({"instances": 1}, "1 instance"),
    ({}, "A plate"), ({"instances": "3"}, "A plate"), ({"instances": True}, "A plate"),
    (None, "A plate"), ({"instances": 0}, "A plate"), ({"instances": -2}, "A plate"),
])
def test_without_a_description_the_summarys_count_of_instances_is_one(summary, expected):
    assert from_summary(summary) == expected
