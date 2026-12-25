"""The walk: after every deploy, the hosted service walked as a signed-in user would, with no
Onshape sign-in (docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying,
checking"; docs/guides/hosting.md, "Reading the walk's report").

A sign-in is only the cookie, sealed with the cookie key; the front server keeps no session.
The walk reads the cookie key from the front service's variables at Railway (one request,
with the Railway token the commands already use), has the front server's own code make the
cookie of the test identity, a made-up user defined once in
`front/src/penguin_front/walk_identity.py`, and walks with it. Nothing is added to the hosted
front server for this: no route, no setting, no secret. The key and the cookie are never
printed, logged, written to disk or put in an error: every sentence the walk says is cleaned
of both (`Walk.clean`).

The steps, each timed (`STEPS`): who is signed in is the test identity; the configuration
and the table of settings are served; the wizard's page and one of its files are served; a
tiny part (`walk_part`, a 10 x 10 x 2 mm box of 12 triangles) is uploaded; a plate
configuration with one instance of it is submitted; the slice job is followed on its
progress stream to its end, checking that progress reports arrive as they are written and
are not held back, when they span long enough to tell (`held_back`); the sliced file's details are read, and the sliced file is downloaded and
opened (a zip holding the plate's G-code with its layer count and moves); hosted, a request
that changes something without the wizard's mark is refused; signing out removes the cookie
and the next request is answered "not signed in".

What it leaves behind, each going by the service's own rules: the part in the slice
service's part store (two hours after its last use), the slice job in the slice service's
memory (two hours after it ends), the sliced file in the state bucket (refused and deleted
two hours after the slice ended; the bucket's own rule removes anything under `sliced/`
after three days), and its log lines (ninety days), which the command that reads the log
leaves out of its reports of who uses the service. It writes no configuration. The cookie
lives only in the walk's memory.

Bounds: the slice service runs one Orca at a time with four waiting, so a real user's slice
may be ahead. The walk waits its turn for `Limits.turn_s` (a busy or stopping answer to the
submission, or a slice job still queued) and then reports that the slicer was busy, which is
not a failure (status `BUSY`). Once its slice runs, `Limits.slice_s` bounds it, one request
waits `Limits.request_s`, and a progress stream that carries nothing, not even its keep-alive
comment (sent every fifteen seconds), for `Limits.silent_s` is a failure. The walk never
fails on time alone otherwise: its total and its slowest steps are printed, against its
target `TARGET_S`.

Python's standard library only, as every command in `deploy/`.
"""

import hashlib
import http.client
import io
import json
import re
import struct
import subprocess
import time
import urllib.parse
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .deploy import FRONT

#: The walk's own user agent: Cloudflare refuses Python's default (SEEN, trials/railway.md, D).
USER_AGENT = "penguinslicer-walk/1"
#: The front service's variable holding the cookie key (made by the setup command).
COOKIE_KEY_VARIABLE = "PENGUIN_COOKIE_KEY"
#: The walk's target against the hosted address when the slicer is free: most of it is the
#: slice of the tiny part by the real Orca. A walk over it still passes; its slowest steps
#: say where the time went.
TARGET_S = 30
#: Statuses of the walk.
PASSED, FAILED, BUSY = 0, 1, 3
#: The part's name as the plate configuration names it; the sliced file is named from it.
PART_NAME = "deploy-walk"
#: Where its one instance sits: inside the plate of every printer in the profile catalog, the
#: smallest of which is 180 mm square.
PLACE_MM = (90.0, 90.0)
#: Whether the stream's reports were held back is judged against the slice service's own
#: clock: the reports' `elapsed_s` say when each was written. A report that reached the walk
#: later, compared with the stream's last report, than it was written by more than
#: `HELD_AFTER_S`, or by more than `HELD_SHARE` of the time the reports span, was held: a
#: stream held to its end delivers every report at once, a share of 1, while one passed on as
#: written shows only the network's jitter. Reports that span less than `HELD_MIN_SPAN_S` are
#: too quick to tell, since tens of milliseconds of jitter would decide. The real Orca slices
#: the tiny part so fast that its running reports after the stream opens span 0.03 to 0.07 s
#: on an aarch64 Linux machine (the smoke slice at Railway took 0.3 s in all), so the walk
#: usually says "too quick to tell" and judges only a slice that ran longer (a busy machine,
#: a slower Orca); the measurement `make -C wizard measure-progress-hosted` with a larger
#: part is the evidence for a long slice.
HELD_AFTER_S = 1.0
HELD_SHARE = 0.75
HELD_MIN_SPAN_S = 0.2
FINAL = ("done", "failed", "cancelled")
WAITING_CODES = ("slice.busy", "slice.stopping")
#: The front server's error report that means no sign-in.
NOT_SIGNED_IN = "front.not_signed_in"

