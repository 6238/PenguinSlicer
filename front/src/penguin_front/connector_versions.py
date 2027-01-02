"""Serving the printer connector as one executable: `GET /connector/current` and the download
addresses under `/connector/` (README-details.md, "The connector version and its download
addresses"; contracts/wizard-front-server.md, "The printer connector as one executable").

The files are one connector version, put into a folder (`PENGUIN_CONNECTOR_VERSION_DIR`) by the
deploy command. They are read once, at start, held to the folder's own `version.json` and kept in
memory, so nothing outside those five files is ever served and a change of the folder changes
nothing until the next start. A folder with no connector version is right: each address then
answers "not found", and a printer connector goes on with the code it has. A folder with half of
one, or one whose bytes differ from its `version.json`, stops the start, and so does a signature
(`version.json.minisig`) that is not valid. The folder's own `waiting/` holds the connector version that
waits for a signature, when one does, and its `waited/` the one that did until this deploy
(connector_signing.py); nothing in those two ever stops the start.

The program of one system may be of an earlier code than the others (`version.json`'s `earlier`):
GitHub had no Mac free. It is served at its address, but left out of `files` in the answer of
`/connector/current`. Every program ever released compares the one `code` there with its own and
takes its system's file from `files`; with none there it goes on with the code it has, having
downloaded nothing."""

import hashlib
import json
import re
from dataclasses import dataclass

from flask import Response, request

from . import connector_signing
from .answers import target_path
from .context import context
from .errors import FrontError
from .settings import SettingError

SETTING = "PENGUIN_CONNECTOR_VERSION_DIR"
FORMAT = 1
VERSION_FILE = "version.json"
#: The owner's signature of `version.json`, when there is one.
SIGNATURE_FILE = "version.json.minisig"
#: The folder of the one that waits for a signature, inside the folder of the one offered.
WAITING = "waiting"
#: The folder of the one that waited until this deploy, whose signature may have come during it.
WAITED = "waited"
#: The one other file the folder may hold.
README = "README.md"
CODE = re.compile(r"[0-9a-f]{12}")
BUILT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
#: A frame's `module:function`, and a class's name: what `names.json` may hold.
FUNCTION = re.compile(r"[a-z][a-z0-9_]{0,63}:[A-Za-z_][A-Za-z0-9_]{0,99}")
CLASS = re.compile(r"[A-Z][A-Za-z0-9]{0,99}")
#: The name of an ability.
ABILITY = re.compile(r"[a-z][a-z0-9_]{0,63}")
BINARY = "application/octet-stream"


@dataclass(frozen=True)
class Download:
    """One file of the connector version: its name, which is also its download address's under
    `/connector/`, its media type and the name a browser saves it under (None for none)."""
    name: str
    media_type: str
    saved_as: str | None


DOWNLOADS = (
    Download("mac", BINARY, "penguinslicer-connector"),
    Download("mac.zip", "application/zip", "penguinslicer-connector-mac.zip"),
    Download("windows.exe", BINARY, "penguinslicer-connector.exe"),
    Download("linux", BINARY, "penguinslicer-connector"),
    Download("names.json", "application/json", None),
)
#: The former name of `windows.exe` in the answer of `/connector/current` and as a download address, still
#: answered in both, for the printer connectors already on people's Windows computers. The one of
#: 19128e7db129, and every one before it, finds its size and SHA-256 under it and downloads from it; the one
#: of b2da336e6e71 reads the signed statement, and only downloads from it. Nothing new uses it.
#: It ends, here and everywhere, once `--report connectors` names no Windows computer with either or an
#: earlier one: one that still ran could never update again.
FORMER_NAMES = {"windows": "windows.exe"}

#: Each system's files, its program first.
SYSTEMS = {"mac": ("mac", "mac.zip"), "windows": ("windows.exe",), "linux": ("linux",)}
#: The systems by the word a printer connector's telemetry has for each (`platform.os`).
REPORTED_AS = {"macOS": "mac", "Windows": "windows", "Linux": "linux"}


