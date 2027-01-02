"""The connector versions a deploy ships: the printer connector's files, built by GitHub, kept in the
connector bucket and put among the files sent to Railway
(docs/specs/2026-12-22-rust-connector-design.md, "Where the connector version is kept",
"Signing an update" and "When the connector version cannot be had").

A connector version is offered once the owner has signed it, and a deploy never waits for that. So the
front server is given two: the one it **offers**, which is the signed one it offers already, and the
commit's own, which **waits** for its signature when it is newer. Before the first signature there is
no signed one, and the one served until now goes on being offered.

A deploy is never stopped by the connector unless `--require-connector` asks for it. Everything a
deploy will ship is in hand before either service is touched, or the deploy stops there. When
nothing changes about either and the front server is not deployed, neither GitHub nor R2 is asked
anything.
"""

import functools
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from . import checks, config, github as github_module, r2_calibration, web
from .cloudflare import CloudflareError
from .deploy import DeployFailed
from .github import Gone, GitHubError, NotAccepted, accepted_files, refusal, sized

#: Proposed figures (the plan, B3).
WAIT_S = 30 * 60
POLL_S = 30
#: How often a build that no computer at GitHub took is asked for again.
AGAIN = 3
#: How often when only Macs were missing, and how long that may take in all: GitHub gives a job up
#: after 15 minutes, and a build with a Mac took 9 (SEEN Tue 2026-12-29).
MAC_AGAIN = 1
MAC_WAIT_S = 45 * 60
KEPT = 50
#: The waits before the front server is asked again for what it serves: one lost answer is no
#: reason to ship another connector version.
AGAIN_S = (2, 5, 10)
#: On every answer of the front server, and on no answer given in its place.
VERSION_HEADER = "X-PenguinSlicer-Version"
#: A hang guard on one run of the front server's command, whose own requests each wait 10 s.
COMMAND_S = 600
CODE = re.compile(r"[0-9a-f]{12}")
SHA256 = re.compile(r"[0-9a-f]{64}")
ABILITY = re.compile(r"[a-z][a-z0-9_]{0,63}")
#: The former name of a file, which a front server of before Sat 2027-01-02 answers alone, as the one a
#: release replaces or an earlier release put back; one of now answers both (the front server's
#: `connector_versions.FORMER_NAMES`, which says what ends it there). Nothing here asks for it
#: where the file's own name is answered.
FORMER_NAMES = {"windows": "windows.exe"}
FOLDER = "front/connector-version"
#: In that folder, the connector version that waits for a signature, and the one that did until this
#: deploy; in each, the signature.
WAITING, WAITED = "waiting", "waited"
SIGNATURE = "version.json.minisig"
#: The status of a deploy that passed and did not ship its commit's own connector version.
NOT_ITS_OWN = 4


class NotHad(Exception):
    """A connector version that cannot be had now; the message says why."""


class NoMac(NotHad):
    """A connector version that only lacks a Mac at GitHub to build it."""


class Absent(Exception):
    """The connector bucket holds no such connector version."""


class Version(NamedTuple):
    """Which connector version: the same code merged again is another one."""
    code: str
    built: str

    @property
    def name(self):
        """Its name in the connector bucket."""
        return f"{self.code}-{re.sub('[-:]', '', self.built)}"


