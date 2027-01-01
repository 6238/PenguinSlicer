"""A send's own checks, storing afresh, and what the relay is handed (README-details.md,
"Running the relay, from phase 5", item 6, and "Two hours, the sweep, and the backstop";
contracts/wizard-front-server.md, "`POST /api/printer/deliveries` — send";
contracts/relay-caller.md, `send`). All on a fake clock against the stand-in relay and the
stand-in for the slice service; none waits."""

import hashlib
import json

import pytest

import relay_fake
from front_helpers import Lines, nobody_listens, shut, sign_in
from penguin_front import sliced
from penguin_front.records import write_record
from printer_helpers import (app, bucket, calls, client, example, log, open_,  # noqa: F401
                             printer_app, relay)
from sliced_helpers import (ENDED, ENDED_AT, FILE, GROUP, JOB, SUMMARY, USER, at, queued,
                            write_stored)

HOUR = 3600


def send(client, job=JOB, **extra):
    return open_(client, "POST", "/api/printer/deliveries",
                 data=json.dumps({"slice": job, **extra}))


def stored_at(bucket, job=JOB, user=USER):
    [entry] = [e for e in bucket.list(sliced.file_name(user, job))]
    return entry.stored_at


def with_fields(bucket, **fields):
    """A stored sliced file whose record has these fields changed (None: left out)."""
    record = write_stored(bucket)
    record = {k: v for k, v in {**record, **fields}.items() if v is not None}
    write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND, record)
    return record


# Accepted.

def test_an_accepted_send_stores_the_file_afresh_and_hands_the_relay_its_sliced_file(
        client, relay, bucket, clock, log):
    with_fields(bucket, sha256=hashlib.sha256(FILE).hexdigest(),
                description="3 instances of Bracket")
    before = stored_at(bucket)
    at(clock, ENDED + HOUR)
    answer = send(client, other="ignored")
    assert answer.status_code == 202
    assert answer.get_json() == example("printer-send-accepted.json")
    assert stored_at(bucket) == clock.now() > before
    [arguments] = calls(relay, "send")
    assert arguments["sliced_file"] == relay_fake.SlicedFile(
        slice=JOB, user_key=USER, file=SUMMARY["file"], size_bytes=1843207,
        sha256=hashlib.sha256(FILE).hexdigest(), description="3 instances of Bracket",
        needs=relay_fake.PlateNeeds(material=SUMMARY["material"],
                                    nozzle_diameter_mm=SUMMARY["nozzle_diameter_mm"],
                                    nozzle_flow=SUMMARY["nozzle_flow"],
                                    filament_id=SUMMARY["filament_id"],
                                    filament_profile=SUMMARY["filament_profile"],
                                    printer_model=SUMMARY["printer_model"],
                                    build_plate=SUMMARY["build_plate"]))
    [line] = log.events("sliced_file_sent")
    assert (line["repeat"], line["stored_afresh"]) == (False, True)


def test_a_send_hands_the_relay_the_sliced_file_of_the_slice_job_it_names_never_a_later_ones(
        client, relay, bucket):
    # phase 2 review, item 22: two slice jobs of one plate, each stored; a send names its slice job
    later_file = b"the later plate configuration" * 50
    write_stored(bucket)
    write_stored(bucket, "7d4e0a61", file=later_file, size_bytes=len(later_file),
                 summary=dict(SUMMARY, file="later.gcode.3mf"))
    assert send(client).status_code == 202
    assert send(client, job="7d4e0a61").status_code == 202
    first, later = [c["sliced_file"] for c in calls(relay, "send")]
    assert (first.slice, first.file, first.sha256) == \
        (JOB, SUMMARY["file"], hashlib.sha256(FILE).hexdigest())
    assert (later.slice, later.file, later.sha256) == \
        ("7d4e0a61", "later.gcode.3mf", hashlib.sha256(later_file).hexdigest())


