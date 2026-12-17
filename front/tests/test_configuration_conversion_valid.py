"""Format 1 turned into differences always gives differences format 2's rules accept (the
review of the whole of stage 1, finding 1; docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "Format 1 turned into differences").

Format 1 asks less of a document than format 2 asks of differences: a profile's `filament` is
any text, two filaments may be named "A" and "A 2", and the conversion adds the values a set of
Orca print settings carries. So the conversion holds its result to the rules a save is held to
(`parse_differences`, the size, and a merged configuration with a filament and a profile in
each) and, where a valid format 1 document would break one, follows a stated rule: a split
filament's name made unique, a catalog filament cut to 80 characters, a profile whose filament
names no catalog filament left out, and, last, whole entries left out from the end until the
result is valid, each left out reported.

The property-style test feeds the conversion documents generated from format 1's rules
(`configuration.parse` accepts each), with the extremes of each rule, on a fixed list of seeds
so every run is the same; the route's test shows that a read after a conversion never answers
`unusable`."""

import copy
import json
import random
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front import configuration
from penguin_front.configuration_formats import (MAX_CATALOG_FILAMENT_CHARS,
                                                 MAX_CONFIGURATION_BYTES, catalog_request,
                                                 conversion, merged_problem,
                                                 parse_differences)
