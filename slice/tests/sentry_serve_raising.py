"""`serve` with a hook that raises in the main thread, for tests/test_sentry_process.py: the
wait for a stop raises once the server listens, so the exception ends the process through the
Sentry sender's sys.excepthook.

    python sentry_serve_raising.py --work <dir>
"""
import sys

import without_limits  # noqa: F401  (takes the limits out)
from penguin_slice import __main__ as cli


def raising(*args, **kwargs):
    raise RuntimeError("raised in the main thread once listening")


if __name__ == "__main__":
    cli.run_until_stopped = raising
    sys.exit(cli.main(["serve", "--work", sys.argv[2], "--port", "0"]))
