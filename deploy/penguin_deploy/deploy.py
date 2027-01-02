"""The deploy command and the check command
(docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying, checking").

Deploy puts one commit of `main` into the services whose folders changed since the commit
each is running (`config.DEPLOYED_VARIABLE` on the service, written only once Railway
reports a deploy succeeded), the slice service first, waits
for Railway's outcome of each deploy, with the connector version
(`connector_version.ConnectorVersions`) among the front server's files, then runs the deploy check with the commit each service
runs. There is one hosted environment, production. Nothing is rolled back by itself; putting
a release back is this command with the earlier commit.

It asks Railway for a deploy's state no more often than every `railway.POLL_S` seconds.
"""

import subprocess
import sys
from pathlib import Path

from . import config, railway as railway_module, sentry, sentry_send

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


def _silent_run():
    """A run whose lines go nowhere, for a deploy given none."""
    return sentry_send.DeployRun(sentry_send.Sender(None, "", redactor=sentry.Redactor(),
                                                    say=lambda text: None))


def deploy(settings, commit, railway, git, check, *, say, clock, sleep, allow_unmerged=False,
           every_service=False, run=None, connector=None):
    """Returns the commits each service runs once done; raises `DeployFailed` or
    `config.Refused`. `check(commits)` is the deploy check's status. `run`
    (`sentry_send.DeployRun`) is given the start, each step (each service's deploy, the check)
    and a tick after each ask of a deploy's state. `connector`
    (`connector_version.ConnectorVersions`) finds the connector version the front server ships
    with, before either service is touched; None leaves it out."""
    run = run or _silent_run()
    environment = config.guard_environment(settings.environment.name)
    full = git.resolve(commit)
    if not git.on_main(full):
        if not allow_unmerged:
            raise config.Refused(f"{full[:12]} is not a commit of main; a commit not yet "
                                 "merged is deployed only with --allow-unmerged")
        say(f"{full[:12]} is not on main: deployed as asked (--allow-unmerged)")
    railway.resolve(settings.project_id)
    running = {s.name: railway.variables(s.name, environment).get(config.DEPLOYED_VARIABLE)
               for s in settings.ordered_services()}
    names = [s.name for s in settings.ordered_services()] if every_service else \
        changed_services(settings, git, running, full)
    if connector is not None and connector.decide(full, running[FRONT], FRONT in names).front \
            and FRONT not in names:
        names.append(FRONT)                              # The last of `ordered_services`.
    run.start(names, {name: full for name in names})
    if not names:
        say(f"nothing to deploy: both services already run what {full[:12]} holds")

    def ticking(seconds):
        sleep(seconds)
        run.tick()

    for name in names:
        with run.step(f"deploy {name}"):
            _one(railway, git, name, environment, full, say=say, clock=clock, sleep=ticking,
                 place=connector.place if connector is not None and name == FRONT else None)
        running[name] = full
    # A service with no recorded commit was deployed above, so each has one now.
    commits = {name: running[name] for name in (FRONT, SLICE)}
    with run.step("check") as step:
        step.exit_code = check(commits)
        run.check = "passed" if step.exit_code == 0 else "failed"
    if step.exit_code != 0:
        raise DeployFailed("the deploy check failed (its report is above). Nothing was rolled "
                           "back: see docs/guides/hosting.md, \"When the deploy check fails\"")
    say("the deploy check passed")
    if connector is not None:
        connector.clear_up()
    return commits


def _one(railway, git, name, environment, full, *, say, clock, sleep, place=None):
    """Deploy `full` to one service. The record of what it runs (`DEPLOYED_VARIABLE`) is
    written only once Railway reports success: whatever cuts the deploy short (an interrupt,
    a refusal, the request floor, a failure Railway reports) leaves it at what still runs."""
    say(f"{name}: deploying {full[:12]}")
    before = railway.latest_deployment(name, environment)
    railway.set_variable(name, environment, config.RELEASE_VARIABLE, full)
    folder = git.export(full)
    try:
        if place is not None:
            place(folder)
        railway.up(name, environment, folder, f"release {full}")
        outcome = wait_for_deploy(railway, name, environment, before, clock=clock, sleep=sleep)
    finally:
        git.discard(folder)
    if outcome != "SUCCESS":
        raise DeployFailed(
            f"{name}: Railway marked the deploy of {full[:12]} {outcome}. The previous "
            "release goes on serving (a health check that never answers keeps it). Read "
            "the build and deploy logs in Railway's dashboard, or `railway logs`.")
    railway.set_variable(name, environment, config.DEPLOYED_VARIABLE, full)
    say(f"{name}: {full[:12]} is running")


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


ACCOUNT_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"


def run_credentials_check(settings, environ, *, run=subprocess.run,
                          front=config.REPOSITORY / "front"):
    """The owner's R2 credential tried (the front server's `check-credentials`): the front
    server's pair writes and deletes one small file under the reserved prefix in each of its
    buckets. Its status; its plain report goes to the standard output."""
    sources = settings.owner_secrets(FRONT)
    missing = [sources[k] for k in ("PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY")
               if not environ.get(sources[k])]
    if not environ.get(ACCOUNT_VARIABLE):
        missing.append(ACCOUNT_VARIABLE)
    if missing:
        raise config.MissingSecret(missing)
    child = {k: v for k, v in environ.items() if not k.startswith(("PENGUIN_", "PENGUINSLICER_"))}
    child.update({
        "PENGUIN_R2_ENDPOINT": settings.r2_endpoint_for(environ[ACCOUNT_VARIABLE]),
        "PENGUIN_R2_ACCESS_KEY_ID": environ[sources["PENGUIN_R2_ACCESS_KEY_ID"]],
        "PENGUIN_R2_SECRET_ACCESS_KEY": environ[sources["PENGUIN_R2_SECRET_ACCESS_KEY"]],
        "PENGUIN_STATE_BUCKET": settings.environment.state_bucket,
        "PENGUIN_LOG_BUCKET": settings.environment.log_bucket})
    python = Path(front) / ".venv" / "bin" / "python"
    done = run([str(python), "-m", "penguin_front", "check-credentials"], env=child,
               stdout=sys.stdout, stderr=sys.stderr)
    return done.returncode


def run_check(settings, commits, environ, *, whole=False, connector=None, mac=None,
              waiting=(), run=subprocess.run, front=config.REPOSITORY / "front"):
    """The deploy check (the front server's `check-deploy`), given the commit each service
    runs, and the connector version to be served (`connector`, a code id or "none"; None asks
    nothing of it; `mac` the earlier code its Mac program is of, if any; `waiting` the one that waits for a
    signature, which may be offered by then); its status. It asks the hosted address what needs no sign-in, the front server's
    report of its joints among it, and is given no credential and no secret: every variable
    of PenguinSlicer's, of the owner's, of Cloudflare's and GitHub's is left out of its environment."""
    child = {k: v for k, v in environ.items()
             if not k.startswith(("PENGUIN_", "PENGUINSLICER_", "POPCORNPENGUINS_",
                                  "RAILWAY_", "GH_"))}
    python = Path(front) / ".venv" / "bin" / "python"
    done = run([str(python), "-m", "penguin_front", "check-deploy", "--url",
                settings.environment.address, "--expect", commits[FRONT],
                "--expect-slice", commits[SLICE], *(["--whole"] if whole else []),
                *(["--connector-version", connector] if connector else []),
                *(["--connector-mac", mac] if mac else []),
                *(word for code in waiting for word in ("--connector-waiting", code))],
               env=child, stdout=sys.stdout, stderr=sys.stderr)
    return done.returncode
