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
   (NOT_THE_CONNECTORS_WORDS below), nor places the printer connector's computer by its
   distance from the printer ("beside", "next to", "near", "close to", "by" or "at" the
   printer or printers);
4. no printer's fault among the examples whose PenguinSlicer `hint` holds a word of 2 or 3;
5. no such message, remedy or hint holds a retired phrase (RETIRED_PHRASES: "the computer
   the printer connector runs on", asking an, your or the administrator) or a contraction ("can't",
   "isn't", "it's"), and no Python or JavaScript file of the code that writes a user's
   sentences (SENTENCE_SOURCES) holds a retired phrase.

    python3 contracts/scripts/check_user_words.py              # this checkout
    python3 contracts/scripts/check_user_words.py <root>       # another copy of the repository
    python3 contracts/scripts/check_user_words.py --self-test  # plants each fault of 3 to 5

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
# "the computer running the printer connector". Nor does a sentence place that computer by its
# distance from the printer (error-report.md, "Rules"): it says the computer is on the same
# network as the printer. Matched as whole words, case ignored.
#
# One printer or several, after an optional determiner and one optional word ("your 3D
# printer"); never the printer's own thing ("near the printer's limit") or the printer
# connector ("beside a running printer connector").
_PRINTERS = (r"(?:(?:the|a|an|your|its|each|every|both|all|those|these|that|this|one)\s+)?"
             r"(?:[\w-]+\s+)?printers?\b(?!['’]s|\s+connector)")
# Words of pure distance, refused before a printer whoever stands there.
_DISTANCE = r"(?:beside|next\s+to|near(?:by)?|close\s+to)"
# The computer (or the connector, which runs on it) placed by distance, a few words of
# placing allowed between ("the computer that sits next to the printer"). "by" and "at" are
# refused only here: "reported by the printer" and a person "at the printer" are honest.
_COMPUTER_PLACED = (
    r"(?:computers?|laptops?|PCs?|machines?|connectors?)\s+"
    r"(?:(?:that|which|is|are|was|sits?|sitting|stands?|standing|placed|put|kept|located|"
    r"set\s+up|right|just|somewhere|physically)\s+){0,3}"
    r"(?:beside|next\s+to|near(?:by)?|close\s+to|by|at)\s+" + _PRINTERS)
NOT_THE_CONNECTORS_WORDS = [
    r"daemons?", r"the PenguinSlicer program", r"PenguinSlicer's printer program",
    r"computer beside", r"beside it", _DISTANCE + r"\s+" + _PRINTERS, _COMPUTER_PLACED,
]
NOT_THE_CONNECTORS_WORDS_RE = re.compile(
    r"\b(?:" + "|".join(NOT_THE_CONNECTORS_WORDS) + r")\b", re.IGNORECASE)

# Phrases retired from every sentence a user reads (error-report.md, "Rules"): the
# computer's old name, and asking an administrator, who is every user of a group. Each is
# a list of words, matched case ignored across spaces, line breaks and the joins of a string
# split over lines in Python or JavaScript ('... the printer ' '"connector ...').
RETIRED_PHRASES = [
    "the computer the printer connector runs on",
    "ask an administrator",
    "ask your administrator",
    "ask the administrator",
]
# The joins between two words of a phrase: space, or the end of one string and the start of the
# next, which may carry Python's prefix (`'Ask an ' f'administrator'`): the prefix only where a
# quote follows it, so that no word of the phrase is taken for one.
_JOIN = r"(?:\s|['\"]\s*\+?\s*(?:[rfbuRFBU]{0,2}['\"])?|\+)+"
RETIRED_PHRASES_RE = re.compile(
    r"\b(?:" + "|".join(_JOIN.join(map(re.escape, p.split())) for p in RETIRED_PHRASES) + r")\b",
    re.IGNORECASE)

# Contractions, which no sentence a user reads holds (error-report.md, "Rules": "Cannot",
# never "Can't"). Read only in the examples' sentences: Orca's and the printers' own words,
# which hold contractions, are quoted elsewhere and never checked. A possessive ("the
# printer's") is not a contraction; "it's", "that's" and the like are.
CONTRACTION_RE = re.compile(
    r"\b(?:\w+n['’]t|(?:it|that|there|here|what|who|let)['’]s"
    r"|(?:I|you|we|they)['’](?:m|re|ll|ve|d)|(?:he|she|it)['’](?:ll|d))\b",
    re.IGNORECASE)

# Where the code that writes a user's sentences lives: the retired phrases are refused in
# every Python and JavaScript file under these folders.
SENTENCE_SOURCES = [
    "wizard/src", "onshape/src", "front/src", "slice/src",
    "delivery/relay/penguin_delivery_relay", "delivery/connector/penguin_delivery_connector",
]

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
                for pattern, what in ((RETIRED_PHRASES_RE, "the retired phrase"),
                                      (CONTRACTION_RE, "the contraction")):
                    hit = pattern.search(report[field])
                    if hit:
                        faults.append(f"{where}: {field} holds {what} {hit.group(0)!r}: "
                                      f"{report[field]!r}")
        for fault in printer_faults(document):
            where = f"{path.relative_to(root)} (the hint of {fault['code']})"
            for pattern in (NEVER_READ_RE, NOT_THE_CONNECTORS_WORDS_RE, RETIRED_PHRASES_RE,
                            CONTRACTION_RE):
                hit = pattern.search(fault["hint"])
                if hit:
                    faults.append(f"{where}: holds {hit.group(0)!r}: {fault['hint']!r}")
    faults.extend(retired_in_sources(root))
    return faults


