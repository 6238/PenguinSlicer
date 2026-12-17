"""Format 1 turned into differences (docs/specs/2026-12-15-editing-a-groups-configuration-
design-details.md, "Format 1 turned into differences"; contracts/configuration.md, "Format
2, an Onshape group's differences"; the plan's decision 6: the conversion asks the slice service).

The pure conversion (`differences_of`) is tested on answers built here from the contract's
examples; the read that runs it (`GET /api/configuration?shape=new`) against the stand-in for
the slice service, for what only the route shows: what it asks, what it writes and when it
writes nothing."""

import copy
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front import configuration_formats as formats
from penguin_front.configuration_formats import (catalog_request, derived_id,
                                                 differences_of)
from penguin_front.configuration_merge import DEFAULT_2, merged

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
DEFAULT_1 = json.loads((EXAMPLES / "configuration-default.json").read_text())
HAND_WRITTEN = json.loads((EXAMPLES / "configuration-hand-written.json").read_text())
TABLE = json.loads((EXAMPLES / "settings-table-2.json").read_text())
ENTRIES = json.loads((EXAMPLES / "slice-http" / "catalog-entries.json").read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
H2S_06 = "Bambu Lab H2S 0.6 nozzle"
THIN, MEDIUM, THICK = (f"0.18mm Balanced Quality @BBL H2S 0.6 nozzle",
                       f"0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
                       f"0.30mm Standard @BBL H2S 0.6 nozzle")
MADE_UP = "0.21mm Made Up @BBL H2S 0.6 nozzle"


def answer_for(asked, extra=()):
    """The slice service's answer to `POST /catalog/entries` for `asked` (the conversion's
    request), from the contract's example: each name asked that the example's processes or
    `extra` (made-up sets: (name, layer height, values)) hold is a named process, the rest
    lost."""
    answer = copy.deepcopy(ENTRIES)
    known = {p["name"]: p for p in answer["processes"]}
    for name, height, values in extra:
        known[name] = {"name": name, "layer_height": height, "fits": [],
                       "standard_speeds_on_high_flow": False}
        answer["process_values"][name] = values
    names = asked.get("process_names", [])
    answer["named_processes"] = [known[n] for n in names if n in known]
    answer["lost"]["processes"] = [n for n in names if n not in known]
    answer["lost"]["filaments"] = []
    return answer


def convert(document, *, default=DEFAULT_2, extra=(), table=TABLE):
    asked = catalog_request(document, table)
    return differences_of(document, default=default, default_1=DEFAULT_1, table=table,
                          entries=answer_for(asked, extra))


def profile_of(configuration, filament, profile):
    found = next(f for f in configuration["filaments"] if f["name"] == filament)
    return next(p for p in found["profiles"] if p["name"] == profile)


def one_profile(process, overrides=None, printer=H2S_06, name="Ours"):
    item = {"name": name, "purpose": "ours", "printer": printer,
            "filament": "Generic PETG-CF @BBL H2S", "process": process}
    if overrides is not None:
        item["overrides"] = overrides
    return {"format": 1, "printer": printer, "upload_units": "mm", "filaments": [
        {"name": "PETG-CF", "colour": "#5a5a5a", "profiles": [item]}]}


def test_todays_default_converts_to_no_differences():
    assert convert(DEFAULT_1) == {"format": 2}


def test_todays_default_converted_keeps_g_flex_petg_as_the_default_entry():
    result = merged(DEFAULT_2, convert(DEFAULT_1))
    gflex = next(f for f in result["filaments"] if f["id"] == "dgflex")
    assert gflex["profiles"][0]["filament_overrides"]["filament_id"] == "PMPE20"
    assert gflex == next(f for f in merged(DEFAULT_2, None)["filaments"]
                         if f["id"] == "dgflex")


def test_a_field_equal_to_todays_default_follows_the_built_in_default_as_it_moves():
    later = copy.deepcopy(DEFAULT_2)
    later["filaments"][0]["profiles"][0]["purpose"] = "load-bearing parts, now in new words"
    result = merged(later, convert(DEFAULT_1, default=later))
    assert profile_of(result, "PETG", "Structural")["purpose"] == \
        "load-bearing parts, now in new words"


@pytest.mark.parametrize("profile, layers", [
    (("PETG", "Structural"), "medium"), (("PETG", "Mount"), "medium"),
    (("PLA", "Standard"), "medium"), (("G-Flex PETG", "Standard"), "medium"),
    (("PETG", "Draft"), "thick"), (("PETG", "Pulley"), "thin")])
def test_each_built_in_default_profile_converts_to_its_word_with_no_carried_change(
        profile, layers):
    """The table of converted profiles (docs/specs/2026-12-15-group-profiles-design-
    details.md, "The built-in default's profiles, converted"), on today's default saved as an
    Onshape group's document with every profile changed (so each is converted, not followed)."""
    document = copy.deepcopy(DEFAULT_1)
    for item in document["filaments"]:
        for each in item["profiles"]:
            each["purpose"] = "changed, so converted"
    result = merged(DEFAULT_2, convert(document))
    got = profile_of(result, *profile)
    old = next(p for f in DEFAULT_1["filaments"] if f["name"] == profile[0]
               for p in f["profiles"] if p["name"] == profile[1])
    assert got["layers"] == layers and got["overrides"] == old["overrides"]


@pytest.mark.parametrize("process, layers", [(MEDIUM, "medium"), (THICK, "thick"),
                                             (THIN, "thin")])
def test_a_process_of_the_row_becomes_its_word_with_no_added_override(process, layers):
    added = convert(one_profile(process, {"wall_loops": "4"}))["filaments"]["added"][0]
    assert added["profiles"][0]["layers"] == layers
    assert added["profiles"][0]["overrides"] == {"wall_loops": "4"}


def test_a_set_the_row_does_not_hold_takes_the_nearest_word_and_its_differing_values():
    values = dict(ENTRIES["process_values"][MEDIUM], layer_height="0.21", wall_loops="3",
                  sparse_infill_density="25%")
    result = convert(one_profile(MADE_UP, {"wall_loops": "5"}),
                     extra=[(MADE_UP, 0.21, values)])
    entry = result["filaments"]["added"][0]["profiles"][0]
    # 0.21 mm is as near Thin (0.18) as Medium (0.24): a tie goes to Medium. The user's own
    # override wins; layer height follows the nozzle and the layers, so it is not carried.
    assert entry["layers"] == "medium"
    assert entry["overrides"] == {"wall_loops": "5", "sparse_infill_density": "25%"}


def test_a_set_nearer_thick_takes_thick():
    values = dict(ENTRIES["process_values"][THICK], layer_height="0.28")
    made_up = "0.28mm Made Up @BBL H2S 0.6 nozzle"
    entry = convert(one_profile(made_up), extra=[(made_up, 0.28, values)])
    assert entry["filaments"]["added"][0]["profiles"][0]["layers"] == "thick"


def test_a_process_the_catalog_lacks_gives_medium_and_no_override():
    entry = convert(one_profile(MADE_UP))["filaments"]["added"][0]["profiles"][0]
    assert entry["layers"] == "medium" and entry["overrides"] == {}


def test_a_process_name_past_the_routes_bounds_is_never_sent_and_reads_as_lost():
    long_name = "0.24mm " + "x" * 120 + " @BBL H2S 0.6 nozzle"
    document = one_profile(long_name)
    assert long_name not in catalog_request(document, TABLE)["process_names"]
    entry = convert(document)["filaments"]["added"][0]["profiles"][0]
    assert entry["layers"] == "medium" and entry["overrides"] == {}


def test_past_the_routes_count_of_names_the_rest_are_never_sent_and_read_as_lost():
    document = one_profile(MEDIUM)
    template = document["filaments"][0]["profiles"][0]
    document["filaments"] = [
        {"name": f"F{n}", "colour": "#000000", "profiles": [
            dict(template, name=f"P{m}", process=f"0.{n:02d}{m}mm Set @BBL H2S 0.6 nozzle")
            for m in range(6)]} for n in range(20)]
    asked = catalog_request(document, TABLE)["process_names"]
    assert len(asked) == formats.MAX_PROCESS_NAMES == 100
    beyond = document["filaments"][19]["profiles"][5]["process"]
    assert beyond not in asked
    result = convert(document)
    lost = next(f for f in result["filaments"]["added"] if f["name"] == "F19")
    assert lost["profiles"][5]["layers"] == "medium"


def test_a_printer_the_catalog_lacks_gives_no_entry_and_the_defaults_printer_for_layers():
    printer = "Bambu Lab Q9 0.6 nozzle"
    document = one_profile(THICK, printer=printer)
    assert catalog_request(document, TABLE)["printers"] == [
        {"printer": H2S_06, "nozzle_flow": "high_flow"}]
    result = convert(document)
    assert "download_printers" not in result
    assert result["filaments"]["added"][0]["profiles"][0]["layers"] == "thick"


@pytest.mark.parametrize("printer, flow", [("Bambu Lab H2S 0.4 nozzle", "high_flow"),
                                           ("Bambu Lab A1 0.4 nozzle", "standard"),
                                           ("Bambu Lab H2S 0.2 nozzle", "standard")])
def test_a_printer_of_the_catalog_becomes_the_printer_type_for_download(printer, flow):
    table = copy.deepcopy(TABLE)
    table["catalog"]["printers"] += [
        {**TABLE["catalog"]["printers"][1], "name": "Bambu Lab H2S 0.2 nozzle",
         "nozzle_diameter_mm": 0.2, "nozzle_flow": flow_}
        for flow_ in ("standard", "high_flow")]
    result = convert(one_profile(MEDIUM, printer=printer), table=table)
    assert result["download_printers"] == [{"printer": printer, "nozzle_flow": flow}]
    assert catalog_request(one_profile(MEDIUM, printer=printer), table)["printers"] == \
        [{"printer": printer, "nozzle_flow": flow}]


def test_a_set_two_words_of_the_row_name_becomes_medium():
    # The H2S's 0.2 mm row names one set as Thin and Medium (thin_as_medium), as the real
    # table of layers does for the H2S and P2S 0.2 mm nozzles: Medium is preferred.
    small = "Bambu Lab H2S 0.2 nozzle"
    row = ENTRIES["layers"][small]
    assert row["thin"] == row["medium"] != row["thick"]
    table = copy.deepcopy(TABLE)
    table["catalog"]["printers"].append(
        {**TABLE["catalog"]["printers"][1], "name": small, "nozzle_diameter_mm": 0.2,
         "nozzle_flow": "standard"})
    result = convert(one_profile(row["medium"], printer=small), table=table)
    assert result["filaments"]["added"][0]["profiles"][0]["layers"] == "medium"


def test_a_top_level_note_and_the_colours_are_dropped_and_the_result_is_valid():
    document = dict(copy.deepcopy(HAND_WRITTEN))
    result = convert(document)
    text = json.dumps(result)
    assert "note" not in result and '"colour":' not in text
    assert formats.parse_differences(text.encode()) == (result, None)


def test_the_hand_written_example_keeps_every_filament_and_profile_and_the_defaults():
    result = merged(DEFAULT_2, convert(HAND_WRITTEN))
    assert result["upload_units"] == "in"
    assert sorted(f["name"] for f in result["filaments"]) == \
        ["Black PETG", "G-Flex PETG", "Orange PETG", "PETG", "PETG-CF", "PLA"]
    black = next(f for f in result["filaments"] if f["name"] == "Black PETG")
    assert black["catalog_filament"] == "Generic PETG"
    assert [(p["name"], p["layers"], p["overrides"]) for p in black["profiles"]] == [
        ("Structural", "medium", {"wall_loops": "4", "sparse_infill_density": "40%",
                                  "sparse_infill_pattern": "gyroid"}),
        ("Draft", "thick", {})]
    cf = next(f for f in result["filaments"] if f["name"] == "PETG-CF")
    assert cf["catalog_filament"] == "Generic PETG-CF" and cf["profiles"][0]["name"] == \
        "Stiff bracket"


def test_a_filament_on_two_catalog_filaments_is_split():
    document = one_profile(MEDIUM)
    first = document["filaments"][0]["profiles"][0]
    document["filaments"][0]["profiles"].append(
        dict(first, name="Plain", filament="Generic PLA @BBL H2S"))
    added = convert(document)["filaments"]["added"]
    assert [(f["name"], f["catalog_filament"], [p["name"] for p in f["profiles"]])
            for f in added] == [("PETG-CF", "Generic PETG-CF", ["Ours"]),
                                ("PETG-CF 2", "Generic PLA", ["Plain"])]


def test_a_default_filament_or_profile_the_old_document_lacks_is_not_removed():
    document = copy.deepcopy(DEFAULT_1)
    document["filaments"] = document["filaments"][:1]
    document["filaments"][0]["profiles"] = document["filaments"][0]["profiles"][:1]
    assert convert(document) == {"format": 2}


def test_a_changed_override_of_a_default_profile_is_written_name_by_name():
    document = copy.deepcopy(DEFAULT_1)
    structural = document["filaments"][0]["profiles"][0]
    structural["overrides"]["wall_loops"] = "8"
    del structural["overrides"]["top_shell_layers"]
    structural["overrides"]["brim_type"] = "no_brim"
    assert convert(document) == {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [
            {"id": "dpetgstruct", "overrides": {"brim_type": "no_brim",
                                                "top_shell_layers": None,
                                                "wall_loops": "8"}}]}}]}}


