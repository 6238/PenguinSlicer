"""Each row of the front server's table routes as it says (docs/specs/2026-12-15-sentry-design-
details.md, "The front server's rows"; the plan's events of B2 and R, "Events B2 writes and B1
routes"), one line written by hand for each, through a real log and the fake sender."""

import pytest

from sentry_helpers import routed

SIGNED = {"user_key": "u-1"}


def _kinds(sent, lines):
    """What reached the fake sender: ("error", fingerprint) and ("line", kind) in order."""
    out = [("error", tuple(event["fingerprint"])) for event in sent]
    out += [("line", line["attributes"]["kind"]) for line in lines]
    return out


ROWS = [
    # component, event, fields, what reaches Sentry
    ("front", "error", {"code": "front.state_bucket_unreachable", "status": 503, **SIGNED},
     [("error", ("front", "front.state_bucket_unreachable", "other"))]),
    ("front", "error", {"code": "front.unexpected", "status": 500},
     [("error", ("front", "front.unexpected", "other"))]),
    ("front", "error", {"code": "front.sign_in_unavailable", "status": 503},
     [("error", ("front", "front.sign_in_unavailable", "other"))]),
    ("front", "error", {"code": "front.group_not_allowed", "status": 403, **SIGNED},
     [("line", "user_failure")]),
    ("front", "error", {"code": "front.no_such_request", "status": 404}, []),
    ("front", "error", {"code": "front.sign_in_refused", "status": 401}, []),
    ("front", "error", {"code": "delivery.request_too_large", "error_kind": "service",
                        **SIGNED},
     [("error", ("front", "delivery.request_too_large", "other"))]),
    ("front", "error", {"code": "delivery.printer_busy", "error_kind": "user", **SIGNED},
     [("line", "user_failure")]),
    # The front server's own `error` line of a report the relay answered carries no
    # `error_kind`: the relay's table gives it.
    ("front", "error", {"code": "delivery.request_too_large", "status": 413, **SIGNED},
     [("error", ("front", "delivery.request_too_large", "other"))]),
    ("front", "error", {"code": "delivery.printer_busy", "status": 409, **SIGNED},
     [("line", "user_failure")]),
    ("front", "error", {"code": "slice.busy", **SIGNED}, []),
    # A pick still being read is asked again every second: ordinary work, not a failure.
    ("front", "error", {"code": "onshape.still_reading", "status": 503, **SIGNED}, []),
    ("front", "refused", {"reason": "slice_unknown", **SIGNED}, [("line", "user_failure")]),
    ("front", "refused", {"reason": "slice_unknown"}, []),
    ("front", "panel_lines_dropped", {"dropped": 3, **SIGNED}, [("line", "user_failure")]),
    ("front", "loop_guard_tripped", {"where": "onshape", "scope": "u-1"},
     [("error", ("front", "loop_guard_tripped", "onshape"))]),
    ("front", "start", {"version": "v"}, [("line", "container")]),
    ("front", "stop", {}, [("line", "container")]),
    ("front", "front_server_stood_down", {}, [("line", "container")]),
    ("front", "stop_requests_cut", {"bound_s": 1}, [("line", "container")]),
    ("front", "slice_log_process_changed", {}, [("line", "container")]),
    ("front", "slice_submitted", {"slice": "j1"}, []),
    # Claude's (claude_*.py): only a program not known, a tool call that failed inside the
    # service and a record not brought up to date are errors (test_claude_no_secrets.py).
    ("front", "claude_connection", {"what": "ended_reused", "connection": "cc_1"}, []),
    ("front", "claude_signin_refused", {"why": "redirect_uri", "client_id": "x"}, []),
    ("front", "claude_signin_refused", {"why": "client", "client_id": "x"},
     [("error", ("front", "claude_signin_refused", "client"))]),
    ("front", "claude_tool_call", {"tool": "add_parts", "outcome": "ok"}, []),
    ("front", "claude_tool_call", {"tool": "add_parts", "code": "claude.unexpected"},
     [("error", ("front", "claude.unexpected", "add_parts"))]),
    ("front", "claude_file", {"what": "refused"}, []),
    ("front", "claude_design_read", {"kind": "3mf"}, []),
    ("front", "claude_engine", {"what": "stopped"}, []),
    ("front", "claude_reach_not_noted", {**SIGNED},
     [("error", ("front", "claude_reach_not_noted",
                 "claude_reach_not_noted"))]),
    ("front", "slice_unknown", {"slice": "j1"}, []),
    ("front", "sliced_file_lost", {"slice": "j1"},
     [("error", ("front", "sliced_file_lost"))]),
    ("front", "slice_log_unavailable", {"why": "no answer"},
     [("error", ("front", "slice_log_unavailable", "slice_log_unavailable"))]),
    ("front", "following_failed", {"slice": "j1"},
     [("error", ("front", "following_failed", "following_failed"))]),
    ("front", "loop_failed", {"loop": "load"}, [("error", ("front", "loop_failed", "load"))]),
    ("front", "configuration_invalid", {}, [("error", ("front", "configuration_invalid",
                                                       "configuration_invalid"))]),
    ("front", "cookie_key_made", {}, [("line", "container")]),
    ("front", "onshape_call", {"rate_limit_remaining": 900}, []),
    ("front", "part_uploaded", {"name": "x"}, []),
    ("front", "load", {"rss_kb": 1}, []),
    # The events B2 writes.
    ("front", "front_server_restarted", {"stale_boot": "b", "refreshed_at":
                                         "2026-11-27T20:00:00.000Z",
                                         "seen_at": "2026-11-27T22:14:05.000Z"},
     [("error", ("front", "restarted_without_stop"))]),
    ("front", "slice_job_lost", {"job": "j1", "waited_s": 3, "duration_s": 9,
                                 "marked": True},
     [("error", ("front", "slice_job_lost")), ("line", "run")]),
    ("front", "slice_accepted", {"job": "j1", "profile_name": "PLA Standard",
                                 "profiles_matching": 1, "override_count": 1,
                                 "plate_id": "p", "submission_id": "s", **SIGNED},
     [("line", "slice_accepted")]),
    ("front", "sign_in_failing", {"codes": ["front.sign_in_failed"] * 3},
     [("error", ("front", "sign_in_failing"))]),
    ("front", "background_work_late", {"work": "sweep", "since": "2026-11-27T21:00:00.000Z",
                                       "limit_s": 1500},
     [("error", ("front", "background_work_late", "sweep"))]),
    ("front", "background_work_failing", {"work": "relay", "since": 1, "limit_s": 60},
     [("error", ("front", "background_work_failing", "relay"))]),
    ("front", "background_work_recovered", {"work": "relay"}, [("line", "container")]),
    ("front", "early_warning", {"warning": "memory-high", "share": 0.8, "limit": 1},
     [("line", "early_warning")]),
    ("front", "slow_request", {"direction": "in", "type": "page", "duration_s": 3},
     [("line", "slow")]),
    ("front", "request_summary", {"type": "page", "count": 3}, [("line", "summary")]),
    ("front", "sweep_started", {"run": "0123456789ab"}, [("line", "run")]),
    ("front", "sweep_progress", {"run": "0123456789ab"}, [("line", "run")]),
    ("front", "sweep", {"run": "0123456789ab", "checked": 3, "duration_s": 1},
     [("line", "run")]),
    ("front", "sweep_failed", {"run": "0123456789ab"},
     [("error", ("front", "sweep_failed", "sweep_failed")), ("line", "run")]),
    # The relay's.
    ("relay", "tick_failed", {"error": "x"}, [("error", ("relay", "tick_failed",
                                                        "tick_failed"))]),
    ("relay", "record_write_failed", {"group": "g"},
     [("error", ("relay", "record_write_failed", "record_write_failed"))]),
    ("relay", "printer_report_unread", {"connector": "c1", "model": "H2S",
                                        "path": "print.x"},
     [("error", ("relay", "printer_report_unread", "H2S", "print.x"))]),
    # A delivery job starts at its send (202, not a repeat); `delivery` is a page asking its
    # progress, which may come every second while it prints.
    ("relay", "send", {"status": 202, "delivery": "d1", "connector": "c1",
                       "size_bytes": 1000}, [("line", "run")]),
    ("relay", "send", {"status": 202, "delivery": "d1", "repeat": True}, []),
    ("relay", "send", {"status": 409, "code": "delivery.printer_busy", **SIGNED}, []),
    ("relay", "delivery", {"delivery": "d1", "connector": "c1"}, []),
    ("relay", "delivery_progress", {"delivery": "d1", "share": 0.5}, [("line", "run")]),
    ("relay", "delivery_ended", {"delivery": "d1", "ended": "done", "to_printer_s": 40,
                                 "printed_s": 3600, "size_bytes": 1000},
     [("line", "run")]),
    ("relay", "delivery_quiet", {"delivery": "d1"}, [("line", "printer_event")]),
    ("relay", "connector_offline", {"connector": "c1"}, [("line", "printer_event")]),
    ("relay", "printer_messages_near_ceiling", {"connector": "c1", "bytes_today": 9,
                                                "limit": 10, "share": 0.9},
     [("line", "early_warning")]),
    ("relay", "send", {"delivery": "d1"}, []),
    ("relay", "pair", {"code": "ABCD1234"}, []),
    # The page's.
    ("wizard", "failure_report", {"what": "page_failed", "step": "layout", **SIGNED},
     [("error", ("page", "page_failed", "layout"))]),
    ("wizard", "failure_report", {"what": "layout_failed", "step": "layout", **SIGNED},
     [("error", ("page", "layout_failed", "layout"))]),
    ("wizard", "failure_report", {"what": "storage_refused", "step": "parts", **SIGNED},
     [("line", "user_failure")]),
    ("wizard", "failure_report", {"what": "loop_guard_tripped", "step": "send", **SIGNED},
     [("error", ("page", "loop_guard_tripped", "send"))]),
    ("wizard", "failure_report", {"what": "printer_case_shown", "step": "send", **SIGNED},
     []),
    ("wizard", "drawing_report", {"view": "layout", **SIGNED}, []),
    # The printer connector's telemetry.
    ("connector", "error", {"verified": True, "connector": "c1", "kind": "Panic",
                            "message": "m", "level": "error"},
     [("error", ("connector", "error", "other", "unknown:unknown"))]),
    ("connector", "error", {"verified": False, "connector": "c1", "kind": "Panic",
                            "level": "error"}, []),
    ("connector", "printer_connect_failed", {"verified": True, "connector": "c1",
                                             "level": "warning"},
     [("line", "early_warning")]),
    ("connector", "connector_started", {"verified": True, "connector": "c1",
                                        "level": "info"}, []),
    ("onshape", "panel_opened", {}, []),
]


