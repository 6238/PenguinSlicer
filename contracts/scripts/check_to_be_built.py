#!/usr/bin/env python3
"""Hold the examples of shapes not yet built (contracts/examples/to-be-built/) to their rules.

contracts/README.md, "Shapes not yet built": a shape fixed by a contract and not yet built
is written under a heading "To be built" in its contract, and its example goes under
contracts/examples/to-be-built/, where no component's test reads it as built. This script
checks, with nothing but the standard library, and prints each fault naming the file:

1. every file under to-be-built/ is named in that folder's README.md, and every file the
   README names is there (with --allow-missing, a row whose file does not exist yet passes);
2. every .json file parses, and every .txt stream example parses line by line as a stream
   of server-sent events (`event:`, `data:`, `id:` or `retry:` lines, blank lines between
   events, each `data:` a JSON value);
3. every error report among them (an object whose `code` is a component's code, such as
   `delivery.nozzle_mismatch`, and which holds a `message` or a `remedy`) has every field
   that contracts/error-report.md's table "Fields" marks required, and its `message` and
   `remedy` hold none of the words of check_user_words.py's list nor the words of before
   the rename (check_user_words.py's NOT_THE_CONNECTORS_WORDS);
4. every code in a table under a contract's "To be built" heading, whose row names an
   example file, has that file among the examples;
5. no file under to-be-built/ has the same bytes as the as-built example of the same path
   under contracts/examples/ (a moved example was not deleted);
6. every example a table headed `| Example | Keys |` under a contract's "To be built" heading
   names has exactly the keys that row lists, no more and no fewer: at its top, and at each
   key path whose keys the row lists (`printer.model`; `printer_messages[].seq` for the keys
   of a list's items taken together); and every .json under to-be-built/connector-relay/ has
   such a row.

    python3 contracts/scripts/check_to_be_built.py [--allow-missing] [<root>]
    python3 contracts/scripts/check_to_be_built.py --self-test

It exits 1 when there is any fault, 0 and "ok" otherwise. --self-test plants one bad file of
each kind in a temporary folder and exits 1 unless the check fails on each.
"""
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _user_words():
    spec = importlib.util.spec_from_file_location("check_user_words", HERE / "check_user_words.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The words a user read before the rename and never reads again, check_user_words.py's list
# (the design of Thu 2026-12-03, "The words a user reads"), so that the list lives once.
NOT_THE_CONNECTORS_WORDS_RE = _user_words().NOT_THE_CONNECTORS_WORDS_RE


COMPONENT_CODE_RE = re.compile(r"^(?:slice|front|delivery|wizard)\.[a-z_]+$")
CODE_IN_TEXT_RE = re.compile(r"`((?:slice|front|delivery|wizard)\.[a-z_]+)`")
EXAMPLE_IN_TEXT_RE = re.compile(r"`([\w./-]+\.(?:json|txt))`")
STREAM_LINE_RE = re.compile(r"^(event|data|id|retry): ?(.*)$")
TO_BE_BUILT_HEADING_RE = re.compile(r"^(#+)\s+To be built\b")
# The folder of to-be-built/ whose every example must have a row in a table of keys.
KEYED_FOLDER = "connector-relay/"


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _required_fields(error_report_md):
    """The fields contracts/error-report.md's table "Fields" marks required."""
    required, inside = [], False
    for line in error_report_md.splitlines():
        if line.startswith("#"):
            inside = line.strip() == "## Fields"
            continue
        if inside and line.startswith("|"):
            cells = _cells(line)
            if len(cells) >= 3 and cells[2] == "yes" and cells[0].startswith("`"):
                required.append(cells[0].strip("`"))
    return required


def _readme_rows(readme_text):
    """The files the to-be-built README's table names, as paths relative to its folder."""
    rows = []
    for line in readme_text.splitlines():
        if line.startswith("|"):
            match = re.fullmatch(r"`([^`]+)`", _cells(line)[0])
            if match:
                rows.append(match.group(1))
    return rows


def _error_reports(value):
    if isinstance(value, dict):
        if (isinstance(value.get("code"), str) and COMPONENT_CODE_RE.match(value["code"])
                and ("message" in value or "remedy" in value)):
            yield value
        for item in value.values():
            yield from _error_reports(item)
    elif isinstance(value, list):
        for item in value:
            yield from _error_reports(item)


def _stream_data(text):
    """The JSON values of a stream example's `data:` lines, or raise ValueError naming the line."""
    values = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line or line.startswith(":"):
            continue
        match = STREAM_LINE_RE.match(line)
        if not match:
            raise ValueError(f"line {number} is no field of a stream: {line!r}")
        if match.group(1) == "data":
            try:
                values.append(json.loads(match.group(2)))
            except ValueError as error:
                raise ValueError(f"line {number}'s data does not parse: {error}") from None
    return values


def _to_be_built_sections(text):
    """The text under each heading that begins "To be built", up to the next heading of its
    level or above."""
    lines = text.splitlines()
    for start, line in enumerate(lines):
        heading = TO_BE_BUILT_HEADING_RE.match(line)
        if not heading:
            continue
        level = len(heading.group(1))
        body = []
        for later in lines[start + 1:]:
            other = re.match(r"^(#+)\s", later)
            if other and len(other.group(1)) <= level:
                break
            body.append(later)
        yield body


def _example_exists(examples, name):
    """Whether the example a row names is there. A path under to-be-built/ is looked for
    there alone; any other path, under to-be-built/ or as built; a bare name, at any depth."""
    for prefix in ("contracts/", "examples/"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    if name.startswith("to-be-built/"):
        return (examples / name).is_file()
    if "/" in name:
        return (examples / "to-be-built" / name).is_file() or (examples / name).is_file()
    return any(path.is_file() for path in examples.rglob(name))


def _tables_of_keys(text):
    """(example, [key path, ...]) for each row of a table headed `| Example | Keys |` under a
    "To be built" heading; the example is a path under to-be-built/."""
    for body in _to_be_built_sections(text):
        inside = False
        for line in body:
            if not line.startswith("|"):
                inside = False
                continue
            cells = _cells(line)
            if cells[:2] == ["Example", "Keys"]:
                inside = True
                continue
            if inside and len(cells) >= 2:
                match = re.fullmatch(r"`([^`]+)`", cells[0])
                if match:
                    yield match.group(1), re.findall(r"`([^`]+)`", cells[1])


def _objects_at(value, parent):
    """The objects found at a key path such as `printer_messages[]` or `printer` ("" is the
    top); `[]` steps into each item of a list, and a null is passed over."""
    values = [value]
    for part in parent.split(".") if parent else ():
        name, into_list = (part[:-2], True) if part.endswith("[]") else (part, False)
        values = [v[name] for v in values if isinstance(v, dict) and name in v]
        if into_list:
            values = [item for v in values if isinstance(v, list) for item in v]
    return [v for v in values if isinstance(v, dict)]


def _key_set_faults(where, value, paths):
    """The example's keys against its table's, at the top and at every path whose keys the
    table lists: an object's keys, or the keys of a list's items taken together, are those
    listed, no more and no fewer."""
    listed = {}
    for path in paths:
        parent, _, name = path.rpartition(".")
        listed.setdefault(parent, set()).add(name[:-2] if name.endswith("[]") else name)
    faults = []
    for parent, names in sorted(listed.items()):
        at = f"at {parent}" if parent else "at its top"
        objects = _objects_at(value, parent)
        if not objects:
            faults.append(f"{where}: holds no object {at}, where its table of keys lists "
                          f"{', '.join(sorted(names))}")
            continue
        keys = set().union(*(set(o) for o in objects))
        for name in sorted(names - keys):
            faults.append(f"{where}: {at}, lacks {name!r}, which its table of keys lists")
        for name in sorted(keys - names):
            faults.append(f"{where}: {at}, has {name!r}, which its table of keys does not list")
    return faults


def check(root, allow_missing=False):
    """The faults of the tree at `root`, each a line naming its file; empty when none."""
    faults = []
    contracts = root / "contracts"
    examples = contracts / "examples"
    folder = examples / "to-be-built"
    user_words = _user_words()

    required = _required_fields((contracts / "error-report.md").read_text(encoding="utf-8"))
    if not required:
        faults.append("contracts/error-report.md: its table \"Fields\" marks no field required")

    # 1. The README and the folder name the same files.
    readme = folder / "README.md"
    if not readme.is_file():
        return faults + [f"{readme.relative_to(root)}: missing"]
    named = _readme_rows(readme.read_text(encoding="utf-8"))
    present = sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*")
                     if path.is_file() and path != readme)
    for name in present:
        if name not in named:
            faults.append(f"contracts/examples/to-be-built/{name}: not named in the folder's README.md")
    for name in named:
        if name not in present and not allow_missing:
            faults.append(f"contracts/examples/to-be-built/README.md: names {name}, which is not there")

    keys_of = {}
    for contract in sorted(contracts.glob("*.md")):
        for example, paths in _tables_of_keys(contract.read_text(encoding="utf-8")):
            keys_of[example] = paths
            if example not in present and not allow_missing:
                faults.append(f"contracts/{contract.name}: its table of keys names {example}, "
                              f"which is not under contracts/examples/to-be-built/")

    for name in present:
        path = folder / name
        where = f"contracts/examples/to-be-built/{name}"
        # 5. A moved example was deleted.
        as_built = examples / name
        if as_built.is_file() and as_built.read_bytes() == path.read_bytes():
            faults.append(f"{where}: has the same bytes as the as-built "
                          f"contracts/examples/{name}; delete it once moved")
        # 2. Each parses.
        values = []
        if path.suffix == ".json":
            try:
                values = [json.loads(path.read_text(encoding="utf-8"))]
            except ValueError as error:
                faults.append(f"{where}: does not parse as JSON: {error}")
        elif path.suffix == ".txt":
            try:
                values = _stream_data(path.read_text(encoding="utf-8"))
            except ValueError as error:
                faults.append(f"{where}: {error}")
        # 6. An example between the connector and the relay has its table's keys.
        if name in keys_of:
            for value in values if path.suffix == ".json" else ():
                faults.extend(_key_set_faults(where, value, keys_of[name]))
        elif name.startswith(KEYED_FOLDER) and path.suffix == ".json":
            faults.append(f"{where}: is in no table of keys under a contract's "
                          f"\"To be built\" heading")
        # 3. Every error report is whole, in words a user may read.
        for value in values:
            for report in _error_reports(value):
                code = report["code"]
                for field in required:
                    if field not in report:
                        faults.append(f"{where} ({code}): the error report lacks {field}")
                for field in ("message", "remedy"):
                    text = report.get(field)
                    if not isinstance(text, str):
                        continue
                    hit = user_words.NEVER_READ_RE.search(text)
                    if hit:
                        faults.append(f"{where} ({code}): {field} holds {hit.group(0)!r}: {text!r}")
                    hit = NOT_THE_CONNECTORS_WORDS_RE.search(text)
                    if hit:
                        faults.append(f"{where} ({code}): {field} holds the old words "
                                      f"{hit.group(0)!r}: {text!r}")

    # 4. Every code of a "To be built" table that names an example has it.
    for contract in sorted(contracts.glob("*.md")):
        for body in _to_be_built_sections(contract.read_text(encoding="utf-8")):
            for line in body:
                if not line.startswith("|"):
                    continue
                codes = CODE_IN_TEXT_RE.findall(line)
                for name in EXAMPLE_IN_TEXT_RE.findall(line) if codes else ():
                    if not _example_exists(examples, name):
                        faults.append(f"contracts/{contract.name}: the row of {', '.join(codes)} "
                                      f"names the example {name}, which is not there")
    return faults


# --- the self-test ------------------------------------------------------------------------

_ERROR_REPORT_MD = """# Error report

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `code` | string | yes | The code. |
| `message` | string | yes | What happened. |
| `where` | object | no | Where. |
| `remedy` | string | yes | What to do. |
| `retryable` | boolean | yes | Whether. |
| `detail` | string | yes | For the log. |

## Two kinds of failure
"""

_README = """# To be built

| File | What it is | Built in |
|---|---|---|
| `wizard-front/good.json` | A good answer | PR-0 |
| `wizard-front/good-events.txt` | A good stream | PR-0 |
| `connector-relay/good-sync.json` | A good sync | PR-0 |
"""

_CONTRACT = """# A contract

## To be built: something

| Code | Example |
|---|---|
| `delivery.good_thing` | `good.json` |

### The examples' keys

| Example | Keys |
|---|---|
| `connector-relay/good-sync.json` | `state`, `printer`, `printer.model`, `printer.serial`, `printer_messages`, `printer_messages[].seq`, `printer_messages[].message`, `printer_messages[].raw_base64` |

## Built

Rows outside a "To be built" section are not checked, so these name examples that are not
there and the good tree still has no fault.

| Code | Example |
|---|---|
| `delivery.built_thing` | `absent-built.json` |

### Under the built

| `delivery.deeper_built_thing` | `absent-deeper-built.json` |

# A later part

| `delivery.later_thing` | `absent-later.json` |
"""

_GOOD_REPORT = {"code": "delivery.good_thing", "message": "The printer is busy.",
                "remedy": "Wait for the print to end, then send it again.",
                "retryable": True, "detail": "printer busy"}

_GOOD_EVENTS = ('event: version\ndata: {"version": "1"}\n\n'
                'id: 1\nevent: progress\ndata: {"job": "j1", "state": "queued"}\n\n')

_GOOD_SYNC = {"state": "running", "printer": {"model": "H2S", "serial": None},
              "printer_messages": [{"seq": 1, "message": {"print": {}}},
                                   {"seq": 2, "raw_base64": "AA=="}]}


def _sync(**changes):
    sync = json.loads(json.dumps(_GOOD_SYNC))
    sync.update(changes)
    return {k: v for k, v in sync.items() if v is not None}


def _plant_good(root):
    contracts = root / "contracts"
    tbb = contracts / "examples" / "to-be-built"
    (tbb / "connector-relay").mkdir(parents=True)
    (tbb / "connector-relay" / "good-sync.json").write_text(json.dumps(_GOOD_SYNC, indent=2))
    (tbb / "wizard-front").mkdir(parents=True)
    (contracts / "examples" / "wizard-front").mkdir(parents=True)
    (contracts / "error-report.md").write_text(_ERROR_REPORT_MD)
    (contracts / "a-contract.md").write_text(_CONTRACT)
    (tbb / "README.md").write_text(_README)
    (tbb / "wizard-front" / "good.json").write_text(json.dumps({"error": _GOOD_REPORT}, indent=2))
    (tbb / "wizard-front" / "good-events.txt").write_text(_GOOD_EVENTS)
    (contracts / "examples" / "wizard-front" / "good.json").write_text('{"as": "built"}\n')


def _report(**changes):
    report = dict(_GOOD_REPORT)
    report.update(changes)
    return {k: v for k, v in report.items() if v is not None}


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _bad_cases():
    """Each (name, what it plants in a good tree, a word the fault must hold, allow_missing)."""
    tbb = lambda root: root / "contracts" / "examples" / "to-be-built"
    good = lambda root: tbb(root) / "wizard-front" / "good.json"
    sync = lambda root: tbb(root) / "connector-relay" / "good-sync.json"
    cases = [
        ("a file the README does not name",
         lambda r: _write(tbb(r) / "wizard-front" / "stray.json", "{}"), "stray.json", True),
        ("a file the README names and the folder lacks",
         lambda r: _write(tbb(r) / "README.md", _README + "| `gone.json` | Gone | PR-0 |\n"),
         "gone.json", False),
        ("a .json that does not parse",
         lambda r: good(r).write_text('{"error": '), "good.json", True),
        ("a stream line that is no field",
         lambda r: (tbb(r) / "wizard-front" / "good-events.txt").write_text(
             _GOOD_EVENTS + "progress happened\n"), "good-events.txt", True),
        ("a stream's data that does not parse",
         lambda r: (tbb(r) / "wizard-front" / "good-events.txt").write_text(
             _GOOD_EVENTS + "event: progress\ndata: {\"job\"\n\n"), "good-events.txt", True),
        ("an error report without its detail",
         lambda r: good(r).write_text(json.dumps({"error": _report(detail=None)})), "detail", True),
        ("an error report without its remedy",
         lambda r: good(r).write_text(json.dumps({"error": _report(remedy=None)})), "remedy", True),
        ("an error report in a stream without its retryable",
         lambda r: (tbb(r) / "wizard-front" / "good-events.txt").write_text(
             _GOOD_EVENTS + "event: progress\ndata: "
             + json.dumps({"job": "j1", "error": _report(retryable=None)}) + "\n\n"),
         "retryable", True),
        ("a word a user never reads",
         lambda r: good(r).write_text(json.dumps({"error": _report(
             message="The printer's disk is full.")})), "disk", True),
        ("a To be built row naming an example that is not there",
         lambda r: (r / "contracts" / "a-contract.md").write_text(_CONTRACT.replace(
             "## Built", "| `delivery.other_thing` | `absent.json` |\n\n## Built")),
         "absent.json", True),
        ("a row under a deeper heading inside To be built naming an example that is not there",
         lambda r: (r / "contracts" / "a-contract.md").write_text(_CONTRACT.replace(
             "## Built", "### Deeper\n\n| `delivery.deeper_thing` | `absent-deeper.json` |\n\n"
             "## Built")),
         "absent-deeper.json", True),
        ("a To be built row naming a to-be-built/ path whose file is only as built",
         lambda r: (_write(r / "contracts" / "examples" / "wizard-front" / "only-built.json",
                           '{"as": "built"}\n'),
                    (r / "contracts" / "a-contract.md").write_text(_CONTRACT.replace(
                        "## Built", "| `delivery.other_thing` | "
                        "`to-be-built/wizard-front/only-built.json` |\n\n## Built"))),
         "only-built.json", True),
        ("an error report inside a list without its detail",
         lambda r: good(r).write_text(json.dumps({"errors": [_report(detail=None)]})),
         "detail", True),
        ("a to-be-built example with the bytes of the as-built one",
         lambda r: (r / "contracts" / "examples" / "wizard-front" / "good.json").write_bytes(
             good(r).read_bytes()), "good.json", True),
        ("a connector-relay example that lacks a key of its table",
         lambda r: sync(r).write_text(json.dumps(_sync(state=None))), "lacks 'state'", True),
        ("a connector-relay example with a key its table does not list",
         lambda r: sync(r).write_text(json.dumps(_sync(stage="printing"))), "has 'stage'", True),
        ("a connector-relay example whose object lacks a key of its table",
         lambda r: sync(r).write_text(json.dumps(_sync(printer={"model": "H2S"}))),
         "lacks 'serial'", True),
        ("a connector-relay example whose list's items lack a key of its table",
         lambda r: sync(r).write_text(json.dumps(_sync(
             printer_messages=[{"seq": 1, "message": {}}]))), "lacks 'raw_base64'", True),
        ("a connector-relay example in no table of keys",
         lambda r: (_write(tbb(r) / "connector-relay" / "stray-sync.json", "{}"),
                    _write(tbb(r) / "README.md", _README
                           + "| `connector-relay/stray-sync.json` | Stray | PR-0 |\n")),
         "in no table of keys", True),
        ("a connector-relay example with null where its table lists an object's keys",
         lambda r: sync(r).write_text(json.dumps(dict(_GOOD_SYNC, printer=None))),
         "holds no object at printer", True),
        ("a table of keys naming an example that is not there",
         lambda r: (r / "contracts" / "a-contract.md").write_text(_CONTRACT.replace(
             "\n\n## Built", "\n| `connector-relay/absent-sync.json` | `state` |\n\n## Built")),
         "absent-sync.json", False),
    ]
    # One sentence for each of NOT_THE_CONNECTORS_WORDS, with the words its fault must name.
    old = [("Start the daemon.", "daemon"),
           ("The PenguinSlicer program has not finished pairing.", "PenguinSlicer program"),
           ("PenguinSlicer's printer program is out of date.", "printer program"),
           ("Switch on the computer beside your desk.", "computer beside"),
           ("Check the cable beside the printer.", "beside the printer"),
           ("Keep the router beside it.", "beside it")]
    for sentence, words in old:
        for field in ("message", "remedy"):
            cases.append((f"the old words {sentence!r} in the {field}",
                          lambda r, s=sentence, f=field: good(r).write_text(
                              json.dumps({"error": _report(**{f: s})})), words, True))
    return cases


def self_test():
    """The names of the self-test's cases that went wrong; empty when all held."""
    wrong = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "good"
        _plant_good(root)
        faults = check(root)
        if faults:
            wrong.append(f"the good tree has faults: {faults}")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "missing"
        _plant_good(root)
        _write(root / "contracts" / "examples" / "to-be-built" / "README.md",
               _README + "| `connector-relay/later.json` | Later | PR-0 |\n")
        if check(root, allow_missing=True):
            wrong.append("with --allow-missing, a row whose file is not yet there fails")
        if not check(root):
            wrong.append("without --allow-missing, a row whose file is not there passes")
    for index, (name, plant, word, allow_missing) in enumerate(_bad_cases()):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / f"case{index}"
            _plant_good(root)
            plant(root)
            faults = check(root, allow_missing=allow_missing)
            if not any(word in fault for fault in faults):
                wrong.append(f"{name}: no fault naming {word!r} (faults: {faults})")
    return wrong


def main(argv):
    args = argv[1:]
    if "--self-test" in args:
        wrong = self_test()
        for line in wrong:
            print(line)
        if wrong:
            return 1
        print("ok")
        return 0
    allow_missing = "--allow-missing" in args
    rest = [a for a in args if a != "--allow-missing"]
    root = Path(rest[0]).resolve() if rest else HERE.parent.parent
    faults = check(root, allow_missing=allow_missing)
    for fault in faults:
        print(fault)
    if faults:
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
