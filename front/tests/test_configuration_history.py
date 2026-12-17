"""An Onshape group's configuration history (docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "The history"; contracts/wizard-front-server.md, "To be built:
the configuration format 2, its history and the catalog", "The history"): the heads, documents
and unusable copies under `config-history/<group>/`, retention of 100, the line
`configuration_history_failed`, the lines between two merged configurations, PenguinSlicer's
entries shown only where they reached the Onshape group, the printer entries' writer, and the
three history routes.

The merged configurations of the entries' own tests are built in the test (`merged_of`), and
most route tests stand in for the route's one call to the merge
(`history_routes.current_configuration`); the tests under "The route over the Onshape group's
real differences" run it whole, over stored differences and unit 1F's real merge."""

import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

import penguin_front
from front_helpers import DEV_GROUP, Lines, front, sign_in
from penguin_front import configuration_history as history
from penguin_front import history_routes
from penguin_front.buckets import BucketUnavailable, FolderBucket

ROOT = Path(__file__).resolve().parents[2]
TO_BE_BUILT = ROOT / "contracts" / "examples" / "to-be-built"
DEFAULT = json.loads(Path(penguin_front.__file__).with_name("default_configuration_2.json")
                     .read_text())
GROUP = "dev-group"
USER = {"id": "dev-user", "name": "Development User"}
SAVE = "q7m2c9xk4h8d1v6tz3pa"
PRINTER_ENTRY = "f4j7m2x9c5v8b1n6q3wk"
#: A save's differences as the front server writes them, `saved` included.
DIFFERENCES = {"format": 2,
               "saved": {"save": SAVE, "by": {"name": "Alex Chen"}, "at": "2026-12-15T23:32:04Z"},
               "filaments": {"changed": [{"id": "dpetg", "name": "Black PETG"}]}}


def at(text):
    """Seconds since the epoch of an RFC 3339 UTC time."""
    return datetime.fromisoformat(text).timestamp()


def merged_of(default=DEFAULT, *, drop=(), rename=None, extra=(), download=()):
    """A merged configuration built by hand: the built-in default's filaments, without the
    filament ids in `drop`, with names changed by `rename` ({id: name}), with the whole
    filaments `extra` added, and `download` as its `download_printers`."""
    filaments = [copy.deepcopy(f) for f in default["filaments"] if f["id"] not in drop]
    for filament in filaments:
        if rename and filament["id"] in rename:
            filament["name"] = rename[filament["id"]]
    filaments.extend(copy.deepcopy(list(extra)))
    filaments.sort(key=lambda f: f["name"].casefold())
    return {"format": 2, "upload_units": default["upload_units"], "filaments": filaments,
            "download_printers": list(download)}


@pytest.fixture
def bucket(tmp_path, clock):
    return FolderBucket(tmp_path / "state", clock)


@pytest.fixture
def log():
    return Lines()


def save(bucket, log, entry=SAVE, *, lines=None, differences=None, unusable=None,
         put_back=None, from_file=None):
    history.record_save(bucket, log, group=GROUP, entry=entry, user=USER, revision="r-new",
                        based_on="r-old", default_version="2026-12-14.1", put_back=put_back,
                        from_file=from_file,
                        lines=lines if lines is not None else
                        [{"what": "filament", "how": "renamed", "name": "Black PETG",
                          "old_name": "PETG"}],
                        differences=differences if differences is not None else
                        {**DIFFERENCES, "saved": {**DIFFERENCES["saved"], "save": entry}},
                        unusable=unusable)


def stored(tmp_path, name):
    return tmp_path / "state" / "config-history" / GROUP / name


def entry_id(number):
    """A save id of the right form, different for each number."""
    return f"{number:020d}".translate(str.maketrans("0123456789", "abcdefghij"))


# Writing a save's entry.

def test_a_save_writes_its_document_and_then_its_head(tmp_path, bucket, log):
    save(bucket, log)
    head = json.loads(stored(tmp_path, f"{SAVE}.json").read_text())
    assert head == {"format": 1, "entry": SAVE, "at": "2026-12-15T23:32:04Z", "user": USER,
                    "kind": "save", "revision": "r-new", "based_on": "r-old",
                    "default_version": "2026-12-14.1", "put_back": None,
                    "lines": [{"what": "filament", "how": "renamed", "name": "Black PETG",
                               "old_name": "PETG"}]}
    assert json.loads(stored(tmp_path, f"{SAVE}.document.json").read_text()) == DIFFERENCES
    assert not stored(tmp_path, f"{SAVE}.unusable").exists()
    assert log.events("configuration_history_failed") == []