@dataclass(frozen=True)
class Program:
    """Which code a program is of."""
    code: str
    built: str


@dataclass(frozen=True)
class Version:
    """A connector version held in memory: its code id, build time and files by file name;
    `earlier`, the `Program` of each system whose program is of an earlier code."""
    code: str
    built: str
    files: dict
    known_functions: frozenset
    known_classes: frozenset
    earlier: dict
    #: What its programs can do, by the names a printer connector lists (`version.json`'s
    #: `abilities`; empty when it names none, as a version of before does).
    abilities: frozenset = frozenset()
    #: The bytes of `version.json`, which the signature is of.
    statement: bytes = b""
    signature: str | None = None

    @property
    def name(self):
        """What the buckets call it. The code id alone names no connector version: the same code merged
        again is another, with its own build time."""
        return f"{self.code}-{re.sub('[-:]', '', self.built)}"

    @property
    def programs(self):
        """The `Program` served now for each of `SYSTEMS`."""
        return {system: self.earlier.get(system, Program(self.code, self.built))
                for system in SYSTEMS}

    def restart_brings(self, os, code):
        """The `Program` that a printer connector running `code` on `os` (a key of `REPORTED_AS`)
        would have after a restart, or None when a restart changes nothing. A system whose program
        is of an earlier code takes none, whatever it runs: see `current`."""
        system = REPORTED_AS.get(os)
        if system is None or system in self.earlier or code == self.code:
            return None
        return self.programs[system]

    def abilities_on(self, os):
        """What a printer connector on `os` (a key of `REPORTED_AS`) could do after a restart,
        or None when no program is served for that system. Nothing is known of a program of an
        earlier code, and no restart brings it."""
        system = REPORTED_AS.get(os)
        if system is None:
            return None
        return frozenset() if system in self.earlier else self.abilities

    def current(self):
        """The answer of `/connector/current`."""
        apart = {name for system in self.earlier for name in SYSTEMS[system]}
        earlier = {system: {"code": program.code, "built": program.built,
                            "files": self._said(SYSTEMS[system])}
                   for system, program in self.earlier.items()}
        return {"code": self.code, "built": self.built,
                "files": self._said(d.name for d in DOWNLOADS if d.name not in apart),
                **({"earlier": earlier} if earlier else {}),
                **({"abilities": sorted(self.abilities)} if self.abilities else {}),
                **({"signed": {"statement": self.statement.decode(), "signature": self.signature}}
                   if self.signature else {})}

    def _said(self, names):
        """The size and SHA-256 of each of these files by its name, and by its former one."""
        files = {name: {"size": len(self.files[name]), "sha256": _sha256(self.files[name])}
                 for name in names}
        return files | {former: files[name] for former, name in FORMER_NAMES.items() if name in files}


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def load(folder, keys=()):
    """The connector version in `folder`, its signature held to the public keys `keys` when it has one;
    None when it holds none; a `SettingError` naming what is wrong otherwise."""
    def unusable(what):
        return SettingError(SETTING, f"the folder {folder} holds no whole connector version: "
                                     f"{what}")

    names = {d.name for d in DOWNLOADS}
    try:
        found = {path.name for path in folder.iterdir()} - {README, WAITING, WAITED}
    except FileNotFoundError:
        raise SettingError(SETTING, f"there is no folder {folder}") from None
    if not found:
        return None
    try:
        statement = (folder / VERSION_FILE).read_bytes()
        report = json.loads(statement)
    except (OSError, ValueError):
        raise unusable(f"{VERSION_FILE} is missing or cannot be read") from None
    if not isinstance(report, dict) or report.get("format") != FORMAT \
            or not CODE.fullmatch(str(report.get("code"))) \
            or not BUILT.fullmatch(str(report.get("built"))) \
            or not isinstance(report.get("files"), dict) or set(report["files"]) != names:
        raise unusable(f"{VERSION_FILE} is not of its form")
    earlier = _earlier(report.get("earlier", {}), report["code"])
    if earlier is None:
        raise unusable(f"{VERSION_FILE} is not of its form in earlier")
    abilities = report.get("abilities", [])
    if not isinstance(abilities, list) or not all(
            isinstance(name, str) and ABILITY.fullmatch(name) for name in abilities):
        raise unusable(f"{VERSION_FILE} is not of its form in abilities")
    files = {}
    for name in sorted(names):
        try:
            files[name] = (folder / name).read_bytes()
        except OSError:
            raise unusable(f"{name} is missing or cannot be read") from None
        if report["files"][name] != {"size": len(files[name]), "sha256": _sha256(files[name])}:
            raise unusable(f"{name} is not the file {VERSION_FILE} names")
    functions, classes = _names(files["names.json"])
    if functions is None:
        raise unusable("names.json is not of its form")
    signature = None
    if SIGNATURE_FILE in found:
        try:
            signature = connector_signing.checked(statement, (folder / SIGNATURE_FILE).read_bytes(),
                                                  keys)
        except connector_signing.NotValid:
            raise unusable(f"{SIGNATURE_FILE} is not a valid signature of its {VERSION_FILE}") \
                from None
    return Version(code=report["code"], built=report["built"], files=files,
                   known_functions=functions, known_classes=classes, earlier=earlier,
                   abilities=frozenset(abilities), statement=statement, signature=signature)


