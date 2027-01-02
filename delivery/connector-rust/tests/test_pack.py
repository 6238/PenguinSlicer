"""The code id and build time a build is given, and the joining of the systems' files."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import identity  # noqa: E402
import pack  # noqa: E402

EXAMPLES = ROOT.parents[1] / "contracts" / "examples"


def example(name):
    """An example of the contract."""
    return json.loads((EXAMPLES / "connector-relay" / name).read_text(encoding="utf-8"))


CODE, BUILT, COMMIT = "0123456789ab", "2026-12-23T16:00:00Z", "c" * 40


class Scratch(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.at = Path(scratch.name)


class Identity(Scratch):
    def git(self, *words, at="2026-12-01T10:00:00+0000"):
        said = subprocess.run(
            ["git", "-C", str(self.at), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *words],
            check=True, capture_output=True, text=True,
            env={**os.environ, "GIT_COMMITTER_DATE": at, "GIT_AUTHOR_DATE": at})
        return said.stdout.strip()

    def commit(self, name, text, at):
        (self.at / name).write_text(text)
        self.git("add", ".")
        self.git("commit", "-qm", "a change", at=at)

    def test_the_code_id_is_the_folders_own_whatever_else_a_commit_changes(self):
        self.git("init", "-q", "-b", "main")
        folder = self.at / "connector"
        folder.mkdir()
        self.commit("connector/a.rs", "one", "2026-12-01T10:00:00+0000")
        first = identity.code_id(folder)
        self.assertEqual(first, self.git("rev-parse", "HEAD:connector")[:12])
        self.commit("other", "x", "2026-12-02T10:00:00+0000")
        self.assertEqual(identity.code_id(folder), first)
        self.assertEqual(identity.built(folder), "2026-12-01T10:00:00Z")
        identity.check(folder)
        # A branch's own commits are not the build time; the merge that brought them is.
        self.git("checkout", "-qb", "work")
        self.commit("connector/a.rs", "two", "2026-12-03T10:00:00+0000")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "work", at="2026-12-04T10:00:00+0000")
        self.assertNotEqual(identity.code_id(folder), first)
        self.assertEqual(identity.built(folder), "2026-12-04T10:00:00Z")

    def test_a_release_is_refused_where_the_checkout_cannot_say(self):
        self.git("init", "-q", "-b", "main")
        self.commit("a.rs", "one", "2026-12-01T10:00:00+0000")
        self.commit("a.rs", "two", "2026-12-02T10:00:00+0000")
        (self.at / "new.rs").write_text("no commit has it")
        with self.assertRaisesRegex(identity.NotKnown, "no commit"):
            identity.check(self.at)
        shallow = self.at / "shallow"
        self.git("clone", "-q", "--depth", "1", self.at.as_uri(), str(shallow))
        with self.assertRaisesRegex(identity.NotKnown, "cut short"):
            identity.check(shallow)


class Pack(Scratch):
    def files(self, **changed):
        given = self.at / "given"
        given.mkdir(exist_ok=True)
        mark = b"\0penguinslicer-connector code "
        for name in pack.SYSTEMS:
            code = changed.get(name.split(".")[0], CODE)
            halves = [code, CODE] if name == "mac" else [code]
            (given / name).write_bytes(b"".join(mark + c.encode() + b" built" for c in halves))
        return given

    def pack(self, given):
        return pack.pack(given, self.at / "to", code=CODE, built=BUILT, commit=COMMIT,
                         source=ROOT / "src")

    def test_a_connector_version_is_whole_and_says_what_it_holds(self):
        given = self.files()
        version = self.pack(given)
        to = self.at / "to"
        self.assertEqual(json.loads((to / "version.json").read_text()), version)
        self.assertEqual({k: v for k, v in version.items() if k != "files"},
                         {"format": 1, "code": CODE, "built": BUILT, "commit": COMMIT,
                          "abilities": example("connector-version.json")["abilities"]})
        self.assertEqual({f.name for f in to.iterdir()}, {*version["files"], "version.json"})
        # One name for each file: the contract's, which the front server and the deploy command are held to.
        self.assertEqual(set(version["files"]), set(example("connector-version.json")["files"]))
        for name, file in version["files"].items():
            self.assertEqual(file["size"], (to / name).stat().st_size)
        with zipfile.ZipFile(to / "mac.zip") as file:
            (entry,) = file.infolist()
            self.assertEqual(entry.filename, "penguinslicer-connector")
            self.assertEqual(entry.external_attr >> 16, 0o100755)
            self.assertEqual(file.read(entry), (given / "mac").read_bytes())
        self.assertEqual(self.pack(given), version)

    def test_the_names_are_the_sources_own(self):
        found = pack.names(ROOT / "src")
        self.assertIn("update:fetch_new", found["functions"])
        self.assertLessEqual({"RunLock", "Panic", "RateLimited", "BadJob"}, set(found["classes"]))
        self.assertNotIn("settings:shown", found["functions"])  # a test's own

    def test_a_file_of_other_code_or_none_or_missing_is_refused(self):
        for changed in ({"windows": "ba9876543210"}, {"mac": "ba9876543210"},
                        {"linux": "-" * 12}):
            with self.subTest(changed), self.assertRaisesRegex(pack.NotPacked, f"not {CODE}"):
                self.pack(self.files(**changed))
        given = self.files()
        (given / "linux").unlink()
        with self.assertRaisesRegex(pack.NotPacked, "no file for linux"):
            self.pack(given)
        self.assertFalse((self.at / "to" / "version.json").exists())


if __name__ == "__main__":
    unittest.main()
