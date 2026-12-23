"""TEMPORARY: a test script for a printer connector in debug mode (docs/specs/2026-12-22-
printer-camera-design.md, "The debug mode"), taken out when the camera's calibration ends.

The scripts are signed with a key that comes from the cookie key. This reads the cookie key at
Railway, as the walk does, and gives it on the standard input to the front server's own code
(`python -m penguin_front.connector_debug`), which signs, sends and fetches. The cookie key is
never printed, written or put in an argument."""

import subprocess
from pathlib import Path

from . import config
from .walk import _WITHHELD, COOKIE_KEY_VARIABLE, cookie_key

CAMERA = config.REPOSITORY / "delivery" / "scripts" / "camera"
#: The calibration's series, as arguments of the front server's command.
SERIES = ("--name", "camera-series", "--time-limit", "240",
          "--script", str(CAMERA / "camera_reader.py"), "--script", str(CAMERA / "camera_series.py"))


def outside_the_checkout(folder):
    """The folder for the pictures, refused inside the repository, which is public."""
    path = Path(folder).resolve()
    if path == config.REPOSITORY or config.REPOSITORY in path.parents:
        raise config.Refused("the folder for what a script brings back is inside the checkout; "
                             "pictures never go into the repository")
    return str(path)


def run(settings, railway, environ, arguments, *, say, url=None, start=subprocess.run,
        front=config.REPOSITORY / "front"):
    """The front server's command with `arguments`; its status."""
    key = cookie_key(railway, settings)
    if not key:
        say(f"no {COOKIE_KEY_VARIABLE} in the front service's variables at Railway")
        return 1
    child = {k: v for k, v in environ.items() if not k.startswith(_WITHHELD)}
    done = start([str(Path(front) / ".venv" / "bin" / "python"), "-m",
                  "penguin_front.connector_debug", "--url", url or settings.environment.address,
                  *arguments], input=key + "\n", env=child, text=True)
    return done.returncode
