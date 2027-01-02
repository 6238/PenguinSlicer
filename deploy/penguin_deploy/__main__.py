"""PenguinSlicer's hosting commands, for the one hosted environment (the Railway project's
production).

    python -m penguin_deploy release --pr <number> [--dry-run]
    python -m penguin_deploy setup
    python -m penguin_deploy deploy --commit <commit> [--every-service] [--allow-unmerged]
        [--require-connector]
    python -m penguin_deploy check
    python -m penguin_deploy check-credentials
    python -m penguin_deploy r2-calibration
    python -m penguin_deploy walk
    python -m penguin_deploy connector-debug [--out FOLDER --script FILE ...]   (temporary)
    python -m penguin_deploy camera-calibration --out FOLDER   (temporary)

and Sentry's (penguin_deploy/sentry*.py, the Sentry design):

    python -m penguin_deploy sentry-setup [--new-key]
    python -m penguin_deploy sentry-usage | sentry-recent --minutes N | sentry-logs --minutes N
        [--query Q] | sentry-repeating --hours N | runs --hours N | requests --hours N
        | failures --hours N
    python -m penguin_deploy sentry-resolve --issue ID
    python -m penguin_deploy sentry-test --mark M
    python -m penguin_deploy sentry-hosted-test --mark M | sentry-workfolder-check
    python -m penguin_deploy sentry-key-disable | sentry-key-enable | sentry-revoke-key --key K
    python -m penguin_deploy sentry-calibration

Everything comes from the settings file and the environment (RAILWAY_API_TOKEN,
POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID, SENTRY_AUTH_TOKEN
and the owner's secrets the settings file names); nothing is asked, so a workflow can run them.
Each command first checks that everything it needs is present (each variable, Railway's
command-line tool, the front server's environment the checks run in, `[sentry]`'s organisation
and host) and stops naming what is missing before it changes anything. The deploy command runs
the deploy check, then the walk (walk.py), sends its run lines to Sentry and prints the month's
Sentry use at its end; Sentry not answering never stops it.
Status: 0 done; 1 failed (a deploy, a check or the walk failed, something is missing,
Railway, Cloudflare or Sentry refused or was asked too often); 2 refused (an argument, a name or
a state the commands will not act on); 3 the walk not finished because the slicer was busy
with a user's slice, which is not a failure of the release; 4 all of it passed, and the front
server was not given the commit's own connector version, which could not be had. The release command (release.py) ends with one line, `release: ok ...` (0) or `release: STOPPED at ...` (1). Guide: docs/guides/hosting.md.
"""

import argparse
import dataclasses
import os
import shutil
import subprocess
import sys
import time

from . import config, connector_debug, connector_version, deploy as deploy_module
from . import r2_calibration, release as release_module, setup as setup_module
from . import sentry as sentry_module, sentry_calibration, sentry_hosted, sentry_read
from . import sentry_send, sentry_setup
from . import walk as walk_module, web
from .cloudflare import Cloudflare, CloudflareError
from .git import Git
from .github import TOKEN_VARIABLE as GITHUB_TOKEN, GitHub
from .railway import RAILWAY_CLI, Railway, RailwayError, RateLimited

TOKENS = {"railway": "RAILWAY_API_TOKEN", "cloudflare": "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN",
          "sentry": sentry_module.TOKEN_VARIABLE}
ACCOUNT = setup_module.ACCOUNT_VARIABLE
UV = "uv"
#: The commands that read Sentry's interface with SENTRY_AUTH_TOKEN alone.
SENTRY_COMMANDS = ("sentry-setup", "sentry-usage", "sentry-recent", "sentry-logs",
                   "sentry-repeating", "runs", "requests", "failures", "sentry-resolve",
                   "sentry-test", "sentry-key-disable", "sentry-key-enable",
                   "sentry-calibration")
