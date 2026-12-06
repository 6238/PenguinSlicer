"""The development identity can never be on in the hosted service (README-details.md, "The
development identity"): the front server refuses to start with it on Railway, and on any
`https` address (tests/test_settings.py), and no hosted start command in the repository sets
it."""

import io
import json
import re
import subprocess
from pathlib import Path

import pytest

from front_helpers import environ
from penguin_front.__main__ import main
from penguin_front.settings import RAILWAY_VARIABLES, Settings, SettingError

REPOSITORY = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("variable", RAILWAY_VARIABLES)
def test_with_the_development_identity_on_railway_the_start_stops(tmp_path, variable):
    stdout, stderr = io.StringIO(), io.StringIO()
    status = main(["serve", "--port", "0"], environ=environ(tmp_path, **{variable: "x1"}),
                  stdout=stdout, stderr=stderr)
    assert status == 2
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert line["event"] == "start_refused" and line["setting"] == "PENGUIN_DEV_IDENTITY"
    assert variable in line["detail"] and "Railway" in line["detail"]
    assert stderr.getvalue().startswith("penguin_front serve: PENGUIN_DEV_IDENTITY: ")


def test_the_variables_are_those_railway_gives_every_deployment():
    # docs.railway.com/variables/reference, read Sat 2026-12-05. A person's own tokens for
    # Railway's command line are found on machines that are not Railway.
    assert set(RAILWAY_VARIABLES) == {
        "RAILWAY_PROJECT_ID", "RAILWAY_ENVIRONMENT_ID", "RAILWAY_ENVIRONMENT_NAME",
        "RAILWAY_SERVICE_ID", "RAILWAY_DEPLOYMENT_ID", "RAILWAY_REPLICA_ID"}


@pytest.mark.parametrize("extra", [{"RAILWAY_API_TOKEN": "x"}, {"RAILWAY_TOKEN": "x"},
                                   {"RAILWAY_PROJECT_ID": ""}])
def test_a_railway_token_or_an_empty_variable_is_not_railway(tmp_path, extra):
    assert Settings.from_environ(environ(tmp_path, **extra)).dev_identity is True


def test_without_the_development_identity_railway_starts(tmp_path):
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_DEV_IDENTITY=None,
                                             PENGUIN_RELAY_SECRET_KEY="5a" * 32,
                                             RAILWAY_PROJECT_ID="x1"))
    assert settings.dev_identity is False


def test_onshape_credentials_beside_the_development_identity_are_ignored(tmp_path):
    # With the development identity on, the Onshape app's settings are never read.
    settings = Settings.from_environ(environ(tmp_path))
    assert settings.onshape_client_id is None and settings.onshape_client_secret is None


@pytest.mark.parametrize("name", ["PENGUIN_ONSHAPE_CLIENT_ID", "PENGUIN_ONSHAPE_CLIENT_SECRET"])
def test_without_the_development_identity_or_the_onshape_values_signing_in_is_not_set_up(
        tmp_path, name):
    # The reduced form (the owner's decision of Sat 2026-12-05): it starts, and says so.
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_DEV_IDENTITY=None,
                                             PENGUIN_RELAY_SECRET_KEY="5a" * 32,
                                             **{name: None}))
    assert settings.reductions == ("sign_in",) and settings.dev_identity is False


@pytest.mark.parametrize("name", ["PENGUIN_ONSHAPE_AUTHORIZE_URL", "PENGUIN_ONSHAPE_TOKEN_URL",
                                  "PENGUIN_ONSHAPE_API_URL"])
@pytest.mark.parametrize("value", ["ftp://x/y", "https://", "https://u@h/x", "https://h/x?y=1",
                                   "https://h:99999/x", "nothing"])
def test_an_onshape_address_of_the_wrong_form_stops_the_start(tmp_path, name, value):
    with pytest.raises(SettingError, match=f"^{name}: "):
        Settings.from_environ(environ(tmp_path, **{name: value}))


# The hosted start command.

