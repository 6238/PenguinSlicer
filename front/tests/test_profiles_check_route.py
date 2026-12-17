"""`POST /api/profiles/check`, the Settings step's check of one profile with the plate's
changes, for one printer type and nozzle (docs/specs/2026-12-15-group-profiles-design-
details.md, "The wizard and the front server"; contracts/wizard-front-server.md,
"`POST /api/profiles/check`")."""

import json
from pathlib import Path

import pytest

from front_helpers import Lines, front, shut, sign_in
from penguin_front.configuration_merge import DEFAULT_2

TO_BE_BUILT = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "to-be-built"
REQUEST = json.loads((TO_BE_BUILT / "wizard-front" / "profiles-check-request.json").read_text())
PROBLEMS = (TO_BE_BUILT / "slice-http" / "profiles-check.json").read_bytes()
GROUP = {"X-PenguinSlicer-Group": "dev-group"}


@pytest.fixture
def app(tmp_path, clock, standin):
    app = front(tmp_path, clock, Lines(), PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def check(client, **changes):
    return client.post("/api/profiles/check", headers=GROUP, json={**REQUEST, **changes})


def asked(standin):
    return [json.loads(r.body) for r in standin.requests
            if (r.method, r.path) == ("POST", "/profiles/check")]


def test_the_profile_is_taken_by_id_with_the_plates_changes_on_top(client, standin):
    answer = check(client)
    assert answer.status_code == 200 and answer.get_json() == {"problems": []}
    structural = DEFAULT_2["filaments"][0]["profiles"][0]
    assert asked(standin) == [{
        "printers": [{"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}],
        "profiles": [{"path": "filaments[1].profiles[0]", "alias": "Generic PETG",
                      "overrides": {**structural["overrides"], "wall_loops": "3",
                                    "default_acceleration": "15000"},
                      "filament_overrides": {"nozzle_temperature": "250"}}]}]


def test_the_slice_services_problems_are_passed_on_as_it_gave_them(client, standin):
    standin.profiles_check = "refused"
    assert check(client).get_json() == json.loads(PROBLEMS)


def test_the_profile_of_the_onshape_groups_own_differences_is_found(client, tmp_path,
                                                                   standin):
    path = tmp_path / "state" / "config-2" / "dev-group.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"format": 2, "filaments": {"changed": [
        {"id": "dpetg", "profiles": {"changed": [
            {"id": "dpetgstruct", "filament_overrides": {"fan_max_speed": "40"}}]}}]}}))
    check(client, plate_filament_overrides={})
    assert asked(standin)[0]["profiles"][0]["filament_overrides"] == {"fan_max_speed": "40"}


@pytest.mark.parametrize("changes", [
    {"config_profile_id": "nothere"}, {"config_filament_id": "dpla"},
    {"config_profile_id": "Bad/Id"}, {"nozzle_flow": "fast"}, {"printer": ""},
    {"plate_overrides": {"wall_loops": 3}}, {"plate_filament_overrides": []},
    {"extra": 1},
])
def test_an_unknown_id_or_a_body_of_the_wrong_form_is_front_bad_request(client, standin,
                                                                        changes):
    answer = check(client, **changes)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert asked(standin) == []


def test_a_slice_service_that_cannot_be_reached_is_front_slice_unreachable(client, standin):
    standin.profiles_check = "unreachable"
    answer = check(client)
    assert (answer.status_code, answer.get_json()["code"]) == (503, "front.slice_unreachable")
