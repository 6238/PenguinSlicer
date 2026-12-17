"""The built-in default in format 2, the front server's own file
(`penguin_front/default_configuration_2.json`), held to the contract
(contracts/configuration.md, "To be built: format 2, an Onshape group's differences"): the
contract's example byte for byte, its `default_version` derived from `changes`, the built-in
default's ids, the three words of `layers` and no field outside the entry's shape. Its read
and merge are 1F's; this holds the file only."""

import json
import re
from pathlib import Path

import pytest

import penguin_front

FILE = Path(penguin_front.__file__).with_name("default_configuration_2.json")
EXAMPLE = (Path(__file__).resolve().parents[2] / "contracts" / "examples" / "to-be-built" /
           "configuration-default-2.json")
DEFAULT = json.loads(FILE.read_text())

#: The fields of the built-in default, of a filament and of the entry of a profile: required,
#: then optional.
DOCUMENT = ({"format", "default_version", "upload_units", "filaments", "dropped", "changes"},
            set())
FILAMENT = ({"id", "name", "catalog_filament", "profiles"}, {"note"})
PROFILE = ({"id", "name", "purpose", "layers"}, {"overrides", "filament_overrides", "note"})
LAYERS = {"thin", "medium", "thick"}
DEFAULT_ID = re.compile(r"d[a-z0-9]{0,15}")


def _filaments_and_profiles(document):
    """Every filament (with its profiles) the file holds, dropped ones included: the offered
    filaments, each whole filament of `dropped`, and each dropped profile under the id of its
    filament. Gives (filament id, filament or None, [profiles])."""
    found = [(f["id"], f, f["profiles"]) for f in document["filaments"]]
    for item in document["dropped"]:
        if "profile" in item and "filament" in item and set(item) == {"filament", "profile"}:
            found.append((item["filament"], None, [item["profile"]]))
        else:
            found.append((item["id"], item, item["profiles"]))
    return found


def _fields(value, shape):
    required, optional = shape
    return required <= set(value) and set(value) <= required | optional


def test_the_file_is_the_contracts_example_byte_for_byte():
    assert FILE.read_bytes() == EXAMPLE.read_bytes()


def test_the_document_holds_the_fields_of_format_2_and_no_other():
    assert DEFAULT["format"] == 2
    assert _fields(DEFAULT, DOCUMENT), sorted(DEFAULT)
    assert "download_printers" not in DEFAULT
    assert DEFAULT["upload_units"] in ("in", "mm")


def test_default_version_is_the_last_changes_date_a_full_stop_and_the_count():
    changes = DEFAULT["changes"]
    assert changes, "the built-in default carries at least the G-Flex PETG change"
    assert DEFAULT["default_version"] == f"{changes[-1]['at']}.{len(changes)}"
    for item in changes:
        assert set(item) == {"at", "lines"} and re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["at"])
    assert [item["at"] for item in changes] == sorted(item["at"] for item in changes)


def test_every_id_has_the_built_in_defaults_form_and_is_unique_where_it_must_be():
    filament_ids = []
    profile_ids = {}
    for filament_id, _filament, profiles in _filaments_and_profiles(DEFAULT):
        filament_ids.append(filament_id)
        profile_ids.setdefault(filament_id, []).extend(p["id"] for p in profiles)
    # A dropped profile names the filament it was under, which is not a second filament.
    whole = [f["id"] for f in DEFAULT["filaments"]] + \
        [d["id"] for d in DEFAULT["dropped"] if "id" in d]
    assert len(whole) == len(set(whole))
    for identifier in filament_ids + [p for ids in profile_ids.values() for p in ids]:
        assert DEFAULT_ID.fullmatch(identifier), identifier
        assert len(identifier) != 8, identifier       # the wizard's and the conversion's form
    for filament_id, ids in profile_ids.items():
        assert len(ids) == len(set(ids)), filament_id


@pytest.mark.parametrize("identifier,usable", [
    ("d", True), ("dpetg", True), ("d" + "a" * 15, True), ("d" + "a" * 16, False),
    ("petg", False), ("dPETG", False), ("d-petg", False), ("", False)])
def test_the_ids_form_holds_what_the_contract_says(identifier, usable):
    assert bool(DEFAULT_ID.fullmatch(identifier)) is usable


def test_every_filament_and_profile_has_exactly_the_entrys_fields():
    for _filament_id, filament, profiles in _filaments_and_profiles(DEFAULT):
        if filament is not None:
            assert _fields(filament, FILAMENT), sorted(filament)
            assert isinstance(filament["catalog_filament"], str)
            assert " @" not in filament["catalog_filament"]
        for profile in profiles:
            assert _fields(profile, PROFILE), sorted(profile)
            assert profile["layers"] in LAYERS, profile["id"]


def test_a_dropped_entry_is_read_by_the_checks_too():
    # The file's `dropped` is empty today; the checks above read a dropped filament and a
    # dropped profile when there are some.
    document = {**DEFAULT, "dropped": [
        {"id": "dold", "name": "Old", "catalog_filament": "Generic PLA", "profiles": [
            {"id": "doldstd", "name": "Standard", "purpose": "p", "layers": "medium"}]},
        {"filament": "dpetg", "profile": {"id": "dpetgold", "name": "Old", "purpose": "p",
                                          "layers": "thick"}}]}
    found = _filaments_and_profiles(document)
    assert ("dold", document["dropped"][0], document["dropped"][0]["profiles"]) in found
    assert ("dpetg", None, [document["dropped"][1]["profile"]]) in found
