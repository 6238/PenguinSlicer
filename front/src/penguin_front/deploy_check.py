"""The check that runs after each deploy (README-details.md, "Stopping" and "Running hosted";
the guide's "A deploy that fails, and learning that the service is down"):

    python -m penguin_front check-deploy --url https://penguinslicer.popcornpenguins.com \\
        --expect <front commit or version> --expect-slice <slice commit or version>
    make -C front test-hosted URL=... EXPECT=... EXPECT_SLICE=...

The two commits need not be the same: a release that changes one service leaves the other
running the commit it ran.

It uses only what needs no sign-in: it reads no bucket and holds no credential (the
orchestrator's ruling of Sat 2026-12-05). Each step is one line of the report, `ok` or
`FAIL` with what was seen; the command exits 0 when every step is ok and 1 otherwise (2 for
an argument refused), so whatever runs it can tell the owner.

1. `health`: `GET /health` answers `200` with the version expected (`--expect`: a whole
   version, or the commit its version ends with), and carries it in
   `X-PenguinSlicer-Version`.
2. `landing`: `GET /` answers `200` with the landing page, which links the app; `page`: `GET /app` with no sign-in answers `302` to `/signin` (the wizard's page is the
   start of a sign-in until one is made), with the version.
3. `file`: `GET /assets/<a name>` with no sign-in answers `401` `front.not_signed_in`
   (no browser without a sign-in is given the wizard's code), and `GET /connector.py`
   answers `200` with the printer connector's file naming the address checked.
   `onshape`, from phase 4: `GET /?in=onshape` with no sign-in answers `200`, the Connect
   page (its button `connect`), with the version and a policy whose `frame-ancestors` names
   Onshape; and `GET /open/connect.js` and `/open/window-end.js` answer `200` (a hosted front
   server does not start without them, pages.py).
4. `mark`: a changing request (`POST /api/parts`) without the wizard's mark, from another
   site, is refused `403` `front.not_from_wizard`.
5. `signed-out`: `GET /api/me` with no sign-in answers `401` `front.not_signed_in` as an
   error report, not a failure of the service.
   `docs`, from the user documentation: `GET /docs` with no sign-in answers `200`, the
   contents page, under the page policy (`docs.CSP`) and with the version; and the first
   asset it names (its stylesheet, `/docs/assets/<name>.<hash>.<ext>`) answers `200` with
   the year-long cache.
6. `joints`: the front server's report of its joints (`GET /health/joints`, joints.py)
   shows, every moment compared being the front server's own clock as the report gives it
   (`joints_broken`):
   - the report of the version expected, from the front server doing the background work;
   - a write the state bucket answered since this process started, its last write not
     refused (the front server reaches R2);
   - a file of the log written since the start, its last write not refused; or, within
     `LOG_DUE_S` (150 s) of the start, none refused (the first is written about a minute
     after the start);
   - the slice service's version of the commit expected (`--expect-slice`) heard over the
     private network within `SLICE_RECENT_S` (300 s), its log read within
     `GATHERED_RECENT_S` (60 s);
   - no background work in the failure check's `failing` (each one listed is named, with its
     reason and since when); a report of a front server of before, with no `failing`, passes.
   A fresh start needs a minute or two to show all of it, so this step asks again every
   `--round-s` seconds (10) for at most `--wait-s` (150), then names each joint still broken.
7. `connector`, with `--connector-version` only: `GET /connector/current` names the connector
   version given, and each of its files is served with the size and SHA-256 said there; or,
   given `none`, answers `404`. It may name the one of `--connector-waiting` instead, whose signature can
   come at any moment. The Mac's program is of the earlier code `--connector-mac` names,
   or, without it, of the same code as the others.
8. `whole`, with `--whole` only: the front server runs whole, nothing reduced.

The reduced form (the owner's decision of Sat 2026-12-05: production brought up before the
owner's values exist) is never silent: the report's first lines, before any step, are one
`WARNING  reduced: ...` line for each thing the front server runs without, as its report of
the joints names it (`reduced`). The check passes in the reduced form unless `--whole`
makes a reduction a failure; the deploy command passes `--whole` whenever it holds the
owner's values, so a release can never quietly fall back.
"""

