"""The repository's history, read with git: which commit, whether it is on `main`, which
files changed between two commits, and a commit's files written to a folder for the upload."""

import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from . import config

#: The Rust connector's folder: a connector version's code id is git's own hash of it.
CONNECTOR_FOLDER = "delivery/connector-rust"
#: What of that folder is not the connector's code: files no program is made of. Everything else
#: is code, so a file nobody thought of counts as a change. A release waits for new programs only
#: when code changed; the code id is still of the whole folder.
NOT_CODE = re.compile(r".*\.md|tests/.*|Makefile|\.gitignore|rustfmt\.toml")
#: How GitHub words a merge's commit (SEEN), and a squashed one's (BELIEVED).
_MERGE = re.compile(r"Merge pull request #(\d+) from ")
_SQUASHED = re.compile(r"\(#(\d+)\)$")
_FULL = re.compile(r"[0-9a-f]{40}")
_NAMES = ("import json, pathlib, sys; sys.path.insert(0, sys.argv[1]); import pack; "
          "print(json.dumps(pack.names(pathlib.Path(sys.argv[2])), indent=1))")
#: null of a commit from before pack.py told them.
_ABILITIES = ("import json, pathlib, sys; sys.path.insert(0, sys.argv[1]); import pack; "
              "print(json.dumps(pack.abilities(pathlib.Path(sys.argv[2])) "
              "if hasattr(pack, 'abilities') else None))")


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
        return self.changed_between(old, new)

    def changed_between(self, old, new):
        # NUL-separated, so no path is quoted or cut at a space; renames off, so a file moved
        # out of an image's folder is listed under both its paths (the deploys review's
        # finding 3).
        out = self._git("diff", "--name-only", "--no-renames", "-z", old, new).stdout
        return [path for path in out.decode("utf-8", "surrogateescape").split("\0") if path]

    def file(self, full, path):
        """A file's text at a commit, or None."""
        done = self._git("show", f"{full}:{path}", check=False)
        return done.stdout.decode() if done.returncode == 0 else None

    def connector_code(self, full):
        """The code id of the Rust connector at a commit: the first twelve digits of git's hash
        of its folder. None when the commit has no such folder, or is not known."""
        if not _FULL.fullmatch(full or ""):
            return None
        found = self._git("rev-parse", "--verify", "--quiet", f"{full}:{CONNECTOR_FOLDER}",
                          check=False).stdout.decode().strip()
        return found[:12] if _FULL.fullmatch(found) else None

    def connector_code_changes(self, code, full):
        """The files of the connector's code that differ between the connector version `code` and
        the commit's. A code id is the start of git's name of the folder, which git still knows.
        None when it does not."""
        old = self._git("rev-parse", "--verify", "--quiet", f"{code}^{{tree}}", check=False)
        if old.returncode != 0:
            return None
        paths = self.changed_between(old.stdout.decode().strip(), f"{full}:{CONNECTOR_FOLDER}")
        return [path for path in paths if not NOT_CODE.fullmatch(path)]

    def connector_commit(self, full):
        """The commit that last changed the Rust connector's folder, following merges only: on
        `main`, the merge GitHub built and never the branch's own commit."""
        return self._git("log", "-1", "--first-parent", "--format=%H", full, "--",
                         CONNECTOR_FOLDER).stdout.decode().strip()

    def connector_names(self, full):
        """`names.json` of the Rust connector at a commit, made by that commit's own pack.py."""
        return self._of_pack(full, _NAMES, "names")

    def connector_abilities(self, full):
        """What the Rust connector of a commit can do, by that commit's own pack.py; None when
        it does not tell."""
        return json.loads(self._of_pack(full, _ABILITIES, "abilities"))

    def _of_pack(self, full, script, what):
        tree = self.export(full)
        try:
            folder = Path(tree) / CONNECTOR_FOLDER
            done = self._run([sys.executable, "-c", script, str(folder / "scripts"),
                              str(folder / "src")], capture_output=True)
            if done.returncode != 0:
                raise config.Refused(f"the {what} of the connector's source could not be read")
            return done.stdout
        finally:
            self.discard(tree)

    # The checkout the commands run from (release.py).

    def main_tip(self):
        """origin's `main`, fetched first."""
        self._git("fetch", "--quiet", "origin", "main")
        return self.resolve("origin/main")

    def merged_since(self, old, new):
        """`(commit, number, title)` of each change that reached `main` after `old`, up to `new`,
        oldest first; the number of its pull request, None for a commit that names none. None when
        `old` is not known."""
        if self.changed(old, new) is None:
            return None
        out = self._git("log", "--first-parent", "--reverse", "--format=%H%x00%s%x00%b%x1e",
                        f"{old}..{new}").stdout.decode("utf-8", "replace")
        found = []
        for entry in filter(None, (each.strip("\n") for each in out.split("\x1e"))):
            commit, subject, body = entry.split("\0")
            merge = _MERGE.match(subject)
            named = merge or _SQUASHED.search(subject)
            title = next(iter(body.splitlines()), "") if merge else ""
            found.append((commit, int(named[1]) if named else None, title or subject))
        return found

    def checkout_problem(self, main):
        """Why this checkout cannot be brought to `main` by moving it forward, or None."""
        branch = self._git("rev-parse", "--abbrev-ref", "HEAD").stdout.decode().strip()
        if branch != "main":
            return f"the checkout is on {branch}, not on main"
        if self._git("status", "--porcelain").stdout:
            return "the checkout holds changes that are not committed (git status)"
        if self._git("merge-base", "--is-ancestor", "HEAD", main, check=False).returncode != 0:
            return "the checkout's main holds commits that GitHub's main does not"
        return None

    def forward(self, main):
        """Bring the checkout to `main`, only ever forward."""
        self._git("merge", "--ff-only", "--quiet", main)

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
