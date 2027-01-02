"""The front server's sender to Sentry (docs/specs/2026-12-15-sentry-design-details.md,
"Settings and the senders"; contracts/sentry-events.md). The only module of the front server
that imports `sentry_sdk`.

Every line the front server writes for itself, the relay, the page and the printer connector
passes `Log.write_as`, which keeps it for the log bucket and then hands it to `route`. The
gathered lines of the slice service are never routed: the slice service sends its own.

- **Every event has a row** of `ROUTES`, by its component and event; a row says what the line
  becomes in Sentry: an error, a log line of one of the contract's kinds, or nothing. An
  event with no row is sent nowhere and counted in `unrouted` (a test makes that
  unreachable).
- **The gate** (`Sender.gate`) is the one place an event or a line is built. It drops the
  never fields by name at any depth, copies every other field, cuts each text at
  `SENTRY_TEXT_CHARS`, replaces in every string the secrets the process holds, the request's
  cookie, `Authorization` and Onshape tokens, the relay's values in hand and anything shaped
  like an address, and then decides (`decide`: the repeating rule, the source limits, the
  day's share) or holds a line past its day's ceiling, before anything reaches the library.
- **The fake sender:** `SENDER` (errors) and `LINE_SENDER` (log lines) are module variables
  the gate calls at the moment of sending; with no DSN they send nowhere, and the tests
  replace them with `list.append`.
- **The record of faults sent** (`sentry/sent.json` in the state bucket) is read before the
  application is made (`server.build`), and written at most once a minute by the round of the
  front server at work (`ctx["loops"]`), conditional on its marker, or at once by the
  excepthooks. Until it is read, at most `SENTRY_ERRORS_UNREAD` errors are sent.
- **Nothing is sent or flushed inside a request.** The library queues and sends on its own
  thread; the only flush is the stop's (`flush`, at most `SENTRY_FLUSH_S`), and an
  excepthook's before the process ends.
- **Its own faults are caught:** `route` never raises; a fault prints `sentry: not sent:
  <class> building <event>` at most once a minute and counts `route_faults`.
"""

import ast
import ipaddress
import json
import re
import secrets
import sys
import threading
import traceback
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import sentry_sdk
import sentry_sdk.logger
from penguin_delivery_relay.errors import kind_of as relay_kind_of
from sentry_sdk.transport import HttpTransport

from . import errors as front_errors
from . import panel_lines, reports
from .buckets import ConditionFailed, NotFound

# -- The figures (each the design's; changed by pull request, like the settings file) ------

#: The longest text of one field sent; the log bucket keeps it whole.
SENTRY_TEXT_CHARS = 8192
#: Sentry errors the front server sends in one UTC day, past which an error is a line.
SENTRY_ERRORS_PER_DAY = 20
#: Errors sent while the record of faults sent is not yet read.
SENTRY_ERRORS_UNREAD = 5
#: New faults of one sweep sent as errors; past it, lines and one error at the run's end.
SENTRY_ERRORS_PER_RUN = 20
#: Errors made from one printer connector's reports in one UTC day.
SENTRY_ERRORS_PER_CONNECTOR_DAY = 5
#: The most entries the record holds that are never sent again (`once`).
ONCE_ENTRIES = 200
#: The most other entries the record holds (faults and early warnings). Past it the entry
#: held and seen least recently is let go first, then the entry seen least recently; a fault
#: let go is new again when next heard, as one quiet past RETAIN_S.
FAULT_ENTRIES = 1000
#: The longest a fault waits between two repeat lines.
REPEAT_LINE_S = 60
#: A fault not seen for this long is new again.
RETAIN_S = 7 * 86400
#: A fault still standing this long after it was sent is new again.
RESEND_S = 7 * 86400
#: Onshape's calls left below which the allowance's error is sent, once a Pacific year.
ONSHAPE_LEFT_ALERT = 250
#: The longest flush, at the stop and in an excepthook.
SENTRY_FLUSH_S = 2.0
#: The least time between two writes of the record of faults sent.
RECORD_WRITE_S = 60
#: The least time between two prints of the gate's own fault.
FAULT_PRINT_S = 60
#: A title is under this many characters.
TITLE_CHARS = 100
#: The variable holding the release's commit, all 40 characters, which the deploy command
#: sets on each service: Sentry's `release`.
RELEASE_VARIABLE = "PENGUIN_RELEASE_COMMIT"
#: The record of faults sent, in the state bucket.
RECORD_NAME = "sentry/sent.json"
RECORD_FORMAT = 1
#: The line ceilings, per process and UTC day.
RUN_LINES_PER_DAY = 3000
RUN_PROGRESS_LINES_PER_DAY = 10000
SLOW_LINES_PER_DAY = 2000
OTHER_LINES_PER_DAY = 3000
CEILINGS = {"run": RUN_LINES_PER_DAY, "progress": RUN_PROGRESS_LINES_PER_DAY,
            "slow": SLOW_LINES_PER_DAY, "other": OTHER_LINES_PER_DAY}
PACIFIC = ZoneInfo("America/Los_Angeles")

# -- The contract's names (contracts/sentry-events.md) --------------------------------------

COMMON = ("component", "code_or_event", "subject", "release", "version", "user_key",
          "user_name", "group", "serial_end", "cut")
ERROR_ONLY = ("incident", "title")
TAGS = ("component", "code_or_event", "subject", "release", "incident")
#: Each kind the front server sends: how it is sent, and the attributes it carries beyond
#: the common ones.
KINDS = {
    "error": ("error", ("code", "error_kind", "exception_class", "exception_message", "frames",
                        "detail", "error_detail", "why", "route", "method", "status", "job",
                        "run", "work", "printer", "printer_name", "connector",
                        "connector_name", "model", "field", "held", "count", "since",
                        "reason", "what", "step", "calls_left", "reduced", "codes",
                        "exit_code", "signal", "step_name", "setting", "previous_process",
                        "jobs", "orca_reason", "failed_stage", "thread", "limit_s",
                        "stale_boot", "stale_version", "refreshed_at", "seen_at", "marked")),
    "user_failure": ("warning", ("code", "error_kind", "detail", "error_detail", "route",
                                 "method", "status", "job", "what", "step", "printer",
                                 "printer_name")),
    "slice_accepted": ("info", ("job", "profile_name", "profiles_matching", "override_count",
                                "plate_id", "submission_id")),
    "container": ("info", ("boot", "process", "memory_limit_mb", "cpus", "stood_down", "cut",
                           "how", "work", "since", "limit_s")),
    "printer_event": ("info", ("printer", "printer_name", "connector", "connector_name",
                               "delivery", "state", "since")),
    "connector": ("warning", ("event", "level", "doing", "exception_class", "frames",
                              "message", "detail", "connector", "connector_name", "printer",
                              "printer_name", "delivery", "code")),
    "run": ("info", ("event", "run", "job", "work", "outcome", "duration_s", "errors_sent",
                     "sentry_drops", "lines_held")),
    "slow": ("info", ("direction", "type", "route", "method", "status", "duration_s", "bytes",
                      "in_flight", "threads_in_use")),
    "summary": ("info", ("type", "count", "b_0_1", "b_0_25", "b_0_5", "b_1", "b_2", "b_5",
                         "b_10", "b_30", "b_inf", "p50_s", "p90_s", "max_s", "status_5xx",
                         "status_4xx", "threads_max")),
    "early_warning": ("warning", ("warning", "share", "limit", "model", "field", "connector",
                                  "printer", "event", "bytes_today", "count", "run", "p90_s",
                                  "memory_bytes", "duration_s", "reason", "detail")),
    "repeat": ("info", ("fingerprint", "count", "first_sent")),
}
#: The work whose run lines the front server sends, and each one's figures.
RUN_FIGURES = {
    "delivery_job": ("delivery", "printer", "printer_name", "connector", "connector_name",
                     "bytes", "stage_class", "share", "layer", "percent", "restored", "ended",
                     "stopped_by", "error_code", "detail", "printer_codes", "to_printer_s", "printed_s",
                     "size_bytes"),
    "sweep": ("checked", "files_expired", "records_deleted", "files_deleted", "failed",
              "unsigned_errors", "slow_lines_held", "route_faults", "values_replaced"),
}
#: Sentry's component for the log line's.
COMPONENTS = {"front": "front", "relay": "relay", "connector": "connector", "wizard": "page",
              "onshape": "front"}
#: The component's name in a title.
NAMED = {"front": "front server", "relay": "relay", "connector": "printer connector",
         "page": "page"}

# -- What never goes (docs/specs/2026-12-15-sentry-design-details.md, "What never goes") ---

#: The never fields, dropped by name at any depth.
NEVER_FIELDS = frozenset({
    # Part and instance names as fields, and the panel's picks.
    "parts", "instances", "where", "part", "instance", "other_instance", "missing_parts",
    "picks", "description",
    # Geometry and file contents.
    "body", "size_mm", "volume_mm3", "triangles", "sha256", "part_sha256",
    # Secrets.
    "access_code", "username", "password", "token", "cookie", "authorization", "code_hash",
    "token_key", "headers",
    "query", "query_string", "state", "download", "tokens", "secret",
    # Whole serial numbers, and the printer's own messages.
    "serial", "printer_serial", "serial_mark", "printer_message", "message_text",
    # Addresses.
    "address", "printer_address", "from", "to", "address_now", "address_then", "client",
    "x_real_ip", "remote_addr", "ip",
})
#: Fields dropped only on some events: a part's name on its upload, a sliced file's name,
#: and the pairing code.
NEVER_ON = {"name": {"part_uploaded"},
            "file": {"delivery", "delivery_stage", "delivery_restored", "delivery_progress",
                     "delivery_ended", "send", "sliced_file_sent", "sliced_file_served",
                     "sliced_file_deleted", "sliced_file_expired", "sliced_file_lost"},
            "code": {"pair", "pairing_offered", "token_collected", "pairing_ended",
                     "pairing_undone"}}