import argparse
import hashlib
import re
from datetime import datetime

import httpx

from .connector_versions import CODE as CONNECTOR_CODE, DOWNLOADS
from .docs import ASSET_CACHE as DOCS_ASSET_CACHE, CSP as DOCS_CSP
from .version import is_version

COMMAND = "penguin_front check-deploy"
#: How long one request of the check waits before it is a failure.
REQUEST_TIMEOUT_S = 20
#: The check's user agent: a name of its own, since Cloudflare refuses a script's default
#: one (Python's was refused 403, error 1010, in the trial of Sat 2026-12-05).
USER_AGENT = "penguinslicer-check-deploy/1"
#: A request from another site: the origin a page of another address would send.
ELSEWHERE = "https://elsewhere.invalid"
#: How recently the slice service's version must have been heard: it writes a line of its
#: version once a minute, read within seconds; five minutes leave room for a slow minute.
SLICE_RECENT_S = 300
#: How recently the slice service's log must have been read: every five seconds when well.
GATHERED_RECENT_S = 60
#: How long after its start a front server may have written no file of the log: it writes
#: one about once a minute, the first about a minute after the start.
LOG_DUE_S = 150
JOINTS_PATH = "/health/joints"
#: The small scripts the Connect page and the small window's last page load, with no sign-in.
OPEN_SCRIPTS = ("connect.js", "window-end.js")
#: The first asset the documentation's contents page names: its stylesheet, as rendered.
DOCS_ASSET = re.compile(r'(?:href|src)="(/docs/assets/[a-z0-9-]+\.[0-9a-f]{12}\.[a-z0-9]+)"')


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
        return matches_expected(version, self.expect)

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
        answer = self.ask("page", "GET", "/app")
        if answer is None:
            return
        place = answer.headers.get("Location", "")
        ok = answer.status_code == 302 and place.split("?")[0].endswith("/signin") \
            and self._versioned(answer)
        self.say("page", ok, f"GET /app with no sign-in answered {answer.status_code} to "
                             f"{place!r}, expected 302 to /signin")

    def landing(self):
        answer = self.ask("landing", "GET", "/")
        if answer is None:
            return
        whole = 'href="/app"' in answer.text
        self.say("landing", answer.status_code == 200 and whole and self._versioned(answer),
                 f"GET / with no sign-in answered {answer.status_code}"
                 + (", the landing page" if whole else ", with no link to the app"))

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

    def onshape(self):
        answer = self.ask("onshape", "GET", "/?in=onshape")
        if answer is not None:
            given = answer.headers.get("Content-Security-Policy", "")
            ancestors = next((part.strip() for part in given.split(";")
                              if part.strip().startswith("frame-ancestors")), "")
            framed = "onshape.com" in ancestors
            button = 'id="connect"' in answer.text
            self.say("onshape", answer.status_code == 200 and framed and button
                     and self._versioned(answer),
                     f"GET /?in=onshape with no sign-in answered {answer.status_code}"
                     + ("" if button else ", with no Connect button")
                     + ("" if framed else f", its policy's {ancestors or 'frame-ancestors'} "
                                          "not naming Onshape")
                     + ", expected 200, the Connect page Onshape may frame")
        seen = []
        for name in OPEN_SCRIPTS:
            answer = self.ask("onshape", "GET", f"/open/{name}")
            if answer is not None:
                seen.append((name, answer.status_code))
        if len(seen) < len(OPEN_SCRIPTS):
            return  # each request with no answer has said so
        self.say("onshape", all(status == 200 for _name, status in seen),
                 "; ".join(f"GET /open/{name} answered {status}" for name, status in seen)
                 + ", expected 200 each: the Connect page's scripts")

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

    def docs(self):
        answer = self.ask("docs", "GET", "/docs")
        if answer is None:
            return
        policy = answer.headers.get("Content-Security-Policy")
        found = DOCS_ASSET.search(answer.text) if answer.status_code == 200 else None
        if answer.status_code != 200 or policy != DOCS_CSP or found is None \
                or not self._versioned(answer):
            self.say("docs", False,
                     f"GET /docs answered {answer.status_code}"
                     + (", its policy not the page policy" if answer.status_code == 200
                        and policy != DOCS_CSP else "")
                     + (", naming no asset" if answer.status_code == 200 and found is None
                        else "")
                     + (", not of the version" if answer.status_code == 200
                        and not self._versioned(answer) else "")
                     + ", expected 200, the contents page under the page policy")
            return
        path = found.group(1)
        asset = self.ask("docs", "GET", path)
        if asset is None:
            return
        cache = asset.headers.get("Cache-Control")
        ok = asset.status_code == 200 and cache == DOCS_ASSET_CACHE
        self.say("docs", ok,
                 f"GET /docs answered 200 under the page policy; GET {path} answered "
                 f"{asset.status_code}"
                 + (" with a year's cache" if ok else
                    (f" with Cache-Control {cache!r}" if asset.status_code == 200 else "")
                    + ", expected 200 with a year's cache"))

    def connector(self, expected, mac=None, waiting=None):
        """The connector version `expected`, a code id, or "none"; `mac` the earlier code the Mac's
        program is of, None when it is of `expected` too; `waiting` the code id of the one that waits
        for a signature, which may have come by now."""
        answer = self.ask("connector", "GET", "/connector/current")
        if answer is None:
            return
        if expected == "none" and not (waiting and answer.status_code == 200):
            self.say("connector", answer.status_code == 404 and self._versioned(answer),
                     f"GET /connector/current answered {answer.status_code}, expected 404: this "
                     "release holds no connector version")
            return
        try:
            said = answer.json() if answer.status_code == 200 else {}
            code, files = said.get("code"), said.get("files")
        except (ValueError, AttributeError):
            code, files = None, None
        if waiting is not None and code == waiting:
            expected, mac = waiting, None
        if code != expected or not isinstance(files, dict) or not self._versioned(answer):
            self.say("connector", False, f"GET /connector/current answered {answer.status_code} "
                                         f"naming {code!r:.40}, expected {expected}")
            return
        try:
            earlier = {system: each["code"] for system, each in said.get("earlier", {}).items()}
            for each in said.get("earlier", {}).values():
                files = {**files, **each["files"]}
        except (AttributeError, KeyError, TypeError):
            earlier = "not of its form"
        if earlier != ({"mac": mac} if mac else {}):
            self.say("connector", False, f"GET /connector/current names {expected}, with programs of "
                                         f"an earlier code {earlier!r:.80}, expected "
                                         + (f"the Mac's of {mac}" if mac else "none"))
            return
        wrong = []
        for name in (download.address for download in DOWNLOADS):
            file = self.ask("connector", "GET", f"/connector/{name}")
            if file is None:
                return
            if file.status_code != 200 or files.get(name) != {
                    "size": len(file.content),
                    "sha256": hashlib.sha256(file.content).hexdigest()}:
                wrong.append(name)
        self.say("connector", not wrong,
                 f"GET /connector/current names {expected}"
                 + (f", the Mac's program of the earlier code {mac}; " if mac else "; ")
                 + (f"not served as it says: {', '.join(wrong)}" if wrong
                    else f"its {len(DOWNLOADS)} files are served as it says"))

    def _versioned(self, answer):
        header = answer.headers.get("X-PenguinSlicer-Version")
        return header is not None and (header == self.version or self.expected(header))