HOSTED_COMMANDS = ("sentry-hosted-test", "sentry-workfolder-check")
#: What each command needs from the environment, beyond the owner's secrets the setup command
#: names itself (`setup.owner_secrets_missing`).
#: The deploy check holds no credential (it asks the front server's report of its joints), so
#: deploying and checking need Railway's token alone; the deploy reads Sentry's DSN with
#: SENTRY_AUTH_TOKEN when it is there, and finds a new connector version with GitHub's token and
#: Cloudflare's, and goes on without any of them.
NEEDS = {"setup": (TOKENS["railway"], TOKENS["cloudflare"], ACCOUNT),
         "deploy": (TOKENS["railway"],),
         # The whole of it, so that nothing is found missing half way; the owner's values too
         # (`missing_for`), with which the deploy check fails a front server that runs reduced.
         "release": (TOKENS["railway"], TOKENS["cloudflare"], ACCOUNT, TOKENS["sentry"],
                     GITHUB_TOKEN),
         "check": (TOKENS["railway"],),
         "check-credentials": (ACCOUNT,),
         "r2-calibration": (TOKENS["cloudflare"], ACCOUNT),
         # The walk reads the cookie key at Railway with the same token.
         "walk": (TOKENS["railway"],),
         "connector-debug": (TOKENS["railway"],), "camera-calibration": (TOKENS["railway"],),
         **{command: (TOKENS["sentry"],) for command in SENTRY_COMMANDS},
         # The key stored at Railway is never revoked: it is read there first.
         "sentry-revoke-key": (TOKENS["sentry"], TOKENS["railway"]),
         # Railway's tool reads RAILWAY_API_TOKEN itself.
         **{command: (TOKENS["railway"],) for command in HOSTED_COMMANDS}}
#: The tools each command runs (the walk has the front server's code make its cookie).
TOOLS = {"setup": ("front",), "deploy": ("railway", "front"),
         "release": ("railway", "front", "make", UV), "check": ("front",),
         "check-credentials": ("front",), "r2-calibration": ("front",), "walk": ("front",),
         "connector-debug": ("front",), "camera-calibration": ("front",),
         **{command: () for command in SENTRY_COMMANDS + ("sentry-revoke-key",)},
         **{command: ("railway",) for command in HOSTED_COMMANDS}}