#: Fields whose value is a state of work, not a secret, though their name is on the list:
#: kept on the lines where they mean that.
STATE_KEPT_ON = {"sweep_item_failed", "printer_outage", "connector_offline", "delivery_quiet"}
REMOVED = "[removed]"
ADDRESS = "[address]"
# The address rule, the same in the three senders and held by the shared table
# contracts/examples/sentry-addresses.json: an IPv4 address is four dotted numbers up to 255
# that are not part of a longer dotted run of numbers (a letter or a full stop beside it does
# not save it); an IPv6 address is a valid one, its zone with it, standing apart from words.
_IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])(?!\.[0-9])")
_IPV6 = re.compile(r"(?<![\w:])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?:\.[0-9]{1,3}){0,3}"
                   r"(?:%[0-9A-Za-z_-]+)?(?![\w:])")


def replace_addresses(text):
    """(`text` with every IPv6 and then every IPv4 address by [address], how many)."""
    count = 0

    def six(match):
        nonlocal count
        candidate = match.group(0)
        bare = candidate.split("%")[0]
        if not re.search(r"[0-9A-Fa-f]", bare):
            return candidate
        try:
            ipaddress.IPv6Address(bare)
        except ValueError:
            return candidate
        count += 1
        return ADDRESS

    def four(match):
        nonlocal count
        if any(int(part) > 255 for part in match.group(0).split(".")):
            return match.group(0)
        count += 1
        return ADDRESS

    if ":" in text:
        text = _IPV6.sub(six, text)
    return _IPV4.sub(four, text), count
#: The shortest value in hand looked for: shorter could match by chance. 3, the relay's shortest
#: username (`connection_change.MIN_USERNAME_CHARS`), so every value the relay holds in hand is
#: looked for but a password of one or two characters.
SHORTEST_IN_HAND = 3
#: The allowed envelope of an error (the library's keys, not PenguinSlicer's fields).
ENVELOPE_KEYS = frozenset({"event_id", "timestamp", "platform", "level", "release",
                           "environment", "message", "exception", "tags", "fingerprint",
                           "user", "contexts", "extra"})
#: The seven keys of a log line the library hands to `before_send_log`.
LOG_KEYS = frozenset({"severity_text", "severity_number", "body", "attributes",
                      "time_unix_nano", "trace_id", "span_id"})


def _nowhere(_item):
    """No DSN: the send is skipped, everything before it runs."""


#: The fake sender's two doors (the tests' `sentry_sent` and `sentry_lines`).
SENDER = _nowhere
LINE_SENDER = _nowhere


def _capture_error(event):
    """The real send of one error, through the library (`init_sdk`)."""
    sentry_sdk.capture_event(event)


def _capture_line(line):
    """The real send of one log line, through the library (`init_sdk`)."""
    send = {"info": sentry_sdk.logger.info, "warning": sentry_sdk.logger.warning,
            "error": sentry_sdk.logger.error}[line["level"]]
    send(line["body"], attributes=line["attributes"])


# -- Rows ------------------------------------------------------------------------------------

class Row:
    """What a line becomes: `build(sender, line)` gives a list of offers, each
    `("error", fields, fingerprint, title, source, once)` or `("line", kind, fields)`."""

    def __init__(self, build, name):
        self.build = build
        self.name = name

    def __repr__(self):
        return f"Row({self.name})"


def _none(_sender, _line):
    return []


NONE = Row(_none, "none")


def _line_row(kind, level=None):
    def build(_sender, line):
        return [("line", kind, _fields(line, level=level))]
    return Row(build, f"line {kind}")


def _fields(line, *, level=None, **more):
    """A line's fields as an offer carries them: all of them, the time left out (Sentry
    stamps its own), and `level` when a row gives one."""
    fields = {k: v for k, v in line.items() if k != "time"}
    if level is not None:
        fields["_level"] = level
    fields.update(more)
    return fields


def _error_row(title_words=None, *, fingerprint=None):
    """An error under the repeating rule, titled as background work: `<words> failed:
    <event> (<component>)`."""
    def build(sender, line):
        fields = _fields(line)
        comp = COMPONENTS.get(line.get("component"), "front")
        event = line.get("event")
        subject = sender.subject_of(line)
        words = title_words or "Background work"
        title = fit(f"{words} failed: ", str(event), f" ({NAMED[comp]})")
        if line.get("exception_class") and event in UNEXPECTED_EVENTS:
            return [_unexpected_offer(sender, line, comp)]
        print_fp = fingerprint(line) if fingerprint else [comp, event, subject]
        return [("error", fields, print_fp, title, _source_of(line), False)]
    return Row(build, f"error {title_words or 'background'}")


def _source_of(line):
    connector = line.get("connector")
    if line.get("component") in ("relay", "connector") and isinstance(connector, str):
        return ("connector", connector)
    return None


UNEXPECTED_EVENTS = {"unexpected_exit", "thread_failed"}


def _unexpected_offer(sender, line, comp):
    frames = line.get("frames") if isinstance(line.get("frames"), list) else []
    top = frames[-1] if frames and isinstance(frames[-1], dict) else {}
    cls = _word(line.get("exception_class"), "unknown")
    function = _word(top.get("function"), "unknown")
    title = fit(f"Unexpected failure: {cls} in ", function, f" ({NAMED[comp]})")
    fingerprint = [comp, cls, _word(top.get("file"), "unknown"), function]
    return ("error", _fields(line), fingerprint, title, None, False)


#: The longest name from code (a class, a function, a file) put in a title or fingerprint.
NAME_CHARS = 40


def _word(value, otherwise):
    """A name from code (a class, a function, a file), as text cut to NAME_CHARS, or
    `otherwise`."""
    if not isinstance(value, str) or not value:
        return otherwise
    return value if len(value) <= NAME_CHARS else value[:NAME_CHARS - 1] + "…"


#: Answers that tell the page to send the same request again shortly, part of ordinary work:
#: a pick still being read is asked again every second until its part is ready.
WAIT_CODES = frozenset({"onshape.still_reading"})


def _front_error(sender, line):
    """The front server's `error` line: by its code's kind and whether a user is signed in
    (the design's table "The front server's rows")."""
    code = line.get("code")
    if not isinstance(code, str):
        return []
    signed = bool(line.get("user_key"))
    if code.startswith("slice."):
        return []                          # the slice service's own line is the one sent
    if code in WAIT_CODES:
        return []                          # an answer to ask again, not a failure
    if code == "front.unexpected":
        if line.get("exception_class"):
            return [_unexpected_offer(sender, line, "front")]
        return [_report_error(sender, line, code)]
    if code == "front.sign_in_unavailable":
        return [_report_error(sender, line, code)]
    if code.startswith("delivery."):
        # The relay's own kind: written beside `code` on the relay's lines, and asked of the
        # relay's table for the front server's `error` line of a report the relay answered
        # (printer.PassedReport), which the relay's kind never reaches.
        kind = line.get("error_kind") or relay_kind_of(code)
    else:
        kind = _front_kind(code)
    if kind == front_errors.SERVICE and signed:
        return [_report_error(sender, line, code)]
    if kind == front_errors.USER and signed:
        return [("line", "user_failure", _fields(line))]
    if not signed:
        return [("unsigned", code)]
    return []


def _front_kind(code):
    entry = front_errors.FRONT_REPORTS.get(code) or front_errors.ONSHAPE_REPORTS.get(code)
    return entry["kind"] if entry else front_errors.SERVICE


def _report_error(sender, line, code):
    subject = sender.subject_of(line)
    doing = "Request"
    if code.startswith("delivery."):
        doing = "Delivery job"
    elif subject.endswith("/api/parts"):
        doing = "Upload"
    title = fit(f"{doing} failed inside the service: ", code, " (front server)")
    return ("error", _fields(line), ["front", code, subject], title, None, False)


def _reduced(sender, line):
    if not sender.hosted:
        return []
    what = line.get("what") if line.get("what") in ("sign_in", "buckets") else "other"
    title = fit("Front server in its reduced form: ", what, " (front server)")
    return [("error", _fields(line, reduced=what), ["front", "reduced_form", what], title,
             None, False)]


#: The two forms in which `newest.py` writes the restart's times, already in Pacific time:
#: `HH:MM` on the day it was seen gone, else `Ddd MM-DD HH:MM`.
PACIFIC_SHOWN = re.compile(r"(?:[A-Z][a-z]{2} \d{2}-\d{2} )?\d{2}:\d{2}")


def _shown(value, today):
    """A restart's time as the line shows it: its own Pacific text when it has one of the
    two forms `newest.py` writes, else a moment shown in Pacific."""
    if isinstance(value, str) and PACIFIC_SHOWN.fullmatch(value):
        return value
    return _pacific(_moment(value), today)


def _restarted(_sender, line):
    seen = _moment(line.get("seen_at"))
    title = fit("Front server restarted without a stop: ",
                f"not seen from {_shown(line.get('refreshed_at'), seen)} to "
                f"{_shown(line.get('seen_at'), seen)}",
                " (front server)")
    return [("error", _fields(line), ["front", "restarted_without_stop"], title, None, False)]


def _sign_in_failing(_sender, line):
    title = "Sign-in failing: 3 in a row with none finished (front server)"
    return [("error", _fields(line), ["front", "sign_in_failing"], title, None, False)]


#: A name the front server's own code gives (a work, a loop, a state): never free text.
CODE_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")


def _code_name(value):
    return value if isinstance(value, str) and CODE_NAME.fullmatch(value) else "other"


def _work_name(line):
    return _code_name(line.get("work"))