def test_a_send_while_its_slice_use_is_live_writes_nothing_and_still_reaches_send(
        client, relay, bucket, clock):
    with_fields(bucket, sha256="ab" * 32, description="d")
    relay.uses[(GROUP, JOB)] = relay_fake.SliceUse(live=True, last_ended_at=None)
    before = stored_at(bucket)
    writes = []
    real_put, real_copy = bucket.put, bucket.copy_onto_itself
    bucket.put = lambda *a, **k: writes.append(a[0]) or real_put(*a, **k)
    bucket.copy_onto_itself = lambda name: writes.append(name) or real_copy(name)
    at(clock, ENDED + 5 * HOUR)  # past the slice's two hours: the live print keeps it
    assert send(client).status_code == 202
    assert writes == [] and stored_at(bucket) == before
    assert len(calls(relay, "send")) == 1


def test_a_record_without_a_description_is_described_by_its_summarys_count(client, relay,
                                                                              bucket):
    with_fields(bucket, sha256="ab" * 32, description=None)
    send(client)
    assert calls(relay, "send")[0]["sliced_file"].description == "3 instances"


def test_a_record_without_a_sha256_has_it_computed_once_and_kept(client, relay, bucket):
    with_fields(bucket, sha256=None, description="d")
    opened = []
    real_open = bucket.open
    bucket.open = lambda name: opened.append(name) or real_open(name)
    send(client)
    send(client)
    file_reads = [n for n in opened if n == sliced.file_name(USER, JOB)]
    assert len(file_reads) == 1
    assert sliced.read(bucket, USER, JOB, Lines())["sha256"] == \
        hashlib.sha256(FILE).hexdigest()
    assert [c["sliced_file"].sha256 for c in calls(relay, "send")] == \
        [hashlib.sha256(FILE).hexdigest()] * 2


def test_a_sha256_that_cannot_be_kept_is_still_handed_on_with_a_line(client, relay, bucket,
                                                                     log):
    with_fields(bucket, sha256=None, description="d")
    real_put = bucket.put

    def refuse_records(name, data, **condition):
        if name.endswith(".json"):
            raise sliced.BucketUnavailable("records, by the test")
        return real_put(name, data, **condition)

    bucket.put = refuse_records
    assert send(client).status_code == 202
    assert calls(relay, "send")[0]["sliced_file"].sha256 == hashlib.sha256(FILE).hexdigest()
    assert log.events("sliced_sha256_unwritten")


def test_the_relays_refusal_of_a_send_is_passed_unchanged(client, relay, bucket):
    with_fields(bucket, sha256="ab" * 32, description="d")
    relay.answer("send", "printer-send-refused-busy.json")
    answer = send(client)
    assert (answer.status_code, answer.get_json()) == \
        (409, example("printer-send-refused-busy.json"))


SEND_ANSWERS = sorted(file for call, file in relay_fake.example_answers() if call == "send")


def test_every_answer_of_the_contracts_send_table_has_its_example():
    assert {"printer-send-accepted.json", "printer-send-not-paired.json",
            "printer-send-connector-never-reported.json", "printer-send-connector-silent.json",
            "printer-send-no-printer-status.json", "printer-send-printer-unreachable.json",
            "printer-send-state-unrecognised.json", "printer-send-refused-busy.json",
            "printer-send-refused-paused.json", "printer-send-job-in-flight.json",
            "printer-send-nozzle-mismatch.json", "printer-send-connector-needs-restart.json",
            "printer-send-filament-source-gone.json", "printer-send-filament-source-empty.json",
            "printer-send-filament-source-unnamable.json",
            "printer-change-rate-limited.json", "printer-rate-limited.json"} == set(SEND_ANSWERS)


@pytest.mark.parametrize("file", SEND_ANSWERS)
def test_each_answer_of_the_relays_send_is_passed_unchanged(client, relay, bucket, file):
    with_fields(bucket, sha256="ab" * 32, description="d")
    relay.answer("send", file)
    status, headers = relay_fake.example_answers()[("send", file)]
    answer = send(client)
    assert (answer.status_code, answer.get_json()) == (status, example(file))
    assert answer.headers.get("Retry-After") == headers.get("Retry-After")


# The filament source the send names (contracts/wizard-front-server.md, "The send names its
# filament source").

@pytest.mark.parametrize("place", [{"kind": "external"}, {"kind": "ams", "unit": 0, "slot": 2},
                                   {"kind": "ams", "unit": 128, "slot": 0},
                                   {"kind": "ams", "unit": 9, "slot": -1}])
