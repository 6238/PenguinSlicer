"""The port report (`scripts/port_report.py`) names what there is to follow, and the port list's
entries are whole. Nothing here fails because the Python connector has changed."""

import sys
import tempfile
import unittest
from pathlib import Path

RUST = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUST / "scripts"))

import port_report  # noqa: E402

#: Git's own: `printf 'a = 1\n' | git hash-object --stdin`.
HASH = "1337a530cbc1bd7d20aee2d80f1f174a9182417d"


def faults(listed, rust):
    """What is wrong with the list's entries. `rust` says whether a Rust file is there."""
    found = [f"{name} needs its Rust files, or the reason it is not ported"
             for name, entry in listed.items() if bool(entry.get("rust")) == bool(entry.get("not_ported"))]
    return found + [f"{name} names {file}, which delivery/connector-rust does not hold"
                    for name, entry in listed.items() for file in entry.get("rust", ()) if not rust(file)]


class PortReport(unittest.TestCase):
    def test_each_entry_names_rust_files_that_are_there_or_why_none_does(self):
        self.assertEqual(faults(port_report.port_list(), lambda file: (RUST / file).is_file()), [])

        def is_a(file):
            return file == "src/a.rs"
        self.assertEqual(faults({"a.py": {"rust": ["src/a.rs"]}}, is_a), [])
        for entry in ({}, {"rust": ["src/a.rs"], "not_ported": "why"}, {"rust": ["src/a.rs", "src/b.rs"]}):
            self.assertEqual(len(faults({"a.py": entry}, is_a)), 1, entry)

    def test_a_changed_a_new_and_a_gone_file_are_named(self):
        listed = {"a.py": {"hash": HASH, "rust": ["src/a.rs"]}}
        self.assertEqual(port_report.to_follow(listed, {"a.py": HASH}), [])
        self.assertEqual(port_report.to_follow(listed, {"a.py": "f" * 40, "b.py": "e" * 40}), [
            f"changed  a.py  git diff {HASH[:12]} delivery/connector/a.py", f"new      b.py  {'e' * 40}"])
        self.assertEqual(port_report.to_follow(listed, {}), ["gone     a.py"])
        (line,) = port_report.to_follow({"a.py": {"hash": HASH, "not_ported": "why"}}, {"a.py": "f"}, "main")
        self.assertEqual(line, f"changed  a.py  (not ported)  git diff {HASH[:12]} main:delivery/connector/a.py")

    def test_the_files_and_their_hashes_are_gits(self):
        with tempfile.TemporaryDirectory() as made:
            folder = Path(made)
            for name in ("a.py", "tests/b.py", ".venv/c.py", "d.txt"):
                (folder / name).parent.mkdir(exist_ok=True)
                (folder / name).write_bytes(b"a = 1\n")
            self.assertEqual(port_report.in_checkout(folder), {"a.py": HASH, "tests/b.py": HASH})
        committed = port_report.at_commit("HEAD")
        self.assertRegex(committed["connector.py"], "^[0-9a-f]{40}$")
        self.assertTrue(all(name.endswith(".py") for name in committed))


if __name__ == "__main__":
    unittest.main()
