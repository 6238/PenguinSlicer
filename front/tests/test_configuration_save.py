"""A save of an Onshape group's differences, `PUT /api/configuration` in format 2
(docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md, "Reading and
saving"; contracts/wizard-front-server.md, "`PUT /api/configuration`, format 2"; the profiles
design's "Inside the editing design's `PUT /api/configuration`").

The history's entry is unit 1H's (`configuration_history.record_save`): here each call to it
is recorded, and what the save hands it is asserted."""

import copy
import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front import configuration, configuration_history
from penguin_front.configuration_merge import DEFAULT_2

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
SAVE_REQUEST = json.loads((EXAMPLES / "wizard-front" / "configuration-save-request.json")
                          .read_text())
SAVED = json.loads((EXAMPLES / "wizard-front" / "configuration-saved.json").read_text())
REPEATED = json.loads((EXAMPLES / "wizard-front" / "configuration-save-repeated.json")
                      .read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}
STORED = Path("state") / "config-2" / "dev-group.json"
A, B, C, D = ("a" * 20, "b" * 20, "c" * 20, "d" * 20)
RENAME = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "White PLA"}]}}
LAYERS = {"format": 2, "filaments": {"changed": [
    {"id": "dpetg", "profiles": {"changed": [{"id": "dpetgstruct", "layers": "thick"}]}}]}}
SETTING = {"format": 2, "filaments": {"changed": [
    {"id": "dpetg", "profiles": {"changed": [
        {"id": "dpetgstruct", "overrides": {"wall_loops": "5"}}]}}]}}


def low_fan(**overrides):
    return {"id": "m4x7b2qe", "name": "Low fan", "purpose": "tall thin parts",
            "layers": "thick", "overrides": {}, "filament_overrides": {}, **overrides}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def recorded(monkeypatch):
    """Every call to the history's `record_save`, as its keyword arguments."""
    calls = []
    monkeypatch.setattr(configuration_history, "record_save",
                        lambda bucket, log, **kwargs: calls.append(kwargs))
    return calls


@pytest.fixture
def app(tmp_path, clock, log, standin, recorded):
    app = front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def save(client, differences, based_on, save_id=A, **extra):
    return client.put("/api/configuration", headers=GROUP, json={
        "differences": differences, "based_on": based_on, "save": save_id, **extra})


def stored(tmp_path):
    return json.loads((tmp_path / STORED).read_bytes())


def checks(standin):
    return [json.loads(r.body) for r in standin.requests
            if (r.method, r.path) == ("POST", "/profiles/check")]


# The first save, and what is written.

def test_the_contracts_save_is_written_with_saved_by_the_server_and_answered(
        client, tmp_path, clock, recorded):
    page_saved = {"save": B, "by": {"name": "Someone Else"}, "at": "2020-01-01T00:00:00Z"}
    body = dict(SAVE_REQUEST["differences"], saved=page_saved)
    answer = save(client, body, None, SAVE_REQUEST["save"])
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    assert set(answer.get_json()) == set(SAVED)
    assert answer.get_json()["name"] == "Development Group"
    document = stored(tmp_path)
    assert document["saved"] == {"save": SAVE_REQUEST["save"],
                                 "by": {"name": "Development User"},
                                 "at": configuration._utc(clock.now())}
    assert {k: v for k, v in document.items() if k != "saved"} == SAVE_REQUEST["differences"]
    [call] = recorded
    assert (call["group"], call["entry"], call["based_on"], call["put_back"],
            call["from_file"], call["unusable"]) == ("dev-group", SAVE_REQUEST["save"], None,
                                                    None, None, None)
    assert call["revision"] == answer.get_json()["revision"]
    assert call["default_version"] == DEFAULT_2["default_version"]
    assert call["differences"] == document
    assert call["user"] == {"id": "dev-user", "name": "Development User"}


def test_the_save_line_carries_the_historys_lines_in_place_of_leaf_paths(
        client, log, monkeypatch, recorded):
    seen = []
    lines = [{"what": "filament", "how": "renamed", "name": "White PLA", "old_name": "PLA"}]

    def lines_between(old, new):
        seen.append(([f["name"] for f in old["filaments"]],
                     [f["name"] for f in new["filaments"]]))
        return lines

    monkeypatch.setattr(configuration_history, "lines_between", lines_between)
    revision = save(client, RENAME, None).get_json()["revision"]
    assert seen == [(["G-Flex PETG", "PETG", "PLA"], ["G-Flex PETG", "PETG", "White PLA"])]
    [line] = log.events("configuration_edited")
    assert (line["group"], line["user_key"], line["user_name"], line["revision"],
            line["lines"]) == ("dev-group", "dev-user", "Development User", revision, lines)
    assert "changes" not in line and recorded[0]["lines"] == lines