def test_an_added_profile_under_a_default_filament_is_added_there():
    document = copy.deepcopy(DEFAULT_1)
    pla = document["filaments"][1]
    pla["profiles"].append(dict(pla["profiles"][0], name="Fine", process=THIN))
    result = convert(document)
    added = result["filaments"]["changed"][0]["profiles"]["added"][0]
    assert result["filaments"]["changed"][0]["id"] == "dpla"
    assert (added["name"], added["layers"], len(added["id"])) == ("Fine", "thin", 8)


@pytest.mark.parametrize("name", ["G-Flex PETG", "Tough flex"])
def test_a_filament_on_the_own_g_flex_profile_is_matched_to_the_defaults_g_flex(name):
    document = copy.deepcopy(DEFAULT_1)
    document["filaments"][2]["name"] = name
    result = convert(document)
    assert "added" not in result.get("filaments", {})
    if name == "G-Flex PETG":
        assert result == {"format": 2}
    else:
        assert result["filaments"]["changed"] == [{"id": "dgflex", "name": "Tough flex"}]


def test_a_profile_added_under_the_own_g_flex_profile_keeps_g_flex_petgs_values():
    document = copy.deepcopy(DEFAULT_1)
    gflex = document["filaments"][2]
    gflex["profiles"].append(dict(gflex["profiles"][0], name="Draft", process=THICK))
    added = convert(document)["filaments"]["changed"][0]["profiles"]["added"][0]
    assert added["filament_overrides"] == \
        DEFAULT_2["filaments"][2]["profiles"][0]["filament_overrides"]