def test_a_print_from_of_either_form_reaches_the_relay_as_the_page_sent_it(client, relay,
                                                                           bucket, place):
    # The ranges are the relay's to judge (`filament_source_gone`, `_unnamable`).
    with_fields(bucket, sha256="ab" * 32, description="d")
    assert send(client, print_from=place).status_code == 202
    assert calls(relay, "send")[0]["print_from"] == place


def test_an_absent_one_reaches_it_as_none(client, relay, bucket):
    with_fields(bucket, sha256="ab" * 32, description="d")
    assert send(client).status_code == 202
    assert calls(relay, "send")[0]["print_from"] is None


@pytest.mark.parametrize("place", [
    None, "external", 0, [], ["external"], {}, {"kind": "external", "unit": 0},
    {"kind": "EXTERNAL"}, {"kind": "spool"}, {"kind": None}, {"kind": 1},
    {"kind": "ams"}, {"kind": "ams", "unit": 0}, {"kind": "ams", "slot": 0},
    {"kind": "ams", "unit": True, "slot": 0}, {"kind": "ams", "unit": 0, "slot": False},
    {"kind": "ams", "unit": 0.0, "slot": 0}, {"kind": "ams", "unit": 0, "slot": "1"},
    {"kind": "ams", "unit": None, "slot": 0},
    {"kind": "ams", "unit": 0, "slot": 0, "tray": 0},
    {"kind": "external", "unit": 0, "slot": 0}, {"unit": 0, "slot": 0},
])
def test_a_malformed_print_from_never_reaches_the_relay(client, relay, bucket, clock, place):
    with_fields(bucket, sha256="ab" * 32, description="d")
    before = stored_at(bucket)
    at(clock, ENDED + HOUR)
    answer = send(client, print_from=place)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert "print_from" in answer.get_json()["detail"]
    assert calls(relay, "send") == []
    assert stored_at(bucket) == before  # refused before the sliced file is stored afresh


def test_a_malformed_print_from_is_refused_before_the_slice_is_looked_for(client, relay):
    answer = send(client, job="s-never", print_from={"kind": "ams"})
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")


@pytest.mark.parametrize("file", [
    "printer-send-nozzle-mismatch.json", "printer-send-filament-source-gone.json",
    "printer-send-filament-source-empty.json", "printer-send-filament-source-unnamable.json"])
def test_each_refusal_for_the_plate_passes_unchanged_with_the_source_named(
        client, relay, bucket, log, file):
    with_fields(bucket, sha256="ab" * 32, description="d")
    relay.answer("send", file)
    answer = send(client, print_from={"kind": "ams", "unit": 0, "slot": 1})
    assert (answer.status_code, answer.get_json()) == (409, example(file))
    assert calls(relay, "send")[0]["print_from"] == {"kind": "ams", "unit": 0, "slot": 1}
    [line] = [line for line in log.events("error") if line.get("code") == example(file)["code"]]
    assert line["status"] == 409


def test_store_unavailable_from_send_is_front_state_bucket_unreachable(client, relay, bucket):
    with_fields(bucket, sha256="ab" * 32, description="d")
    relay.fail("send", relay_fake.StoreUnavailable("by the test"))
    assert send(client).get_json()["code"] == "front.state_bucket_unreachable"


# The front server's own refusals, none reaching the relay's send.

def refused(client, relay, job=JOB):
    answer = send(client, job)
    assert calls(relay, "send") == []
    return answer.status_code, answer.get_json()


def test_another_users_slice_and_one_not_known_are_alike(client, relay, bucket):
    write_stored(bucket, user="another-user")
    answers = [refused(client, relay, job) for job in (JOB, "s-never")]
    for status, body in answers:
        assert status == 404 and body["code"] == "front.slice_unknown"
    assert len({body["detail"].replace(job, "<slice>")
                for (_s, body), job in zip(answers, (JOB, "s-never"))}) == 1


# A sliced file submitted in one configuration and sent in another.

ELSEWHERE = "another-configuration-of-the-user"


def record_of(bucket):
    return sliced.read(bucket, USER, JOB, Lines())


