"""Join the systems' files into one connector version, standard library only:

    pack.py --from <folder> --to <folder>

`--from` holds `mac`, `windows.exe` and `linux` as scripts/build.sh writes them. `--to` gets them
with `mac.zip`, `names.json` and `version.json`: the shape the deploy command reads
(contracts/connector-relay.md, "A connector version"). It refuses a file built of other code
than the checkout's, and a build without all three systems."""

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import identity

SYSTEMS = ("mac", "windows.exe", "linux")
#: The Mac program's name inside the zip: the one it has when it is downloaded alone.
IN_ZIP = "penguinslicer-connector"
MARK = re.compile(rb"penguinslicer-connector code ([0-9a-f]{12})")
FORMAT = 1
ABILITIES = re.compile(r"pub const OURS: \[&str; \d+\] = \[(.*?)\];", re.S)


class NotPacked(Exception):
    pass


def check_code(name, data, code):
    """Every mark in the file is `code`'s; a Mac program has one for each kind of Mac."""
    found = {mark.decode() for mark in MARK.findall(data)}
    if found != {code}:
        raise NotPacked(f"{name} says it is {', '.join(sorted(found)) or 'no code'}, not {code}")


def zipped(path, data, built):
    """The Mac program in a zip that keeps it executable. The same program and build time give
    the same bytes."""
    at = datetime.strptime(built, "%Y-%m-%dT%H:%M:%SZ")
    entry = zipfile.ZipInfo(IN_ZIP, at.timetuple()[:6])
    entry.create_system = 3  # Unix, whose modes the next line gives
    entry.external_attr = 0o100755 << 16
    entry.compress_type = zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(path, "w") as file:
        file.writestr(entry, data)


def names(source):
    """The function and type names of the Rust source, which PenguinSlicer keeps when a
    connector's error names them, and the kinds its errors are given: names of this public code
    and never a value."""
    functions, classes = set(), set()
    for file in sorted(source.rglob("*.rs")):
        text = file.read_text(encoding="utf-8").split("#[cfg(test)]\nmod tests")[0]
        module = "main" if file.parent.name == "bin" else file.stem
        functions |= {f"{module}:{name}" for name in re.findall(r"\bfn (\w+)", text)}
        classes |= set(re.findall(r'\bkind: "(\w+)"', text))
        classes |= set(re.findall(r'Self::\w+(?:\(_\)| \{ \.\. \})? => "([A-Z]\w+)"', text))
        classes |= set(re.findall(r"^\s*(?:pub(?:\(\w+\))? )?(?:struct|enum) (\w+)", text, re.M))
    return {"functions": sorted(functions), "classes": sorted(classes)}


def abilities(source):
    """What this connector version can do, from its own list (contracts/connector-relay.md, "A
    connector version")."""
    found = ABILITIES.search((source / "abilities.rs").read_text(encoding="utf-8"))
    if not found:
        raise NotPacked("src/abilities.rs has no list of what the connector can do")
    return sorted(re.findall(r'"(\w+)"', found[1]))


def pack(given, to, *, code, built, commit, source):
    programs = {}
    for name in SYSTEMS:
        try:
            programs[name] = (given / name).read_bytes()
        except FileNotFoundError:
            raise NotPacked(f"there is no file for {name}") from None
        check_code(name, programs[name], code)
    to.mkdir(parents=True, exist_ok=True)
    for name, data in programs.items():
        (to / name).write_bytes(data)
    zipped(to / "mac.zip", programs["mac"], built)
    (to / "names.json").write_text(json.dumps(names(source), indent=1) + "\n", encoding="utf-8")
    files = {}
    for name in ("mac", "mac.zip", "windows.exe", "linux", "names.json"):
        data = (to / name).read_bytes()
        files[name] = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    version = {"format": FORMAT, "code": code, "built": built, "commit": commit,
               "abilities": abilities(source), "files": files}
    (to / "version.json").write_text(json.dumps(version, indent=1) + "\n", encoding="utf-8")
    return version


def main(argv):
    reader = argparse.ArgumentParser(prog="pack.py")
    reader.add_argument("--from", dest="given", type=Path, required=True)
    reader.add_argument("--to", type=Path, required=True)
    asked = reader.parse_args(argv)
    try:
        identity.check()
        version = pack(asked.given, asked.to, code=identity.code_id(), built=identity.built(),
                       commit=identity.commit(), source=identity.FOLDER / "src")
    except (NotPacked, identity.NotKnown) as why:
        sys.exit(f"pack: {why}")
    print(f"packed connector version {version['code']}, built {version['built']}")


if __name__ == "__main__":
    main(sys.argv[1:])
