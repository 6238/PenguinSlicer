"""PenguinSlicer's hosting commands, for the one hosted environment (the Railway project's
production).

    python -m penguin_deploy setup
    python -m penguin_deploy deploy --commit <commit> [--every-service] [--allow-unmerged]
    python -m penguin_deploy check
    python -m penguin_deploy check-credentials
    python -m penguin_deploy r2-calibration
    python -m penguin_deploy walk

Everything comes from the settings file and the environment (RAILWAY_API_TOKEN,
POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID and the owner's
secrets the settings file names); nothing is asked, so a workflow can run them. Each command
first checks that everything it needs is present (each variable, Railway's command-line tool,
the front server's environment the checks run in) and stops naming what is missing before
it changes anything. The deploy command runs the deploy check, then the walk (walk.py).
Status: 0 done; 1 failed (a deploy, a check or the walk failed, something is missing,
Railway or Cloudflare refused or was asked too often); 2 refused (an argument, a name or a
state the commands will not act on); 3 the walk not finished because the slicer was busy
with a user's slice, which is not a failure of the release. Guide: docs/guides/hosting.md.
"""

import argparse
import os
import shutil
import sys
import time

from . import config, deploy as deploy_module, r2_calibration, setup as setup_module
from . import walk as walk_module
from .cloudflare import Cloudflare, CloudflareError
from .git import Git
from .railway import RAILWAY_CLI, Railway, RailwayError, RateLimited

TOKENS = {"railway": "RAILWAY_API_TOKEN", "cloudflare": "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN"}
ACCOUNT = setup_module.ACCOUNT_VARIABLE
#: What each command needs from the environment, beyond the owner's secrets the setup command
#: names itself (`setup.owner_secrets_missing`).
#: The deploy check holds no credential (it asks the front server's report of its joints), so
#: deploying and checking need Railway's token alone.
NEEDS = {"setup": (TOKENS["railway"], TOKENS["cloudflare"], ACCOUNT),
         "deploy": (TOKENS["railway"],),
         "check": (TOKENS["railway"],),
         "check-credentials": (ACCOUNT,),
         "r2-calibration": (TOKENS["cloudflare"], ACCOUNT),
         # The walk reads the cookie key at Railway with the same token.
         "walk": (TOKENS["railway"],)}
#: The tools each command runs (the walk has the front server's code make its cookie).
TOOLS = {"setup": ("front",), "deploy": ("railway", "front"), "check": ("front",),
         "check-credentials": ("front",), "r2-calibration": ("front",), "walk": ("front",)}
TOOL_WORDS = {
    "railway": f"{RAILWAY_CLI} (Railway's command-line tool, not found on this machine: see "
               "docs/guides/hosting.md, \"What you need\")",
    "front": "front/.venv (the front server's environment, which the checks run in: "
             "make -C front install)"}


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_deploy",
                                     description="PenguinSlicer's hosting commands")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup", help="bring the hosting to the settings file (a value the "
                                      "owner makes that is absent is said, and the front "
                                      "server runs reduced)")
    deploy = commands.add_parser("deploy", help="deploy a commit and run the deploy check")
    deploy.add_argument("--commit", required=True)
    deploy.add_argument("--every-service", action="store_true",
                        help="deploy both services whatever changed")
    deploy.add_argument("--allow-unmerged", action="store_true",
                        help="take a commit that is not on main")
    commands.add_parser("check", help="run the deploy check alone")
    commands.add_parser("check-credentials",
                        help="try the owner's R2 credential on the two buckets")
    commands.add_parser("r2-calibration",
                        help="run the bucket interface's tests against a throwaway bucket of "
                             "the run's own")
    commands.add_parser("walk", help="walk the hosted service as the test identity")
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        raise config.Refused("the command's arguments (see --help)") from exc


def _found(tool):
    if tool == "railway":
        return shutil.which(RAILWAY_CLI) is not None
    return (config.REPOSITORY / "front" / ".venv" / "bin" / "python").exists()


def missing_for(command, settings, environ, found=_found):
    """What `command` needs and lacks, in the order named: each variable, then each tool.
    The setup command names the owner's secrets itself (it may go on without them)."""
    missing = [name for name in NEEDS[command] if not environ.get(name)]
    if command == "check-credentials":
        missing += [source for source in settings.owner_secrets("penguinslicer-front").values()
                    if source.startswith("PENGUINSLICER_R2_") and not environ.get(source)]
    missing += [TOOL_WORDS[tool] for tool in TOOLS[command] if not found(tool)]
    return missing