#: The steps in order, by the name each has in the report.
STEPS = ("key", "cookie", "me", "configuration", "settings-table", "page", "asset", "part",
         "submit", "progress", "summary", "file", "mark", "sign-out", "signed-out")


@dataclass(frozen=True)
class Limits:
    """The walk's bounds, in seconds; the tests make them small."""

    request_s: float = 30.0
    turn_s: float = 180.0
    slice_s: float = 120.0
    silent_s: float = 45.0
    retry_s: float = 5.0
    reopen_s: float = 1.0


def walk_part(x=10.0, y=10.0, z=2.0):
    """A binary STL of a 10 x 10 x 2 mm box, 12 triangles, each face wound outward: the
    smallest solid the real Orca slices, in a few layers, in a few seconds."""
    v = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [((0, 0, -1), (0, 2, 1)), ((0, 0, -1), (0, 3, 2)),
             ((0, 0, 1), (4, 5, 6)), ((0, 0, 1), (4, 6, 7)),
             ((0, -1, 0), (0, 1, 5)), ((0, -1, 0), (0, 5, 4)),
             ((1, 0, 0), (1, 2, 6)), ((1, 0, 0), (1, 6, 5)),
             ((0, 1, 0), (2, 3, 7)), ((0, 1, 0), (2, 7, 6)),
             ((-1, 0, 0), (3, 0, 4)), ((-1, 0, 0), (3, 4, 7))]
    out = bytearray(b"PenguinSlicer deploy walk: a 10 x 10 x 2 mm box".ljust(80, b" "))
    out += struct.pack("<I", len(faces))
    for normal, corners in faces:
        out += struct.pack("<3f", *normal)
        for corner in corners:
            out += struct.pack("<3f", *v[corner])
        out += b"\0\0"
    return bytes(out)


class StepFailed(Exception):
    """A step that did not see what it expected: `expected` and `came_back` in plain words."""

    def __init__(self, expected, came_back):
        super().__init__(f"expected {expected}; came back {came_back}")
        self.expected, self.came_back = expected, came_back


class SlicerBusy(Exception):
    """The walk's slice did not get its turn within `Limits.turn_s`."""


@dataclass
class Answer:
    status: int
    headers: dict
    body: bytes
    cookies: list = field(default_factory=list)

    def json(self):
        try:
            return json.loads(self.body or b"null")
        except ValueError:
            return None


@dataclass
class Step:
    name: str
    seconds: float
    ok: bool
    what: str


def described(answer):
    """What came back, in plain words: the status, and an error report's code and sentences;
    an answer without the front server's version header is said not to be the front
    server's."""
    text = f"status {answer.status}"
    report = answer.json()
    if isinstance(report, dict) and isinstance(report.get("code"), str):
        text += f", {report['code']}: \"{report.get('message', '')}\" \"{report.get('remedy', '')}\""
        if report.get("detail"):
            text += f" (detail: {report['detail']})"
    elif answer.body and answer.status >= 400:
        text += f", {answer.body[:200].decode('utf-8', 'replace')!r}"
    if "x-penguinslicer-version" not in answer.headers:
        text += " (without X-PenguinSlicer-Version: not the front server's answer, perhaps " \
                "Cloudflare's or Railway's)"
    return text


