"""What the Rust connector has still to follow of the one in Python: `port_report.py [--at <commit>]`.

`delivery/tests/ported_from_python.toml`, the port list, holds for each file of the Python connector
and each of its test files the state that was ported. The port report names each file that is in
another state now, in the checkout or at a commit. It is a report and no check: it ends well however
much there is to follow, so that no change to the Python connector waits for the Rust one.

Whoever follows a change carries it to the Rust connector with its test, or finds that it needs
none, and then writes the new hash. The commit says which."""

import argparse
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIST = ROOT / "delivery" / "tests" / "ported_from_python.toml"
PYTHON = "delivery/connector"


def git(*words, given=None):
    return subprocess.run(["git", "-C", str(ROOT), *words], input=given, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def port_list():
    return tomllib.loads(LIST.read_text(encoding="utf-8"))


def in_checkout(folder=ROOT / PYTHON):
    """Git's hash of each Python file in the folder, committed or not, by its path there."""
    names = sorted(name for name in (path.relative_to(folder) for path in folder.rglob("*.py"))
                   if not any(part.startswith(".") for part in name.parts))
    # Git's own hash, so that a checkout with Windows' line ends gives the same one.
    said = git("hash-object", "--stdin-paths", given="".join(f"{folder / name}\n" for name in names))
    return dict(zip((name.as_posix() for name in names), said.split(), strict=True))


def at_commit(commit):
    """The same at a commit."""
    found = {}
    for line in git("ls-tree", "-r", f"{commit}:{PYTHON}").splitlines():
        about, name = line.split("\t")
        if name.endswith(".py"):
            found[name] = about.split()[2]
    return found


def to_follow(listed, now, at=None):
    """What the Rust connector has still to follow, a line each."""
    place = f"{at}:{PYTHON}" if at else PYTHON
    lines = []
    for name in sorted({*listed, *now}):
        if name not in listed:
            lines.append(f"new      {name}  {now[name]}")
        elif name not in now:
            lines.append(f"gone     {name}")
        elif listed[name]["hash"] != now[name]:
            why = "  (not ported)" if listed[name].get("not_ported") else ""
            lines.append(f"changed  {name}{why}  git diff {listed[name]['hash'][:12]} {place}/{name}")
    return lines


def main():
    parser = argparse.ArgumentParser(description="What the Rust connector has still to follow.")
    parser.add_argument("--at", metavar="COMMIT", help="the Python connector at this commit")
    at = parser.parse_args().at
    lines = to_follow(port_list(), at_commit(at) if at else in_checkout(), at)
    print(f"port report: {len(lines)} files of the Python connector to follow" if lines
          else "port report: the Rust connector follows every file of the Python one")
    for line in lines:
        print(f"  {line}")


if __name__ == "__main__":
    main()
