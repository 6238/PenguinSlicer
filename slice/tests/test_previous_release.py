"""Phase 3, item 8: two versions side by side at a deploy. The new slice service still answers
the previous release's requests as the previous front server expects.

`fixtures/previous-release/` keeps the previous release's examples of the HTTP interface
(its requests: the parts and the plate configuration; its answers: the part's record, the
slice job accepted, the list, the progress stream, the log, the file deleted, the error
reports), copied from `contracts/examples/` by `make previous-release`. A change to the
HTTP interface leaves the copy as it is, so this test holds the new code to what the
deployed front server expects; the change after it, once it is deployed, copies them again
(slice/README-details.md, "Two versions side by side at a deploy").

An answer is as expected when it has every field of the previous answer, each of the same
kind (an object, a list, a string, a number, true or false), fields it adds being new and
optional for the previous front server."""
import json
from pathlib import Path

import pytest

from helpers import USER_KEY, install_fake_orca
from penguin_slice.errors import error_report
from penguin_slice.jobs import JobPool
from penguin_slice.web import USER_KEY_HEADER, create_app, remove_job_files, slice_worker

PREVIOUS = Path(__file__).parent / "fixtures" / "previous-release"
HEADERS = {USER_KEY_HEADER: USER_KEY}


def previous(name):
    return json.loads((PREVIOUS / name).read_text())


def kind(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    return {dict: "object", list: "list", str: "string", type(None): "null"}[type(value)]


def differences(expected, actual, path="$"):
    """Where `actual` lacks a field of `expected` or has one of another kind ("null" in the
    previous answer matches anything: a field that may be empty)."""
    if expected is None:
        return []
    if kind(expected) != kind(actual):
        return [f"{path}: {kind(actual)}, the previous release's is {kind(expected)}"]
    if isinstance(expected, dict):
        found = []
        for key, value in expected.items():
            if key not in actual:
                found.append(f"{path}.{key}: missing")
            else:
                found.extend(differences(value, actual[key], f"{path}.{key}"))
        return found
    if isinstance(expected, list) and expected and actual:
        return differences(expected[0], actual[0], f"{path}[0]")
    return []


def test_the_shape_check_finds_a_missing_field_and_a_changed_kind():
    assert differences({"a": 1, "b": {"c": "x"}, "d": None}, {"a": 2.5, "b": {"c": "y", "e": 1}, "d": [1]}) == []
    assert differences({"a": 1, "b": [{"c": True}]}, {"b": [{"c": 1}]}) == ["$.a: missing",
                                                                           "$.b[0].c: number, the previous "
                                                                           "release's is boolean"]


@pytest.fixture
def service(tmp_path, monkeypatch):
    """The new slice service, its fake Orca slicing when the test runs the waiting slice job
    (`client.run_next()`), so the answer of acceptance is made while it waits."""
    install_fake_orca(tmp_path, monkeypatch, "ok")

    class Held:
        pending = []

        def submit(self, fn, *args):
            self.pending.append((fn, args))
    held = Held()
    pool = JobPool(slice_worker, executor=held, error_report=error_report, cleanup=remove_job_files,
                   log=lambda entry: None)
    app = create_app(tmp_path / "work", pool, start_sweeper=False)
    client = app.test_client()

    def run_next():
        fn, args = held.pending.pop(0)
        fn(*args)
    client.run_next = run_next
    return client


def test_the_previous_front_servers_requests_get_the_answers_it_expects(service):
    configuration = previous("plate-configuration-phase-2.json")
    missing = service.post("/slices", json=configuration, headers=HEADERS)
    assert missing.status_code == 422
    assert differences(previous("error-report-parts-missing.json"), missing.get_json()) == []
    for name in ("bracket.stl", "spacer.stl"):
        record = service.post("/parts?units=mm", data=(PREVIOUS / "parts" / name).read_bytes(), headers=HEADERS,
                              content_type="application/octet-stream")
        assert record.status_code == 201 and differences(previous("part-record.json"), record.get_json()) == []
    accepted = service.post("/slices", json=configuration, headers=HEADERS)
    assert accepted.status_code == 202 and differences(previous("slice-accepted.json"), accepted.get_json()) == []
    job = accepted.get_json()["job"]
    service.run_next()

    listing = service.get("/slices").get_json()
    assert differences(previous("slices-list.json"), listing) == []

    stream = service.get(f"/slices/{job}/events", headers=HEADERS).get_data(as_text=True)
    for line in stream.splitlines():                     # what the previous front server's reader takes
        assert line == "" or line.startswith((":", "id: ", "event: progress", "data: ")), line
    assert any(line.startswith("data: ") for line in stream.splitlines())

    gathered = service.get("/log?after=0").get_json()
    envelope = previous("log.json")            # each line's own fields are its event's; the front server reads these
    envelope["lines"] = [{key: envelope["lines"][0][key] for key in ("n", "time", "component")}]
    assert all(differences(envelope, {**gathered, "lines": [line]}) == [] for line in gathered["lines"])

    deleted = service.delete(f"/slices/{job}/file", headers=HEADERS)
    assert deleted.status_code == 200 and differences(previous("file-deleted.json"), deleted.get_json()) == []

    refused = service.get(f"/slices/{job}")
    assert refused.status_code == 400 and differences(previous("no-user-key.json"), refused.get_json()) == []


def test_a_g_flex_plate_of_before_slices_on_its_own_filament_profile(service):
    """The stage boundary of the plan before other Onshape groups: a page of before sends
    G-Flex PETG as its own filament profile, with no `nozzle_flow` and no filament changes, and
    the new slice service slices it on the H2S's High Flow nozzle as before, the sliced file
    naming that filament profile."""
    configuration = dict(previous("plate-configuration-phase-2.json"), printer="Bambu Lab H2S 0.6 nozzle",
                         filament="Polymaker G-Flex PETG @BBL H2S",
                         process="0.24mm Balanced Quality @BBL H2S 0.6 nozzle")
    assert "nozzle_flow" not in configuration and "filament_overrides" not in configuration
    for name in ("bracket.stl", "spacer.stl"):
        service.post("/parts?units=mm", data=(PREVIOUS / "parts" / name).read_bytes(), headers=HEADERS,
                     content_type="application/octet-stream")
    accepted = service.post("/slices", json=configuration, headers=HEADERS)
    assert accepted.status_code == 202, accepted.get_json()
    job = accepted.get_json()["job"]
    service.run_next()
    summary = service.get(f"/slices/{job}/summary", headers=HEADERS).get_json()
    assert (summary["filament_profile"], summary["filament_id"], summary["nozzle_flow"]) == \
        ("Polymaker G-Flex PETG", "PMPE20", "high_flow")


def test_a_stopping_slice_service_answers_as_the_previous_release_did(service):
    service.application.extensions["penguin_slice_pool"].stop()
    answer = service.post("/slices", json=previous("plate-configuration-phase-2.json"), headers=HEADERS)
    assert answer.status_code == 503 and differences(previous("stopping.json"), answer.get_json()) == []


def test_the_previous_release_is_whole():
    assert sorted(p.name for p in PREVIOUS.iterdir()) == sorted(
        ["error-report-parts-missing.json", "events.txt", "file-deleted.json", "log.json", "no-user-key.json",
         "part-record.json", "parts", "plate-configuration-phase-2.json", "slice-accepted.json",
         "slices-list.json", "stopping.json"])
