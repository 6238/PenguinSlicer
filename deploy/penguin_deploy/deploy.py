"""The deploy command and the check command
(docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying, checking").

Deploy puts one commit of `main` into the services whose folders changed since the commit
each is running (`config.RELEASE_VARIABLE` on the service), the slice service first, waits
for Railway's outcome of each deploy, then runs the deploy check with the commit each service
runs. There is one hosted environment, production. Nothing is rolled back by itself; putting
a release back is this command with the earlier commit.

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


def deploy(settings, commit, railway, git, check, *, say, clock, sleep, allow_unmerged=False,
           every_service=False, since=None):
    """Returns the commits each service runs once done; raises `DeployFailed` or
    `config.Refused`. `since` (RFC 3339, the command's start) is given to the check as when
    the deploy began."""
    environment = config.guard_environment(settings.environment.name)
    full = git.resolve(commit)
    if not git.on_main(full):
        if not allow_unmerged:
            raise config.Refused(f"{full[:12]} is not a commit of main; a commit not yet "
                                 "merged is deployed only with --allow-unmerged")
        say(f"{full[:12]} is not on main: deployed as asked (--allow-unmerged)")
    railway.resolve(settings.project_id)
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
    if check(commits, since) != 0:
        raise DeployFailed("the deploy check failed (its report is above). Nothing was rolled "
                           "back: see docs/guides/hosting.md, \"When the deploy check fails\"")
    say("the deploy check passed")
    return commits


def _one(railway, git, name, environment, full, previous, *, say, clock, sleep):
    say(f"{name}: deploying {full[:12]}")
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


def _log_reader(settings, environ):
    """The log bucket's read-only credential and the account's endpoint, as the front
    server's commands read them (`config.MissingSecret` when one is absent)."""
    names = settings.check
    missing = [names[k] for k in ("log_access_key_id", "log_secret_access_key")
               if not environ.get(names[k])]
    account = environ.get("POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID")
    if not account:
        missing.append("POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID")
    if missing:
        raise config.MissingSecret(missing)
    return {"PENGUIN_LOG_READER_ENDPOINT": settings.r2_endpoint_for(account),
            "PENGUIN_LOG_READER_ACCESS_KEY_ID": environ[names["log_access_key_id"]],
            "PENGUIN_LOG_READER_SECRET_ACCESS_KEY": environ[names["log_secret_access_key"]],
            "PENGUIN_LOG_READER_BUCKET": settings.environment.log_bucket}


def run_credentials_check(settings, environ, *, run=subprocess.run,
                          front=config.REPOSITORY / "front"):
    """The owner's R2 credentials tried (the front server's `check-credentials`): the front
    server's pair writes and deletes one small file under the reserved prefix in each of its
    buckets, and the read-only pair lists the log bucket and is shown unable to write there.
    Its status; its plain report goes to the standard output."""
    reader = _log_reader(settings, environ)
    sources = settings.owner_secrets(FRONT)
    missing = [sources[k] for k in ("PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY")
               if not environ.get(sources[k])]
    if missing:
        raise config.MissingSecret(missing)
    child = {k: v for k, v in environ.items() if not k.startswith("PENGUIN_")}
    child.update(reader)
    child.update({
        "PENGUIN_R2_ENDPOINT": reader["PENGUIN_LOG_READER_ENDPOINT"],
        "PENGUIN_R2_ACCESS_KEY_ID": environ[sources["PENGUIN_R2_ACCESS_KEY_ID"]],
        "PENGUIN_R2_SECRET_ACCESS_KEY": environ[sources["PENGUIN_R2_SECRET_ACCESS_KEY"]],
        "PENGUIN_STATE_BUCKET": settings.environment.state_bucket,
        "PENGUIN_LOG_BUCKET": settings.environment.log_bucket})
    python = Path(front) / ".venv" / "bin" / "python"
    done = run([str(python), "-m", "penguin_front", "check-credentials"], env=child,
               stdout=sys.stdout, stderr=sys.stderr)
    return done.returncode


def run_check(settings, commits, environ, since=None, *, run=subprocess.run,
              front=config.REPOSITORY / "front"):
    """The deploy check (the front server's `check-deploy`), given the commit each service
    runs; its status. Reads the log bucket with the read-only credential
    (`config.MissingSecret` when absent)."""
    env = settings.environment
    reader = _log_reader(settings, environ)
    child = {k: v for k, v in environ.items() if not k.startswith("PENGUIN_LOG_READER_")}
    child.update(reader)
    python = Path(front) / ".venv" / "bin" / "python"
    done = run([str(python), "-m", "penguin_front", "check-deploy", "--url", env.address,
                "--expect", commits[FRONT], "--expect-slice", commits[SLICE],
                *(["--since", since] if since else [])],
               env=child, stdout=sys.stdout, stderr=sys.stderr)
    return done.returncode
