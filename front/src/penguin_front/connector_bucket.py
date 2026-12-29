"""The connector bucket's files, for the deploy command (README-details.md, "The connector version
and its download addresses"):

    python -m penguin_front connector-bucket list
    python -m penguin_front connector-bucket get <code id> <folder>
    python -m penguin_front connector-bucket put <code id> <folder>
    python -m penguin_front connector-bucket delete <code id>

The running front server never reads this bucket. The deploy command runs this in its own
process and gives it the bucket's name, R2's address and keys in the environment
(`SETTINGS`); it refuses any bucket but the connector bucket. A connector version lies under
`versions/<code id>/`, its `version.json` written last and deleted first, so one that lacks it
counts as absent; one that has it is never written again. What passes in either direction is
held to the rule a front server's start holds it to (`connector_versions.load`).

`list` prints one JSON line for each connector version: `{"code", "stored_at", "whole"}`. The
status is 0 when done, 1 when R2 or the files failed (the reason, never a secret, on the last line of
standard error), 2 for an argument or a setting refused, 3 when `get` finds none."""

import json
from pathlib import Path

from . import connector_versions
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .r2 import R2Bucket
from .settings import SettingError

BUCKET = "penguinslicer-connector"
SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
            "PENGUIN_CONNECTOR_BUCKET")
PREFIX = "versions/"
FILES = (*(download.file for download in connector_versions.DOWNLOADS),
         connector_versions.VERSION_FILE)
FAILED, REFUSED, ABSENT = 1, 2, 3
#: How long a request waits to connect or for the next bytes (*proposed*): a deploy never waits long
#: for the connector.
TIMEOUT_S = 10
WORDS = {"list": 0, "get": 2, "put": 2, "delete": 1}


def main(argv, *, environ, stdout, stderr, clock, transport=None):
    def refuse(reason, status=REFUSED):
        print(f"connector-bucket: {reason}", file=stderr)
        return status

    if not argv or WORDS.get(argv[0]) != len(argv) - 1:
        return refuse("list, get <code id> <folder>, put <code id> <folder> or "
                      "delete <code id>")
    command, given = argv[0], argv[1:]
    if given and not connector_versions.CODE.fullmatch(given[0]):
        return refuse(f"{given[0]!r} is not a code id")
    for name in SETTINGS:
        if not environ.get(name):
            return refuse(f"{name} is not set")
    if environ["PENGUIN_CONNECTOR_BUCKET"] != BUCKET:
        return refuse(f"only the bucket {BUCKET} is touched")
    bucket = R2Bucket(environ["PENGUIN_R2_ENDPOINT"], BUCKET, environ["PENGUIN_R2_ACCESS_KEY_ID"],
                      environ["PENGUIN_R2_SECRET_ACCESS_KEY"], clock, transport=transport,
                      timeout_s=TIMEOUT_S)
    try:
        if command == "list":
            for version in versions(bucket):
                print(json.dumps(version), file=stdout)
        elif command == "get":
            get(bucket, given[0], Path(given[1]))
        elif command == "put":
            put(bucket, given[0], Path(given[1]))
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
    """Each connector version, by code id: when its newest file was stored, and whether it is
    whole. A name of another form is nobody's here and is left alone."""
    found = {}
    for entry in bucket.list(PREFIX):
        code, _, name = entry.name.removeprefix(PREFIX).partition("/")
        if connector_versions.CODE.fullmatch(code) and name in FILES:
            version = found.setdefault(code, {"code": code, "stored_at": 0.0, "whole": False})
            version["stored_at"] = max(version["stored_at"], entry.stored_at)
            version["whole"] |= name == connector_versions.VERSION_FILE
    return [found[code] for code in sorted(found)]


def _whole(folder, code):
    """Hold the folder's connector version to the start's rule and to `code`."""
    version = connector_versions.load(folder)
    # What is stored is never written again, so one that waits for a system's program stays out.
    if version is None or version.code != code or version.earlier:
        raise SettingError(connector_versions.SETTING,
                           f"the folder does not hold the whole connector version {code}")


def get(bucket, code, folder):
    """The connector version `code` written into the empty folder; `NotFound` when absent."""
    report, _marker = bucket.get(f"{PREFIX}{code}/{connector_versions.VERSION_FILE}")
    try:
        files = {name: bucket.get(f"{PREFIX}{code}/{name}")[0] for name in FILES[:-1]}
    except NotFound as exc:
        raise BucketUnavailable(f"the connector version {code} has lost a file: {exc}") from None
    for name, data in {**files, FILES[-1]: report}.items():
        (folder / name).write_bytes(data)
    _whole(folder, code)


def put(bucket, code, folder):
    """Store the folder's connector version, unless it is stored already."""
    _whole(folder, code)
    try:
        bucket.get(f"{PREFIX}{code}/{connector_versions.VERSION_FILE}")
        return
    except NotFound:
        pass
    for name in FILES[:-1]:
        bucket.put(f"{PREFIX}{code}/{name}", (folder / name).read_bytes())
    try:
        bucket.put(f"{PREFIX}{code}/{FILES[-1]}", (folder / FILES[-1]).read_bytes(),
                   if_absent=True)
    except ConditionFailed:
        raise BucketUnavailable(f"another deploy stored the connector version {code} at the "
                                "same moment: run the deploy again") from None


def delete(bucket, code):
    """Remove a connector version, its report first, so that half of one is never whole."""
    for name in reversed(FILES):
        bucket.delete(f"{PREFIX}{code}/{name}")
