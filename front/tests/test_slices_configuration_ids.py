"""The submit's configuration ids (contracts/wizard-front-server.md, "Submitting a plate, with
the configuration's ids"; docs/specs/2026-12-15-group-profiles-design-details.md, "Who
supplies the names" and "What is kept where"): `config_filament_id` and `config_profile_id`
are removed before the plate configuration reaches the slice service, and the slice job's line
(`slice_submitted`) carries the names and the Layers from the Onshape group's merged
configuration, never the page's text."""

import json
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, front, shut, sign_in

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
PLATE = json.loads((EXAMPLES / "plate-configuration-phase-2.json").read_text())
SUBMIT = json.loads((EXAMPLES / "to-be-built" / "wizard-front" / "slice-submit.json")
                    .read_text())
PARTS = {"bracket": (EXAMPLES / "parts" / "bracket.stl").read_bytes(),
         "spacer": (EXAMPLES / "parts" / "spacer.stl").read_bytes()}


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
    for body in PARTS.values():
        assert client.post("/api/parts?units=mm", data=body,
                           headers=DEV_GROUP).status_code == 201
    return client


def submit(client, body):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    return client.post("/api/slices", data=data, content_type="application/json",
                       headers=DEV_GROUP)


def passed_on(standin):
    return [r.body for r in standin.requests if (r.method, r.path) == ("POST", "/slices")]


def with_ids(filament, profile, **extra):
    return {**PLATE, "config_filament_id": filament, "config_profile_id": profile, **extra}


def test_the_ids_are_removed_before_the_slice_service_and_the_line_names_from_the_server(
        client, standin, log):
    answer = submit(client, with_ids("dpetg", "dpetgpulley",
                                     filament_overrides={"fan_max_speed": "50"}))
    assert answer.status_code == 202
    [sent] = passed_on(standin)
    assert json.loads(sent) == {**PLATE, "filament_overrides": {"fan_max_speed": "50"}}
    [line] = log.events("slice_submitted")
    assert {key: line[key] for key in ("config_filament_id", "filament_name",
                                       "config_profile_id", "profile_name", "layers",
                                       "process", "filament_overrides")} == {
        "config_filament_id": "dpetg", "filament_name": "PETG",
        "config_profile_id": "dpetgpulley", "profile_name": "Pulley", "layers": "thin",
        "process": PLATE["process"], "filament_overrides": 1}


def test_a_renamed_profile_is_named_by_its_new_name(client, standin, log, tmp_path):
    path = tmp_path / "state" / "config-2" / "dev-group.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "name": "Black PETG", "profiles": {"changed": [
            {"id": "dpetgpulley", "name": "Gears", "layers": "medium"}]}}]}}))
    submit(client, with_ids("dpetg", "dpetgpulley"))
    [line] = log.events("slice_submitted")
    assert (line["filament_name"], line["profile_name"], line["layers"]) == \
        ("Black PETG", "Gears", "medium")


def test_an_id_the_configuration_does_not_hold_writes_name_not_known(client, log):
    submit(client, with_ids("k3v9q2ma", "r8t2w5nc"))
    [line] = log.events("slice_submitted")
    assert (line["filament_name"], line["profile_name"], line["layers"]) == \
        ("name not known", "name not known", None)


def test_a_submit_without_the_ids_is_passed_on_byte_for_byte(client, standin, log):
    body = json.dumps(PLATE, indent=1).encode()
    assert submit(client, body).status_code == 202
    assert passed_on(standin) == [body]
    [line] = log.events("slice_submitted")
    assert (line["config_filament_id"], line["filament_name"], line["layers"]) == \
        (None, "name not known", None)


def test_bytes_that_are_no_plate_configuration_name_nothing(tmp_path, clock):
    from penguin_front import slices
    from penguin_front.buckets import BucketUnavailable

    assert slices.filament_overrides_count(b"{not json") == 0
    assert slices.without_configuration_ids(b"[1]") == (b"[1]", (None, None))

    class Unreachable:
        def get(self, name):
            raise BucketUnavailable("down")

    fields = slices.configuration_names(Unreachable(), "dev-group", ("dpetg", "dpetgstruct"))
    assert (fields["filament_name"], fields["layers"]) == ("name not known", None)


def test_the_contracts_submit_reaches_the_slice_service_without_its_ids(client, standin):
    submit(client, SUBMIT)
    [sent] = passed_on(standin)
    assert "config_filament_id" not in json.loads(sent)
    assert "config_profile_id" not in json.loads(sent)
