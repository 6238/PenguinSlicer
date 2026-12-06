"""PenguinSlicer's hosting commands: `setup`, `deploy` and `check`, each for one environment.

    python -m penguin_deploy setup staging [--allow-missing-secrets]
    python -m penguin_deploy deploy staging --commit <commit> [--every-service] [--allow-unmerged]
    python -m penguin_deploy check staging

Everything comes from the settings file and the environment (RAILWAY_API_TOKEN,
POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID and the owner's
secrets the settings file names); nothing is asked, so a workflow can run them. Status: 0
done; 1 failed (a deploy or the check failed, a secret is missing, Railway or Cloudflare
refused); 2 refused (an argument, a name or a state the commands will not act on).
Guide: docs/guides/hosting.md.
"""

import argparse
import os
import sys
import time

from . import config, deploy as deploy_module, setup as setup_module
from .cloudflare import Cloudflare, CloudflareError
from .git import Git
from .railway import Railway, RailwayError, RateLimited

TOKENS = {"railway": "RAILWAY_API_TOKEN", "cloudflare": "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN"}


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_deploy",
                                     description="PenguinSlicer's hosting commands")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="bring an environment to the settings file")
    setup.add_argument("environment")
    setup.add_argument("--allow-missing-secrets", action="store_true",
                       help="do everything else when an owner's secret is absent, then fail")
    deploy = commands.add_parser("deploy", help="deploy a commit and run the deploy check")
    deploy.add_argument("environment")
    deploy.add_argument("--commit", required=True)
    deploy.add_argument("--every-service", action="store_true",
                        help="deploy both services whatever changed")
    deploy.add_argument("--allow-unmerged", action="store_true",
                        help="staging only: take a commit that is not on main")
    check = commands.add_parser("check", help="run the deploy check alone")
    check.add_argument("environment")
    return parser.parse_args(argv)


def main(argv=None, *, environ=None, out=None, clients=None, git=None, check=None,
         clock=time.monotonic, sleep=time.sleep, settings=None):
    """The command; its status. `clients`, `git` and `check` are replaced in tests."""
    environ = dict(os.environ) if environ is None else environ
    out = out or sys.stdout

    def say(text):
        print(text, file=out, flush=True)

    try:
        args = parse(argv)
        config.guard_environment(args.environment)
        settings = settings or config.load()
        railway, cloudflare = clients or _clients(args.command, environ)
        git = git or Git()
        check = check or (lambda environment, commits: deploy_module.run_check(
            settings, environment, commits, environ))
        if args.command == "setup":
            setup_module.setup(settings, args.environment, railway, cloudflare, environ,
                               say=say, allow_missing_secrets=args.allow_missing_secrets)
            say(f"{args.environment} is set up as the settings file says")
        elif args.command == "deploy":
            deploy_module.deploy(settings, args.environment, args.commit, railway, git, check,
                                 say=say, clock=clock, sleep=sleep,
                                 allow_unmerged=args.allow_unmerged,
                                 every_service=args.every_service)
        else:
            railway.resolve(settings.project_id)
            commits = {name: railway.variables(name, args.environment).get(
                config.RELEASE_VARIABLE) for name in config.SERVICES}
            if not all(commits.values()):
                raise deploy_module.DeployFailed("no commit is recorded for a service: deploy "
                                                 "it first")
            if check(args.environment, commits) != 0:
                raise deploy_module.DeployFailed(f"the deploy check failed in {args.environment}")
            say(f"the deploy check passed in {args.environment}")
        return 0
    except (config.Refused, setup_module.Unsafe) as exc:
        say(f"refused: {exc}")
        return 2
    except config.MissingSecret as exc:
        say("stopped: these variables are absent from the environment: "
            + ", ".join(exc.names) + ". Ask the owner to store each (docs/guides/hosting.md, "
            "\"The owner's secrets\").")
        return 1
    except RateLimited as exc:
        say(f"stopped: {exc}")
        return 1
    except (deploy_module.DeployFailed, RailwayError, CloudflareError) as exc:
        say(f"failed: {exc}")
        return 1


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