def test_a_save_from_a_file_keeps_the_files_group_and_entry_in_its_head(tmp_path, bucket,
                                                                       log):
    save(bucket, log, from_file={"group": "1234", "entry": "w2n8k4q7x1m5c9v3b6zt"},
         put_back=None)
    head = json.loads(stored(tmp_path, f"{SAVE}.json").read_text())
    assert head["from_file"] == {"group": "1234", "entry": "w2n8k4q7x1m5c9v3b6zt"}


def test_a_put_back_names_the_entry_put_back(tmp_path, bucket, log):
    save(bucket, log, put_back="w2n8k4q7x1m5c9v3b6zt")
    head = json.loads(stored(tmp_path, f"{SAVE}.json").read_text())
    assert head["put_back"] == "w2n8k4q7x1m5c9v3b6zt" and "from_file" not in head


def test_the_save_time_is_the_clocks_when_the_differences_carry_none(tmp_path, bucket, log,
                                                                      clock):
    save(bucket, log, differences={"format": 2})
    head = json.loads(stored(tmp_path, f"{SAVE}.json").read_text())
    assert head["at"] == datetime.fromtimestamp(clock.now(), timezone.utc) \
        .strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_unusable_documents_bytes_are_kept_unchanged_on_the_save_that_replaced_it(
        tmp_path, bucket, log):
    unusable = b'{"format": 2, "colour": "#ff0000"}\n\xff not even text'
    save(bucket, log, unusable=unusable)
    assert stored(tmp_path, f"{SAVE}.unusable").read_bytes() == unusable


def test_an_unusable_document_over_256_kb_is_not_copied(tmp_path, bucket, log):
    save(bucket, log, unusable=b" " * (history.MAX_UNUSABLE_BYTES + 1))
    assert not stored(tmp_path, f"{SAVE}.unusable").exists()
    assert stored(tmp_path, f"{SAVE}.json").exists()


def test_a_repeated_save_writes_one_entry_and_keeps_the_first(tmp_path, bucket, log):
    save(bucket, log)
    first = stored(tmp_path, f"{SAVE}.json").read_bytes()
    save(bucket, log, lines=[{"what": "section", "how": "changed", "name": "PETG"}])
    assert stored(tmp_path, f"{SAVE}.json").read_bytes() == first
    assert sorted(p.name for p in stored(tmp_path, "").iterdir()) == \
        [f"{SAVE}.document.json", f"{SAVE}.json"]


def test_a_repeat_writes_the_head_its_first_try_did_not(tmp_path, bucket, log):
    stored(tmp_path, "").mkdir(parents=True)
    stored(tmp_path, f"{SAVE}.document.json").write_text("{}")  # the first try stopped here
    save(bucket, log)
    assert json.loads(stored(tmp_path, f"{SAVE}.json").read_text())["entry"] == SAVE
    assert json.loads(stored(tmp_path, f"{SAVE}.document.json").read_text()) == DIFFERENCES


def test_a_failure_to_write_is_a_line_and_never_raises(tmp_path, clock, log):
    (tmp_path / "state").write_text("a file where the bucket's folder should be")
    broken = FolderBucket(tmp_path / "state", clock)
    save(broken, log)
    [line] = log.events("configuration_history_failed")
    assert line["group"] == GROUP and line["entry"] == SAVE and line["user_key"] == "dev-user"
    assert line["exception_class"] == "BucketUnavailable" and line["frames"]


def test_more_than_50_lines_keep_50_and_count_the_rest(tmp_path, bucket, log):
    lines = [{"what": "profile", "how": "added", "name": f"P{n}", "filament": "PETG"}
             for n in range(73)]
    save(bucket, log, lines=lines)
    kept = json.loads(stored(tmp_path, f"{SAVE}.json").read_text())["lines"]
    assert kept == lines[:50] + [{"what": "more", "count": 23}]


def test_a_head_is_at_most_16_kb_whatever_its_lines(tmp_path, bucket, log):
    lines = [{"what": "replaced_from_file", "how": "changed", "name": "x" * 40,
              "value": "y" * 120, "file_name": "z" * 120} for _ in range(50)]
    save(bucket, log, lines=lines)
    head = stored(tmp_path, f"{SAVE}.json").read_bytes()
    assert len(head) <= history.MAX_HEAD_BYTES
    kept = json.loads(head)["lines"]
    assert kept[-1]["what"] == "more" and kept[:-1] == lines[:len(kept) - 1]
    assert len(kept) - 1 + kept[-1]["count"] == 50


