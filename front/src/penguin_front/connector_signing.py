"""The signature of a connector version, and taking one for the connector version that waits
(README-details.md, "The signature of a connector version"; contracts/wizard-front-server.md, "The
signature of a connector version").

A connector version's statement is its `version.json`, byte for byte as GitHub's build wrote it. The owner
signs it with minisign on their own computer, and a printer connector takes only a version whose statement
is signed by one of the public keys built into it. The front server checks with the same keys, in
`delivery/connector-rust/public-keys.txt`.

The deploy command gives the front server the connector version to offer and, when the newest has no
signature yet, that one too, which waits:

- `GET /connector/waiting` answers the statement of the one that waits, `204` when none does.
- `POST /connector/waiting` takes its signature, with no sign-in: only the owner can have made one. It is
  kept in the state bucket (`connector-signatures/`) before the version is offered, so a restart and a
  second front server find it there (`Versions.look`, at start and every `LOOK_S`).

Nothing else can be sent here: a signature that is not valid for the version that waits is refused, and no
more than `MAX_SIGNATURE` bytes are read. Both answer in plain sentences, which the signing script
(`deploy/sign-connector.sh`) shows."""

import threading
from dataclasses import replace

import minisign
from flask import Response, request

from .buckets import BucketUnavailable, NotFound
from .context import context
from .every import Every
from .settings import SettingError

KEYS_SETTING = "PENGUIN_CONNECTOR_KEYS_FILE"
PREFIX = "connector-signatures/"
#: Far above the 300 bytes of one.
MAX_SIGNATURE = 2048
#: How often the front server at work looks for a signature that another one took.
LOOK_S = 60


class NotValid(Exception):
    """Not a signature of the statement by one of the public keys."""


def read_keys(path):
    """The public keys of the file, one to a line; `#` begins a remark."""
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
        return tuple(minisign.PublicKey.from_base64(line) for line in lines
                     if line and not line.startswith("#"))
    except (OSError, ValueError, minisign.Error):
        raise SettingError(KEYS_SETTING, f"{path} cannot be read as public keys, one to a "
                                         "line") from None


def checked(statement, signature, keys):
    """The signature, in minisign's own form, when one of `keys` made it over `statement`; else
    `NotValid`."""
    try:
        read = minisign.Signature.from_bytes(signature)
    except (minisign.Error, ValueError):
        raise NotValid from None
    for key in keys:
        try:
            key.verify(statement, read)
        except minisign.Error:
            continue
        # The printer connector takes no signature of minisign's old form.
        if read.is_prehashed():
            return bytes(read).decode() + "\n"
    raise NotValid


class Versions:
    """The connector version offered, the one that waits for a signature, and the one that waited until
    the last deploy, whose signature may have been taken while it ran; None for none."""

    def __init__(self, offered, waiting, waited=None, *, keys, bucket, log):
        self._keys, self._bucket, self._log = keys, bucket, log
        self._changing = threading.Lock()
        self.offered, self.waiting, self.waited = offered, waiting, waited
        #: The names in their code, kept in what a connector's error sends to Sentry.
        known = [version for version in (offered, waiting, waited) if version]
        self.known_functions = frozenset().union(*(version.known_functions for version in known))
        self.known_classes = frozenset().union(*(version.known_classes for version in known))

    def __bool__(self):
        return bool(self.offered or self.waiting)

    def abilities_on(self, os):
        offered = self.offered
        return None if offered is None else offered.abilities_on(os)

    def look(self):
        """Offer a version that is not offered yet once its signature is there: in the state bucket, or
        beside it as the deploy brought it."""
        for version in filter(None, (self.waiting, self.waited)):
            try:
                signature = version.signature.encode() if version.signature else \
                    self._bucket.get(_name(version))[0]
                self._offer(version, checked(version.statement, signature, self._keys))
            except NotFound:
                continue
            except (BucketUnavailable, NotValid) as exc:
                self._log.write("connector_signature_not_read", code_of=version.code,
                                detail=str(exc) or "it is not valid")

    def accept(self, waiting, signature):
        """Keep the signature of the version that waits, and offer that version. `NotValid`,
        `BucketUnavailable`."""
        signature = checked(waiting.statement, signature, self._keys)
        self._bucket.put(_name(waiting), signature.encode())
        self._offer(waiting, signature)

    def _offer(self, version, signature):
        with self._changing:
            if version is self.waiting:
                self.waiting = self.waited = None
            elif version is self.waited:
                self.waited = None
            else:
                return
            self.offered = replace(version, signature=signature)
        self._log.write("connector_version_offered", code_of=version.code, built=version.built)


def _name(version):
    return f"{PREFIX}{version.name}.minisig"


def register(app):
    app.add_url_rule("/connector/waiting", "connector_waiting", waiting, methods=["GET"])
    app.add_url_rule("/connector/waiting", SIGNING, sign, methods=["POST"])
    ctx = app.extensions["penguin_front"]
    ctx["loops"].append(Every(ctx["clock"], LOOK_S, ctx["connector_versions"].look,
                              ctx["log"], "connector_signature"))


#: The route that takes a signature from outside the page (from_wizard.py).
SIGNING = "connector_sign"


def _said(status, words):
    return Response(words + "\n", status, content_type="text/plain; charset=utf-8")


def waiting():
    version = context()["connector_versions"].waiting
    if version is None:
        return Response(status=204)
    return Response(version.statement, 200, content_type="application/json")


def sign():
    versions = context()["connector_versions"]
    version = versions.waiting
    if version is None:
        return _said(409, "No connector version waits for a signature.")
    if request.content_length is None or request.content_length > MAX_SIGNATURE:
        return _said(413, "PenguinSlicer did not take the signature: it is too long.")
    try:
        versions.accept(version, request.get_data())
    except NotValid:
        return _said(400, "PenguinSlicer did not take the signature: it is not a valid one for "
                          f"the connector version that waits, {version.code}.")
    except BucketUnavailable:
        return _said(503, "PenguinSlicer could not keep the signature, so the connector version "
                          f"{version.code} still waits. Run this again.")
    return _said(200, f"PenguinSlicer now offers the connector version {version.code}.")
