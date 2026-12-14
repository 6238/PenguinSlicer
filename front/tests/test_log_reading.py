"""The command that reads the log bucket (penguin_front/log_reading.py; README-details.md, "The
log", "Reading"), on the folder form, which stands for the log bucket as it does on one
machine; and the same reading through the R2 form, on the fake of R2."""

import functools
import io
import json
from datetime import datetime, timezone

import pytest

from penguin_front import log_reading
from penguin_front.__main__ import main as command
from penguin_front.buckets import FolderBucket
from penguin_front.log_reading import pacific, when
from r2_fake import FakeR2

#: Sat 2026-12-05 17:03:00 PT, the fake clock's "now" in these tests.
NOW = datetime(2026, 12, 6, 1, 3, 0, tzinfo=timezone.utc).timestamp()


class Clock:
    def __init__(self, now=NOW):
        self._now = now

    def now(self):
        return self._now


def utc(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def write(folder, written, *lines, name_part="0a1b2c3d"):
    """One log file written at `written` (UTC, RFC 3339) holding `lines` (objects or text)."""
    moment = utc(written)
    bucket = FolderBucket(folder, Clock())
    body = "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines)
    bucket.put(moment.strftime(f"%Y/%m/%d/%H%M%S-{name_part}.jsonl"), body.encode() + b"\n")


def line(time, component="front", event="start", **fields):
    return {"time": time, "component": component, "event": event, **fields}


def run(folder, *args, environ=None, clock=None):
    out, err = io.StringIO(), io.StringIO()
    status = log_reading.main(["--folder", str(folder), *args] if folder else list(args),
                              environ=environ or {}, stdout=out, stderr=err,
                              clock=clock or Clock())
    return status, out.getvalue().splitlines(), err.getvalue()


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:59:00Z",
          line("2026-12-06T00:58:10.120Z", user_key="u1", group="g1", version="v"),
          line("2026-12-06T00:58:20.000Z", "slice", "slice_job", job="j1", user_key="u1",
               group="g1", state="done"),
          line("2026-12-06T00:58:30.000Z", "relay", "delivery_ended", delivery="d1",
               group="g1", how="finished", connector="c1"))
    write(folder, "2026-12-06T01:00:00Z",
          line("2026-12-06T00:59:30.000Z", event="error", code="front.slice_unreachable",
               user_key="u2", group="g2"),
          line("2026-12-06T00:59:40.000Z", event="slice_ended", slice="j1", group="g1",
               user_key="u1", state="done"))
    return folder


# Times, in Pacific time with their weekday and date.

def test_every_time_is_shown_in_pacific_time_with_its_weekday_and_date():
    assert pacific(utc("2026-12-06T01:03:00.123Z")) == "Sat 12-05 17:03:00.123 PT"
    assert pacific(utc("2026-07-04T19:00:00Z")) == "Sat 07-04 12:00:00.000 PT"


@pytest.mark.parametrize("text, moment", [
    ("2026-12-05", "2026-12-05T08:00:00Z"), ("7d", "2026-11-29T01:03:00Z"),
    ("12h", "2026-12-05T13:03:00Z"), ("30m", "2026-12-06T00:33:00Z"),
    ("2026-12-05T17:00:00-08:00", "2026-12-06T01:00:00Z")])
def test_a_moment_asked_for_is_a_pacific_date_a_time_with_its_zone_or_a_time_ago(text,
                                                                                moment):
    assert when(text, datetime.fromtimestamp(NOW, timezone.utc)) == utc(moment)


@pytest.mark.parametrize("text", ["yesterday", "2026-13-01", "2026-12-05T17:00:00", "1w"])
def test_a_moment_of_another_form_is_refused_with_status_2(tmp_path, text):
    status, out, err = run(tmp_path, "--since", text)
    assert status == 2 and out == [] and "is not a date" in err


# Lines, filtered.

def test_every_line_of_the_last_day_is_printed_in_pacific_time(folder):
    status, out, _err = run(folder)
    assert status == 0 and len(out) == 5
    assert out[0].startswith("Sat 12-05 16:58:10.120 PT  front  start  ")
    assert json.loads(out[0].split("  ", 3)[3]) == {"user_key": "u1", "group": "g1",
                                                    "version": "v"}