def _stops_no_deploy(finding):
    """A way of finding files, any error of which is a connector version not had. The kind of
    an unexpected one is named, never its words, which might hold a secret."""
    @functools.wraps(finding)
    def found(*given):
        try:
            return finding(*given)
        except (NotHad, Absent):
            raise
        except Exception as exc:
            raise NotHad(f"an unexpected error ({type(exc).__name__})") from None
    return found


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

    def _command(self, *words, env):
        return self._run([self._python, "-m", "penguin_front", "connector-bucket", *words],
                         env=env, capture_output=True, text=True, timeout=COMMAND_S)

    def check(self, name, folder):
        """Hold a folder to what the front server's start asks of it, its signature to the
        checkout's public keys. The bucket is asked nothing."""
        done = self._command("check", name, str(folder), env={
            key: self._environ[key] for key in ("PATH", "HOME", "LANG") if key in self._environ})
        if done.returncode != 0:
            raise NotHad(((done.stderr or "").strip().splitlines() or ["it said nothing"])[-1])

    def _ask(self, *words):
        # A bucket that failed once is not asked again: a deploy never waits twice for it.
        if self._down:
            raise NotHad(self._down)
        try:
            self._child = self._child or self._environment()
            done = self._command(*words, env=self._child)
            if done.returncode == 3:
                raise Absent
            if done.returncode != 0:
                said = (done.stderr or "").strip().splitlines() or ["it said nothing"]
                raise NotHad(said[-1])
            return done.stdout
        except Absent:
            raise
        except subprocess.TimeoutExpired:
            self._down = "the connector bucket did not answer in time"
        except NotHad as exc:
            self._down = f"the connector bucket cannot be used: {exc}"
        except FileNotFoundError:
            self._down = ("the connector bucket cannot be used: the front server's environment is "
                          "not installed (make -C front install)")
        except Exception as exc:
            # Its kind alone: its words might hold a secret.
            self._down = ("the connector bucket cannot be used: an unexpected error "
                          f"({type(exc).__name__})")
        raise NotHad(self._down)

    def get(self, name, folder):
        self._ask("get", name, str(folder))

    def put(self, name, folder):
        self._ask("put", name, str(folder))

    def delete(self, name):
        self._ask("delete", name)

    def list(self):
        return [json.loads(line) for line in self._ask("list").splitlines()]


@dataclass(frozen=True)
class Shipping:
    """What the deploy does about the connector versions: `front` whether it deploys the front
    server for them; `code` the one offered once the deploy is done (None for none, or not known);
    `known` whether `code` is known, so that the deploy check can ask for it; `folder` its
    files, when the front server is deployed with one; `waiting` the code id of the one that waits
    for a signature, `waiting_folder` its files; `waited` and `waited_folder` the
    same of the one that waited until now, whose signature may come while the deploy runs; `short` why the
    commit's own is neither; `mac` the
    earlier code the Mac's program offered is of, None when that is of `code` too, which only an
    unsigned one of before can be."""
    front: bool
    code: str | None
    known: bool = True
    folder: Path | None = None
    waiting: str | None = None
    waiting_folder: Path | None = None
    waited: str | None = None
    waited_folder: Path | None = None
    short: str | None = None
    mac: str | None = None

    @property
    def expected(self):
        """What the deploy check is told to find, None to ask nothing."""
        return (self.code or "none") if self.known else None

    @property
    def may_be_signed(self):
        """The code ids of those that are offered instead once their signature has come."""
        return [code for code in (self.waiting, self.waited) if code]


@dataclass(frozen=True)
class Due:
    """What `due` says of a commit's connector version: `wanted` its code id, `offered` that of the one
    offered now, `due` whether it is still to be put up for a signature, `why` or why not, and `waits`
    whether that is because it waits for one already."""
    wanted: str | None
    offered: str | None
    due: bool
    why: str
    waits: bool = False


def _report(folder):
    return json.loads((folder / github_module.REPORT).read_bytes())


def _version_of(held):
    """The `Version` a report or `/connector/current` names, or None for none."""
    return Version(held["code"], held["built"]) if held and held.get("code") else None


def _abilities(names):
    """The report's `abilities`, or nothing when they are not known."""
    known = isinstance(names, list) and all(isinstance(name, str) and ABILITY.fullmatch(name)
                                            for name in names)
    return {"abilities": names} if known else {}


def _mac_of(held):
    """The earlier code the Mac's program is of, by a folder's report or by `/connector/current`;
    None when it is of the same code as the others."""
    return ((held or {}).get("earlier") or {}).get("mac", {}).get("code")