class Front:
    """The front server at `url`, over HTTP or HTTPS, on Python's standard library."""

    def __init__(self, url, limits):
        parts = urllib.parse.urlsplit(url)
        self.https = parts.scheme == "https"
        self.host = parts.netloc
        self.limits = limits

    def _connection(self, timeout):
        kind = http.client.HTTPSConnection if self.https else http.client.HTTPConnection
        return kind(self.host, timeout=timeout)

    def request(self, method, path, headers, body=None):
        connection = self._connection(self.limits.request_s)
        try:
            connection.request(method, path, body=body, headers=headers)
            answer = connection.getresponse()
            return Answer(answer.status, {k.lower(): v for k, v in answer.getheaders()},
                          answer.read(), answer.headers.get_all("Set-Cookie") or [])
        finally:
            connection.close()

    def stream(self, path, headers):
        """(the answer, an iterator of its lines as text); a line read waits at most
        `silent_s`."""
        connection = self._connection(self.limits.silent_s)
        try:
            connection.request("GET", path, headers=headers)
            answer = connection.getresponse()
        except (OSError, http.client.HTTPException):
            connection.close()
            raise
        if answer.status != 200:
            try:
                return Answer(answer.status, {k.lower(): v for k, v in answer.getheaders()},
                              answer.read()), iter(())
            finally:
                connection.close()

        def lines():
            try:
                while True:
                    line = answer.readline()
                    if not line:
                        return
                    yield line.decode("utf-8", "replace").rstrip("\r\n")
            finally:
                connection.close()

        return Answer(200, {k.lower(): v for k, v in answer.getheaders()}, b""), lines()