def test_a_sliced_file_of_another_configuration_is_sent(client, relay, bucket):
    with_fields(bucket, group=ELSEWHERE)
    in_the_record = []
    real_send = relay.send
    relay.send = lambda *a, **k: in_the_record.append(record_of(bucket).get("sent_under")) \
        or real_send(*a, **k)
    assert send(client).status_code == 202
    assert send(client).status_code == 202
    first = calls(relay, "send")[0]
    assert (first["asker"].group, first["sliced_file"].slice) == (GROUP, JOB)
    # Written before the relay is asked, once.
    assert in_the_record == [[GROUP], [GROUP]]
    assert record_of(bucket)["group"] == ELSEWHERE


def test_a_send_where_it_was_submitted_keeps_no_other_configuration(client, bucket):
    with_fields(bucket)
    assert send(client).status_code == 202
    assert "sent_under" not in record_of(bucket)


def test_a_record_that_changes_meanwhile_keeps_both_changes(client, bucket):
    with_fields(bucket, group=ELSEWHERE, sha256="ab" * 32)
    real_put, raced = bucket.put, []

    def put(name, data, **condition):
        if name == sliced.record_name(USER, JOB) and not raced:
            raced.append(name)
            write_record(bucket, name, sliced.KIND,
                         dict(record_of(bucket), sent_under=["a-third-configuration"]))
        return real_put(name, data, **condition)

    bucket.put = put
    assert send(client).status_code == 202
    assert record_of(bucket)["sent_under"] == ["a-third-configuration", GROUP]


def test_a_send_whose_configuration_is_not_written_never_reaches_the_relay(client, relay,
                                                                          bucket):
    with_fields(bucket, group=ELSEWHERE, sha256="ab" * 32)
    bucket.refuse_writes = True
    status, body = refused(client, relay)
    assert (status, body["code"]) == (503, "front.state_bucket_unreachable")


def test_a_send_refused_after_the_write_does_not_keep_the_file(client, relay, bucket, clock):
    with_fields(bucket, group=ELSEWHERE)
    relay.answer("send", "printer-send-storage-card-missing.json")
    assert send(client).status_code == 409
    assert record_of(bucket)["sent_under"] == [GROUP]
    # No delivery job is there: the two hours from the slice's end hold.
    at(clock, ENDED + 2 * HOUR)
    assert send(client).get_json()["code"] == "front.sliced_file_expired"


def test_another_users_slice_job_still_followed_with_no_record_is_unknown_like_any_other(
        app, client, relay, standin):
    # A 409 here would tell the user that another user's slice job exists.
    standin.add_job("j-theirs", "another-user", "plate", "sub", queued("j-theirs"))
    app.extensions["penguin_front"]["follower"].follow("another-user", "j-theirs", GROUP)
    status, body = refused(client, relay, "j-theirs")
    assert (status, body["code"]) == (404, "front.slice_unknown")
    never = refused(client, relay, "s-never")[1]
    assert body == dict(never, detail=never["detail"].replace("s-never", "j-theirs"))


def but_detail(report):
    return {k: v for k, v in report.items() if k != "detail"}


def test_a_slice_not_known_is_the_examples_answer_its_detail_of_the_same_form(client, relay):
    status, body = refused(client, relay, "s-never")
    expected = example("printer-send-slice-unknown.json")
    assert (status, but_detail(body)) == (404, but_detail(expected))
    assert body["detail"] == f"no sliced file of slice 's-never' for this user in group {GROUP}"
    assert expected["detail"] == ("no sliced file of slice '5e2b8c19' for this user in group "
                                  "61a9c0d2e4b7f80012345678")


def test_an_unfinished_slice_is_the_examples_answer_its_detail_of_the_same_form(
        client, relay, bucket, clock, standin):
    standin.add_job("j-running", USER, "plate", "sub", queued("j-running"))
    sliced.note_submitted(bucket, USER, "j-running", GROUP, clock.now())
    status, body = refused(client, relay, "j-running")
    expected = example("printer-send-not-ready.json")
    assert (status, but_detail(body)) == (409, but_detail(expected))
    own = "This plate's sliced file is not ready yet.\n"
    assert body["detail"] == own + "slice j-running: not finished, no sliced file stored"
    assert expected["detail"] == own + "slice 5e2b8c19: not finished, no sliced file stored"


def test_a_send_without_a_slice_is_the_examples_bad_request(client, relay):
    answer = open_(client, "POST", "/api/printer/deliveries", data=json.dumps({"plate": "x"}))
    assert (answer.status_code, answer.get_json()) == \
        (400, example("printer-send-bad-request.json"))
    assert calls(relay, "send") == []


