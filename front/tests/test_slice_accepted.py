"""The accepted line (the Sentry design's details, "Errors from the slicer";
docs/plans/2026-12-16-sentry-plan.md, decision 3): a following started by a submission writes
one `slice_accepted` line from its own thread, naming the group's profile the plate was made
from, read from the group's configuration off the submit request. Against the stand-in for the
slice service, on the fake clock."""

import json
import threading
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, shut, sign_in
from front_lines_helpers import Refusing, application, context_of, wait_for_count
from penguin_front import slices
from penguin_front.configuration import DEFAULT_BYTES
from test_slices import PARTS, PLATE

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
DEFAULT = json.loads(DEFAULT_BYTES)
HAND_WRITTEN = (EXAMPLES / "configuration-hand-written.json").read_bytes()


class Noting(Refusing):
    """The state bucket, noting each name read with the thread that read it."""

    def __init__(self, root, clock):
        super().__init__(root, clock)
        self.reads = []

    def open(self, name):
        self.reads.append((name, threading.current_thread().name))
        return super().open(name)


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def bucket(tmp_path, clock):
    return Noting(tmp_path / "state", clock)


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = application(tmp_path, clock, log=log, state_bucket=bucket,
                      PENGUIN_SLICE_URL=standin.url)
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


def plate_of(profile, **changes):
    """The plate configuration the page makes from `profile`, with the user's `changes` to
    its settings."""
    return {**PLATE, "printer": profile["printer"], "filament": profile["filament"],
            "process": profile["process"],
            "overrides": {**profile.get("overrides", {}), **changes},
            "submission_id": f"s-{len(json.dumps(changes))}-{profile['name']}"}


def submit(client, plate):
    answer = client.post("/api/slices", data=json.dumps(plate).encode(),
                         content_type="application/json", headers=DEV_GROUP)
    assert answer.status_code == 202, answer.get_data(as_text=True)
    return answer.get_json()["slice"]["id"]


def accepted(log, count=1):
    wait_for_count(log, "slice_accepted", count)
    return log.events("slice_accepted")


BUILT_IN = [(filament["name"], profile) for filament in DEFAULT["filaments"]
            for profile in filament["profiles"]]


@pytest.mark.parametrize("filament, profile", BUILT_IN,
                         ids=[f"{f} {p['name']}" for f, p in BUILT_IN])
def test_a_plate_of_each_built_in_profile_names_that_profile(client, log, filament, profile):
    job = submit(client, plate_of(profile))
    [line] = accepted(log)
    assert line == {"event": "slice_accepted", "user_key": "dev-user", "group": "dev-group",
                    "slice": job, "job": job, "profile_name": f"{filament} {profile['name']}",
                    "profiles_matching": 1,
                    "override_count": len(profile.get("overrides", {})),
                    "plate_id": PLATE["plate_id"],
                    "submission_id": plate_of(profile)["submission_id"],
                    "user_name": line["user_name"]}
    assert isinstance(line["user_name"], str) and line["user_name"]


def test_a_structural_plate_with_its_walls_changed_names_no_profile(client, log):
    structural = DEFAULT["filaments"][0]["profiles"][0]
    assert structural["name"] == "Structural"
    submit(client, plate_of(structural, wall_loops="5"))
    [line] = accepted(log)
    assert (line["profile_name"], line["profiles_matching"]) == (None, 0)
    assert line["override_count"] == len(structural["overrides"])


def test_a_tie_names_no_profile_and_gives_the_count(client, log, bucket):
    bucket.put("config/dev-group.json", HAND_WRITTEN)
    black = json.loads(HAND_WRITTEN)["filaments"][0]["profiles"][0]
    submit(client, plate_of(black))
    [line] = accepted(log)
    assert (line["profile_name"], line["profiles_matching"]) == (None, 2)


def test_a_configuration_that_cannot_be_read_names_no_profile_and_the_line_comes(
        client, log, bucket):
    bucket.refuse_reads = True
    submit(client, plate_of(DEFAULT["filaments"][0]["profiles"][0]))
    [line] = accepted(log)
    assert line["profile_name"] is None and line["profiles_matching"] is None


def test_a_plate_that_cannot_be_read_names_no_profile(log, clock, bucket):
    assert slices.accepted_profile(bucket, "dev-group", None) == (None, 0)
    assert slices.plate_profile(b"not json") is None
    assert slices.plate_profile(b'{"printer": 3}') == {"printer": None, "filament": None,
                                                       "process": None, "overrides": {}}


def test_the_line_is_written_once_and_a_repeat_writes_none(client, log, app, clock):
    plate = plate_of(DEFAULT["filaments"][0]["profiles"][0])
    job = submit(client, plate)
    accepted(log)
    assert submit(client, plate) == job                 # the same submission: a repeat
    assert len(log.events("slice_submitted")) == 2
    assert len(log.events("slice_accepted")) == 1


def test_followings_started_by_collecting_or_a_pages_ask_write_none(client, app, standin,
                                                                    log):
    from test_following import queued

    follower = context_of(app)["follower"]
    standin.add_job("c1", "dev-user", "p", "s1", queued("c1"))
    follower.follow("dev-user", "c1", "dev-group", ended_at=None)    # as collecting does
    standin.add_job("a1", "dev-user", "p", "s2", queued("a1"))
    assert client.get("/api/slices/a1", headers=DEV_GROUP).status_code == 200
    wait_for_count(log, "slice_followed", 2)
    assert log.events("slice_accepted") == []


def test_the_submit_request_reads_nothing_more(client, log, bucket):
    job = submit(client, plate_of(DEFAULT["filaments"][0]["profiles"][0]))
    accepted(log)
    configuration_reads = [thread for name, thread in bucket.reads
                           if name.startswith("config/")]
    assert configuration_reads == [f"follow-{job}"]
