"""The calibration run of the fake of R2 (tests/r2_fake.py): the bucket interface's tests
(tests/bucket_interface.py), which the fast suite runs against the fake, run against a real R2
bucket. Outside every suite; run by hand with `make -C front test-r2`, when the fake is being
extended or there is evidence that it and R2 differ. A test that passes against the fake and
fails here is a difference: correct the fake (and its SEEN or BELIEVED mark), then the code.

It reads four settings and fails at once, naming the first missing one:

- `PENGUIN_R2_ENDPOINT`, the account's address (`https://<account>.r2.cloudflarestorage.com`);
- `PENGUIN_R2_ACCESS_KEY_ID` and `PENGUIN_R2_SECRET_ACCESS_KEY`, a credential that may read and
  write that bucket;
- `PENGUIN_R2_CALIBRATION_BUCKET`, a throwaway bucket that is EMPTY: the run refuses to start
  on a bucket holding anything, and after each test deletes every file in it, all of which it
  wrote. Never name the state bucket or the log bucket.

It reaches the real R2 and waits real seconds (a copy onto itself must move the store time),
which no suite may do.
"""

import os
import time

import pytest

from bucket_interface import *  # noqa: F401,F403 - the interface's tests, collected here
from bucket_interface import CHUNK
from penguin_front.clock import RealClock
from penguin_front.r2 import R2Bucket

SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
            "PENGUIN_R2_CALIBRATION_BUCKET")
#: How far past the time a test let pass R2's store time may land: R2's clock is not this
#: machine's, and its times of a read are to the second.
SLACK = 5


def _setting(name):
    value = os.environ.get(name)
    if not value:
        pytest.exit(f"the calibration run needs {name} (see calibration/test_real_r2.py)",
                    returncode=2)
    return value


@pytest.fixture(scope="session")
def real_bucket():
    endpoint, key_id, secret, name = (_setting(each) for each in SETTINGS)
    bucket = R2Bucket(endpoint, name, key_id, secret, RealClock(), chunk_bytes=CHUNK)
    held = bucket.list("")
    if held:
        pytest.exit(f"the bucket {name} holds {len(held)} files: the calibration run writes "
                    "only to an empty throwaway bucket, and deletes what it wrote",
                    returncode=2)
    yield bucket
    bucket.close()


@pytest.fixture
def bucket(real_bucket):
    yield real_bucket
    for entry in real_bucket.list(""):
        real_bucket.delete(entry.name)


@pytest.fixture
def elapse():
    def elapse(seconds):
        # At least a second on R2's clock, whatever the test asked: enough to see a store
        # time move, and a real wait, which only this run may make.
        time.sleep(2)
        return 1
    return elapse


@pytest.fixture
def slack():
    return SLACK