TOOL_WORDS = {
    "make": "make (not found on this machine)",
    UV: f"{UV} (not found on this machine: it brings the front server's environment up to date)",
    "railway": f"{RAILWAY_CLI} (Railway's command-line tool, not found on this machine: see "
               "docs/guides/hosting.md, \"What you need\")",
    "front": "front/.venv (the front server's environment, which the checks run in: "
             "make -C front install)"}


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_deploy",
                                     description="PenguinSlicer's hosting commands")
    commands = parser.add_subparsers(dest="command", required=True)
    release = commands.add_parser("release", help="release one pull request: its checks, the "
                                                  "merge, the deploy and what then runs")
    release.add_argument("--pr", required=True, type=int)
    release.add_argument("--dry-run", action="store_true",
                         help="look at everything the release needs and change nothing")
    commands.add_parser("setup", help="bring the hosting to the settings file (a value the "
                                      "owner makes that is absent is said, and the front "
                                      "server runs reduced)")
    deploy = commands.add_parser("deploy", help="deploy a commit and run the deploy check")
    deploy.add_argument("--commit", required=True)
    deploy.add_argument("--every-service", action="store_true",
                        help="deploy both services whatever changed")
    deploy.add_argument("--allow-unmerged", action="store_true",
                        help="take a commit that is not on main")
    deploy.add_argument("--require-connector", action="store_true",
                        help="stop before touching anything unless the commit's own connector "
                             "version can be had, waiting for its build")
    commands.add_parser("check", help="run the deploy check alone")
    commands.add_parser("check-credentials",
                        help="try the owner's R2 credential on the two buckets")
    commands.add_parser("r2-calibration",
                        help="run the bucket interface's tests against a throwaway bucket of "
                             "the run's own")
    commands.add_parser("walk", help="walk the hosted service as the test identity")
    # TEMPORARY, for the camera's calibration (connector_debug.py).
    debug = commands.add_parser("connector-debug", help="list the printer connectors in debug "
                                "mode, or send one a test script and fetch its result")
    debug.add_argument("--script", action="append", default=[])
    calibration = commands.add_parser("camera-calibration",
                                      help="the camera's series of pictures, through a printer "
                                           "connector in debug mode")
    debug.add_argument("--name", default="test-script")
    debug.add_argument("--time-limit", type=int, default=120)
    for command, needed in ((debug, False), (calibration, True)):
        command.add_argument("--out", required=needed)
        command.add_argument("--connector")
        command.add_argument("--printer")
    setup = commands.add_parser("sentry-setup", help="bring PenguinSlicer's Sentry project, "
                                                     "key and mail workflow to the design")
    setup.add_argument("--new-key", action="store_true",
                       help="make a new client key (the DSN's rotation)")
    commands.add_parser("sentry-usage", help="the billing month's Sentry use")
    for name, unit, words in (("sentry-recent", "--minutes", "issues with an error"),
                              ("sentry-logs", "--minutes", "log lines"),
                              ("sentry-repeating", "--hours", "faults repeating"),
                              ("runs", "--hours", "run lines by work"),
                              ("requests", "--hours", "requests by type, the slowest"),
                              ("failures", "--hours", "failures users could act on")):
        reader = commands.add_parser(name, help=f"{words} in the span")
        reader.add_argument(unit, type=int, required=True)
        if name == "sentry-logs":
            reader.add_argument("--query", default="")
    resolve = commands.add_parser("sentry-resolve", help="mark one issue resolved")
    resolve.add_argument("--issue", required=True)
    for name in ("sentry-test", "sentry-hosted-test"):
        test = commands.add_parser(name, help="send the test errors and lines and read back")
        test.add_argument("--mark", required=True)
    commands.add_parser("sentry-workfolder-check",
                        help="whether the slice service's work folder survives a restart")
    commands.add_parser("sentry-key-disable", help="stop every send at once")
    commands.add_parser("sentry-key-enable", help="undo sentry-key-disable")
    revoke = commands.add_parser("sentry-revoke-key", help="revoke one old client key")
    revoke.add_argument("--key", required=True)
    commands.add_parser("sentry-calibration",
                        help="the read-only calls of the calibration run, saved as shapes")
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        raise config.Refused("the command's arguments (see --help)") from exc


def _found(tool):
    if tool != "front":
        return shutil.which(RAILWAY_CLI if tool == "railway" else tool) is not None
    return (config.REPOSITORY / "front" / ".venv" / "bin" / "python").exists()


def missing_for(command, settings, environ, found=_found):
    """What `command` needs and lacks, in the order named: each variable, then each tool, then
    `[sentry]`'s organisation and host for a command that reads Sentry. The setup command names
    the owner's secrets itself (it may go on without them)."""
    missing = [name for name in NEEDS[command] if not environ.get(name)]
    if command == "check-credentials":
        missing += [source for source in settings.owner_secrets("penguinslicer-front").values()
                    if source.startswith("PENGUINSLICER_R2_") and not environ.get(source)]
    if command == "release":
        missing += setup_module.owner_secrets_missing(settings, environ)
    missing += [TOOL_WORDS[tool] for tool in TOOLS[command] if not found(tool)]
    if command in SENTRY_COMMANDS + ("sentry-revoke-key", "release"):
        missing += settings.sentry.missing()
    return missing


