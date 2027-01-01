"""The slice service's Sentry sender: the one module of the slice service that imports
`sentry_sdk` (docs/specs/2026-12-15-sentry-design-details.md, contracts/sentry-events.md).

Every line the slice service writes passes `jobs.SafeLog`, on whose hooks a `Sender`
registers (`attach`, from web.create_app): the `prepare` hook puts `incident` on every line
whose row can make a Sentry error (whether or not a limit then holds it back) and adds the
minute's counts to `slice_service_load`; the `after` hook routes the line (`route`). Each
event has a row in ROUTES, which says what the line becomes in Sentry: an error, a log line
of one of the contract's kinds, or nothing.

**The gate** (`Sender._gate`) is the one place an event or a log line is built. It drops the
never fields by name at any depth, takes the contract's attributes of the kind, replaces the
DSN and its key, the values in hand and every IPv4 or IPv6 shape in every string, cuts each
free text at SENTRY_TEXT_CHARS with `cut` true, and calls `decide` (the repeating rule, the
slice job's limit, the day's share) and the line ceilings before anything reaches
`sentry_sdk`. Only `_sdk_send_error` and `_sdk_send_line` call the library, through the
module variables SENDER and LINE_SENDER, which the fast suite replaces with `list.append`
(the fake sender).

The gate runs holding the pool's lock (the pool writes its lines under it): it never calls
back into the pool and never reads or writes a file. The records in `<work>/sentry/` are
written by the load line's thread (`sent.json`, at most once a minute), by a short thread of
their own (`running.json`, at each slice job's start and end), at start, at the stop, at a
failure at start and in the excepthooks.

With no DSN the gate, the records, the ceilings and the counts run all the same; only the
library sends nothing, since it is never started.
"""
import ipaddress
import json
import os
import re
import secrets
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import sentry_sdk
from sentry_sdk import logger as sentry_logger
from sentry_sdk.transport import HttpTransport

from . import errors, limits

COMPONENT = "slice"
SENDER_NAME = "slice service"          # the sender as titles name it
RELEASE_ENV = "PENGUIN_RELEASE_COMMIT"

# The limits (details, "A fault sent once" and "Long work"); constants, changed by pull request.
SENTRY_ERRORS_PER_DAY = 10             # the slice service's share of errors a UTC day
REPEAT_LINE_S = 60                     # a repeat line at most once a minute a fault
RETAIN_S = 7 * 86_400                  # a fault quiet this long is new again
RESEND_S = 7 * 86_400                  # a fault still standing this long after it was sent is new again
ONCE_ENTRIES = 200                     # the most `once` entries a record holds
SLICE_RUN_LINES_PER_DAY = 4_000        # start and finish lines
SLICE_PROGRESS_LINES_PER_DAY = 17_280  # progress lines: one slice all day at 5 s
SLICE_OTHER_LINES_PER_DAY = 1_000      # user failures, routine answers, early warnings, repeats, container
CEILINGS = {"run": ("SLICE_RUN_LINES_PER_DAY", SLICE_RUN_LINES_PER_DAY),
            "progress": ("SLICE_PROGRESS_LINES_PER_DAY", SLICE_PROGRESS_LINES_PER_DAY),
            "other": ("SLICE_OTHER_LINES_PER_DAY", SLICE_OTHER_LINES_PER_DAY)}
SENTRY_TEXT_CHARS = 8_192              # a free text is cut here, with `cut` true
SENTRY_FLUSH_S = 1.0                   # the one flush: at the stop, at exit, at a failure at start
TEST_FLUSH_S = 10.0                    # sentry-test's flush: a command run by hand, which must prove delivery
RECORD_EVERY_S = 60                    # sent.json, at most once a minute, from the load line's thread
SAY_EVERY_S = 60                       # a printed fault of the router's, at most once a minute
MEMORY_HIGH_SHARE = 0.75               # memory-high: the load line past this share of the cgroup's limit
TITLE_MOST = 99                        # a title is under 100 characters
CGROUP_MEMORY_MAX = Path("/sys/fs/cgroup/memory.max")
PACIFIC = ZoneInfo("America/Los_Angeles")
RECORD_DIR, SENT_FILE, RUNNING_FILE = "sentry", "sent.json", "running.json"
REMOVED, ADDRESS = "[removed]", "[address]"

# The contract's names (contracts/examples/sentry-events.json), the only attributes a line or
# an error carries; tests/test_sentry_events_contract.py holds them to the example both ways.
COMMON = ("component", "code_or_event", "subject", "release", "version", "user_key", "user_name", "group",
          "serial_end", "cut")
ERROR_ONLY = ("incident", "title")
LINE_ONLY = ("kind",)
TAGS = ("component", "code_or_event", "subject", "release", "incident")
KINDS = ("error", "user_failure", "routine", "container", "run", "early_warning", "repeat")
KIND_ATTRIBUTES = {
    "error": ("code", "error_kind", "exception_class", "exception_message", "frames", "detail", "error_detail", "why",
              "route", "method", "status", "job", "run", "work", "printer", "printer_name", "connector",
              "connector_name", "model", "field", "held", "count", "since", "reason", "what", "step", "calls_left",
              "reduced", "codes", "exit_code", "signal", "step_name", "setting", "previous_process", "jobs",
              "orca_reason", "failed_stage", "thread", "limit_s", "stale_boot", "stale_version", "refreshed_at",
              "seen_at", "marked"),
    "user_failure": ("code", "error_kind", "detail", "error_detail", "route", "method", "status", "job", "what",
                     "step", "printer", "printer_name"),
    "routine": ("code", "route", "method", "status", "job"),
    "container": ("boot", "process", "memory_limit_mb", "cpus", "stood_down", "cut", "how", "work", "since", "limit_s"),
    "run": ("event", "run", "job", "work", "outcome", "duration_s", "errors_sent", "sentry_drops", "lines_held"),
    "early_warning": ("warning", "share", "limit", "model", "field", "connector", "printer", "event",
                      "bytes_today", "count", "run", "p90_s", "memory_bytes", "duration_s", "reason", "detail"),
    "repeat": ("fingerprint", "count", "first_sent"),
}
RUN_FIGURES = {"slice_job": (
    "part_count", "instance_count", "parts_bytes", "plate_bytes", "printer_profile", "nozzle_flow", "filament",
    "process", "override_count", "supports", "ahead", "time_limit_s", "memory_ceiling_mb", "expected_s",
    "estimated_peak_mb", "stage", "fraction", "stage_s", "elapsed_s", "memory_kb", "peak_rss_kb", "memory_share",
    "cancel_reason", "error_code", "error_kind", "error_detail", "failed_stage", "orca_reason", "orca_sentence",
    "exit_code", "signal", "waited_s", "orca_wall_s", "orca_cpu_s", "time_share", "memory_note", "stop_note",
    "sliced_bytes", "file_discarded")}
