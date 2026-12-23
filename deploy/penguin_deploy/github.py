"""The builds of the Rust connector at GitHub: the few calls the deploy command makes, and the rule
of which build is accepted (docs/specs/2026-12-22-rust-connector-design.md, "Which build is
accepted").

Anyone may open a pull request, and its results can carry any name. So a build is found from the
commit asked for and never by the name of its results, and every condition is checked here on
GitHub's answer, whatever the query already asked for. What each call was seen to answer is
marked in the stand-in, `FakeGitHub` in tests/fakes.py."""

import hashlib
import io
import json
import re
import zipfile
import zlib

from . import web

API = "https://api.github.com"
REPOSITORY = "6238/PenguinSlicer"
WORKFLOW = "connector.yml"
WORKFLOW_PATH = f".github/workflows/{WORKFLOW}"
BRANCH = "main"
RESULTS = "connector-version"
TOKEN_VARIABLE = "GH_TOKEN"
#: The build's report and the files it names (contracts/connector-relay.md, "A connector version").
REPORT = "version.json"
PROGRAMS = ("mac", "windows.exe", "linux")
FILES = (*PROGRAMS, "mac.zip", "names.json")
IN_ZIP = "penguinslicer-connector"
FORMAT = 1
MARK = re.compile(rb"penguinslicer-connector code ([0-9a-f]{12})")
BUILT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
#: The largest file and the largest results taken (*proposed*): far above the 10 to 15 MB a
#: connector version is estimated at, and a bound on what is held in memory.
MAX_FILE = 32 << 20
MAX_RESULTS = 128 << 20
MAX_JSON = 8 << 20


class GitHubError(Exception):
    """GitHub did not answer, or refused; the message holds no token."""


class NotAccepted(Exception):
    """The results are not the connector version asked for; the message says why."""


class Gone(Exception):
    """GitHub no longer keeps the run's results."""


class GitHub:
    def __init__(self, token, *, fetch=web.fetch):
        self._token, self._fetch = token, fetch

    def _ask(self, method, path, *, body=None, limit=MAX_JSON):
        if not self._token:
            raise GitHubError(f"{TOKEN_VARIABLE} is not given")
        try:
            return self._fetch(method, f"{API}/repos/{REPOSITORY}/actions/{path}", body=body,
                               limit=limit, headers={
                                   "Authorization": f"Bearer {self._token}",
                                   "Accept": "application/vnd.github+json",
                                   "X-GitHub-Api-Version": "2022-11-28"})
        except web.WebError as exc:
            raise GitHubError(f"GitHub did not answer ({exc})") from None

    def _list(self, path, key):
        status, _, data = self._ask("GET", path)
        try:
            found = json.loads(data)[key] if status == 200 else None
        except (ValueError, KeyError, TypeError):
            found = None
        if not isinstance(found, list) or not all(isinstance(each, dict) for each in found):
            raise GitHubError(f"GitHub answered {status} when asked for {key}")
        return found

    def runs(self, commit):
        """The workflow's runs that say they are of `commit`, a push's and those asked for by
        hand: not yet held to the rule (`refusal`)."""
        runs = f"workflows/{WORKFLOW}/runs?per_page=100&branch={BRANCH}"
        return [*self._list(f"{runs}&event=push&head_sha={commit}", "workflow_runs"),
                *self._list(f"{runs}&event=workflow_dispatch", "workflow_runs")]

    def ask_for_build(self, commit):
        status, _, _ = self._ask("POST", f"workflows/{WORKFLOW}/dispatches",
                                 body={"ref": BRANCH, "inputs": {"commit": commit}})
        if status not in (200, 204):
            raise GitHubError(f"GitHub answered {status} when asked to build {commit[:12]}")

    def results(self, run):
        """The zip of the run's own results, held to the digest GitHub gives; `Gone`."""
        kept = [each for each in self._list(f"runs/{run['id']}/artifacts?per_page=100",
                                            "artifacts")
                if each.get("name") == RESULTS and each.get("expired") is False
                and type(each.get("id")) is int]
        if not kept:
            raise Gone
        newest = max(kept, key=lambda each: str(each.get("created_at")))
        status, headers, _ = self._ask("GET", f"artifacts/{newest['id']}/zip")
        if status == 410:
            raise Gone
        # The address it sends on to is another host's: it is given no token.
        address = headers.get("Location") or ""
        if status != 302 or not address.startswith("https://"):
            raise GitHubError(f"GitHub answered {status} when asked for the results")
        try:
            status, _, data = self._fetch("GET", address, limit=MAX_RESULTS)
        except web.WebError:
            # The address is signed, so the failure's own words are not repeated.
            raise GitHubError("the results could not be downloaded") from None
        if status != 200:
            raise GitHubError(f"the results' download answered {status}")
        if newest.get("digest") != f"sha256:{hashlib.sha256(data).hexdigest()}":
            raise NotAccepted("the results differ from the digest GitHub gives for them")
        return data


