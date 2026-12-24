"""Which code a build is of: `identity.py code|built|commit [--release]`, standard library only.

The code id is the first twelve digits of git's hash of this folder at the commit checked out,
so anyone can work it out from a commit, and the same files give the same code id at every
commit. The build time is the time of the last commit on the first-parent line that changed the
folder, in UTC. `--release` refuses a checkout that cannot say either rightly."""

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1]


class NotKnown(Exception):
    """The checkout cannot say which code this is."""


def _git(folder, *words):
    done = subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True)
    if done.returncode:
        raise NotKnown(done.stderr.strip() or f"git {words[0]} failed")
    return done.stdout.strip()


def commit(folder=FOLDER):
    return _git(folder, "rev-parse", "HEAD")


def code_id(folder=FOLDER):
    return _git(folder, "rev-parse", "HEAD:./")[:12]


def built(folder=FOLDER):
    at = _git(folder, "log", "-1", "--first-parent", "--format=%ct", "--", ".")
    return datetime.fromtimestamp(int(at), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(folder=FOLDER):
    """Refuse files that no commit holds, and a history cut short."""
    if _git(folder, "status", "--porcelain", "--", "."):
        raise NotKnown("the folder holds changes no commit has")
    if _git(folder, "rev-parse", "--is-shallow-repository") != "false":
        raise NotKnown("the checkout's history is cut short, so the build time cannot be read")


def main(argv):
    # The build script reads the line; Windows' own line end would stay in what it reads.
    sys.stdout.reconfigure(newline="\n")
    try:
        if "--release" in argv:
            check()
        print({"code": code_id, "built": built, "commit": commit}[argv[0]]())
    except NotKnown as why:
        sys.exit(f"identity: {why}")


if __name__ == "__main__":
    main(sys.argv[1:])