def test_derived_ids_are_stable_eight_characters_never_the_defaults_form():
    one = derived_id("f", "Orange PETG", set())
    assert one == derived_id("f", "Orange PETG", set())
    assert len(one) == 8 and formats.ID.fullmatch(one) and not formats.is_default_id(one)
    assert derived_id("p", "Orange PETG", set()) != one


def test_a_derived_id_that_collides_replaces_its_last_character_by_a_digit():
    first = derived_id("f", "Orange PETG", set())
    second = derived_id("f", "Orange PETG", {first})
    assert second == first[:7] + "0"
    assert derived_id("f", "Orange PETG", {first, second}) == first[:7] + "1"


def test_the_conversion_is_the_same_on_every_read():
    assert convert(HAND_WRITTEN) == convert(copy.deepcopy(HAND_WRITTEN))


# The read that runs it.

@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, standin):
    app = front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def place(tmp_path, document):
    path = tmp_path / "state" / "config" / "dev-group.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(document if isinstance(document, bytes) else json.dumps(document).encode())
    return path


def read_new(client):
    return client.get("/api/configuration?shape=new", headers=GROUP)


def asked_entries(standin):
    return [json.loads(r.body) for r in standin.requests
            if (r.method, r.path) == ("POST", "/catalog/entries")]


