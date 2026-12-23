"""The repository's history, read with git: which commit, whether it is on `main`, which
files changed between two commits, and a commit's files written to a folder for the upload."""

import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from . import config

#: The Rust connector's folder: a connector version's code id is git's own hash of it.
CONNECTOR_FOLDER = "delivery/connector-rust"
_FULL = re.compile(r"[0-9a-f]{40}")


class Git:
    def __init__(self, repository=config.REPOSITORY, run=subprocess.run):
        self._repository = str(repository)
        self._run = run

    def _git(self, *args, check=True, **kwargs):
        streams = {"stderr": subprocess.PIPE} if "stdout" in kwargs else {"capture_output": True}
        done = self._run(["git", "-C", self._repository, *args], **streams, **kwargs)
        if check and done.returncode != 0:
            raise config.Refused(f"git {' '.join(args)}: "
                                 f"{(done.stderr or b'').decode('utf-8', 'replace').strip()}")
        return done

    def resolve(self, commit):
        """The full id of `commit` (a name, a short id), or `Refused`."""
        if not isinstance(commit, str) or not re.fullmatch(r"[0-9A-Za-z._/-]{1,200}", commit):
            raise config.Refused(f"{commit!r} does not name a commit")
        full = self._git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}").stdout
        full = full.decode().strip()
        if not _FULL.fullmatch(full):
            raise config.Refused(f"{commit!r} does not name a commit")
        return full

    def on_main(self, full):
        """Whether `full` is a commit of origin's `main` (fetched first)."""
        self._git("fetch", "--quiet", "origin", "main")
        done = self._git("merge-base", "--is-ancestor", full, "origin/main", check=False)
        return done.returncode == 0

    def changed(self, old, new):
        """The paths changed between two commits; None when `old` is not in the history (a
        commit nobody has, so every service counts as changed)."""
        if not _FULL.fullmatch(old or "") or \
                self._git("cat-file", "-e", f"{old}^{{commit}}", check=False).returncode != 0:
            return None
        # NUL-separated, so no path is quoted or cut at a space; renames off, so a file moved
        # out of an image's folder is listed under both its paths (the deploys review's
        # finding 3).
        out = self._git("diff", "--name-only", "--no-renames", "-z", old, new).stdout
        return [path for path in out.decode("utf-8", "surrogateescape").split("\0") if path]

    def connector_code(self, full):
        """The code id of the Rust connector at a commit: the first twelve digits of git's hash
        of its folder. None when the commit has no such folder, or is not known."""
        if not _FULL.fullmatch(full or ""):
            return None
        found = self._git("rev-parse", "--verify", "--quiet", f"{full}:{CONNECTOR_FOLDER}",
                          check=False).stdout.decode().strip()
        return found[:12] if _FULL.fullmatch(found) else None

    def connector_commit(self, full):
        """The commit that last changed the Rust connector's folder, following merges only: on
        `main`, the merge GitHub built and never the branch's own commit."""
        return self._git("log", "-1", "--first-parent", "--format=%H", full, "--",
                         CONNECTOR_FOLDER).stdout.decode().strip()

    def export(self, full):
        """The commit's files in a new folder: exactly what the commit holds, nothing of the
        working tree."""
        folder = Path(tempfile.mkdtemp(prefix="penguinslicer-release-"))
        archive = folder / "release.tar"
        with archive.open("wb") as out:
            self._git("archive", "--format=tar", full, stdout=out)
        tree = folder / "tree"
        with tarfile.open(archive) as tar:
            tar.extractall(tree, filter="data")
        archive.unlink()
        return tree

    def discard(self, tree):
        """Remove a folder `export` made, and only such a folder."""
        tree = Path(tree)
        if tree.name == "tree" and tree.parent.name.startswith("penguinslicer-release-"):
            shutil.rmtree(tree.parent, ignore_errors=True)