def _late(sender, line):
    work = _work_name(line)
    since = _moment(line.get("since"))
    now = sender.clock.now()
    minutes = int(max(0, now - since) // 60) if since is not None else \
        int((line.get("limit_s") or 0) // 60)
    title = fit("Background work late: the ", f"{work} has not finished for {minutes} minutes",
                " (front server)")
    return [("error", _fields(line), ["front", "background_work_late", work], title, None,
             False)]


def _failing(_sender, line):
    work = _work_name(line)
    title = fit("Background work failing: the ", work, " (front server)")
    return [("error", _fields(line), ["front", "background_work_failing", work], title, None,
             False)]


def _slice_lost(_sender, line):
    job = line.get("job")
    run = {"event": "finish", "run": job, "job": job, "work": "slice_job", "outcome": "lost",
           "waited_s": line.get("waited_s"), "duration_s": line.get("duration_s")}
    title = "Slice job lost with its slice service process (front server)"
    return [("line", "run", {**run, "component": "front", "event_name": "slice_job_lost",
                             "user_key": line.get("user_key"), "group": line.get("group")}),
            ("error", _fields(line, jobs=[job]), ["front", "slice_job_lost"], title, None,
             False)]


def _sliced_file_lost(_sender, line):
    title = "Sliced file lost before it was stored (front server)"
    return [("error", _fields(line), ["front", "sliced_file_lost"], title, None, False)]


def _accepted(_sender, line):
    return [("line", "slice_accepted", _fields(line, job=line.get("job") or line.get("slice")))]


def _refused(_sender, line):
    if line.get("user_key"):
        return [("line", "user_failure", _fields(line))]
    return []


def _loop_guard(sender, line):
    comp = COMPONENTS.get(line.get("component"), "front")
    kind = _code_name(line.get("where"))
    title = fit("Loop guard tripped: ", kind, f" ({NAMED[comp]})")
    return [("error", _fields(line), [comp, "loop_guard_tripped", kind], title, None, False)]


def _sweep_run(event):
    def build(_sender, line):
        run = line.get("run")
        if not isinstance(run, str):
            return []
        fields = _fields(line, event=event, run=run, work="sweep")
        if event == "finish":
            fields.setdefault("outcome", "ok")
        elif event == "progress":
            fields.setdefault("outcome", "running")
        out = [("line", "run", fields)]
        if event == "finish":
            out.append(("run_end", run))
        return out
    return Row(build, f"sweep {event}")


def _sweep_failed(sender, line):
    offers = ERROR.build(sender, line)
    run = line.get("run")
    if isinstance(run, str):
        offers.insert(0, ("line", "run", _fields(line, event="finish", run=run, work="sweep",
                                                 outcome="failed")))
        offers.append(("run_end", run))
    return offers


def _sweep_item(sender, line):
    state = _code_name(line.get("state"))
    cls = _word(line.get("exception_class"), "unknown")
    title = fit("Sweep item failed: ", f"{state}, {cls}", " (front server)")
    run = line.get("run")
    source = ("run", run) if isinstance(run, str) else None
    return [("error", _fields(line), ["front", "sweep_item_failed", state, cls], title, source,
             False)]


def _onshape_call(sender, line):
    left = line.get("rate_limit_remaining")
    if isinstance(left, bool) or not isinstance(left, (int, float)) \
            or left >= ONSHAPE_LEFT_ALERT:
        return []
    year = datetime.fromtimestamp(sender.clock.now(), PACIFIC).year
    title = fit("Onshape's allowance nearly spent: ", f"{int(left)} calls left",
                " (front server)")
    return [("error", {"component": "front", "event": "onshape_call",
                       "calls_left": int(left)},
             ["front", "onshape_allowance", str(year)], title, None, True)]


def _early_warning(_sender, line):
    warning = line.get("warning")
    if not isinstance(warning, str):
        return []
    return [("warning", _fields(line), [line.get("component", "front"), warning,
                                         str(line.get("subject") or "")])]


def _slow(_sender, line):
    return [("line", "slow", _fields(line, _ceiling="slow"))]


def _summary(_sender, line):
    return [("line", "summary", _fields(line))]


def _relay_delivery(event):
    def build(_sender, line):
        delivery = line.get("delivery") if line.get("delivery") is not None else line.get("id")
        if delivery is None:
            return []
        fields = _fields(line, event=event, run=delivery, work="delivery_job")
        if event == "finish":
            fields["outcome"] = {"done": "ok", "failed": "failed", "stopped": "stopped",
                                 "cancelled": "stopped"}.get(line.get("ended"), "failed")
            if "code" in line:
                fields["error_code"] = fields.pop("code")
        elif event == "progress":
            fields["outcome"] = "running"
            if line.get("event") == "delivery_restored":
                fields["restored"] = True
        return [("line", "run", fields)]
    return Row(build, f"delivery {event}")


def _send(_sender, line):
    """The relay's `send`: a delivery job's start line when the send started one (202, not a
    repeat); a refused send's failure is the front server's own `error` line."""
    if line.get("status") != 202 or line.get("repeat") or line.get("delivery") is None:
        return []
    fields = {name: line.get(name) for name in ("component", "user_key", "user_name", "group",
                                                "connector", "slice")
              if line.get(name) is not None}
    return [("line", "run", {**fields, "event": "start", "run": line["delivery"],
                             "work": "delivery_job", "delivery": line["delivery"],
                             "bytes": line.get("size_bytes")})]


def _report_unread(_sender, line):
    model = _bounded(line.get("model"))
    field = _bounded(line.get("path") if line.get("field") is None else line.get("field"))
    title = fit("Printer report not read: ", model, " (relay)")
    return [("error", _fields(line, model=model, field=field),
             ["relay", "printer_report_unread", model, field], title, _source_of(line),
             False)]


def _model_not_yet_seen(_sender, line):
    """A printer of a model not yet seen (docs/specs/2026-12-15-sentry-design-details.md,
    "Model not yet seen"): one error for each model, never sent again for it (`once`), within
    the connector's limit."""
    model = _bounded(line.get("model"))
    title = fit(f"Printer of a model not yet seen: {model} first reported by ",
                str(line.get("printer_name") or line.get("printer")), " (relay)")
    return [("error", _fields(line, model=model), ["relay", "model_not_yet_seen", model],
             title, _source_of(line), True)]


def _bounded(value):
    """A model's or a field's name kept only in its form, else `unreadable`."""
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9 ._-]{1,32}", value):
        return value
    return "unreadable"


def _near_ceiling(_sender, line):
    connector = line.get("connector")
    return [("warning", _fields(line, warning="printer-messages-high"),
             ["relay", "printer-messages-high", str(connector)])]


def _page_report(sender, line):
    what, step = line.get("what"), line.get("step")
    step = step if step in reports.STEP else "none"
    kind = reports.WHAT_KINDS.get(what)
    if what == "loop_guard_tripped":
        title = fit("Loop guard tripped: ", step, " (page)")
        return [("error", _fields(line), ["page", "loop_guard_tripped", step], title, None,
                 False)]
    if kind == reports.KIND_SERVICE:
        title = fit("Page failed: ", f"{what} on the {step} step", " (page)")
        return [("error", _fields(line), ["page", what, step], title, None, False)]
    if kind == reports.KIND_CAN_ACT_ON:
        return [("line", "user_failure", _fields(line))]
    return []


def _connector(sender, line):
    """A printer connector's telemetry: only from a paired connector (a verified token). Its
    `error` is an error, its warnings an early warning; its frames and class are kept only
    when the connector's own code defines them, so nothing it sends as text reaches a
    title."""
    if line.get("verified") is not True:
        return []
    event = line.get("event")
    if event == "error":
        kept, dropped = sender.connector_frames(line.get("trace"))
        cls = sender.connector_class(line.get("kind"))
        fields = _fields(line, exception_class=cls, frames=kept, frames_dropped=dropped)
        for name in ("kind", "trace"):
            fields.pop(name, None)
        top = kept[-1] if kept else {"file": "unknown", "function": "unknown"}
        place, spot = top["function"], f"{top['file']}:{top['function']}"
        if kept and place == "unknown":
            # A panic of the Rust connector's: its line is all that tells it from another.
            place, spot = (f"{top['file']} line {top['line']}", f"{top['file']}:{top['line']}")
        title = fit(f"Printer connector failed: {cls} in ", place, " (printer connector)")
        fingerprint = ["connector", "error", cls, spot]
        return [("error", fields, fingerprint, title, _source_of(line), False)]
    if line.get("level") == "warning":
        fields = _fields(line, warning="connector-warning")
        fields.pop("trace", None)
        return [("warning", fields, ["connector", "connector-warning",
                                     str(line.get("connector")), str(line.get("printer")),
                                     str(event)])]
    return []


ERROR = _error_row()
CONTAINER = _line_row("container")
CONTAINER_WARNING = _line_row("container", "warning")
PRINTER_EVENT = _line_row("printer_event")
CONNECTOR = Row(_connector, "connector")

#: Every event's row, by component and event (the design's table "The front server's rows",
#: the plan's events of B2 and R, and its decision 16).
ROUTES = {
    "front": {
        "error": Row(_front_error, "front error"),
        "reduced_form": Row(_reduced, "reduced form"),
        "front_server_restarted": Row(_restarted, "restarted without a stop"),
        "front_server_newest": NONE, "front_server_took_up": NONE,
        "front_server_stood_down": CONTAINER, "start": CONTAINER, "stop": CONTAINER,
        "slice_submitted": NONE,
        "slice_accepted": Row(_accepted, "slice accepted"),
        "sign_in": NONE, "sign_in_trip": NONE,
        "sign_in_failing": Row(_sign_in_failing, "sign-in failing"),
        "refused": Row(_refused, "refused"),
        "load": NONE,
        "log_bucket_unwritable": _error_row("Log not written"),
        "log_lines_dropped": _error_row("Log lines dropped"),
        "log_files_failed": _error_row("Log files"),
        "slice_log_unavailable": _error_row("Slice service not answering"),
        "sliced_file_lost": Row(_sliced_file_lost, "sliced file lost"),
        "slice_log_cursor_unwritten": ERROR, "slice_log_cursor_unreadable": ERROR,
        "slice_log_lines_dropped": ERROR, "slice_log_lines_unreadable": ERROR,
        "relay_start_failed": ERROR, "relay_stop_failed": ERROR, "loop_failed": ERROR,
        "following_failed": ERROR, "slice_use_failed": ERROR, "slice_record_unwritten": ERROR,
        "sliced_file_expire_failed": ERROR, "abandoned_writes_failed": ERROR,
        "newest_record_unwritten": ERROR, "newest_record_unread": ERROR,
        "newest_record_unrefreshed": ERROR, "record_unreadable": ERROR,
        "plate_needs_unreadable": ERROR, "plate_needs_unread": ERROR,
        "slices_entry_unreadable": ERROR, "previous_key_connectors_unlisted": ERROR,
        "connector_py_refused": ERROR, "configuration_invalid": ERROR,
        "connector_signature_not_read": ERROR, "connector_version_not_read": ERROR,
        "connector_version_offered": CONTAINER,
        # A history entry not written after its save was (configuration_history.py), as
        # the design's row of the configuration's lines gives it.
        "configuration_history_failed": ERROR,
        # The conversion of a format 1 configuration left entries out to keep its result
        # valid (configuration_formats.conversion): an Onshape group lost a filament or a
        # profile it had, which PenguinSlicer developers look at.
        "configuration_converted_left_out": ERROR,
        # A request to a route kept for pages of before (kept_routes.py), counted in the log.
        "kept_route_request": NONE,
        "sliced_sha256_unwritten": ERROR, "last_printer_unread": ERROR,
        "last_printer_unwritten": ERROR,
        "slice_unknown": NONE,
        "slice_job_lost": Row(_slice_lost, "slice job lost"),
        "slice_log_process_changed": CONTAINER,
        "stop_requests_cut": CONTAINER_WARNING, "stop_storing_cut": CONTAINER_WARNING,
        "stop_background_cut": CONTAINER_WARNING, "answer_after_stop": CONTAINER_WARNING,
        "stop_connector_answers_cut": CONTAINER_WARNING, "cookie_key_made": CONTAINER_WARNING,
        "relay_key_made": CONTAINER_WARNING, "dev_identity_reachable": CONTAINER_WARNING,
        "panel_lines_dropped": _line_row("user_failure", "warning"),
        "loop_guard_tripped": Row(_loop_guard, "loop guard"),
        "sweep_started": _sweep_run("start"), "sweep_progress": _sweep_run("progress"),
        "sweep": _sweep_run("finish"),
        "sweep_failed": Row(_sweep_failed, "sweep failed"),
        "sweep_item_failed": Row(_sweep_item, "sweep item failed"),
        "onshape_call": Row(_onshape_call, "onshape call"),
        "background_work_late": Row(_late, "late"),
        "background_work_failing": Row(_failing, "failing"),
        "background_work_recovered": CONTAINER,
        "early_warning": Row(_early_warning, "early warning"),
        "slow_request": Row(_slow, "slow"),
        "request_summary": Row(_summary, "summary"),
        "unexpected_exit": ERROR, "thread_failed": ERROR,
        # Nothing: routine lines, the log's own, and those another line already covers.
        **{event: NONE for event in (
            "onshape_answer", "onshape_token", "onshape_renewal", "part_uploaded",
            "sliced_file_deleted", "sliced_file_expired", "sliced_file_sent",
            "sliced_file_served", "sliced_file_retry", "sliced_file_already_stored",
            "stream_opened", "stream_closed", "configuration_edited",
            "printer_messages_kept", "cookie_large", "cookie_previous_key",
            "cookie_tokens_newer", "groups_dropped", "groups_read_again", "panel_page",
            "panel_user_mismatch", "pick", "sign_out", "slice_followed", "slice_ended",
            "slice_progress", "slice_log_cursor_moved", "slice_log_resumed",
            "slice_stream_reopening", "slices_collected", "sliced_record_deleted",
            "abandoned_writes_removed", "log_files_removed", "previous_key_connectors_listed",
            "slices_list_retry", "start_refused",
            # the documentation site's lines (docs.py), read in the log only
            "docs_page", "docs_not_found", "docs_lines_dropped", "landing_page")},
    },
    "relay": {
        **{event: _error_row("Relay work") for event in (
            "record_write_failed", "records_unread", "record_unreadable",
            "record_remove_failed", "tick_failed", "connector_request_failed",
            "send_choice_failed", "connector_in_two_groups")},
        # several printers: a printer the connector holds whose id the relay has no record
        # of, an error by the printer's id
        "printer_unknown_to_relay": _error_row(
            "Relay work", fingerprint=lambda line: ["relay", "printer_unknown_to_relay",
                                                    str(line.get("printer"))]),
        "printer_report_unread": Row(_report_unread, "printer report unread"),
        # other Bambu Lab models: the first report of a printer of a model not yet seen
        "printer_model_not_yet_seen": Row(_model_not_yet_seen, "model not yet seen"),
        # several printers: the paired-printer record turned into the two records at start
        "printer_record_upgraded": CONTAINER,
        # The delivery job starts at its send; `delivery` is a page asking its progress.
        "send": Row(_send, "delivery start"), "delivery": NONE,
        "delivery_stage": _relay_delivery("progress"),
        "delivery_restored": _relay_delivery("progress"),
        "delivery_progress": _relay_delivery("progress"),
        "delivery_ended": _relay_delivery("finish"),
        "delivery_quiet": PRINTER_EVENT, "connector_offline": PRINTER_EVENT,
        "printer_outage": PRINTER_EVENT,
        "printer_messages_near_ceiling": Row(_near_ceiling, "printer messages near ceiling"),
        **{event: NONE for event in (
            "printer_message", "pair", "unpair", "token_collected", "token_key_moved",
            "token_reissued", "connection_change", "connection_change_result_dropped",
            "printer_ending", "printer_notice", "connector_request", "stop_print",
            "answer_warning", "warning_answer_asked", "warning_answer_given",
            "warning_answer_sent", "warning_answer_accepted", "warning_answer_refused",
            "warning_answer_worked", "warning_answer_lapsed", "warning_answer_closed",
            "warning_answer_no_effect",
            "warning_answer_dropped",
            "relay_started", "relay_stopped", "relay_stood_down", "relay_took_up",
            "record_found", "record_gone", "record_removed", "listener_closed",
            "delivery_unknown", "delivery_heard_again", "printer", "printer_case",
            "printer_connected", "printer_file_refused", "printer_file_removed",
            "printer_messages_refused", "mine", "subscribe", "telemetry_day_full",
            "telemetry_unknown", "previous_key_used", "pairing_ended", "pairing_undone",
            "filament_source_not_used", "refused",
            # several printers and other models: lines the log keeps, read by its reports;
            # the Sentry design gives them no row of their own
            "printer_values_asked", "printer_values_dropped",
            # camera pictures: the page's two calls and each picture's story
            "ask_picture", "picture", "picture_asked", "picture_ended", "picture_given",
            "picture_dropped",
            "printer_listed_by_other_connector", "printer_model_disagrees",
            "printer_model_unlisted", "paired_printer_record_removed",
            "printer_messages_day",
            # a Prusa asked of a printer connector that cannot serve one; a kind not known
            "connector_lacks_kind", "printer_kind_unknown",
            # TEMPORARY: the printer connector's debug mode
            "debug_script_sent", "debug_script_result",
            # several printers: the page's calls of the Printers section, as `printer` and
            # `connection_change` are, and the records' steps the log keeps (an addition's
            # result, a removal settled, an ended record deleted, a printer not listed at
            # a new pairing's first sync)
            # a printer connector moved to another configuration, and the move finished
            "move_connector", "connector_moved",
            "printers", "pair_connector", "rename_connector", "remove_connector",
            "add_printer", "update_printer", "remove_printer", "printer_addition",
            "printer_settled", "prusa_stated", "printer_record_removed", "printer_not_on_connector")},
        # A printers' history entry not written (the relay's `history` callable refused it),
        # as the front server's own line of a configuration's entry.
        "configuration_history_failed": ERROR,
    },
    "wizard": {"failure_report": Row(_page_report, "page report"), "drawing_report": NONE},
    "onshape": {f"panel_{kind}": NONE for kind in panel_lines.KINDS},
}


def row_of(component, event):
    """The row of a line: the connector's every event by its one row (its telemetry's events
    are the relay's table), the others by their own."""
    if component == "connector":
        return CONNECTOR
    return ROUTES.get(component, {}).get(event)


# -- Titles and times ------------------------------------------------------------------------

def fit(prefix, variable, suffix):
    """`prefix + variable + suffix` under TITLE_CHARS, the variable part cut when needed."""
    room = TITLE_CHARS - 1 - len(prefix) - len(suffix)
    if len(variable) > room:
        variable = variable[:max(0, room - 1)] + "…"
    return prefix + variable + suffix


def _moment(value):
    """Seconds since the epoch of a UTC moment written as text (RFC 3339) or a number, or
    None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value / 1000 if value > 1e11 else float(value)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


def _pacific(moment, today):
    """A moment in Pacific time: `HH:MM` on the day of `today`, else `Ddd MM-DD HH:MM`."""
    if moment is None:
        return "an unknown time"
    stamp = datetime.fromtimestamp(moment, PACIFIC)
    if today is not None and datetime.fromtimestamp(today, PACIFIC).date() == stamp.date():
        return stamp.strftime("%H:%M")
    return stamp.strftime("%a %m-%d %H:%M")


#: The fixed first segments of the front server's paths, for a request no route matched.
FIXED_PREFIXES = ("api", "app", "printer", "signin", "signout", "assets", "open", "guides", "docs",
                  "connector", "health", "connector.py")


# -- The library -----------------------------------------------------------------------------

class CountingTransport(HttpTransport):
    """The library's transport, counting what it drops (a failed send, a refusal, a full
    queue) in the sender's `sentry_drops`, each reason and category printed once."""

    sender = None

    def record_lost_event(self, reason, data_category=None, item=None, *, quantity=1):
        category = item.data_category if item is not None else data_category
        if self.sender is not None and category is not None \
                and not str(category).endswith("_byte"):
            self.sender.dropped(reason, category)
        return super().record_lost_event(reason, data_category, item, quantity=quantity)