@pytest.mark.parametrize("job", ["../x", "a" * 65, "", "a b"])
def test_an_id_of_another_form_is_unknown(client, relay, job):
    assert refused(client, relay, job)[1]["code"] == "front.slice_unknown"


@pytest.mark.parametrize("known_by", ["its submitted record", "its following"])
def test_an_unfinished_slice_is_front_sliced_file_not_ready_without_asking_the_slice_service(
        app, client, relay, bucket, clock, standin, known_by):
    standin.add_job("j-running", USER, "plate", "sub", queued("j-running"))
    if known_by == "its submitted record":
        sliced.note_submitted(bucket, USER, "j-running", GROUP, clock.now())
    else:
        app.extensions["penguin_front"]["follower"].follow(USER, "j-running", GROUP)
    asked = len([r for r in standin.requests if r.path == "/slices/j-running"])
    status, body = refused(client, relay, "j-running")
    assert (status, body["code"]) == (409, "front.sliced_file_not_ready")
    assert len([r for r in standin.requests if r.path == "/slices/j-running"]) == asked


def test_a_slice_with_no_record_and_no_following_is_unknown_without_asking_the_slice_service(
        client, relay, standin):
    # Only a stored sliced file can be sent, and every stored one has its record: the slice
    # service, which may still be slicing it, is not asked.
    standin.add_job("j-running", USER, "plate", "sub", queued("j-running"))
    status, body = refused(client, relay, "j-running")
    assert (status, body["code"]) == (404, "front.slice_unknown")
    assert [r for r in standin.requests if r.path.startswith("/slices/j-running")] == []


def test_an_expired_slice_is_410_with_the_contracts_example_body(client, relay, bucket,
                                                                 clock):
    write_stored(bucket)
    at(clock, ENDED + 2 * HOUR)
    status, body = refused(client, relay)
    expected = example("printer-send-expired.json")
    assert status == 410
    assert {k: v for k, v in body.items() if k != "detail"} == \
        {k: v for k, v in expected.items() if k != "detail"}
    assert body["detail"] == (f"slice {JOB} ended at {ENDED_AT} and was never printed; its "
                              "sliced file was kept 7200 s")


def test_a_record_an_earlier_send_turned_expired_is_410_again(client, relay, bucket, clock):
    write_stored(bucket)
    at(clock, ENDED + 2 * HOUR)
    assert refused(client, relay)[0] == 410
    assert sliced.read(bucket, USER, JOB, Lines())["state"] == "expired"
    status, body = refused(client, relay)
    assert (status, body["code"]) == (410, "front.sliced_file_expired")


def test_a_record_the_sweep_turned_expired_is_410(app, client, relay, bucket, clock):
    write_stored(bucket)
    at(clock, ENDED + 2 * HOUR)
    assert app.extensions["penguin_front"]["sweeper"].sweep()["files_expired"] == 1
    assert sliced.read(bucket, USER, JOB, Lines())["state"] == "expired"
    status, body = refused(client, relay)
    assert (status, body["code"]) == (410, "front.sliced_file_expired")
    assert body["remedy"] == example("printer-send-expired.json")["remedy"]


def test_a_sliced_file_gone_from_the_state_bucket_is_410_and_its_record_expired(
        client, relay, bucket):
    write_stored(bucket)
    bucket.delete(sliced.file_name(USER, JOB))
    assert refused(client, relay)[0] == 410
    assert sliced.read(bucket, USER, JOB, Lines())["state"] == "expired"


def test_a_sliced_file_removed_between_the_check_and_the_fresh_store_is_410(
        client, relay, bucket):
    # The race the contract accepts: the sweep removes the file just after the check.
    write_stored(bucket)
    real_copy = bucket.copy_onto_itself

    def removed_first(name):
        bucket.delete(name)
        return real_copy(name)

    bucket.copy_onto_itself = removed_first
    assert refused(client, relay)[0] == 410


def test_a_sliced_file_removed_before_its_sha256_is_read_is_410(client, relay, bucket):
    with_fields(bucket, sha256=None)
    real_copy = bucket.copy_onto_itself

    def removed_after(name):
        moment = real_copy(name)
        bucket.delete(name)
        return moment

    bucket.copy_onto_itself = removed_after
    assert refused(client, relay)[0] == 410


