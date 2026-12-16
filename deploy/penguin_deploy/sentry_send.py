"""The deploy command's sender to Sentry: its run lines and the error of a failed step
(the Sentry design's details, "Long work", "The deploy command's sender"). Standard library
only.

A deploy is one run: a `start` line (its run id, the services and commits), a `progress` line
at most every `PROGRESS_S` while a step runs, and a `finish` line (each step's outcome and
time, the check, the walk, the month's Sentry errors). Every line of a run carries one
`trace_id` of 32 hexadecimal digits: Sentry accepts a line without one and then drops it
(SEEN at the statbotics mirror). A step that fails sends one error, `Deploy failed: <step>,
exit <code> (deploy)`, with the step's name, its exit code, its time and the line of the
deploy's printed log it failed at, and never a line of its output, which may print a
credential's shape or a variable.

Every string the sender builds passes the replacement (`sentry.Redactor`): the Sentry token,
the DSN and its key, Railway's and Cloudflare's tokens and the owner's values become
`[removed]`, an address `[address]`. A send that fails, is refused or times out prints
`sentry: not sent: <reason>`, counts one in `drops`, and changes nothing else: Sentry down
never stops a deploy and never changes a step's exit status. With no DSN it prints
`sentry: not sent: no DSN` once and sends nothing.
"""

import json
import secrets
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from . import sentry

CLIENT = "penguinslicer-deploy/1"
SEND_TIMEOUT_S = 10
#: A progress line at most this often while a step runs.
PROGRESS_S = 60
TITLE_CHARS = 99
#: The steps of a deploy; any other name is sent with the subject `other`.
STEPS = ("deploy penguinslicer-slice", "deploy penguinslicer-front", "check", "walk")
#: What the deploy command sends as `code_or_event`.
STEP_FAILED = "deploy_step_failed"
RUN = "deploy_run"
TEST = "deploy_test"
SEVERITY = {"info": 9, "warn": 13, "error": 17}


def typed(attributes):
    """Attributes as Sentry's log lines type them; a list or an object as its JSON text, an
    absent value left out."""
    out = {}
    for name, value in attributes.items():
        if value is None:
            continue
        if isinstance(value, bool):
            out[name] = {"value": value, "type": "boolean"}
        elif isinstance(value, int):
            out[name] = {"value": value, "type": "integer"}
        elif isinstance(value, float):
            out[name] = {"value": value, "type": "double"}
        elif isinstance(value, str):
            out[name] = {"value": value, "type": "string"}
        else:
            out[name] = {"value": json.dumps(value, sort_keys=True), "type": "string"}
    return out


def step_title(step, exit_code):
    title = f"Deploy failed: {step}, exit {exit_code} (deploy)"
    if len(title) > TITLE_CHARS:
        room = TITLE_CHARS - len(f"Deploy failed: ..., exit {exit_code} (deploy)")
        title = f"Deploy failed: {step[:room]}..., exit {exit_code} (deploy)"
    return title


def _iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _reason(exc):
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, urllib.error.URLError):
        return f"URLError: {exc.reason}"
    if isinstance(exc, TimeoutError):
        return "timeout"
    return type(exc).__name__


class Sender:
    """Posts envelopes to the project's ingest. `dsn` None (or not of a DSN's form) sends
    nothing. `opener` is `urllib.request.urlopen`, looked up at each send, unless given."""

    def __init__(self, dsn, release, *, redactor, opener=None, now=time.time, say=print,
                 trace_id=None):
        self.dsn = sentry.parse_dsn(dsn) if dsn else None
        self.release = release
        self.redactor = redactor
        self._opener = opener
        self._now = now
        self._say = say
        self.trace_id = trace_id or uuid.uuid4().hex
        self.drops = 0
        self.errors_sent = 0
        self._said_no_dsn = False

    def _common(self, code_or_event, subject):
        return {"component": "deploy", "code_or_event": code_or_event, "subject": subject,
                "release": self.release, "version": self.release[:7]}

    def error(self, title, message, *, code_or_event, subject, fingerprint, attributes):
        """One Sentry error; True when Sentry accepted it."""
        incident = secrets.token_hex(6)
        fields = {**self._common(code_or_event, subject), **attributes, "incident": incident,
                  "title": title}
        event = self.redactor.walk({
            "event_id": uuid.uuid4().hex, "timestamp": _iso(self._now()), "platform": "python",
            "level": "error", "release": self.release, "environment": "production",
            "logentry": {"formatted": f"{title}\n{message}" if message else title},
            "fingerprint": list(fingerprint),
            "tags": {"component": "deploy", "code_or_event": code_or_event,
                     "subject": subject, "release": self.release, "incident": incident},
            "extra": fields})
        header = {"event_id": event["event_id"], "dsn": self.dsn.raw if self.dsn else "",
                  "sent_at": _iso(self._now())}
        sent = self._post(header, {"type": "event"}, event)
        self.errors_sent += sent
        return sent

    def line(self, body, *, code_or_event, subject, attributes, level="info"):
        """One Sentry log line; True when Sentry accepted it."""
        fields = self.redactor.walk({**self._common(code_or_event, subject), **attributes})
        line = {"timestamp": self._now(), "level": level, "body": self.redactor.text(body),
                "trace_id": self.trace_id,
                "attributes": {**typed(fields),
                               "sentry.release": {"value": self.release, "type": "string"},
                               "sentry.environment": {"value": "production", "type": "string"},
                               "sentry.severity_text": {"value": level, "type": "string"},
                               "sentry.severity_number": {"value": SEVERITY[level],
                                                          "type": "integer"}}}
        return self._post({"sent_at": _iso(self._now())},
                          {"type": "log", "item_count": 1,
                           "content_type": "application/vnd.sentry.items.log+json"},
                          {"version": 2, "items": [line]})

    def test(self, mark):
        """The deploy command's own test error (fingerprint `[deploy, test]`) and line, each
        ending in `mark`; True when both were accepted."""
        error = self.error(f"Test error from the deploy command (release {self.release[:12]}) "
                           f"{mark}", None, code_or_event=TEST, subject="test",
                           fingerprint=["deploy", "test"], attributes={})
        line = self.line(f"Test line from the deploy command (release {self.release[:12]}) "
                         f"{mark}", code_or_event=TEST, subject="test", attributes={},
                         level="warn")
        return error and line

    def _post(self, header, item, payload):
        if self.dsn is None:
            if not self._said_no_dsn:
                self._say("sentry: not sent: no DSN")
                self._said_no_dsn = True
            return False
        body = b"\n".join(json.dumps(part).encode() for part in (header, item, payload)) + b"\n"
        request = urllib.request.Request(self.dsn.envelope_url, data=body, method="POST",
                                         headers={
            "Content-Type": "application/x-sentry-envelope", "User-Agent": CLIENT,
            "X-Sentry-Auth": f"Sentry sentry_version=7, sentry_key={self.dsn.key}, "
                             f"sentry_client={CLIENT}"})
        try:
            with (self._opener or urllib.request.urlopen)(request, timeout=SEND_TIMEOUT_S) as a:
                a.read()
            return True
        except Exception as exc:  # noqa: BLE001 - Sentry down never stops a deploy
            self.drops += 1
            self._say(self.redactor.text(f"sentry: not sent: {_reason(exc)}"))
            return False