@pytest.mark.parametrize("args, events", [
    (["--component", "slice"], ["slice_job"]),
    (["--group", "g2"], ["error"]),
    (["--user", "u1"], ["start", "slice_job", "slice_ended"]),
    (["--connector", "c1"], ["delivery_ended"]),
    (["--job", "j1"], ["slice_job", "slice_ended"]),
    (["--job", "d1"], ["delivery_ended"]),
    (["--event", "error", "--group", "g2"], ["error"]),
    (["--event", "error", "--group", "g1"], [])])
def test_the_lines_are_picked_out_by_component_group_user_connector_job_and_event(
        folder, args, events):
    status, out, _err = run(folder, *args, "--json")
    assert status == 0 and [json.loads(text)["event"] for text in out] == events
    assert all("time_pacific" in json.loads(text) for text in out)


def test_only_the_lines_of_the_time_asked_are_read(folder):
    write(folder, "2026-12-04T10:00:00Z", line("2026-12-04T09:59:00Z", event="old"))
    write(folder, "2026-12-06T01:02:00Z", line("2026-12-06T01:04:00Z", event="future"),
          name_part="ffffffff")
    status, out, _err = run(folder, "--since", "2026-12-05T16:59:00-08:00",
                            "--until", "2026-12-05T17:00:00-08:00", "--json")
    assert status == 0 and [json.loads(t)["event"] for t in out] == ["error", "slice_ended"]
    status, out, _err = run(folder, "--since", "3d", "--event", "old", "--json")
    assert [json.loads(t)["event"] for t in out] == ["old"]


def test_a_line_that_is_not_the_logs_is_skipped_and_counted_and_a_stray_file_left_alone(
        tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:59:00Z", "not json", json.dumps([1]),
          json.dumps({"event": "no time"}), line("2026-12-06T00:58:00Z", event="kept"))
    FolderBucket(folder, Clock()).put("2026/12/06/notes.txt", b"a person's note")
    status, out, err = run(folder, "--json")
    assert status == 0 and [json.loads(t)["event"] for t in out] == ["kept"]
    assert "3 lines that are not the log's were skipped, in 1 files" in err


def test_a_log_bucket_that_cannot_be_read_is_status_1(tmp_path):
    blocker = tmp_path / "not-a-folder"
    blocker.write_bytes(b"")
    status, out, err = run(blocker)
    assert status == 1 and "the log bucket could not be read" in err


# The reports.

def test_errors_are_grouped_by_component_and_code_with_users_and_first_and_last_time(folder):
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T01:00:10Z", event="error", code="front.slice_unreachable",
               user_key="u2", detail="the slice service did not answer\nTraceback ..."),
          line("2026-12-06T01:00:15Z", event="error", code="front.slice_unreachable",
               user_key="u3", detail="a later sentence"),
          line("2026-12-06T01:00:20Z", "slice", "slice_job", error_code="slice.out_of_memory",
               user_key="u1", error_detail="Orca passed its memory ceiling"),
          line("2026-12-06T01:00:30Z", "wizard", "failure",
               error={"code": "front.unexpected", "detail": "d" * 300, "message": "m" * 300}),
          line("2026-12-06T01:00:40Z", "wizard", "failure_report", what="webgl_lost",
               user_key="u1", detail="the drawing context was lost"),
          line("2026-12-06T01:00:50Z", "slice", "slice_job", error_code="slice.part_missing",
               user_key="u1", error_detail="the part Secret Bracket.stl was not found"),
          name_part="11111111")
    status, out, _err = run(folder, "--report", "errors")
    assert status == 0 and out[0].startswith("errors: Fri 12-04 17:03:00.000 PT to Sat")
    # Only the code and the error's own sentence for a user: a `detail` can name a part or a
    # file, and never reaches the text report.
    assert out[1:4] == [
        "      3  front error front.slice_unreachable  2 users  "
        "Sat 12-05 16:59:30.000 PT to Sat 12-05 17:00:15.000 PT",
        "      1  slice slice_job slice.out_of_memory  1 user  "
        "Sat 12-05 17:00:20.000 PT to Sat 12-05 17:00:20.000 PT",
        "      1  slice slice_job slice.part_missing  1 user  "
        "Sat 12-05 17:00:50.000 PT to Sat 12-05 17:00:50.000 PT"]
    assert out[4].startswith("      1  wizard failure front.unexpected  0 users  ")
    assert out[5] == "           " + "m" * 157 + "..."
    assert out[6].startswith("      1  wizard failure_report webgl_lost  1 user  ")
    assert not any("Secret" in text or "Orca passed" in text or "drawing context" in text
                   for text in out)
    status, out, _err = run(folder, "--report", "errors", "--json")
    [report] = [json.loads(text) for text in out]
    details = {g["code"]: g["detail"] for g in report["groups"]}
    assert details["slice.part_missing"] == "the part Secret Bracket.stl was not found"
    assert details["front.slice_unreachable"] == "the slice service did not answer"