def test_the_101st_entry_deletes_the_oldest_head_and_its_files(tmp_path, bucket, log, clock):
    for number in range(101):
        clock.advance(60)
        moment = datetime.fromtimestamp(clock.now(), timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
        entry = entry_id(number)
        save(bucket, log, entry, unusable=b"old" if number == 0 else None,
             differences={"format": 2, "saved": {"save": entry, "by": {"name": "A"},
                                                 "at": moment}})
    names = {p.name for p in stored(tmp_path, "").iterdir()}
    oldest = entry_id(0)
    assert not {f"{oldest}.json", f"{oldest}.document.json", f"{oldest}.unusable"} & names
    assert len([n for n in names if n.endswith(".document.json")]) == 100
    assert len([n for n in names if not n.endswith(".document.json")]) == 100
    assert log.events("configuration_history_failed") == []


def test_retention_orders_by_the_heads_at_not_by_the_order_written(tmp_path, bucket, log):
    # The entry written last is the oldest by its `at`: it is the one deleted.
    for number in range(101):
        entry = entry_id(number)
        stamp = "2026-12-01T00:00:00Z" if number == 100 else f"2026-12-02T00:{number // 60:02d}:{number % 60:02d}Z"
        save(bucket, log, entry, differences={"format": 2, "saved": {
            "save": entry, "by": {"name": "A"}, "at": stamp}})
    names = {p.name for p in stored(tmp_path, "").iterdir()}
    assert f"{entry_id(100)}.json" not in names and f"{entry_id(0)}.json" in names


# Printer entries.

PRINTER_LINES = [{"what": "printer", "how": "added", "name": "Shop H2S",
                  "connector_name": "Shop computer"},
                 {"what": "nozzle", "how": "removed", "name": "Shop H2S", "nozzle": "0.4"}]


def test_a_printer_entry_writes_a_head_and_no_document(tmp_path, bucket, log, clock):
    history.record_printers(bucket, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES)
    head = json.loads(stored(tmp_path, f"{PRINTER_ENTRY}.json").read_text())
    assert head == {"format": 1, "entry": PRINTER_ENTRY,
                    "at": datetime.fromtimestamp(clock.now(), timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "user": USER, "kind": "printers", "put_back": None, "lines": PRINTER_LINES}
    assert not stored(tmp_path, f"{PRINTER_ENTRY}.document.json").exists()


def test_a_repeated_printer_entry_writes_nothing(tmp_path, bucket, log, clock):
    history.record_printers(bucket, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES)
    first = stored(tmp_path, f"{PRINTER_ENTRY}.json").read_bytes()
    clock.advance(3600)
    history.record_printers(bucket, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES[:1])
    assert stored(tmp_path, f"{PRINTER_ENTRY}.json").read_bytes() == first


@pytest.mark.parametrize("line", [
    {"what": "printer", "how": "added", "name": "Shop H2S", "serial": "planted-serial"},
    {"what": "printer", "how": "added", "name": "Shop H2S", "access_code": "12345678"},
    {"what": "printer", "how": "added", "name": "Shop H2S", "address": "planted-address"},
    {"what": "filament", "how": "added", "name": "PETG"},
    {"what": "printer", "how": "changed", "name": "Shop H2S"},
    {"what": "printer", "how": "added"},
    {"what": "printer", "how": "added", "name": 7},
    "printer added",
])
def test_a_printer_entry_refuses_any_field_but_its_own(tmp_path, bucket, log, line):
    with pytest.raises(ValueError):
        history.record_printers(bucket, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                                lines=[line])
    assert not stored(tmp_path, "").exists()


@pytest.mark.parametrize("user", [{"id": "dev-user", "name": "D", "email": "planted"},
                                  {"id": "dev-user"}, "dev-user"])
def test_a_printer_entry_refuses_a_user_of_another_shape(tmp_path, bucket, log, user):
    with pytest.raises(ValueError):
        history.record_printers(bucket, log, group=GROUP, user=user, entry=PRINTER_ENTRY,
                                lines=PRINTER_LINES)


@pytest.mark.parametrize("entry", ["short", "F4J7M2X9C5V8B1N6Q3WK", "../../config/dev-group",
                                   "f4j7m2x9c5v8b1n6q3w/"])
def test_a_printer_entry_refuses_an_id_of_another_form(bucket, log, entry):
    with pytest.raises(ValueError):
        history.record_printers(bucket, log, group=GROUP, user=USER, entry=entry,
                                lines=PRINTER_LINES)


def test_a_printer_entry_raises_on_a_failure_to_write(tmp_path, clock, log):
    (tmp_path / "state").write_text("a file where the bucket's folder should be")
    with pytest.raises(BucketUnavailable):
        history.record_printers(FolderBucket(tmp_path / "state", clock), log, group=GROUP,
                                user=USER, entry=PRINTER_ENTRY, lines=PRINTER_LINES)


def test_printer_entries_count_toward_the_100_kept(tmp_path, bucket, log, clock):
    save(bucket, log)  # 2026-12-15, older than every printer entry below
    for number in range(100):
        clock.advance(2_000_000 if number == 0 else 60)
        history.record_printers(bucket, log, group=GROUP, user=USER, entry=entry_id(number),
                                lines=PRINTER_LINES)
    names = {p.name for p in stored(tmp_path, "").iterdir()}
    assert f"{SAVE}.json" not in names and f"{SAVE}.document.json" not in names
    assert len(names) == 100


# The lines between two merged configurations.

def profile(pid, name, **fields):
    return {"id": pid, "name": name, "purpose": "anything", "layers": "medium", **fields}


def filament(fid, name, *profiles, **fields):
    return {"id": fid, "name": name, "catalog_filament": "Generic PETG",
            "profiles": list(profiles), **fields}


def test_no_change_gives_no_line():
    assert history.lines_between(merged_of(), merged_of()) == []


def test_a_filament_added_names_its_profiles():
    added = filament("k3v9q2ma", "Orange PETG", profile("p1p1p1p1", "Structural"),
                     profile("p2p2p2p2", "Draft"))
    assert history.lines_between(merged_of(), merged_of(extra=[added])) == [
        {"what": "filament", "how": "added", "name": "Orange PETG",
         "profiles": ["Structural", "Draft"]}]


def test_a_filament_removed_and_one_renamed():
    assert history.lines_between(merged_of(), merged_of(drop=["dpla"],
                                                        rename={"dpetg": "Black PETG"})) == [
        {"what": "filament", "how": "renamed", "name": "Black PETG", "old_name": "PETG"},
        {"what": "filament", "how": "removed", "name": "PLA"}]


def test_the_examples_lines_in_the_examples_order():
    """The contract's example of a save: a filament renamed, one added, one removed, a
    profile removed and a printer type for download added."""
    old = merged_of()
    new = merged_of(drop=["dpla"], rename={"dpetg": "Black PETG"},
                    extra=[filament("k3v9q2ma", "Orange PETG", profile("p1p1p1p1",
                                                                       "Structural"))],
                    download=[{"printer": "Bambu Lab X1 Carbon 0.4 nozzle",
                               "nozzle_flow": "standard"}])
    petg = next(f for f in new["filaments"] if f["id"] == "dpetg")
    petg["profiles"] = [p for p in petg["profiles"] if p["id"] != "dpetgdraft"]
    example = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-history.json")
                         .read_text())
    assert history.lines_between(old, new) == example["entries"][2]["lines"]


def test_each_change_of_a_profile_is_its_own_line():
    old = merged_of()
    new = merged_of()
    petg = next(f for f in new["filaments"] if f["id"] == "dpetg")
    by_id = {p["id"]: p for p in petg["profiles"]}
    by_id["dpetgstruct"]["layers"] = "thick"
    by_id["dpetgpulley"]["purpose"] = "pulleys, now"
    by_id["dpetgmount"]["overrides"] = {**by_id["dpetgmount"].get("overrides", {}),
                                        "wall_loops": "9"}
    by_id["dpetgdraft"]["name"] = "Quick"
    petg["profiles"].append(profile("n3n3n3n3", "New one"))
    pla = next(f for f in new["filaments"] if f["id"] == "dpla")
    pla["profiles"][0]["filament_overrides"] = {"fan_max_speed": "50"}
    assert history.lines_between(old, new) == [
        {"what": "profile_layers", "how": "changed", "name": "Structural", "filament": "PETG",
         "value": "thick"},
        {"what": "profile_purpose", "how": "changed", "name": "Pulley", "filament": "PETG"},
        {"what": "profile_settings", "how": "changed", "name": "Mount", "filament": "PETG"},
        {"what": "profile", "how": "renamed", "name": "Quick", "old_name": "Draft",
         "filament": "PETG"},
        {"what": "profile", "how": "added", "name": "New one", "filament": "PETG"},
        {"what": "profile_settings", "how": "changed", "name": "Standard", "filament": "PLA"}]


def test_a_profile_removed_names_its_filament_as_it_is_now():
    new = merged_of(rename={"dpla": "Grey PLA"})
    pla = next(f for f in new["filaments"] if f["id"] == "dpla")
    pla["profiles"].append(profile("s2s2s2s2", "Second"))
    old = copy.deepcopy(new)
    pla["profiles"].pop()
    pla_old = next(f for f in old["filaments"] if f["id"] == "dpla")
    pla_old["name"] = "PLA"
    assert history.lines_between(old, new) == [
        {"what": "filament", "how": "renamed", "name": "Grey PLA", "old_name": "PLA"},
        {"what": "profile", "how": "removed", "name": "Second", "filament": "Grey PLA"}]


def test_printer_types_for_download_compared_by_printer_type():
    x1 = {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}
    a1 = {"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}
    old = merged_of(download=[x1, a1])
    new = merged_of(download=[{"printer": "Bambu Lab X1 Carbon 0.6 nozzle",
                               "nozzle_flow": "high_flow"},
                              {"printer": "Bambu Lab P1S 0.4 nozzle",
                               "nozzle_flow": "standard"}])
    assert history.lines_between(old, new) == [
        {"what": "download_printer", "how": "removed", "name": "Bambu Lab A1",
         "printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"},
        {"what": "download_printer", "how": "added", "name": "Bambu Lab P1S",
         "printer": "Bambu Lab P1S 0.4 nozzle", "nozzle_flow": "standard"},
        {"what": "download_printer", "how": "changed", "name": "Bambu Lab X1 Carbon",
         "printer": "Bambu Lab X1 Carbon 0.6 nozzle", "nozzle_flow": "high_flow"}]


def test_a_change_no_row_covers_is_its_sections_line():
    new = merged_of()
    next(f for f in new["filaments"] if f["id"] == "dpetg")["note"] = "Dry it first."
    next(f for f in new["filaments"] if f["id"] == "dpla")["profiles"][0]["note"] = "Slow."
    new["upload_units"] = "in"
    assert history.lines_between(merged_of(), new) == [
        {"what": "section", "how": "changed", "name": "PETG"},
        {"what": "section", "how": "changed", "name": "PLA"},
        {"what": "section", "how": "changed", "name": history.UPLOAD_UNITS_SECTION}]


def test_the_merges_marks_are_no_change_of_the_user():
    new = merged_of()
    next(f for f in new["filaments"] if f["id"] == "dpla")["no_longer_offered"] = True
    next(f for f in new["filaments"] if f["id"] == "dpetg")["display_suffix"] = \
        " (PenguinSlicer)"
    assert history.lines_between(merged_of(), new) == []


# PenguinSlicer's entries, worked out from the built-in default's `changes`.

def default_with(*lines, at="2026-12-14"):
    """The built-in default with one more item of `changes`, dated `at`."""
    document = copy.deepcopy(DEFAULT)
    document["changes"].append({"at": at, "lines": list(lines)})
    return document


EARLY_HEAD = "2026-12-10T08:00:00Z"
STRUCTURAL_THIN = {"what": "profile_layers", "how": "changed", "id": "dpetgstruct",
                   "name": "Structural", "filament": "PETG", "value": "thin"}


def shown(default, merged, differences=None, oldest=EARLY_HEAD):
    return history.default_entries(default, merged, differences, oldest)


def test_an_entry_of_the_built_in_default_in_the_routes_shape():
    assert shown(DEFAULT, merged_of()) == [
        {"entry": "default2026121400001", "at": "2026-12-14", "by": {"name": "PenguinSlicer"},
         "kind": "default", "put_back": None, "has_document": False,
         "lines": [{"what": "filament", "how": "added", "name": "G-Flex PETG",
                    "profiles": ["Standard"]}]}]


def test_an_added_line_shows_only_where_the_filament_reached_the_group():
    assert shown(DEFAULT, merged_of(drop=["dgflex"])) == []  # removed, or left out by a name


def test_a_removed_line_shows_only_where_the_filament_left():
    removed = {"what": "filament", "how": "removed", "id": "dpla", "name": "PLA"}
    default = default_with(removed, at="2026-12-16")
    [_, entry] = shown(default, merged_of(drop=["dpla"]))
    assert entry["lines"] == [{"what": "filament", "how": "removed", "name": "PLA"}]
    kept = merged_of()
    next(f for f in kept["filaments"] if f["id"] == "dpla")["no_longer_offered"] = True
    assert [e["entry"] for e in shown(default, kept)] == ["default2026121400001"]


def test_a_changed_line_shows_only_where_the_groups_own_value_does_not_hold_the_field():
    default = default_with(STRUCTURAL_THIN, at="2026-12-16")
    entries = shown(default, merged_of())
    assert entries[1]["entry"] == "default2026121600002" and entries[1]["lines"] == [
        {key: value for key, value in STRUCTURAL_THIN.items() if key != "id"}]
    own = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgstruct", "layers": "thick"}]}}]}}
    assert len(shown(default, merged_of(), own)) == 1
    other_field = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgstruct", "purpose": "load"}]}}]}}
    assert len(shown(default, merged_of(), other_field)) == 2


def test_a_rename_by_the_default_does_not_reach_a_group_that_renamed_it_itself():
    renamed = {"what": "filament", "how": "renamed", "id": "dpla", "name": "PLA Basic",
               "old_name": "PLA"}
    default = default_with(renamed, at="2026-12-16")
    own = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "Grey PLA"}]}}
    assert len(shown(default, merged_of(), own)) == 1
    assert len(shown(default, merged_of())) == 2