from penguin_front.configuration_merge import DEFAULT_2, merged
from penguin_front.records import record_bytes

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
DEFAULT_1 = json.loads((EXAMPLES / "configuration-default.json").read_text())
TABLE = json.loads((EXAMPLES / "settings-table-2.json").read_text())
ENTRIES = json.loads((EXAMPLES / "slice-http" / "catalog-entries.json").read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
H2S_06 = "Bambu Lab H2S 0.6 nozzle"
KNOWN_SETS = [p["name"] for p in ENTRIES["processes"]]
#: A made-up set of Orca print settings that differs from Medium in many values, so that each
#: profile on it carries them all: enough of them take a document near the size limit past it.
HEAVY = "0.22mm Heavy @BBL H2S 0.6 nozzle"
HEAVY_VALUES = {f"made_up_setting_{n:03d}": "v" * 60 for n in range(120)}


def entries_for(asked):
    """The slice service's answer to the conversion's `POST /catalog/entries`: the example's
    sets and the heavy one named, every other name lost."""
    answer = copy.deepcopy(ENTRIES)
    known = {p["name"]: p for p in answer["processes"]}
    known[HEAVY] = {"name": HEAVY, "layer_height": 0.22, "fits": [],
                    "standard_speeds_on_high_flow": False}
    answer["process_values"][HEAVY] = HEAVY_VALUES
    names = asked.get("process_names", [])
    answer["named_processes"] = [known[n] for n in names if n in known]
    answer["lost"] = {"printers": [], "filaments": [],
                      "processes": [n for n in names if n not in known]}
    return answer


def convert(document):
    return conversion(document, default=DEFAULT_2, default_1=DEFAULT_1, table=TABLE,
                      entries=entries_for(catalog_request(document, TABLE)))


def assert_valid(result):
    """The differences pass every rule a read holds them to, as the bytes a read reads, and
    the merged configuration is one the page takes."""
    stored = record_bytes("configuration", result)
    assert len(stored) <= MAX_CONFIGURATION_BYTES
    assert parse_differences(stored) == (json.loads(stored), None)
    configuration_merged = merged(DEFAULT_2, result)
    assert merged_problem(configuration_merged) is None
    for item in configuration_merged["filaments"]:
        assert 1 <= len(item["catalog_filament"]) <= MAX_CATALOG_FILAMENT_CHARS
        assert " @" not in item["catalog_filament"]


# Generated format 1 documents.

def text(rng, low, high, pool=None):
    """Text of `low` to `high` characters, the extremes often."""
    length = rng.choice([low, high, rng.randint(low, high)])
    alphabet = pool or "abcXYZ 0123-_@é‏\n\x00"
    return "".join(rng.choice(alphabet) for _ in range(length))


def filament_profile_name(rng, names):
    """A profile's `filament`: format 1 asks only that it be text."""
    return rng.choice([
        "", " @BBL H2S", " @", "x" * rng.randint(81, 200) + " @BBL H2S",
        "y" * rng.randint(81, 200), "Generic PETG @BBL H2S", "Generic PLA @BBL H2S",
        "Generic PETG-CF @BBL H2S", "Polymaker G-Flex PETG @BBL H2S", "No Such PLA @BBL H2S",
        "Generic PETG", rng.choice(names) + " @BBL H2S", text(rng, 0, 120)])


def a_profile(rng, name, printer, filaments):
    item = {"name": name, "purpose": text(rng, 1, 120), "printer": printer,
            "filament": filament_profile_name(rng, filaments),
            "process": rng.choice(KNOWN_SETS + [HEAVY, "", text(rng, 0, 200)])}
    if rng.random() < 0.6:
        item["overrides"] = {text(rng, 1, 100, "abcdefgh_"): text(rng, 0, 60)
                             for _ in range(rng.randint(0, 6))}
    if rng.random() < 0.2:
        item["note"] = text(rng, 0, 2000)
    return item


def unique_names(rng, count, base):
    """`count` names of 1 to 40 characters, unique, many of the forms the split's names take
    ("<name> 2") and many sharing their first 38 characters."""
    long_stem = "L" * 38
    candidates = [base, f"{base} 2", f"{base} 3", f"{base} 22", long_stem + "AB",
                  long_stem + " 2", long_stem[:37] + " 2", "PETG", "PLA", "G-Flex PETG",
                  "PETG 2", "PLA 2"]
    names = []
    while len(names) < count:
        name = rng.choice(candidates) if rng.random() < 0.6 else text(rng, 1, 40)
        if name not in names:
            names.append(name)
    return names


def a_document(rng):
    printer = rng.choice([H2S_06, "Bambu Lab A1 0.4 nozzle", "Bambu Lab Q9 0.6 nozzle",
                          text(rng, 0, 50)])
    count = rng.choice([1, 20, rng.randint(1, 20)])
    names = unique_names(rng, count, "A")
    filaments = []
    for name in names:
        profiles = rng.choice([1, 20, rng.randint(1, 4)])
        filaments.append({"name": name, "colour": "#a1b2c3", "profiles": [
            a_profile(rng, profile, printer, names)
            for profile in unique_names(rng, profiles, "Standard")]})
    document = {"format": 1, "printer": printer, "upload_units": rng.choice(["in", "mm"]),
                "filaments": filaments}
    if rng.random() < 0.3:
        document["note"] = text(rng, 0, 2000)
    return document


def within_format_1(document):
    """`document` as format 1 allows it: profiles dropped from the end until it fits in the
    size limit (format 1's rule 1), keeping one profile in each filament."""
    while len(json.dumps(document).encode()) > MAX_CONFIGURATION_BYTES:
        longest = max(document["filaments"], key=lambda f: len(f["profiles"]))
        if len(longest["profiles"]) > 1:
            longest["profiles"].pop()
        else:
            document["filaments"].pop()
    return document


SEEDS = range(300)


@pytest.mark.parametrize("seed", SEEDS)
def test_every_format_1_document_the_old_rules_allow_converts_to_valid_differences(seed):
    document = within_format_1(a_document(random.Random(seed)))
    assert configuration.parse(json.dumps(document).encode())[1] is None
    result, _ = convert(document)
    assert_valid(result)
    assert result == convert(copy.deepcopy(document))[0]


def test_the_largest_documents_with_heavy_sets_convert_to_valid_differences_under_the_size():
    # Twenty filaments of twenty profiles, every profile on a set that carries 120 values: the
    # format 1 document is within its limit, its converted differences would not be.
    document = {"format": 1, "printer": H2S_06, "upload_units": "mm", "filaments": [
        {"name": f"F{n}", "colour": "#000000", "profiles": [
            {"name": f"P{m}", "purpose": "p", "printer": H2S_06,
             "filament": "Generic PETG-CF @BBL H2S", "process": HEAVY} for m in range(20)]}
        for n in range(20)]}
    document = within_format_1(document)
    assert configuration.parse(json.dumps(document).encode())[1] is None
    result, left_out = convert(document)
    assert_valid(result)
    # Whole filaments were left out from the end, each reported, the first kept.
    added = [f["name"] for f in result["filaments"]["added"]]
    assert added and added == [f["name"] for f in document["filaments"]][:len(added)]
    assert [item["filament"] for item in left_out] == \
        [f["name"] for f in document["filaments"]][len(added):][::-1]
    assert all("rule 1" in item["why"] for item in left_out)


def a_filament(name, *filaments):
    return {"name": name, "colour": "#000000", "profiles": [
        {"name": f"P{n}", "purpose": "p", "printer": H2S_06, "filament": filament,
         "process": KNOWN_SETS[3]} for n, filament in enumerate(filaments)]}


def one_document(*filaments):
    return {"format": 1, "printer": H2S_06, "upload_units": "mm", "filaments": list(filaments)}


def test_a_split_filaments_second_name_taken_takes_the_next_free_number():
    result, left_out = convert(one_document(
        a_filament("A", "Generic PETG @BBL H2S", "Generic PLA @BBL H2S",
                   "Generic PETG-CF @BBL H2S"),
        a_filament("A 2", "Generic PETG @BBL H2S"),
        a_filament("A 4", "Generic PETG @BBL H2S")))
    assert_valid(result)
    assert sorted((f["name"], f["catalog_filament"]) for f in result["filaments"]["added"]) == [
        ("A", "Generic PETG"), ("A 2", "Generic PETG"), ("A 3", "Generic PLA"),
        ("A 4", "Generic PETG"), ("A 5", "Generic PETG-CF")]
    assert left_out == []


def test_a_split_name_cut_to_forty_characters_stays_unique():
    stem = "N" * 40
    result, _ = convert(one_document(
        a_filament(stem, "Generic PETG @BBL H2S", "Generic PLA @BBL H2S"),
        a_filament("N" * 38 + " 2", "Generic PETG @BBL H2S")))
    assert_valid(result)
    assert sorted(f["name"] for f in result["filaments"]["added"]) == \
        sorted([stem, "N" * 38 + " 2", "N" * 38 + " 3"])


@pytest.mark.parametrize("filament", ["", " @BBL H2S", " @"])
def test_a_profile_whose_filament_names_no_catalog_filament_is_left_out_and_reported(filament):
    result, left_out = convert(one_document(
        a_filament("A", "Generic PETG @BBL H2S", filament)))
    assert_valid(result)
    assert [p["name"] for p in result["filaments"]["added"][0]["profiles"]] == ["P0"]
    assert left_out == [{"filament": "A", "profile": "P1",
                         "why": "its filament profile names no catalog filament"}]


def test_a_filament_with_every_profile_left_out_is_left_out_and_reported():
    result, left_out = convert(one_document(a_filament("A", ""),
                                            a_filament("B", "Generic PETG @BBL H2S")))
    assert_valid(result)
    assert [f["name"] for f in result["filaments"]["added"]] == ["B"]
    assert left_out == [{"filament": "A", "profile": "P0",
                         "why": "its filament profile names no catalog filament"}]


def test_a_catalog_filament_past_eighty_characters_is_cut_to_eighty():
    long_name = "Z" * 81
    result, left_out = convert(one_document(a_filament("A", long_name + " @BBL H2S")))
    assert_valid(result)
    assert result["filaments"]["added"][0]["catalog_filament"] == "Z" * 80
    assert left_out == []


# The read that runs it.

@pytest.fixture
def app(tmp_path, clock, standin):
    log = Lines()
    app = front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    app.lines = log
    yield app
    shut(app, standin)


def test_a_read_after_converting_the_review_shapes_never_answers_unusable(app, tmp_path):
    client = app.test_client()
    sign_in(client)
    document = one_document(
        a_filament("A", "Generic PETG @BBL H2S", "Generic PLA @BBL H2S"),
        a_filament("A 2", "Generic PETG @BBL H2S"),
        a_filament("B", "", "Generic PLA @BBL H2S", " @BBL H2S", "Q" * 90 + " @BBL H2S"))
    path = tmp_path / "state" / "config" / "dev-group.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(document))
    first = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    second = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    assert first["unusable"] is None and second["unusable"] is None
    assert second == first
    names = sorted(f["name"] for f in second["configuration"]["filaments"])
    assert names == ["A", "A 2", "A 3", "B", "B 2", "G-Flex PETG", "PETG", "PLA"]
    # The two profiles left out are reported once, in the line of the conversion.
    lines = app.lines.events("configuration_converted_left_out")
    assert len(lines) == 1 and lines[0]["group"] == "dev-group"
    assert [(item["filament"], item["profile"]) for item in lines[0]["left_out"]] == \
        [("B", "P0"), ("B", "P2")]
