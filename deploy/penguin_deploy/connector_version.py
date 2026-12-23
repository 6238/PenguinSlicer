"""The connector version a deploy ships: the Rust connector's files, built by GitHub, kept in the
connector bucket and put among the files sent to Railway
(docs/specs/2026-12-22-rust-connector-design.md, "Where the connector version is kept" and
"When the connector version cannot be had").

A deploy is never stopped by the connector unless `--require-connector` asks for it. Everything a
deploy will ship is in hand before either service is touched, or the deploy stops there. When
the connector version is the one served and the front server is not deployed, neither GitHub nor
R2 is asked anything.
"""

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import config, github as github_module, r2_calibration, web
from .cloudflare import CloudflareError
from .deploy import DeployFailed
from .github import Gone, GitHubError, NotAccepted, accepted_files, refusal, sized

#: Proposed figures (the plan, B3).
WAIT_S = 30 * 60
POLL_S = 30
KEPT = 50
#: A hang guard on one run of the front server's command, whose own requests each wait 10 s.
COMMAND_S = 600
CODE = re.compile(r"[0-9a-f]{12}")
SHA256 = re.compile(r"[0-9a-f]{64}")
#: Each download address and the file of the connector version it serves.
ADDRESSES = {"mac": "mac", "mac.zip": "mac.zip", "windows": "windows.exe", "linux": "linux",
             "names.json": "names.json"}
FOLDER = "front/connector-version"
#: The status of a deploy that passed and did not ship its commit's own connector version.
NOT_ITS_OWN = 4


class NotHad(Exception):
    """A connector version that cannot be had now; the message says why."""


class Absent(Exception):
    """The connector bucket holds no such connector version."""


class Bucket:
    """The connector bucket, through the front server's own command for it, with R2's keys
    derived from the agents' Cloudflare token. The keys go to that process alone."""

    def __init__(self, settings, environ, cloudflare, *, run=subprocess.run,
                 hide=lambda secret: None, front=config.REPOSITORY / "front"):
        self._settings, self._environ, self._cloudflare = settings, environ, cloudflare
        self._run, self._hide = run, hide
        self._python = str(Path(front) / ".venv" / "bin" / "python")
        self._child = self._down = None

    def _environment(self):
        token = self._environ.get(r2_calibration.TOKEN_VARIABLE)
        account = self._environ.get(r2_calibration.ACCOUNT_VARIABLE)
        if not token or not account or self._cloudflare is None:
            raise NotHad(f"{r2_calibration.TOKEN_VARIABLE} or {r2_calibration.ACCOUNT_VARIABLE} "
                         "is not given")
        try:
            key_id, secret = r2_calibration.keys_from_token(self._cloudflare.token(), token)
        except CloudflareError as exc:
            raise NotHad(str(exc)) from None
        self._hide(secret)
        return {**{name: self._environ[name] for name in ("PATH", "HOME", "LANG")
                   if name in self._environ},
                "PENGUIN_R2_ENDPOINT": self._settings.r2_endpoint_for(account),
                "PENGUIN_R2_ACCESS_KEY_ID": key_id, "PENGUIN_R2_SECRET_ACCESS_KEY": secret,
                "PENGUIN_CONNECTOR_BUCKET": self._settings.environment.connector_bucket}

    def _ask(self, *words):
        # A bucket that failed once is not asked again: a deploy never waits twice for it.
        if self._down:
            raise NotHad(self._down)
        try:
            self._child = self._child or self._environment()
            done = self._run([self._python, "-m", "penguin_front", "connector-bucket", *words],
                             env=self._child, capture_output=True, text=True, timeout=COMMAND_S)
            if done.returncode == 3:
                raise Absent
            if done.returncode != 0:
                said = (done.stderr or "").strip().splitlines() or ["it said nothing"]
                raise NotHad(said[-1])
            return done.stdout
        except subprocess.TimeoutExpired:
            self._down = "the connector bucket did not answer in time"
        except NotHad as exc:
            self._down = f"the connector bucket cannot be used: {exc}"
        raise NotHad(self._down)

    def get(self, code, folder):
        self._ask("get", code, str(folder))

    def put(self, code, folder):
        self._ask("put", code, str(folder))

    def delete(self, code):
        self._ask("delete", code)

    def list(self):
        return [json.loads(line) for line in self._ask("list").splitlines()]


@dataclass(frozen=True)
class Shipping:
    """What the deploy does about the connector version: `front` whether it deploys the front
    server for it; `code` the one served once the deploy is done (None for none, or not known);
    `known` whether `code` is known, so that the deploy check can ask for it; `folder` its
    files, when the front server is deployed with one; `short` why it is not the commit's own."""
    front: bool
    code: str | None
    known: bool = True
    folder: Path | None = None
    short: str | None = None

    @property
    def expected(self):
        """What the deploy check is told to find, None to ask nothing."""
        return (self.code or "none") if self.known else None


