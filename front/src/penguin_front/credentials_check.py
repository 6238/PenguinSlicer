"""The check of the owner's R2 credentials, before anything is deployed (README-details.md,
"Trying the owner's credentials"):

    python -m penguin_front check-credentials

run by the setup command (`python -m penguin_deploy setup`, or `check-credentials` alone),
which gives it the settings below from the owner's secrets. The front server's credential
(`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`) writes one small file under the
prefix reserved for this, `credential-check/`, in the state bucket and in the log bucket, and
deletes it; the read-only credential (`PENGUIN_LOG_READER_*`) lists the log bucket and is
shown NOT to be able to write there (a file it did write is deleted with the front server's
credential). Nothing else of the front server reads that prefix: the log's readers and its
trim take only names of the log's own form, and the sweep only `sliced/`.

Each step prints one line, `ok: ...` or `FAILED: ...` with R2's answer, never a secret; the
status is 0 when every step passed, 1 when one failed, 2 when a setting is missing.
"""

import secrets

from .buckets import BucketUnavailable
from .r2 import R2Bucket

#: The prefix reserved for the check's own files, in both buckets.
PREFIX = "credential-check/"
SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
            "PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET", "PENGUIN_LOG_READER_ENDPOINT",
            "PENGUIN_LOG_READER_BUCKET", "PENGUIN_LOG_READER_ACCESS_KEY_ID",
            "PENGUIN_LOG_READER_SECRET_ACCESS_KEY")
_BODY = b"PenguinSlicer's check of its credentials; deleted at once.\n"


def main(argv, *, environ, stdout, stderr, clock, transport=None):
    def say(text):
        print(text, file=stdout, flush=True)

    for name in SETTINGS:
        if not environ.get(name):
            say(f"stopped: {name} is not set")
            return 2

    def bucket(endpoint, name, key_id, secret):
        return R2Bucket(environ[endpoint], environ[name], environ[key_id], environ[secret],
                        clock, transport=transport)

    front = {which: bucket("PENGUIN_R2_ENDPOINT", which, "PENGUIN_R2_ACCESS_KEY_ID",
                           "PENGUIN_R2_SECRET_ACCESS_KEY")
             for which in ("PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET")}
    reader = bucket("PENGUIN_LOG_READER_ENDPOINT", "PENGUIN_LOG_READER_BUCKET",
                    "PENGUIN_LOG_READER_ACCESS_KEY_ID", "PENGUIN_LOG_READER_SECRET_ACCESS_KEY")
    failed = False
    try:
        for which in ("PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET"):
            target = front[which]
            name = PREFIX + secrets.token_hex(8)
            try:
                target.put(name, _BODY)
                target.delete(name)
                say(f"ok: the front server's credential wrote and deleted a file in "
                    f"{target.bucket}")
            except BucketUnavailable as exc:
                failed = True
                say(f"FAILED: the front server's credential could not write in "
                    f"{target.bucket} ({exc})")
        try:
            reader.list(PREFIX)
            say(f"ok: the read-only credential listed {reader.bucket}")
        except BucketUnavailable as exc:
            failed = True
            say(f"FAILED: the read-only credential could not list {reader.bucket} ({exc})")
        name = PREFIX + secrets.token_hex(8)
        try:
            reader.put(name, _BODY)
        except BucketUnavailable:
            say(f"ok: the read-only credential could not write in {reader.bucket}")
        else:
            failed = True
            say(f"FAILED: the read-only credential COULD write in {reader.bucket}: it must be "
                "made again with \"Object Read only\"")
            try:
                front["PENGUIN_LOG_BUCKET"].delete(name)
            except BucketUnavailable:
                say(f"the file {name} it wrote is left in {reader.bucket}; the log bucket's "
                    "rule deletes it after ninety days")
    finally:
        for each in (*front.values(), reader):
            each.close()
    say("the owner's R2 credentials did NOT pass their check" if failed
        else "the owner's R2 credentials passed their check")
    return 1 if failed else 0