class Walk:
    """One walk of the front server at `url`.

    `read_key()` gives the cookie key (None when there is none); `make_cookie(key, hosted)`
    gives {"cookie_name", "cookie", "user", "groups"} of the test identity. `hosted` (an
    https address by default) decides the cookie's name and whether the wizard's mark is
    checked, as the front server decides both from its own address."""

    def __init__(self, url, *, read_key, make_cookie, say, clock=time.monotonic,
                 sleep=time.sleep, limits=Limits(), hosted=None, part=None, front=None,
                 origin=None):
        self.url = url.rstrip("/")
        # The `Origin` of a changing request: the front server's own address, which is the
        # address walked but for a test that reaches a hosted-form front server on loopback.
        self.origin = origin or self.url
        self.hosted = self.url.startswith("https://") if hosted is None else hosted
        self.read_key, self.make_cookie = read_key, make_cookie
        self.say, self.clock, self.sleep, self.limits = say, clock, sleep, limits
        self.part = part if part is not None else walk_part()
        self.front = front or Front(self.url, limits)
        self.steps = []
        self.secrets = []
        self.cookie = None          # (name, value) while the walk holds one
        self.version = None
        self.group = None
        self.identity = None

    # Saying, never a secret.

    def clean(self, text):
        for secret in self.secrets:
            text = text.replace(secret, "<withheld>")
        return text

    # The requests.

    def headers(self, *, changing=False, mark=True, group=True):
        headers = {"User-Agent": USER_AGENT}
        if self.cookie is not None:
            headers["Cookie"] = f"{self.cookie[0]}={self.cookie[1]}"
        if self.version:
            headers["X-PenguinSlicer-Page"] = self.version
        if group and self.group:
            headers["X-PenguinSlicer-Group"] = self.group
        if changing:
            headers["Origin"] = self.origin
            if mark:
                headers["X-PenguinSlicer-Wizard"] = "1"
        return headers

    def ask(self, method, path, *, body=None, content_type=None, mark=True, group=True):
        headers = self.headers(changing=method not in ("GET", "HEAD"), mark=mark, group=group)
        if content_type:
            headers["Content-Type"] = content_type
        if method not in ("GET", "HEAD"):
            headers["Content-Length"] = str(len(body or b""))
        try:
            answer = self.front.request(method, path, headers, body)
        except (OSError, http.client.HTTPException) as exc:
            raise StepFailed(f"an answer to {method} {path}",
                             f"no answer ({type(exc).__name__}: {exc})") from None
        self._took_cookies(answer.cookies)
        self.version = answer.headers.get("x-penguinslicer-version") or self.version
        return answer

    def _took_cookies(self, set_cookies):
        """Keep the cookie as a browser would: replaced by a new value, removed by an
        answer that removes it (`Max-Age=0`, an expiry in the past, or no value)."""
        if self.cookie is None:
            return
        for text in set_cookies:
            name, _, rest = text.partition("=")
            if name.strip() != self.cookie[0]:
                continue
            value, *attributes = rest.split(";")
            attrs = {a.split("=", 1)[0].strip().lower(): a.split("=", 1)[-1].strip()
                     for a in attributes}
            if not value.strip() or attrs.get("max-age") == "0" \
                    or "1970" in attrs.get("expires", ""):
                self.cookie = None
            else:
                self.cookie = (self.cookie[0], value.strip())
                self.secrets.append(value.strip())

    def expect(self, answer, status, what):
        if answer.status != status:
            raise StepFailed(f"{status} with {what}", described(answer))
        return answer

    # The walk.

    def run(self):
        """The walk's status: `PASSED`, `FAILED` or `BUSY`; its report said as it ends."""
        started = self.clock()
        step_methods = [getattr(self, "step_" + name.replace("-", "_")) for name in STEPS]
        try:
            for name, method in zip(STEPS, step_methods):
                began = self.clock()
                what = method()
                self.steps.append(Step(name, self.clock() - began, True, what))
        except StepFailed as exc:
            self.steps.append(Step(name, self.clock() - began, False,
                                   f"expected {exc.expected}; came back {exc.came_back}"))
            self._failed(name, self.clock() - started)
            return FAILED
        except SlicerBusy as exc:
            self.steps.append(Step(name, self.clock() - began, False, str(exc)))
            self._busy(str(exc), self.clock() - started)
            return BUSY
        self._passed(self.clock() - started)
        return PASSED

    def step_key(self):
        key = self.read_key()
        if not key:
            raise StepFailed(f"the cookie key in the front service's {COOKIE_KEY_VARIABLE} at "
                             "Railway", f"no {COOKIE_KEY_VARIABLE}: is the front service set up "
                             "(docs/guides/hosting.md, \"Setting it up from nothing\")?")
        self.key = key
        self.secrets.append(key)
        return "the cookie key read (never shown)"

    def step_cookie(self):
        try:
            made = self.make_cookie(self.key, self.hosted)
        except CookieNotMade as exc:
            raise StepFailed("the test identity's cookie from the front server's own code",
                             str(exc)) from None
        self.secrets.append(made["cookie"])
        self.cookie = (made["cookie_name"], made["cookie"])
        self.identity = made
        return f"made for {made['user']['id']} by the front server's own code"

    def step_me(self):
        answer = self.ask("GET", "/api/me", group=False)
        if answer.status == 401 and (answer.json() or {}).get("code") == NOT_SIGNED_IN:
            raise StepFailed(
                "200 with the test identity",
                described(answer) + ". The front server refused the cookie made with the key "
                f"read at Railway: if {COOKIE_KEY_VARIABLE} was changed at Railway and not yet "
                "deployed, deploy the front service; otherwise the key at Railway is not the "
                "one the front server runs with")
        self.expect(answer, 200, "the test identity")
        me = answer.json() or {}
        if me.get("user") != self.identity["user"] or me.get("groups") != self.identity["groups"]:
            raise StepFailed(f"the test identity {self.identity['user']['id']} and its one group",
                             f"{json.dumps(me)[:300]}")
        self.group = self.identity["groups"][0]["id"]
        return f"signed in as {me['user']['id']}, front server version {self.version}"

    def step_configuration(self):
        answer = self.expect(self.ask("GET", "/api/configuration"), 200, "the configuration")
        body = answer.json() or {}
        self.profile = first_profile(body.get("configuration") or {})
        if self.profile is None:
            raise StepFailed("a configuration with a profile to slice with",
                             f"{json.dumps(body)[:300]}")
        return f"{body.get('source')} configuration {body.get('name')!r}"

    def step_settings_table(self):
        answer = self.expect(self.ask("GET", "/api/settings-table"), 200, "the table of settings")
        table = answer.json()
        if not isinstance(table, dict) or not isinstance(table.get("format"), int) \
                or not table.get("settings"):
            raise StepFailed("the table of settings (a format and its settings)",
                             f"{answer.body[:200]!r}")
        return f"{len(answer.body):,} bytes, Orca {table.get('orca_version')}"

    def step_page(self):
        answer = self.expect(self.ask("GET", "/app", group=False), 200, "the wizard's page")
        text = answer.body.decode("utf-8", "replace")
        found = re.search(r'/assets/([A-Za-z0-9._-]+)', text)
        if 'name="penguinslicer-version"' not in text or found is None:
            raise StepFailed("the wizard's page naming its version and its files",
                             f"{text[:200]!r}")
        self.asset = found.group(1)
        return f"{len(answer.body):,} bytes"

    def step_asset(self):
        answer = self.expect(self.ask("GET", f"/assets/{self.asset}", group=False), 200,
                             f"the wizard's file {self.asset}")
        if not answer.body:
            raise StepFailed(f"the wizard's file {self.asset}", "an empty file")
        return f"{self.asset}, {len(answer.body):,} bytes"

    def step_part(self):
        answer = self.expect(self.ask("POST", "/api/parts?units=mm", body=self.part,
                                      content_type="application/octet-stream"),
                             201, "the part's record")
        record = answer.json() or {}
        digest = hashlib.sha256(self.part).hexdigest()
        if record.get("sha256") != digest:
            raise StepFailed(f"the part's record with its SHA-256 {digest[:12]}",
                             f"{json.dumps(record)[:300]}")
        self.record = record
        return f"{len(self.part)} bytes, {record.get('measurements', {}).get('triangles')} " \
               "triangles"

    def step_submit(self):
        plate = {"plate_id": str(uuid.uuid4()), "submission_id": str(uuid.uuid4()),
                 "parts": {"walk": {"name": PART_NAME, "sha256": self.record["sha256"],
                                    "units": "mm"}},
                 "instances": [{"ref": "walk", "orientation": "+z", "angle": 0,
                                "x": PLACE_MM[0], "y": PLACE_MM[1]}],
                 "printer": self.profile["printer"], "filament": self.profile["filament"],
                 "process": self.profile["process"],
                 "local_time": time.strftime("%Y%m%d-%H%M", time.gmtime())}
        if self.profile.get("overrides"):
            plate["overrides"] = dict(self.profile["overrides"])
        body = json.dumps(plate).encode()
        self.turn_began = self.clock()
        waited = []
        while True:
            answer = self.ask("POST", "/api/slices", body=body, content_type="application/json")
            code = (answer.json() or {}).get("code")
            if answer.status == 202:
                break
            if answer.status == 503 and code in WAITING_CODES:
                waited.append(code)
                if self.clock() - self.turn_began >= self.limits.turn_s:
                    raise SlicerBusy(
                        f"the slicer was busy: the submission was answered {code} for "
                        f"{self.clock() - self.turn_began:.0f} s, past the walk's "
                        f"{self.limits.turn_s:.0f} s for its turn")
                self.sleep(self.limits.retry_s)
                continue
            raise StepFailed("202 with the slice job", described(answer))
        self.slice_id = ((answer.json() or {}).get("slice") or {}).get("id")
        if not self.slice_id:
            raise StepFailed("202 with the slice job's id", f"{answer.body[:200]!r}")
        after = f" after {len(waited)} answers {waited[-1]}" if waited else ""
        return f"slice job {self.slice_id}{after}"

    def step_progress(self):
        """Follows the slice job's progress stream to its final report, reopening a stream
        that closes before one, and judges whether the reports were held back."""
        running_since = None
        arrivals = []           # (arrival, elapsed_s) of running reports, a stream's first apart
        running = 0
        final = None
        streams = 0
        while final is None:
            if streams:
                # A stream that closed before a final report is opened again, as the page does.
                self.sleep(self.limits.reopen_s)
            streams += 1
            path = f"/api/slices/{self.slice_id}/events"
            try:
                answer, lines = self.front.stream(path, self.headers())
            except (OSError, http.client.HTTPException) as exc:
                raise StepFailed(f"the progress stream {path}",
                                 f"no answer ({type(exc).__name__}: {exc})") from None
            if answer.status != 200:
                raise StepFailed("200 with the progress stream", described(answer))
            event, data, first = None, [], True
            try:
                for line in lines:
                    now = self.clock()
                    if line.startswith("event:"):
                        event = line[6:].strip()
                    elif line.startswith("data:"):
                        data.append(line[5:].strip())
                    elif line == "" and event == "progress" and data:
                        report = _parsed("\n".join(data))
                        state = report.get("state")
                        if state == "running":
                            running += 1
                            running_since = now if running_since is None else running_since
                        if state == "running" and not first \
                                and isinstance(report.get("elapsed_s"), (int, float)):
                            arrivals.append((now, float(report["elapsed_s"])))
                        first = False
                        if state in FINAL:
                            final = report
                            break
                    if line == "":
                        event, data = None, []
                    self._within_bounds(now, running_since)
            except TimeoutError:
                raise StepFailed("a progress report or a keep-alive comment at least every "
                                 "fifteen seconds",
                                 f"nothing for {self.limits.silent_s:.0f} s on {path}") from None
            except (OSError, http.client.HTTPException):
                pass            # cut off before its final report: opened again below
            if final is None:
                self._within_bounds(self.clock(), running_since)
        state = final.get("state")
        if state != "done":
            error = final.get("error") or {}
            raise StepFailed(
                "the slice job done",
                f"{state}" + (f" ({final.get('cancel_reason')})" if final.get("cancel_reason")
                              else "") +
                (f", {error.get('code')}: \"{error.get('message')}\" \"{error.get('remedy')}\" "
                 f"(detail: {error.get('detail')})" if error else ""))
        if not isinstance(final.get("sliced_file"), dict):
            raise StepFailed("the done report carrying the sliced file's details",
                             f"{json.dumps(final)[:300]}")
        self.details = final["sliced_file"]
        judged = held_back(arrivals)
        if judged is not None and judged[1]:
            raise StepFailed(
                "progress reports arriving as they are written",
                f"reports held back: one written {judged[0]:.2f} s before the stream's last "
                "running report arrived with it, so something between the front server and "
                "here (Cloudflare, Railway's edge) holds the stream's events back")
        waited = (running_since - self.turn_began) if running_since is not None else 0.0
        judged = "too quick to tell held from unheld" if judged is None else \
            f"unheld (at most {judged[0]:.2f} s late)"
        return (f"done; {running} running reports, {judged}; "
                f"{waited:.1f} s waiting for the slicer"
                + (f", {streams} streams" if streams > 1 else ""))

    def _within_bounds(self, now, running_since):
        if running_since is None and now - self.turn_began >= self.limits.turn_s:
            raise SlicerBusy(f"the slicer was busy: the walk's slice job was still waiting for "
                             f"its turn after {now - self.turn_began:.0f} s, past the walk's "
                             f"{self.limits.turn_s:.0f} s")
        if running_since is not None and now - running_since >= self.limits.slice_s:
            raise StepFailed(f"the slice of the tiny part to end within "
                             f"{self.limits.slice_s:.0f} s (a hang guard)",
                             f"still running after {now - running_since:.0f} s")

    def step_summary(self):
        answer = self.expect(self.ask("GET", f"/api/slices/{self.slice_id}/summary"), 200,
                             "the sliced file's details")
        details = (answer.json() or {}).get("sliced_file") or {}
        summary = details.get("summary") or {}
        if details.get("slice") != self.slice_id or not details.get("file") \
                or not isinstance(details.get("size_bytes"), int) \
                or summary.get("instances") != 1:
            raise StepFailed("the sliced file's details: this slice job, a file name, a size "
                             "and a summary of one instance", f"{json.dumps(details)[:300]}")
        self.details = details
        return f"{details['file']}, {details['size_bytes']:,} bytes, " \
               f"expires in {details.get('expires_in_s')} s"

    def step_file(self):
        answer = self.expect(self.ask("GET", f"/api/slices/{self.slice_id}/file"), 200,
                             "the sliced file")
        name = self.details["file"]
        disposition = answer.headers.get("content-disposition", "")
        if f'filename="{name}"' not in disposition or len(answer.body) != self.details["size_bytes"]:
            raise StepFailed(f"{name}, {self.details['size_bytes']:,} bytes",
                             f"{disposition!r}, {len(answer.body):,} bytes")
        problem = sliced_file_problem(answer.body)
        if problem:
            raise StepFailed("a sliced file as the contract says (contracts/sliced-file.md)",
                             problem)
        return f"{len(answer.body):,} bytes, a zip holding the plate's G-code"

    def step_mark(self):
        if not self.hosted:
            return "not checked: the front server checks the wizard's mark only when hosted"
        answer = self.ask("POST", "/api/parts?units=mm", mark=False)
        code = (answer.json() or {}).get("code")
        if answer.status != 403 or code != "front.not_from_wizard":
            raise StepFailed("403 front.not_from_wizard for a request without the wizard's "
                             "mark", described(answer))
        return "refused without the wizard's mark"

    def step_sign_out(self):
        answer = self.expect(self.ask("POST", "/api/signout", group=False), 200, "{}")
        if self.cookie is not None:
            raise StepFailed("an answer removing the cookie",
                             f"status {answer.status} without a Set-Cookie removing "
                             f"{self.cookie[0]}")
        return "the cookie removed"

    def step_signed_out(self):
        answer = self.ask("GET", "/api/me", group=False)
        if answer.status != 401 or (answer.json() or {}).get("code") != NOT_SIGNED_IN:
            raise StepFailed(f"401 {NOT_SIGNED_IN}", described(answer))
        return "answered not signed in"

    # The report.

    def _line(self, step):
        mark = "ok  " if step.ok else "FAIL"
        return self.clean(f"  {mark}  {step.name:<15}{step.seconds:6.2f} s  {step.what}")

    def _slowest(self):
        slow = sorted(self.steps, key=lambda s: -s.seconds)[:3]
        return ", ".join(f"{s.name} {s.seconds:.1f} s" for s in slow)

    def _passed(self, total):
        over = "" if total <= TARGET_S else f", over its target of {TARGET_S} s (a finding, " \
                                            "not a failure)"
        self.say(self.clean(f"walk: passed in {total:.1f} s at {self.url} as the test identity, "
                            f"{len(self.steps)} steps{over}; slowest: {self._slowest()}"))
        self.say(self.clean(f"walk: sliced {self.details['file']}; left behind until the "
                            "service's own rules remove them: the part and the slice job (two "
                            "hours), the sliced file (two hours), the log lines (ninety days)"))

    def _failed(self, name, total):
        self.say(self.clean(f"walk: FAILED at the step {name!r} after {total:.1f} s at "
                            f"{self.url}:"))
        for step in self.steps:
            self.say(self._line(step))
        self.say("walk: nothing was rolled back; see docs/guides/hosting.md, "
                 "\"When the walk fails\"")

    def _busy(self, why, total):
        self.say(self.clean(f"walk: not finished after {total:.1f} s: {why}. This is not a "
                            "failure of the release: a user's slice had the slicer. Run the "
                            "walk again: python3 -m penguin_deploy walk"))
        for step in self.steps:
            self.say(self._line(step))