def read(settings, *, bucket, log):
    """The `connector_signing.Versions` of the folder, whose signature may be in the state bucket
    `bucket`."""
    keys = connector_signing.read_keys(settings.connector_keys_file)
    folder = settings.connector_version_dir
    versions = connector_signing.Versions(
        load(folder, keys), *(_unsigned(folder / name, keys, log) for name in (WAITING, WAITED)),
        keys=keys, bucket=bucket, log=log)
    versions.look()
    return versions


def _unsigned(folder, keys, log):
    """The connector version in `folder` that is not offered yet; None for none, or for one that cannot
    be used: what is offered already is served whatever lies there."""
    if not folder.is_dir():
        return None
    try:
        return load(folder, keys)
    except SettingError as exc:
        log.write("connector_version_not_read", detail=str(exc))
        return None


def _earlier(given, code):
    """`version.json`'s `earlier` as `Program`s by system, or None."""
    try:
        programs = {system: Program(each["code"], each["built"]) for system, each in given.items()}
        right = set(programs) < set(SYSTEMS) and all(
            CODE.fullmatch(program.code) and program.code != code
            and BUILT.fullmatch(program.built) for program in programs.values())
    except (AttributeError, KeyError, TypeError):
        right = False
    return programs if right else None


def _names(data):
    """The names in `names.json`, or (None, None). They are kept in what is sent to Sentry, so
    only names are taken."""
    try:
        names = json.loads(data)
        functions, classes = names["functions"], names["classes"]
        right = all(FUNCTION.fullmatch(name) for name in functions) \
            and all(CLASS.fullmatch(name) for name in classes)
    except (ValueError, KeyError, TypeError):
        right = False
    return (frozenset(functions), frozenset(classes)) if right else (None, None)


def register(app):
    """Offer the addresses; called only with a relay."""
    app.add_url_rule("/connector/current", "connector_current", current, methods=["GET"])
    by_name = {download.name: download for download in DOWNLOADS}
    former = {name: by_name[now] for name, now in FORMER_NAMES.items()}
    for name, download in (by_name | former).items():
        app.add_url_rule(f"/connector/{name}", "connector_" + name.replace(".", "_"),
                         lambda download=download: _file(download), methods=["GET"])
    connector_signing.register(app)


def _served():
    version = context()["connector_versions"].offered
    if version is None:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()}: no connector version is served")
    return version


def _nosniff(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def current():
    return _nosniff(Response(json.dumps(_served().current()), 200,
                             content_type="application/json"))


def _file(download):
    response = Response(_served().files[download.name], 200, content_type=download.media_type)
    if download.saved_as is not None:
        response.headers["Content-Disposition"] = \
            f'attachment; filename="{download.saved_as}"'
    return _nosniff(response)