def main(argv=None, *, environ=None, out=None, clients=None, git=None, check=None,
         try_credentials=None, calibrate=None, found=_found, walk=None, clock=time.monotonic,
         sleep=time.sleep, settings=None, sentry_opener=None, now=time.time,
         ssh_run=subprocess.run, shapes=None, connector=None, outside=None):
    """The command; its status. `clients`, `git`, `check`, `try_credentials`, `calibrate`,
    `found` and `walk` (`walk(railway)`, the walk's status) are replaced in tests;
    `sentry_opener` (FakeSentry), `now` (Sentry's clock), `ssh_run` (a stand-in for the
    `railway` program) and `shapes` (the calibration's folder) too, and `connector`
    (the deploy's `ConnectorVersions`), and `outside` (`release.Outside`)."""
    environ = dict(os.environ) if environ is None else environ
    out = out or sys.stdout
    redactor = sentry_module.Redactor()
    releasing = (sys.argv[1:] if argv is None else argv)[:1] == ["release"]

    def stopped(kind, why):
        # The release ends in its one line wherever it stops, and with its one status.
        say(f"release: STOPPED at the start: {why}; whether it is merged or deployed was "
            "not looked at; mend it, then run the same command again" if releasing else f"{kind}: {why}")

    def say(text):
        print(redactor.text(text), file=out, flush=True)

    try:
        args = parse(argv)
        settings = settings or config.load()
        redactor = sentry_module.Redactor(sentry_module.secrets_in(environ, settings))
        # The organisation and the host, empty in the public settings file, found where the
        # command runs (the environment, what the token names, or else the one organisation
        # Sentry lists for the token).
        settings = dataclasses.replace(settings, sentry=_resolved_sentry(
            args.command, settings.sentry, environ, sentry_opener))
        missing = missing_for(args.command, settings, environ, found)
        if missing:
            raise config.MissingSecret(missing)
        if args.command in SENTRY_COMMANDS + ("sentry-revoke-key",):
            return _sentry_command(args, settings, environ, say, redactor, clients=clients,
                                   opener=sentry_opener, now=now, clock=clock, sleep=sleep,
                                   git=git, shapes=shapes)
        if args.command in HOSTED_COMMANDS:
            if args.command == "sentry-hosted-test":
                return sentry_hosted.hosted_test(settings, args.mark, environ, run=ssh_run,
                                                 say=say, redactor=redactor)
            return sentry_hosted.workfolder_check(settings, environ, run=ssh_run, say=say,
                                                  redactor=redactor, sleep=sleep)
        railway, cloudflare = clients or _clients(args.command, environ)
        git = git or Git()
        if args.command == "release":
            return _release(args, settings, environ, railway, cloudflare, git, walk, say, redactor,
                            outside=outside or release_module.Outside(), opener=sentry_opener,
                            now=now, clock=clock, sleep=sleep)
        if args.command == "deploy":
            connector = connector or connector_version.ConnectorVersions(
                settings, git, connector_version.Bucket(settings, environ, cloudflare,
                                                        hide=redactor.add),
                GitHub(environ.get(GITHUB_TOKEN)), require=args.require_connector, say=say,
                clock=clock, sleep=sleep)
        # Once the owner's values are here, the check fails a front server that runs reduced:
        # a release can never quietly fall back to the reduced form.
        check = check or (lambda commits: deploy_module.run_check(
            settings, commits, environ,
            whole=setup_module.owner_values_complete(settings, environ),
            connector=connector.shipping.expected if connector else None,
            mac=connector.shipping.mac if connector else None,
            waiting=connector.shipping.may_be_signed if connector else ()))
        try_credentials = try_credentials or (
            lambda: deploy_module.run_credentials_check(settings, environ))
        walk = walk or (lambda client: walk_module.walk(settings, client, environ, say=say))
        if args.command == "walk":
            railway.resolve(settings.project_id)
            return _walked(walk(railway), say)
        if args.command in ("connector-debug", "camera-calibration"):
            return _connector_debug(args, settings, railway, environ, say)
        if args.command == "setup":
            setup_module.setup(settings, railway, cloudflare, environ, say=say,
                               try_credentials=try_credentials,
                               read_dsn=lambda: _read_dsn(settings, environ, sentry_opener,
                                                          redactor))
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
            return _deploy(args, settings, environ, railway, git, check, walk, say, redactor,
                           opener=sentry_opener, now=now, clock=clock, sleep=sleep,
                           connector=connector)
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
        stopped("refused", exc)
        return 1 if releasing else 2
    except sentry_module.OrganisationUnknown as exc:
        stopped("stopped before anything was changed", f"{exc}.")
        return 1
    except config.MissingSecret as exc:
        stopped("stopped before anything was changed", "still to be given: " + ", ".join(exc.names)
            + ". A secret is stored by the owner and reaches the shell as that variable; a "
            "setting is filled in deploy/settings.toml; a tool is installed "
            "(docs/guides/hosting.md, \"What you need\" and \"The owner's secrets\").")
        return 1
    except RateLimited as exc:
        say(f"stopped: {exc}")
        return 1
    except (deploy_module.DeployFailed, setup_module.CredentialsFailed,
            setup_module.SentryDsnMissing, sentry_module.SentryRefused, RailwayError,
            CloudflareError) as exc:
        say(f"failed: {exc}")
        return 1