class Step:
    def __init__(self, name):
        self.name = name
        self.exit_code = 0


class DeployRun:
    """One deploy's run lines. `say` is the deploy's printing, counted so a failed step names
    its line; `clock` measures the steps (monotonic seconds)."""

    def __init__(self, sender_, *, clock=time.monotonic, say=print, run_id=None):
        self.sender = sender_
        self.run_id = run_id or secrets.token_hex(6)
        self._clock = clock
        self._say = say
        self.printed = 0
        self.steps = {}
        self.started = None
        self._current = None
        self._last_line = None
        #: The check's and the walk's outcome for the finish line, set as they end.
        self.check = "not run"
        self.walk = "not run"

    def say(self, text):
        self.printed += str(text).count("\n") + 1
        self._say(text)

    def _line(self, event, body, **figures):
        self._last_line = self._clock()
        self.sender.line(body, code_or_event=RUN, subject="deploy", attributes={
            "kind": "run", "event": event, "run": self.run_id, "work": "deploy", **figures})

    def start(self, services, commits):
        self.started = self._clock()
        self._line("start", f"Deploy {self.run_id} started: {', '.join(services) or 'no service'}",
                   services=list(services), commits=dict(commits))

    def tick(self):
        """A progress line when `PROGRESS_S` have passed since the last line, while a step
        runs (the deploy's wait for Railway calls it after each ask)."""
        if self._current and self._clock() - self._last_line >= PROGRESS_S:
            self._line("progress", f"Deploy {self.run_id}: {self._current} running",
                       outcome="running", step=self._current,
                       duration_s=round(self._clock() - self.started, 3))

    @contextmanager
    def step(self, name):
        step, began = Step(name), self._clock()
        self._current = name
        outcome = "ok"
        try:
            yield step
        except KeyboardInterrupt:
            outcome = "stopped"
            raise
        except BaseException:
            step.exit_code = step.exit_code or 1
            raise
        finally:
            self._current = None
            seconds = round(self._clock() - began, 3)
            if outcome == "ok" and step.exit_code not in (0, None):
                outcome = "failed"
                self._failed(name, step.exit_code, seconds)
            self.steps[name] = {"outcome": outcome, "seconds": seconds}

    def _failed(self, name, exit_code, seconds):
        message = (f"The step ran {seconds:g} s and failed at line {self.printed + 1} of the "
                   "deploy's printed log.")
        self.sender.error(step_title(name, exit_code), message, code_or_event=STEP_FAILED,
                          subject=name if name in STEPS else "other",
                          fingerprint=["deploy", STEP_FAILED,
                                       name if name in STEPS else "other"],
                          attributes={"step_name": name, "exit_code": exit_code,
                                      "run": self.run_id, "work": "deploy"})

    def finish(self, outcome, *, check=None, walk=None, month_errors=None):
        duration = round(self._clock() - (self.started or self._clock()), 3)
        self._line("finish", f"Deploy {self.run_id} finished {outcome} in {duration:g} s",
                   outcome=outcome, duration_s=duration,
                   errors_sent=self.sender.errors_sent, sentry_drops=self.sender.drops,
                   lines_held=0, steps=self.steps, check=check or self.check,
                   walk=walk or self.walk, month_errors=month_errors)
