"""The suite cannot reach real Sentry (the plan, decision 24): the guard of tests/conftest.py."""

import io
import os
import urllib.request

import pytest

import conftest
from fakes import filled_settings
from penguin_deploy import web
from penguin_deploy.__main__ import main


def test_the_shells_token_and_every_sentry_setting_are_gone_from_every_test():
    assert "SENTRY_AUTH_TOKEN" not in os.environ
    assert not [name for name in os.environ if name.startswith("PENGUIN_SENTRY_")]


def test_the_default_openers_refuse_before_anything_leaves():
    before = len(conftest.BLOCKED)
    with pytest.raises(conftest.RealNetworkRefused):
        urllib.request.urlopen("https://sentry.example.test/api/0/")
    with pytest.raises(web.WebError, match="reaches nothing outside this process"):
        web.send("GET", "https://sentry.example.test/api/0/")
    assert len(conftest.BLOCKED) == before + 2


@pytest.mark.parametrize("argv", [["sentry-usage"], ["sentry-setup"],
                                  ["sentry-recent", "--minutes", "60"]])
def test_a_command_given_no_client_with_a_token_set_reaches_nothing(monkeypatch, argv):
    # A token set after the guard ran, as one in the shell would be without it: the command
    # builds its real client, whose default opener the guard has replaced.
    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "made-up-token-7f3a")
    before = len(conftest.BLOCKED)
    out = io.StringIO()
    status = main(argv, out=out, settings=filled_settings())
    assert status == 1
    assert len(conftest.BLOCKED) >= before + 1
    assert all(url.startswith("https://sentry.example.test/") for url in conftest.BLOCKED[before:])
    assert "made-up-token-7f3a" not in out.getvalue()


def test_asking_which_organisations_the_token_sees_goes_through_the_guarded_client(
        monkeypatch):
    from penguin_deploy import config

    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "sntryu_MADEUPUSERTOKEN")
    before = len(conftest.BLOCKED)
    out = io.StringIO()
    assert main(["sentry-usage"], out=out, settings=config.load()) == 1
    assert conftest.BLOCKED[before:] == ["https://sentry.io/api/0/organizations/"]
    assert "sntryu_MADEUPUSERTOKEN" not in out.getvalue()


def test_without_the_guard_the_token_would_be_there(monkeypatch):
    # What the guard removed: a command run with no environment given reads os.environ, which
    # here holds no token, so it stops naming the token and asks nothing.
    before = len(conftest.BLOCKED)
    out = io.StringIO()
    assert main(["sentry-usage"], out=out, settings=filled_settings()) == 1
    assert "SENTRY_AUTH_TOKEN" in out.getvalue()
    assert len(conftest.BLOCKED) == before