def _resolved_sentry(command, sentry_settings, environ, opener):
    """`[sentry]` resolved (`config.SentrySettings.resolved`). A command that reads Sentry
    with the token in the shell asks Sentry for the organisation when nothing else gives it;
    when that fails the command stops (`sentry.OrganisationUnknown`), but for the deploy,
    which goes on without its Sentry lines, as Sentry not answering never changes its
    outcome."""
    token = environ.get(TOKENS["sentry"])
    if not token or command not in SENTRY_COMMANDS + ("sentry-revoke-key", "setup", "deploy",
                                                    "release"):
        return sentry_settings.resolved(environ)
    try:
        return sentry_settings.resolved(
            environ, ask=lambda: sentry_module.organisation_of(token, opener=opener))
    except sentry_module.OrganisationUnknown:
        if command != "deploy":
            raise
        return sentry_settings.resolved(environ)


def _connector_debug(args, settings, railway, environ, say):
    """TEMPORARY: a test script, or the camera's series, for a printer connector in debug mode."""
    if args.command == "connector-debug" and not args.script:
        arguments = ["list"]
    else:
        if not args.out:
            raise config.Refused("a script needs --out, a folder for what it brings back")
        what = connector_debug.SERIES if args.command == "camera-calibration" else (
            "--name", args.name, "--time-limit", str(args.time_limit),
            *(word for path in args.script for word in ("--script", os.path.abspath(path))))
        arguments = ["run", "--out", connector_debug.outside_the_checkout(args.out), *what]
        for option in ("connector", "printer"):
            if getattr(args, option):
                arguments += [f"--{option}", getattr(args, option)]
    railway.resolve(settings.project_id)
    return connector_debug.run(settings, railway, environ, arguments, say=say)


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
        if TOKENS["railway"] in NEEDS[command] else None
    cloudflare = Cloudflare(environ[TOKENS["cloudflare"]], environ[ACCOUNT]) \
        if command in ("setup", "r2-calibration") else None
    if command in ("deploy", "release") and environ.get(TOKENS["cloudflare"]) and environ.get(ACCOUNT):
        # For the connector bucket alone; a silence never holds a deploy long.
        cloudflare = Cloudflare(environ[TOKENS["cloudflare"]], environ[ACCOUNT],
                                timeout=web.FETCH_TIMEOUT_S)
    return railway, cloudflare


def _api(settings, environ, opener):
    return sentry_module.SentryApi(settings.sentry.host, environ[TOKENS["sentry"]],
                                   opener=opener)