@pytest.mark.parametrize("component,event,fields,expected", ROWS,
                         ids=[f"{r[0]}-{r[1]}-{i}" for i, r in enumerate(ROWS)])
def test_each_row_routes_as_the_table_says(tmp_path, clock, sentry_sent, sentry_lines,
                                           component, event, fields, expected):
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as(component, event, **fields)
    assert sorted(_kinds(sentry_sent, sentry_lines)) == sorted(expected)


def test_a_code_without_an_identity_is_counted_by_code_for_the_sweep(tmp_path, clock,
                                                                     sentry_sent):
    sender, log, _said = routed(tmp_path, clock)
    for _ in range(3):
        log.write("error", code="front.no_such_request", status=404)
    log.write("error", code="front.not_signed_in", status=401)
    assert sentry_sent == []
    assert sender.counts()["unsigned_errors"] == {"front.no_such_request": 3,
                                                  "front.not_signed_in": 1}
    assert sender.counts() == {}                    # since the last, each time; zeros left out


def test_the_reduced_form_is_an_error_only_when_hosted(tmp_path, clock, sentry_sent):
    sender, log, _said = routed(tmp_path, clock)
    log.write("reduced_form", what="sign_in", detail="no sign-in")
    assert sentry_sent == []
    sender.hosted = True
    log.write("reduced_form", what="sign_in", detail="no sign-in")
    [event] = sentry_sent
    assert event["fingerprint"] == ["front", "reduced_form", "sign_in"]
    assert event["message"] == "Front server in its reduced form: sign_in (front server)"