def before_send(event, _hint):
    """Only the allowed envelope's keys leave, whatever a library feature adds."""
    kept = {k: v for k, v in event.items() if k in ENVELOPE_KEYS}
    contexts = kept.get("contexts")
    if isinstance(contexts, dict):
        kept["contexts"] = {k: v for k, v in contexts.items() if k in ("runtime", "trace")}
    user = kept.get("user")
    if isinstance(user, dict):
        kept["user"] = {k: v for k, v in user.items() if k in ("id", "username")}
    exception = kept.get("exception")
    if isinstance(exception, dict):
        kept["exception"] = {"values": [_exception_value(v) for v in
                                        exception.get("values") or [] if isinstance(v, dict)]}
    return kept


def _exception_value(value):
    out = {k: value[k] for k in ("type", "value") if k in value}
    frames = (value.get("stacktrace") or {}).get("frames") or []
    out["stacktrace"] = {"frames": [{k: f[k] for k in ("filename", "lineno", "function",
                                                         "in_app") if k in f}
                                    for f in frames if isinstance(f, dict)]}
    return out


def before_send_log(log, _hint):
    """A log line keeps the library's seven keys and every `sentry.*` attribute; the gate's
    never fields and replacement apply again to the other attributes and the body."""
    kept = {k: v for k, v in log.items() if k in LOG_KEYS}
    sender = CURRENT
    attributes = kept.get("attributes") or {}
    if sender is not None:
        own = {k: v for k, v in attributes.items() if not k.startswith("sentry.")}
        # With the line's own event, as the gate had it: a field kept on some events only (a
        # printer's `state`) is kept here too.
        own = sender.scrub(own, counting=False, event=own.get("event"))
        kept["attributes"] = {**{k: v for k, v in attributes.items()
                                 if k.startswith("sentry.")}, **own}
        kept["body"] = sender.scrub(kept.get("body"), counting=False)
    return kept


