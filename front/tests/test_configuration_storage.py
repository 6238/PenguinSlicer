"""Storage, and the move during a deploy (docs/specs/2026-12-15-editing-a-groups-
configuration-design-details.md, "Storage, and the move during a deploy"; contracts/
wizard-front-server.md, "`GET /api/configuration?shape=new`").

No front server serves the default because of a document's form: `config/<group>.json` is
never written, a read without `shape=new` gets today's document byte for byte and never reads
`config-2/`, and the read with `shape=new` answers the merged configuration, the stored
differences, the default's version, the Onshape group's name, the revision and `unusable`."""

import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front.configuration_merge import DEFAULT_2, merged

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
TO_BE_BUILT = EXAMPLES / "to-be-built"
HAND_WRITTEN_BYTES = (EXAMPLES / "configuration-hand-written.json").read_bytes()
DIFFERENCES = json.loads((TO_BE_BUILT / "configuration-differences.json").read_text())
NEW = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-new.json").read_text())
UNUSABLE = json.loads((TO_BE_BUILT / "wizard-front" / "configuration-unusable.json")
                      .read_text())
GROUP = {"X-PenguinSlicer-Group": "dev-group"}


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


@pytest.fixture
def opened(app, monkeypatch):
    """Every name the state bucket was asked to open or get."""
    bucket = app.extensions["penguin_front"]["state_bucket"]
    names = []
    real_open, real_get = bucket.open, bucket.get
    monkeypatch.setattr(bucket, "open", lambda name: names.append(name) or real_open(name))
    monkeypatch.setattr(bucket, "get", lambda name: names.append(name) or real_get(name))
    return names


def place(tmp_path, name, data):
    path = tmp_path / "state" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
    return path


def read_new(client):
    return client.get("/api/configuration?shape=new", headers=GROUP)


def save(client, differences, based_on, save_id, **extra):
    return client.put("/api/configuration", headers=GROUP, json={
        "differences": differences, "based_on": based_on, "save": save_id, **extra})


def test_a_read_without_shape_new_gets_todays_document_and_never_reads_config_2(
        client, tmp_path, opened):
    place(tmp_path, "config/dev-group.json", HAND_WRITTEN_BYTES)
    place(tmp_path, "config-2/dev-group.json", DIFFERENCES)
    answer = client.get("/api/configuration", headers=GROUP).get_json()
    assert answer["configuration"] == json.loads(HAND_WRITTEN_BYTES)
    assert answer["source"] == "group" and set(answer) == {"configuration", "source", "name",
                                                           "revision"}
    assert all(not name.startswith("config-2/") for name in opened)


def test_a_read_without_shape_new_answers_as_before_byte_for_byte(app, client, tmp_path):
    # A page of before against this front server (the plan's "Stage boundaries", stage 1):
    # the answer is the previous release's whole, the stored document in it unchanged, the
    # revision the marker of `config/<group>.json`, nothing of format 2 in it.
    import hashlib

    place(tmp_path, "config/dev-group.json", HAND_WRITTEN_BYTES)
    place(tmp_path, "config-2/dev-group.json", DIFFERENCES)
    answer = client.get("/api/configuration", headers=GROUP)
    expected = {"configuration": json.loads(HAND_WRITTEN_BYTES), "source": "group",
                "name": "Development Group",
                "revision": hashlib.sha256(HAND_WRITTEN_BYTES).hexdigest()}
    assert answer.status_code == 200
    assert answer.data == app.json.response(expected).data


def test_a_read_without_shape_new_of_a_group_with_nothing_kept_answers_todays_default(
        app, client, tmp_path):
    place(tmp_path, "config-2/dev-group.json", DIFFERENCES)
    answer = client.get("/api/configuration", headers=GROUP)
    today = (Path(__file__).resolve().parents[1] / "src" / "penguin_front" /
             "default_configuration.json").read_bytes()
    assert answer.data == app.json.response({
        "configuration": json.loads(today), "source": "default",
        "name": "PenguinSlicer default", "revision": None}).data