def matches_expected(version, expect):
    """Whether `version` is the one `expect` names: the same whole version, or a version
    ending in the first seven characters of the commit `expect`."""
    if not isinstance(version, str) or not is_version(version):
        return False
    if is_version(expect):
        return version == expect
    return version.rsplit("-", 1)[1] == expect[:7].lower()


def _moment(text):
    """A moment of the report (RFC 3339 UTC), or None for none or one of another form."""
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def _seconds(later, earlier):
    return (later - earlier).total_seconds()


def joints_broken(report, *, expect, expect_slice):
    """(each joint still broken, in plain words; what was seen) in the report of the
    front server's joints, every moment compared being the report's own (the front
    server's clock). Empty first list: healthy."""
    if not isinstance(report, dict):
        return ["the report of the joints is not a report"], []
    now, started = _moment(report.get("now")), _moment(report.get("started_at"))
    if now is None or started is None:
        return ["the report of the joints gives no moment now or of its start"], []
    age = _seconds(now, started)
    broken, seen = [], [f"started {age:.0f} s ago"]
    if not matches_expected(report.get("version"), expect):
        broken.append(f"the report is of version {report.get('version')!r}, expected {expect}")
    if report.get("background_work") is not True:
        broken.append("this front server does not do the background work (another one does, "
                      "or it has not yet claimed it)")
    for name, words in (("state_bucket", "the state bucket"), ("log_bucket", "the log bucket")):
        bucket = report.get(name) if isinstance(report.get(name), dict) else {}
        if bucket.get("last_write_ok") is False:
            broken.append(f"{words} refused the front server's last write, at "
                          f"{bucket.get('last_write_at')}: the front server cannot reach R2")
    state = report.get("state_bucket") if isinstance(report.get("state_bucket"), dict) else {}
    answered = _moment(state.get("last_answered_write_at"))
    if answered is None or answered < started:
        broken.append("no write to the state bucket answered since the start")
    else:
        seen.append(f"the state bucket written {_seconds(now, answered):.0f} s ago")
    written = _moment(report.get("log_file_written_at"))
    if written is not None and written >= started:
        seen.append(f"a file of the log written {_seconds(now, written):.0f} s ago")
    elif age >= LOG_DUE_S:
        broken.append(f"no file of the log written in the {age:.0f} s since the start")
    sliced = report.get("slice_service") if isinstance(report.get("slice_service"), dict) else {}
    heard, gathered = _moment(sliced.get("heard_at")), _moment(report.get("slice_log_gathered_at"))
    if gathered is None or _seconds(now, gathered) > GATHERED_RECENT_S:
        broken.append("the slice service's log has not been read over the private network "
                      f"in the last {GATHERED_RECENT_S} s (last: "
                      f"{report.get('slice_log_gathered_at')}): the front server does not "
                      "reach the slice service")
    elif not matches_expected(sliced.get("version"), expect_slice) or heard is None \
            or _seconds(now, heard) > SLICE_RECENT_S:
        broken.append(f"the slice service's version heard is {sliced.get('version')!r} at "
                      f"{sliced.get('heard_at')}, expected {expect_slice} within the last "
                      f"{SLICE_RECENT_S} s")
    else:
        seen.append(f"the slice service's {sliced['version']} heard "
                    f"{_seconds(now, heard):.0f} s ago")
    broken.extend(_failing(report))
    return broken, seen


