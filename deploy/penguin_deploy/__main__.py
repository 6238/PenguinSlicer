"""PenguinSlicer's hosting commands: `setup`, `deploy` and `check`, for the one hosted
environment (the Railway project's production).

    python -m penguin_deploy setup [--allow-missing-secrets]
    python -m penguin_deploy deploy --commit <commit> [--every-service] [--allow-unmerged]
    python -m penguin_deploy check
    python -m penguin_deploy walk

Everything comes from the settings file and the environment (RAILWAY_API_TOKEN,
POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID and the owner's
secrets the settings file names); nothing is asked, so a workflow can run them. The deploy
command runs the deploy check, then the walk (walk.py). Status: 0 done; 1 failed (a deploy,
the check or the walk failed, a secret is missing, Railway or Cloudflare refused or was asked
too often); 2 refused (an argument, a name or a state the commands will not act on); 3 the
walk not finished because the slicer was busy with a user's slice, which is not a failure
of the release. Guide: docs/guides/hosting.md.
"""

import argparse
import os
import sys
import time
from datetime import datetime, timezone

from . import config, deploy as deploy_module, setup as setup_module, walk as walk_module
from .cloudflare import Cloudflare, CloudflareError
from .git import Git
from .railway import Railway, RailwayError, RateLimited

TOKENS = {"railway": "RAILWAY_API_TOKEN", "cloudflare": "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN"}


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_deploy",
                                     description="PenguinSlicer's hosting commands")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="bring the hosting to the settings file")
    setup.add_argument("--allow-missing-secrets", action="store_true",
                       help="do everything else when an owner's secret is absent, then fail")
    deploy = commands.add_parser("deploy", help="deploy a commit and run the deploy check")
    deploy.add_argument("--commit", required=True)
    deploy.add_argument("--every-service", action="store_true",
                        help="deploy both services whatever changed")
    deploy.add_argument("--allow-unmerged", action="store_true",
                        help="take a commit that is not on main")
    commands.add_parser("check", help="run the deploy check alone")
    commands.add_parser("walk", help="walk the hosted service as the test identity")
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        raise config.Refused("the command's arguments (see --help)") from exc


def main(argv=None, *, environ=None, out=None, clients=None, git=None, check=None,
         walk=None, clock=time.monotonic, sleep=time.sleep, settings=None):
    """The command; its status. `clients`, `git`, `check` and `walk` (`walk(railway)`, the
    walk's status) are replaced in tests."""
    environ = dict(os.environ) if environ is None else environ
    out = out or sys.stdout

    def say(text):
        print(text, file=out, flush=True)

    try:
        args = parse(argv)
        settings = settings or config.load()
        railway, cloudflare = clients or _clients(args.command, environ)
        git = git or Git()
        check = check or (lambda commits, since=None: deploy_module.run_check(
            settings, commits, environ, since))
        walk = walk or (lambda client: walk_module.walk(settings, client, environ, say=say))
        if args.command == "walk":
            railway.resolve(settings.project_id)
            return _walked(walk(railway), say)
        if args.command == "setup":
            setup_module.setup(settings, railway, cloudflare, environ, say=say,
                               allow_missing_secrets=args.allow_missing_secrets)
            say("the hosting is set up as the settings file says")
        elif args.command == "deploy":
            deploy_module.deploy(settings, args.commit, railway, git, check, say=say,
                                 clock=clock, sleep=sleep, allow_unmerged=args.allow_unmerged,
                                 every_service=args.every_service,
                                 since=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            # After the deploy check passed: the walk, which fails the command as a failed
            # check does (nothing is rolled back by itself).
            return _walked(walk(railway), say)
        else:
            railway.resolve(settings.project_id)
            commits = {name: railway.variables(name, settings.environment.name).get(
                config.RELEASE_VARIABLE) for name in config.SERVICES}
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
        say("stopped: still to be given: " + ", ".join(exc.names) + ". A secret is stored "
            "by the owner and reaches the shell as that variable; a setting is filled in "
            "deploy/settings.toml (docs/guides/hosting.md, \"The owner's secrets\").")
        return 1
    except RateLimited as exc:
        say(f"stopped: {exc}")
        return 1
    except (deploy_module.DeployFailed, RailwayError, CloudflareError) as exc:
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
    missing = [name for name in (TOKENS["railway"],) if not environ.get(name)]
    if command == "setup":
        missing += [name for name in (TOKENS["cloudflare"], setup_module.ACCOUNT_VARIABLE)
                    if not environ.get(name)]
    if missing:
        raise config.MissingSecret(missing)
    cloudflare = Cloudflare(environ[TOKENS["cloudflare"]], environ[setup_module.ACCOUNT_VARIABLE]) \
        if command == "setup" else None
    return Railway(environ[TOKENS["railway"]]), cloudflare


if __name__ == "__main__":  # pragma: no cover - the module run as a command
    sys.exit(main())