#: The files that can start a hosted container: an image's, Railway's own, a process file.
START_FILES = re.compile(r"(^|/)(Dockerfile[^/]*|[^/]*\.dockerfile|railway\.(json|toml)|"
                         r"Procfile|nixpacks\.toml|start[^/]*\.sh)$", re.I)
#: The development identity turned on, in any of the forms those files give a setting.
TURNS_ON = re.compile(r"PENGUIN_DEV_IDENTITY\W{0,4}[=:\s]\W{0,4}1\b")


def hosted_start_files():
    listed = subprocess.run(["git", "-C", str(REPOSITORY), "ls-files"], check=True,
                            capture_output=True, text=True).stdout.splitlines()
    return [REPOSITORY / name for name in listed if START_FILES.search(name)]


@pytest.mark.parametrize("text", ["ENV PENGUIN_DEV_IDENTITY=1", "ENV PENGUIN_DEV_IDENTITY 1",
                                  '"PENGUIN_DEV_IDENTITY": "1"', "PENGUIN_DEV_IDENTITY = '1'",
                                  "web: PENGUIN_DEV_IDENTITY=1 python -m penguin_front serve"])
def test_the_search_finds_the_development_identity_turned_on(text):
    assert TURNS_ON.search(text)


@pytest.mark.parametrize("text", ["ENV PENGUIN_DEV_IDENTITY=0", "# PENGUIN_DEV_IDENTITY is never "
                                  "set here", "ENV PENGUIN_DEV_IDENTITY=10"])
def test_the_search_passes_a_start_that_leaves_it_off(text):
    assert not TURNS_ON.search(text)


@pytest.mark.parametrize("name", ["Dockerfile", "front/Dockerfile", "front/Dockerfile.front",
                                  "front/railway.toml", "railway.json", "Procfile",
                                  "slice/front.dockerfile", "front/start.sh"])
def test_the_search_finds_every_kind_of_start_file(name):
    assert START_FILES.search(name)


def test_no_hosted_start_command_in_the_repository_sets_the_development_identity():
    # The front server's image is among the start files read, so this cannot hold vacuously.
    files = hosted_start_files()
    assert REPOSITORY / "front" / "Dockerfile" in files
    for path in files:
        assert not TURNS_ON.search(path.read_text(errors="replace")), path


def test_the_images_own_start_command_starts_the_front_server_without_the_development_identity(
        tmp_path):
    # The CMD of front/Dockerfile, run as the image runs it, the image's paths taken to a
    # folder of the test's: its python is a stand-in that writes what it was started with.
    import json as json_
    import os
    import stat

    text = (REPOSITORY / "front" / "Dockerfile").read_text()
    command = json_.loads(re.search(r"^CMD (\[.*\])$", text, re.M).group(1))
    app = tmp_path / "app"
    (app / "front" / ".venv" / "bin").mkdir(parents=True)
    (app / "release-version").write_text("20261206T015410Z-1a2b3c4\n")
    seen = tmp_path / "seen"
    python = app / "front" / ".venv" / "bin" / "python"
    python.write_text(f'#!/bin/sh\necho "$$" > {seen}.pid\nenv > {seen}.env\n'
                      f'printf "%s\\n" "$@" > {seen}.args\n')
    python.chmod(python.stat().st_mode | stat.S_IXUSR)
    started = subprocess.Popen([part.replace("/app/", f"{app}/") for part in command],
                               env={"PATH": os.environ["PATH"], "PORT": "8080"})
    assert started.wait() == 0       # the test's own 30 s bound is the hang guard
    # The shell replaced itself with the front server (exec), so the signal reaches it.
    assert (tmp_path / "seen.pid").read_text().strip() == str(started.pid)
    environment = dict(line.split("=", 1) for line in
                       (tmp_path / "seen.env").read_text().splitlines() if "=" in line)
    assert "PENGUIN_DEV_IDENTITY" not in environment
    assert environment["PENGUIN_VERSION"] == "20261206T015410Z-1a2b3c4"
    assert (tmp_path / "seen.args").read_text().split() == [
        "-m", "penguin_front", "serve", "--host", "::", "--port", "8080"]