# Conditional writes and repeats.

def test_a_stale_based_on_is_front_configuration_changed_and_nothing_is_written(
        client, tmp_path, recorded):
    first = save(client, RENAME, None, A).get_json()["revision"]
    assert save(client, LAYERS, None, B).status_code == 409
    answer = save(client, LAYERS, "0" * 64, C)
    assert (answer.status_code, answer.get_json()["code"]) == \
        (409, "front.configuration_changed")
    assert stored(tmp_path)["saved"]["save"] == A and len(recorded) == 1
    assert save(client, LAYERS, first, D).status_code == 200


def another_save_first(monkeypatch, tmp_path, winner_save):
    """Make the next write of the differences meet another save written just before it: the
    two saves crossed (both read before either wrote), or two front servers answered one save
    each during a deploy's overlap. Only the conditional write tells them apart. Gives the
    winner's bytes."""
    from penguin_front import buckets
    from penguin_front.records import record_bytes

    real_put = buckets.FolderBucket.put
    winner = record_bytes("configuration", dict(LAYERS, saved={
        "save": winner_save, "by": {"name": "Another User"}, "at": "2026-12-17T10:00:00Z"}))
    crossed = []

    def put(bucket, name, data, **condition):
        if name == str(STORED.relative_to("state")) and not crossed:
            crossed.append(condition)
            real_put(bucket, name, winner)
        return real_put(bucket, name, data, **condition)

    monkeypatch.setattr(buckets.FolderBucket, "put", put)
    return winner, crossed


@pytest.mark.parametrize("first", [True, False], ids=["if_absent", "if_marker"])
def test_another_save_written_between_the_read_and_the_write_wins_and_this_one_is_409(
        client, tmp_path, recorded, monkeypatch, first):
    based_on = None if first else save(client, RENAME, None, A).get_json()["revision"]
    recorded.clear()
    winner, crossed = another_save_first(monkeypatch, tmp_path, B)
    answer = save(client, SETTING, based_on, C)
    assert crossed == [{"if_absent": True} if first else {"if_marker": based_on}]
    assert (answer.status_code, answer.get_json()["code"]) == \
        (409, "front.configuration_changed")
    assert (tmp_path / STORED).read_bytes() == winner and recorded == []


def test_a_save_whose_first_try_another_front_server_wrote_is_answered_as_its_repeat(
        client, tmp_path, recorded, monkeypatch):
    winner, _ = another_save_first(monkeypatch, tmp_path, A)
    answer = save(client, LAYERS, None, A)
    assert answer.status_code == 200
    assert (tmp_path / STORED).read_bytes() == winner
    # The entry it lacked is written for the stored document, the repeat's own.
    assert [(call["entry"], call["revision"]) for call in recorded] == \
        [(A, answer.get_json()["revision"])]


def test_a_save_before_any_read_converts_the_format_1_document_and_is_409(
        client, tmp_path, recorded, standin):
    # A page always reads first; a request made by hand that saves before any read must not
    # skip the conversion for good (the review of the whole of stage 1, finding 9).
    hand_written = (EXAMPLES / "configuration-hand-written.json").read_bytes()
    (tmp_path / "state" / "config").mkdir(parents=True)
    (tmp_path / "state" / "config" / "dev-group.json").write_bytes(hand_written)
    answer = save(client, RENAME, None, A)
    assert (answer.status_code, answer.get_json()["code"]) == \
        (409, "front.configuration_changed")
    converted = stored(tmp_path)
    assert "saved" not in converted and converted["upload_units"] == "in"
    read = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    assert read["differences"] == converted
    assert save(client, RENAME, read["revision"], B).status_code == 200
    assert recorded and recorded[-1]["entry"] == B