def retired_in_sources(root):
    """Each retired phrase in the code that writes a user's sentences."""
    faults = []
    for folder in SENTENCE_SOURCES:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.suffix not in (".py", ".js") or not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            for hit in RETIRED_PHRASES_RE.finditer(text):
                line = text.count("\n", 0, hit.start()) + 1
                faults.append(f"{path.relative_to(root)}:{line}: holds the retired phrase "
                              f"{' '.join(hit.group(0).split())!r}")
    return faults


#: Where a planted source file goes: the front server's, the relay's and the connector's
#: folders of SENTENCE_SOURCES.
_FRONT = "front/src/penguin_front/planted.py"
_RELAY = "delivery/relay/penguin_delivery_relay/planted.py"
_CONNECTOR = "delivery/connector/penguin_delivery_connector/planted.py"
#: A sentence that passes every rule, for a case that plants its fault elsewhere.
_FINE = ("Cannot reach the printer.", "Look at the printer's screen.")
#: The self-test's plantings: (name, the example's message, its remedy, a source file
#: (its path, its text) or None, a printer fault's hint or None, whether a fault is wanted).
_CASES = [
    ("a retired name of the computer", "The printer connector could not save a file.",
     "Check the computer the printer connector runs on.", None, None, True),
    ("asking an administrator", "The printer connector is out of date.",
     "Ask an administrator to restart it.", None, None, True),
    ("asking your administrator", "The printer connector is out of date.",
     "Ask your administrator to restart it.", None, None, True),
    ("asking the administrator", "The printer connector is out of date.",
     "Ask the administrator of your group.", None, None, True),
    ("a contraction", "Can't reach the printer.", "Look at the printer's screen.", None, None,
     True),
    ("a contraction with a curly apostrophe", "It’s not responding.",
     "Look at the printer.", None, None, True),
    ("a negative contraction with a curly apostrophe", "Can’t reach the printer.",
     "Look at the printer.", None, None, True),
    ("a retired phrase split over two strings in the code", *_FINE,
     (_FRONT, "MESSAGE = ('Check that the computer the printer connector runs '\n           "
              "'on is on and online.')\n"), None, True),
    ("a retired phrase split before an f-string", *_FINE,
     (_FRONT, "MESSAGE = ('Ask an ' f'administrator to look at {name}.')\n"), None, True),
    ("a retired phrase in the relay's code", *_FINE,
     (_RELAY, "REMEDY = 'Ask an administrator.'\n"), None, True),
    ("a retired phrase in the connector's code", *_FINE,
     (_CONNECTOR, "REMEDY = 'Ask your administrator.'\n"), None, True),
    ("a retired phrase in a printer fault's hint", *_FINE, None,
     "Ask an administrator to clear the fault.", True),
    ("the computer beside the printer", "The printer connector stopped.",
     "Check the computer beside the printer.", None, None, True),
    ("a computer next to the printers", "The printer connector stopped.",
     "Run the printer connector on a computer next to the printers.", None, None, True),
    ("a laptop near a printer", "The printer connector stopped.",
     "Keep the laptop near a printer.", None, None, True),
    ("the computer that sits close to your printer", "The printer connector stopped.",
     "Restart the computer that sits close to your 3D printer.", None, None, True),
    ("a computer by the printer", "The printer connector stopped.",
     "Restart the computer by the printer.", None, None, True),
    ("a computer at the printer", "The printer connector stopped.",
     "Restart the computer at the printer.", None, None, True),
    ("the printer connector next to the printer", "The printer connector next to the printer "
     "stopped.", "Start it again.", None, None, True),
    ("nearby printers", "The printer connector stopped.",
     "Look for a computer nearby the printers.", None, None, True),
    ("a computer placed by distance in a printer fault's hint", *_FINE, None,
     "Restart the computer next to the printer.", True),
    ("a person at the printer and the printer's own words", "The printer is still reporting "
     "this print, so it can only be stopped at the printer.",
     "Ask someone at the printer to look at the printer's screen, as reported by the printer.",
     None, None, False),
    ("the sentences in the standard's words", "Cannot reach the printer: the printer "
     "connector is running, but the printer is not responding to it.",
     "Check that the computer running the printer connector is on and online, and look at "
     "the printer's screen.",
     (_FRONT, "TEXT = 'The administrator of the group pairs the printer.'\n"
              "MORE = ('Every user is an ' f'administrator of {group}.')\n"), None, False),
]


def self_test():
    """Plant each case alone in a copy of the contracts and the wizard's source; return what
    went wrong."""
    import shutil
    import tempfile
    here = Path(__file__).resolve().parent.parent.parent
    wrong = []
    for name, message, remedy, source, hint, wanted in _CASES:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            shutil.copytree(here / "contracts", copy / "contracts")
            shutil.copytree(here / "wizard" / "src", copy / "wizard" / "src")
            planted = copy / "contracts" / "examples" / "wizard-front" / "printer-delivery-unknown.json"
            report = json.loads(planted.read_text(encoding="utf-8"))
            report["message"], report["remedy"] = message, remedy
            planted.write_text(json.dumps(report), encoding="utf-8")
            if source is not None:
                code = copy / source[0]
                code.parent.mkdir(parents=True)
                code.write_text(source[1], encoding="utf-8")
            if hint is not None:
                waiting = copy / "contracts" / "examples" / "wizard-front" / "printer-waiting-with-hint.json"
                document = json.loads(waiting.read_text(encoding="utf-8"))
                document["printer"]["current"]["printer_fault"]["hint"] = hint
                waiting.write_text(json.dumps(document), encoding="utf-8")
            faults = check(copy)
        if wanted and not faults:
            wrong.append(f"{name} was not refused")
        if not wanted and faults:
            wrong.append(f"{name} was refused: {faults}")
    return wrong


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
    if argv[1:] == ["--self-test"]:
        faults = self_test()
    else:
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