def test_the_pages_lines_for_an_ending_are_no_errors(folder):
    # A badge drawn and an ending seen record what a user was shown, not an error met; a
    # filament source picked records what a user chose.
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T01:00:00Z", "wizard", "failure_report",
               what="last_ending_badge_shown", ending_id="j7c41a9e2", ended="failed"),
          line("2026-12-06T01:00:05Z", "wizard", "failure_report", what="last_ending_seen",
               ending_id="j7c41a9e2", ended="failed"),
          line("2026-12-06T01:00:09Z", "wizard", "failure_report", what="source_chosen",
               preselected=None, picked={"kind": "external"}, slice="5e2b8c19"),
          name_part="11111111")
    status, out, _err = run(folder, "--report", "errors", "--json")
    [report] = [json.loads(text) for text in out]
    assert status == 0
    assert not any(g["code"].startswith("last_ending") or g["code"] == "source_chosen"
                   for g in report["groups"])


def test_the_grouped_errors_as_json(folder):
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T01:00:00Z", "wizard", "failure_report", what="loop_guard_tripped",
               page="p1"),
          name_part="11111111")
    status, out, _err = run(folder, "--report", "errors", "--json")
    [report] = [json.loads(text) for text in out]
    assert status == 0 and report["report"] == "errors"
    assert report["since"] == "Fri 12-04 17:03:00.000 PT" and report["loop_guard_trips"] == 1
    assert report["flooding_pages"] == 0 and report["test_identity_lines_left_out"] == 0
    assert report["groups"] == [{
        "component": "front", "event": "error", "code": "front.slice_unreachable", "count": 1,
        "users": 1, "first": "Sat 12-05 16:59:30.000 PT", "last": "Sat 12-05 16:59:30.000 PT",
        "first_utc": "2026-12-06T00:59:30Z", "last_utc": "2026-12-06T00:59:30Z",
        "sentence": None, "detail": None}]


def slice_line(time, state, job, **fields):
    return line(time, "slice", "slice_job", job=job, state=state, user_key="u1", **fields)


def test_whether_slicing_queued(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T01:01:00Z",
          slice_line("2026-12-06T00:50:00Z", "queued", "j1", ahead=0),
          slice_line("2026-12-06T00:50:01Z", "running", "j1"),
          slice_line("2026-12-06T00:50:05Z", "queued", "j2", ahead=1),
          slice_line("2026-12-06T00:50:06Z", "queued", "j3", ahead=2),
          slice_line("2026-12-06T00:51:00Z", "done", "j1", waited_s=0.1, wall_s=59.0),
          slice_line("2026-12-06T00:52:00Z", "failed", "j2", waited_s=55.0, wall_s=4.5,
                     error_code="slice.empty_layers"),
          slice_line("2026-12-06T00:52:30Z", "cancelled", "j3", waited_s=144.0),
          slice_line("2026-12-06T00:53:00Z", "expired", "j1"),
          slice_line("2026-12-06T00:54:00Z", "queued", "j4"),
          line("2026-12-06T00:54:30Z", "slice", "slice_job", job=None, state="refused",
               error_code="slice.busy"),
          line("2026-12-06T00:55:00Z", "slice", "slice_service_load", running=1, waiting=2),
          line("2026-12-06T00:56:00Z", "slice", "slice_service_load", running=0, waiting=0))
    status, out, _err = run(folder, "--report", "slicing", "--since", "2h")
    assert status == 0 and out[0].startswith("slicing: Sat 12-05 15:03:00.000 PT")
    assert out[1:] == [
        "4 slice jobs accepted, 2 of them behind another (at most 2 ahead); "
        "1 accepted with no count ahead in its line",
        "1 refused because every place was taken",
        "2 ran: done 1, failed 1; cancelled 1",
        "longest wait before starting: 144.0 s, j3, ended Sat 12-05 16:52:30.000 PT",
        "longest slice: 59.0 s, j1, ended Sat 12-05 16:51:00.000 PT",
        "most waiting at once, from the slice service's line each minute: 2"]
    status, out, _err = run(folder, "--report", "slicing", "--since", "2h", "--json")
    [figures] = [json.loads(text) for text in out]
    assert (figures["accepted"], figures["behind_another"], figures["most_ahead"]) == (4, 2, 2)
    assert (figures["ran"], figures["ended"], figures["refused_busy"]) == (
        2, {"done": 1, "failed": 1, "cancelled": 1}, 1)
    assert figures["longest_wait"] == {"seconds": 144.0, "job": "j3",
                                       "ended": "Sat 12-05 16:52:30.000 PT"}
    assert figures["longest_slice"]["seconds"] == 59.0 and figures["most_waiting"] == 2