def test_the_delivery_jobs_finish_line_carries_the_relays_three_figures(tmp_path, clock,
                                                                         sentry_lines):
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as("relay", "delivery_ended", delivery="d1", ended="failed", code="H2S-1",
                 to_printer_s=41.5, printed_s=12.0, size_bytes=2048)
    [line] = sentry_lines
    attributes = line["attributes"]
    assert (attributes["event"], attributes["work"], attributes["run"],
            attributes["outcome"]) == ("finish", "delivery_job", "d1", "failed")
    assert (attributes["to_printer_s"], attributes["printed_s"], attributes["size_bytes"],
            attributes["error_code"]) == (41.5, 12.0, 2048, "H2S-1")


def test_the_lost_slice_jobs_finish_line_names_the_job(tmp_path, clock, sentry_sent,
                                                        sentry_lines):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("slice_job_lost", job="j7", waited_s=2, duration_s=30, marked=True)
    [line] = sentry_lines
    assert {k: line["attributes"][k] for k in ("event", "work", "run", "job", "outcome")} == {
        "event": "finish", "work": "slice_job", "run": "j7", "job": "j7", "outcome": "lost"}
    assert sentry_sent[0]["message"] == ("Slice job lost with its slice service process "
                                         "(front server)")


def test_the_accepted_line_carries_the_job_and_the_profiles_name(tmp_path, clock,
                                                                 sentry_lines):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("slice_accepted", job="j2", profile_name="PETG Structural", profiles_matching=1,
              override_count=4, plate_id="p", submission_id="s", user_key="u-1",
              user_name="A User", group="g-1")
    attributes = sentry_lines[0]["attributes"]
    assert (attributes["job"], attributes["profile_name"], attributes["user_name"],
            attributes["group"]) == ("j2", "PETG Structural", "A User", "g-1")


def test_onshapes_calls_left_below_the_alert_give_one_error_a_pacific_year(tmp_path, clock,
                                                                           sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    for left in (300, 249, 200, 100):
        log.write("onshape_call", endpoint="/x", status=200, rate_limit_remaining=left)
    [event] = sentry_sent
    assert event["message"] == "Onshape's allowance nearly spent: 249 calls left (front server)"
    clock.advance(400 * 86400)                       # the next Pacific year
    log.write("onshape_call", endpoint="/x", status=200, rate_limit_remaining=10)
    assert len(sentry_sent) == 2


def test_an_early_warning_is_sent_once_while_it_stands(tmp_path, clock, sentry_lines):
    _sender, log, _said = routed(tmp_path, clock)
    for _ in range(5):
        log.write("early_warning", warning="memory-high", share=0.8, limit=1)
        clock.advance(600)
    assert len(sentry_lines) == 1
    clock.advance(8 * 86400)                          # quiet past seven days, then back
    log.write("early_warning", warning="memory-high", share=0.8, limit=1)
    assert len(sentry_lines) == 2