def test_a_repeat_of_the_stored_save_answers_its_revision_and_writes_its_entry_if_missing(
        client, tmp_path, recorded):
    first = save(client, RENAME, None, A).get_json()
    again = save(client, RENAME, None, A)
    assert again.status_code == 200 and again.get_json() == first
    # The entry is missing (the stand-in history writes nothing): written again.
    assert [call["entry"] for call in recorded] == [A, A]
    head = tmp_path / "state" / "config-history" / "dev-group" / f"{A}.json"
    head.parent.mkdir(parents=True)
    head.write_text("{}")
    assert save(client, RENAME, None, A).get_json() == first and len(recorded) == 2


def test_a_repeat_after_another_users_save_is_answered_repeated(client, tmp_path, recorded):
    first = save(client, RENAME, None, A).get_json()["revision"]
    head = tmp_path / "state" / "config-history" / "dev-group" / f"{A}.json"
    head.parent.mkdir(parents=True)
    head.write_text("{}")
    second = save(client, LAYERS, first, B).get_json()["revision"]
    answer = save(client, RENAME, None, A)
    assert answer.status_code == 200
    assert set(answer.get_json()) == set(REPEATED)
    assert answer.get_json() == {"revision": second, "name": "Development Group",
                                 "repeated": True}
    assert stored(tmp_path)["saved"]["save"] == B


def test_x_then_y_then_x_by_hand_and_x_by_put_back_repeated_are_four_entries_four_revisions(
        client, recorded):
    x = save(client, RENAME, None, A).get_json()["revision"]
    y = save(client, LAYERS, x, B).get_json()["revision"]
    x_again = save(client, RENAME, y, C).get_json()["revision"]
    put_back = save(client, RENAME, x_again, D, put_back=A).get_json()["revision"]
    lost_and_repeated = save(client, RENAME, x_again, D, put_back=A)
    assert lost_and_repeated.get_json()["revision"] == put_back
    assert len({x, y, x_again, put_back}) == 4
    assert [call["entry"] for call in recorded][:4] == [A, B, C, D]
    assert recorded[3]["put_back"] == A


def test_a_put_back_names_when_the_entry_put_back_was_saved(client, tmp_path, recorded):
    x = save(client, RENAME, None, A).get_json()["revision"]
    head = tmp_path / "state" / "config-history" / "dev-group" / f"{A}.json"
    head.parent.mkdir(parents=True)
    head.write_text(json.dumps({"format": 1, "entry": A, "at": "2026-12-15T23:32:04Z"}))
    save(client, LAYERS, x, B, put_back=A)
    assert recorded[-1]["lines"][0] == {"what": "put_back", "how": "changed",
                                        "name": "Development Group",
                                        "value": "2026-12-15T23:32:04Z"}


def test_a_put_back_after_the_default_gained_a_filament_keeps_that_filament(
        client, monkeypatch, recorded):
    later = copy.deepcopy(DEFAULT_2)
    later["filaments"].append({"id": "dpa", "name": "PA6-CF", "catalog_filament": "Generic PA",
                               "profiles": [{"id": "dpas", "name": "Standard", "purpose": "p",
                                             "layers": "medium"}]})
    x = save(client, RENAME, None, A).get_json()["revision"]
    monkeypatch.setattr(configuration, "DEFAULT_2", later)
    save(client, RENAME, x, B, put_back=A)
    read = client.get("/api/configuration?shape=new", headers=GROUP).get_json()
    names = [f["name"] for f in read["configuration"]["filaments"]]
    assert "PA6-CF" in names and "White PLA" in names


# The form, before any read.