def test_a_save_with_nothing_kept_under_config_writes_nothing_there(client, tmp_path):
    # The previous front server reads only `config/<group>.json`: this release never writes it.
    first = read_new(client).get_json()
    change = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "White PLA"}]}}
    assert save(client, change, first["revision"], "a" * 20).status_code == 200
    assert (tmp_path / "state" / "config-2" / "dev-group.json").exists()
    assert not (tmp_path / "state" / "config").exists()


def test_after_every_kind_of_save_todays_document_is_unchanged_and_nothing_else_is_under_config(
        client, tmp_path, standin):
    original = place(tmp_path, "config/dev-group.json", HAND_WRITTEN_BYTES)
    before = (original.read_bytes(), original.stat().st_mtime_ns)
    first = read_new(client).get_json()                         # the conversion
    revision = first["revision"]
    change = {"format": 2, "filaments": {"changed": [{"id": "dpla", "name": "White PLA"}]}}
    revision = save(client, change, revision, "a" * 20).get_json()["revision"]
    revision = save(client, {"format": 2}, revision, "b" * 20).get_json()["revision"]
    save(client, {"format": 2}, revision, "b" * 20)                        # a repeat
    revision = save(client, change, revision, "c" * 20, put_back="a" * 20).get_json()["revision"]
    from_file = {"file_name": "f.json", "group": "6238", "group_name": "6238 (Popcorn Penguins)",
                 "entry": "a" * 20, "at": "2026-12-15T23:32:04Z", "by": {"name": "Alex Chen"}}
    assert save(client, change, revision, "d" * 20, from_file=from_file).status_code == 200
    assert (original.read_bytes(), original.stat().st_mtime_ns) == before
    assert sorted(p.name for p in (tmp_path / "state" / "config").iterdir()) == ["dev-group.json"]


def test_the_contracts_differences_are_read_as_the_contracts_answer(client, tmp_path):
    path = place(tmp_path, "config-2/dev-group.json", DIFFERENCES)
    answer = read_new(client).get_json()
    assert set(answer) == set(NEW)
    assert answer["configuration"] == NEW["configuration"]
    assert answer["differences"] == DIFFERENCES
    assert answer["default_version"] == NEW["default_version"] == "2026-12-14.1"
    assert answer["name"] == "Development Group" and answer["unusable"] is None
    import hashlib

    assert answer["revision"] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_an_onshape_group_with_nothing_stored_reads_the_built_in_default(client, standin):
    answer = read_new(client).get_json()
    assert answer == {"configuration": merged(DEFAULT_2, None), "differences": None,
                      "default_version": "2026-12-14.1", "name": "Development Group",
                      "revision": None, "unusable": None}
    assert standin.requests == []


def test_stored_differences_breaking_a_rule_are_unusable_and_logged(client, tmp_path, log):
    broken = json.loads(json.dumps(DIFFERENCES))
    broken["filaments"]["added"][0]["profiles"][0]["layers"] = "fine"
    path = place(tmp_path, "config-2/dev-group.json", broken)
    before = path.read_bytes()
    answer = read_new(client).get_json()
    assert set(answer) == set(UNUSABLE)
    assert answer["configuration"] == merged(DEFAULT_2, None)
    assert answer["differences"] is None and answer["revision"] is not None
    assert answer["unusable"] == UNUSABLE["unusable"]
    assert path.read_bytes() == before
    [line] = log.events("configuration_invalid")
    assert (line["rule"], line["path"]) == (9, "filaments.added[0].profiles[0].layers")


def test_stored_differences_over_256_kb_are_unusable_by_rule_1_unread(client, tmp_path):
    place(tmp_path, "config-2/dev-group.json", b'{"format": 2' + b" " * 262_144 + b"}")
    answer = read_new(client).get_json()
    assert answer["unusable"]["why"].endswith("(rule 1)")


def test_stored_differences_of_another_format_are_unusable_by_rule_2(client, tmp_path):
    place(tmp_path, "config-2/dev-group.json", {"format": 3})
    assert read_new(client).get_json()["unusable"]["why"].endswith("(rule 2)")


def test_a_format_1_document_stored_by_hand_under_config_2_is_unusable(client, tmp_path):
    place(tmp_path, "config-2/dev-group.json", HAND_WRITTEN_BYTES)
    assert read_new(client).get_json()["unusable"]["why"].endswith("(rule 2)")