def refusal(run, commit, on_main):
    """Why `run` is no build of `commit` to be accepted, or None: the conditions that hold
    whether or not it has finished. `on_main(commit)` tells whether a commit is on `main`."""
    def full_name(key):
        named = run.get(key)
        return named.get("full_name") if isinstance(named, dict) else None

    event, head = run.get("event"), str(run.get("head_sha"))
    if type(run.get("id")) is not int:
        return "not of a run's form"
    if run.get("path") != WORKFLOW_PATH:
        return "a run of another workflow"
    if event not in ("push", "workflow_dispatch"):
        return f"started by {event}"
    if full_name("repository") != REPOSITORY or full_name("head_repository") != REPOSITORY:
        return "its code came from another repository"
    if run.get("head_branch") != BRANCH:
        return "its code came from another branch"
    if event == "push" and head != commit:
        return "a run of another commit"
    if event == "workflow_dispatch" and run.get("display_title") != f"Connector {commit}":
        return "asked to build another commit"
    if not on_main(head):
        return "its commit is not on main"
    return None


def accepted_files(data, code, commit):
    """The connector version in the results' zip, {name: bytes}, `version.json` among them;
    `NotAccepted` unless it is whole, of the code id `code`, and built from `commit`."""
    files = _unzipped(data, {*FILES, REPORT})
    try:
        report = json.loads(files[REPORT])
    except ValueError:
        report = None
    if not isinstance(report, dict) or report.get("format") != FORMAT \
            or not BUILT.fullmatch(str(report.get("built"))) \
            or not isinstance(report.get("files"), dict) or set(report["files"]) != set(FILES):
        raise NotAccepted("the build's report is not of its form")
    if report.get("commit") != commit:
        raise NotAccepted("the build's report names another commit")
    if report.get("code") != code:
        raise NotAccepted("the build's report names another code id")
    for name in FILES:
        if report["files"][name] != sized(files[name]):
            raise NotAccepted(f"{name} is not the file the build's report names")
    for name in PROGRAMS:
        if {mark.decode() for mark in MARK.findall(files[name])} != {code}:
            raise NotAccepted(f"{name} does not carry the code id {code}")
    if _unzipped(files["mac.zip"], {IN_ZIP})[IN_ZIP] != files["mac"]:
        raise NotAccepted("mac.zip does not hold the file mac")
    return files


def sized(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def _unzipped(data, names):
    """Exactly `names` from a zip, each read to `MAX_FILE` at most and nothing written."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as held:
            entries = held.infolist()
            if sorted(entry.filename for entry in entries) != sorted(names):
                raise NotAccepted("a zip does not hold exactly the files expected")
            files = {}
            for entry in entries:
                with held.open(entry) as file:
                    files[entry.filename] = file.read(MAX_FILE + 1)
                if len(files[entry.filename]) > MAX_FILE:
                    raise NotAccepted(f"{entry.filename} is larger than {MAX_FILE} bytes")
            return files
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, NotImplementedError,
            RuntimeError, OSError, ValueError, zlib.error):
        raise NotAccepted("a zip cannot be read") from None
