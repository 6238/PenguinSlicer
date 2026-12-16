"""The DSN and its requirement at serve's start (the plan's "Fixed settings"): the requirement
1 with a DSN not of the hosted form exits 2 naming PENGUIN_SENTRY_DSN; 0 or unset starts and
the library sends nothing; a DSN of neither form with the requirement off sends nothing and is
said once; conftest.py refuses a DSN that is not loopback."""
import io

import pytest

from conftest import refuse_hosted_dsn
from penguin_slice import __main__ as cli
from penguin_slice import limits, sentry
from sentry_ingest import KEY

HOSTED = f"https://{KEY}@o0.ingest.example.invalid/7"
LOOPBACK = f"http://{KEY}@127.0.0.1:9/7"


@pytest.mark.parametrize("dsn", [None, "", LOOPBACK, "not a dsn"])
def test_the_requirement_with_no_hosted_dsn_exits_two_naming_the_dsn(tmp_path, monkeypatch, dsn):
    monkeypatch.setenv("PENGUIN_SENTRY_REQUIRED", "1")
    if dsn is not None:
        monkeypatch.setenv("PENGUIN_SENTRY_DSN", dsn)
    err = io.StringIO()
    code = cli.main(["serve", "--work", str(tmp_path / "work"), "--port", "0"], stderr=err)
    assert code == 2
    assert err.getvalue().startswith("penguin_slice serve: The setting PENGUIN_SENTRY_DSN is ")
    assert KEY not in err.getvalue()                       # the DSN is never quoted
    assert not (tmp_path / "work").exists()


@pytest.mark.parametrize("required", [None, "0", ""])
def test_unset_or_zero_starts_the_sender_with_no_library(tmp_path, monkeypatch, required):
    if required is not None:
        monkeypatch.setenv("PENGUIN_SENTRY_REQUIRED", required)
    started = []
    monkeypatch.setattr(sentry, "init_sdk", lambda *args, **kwargs: started.append(args))
    sender = sentry.start(tmp_path / "work", limits.sentry_settings(), stderr=io.StringIO())
    assert started == [] and sender.settings.dsn is None
    sender.route({"event": "slice_sweeper_error", "traceback": "x"})        # the gate runs all the same
    assert sender.errors_today() == 1


def test_a_dsn_of_neither_form_sends_nothing_and_is_said_once(tmp_path, monkeypatch):
    monkeypatch.setenv("PENGUIN_SENTRY_DSN", "https://short@host/1")
    started, err = [], io.StringIO()
    monkeypatch.setattr(sentry, "init_sdk", lambda *args, **kwargs: started.append(args))
    sentry.start(tmp_path / "work", limits.sentry_settings(), stderr=err)
    assert started == [] and err.getvalue() == "sentry: DSN not of its form, nothing sent\n"


def test_a_dsn_given_starts_the_library_with_it(tmp_path, monkeypatch):
    monkeypatch.setenv("PENGUIN_SENTRY_DSN", LOOPBACK)
    monkeypatch.setenv("PENGUIN_RELEASE_COMMIT", "d" * 40)
    started = []
    monkeypatch.setattr(sentry, "init_sdk", lambda *args, **kwargs: started.append((args, kwargs)))
    sender = sentry.start(tmp_path / "work", limits.sentry_settings(), stderr=io.StringIO())
    assert started == [((LOOPBACK, "d" * 40), {"required": False, "log_flush_s": 5.0})]
    assert sender.in_hand == (LOOPBACK, KEY)


def test_conftest_refuses_a_dsn_that_is_not_loopback():
    assert refuse_hosted_dsn({"PENGUIN_SENTRY_DSN": HOSTED})
    assert refuse_hosted_dsn({"PENGUIN_SENTRY_DSN": "anything"})
    assert refuse_hosted_dsn({"PENGUIN_SENTRY_DSN": LOOPBACK}) is None
    assert refuse_hosted_dsn({}) is None
