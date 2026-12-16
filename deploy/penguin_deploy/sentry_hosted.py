"""The calibration run's commands inside the hosted containers, through `railway ssh` (the plan,
"The calibration run", steps 3 and 4). Each Railway command names the project from
deploy/settings.toml, the environment `production` and the service in code
(`config.guard_service`), never a default. `railway ssh` needs an SSH key registered with
Railway, held in an `ssh-agent` (`SSH_AUTH_SOCK`); without one each command refuses.

  sentry-hosted-test --mark M    each service's own `sentry-test --mark M`, run in its
                                 container: the front server's plants the DSN's key, a
                                 documentation-range address, a made-up serial number and access
                                 code; the slice service's the DSN's key and an address
  sentry-workfolder-check        whether the slice service's work folder survives a restart
                                 Railway makes after the slice service process is killed: it
                                 refuses unless the slice service lists no slice job, writes a
                                 marker in /work, ends the process with SIGKILL, asks whether it
                                 serves again no more often than every `STATE_ASK_S` (at most
                                 `STATE_ASKS` times), and says whether the marker is there

The commands' output is printed through the replacement (`sentry.Redactor`); the commands'
environment is never printed.
"""

import re
import secrets
import subprocess

from . import config
from .railway import RAILWAY_CLI

SLICE, FRONT = "penguinslicer-slice", "penguinslicer-front"
#: Each service's `sentry-test`, as its container runs it.
SENTRY_TEST = {
    SLICE: ["/app/slice/container/as-the-service.sh", "/app/slice/.venv/bin/python", "-m",
            "penguin_slice", "sentry-test", "--mark"],
    FRONT: ["/app/front/.venv/bin/python", "-m", "penguin_front", "sentry-test", "--mark"]}
#: A hang guard on one `railway ssh`, generous enough that only a hang meets it.
SSH_TIMEOUT_S = 300
#: The least time between two asks whether the slice service serves again, and the most asks.
STATE_ASK_S = 10
STATE_ASKS = 60
PYTHON = "/app/slice/.venv/bin/python"
#: How many slice jobs the slice service lists, asked over loopback inside its container.
COUNT_JOBS = ("import json, urllib.request; print(len(json.load(urllib.request.urlopen("
              "'http://127.0.0.1:8640/slices', timeout=10))['slices']))")
KILL = "kill -KILL $(pgrep -f 'penguin_slice serve')"


def _probe(marker):
    """Whether the slice service answers its health check, and whether the marker survived
    (removed once seen, so nothing is left in /work)."""
    return ("import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:8640/health', "
            f"timeout=5).read(); there = os.path.exists({marker!r}); "
            f"there and os.remove({marker!r}); print('serving', 'present' if there else "
            "'absent')")


def ssh(settings, service, command):
    """`railway ssh` into one service of PenguinSlicer's, in production."""
    config.guard_project(settings.project_id)
    return [RAILWAY_CLI, "ssh", "--project", settings.project_id, "--environment",
            config.guard_environment(config.ENVIRONMENT), "--service",
            config.guard_service(service), "--", *command]


def _need_agent(environ):
    if not environ.get("SSH_AUTH_SOCK"):
        raise config.Refused("railway ssh needs an SSH key held in an ssh-agent "
                             "(SSH_AUTH_SOCK is not set): see the calibration run's steps")


def _mark(mark):
    if not re.fullmatch(r"[0-9a-f]{12}", mark or ""):
        raise config.Refused("the mark must be 12 lowercase hexadecimal digits")
    return mark


def hosted_test(settings, mark, environ, *, run=subprocess.run, say, redactor):
    """Each service's `sentry-test --mark` in its container; the status (1 naming each service
    whose command failed)."""
    _need_agent(environ)
    _mark(mark)
    failed = []
    for service in (SLICE, FRONT):
        done = _run(run, ssh(settings, service, [*SENTRY_TEST[service], mark]), environ)
        for line in (done.stdout or "").splitlines() + (done.stderr or "").splitlines():
            say(redactor.text(f"{service}: {line}"))
        if done.returncode != 0:
            failed.append(service)
    if failed:
        say(f"sentry-hosted-test: failed in {', '.join(failed)}")
        return 1
    say("sentry-hosted-test: each service sent its test error and line")
    return 0


def workfolder_check(settings, environ, *, run=subprocess.run, say, redactor, sleep,
                     mark=None):
    """The work folder's survival across a restart Railway makes; the status (1 when the slice
    service did not serve again within the asks)."""
    _need_agent(environ)
    mark = _mark(mark or secrets.token_hex(6))
    done = _run(run, ssh(settings, SLICE, [PYTHON, "-c", COUNT_JOBS]), environ)
    listed = (done.stdout or "").strip()
    if done.returncode != 0 or not listed.isdigit():
        say(redactor.text(f"sentry-workfolder-check: the slice jobs could not be counted: "
                          f"{(done.stderr or done.stdout or '').strip()[:200]}"))
        return 1
    if listed != "0":
        raise config.Refused(f"the slice service lists {listed} slice jobs: run the check "
                             "while nothing slices")
    marker = f"/work/sentry-workfolder-check-{mark}"
    if _run(run, ssh(settings, SLICE, ["touch", marker]), environ).returncode != 0:
        say("sentry-workfolder-check: the marker could not be written")
        return 1
    say(f"marker written in /work; ending the slice service process with SIGKILL")
    _run(run, ssh(settings, SLICE, ["sh", "-c", KILL]), environ)
    for ask in range(1, STATE_ASKS + 1):
        sleep(STATE_ASK_S)
        probe = _run(run, ssh(settings, SLICE, [PYTHON, "-c", _probe(marker)]), environ)
        answer = (probe.stdout or "").strip()
        if probe.returncode == 0 and answer.startswith("serving"):
            survived = answer.endswith("present")
            say(f"the slice service serves again (ask {ask}); the work folder "
                + ("survived the restart: the marker is there" if survived
                   else "did not survive the restart: the marker is gone"))
            return 0
    say(f"sentry-workfolder-check: the slice service did not serve again within {STATE_ASKS} "
        f"asks, one every {STATE_ASK_S} s")
    return 1


def _run(run, command, environ):
    try:
        return run(command, env=dict(environ), capture_output=True, text=True,
                   timeout=SSH_TIMEOUT_S)
    except FileNotFoundError:
        raise config.MissingSecret([f"{RAILWAY_CLI} (Railway's command-line tool, not found on "
                                    "this machine)"]) from None
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 124, "", "railway ssh did not end within "
                                                            f"{SSH_TIMEOUT_S} s")
