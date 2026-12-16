"""The order of limits, on a moved clock (details, "A fault sent once"): the repeating rule and
the three ways a fault is new again, the day's share and its `held` error, the slice job's own
limit, `once` faults, and a second process on the same work folder reading the first's record."""
import json

from penguin_slice import sentry
from sentry_helpers import finished, made_sender, refused

MINUTE, DAY = 60, 86_400
FAULT = ["slice", "slice.no_output"]


def every_minute(sender, minutes, fingerprint=FAULT):
    decisions = []
    for _ in range(minutes):
        decisions.append(sender.decide(fingerprint))
        sender.clock.advance(MINUTE)
    return decisions


def errors_in(decisions):
    return decisions.count("error")


def test_a_fault_every_minute_for_seven_days_is_one_error_and_repeat_lines(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    decisions = every_minute(sender, 7 * 24 * 60)
    assert errors_in(decisions) == 1 and decisions[0] == "error"
    repeats = [d for d in decisions[1:] if d is not None]
    assert len(repeats) == len(decisions) - 1 and {d["kind"] for d in repeats} == {"repeat"}
    assert repeats[0]["fields"]["count"] == 1 and repeats[0]["fields"]["fingerprint"] == "slice|slice.no_output"
    assert sender.errors_today() <= 1                      # repeats count against no share


def test_repeat_lines_are_at_most_one_a_minute_with_the_count_since(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    assert sender.decide(FAULT) == "error"
    decisions = []
    for _ in range(12):
        sender.clock.advance(10)
        decisions.append(sender.decide(FAULT))
    lines = [d for d in decisions if d is not None]
    assert [d["fields"]["count"] for d in lines] == [1, 6]          # at 10 s, then at 70 s with the six since


def test_repeating_for_eight_days_is_two_errors(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    assert errors_in(every_minute(sender, 8 * 24 * 60)) == 2


def test_quiet_for_eight_days_then_back_is_two_errors(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    assert sender.decide(FAULT) == "error"
    sender.clock.advance(8 * DAY)
    assert sender.decide(FAULT) == "error"


def test_the_same_fault_after_a_new_release_starts_is_one_more_error(tmp_path):
    first, _log, _buffer = made_sender(tmp_path)
    assert first.decide(FAULT) == "error"
    first.write_record(force=True)
    first.clock.advance(MINUTE)
    again, _log2, _buffer2 = made_sender(tmp_path, clock=first.clock)          # the same release
    assert again.decide(FAULT)["kind"] == "repeat"
    again.write_record(force=True)
    first.clock.advance(MINUTE)
    new, _log3, _buffer3 = made_sender(tmp_path, clock=first.clock, release="b" * 40)
    assert new.decide(FAULT) == "error"


def test_a_share_and_one_of_new_faults_in_a_day(tmp_path, sentry_sent):
    sender, _log, _buffer = made_sender(tmp_path)
    share = sentry.SENTRY_ERRORS_PER_DAY
    decisions = [sender.decide(["slice", f"fault-{n}"]) for n in range(share + 1)]
    assert decisions[:share] == ["error"] * share
    assert decisions[share]["kind"] == "held"
    (held,) = sentry_sent                                    # SENDER gets the held error; the share goes to the caller
    assert held["message"] == f"Sentry errors held: slice service reached its {share} today (slice service)"
    assert held["fingerprint"] == ["slice", "sentry_errors_held"]
    assert sender.decide(["slice", "fault-more"])["kind"] == "held" and len(sentry_sent) == 1
    sender.clock.advance(DAY)
    assert sender.decide(["slice", f"fault-{share}"]) == "error"


def test_repeats_leave_the_days_count_unchanged(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    sender.decide(FAULT)
    for _ in range(50):
        sender.clock.advance(MINUTE)
        sender.decide(FAULT)
    assert sender.errors_today() == 1


def test_a_once_fault_never_resends_and_the_record_holds_at_most_once_entries(tmp_path):
    sender, _log, _buffer = made_sender(tmp_path)
    assert sender.decide(["slice", "once-0"], once=True) == "error"
    sender.clock.advance(30 * DAY)
    assert sender.decide(["slice", "once-0"], once=True)["kind"] == "repeat"
    for n in range(1, sentry.ONCE_ENTRIES):
        sender.clock.advance(DAY)                            # a new day: the share is not what holds
        sender.decide(["slice", f"once-{n}"], once=True)
    assert sender.decide(["slice", "once-past"], once=True)["kind"] == "held"
    once = [key for key, entry in sender._record["faults"].items() if entry["once"]]
    assert len(once) == sentry.ONCE_ENTRIES


def test_a_slice_jobs_failure_and_a_second_fault_in_it_give_one_error(tmp_path, sentry_sent, sentry_lines):
    _sender, log, _buffer = made_sender(tmp_path)
    log(finished(job="j1", code="slice.orca_crashed"))
    log({"event": "slice_cleanup_error", "job": "j1", "traceback": "Traceback ..."})
    assert [e["fingerprint"] for e in sentry_sent] == [["slice", "slice.orca_crashed"]]
    held = [line for line in sentry_lines if line["kind"] == "error"]
    assert len(held) == 1 and held[0]["attributes"]["held"] is True
    assert held[0]["attributes"]["code_or_event"] == "slice_cleanup_error"
    log({"event": "slice_cleanup_error", "job": "j2", "traceback": "Traceback ..."})
    assert len(sentry_sent) == 2                            # another slice job's fault is new


def test_a_second_process_on_the_same_work_folder_reads_the_first_ones_record(tmp_path, sentry_sent, sentry_lines):
    first, log, _buffer = made_sender(tmp_path)
    log(refused("slice.scratch_unwritable", event="slice_job"))
    first.write_record(force=True)
    stored = json.loads(first.sent_path.read_text())
    assert stored["format"] == 1 and stored["errors_today"] == 1 and list(stored["faults"]) == \
        ["slice|slice.scratch_unwritable|POST /slices"]
    first.clock.advance(MINUTE)
    _second, log2, _buffer2 = made_sender(tmp_path, clock=first.clock)
    log2(refused("slice.scratch_unwritable", event="slice_job"))
    assert len(sentry_sent) == 1 and [line["kind"] for line in sentry_lines] == ["repeat"]