def test_users_and_groups_active_each_pacific_day(folder):
    write(folder, "2026-12-06T01:01:00Z", line("2026-12-06T01:00:10Z", user_key="u2"),
          name_part="44444444")
    status, out, _err = run(folder, "--report", "active")
    assert out[1:] == ["Sat 2026-12-05  2 users, 2 groups", "    users: u1, u2",
                       "    groups: g1, g2"]


def test_slices_and_prints_for_each_group(folder):
    status, out, _err = run(folder, "--report", "groups")
    assert out[1:] == ["g1  slices: 1 (done 1)  prints: 1 (finished 1)"]


def test_the_busiest_hours_of_the_pacific_day(folder):
    status, out, _err = run(folder, "--report", "hours")
    assert out[1:] == ["16:00-16:59 PT  4"]


def test_the_slices_that_came_near_a_limit(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:59:00Z",
          line("2026-12-06T00:58:00Z", "slice", "slice_job", job="j1", group="g1",
               peak_rss_kb=4_900 * 1024, memory_ceiling_mb=6000),
          line("2026-12-06T00:58:01Z", "slice", "slice_job", job="j2",
               peak_rss_kb=100 * 1024, memory_ceiling_mb=6000, orca_wall_s=200,
               time_limit_s=240),
          line("2026-12-06T00:58:02Z", "slice", "slice_near_limit", job="j3",
               detail="over 80 percent of the time limit"),
          line("2026-12-06T00:58:03Z", "slice", "slice_job", job="j4",
               peak_rss_kb=100, memory_ceiling_mb=6000, orca_wall_s=1, time_limit_s=240))
    status, out, _err = run(folder, "--report", "near-limit")
    assert out[1:] == [
        "Sat 12-05 16:58:00.000 PT  g1  j1  peak 4900 MB of a ceiling of 6000 MB",
        "Sat 12-05 16:58:01.000 PT  -  j2  Orca ran 200 s of a limit of 240 s",
        "Sat 12-05 16:58:02.000 PT  -  j3  over 80 percent of the time limit"]


def test_the_years_calls_to_onshape_counted_from_the_oldest_day_the_log_holds(folder):
    # Files not of the log's own form, a moment that is no moment among them, are not the
    # oldest the log holds.
    FolderBucket(folder, Clock()).put("0000/notes.txt", b"a person's note")
    FolderBucket(folder, Clock()).put("2026/02/30/250000-0a1b2c3d.jsonl", b"")
    write(folder, "2026-11-02T10:00:00Z",
          line("2026-11-02T09:59:00Z", event="onshape_call"),
          line("2026-11-02T09:59:01Z", event="onshape_call"), name_part="22222222")
    write(folder, "2026-12-06T01:01:00Z", line("2026-12-06T01:00:00Z", event="onshape_call"),
          name_part="33333333")
    status, out, _err = run(folder, "--report", "onshape")
    assert out[0].startswith("onshape: Thu 01-01 00:00:00.000 PT")
    assert out[1:] == ["3 calls to Onshape this year in the log (the log holds lines from "
                       "Mon 11-02 02:00:00.000 PT).", "    2026-11  2", "    2026-12  1"]


