"""The report of the front server's joints, `GET /health/joints` (joints.py; README-details.md,
"The report of the joints"; contracts/wizard-front-server.md): versions, moments of the front
server's own clock and yes or no, never anything of a user's, with no sign-in and no check of
host or origin; what the check after each deploy reads instead of a bucket."""

import pytest

from front_helpers import RELAY_KEY, VERSION, Lines, front
from penguin_front import joints
from penguin_front.buckets import BucketUnavailable, ConditionFailed, FolderBucket
from penguin_front.gathering import Gatherer
from penguin_front.slice_client import SliceClient
from test_gathering import Followed, Kept

FIELDS = {"version", "reduced", "now", "started_at", "background_work", "state_bucket",
          "log_bucket",
          "slice_service", "slice_log_gathered_at", "log_file_written_at", "failing"}
NEVER_WRITTEN = {"last_write_ok": None, "last_write_at": None, "last_answered_write_at": None}


def test_a_fresh_front_server_reports_its_version_its_start_and_nothing_written(tmp_path,
                                                                             clock):
    clock.advance(12.5)
    app = front(tmp_path, clock)
    clock.advance(3)
    answer = app.test_client().get("/health/joints")
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    report = answer.get_json()
    assert set(report) == FIELDS
    assert report["version"] == VERSION
    assert report["started_at"] == joints.moment(clock.now() - 3)
    assert report["now"] == joints.moment(clock.now())
    assert report["state_bucket"] == NEVER_WRITTEN
    assert report["slice_service"] == {"version": None, "heard_at": None}
    assert report["slice_log_gathered_at"] is None and report["log_file_written_at"] is None
    assert "Set-Cookie" not in answer.headers


def test_the_reduced_form_is_named_in_the_report_and_at_start(tmp_path, clock):
    # Hosted without the Onshape app's secret and with folders for buckets: both reduced.
    log = Lines()
    app = front(tmp_path, clock, log, PENGUIN_BASE_URL="https://penguinslicer.example",
                PENGUIN_ONSHAPE_CLIENT_SECRET=None)
    assert app.test_client().get("/health/joints").get_json()["reduced"] == [
        "sign_in", "buckets"]
    warned = log.events("reduced_form")
    assert [line["what"] for line in warned] == ["sign_in", "buckets"]
    assert "nobody can sign in" in warned[0]["detail"]
    assert "lost at every deploy or restart" in warned[1]["detail"]
    (tmp_path / "whole").mkdir()
    whole = front(tmp_path / "whole", clock)
    assert whole.test_client().get("/health/joints").get_json()["reduced"] == []


def test_it_needs_no_sign_in_and_no_host_or_origin_check_when_hosted(tmp_path, clock):
    app = front(tmp_path, clock, PENGUIN_BASE_URL="https://penguinslicer.example",
                PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)
    answer = app.test_client().get("/health/joints", headers={
        "Host": "elsewhere.example", "Origin": "https://elsewhere.example",
        "Sec-Fetch-Site": "cross-site"})
    assert answer.status_code == 200 and answer.get_json()["version"] == VERSION


def test_a_write_to_the_state_bucket_is_reported_and_a_failed_one_after_it(tmp_path, clock):
    app = front(tmp_path, clock)
    bucket = app.extensions["penguin_front"]["state_bucket"]
    clock.advance(10)
    bucket.put("x/a", b"1")
    written = clock.now()
    clock.advance(5)
    with pytest.raises(ConditionFailed):
        bucket.put("x/a", b"2", if_absent=True)       # the bucket answered: a joint that works
    answered = clock.now()
    clock.advance(5)
    (tmp_path / "state" / "y").write_bytes(b"")      # a file where a folder must be
    with pytest.raises(BucketUnavailable):
        bucket.put("y/b", b"3")
    report = app.test_client().get("/health/joints").get_json()["state_bucket"]
    assert written < answered
    assert report == {"last_write_ok": False, "last_write_at": joints.moment(clock.now()),
                      "last_answered_write_at": joints.moment(answered)}


def test_a_log_file_written_is_reported(tmp_path, clock):
    app = front(tmp_path, clock)
    ctx = app.extensions["penguin_front"]
    ctx["log"] = Kept(clock, tmp_path / "log2")      # the log as built, on a folder
    ctx["log"].write("start", version=VERSION)
    clock.advance(60)
    assert ctx["log"].flush() is not None
    report = app.test_client().get("/health/joints").get_json()
    assert report["log_file_written_at"] == joints.moment(clock.now())
    assert report["log_bucket"]["last_write_ok"] is True


