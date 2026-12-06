"""The check that runs after each deploy (README-details.md, "Stopping" and "Running hosted";
the guide's "A deploy that fails, and learning that the service is down"):

    python -m penguin_front check-deploy --url https://penguinslicer.popcornpenguins.com \\
        --expect <commit or version> [--since <when the deploy began>] [--slice]
    make -C front test-hosted URL=... EXPECT=... [SINCE=...] [SLICE=1]

It uses only what needs no sign-in, and the log bucket, read with the log reader's own
credential (`PENGUIN_LOG_READER_*`, as `python -m penguin_front log` reads it; `--folder` for
a folder that stands for it). Each step is one line of the report, `ok` or `FAIL` with what
was seen; the command exits 0 when every step is ok and 1 otherwise (2 for an argument or a
setting refused), so whatever runs it can tell the owner.

1. `health`: `GET /health` answers `200` with the version expected (`--expect`: a whole
   version, or the commit its version ends with), and carries it in
   `X-PenguinSlicer-Version`.
2. `page`: `GET /` with no sign-in answers `302` to `/signin` (the wizard's page is the
   start of a sign-in until one is made), with the version.
3. `file`: `GET /assets/<a name>` with no sign-in answers `401` `front.not_signed_in`
   (no browser without a sign-in is given the wizard's code), and `GET /connector.py`
   answers `200` with the printer connector's file naming the address checked.
4. `mark`: a changing request (`POST /api/parts`) without the wizard's mark, from another
   site, is refused `403` `front.not_from_wizard`.
5. `signed-out`: `GET /api/me` with no sign-in answers `401` `front.not_signed_in` as an
   error report, not a failure of the service.
6. `log`: the log bucket holds, written since the deploy began (`--since`, by default
   fifteen minutes ago), the front server's `start` line of the expected version and its
   `slice_log_resumed` line after it (so the front server writes to R2 and has reached the
   slice service's log over the private network); with `--slice` (the slice container was
   deployed too), the slice service's `slice_service_started` line, of the expected version
   when the line names one. The front server writes the log bucket about once a minute, so
   this step reads it again every `--round-s` seconds (10) for at most `--wait-s` (150).
"""

import argparse
from datetime import datetime, timedelta, timezone

import httpx

from .buckets import BucketUnavailable
from .log_reading import Refused, bucket_of, pacific, read_lines, when
from .version import is_version

COMMAND = "penguin_front check-deploy"
#: How long one request of the check waits before it is a failure.
REQUEST_TIMEOUT_S = 20
#: The check's user agent: a name of its own, since Cloudflare refuses a script's default
#: one (Python's was refused 403, error 1010, in the trial of Sat 2026-12-05).
USER_AGENT = "penguinslicer-check-deploy/1"
#: A request from another site: the origin a page of another address would send.
ELSEWHERE = "https://elsewhere.invalid"


class Check:
    """The steps, run against `url`, writing one line each to `out`."""

    def __init__(self, url, expect, out, client):
        self.url = url.rstrip("/")
        self.expect = expect
        self.out = out
        self.client = client
        self.version = None
        self.failed = []

    def say(self, step, ok, what):
        self.out.write(f"{'ok  ' if ok else 'FAIL'}  {step}: {what}\n")
        if not ok:
            self.failed.append(step)

    def expected(self, version):
        if not isinstance(version, str) or not is_version(version):
            return False
        if is_version(self.expect):
            return version == self.expect
        return version.rsplit("-", 1)[1] == self.expect[:7].lower()

    def ask(self, step, method, path, **kwargs):
        headers = {"User-Agent": USER_AGENT, **kwargs.pop("headers", {})}
        try:
            return self.client.request(method, self.url + path, headers=headers, **kwargs)
        except httpx.HTTPError as exc:
            self.say(step, False, f"{method} {path} had no answer: {type(exc).__name__}: {exc}")
            return None

    def health(self):
        answer = self.ask("health", "GET", "/health")
        if answer is None:
            return
        try:
            version = answer.json().get("version")
        except (ValueError, AttributeError):
            version = None
        header = answer.headers.get("X-PenguinSlicer-Version")
        ok = answer.status_code == 200 and self.expected(version) and header == version
        self.version = version if ok else None
        self.say("health", ok, f"GET /health answered {answer.status_code}, version "
                               f"{version!r} (header {header!r}), expected {self.expect}")

    def page(self):
        answer = self.ask("page", "GET", "/")
        if answer is None:
            return
        place = answer.headers.get("Location", "")
        ok = answer.status_code == 302 and place.split("?")[0].endswith("/signin") \
            and self._versioned(answer)
        self.say("page", ok, f"GET / with no sign-in answered {answer.status_code} to "
                             f"{place!r}, expected 302 to /signin")

    def file(self):
        answer = self.ask("file", "GET", "/assets/panel.js")
        if answer is not None:
            code = _code(answer)
            self.say("file", answer.status_code == 401 and code == "front.not_signed_in"
                     and self._versioned(answer),
                     f"GET /assets/panel.js with no sign-in answered {answer.status_code} "
                     f"{code}, expected 401 front.not_signed_in")
        answer = self.ask("file", "GET", "/connector.py")
        if answer is not None:
            # The host (and port) checked: a hosted front server writes its public address,
            # PENGUIN_BASE_URL, which is the address checked.
            host = "//" + self.url.split("://", 1)[1]
            named = host in answer.text
            self.say("file", answer.status_code == 200 and named and self._versioned(answer),
                     f"GET /connector.py answered {answer.status_code}"
                     + ("" if named else f", not naming {host[2:]}"))

    def mark(self):
        answer = self.ask("mark", "POST", "/api/parts?units=mm", content=b"x",
                          headers={"Origin": ELSEWHERE, "Sec-Fetch-Site": "cross-site",
                                   "Content-Type": "application/octet-stream"})
        if answer is None:
            return
        code = _code(answer)
        self.say("mark", answer.status_code == 403 and code == "front.not_from_wizard",
                 f"POST /api/parts without the wizard's mark, from another site, answered "
                 f"{answer.status_code} {code}, expected 403 front.not_from_wizard")

    def signed_out(self):
        answer = self.ask("signed-out", "GET", "/api/me")
        if answer is None:
            return
        code = _code(answer)
        self.say("signed-out", answer.status_code == 401 and code == "front.not_signed_in",
                 f"GET /api/me with no sign-in answered {answer.status_code} {code}, "
                 "expected 401 front.not_signed_in")

    def _versioned(self, answer):
        header = answer.headers.get("X-PenguinSlicer-Version")
        return header is not None and (header == self.version or self.expected(header))