@pytest.mark.parametrize("report, said", [
    ("errors", "No error in this time."),
    ("active", "No user or group did anything in this time."),
    ("groups", "No slice and no print ended in this time."),
    ("hours", "No line with a user in this time."),
    ("near-limit", "No slice came near a limit in this time."),
    ("slicing", "No slice job in this time."),
    ("sends", "No send in this time."),
    ("onshape", "0 calls to Onshape this year in the log (the log holds no line).")])
def test_each_report_of_an_empty_time_says_so(tmp_path, report, said):
    assert run(tmp_path / "log", "--report", report)[1][1:] == [said]


def test_the_downloads_after_a_redirect_are_counted_apart(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T01:00:00Z", event="onshape_call", step="export", hop=0),
          line("2026-12-06T01:00:01Z", event="onshape_call", step="download", hop=1),
          line("2026-12-06T01:00:02Z", event="onshape_call", step="kind"))
    _status, out, _err = run(folder, "--report", "onshape")
    assert out[1].startswith("2 calls to Onshape this year in the log")
    assert out[2:] == ["1 downloads after an export's redirect, counted apart: if Onshape "
                       "counts them, the year's calls are 3.", "    2026-12  2  and 1 downloads"]


def slot(n):
    return {"kind": "ams", "unit": 0, "slot": n}


def send_line(time, status=202, *, filament_id="GFG99", preselected=None, print_from=None,
              **fields):
    """The relay's line `send` (contracts/relay-caller.md, "The line of a send") with what the
    report reads of it; `sources` and `nozzle` as the line holds them, unread here."""
    needs = {"material": "PETG", "filament_id": filament_id, "nozzle_diameter_mm": 0.4,
             "nozzle_flow": "standard"}
    return line(time, "relay", "send", status=status, group="g1", user_key="u1",
                slice="5e2b8c19", needs=needs, sources=[], nozzle=None,
                preselected=preselected, print_from=print_from,
                changed=preselected != print_from, **fields)


def test_the_report_of_sends_prints_one_line_a_send_and_the_two_counts(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-05T20:01:00Z",
          send_line("2026-12-05T20:00:00Z", preselected=slot(1), print_from=slot(0),
                    delivery="j00000001"), name_part="11111111")  # before --since
    write(folder, "2026-12-06T01:00:00Z",
          send_line("2026-12-06T00:59:00Z", preselected=slot(2), print_from=slot(2),
                    delivery="j00000005"), name_part="22222222")  # after --until
    write(folder, "2026-12-06T00:47:00Z",
          send_line("2026-12-06T00:40:00Z", preselected=slot(1), print_from=slot(0),
                    delivery="j00000002"),
          send_line("2026-12-06T00:41:00Z", preselected=slot(1), print_from=slot(0),
                    delivery="j00000002", repeat=True),
          send_line("2026-12-06T00:42:00Z", 409, filament_id="XYZ01",
                    preselected={"kind": "external"}, print_from={"kind": "external"},
                    code="delivery.job_in_flight"),
          send_line("2026-12-06T00:43:00Z", filament_id=None, delivery="j00000003"),
          line("2026-12-06T00:44:00Z", "relay", "send", status=429,
               code="delivery.rate_limited"),                    # never reached the rules
          line("2026-12-06T00:45:00Z", "relay", "send", status=202, delivery="j00000004",
               slice="5e2b8c19"),                                # written before the choice
          line("2026-12-06T00:46:00Z", "relay", "printer", status=200))
    status, out, _err = run(folder, "--report", "sends", "--since", "2h",
                            "--until", "2026-12-06T00:50:00Z")
    assert status == 0 and out[0] == ("sends: Sat 12-05 15:03:00.000 PT to "
                                      "Sat 12-05 16:50:00.000 PT")
    assert out[1:] == [
        "Places count from 0, as the printer's report does: ams unit 0 slot 1 is the slot "
        "users call slot 2.",
        "Sat 12-05 16:40:00.000 PT  Generic PETG  preselected ams unit 0 slot 1  "
        "sent ams unit 0 slot 0  changed  accepted",
        "Sat 12-05 16:41:00.000 PT  Generic PETG  preselected ams unit 0 slot 1  "
        "sent ams unit 0 slot 0  changed  repeated",
        "Sat 12-05 16:42:00.000 PT  XYZ01  preselected external spool  "
        "sent external spool  as preselected  refused delivery.job_in_flight",
        "Sat 12-05 16:43:00.000 PT  PETG  preselected none  sent none  as preselected  "
        "accepted",
        "Sat 12-05 16:45:00.000 PT  (written before the line held the choice)  accepted",
        "5 sends (3 accepted, 1 refused, 1 repeated), 2 changed"]


