"""What the plate needs of the printer, kept with the sliced file's details and handed to the
relay with each send and with the printer's status asked for a plate (README-details.md,
"Running the relay, from phase 5"; contracts/relay-caller.md, `printer` and `send`;
contracts/wizard-front-server.md, "`GET /api/printer?slice=<id>`"). All on a fake clock
against the stand-in relay and the stand-in for the slice service; none waits."""

import json

import pytest

import relay_fake
from penguin_front import sliced
from penguin_front.records import write_record
from printer_helpers import (app, bucket, calls, client, example, log, open_,  # noqa: F401
                             relay)
from sliced_helpers import ENDED, GROUP, JOB, SUMMARY, USER, at, queued, write_stored

#: What the plate of the sliced file's contract example needs (contracts/sliced-file.md,
#: "Summary").
NEEDS = {"material": "PLA", "nozzle_diameter_mm": 0.4, "nozzle_flow": "high_flow",
         "filament_id": "GFA00", "filament_profile": "Bambu PLA Basic",
         "printer_model": "Bambu Lab H2S", "build_plate": "textured_plate"}
PLATE = relay_fake.PlateNeeds(material="PLA", nozzle_diameter_mm=0.4, nozzle_flow="high_flow",
                              filament_id="GFA00", filament_profile="Bambu PLA Basic",
                              printer_model="Bambu Lab H2S", build_plate="textured_plate")
NONE = relay_fake.PlateNeeds(material=None, nozzle_diameter_mm=None, nozzle_flow=None)
HOUR = 3600


def summary_without_needs():
    return {k: v for k, v in SUMMARY.items() if k not in NEEDS}


def send(client, job=JOB):
    return open_(client, "POST", "/api/printer/deliveries", data=json.dumps({"slice": job}))


def sent_needs(client, relay, bucket, **summary):
    write_stored(bucket, summary=dict(summary_without_needs(), **summary))
    assert send(client).status_code == 202
    return calls(relay, "send")[-1]["sliced_file"].needs


def status(client, query=f"?slice={JOB}"):
    return open_(client, "GET", "/api/printer" + query)


# The send.

def test_the_fields_of_the_summary_reach_the_sliced_files_needs(client, relay, bucket, log):
    assert SUMMARY == dict(SUMMARY, **NEEDS), "the contract's example carries every field"
    assert sent_needs(client, relay, bucket, **NEEDS) == PLATE
    assert log.events("plate_needs_unreadable") == []


def test_a_summary_of_before_the_filament_profile_gives_the_three_alone(client, relay, bucket):
    three = {k: NEEDS[k] for k in ("material", "nozzle_diameter_mm", "nozzle_flow")}
    assert sent_needs(client, relay, bucket, **three) == \
        relay_fake.PlateNeeds(material="PLA", nozzle_diameter_mm=0.4, nozzle_flow="high_flow")


def test_a_summary_without_them_gives_no_needs(client, relay, bucket):
    # A sliced file of before the deploy: the contract's `needs` None.
    assert sent_needs(client, relay, bucket) is None


@pytest.mark.parametrize("field, value", [("material", None), ("nozzle_diameter_mm", None),
                                          ("nozzle_flow", None), ("filament_id", None),
                                          ("filament_profile", None),
                                          ("printer_model", None), ("build_plate", None)])
def test_a_field_given_as_null_is_none_with_no_line(client, relay, bucket, log, field,
                                                    value):
    needs = sent_needs(client, relay, bucket, **dict(NEEDS, **{field: value}))
    assert getattr(needs, field) is None
    assert needs == relay_fake.PlateNeeds(**dict(NEEDS, **{field: None}))
    assert log.events("plate_needs_unreadable") == []


def test_one_field_alone_still_gives_needs_the_others_none(client, relay, bucket):
    assert sent_needs(client, relay, bucket, material="PETG") == \
        relay_fake.PlateNeeds(material="PETG", nozzle_diameter_mm=None, nozzle_flow=None)


@pytest.mark.parametrize("field, value", [
    ("material", 7), ("material", ["PLA"]), ("material", "P" * 17), ("material", True),
    ("nozzle_diameter_mm", "0.4"), ("nozzle_diameter_mm", 0), ("nozzle_diameter_mm", -0.4),
    ("nozzle_diameter_mm", True), ("nozzle_diameter_mm", float("inf")),
    ("nozzle_diameter_mm", float("nan")), ("nozzle_diameter_mm", [0.4]),
    ("nozzle_flow", "High Flow"), ("nozzle_flow", "Standard"), ("nozzle_flow", 1),
    ("nozzle_flow", {"flow": "standard"}), ("build_plate", 3), ("build_plate", "p" * 65),
    ("filament_id", 99), ("filament_id", "G" * 17), ("filament_id", ["GFA00"]),
    ("filament_profile", "P" * 65), ("filament_profile", True),
    ("printer_model", "P" * 65), ("printer_model", 7),
])
def test_a_field_of_the_wrong_type_is_passed_as_none_with_a_line(client, relay, bucket, log,
                                                                 field, value):
    needs = sent_needs(client, relay, bucket, **dict(NEEDS, **{field: value}))
    assert needs == relay_fake.PlateNeeds(**dict(NEEDS, **{field: None}))
    [line] = log.events("plate_needs_unreadable")
    assert (line["field"], line["slice"], line["user_key"], line["group"]) == \
        (field, JOB, USER, GROUP)
    assert len(line["why"]) <= 120