WARNINGS = ("slice-near-limit", "slice-queue-full", "memory-high")
LEVELS = {"user_failure": "warn", "routine": "info", "container": "info", "run": "info", "early_warning": "warn",
          "repeat": "info"}

# The never fields, dropped by name at any depth (details, "What never goes to Sentry"): part
# and instance names, geometry and file contents, secrets, headers and query strings, whole
# serial numbers and addresses. Inside an exception's `frames` (file, line, function, from
# errors.frames_of) `file` is a source file's name, not a sliced file's, and is kept.
NEVER = frozenset({
    "parts", "instances", "part", "instance", "other_instance", "missing_parts", "name", "file", "picks",
    "where", "body", "size_mm", "volume_mm3", "triangles", "sha256",
    "access_code", "code", "token", "cookie", "authorization", "code_hash", "token_key", "headers", "query",
    "query_string",
    "serial", "printer_serial", "serial_mark", "printer_message",
    "address", "printer_address", "from", "to", "address_now", "address_then", "client", "x-real-ip",
})
# Free text, cut at SENTRY_TEXT_CHARS (every string is replaced in; these are the long ones).
# The placement codes (the plan's decision 22): a part that does not fit, or parts too close,
# are the user's situation; their lines carry the code and the figures, never these texts,
# which name the part or the instances.
PLACEMENT_CODES = ("slice.part_too_large", "slice.placement_off_plate", "slice.placement_too_tall",
                   "slice.placement_too_close", "slice.orca_too_close", "slice.crosses_edge", "slice.left_off_plate",
                   "slice.rests_on_an_edge")
PLACEMENT_TEXTS = ("error_detail", "orca_reason", "orca_sentence", "detail", "message")
# The four answers of ordinary work: after a restart, two front servers at a deploy.
ROUTINE_CODES = ("slice.unknown_job", "slice.not_ready", "slice.file_gone", "slice.bad_request")

# `subject`, never free text: the route's template, the method and a fixed prefix, or `other`.
SUBJECT_PATTERNS = (
    (re.compile(r"/parts"), "/parts"),
    (re.compile(r"/slices"), "/slices"),
    (re.compile(r"/slices/[^/]+"), "/slices/<job>"),
    (re.compile(r"/slices/[^/]+/events"), "/slices/<job>/events"),
    (re.compile(r"/slices/[^/]+/file"), "/slices/<job>/file"),
    (re.compile(r"/slices/[^/]+/summary"), "/slices/<job>/summary"),
    (re.compile(r"/settings-table"), "/settings-table"),
    (re.compile(r"/log"), "/log"),
    (re.compile(r"/health"), "/health"),
)
FIXED_PREFIXES = ("parts", "slices", "settings-table", "log", "health")
METHODS = ("GET", "POST", "DELETE", "PUT", "PATCH", "HEAD", "OPTIONS")
# The background work an error's title names, by its event.
WORK_TITLES = {"slice_http_error": "Request", "http_server_message": "Web server", "slice_sweeper_error": "Sweep",
               "slice_cleanup_error": "Cleanup", "slice_file_delete_error": "Sliced file not deleted",
               "slice_service_orca_not_gone": "Stop", "slice_service_lines_not_gathered": "Stop",
               "unexpected_exit": "Slice service", "thread_failed": "Thread"}

# The address rule, the same in the three senders and held by the shared table
# contracts/examples/sentry-addresses.json: an IPv4 address is four dotted numbers up to 255
# that are not part of a longer dotted run of numbers (a letter or a full stop beside it does
# not save it); an IPv6 address is a valid one, its zone with it, standing apart from words.
_IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])(?!\.[0-9])")
_IPV6 = re.compile(r"(?<![\w:])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?:\.[0-9]{1,3}){0,3}"
                   r"(?:%[0-9A-Za-z_-]+)?(?![\w:])")
_SETTING = re.compile(r"PENGUIN_[A-Z0-9_]+")


def _now_ms(seconds):
    return int(round(seconds * 1000))