def test_a_send_whose_choice_could_not_be_worked_out_reads_not_known(tmp_path):
    """The relay writes the six fields null when working out the choice failed
    (`send_choice_failed`): such a line is neither changed nor as preselected, and the count
    says how many there were."""
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:47:00Z",
          send_line("2026-12-06T00:40:00Z", preselected=slot(1), print_from=slot(0),
                    delivery="j00000002"),
          dict(send_line("2026-12-06T00:41:00Z", delivery="j00000003"), needs=None,
               sources=None, changed=None))
    _status, out, _err = run(folder, "--report", "sends", "--since", "2h",
                             "--until", "2026-12-06T00:50:00Z")
    assert out[2:] == [
        "Sat 12-05 16:40:00.000 PT  Generic PETG  preselected ams unit 0 slot 1  "
        "sent ams unit 0 slot 0  changed  accepted",
        "Sat 12-05 16:41:00.000 PT  -  choice not known  accepted",
        "2 sends (2 accepted, 0 refused, 0 repeated), 1 changed, 1 with the choice not known"]


def test_the_count_of_sends_names_no_unknown_choice_when_there_is_none(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:47:00Z", send_line("2026-12-06T00:40:00Z"))
    _status, out, _err = run(folder, "--report", "sends", "--since", "2h",
                             "--until", "2026-12-06T00:50:00Z")
    assert out[-1] == "1 send (1 accepted, 0 refused, 0 repeated), 0 changed"


CONNECT = "0b8e4c1a-6d2f-4a3b-9c7e-1f2a3b4c5d6e"
WIZARD = "7c1d9e2f-3a4b-4c5d-8e6f-0a1b2c3d4e5f"
USER = "5f1e0c2a9b3d4e6f7a8b9c0d"
VERSION = "20261206T005000Z-abc1234"


def test_the_story_of_each_page_in_onshapes_panel(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T00:50:00Z", event="panel_page", page_id=CONNECT, answer="connect",
               cookie="none", parameters=[{"name": "in"}]),
          line("2026-12-06T00:50:05Z", event="sign_in_trip", page_id=CONNECT, window=True),
          line("2026-12-06T00:50:09Z", event="panel_page", page_id=WIZARD, answer="wizard",
               cookie="read", after=CONNECT, parameters=[]),
          line("2026-12-06T00:50:10Z", event="onshape_call", page_id=WIZARD, step="kind",
               status=200),
          line("2026-12-06T00:50:11Z", event="onshape_call", page_id=WIZARD, step="export",
               status=307, hop=0),
          line("2026-12-06T00:50:12Z", event="onshape_call", page_id=WIZARD, step="download",
               status=200, hop=1),
          line("2026-12-06T00:50:12Z", event="onshape_call", page_id=WIZARD, step="parts",
               status=500),
          line("2026-12-06T00:50:13Z", event="onshape_answer", page_id=WIZARD,
               body="x" * 70_000),
          # The page's own lines, written together when their batch arrived: in seq order.
          line("2026-12-06T00:50:20Z", "onshape", "panel_width", page_id=WIZARD, seq=3,
               user_key=USER, page_version=VERSION),
          line("2026-12-06T00:50:20Z", "onshape", "panel_opened", page_id=WIZARD, seq=1,
               message="m" * 500, user_key=USER, page_version=VERSION),
          line("2026-12-06T00:50:20Z", "onshape", "panel_pick_heard", page_id=WIZARD, seq=2,
               user_key=USER, page_version=VERSION),
          line("2026-12-06T00:50:30Z", event="start"))
    status, out, _err = run(folder, "--report", "panel", "--since", "2h")
    assert status == 0 and out[0].startswith("panel: ")
    connect = out.index(f"page {CONNECT}: 2 lines, 0 calls to Onshape and 0 downloads after a "
                        "redirect; not signed in; the page's code did not run (no panel_opened "
                        "line)")
    assert "front panel_page  parameters=1  answer=connect" in out[connect + 1]
    wizard = next(i for i, text in enumerate(out) if text.startswith(f"page {WIZARD}"))
    assert out[wizard] == (f"page {WIZARD}: 9 lines, 2 calls to Onshape and 1 download "
                           f"after a redirect; user {USER}; page version {VERSION}; loaded "
                           f"after the Connect page {CONNECT}")
    story = out[wizard + 1:]
    assert [text.split("  ")[2].split()[1] for text in story] == [
        "panel_page", "onshape_call", "onshape_call", "onshape_call", "onshape_call",
        "onshape_answer", "panel_opened", "panel_pick_heard", "panel_width"]
    assert all(len(text) <= 400 for text in story)
    assert "x" * 200 not in "\n".join(story) and "m" * 200 not in "\n".join(story)
    # The user and the version are said once, in the heading, not on every line.
    assert not any(USER in text or VERSION in text for text in story)


