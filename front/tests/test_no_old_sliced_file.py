"""The front server never answers a request for a plate's sliced file with one made from an
earlier plate configuration (phase 2 review, item 22; README-details.md, "The sliced file's
details and the sliced file"). A sliced file is asked for by its slice job's id alone, never by
the plate: each slice job of one plate has its own file and details, and a slice job that a later
one of the same plate replaced has no sliced file, whatever the later one stored. The record of the
review is docs/orchestration/phase-2-feedback/records/invalidation-review.md. Nothing here reads
the real clock or sleeps."""

from sliced_helpers import (FILE, JOB, SUMMARY, USER, Told, app, bucket, client,  # noqa: F401
                            context, done, get, log, running, write_stored)

LATER = "7d4e0a61"
LATER_FILE = b"the later plate configuration's sliced file" * 64
LATER_SUMMARY = dict(SUMMARY, file="Bracket_plus2-20261127-2240.gcode.3mf", instances=4)


def test_no_request_names_a_plate_every_sliced_file_request_names_its_slice_job(app):
    rules = [rule.rule for rule in app.url_map.iter_rules()]
    assert not [r for r in rules if "plate" in r]
    sliced_file_rules = sorted(r for r in rules if r.startswith("/api/slices/<"))
    assert sliced_file_rules == ["/api/slices/<slice>", "/api/slices/<slice>/events",
                                 "/api/slices/<slice>/file", "/api/slices/<slice>/summary"]


def test_two_slice_jobs_of_one_plate_each_answer_their_own_file_and_details(client, bucket):
    write_stored(bucket)
    write_stored(bucket, LATER, file=LATER_FILE, size_bytes=len(LATER_FILE), summary=LATER_SUMMARY)
    first = get(client, f"/api/slices/{JOB}/file", buffered=True)
    later = get(client, f"/api/slices/{LATER}/file", buffered=True)
    assert first.get_data() == FILE
    assert later.get_data() == LATER_FILE
    assert first.headers["Content-Disposition"] == f'attachment; filename="{SUMMARY["file"]}"'
    assert later.headers["Content-Disposition"] == f'attachment; filename="{LATER_SUMMARY["file"]}"'
    assert get(client, f"/api/slices/{JOB}/summary").get_json()["sliced_file"]["slice"] == JOB
    assert get(client, f"/api/slices/{LATER}/summary").get_json()["sliced_file"]["file"] == \
        LATER_SUMMARY["file"]


def test_a_slice_job_replaced_by_a_later_one_of_the_same_plate_has_no_sliced_file(
        app, client, standin, bucket):
    # the plate's first slice job, replaced while it waited; the later one finished and stored
    standin.add_job("j1", USER, "plate-1", "s1",
                    dict(running("j1", 3), state="cancelled", cancel_reason="replaced"))
    standin.add_job(LATER, USER, "plate-1", "s2", running(LATER, 2), file=LATER_FILE,
                    summary=LATER_SUMMARY)
    follower = context(app)["follower"]
    told = Told()
    follower.follow(USER, LATER, "dev-group")
    follower.subscribe(USER, LATER, told)
    standin.changes.wait_for(lambda: standin.open_streams(LATER) == 1, "the following's stream")
    standin.report(LATER, done(LATER, 3))
    told.wait_for(lambda: None in told.items, "the following's end")
    assert get(client, f"/api/slices/{LATER}/file", buffered=True).get_data() == LATER_FILE
    for tail in ("file", "summary"):
        answer = get(client, f"/api/slices/j1/{tail}", buffered=True)
        assert (answer.status_code, answer.get_json()["code"]) == \
            (409, "front.sliced_file_not_ready")
    asked = get(client, "/api/slices/j1").get_json()["progress"]
    assert (asked["state"], asked["cancel_reason"]) == ("cancelled", "replaced")
    assert "sliced_file" not in asked