def _failing(report):
    """Each background work the front server's failure check lists, in plain words; none for
    an empty list, or for a front server of before, whose report has no `failing`."""
    failing = report.get("failing", [])
    if not isinstance(failing, list):
        return ["the report's failing is not a list"]
    return [f"background work {item.get('reason')}: the {item.get('work')}, since "
            f"{item.get('since')}" if isinstance(item, dict)
            else f"the report's failing holds {item!r:.40}" for item in failing]


def _code(answer):
    try:
        body = answer.json()
    except ValueError:
        return None
    return body.get("code") if isinstance(body, dict) else None


#: Each reduction the report of the joints may name, in the words the check prints.
REDUCED = {"sign_in": "signing in with Onshape is not set up (the Onshape app's secret or "
                      "identifier not given): nobody can sign in",
           "buckets": "the buckets are on the container's own disk (no R2 credential given): "
                      "nothing is kept across a deploy or a restart, and the log only in the "
                      "host's own log view"}


def _report(check):
    """(the report of the joints or None, why not)."""
    try:
        answer = check.client.request("GET", check.url + JOINTS_PATH,
                                      headers={"User-Agent": USER_AGENT})
    except httpx.HTTPError as exc:
        return None, f"GET {JOINTS_PATH} had no answer: {type(exc).__name__}: {exc}"
    if answer.status_code != 200:
        return None, f"GET {JOINTS_PATH} answered {answer.status_code}"
    try:
        return answer.json(), None
    except ValueError:
        return [], None                       # not a report: `joints_broken` says so


def _reduced(report):
    reduced = report.get("reduced") if isinstance(report, dict) else None
    return [str(what) for what in reduced] if isinstance(reduced, list) else []