def test_an_element_with_no_line_left_shows_nothing_and_others_keep_their_lines():
    removed = {"what": "filament", "how": "removed", "id": "dpla", "name": "PLA"}
    default = default_with(removed, STRUCTURAL_THIN, at="2026-12-16")
    [_, entry] = shown(default, merged_of())  # PLA did not leave: only the layers line
    assert [line["what"] for line in entry["lines"]] == ["profile_layers"]
    no_structural = merged_of(drop=["dpetg"])  # PLA stayed, Structural did not reach
    assert [e["entry"] for e in shown(default, no_structural)] == ["default2026121400001"]


def test_a_group_made_after_the_elements_date_sees_none_and_a_group_with_no_head_none():
    assert shown(DEFAULT, merged_of(), oldest="2026-12-14T23:00:00Z") == []
    assert shown(DEFAULT, merged_of(), oldest="2026-12-15T00:00:00Z") == []
    assert shown(DEFAULT, merged_of(), oldest=None) == []
    assert len(shown(DEFAULT, merged_of(), oldest="2026-12-13T23:59:59Z")) == 1


# The routes.

@pytest.fixture
def app(tmp_path, clock, log, monkeypatch):
    monkeypatch.setattr(history_routes, "current_configuration",
                        lambda group: (None, merged_of()))
    return front(tmp_path, clock, log)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


