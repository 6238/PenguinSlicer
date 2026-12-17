"""The configuration as a page of before reads it, format 1: the built-in default, reading,
and the default served in place of an invalid document with its log line (README-details.md,
"The configuration"; contracts/configuration.md; contracts/wizard-front-server.md, "`GET`
/api/configuration`"). Format 1 is never written: a save is format 2's
(test_configuration_save.py)."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from front_helpers import KEY, Lines, front, sign_in
from penguin_front import configuration
from penguin_front.cookie import COOKIE_NAME, CookieKey, Identity

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
PACKAGE = Path(__file__).resolve().parents[1] / "src" / "penguin_front"
DEFAULT = json.loads((EXAMPLES / "configuration-default.json").read_text())
HAND_WRITTEN = json.loads((EXAMPLES / "configuration-hand-written.json").read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    return front(tmp_path, clock, log)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


@pytest.fixture
def saved(tmp_path):
    """The development group's saved document: write it as given (bytes, or JSON of an
    object) and give its path."""
    path = tmp_path / "state" / "config" / "dev-group.json"

    def place(document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(document if isinstance(document, bytes)
                         else json.dumps(document).encode())
        return path

    return place


def read(client, **headers):
    return client.get("/api/configuration", headers={**GROUP, **headers})


# The built-in default.

def test_the_front_servers_copy_of_the_default_is_the_contracts_file():
    assert (PACKAGE / "default_configuration.json").read_bytes() == \
        (EXAMPLES / "configuration-default.json").read_bytes()


def test_a_group_with_no_document_gets_the_default(client):
    answer = read(client)
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    assert answer.get_json() == {"configuration": DEFAULT, "source": "default",
                                 "name": "PenguinSlicer default", "revision": None}


def test_the_default_is_valid_by_the_front_servers_own_rules():
    assert configuration.parse((PACKAGE / "default_configuration.json").read_bytes()) == \
        (DEFAULT, None)


# Reading.

def test_a_groups_valid_document_is_answered_with_its_name_and_revision(client, saved):
    path = saved(HAND_WRITTEN)
    answer = read(client).get_json()
    assert answer == {"configuration": HAND_WRITTEN, "source": "group",
                      "name": "Development Group",
                      "revision": hashlib.sha256(path.read_bytes()).hexdigest()}


def test_the_group_may_be_named_in_the_query_of_the_get(client, saved):
    saved(HAND_WRITTEN)
    answer = client.get("/api/configuration", query_string={"group": "dev-group"})
    assert answer.get_json()["source"] == "group"


def test_a_read_for_a_group_the_cookie_does_not_list_is_refused(client, log):
    answer = client.get("/api/configuration",
                        headers={"X-PenguinSlicer-Group": "61a9c0d2e4b7f80012345678"})
    assert answer.status_code == 403
    assert answer.get_json()["code"] == "front.group_not_allowed"
    assert log.events("refused")


def test_a_read_without_a_sign_in_is_refused(app):
    answer = app.test_client().get("/api/configuration", headers=GROUP)
    assert answer.get_json()["code"] == "front.not_signed_in"


def test_each_group_reads_its_own_document(app, clock, tmp_path):
    other = tmp_path / "state" / "config" / "61a9c0d2e4b7f80012345678.json"
    other.parent.mkdir(parents=True)
    other.write_text(json.dumps(HAND_WRITTEN))
    client = app.test_client()
    client.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(Identity(
        "u1", "Alex Chen", (("61a9c0d2e4b7f80012345678", "6238 (Popcorn Penguins)"),
                            ("6202bb11c0ffee0098765432", "FRC 1678")), None,
        int(clock.now()))))
    first = client.get("/api/configuration",
                       headers={"X-PenguinSlicer-Group": "61a9c0d2e4b7f80012345678"})
    second = client.get("/api/configuration",
                        headers={"X-PenguinSlicer-Group": "6202bb11c0ffee0098765432"})
    assert first.get_json()["name"] == "6238 (Popcorn Penguins)"
    assert first.get_json()["source"] == "group" and second.get_json()["source"] == "default"


def test_a_state_bucket_that_cannot_be_read_is_a_quiet_retry(tmp_path, clock):
    (tmp_path / "blocked").write_bytes(b"")
    app = front(tmp_path, clock, PENGUIN_STATE_DIR=str(tmp_path / "blocked"))
    client = app.test_client()
    sign_in(client)
    save = client.put("/api/configuration", headers=GROUP, json={
        "based_on": None, "save": "w2n8k4q7x1m5c9v3b6zt", "differences": {"format": 2}})
    for answer in (read(client), client.get("/api/configuration?shape=new", headers=GROUP),
                   save):
        assert answer.status_code == 503
        report = answer.get_json()
        assert report["code"] == "front.state_bucket_unreachable"
        assert report["retryable"] is True


# An invalid saved document: the default in its place, the file untouched, one line.

def changed(change):
    document = copy.deepcopy(HAND_WRITTEN)
    change(document)
    return document


def dropping(*keys):
    def change(document):
        target = document
        for key in keys[:-1]:
            target = target[key]
        del target[keys[-1]]
    return change


def setting(value, *keys):
    def change(document):
        target = document
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return change


P0 = ("filaments", 0, "profiles", 0)
INVALID = [
    # 1: too large, not JSON, not a JSON object.
    (1, "", b'{"format": 1, "note": "' + b"x" * 262_144 + b'"}'),
    (1, "", b"{not json"),
    (1, "", b"\xff\xfe\x00"),
    (1, "", b"[1, 2]"),
    (1, "", b""),
    # Nested deeper than Python's reader goes (40,000 bytes, under the 256 kB): not JSON.
    (1, "", b"[" * 20_000 + b"]" * 20_000),
    # 2: the format.
    (2, "format", changed(dropping("format"))),
    (2, "format", changed(setting(2, "format"))),
    (2, "format", changed(setting(0, "format"))),
    (2, "format", changed(setting("1", "format"))),
    (2, "format", changed(setting(True, "format"))),
    (2, "format", changed(setting(1.0, "format"))),
    (2, "format", changed(setting([1], "format"))),
    (2, "format", changed(setting({}, "format"))),
    # 3: a field missing or not listed, in the document, a filament or a profile.
    (3, "printer", changed(dropping("printer"))),
    (3, "upload_units", changed(dropping("upload_units"))),
    (3, "filaments", changed(dropping("filaments"))),
    (3, "colour", changed(setting("#ffffff", "colour"))),
    (3, "filaments[1].colour", changed(dropping("filaments", 1, "colour"))),
    (3, "filaments[2].color", changed(setting("#ffffff", "filaments", 2, "color"))),
    (3, "filaments[0].profiles[1].purpose", changed(dropping("filaments", 0, "profiles", 1,
                                                             "purpose"))),
    (3, "filaments[0].profiles[0].process", changed(dropping(*P0, "process"))),
    (3, "filaments[0].profiles", changed(dropping("filaments", 0, "profiles"))),
    (3, "filaments[1].name", changed(dropping("filaments", 1, "name"))),
    (3, "filaments[0].profiles[0].name", changed(dropping(*P0, "name"))),
    (3, "filaments[0].profiles[0].purpose", changed(dropping(*P0, "purpose"))),
    (3, "filaments[0].profiles[0].printer", changed(dropping(*P0, "printer"))),
    (3, "filaments[0].profiles[0].overide", changed(setting({}, *P0, "overide"))),
    # 4: a wrong type, or a row's rule broken.
    (4, "printer", changed(setting(5, "printer"))),
    (4, "upload_units", changed(setting("cm", "upload_units"))),
    (4, "note", changed(setting("n" * 2001, "note"))),
    (4, "note", changed(setting(None, "note"))),
    (4, "filaments", changed(setting([], "filaments"))),
    (4, "filaments", changed(setting({}, "filaments"))),
    (4, "filaments", changed(lambda d: d["filaments"].extend(
        [dict(d["filaments"][0], name=f"F{n}") for n in range(18)]))),
    (4, "filaments[1]", changed(setting("PETG", "filaments", 1))),
    (4, "filaments[0].name", changed(setting("", "filaments", 0, "name"))),
    (4, "filaments[0].name", changed(setting("n" * 41, "filaments", 0, "name"))),
    (4, "filaments[0].name", changed(setting(["Black PETG"], "filaments", 0, "name"))),
    (4, "filaments[0].name", changed(setting({"a": 1}, "filaments", 0, "name"))),
    (4, "filaments[0].profiles[0].name", changed(setting(["x"], *P0, "name"))),
    (4, "filaments[0].profiles[0].name", changed(setting(5, *P0, "name"))),
    (4, "filaments[1].name", changed(setting("Black PETG", "filaments", 1, "name"))),
    (4, "filaments[0].colour", changed(setting("202020", "filaments", 0, "colour"))),
    (4, "filaments[0].colour", changed(setting("#20202", "filaments", 0, "colour"))),
    (4, "filaments[0].colour", changed(setting("#2020202", "filaments", 0, "colour"))),
    (4, "filaments[0].colour", changed(setting("#gggggg", "filaments", 0, "colour"))),
    (4, "filaments[0].colour", changed(setting("#202020\n", "filaments", 0, "colour"))),
    (4, "filaments[1].note", changed(setting(7, "filaments", 1, "note"))),
    (4, "filaments[0].profiles", changed(setting([], "filaments", 0, "profiles"))),
    (4, "filaments[0].profiles", changed(lambda d: d["filaments"][0]["profiles"].extend(
        [dict(d["filaments"][0]["profiles"][0], name=f"P{n}") for n in range(19)]))),
    (4, "filaments[0].profiles[0]", changed(setting(["x"], *P0))),
    (4, "filaments[0].profiles[1].name", changed(setting("Structural", "filaments", 0,
                                                         "profiles", 1, "name"))),
    (4, "filaments[0].profiles[0].name", changed(setting("", *P0, "name"))),
    (4, "filaments[0].profiles[0].purpose", changed(setting("p" * 121, *P0, "purpose"))),
    (4, "filaments[0].profiles[0].purpose", changed(setting("", *P0, "purpose"))),
    (4, "filaments[0].profiles[0].filament", changed(setting(None, *P0, "filament"))),
    (4, "filaments[0].profiles[0].process", changed(setting(["a"], *P0, "process"))),
    (4, "filaments[0].profiles[0].printer", changed(setting(1, *P0, "printer"))),
    (4, "filaments[0].profiles[0].overrides", changed(setting(["4"], *P0, "overrides"))),
    (4, "filaments[0].profiles[0].note", changed(setting(False, *P0, "note"))),
    # 5: a profile's printer not the document's.
    (5, "filaments[2].profiles[0].printer",
     changed(setting("Bambu Lab X1 Carbon 0.4 nozzle", "filaments", 2, "profiles", 0,
                     "printer"))),
    # 6: an override's value not a string, or its name not 1 to 100 characters.
    (6, "filaments[0].profiles[0].overrides.wall_loops",
     changed(setting(4, *P0, "overrides", "wall_loops"))),
    (6, "filaments[0].profiles[0].overrides.wall_loops",
     changed(setting(None, *P0, "overrides", "wall_loops"))),
    (6, "filaments[0].profiles[0].overrides.",
     changed(setting("1", *P0, "overrides", ""))),
    (6, "filaments[0].profiles[0].overrides." + "k" * 101,
     changed(setting("1", *P0, "overrides", "k" * 101))),
]


def case_id(case):
    return f"rule{case[0]}-{case[1] or 'document'}"


@pytest.mark.parametrize("rule, where, document", INVALID, ids=[case_id(c) for c in INVALID])
def test_an_invalid_saved_document_is_answered_as_the_default_left_untouched_and_logged(
        client, saved, log, rule, where, document):
    path = saved(document)
    before, stamp = path.read_bytes(), path.stat().st_mtime_ns
    answer = read(client)
    assert answer.status_code == 200
    body = answer.get_json()
    assert body["configuration"] == DEFAULT and body["source"] == "default"
    assert body["name"] == "PenguinSlicer default"
    assert body["revision"] == hashlib.sha256(before).hexdigest()
    assert path.read_bytes() == before and path.stat().st_mtime_ns == stamp
    [line] = log.events("configuration_invalid")
    assert (line["group"], line["rule"], line["path"]) == ("dev-group", rule, where)
    assert line["why"] and line["revision"] == body["revision"]
    assert log.events("error") == []


def test_a_body_too_large_to_be_read_is_refused_as_a_configuration_too_large_is(client):
    # Under the web server's bound on every body the save's own check refuses it; at the
    # bound and over it, the web server's refusal is the same report but for its detail.
    from penguin_front.server import MAX_BODY_BYTES, large_body_refusal

    read_and_refused = client.put("/api/configuration", headers=GROUP, json={
        "based_on": None, "save": "w2n8k4q7x1m5c9v3b6zt",
        "differences": {"format": 2, "filaments": {"removed": ["d"] * 100_000}}})
    assert read_and_refused.status_code == 422
    status, report = large_body_refusal("PUT", "/api/configuration", MAX_BODY_BYTES + 1)
    expected = read_and_refused.get_json()
    assert status == 422
    assert {k: v for k, v in report.items() if k != "detail"} == \
        {k: v for k, v in expected.items() if k != "detail"}
    assert f"{MAX_BODY_BYTES + 1:,} bytes" in report["detail"]


def test_the_first_rule_broken_is_the_one_named(client, saved, log):
    document = changed(setting("cm", "upload_units"))
    document["extra"] = 1                       # rule 3, after rule 4 in the document
    document["filaments"][0]["profiles"][0]["overrides"]["wall_loops"] = 4   # rule 6
    saved(document)
    read(client)
    assert log.events("configuration_invalid")[0]["rule"] == 3


@pytest.mark.parametrize("change, where", [
    # Rule 6 in the first filament is met before rule 4 in the third.
    (lambda d: (d["filaments"][0]["profiles"][0]["overrides"].update(wall_loops=4),
                d["filaments"][2].update(colour="red")), "filaments[2].colour"),
    # In one profile, rule 5 (its printer) is met before rule 4 (its note).
    (lambda d: d["filaments"][0]["profiles"][0].update(
        printer="Bambu Lab X1 Carbon 0.4 nozzle", note="n" * 2001),
     "filaments[0].profiles[0].note"),
], ids=["rule6-before-rule4", "rule5-before-rule4"])
def test_the_lowest_rule_broken_is_named_though_the_checks_meet_a_higher_one_first(
        client, saved, log, change, where):
    document = changed(change)
    saved(document)
    read(client)
    line = log.events("configuration_invalid")[0]
    assert (line["rule"], line["path"]) == (4, where)


def test_a_wrong_format_of_a_list_or_an_object_is_shown_by_its_kind(client, saved, log):
    saved(changed(setting([1], "format")))
    read(client)
    assert log.events("configuration_invalid")[-1]["why"].startswith("format a list ")
    saved(changed(setting({}, "format")))
    read(client)
    assert log.events("configuration_invalid")[-1]["why"].startswith("format an object ")


def at_the_limits(which):
    """The hand-written example with one field or list at its upper limit."""
    document = copy.deepcopy(HAND_WRITTEN)
    filament, profile = document["filaments"][0], document["filaments"][0]["profiles"][0]
    if which == "name":
        filament["name"] = profile["name"] = "n" * 40
    elif which == "purpose":
        profile["purpose"] = "p" * 120
    elif which == "note":
        document["note"] = filament["note"] = profile["note"] = "n" * 2000
    elif which == "filaments":
        document["filaments"].extend(dict(filament, name=f"F{n}")
                                     for n in range(20 - len(document["filaments"])))
    elif which == "profiles":
        filament["profiles"].extend(dict(profile, name=f"P{n}")
                                    for n in range(20 - len(filament["profiles"])))
    elif which == "override name":
        profile["overrides"]["k" * 100] = "1"
    return document


LIMITS = ["name", "purpose", "note", "filaments", "profiles", "override name"]


@pytest.mark.parametrize("which", LIMITS)
def test_a_document_at_each_upper_limit_is_read_as_the_groups_own(client, saved, which):
    document = at_the_limits(which)
    assert len(document["filaments"]) <= 20
    saved(document)
    answer = read(client).get_json()
    assert answer["source"] == "group" and answer["configuration"] == document


def test_among_one_rule_the_earlier_filament_in_the_list_is_named(client, saved, log):
    document = changed(setting("", "filaments", 2, "name"))
    document["filaments"][1]["colour"] = "red"
    saved(document)
    read(client)
    assert log.events("configuration_invalid")[0]["path"] == "filaments[1].colour"


def test_among_one_rule_the_checks_run_in_a_fixed_order_of_fields_not_the_documents(
        client, saved, log):
    # The hand-written example has note before upload_units; upload_units is checked first.
    document = changed(setting("n" * 2001, "note"))
    document["upload_units"] = "cm"
    saved(document)
    read(client)
    assert log.events("configuration_invalid")[-1]["path"] == "upload_units"
    # filaments comes first in the document; printer is checked first.
    saved({"format": 1, "filaments": [dict(HAND_WRITTEN["filaments"][0], colour="red")],
           "printer": 5, "upload_units": "in"})
    read(client)
    assert log.events("configuration_invalid")[-1]["path"] == "printer"


def test_within_an_object_a_missing_field_is_named_before_one_not_listed(client, saved, log):
    document = changed(dropping("printer"))
    document = {"extra": 1, **document}
    saved(document)
    read(client)
    assert log.events("configuration_invalid")[-1]["path"] == "printer"


def test_a_long_field_name_is_cut_in_the_line_and_the_answer(client, saved, log):
    document = changed(setting(1, "k" * 100_000))
    saved(document)
    read(client)
    line = log.events("configuration_invalid")[-1]
    assert line["rule"] == 3 and len(line["path"]) <= 201 and len(line["why"]) <= 300


def test_a_long_format_is_cut_in_the_line(client, saved, log):
    saved(changed(setting("f" * 100_000, "format")))
    read(client)
    assert len(log.events("configuration_invalid")[-1]["why"]) <= 300


def test_the_hand_written_example_and_its_notes_are_valid(client, saved):
    saved(HAND_WRITTEN)
    assert read(client).get_json()["source"] == "group"


def test_names_are_compared_exactly_so_names_differing_by_case_are_two(client, saved):
    saved(changed(setting("black petg", "filaments", 1, "name")))
    assert read(client).get_json()["source"] == "group"


def test_a_document_of_exactly_256_kb_is_read(client, saved, log):
    document = copy.deepcopy(HAND_WRITTEN)
    document["note"] = ""
    text = json.dumps(document).encode()
    document["note"] = "n" * (262_144 - len(text))
    path = saved(document)
    assert path.stat().st_size == 262_144
    # Read, and found to break rule 4 (a note over 2,000 characters), not rule 1.
    assert read(client).get_json()["source"] == "default"
    assert log.events("configuration_invalid")[0]["rule"] == 4


# Writing: format 1 is never written; a save of format 2 is held by
# test_configuration_save.py, its rules by test_configuration_rules.py.

def test_a_save_for_a_group_the_cookie_does_not_list_is_refused(client, tmp_path):
    answer = client.put("/api/configuration",
                        headers={"X-PenguinSlicer-Group": "61a9c0d2e4b7f80012345678"},
                        json={"based_on": None, "differences": {"format": 2},
                              "save": "w2n8k4q7x1m5c9v3b6zt"})
    assert answer.get_json()["code"] == "front.group_not_allowed"
    assert not (tmp_path / "state" / "config-2").exists()
