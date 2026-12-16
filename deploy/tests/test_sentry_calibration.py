"""`sentry-calibration`, the shape recorder (the plan's ruling 1): given answers holding every
identifying value, the files it writes and what it prints hold only key paths, types, status
codes, counts and the slug `penguinslicer`."""

import io
import json

from fakes import DSN_KEY, KEY_SECRET, MEMBER, MIRROR, FakeSentry, filled_settings
from penguin_deploy import sentry_calibration
from penguin_deploy.__main__ import main

SETTINGS = filled_settings()
TOKEN = "PLANTEDTOKEN7f3a"


def planted_fake():
    fake = FakeSentry(project=True)
    # Identifying values a real answer may hold, some as keys of an object.
    fake.org["features"] = ["made-up-feature"]
    fake.org["avatar"] = {MEMBER["email"]: True, "9002": "x", "made-up-org": 1}
    fake.projects["penguinslicer"]["options"][MEMBER["name"]] = "planted as a key"
    fake.plant_issue("A fault naming owner@example.test", {}, first_ago=60, last_ago=60)
    fake.plant_line("a line", {"component": "front"}, ago=60)
    fake.plant_error("an error", {"component": "front"}, release="1" * 40)
    return fake


def identifying(fake):
    values = {fake.dsn, DSN_KEY, KEY_SECRET, MEMBER["email"], MEMBER["name"], MEMBER["id"],
              MEMBER["user"]["id"], MEMBER["user"]["username"], fake.org_slug, fake.org["id"],
              fake.org["name"], fake.host, TOKEN, "made-up-team", "77"}
    values |= set(MIRROR) | set(MIRROR.values()) | {fake.projects["penguinslicer"]["id"]}
    values |= {k["public"] for keys in fake.keys.values() for k in keys}
    values |= {k["id"] for keys in fake.keys.values() for k in keys}
    return values


def test_the_files_and_the_printed_lines_hold_shapes_alone(tmp_path):
    fake = planted_fake()
    out = io.StringIO()
    status = main(["sentry-calibration"], environ={"SENTRY_AUTH_TOKEN": TOKEN}, out=out,
                  settings=SETTINGS, sentry_opener=fake, shapes=tmp_path)
    assert status == 0
    written = "".join(p.read_text() for p in sorted(tmp_path.iterdir()))
    printed = out.getvalue()
    for value in identifying(fake):
        assert value not in written, value
        assert value not in printed.replace(str(tmp_path), ""), value
    names = sorted(p.name for p in tmp_path.iterdir())
    assert "members.json" in names and "keys.json" in names and "events_logs.json" in names
    keys = json.loads((tmp_path / "keys.json").read_text())
    assert keys["call"] == "GET projects/<org>/<project>/keys/" and keys["status"] == 200
    assert keys["shape"]["items"] == 1
    assert keys["shape"]["first"]["dsn"] == {"public": "str"}
    assert keys["shape"]["first"]["isActive"] == "bool"
    project = json.loads((tmp_path / "project.json").read_text())
    assert project["shape"]["slug"] == "str" and "<key>" in project["shape"]["options"]
    organisation = json.loads((tmp_path / "organisation.json").read_text())
    assert set(organisation["shape"]["avatar"]) == {"<key>"}
    assert "members: 200, 1 items" in printed


def test_every_call_is_read_only_and_a_workflow_of_penguinslicers_has_its_history_read(tmp_path):
    fake = planted_fake()
    fake.workflows.append({"id": "601", "name": "penguinslicer: mail on a new issue"})
    said = []
    from penguin_deploy.sentry import SentryApi

    api = SentryApi(fake.host, TOKEN, opener=fake)
    assert sentry_calibration.calibrate(api, SETTINGS.sentry, said.append, folder=tmp_path) == 0
    assert {method for method, _ in fake.calls} == {"GET"}
    history = json.loads((tmp_path / "workflow_history.json").read_text())
    assert history["call"] == "GET organizations/<org>/workflows/<workflow>/group-history/"


def test_a_refused_call_is_recorded_by_its_status_and_fails_the_run(tmp_path):
    fake = FakeSentry()                    # no project: its reads answer 404
    fake.refuse[("GET", "customers/")] = 403
    said = []
    from penguin_deploy.sentry import SentryApi

    api = SentryApi(fake.host, TOKEN, opener=fake)
    assert sentry_calibration.calibrate(api, SETTINGS.sentry, said.append, folder=tmp_path) == 1
    customer = json.loads((tmp_path / "customer.json").read_text())
    assert customer["status"] == 403 and customer["shape"] == {"detail": "str"}
    assert "project: 404, 1 keys" in said


def test_shapes_of_each_kind_of_value():
    assert sentry_calibration.shape({"a": [1, 2], "b": None, "c": 1.5, "d": [], "e": "x"},
                                    set()) == {"a": {"items": 2, "first": "int"}, "b": "null",
                                               "c": "float", "d": {"items": 0}, "e": "str"}
    assert sentry_calibration.shape({"penguinslicer": 1, "abc123def": 2, "has space": 3,
                                     "seen": 4}, {"seen"}) == {
        "penguinslicer": "int", "<key>": "int"}
