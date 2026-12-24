#!/usr/bin/env python3
"""The standing check that the printer connector's name of before its rename is gone.

The design of Thu 2026-12-03 ("The words a user reads") renamed the program that runs beside
the printer to the printer connector. Its old name is the one word OLD_NAME below. This
script lists the tracked files (`git ls-files`) and fails, naming the file and the line,
when that word, in any letter case and inside any longer word, is in a file's text or in a
file's path.

Passed over:

- the dated records, PASSED_OVER_FOLDERS: specs, plans, build records, handoffs, research,
  and the mockup, which is never edited;
- PASSED_OVER_FILES: this script, the words tests that spell the old name in their own
  patterns and planted sentences, and the records written before the rename, kept on
  purpose by the test of old records;
- Python's own thread flag, in a `.py` file only and found in the parsed code: the keyword
  argument `daemon=True` (or `False`) of a call to `Thread` or `Timer`, and the attribute
  `.daemon` of a receiver named `thread`, `self` or `deadline`. A parameter, a field, a
  string, a comment or any other receiver's attribute of that name is a fault.

A file holding a NUL byte in its first 8,000 bytes is binary, as git counts it: its path is
checked and its bytes are not.

    python3 contracts/scripts/check_no_old_name.py            # this checkout
    python3 contracts/scripts/check_no_old_name.py <root>     # another git checkout
    python3 contracts/scripts/check_no_old_name.py --self-test

It prints each fault and exits 1 when there is any, 0 and "ok" otherwise.
"""
import ast
import bisect
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

OLD_NAME = "daemon"
OLD_NAME_RE = re.compile(OLD_NAME, re.IGNORECASE)
#: The calls whose keyword `daemon=True` (or `False`) is Python's thread flag.
THREAD_CALLS = ("Thread", "Timer")
#: The receivers whose `.daemon` is a thread's flag, or a fake thread's in a test.
THREAD_RECEIVERS = ("thread", "self", "deadline")


def _called(func):
    """The name a call calls: `Thread` for `Thread(...)` and `threading.Thread(...)`."""
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _over(node, lines):
    """The node and each node below it that is written over one of the lines (sorted), the
    rest passed over with all they hold: a file names the flag on a line or two, and visiting
    every node of every such file was most of the check's time."""
    yield node
    for child in ast.iter_child_nodes(node):
        first = getattr(child, "lineno", None)
        if first is not None:
            # A decorator is written above the line its function begins at.
            first = min([first] + [d.lineno for d in getattr(child, "decorator_list", ())])
            at = bisect.bisect_left(lines, first)
            if at == len(lines) or lines[at] > child.end_lineno:
                continue
        yield from _over(child, lines)


def pythons_own(text):
    """Where Python's thread flag is in a Python file's text: {line number: [columns]}.

    Two forms only, found in the parsed code so that neither a string, a comment, a
    function's parameter nor a record's field is taken for the flag: the keyword argument
    `daemon=True` (or `False`) of a call to `Thread` or `Timer`, and the attribute `.daemon`
    of a receiver named in THREAD_RECEIVERS. A file that does not parse has none."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return {}
    found = {}
    # The parser's lines: a line of the text for it ends at a newline alone.
    named = [number for number, line in enumerate(text.split("\n"), 1) if OLD_NAME in line]
    for node in _over(tree, named):
        if isinstance(node, ast.Call) and _called(node.func) in THREAD_CALLS:
            for keyword in node.keywords:
                if (keyword.arg == OLD_NAME and isinstance(keyword.value, ast.Constant)
                        and isinstance(keyword.value.value, bool)):
                    found.setdefault(keyword.lineno, []).append(keyword.col_offset)
        elif (isinstance(node, ast.Attribute) and node.attr == OLD_NAME
              and isinstance(node.value, ast.Name) and node.value.id in THREAD_RECEIVERS):
            found.setdefault(node.end_lineno, []).append(node.end_col_offset - len(OLD_NAME))
    return found


def without_pythons_own(line, columns):
    """The line with the old name blanked at each of the flag's columns.

    The columns are the parser's, counted in UTF-8 bytes."""
    data = line.encode("utf-8")
    for column in columns:
        if data[column:column + len(OLD_NAME)] == OLD_NAME.encode():
            data = data[:column] + b" " * len(OLD_NAME) + data[column + len(OLD_NAME):]
    return data.decode("utf-8", errors="replace")

PASSED_OVER_FOLDERS = (
    "docs/orchestration/", "docs/specs/", "docs/plans/", "docs/handoffs/", "docs/research/",
    "docs/mockups/print-wizard/",
)
PASSED_OVER_FILES = (
    "contracts/scripts/check_no_old_name.py",
    "contracts/scripts/check_user_words.py",
    "contracts/scripts/check_to_be_built.py",
    "delivery/tests/test_words.py",
    "delivery/relay/tests/records_before_the_rename.py",
    "front/tests/test_words.py",
    "wizard/tests/user-words.test.js",
)