@pytest.mark.parametrize("body", [
    [], {"differences": {"format": 2}, "based_on": None},
    {"differences": {"format": 2}, "save": A},
    {"differences": {"format": 2}, "based_on": 5, "save": A},
    {"differences": {"format": 2}, "based_on": "", "save": A},
    {"differences": {"format": 2}, "based_on": None, "save": "a" * 19},
    {"differences": {"format": 2}, "based_on": None, "save": "A" * 20},
    {"differences": {"format": 2}, "based_on": None, "save": "aaaaaaaaa/aaaaaaaaaa"},
    {"differences": {"format": 2}, "based_on": None, "save": A, "put_back": "../" + "a" * 17},
    {"differences": {"format": 2}, "based_on": None, "save": A, "colour": "red"},
    {"differences": {"format": 2}, "based_on": None, "save": A, "put_back": B,
     "from_file": {}},
])
def test_a_save_of_the_wrong_form_is_front_bad_request_before_any_read(client, body, app,
                                                                       monkeypatch):
    bucket = app.extensions["penguin_front"]["state_bucket"]
    monkeypatch.setattr(bucket, "open", lambda name: pytest.fail(f"read {name}"))
    monkeypatch.setattr(bucket, "get", lambda name: pytest.fail(f"read {name}"))
    answer = client.put("/api/configuration", headers=GROUP, json=body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")


def test_a_save_whose_body_is_not_json_is_front_bad_request(client):
    answer = client.put("/api/configuration", headers=GROUP, data=b"{not json")
    assert answer.get_json()["code"] == "front.bad_request"


def test_past_twenty_saves_a_minute_one_user_is_told_to_wait(client, clock, recorded):
    revision = None
    for n in range(20):
        answer = save(client, RENAME if n % 2 else LAYERS, revision, f"{n:020d}")
        assert answer.status_code == 200, answer.get_json()
        revision = answer.get_json()["revision"]
    refused = save(client, RENAME, revision, "x" * 20)
    assert (refused.status_code, refused.get_json()["code"]) == (429, "front.too_many_requests")
    assert int(refused.headers["Retry-After"]) >= 1
    clock.advance(61)
    assert save(client, RENAME, revision, "x" * 20).status_code == 200


# The limits of 20.

def test_a_save_adding_a_twenty_first_filament_is_refused_by_rule_4(client):
    added = [{"id": f"k3v9q2{n:02d}", "name": f"F{n}", "catalog_filament": "Generic PETG",
              "profiles": [low_fan()]} for n in range(18)]
    answer = save(client, {"format": 2, "filaments": {"added": added}}, None)
    assert answer.status_code == 422
    assert answer.get_json()["where"] == {"path": "filaments.added"}
    assert "rule 4" in answer.get_json()["detail"]


def test_a_save_adding_a_twenty_first_profile_is_refused_and_a_put_back_is_not(client):
    added = [low_fan(id=f"m4x7b2{n:02d}", name=f"P{n}") for n in range(17)]
    differences = {"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"added": added}}]}}
    answer = save(client, differences, None)
    assert answer.status_code == 422
    assert answer.get_json()["where"] == {"path": "filaments.changed[0].profiles"}
    assert save(client, differences, None, B, put_back=A).status_code == 200


# The slice service's check.

def test_a_change_of_a_setting_is_checked_with_no_printer(client, standin):
    assert save(client, SETTING, None).status_code == 200
    [asked] = checks(standin)
    structural = DEFAULT_2["filaments"][0]["profiles"][0]
    assert asked == {"printers": [], "profiles": [{
        "path": "filaments.changed[0].profiles.changed[0]", "alias": "Generic PETG",
        "overrides": {**structural["overrides"], "wall_loops": "5"},
        "filament_overrides": {}}]}


@pytest.mark.parametrize("differences", [
    LAYERS, RENAME, {"format": 2, "filaments": {"removed": ["dpla"]}},
    {"format": 2, "filaments": {"added": [{"id": "k3v9q2ma", "name": "Orange PETG",
                                           "catalog_filament": "Generic PETG",
                                           "profiles": [low_fan()]}]}},
], ids=["layers", "rename", "removal", "filament-added-from-the-catalog"])
def test_a_save_that_changes_no_setting_never_asks_and_goes_through_unreachable(
        client, standin, differences):
    standin.profiles_check = "unreachable"
    assert save(client, differences, None).status_code == 200
    assert checks(standin) == []


def test_only_the_profiles_the_save_adds_or_changes_are_sent(client, standin):
    first = save(client, SETTING, None).get_json()["revision"]
    more = copy.deepcopy(SETTING)
    more["filaments"]["changed"][0]["profiles"]["added"] = [
        low_fan(filament_overrides={"fan_max_speed": "50"})]
    assert save(client, more, first, B).status_code == 200
    assert [p["path"] for p in checks(standin)[-1]["profiles"]] == \
        ["filaments.changed[0].profiles.added[0]"]


def test_a_problem_found_by_the_check_is_refused_with_its_path_and_nothing_is_written(
        client, standin, tmp_path, recorded):
    standin.profiles_check = "refused"
    answer = save(client, SETTING, None)
    assert answer.status_code == 422
    report = answer.get_json()
    assert report["code"] == "front.configuration_invalid"
    assert report["where"] == {"path": "filaments[0].profiles[2]"}
    assert "slice.bad_filament_overrides" in report["detail"]
    assert not (tmp_path / STORED).exists() and recorded == []


def test_a_plain_value_for_a_per_flow_filament_setting_goes_to_the_check_with_no_printer(
        client, standin, tmp_path, recorded):
    # The front server reads no table of settings: the form "a plain string for a per_variant
    # setting" is the slice service's check's to refuse (slice/tests/test_profile_check.py), so
    # the save sends that profile, as stored, with no printer, and a problem is its 422.
    standin.profiles_check = "refused"
    plain = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
        {"id": "dpetgstruct", "filament_overrides": {"nozzle_temperature": "240"}}]}}]}}
    assert save(client, plain, None).status_code == 422
    [asked] = checks(standin)
    assert asked["printers"] == []
    assert asked["profiles"][0]["filament_overrides"] == {"nozzle_temperature": "240"}
    assert not (tmp_path / STORED).exists() and recorded == []