class ConnectorVersions:
    def __init__(self, settings, git, bucket, github, *, require, say, clock, sleep,
                 fetch=web.fetch):
        self._address = settings.environment.address
        self._git, self._bucket, self._github = git, bucket, github
        self._require, self._say, self._clock, self._sleep = require, say, clock, sleep
        self._fetch = fetch
        self._scratch = None
        #: What the last `decide` said, read by the deploy command for the check and its status.
        self.shipping = None

    # What to ship.

    def decide(self, full, front_commit, front_changed):
        """The `Shipping` of the commit `full`, before either service is touched. `front_commit`
        is the commit the front server runs, `front_changed` whether it is deployed anyway.
        `DeployFailed` with the option, when the commit's own cannot be had."""
        self.shipping = self._decide(full, front_commit, front_changed)
        return self.shipping

    def _decide(self, full, front_commit, front_changed):
        wanted = self._git.connector_code(full)
        current = self._current()
        answered = current is not None
        served = (current or {}).get("code") if answered else self._git.connector_code(front_commit)
        if wanted is None:
            if answered and served:
                self._say(f"connector version: {full[:12]} has none, so none is served from now on")
            return Shipping(front=answered and served is not None, code=None,
                            known=front_changed or answered)
        if wanted == served and not front_changed:
            self._say(f"connector version {wanted}: served already")
            return Shipping(front=False, code=wanted, known=answered)
        short = None
        if wanted == served and answered:
            try:
                return Shipping(True, wanted, folder=self._served_files(current))
            except NotHad as exc:
                short = str(exc)
        try:
            folder = self._find(wanted, full)
            self._say(f"connector version {wanted}: found, and shipped with the front server")
            return Shipping(True, wanted, folder=folder)
        except NotHad as exc:
            short = short or str(exc)
        if self._require:
            raise DeployFailed(f"the connector version {wanted} of {full[:12]} cannot be had: "
                               f"{short}. Neither service was touched (--require-connector)")
        return self._keep(wanted, served, current, front_changed, short)

    def _keep(self, wanted, served, current, front_changed, short):
        """Go on with the connector version served now."""
        self._say(f"connector version {wanted}: cannot be had: {short}")
        if not front_changed:
            self._say("the front server is not deployed for it, and goes on serving "
                      f"{served or 'none'}")
            return Shipping(False, served, known=current is not None, short=short)
        if served and served != wanted:
            try:
                folder = self._served_files(current or {"code": served})
                self._say(f"the front server ships with {served}, the connector version served "
                          "now")
                return Shipping(True, served, folder=folder, short=short)
            except NotHad as exc:
                self._say(f"connector version {served}, served now, cannot be had either: {exc}")
        self._say("the front server ships with no connector version: a Rust connector goes on with "
                  "the one it has")
        return Shipping(True, None, short=short)

    # The one served now.

    def _get(self, path, limit):
        try:
            return self._fetch("GET", f"{self._address}/connector/{path}", limit=limit)
        except web.WebError as exc:
            raise NotHad(str(exc)) from None

    def _current(self):
        """What `/connector/current` says: its object, `{"code": None}` when the front server
        serves none, None when it cannot be read."""
        try:
            status, _, data = self._get("current", 1 << 16)
        except NotHad:
            return None
        if status == 404:
            return {"code": None}
        try:
            current = json.loads(data) if status == 200 else None
            files = current["files"]
            right = CODE.fullmatch(current["code"]) \
                and github_module.BUILT.fullmatch(current["built"]) \
                and set(files) == set(ADDRESSES) \
                and all(type(file["size"]) is int and 0 < file["size"] <= github_module.MAX_FILE
                        and SHA256.fullmatch(file["sha256"]) for file in files.values())
        except (ValueError, KeyError, TypeError, AttributeError):
            right = False
        return current if right else None

    def _served_files(self, current):
        """The files of the connector version served now: from the connector bucket, else from
        PenguinSlicer's own download addresses, held to the SHA-256 given there."""
        try:
            return self._from_bucket(current["code"])
        except (Absent, NotHad) as exc:
            if "files" not in current:
                raise NotHad("it is not in the connector bucket, and the front server does not "
                             "answer" if isinstance(exc, Absent) else str(exc)) from None
        files, sizes = {}, {}
        for address, name in ADDRESSES.items():
            status, _, data = self._get(address, github_module.MAX_FILE)
            sizes[name] = current["files"][address]
            if status != 200 or sized(data) != {k: sizes[name][k] for k in ("size", "sha256")}:
                raise NotHad(f"{self._address}/connector/{address} does not answer with the file "
                             "it names")
            files[name] = data
        files[github_module.REPORT] = json.dumps(
            {"format": github_module.FORMAT, "code": current["code"], "built": current["built"],
             "files": {name: sized(data) for name, data in files.items()}}).encode()
        return self._written(files)

    # The commit's own.

    def _folder(self):
        self._scratch = self._scratch or Path(tempfile.mkdtemp(prefix="penguinslicer-connector-"))
        return Path(tempfile.mkdtemp(dir=self._scratch))

    def _written(self, files):
        folder = self._folder()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        return folder

    def _from_bucket(self, code):
        folder = self._folder()
        self._bucket.get(code, folder)
        return folder

    def _find(self, code, full):
        """The files of the connector version `code`: from the connector bucket, else from the
        build GitHub made of it, which is then stored."""
        try:
            return self._from_bucket(code)
        except Absent:
            pass
        folder = self._written(self._built(code, full))
        try:
            self._bucket.put(code, folder)
        except NotHad as exc:
            raise NotHad(f"it was built, and could not be stored ({exc})") from None
        self._say(f"connector version {code}: taken from GitHub's results, checked and stored")
        return folder

    def _built(self, code, full):
        """The files of the accepted build, waited for and asked for with the option only."""
        try:
            commit = self._git.connector_commit(full)
            if not self._git.on_main(commit):
                raise NotHad(f"{commit[:12]}, which last changed it, is not on main")
            state, found = self._look(code, commit)
        except (GitHubError, config.Refused) as exc:
            raise NotHad(str(exc)) from None
        end, asked, said = self._clock() + WAIT_S, False, False
        while state != "accepted":
            if state == "failed" or not self._require:
                raise NotHad(found)
            if state == "gone" and not asked:
                try:
                    self._github.ask_for_build(commit)
                except GitHubError as exc:
                    raise NotHad(str(exc)) from None
                asked = True
                self._say(f"connector version {code}: asked GitHub to build {commit[:12]}")
            if self._clock() >= end:
                raise NotHad(f"no build of it finished in {WAIT_S // 60} minutes of waiting")
            if not said:
                self._say(f"connector version {code}: waiting for GitHub's build of {commit[:12]}")
            said = True
            self._sleep(POLL_S)
            try:
                state, found = self._look(code, commit)
            except (GitHubError, config.Refused) as exc:
                # One silence in half an hour is no reason to stop a wait.
                self._say(f"connector version {code}: {exc}; asked again")
        return found

    def _look(self, code, commit):
        """`("accepted", files)`, or a state and its reason: "building"; "failed", the newest
        build failed or gave results refused; "gone", no build has results GitHub still keeps.
        """
        on_main = {commit: True}

        def is_on_main(head):
            if head not in on_main:
                on_main[head] = re.fullmatch(r"[0-9a-f]{40}", head) is not None \
                    and self._git.on_main(head)
            return on_main[head]

        runs = [run for run in self._github.runs(commit)
                if refusal(run, commit, is_on_main) is None]
        states = []
        for run in sorted(runs, key=lambda run: str(run.get("created_at")), reverse=True):
            name = f"GitHub's build {run.get('id')} of {commit[:12]}"
            if run.get("status") != "completed":
                states.append(("building", f"{name} has not finished"))
            elif run.get("conclusion") != "success":
                states.append(("failed", f"{name} did not succeed ({run.get('conclusion')})"))
            else:
                try:
                    return "accepted", accepted_files(self._github.results(run), code, commit)
                except Gone:
                    states.append(("gone", f"GitHub no longer keeps the results of {name}"))
                except NotAccepted as exc:
                    states.append(("failed", f"{name} was refused: {exc}"))
        building = [each for each in states if each[0] == "building"]
        return (building or states or [("gone", f"GitHub has no build of {commit[:12]}")])[0]

    # Around the front server's deploy.

    def place(self, tree):
        """Put the files among those sent to Railway."""
        if self.shipping.folder is None:
            return
        folder = Path(tree) / FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        for file in self.shipping.folder.iterdir():
            shutil.copyfile(file, folder / file.name)

    def clear_up(self):
        """After a deploy that shipped a connector version: delete all but the newest `KEPT` and
        the one shipped. A failure is said and stops nothing."""
        if self.shipping.folder is None:
            return
        try:
            newest = sorted(self._bucket.list(), key=lambda each: each["stored_at"], reverse=True)
            for each in newest[KEPT:]:
                if each["code"] != self.shipping.code:
                    self._bucket.delete(each["code"])
                    self._say(f"connector version {each['code']}: deleted from the connector "
                              "bucket")
        except (NotHad, Absent, ValueError, KeyError, TypeError) as exc:
            self._say(f"the connector bucket was not cleared up: {exc}")

    def close(self):
        """Remove the folders made here."""
        if self._scratch is not None:
            shutil.rmtree(self._scratch, ignore_errors=True)
