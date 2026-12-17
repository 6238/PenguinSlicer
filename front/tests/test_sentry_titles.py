"""Titles, tags, fingerprints and the subject (docs/specs/2026-12-15-sentry-design-details.md,
"Titles" and "Tags"): every title under 100 characters in the design's forms, with the
longest name of each field in its place; an unexpected failure titled by its class and its
top frame's function; `subject` from a route's template or a fixed prefix, never free
text."""

from front_helpers import front
from penguin_front import errors, sentry
from sentry_helpers import routed

LONG = "x" * 300
#: The two codes a user can act on that are longer than every code titled: a user's code is
#: sent as a line, untitled (contracts/error-report.md, "Every code and its kind").
UNTITLED = {"front.configuration_file_invalid", "front.configuration_save_unknown"}


def _titles(sent):
    return [event["message"] for event in sent]


def test_every_title_is_under_a_hundred_characters_with_the_longest_names(
        tmp_path, clock, sentry_sent):
    sender, log, _said = routed(tmp_path, clock)
    sender.hosted = True
    # Every code, but the two long codes a user can act on, which are sent as lines, untitled.
    assert all(errors.FRONT_REPORTS[code]["kind"] == errors.USER for code in UNTITLED)
    codes = [code for code in [*errors.FRONT_REPORTS, *errors.ONSHAPE_REPORTS]
             if code not in UNTITLED] + ["delivery.request_too_large"]
    longest_code = max(codes, key=len)
    longest_event = max((event for events in sentry.ROUTES.values() for event in events),
                        key=len)
    log.write("error", code=longest_code, status=503, user_key="u-1", error_kind="service")
    log.write(longest_event if sentry.ROUTES["front"].get(longest_event) is sentry.ERROR
              else "following_failed", slice="j")
    log.write("error", code="front.unexpected", status=500, exception_class=LONG,
              exception_message="m", frames=[{"file": LONG, "line": 1, "function": LONG}])
    log.write("background_work_late", work=LONG, since=0, limit_s=60)
    log.write("background_work_failing", work="slice_log")
    log.write_as("wizard", "failure_report", what="page_failed", step="advanced",
                 user_key="u-1")
    log.write_as("connector", "error", verified=True, connector="c1", kind=LONG,
                 trace=f"penguin_delivery_connector.sync:{LONG}:3", level="error")
    log.write("front_server_restarted", refreshed_at="Fri 11-20 00:00",
              seen_at="Fri 11-27 14:14")          # the longest forms newest.py writes
    log.write("onshape_call", rate_limit_remaining=1)
    log.write("reduced_form", what="buckets")
    log.write("slice_job_lost", job=LONG)
    log.write("sign_in_failing", codes=[])
    assert len(sentry_sent) == 12
    for title in _titles(sentry_sent):
        assert len(title) < sentry.TITLE_CHARS, title
        assert title.endswith(")"), title


def test_the_restart_is_titled_by_the_pacific_times_the_line_shows_and_never_by_other_text(
        tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("front_server_restarted", refreshed_at="Fri 11-27 11:14", seen_at="14:14")
    clock.advance(8 * 86400)                       # a new fault again, not a repeat
    log.write("front_server_restarted", refreshed_at="PLANTED words", seen_at="14:14 or so")
    shown, other = _titles(sentry_sent)
    assert shown == ("Front server restarted without a stop: not seen from Fri 11-27 11:14 "
                     "to 14:14 (front server)")
    assert other.startswith("Front server restarted without a stop: not seen from an "
                            "unknown time to an unknown")
    assert "PLANTED" not in other and "or so" not in other


def test_an_unexpected_failure_is_titled_by_its_class_and_top_frames_function(
        tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write("error", code="front.unexpected", status=500, exception_class="KeyError",
              exception_message="'x'",
              frames=[{"file": "penguin_front/app.py", "line": 3, "function": "outer"},
                      {"file": "penguin_front/slices.py", "line": 9, "function": "submit"}])
    [event] = sentry_sent
    assert event["message"] == "Unexpected failure: KeyError in submit (front server)"
    assert event["fingerprint"] == ["front", "KeyError", "penguin_front/slices.py", "submit"]
    assert event["exception"]["values"][0]["type"] == "KeyError"
    assert [f["function"] for f in event["exception"]["values"][0]["stacktrace"]["frames"]] \
        == ["outer", "submit"]


def test_the_tags_are_the_contracts_and_the_fingerprint_its_three_parts(tmp_path, clock,
                                                                        sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    line = log.write("following_failed", slice="j1")
    [event] = sentry_sent
    assert set(event["tags"]) == set(sentry.TAGS)
    assert event["tags"] == {"component": "front", "code_or_event": "following_failed",
                             "subject": "following_failed", "release": "a" * 40,
                             "incident": line["incident"]}
    assert event["fingerprint"] == ["front", "following_failed", "following_failed"]
    assert event["extra"]["title"] == event["message"]


def test_the_subject_is_a_routes_template_a_fixed_prefix_or_other(tmp_path, clock):
    sender, _log, _said = routed(tmp_path, clock)
    app = front(tmp_path, clock)
    line = {"component": "front", "event": "error"}
    with app.test_request_context("/api/slices/PLANTED-PART-7f3a/file"):
        from flask import request

        request.url_rule = next(rule for rule in app.url_map.iter_rules()
                                if rule.rule == "/api/slices/<slice>/file")
        assert sender.subject_of(line) == "/api/slices/<slice>/file"
    with app.test_request_context("/api/nothing/PLANTED-PART-7f3a", method="POST"):
        assert sender.subject_of(line) == "POST /api"
    with app.test_request_context("/PLANTED-PART-7f3a"):
        assert sender.subject_of(line) == "other"
    assert sender.subject_of({"component": "wizard", "step": "PLANTED"}) == "none"
    assert sender.subject_of({"component": "front", "event": "loop_failed",
                              "loop": "Not A Name"}) == "loop_failed"