def test_a_slice_service_that_cannot_be_reached_writes_nothing(client, standin, tmp_path):
    standin.profiles_check = "unreachable"
    answer = save(client, SETTING, None)
    assert (answer.status_code, answer.get_json()["code"]) == (503, "front.slice_unreachable")
    assert not (tmp_path / STORED).exists()


def test_a_slice_service_of_before_is_taken_as_one_that_cannot_answer(client, standin,
                                                                     tmp_path):
    standin.before = True
    assert save(client, SETTING, None).status_code == 503
    assert not (tmp_path / STORED).exists()


def test_a_stopping_slice_service_is_one_that_cannot_answer(client, standin, tmp_path):
    stopping = {"code": "slice.stopping", "message": "m", "remedy": "r", "retryable": True,
                "detail": "d"}
    for _ in range(2):          # the client's own second try on a new connection
        standin.answer_next("POST", "/profiles/check", 503, stopping)
    assert save(client, SETTING, None).status_code == 503
    assert not (tmp_path / STORED).exists()


def test_a_refusal_of_the_front_servers_own_check_is_a_failure_inside_it(client, standin,
                                                                         tmp_path):
    standin.answer_next("POST", "/profiles/check", 400, {"code": "slice.bad_request"})
    answer = save(client, SETTING, None)
    assert (answer.status_code, answer.get_json()["code"]) == (500, "front.unexpected")
    assert not (tmp_path / STORED).exists()


def test_a_put_back_is_never_checked(client, standin, tmp_path):
    standin.profiles_check = "refused"
    assert save(client, SETTING, None, B, put_back=A).status_code == 200
    assert checks(standin) == []


def test_save_never_checks_printer_limits(client, standin, tmp_path):
    """The profiles design's test: in an Onshape group with an H2S and an A1, a save adding a
    profile whose value passes the table's bounds and exceeds the A1's limit is written, the
    check asked with no printer."""
    printers = [{"printer": "Bambu Lab H2S 0.4 nozzle", "nozzle_flow": "high_flow"},
                {"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}]
    differences = {"format": 2, "download_printers": printers, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"added": [
            low_fan(overrides={"default_acceleration": "15000"})]}}]}}
    assert save(client, differences, None).status_code == 200
    [asked] = checks(standin)
    assert asked["printers"] == []
    assert asked["profiles"][0]["overrides"] == {"default_acceleration": "15000"}
    assert stored(tmp_path)["download_printers"] == printers


# Replacing an unusable document.

def test_the_first_save_over_an_unusable_document_copies_its_bytes_and_says_so(
        client, tmp_path, recorded):
    path = tmp_path / STORED
    path.parent.mkdir(parents=True)
    path.write_bytes(b'{"format": 2, "colour": "red"}')
    revision = client.get("/api/configuration?shape=new", headers=GROUP).get_json()["revision"]
    assert save(client, RENAME, revision).status_code == 200
    assert recorded[0]["unusable"] == b'{"format": 2, "colour": "red"}'
    assert recorded[0]["lines"][0] == {"what": "unusable_replaced", "how": "changed",
                                       "name": "Development Group"}


def test_the_first_save_over_an_unusable_format_1_document_copies_it_too(client, tmp_path,
                                                                        recorded):
    path = tmp_path / "state" / "config" / "dev-group.json"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"{not json")
    assert client.get("/api/configuration?shape=new", headers=GROUP).get_json()["unusable"]
    assert save(client, RENAME, None).status_code == 200
    assert recorded[0]["unusable"] == b"{not json"
    assert path.read_bytes() == b"{not json"