def test_a_page_that_dropped_its_own_lines_says_so_under_its_heading_and_in_the_errors(tmp_path):
    folder = tmp_path / "log"
    flood = [line(f"2026-12-06T00:{50 + i}:00Z", event="panel_lines_dropped", page_id=WIZARD,
                  user_key=USER, by_page=0, by_user=2, by_address=0, by_all=0, not_allowed=0,
                  unknown=0, page_dropped=33_480) for i in range(3)]
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T00:49:00Z", event="panel_page", page_id=WIZARD, answer="wizard",
               parameters=[]),
          *flood,
          line("2026-12-06T00:50:30Z", event="panel_lines_dropped", page_id=CONNECT,
               signed_in=False, by_page=0, by_user=0, by_address=0, by_all=0, not_allowed=1,
               unknown=0, page_dropped=0))
    _status, out, _err = run(folder, "--report", "panel", "--since", "2h")
    wizard = next(i for i, text in enumerate(out) if text.startswith(f"page {WIZARD}"))
    assert out[wizard + 1] == ("  dropped: 100,440 lines by the page itself, 6 by the front "
                               "server's limits")
    assert out[wizard + 2] == ("  WARNING: this page dropped 100,440 of its own lines: it was "
                               "probably repeating something; read its first lines")
    connect = next(i for i, text in enumerate(out) if text.startswith(f"page {CONNECT}"))
    assert out[connect + 1] == "  dropped: 0 lines by the page itself, 1 by the front server's limits"
    assert "WARNING" not in out[connect + 2]
    _status, out, _err = run(folder, "--report", "errors", "--since", "2h")
    assert out[1:] == ["      1  page that dropped over 1,000 of their own lines"]


def test_a_pick_still_being_read_is_not_counted_as_an_error(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T01:01:00Z",
          line("2026-12-06T00:50:00Z", event="error", code="onshape.still_reading"))
    assert run(folder, "--report", "errors", "--since", "2h")[1][1:] == ["No error in this time."]


def test_a_time_with_no_page_says_so(tmp_path):
    assert run(tmp_path / "log", "--report", "panel")[1][1:] == [
        "No page in Onshape's panel in this time."]


# Where it reads.