BINARY_PROBE = 8000


def passed_over(path):
    return path in PASSED_OVER_FILES or path.startswith(PASSED_OVER_FOLDERS)


def tracked(root):
    """The tracked files of the checkout at root, as paths relative to it."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True,
                            check=True).stdout
    return [p for p in listed.decode("utf-8").split("\0") if p]


def faults_in(path, data):
    """The faults of one file, given its path relative to the root and its bytes."""
    faults = []
    if OLD_NAME_RE.search(path):
        faults.append(f"{path}: the old name is in the file's name")
    if b"\0" in data[:BINARY_PROBE]:
        return faults
    # A file whose text never holds the old name has no fault in its lines: it is neither
    # parsed nor read line by line, which is nearly all the check's time on the tree.
    if OLD_NAME.encode() not in data.lower():
        return faults
    text = data.decode("utf-8", errors="replace")
    flags = pythons_own(text) if path.endswith(".py") else {}
    for number, line in enumerate(text.splitlines(), 1):
        if OLD_NAME_RE.search(without_pythons_own(line, flags.get(number, ()))):
            faults.append(f"{path}:{number}: the old name: {line.strip()[:120]}")
    return faults


def check(root, paths=None):
    """Every fault under root; paths defaults to the tracked files."""
    root = Path(root)
    faults = []
    for path in sorted(tracked(root) if paths is None else paths):
        if passed_over(path):
            continue
        full = root / path
        if not full.is_file():  # tracked but deleted in the working tree, or a link to a folder
            continue
        faults.extend(faults_in(path, full.read_bytes()))
    return faults


# Each (what it plants, path, text, whether a fault is wanted).
_CASES = [
    ("a field named with the old name", "delivery/relay/x.py",
     "record = {'daemon_id': 'c1'}\n", True),
    ("a test named with the old name", "delivery/tests/test_x.py",
     "def test_the_daemon_syncs():\n    pass\n", True),
    ("a file named with the old name", "delivery/connector/daemon.py", "x = 1\n", True),
    ("the old name capitalised in a document", "README.md", "The Daemon runs.\n", True),
    ("the old name beside Python's flag on one line", "delivery/y.py",
     "threading.Thread(daemon=True)  # the daemon's thread\n", True),
    ("Python's thread flag as an argument", "delivery/z.py",
     "threading.Thread(target=run, daemon=True).start()\n", False),
    ("Python's thread flag as an attribute", "slice/w.py",
     "thread.daemon = True\nassert not thread.daemon\nself.daemon = False\n", False),
    ("Python's thread flag on a call's continuation line", "slice/t.py",
     "t = threading.Thread(target=run,\n                     daemon=True)\n", False),
    ("an attribute named with the old name on another receiver in Python",
     "delivery/relay/a.py", "if job.daemon:\n    pass\n", True),
    ("a record's field named with the old name in Python", "delivery/relay/a.py",
     "shown = record.daemon\n", True),
    ("a parameter named with the old name", "delivery/relay/a.py",
     "def run(daemon=False):\n    pass\n", True),
    ("the old name as a keyword argument of another call", "delivery/relay/a.py",
     "send(daemon=True)\n", True),
    ("the old name in a Python string", "delivery/relay/a.py",
     "x = 'see status.daemon'\n", True),
    ("the old name in a Python string beside the flag", "delivery/relay/a.py",
     "threading.Thread(target=run, daemon=True, name='daemon')\n", True),
    ("an attribute named with the old name outside Python", "wizard/src/a.js",
     "shown = status.daemon\n", True),
    ("Python's flag outside Python", "wizard/src/b.js", "ok(daemon=True)\n", True),
    ("a module named with the old name in an import", "delivery/v.py",
     "import penguin_delivery.daemon\n", True),
    ("a module path through the old name", "delivery/u.py",
     "penguin_delivery.daemon.run()\n", True),
    ("the old name after a dot in a hyphenated word", "README.md", "see x.daemon-setup\n",
     True),
    ("a dated record", "docs/plans/2026-01-01-plan.md", "The daemon was renamed.\n", False),
    ("the records written before the rename",
     "delivery/relay/tests/records_before_the_rename.py", "OLD = 'daemon'\n", False),
]


def self_test():
    """Plant each case alone in a temporary folder; return what went wrong."""
    wrong = []
    for name, path, text, wanted in _CASES:
        with tempfile.TemporaryDirectory() as folder:
            full = Path(folder) / path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text(text, encoding="utf-8")
            faults = check(folder, paths=[path])
        if wanted and not any(f.startswith(path) for f in faults):
            wrong.append(f"{name} ({path}) was not refused")
        if not wanted and faults:
            wrong.append(f"{name} ({path}) was refused: {faults}")
    return wrong


def main(args):
    if args == ["--self-test"]:
        faults = self_test()
    else:
        faults = check(Path(args[0]) if args else HERE.parent.parent)
    for fault in faults:
        print(fault)
    if faults:
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