class CookieNotMade(Exception):
    """The front server's code could not make the test identity's cookie; the message is
    plain and holds no secret."""


def first_profile(configuration):
    """The first profile of the configuration's first filament, as the Settings step offers
    it first."""
    for filament in configuration.get("filaments") or []:
        for profile in filament.get("profiles") or []:
            if all(isinstance(profile.get(k), str) for k in ("printer", "filament", "process")):
                return profile
    return None


def held_back(arrivals):
    """(how long, at most, a running report reached the walk later than the stream's last
    one shows it should have, in seconds; whether that is held) or None when the reports span
    too little of the slice service's own time to tell. `arrivals` is [(when it arrived by
    the walk's clock, its `elapsed_s`)], in order."""
    if len(arrivals) < 2:
        return None
    span = arrivals[-1][1] - arrivals[0][1]
    if span < HELD_MIN_SPAN_S:
        return None
    last_arrival, last_elapsed = arrivals[-1]
    held = max((last_elapsed - elapsed) - (last_arrival - arrival)
               for arrival, elapsed in arrivals)
    return held, held > min(HELD_AFTER_S, HELD_SHARE * span)


def sliced_file_problem(data):
    """What makes `data` not a sliced file as contracts/sliced-file.md says, or None: a zip
    holding `Metadata/plate_1.gcode` with its layer count in its header and moves."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        gcode = archive.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        return f"not a zip holding Metadata/plate_1.gcode ({type(exc).__name__}: {exc})"
    if not re.search(r"^; total layer number: \d+", gcode, re.MULTILINE):
        return "its G-code has no '; total layer number:' in its header"
    if not re.search(r"^G[01] ", gcode, re.MULTILINE):
        return "its G-code holds no move (G0 or G1)"
    return None


def _parsed(text):
    try:
        value = json.loads(text)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


# What the commands give the walk.

def cookie_key(railway, settings):
    """The cookie key from the front service's variables at Railway: one request, whose
    answer is held only in memory."""
    return railway.variables(FRONT, config.guard_environment(settings.environment.name)).get(
        COOKIE_KEY_VARIABLE)


#: Variables the front server's code is never given when it makes the cookie: everything of
#: PenguinSlicer's, the owner's, Cloudflare's and Railway's.
_WITHHELD = ("PENGUIN_", "PENGUINSLICER_", "POPCORNPENGUINS_", "RAILWAY_")


def front_cookie_maker(environ, *, run=subprocess.run, front=config.REPOSITORY / "front"):
    """`make_cookie(key, hosted)` running the front server's own code
    (`python -m penguin_front.walk_identity`) in its environment, the key on its standard
    input. Raises `CookieNotMade`."""
    python = Path(front) / ".venv" / "bin" / "python"

    def make(key, hosted):
        if not python.exists():
            raise CookieNotMade(f"no front server's environment at {python.parent.parent} "
                                "(make -C front install)")
        child = {k: v for k, v in environ.items() if not k.startswith(_WITHHELD)}
        try:
            done = run([str(python), "-m", "penguin_front.walk_identity",
                        "--hosted" if hosted else "--local"], input=key, env=child,
                       capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            raise CookieNotMade(f"the front server's code did not run: "
                                f"{type(exc).__name__}") from None
        if done.returncode != 0:
            tail = " ".join((done.stderr or "").replace(key, "<withheld>").split()[-40:])
            raise CookieNotMade(f"the front server's code ended with status {done.returncode}: "
                                f"{tail}")
        try:
            made = json.loads(done.stdout)
            assert all(k in made for k in ("cookie_name", "cookie", "user", "groups"))
        except (ValueError, AssertionError, TypeError):
            raise CookieNotMade("the front server's code answered no cookie") from None
        return made

    return make


def walk(settings, railway, environ, *, say, url=None, clock=time.monotonic, sleep=time.sleep,
         make_cookie=None, limits=Limits()):
    """The walk of the hosted address (or `url`) with the cookie key read at Railway; its
    status."""
    return Walk(url or settings.environment.address,
                read_key=lambda: cookie_key(railway, settings),
                make_cookie=make_cookie or front_cookie_maker(environ), say=say, clock=clock,
                sleep=sleep, limits=limits).run()
