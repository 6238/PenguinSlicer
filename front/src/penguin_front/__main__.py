"""The front server's commands: serve PenguinSlicer's address, and list the connectors still to
be given a new token after the relay's secret key is replaced.

    uv run --project front python -m penguin_front serve [--host 127.0.0.1] [--port 8600]
    uv run --project front python -m penguin_front previous-key-connectors
    uv run --project front python -m penguin_front onshape-calibration [--host] [--out]
    uv run --project front python -m penguin_front check-credentials
    uv run --project front python -m penguin_front connector-bucket list | get | put | delete
    uv run --project front python -m penguin_front log [--report NAME] [filters]
    uv run --project front python -m penguin_front check-deploy --url URL --expect COMMIT \\
        --expect-slice COMMIT
    uv run --project front python -m penguin_front sentry-test --mark MARK
    uv run --project front python -m penguin_front profile-to-default --group ID \\
        --filament NAME --profile NAME [--state-dir FOLDER] [--slice-url ADDRESS]

The settings come from the environment (settings.py); a setting it refuses stops the command
before it does anything, with a message naming the setting on standard error and exit
status 2.
"""

import argparse
import sys

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8600


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_front",
                                     description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    serve_cmd = commands.add_parser("serve", help="serve PenguinSlicer's address")
    serve_cmd.add_argument("--host", default=DEFAULT_HOST)
    serve_cmd.add_argument("--port", type=int, default=DEFAULT_PORT)
    commands.add_parser("previous-key-connectors",
                        help="list the connectors still to be given a new token after the "
                             "relay's secret key is replaced")
    from .calibration import DEFAULT_OUT, PORT as CALIBRATION_PORT

    calibrate = commands.add_parser(
        "onshape-calibration",
        help="serve until one real sign-in with Onshape is made, and record its answers' "
             "shapes for the stand-in's author (calibration.py)")
    calibrate.add_argument("--host", default=DEFAULT_HOST)
    # 6238 is the only development address registered with the app; another port is for
    # the tests' stand-in only.
    calibrate.add_argument("--port", type=int, default=CALIBRATION_PORT,
                           help=argparse.SUPPRESS)
    calibrate.add_argument("--out", default=str(DEFAULT_OUT))
    # Named here for the help; `main` hands their arguments to their own modules
    # (log_reading, deploy_check).
    commands.add_parser("log", help="read the log bucket")
    commands.add_parser("check-deploy", help="check the hosted service after a deploy")
    commands.add_parser("check-credentials",
                        help="try the owner's R2 credentials on the two buckets")
    commands.add_parser("connector-bucket",
                        help="read and write the connector bucket, for the deploy command")
    commands.add_parser("profile-to-default",
                        help="copy a profile an Onshape group made into the built-in default")
    commands.add_parser("sentry-test",
                        help="send one test error and one test line to Sentry, each ending "
                             "in --mark (12 hexadecimal digits)")
    return parser.parse_args(argv)


def main(argv=None, environ=None, stdout=None, stderr=None, clock=None):
    import os

    import penguin_delivery_relay

    argv = sys.argv[1:] if argv is None else argv
    stdout, stderr = stdout or sys.stdout, stderr or sys.stderr
    if argv and argv[0] == "sentry-test":
        from . import sentry

        return sentry.test_command(list(argv[1:]),
                                   environ=os.environ if environ is None else environ,
                                   stdout=stdout, stderr=stderr)
    if argv and argv[0] in ("log", "check-deploy", "check-credentials", "connector-bucket",
                            "profile-to-default"):
        # Their arguments, options among them, are read by their own modules.
        from . import connector_bucket, credentials_check, deploy_check, log_reading
        from . import profile_to_default
        from .clock import RealClock

        run = {"log": log_reading.main, "check-deploy": deploy_check.main,
               "check-credentials": credentials_check.main,
               "connector-bucket": connector_bucket.main,
               "profile-to-default": profile_to_default.main}[argv[0]]
        return run(list(argv[1:]), environ=os.environ if environ is None else environ,
                   stdout=stdout, stderr=stderr, clock=clock or RealClock())
    args = parse_args(argv)
    if args.command == "previous-key-connectors":
        from . import renewing
        from .clock import RealClock

        return renewing.run(environ=environ, stdout=stdout, stderr=stderr,
                            clock=clock or RealClock(), relay_package=penguin_delivery_relay)
    if args.command == "onshape-calibration":
        import os

        from . import calibration

        return calibration.run(args, environ=os.environ if environ is None else environ,
                               stdout=stdout, stderr=stderr,
                               relay_package=penguin_delivery_relay)
    from . import server

    # Printer delivery's relay, run inside this process (contracts/relay-caller.md).
    return server.serve(args, environ=environ, stdout=stdout, stderr=stderr,
                        relay_package=penguin_delivery_relay)


if __name__ == "__main__":  # pragma: no cover - the command line's entry
    sys.exit(main())