@pytest.fixture
def state(app):
    return app.extensions["penguin_front"]["state_bucket"]


def get(client, path, **headers):
    return client.get(f"/api/configuration/history{path}", headers={**DEV_GROUP, **headers})


def put_entries(state, log, clock):
    """A save of Tue 12-15, a printer entry and a save of Wed 12-16, as in the contract's
    example."""
    save(state, log)
    clock.advance(at("2026-12-16T17:40:12+00:00") - clock.now())
    history.record_printers(state, log, group=GROUP, user={"id": "u2", "name": "Sam Rivera"},
                            entry=PRINTER_ENTRY, lines=PRINTER_LINES[:1])
    later = "w2n8k4q7x1m5c9v3b6zt"
    history.record_save(state, log, group=GROUP, entry=later,
                        user={"id": "u2", "name": "Sam Rivera"}, revision="r3",
                        based_on="r-new", default_version="2026-12-14.1", put_back=None,
                        from_file=None,
                        lines=[{"what": "profile_layers", "how": "changed",
                                "name": "Structural", "filament": "Black PETG",
                                "value": "thick"}],
                        differences={"format": 2, "saved": {"save": later,
                                                            "by": {"name": "Sam Rivera"},
                                                            "at": "2026-12-16T18:05:41Z"}},
                        unusable=None)