def test_the_first_read_converts_and_writes_the_differences_once(client, tmp_path,
                                                                 standin, log):
    place(tmp_path, HAND_WRITTEN)
    first = read_new(client)
    assert first.status_code == 200
    stored = tmp_path / "state" / "config-2" / "dev-group.json"
    written = json.loads(stored.read_bytes())
    assert written["format"] == 2 and first.get_json()["differences"] == written
    assert first.get_json()["revision"] is not None
    assert asked_entries(standin) == [{"printers": [{"printer": H2S_06,
                                                     "nozzle_flow": "high_flow"}],
                                       "filaments": [], "process_names": [MEDIUM, THICK]}]
    second = read_new(client)
    assert second.get_json() == first.get_json() and len(asked_entries(standin)) == 1
    # A conversion is no edit: no history entry and no edit line.
    assert [line for line in log.lines if line["event"].startswith("configuration")] == []


def test_a_read_after_a_restart_reads_the_written_differences_and_converts_no_more(
        app, client, tmp_path, clock, standin, log):
    # A front server restarted (the plan's "Stage boundaries", stage 1): the conversion is
    # written once, `if_absent`, and the next front server over the same state bucket reads
    # it, never asking the slice service to convert again.
    from penguin_front import buckets

    conditions = []
    real_put = buckets.FolderBucket.put

    def put(bucket, name, data, **condition):
        conditions.append((name, condition))
        return real_put(bucket, name, data, **condition)

    place(tmp_path, HAND_WRITTEN)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(buckets.FolderBucket, "put", put)
        first = read_new(client).get_json()
    assert conditions == [("config-2/dev-group.json", {"if_absent": True})]
    shut(app, standin)
    restarted = front(tmp_path, clock, Lines(), PENGUIN_SLICE_URL=standin.url)
    try:
        again = restarted.test_client()
        sign_in(again)
        assert read_new(again).get_json() == first
    finally:
        shut(restarted, standin)
    assert len(asked_entries(standin)) == 1


