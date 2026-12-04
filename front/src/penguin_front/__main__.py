"""The front server's commands: serve PenguinSlicer's address, and list the connectors still to
be given a new token after the relay's secret key is replaced.

    uv run --project front python -m penguin_front serve [--host 127.0.0.1] [--port 8600]
    uv run --project front python -m penguin_front previous-key-connectors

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
    return parser.parse_args(argv)


def main(argv=None, environ=None, stdout=None, stderr=None, clock=None):
    import penguin_delivery_relay

    args = parse_args(sys.argv[1:] if argv is None else argv)
    stdout, stderr = stdout or sys.stdout, stderr or sys.stderr
    if args.command == "previous-key-connectors":
        from . import renewing
        from .clock import RealClock

        return renewing.run(environ=environ, stdout=stdout, stderr=stderr,
                            clock=clock or RealClock(), relay_package=penguin_delivery_relay)
    from . import server

    # Printer delivery's relay, run inside this process (contracts/relay-caller.md).
    return server.serve(args, environ=environ, stdout=stdout, stderr=stderr,
                        relay_package=penguin_delivery_relay)


if __name__ == "__main__":  # pragma: no cover - the command line's entry
    sys.exit(main())