def test_the_history_newest_first_with_the_built_in_defaults_entry(client, state, log, clock):
    first = "e1e1e1e1e1e1e1e1e1e1"
    clock.advance(at("2026-12-13T10:00:00+00:00") - clock.now())
    history.record_printers(state, log, group=GROUP, user=USER, entry=first,
                            lines=PRINTER_LINES[:1])
    put_entries(state, log, clock)
    answer = get(client, "")
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    entries = answer.get_json()["entries"]
    assert [(e["entry"], e["kind"], e["has_document"], e["by"]) for e in entries] == [
        ("w2n8k4q7x1m5c9v3b6zt", "save", True, {"name": "Sam Rivera"}),
        (PRINTER_ENTRY, "printers", False, {"name": "Sam Rivera"}),
        (SAVE, "save", True, {"name": "Development User"}),
        ("default2026121400001", "default", False, {"name": "PenguinSlicer"}),
        (first, "printers", False, {"name": "Development User"})]
    example = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-history.json")
                         .read_text())
    assert [set(e) for e in entries[:4]] == [set(e) for e in example["entries"]]
    assert entries[1]["lines"] == example["entries"][1]["lines"]
    assert entries[3] == example["entries"][3]


def test_a_built_in_default_entry_is_placed_before_that_days_heads(client, state, log, clock):
    clock.advance(at("2026-12-14T00:30:00+00:00") - clock.now())
    history.record_printers(state, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES[:1])
    entries = get(client, "").get_json()["entries"]
    # The group's first entry is of the element's own day, so the element is not after it.
    assert [e["entry"] for e in entries] == [PRINTER_ENTRY]


def test_a_group_with_no_entry_has_an_empty_history(client):
    assert get(client, "").get_json() == {"entries": []}


def test_the_history_refuses_a_group_the_cookie_does_not_list(client):
    answer = get(client, "", **{"X-PenguinSlicer-Group": "another-group"})
    assert answer.status_code == 403
    assert answer.get_json()["code"] == "front.group_not_allowed"