#: The sender the library's hooks (`before_send_log`) and the excepthooks reach.
CURRENT = None


def init_sdk(settings, *, release, sender=None, transport=None):
    """Start the library bare, when the settings give a DSN: no integration captures by
    itself (`default_integrations` off, the atexit integration alone with no flush time),
    no local variables, no server name, the allowed envelope only, and the batcher of log
    lines waiting `sentry_log_flush_s`. The fake sender's doors become the real ones. Gives
    whether it started. `transport` is a test's."""
    global SENDER, LINE_SENDER, CURRENT
    if settings.sentry_dsn is None:
        return False
    CURRENT = sender
    from sentry_sdk.integrations.atexit import AtexitIntegration

    transport_class = type("SenderTransport", (transport or CountingTransport,),
                           {"sender": sender})
    sentry_sdk.init(
        dsn=settings.sentry_dsn, default_integrations=False,
        auto_enabling_integrations=False, integrations=[AtexitIntegration()],
        # `send_default_pii` is left at its default, off: at 2.78.0 naming it is deprecated.
        shutdown_timeout=0, include_local_variables=False,
        server_name="", attach_stacktrace=False, enable_logs=True,
        environment="production" if settings.sentry_required else "development",
        release=release, transport=transport_class, before_send=before_send,
        before_send_log=before_send_log, max_breadcrumbs=0)
    client = sentry_sdk.get_client()
    batcher = getattr(client, "log_batcher", None)
    if batcher is not None:
        batcher.FLUSH_WAIT_TIME = settings.sentry_log_flush_s
    SENDER, LINE_SENDER = _capture_error, _capture_line
    return True


def flush(timeout_s=SENTRY_FLUSH_S):
    """The one flush: at the stop, or in an excepthook. Never inside a request."""
    client = sentry_sdk.get_client()
    if client.is_active():
        client.flush(timeout=timeout_s)


def shutdown():
    """Close the library and send nowhere again (the end of `serve`)."""
    global SENDER, LINE_SENDER, CURRENT
    client = sentry_sdk.get_client()
    if client.is_active():
        client.close(timeout=0)
    sentry_sdk.get_global_scope().set_client(None)
    SENDER, LINE_SENDER, CURRENT = _nowhere, _nowhere, None


# -- The sender ------------------------------------------------------------------------------

