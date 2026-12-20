"""The slice service's sends from real processes (details, "Errors from the slicer", the last
two required rows): `serve` as a subprocess with the DSN of a loopback fake ingest. These show
what the fake sender cannot: that the real library sends before the process exits. Each waits
on the process's exit and the fake ingest's event, behind a hang guard."""
import json
import os
import subprocess
import sys

from helpers import FAILSAFE_S, TESTS
from sentry_ingest import FakeIngest


def environment(ingest, **extra):
    """The child's environment: none of this process's `PENGUIN_` settings, and no start-up
    slice (as conftest.py's `no_start_up_slice` gives the suite's own), so `serve` never runs
    the real Orca here and needs none installed."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("PENGUIN_")}
    env.update(PENGUIN_SENTRY_DSN=ingest.dsn, PENGUIN_SENTRY_LOG_FLUSH_S="0.05",
               PENGUIN_SLICE_START_SLICE="0",
               PENGUIN_RELEASE_COMMIT="9" * 40, SENTRY_AGENT_HINTS="0", **extra)
    return env


def run(command, env):
    """The process's exit status and output; the timeout is a hang guard only."""
    done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=FAILSAFE_S)
    return done.returncode, done.stderr


def test_an_exception_that_ends_the_process_is_received_before_it_exits(tmp_path):
    work = tmp_path / "work"
    with FakeIngest() as ingest:
        code, err = run([sys.executable, str(TESTS / "sentry_serve_raising.py"), "--work", str(work)],
                        environment(ingest))
        errors = ingest.errors()                     # already here: the process has exited
    assert code == 1 and "RuntimeError: raised in the main thread once listening" in err
    (error,) = errors
    assert error["message"] == "Unexpected failure: RuntimeError in raising (slice service)"
    assert error["fingerprint"] == ["slice", "RuntimeError", "sentry_serve_raising.py", "raising"]
    assert error["release"] == "9" * 40 and error["tags"]["code_or_event"] == "unexpected_exit"
    record = json.loads((work / "sentry" / "sent.json").read_text())
    assert list(record["faults"]) == ["slice|RuntimeError|sentry_serve_raising.py|raising"]
    assert record["errors_today"] == 1


def test_a_setting_refused_at_start_is_received_and_the_exit_status_is_two(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    with FakeIngest() as ingest:
        code, err = run([sys.executable, "-m", "penguin_slice", "serve", "--work", str(work), "--port", "0"],
                        environment(ingest, PENGUIN_SLICE_TIME_LIMIT_S="abc"))
        errors = ingest.errors()
    assert code == 2 and err.startswith("penguin_slice serve: The setting PENGUIN_SLICE_TIME_LIMIT_S is 'abc'")
    (error,) = errors
    assert error["message"] == "Slice service failed at start: PENGUIN_SLICE_TIME_LIMIT_S (slice service)"
    assert error["extra"]["setting"] == "PENGUIN_SLICE_TIME_LIMIT_S"
    assert json.loads((work / "sentry" / "sent.json").read_text())["errors_today"] == 1
