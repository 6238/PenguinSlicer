"""The order of every limit (docs/specs/2026-12-15-sentry-design-details.md, "A fault sent once,
and when it is heard again"), on the test's moved clock: the repeating rule, the source
limits, the day's share and the errors sent while the record is unread."""

from penguin_front import sentry
from sentry_helpers import routed

DAY = 86400


def _fault(sender, name="tick", *, source=None, once=False):
    sender.error({"component": "front", "event": name}, ["front", name, "x"],
                 f"Background work failed: {name} (front server)", source=source, once=once)


def _errors(sent):
    return [event for event in sent if event["level"] == "error"]


def _repeats(lines):
    return [line for line in lines if line["attributes"]["kind"] == "repeat"]


def test_a_fault_every_minute_for_seven_days_is_one_error_and_repeat_lines(
        tmp_path, clock, sentry_sent, sentry_lines):
    sender, _log, _said = routed(tmp_path, clock)
    for _minute in range(7 * 24 * 60):
        _fault(sender)
        clock.advance(60)
    assert len(_errors(sentry_sent)) == 1
    repeats = _repeats(sentry_lines)
    assert len(repeats) == 7 * 24 * 60 - 1
    assert {r["attributes"]["count"] for r in repeats} == {1}
    assert repeats[0]["attributes"]["fingerprint"] == "front|tick|x"
    assert sender._record["errors_today"] <= 1            # repeats never count


def test_repeats_within_a_minute_are_one_line_with_their_count(tmp_path, clock, sentry_sent,
                                                               sentry_lines):
    sender, _log, _said = routed(tmp_path, clock)
    for _ in range(5):
        _fault(sender)
        clock.advance(20)
    # Sent at 0; repeats at 20, 40 (held), 60 (a line of 3), 80 (held).
    assert [r["attributes"]["count"] for r in _repeats(sentry_lines)] == [3]
    assert sender._record["errors_today"] == 1