def test_a_record_the_sweep_expired_while_its_sha256_was_read_is_never_turned_back(
        client, relay, bucket):
    record = with_fields(bucket, sha256=None)
    real_open = bucket.open

    def expired_meanwhile(name):
        opened = real_open(name)
        if name.endswith(".gcode.3mf"):
            write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND,
                         dict(record, state="expired", expired_at=ENDED_AT))
        return opened

    bucket.open = expired_meanwhile
    send(client)
    assert sliced.read(bucket, USER, JOB, Lines())["state"] == "expired"
    assert "sha256" not in sliced.read(bucket, USER, JOB, Lines())


def test_a_lost_sliced_file_is_unknown(client, relay, bucket, clock):
    write_record(bucket, sliced.record_name(USER, JOB), sliced.KIND, {
        "slice": JOB, "group": GROUP, "state": "lost", "lost_at": ENDED_AT,
        "slice_ended_at": ENDED_AT})
    status, body = refused(client, relay)
    assert (status, body["code"]) == (404, "front.slice_unknown")


def test_a_sends_record_is_read_once(client, relay, bucket):
    with_fields(bucket, sha256="ab" * 32, description="d")
    real_get, reads = bucket.get, []
    bucket.get = lambda name: reads.append(name) or real_get(name)
    assert send(client).status_code == 202
    assert reads.count(sliced.record_name(USER, JOB)) == 1


def test_a_state_bucket_failing_when_the_file_is_looked_for_is_503(client, relay, bucket):
    write_stored(bucket)

    def failing(prefix):
        raise sliced.BucketUnavailable("the listing, by the test")

    bucket.list = failing
    status, body = refused(client, relay)
    assert (status, body["code"]) == (503, "front.state_bucket_unreachable")


def test_a_record_deleted_just_after_the_send_read_it_never_asks_the_slice_service(
        app, client, relay, bucket, clock, standin):
    # The sweep may delete an `expired` record at any moment: the send decides from the
    # record it read, so the slice service is never asked.
    write_stored(bucket)
    at(clock, ENDED + 2 * HOUR)
    app.extensions["penguin_front"]["sweeper"].sweep()
    real_get = bucket.get

    def deleted_after(name):
        got = real_get(name)
        if name == sliced.record_name(USER, JOB):
            bucket.delete(name)
        return got

    bucket.get = deleted_after
    status, body = refused(client, relay)
    assert (status, body["code"]) == (410, "front.sliced_file_expired")
    assert [r for r in standin.requests if r.path.startswith(f"/slices/{JOB}")] == []


@pytest.mark.parametrize("submitted", [False, True])
def test_a_slice_service_that_does_not_answer_never_reaches_a_sends_answer(
        tmp_path, clock, log, bucket, submitted):
    # The send's answers are the contract's table alone: never `front.slice_unreachable`.
    class Nobody:
        url = nobody_listens()

    app = printer_app(tmp_path, clock, log, Nobody(), bucket)
    try:
        client = app.test_client()
        sign_in(client)
        if submitted:
            sliced.note_submitted(bucket, USER, "j-unknown", GROUP, clock.now())
        status, body = refused(client, app.extensions["penguin_front"]["relay"], "j-unknown")
        assert (status, body["code"]) == ((409, "front.sliced_file_not_ready") if submitted
                                          else (404, "front.slice_unknown"))
    finally:
        shut(app)


@pytest.mark.parametrize("fails", ["reads", "copy", "sha256 read"])
def test_a_state_bucket_that_fails_is_503_and_never_reaches_send(client, relay, bucket,
                                                                fails):
    with_fields(bucket, sha256=None if fails == "sha256 read" else "ab" * 32)
    if fails == "reads":
        bucket.refuse_reads = True
    elif fails == "copy":
        def failing(name):
            raise sliced.BucketUnavailable("by the test")
        bucket.copy_onto_itself = failing
    else:
        real_open = bucket.open

        def failing(name):
            if name.endswith(".gcode.3mf"):
                raise sliced.BucketUnavailable("by the test")
            return real_open(name)
        bucket.open = failing
    assert refused(client, relay)[1]["code"] == "front.state_bucket_unreachable"
