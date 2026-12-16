"""The read commands, `sentry-resolve` and `sentry-test`, against FakeSentry, in Pacific times
and on FakeSentry's clock."""

import io
import json
import re
from pathlib import Path

import pytest

from fakes import DSN_KEY, MIRROR, FakeGit, FakeSentry, filled_settings
from penguin_deploy import sentry, sentry_read
from penguin_deploy.__main__ import main

SETTINGS = filled_settings()
TOKEN = "PLANTEDTOKEN7f3a"
HEAD = "9" * 40
MARK = "0a1b2c3d4e5f"
FRONT_RELEASE = "8" * 40


class Head(FakeGit):
    """The checkout the command runs from: HEAD is `HEAD`."""

    def resolve(self, commit):
        assert commit == "HEAD"
        return HEAD


def command(argv, fake, **kwargs):
    out = io.StringIO()
    status = main(argv, environ={"SENTRY_AUTH_TOKEN": TOKEN}, out=out, settings=SETTINGS,
                  sentry_opener=fake, now=lambda: fake.now, git=Head(),
                  clock=lambda: fake.now, sleep=fake.advance, **kwargs)
    text = out.getvalue()
    assert TOKEN not in text and DSN_KEY not in text
    return status, text


def test_usage_gives_penguinslicers_errors_the_others_as_one_figure_and_the_total():
    fake = FakeSentry(project=True)
    fake.usage["103"] = 42
    fake.log_bytes["103"] = 2 * 10 ** 8
    status, text = command(["sentry-usage"], fake)
    assert status == 0
    assert text.splitlines() == [
        "Sentry's errors accepted since Mon 12-14 (the billing month's start):",
        "penguinslicer: 42",
        "the organisation's other projects together: 1,500",
        "all projects: 1,542 of 5,000",
        "log bytes: penguinslicer 0.20 GB, all projects 1.20 GB of 5 GB",
        "(Sentry counts late: errors sent recently may not be counted yet)"]
    assert not any(slug in text for slug in MIRROR)


def test_usage_says_sentry_counts_late_and_no_reading_waits_for_the_count():
    """SEEN Wed 2026-12-16: three errors accepted raised the reading by one within minutes.
    Nothing waits for the count to catch up; the command says it may be behind."""
    fake = FakeSentry(project=True)
    fake.plant_error("An error just sent", {"component": "front"}, release=FRONT_RELEASE)
    status, text = command(["sentry-usage"], fake)
    assert status == 0 and "penguinslicer: 0" in text.splitlines()
    assert sentry_read.COUNTS_LATE in text
    fake.advance(fake.usage_lag_s)
    assert "penguinslicer: 1" in command(["sentry-usage"], fake)[1].splitlines()


def test_usage_while_sentry_answers_400_fails_plainly():
    fake = FakeSentry()
    fake.projects.clear()
    status, text = command(["sentry-usage"], fake)
    assert status == 1 and text.startswith("failed: the month's use answered 400")


def test_recent_marks_new_reopened_and_reopened_after_deploy_first():
    fake = FakeSentry(project=True)
    fake.plant_line("Deploy finished ok", {"work": "deploy", "event": "finish",
                                           "outcome": "ok"}, ago=1800, kind="run")
    fake.plant_issue("Old fault back after the fix", {}, first_ago=86400 * 3, last_ago=600)
    fake.plant_issue("A new fault", {}, first_ago=900, last_ago=900, substatus="new")
    fake.plant_issue("A regressed fault", {}, first_ago=86400 * 9, last_ago=3000,
                     substatus="regressed")
    fake.plant_issue("Too old to list", {}, first_ago=86400 * 9, last_ago=86400 * 2)
    fake.plant_issue("The mirror's", {}, first_ago=60, last_ago=60, slug="mirror-server")
    status, text = command(["sentry-recent", "--minutes", "60"], fake)
    lines = text.splitlines()
    assert status == 0
    assert lines[0] == "last deploy: Wed 12-16 11:30 PT"
    assert lines[1].startswith("PENGUINSLICER-1 (issue 7000) Old fault back after the fix: 3 "
                               "errors, first Sun 12-13 12:00 PT, last Wed 12-16 11:50 PT")
    assert lines[1].endswith("[reopened after deploy, not resolved]")
    assert any(line.startswith("PENGUINSLICER-2") and line.endswith("[new]") for line in lines)
    assert any("A regressed fault" in line and line.endswith("[reopened]") for line in lines)
    assert "Too old to list" not in text and "The mirror's" not in text


