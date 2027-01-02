"""The front server's image writes its version at build (README-details.md, "Running hosted",
"The image"): the step of `front/Dockerfile` that writes `/app/release-version`, run as the
build runs it, with its build arguments as the environment, its path taken to the test's."""

import os
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = ROOT / "front" / "Dockerfile"
COMMIT = "5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f"
OTHER = "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b"


def version_step():
    """The shell of the RUN that writes the version, its continued lines joined."""
    text = DOCKERFILE.read_text().replace("\\\n", " ")
    [step] = [line[len("RUN "):] for line in text.splitlines()
              if line.startswith("RUN ") and "/app/release-version" in line]
    return step


def test_the_dockerfile_declares_both_build_arguments_before_the_step():
    text = DOCKERFILE.read_text()
    step = text.index("> /app/release-version")
    for argument in ("ARG PENGUIN_RELEASE_COMMIT=", "ARG RAILWAY_GIT_COMMIT_SHA="):
        assert text.index(argument) < step


@pytest.mark.parametrize("given, commit", [
    ({"PENGUIN_RELEASE_COMMIT": COMMIT}, COMMIT[:7]),
    # The deploy command's variable comes before Railway's own.
    ({"PENGUIN_RELEASE_COMMIT": COMMIT, "RAILWAY_GIT_COMMIT_SHA": OTHER}, COMMIT[:7]),
    ({"PENGUIN_RELEASE_COMMIT": "", "RAILWAY_GIT_COMMIT_SHA": OTHER}, OTHER[:7]),
    ({"RAILWAY_GIT_COMMIT_SHA": OTHER.upper()}, OTHER[:7]),
    ({}, "0000000"),
    ({"PENGUIN_RELEASE_COMMIT": "main"}, "0000000"),
    ({"PENGUIN_RELEASE_COMMIT": "5e6f7a"}, "0000000"),
    ({"PENGUIN_RELEASE_COMMIT": "5e6f7g8b9c"}, "0000000"),
    ({"PENGUIN_RELEASE_COMMIT": "$(touch x)"}, "0000000")])
def test_the_version_is_the_build_moment_and_the_first_seven_of_the_commit(tmp_path, given,
                                                                         commit):
    written = tmp_path / "release-version"
    step = version_step().replace("/app/release-version", str(written))
    finished = subprocess.run(["/bin/sh", "-c", step], cwd=tmp_path,
                              env={"PATH": os.environ["PATH"], **given})
    assert finished.returncode == 0
    assert re.fullmatch(r"\d{8}T\d{6}Z-" + commit + r"\n", written.read_text())
    assert sorted(p.name for p in tmp_path.iterdir()) == ["release-version"]


def test_node_is_where_the_hosts_settings_say_and_runs_the_checkouts_engine():
    """The engine's start needs Node, its own files and the wizard's, in the checkout's layout;
    the version is the one the repository is worked with (wizard/scripts/check_node.py)."""
    text = DOCKERFILE.read_text()
    final = text[text.rindex("\nFROM "):]
    settings = tomllib.loads((ROOT / "deploy" / "settings.toml").read_text())
    node = settings["services"]["penguinslicer-front"]["variables"]["PENGUIN_ENGINE"]
    assert f"COPY --from=node /usr/local/bin/node {node}\n" in final
    assert "COPY wizard/engine wizard/engine\n" in final and "COPY wizard/src wizard/src\n" in final
    assert "FROM node:24.19.0-bookworm-slim AS node\n" in text
    # Both images of one Debian, so that Node finds the libraries it was built against.
    assert "FROM python:3.12-slim-bookworm\n" in text
