"""The check of the owner's R2 credential, before anything is deployed (README-details.md,
"Trying the owner's credential"):

    python -m penguin_front check-credentials

run by the setup command (`python -m penguin_deploy setup`, or `check-credentials` alone),
which gives it the settings below from the owner's secrets. The front server's credential
(`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`) writes one small file under the
prefix reserved for this, `credential-check/`, in the state bucket and in the log bucket, and
deletes it. Nothing else of the front server reads that prefix: the log's readers and its trim
take only names of the log's own form, and the sweep only `sliced/`. (There is no read-only
credential to try: the agents read the log bucket with keys derived from their Cloudflare
token, the owner's decision of Sat 2026-12-05.)

Each step prints one line, `ok: ...` or `FAILED: ...` with R2's answer, never a secret; the
status is 0 when every step passed, 1 when one failed, 2 when a setting is missing.
"""

import secrets

from .buckets import BucketUnavailable
from .r2 import R2Bucket

#: The prefix reserved for the check's own files, in both buckets.
PREFIX = "credential-check/"
SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
            "PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET")
_BODY = b"PenguinSlicer's check of its credential; deleted at once.\n"


def main(argv, *, environ, stdout, stderr, clock, transport=None):
    def say(text):
        print(text, file=stdout, flush=True)

    for name in SETTINGS:
        if not environ.get(name):
            say(f"stopped: {name} is not set")
            return 2
    failed = False
    for which in ("PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET"):
        target = R2Bucket(environ["PENGUIN_R2_ENDPOINT"], environ[which],
                          environ["PENGUIN_R2_ACCESS_KEY_ID"],
                          environ["PENGUIN_R2_SECRET_ACCESS_KEY"], clock, transport=transport)
        name = PREFIX + secrets.token_hex(8)
        try:
            target.put(name, _BODY)
            target.delete(name)
            say(f"ok: the front server's credential wrote and deleted a file in "
                f"{target.bucket}")
        except BucketUnavailable as exc:
            failed = True
            say(f"FAILED: the front server's credential could not write and delete in "
                f"{target.bucket} ({exc})")
        finally:
            target.close()
    say("the owner's R2 credential did NOT pass its check" if failed
        else "the owner's R2 credential passed its check")
    return 1 if failed else 0