def test_an_issues_title_follows_its_newest_error():
    """SEEN Wed 2026-12-16: the deploy command's test issue, first sent at step 1, was titled
    with the newer error's mark."""
    fake = FakeSentry(project=True)
    for mark in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        fake.plant_error(f"Test error from the deploy command {mark}", {"component": "deploy"},
                         release=HEAD, fingerprint=["deploy", "test"])
        fake.advance(600)
    status, text = command(["sentry-recent", "--minutes", "60"], fake)
    assert status == 0
    [line] = text.splitlines()
    assert "Test error from the deploy command bbbbbbbbbbbb: 2 errors" in line


def test_one_error_read_whole_has_the_shape_seen_at_sentry():
    """SEEN Wed 2026-12-16: one event read whole carries `fingerprints`, `tags` as a list of
    key and value, the sent extra under `context`, `title` and `groupID`; not the event as
    sent."""
    fake = FakeSentry(project=True)
    fake.plant_error("Test error from the front", {"component": "front"},
                     release=FRONT_RELEASE, extra={"detail": "a test send"})
    [row] = fake.errors
    status, event = fake._get(["projects", fake.org_slug, "penguinslicer", "events", row["id"]],
                              {}, None)
    assert status == 200
    assert event["fingerprints"] == ["front", "Test error from the front"]
    assert {"key": "component", "value": "front"} in event["tags"]
    assert {"key": "release", "value": FRONT_RELEASE} in event["tags"]
    assert event["context"] == {"detail": "a test send"}
    assert event["title"] == event["message"] == "Test error from the front"
    [issue] = fake.issues.values()
    assert event["groupID"] == issue["id"] and event["release"] == FRONT_RELEASE
    assert not {"fingerprint", "extra", "logentry"} & set(event)


def test_recent_with_nothing_says_so():
    fake = FakeSentry(project=True)
    status, text = command(["sentry-recent", "--minutes", "60"], fake)
    assert status == 0 and "no issue of penguinslicer had an error" in text


def test_recent_with_no_deploy_read_marks_nothing_as_after_a_deploy():
    fake = FakeSentry(project=True)
    fake.plant_issue("An ongoing fault", {}, first_ago=86400, last_ago=60)
    status, text = command(["sentry-recent", "--minutes", "60"], fake)
    assert status == 0 and "last deploy" not in text
    assert text.splitlines()[0].endswith("last Wed 12-16 11:59 PT")


def test_logs_use_the_most_accurate_search_and_find_a_rare_line_among_many():
    fake = FakeSentry(project=True)
    for n in range(150):
        fake.plant_line(f"line {n}", {"component": "front"}, ago=3000 - n)
    fake.plant_line("the rare one", {"component": "slice", "code_or_event": "slice_job"},
                    ago=100)
    status, text = command(["sentry-logs", "--minutes", "60", "--query", "component:slice"],
                           fake)
    assert status == 0 and text.splitlines() == [
        "Wed 12-16 11:58 PT  info  slice  slice_job  the rare one"]
    status, text = command(["sentry-logs", "--minutes", "1"], fake)
    assert text == "sentry-logs: no log line in the last 1 minutes\n"