def _code(answer):
    try:
        body = answer.json()
    except ValueError:
        return None
    return body.get("code") if isinstance(body, dict) else None


def log_found(bucket, since, until, expected, slice_too):
    """(found, what is still missing) in the log bucket from `since`."""
    start = resumed = sliced = None
    for moment, line in read_lines(bucket, since, until):
        component, event = line.get("component"), line.get("event")
        if component == "front" and event == "start" and expected(line.get("version")):
            start, resumed = moment, None
        elif component == "front" and event == "slice_log_resumed" and start is not None:
            resumed = resumed or moment
        elif component == "slice" and event == "slice_service_started" and (
                "version" not in line or expected(line.get("version"))):
            sliced = sliced or moment
    missing = []
    if start is None:
        missing.append("the front server's start line of the version expected")
    elif resumed is None:
        missing.append("the front server's slice_log_resumed line after its start")
    if slice_too and sliced is None:
        missing.append("the slice service's slice_service_started line")
    return not missing, missing, (start, resumed, sliced)


def parser():
    parse = argparse.ArgumentParser(prog=f"python -m {COMMAND}",
                                    description=__doc__.splitlines()[0])
    parse.add_argument("--url", required=True)
    parse.add_argument("--expect", required=True,
                       help="the version expected, or the commit it ends with")
    parse.add_argument("--since", default="15m", help="when the deploy began")
    parse.add_argument("--slice", action="store_true",
                       help="the slice container was deployed too")
    parse.add_argument("--folder", help="a folder that stands for the log bucket")
    parse.add_argument("--wait-s", type=float, default=150)
    parse.add_argument("--round-s", type=float, default=10)
    return parse


def main(argv, *, environ, stdout, stderr, clock, wait=None, client=None):
    """Run the check; `wait(seconds)` waits between two readings of the log bucket (the
    clock's sleep unless given); `client` an httpx client (one following no redirect
    unless given)."""
    try:
        args = parser().parse_args(argv)
    except SystemExit as exit_:
        return 2 if exit_.code else 0
    now = datetime.fromtimestamp(clock.now(), timezone.utc)
    expect_ok = is_version(args.expect) or (
        7 <= len(args.expect) <= 40 and all(c in "0123456789abcdefABCDEF" for c in args.expect))
    try:
        if not expect_ok:
            raise Refused(f"--expect {args.expect!r} is neither a version nor a commit")
        if not args.url.startswith(("http://", "https://")):
            raise Refused(f"--url {args.url!r} is not an http or https address")
        since = when(args.since, now)
        bucket = bucket_of(args, environ, clock)
    except Refused as exc:
        print(f"{COMMAND}: {exc}", file=stderr)
        return 2
    owned = client is None
    client = client or httpx.Client(follow_redirects=False, timeout=REQUEST_TIMEOUT_S)
    check = Check(args.url, args.expect, stdout, client)
    try:
        for step in (check.health, check.page, check.file, check.mark, check.signed_out):
            step()
    finally:
        if owned:
            client.close()
    wait = wait or (lambda seconds: clock.sleep(seconds))
    rounds = max(1, int(args.wait_s // args.round_s) + 1)
    missing = ["the log bucket"]
    for turn in range(rounds):
        until = datetime.fromtimestamp(clock.now(), timezone.utc) + timedelta(minutes=1)
        try:
            found, missing, moments = log_found(bucket, since, until, check.expected,
                                                args.slice)
        except BucketUnavailable as exc:
            found, missing = False, [f"the log bucket, which could not be read: {exc}"]
        if found:
            seen = ", ".join(pacific(m) for m in moments if m is not None)
            check.say("log", True, f"the start lines are in the log bucket ({seen})")
            break
        if turn + 1 < rounds:
            wait(args.round_s)
    else:
        check.say("log", False, f"not in the log bucket since {pacific(since)}: "
                                f"{'; '.join(missing)}")
    if check.failed:
        print(f"The hosted service at {args.url} is not healthy: {', '.join(check.failed)} "
              "failed.", file=stdout)
        return 1
    print(f"The hosted service at {args.url} is healthy.", file=stdout)
    return 0
