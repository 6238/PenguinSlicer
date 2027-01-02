"""The connector bucket's files, for the deploy command (README-details.md, "The connector version
and its download addresses"):

    python -m penguin_front connector-bucket list
    python -m penguin_front connector-bucket get <version> <folder>
    python -m penguin_front connector-bucket put <version> <folder>
    python -m penguin_front connector-bucket delete <version>
    python -m penguin_front connector-bucket check <version> <folder>

`<version>` is the connector version's code id and build time, `0123456789ab-20261223T160000Z`: the
same code merged again is another version. The running front server never reads this bucket. The deploy command runs this in its own
process and gives it the bucket's name, R2's address and keys in the environment
(`SETTINGS`); it refuses any bucket but the connector bucket. A connector version lies under
`versions/<version>/`, its `version.json` written last and deleted first, so one that lacks it
counts as absent; one that has it is never written again, but for the owner's signature, which
comes later (`version.json.minisig`). What passes in either direction is held to the rule a front
server's start holds it to (`connector_versions.load`), its signature to the checkout's public keys.
`check` holds a folder to the same and asks the bucket nothing.

`list` prints one JSON line for each connector version: `{"version", "stored_at", "whole",
"signed"}`; one stored before versions had a build time in their name is listed by its code id alone,
and can only be deleted. The status is 0 when done, 1 when R2 or the files failed (the reason, never a secret, on the last line of
standard error), 2 for an argument or a setting refused, 3 when `get` finds none."""

import json
import re
from pathlib import Path

from . import connector_signing, connector_versions
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .r2 import R2Bucket
from .settings import CHECKOUT, SettingError

BUCKET = "penguinslicer-connector"
SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
            "PENGUIN_CONNECTOR_BUCKET")
PREFIX = "versions/"
FILES = (*(download.name for download in connector_versions.DOWNLOADS),
         connector_versions.VERSION_FILE)
SIGNATURE = connector_versions.SIGNATURE_FILE
NAME = re.compile(r"[0-9a-f]{12}-\d{8}T\d{6}Z")
OF_BEFORE = connector_versions.CODE
#: The public keys of the checkout this runs in, which is what a release ships.
KEYS = CHECKOUT / "delivery" / "connector-rust" / "public-keys.txt"
FAILED, REFUSED, ABSENT = 1, 2, 3
#: How long a request waits to connect or for the next bytes (*proposed*): a deploy never waits long
#: for the connector.
TIMEOUT_S = 10
WORDS = {"list": 0, "get": 2, "put": 2, "delete": 1, "check": 2}


def main(argv, *, environ, stdout, stderr, clock, transport=None, keys_file=KEYS):
    def refuse(reason, status=REFUSED):
        print(f"connector-bucket: {reason}", file=stderr)
        return status

    if not argv or WORDS.get(argv[0]) != len(argv) - 1:
        return refuse("list, get <version> <folder>, put <version> <folder>, delete <version> or "
                      "check <version> <folder>")
    command, given = argv[0], argv[1:]
    if given and not (NAME.fullmatch(given[0])
                      or command == "delete" and OF_BEFORE.fullmatch(given[0])):
        return refuse(f"{given[0]!r} is not a connector version's code id and build time")
    if command == "check":
        try:
            _whole(Path(given[1]), given[0], connector_signing.read_keys(keys_file))
        except (SettingError, OSError) as exc:
            return refuse(str(exc), FAILED)
        return 0
    for name in SETTINGS:
        if not environ.get(name):
            return refuse(f"{name} is not set")
    if environ["PENGUIN_CONNECTOR_BUCKET"] != BUCKET:
        return refuse(f"only the bucket {BUCKET} is touched")
    bucket = R2Bucket(environ["PENGUIN_R2_ENDPOINT"], BUCKET, environ["PENGUIN_R2_ACCESS_KEY_ID"],
                      environ["PENGUIN_R2_SECRET_ACCESS_KEY"], clock, transport=transport,
                      timeout_s=TIMEOUT_S)
    try:
        keys = connector_signing.read_keys(keys_file)
        if command == "list":
            for version in versions(bucket):
                print(json.dumps(version), file=stdout)
        elif command == "get":
            get(bucket, given[0], Path(given[1]), keys)
        elif command == "put":
            put(bucket, given[0], Path(given[1]), keys)
        else:
            delete(bucket, given[0])
    except NotFound:
        return refuse(f"the bucket holds no connector version {given[0]}", ABSENT)
    except (BucketUnavailable, SettingError, OSError) as exc:
        return refuse(str(exc), FAILED)
    finally:
        bucket.close()
    return 0


def versions(bucket):
    """Each connector version: when its newest file but the signature was stored, whether it is whole and
    whether it is signed. A name of another form is nobody's here and is left alone."""
    found = {}
    for entry in bucket.list(PREFIX):
        of, _, name = entry.name.removeprefix(PREFIX).partition("/")
        if not (NAME.fullmatch(of) or OF_BEFORE.fullmatch(of)) or name not in (*FILES, SIGNATURE):
            continue
        version = found.setdefault(of, {"version": of, "stored_at": 0.0, "whole": False,
                                        "signed": False})
        if name == SIGNATURE:
            version["signed"] = True
            continue
        version["stored_at"] = max(version["stored_at"], entry.stored_at)
        version["whole"] |= name == connector_versions.VERSION_FILE
    return [found[of] for of in sorted(found)]


def _whole(folder, name, keys):
    """The folder's connector version, held to the start's rule and to `name`."""
    version = connector_versions.load(folder, keys)
    if version is None or version.name != name or version.earlier:
        raise SettingError(connector_versions.SETTING,
                           f"the folder does not hold the whole connector version {name}")
    return version


def get(bucket, of, folder, keys):
    """The connector version `of` written into the empty folder, with its signature when it has one;
    `NotFound` when absent."""
    report, _marker = bucket.get(f"{PREFIX}{of}/{connector_versions.VERSION_FILE}")
    try:
        files = {name: bucket.get(f"{PREFIX}{of}/{name}")[0] for name in FILES[:-1]}
    except NotFound as exc:
        raise BucketUnavailable(f"the connector version {of} has lost a file: {exc}") from None
    try:
        files[SIGNATURE] = bucket.get(f"{PREFIX}{of}/{SIGNATURE}")[0]
    except NotFound:
        pass
    for name, data in {**files, FILES[-1]: report}.items():
        (folder / name).write_bytes(data)
    _whole(folder, of, keys)


def put(bucket, of, folder, keys):
    """Store the folder's connector version, unless it is stored already, and its signature."""
    version = _whole(folder, of, keys)
    statement = f"{PREFIX}{of}/{FILES[-1]}"
    try:
        stored = bucket.get(statement)[0]
    except NotFound:
        for name in FILES[:-1]:
            bucket.put(f"{PREFIX}{of}/{name}", (folder / name).read_bytes())
        stored = version.statement
        try:
            bucket.put(statement, stored, if_absent=True)
        except ConditionFailed:
            raise BucketUnavailable(f"another deploy stored the connector version {of} at the "
                                    "same moment: run the deploy again") from None
    if version.signature is None:
        return
    if stored != version.statement:
        raise BucketUnavailable(f"the connector version {of} is stored with another version.json than "
                                "the one signed")
    bucket.put(f"{PREFIX}{of}/{SIGNATURE}", version.signature.encode())


def delete(bucket, of):
    """Remove a connector version, its report first, so that half of one is never whole."""
    for name in (*reversed(FILES), SIGNATURE):
        bucket.delete(f"{PREFIX}{of}/{name}")