def _day(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d")


def pacific(seconds, now):
    """A moment as a title shows it, in Pacific time: `HH:MM` on the same day as `now`,
    `Ddd MM-DD HH:MM` otherwise."""
    moment, today = (datetime.fromtimestamp(s, timezone.utc).astimezone(PACIFIC) for s in (seconds, now))
    return moment.strftime("%H:%M") if moment.date() == today.date() else moment.strftime("%a %m-%d %H:%M")


def short_title(text):
    """A title held under 100 characters: a longer one is cut before its closing `(<sender>)`,
    which stays."""
    if len(text) <= TITLE_MOST:
        return text
    sender = re.search(r" \([^()]*\)$", text)
    tail = sender.group(0) if sender else ""
    return text[:TITLE_MOST - len(tail) - 1] + "…" + tail


# -- The drops the library reports ---------------------------------------------------------

_drops = 0
_drops_lock = threading.Lock()


def drops():
    """Every event or line this process's sends dropped: refused, failed, held back by the
    library, or a sender that raised."""
    with _drops_lock:
        return _drops


def _dropped(reason, category):
    global _drops
    with _drops_lock:
        _drops += 1
    print(f"sentry: not sent: {reason} ({category})", file=sys.stderr, flush=True)


class _CountingTransport(HttpTransport):
    """The library's transport, counting and printing every error and log line it loses: a
    failed send, a full queue, a rate limit, a 429."""

    _loss = None

    def _handle_request_error(self, envelope, loss_reason="network", record_reason="network_error"):
        self._loss = loss_reason
        try:
            super()._handle_request_error(envelope, loss_reason, record_reason)
        finally:
            self._loss = None

    def on_dropped_event(self, reason):
        if reason == "status_429":
            _dropped(reason, "error")

    def record_lost_event(self, reason, data_category=None, item=None, *, quantity=1):
        category = item.data_category if item is not None else data_category
        if category in ("error", "log_item"):
            _dropped(self._loss or reason, category)
        super().record_lost_event(reason, data_category, item, quantity=quantity)


# -- The library ---------------------------------------------------------------------------

# The keys of the allowed envelope (details, "The allowed envelope").
EVENT_KEYS = ("event_id", "timestamp", "platform", "level", "release", "environment", "message", "exception",
              "tags", "fingerprint", "user", "contexts", "extra")
FRAME_KEYS = ("filename", "lineno", "function", "in_app")
LOG_KEYS = ("severity_text", "severity_number", "body", "attributes", "time_unix_nano", "trace_id", "span_id")
SENT_ATTRIBUTES = frozenset(COMMON + ERROR_ONLY + LINE_ONLY + tuple(a for names in KIND_ATTRIBUTES.values() for a in names)
                            + RUN_FIGURES["slice_job"])

_secrets_in_hand = ()          # the DSN and its key, for the library's own callbacks


def before_send(event, hint=None):
    """Only the allowed envelope's keys, at every depth the library adds them."""
    kept = {key: event[key] for key in EVENT_KEYS if key in event}
    if "contexts" in kept:
        kept["contexts"] = {k: v for k, v in kept["contexts"].items() if k in ("runtime", "trace")}
    if "user" in kept:
        kept["user"] = {k: v for k, v in kept["user"].items() if k in ("id", "username")}
    if "exception" in kept:
        values = []
        for value in kept["exception"].get("values") or []:
            item = {k: value[k] for k in ("type", "value") if k in value}
            frames = ((value.get("stacktrace") or {}).get("frames")) or []
            if frames:
                item["stacktrace"] = {"frames": [{k: f[k] for k in FRAME_KEYS if k in f} for f in frames]}
            values.append(item)
        kept["exception"] = {"values": values}
    return replaced(kept, _secrets_in_hand)[0]


def before_send_log(log, hint=None):
    """The seven keys the batcher needs, every `sentry.*` attribute the library adds, and of
    the others only the contract's, after the replacement."""
    kept = {key: log.get(key) for key in LOG_KEYS}
    attributes = {}
    for key, value in (log.get("attributes") or {}).items():
        if key.startswith("sentry."):
            attributes[key] = value
        elif key in SENT_ATTRIBUTES:
            attributes[key] = replaced(value, _secrets_in_hand)[0]
    kept["attributes"] = attributes
    kept["body"] = replaced(kept["body"], _secrets_in_hand)[0] if isinstance(kept["body"], str) else kept["body"]
    return kept


def init_sdk(dsn, release, *, required=False, log_flush_s=limits.DEFAULT_SENTRY_LOG_FLUSH_S, transport=None):
    """Start the library bare: no integration captures anything by itself, the atexit one
    alone with no wait of its own (the one flush is the stop's). Returns its guard."""
    from sentry_sdk.integrations.atexit import AtexitIntegration
    global _secrets_in_hand
    _secrets_in_hand = dsn_secrets(dsn)
    # No personal data: the library's default when `send_default_pii` is not passed, which
    # 2.78.0 marks deprecated; the allowed envelope (before_send) keeps none in any case.
    guard = sentry_sdk.init(
        dsn=dsn, release=release, environment="production" if required else "development",
        include_local_variables=False, include_source_context=False, server_name="", attach_stacktrace=False,
        enable_logs=True, before_send=before_send, before_send_log=before_send_log,
        default_integrations=False, auto_enabling_integrations=False, integrations=[AtexitIntegration()],
        shutdown_timeout=0, transport=transport or _CountingTransport)
    batcher = sentry_sdk.get_client().log_batcher
    if batcher is not None:
        batcher.FLUSH_WAIT_TIME = log_flush_s
    return guard


_flush_lock = threading.Lock()


def flush(seconds=SENTRY_FLUSH_S):
    """Hand what the library holds to Sentry, waiting `seconds` at most; one flush at a time,
    and the wait for one under way counts toward these seconds."""
    deadline = time.monotonic() + seconds
    if not _flush_lock.acquire(timeout=max(0.0, seconds)):
        return
    try:
        sentry_sdk.flush(timeout=max(0.0, deadline - time.monotonic()))
    finally:
        _flush_lock.release()


def _sdk_send_error(event):
    sentry_sdk.capture_event(event)


def _sdk_send_line(line):
    send = sentry_logger.warning if line["level"] == "warn" else sentry_logger.info
    send(line["body"], attributes=line["attributes"])


# Every error goes through SENDER and every log line through LINE_SENDER; the fast suite
# replaces both (fixtures `sentry_sent` and `sentry_lines`).
SENDER = _sdk_send_error
LINE_SENDER = _sdk_send_line


def dsn_secrets(dsn):
    """The DSN and its key part, the slice service's secrets."""
    if not dsn:
        return ()
    key = re.match(r"https?://([^@/]+)@", dsn)
    return tuple(v for v in (dsn, key.group(1) if key else None) if v)


# -- The gate's replacement ----------------------------------------------------------------

def _replace_text(text, in_hand):
    count = 0
    for value in in_hand:
        if value and value in text:
            count += text.count(value)
            text = text.replace(value, REMOVED)
    text, found = replace_addresses(text)
    return text, count + found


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


def replaced(value, in_hand=()):
    """(`value` with every string replaced in, how many replacements): each exact value of
    `in_hand` by [removed], then every IPv6 and IPv4 shape by [address]."""
    if isinstance(value, str):
        return _replace_text(value, in_hand)
    if isinstance(value, dict):
        out, total = {}, 0
        for key, item in value.items():
            key, n_key = replaced(key, in_hand) if isinstance(key, str) else (key, 0)
            item, n_item = replaced(item, in_hand)
            out[key], total = item, total + n_key + n_item
        return out, total
    if isinstance(value, (list, tuple)):
        out, total = [], 0
        for item in value:
            item, n = replaced(item, in_hand)
            out.append(item)
            total += n
        return out, total
    return value, 0


def _frame(item):
    """One frame of `frames` (errors.frames_of): its file, line and function, nothing else."""
    return {k: v for k, v in item.items() if k in ("file", "line", "function")} if isinstance(item, dict) else None


def without_never(value):
    """`value` without the never fields, at any depth."""
    if isinstance(value, dict):
        return {key: ([_frame(f) for f in item] if key == "frames" and isinstance(item, list)
                      else without_never(item))
                for key, item in value.items() if key not in NEVER}
    if isinstance(value, (list, tuple)):
        return [without_never(item) for item in value]
    return value


def cut(value):
    """(`value` with each string cut at SENTRY_TEXT_CHARS, whether one was cut)."""
    if isinstance(value, str):
        return (value[:SENTRY_TEXT_CHARS], True) if len(value) > SENTRY_TEXT_CHARS else (value, False)
    if isinstance(value, dict):
        out, any_cut = {}, False
        for key, item in value.items():
            out[key], was = cut(item)
            any_cut = any_cut or was
        return out, any_cut
    if isinstance(value, (list, tuple)):
        pairs = [cut(item) for item in value]
        return [p[0] for p in pairs], any(p[1] for p in pairs)
    return value, False


# -- The rows ------------------------------------------------------------------------------

def subject_of(line):
    """The line's subject from the fixed set: a request's method and route template, a fixed
    prefix, `other`, or the work's name."""
    event = line.get("event")
    if event == "part_upload":
        return "POST /parts"
    if event == "slice_job":
        return "POST /slices" if line.get("state") == "refused" else "slice_job"
    path = line.get("path")
    if isinstance(path, str):
        method = line.get("method") if line.get("method") in METHODS else None
        template = next((t for pattern, t in SUBJECT_PATTERNS if pattern.fullmatch(path)), None)
        if template is None:
            first = path.strip("/").split("/")[0]
            template = f"/{first}/…" if first in FIXED_PREFIXES else "other"
        return f"{method} {template}" if method and template != "other" else template
    return event if isinstance(event, str) else "other"


def error_kind(code):
    """`service` or `user`: the kind of a slice service code (errors.SERVICE_CODES); a code
    missing from the table is the service's."""
    if code == "slice.part_missing":
        return "user"            # the line cannot tell; with missing_parts, the usual case, the user can act on it
    return "service" if code in errors.SERVICE_CODES or code not in errors.CODES else "user"


def _view(line):
    """The line's fields under the contract's names (an error code is `code`, an HTTP status
    `status`), the line's own names kept beside them."""
    view = dict(line)
    if "error_code" in line:
        view.setdefault("code", line["error_code"])
        view["error_kind"] = error_kind(line["error_code"]) if line["error_code"] else None
    if "http_status" in line:
        view.setdefault("status", line["http_status"])
    if line.get("path") is not None:
        view.setdefault("route", subject_of(line))
    return view


def _error(line, title, fingerprint, source=None, once=False, **extra):
    return {"kind": "error", "title": title, "fingerprint": fingerprint, "source": source, "once": once,
            "fields": {**_view(line), **extra}}


def _line(kind, line, ceiling="other", level=None, standing=None, body=None, **extra):
    """A log line of `kind`. `standing` names an early warning, sent once while it stands."""
    return {"kind": kind, "level": level or LEVELS[kind], "ceiling": ceiling, "standing": standing, "body": body,
            "fields": {**_view(line), **extra}}


def _warning(line, warning, standing=None, **figures):
    return _line("early_warning", line, standing=standing or warning, warning=warning, event="early_warning",
                 **figures)


def _unexpected(line, component_name=SENDER_NAME):
    """The error of an exception on the line, in the unexpected failure's form; None when the
    line carries no exception's fields."""
    cls = line.get("exception_class")
    if not cls:
        return None
    frames = line.get("frames") or [{}]
    top = frames[-1]
    function, file = top.get("function", "?"), top.get("file", "?")
    return _error(line, f"Unexpected failure: {cls} in {function} ({component_name})",
                  [COMPONENT, cls, file, function])


def _background(line):
    """A fault of background work, or an exception's; within its slice job's limit when the
    line names one (one error for one slice job)."""
    event = line["event"]
    error = _unexpected(line) or _error(line, f"{WORK_TITLES.get(event, event)} failed: {event} ({SENDER_NAME})",
                                        [COMPONENT, event, subject_of(line)])
    if line.get("job"):
        error["source"] = ("job", line["job"])
    return error


def _refusal(line, what):
    """A refusal (slice_job refused, part_upload refused, slice_http_refused), by its code."""
    code = line.get("error_code")
    if not code:
        return []
    if code in ROUTINE_CODES:
        return [_line("routine", line)]
    if error_kind(code) == "service":
        return [_unexpected(line) if code == "slice.unexpected" and line.get("exception_class") else
                _error(line, f"{what} failed inside the service: {code} ({SENDER_NAME})",
                       [COMPONENT, code, subject_of(line)])]
    if not line.get("user_key"):
        return []
    out = [_placement(_line("user_failure", line))]
    if line.get("event") == "part_upload":
        # A refused upload's detail may quote the upload's first bytes (an HTML page, a note:
        # mesh._not_binary), and a request body never goes; the code says what was wrong.
        out[0]["fields"].pop("error_detail", None)
    if code == "slice.busy":
        out.append(_warning(line, "slice-queue-full"))
    return out


def _placement(output):
    """A placement failure's line without the texts that name the part (decision 22)."""
    if output["fields"].get("code") in PLACEMENT_CODES or output["fields"].get("error_code") in PLACEMENT_CODES:
        for key in PLACEMENT_TEXTS:
            output["fields"].pop(key, None)
    return output


_OUTCOMES = {"done": "ok", "failed": "failed", "cancelled": "stopped"}


def _slice_job(line):
    state, job = line.get("state"), line.get("job")
    run = {"run": job, "job": job, "work": "slice_job"}
    if state == "refused":
        return _refusal(line, "Request")
    if state == "queued":
        return [_line("run", line, ceiling="run", **run, event="start")]
    if state in _OUTCOMES:
        duration = sum(v for v in (line.get("waited_s"), line.get("wall_s")) if isinstance(v, (int, float)))
        out = [_placement(_line("run", line, ceiling="run", **run, event="finish", outcome=_OUTCOMES[state],
                                duration_s=round(duration, 3)))]
        code = line.get("error_code")
        if state == "failed" and code and error_kind(code) == "service":
            out.append(_error(line, f"Slice job failed inside the service: {code} ({SENDER_NAME})",
                              [COMPONENT, code], source=("job", job)))
        return out
    return []          # running (its progress lines are slice_job_progress), cancelling, file_deleted, expired


def _progress(line):
    job = line.get("job")
    return [_line("run", line, ceiling="progress", run=job, job=job, work="slice_job", event="progress",
                  outcome="running")]


def _part_upload(line):
    return _refusal(line, "Upload") if line.get("state") == "refused" else []


def _http_refused(line):
    return _refusal(line, "Request")


def _http_server_message(line):
    return [_background(line)] if line.get("traceback") or line.get("exception_class") else []


def _near_limit(line):
    return [_warning(line, "slice-near-limit", standing=f"slice-near-limit:{line.get('limit')}",
                     limit=line.get("bound"))]


def _container(line):
    return [_line("container", line)]


def _container_warning(line):
    return [_line("container", line, level="warn")]


def _restarted(line):
    since = line.get("refreshed_at")
    seen = pacific(since / 1000, line.get("now_s", time.time())) if isinstance(since, (int, float)) else "unknown"
    return [_error(line, f"Slice service restarted without a stop: not seen since {seen} ({SENDER_NAME})",
                   [COMPONENT, "restarted_without_stop"], since=since)]


def _start_failed(line):
    """A failure at start: a setting refused (named by `setting`), or the start-up slice failed
    (`what` "start_slice", with the error code and Orca's reason)."""
    what = line.get("setting") or line.get("what") or "start"
    return [_error(line, f"Slice service failed at start: {what} ({SENDER_NAME})", [COMPONENT, "start_failed", what])]


def _load(line):
    return []          # memory-high is the Sender's: it needs the cgroup's limit (Sender._memory_high)


def _nothing(line):
    return []


# Every event the slice service writes, and what it becomes in Sentry (details, "The slice
# service's rows"). tests/test_sentry_routes.py reads penguin_slice for every literal event
# and fails on one with no row here.
ROUTES = {
    "slice_job": _slice_job,
    "slice_job_progress": _progress,
    "part_upload": _part_upload,
    "slice_http_refused": _http_refused,
    "slice_http_error": lambda line: [_background(line)],
    "http_server_message": _http_server_message,
    "slice_sweeper_error": lambda line: [_background(line)],
    "slice_cleanup_error": lambda line: [_background(line)],
    "slice_file_delete_error": lambda line: [_background(line)],
    "slice_service_orca_not_gone": lambda line: [_background(line)],
    "slice_service_lines_not_gathered": lambda line: [_background(line)],
    "unexpected_exit": lambda line: [_background(line)],
    "thread_failed": lambda line: [_background(line)],
    "slice_service_restarted": _restarted,
    "slice_service_start_failed": _start_failed,
    "slice_service_start_slice": _container,
    "slice_near_limit": _near_limit,
    "slice_service_load": _load,
    "slice_service_started": _container,
    "slice_service_stopping": _container,
    "slice_service_stopped": _container,
    "slice_service_answers_cut": _container_warning,
    "running_record_unreadable": _container_warning,
    "slice_repeat": _nothing,
    # The profiles' routes (profile_routes.py): a check's problems and a catalog filament's
    # values are answers a user acts on, never the service's failure; a refusal of another form
    # writes its own line.
    "profiles_check": _nothing,
    "filament_values": _nothing,
    "sentry_test": _nothing,          # sentry-test's own line, built by send_test and never logged
}


def outputs_of(line):
    """What the line becomes in Sentry, before any limit: a list of errors and lines. None
    for an event with no row."""
    row = ROUTES.get(line.get("event"))
    return None if row is None else row(line)


def memory_limit_kb(path=None):
    """The slice container's memory limit from its cgroup (`memory.max`), in kB; None when
    unreadable or `max`."""
    try:
        raw = Path(path or CGROUP_MEMORY_MAX).read_text().strip()
    except OSError:
        return None
    return int(raw) // 1024 if raw.isdigit() and int(raw) > 0 else None


def _write_json(path, document):
    """Write `document` to `path` whole: a temporary file beside it, then a rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    temporary.write_text(json.dumps(document))
    os.replace(temporary, path)


def _read_json(path):
    """The document at `path`: None when absent, raises ValueError or OSError when unreadable."""
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    document = json.loads(text)
    if not isinstance(document, dict) or document.get("format") != 1:
        raise ValueError("not a record of format 1")
    return document


# -- The sender ----------------------------------------------------------------------------

class Sender:
    """One slice service process's sender: its gate, its record of faults sent
    (`<work>/sentry/sent.json`), its record of running (`<work>/sentry/running.json`), its
    ceilings and its counts. `clock` is the wall clock in seconds; `release` the 40-character
    commit (PENGUIN_RELEASE_COMMIT), `version` the service's (PENGUIN_VERSION)."""

    def __init__(self, work_dir, settings=None, *, release=None, version=None, clock=time.time,
                 memory_limit=None, test=False, running_record=True):
        self.work_dir = Path(work_dir)
        self.settings = settings or limits.SentrySettings(None, False, False, limits.DEFAULT_SENTRY_LOG_FLUSH_S,
                                                          limits.DEFAULT_SENTRY_PROGRESS_S)
        self.release, self.version, self.clock = release, version, clock
        self.in_hand = dsn_secrets(self.settings.dsn)
        self.memory_limit = memory_limit_kb() if memory_limit is None else memory_limit
        self.test = test                      # sentry-test's: no record, no limit
        # The record of running is the process's (serve's sender): an app made without one
        # (create_app alone, as the suite makes it) reads and writes none.
        self.running_record = running_record and not test
        # Three switches for the planted-values test alone, to see it fail for each protection:
        # the replacement off, the never fields kept, and every field of a line passed rather
        # than the contract's attributes alone.
        self.replace = True
        self.drop_never = True
        self.contract_only = True
        self._lock = threading.RLock()
        self.log = None
        self.process = None
        self.counts = {"route_faults": 0, "lines_held": 0, "values_replaced": 0, "unrouted": 0}
        self._minute = {"sentry_drops": drops(), "route_faults": 0, "lines_held": 0}
        self._lines_today = {}                # (day, ceiling) -> lines
        self._said = {}                       # a printed message -> when
        self._repeats = {}                    # fault key -> (last repeat line moment, count since)
        self._job_errors = {}                 # job -> day, for the slice job's limit of one error
        self._held_said = None                # the day the `held` error was sent
        self._jobs = []                       # job ids waiting or running
        self._dirty = False
        self._written_at = None
        self._running_writer = None
        self._running_wanted = threading.Event()
        self.running_writes = 0
        self._started_at = _now_ms(clock())
        self._record = self._read_record()

    # -- the records ----------------------------------------------------------------------

    @property
    def sent_path(self):
        return self.work_dir / RECORD_DIR / SENT_FILE

    @property
    def running_path(self):
        return self.work_dir / RECORD_DIR / RUNNING_FILE

    def _read_record(self):
        now = self.clock()
        try:
            record = _read_json(self.sent_path)
        except (OSError, ValueError):
            record = None
        if record is None or not isinstance(record.get("faults"), dict):
            record = {"format": 1, "day": _day(now), "errors_today": 0, "release_started": None, "faults": {}}
        started = record.get("release_started") or ""
        if started.split("@")[0] != (self.release or ""):
            record["release_started"] = f"{self.release or ''}@{_now_ms(now)}"
            self._dirty = True
        return record

    def _release_started_ms(self):
        try:
            return int(str(self._record.get("release_started", "")).rsplit("@", 1)[1])
        except (IndexError, ValueError):
            return 0

    def write_record(self, force=False):
        """Write sent.json when it changed: at most once a minute, or at once with `force`
        (an excepthook, a failure at start, the stop). Never on a request's thread."""
        if self.test:
            return
        with self._lock:
            now = self.clock()
            if not self._dirty or (not force and self._written_at is not None
                                   and now - self._written_at < RECORD_EVERY_S):
                return
            document = json.loads(json.dumps(self._record))
            self._dirty, self._written_at = False, now
        try:
            _write_json(self.sent_path, document)
        except OSError as exc:
            with self._lock:
                self._dirty = True
            self._say(f"sentry: record not written: {type(exc).__name__}")

    def _running_document(self, stopped_at=None):
        with self._lock:
            return {"format": 1, "process": self.process, "release": self.release,
                    "started_at": self._started_at, "refreshed_at": _now_ms(self.clock()),
                    "jobs": list(self._jobs), "stopped_at": stopped_at}

    def write_running(self, stopped_at=None):
        if not self.running_record:
            return
        try:
            _write_json(self.running_path, self._running_document(stopped_at))
        except OSError as exc:
            self._say(f"sentry: record of running not written: {type(exc).__name__}")
        with self._lock:
            self.running_writes += 1

    def _want_running_written(self):
        """Under the pool's lock, at a slice job's start or end: running.json is written by a
        short thread of its own, never here."""
        if not self.running_record:
            return
        self._running_wanted.set()
        if self._running_writer is None or not self._running_writer.is_alive():
            self._running_writer = threading.Thread(target=self._write_running_while_wanted,
                                                    name="slice-sentry-records", daemon=True)
            self._running_writer.start()

    def _write_running_while_wanted(self):
        while self._running_wanted.is_set():
            self._running_wanted.clear()
            self.write_running()

    def wait_records(self, seconds=10):
        """Wait for the record of running's thread to finish (for tests and the stop)."""
        writer = self._running_writer
        if writer is not None:
            writer.join(seconds)

    def start(self, log, process=None):
        """At start, `log` the slice service's SafeLog: register on its hooks, read the record
        of running a previous process left (one error when it was never stopped; a line when
        it cannot be read), and write this process's."""
        self.attach(log)
        self.process = process
        self._started_at = _now_ms(self.clock())
        if not self.running_record:
            return
        try:
            previous = _read_json(self.running_path)
        except (OSError, ValueError) as exc:
            previous = None
            log({"event": "running_record_unreadable", "error": f"{type(exc).__name__}: {exc}"[:200]})
        if previous is not None and previous.get("stopped_at") is None:
            jobs = previous.get("jobs") if isinstance(previous.get("jobs"), list) else []
            log({"event": "slice_service_restarted", "previous_process": previous.get("process"),
                 "previous_release": previous.get("release"), "refreshed_at": previous.get("refreshed_at"),
                 "jobs": [str(job)[:40] for job in jobs][:50], "now_s": self.clock()})
        self.write_running()

    def stopped(self):
        """After slice_service_stopped: the record of running says so, and the record of
        faults sent is written."""
        self.wait_records()
        self.write_running(stopped_at=_now_ms(self.clock()))
        self.write_record(force=True)

    # -- the hooks ------------------------------------------------------------------------

    def attach(self, log):
        self.log = log
        log.prepare.append(self.prepare)
        log.after.append(self.after)

    def prepare(self, entry):
        """Before the sink: `incident` on a line whose row can make an error; the minute's
        counts on the load line."""
        try:
            outputs = outputs_of(entry) or []
        except Exception:      # noqa: BLE001 - the router's fault is counted in route()
            outputs = []
        if any(o["kind"] == "error" for o in outputs) and "incident" not in entry:
            entry["incident"] = secrets.token_hex(6)
        if entry.get("event") == "slice_service_load":
            with self._lock:
                now = {"sentry_drops": drops(), "route_faults": self.counts["route_faults"],
                       "lines_held": self.counts["lines_held"]}
                entry.update({key: now[key] - self._minute[key] for key in now})
                self._minute = now

    def after(self, entry):
        """After the sink: the line routed; the slice jobs waiting or running followed; on the
        load line's thread, the records written and memory-high read."""
        self.route(entry)
        event = entry.get("event")
        if event == "slice_job":
            self._follow_job(entry)
        elif event == "slice_service_load":
            self.write_record()
            self.write_running()
        elif event == "slice_service_stopped":
            self.stopped()

    def _follow_job(self, entry):
        state, job = entry.get("state"), entry.get("job")
        with self._lock:
            if state == "queued" and job not in self._jobs:
                self._jobs.append(job)
            elif state in _OUTCOMES and job in self._jobs:
                self._jobs.remove(job)
            else:
                return
        self._want_running_written()

    # -- routing --------------------------------------------------------------------------

    def route(self, line):
        """Route one line; never raises into a write."""
        try:
            # The never fields go before the rows read the line: a field the rows build (an
            # error code as `code`) is the contract's, never the line's own field of that name.
            line = without_never(line) if self.drop_never else line
            outputs = outputs_of(line)
            if outputs is None:
                with self._lock:
                    self.counts["unrouted"] += 1
                return
            if line.get("event") == "slice_service_load":
                outputs = self._memory_high(line)
            for output in outputs:
                self._send(output, line)
        except Exception as exc:      # noqa: BLE001 - the gate's own fault changes no answer
            with self._lock:
                self.counts["route_faults"] += 1
            self._say(f"sentry: not sent: {type(exc).__name__} building {line.get('event')}",
                      key="route_fault")

    def _memory_high(self, line):
        held, limit = line.get("memory_kb"), self.memory_limit
        if not isinstance(held, (int, float)) or not limit or held < MEMORY_HIGH_SHARE * limit:
            return []
        return [_warning(line, "memory-high", share=round(held / limit, 3), limit=limit)]

    def _send(self, output, line):
        built = self._gate(output, line)
        if built is None:
            return
        kind, payload = built
        try:
            (SENDER if kind == "error" else LINE_SENDER)(payload)
        except Exception as exc:      # noqa: BLE001 - Sentry down changes nothing
            _dropped(type(exc).__name__, "error" if kind == "error" else "log_item")

    def _gate(self, output, line):
        """The one place an event or line is built: never fields, the contract's attributes,
        the replacement, the cut, then the limits. ("error"|"line", payload), or None when a
        limit holds it."""
        kind = output["kind"]
        fields = output["fields"]
        code_or_event = fields.get("code") or line.get("event")
        subject = subject_of(line)
        attributes = {"component": COMPONENT, "code_or_event": code_or_event, "subject": subject,
                      "release": self.release, "version": self.version, "user_key": fields.get("user_key")}
        names = KIND_ATTRIBUTES[kind] + (RUN_FIGURES["slice_job"] if kind == "run" else ())
        if not self.contract_only:        # the test switch: every field of the line, as `route` left it
            attributes.update(fields)
        attributes.update({name: fields[name] for name in names if name in fields})
        attributes = {k: v for k, v in attributes.items() if v is not None}
        title = output.get("title")
        fingerprint = output.get("fingerprint")
        # Replaced whole, then cut: a value in hand that runs across the cut is replaced before
        # the cut could leave a part of it that no longer matches.
        if self.replace:
            (attributes, title, fingerprint), n = replaced([attributes, title, fingerprint], self.in_hand)
            if n:
                with self._lock:
                    self.counts["values_replaced"] += n
        attributes, was_cut = cut(attributes)
        if was_cut:
            attributes["cut"] = True
        if kind == "error":
            return self._error_event(output, line, attributes, short_title(title), fingerprint)
        return self._log_line(output, attributes)

    def _error_event(self, output, line, attributes, title, fingerprint):
        decision = "error" if self.test else self.decide(fingerprint, output.get("source"), output.get("once"))
        if decision is None:
            return None
        if decision != "error":
            return self._log_line(decision, attributes)
        attributes["incident"] = line.get("incident") or secrets.token_hex(6)
        attributes["title"] = title
        event = {"level": "error", "message": title, "release": self.release,
                 "tags": {tag: str(attributes[tag]) for tag in TAGS if attributes.get(tag) is not None},
                 "fingerprint": [str(part) for part in fingerprint],
                 "extra": attributes}
        if attributes.get("user_key"):
            event["user"] = {"id": attributes["user_key"]}
        if attributes.get("exception_class"):
            event["exception"] = {"values": [{
                "type": attributes["exception_class"], "value": attributes.get("exception_message", ""),
                "stacktrace": {"frames": [{"filename": f.get("file"), "lineno": f.get("line"),
                                           "function": f.get("function"), "in_app": True}
                                          for f in attributes.get("frames") or []]}}]}
        return "error", event

    def _log_line(self, output, attributes):
        """A log line within its ceiling; None when held."""
        if isinstance(output, dict) and output.get("kind") == "repeat":
            kind, level, ceiling = "repeat", "info", "other"
            attributes = {k: v for k, v in attributes.items() if k in COMMON}
            attributes.update(output["fields"])
        elif isinstance(output, dict) and output.get("kind") == "held":
            kind, level, ceiling = "error", "warn", "other"
            attributes = dict(attributes, held=True)
            attributes.pop("incident", None)
        else:
            kind, level, ceiling = output["kind"], output["level"], output["ceiling"]
            if output.get("standing") and not self.test and not self._warning_new(output["standing"]):
                return None
        if not self.test and not self._within_ceiling(ceiling):
            return None
        # Every log line names its kind (contracts/sentry-events.md, `line_only`), and its body leads with it.
        attributes = dict(attributes, kind=kind)
        body = (output.get("body") if isinstance(output, dict) else None) or \
            f"{kind} {attributes.get('code_or_event')} {attributes.get('subject')}"
        if kind == "run":
            body = f"run slice_job {attributes.get('event')} {attributes.get('job')}"
        return "line", {"level": level, "kind": kind, "body": body, "attributes": attributes}

    def _within_ceiling(self, ceiling):
        name, figure = CEILINGS[ceiling]
        day = _day(self.clock())
        with self._lock:
            for stale in [key for key in self._lines_today if key[0] != day]:
                del self._lines_today[stale]
            n = self._lines_today.get((day, ceiling), 0) + 1
            self._lines_today[(day, ceiling)] = n
            if n <= figure:
                return True
            self.counts["lines_held"] += 1
        if n == figure + 1:
            self._say(f"sentry: lines past {name} ({figure}) on {day}; held back")
        return False

    def _warning_new(self, warning):
        """An early warning is sent once while it stands, remembered in the record."""
        key = f"{COMPONENT}|early_warning|{warning}"
        now = self.clock()
        with self._lock:
            entry = self._record["faults"].get(key)
            self._dirty = True
            if entry is not None and now - entry["last"] / 1000 <= RETAIN_S \
                    and entry["last"] >= self._release_started_ms():
                entry["last"] = _now_ms(now)
                return False
            self._record["faults"][key] = {"first": _now_ms(now), "last": _now_ms(now), "sent": _now_ms(now),
                                           "held": False, "once": False}
            return True

    # -- the order of limits --------------------------------------------------------------

    def decide(self, fingerprint, source=None, once=False):
        """The order (details, "A fault sent once"), first match wins: a fault not new is a
        repeat line at most once a minute (or nothing); a new one whose slice job already made
        its error, or past the day's share, is a held line (the first past the share also the
        one `held` error); otherwise an error. Returns "error", a line's output (repeat or
        held), or None."""
        key = "|".join(str(part) for part in fingerprint)
        now = self.clock()
        now_ms = _now_ms(now)
        with self._lock:
            record = self._record
            if record.get("day") != _day(now):
                record["day"], record["errors_today"] = _day(now), 0
            faults = record["faults"]
            entry = faults.get(key)
            self._dirty = True
            if entry is not None and not self._is_new(entry, now_ms):
                entry["last"] = now_ms
                return self._repeat(key, entry, now)
            if entry is None and once and sum(1 for e in faults.values() if e.get("once")) >= ONCE_ENTRIES:
                return {"kind": "held", "fields": {}}
            entry = entry or {"first": now_ms, "last": now_ms, "sent": 0, "held": False, "once": bool(once)}
            faults[key] = entry
            entry["last"] = now_ms
            if source is not None and source[0] == "job" and source[1] in self._job_errors:
                entry["held"] = True
                return {"kind": "held", "fields": {}}
            if record["errors_today"] >= SENTRY_ERRORS_PER_DAY:
                entry["held"] = True
                send_held = self._held_said != record["day"]
                self._held_said = record["day"]
            else:
                entry.update(sent=now_ms, held=False)
                record["errors_today"] += 1
                if source is not None and source[0] == "job":
                    self._job_errors = {j: d for j, d in self._job_errors.items() if d == record["day"]}
                    self._job_errors[source[1]] = record["day"]
                self._repeats.pop(key, None)
                return "error"
        if send_held:
            self._send_held_error()
        return {"kind": "held", "fields": {}}

    def _is_new(self, entry, now_ms):
        if entry.get("once"):
            return False
        return (now_ms - entry["last"] > RETAIN_S * 1000 or entry["last"] < self._release_started_ms()
                or (entry["sent"] and now_ms - entry["sent"] > RESEND_S * 1000) or entry.get("held"))

    def _repeat(self, key, entry, now):
        last, count = self._repeats.get(key, (None, 0))
        count += 1
        if last is not None and now - last < REPEAT_LINE_S:
            self._repeats[key] = (last, count)
            return None
        self._repeats[key] = (now, 0)
        return {"kind": "repeat", "fields": {"fingerprint": key, "count": count, "first_sent": entry["sent"]}}

    def _send_held_error(self):
        title = f"Sentry errors held: {SENDER_NAME} reached its {SENTRY_ERRORS_PER_DAY} today ({SENDER_NAME})"
        attributes = {"component": COMPONENT, "code_or_event": "sentry_errors_held", "subject": "sentry",
                      "release": self.release, "version": self.version, "held": True,
                      "count": SENTRY_ERRORS_PER_DAY, "incident": secrets.token_hex(6), "title": title}
        attributes = {k: v for k, v in attributes.items() if v is not None}
        event = {"level": "error", "message": title, "release": self.release,
                 "tags": {tag: str(attributes[tag]) for tag in TAGS if tag in attributes},
                 "fingerprint": [COMPONENT, "sentry_errors_held"], "extra": attributes}
        try:
            SENDER(event)
        except Exception as exc:      # noqa: BLE001
            _dropped(type(exc).__name__, "error")

    def errors_today(self):
        with self._lock:
            return self._record["errors_today"]

    # -- what the sender prints -----------------------------------------------------------

    def _say(self, text, key=None):
        key = key or text
        now = time.monotonic()
        with self._lock:
            if key in self._said and now - self._said[key] < SAY_EVERY_S:
                return
            self._said[key] = now
        print(text, file=sys.stderr, flush=True)

    # -- exceptions the library would catch itself, and the start ------------------------

    def exception_line(self, event, exc, **fields):
        """The line of an exception that ended the process or a thread, through the log (so
        the gate routes it), or routed straight when there is no log yet."""
        line = {"event": event, **fields, **errors.frames_of(exc)}
        if self.log is not None:
            self.log(line)
        else:
            self.route(line)

    def excepthook(self, previous):
        def hook(exc_type, exc, tb):
            try:
                self.exception_line("unexpected_exit", exc.with_traceback(tb) if exc is not None else exc_type())
                self.write_record(force=True)
                flush(SENTRY_FLUSH_S)
                if self.log is not None:
                    return         # said once, in the log's own form (reduced_log.py), never again whole
            except Exception:      # noqa: BLE001 - then Python's own hook says it
                pass
            previous(exc_type, exc, tb)
        return hook

    def thread_excepthook(self, previous):
        def hook(args):
            try:
                if args.exc_value is not None:
                    name = args.thread.name if args.thread is not None else None
                    self.exception_line("thread_failed", args.exc_value, thread=name)
                    self.write_record(force=True)
                    flush(SENTRY_FLUSH_S)
                    if self.log is not None:
                        return
            except Exception:      # noqa: BLE001
                pass
            previous(args)
        return hook

    def install_hooks(self):
        """This process's sys.excepthook and threading.excepthook, ahead of Python's."""
        sys.excepthook = self.excepthook(sys.excepthook)
        threading.excepthook = self.thread_excepthook(threading.excepthook)

    def start_failed(self, exc):
        """A setting refused at start: one error naming it, the record written at once where
        the work folder allows (it exists: a start refused before making it makes nothing),
        and one flush, before the process exits."""
        found = _SETTING.search(str(exc))
        self.route({"event": "slice_service_start_failed", "setting": found.group(0) if found else None,
                    "detail": str(exc)[:500], "incident": secrets.token_hex(6)})
        if self.work_dir.is_dir():
            self.write_record(force=True)
        flush(SENTRY_FLUSH_S)


def start(work_dir, settings, environ=None, stderr=None):
    """serve's sender, made before any other setting is read: the library started when the
    DSN is given, the excepthooks installed. Prints once when a DSN not of its form sends
    nothing."""
    env = os.environ if environ is None else environ
    release, version = env.get(RELEASE_ENV) or None, limits.release_version(environ)
    if settings.dsn_refused:
        print("sentry: DSN not of its form, nothing sent", file=stderr or sys.stderr, flush=True)
    if settings.dsn:
        init_sdk(settings.dsn, release, required=settings.required, log_flush_s=settings.log_flush_s)
    sender = Sender(Path(work_dir).resolve(), settings, release=release, version=version)
    sender.install_hooks()
    return sender


#: The documentation-range address the test send plants beside the DSN's key, as
#: contracts/examples/sentry-test-planted.json lists it for the deploy command's `sentry-test`.
PLANTED_ADDRESS = "192.0.2.10"


def send_test(mark, environ=None, stdout=None):
    """`python -m penguin_slice sentry-test --mark M`: one error (fingerprint [slice, test])
    and one line, each ending in M, through the gate, with the DSN's key and a
    documentation-range address planted (neither arrives). Writes no record. 0 when both left
    with no drop, 1 otherwise, 2 for a refused setting."""
    out = stdout or sys.stdout
    try:
        settings = limits.sentry_settings(environ)
    except limits.SettingError as exc:
        print(f"penguin_slice sentry-test: {exc}", file=out, flush=True)
        return 2
    if not settings.dsn:
        print("sentry: not sent: no DSN", file=out, flush=True)
        return 1
    env = os.environ if environ is None else environ
    release = env.get(RELEASE_ENV) or None
    init_sdk(settings.dsn, release, required=settings.required, log_flush_s=settings.log_flush_s)
    sender = Sender(Path("."), settings, release=release, version=limits.release_version(environ),
                    memory_limit=0, test=True)
    before = drops()
    # The DSN's key and a documentation-range address, planted: the gate must replace both.
    line = {"event": "sentry_test", "detail": f"planted {' '.join(sender.in_hand[1:])} {PLANTED_ADDRESS}"}
    release_words = f"(release {(release or 'none')[:12]})"
    sender._send(_error(line, f"Test error from the slice service {release_words} {mark}"[-TITLE_MOST:],
                        [COMPONENT, "test"]), line)
    sender._send(_line("container", line, body=f"Test line from the slice service {release_words} {mark}"), line)
    flush(TEST_FLUSH_S)
    lost = drops() - before
    print(f"sentry-test: sent one error and one line marked {mark}; dropped {lost}", file=out, flush=True)
    return 0 if lost == 0 else 1