class ConnectorVersions:
    def __init__(self, settings, git, bucket, github, *, require, say, clock, sleep,
                 fetch=web.fetch, wait_s=WAIT_S):
        self._wait_s = wait_s
        self._address = settings.environment.address
        self._git, self._bucket, self._github = git, bucket, github
        self._require, self._say, self._clock, self._sleep = require, say, clock, sleep
        self._fetch = fetch
        self._scratch = None
        #: By `Version`, the folder of each one found: a release finds it, then deploys it.
        self._found = {}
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
        answered, served = current is not None, _version_of(current)
        if wanted is None:
            if served:
                self._say(f"connector version: {full[:12]} has none, so none is served from now on")
            return Shipping(front=served is not None, code=None, known=front_changed or answered)
        if not answered:
            if not front_changed and wanted == self._git.connector_code(front_commit):
                self._say(f"connector version {wanted}: that of the commit the front server runs")
                return Shipping(front=False, code=wanted, known=False)
            self._say(f"{self._address}/connector/current could not be read, so which connector "
                      "version is offered now is not known")
        waits, folder = self._waits(), None
        if not answered:
            folder = self._offered(current)
            served = _version_of(folder and _report(folder))
        own, why = self._own(full, served)
        if not front_changed and (own == waits or own is None and waits is None):
            self._say(f"connector version {wanted}: " + (
                "waits for a signature already" if own else f"nothing to do, since {why}"))
            return Shipping(False, served and served.code, known=answered,
                            waiting=own and own.code, mac=_mac_of(current))
        waiting = waited = short = None
        if own:
            try:
                waiting = self._find(own, full)
                if (waiting / SIGNATURE).exists():
                    self._say(f"connector version {wanted}: found with its signature, and offered")
                    folder, waiting = waiting, None
                else:
                    self._say(f"connector version {wanted}: found, and waits for a signature")
                    if waits not in (None, own):
                        waited = self._still(waits, "goes too, in case it is signed meanwhile")
            except NotHad as exc:
                short = str(exc)
                if self._require:
                    raise DeployFailed(f"the connector version {wanted} of {full[:12]} cannot be "
                                       f"had: {short}. Neither service was touched "
                                       "(--require-connector)") from None
                self._say(f"connector version {wanted}: cannot be had: {short}")
                if not front_changed:
                    self._say("the front server is not deployed for it")
                    return Shipping(False, served and served.code, known=answered, short=short,
                                    waiting=waits and waits.code, mac=_mac_of(current))
                waiting = self._still(waits, "goes on waiting for a signature")
        if folder is None and answered and served:
            folder = self._offered(current)
        report = _report(folder) if folder else {}
        return Shipping(True, report.get("code"), folder=folder, short=short,
                        waiting=waiting and _report(waiting)["code"], waiting_folder=waiting,
                        waited=waited and waits.code, waited_folder=waited, mac=_mac_of(report))

    def _own(self, full, offered):
        """`(the commit's own `Version` when it is to wait for a signature, why or why not)`, given the
        `Version` offered. An older one is never put up: no printer connector would take it."""
        own = Version(self._git.connector_code(full), self._git.connector_built(full))
        if offered is None:
            return own, "there is none to compare it with"
        if own.code == offered.code:
            return None, f"{own.code} is the one offered"
        if own.built <= offered.built:
            return None, f"{own.code} was built before {offered.code}, which is offered"
        changes = self._git.connector_code_changes(offered.code, full)
        if changes == []:
            return None, f"{own.code} differs from {offered.code}, which is offered, in no file of its code"
        return own, f"{changes[0]} and {len(changes) - 1} more files changed" if changes else \
            "what is offered is not known here"

    def due(self, full, front_commit):
        """The `Due` of the commit `full`, without a question to GitHub or R2."""
        wanted, current = self._git.connector_code(full), self._current()
        offered = _version_of(current)
        code = self._git.connector_code(front_commit) if current is None else \
            offered and offered.code
        if wanted is None or wanted == code:
            return Due(wanted, code, False, f"{wanted or 'none'} is the one offered")
        own, why = self._own(full, offered)
        if own and own == self._waits():
            return Due(wanted, code, False, f"{wanted} waits for a signature already", True)
        return Due(wanted, code, own is not None, why)

    def make_ready(self, full):
        """Have the commit's connector version in the connector bucket, its build waited for.
        `NotHad` when it cannot be, `NoMac` when only for want of a Mac."""
        self._find(Version(self._git.connector_code(full), self._git.connector_built(full)), full)

    def _still(self, waits, said):
        """The files of the connector version that waits at the front server now, or None."""
        if waits is None:
            return None
        try:
            folder = self._from_bucket(waits)
        except (Absent, NotHad) as exc:
            self._say(f"connector version {waits.code}, which waits for a signature, cannot be had "
                      f"either: {exc or 'it is not in the connector bucket'}")
            return None
        self._say(f"connector version {waits.code} {said}")
        return folder

    def _offered(self, current):
        """The files of the connector version to offer, or None: the signed one offered now; else the
        newest signed one of the connector bucket; else, before the first signature, the one served now."""
        if current and "signed" in current:
            try:
                return self._signed_files(current)
            except NotHad as exc:
                self._say(f"connector version {current['code']}, offered now, cannot be had: {exc}")
        try:
            folder = self._newest_signed()
            self._say(f"the front server offers {_report(folder)['code']}, the newest signed one of "
                      "the connector bucket")
            return folder
        except NotHad as exc:
            why = str(exc)
        if current and "signed" not in current:
            try:
                folder = self._served_files(current)
                self._say(f"the front server goes on offering {current['code']}, which has no "
                          "signature")
                return folder
            except NotHad as exc:
                why = str(exc)
        if self._require:
            raise DeployFailed(f"no connector version can be had to offer: {why}. Neither service "
                               "was touched (--require-connector)")
        self._say(f"WARNING: the front server ships with NO connector version to offer, since none "
                  f"can be had: {why}. The download addresses answer \"not found\" until a later "
                  "deploy ships one, and a printer connector goes on with the one it has. Deploy "
                  "again once the cause is gone")
        return None

    # The one served now.

    def _get(self, path, limit, read):
        """What `read(status, headers, data)` makes of a download address's answer. While that is
        None, or nothing answers, it is asked again after each wait of `AGAIN_S`."""
        found = None
        for wait in (0, *AGAIN_S):
            if wait:
                self._sleep(wait)
            try:
                found = read(*self._fetch("GET", f"{self._address}/connector/{path}",
                                          limit=limit))
            except Exception:                              # As good as no answer.
                continue
            if found is not None:
                break
        return found

    def _current(self):
        """What `/connector/current` says: its object, with every file in `files`, each once by the
        name to download it by, those of a Mac program of an earlier code too; `{"code": None}` when the
        front server serves none, None when it cannot be read."""
        return self._get("current", 1 << 16, self._read_current)

    @staticmethod
    def _read_current(status, headers, data):
        if status == 404:
            # Railway or Cloudflare says "not found" too, while the front server is away.
            return {"code": None} if headers.get(VERSION_HEADER) else None
        try:
            current = json.loads(data) if status == 200 else None
            earlier = current.get("earlier", {})
            said = {**current["files"], **(earlier["mac"]["files"] if earlier else {})}
            files = current["files"] = {name: file for name, file in said.items()
                                        if FORMER_NAMES.get(name) not in said}
            right = set(earlier) <= {"mac"} \
                and all(CODE.fullmatch(each["code"])
                        and github_module.BUILT.fullmatch(each["built"])
                        for each in (current, *earlier.values())) \
                and {FORMER_NAMES.get(name, name) for name in files} == set(github_module.FILES) \
                and all(type(file["size"]) is int and 0 < file["size"] <= github_module.MAX_FILE
                        and SHA256.fullmatch(file["sha256"]) for file in files.values())
        except (ValueError, KeyError, TypeError, AttributeError):
            right = False
        return current if right else None

    def _waits(self):
        """The `Version` that waits for a signature at the front server, or None for none or not
        known: then the commit's own is put up again, which does no harm."""
        def read(status, headers, data):
            if status == 204 or status == 404 and headers.get(VERSION_HEADER):
                return ()
            return (_version_of(json.loads(data)),) if status == 200 else None

        return (self._get("waiting", 1 << 16, read) or (None,))[0]

    @_stops_no_deploy
    def _signed_files(self, current):
        """The files of the signed connector version offered now, held to its signature: from the
        connector bucket, which is given the signature, else from the download addresses."""
        signed = current["signed"]
        statement, signature = signed["statement"].encode(), signed["signature"].encode()
        version = _version_of(json.loads(statement))
        try:
            folder = self._from_bucket(version)
        except (Absent, NotHad):
            folder = self._written({**self._downloaded(current), github_module.REPORT: statement})
        if (folder / SIGNATURE).exists():
            return folder
        (folder / SIGNATURE).write_bytes(signature)
        self._bucket.check(version.name, folder)
        try:
            self._bucket.put(version.name, folder)
        except NotHad as exc:
            self._say(f"the signature of connector version {version.code} was not stored: {exc}")
        return folder

    @_stops_no_deploy
    def _served_files(self, current):
        """The files of the unsigned connector version served now: from PenguinSlicer's own download
        addresses, held to the SHA-256 given there."""
        files, mac = self._downloaded(current), current.get("earlier", {}).get("mac")
        earlier = {"earlier": {"mac": {k: mac[k] for k in ("code", "built")}}} if mac else {}
        report = {"format": github_module.FORMAT, "code": current["code"],
                  "built": current["built"], **_abilities(current.get("abilities")),
                  "files": {name: sized(data) for name, data in files.items()}, **earlier}
        return self._written({**files, github_module.REPORT: json.dumps(report).encode()})

    def _downloaded(self, current):
        files = {}
        for address, file in current["files"].items():
            named = {k: file[k] for k in ("size", "sha256")}
            data = self._get(address, github_module.MAX_FILE, lambda status, _, data:
                             data if status == 200 and sized(data) == named else None)
            if data is None:
                raise NotHad(f"{self._address}/connector/{address} does not answer with the file "
                             "it names")
            files[FORMER_NAMES.get(address, address)] = data
        return files

    @_stops_no_deploy
    def _newest_signed(self):
        """The files of the connector version of the bucket that is signed and was built last."""
        signed = [each["version"] for each in self._bucket.list() if each["whole"] and each["signed"]]
        if not signed:
            raise NotHad("the connector bucket holds no signed one")
        name = max(signed, key=lambda name: name.partition("-")[2])
        try:
            return self._from_bucket(name)
        except Absent:
            raise NotHad(f"{name} is no longer in the connector bucket") from None

    # The commit's own.

    def _folder(self):
        self._scratch = self._scratch or Path(tempfile.mkdtemp(prefix="penguinslicer-connector-"))
        return Path(tempfile.mkdtemp(dir=self._scratch))

    def _written(self, files):
        folder = self._folder()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        return folder

    def _from_bucket(self, version):
        folder = self._folder()
        self._bucket.get(getattr(version, "name", version), folder)
        return folder

    @_stops_no_deploy
    def _find(self, version, full):
        """The files of the commit's own connector version: from the connector bucket, else from
        the build GitHub made of it, which is then stored."""
        if version not in self._found:
            try:
                self._found[version] = self._from_bucket(version)
            except Absent:
                self._found[version] = self._stored(version, self._built(version, full))
        return self._found[version]

    def _stored(self, version, files):
        folder = self._written(files)
        try:
            self._bucket.put(version.name, folder)
        except NotHad as exc:
            raise NotHad(f"it was built, and could not be stored ({exc})") from None
        self._say(f"connector version {version.code}: taken from GitHub's results, checked and stored")
        return folder

    def _ask_again(self, run, commit, mac_alone):
        # Past a day a job run again finds nothing of the other systems to pack: a new build then.
        if mac_alone and not self._github.keeps_the_others(run):
            self._ask_for_build(commit)
        else:
            self._github.run_again(run["id"])

    def _ask_for_build(self, commit):
        if self._git.connector_commit(self._git.main_tip()) != commit:
            raise NotHad("GitHub builds main's newest commit alone, and that holds a later one")
        self._github.ask_for_build()

    def _built(self, version, full):
        """The files of the accepted build, waited for and asked for with the option only. `NoMac`
        when it lacks its Mac jobs alone, for want of a Mac."""
        code = version.code
        try:
            commit = self._git.connector_commit(full)
            if not self._git.on_main(commit):
                raise NotHad(f"{commit[:12]}, which last changed it, is not on main")
            state, found = self._look(version, commit)
        except (GitHubError, config.Refused) as exc:
            raise NotHad(str(exc)) from None
        end, asked, said, again = self._clock() + self._wait_s, False, False, set()
        no_mac = None                            # Why, while the newest run lacked only Macs.
        while state != "accepted":
            if state == "no_computer":
                run, why, mac_alone = found
                no_mac = why if mac_alone else None
            if no_mac and not self._require:
                raise NoMac(why)
            if state == "failed" or not self._require:
                raise NotHad(why if state == "no_computer" else found)
            if state == "gone" and not asked:
                try:
                    self._ask_for_build(commit)
                except GitHubError as exc:
                    raise NotHad(str(exc)) from None
                asked = True
                self._say(f"connector version {code}: asked GitHub to build it again")
            if state == "no_computer":
                # Its number and its attempt: one asked for again is a moment in being seen so.
                attempt = (run["id"], run.get("run_attempt"))
                most = MAC_AGAIN if mac_alone else AGAIN
                if attempt not in again:
                    if len(again) >= most and mac_alone:
                        raise NoMac(why)
                    if len(again) >= most:
                        raise NotHad(f"{why}, asked for again {most} times")
                    try:
                        self._ask_again(run, commit, mac_alone)
                    except GitHubError as exc:
                        raise NotHad(str(exc)) from None
                    again.add(attempt)
                    if mac_alone:
                        end = min(end, self._clock() + MAC_WAIT_S)
                    self._say(f"connector version {code}: {why}; asked for again "
                              f"({len(again)} of {most})")
            if self._clock() >= end and no_mac:
                raise NoMac(no_mac)
            if self._clock() >= end:
                raise NotHad(f"no build of it finished in {self._wait_s // 60} minutes of waiting")
            if not said:
                self._say(f"connector version {code}: waiting for GitHub's build of {commit[:12]}")
            said = True
            self._sleep(POLL_S)
            try:
                state, found = self._look(version, commit)
            except (GitHubError, config.Refused) as exc:
                # One silence in half an hour is no reason to stop a wait.
                self._say(f"connector version {code}: {exc}; asked again")
        return found

    def _look(self, version, commit):
        """`("accepted", files)`, or a state and its reason: "building"; "failed", the newest
        build failed or gave results refused; "gone", no build has results GitHub still keeps;
        and "no_computer" with the run, its reason and whether only Macs were missing: GitHub had no
        computer free for a job of the newest build, and nothing else failed."""
        known = {commit: True}

        def of_main(head):
            if head not in known:
                known[head] = re.fullmatch(r"[0-9a-f]{40}", head) is not None \
                    and self._git.on_main(head) and self._git.connector_commit(head) == commit
            return known[head]

        runs = [run for run in self._github.runs(commit)
                if refusal(run, commit, of_main) is None]
        states = []
        for run in sorted(runs, key=lambda run: str(run.get("created_at")), reverse=True):
            name = f"GitHub's build {run.get('id')} of {commit[:12]}"
            if run.get("status") != "completed":
                states.append(("building", f"{name} has not finished"))
            elif run.get("conclusion") != "success" and (
                    jobs := self._github.without_a_computer(run["id"])):
                states.append(("no_computer", (run, f"GitHub had no computer free for "
                                               f"{', '.join(jobs)} of {name}",
                                               checks.MAC_JOBS.issuperset(jobs))))
            elif run.get("conclusion") != "success":
                states.append(("failed", f"{name} did not succeed ({run.get('conclusion')})"))
            else:
                try:
                    return "accepted", accepted_files(self._github.results(run), *version,
                                                      run["head_sha"])
                except Gone:
                    states.append(("gone", f"GitHub no longer keeps the results of {name}"))
                except NotAccepted as exc:
                    states.append(("failed", f"{name} was refused: {exc}"))
        building = [each for each in states if each[0] == "building"]
        return (building or states or [("gone", f"GitHub has no build of {commit[:12]}")])[0]

    # Around the front server's deploy.

    def place(self, tree):
        """Put the files among those sent to Railway."""
        folder = Path(tree) / FOLDER
        for found, where in ((self.shipping.folder, folder),
                             (self.shipping.waiting_folder, folder / WAITING),
                             (self.shipping.waited_folder, folder / WAITED)):
            if found is not None:
                where.mkdir(parents=True, exist_ok=True)
                for file in found.iterdir():
                    shutil.copyfile(file, where / file.name)

    def clear_up(self):
        """After a deploy that shipped a connector version: delete all but the newest `KEPT` and
        those shipped. A failure is said and stops nothing."""
        shipped = [each for each in (self.shipping.folder, self.shipping.waiting_folder,
                                     self.shipping.waited_folder) if each]
        if not shipped:
            return
        try:
            kept = {_version_of(_report(folder)).name for folder in shipped}
            newest = sorted(self._bucket.list(), key=lambda each: each["stored_at"], reverse=True)
            for each in newest[KEPT:]:
                if each["version"] not in kept:
                    self._bucket.delete(each["version"])
                    self._say(f"connector version {each['version']}: deleted from the connector "
                              "bucket")
        except NotHad as exc:
            self._say(f"the connector bucket was not cleared up: {exc}")
        except Exception as exc:
            self._say("the connector bucket was not cleared up: an unexpected error "
                      f"({type(exc).__name__})")

    def close(self):
        """Remove the folders made here."""
        if self._scratch is not None:
            shutil.rmtree(self._scratch, ignore_errors=True)