def _release(args, settings, environ, railway, cloudflare, git, walk, say, redactor, *, outside,
             opener, now, clock, sleep):
    """The release command, made of the other commands' parts."""
    github = GitHub(environ[GITHUB_TOKEN], fetch=outside.fetch)

    def quietly(argv, *, env, stdout, stderr):
        """A check run as a process: its report is said only when it fails."""
        done = outside.run(argv, env=env, capture_output=True, text=True)
        if done.returncode != 0:
            for line in (done.stdout + done.stderr).splitlines():
                say(f"  {line}")
        return done

    def versions(require):
        return connector_version.ConnectorVersions(
            settings, git, connector_version.Bucket(settings, environ, cloudflare,
                                                    run=outside.run, hide=redactor.add),
            github, require=require, say=say, clock=clock, sleep=sleep, fetch=outside.fetch,
            wait_s=release_module.PROGRAMS_WAIT_S)

    def deploy(full, every_service, connector):
        status = _deploy(
            argparse.Namespace(commit=full, allow_unmerged=False, every_service=every_service),
            settings, environ, railway, git,
            lambda commits: deploy_module.run_check(settings, commits, environ, whole=True,
                                                    connector=connector.shipping.expected,
                                                    mac=connector.shipping.mac,
                                                    waiting=connector.shipping.may_be_signed,
                                                    run=quietly),
            walk or (lambda client: walk_module.walk(settings, client, environ, say=say)),
            say, redactor, opener=opener, now=now, clock=clock, sleep=sleep, connector=connector)
        return status, connector.shipping

    def setup():
        setup_module.setup(
            settings, railway, cloudflare, environ, say=say,
            try_credentials=lambda: deploy_module.run_credentials_check(settings, environ,
                                                                        run=quietly),
            read_dsn=lambda: _read_dsn(settings, environ, opener, redactor))

    argv = ["release", "--pr", str(args.pr)]
    return release_module.Release(
        settings, environ, railway, git, github, outside=outside, versions=versions, deploy=deploy,
        setup=setup, reader=lambda: sentry_read.Reader(_api(settings, environ, opener),
                                                       settings.sentry, say),
        say=say, clock=clock, sleep=sleep, now=now).run(args.pr, argv, dry_run=args.dry_run)


def _read_dsn(settings, environ, opener, redactor):
    """The project's DSN for the setup command, added to what is never printed; raises with
    the reason when it cannot be read."""
    missing = settings.sentry.missing() + (
        [] if environ.get(TOKENS["sentry"]) else [f"{TOKENS['sentry']} not given"])
    if missing:
        raise sentry_module.SentryRefused(", ".join(missing))
    dsn = sentry_module.read_dsn(_api(settings, environ, opener), settings.sentry)
    redactor.add(dsn)
    return dsn


def _deploy(args, settings, environ, railway, git, check, walk, say, redactor, *, opener, now,
            clock, sleep, connector):
    """The deploy with its run lines, then the walk, then the month's Sentry use; Sentry not
    answering never changes the outcome."""
    full = git.resolve(args.commit)
    dsn, api = None, None
    if environ.get(TOKENS["sentry"]) and not settings.sentry.missing():
        api = _api(settings, environ, opener)
        try:
            dsn = sentry_module.read_dsn(api, settings.sentry)
            redactor.add(dsn)
        except sentry_module.SentryRefused:
            dsn = None
    sender = sentry_send.Sender(dsn, full, redactor=redactor, opener=opener, now=now, say=say)
    run = sentry_send.DeployRun(sender, clock=clock, say=say)
    outcome, status = "failed", 1
    try:
        deploy_module.deploy(settings, full, railway, git, check, say=run.say, clock=clock,
                             sleep=sleep, allow_unmerged=args.allow_unmerged,
                             every_service=args.every_service, run=run,
                             connector=connector)
        # After the deploy check passed: the walk, which fails the command as a failed check
        # does (nothing is rolled back by itself).
        with run.step("walk") as step:
            walked = walk(railway)
            step.exit_code = 1 if walked == walk_module.FAILED else 0
            run.walk = {walk_module.FAILED: "failed", walk_module.BUSY: "busy"}.get(
                walked, "passed")
        status = _walked(walked, run.say)
        if status == 0 and connector.shipping.short:
            shipping = connector.shipping
            run.say("the deploy passed, without the connector version of its own commit (why is "
                    "above)" + (f"; it offers {shipping.code or 'NONE'}" if shipping.known else ""))
            status = connector_version.NOT_ITS_OWN
        outcome = "ok"
        return status
    except KeyboardInterrupt:
        outcome = "stopped"
        raise
    finally:
        connector.close()
        month = _month_use(api, settings, say, now) if run.started is not None or api else None
        if run.started is not None:
            run.finish(outcome, month_errors=month)