@pytest.fixture
def client(standin):
    client = SliceClient(standin.url)
    yield client
    client.close()


def test_the_slice_services_version_is_reported_as_its_newest_line_read_says(tmp_path, clock,
                                                                           client, standin):
    gatherer = Gatherer(clock=clock, slice_client=client,
                        bucket=FolderBucket(tmp_path / "state", clock), follower=Followed(),
                        log=Kept(clock, tmp_path / "log"))
    gatherer.gather_once()
    assert gatherer.last_gathered == clock.now() and gatherer.slice_heard is None
    standin.log_line("slice_service_started", version="20261206T010000Z-aaaaaaa")
    standin.log_line("slice_job", state="queued", job="j1", user_key="u1")
    clock.advance(5)
    gatherer.gather_once()
    assert gatherer.slice_heard == ("20261206T010000Z-aaaaaaa", clock.now())
    standin.log_line("slice_service_load", version="20261206T020000Z-bbbbbbb")
    clock.advance(5)
    gatherer.gather_once()
    assert gatherer.slice_heard == ("20261206T020000Z-bbbbbbb", clock.now())
    heard = clock.now()
    clock.advance(5)
    gatherer.gather_once()                       # nothing new: the version heard stays
    assert gatherer.slice_heard == ("20261206T020000Z-bbbbbbb", heard)
    assert gatherer.last_gathered == clock.now()


def test_a_slice_service_that_cannot_be_read_moves_no_moment(tmp_path, clock):
    from front_helpers import nobody_listens

    unreachable = SliceClient(nobody_listens())
    try:
        gatherer = Gatherer(clock=clock, slice_client=unreachable,
                            bucket=FolderBucket(tmp_path / "state", clock),
                            follower=Followed(), log=Kept(clock, tmp_path / "log"))
        gatherer.gather_once()
    finally:
        unreachable.close()
    assert gatherer.last_gathered is None and gatherer.slice_heard is None


def test_the_report_holds_the_gatherers_and_whether_this_one_works(tmp_path, clock):
    app = front(tmp_path, clock)
    ctx = app.extensions["penguin_front"]
    ctx["gatherer"].slice_heard = ("20261206T020000Z-bbbbbbb", 100.0)
    ctx["gatherer"].last_gathered = 105.0
    report = app.test_client().get("/health/joints").get_json()
    assert report["slice_service"] == {"version": "20261206T020000Z-bbbbbbb",
                                       "heard_at": "1970-01-01T00:01:40.000Z"}
    assert report["slice_log_gathered_at"] == "1970-01-01T00:01:45.000Z"


def test_the_report_holds_the_failure_checks_failing_and_still_answers_200(tmp_path, clock):
    # The Sentry design's details, "The failure check": empty when all is well (and before
    # the check's first run), each work late or failing named once the check has begun.
    app = front(tmp_path, clock)
    client = app.test_client()
    assert client.get("/health/joints").get_json()["failing"] == []
    app.extensions["penguin_front"]["failure_check"].run()
    clock.advance(61)
    answer = client.get("/health/joints")
    assert answer.status_code == 200
    assert answer.get_json()["failing"] == [
        {"work": "slice_log", "reason": "late", "since": joints.moment(clock.now() - 61)}]


@pytest.mark.parametrize("newest, working", [
    (None, True), (type("N", (), {"working": False})(), False),
    (type("N", (), {"working": True})(), True),
    (type("N", (), {"stood_down": True})(), False), (object(), True)])
def test_whether_this_front_server_does_the_background_work(newest, working):
    assert joints._working(newest) is working


def test_the_report_names_no_user_and_reads_nothing_but_memory(tmp_path, clock):
    log = Lines()
    app = front(tmp_path, clock, log, PENGUIN_STATE_DIR=str(tmp_path / "missing" / "x"))
    (tmp_path / "missing").write_bytes(b"")          # every read of the state bucket fails
    answer = app.test_client().get("/health/joints")
    assert answer.status_code == 200 and log.lines == []
    text = answer.get_data(as_text=True)
    assert "dev-user" not in text and "dev-group" not in text and str(tmp_path) not in text
