"""The R2 calibration run, an agent's: the front server's bucket interface's tests
(`make -C front test-r2`) against a real R2 bucket of the run's own, made and deleted here.

    python -m penguin_deploy r2-calibration

It needs only what an agent holds: `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN` and
`POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID`. It makes a throwaway bucket named
`penguinslicer-calibration-` and eight random hexadecimal digits, derives R2's S3 keys from
the token as Cloudflare documents (the access key id is the token's id, the secret the
SHA-256 of the token's value; docs/orchestration/phase-3/trials/r2.md), runs the tests with
those keys, and deletes the bucket, which the tests leave empty. The keys are given to the
tests' process only: they stay on this machine and never reach Railway. Never the state
bucket or the log bucket, nor the owner's credentials (`config.guard_calibration_bucket`).
"""

import hashlib
import secrets
import subprocess

from . import config

TOKEN_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN"
ACCOUNT_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"


def keys_from_token(token_id, token):
    """R2's S3 keys derived from a Cloudflare token: (access key id, secret access key)."""
    return token_id, hashlib.sha256(token.encode()).hexdigest()


def calibrate(settings, cloudflare, environ, *, say, run=subprocess.run,
              front=config.REPOSITORY / "front", name=None):
    """Make the bucket, run the tests against it, delete it; the tests' status, or 1 when
    the bucket could not be deleted (named, to delete by hand)."""
    name = config.guard_calibration_bucket(
        name or config.CALIBRATION_BUCKET_PREFIX + secrets.token_hex(4))
    key_id, secret = keys_from_token(cloudflare.token(), environ[TOKEN_VARIABLE])
    cloudflare.create_bucket(name)
    say(f"bucket {name}: made for this run")
    status = 1
    try:
        # Nothing of the hosted service's, nor any owner's credential, reaches the tests.
        child = {k: v for k, v in environ.items()
                 if not k.startswith(("PENGUIN_", "PENGUINSLICER_"))}
        child.update({
            "PENGUIN_R2_ENDPOINT": settings.r2_endpoint_for(environ[ACCOUNT_VARIABLE]),
            "PENGUIN_R2_ACCESS_KEY_ID": key_id, "PENGUIN_R2_SECRET_ACCESS_KEY": secret,
            "PENGUIN_R2_CALIBRATION_BUCKET": name})
        status = run(["make", "-C", str(front), "test-r2"], env=child).returncode
    finally:
        try:
            cloudflare.delete_bucket(name)
            say(f"bucket {name}: deleted")
        except Exception as exc:          # noqa: BLE001 - reported, the run then fails
            say(f"bucket {name}: NOT deleted ({exc}); delete it in Cloudflare's dashboard "
                "(R2, the bucket, Settings) once it is empty")
            status = 1
    say("the R2 calibration run " + ("passed" if status == 0 else "failed: a test that "
        "passes against the fake and fails here is a difference; correct the fake "
        "(front/tests/r2_fake.py) and its mark, then the code"))
    return status