def test_a_material_of_sixteen_characters_and_a_whole_diameter_are_read(client, relay,
                                                                        bucket):
    assert sent_needs(client, relay, bucket, material="P" * 16, nozzle_diameter_mm=1,
                      nozzle_flow="standard") == \
        relay_fake.PlateNeeds(material="P" * 16, nozzle_diameter_mm=1, nozzle_flow="standard")


def test_a_summary_that_is_not_an_object_gives_no_needs(client, relay, bucket):
    record = write_stored(bucket)
    write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND,
                 dict(record, summary="not an object"))
    send(client)
    assert calls(relay, "send")[0]["sliced_file"].needs is None


# The printer's status, for a plate.

def test_the_status_without_slice_passes_no_plate(client, relay):
    assert status(client, "").status_code == 200
    assert calls(relay, "printer")[0]["plate"] is None


def test_the_status_with_slice_passes_the_plates_needs_and_answers_the_relays_answer(
        client, relay, bucket):
    write_stored(bucket, summary=dict(summary_without_needs(), **NEEDS))
    relay.answer("printer", "printer-free.json")
    answer = status(client)
    assert (answer.status_code, answer.get_json()) == (200, example("printer-free.json"))
    [arguments] = calls(relay, "printer")
    assert arguments["plate"] == PLATE
    assert arguments["asker"] == relay_fake.Asker("dev-user", "Development User", GROUP)


def test_the_status_for_a_plate_writes_nothing_and_never_stores_afresh(client, relay, bucket):
    write_stored(bucket, summary=dict(summary_without_needs(), **NEEDS))
    writes = []
    real_put, real_copy = bucket.put, bucket.copy_onto_itself
    bucket.put = lambda *a, **k: writes.append(a[0]) or real_put(*a, **k)
    bucket.copy_onto_itself = lambda name: writes.append(name) or real_copy(name)
    assert status(client).status_code == 200
    assert writes == []


def test_a_plate_whose_summary_says_nothing_of_its_needs_gets_a_verdict(client, relay,
                                                                         bucket):
    # A sliced file of before the deploy: the relay is given a plate, so its verdict allows
    # the send and preselects nothing, rather than no verdict at all.
    write_stored(bucket, summary=summary_without_needs())
    status(client)
    assert calls(relay, "printer")[0]["plate"] == NONE


def write_of_another_group(bucket):
    record = write_stored(bucket)
    write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND,
                 dict(record, group="another-group-of-the-user"))


def write_submitted(bucket, clock, standin):
    standin.add_job(JOB, USER, "plate", "sub", queued(JOB))
    sliced.note_submitted(bucket, USER, JOB, GROUP, clock.now())


def test_a_slice_submitted_in_another_configuration_of_the_user_is_read(client, relay, bucket):
    write_of_another_group(bucket)
    assert status(client, f"?slice={JOB}").status_code == 200
    assert calls(relay, "printer")[0]["plate"] is not None


@pytest.mark.parametrize("case", ["not known", "another user's",
                                  "not finished", "past its keeping", "an id of another form",
                                  "empty"])
def test_a_slice_that_cannot_be_used_answers_as_without_it(client, relay, bucket, clock,
                                                           standin, case):
    query = f"?slice={JOB}"
    if case == "another user's":
        write_stored(bucket, user="another-user")
    elif case == "not finished":
        write_submitted(bucket, clock, standin)
    elif case == "past its keeping":
        write_stored(bucket, summary=dict(summary_without_needs(), **NEEDS))
        at(clock, ENDED + 2 * HOUR)
    elif case == "an id of another form":
        write_stored(bucket)
        query = "?slice=../" + JOB
    elif case == "empty":
        query = "?slice="
    relay.answer("printer", "printer-free.json")
    asked = len(standin.requests)
    answer = status(client, query)
    assert (answer.status_code, answer.get_json()) == (200, example("printer-free.json"))
    assert calls(relay, "printer")[0]["plate"] is None
    assert len(standin.requests) == asked  # the slice service is never asked


def test_a_state_bucket_that_fails_reading_the_slice_answers_as_without_it(client, relay,
                                                                           bucket, log):
    write_stored(bucket)
    bucket.refuse_reads = True
    answer = status(client)
    assert answer.status_code == 200
    assert calls(relay, "printer")[0]["plate"] is None
    [line] = log.events("plate_needs_unread")
    assert line["slice"] == JOB and "refuses reads" in line["why"]


def test_the_relays_refusal_of_a_status_for_a_plate_is_passed_unchanged(client, relay, bucket):
    write_stored(bucket, summary=dict(summary_without_needs(), **NEEDS))
    relay.answer("printer", "printer-rate-limited.json")
    answer = status(client)
    assert (answer.status_code, answer.get_json()) == (429, example("printer-rate-limited.json"))
