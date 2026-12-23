"""The slice service's version file, which the image's build writes with
container/write-version.sh (slice/README-details.md, "The slice container"): run here with
`sh`, as the build runs it, with the commit given as the build gives it."""
import re
import subprocess

import pytest

from helpers import SLICE_ROOT

SCRIPT = SLICE_ROOT / "container" / "write-version.sh"
COMMIT = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"
VERSION = re.compile(r"\A(\d{8}T\d{6}Z)-([0-9a-f]{7})\n\Z")


def written(tmp_path, **given):
    env = {"PATH": "/usr/bin:/bin", **{key: value for key, value in given.items() if value is not None}}
    out = tmp_path / "release-version"
    done = subprocess.run(["sh", str(SCRIPT), str(out)], env=env, capture_output=True, text=True, timeout=None)
    assert done.returncode == 0, done.stderr
    match = VERSION.match(out.read_text())
    assert match, out.read_text()
    return match.group(2)


@pytest.mark.parametrize("release, railway, commit", [
    (COMMIT, None, "1a2b3c4"),                       # the deploy command's commit
    (COMMIT.upper(), None, "1a2b3c4"),               # capitals made small
    (COMMIT, "f" * 40, "1a2b3c4"),                   # the deploy command's first
    (None, "abcdef0" + "1" * 33, "abcdef0"),         # Railway's own, for a build it made from GitHub
    ("", "abcdef0" + "1" * 33, "abcdef0"),           # empty counts as none
    (None, None, "0000000"),                         # given none: on one machine, or by hand
    ("not-a-commit", None, "0000000"),               # not hexadecimal
    ("1a2b3c", None, "0000000"),                     # too short to be a commit
    ("1a2b3c4 ; rm -rf /", None, "0000000"),         # anything else is not written
])
def test_the_version_is_the_build_moment_and_the_commits_first_seven(tmp_path, release, railway, commit):
    assert written(tmp_path, PENGUIN_RELEASE_COMMIT=release, RAILWAY_GIT_COMMIT_SHA=railway) == commit


def test_the_build_moment_is_utc_now(tmp_path):
    before = subprocess.run(["date", "-u", "+%Y%m%dT%H%M%SZ"], capture_output=True, text=True).stdout.strip()
    written(tmp_path, PENGUIN_RELEASE_COMMIT=COMMIT)
    moment = VERSION.match((tmp_path / "release-version").read_text()).group(1)
    after = subprocess.run(["date", "-u", "+%Y%m%dT%H%M%SZ"], capture_output=True, text=True).stdout.strip()
    assert before <= moment <= after


def test_without_its_file_it_says_how_it_is_used(tmp_path):
    done = subprocess.run(["sh", str(SCRIPT)], capture_output=True, text=True, timeout=None)
    assert done.returncode == 2 and "usage: write-version.sh <file>" in done.stderr


def test_the_image_writes_it_and_the_start_command_reads_it():
    # Neither can run here (no docker; the start command needs root): the check in the running
    # container compares GET /health's version with the file (container/check-container.sh).
    dockerfile = (SLICE_ROOT / "Dockerfile").read_text()
    assert "ARG PENGUIN_RELEASE_COMMIT" in dockerfile and "ARG RAILWAY_GIT_COMMIT_SHA" in dockerfile
    assert "container/write-version.sh /app/release-version" in dockerfile
    start = (SLICE_ROOT / "container" / "as-the-service.sh").read_text()
    assert 'PENGUIN_VERSION="${PENGUIN_VERSION:-$(cat /app/release-version' in start
    assert "export PENGUIN_VERSION" in start
    assert "/app/release-version" in (SLICE_ROOT / "container" / "check-container.sh").read_text()