def test_while_the_slice_service_is_unreachable_the_read_writes_nothing(client, tmp_path,
                                                                        standin):
    place(tmp_path, HAND_WRITTEN)
    standin.unreachable()
    answer = read_new(client)
    assert answer.status_code == 503
    assert answer.get_json()["code"] == "front.slice_unreachable"
    assert not (tmp_path / "state" / "config-2").exists()


def test_a_slice_service_of_before_answers_the_read_as_unreachable(client, tmp_path, standin):
    place(tmp_path, HAND_WRITTEN)
    standin.before = True
    assert read_new(client).status_code == 503
    assert not (tmp_path / "state" / "config-2").exists()


def test_a_lost_race_reads_the_winners_differences(client, tmp_path, standin, monkeypatch):
    place(tmp_path, HAND_WRITTEN)
    winner = {"format": 2, "upload_units": "in"}
    from penguin_front import configuration

    real = configuration._convert

    def converted_while_another_wrote(*args, **kwargs):
        result = real(*args, **kwargs)
        target = tmp_path / "state" / "config-2" / "dev-group.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(winner))
        return result

    monkeypatch.setattr(configuration, "_convert", converted_while_another_wrote)
    answer = read_new(client).get_json()
    assert answer["differences"] == winner


def test_an_invalid_format_1_document_is_unusable_and_nothing_is_written(client, tmp_path,
                                                                         standin):
    place(tmp_path, dict(HAND_WRITTEN, printer=7))
    answer = read_new(client).get_json()
    assert answer["differences"] is None and answer["revision"] is None
    assert answer["unusable"] == {"why": "the field printer is not text (rule 4)"}
    assert answer["configuration"] == merged(DEFAULT_2, None)
    assert not (tmp_path / "state" / "config-2").exists() and asked_entries(standin) == []