def _month_use(api, settings, say, now):
    """The month's Sentry errors, printed at the deploy's end with a warning past
    `MONTH_WARNING`; None, said, when Sentry does not answer."""
    try:
        if api is None:
            raise sentry_module.SentryRefused("no token")
        use = sentry_read.Reader(api, settings.sentry, say).month_use(now())
    except Exception:  # noqa: BLE001 - the month's use never fails a deploy
        say("sentry: month's use not read")
        return None
    say(f"sentry: month's use: {use['total']:,} errors of {sentry_module.MONTHLY_ERRORS:,} "
        f"({settings.sentry.project} {use['penguinslicer']:,}, the organisation's other "
        f"projects {use['others']:,}; {sentry_read.COUNTS_LATE})")
    if use["total"] > sentry_module.MONTH_WARNING:
        say(f"sentry: warning: the month's use has passed {sentry_module.MONTH_WARNING:,} of "
            f"{sentry_module.MONTHLY_ERRORS:,}")
    return use["total"]


def _sentry_command(args, settings, environ, say, redactor, *, clients, opener, now, clock,
                    sleep, git, shapes):
    api = _api(settings, environ, opener)
    command = args.command
    if command == "sentry-setup":
        refused = sentry_setup.SentrySetup(api, settings.sentry, say, redactor.add).run(
            new_key=args.new_key)
        if refused:
            say(f"sentry-setup: refused: {', '.join(refused)}")
            return 1
        say("sentry-setup: ok")
        return 0
    if command in ("sentry-key-disable", "sentry-key-enable"):
        return sentry_setup.set_keys_active(api, settings.sentry,
                                            command == "sentry-key-enable", say)
    if command == "sentry-revoke-key":
        railway = (clients or _clients(command, environ))[0]
        railway.resolve(settings.project_id)
        stored = [railway.variables(name, settings.environment.name).get(
            config.SENTRY_DSN_VARIABLE) for name in config.SERVICES]
        for dsn in stored:
            redactor.add(dsn)
        return sentry_setup.revoke_key(api, settings.sentry, args.key, stored, say)
    if command == "sentry-calibration":
        return sentry_calibration.calibrate(api, settings.sentry, say,
                                            **({"folder": shapes} if shapes else {}))
    reader = sentry_read.Reader(api, settings.sentry, say)
    if command == "sentry-usage":
        return reader.usage(now())
    if command == "sentry-recent":
        return reader.recent(args.minutes, now())
    if command == "sentry-logs":
        return reader.log_lines(args.minutes, args.query)
    if command == "sentry-repeating":
        return reader.repeating(args.hours)
    if command == "runs":
        return reader.runs(args.hours)
    if command == "requests":
        return reader.requests(args.hours)
    if command == "failures":
        return reader.failures(args.hours)
    if command == "sentry-resolve":
        return reader.resolve(args.issue)
    # sentry-test: the deploy command's own test, then the read-back.
    dsn = sentry_module.read_dsn(api, settings.sentry)
    redactor.add(dsn)
    release = (git or Git()).resolve("HEAD")
    sender = sentry_send.Sender(dsn, release, redactor=redactor, opener=opener, now=now,
                                say=say)
    return reader.test(args.mark, sender, clock=clock, sleep=sleep,
                       dsn_key=sentry_module.parse_dsn(dsn).key)


if __name__ == "__main__":  # pragma: no cover - the module run as a command
    sys.exit(main())
