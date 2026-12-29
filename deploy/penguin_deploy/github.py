"""GitHub, for the deploy command and the release command: the Rust connector's builds, with the rule
of which build is accepted (docs/specs/2026-12-22-rust-connector-design.md, "Which build is
accepted"), and a pull request, the checks of a commit, asking for a job again and the merge.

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
#: The results of one system each, which `pack` joins (.github/workflows/connector.yml).
OTHERS = {"windows.exe": "system-windows", "linux": "system-linux"}
#: The mark with the build time behind it, as each program holds them.
STAMP = re.compile(MARK.pattern + rb" built (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)")
BUILT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
#: The largest file and the largest results taken (*proposed*): far above the 10 to 15 MB a
#: connector version is estimated at, and a bound on what is held in memory.
MAX_FILE = 32 << 20
MAX_RESULTS = 128 << 20
MAX_JSON = 8 << 20
#: GitHub's own words on a job it gave up on before any computer took it (SEEN Tue 2026-12-29).
#: Such a job ends `cancelled`, as one a person cancelled does; only the words tell them apart.
NO_COMPUTER = "was not acquired by Runner"
PAGE = 100
#: The most pages of a list read: GitHub lists at most 3,000 files of a pull request.
PAGES = 30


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
            return self._fetch(method, f"{API}/repos/{REPOSITORY}/{path}", body=body,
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

    def _pages(self, path, key=None):
        """Every entry of a list GitHub gives a page at a time, under `key` or bare."""
        found = []
        for page in range(1, PAGES + 1):
            status, _, data = self._ask("GET", f"{path}?per_page={PAGE}&page={page}")
            try:
                entries = json.loads(data) if status == 200 else None
                entries = entries[key] if key and entries is not None else entries
            except (ValueError, KeyError, TypeError):
                entries = None
            if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
                raise GitHubError(f"GitHub answered {status} when asked for {path}")
            found += entries
            if len(entries) < PAGE:
                return found
        raise GitHubError(f"GitHub lists more than {PAGE * PAGES} entries of {path}")

    # A pull request and its checks (release.py, checks.py).

    def pull(self, number):
        status, _, data = self._ask("GET", f"pulls/{number}")
        if status == 404:
            raise GitHubError(f"GitHub has no pull request {number}")
        try:
            pull = json.loads(data) if status == 200 else None
            right = isinstance(pull["head"]["sha"], str) and isinstance(pull["base"]["ref"], str) \
                and type(pull["merged"]) is bool
        except (ValueError, KeyError, TypeError):
            right = False
        if not right:
            raise GitHubError(f"GitHub answered {status} when asked for pull request {number}")
        return pull

    def pull_paths(self, number):
        """The paths a pull request changes, a moved file under both of its paths."""
        return {path for file in self._pages(f"pulls/{number}/files")
                for path in (file.get("filename"), file.get("previous_filename")) if path}

    def checks(self, commit):
        """The newest check of each name on a commit, as GitHub gives them."""
        newest = {}
        for check in self._pages(f"commits/{commit}/check-runs", "check_runs"):
            app = check.get("app")
            name = ((app.get("slug") if isinstance(app, dict) else None), str(check.get("name")))
            if type(check.get("id")) is not int:
                raise GitHubError(f"GitHub gave a check of {commit[:12]} without its number")
            if name not in newest or check["id"] > newest[name]["id"]:
                newest[name] = check
        return newest

    def no_computer(self, job):
        """Whether GitHub gave a job up because no computer took it. `job` is the job's id, which
        is also its check's (SEEN)."""
        return any(NO_COMPUTER in str(note.get("message"))
                   for note in self._pages(f"check-runs/{job}/annotations"))

    def run_of(self, job):
        """The id of the run a job belongs to."""
        status, _, data = self._ask("GET", f"actions/jobs/{job}")
        try:
            run = json.loads(data)["run_id"] if status == 200 else None
        except (ValueError, KeyError, TypeError):
            run = None
        if type(run) is not int:
            raise GitHubError(f"GitHub answered {status} when asked for the job {job}")
        return run

    def without_a_computer(self, run):
        """The names of the jobs of an ended run that no computer took, when they alone kept it from
        succeeding; else none."""
        names = []
        for job in self._pages(f"actions/runs/{run}/jobs", "jobs"):
            if job.get("conclusion") == "cancelled" and self.no_computer(job.get("id")):
                names.append(str(job.get("name")))
            elif job.get("conclusion") not in ("success", "skipped"):
                return []
        return names

    def run_again(self, run):
        """Ask for the jobs of an ended run that did not succeed, and those that need them."""
        status, _, _ = self._ask("POST", f"actions/runs/{run}/rerun-failed-jobs")
        if status != 201:
            raise GitHubError(f"GitHub answered {status} when asked to run {run} again")

    def merge(self, number, head):
        """Merge a pull request if its head is still `head`. What GitHub answers is said and not
        believed: the caller reads the pull request again."""
        status, _, _ = self._ask("PUT", f"pulls/{number}/merge",
                                 body={"sha": head, "merge_method": "merge"})
        return status

    # The Rust connector's builds.

    def runs(self, commit):
        """The workflow's runs that say they are of `commit`, a push's and those asked for by
        hand: not yet held to the rule (`refusal`)."""
        runs = f"actions/workflows/{WORKFLOW}/runs?per_page=100&branch={BRANCH}"
        return [*self._list(f"{runs}&event=push&head_sha={commit}", "workflow_runs"),
                *self._list(f"{runs}&event=workflow_dispatch", "workflow_runs")]

    def ask_for_build(self, commit):
        status, _, _ = self._ask("POST", f"actions/workflows/{WORKFLOW}/dispatches",
                                 body={"ref": BRANCH, "inputs": {"commit": commit}})
        if status not in (200, 204):
            raise GitHubError(f"GitHub answered {status} when asked to build {commit[:12]}")

    def _kept(self, run, name):
        """The run's results called `name` that GitHub still keeps."""
        return [each for each in self._list(f"actions/runs/{run['id']}/artifacts?per_page=100",
                                            "artifacts")
                if each.get("name") == name and each.get("expired") is False
                and type(each.get("id")) is int]

    def keeps_the_others(self, run):
        """Whether GitHub still keeps what the run built for Windows and for Linux, which is a day:
        without them a Mac job run again leaves nothing to pack."""
        return all(self._kept(run, name) for name in OTHERS.values())

    def without_mac(self, run, code):
        """`({name: bytes}, build time)`: the programs for Windows and Linux of a run whose Mac jobs
        alone did not run, each of the code id `code`. `Gone`, `NotAccepted`."""
        files, stamps = {}, set()
        for name, results in OTHERS.items():
            files |= _unzipped(self.results(run, results), {name})
            stamps |= set(STAMP.findall(files[name]))
        if len(stamps) != 1 or {stamp[0].decode() for stamp in stamps} != {code}:
            raise NotAccepted(f"its programs for Windows and Linux do not carry the code id {code}")
        return files, stamps.pop()[1].decode()

    def results(self, run, name=RESULTS):
        """The zip of the run's own results, held to the digest GitHub gives; `Gone`."""
        kept = self._kept(run, name)
        if not kept:
            raise Gone
        newest = max(kept, key=lambda each: str(each.get("created_at")))
        status, headers, _ = self._ask("GET", f"actions/artifacts/{newest['id']}/zip")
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
