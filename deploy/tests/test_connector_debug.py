"""TEMPORARY: the operator's two commands for the printer connector's debug mode
(connector_debug.py)."""

import io
import types

import pytest

from fakes import FakeCloudflare, FakeRailway, filled_settings
from penguin_deploy import config, connector_debug
from penguin_deploy.__main__ import NEEDS, TOKENS, _clients, main
from penguin_deploy.walk import COOKIE_KEY_VARIABLE, FRONT

KEY = "0f" * 32


@pytest.fixture
def ran(monkeypatch):
    seen = []

    def start(argv, *, input, env, text):
        seen.append((argv, input, env))
        return types.SimpleNamespace(returncode=0)

    real = connector_debug.run
    monkeypatch.setattr(connector_debug, "run",
                        lambda *a, **k: real(*a, **{**k, "start": start}))
    return seen


def command(argv, *, key=KEY):
    settings, railway, out = filled_settings(), FakeRailway(), io.StringIO()
    railway.create_service(FRONT, "production")
    if key:
        railway.set_variable(FRONT, "production", COOKIE_KEY_VARIABLE, key)
    status = main(argv, environ={"RAILWAY_API_TOKEN": "t", "HOME": "/h"}, out=out,
                  clients=(railway, FakeCloudflare()), found=lambda tool: True, settings=settings)
    return status, out.getvalue()


def test_the_key_goes_by_standard_input_alone(ran, tmp_path):
    status, said = command(["camera-calibration", "--out", str(tmp_path), "--printer", "p1"])
    [(argv, given, env)] = ran
    assert status == 0 and given == KEY + "\n"
    assert KEY not in " ".join(argv) + said + repr(env) and "RAILWAY_API_TOKEN" not in env
    assert argv[1:5] == ["-m", "penguin_front.connector_debug", "--url",
                         filled_settings().environment.address]
    assert argv[5:8] == ["run", "--out", str(tmp_path)] and argv[-2:] == ["--printer", "p1"]
    scripts = [argv[n + 1] for n, word in enumerate(argv) if word == "--script"]
    assert [open(path).read()[:3] for path in scripts] == ['"""'] * 2


def test_with_no_script_it_lists(ran):
    assert command(["connector-debug"])[0] == 0 and ran[0][0][-1] == "list"


def test_a_folder_in_the_checkout_is_refused_and_so_is_none(ran):
    inside = str(config.REPOSITORY / "pictures")
    assert command(["camera-calibration", "--out", inside])[0] == 2
    assert command(["connector-debug", "--script", "a.py"])[0] == 2 and not ran


def test_no_key_at_railway_is_said(ran):
    status, said = command(["connector-debug"], key=None)
    assert status == 1 and COOKIE_KEY_VARIABLE in said and not ran


@pytest.mark.parametrize("command_name", [name for name, needs in NEEDS.items()
                                          if TOKENS["railway"] in needs])
def test_each_command_that_needs_railways_token_is_given_its_client(command_name):
    """The tests above bring clients of their own, so only this sees which ones a run makes."""
    railway, _cloudflare = _clients(command_name, {token: "t" for token in NEEDS[command_name]})
    assert railway is not None