def main(argv=None, *, environ=None, out=None, clients=None, git=None, check=None,
         try_credentials=None, calibrate=None, found=_found, walk=None, clock=time.monotonic,
         sleep=time.sleep, settings=None):
    """The command; its status. `clients`, `git`, `check`, `try_credentials`, `calibrate`,
    `found` and `walk` (`walk(railway)`, the walk's status) are replaced in tests."""
    environ = dict(os.environ) if environ is None else environ
    out = out or sys.stdout

    def say(text):
        print(text, file=out, flush=True)

    try:
        args = parse(argv)
        settings = settings or config.load()
        missing = missing_for(args.command, settings, environ, found)
        if missing:
            raise config.MissingSecret(missing)
        railway, cloudflare = clients or _clients(args.command, environ)
        git = git or Git()
        # Once the owner's values are here, the check fails a front server that runs reduced:
        # a release can never quietly fall back to the reduced form.
        check = check or (lambda commits: deploy_module.run_check(
            settings, commits, environ,
            whole=setup_module.owner_values_complete(settings, environ)))
        try_credentials = try_credentials or (
            lambda: deploy_module.run_credentials_check(settings, environ))
        walk = walk or (lambda client: walk_module.walk(settings, client, environ, say=say))
        if args.command == "walk":
            railway.resolve(settings.project_id)
            return _walked(walk(railway), say)
        if args.command == "setup":
            setup_module.setup(settings, railway, cloudflare, environ, say=say,
                               try_credentials=try_credentials)
            say("the hosting is set up as the settings file says")
        elif args.command == "check-credentials":
            if try_credentials() != 0:
                raise setup_module.CredentialsFailed("the owner's R2 credential did not "
                                                     "pass its check (its report is above)")
            say("the owner's R2 credential passed its check")
        elif args.command == "r2-calibration":
            calibrate = calibrate or r2_calibration.calibrate
            if calibrate(settings, cloudflare, environ, say=say) != 0:
                return 1
        elif args.command == "deploy":
            deploy_module.deploy(settings, args.commit, railway, git, check, say=say,
                                 clock=clock, sleep=sleep, allow_unmerged=args.allow_unmerged,
                                 every_service=args.every_service)
            # After the deploy check passed: the walk, which fails the command as a failed
            # check does (nothing is rolled back by itself).
            return _walked(walk(railway), say)
        else:
            railway.resolve(settings.project_id)
            commits = {name: railway.variables(name, settings.environment.name).get(
                config.DEPLOYED_VARIABLE) for name in config.SERVICES}
            if not all(commits.values()):
                raise deploy_module.DeployFailed("no commit is recorded for a service: deploy "
                                                 "it first")
            if check(commits) != 0:
                raise deploy_module.DeployFailed("the deploy check failed")
            say("the deploy check passed")
        return 0
    except (config.Refused, setup_module.Unsafe) as exc:
        say(f"refused: {exc}")
        return 2
    except config.MissingSecret as exc:
        say("stopped before anything was changed: still to be given: " + ", ".join(exc.names)
            + ". A secret is stored by the owner and reaches the shell as that variable; a "
            "setting is filled in deploy/settings.toml; a tool is installed "
            "(docs/guides/hosting.md, \"What you need\" and \"The owner's secrets\").")
        return 1
    except RateLimited as exc:
        say(f"stopped: {exc}")
        return 1
    except (deploy_module.DeployFailed, setup_module.CredentialsFailed, RailwayError,
            CloudflareError) as exc:
        say(f"failed: {exc}")
        return 1


def _walked(status, say):
    """The command's status after the walk: 0 passed, 1 failed, 3 the slicer was busy."""
    if status == walk_module.FAILED:
        raise deploy_module.DeployFailed("the walk failed (its report is above)")
    if status == walk_module.BUSY:
        say("the walk did not finish: the slicer was busy (its report is above)")
        return walk_module.BUSY
    say("the walk passed")
    return 0


def _clients(command, environ):
    """The clients a command uses (its variables are present: `missing_for`)."""
    railway = Railway(environ[TOKENS["railway"]]) \
        if command in ("setup", "deploy", "check", "walk") else None
    cloudflare = Cloudflare(environ[TOKENS["cloudflare"]], environ[ACCOUNT]) \
        if command in ("setup", "r2-calibration") else None
    return railway, cloudflare


if __name__ == "__main__":  # pragma: no cover - the module run as a command
    sys.exit(main())