def test_repeating_sums_the_repeats_by_fault_and_finds_its_issue():
    fake = FakeSentry(project=True)
    fake.plant_issue("Log not written", {"component": "front",
                                         "code_or_event": "log_bucket_unwritable",
                                         "subject": "log_file"}, first_ago=9000, last_ago=60)
    for ago, count in ((3000, 5), (1500, 7)):
        fake.plant_line("repeat", {"component": "front",
                                   "fingerprint": "front|log_bucket_unwritable|log_file",
                                   "count": count, "first_sent": "2026-12-16T17:00:00Z"},
                        ago=ago, kind="repeat")
    fake.plant_line("repeat", {"component": "slice", "fingerprint": "slice|KeyError|web.py|x|y",
                               "count": 1, "first_sent": None}, ago=900, kind="repeat")
    # A held error sent as a line carries a fingerprint of its own: it is no repeat.
    fake.plant_line("held", {"component": "slice", "fingerprint": "slice|x", "held": True},
                    ago=800, kind="error")
    status, text = command(["sentry-repeating", "--hours", "24"], fake)
    lines = text.splitlines()
    assert status == 0
    assert lines[0] == ("front: front|log_bucket_unwritable|log_file  issue PENGUINSLICER-1  "
                        "first sent Wed 12-16 09:00 PT, 12 repeats in the span, last seen "
                        "Wed 12-16 11:35 PT")
    assert lines[1].startswith("slice: slice|KeyError|web.py|x|y  issue -  first sent not known")
    fake.logs.clear()
    assert command(["sentry-repeating", "--hours", "1"], fake)[1] == \
        "sentry-repeating: no fault repeated in the last 1 hours\n"


def test_runs_count_each_work_its_open_runs_the_near_limit_slice_jobs_and_failures_by_code():
    fake = FakeSentry(project=True)
    for run, outcome, seconds in (("a", "ok", 12.0), ("b", "failed", 40.0), ("c", "lost", 3.0)):
        fake.plant_line("finish", {"work": "slice_job", "event": "finish", "run": run,
                                   "outcome": outcome, "duration_s": seconds,
                                   "time_share": 0.9 if run == "b" else 0.1,
                                   "memory_share": 0.2, "group": "g1" if run == "b" else None,
                                   "error_code": "slice.orca_failed" if run == "b" else None,
                                   "orca_reason": "Nothing to print\nmore" if run == "b"
                                   else None}, ago=600, kind="run")
    for run in ("a", "b", "c", "d"):
        fake.plant_line("start", {"work": "slice_job", "event": "start", "run": run}, ago=700,
                        kind="run")
    fake.plant_line("finish", {"work": "deploy", "event": "finish", "run": "r1",
                               "outcome": "ok", "duration_s": 300.0}, ago=500, kind="run")
    status, text = command(["runs", "--hours", "24"], fake)
    lines = text.splitlines()
    assert status == 0
    assert re.sub(r" +", " ", lines[1]) == "slice_job 3 1 1 0 1 1 40 s Wed 12-16 11:50 PT"
    assert re.sub(r" +", " ", lines[2]) == "delivery_job 0 0 0 0 0 0 - none"
    assert re.sub(r" +", " ", lines[4]).startswith("deploy 1 1 0 0 0 0 300 s")
    assert "slice jobs past 80% of their time or memory: 1" in lines
    assert any("job b  group g1  time 0.90  memory 0.20" in line for line in lines)
    assert "  slice.orca_failed: 1  first reason: Nothing to print" in lines


def test_requests_by_type_from_the_summaries_then_the_slowest():
    fake = FakeSentry(project=True)
    buckets = {"b_0_1": 5, "b_0_25": 3, "b_0_5": 1, "b_1": 0, "b_2": 0, "b_5": 0, "b_10": 0,
               "b_30": 0, "b_inf": 1}
    for ago in (900, 600):
        fake.plant_line("summary", {"type": "page", "count": 10, "p50_s": 0.1, "max_s": 42.0,
                                    "status_5xx": 1, "status_4xx": 2, **buckets}, ago=ago,
                        kind="summary")
    for seconds in (3.0, 9.5):
        fake.plant_line("slow", {"direction": "in", "type": "page", "route": "/api/slices",
                                 "method": "POST", "status": 200, "duration_s": seconds},
                        ago=300, kind="slow")
    status, text = command(["requests", "--hours", "1"], fake)
    lines = text.splitlines()
    assert status == 0
    # 20 requests: 10 under 0.1 s, 6 to 0.25 s, 2 to 0.5 s, 2 past 30 s.
    assert re.sub(r" +", " ", lines[1]) == "page 20 0.10s 0.50s 42.00s 10.0% 20.0%"
    assert lines[3].strip().startswith("Wed 12-16 11:55 PT  9.50 s  page  POST /api/slices  200")


def test_requests_with_nothing_say_so():
    fake = FakeSentry(project=True)
    status, text = command(["requests", "--hours", "1"], fake)
    assert "(no summary line in the last 1 hours)" in text
    assert "the slowest requests (at most 20): none" in text


