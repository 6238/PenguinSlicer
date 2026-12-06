#!/usr/bin/env python3
"""Check the error report's contract against its examples and the wizard's own codes.

contracts/error-report.md fixes, for item 21 of the owner's phase 2 feedback:

- "The service's words": the one message and remedy of every failure of the service;
- "What a user never reads": the words no message or remedy holds;
- "Every code and its kind": the kind of every code, the wizard's own included.

This script checks, with nothing but the standard library:

1. every code the wizard's source names (a quoted 'wizard.<name>' under wizard/src/) has a
   row in the tables of "Every code and its kind";
2. every error report among the contract's examples (any JSON object holding `code`,
   `message` and `remedy`, at any depth, in contracts/examples/) whose code is of the
   service's kind carries exactly the service's words, and every other one holds none of
   the words below, which are the unambiguous words of "What a user never reads";
3. no such error report's message or remedy holds a word of before the connector's rename
   (NOT_THE_CONNECTORS_WORDS below);
4. no printer's fault among the examples whose PenguinSlicer `hint` holds a word of 2 or 3.

    python3 contracts/scripts/check_user_words.py            # this checkout
    python3 contracts/scripts/check_user_words.py <root>     # another copy of the repository

It prints each fault and exits 1 when there is any, 0 and "ok" otherwise.
"""
import json
import re
import sys
from pathlib import Path

# Words of "What a user never reads" that have no innocent sense in a sentence a user
# reads. Matched as whole words, case ignored.
NEVER_READ = [
    r"requests?", r"disk", r"memory", r"crash(?:ed|es)?", r"folders?", r"working files?",
    r"scratch", r"bucket", r"HTTP", r"headers?", r"Content-Length", r"needs fixing",
    r"not offered", r"killed", r"exit (?:code|status)", r"signal", r"server started",
    r"profiles? (?:could not|cannot) be read",
]
NEVER_READ_RE = re.compile(r"\b(?:" + "|".join(NEVER_READ) + r")\b", re.IGNORECASE)

# The words a user read before the connector's rename and never reads again (the design of
# Thu 2026-12-03, "The words a user reads"): a sentence says "the printer connector" and
# "the computer the printer connector runs on". Matched as whole words, case ignored.
NOT_THE_CONNECTORS_WORDS = [
    r"daemons?", r"the PenguinSlicer program", r"PenguinSlicer's printer program",
    r"computer beside", r"beside the printer", r"beside it",
]
NOT_THE_CONNECTORS_WORDS_RE = re.compile(
    r"\b(?:" + "|".join(NOT_THE_CONNECTORS_WORDS) + r")\b", re.IGNORECASE)

CODE_RE = re.compile(r"`((?:slice|front|delivery|wizard|onshape)\.[a-z_]+)`")


def section(text, heading):
    """The text under a heading (## or ###) up to the next heading of the same level or above."""
    level = heading.split(" ", 1)[0]
    start = text.index(heading + "\n")
    rest = text[start + len(heading) + 1:]
    stop = re.search(r"^#{1,%d} " % len(level), rest, re.MULTILINE)
    return rest[: stop.start()] if stop else rest


def kinds(text):
    """Code -> 'service' or 'user', from the tables of "Every code and its kind"."""
    found = {}
    for line in section(text, "## Every code and its kind").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not CODE_RE.search(cells[0]):
            continue
        kind = cells[1]
        if kind.startswith("The service's"):
            value = "service"
        elif kind.startswith("Can act on"):
            value = "user"
        else:
            continue
        for code in CODE_RE.findall(cells[0]):
            found[code] = value
    return found


def service_words(text):
    words = {}
    for line in section(text, "## The service's words").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] in ("`message`", "`remedy`"):
            words[cells[0].strip("`")] = cells[1]
    return words


def reports(value):
    if isinstance(value, dict):
        if all(k in value for k in ("code", "message", "remedy")):
            yield value
        for item in value.values():
            yield from reports(item)
    elif isinstance(value, list):
        for item in value:
            yield from reports(item)


def check(root):
    faults = []
    text = (root / "contracts" / "error-report.md").read_text()
    kind_of = kinds(text)
    words = service_words(text)
    if set(words) != {"message", "remedy"}:
        faults.append("error-report.md: the service's words table lacks message or remedy")

    wizard_codes = set()
    for path in sorted((root / "wizard" / "src").rglob("*.js")):
        wizard_codes.update(re.findall(r"""['"](wizard\.[a-z_]+)['"]""", path.read_text()))
    for code in sorted(wizard_codes - set(kind_of)):
        faults.append(f"error-report.md: the wizard's code {code} has no kind")

    examples = root / "contracts" / "examples"
    for path in sorted(examples.rglob("*.json")):
        try:
            document = json.loads(path.read_text())
        except ValueError:
            continue
        for report in reports(document):
            code = report["code"]
            where = f"{path.relative_to(root)} ({code})"
            kind = kind_of.get(code)
            if kind is None and code.startswith("delivery."):
                kind = "service" if code == "delivery.request_too_large" else "user"
            if kind is None:
                faults.append(f"{where}: the code has no kind in error-report.md")
                continue
            if kind == "service" and not (code == "slice.part_missing" and report.get("where", {}).get("missing_parts")):
                for field in ("message", "remedy"):
                    if report[field] != words.get(field):
                        faults.append(f"{where}: {field} is not the service's words: {report[field]!r}")
            else:
                for field in ("message", "remedy"):
                    hit = NEVER_READ_RE.search(report[field])
                    if hit:
                        faults.append(f"{where}: {field} holds {hit.group(0)!r}: {report[field]!r}")
            for field in ("message", "remedy"):
                hit = NOT_THE_CONNECTORS_WORDS_RE.search(report[field])
                if hit:
                    faults.append(f"{where}: {field} holds the old words {hit.group(0)!r}: "
                                  f"{report[field]!r}")
        for fault in printer_faults(document):
            where = f"{path.relative_to(root)} (the hint of {fault['code']})"
            for pattern in (NEVER_READ_RE, NOT_THE_CONNECTORS_WORDS_RE):
                hit = pattern.search(fault["hint"])
                if hit:
                    faults.append(f"{where}: holds {hit.group(0)!r}: {fault['hint']!r}")
    return faults


def printer_faults(value):
    """Every printer's fault carrying PenguinSlicer's own `hint` (contracts/wizard-front-server.md,
    "A fault"), at any depth: an object holding `code`, `kind` and a text `hint`. The hint is a
    sentence a user reads, so it is held to the same words as an error report's."""
    if isinstance(value, dict):
        if isinstance(value.get("hint"), str) and "code" in value and "kind" in value:
            yield value
        for item in value.values():
            yield from printer_faults(item)
    elif isinstance(value, list):
        for item in value:
            yield from printer_faults(item)


def main(argv):
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent.parent
    faults = check(root)
    for fault in faults:
        print(fault)
    if faults:
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
