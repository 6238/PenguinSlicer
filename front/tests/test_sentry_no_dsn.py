"""No DSN (docs/specs/2026-12-15-sentry-design-details.md, "With no DSN"; the plan's "The off
state"): the front server starts and sends nothing, and the gate, the records, the ceilings
and the counts run all the same; a DSN of neither form with the requirement off sends nothing
and is said once; the suite itself starts the library only with a loopback DSN."""

import io

import pytest

from conftest import RealSentryUsed
from front_helpers import environ
from penguin_front import sentry, server
from penguin_front.settings import Settings


def _built(tmp_path, clock, **extra):
    settings = Settings.from_environ(environ(tmp_path, **extra))
    app, log = server.build(settings, clock=clock, stdout=io.StringIO())
    return settings, app, log


def test_with_no_dsn_the_front_server_starts_and_sends_nothing_but_the_gate_runs(
        tmp_path, clock):
    settings, app, log = _built(tmp_path, clock, PENGUIN_SENTRY_REQUIRED="0")
    sender = app.extensions["penguin_front"]["sentry"]
    assert sentry.init_sdk(settings, release="r", sender=sender) is False
    assert sentry.SENDER is sentry._nowhere and sentry.LINE_SENDER is sentry._nowhere
    assert log.sentry is sender
    log.write("following_failed", slice="j1", detail="at 192.0.2.77")
    log.write("start", version="v")
    assert sender.total["errors_sent"] == 1                     # decided and built
    assert sender.total["values_replaced"] == 1                 # the gate ran
    assert "following_failed|following_failed" in \
        "".join(sender._record["faults"])                       # the record holds it
    assert app.extensions["penguin_front"]["sentry_counts"]()["errors_sent"] == 1


def test_the_record_of_faults_sent_is_read_before_the_application_is_made(tmp_path, clock):
    _settings, app, _log = _built(tmp_path, clock)
    assert app.extensions["penguin_front"]["sentry"].record_read is True


def test_a_dsn_not_of_its_form_with_the_requirement_off_sends_nothing_and_says_so_once(
        tmp_path, clock, capsys):
    settings, app, log = _built(tmp_path, clock, PENGUIN_SENTRY_DSN="not a dsn")
    assert settings.sentry_dsn is None and settings.sentry_dsn_refused is True
    assert sentry.init_sdk(settings, release="r") is False
    log.write("following_failed", slice="j1")
    assert capsys.readouterr().err.count("sentry: DSN not of its form, nothing sent") == 1


def test_the_suite_refuses_to_start_the_library_with_a_dsn_not_on_loopback(tmp_path):
    settings = Settings.from_environ(environ(
        tmp_path, PENGUIN_SENTRY_DSN="https://" + "0" * 32 + "@sentry.example.org/1"))
    with pytest.raises(RealSentryUsed):
        sentry.init_sdk(settings, release="r")
    assert sentry.SENDER is sentry._nowhere