def test_percentile_inside_the_bucket_and_bounded_by_the_largest():
    assert sentry_read.percentile([0] * 9, 0.5, 0.0) == 0.0
    assert sentry_read.percentile([10, 0, 0, 0, 0, 0, 0, 0, 0], 0.5, 0.08) == 0.05
    # The rank 1.8 of 2 in the open bucket from 30 s to the largest, 70 s.
    assert sentry_read.percentile([0, 0, 0, 0, 0, 0, 0, 0, 2], 0.9, 70.0) == pytest.approx(66.0)
    assert sentry_read.share(1, 0) == "-"


def test_failures_group_by_component_and_code_with_users():
    fake = FakeSentry(project=True)
    for user, ago in (("u1", 900), ("u2", 600), ("u1", 300)):
        fake.plant_line("user failure", {"component": "slice", "code": "slice.part_too_large",
                                         "user_key": user}, ago=ago, level="warn",
                        kind="user_failure")
    fake.plant_line("routine", {"component": "slice", "code": "slice.not_ready"}, ago=300,
                    kind="routine")
    fake.plant_line("page failure", {"component": "page", "code": "wizard.part_not_drawable"},
                    ago=200, level="warn", kind="user_failure")
    # An error held past the day's share, sent as a warning line with its code: no failure a
    # user could act on.
    fake.plant_line("held", {"component": "slice", "code": "slice.orca_crashed", "held": True},
                    ago=250, level="warn", kind="error")
    status, text = command(["failures", "--hours", "1"], fake)
    assert status == 0 and text.splitlines() == [
        "slice  slice.part_too_large: 3, 2 users, first Wed 12-16 11:45 PT, last Wed 12-16 "
        "11:55 PT",
        "page  wizard.part_not_drawable: 1, 0 users, first Wed 12-16 11:56 PT, last Wed 12-16 "
        "11:56 PT"]
    fake.logs.clear()
    assert "no failure a user could act on" in command(["failures", "--hours", "1"], fake)[1]


def test_resolve_marks_penguinslicers_issue_and_refuses_another_projects():
    fake = FakeSentry(project=True)
    ours = fake.plant_issue("Ours", {}, first_ago=60, last_ago=60)
    theirs = fake.plant_issue("Theirs", {}, first_ago=60, last_ago=60, slug="mirror-server")
    status, text = command(["sentry-resolve", "--issue", theirs], fake)
    assert status == 2 and "not one of penguinslicer's" in text
    assert fake.issues[theirs]["status"] == "unresolved"
    status, text = command(["sentry-resolve", "--issue", ours], fake)
    assert status == 0 and fake.issues[ours]["status"] == "resolved"
    assert command(["sentry-resolve", "--issue", "../x"], fake)[0] == 2
    fake.refuse[("PUT", "organizations/")] = 403
    assert command(["sentry-resolve", "--issue", ours], fake)[0] == 1


#: The shared table of what each sender's test send plants.
PLANTED_TABLE = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                            "sentry-test-planted.json").read_text())
#: Every planted value, `(name as printed, value)`: the DSN's key and each value of the table.
EVERY_PLANTED = [("the DSN's key", DSN_KEY)] + [
    (f"{sender} {name.replace('_', ' ')}", value)
    for sender, values in PLANTED_TABLE["senders"].items() for name, value in values.items()]
#: Every item `sentry-test` reads back that a service sent.
SERVICE_ITEMS = ("front error", "front line", "slice error", "slice line", "request_summary")


def services_sent(fake, *, detail=None, planted=None):
    """What each service's `sentry-test` would have sent, and the front server's first
    summary line of its release, each line accepted now. `detail` is every item's own detail
    (the services' test sends write prose there); `planted` maps an item to a text added to
    its detail."""
    planted = planted or {}

    def text(item):
        return " ".join(t for t in (detail, planted.get(item)) if t) or None

    for component in ("front", "slice"):
        extra = {"detail": text(f"{component} error")} if text(f"{component} error") else {}
        fake.plant_error(f"Test error from the {component} {MARK}", {"component": component},
                         release=FRONT_RELEASE, extra=extra)
        attributes = {"component": component, "release": FRONT_RELEASE}
        if text(f"{component} line"):
            attributes["detail"] = text(f"{component} line")
        fake.plant_line(f"Test line from the {component} {MARK}", attributes, ago=0)
    summary = {"type": "page", "p50_s": 0.1, "release": FRONT_RELEASE}
    if planted.get("request_summary"):
        summary["type"] = f"page {planted['request_summary']}"
    fake.plant_line("summary", summary, ago=0, kind="summary")