def _stderr(text):
    try:
        print(text, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


class Sender:
    """One front server's gate, decisions and records. `relay` is the relay (its
    `values_in_hand()` read at each event), `connector` the printer connector's code as
    packed (the functions and classes it defines)."""

    def __init__(self, settings, clock, *, bucket=None, release=None, version=None,
                 say=_stderr, newest=None, relay=None, connector=None, writes_record=True):
        self.settings = settings
        self.clock = clock
        self.bucket = bucket
        self.release = release or version or "unknown"
        self.version = version
        self.say = say
        self.newest = newest
        self.relay = relay
        self.connector = connector
        self.writes_record = writes_record
        self.hosted = bool(getattr(settings, "hosted", False))
        self._lock = threading.RLock()
        self._record = _empty_record(self._day())
        self._marker = None
        self.record_read = False
        self._dirty = False
        self._last_write = None
        self._unread_sent = 0
        self._repeats = {}               # fault -> [count since the last line, last line]
        self._runs = {}                  # sweep run -> [errors, held]
        self._connectors = {}            # (connector, day) -> errors
        self._ceiling_day = None
        self._ceilings = {}
        self._ceiling_told = set()
        self._held_error_day = None
        self._fault_told = None
        self._drops_told = set()
        self.replacing = True            # a test switch: the replacement in every string
        self.dropping = True             # a test switch: the never fields by name
        self._secrets = _process_secrets(settings)
        self.unrouted = 0
        self.total = {"errors_sent": 0, "sentry_drops": 0, "lines_held": 0, "route_faults": 0,
                      "values_replaced": 0, "slow_lines_held": 0}
        self._since = {**dict.fromkeys(self.total, 0), "unsigned_errors": {}}
        if settings.sentry_dsn_refused:
            self.say("sentry: DSN not of its form, nothing sent")

    # The counts.

    def _count(self, name, n=1):
        self.total[name] += n
        self._since[name] += n

    def counts(self):
        """The counts since the last call, for the sweep's line (`ctx["sentry_counts"]`):
        those that are not zero (a count left out is zero), so a quiet sweep's line is
        unchanged."""
        with self._lock:
            since = self._since
            self._since = {**dict.fromkeys(self.total, 0), "unsigned_errors": {}}
        return {name: value for name, value in since.items() if value}

    def dropped(self, reason, category):
        with self._lock:
            self._count("sentry_drops")
            told = (reason, category) not in self._drops_told
            self._drops_told.add((reason, category))
        if told:
            self.say(f"sentry: not sent: {reason} ({category})")

    # Routing.

    def would_error(self, component, event, fields):
        """Whether the line's row can make an error, whatever a limit then does: the writer
        then puts an incident on it."""
        try:
            row = row_of(component, event)
            if row is None:
                return False
            line = {**fields, "component": component, "event": event}
            for offer in row.build(self, line):
                if offer[0] == "error":
                    return True
                if offer[0] == "run_end":
                    with self._lock:
                        if self._runs.get(offer[1], [0, 0])[1]:
                            return True
            return False
        except Exception:  # noqa: BLE001 - never a fault of the writer's
            return False

    def route(self, line):
        """Send what the line's row says. Never raises."""
        event = line.get("event") if isinstance(line, dict) else None
        try:
            row = row_of(line.get("component"), event)
            if row is None:
                with self._lock:
                    self.unrouted += 1
                return
            for offer in row.build(self, line):
                self._offer(line, offer)
        except Exception as exc:  # noqa: BLE001 - the gate's own fault never reaches a write
            self._fault(exc, event)

    def _fault(self, exc, event):
        with self._lock:
            self._count("route_faults")
            now = self.clock.now()
            told = self._fault_told is None or now - self._fault_told >= FAULT_PRINT_S
            if told:
                self._fault_told = now
        if told:
            self.say(f"sentry: not sent: {type(exc).__name__} building {event}")

    def _offer(self, line, offer):
        kind = offer[0]
        if kind == "unsigned":
            with self._lock:
                counts = self._since["unsigned_errors"]
                counts[offer[1]] = counts.get(offer[1], 0) + 1
            return
        if kind == "run_end":
            for ended in self.run_end(offer[1]):
                self._offer(line, ended)
        elif kind == "error":
            _, fields, fingerprint, title, source, once = offer
            self.error(fields, fingerprint, title, source=source, once=once)
        elif kind == "line":
            self.line(offer[1], offer[2])
        elif kind == "warning":
            _, fields, key = offer
            self.warning(fields, key)

    # The gate.

    def in_hand(self):
        """Every value this event must not carry: the process's secrets, the request's
        cookie, `Authorization` and Onshape tokens, and the relay's values in hand."""
        values = set(self._secrets)
        values.update(_request_values())
        if self.relay is not None and hasattr(self.relay, "values_in_hand"):
            try:
                values.update(str(v) for v in self.relay.values_in_hand() if v)
            except Exception:  # noqa: BLE001 - a relay that cannot say holds nothing back
                pass
        return sorted((v for v in values if len(v) >= SHORTEST_IN_HAND), key=len,
                      reverse=True)

    def scrub(self, value, *, in_hand=None, counting=True, event=None):
        """`value` with the never fields dropped at any depth, every text cut and its
        secrets and addresses replaced."""
        return self._scrubbed(value, in_hand=in_hand, counting=counting, event=event)[0]

    def _scrubbed(self, value, *, in_hand=None, counting=True, event=None):
        """(`scrub` of `value`, whether a text was cut)."""
        hand = self.in_hand() if in_hand is None else in_hand
        state = {"cut": False, "replaced": 0}
        out = self._scrub(value, hand, state, event, 0)
        if counting and state["replaced"]:
            with self._lock:
                self._count("values_replaced", state["replaced"])
        return out, state["cut"]

    def _scrub(self, value, hand, state, event, depth):
        if depth > 64:
            return "<nested too deep>"
        if isinstance(value, str):
            # Replaced whole, then cut: a value in hand that runs across the cut is replaced
            # before the cut could leave a part of it that no longer matches.
            text = self._replace(value, hand, state) if self.replacing else value
            if len(text) > SENTRY_TEXT_CHARS:
                text = text[:SENTRY_TEXT_CHARS]
                state["cut"] = True
            return text
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                key = str(key)
                if self.dropping and self._never(key, event):
                    continue
                out[self._scrub(key, hand, state, event, depth + 1)] = \
                    self._scrub(item, hand, state, event, depth + 1)
            return out
        if isinstance(value, (list, tuple, set, frozenset)):
            return [self._scrub(item, hand, state, event, depth + 1) for item in value]
        if value is None or isinstance(value, (bool, int, float)):
            return value
        return self._scrub(str(value), hand, state, event, depth + 1)

    @staticmethod
    def _never(key, event):
        name = key.lower()
        if name == "state" and event in STATE_KEPT_ON:
            return False
        if name in NEVER_FIELDS:
            return True
        if name in NEVER_ON:
            events = NEVER_ON[name]
            return events is None or event in events
        return False

    def _replace(self, text, hand, state):
        for value in hand:
            if value in text:
                state["replaced"] += text.count(value)
                text = text.replace(value, REMOVED)
        text, found = replace_addresses(text)
        state["replaced"] += found
        return text

    def gate(self, kind, line, in_hand=()):
        """The line's fields as they may leave: never fields dropped, texts cut, values in
        hand (the process's, the request's, the relay's, and `in_hand`) and addresses
        replaced. Gives (fields, cut)."""
        hand = sorted(set(self.in_hand()) | {str(v) for v in in_hand
                                             if len(str(v)) >= SHORTEST_IN_HAND},
                      key=len, reverse=True)
        fields, cut = self._scrubbed(line, in_hand=hand, event=line.get("event"))
        return fields, cut, hand

    def subject_of(self, line):
        """The line's `subject`, from a fixed set, never free text: the request's route
        template, or its method and fixed first segment, or `other`; else the page's step,
        the work's name or the event."""
        component = line.get("component")
        if component == "wizard":
            step = line.get("step")
            return step if step in reports.STEP else "none"
        route = _request_route()
        if route is not None:
            return route
        if _code_name(line.get("work")) != "other":
            return line["work"]
        if line.get("event") == "loop_failed" and _code_name(line.get("loop")) != "other":
            return line["loop"]
        event = line.get("event")
        if event == "error":
            return "other"                   # an answer's line, its request not in hand
        return event if isinstance(event, str) and row_of(component, event) else "other"

    def _common(self, fields, *, kind, error):
        comp = COMPONENTS.get(fields.get("component"), "front")
        event = fields.get("event")
        out = {"component": comp,
               "code_or_event": fields.get("code") if kind in ("error", "user_failure")
               and isinstance(fields.get("code"), str) else
               (fields.get("event_name") or event or "other"),
               "subject": fields.get("subject") or self.subject_of(fields),
               "release": self.release, "version": self.version}
        if out["code_or_event"] == "error" and isinstance(fields.get("code"), str):
            out["code_or_event"] = fields["code"]
        identity = _request_identity()
        user_key = fields.get("user_key") or (identity.user_id if identity else None)
        if user_key:
            out["user_key"] = user_key
        if fields.get("reduced"):
            pass                    # the reduced record names nobody (reduced_log.py)
        elif identity is not None and identity.user_id == user_key and identity.user_name:
            out["user_name"] = identity.user_name
        elif fields.get("user_name"):
            out["user_name"] = fields["user_name"]
        if fields.get("group"):
            out["group"] = fields["group"]
        serial = fields.get("serial") or fields.get("printer_serial")
        if isinstance(serial, str) and len(serial) >= 4:
            out["serial_end"] = serial[-4:]
        elif fields.get("serial_end"):
            out["serial_end"] = fields["serial_end"]
        return out

    # Errors.

    def error(self, fields, fingerprint, title, *, source=None, once=False, in_hand=(),
              record=True):
        """Offer one error: decided, then built and sent, or a line in its place."""
        common = self._common(fields, kind="error", error=True)
        fingerprint = [str(part) for part in fingerprint]
        key = "|".join(fingerprint)
        verdict = self.decide(key, source, once=once) if record else "error"
        # A held error is a line in its place: a printer connector's of the kind `connector`.
        held_kind = "connector" if fields.get("component") == "connector" else "error"
        if verdict == "error":
            self._send_error(fields, common, fingerprint, title, in_hand)
        elif verdict == "held":
            self.line(held_kind, {**fields, "held": True, "title": title}, in_hand=in_hand)
            if self._take_held_error():
                self._send_error({"component": "front", "event": "errors_held",
                                  "count": SENTRY_ERRORS_PER_DAY},
                                 {**common, "component": "front",
                                  "code_or_event": "errors_held", "subject": "day"},
                                 ["front", "errors_held", "day"],
                                 fit("Sentry errors held: ", "front server reached its "
                                     f"{SENTRY_ERRORS_PER_DAY} today", " (front server)"),
                                 in_hand)
        elif verdict == "held_quiet":
            self.line(held_kind, {**fields, "held": True, "title": title}, in_hand=in_hand)
        elif isinstance(verdict, tuple) and verdict[0] == "repeat":
            self.line("repeat", {"component": fields.get("component"),
                                 "event": fields.get("event"), "fingerprint": key,
                                 "count": verdict[1], "first_sent": verdict[2]},
                      in_hand=in_hand)

    def _send_error(self, fields, common, fingerprint, title, in_hand):
        incident = fields.get("incident") or secrets.token_hex(6)
        attributes = {**fields, **common, "incident": incident, "title": title}
        for private in ("_level", "_ceiling", "event_name"):
            attributes.pop(private, None)
        gated, cut, hand = self.gate("error", attributes, in_hand)
        if cut:
            gated["cut"] = True
        event = {
            "level": "error",
            "message": gated["title"],
            "release": self.release,
            "tags": {name: gated[name] for name in TAGS if gated.get(name) is not None},
            "fingerprint": self.scrub(fingerprint, in_hand=hand),
            "extra": gated,
        }
        user = {}
        if gated.get("user_key"):
            user["id"] = gated["user_key"]
        if gated.get("user_name"):
            user["username"] = gated["user_name"]
        if user:
            event["user"] = user
        if gated.get("exception_class"):
            frames = gated.get("frames") if isinstance(gated.get("frames"), list) else []
            event["exception"] = {"values": [{
                "type": gated["exception_class"],
                "value": gated.get("exception_message") or "",
                "stacktrace": {"frames": [
                    {"filename": f.get("file"), "lineno": f.get("line"),
                     "function": f.get("function"), "in_app": True}
                    for f in frames if isinstance(f, dict)]}}]}
        with self._lock:
            self._count("errors_sent")
        SENDER(event)

    def _take_held_error(self):
        with self._lock:
            day = self._day()
            if self._held_error_day == day:
                return False
            self._held_error_day = day
            return True

    # Lines.

    def line(self, kind, fields, *, in_hand=()):
        """Offer one log line of `kind`: held past its ceiling, else built and sent."""
        ceiling = fields.get("_ceiling") or ("progress" if kind == "run"
                                             and fields.get("event") == "progress"
                                             else "run" if kind == "run" else "other")
        if not self._within(ceiling):
            return
        level = fields.get("_level") or KINDS[kind][0]
        common = self._common(fields, kind=kind, error=False)
        attributes = {**fields, **common, "kind": kind}
        for private in ("_level", "_ceiling", "event_name"):
            attributes.pop(private, None)
        gated, cut, _hand = self.gate(kind, attributes, in_hand)
        if cut:
            gated["cut"] = True
        body = f"{kind}: {gated.get('code_or_event')}"
        if gated.get("title"):
            body = f"{body}: {gated['title']}"
        LINE_SENDER({"level": level, "body": body,
                     "attributes": {k: _attribute(v) for k, v in gated.items()
                                    if v is not None}})

    def _within(self, ceiling):
        with self._lock:
            day = self._day()
            if self._ceiling_day != day:
                self._ceiling_day, self._ceilings, self._ceiling_told = day, {}, set()
            taken = self._ceilings.get(ceiling, 0)
            if taken < CEILINGS[ceiling]:
                self._ceilings[ceiling] = taken + 1
                return True
            self._count("lines_held")
            if ceiling == "slow":
                self._count("slow_lines_held")
            told = ceiling not in self._ceiling_told
            self._ceiling_told.add(ceiling)
        if told:
            self.say(f"sentry: lines held: {ceiling} lines past {CEILINGS[ceiling]} today")
        return False

    def warning(self, fields, key):
        """An early warning: once while it stands, remembered in the record."""
        warning_key = "|".join(str(part) for part in ["warning", *key])
        with self._lock:
            now = self._now_ms()
            faults = self._record["faults"]
            entry = faults.get(warning_key)
            standing = entry is not None and not self._is_new(entry, now, self._record)
            faults[warning_key] = {"first": entry["first"] if standing else now, "last": now,
                                   "sent": entry["sent"] if standing else now,
                                   "held": False, "once": False}
            self._dirty = True
            _held_to_fault_entries(faults)
        if not standing:
            self.line("early_warning", fields)

    # Runs of the sweep.

    def run_end(self, run):
        """At a sweep's end: the one error that says how many of its new faults were held."""
        with self._lock:
            errors, held = self._runs.pop(run, [0, 0])
        if not held:
            return []
        title = fit("Sentry errors held: ", f"{held} in sweep {run}", " (front server)")
        return [("error", {"component": "front", "event": "errors_held", "run": run,
                           "held": held, "work": "sweep"},
                 ["front", "errors_held", "sweep"], title, None, False)]

    # The repeating rule and the limits.

    def _day(self):
        return datetime.fromtimestamp(self.clock.now(), timezone.utc).strftime("%Y-%m-%d")

    def _now_ms(self):
        return int(round(self.clock.now() * 1000))

    def decide(self, key, source=None, *, once=False):
        """The order of every limit, first match wins: a fault not new is a repeat (a line
        at most once a minute, with its count); a new fault whose source's limit is spent, or
        past the day's share, or past the errors sent unread, is held (a line); otherwise an
        error. Gives "error", "held", "held_quiet", ("repeat", count, first sent) or
        "quiet". The record is then held to FAULT_ENTRIES."""
        with self._lock:
            verdict = self._decide(key, source, once=once)
            _held_to_fault_entries(self._record["faults"])
            return verdict

    def _decide(self, key, source, *, once):
        with self._lock:
            now = self._now_ms()
            record = self._record
            self._roll_day(record)
            faults = record["faults"]
            entry = faults.get(key)
            if entry is not None and not self._is_new(entry, now, record):
                entry["last"] = now
                self._dirty = True
                pending = self._repeats.setdefault(key, [0, entry.get("sent") or now])
                pending[0] += 1
                if now - pending[1] >= REPEAT_LINE_S * 1000:
                    count, pending[0], pending[1] = pending[0], 0, now
                    return ("repeat", count, entry.get("first"))
                return "quiet"
            if once and entry is None and \
                    sum(1 for e in faults.values() if e.get("once")) >= ONCE_ENTRIES:
                return "held_quiet"
            first = entry["first"] if entry else now
            held = {"first": first, "last": now, "sent": entry.get("sent") if entry else None,
                    "held": True, "once": once}
            if source is not None and self._source_spent(source):
                faults[key] = held
                self._dirty = True
                if source[0] == "run":
                    self._runs.setdefault(source[1], [0, 0])[1] += 1
                return "held_quiet"
            if not self.record_read and self._unread_sent >= SENTRY_ERRORS_UNREAD:
                faults[key] = held
                self._dirty = True
                return "held_quiet"
            if record["errors_today"] >= SENTRY_ERRORS_PER_DAY:
                faults[key] = held
                self._dirty = True
                return "held"
            faults[key] = {"first": first, "last": now, "sent": now, "held": False,
                           "once": once}
            self._repeats.pop(key, None)
            record["errors_today"] += 1
            if not self.record_read:
                self._unread_sent += 1
            if source is not None:
                self._source_take(source)
            self._dirty = True
            return "error"

    @staticmethod
    def _is_new(entry, now, record):
        if entry.get("held"):
            return True
        if entry.get("once"):
            return False
        last, sent = entry.get("last") or 0, entry.get("sent") or 0
        started = _release_moment(record.get("release_started"))
        return (now - last >= RETAIN_S * 1000 or (started is not None and last < started)
                or now - sent >= RESEND_S * 1000)

    def _source_spent(self, source):
        if source[0] == "run":
            return self._runs.get(source[1], [0, 0])[0] >= SENTRY_ERRORS_PER_RUN
        if source[0] == "connector":
            return self._connectors.get((source[1], self._day()), 0) >= \
                SENTRY_ERRORS_PER_CONNECTOR_DAY
        return False

    def _source_take(self, source):
        if source[0] == "run":
            self._runs.setdefault(source[1], [0, 0])[0] += 1
        elif source[0] == "connector":
            key = (source[1], self._day())
            self._connectors = {k: v for k, v in self._connectors.items() if k[1] == key[1]}
            self._connectors[key] = self._connectors.get(key, 0) + 1

    def _roll_day(self, record):
        day = self._day()
        if record.get("day") != day:
            record["day"], record["errors_today"] = day, 0
            self._dirty = True

    # The record of faults sent.

    def read_record(self):
        """Read the record from the state bucket (before the application is made). A record
        not there is an empty one, read; a bucket that does not answer leaves it unread."""
        if self.bucket is None:
            return False
        try:
            data, marker = self.bucket.get(RECORD_NAME)
        except NotFound:
            with self._lock:
                self.record_read = True
            return True
        except Exception:  # noqa: BLE001 - unread: at most SENTRY_ERRORS_UNREAD errors
            return False
        with self._lock:
            found = _parsed_record(data)
            self._record = _merged(found, self._record) if found else self._record
            self._marker = marker
            self.record_read = True
        return True

    def round(self):
        """The background round: write the record at most once a minute, by the front
        server at work only, conditional on its marker; a refused write is read again and
        merged."""
        if self.newest is not None and not self.newest.working:
            return
        if not self.record_read:
            self.read_record()
        with self._lock:
            started = self._record.get("release_started")
            if _release_of(started) != self.release:
                self._record["release_started"] = f"{self.release}@{self._now_ms()}"
                self._dirty = True
            # A fault quiet past RETAIN_S is new again without its entry: it is let go.
            old = self._now_ms() - RETAIN_S * 1000
            faults = self._record["faults"]
            for key in [k for k, e in faults.items()
                        if not e.get("once") and (e.get("last") or 0) < old]:
                del faults[key]
                self._dirty = True
            now = self.clock.now()
            due = self._last_write is None or now - self._last_write >= RECORD_WRITE_S
            if not (self._dirty and due):
                return
        self.write_record()

    def write_record(self):
        """Write the record now (the round, or an excepthook where no request waits)."""
        if self.bucket is None or not self.writes_record:
            return False
        for _attempt in range(3):
            with self._lock:
                body = json.dumps(self._record, sort_keys=True).encode()
                marker = self._marker
            try:
                if marker is None:
                    if self.record_read:
                        self.bucket.put(RECORD_NAME, body, if_absent=True)
                    else:
                        return False
                else:
                    self.bucket.put(RECORD_NAME, body, if_marker=marker)
                _data, new_marker = self.bucket.get(RECORD_NAME)
            except ConditionFailed:
                try:
                    data, marker = self.bucket.get(RECORD_NAME)
                except Exception:  # noqa: BLE001 - tried again at the next round
                    return False
                with self._lock:
                    found = _parsed_record(data)
                    if found:
                        self._record = _merged(self._record, found)
                    self._marker = marker
                continue
            except Exception:  # noqa: BLE001 - the record waits for the next round
                return False
            with self._lock:
                self._marker = new_marker
                self._dirty = False
                self._last_write = self.clock.now()
            return True
        return False

    # The printer connector's frames.

    def connector_frames(self, trace):
        """The frames of a connector's `trace` kept: each `module:function:line` whose
        `module:function` the connector's own code defines and whose line is a whole number
        under 100,000. The Rust connector's `module:line` is kept when the module is one of its
        own, with the function `unknown`. Gives (frames, dropped)."""
        known = getattr(self.connector, "known_functions", frozenset())
        modules = {name.partition(":")[0] for name in known}
        kept, dropped = [], 0
        if not isinstance(trace, str):
            return kept, dropped
        for frame in trace.split(" > "):
            if frame == "…":
                continue
            module, _, rest = frame.partition(":")
            function, _, line = rest.partition(":")
            if not line and module in modules:
                function, line = "unknown", function
            if (function == "unknown" or f"{module}:{function}" in known) and module in modules and line.isdigit() and int(line) < 100_000:
                kept.append({"file": module, "line": int(line), "function": function})
            else:
                dropped += 1
        return kept, dropped

    def connector_class(self, kind):
        """A connector's exception class kept when Python or the connector's code defines
        it, else `other`."""
        known = getattr(self.connector, "known_classes", frozenset())
        if isinstance(kind, str) and (kind in known or _builtin_exception(kind)):
            return kind
        return "other"


def _builtin_exception(name):
    import builtins

    found = getattr(builtins, name, None)
    return isinstance(found, type) and issubclass(found, BaseException)


def _attribute(value):
    """A log line's attribute as the library takes it: text, a number or a yes or no; a list
    or an object as its JSON."""
    if isinstance(value, (str, bool, int, float)):
        return value
    return json.dumps(value, sort_keys=True, default=str)


def _empty_record(day):
    return {"format": RECORD_FORMAT, "day": day, "errors_today": 0, "release_started": None,
            "faults": {}}


def _parsed_record(data):
    try:
        found = json.loads(data)
    except (ValueError, TypeError):
        return None
    if not isinstance(found, dict) or found.get("format") != RECORD_FORMAT \
            or not isinstance(found.get("faults"), dict):
        return None
    return found


def _held_to_fault_entries(faults):
    """Let entries go, in place, until at most FAULT_ENTRIES that are not `once` remain: held
    ones first, each kind the one seen least recently first."""
    others = [key for key, entry in faults.items() if not entry.get("once")]
    excess = len(others) - FAULT_ENTRIES
    if excess <= 0:
        return
    others.sort(key=lambda key: (not faults[key].get("held"), faults[key].get("last") or 0))
    for key in others[:excess]:
        del faults[key]


def _merged(one, other):
    """Two records as one: the union of faults, the latest moments, the larger count."""
    out = dict(one)
    faults = {k: dict(v) for k, v in one.get("faults", {}).items() if isinstance(v, dict)}
    for key, theirs in other.get("faults", {}).items():
        if not isinstance(theirs, dict):
            continue
        mine = faults.get(key)
        if mine is None:
            faults[key] = dict(theirs)
            continue
        mine["first"] = min(mine.get("first") or 0, theirs.get("first") or 0) or \
            mine.get("first") or theirs.get("first")
        for moment in ("last", "sent"):
            values = [v for v in (mine.get(moment), theirs.get(moment)) if v is not None]
            mine[moment] = max(values) if values else None
        mine["held"] = bool(mine.get("held")) and bool(theirs.get("held"))
        mine["once"] = bool(mine.get("once")) or bool(theirs.get("once"))
    _held_to_fault_entries(faults)
    out["faults"] = faults
    if one.get("day") == other.get("day"):
        out["errors_today"] = max(one.get("errors_today") or 0, other.get("errors_today") or 0)
    elif (other.get("day") or "") > (one.get("day") or ""):
        out["day"], out["errors_today"] = other.get("day"), other.get("errors_today") or 0
    started = [s for s in (one.get("release_started"), other.get("release_started")) if s]
    if started:
        out["release_started"] = max(started, key=lambda s: _release_moment(s) or 0)
    return out


def _release_of(started):
    return started.rpartition("@")[0] if isinstance(started, str) else None


def _release_moment(started):
    if not isinstance(started, str):
        return None
    moment = started.rpartition("@")[2]
    return int(moment) if moment.isdigit() else None


def _process_secrets(settings):
    """The exact value of each secret the process holds, in each form it could be written."""
    from .relaying import key_texts

    values = set()
    for name in ("cookie_key", "cookie_key_previous", "onshape_client_secret"):
        value = getattr(settings, name, None)
        if value:
            values.add(str(value))
    for name in ("relay_key", "relay_key_previous"):
        value = getattr(settings, name, None)
        if value:
            values.update(key_texts(bytes(value)))
    r2 = getattr(settings, "r2", None)
    if r2 is not None:
        values.update(v for v in (r2.access_key_id, r2.secret_access_key) if v)
    dsn = getattr(settings, "sentry_dsn", None)
    if dsn:
        values.add(dsn)
        values.add(dsn_key(dsn))
    return frozenset(v for v in values if v)


def dsn_key(dsn):
    """The key part of a DSN (between its scheme and `@`)."""
    return dsn.split("://", 1)[-1].split("@", 1)[0]


#: The values a thread working for a request outside it holds in hand (`holding`): each a
#: callable giving the values at the moment of an event.
_HELD = threading.local()


class holding:
    """`with sentry.holding(values):` the thread holds in hand what `values()` gives at each
    event, as a request holds its cookie and tokens: for work a request hands to a thread of
    its own (a pick's read, `picks._read_pick`), which carries the user's Onshape tokens
    where no request is in hand."""

    def __init__(self, values):
        self._values = values

    def __enter__(self):
        held = getattr(_HELD, "values", None)
        _HELD.values = [*(held or []), self._values]
        return self

    def __exit__(self, *_exc):
        _HELD.values = _HELD.values[:-1]
        return False


def _held_values():
    values = set()
    for give in getattr(_HELD, "values", None) or []:
        try:
            values.update(str(v) for v in give() if isinstance(v, str) and v)
        except Exception:  # noqa: BLE001 - a holder that cannot say holds nothing back
            pass
    return values


def _request_values():
    """The cookie and `Authorization` values of the request in hand, and the user's Onshape
    tokens it holds; and what the thread holds in hand for a request (`holding`)."""
    from flask import g, has_request_context, request

    if not has_request_context():
        return _held_values()
    values = _held_values()
    header = request.headers.get("Cookie")
    if header:
        values.add(header)
        for part in header.split(";"):
            values.add(part.strip().partition("=")[2])
    for value in request.cookies.values():
        values.add(value)
    auth = request.headers.get("Authorization")
    if auth:
        values.add(auth)
        values.add(auth.partition(" ")[2])
    identity = g.get("penguin_identity")
    tokens = getattr(identity, "tokens", None)
    if isinstance(tokens, dict):
        values.update(str(v) for v in tokens.values() if isinstance(v, str))
    return {v for v in values if v}


def _request_route():
    """The request's route template, or its method and fixed first segment, or `other`; None
    outside a request."""
    from flask import has_request_context, request

    if not has_request_context():
        return None
    rule = request.url_rule
    if rule is not None:
        return rule.rule
    segment = request.path.lstrip("/").split("/", 1)[0]
    if segment in FIXED_PREFIXES:
        return f"{request.method} /{segment}"
    return "other"


def _request_identity():
    from flask import g, has_request_context

    if not has_request_context():
        return None
    return g.get("penguin_identity")


# -- The printer connector's code, read at its packing ---------------------------------------

def connector_names(folder):
    """The `module:function` pairs and class names the connector's package defines, read
    with `ast` from its folder (each `.py` under `penguin_delivery_connector/`)."""
    folder = Path(folder)
    functions, classes = set(), set()
    package = folder / "penguin_delivery_connector"
    for path in sorted(package.rglob("*.py")) if package.is_dir() else ():
        relative = path.relative_to(folder).with_suffix("")
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        module = ".".join(parts)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.add(f"{module}:{node.name}")
            elif isinstance(node, ast.ClassDef):
                classes.add(node.name)
        functions.add(f"{module}:<module>")
    return frozenset(functions), frozenset(classes)


# -- The test send (the plan's decision 7) ---------------------------------------------------

#: A test send's mark: 12 lowercase hexadecimal digits, the run id's form.
MARK = re.compile(r"[0-9a-f]{12}")
#: What the test send plants, each given to the gate and none of which may arrive: a
#: documentation-range address, and a made-up serial number and access code held as values
#: in hand (the DSN's key is the process's own secret). The deploy command's `sentry-test`
#: looks for each, as contracts/examples/sentry-test-planted.json lists them.
PLANTED_ADDRESS = "192.0.2.61"
PLANTED_SERIAL = "0938TESTSERIALQZXW"
PLANTED_ACCESS_CODE = "TESTACCESS61"
#: The longest the test send waits for the library to send.
TEST_FLUSH_S = 10.0


def test_command(argv, *, environ, stdout, stderr, clock=None):
    """`sentry-test --mark M`: one error (fingerprint `[front, test]`) and one line through
    the front server's own gate and library, each ending in M; no record written, no share
    moved. Exit status 0 when both left, 1 when the library dropped one, 2 for an argument or
    a setting refused."""
    import argparse

    from .clock import RealClock
    from .settings import SettingError, Settings

    parser = argparse.ArgumentParser(prog="python -m penguin_front sentry-test",
                                     exit_on_error=False)
    parser.add_argument("--mark", required=True)
    try:
        args = parser.parse_args(argv)
    except (argparse.ArgumentError, SystemExit) as exc:
        print(f"penguin_front sentry-test: {exc}", file=stderr, flush=True)
        return 2
    if not MARK.fullmatch(args.mark or ""):
        print("penguin_front sentry-test: --mark is 12 lowercase hexadecimal digits",
              file=stderr, flush=True)
        return 2
    try:
        settings = Settings.from_environ(environ)
    except SettingError as exc:
        print(f"penguin_front sentry-test: {exc}", file=stderr, flush=True)
        return 2
    if settings.sentry_dsn is None:
        print("penguin_front sentry-test: PENGUIN_SENTRY_DSN is not given, or not of its "
              "form: nothing to send to", file=stderr, flush=True)
        return 2
    said = []
    sender = Sender(settings, clock or RealClock(), release=environ.get(RELEASE_VARIABLE),
                    version=settings.version, say=said.append, writes_record=False)
    init_sdk(settings, release=sender.release, sender=sender)
    planted = (PLANTED_ADDRESS, PLANTED_SERIAL, PLANTED_ACCESS_CODE)
    detail = (f"a test send; planted, none of which may arrive: the DSN's key "
              f"{dsn_key(settings.sentry_dsn)}, the address {PLANTED_ADDRESS}, the serial "
              f"number {PLANTED_SERIAL}, the access code {PLANTED_ACCESS_CODE}")
    try:
        sender.error({"component": "front", "event": "sentry_test", "detail": detail,
                      "printer_serial": PLANTED_SERIAL},
                     ["front", "test"], fit("Sentry test error (front server): ", args.mark,
                                            ""),
                     in_hand=planted, record=False)
        sender.line("container", {"component": "front", "event": "sentry_test",
                                  "how": "test", "detail": detail,
                                  "title": f"Sentry test line (front server): {args.mark}"},
                    in_hand=planted)
        flush(TEST_FLUSH_S)
    finally:
        shutdown()
    for text in said:
        print(text, file=stdout, flush=True)
    if sender.total["sentry_drops"]:
        print(f"sentry-test: not sent: {sender.total['sentry_drops']} dropped, mark "
              f"{args.mark}", file=stdout, flush=True)
        return 1
    print(f"sentry-test: one error and one line sent, mark {args.mark}", file=stdout,
          flush=True)
    return 0


# -- The excepthooks -------------------------------------------------------------------------

def install_hooks(log, sender):
    """The front server's own `sys.excepthook` and `threading.excepthook`: each writes the
    failure line (`unexpected_exit` in the main thread, `thread_failed` in another), whose
    row offers it to the gate, writes the record of faults sent at once, flushes for at most
    `SENTRY_FLUSH_S`. Python's own hook, which would print the exception whole, runs only when
    that line could not be written (reduced_log.py). Gives a callable that puts the previous
    hooks back."""
    previous_sys, previous_thread = sys.excepthook, threading.excepthook

    def on_exit(kind, value, trace):
        if not _failed(log, sender, "unexpected_exit", value, trace):
            previous_sys(kind, value, trace)

    def on_thread(args):
        if args.exc_type is not SystemExit:
            name = args.thread.name if args.thread is not None else "unknown"
            if _failed(log, sender, "thread_failed", args.exc_value, args.exc_traceback,
                       thread=name):
                return
        previous_thread(args)

    sys.excepthook, threading.excepthook = on_exit, on_thread

    def restore():
        sys.excepthook, threading.excepthook = previous_sys, previous_thread

    return restore


def _failed(log, sender, event, value, trace, **more):
    """Write the failure's line; whether it was written."""
    written = False
    try:
        if value is not None and value.__traceback__ is None and trace is not None:
            value = value.with_traceback(trace)
        fields = front_errors.frames_of(value) if value is not None else {}
        text = "".join(traceback.format_exception(value)) if value is not None else ""
        log.write(event, trace=text, **fields, **more)
        written = True
        if sender is not None:
            sender.write_record()
        flush(SENTRY_FLUSH_S)
    except Exception:  # noqa: BLE001 - then Python's own hook says it
        pass
    return written
