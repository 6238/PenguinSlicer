"""The R2 calibration run, an agent's (the documents review's S1): a throwaway bucket of its
own, keys derived from the agents' token, the front server's bucket tests run against it, the
bucket deleted. Against the stand-in for Cloudflare; the tests' process is replaced."""

import hashlib
import subprocess

import pytest

from fakes import FakeCloudflare, filled_settings
from penguin_deploy import config
from penguin_deploy.r2_calibration import calibrate, keys_from_token

SETTINGS = filled_settings()
ENVIRON = {"POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "made-up-token-value",
           "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
           "PENGUINSLICER_R2_ACCESS_KEY_ID": "the-owners-key", "PENGUIN_DEV_IDENTITY": "1"}


class Tests:
    """The front server's `make test-r2`, replaced: what it was given, and its status."""

    __test__ = False                 # a stand-in, not a class of tests

    def __init__(self, status=0, cloudflare=None):
        self.status, self.cloudflare, self.seen = status, cloudflare, []

    def __call__(self, argv, env):
        buckets = self.cloudflare.buckets() if self.cloudflare else None
        self.seen.append((argv, env, buckets))
        return subprocess.CompletedProcess(argv, self.status)


def test_the_keys_are_the_tokens_id_and_the_sha256_of_its_value():
    assert keys_from_token("tok-1", "abc") == (
        "tok-1", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


def test_a_bucket_of_its_own_is_made_the_tests_run_on_it_and_it_is_deleted():
    cloudflare, said = FakeCloudflare(["penguinslicer-state", "penguinslicer-log"]), []
    tests = Tests(cloudflare=cloudflare)
    assert calibrate(SETTINGS, cloudflare, ENVIRON, say=said.append, run=tests) == 0
    [(argv, env, buckets_then)] = tests.seen
    name = env["PENGUIN_R2_CALIBRATION_BUCKET"]
    assert name.startswith("penguinslicer-calibration-") and name in buckets_then
    assert argv[:2] == ["make", "-C"] and argv[-1] == "test-r2"
    assert env["PENGUIN_R2_ACCESS_KEY_ID"] == "made-up-token-id"
    assert env["PENGUIN_R2_SECRET_ACCESS_KEY"] == hashlib.sha256(
        b"made-up-token-value").hexdigest()
    assert env["PENGUIN_R2_ENDPOINT"] == "https://acct.r2.cloudflarestorage.com"
    assert "PENGUIN_DEV_IDENTITY" not in env
    # Never the owner's credential, never the state or the log bucket; the bucket is gone.
    assert "the-owners-key" not in env.values()
    assert cloudflare.buckets() == ["penguinslicer-log", "penguinslicer-state"]
    assert said[0] == f"bucket {name}: made for this run" and said[-1].endswith("passed")
    # Nothing secret is said.
    assert not any("made-up-token-value" in s or env["PENGUIN_R2_SECRET_ACCESS_KEY"] in s
                   for s in said)


def test_a_failing_test_fails_the_run_and_the_bucket_is_still_deleted():
    cloudflare, said = FakeCloudflare(), []
    assert calibrate(SETTINGS, cloudflare, ENVIRON, say=said.append, run=Tests(1)) == 1
    assert cloudflare.buckets() == [] and "correct the fake" in said[-1]


def test_a_bucket_that_cannot_be_deleted_fails_the_run_and_is_named():
    cloudflare, said = FakeCloudflare(), []
    name = "penguinslicer-calibration-0a1b2c3d"
    cloudflare.held = (name,)
    assert calibrate(SETTINGS, cloudflare, ENVIRON, say=said.append, run=Tests(0),
                     name=name) == 1
    assert any(s.startswith(f"bucket {name}: NOT deleted") for s in said)


@pytest.mark.parametrize("name", ["penguinslicer-state", "penguinslicer-log", "website",
                                  "penguinslicer-calibration-x"])
def test_only_a_calibration_bucket_of_its_own_form_is_used(name):
    cloudflare = FakeCloudflare()
    with pytest.raises(config.Refused):
        calibrate(SETTINGS, cloudflare, ENVIRON, say=lambda s: None, run=Tests(), name=name)
    assert cloudflare.calls == []