def _joints(check, args):
    """One asking of the report of the joints: (broken, seen, the report or None)."""
    report, why = _report(check)
    if why is not None:
        return [why], [], None
    broken, seen = joints_broken(report, expect=args.expect, expect_slice=args.expect_slice)
    return broken, seen, report


def _version_or_commit(text):
    return is_version(text) or (
        7 <= len(text) <= 40 and all(c in "0123456789abcdefABCDEF" for c in text))


def parser():
    parse = argparse.ArgumentParser(prog=f"python -m {COMMAND}",
                                    description=__doc__.splitlines()[0])
    parse.add_argument("--url", required=True)
    parse.add_argument("--expect", required=True,
                       help="the front server's version expected, or the commit it ends with")
    parse.add_argument("--expect-slice", required=True,
                       help="the slice service's version expected, or the commit it ends with")
    parse.add_argument("--whole", action="store_true",
                       help="fail when the front server runs reduced (its owner's values not "
                            "given): the deploy command passes it once it holds them")
    parse.add_argument("--connector-version",
                       help="the connector version expected, by its code id, or none; not "
                            "looked at when not given")
    parse.add_argument("--connector-mac",
                       help="the earlier code id the Mac's program is expected to be of, when it "
                            "is not of the connector version's")
    parse.add_argument("--connector-waiting",
                       help="the code id of the connector version that waits for a signature, which "
                            "is offered instead once it has one")
    parse.add_argument("--wait-s", type=float, default=150)
    parse.add_argument("--round-s", type=float, default=10)
    return parse


def main(argv, *, environ, stdout, stderr, clock, wait=None, client=None):
    """Run the check; `wait(seconds)` waits between two askings of the report of the
    joints (the clock's sleep unless given); `client` an httpx client (one following no
    redirect unless given). `environ` is not read: the check holds no credential."""
    try:
        args = parser().parse_args(argv)
    except SystemExit as exit_:
        return 2 if exit_.code else 0
    for flag, given in (("--expect", args.expect), ("--expect-slice", args.expect_slice)):
        if not _version_or_commit(given):
            print(f"{COMMAND}: {flag} {given!r} is neither a version nor a commit", file=stderr)
            return 2
    given = args.connector_version
    if given is not None and given != "none" and not CONNECTOR_CODE.fullmatch(given):
        print(f"{COMMAND}: --connector-version {given!r} is neither a code id nor none",
              file=stderr)
        return 2
    if not args.url.startswith(("http://", "https://")):
        print(f"{COMMAND}: --url {args.url!r} is not an http or https address", file=stderr)
        return 2
    owned = client is None
    client = client or httpx.Client(follow_redirects=False, timeout=REQUEST_TIMEOUT_S)
    check = Check(args.url, args.expect, stdout, client)
    wait = wait or (lambda seconds: clock.sleep(seconds))
    try:
        # The reduced form, never silent: said first, at the top of the report.
        reduced = _reduced(_report(check)[0])
        for what in reduced:
            stdout.write(f"WARNING  reduced: {REDUCED.get(what, what)}\n")
        for step in (check.health, check.page, check.landing, check.file, check.onshape, check.mark,
                     check.signed_out, check.docs):
            step()
        if args.connector_version is not None:
            check.connector(args.connector_version, args.connector_mac, args.connector_waiting)
        rounds = max(1, int(args.wait_s // args.round_s) + 1)
        for turn in range(rounds):
            broken, seen, report = _joints(check, args)
            reduced = _reduced(report) if report is not None else reduced
            if not broken:
                check.say("joints", True, "; ".join(seen))
                break
            if turn + 1 < rounds:
                wait(args.round_s)
        else:
            check.say("joints", False, "; ".join(broken))
        if args.whole:
            check.say("whole", not reduced,
                      "runs reduced, without: " + ", ".join(reduced) if reduced
                      else "runs whole, nothing reduced")
    finally:
        if owned:
            client.close()
    if check.failed:
        print(f"The hosted service at {args.url} is not healthy: {', '.join(check.failed)} "
              "failed.", file=stdout)
        return 1
    print(f"The hosted service at {args.url} is healthy.", file=stdout)
    return 0