def test_the_history_is_signed_in(app):
    answer = app.test_client().get("/api/configuration/history", headers=DEV_GROUP)
    assert answer.status_code == 401


def test_one_saves_differences_for_put_back(client, state, log):
    save(state, log)
    answer = get(client, f"/{SAVE}")
    assert answer.status_code == 200
    assert answer.get_json() == {"entry": SAVE, "differences": DIFFERENCES}


def test_an_entry_with_no_document_is_404_configuration_save_unknown(client, state, log):
    history.record_printers(state, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES)
    for entry in (PRINTER_ENTRY, "y5c8n1r4t7w2k6p9q3xm", "default2026121400001"):
        answer = get(client, f"/{entry}")
        assert answer.status_code == 404
        example = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-save-unknown.json")
                             .read_text())
        assert answer.get_json() == {
            **example,
            "detail": f"No history document for the entry {entry} of this Onshape group."}


@pytest.mark.parametrize("entry, code", [
    ("short", "front.bad_request"), ("Q7M2C9XK4H8D1V6TZ3PA", "front.bad_request"),
    ("q7m2c9xk4h8d1v6tz3pa0", "front.bad_request"),
    ("q7m2c9xk4h8d1v6t/3pa", "front.no_such_request"),  # another path
    ("q7m2c9xk4h8d1v6tz3p%00", "front.bad_request"),
    ("..%2F..%2Fconfig%2Fdev-group", "front.no_such_request"),  # the app's rule on %2F
    ("q7m2c9xk4h8d1v6t%2F3pa", "front.no_such_request")])
@pytest.mark.parametrize("suffix", ["", "/file"])
def test_an_entry_id_of_another_form_is_refused_before_any_read(client, monkeypatch, entry,
                                                               code, suffix):
    def no_read(*_args, **_kwargs):
        raise AssertionError("the bucket was read")

    bucket = client.application.extensions["penguin_front"]["state_bucket"]
    for method in ("get", "open", "list"):
        monkeypatch.setattr(bucket, method, no_read)
    answer = get(client, f"/{entry}{suffix}")
    assert answer.get_json()["code"] == code
    assert answer.status_code == (400 if code == "front.bad_request" else 404)


def test_a_document_of_a_newer_format_is_front_unexpected(client, tmp_path):
    # Written by a newer front server during a deploy's overlap: never misread.
    stored(tmp_path, "").mkdir(parents=True)
    stored(tmp_path, f"{SAVE}.document.json").write_text('{"format": 3}')
    answer = get(client, f"/{SAVE}")
    assert answer.status_code == 500 and answer.get_json()["code"] == "front.unexpected"


def test_the_history_answers_the_state_bucket_unreachable(client, monkeypatch):
    bucket = client.application.extensions["penguin_front"]["state_bucket"]

    def unavailable(*_args, **_kwargs):
        raise BucketUnavailable("the store did not answer")

    monkeypatch.setattr(bucket, "list", unavailable)
    monkeypatch.setattr(bucket, "get", unavailable)
    monkeypatch.setattr(bucket, "open", unavailable)
    for path in ("", f"/{SAVE}", f"/{SAVE}/file"):
        answer = get(client, path)
        assert answer.status_code == 503
        assert answer.get_json()["code"] == "front.state_bucket_unreachable"


# The route over the Onshape group's real differences and unit 1F's real merge
# (`history_routes.current_configuration`, no stand-in): PenguinSlicer's entry adding G-Flex
# PETG is shown only where G-Flex PETG is in the group's merged configuration.

#: Differences that hold to the rules and remove G-Flex PETG from the Onshape group.
NO_GFLEX = {"format": 2, "filaments": {"removed": ["dgflex"]}}


@pytest.fixture
def real_client(tmp_path, clock, log):
    client = front(tmp_path, clock, log).test_client()
    sign_in(client)
    state = client.application.extensions["penguin_front"]["state_bucket"]
    # A head older than the built-in default's element, so the element can be shown.
    clock.advance(at("2026-12-13T10:00:00+00:00") - clock.now())
    history.record_printers(state, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES[:1])
    return client


def store_differences(tmp_path, document):
    path = tmp_path / "state" / "config-2" / f"{GROUP}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(document if isinstance(document, bytes) else json.dumps(document).encode())


def entries_shown(client):
    answer = get(client, "")
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return [entry["entry"] for entry in answer.get_json()["entries"]]


def test_penguinslicers_entry_is_shown_over_the_real_merge_of_no_differences(real_client):
    assert entries_shown(real_client) == ["default2026121400001", PRINTER_ENTRY]