def test_without_a_folder_it_needs_the_agents_token_and_names_what_is_missing():
    # Keys given in part are not keys: the token is asked for.
    status, _out, err = run(None, environ={"PENGUIN_LOG_READER_ENDPOINT": "https://a.example"})
    assert status == 2 and "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN is not set" in err
    # The front server's own credential is not the reader's.
    status, _out, err = run(None, environ={"PENGUIN_R2_ACCESS_KEY_ID": "x",
                                           "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "t"})
    assert status == 2 and "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID is not set" in err


TOKEN = "made-up-cloudflare-token"


def cloudflare_and_r2(fake, token_ids):
    """One transport: Cloudflare's check of the token, answering each path of `token_ids`
    with that id (or refusing), and the fake of R2 for every other host."""
    import httpx

    r2 = fake.transport()

    def handle(request):
        if request.url.host == "api.cloudflare.com":
            assert request.headers["Authorization"] == f"Bearer {TOKEN}"
            assert request.headers["User-Agent"] == "penguinslicer-front/1"
            token_id = token_ids.get(request.url.path.split("/client/v4", 1)[1])
            if token_id is None:
                return httpx.Response(401, json={"success": False})
            return httpx.Response(200, json={"success": True, "result": {"id": token_id}})
        return r2.handle_request(request)

    return httpx.MockTransport(handle)


@pytest.mark.parametrize("path", ["/user/tokens/verify", "/accounts/acct/tokens/verify"])
def test_the_log_bucket_is_read_with_keys_derived_from_the_agents_token(path):
    # The owner's decision of Sat 2026-12-05: no credential of its own; the access key id is
    # the token's id, the secret the SHA-256 of its value.
    import hashlib

    from penguin_front.r2 import R2Bucket

    clock = Clock()
    secret = hashlib.sha256(TOKEN.encode()).hexdigest()
    fake = FakeR2(clock, {"tok-id": secret}, buckets=("penguinslicer-log",))
    R2Bucket("https://acct.r2.cloudflarestorage.com", "penguinslicer-log", "tok-id", secret,
             clock, transport=fake.transport()).put(
        "2026/12/06/005900-0a1b2c3d.jsonl",
        json.dumps(line("2026-12-06T00:58:00Z", event="kept")).encode())
    transport = cloudflare_and_r2(fake, {path: "tok-id"})
    environ = {"POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": TOKEN,
               "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"}
    args = log_reading.parser().parse_args([])
    bucket = log_reading.bucket_of(args, environ, clock, transport=transport)
    assert bucket.bucket == "penguinslicer-log"
    assert [e.name for e in bucket.list("2026/")] == ["2026/12/06/005900-0a1b2c3d.jsonl"]


def test_a_check_of_the_token_that_does_not_answer_or_answers_no_json_is_no_id():
    import httpx

    from penguin_front import token_keys

    def handle(request):
        if request.url.path.endswith("/user/tokens/verify"):
            raise httpx.ConnectError("no route", request=request)
        return httpx.Response(200, text="<html>not json")

    with pytest.raises(token_keys.TokenRefused, match="gave no id"):
        token_keys.s3_keys(TOKEN, "acct", transport=httpx.MockTransport(handle))


def test_a_token_cloudflare_gives_no_id_for_is_refused_plainly():
    clock = Clock()
    transport = cloudflare_and_r2(FakeR2(clock, {}), {})
    args = log_reading.parser().parse_args([])
    with pytest.raises(log_reading.Refused, match="gave no id") as refused:
        log_reading.bucket_of(args, {"POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": TOKEN,
                                     "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"},
                              clock, transport=transport)
    assert TOKEN not in str(refused.value)


def test_it_reads_the_log_bucket_at_r2_with_the_readers_credential(monkeypatch):
    clock = Clock()
    fake = FakeR2(clock, {"reader-id": "reader-secret"}, buckets=("penguin-log",))
    from penguin_front.r2 import R2Bucket

    monkeypatch.setattr(log_reading, "R2Bucket",
                        functools.partial(R2Bucket, transport=fake.transport()))
    writer = R2Bucket("https://a.example", "penguin-log", "reader-id", "reader-secret", clock,
                      transport=fake.transport())
    writer.put("2026/12/06/005900-0a1b2c3d.jsonl",
               json.dumps(line("2026-12-06T00:58:00Z", event="kept")).encode())
    environ = {"PENGUIN_LOG_READER_ENDPOINT": "https://a.example",
               "PENGUIN_LOG_READER_ACCESS_KEY_ID": "reader-id",
               "PENGUIN_LOG_READER_SECRET_ACCESS_KEY": "reader-secret",
               "PENGUIN_LOG_READER_BUCKET": "penguin-log"}
    status, out, _err = run(None, "--json", environ=environ, clock=clock)
    assert status == 0 and [json.loads(t)["event"] for t in out] == ["kept"]


def test_the_front_servers_command_runs_it(folder, capsys):
    out = io.StringIO()
    assert command(["log", "--folder", str(folder), "--report", "groups"], environ={},
                   stdout=out, stderr=io.StringIO(), clock=Clock()) == 0
    assert out.getvalue().splitlines()[1] == "g1  slices: 1 (done 1)  prints: 1 (finished 1)"


def test_an_argument_it_does_not_take_is_status_2_and_help_is_0(tmp_path, capsys):
    assert run(tmp_path, "--report", "everything")[0] == 2
    assert run(tmp_path, "--help")[0] == 0