def test_sentry_test_sends_the_deploys_own_and_reads_back_every_senders_on_the_clock():
    fake = FakeSentry(project=True)
    services_sent(fake)
    start = fake.now
    status, text = command(["sentry-test", "--mark", MARK], fake)
    assert status == 0, text
    assert "deploy test error and line: sent" in text
    for name in ("front error", "front line", "slice error", "slice line", "deploy error",
                 "deploy line", "request_summary"):
        assert f"{name}: read back" in text
    # A line is readable about 61 s after it was accepted: read back at the fifth ask.
    assert 60 <= fake.now - start <= 75
    [event] = [data for kind, data, _ in fake.received if kind == "event"]
    assert event["fingerprint"] == ["deploy", "test"] and event["release"] == HEAD


def test_sentry_test_names_what_was_not_read_back_after_300_s():
    fake = FakeSentry(project=True)
    fake.plant_error(f"Test error from the front {MARK}", {"component": "front"},
                     release=FRONT_RELEASE)
    start = fake.now
    status, text = command(["sentry-test", "--mark", MARK], fake)
    assert status == 1
    assert ("sentry-test: not read back within 300 s: front line, slice error, slice line, "
            "request_summary") in text
    assert 300 <= fake.now - start < 320


def test_the_readers_planted_values_are_the_shared_tables():
    assert sentry_read.PLANTED == PLANTED_TABLE["senders"]
    assert set(PLANTED_TABLE["senders"]) == set(sentry_read.SENDERS)


@pytest.mark.parametrize("item", SERVICE_ITEMS)
@pytest.mark.parametrize("name,value", EVERY_PLANTED, ids=[n for n, _ in EVERY_PLANTED])
def test_sentry_test_fails_when_any_planted_value_arrives_in_any_item(name, value, item):
    fake = FakeSentry(project=True)
    services_sent(fake, planted={item: f"at {value}."})
    status, text = command(["sentry-test", "--mark", MARK], fake)
    assert status == 1, text
    assert f"sentry-test: planted values arrived: {name}\n" in text


def test_the_services_own_words_about_what_they_plant_are_no_planted_value():
    """SEEN Wed 2026-12-16: the front server's and the slice service's test sends write the
    word "planted" into their detail, and the replacement marks where the gate replaced the
    values; neither is a planted value arriving."""
    fake = FakeSentry(project=True)
    services_sent(fake, detail="a test send; planted, none of which may arrive: [removed], "
                               "PLANTED [address] [removed] Planted")
    status, text = command(["sentry-test", "--mark", MARK], fake)
    assert status == 0, text
    assert "planted values arrived" not in text


def test_a_planted_value_is_matched_with_its_letter_case():
    fake = FakeSentry(project=True)
    services_sent(fake, detail="testaccess61 0938testserialqzxw")
    assert command(["sentry-test", "--mark", MARK], fake)[0] == 0


def test_sentry_test_fails_when_its_own_send_is_refused_and_takes_only_a_mark():
    fake = FakeSentry(project=True)
    services_sent(fake)
    fake.ingest_status = 429
    status, text = command(["sentry-test", "--mark", MARK], fake)
    assert status == 1 and "deploy test error and line: not accepted" in text
    assert command(["sentry-test", "--mark", "not-a-mark"], fake)[0] == 2


def test_a_project_that_does_not_exist_fails_the_readers_plainly():
    fake = FakeSentry()
    status, text = command(["runs", "--hours", "1"], fake)
    assert status == 1 and "the project penguinslicer does not exist" in text


def test_pacific_times_carry_the_weekday_and_date():
    assert sentry.pacific("2026-12-16T20:00:00Z") == "Wed 12-16 12:00 PT"
    assert sentry.pacific(0) == "Wed 12-31 16:00 PT"