def test_penguinslicers_entry_is_hidden_where_the_groups_real_differences_removed_it(
        real_client, tmp_path):
    store_differences(tmp_path, NO_GFLEX)
    assert entries_shown(real_client) == [PRINTER_ENTRY]


@pytest.mark.parametrize("broken", [
    # Rule 4 broken beside a removal of G-Flex PETG: the merge would drop it if it were used.
    {**NO_GFLEX, "upload_units": "furlongs"},
    # Rule 3: an added filament with no profiles, on which the merge itself fails.
    {"format": 2, "filaments": {"added": [{"id": "x"}]}},
    b"not JSON", {**NO_GFLEX, "format": 3}],
    ids=["rule-4", "rule-3", "not-json", "newer-format"])
def test_differences_that_break_a_rule_count_as_none(real_client, tmp_path, broken):
    store_differences(tmp_path, broken)
    assert entries_shown(real_client) == ["default2026121400001", PRINTER_ENTRY]


def test_the_merged_configuration_is_the_real_merge_of_the_stored_differences(
        tmp_path, clock, log):
    from penguin_front.configuration_merge import DEFAULT_2, merged

    app = front(tmp_path, clock, log)
    with app.app_context():
        assert history_routes.current_configuration(GROUP) == (None, merged(DEFAULT_2, None))
        store_differences(tmp_path, NO_GFLEX)
        assert history_routes.current_configuration(GROUP) == (
            NO_GFLEX, merged(DEFAULT_2, NO_GFLEX))


# The configuration file, for Download.

FILE_FIELDS = {"kind", "format", "group", "group_name", "entry", "at", "by", "default_version",
               "differences"}


def file_of(client, entry):
    answer = get(client, f"/{entry}/file")
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return answer, json.loads(answer.get_data())


def test_a_saves_file_holds_its_differences_as_saved(client, state, log, clock):
    put_entries(state, log, clock)
    answer, body = file_of(client, SAVE)
    assert answer.headers["Content-Disposition"] == \
        'attachment; filename="penguinslicer-dev-group-2026-12-15.json"'
    assert answer.headers["Content-Type"].startswith("application/json")
    assert body == {"kind": "penguinslicer_configuration", "format": 1, "group": GROUP,
                    "group_name": "Development Group", "entry": SAVE,
                    "at": "2026-12-15T23:32:04Z", "by": {"name": "Development User"},
                    "default_version": "2026-12-14.1", "differences": DIFFERENCES}
    example = json.loads((TO_BE_BUILT / "configuration-file.json").read_text())
    assert set(body) == set(example) == FILE_FIELDS


def test_a_printer_entrys_file_holds_the_newest_save_before_it_and_no_printer(
        client, state, log, clock):
    put_entries(state, log, clock)
    answer, body = file_of(client, PRINTER_ENTRY)
    assert set(body) == FILE_FIELDS
    assert body["entry"] == PRINTER_ENTRY and body["by"] == {"name": "Sam Rivera"}
    assert body["at"] == "2026-12-16T17:40:12Z" and body["differences"] == DIFFERENCES
    assert "Shop" not in answer.get_data(as_text=True)


def test_the_files_date_is_the_entrys_in_pacific_time(client, state, log, clock):
    clock.advance(at("2026-12-16T05:00:00+00:00") - clock.now())  # 21:00 on 12-15, Pacific
    history.record_printers(state, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES)
    answer, body = file_of(client, PRINTER_ENTRY)
    assert answer.headers["Content-Disposition"] == \
        'attachment; filename="penguinslicer-dev-group-2026-12-15.json"'
    assert body["differences"] == {"format": 2}  # no save at or before it: none kept


def test_the_built_in_defaults_entrys_file(client, state, log, clock):
    clock.advance(at("2026-12-15T12:00:00+00:00") - clock.now())
    history.record_printers(state, log, group=GROUP, user=USER, entry=PRINTER_ENTRY,
                            lines=PRINTER_LINES)
    answer, body = file_of(client, "default2026121400001")
    assert answer.headers["Content-Disposition"] == \
        'attachment; filename="penguinslicer-dev-group-2026-12-14.json"'
    assert body == {"kind": "penguinslicer_configuration", "format": 1, "group": GROUP,
                    "group_name": "Development Group", "entry": "default2026121400001",
                    "at": "2026-12-14", "by": {"name": "PenguinSlicer"},
                    "default_version": "2026-12-14.1", "differences": {"format": 2}}


def test_the_file_of_an_entry_not_kept_is_404(client, state, log):
    save(state, log)
    for entry in ("y5c8n1r4t7w2k6p9q3xm", "default2099010100001", "default2026121400002"):
        answer = get(client, f"/{entry}/file")
        assert answer.status_code == 404
        assert answer.get_json()["code"] == "front.configuration_save_unknown"