def test_the_same_fault_after_release_started_moves_is_one_more_error(tmp_path, clock,
                                                                      sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    _fault(sender)
    clock.advance(60)
    sender._record["release_started"] = f"b@{sender._now_ms()}"
    clock.advance(60)
    _fault(sender)
    assert len(_errors(sentry_sent)) == 2


def test_a_fault_repeating_eight_days_is_two_errors(tmp_path, clock, sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    for _hour in range(8 * 24):
        _fault(sender)
        clock.advance(3600)
    assert len(_errors(sentry_sent)) == 2


def test_a_fault_quiet_eight_days_then_back_is_two_errors(tmp_path, clock, sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    _fault(sender)
    clock.advance(8 * DAY)
    _fault(sender)
    assert len(_errors(sentry_sent)) == 2


def test_a_share_plus_one_of_new_faults_is_the_share_the_held_error_and_one_line(
        tmp_path, clock, sentry_sent, sentry_lines):
    sender, _log, _said = routed(tmp_path, clock)
    for n in range(sentry.SENTRY_ERRORS_PER_DAY + 1):
        _fault(sender, f"fault_{n}")
    errors = _errors(sentry_sent)
    assert len(errors) == sentry.SENTRY_ERRORS_PER_DAY + 1
    assert errors[-1]["message"] == ("Sentry errors held: front server reached its 20 today "
                                     "(front server)")
    held = [line for line in sentry_lines if line["attributes"].get("held") is True]
    assert len(held) == 1 and held[0]["attributes"]["event"] == "fault_20"
    clock.advance(DAY)                                     # the next UTC day
    _fault(sender, "fault_20")
    assert _errors(sentry_sent)[-1]["fingerprint"] == ["front", "fault_20", "x"]


def test_a_once_fault_never_resends_and_the_record_holds_at_most_once_entries(
        tmp_path, clock, sentry_sent, sentry_lines):
    sender, _log, _said = routed(tmp_path, clock)
    _fault(sender, "model", once=True)
    clock.advance(30 * DAY)
    _fault(sender, "model", once=True)
    assert len(_errors(sentry_sent)) == 1
    for n in range(sentry.ONCE_ENTRIES + 10):
        sender._record["errors_today"] = 0                # the share is not what is tested
        _fault(sender, f"model_{n}", once=True)
    once = [e for e in sender._record["faults"].values() if e.get("once")]
    assert len(once) == sentry.ONCE_ENTRIES


def test_the_record_holds_at_most_fault_entries_letting_the_held_seen_least_recently_go_first(
        tmp_path, clock, sentry_sent, sentry_lines, monkeypatch):
    monkeypatch.setattr(sentry, "FAULT_ENTRIES", 30)
    sender, _log, _said = routed(tmp_path, clock)
    _fault(sender, "sent_first")                           # sent: kept over every held one
    _fault(sender, "model", once=True)                     # `once`: its own bound, not this one
    sender._record["errors_today"] = sentry.SENTRY_ERRORS_PER_DAY     # every later one held
    for n in range(40):
        clock.advance(60)
        _fault(sender, f"held_{n}")
    faults = sender._record["faults"]
    others = {key for key, entry in faults.items() if not entry.get("once")}
    assert len(others) == 30
    assert "front|sent_first|x" in others and "front|model|x" in faults
    assert {f"front|held_{n}|x" for n in range(11, 40)} <= others        # the 29 seen last
    assert not any(f"front|held_{n}|x" in faults for n in range(11))     # the 11 seen first


def test_with_none_held_the_record_lets_the_entry_seen_least_recently_go(
        tmp_path, clock, sentry_sent, sentry_lines, monkeypatch):
    monkeypatch.setattr(sentry, "FAULT_ENTRIES", 5)
    sender, _log, _said = routed(tmp_path, clock)
    for n in range(7):
        clock.advance(60)
        _fault(sender, f"sent_{n}")
    assert set(sender._record["faults"]) == {f"front|sent_{n}|x" for n in range(2, 7)}
    _fault(sender, "sent_0")                               # let go, so new again: an error
    assert len(_errors(sentry_sent)) == 8


def test_early_warnings_are_held_to_fault_entries(tmp_path, clock, sentry_sent, sentry_lines, monkeypatch):
    monkeypatch.setattr(sentry, "FAULT_ENTRIES", 4)
    sender, _log, _said = routed(tmp_path, clock)
    for n in range(6):
        clock.advance(60)
        sender.warning({"component": "front", "event": "slice_near_limit"}, ["near", n])
    assert set(sender._record["faults"]) == {f"warning|near|{n}" for n in range(2, 6)}


def test_a_merged_record_is_held_to_fault_entries(monkeypatch):
    monkeypatch.setattr(sentry, "FAULT_ENTRIES", 3)
    one = {"faults": {f"a{n}": {"first": n, "last": n, "sent": n, "held": False} for n in range(3)}}
    other = {"faults": {f"b{n}": {"first": n, "last": 10 + n, "sent": None, "held": True}
                        for n in range(3)}}
    assert set(sentry._merged(one, other)["faults"]) == {"a0", "a1", "a2"}


def test_a_sixth_new_fault_of_one_connector_in_a_day_is_a_line_then_an_error_next_day(
        tmp_path, clock, sentry_sent, sentry_lines):
    sender, _log, _said = routed(tmp_path, clock)
    for n in range(sentry.SENTRY_ERRORS_PER_CONNECTOR_DAY + 1):
        _fault(sender, f"connector_fault_{n}", source=("connector", "c1"))
    assert len(_errors(sentry_sent)) == sentry.SENTRY_ERRORS_PER_CONNECTOR_DAY
    assert [line["attributes"]["event"] for line in sentry_lines
            if line["attributes"].get("held")] == ["connector_fault_5"]
    _fault(sender, "another", source=("connector", "c2"))          # another connector's
    assert len(_errors(sentry_sent)) == sentry.SENTRY_ERRORS_PER_CONNECTOR_DAY + 1
    clock.advance(DAY)
    _fault(sender, "connector_fault_5", source=("connector", "c1"))
    assert _errors(sentry_sent)[-1]["fingerprint"] == ["front", "connector_fault_5", "x"]


def test_a_connector_inventing_fifty_models_spends_its_five_and_no_more(tmp_path, clock,
                                                                        sentry_sent):
    sender, _log, _said = routed(tmp_path, clock)
    for n in range(50):
        _fault(sender, f"model_{n}", source=("connector", "c1"), once=True)
    assert len(_errors(sentry_sent)) == sentry.SENTRY_ERRORS_PER_CONNECTOR_DAY


def test_a_sweeps_twenty_first_new_fault_is_a_line_and_its_end_one_error_with_held(
        tmp_path, clock, sentry_sent, sentry_lines):
    sender, log, _said = routed(tmp_path, clock)
    run = "0123456789ab"
    for n in range(sentry.SENTRY_ERRORS_PER_RUN + 1):
        sender._record["errors_today"] = 0                # the day's share is not tested here
        log.write("sweep_item_failed", run=run, state=f"state_{n}",
                  exception_class="ValueError")
    assert len(_errors(sentry_sent)) == sentry.SENTRY_ERRORS_PER_RUN
    assert len([line for line in sentry_lines if line["attributes"].get("held")]) == 1
    log.write("sweep", run=run, checked=21, failed=21, duration_s=1.0)
    last = _errors(sentry_sent)[-1]
    assert last["extra"]["held"] == 1
    assert last["message"] == f"Sentry errors held: 1 in sweep {run} (front server)"


def test_with_the_record_unread_the_sixth_error_is_a_line(tmp_path, clock, sentry_sent,
                                                          sentry_lines):
    sender, _log, _said = routed(tmp_path, clock, read=False)
    for n in range(sentry.SENTRY_ERRORS_UNREAD + 1):
        _fault(sender, f"early_{n}")
    assert len(_errors(sentry_sent)) == sentry.SENTRY_ERRORS_UNREAD
    assert [line["attributes"]["event"] for line in sentry_lines
            if line["attributes"].get("held")] == ["early_5"]
