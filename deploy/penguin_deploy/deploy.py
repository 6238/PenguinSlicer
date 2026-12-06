"""The deploy command and the check command
(docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying, checking").

Deploy puts one commit into the services whose folders changed since the commit each is
running (`config.RELEASE_VARIABLE` on the service), the slice service first, waits for
Railway's outcome of each deploy, then runs the deploy check with the commit each service
runs. In staging, a check that passes is recorded on the front service
(`config.PASSED_VARIABLE`); production refuses any other commit. Nothing is rolled back by
itself. Putting a release back is this command with the earlier commit.

It asks Railway for a deploy's state no more often than every `railway.POLL_S` seconds.
"""

import subprocess
import sys
from pathlib import Path

from . import config, railway as railway_module

FRONT, SLICE = "penguinslicer-front", "penguinslicer-slice"


class DeployFailed(Exception):
    """A deploy Railway marked failed, or a deploy check that failed: the message says which
    in plain words."""


def changed_services(settings, git, running, full):
    """The services to deploy for `full`, in order: each whose recorded commit is unknown,
    is not in the history, or differs in one of its folders."""
    names = []
    for service in settings.ordered_services():
        old = running.get(service.name)
        if old == full:
            continue
        paths = None if not old else git.changed(old, full)
        if paths is None or any(service.name in settings.service_of(p) for p in paths):
            names.append(service.name)
    return names


def deploy(settings, environment, commit, railway, git, check, *, say, clock, sleep,
           allow_unmerged=False, every_service=False):
    """Returns the commits each service runs once done; raises `DeployFailed` or
    `config.Refused`."""
    config.guard_environment(environment)
    env = settings.environments[environment]
    full = git.resolve(commit)
    if not git.on_main(full):
        if env.passed_in is not None or not allow_unmerged:
            raise config.Refused(f"{full[:12]} is not a commit of main; only staging takes "
                                 "another, and only with --allow-unmerged")
        say(f"{full[:12]} is not on main: deployed to {environment} as asked")
    railway.resolve(settings.project_id)
    if env.passed_in is not None:
        passed = railway.variables(FRONT, env.passed_in).get(config.PASSED_VARIABLE)
        if passed != full:
            raise config.Refused(
                f"{full[:12]} has not passed the deploy check in {env.passed_in} (the last "
                f"that did is {passed[:12] if passed else 'none'}): deploy it to "
                f"{env.passed_in} first")
    running = {s.name: railway.variables(s.name, environment).get(config.RELEASE_VARIABLE)
               for s in settings.ordered_services()}
    names = [s.name for s in settings.ordered_services()] if every_service else \
        changed_services(settings, git, running, full)
    if not names:
        say(f"nothing to deploy: both services already run what {full[:12]} holds")
    for name in names:
        _one(railway, git, name, environment, full, running.get(name), say=say, clock=clock,
             sleep=sleep)
        running[name] = full
    # A service with no recorded commit was deployed above, so each has one now.
    commits = {name: running[name] for name in (FRONT, SLICE)}
    if check(environment, commits) != 0:
        raise DeployFailed(f"the deploy check failed in {environment} (its report is above). "
                           "Nothing was rolled back: see docs/guides/hosting.md, \"Putting the "
                           "previous release back\"")
    say(f"the deploy check passed in {environment}")
    if env.passed_in is None and any(e.passed_in == environment
                                     for e in settings.environments.values()):
        railway.set_variable(FRONT, environment, config.PASSED_VARIABLE, full)
        say(f"{full[:12]} recorded as passed in {environment}")
    return commits


def _one(railway, git, name, environment, full, previous, *, say, clock, sleep):
    say(f"{name}: deploying {full[:12]} to {environment}")
    before = railway.latest_deployment(name, environment)
    railway.set_variable(name, environment, config.RELEASE_VARIABLE, full)
    folder = git.export(full)
    try:
        railway.up(name, environment, folder, f"release {full}")
        outcome = wait_for_deploy(railway, name, environment, before, clock=clock, sleep=sleep)
    except Exception:
        _record_back(railway, name, environment, previous)
        raise
    finally:
        git.discard(folder)
    if outcome != "SUCCESS":
        _record_back(railway, name, environment, previous)
        raise DeployFailed(
            f"{name}: Railway marked the deploy of {full[:12]} {outcome}. The previous "
            "release goes on serving (a health check that never answers keeps it). Read "
            "the build and deploy logs in Railway's dashboard, or `railway logs`.")
    say(f"{name}: {full[:12]} is running")


def _record_back(railway, name, environment, previous):
    """What runs is still `previous`: the record says so again (empty when nothing was
    recorded, which the next deploy reads as unknown)."""
    railway.set_variable(name, environment, config.RELEASE_VARIABLE, previous or "")


def wait_for_deploy(railway, name, environment, before, *, clock, sleep):
    """The final state of the deployment that `up` started (the latest one that is not
    `before`), asked every `POLL_S` seconds for at most `DEPLOY_WAIT_S`."""
    end = clock() + railway_module.DEPLOY_WAIT_S
    before_id = (before or {}).get("id")
    while True:
        latest = railway.latest_deployment(name, environment)
        if latest and latest["id"] != before_id and latest["status"] in railway_module.FINAL:
            return latest["status"]
        if clock() >= end:
            return "NOT_FINISHED_IN_TIME"
        sleep(railway_module.POLL_S)


def run_check(settings, environment, commits, environ, *, run=subprocess.run,
              front=config.REPOSITORY / "front"):
    """The deploy check (the front server's `check-deploy`) of `environment`, given the
    commit each service runs; its status. Reads the log bucket with the environment's
    read-only credential (`config.MissingSecret` when absent)."""
    env = settings.environments[environment]
    sources = settings.check_secrets(environment)
    missing = [sources[k] for k in ("log_access_key_id", "log_secret_access_key")
               if not environ.get(sources[k])]
    account = environ.get("POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID")
    if not account:
        missing.append("POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID")
    if missing:
        raise config.MissingSecret(missing)
    child = {k: v for k, v in environ.items() if not k.startswith("PENGUIN_LOG_READER_")}
    child.update({
        "PENGUIN_LOG_READER_ENDPOINT": settings.r2_endpoint_for(account),
        "PENGUIN_LOG_READER_ACCESS_KEY_ID": environ[sources["log_access_key_id"]],
        "PENGUIN_LOG_READER_SECRET_ACCESS_KEY": environ[sources["log_secret_access_key"]],
        "PENGUIN_LOG_READER_BUCKET": env.log_bucket})
    python = Path(front) / ".venv" / "bin" / "python"
    done = run([str(python), "-m", "penguin_front", "check-deploy", "--url", env.address,
                "--expect", commits[FRONT], "--expect-slice", commits[SLICE]],
               env=child, stdout=sys.stdout, stderr=sys.stderr)
    return done.returncode
