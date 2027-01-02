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
   the words below, which are the unambiguous words of "What a user never reads"; an example
   under contracts/examples/to-be-built/ takes its code's kind from the subsection headed "To
   be built" of "Every code and its kind" where it has a row there, every other example and
   table only from the rows as built;
3. no such error report's message or remedy holds a word of before the connector's rename
   (NOT_THE_CONNECTORS_WORDS below), nor places the printer connector's computer by its
   distance from the printer ("beside", "next to", "near", "close to", "by" or "at" the
   printer or printers);
4. no printer's fault among the examples whose PenguinSlicer `hint` holds a word of 2 or 3;
5. no such message, remedy or hint holds a retired phrase (RETIRED_PHRASES: "the computer
   the printer connector runs on", asking an, your or the administrator, "the PenguinSlicer
   team"), a contraction ("can't", "isn't", "it's"), "group" or "groups" not right after
   "Onshape " (GROUP_RE) or words in quotation marks (QUOTED_RE), and no Python or JavaScript
   file of the code that writes a user's sentences (SENTENCE_SOURCES) holds a retired phrase
   or a string literal, not a name (NAME_RE), that says "group" alone, but for the exceptions
   GROUP_ALLOWED names with their reasons;
6. every code of the slice service's table (slice/src/penguin_slice/errors.py: CODES, with
   SERVICE_CODES its codes of the service's kind) and of the wizard's (SERVICE_CODES in
   wizard/src/slicing.js, the codes whose sentences are the service's words) has the kind
   "Every code and its kind" gives it, both ways; slice.part_missing, of both kinds, is
   settled by each table from the report. The Sentry senders read a code's kind from these
   tables (contracts/sentry-events.md).

    python3 contracts/scripts/check_user_words.py              # this checkout
    python3 contracts/scripts/check_user_words.py <root>       # another copy of the repository
    python3 contracts/scripts/check_user_words.py --self-test  # plants each fault of 3 to 6

It prints each fault and exits 1 when there is any, 0 and "ok" otherwise.
"""
import functools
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
# computer's old name, asking an administrator, who is every user of an Onshape group, and
# "the PenguinSlicer team" of the service's words of before (they name PenguinSlicer
# developers). Each is a list of words, matched case ignored across spaces, line breaks and
# the joins of a string split over lines in Python or JavaScript ('... the printer '
# '"connector ...').
RETIRED_PHRASES = [
    "the computer the printer connector runs on",
    "ask an administrator",
    "ask your administrator",
    "ask the administrator",
    "the PenguinSlicer team",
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
    "delivery/relay/penguin_delivery_relay", "delivery/connector-rust/src",
]

# "Onshape group", never "group" alone, in every sentence a user reads (error-report.md,
# "Rules"): the word "group" or "groups", any case, not right after "Onshape ".
GROUP_RE = re.compile(r"(?<!Onshape\s)\bgroups?\b", re.IGNORECASE)

# A name in quotation marks, in a message, remedy or hint (error-report.md, "Rules"): a sentence
# names a printer, a printer connector or a part as it is, never in quotation marks. Straight
# double quotes and typographic double or single quotes; a straight single quote is an
# apostrophe too often to be read as one.
QUOTED_RE = re.compile(r'"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’')

# A string literal of the sentence modules that is a name, not a sentence: lower case letters,
# figures and the marks of keys, codes, events, paths and CSS classes, with no space
# ('group', 'front.group_not_allowed', '/api/groups', 'group-details'). The "group" rule
# reads every other literal.
NAME_RE = re.compile(r"[a-z0-9_.\-/:#?=&{}*]*")

# The string literals of the sentence modules that say "group" alone and are not a sentence a
# user reads: (file, pattern searched in the literal, the reason). Each entry is one file and
# one phrase; nothing else in that file is let through.
_DETAIL = "an error report's detail, which only the log reads"
_LOG = "a log line's field, which only the log reads"
_OPERATOR = "a command's output for whoever runs PenguinSlicer, not a user"
_HEADER = "the name of the HTTP header that carries the Onshape group's id"
_GROUP_NAME = "the name of a made-up Onshape group, shown as a group's own name is"
GROUP_ALLOWED = [
    ("delivery/connector-rust/src/settings_writer.rs", r"^group = \{\}$",
     "a key of the printer connector's settings file"),
    ("wizard/src/api.js", r"^X-PenguinSlicer-Group$", _HEADER),
    ("wizard/src/configuration.js", r"^groups is not a list of at least one group$",
     "why GET /api/me's answer cannot be read: the detail of wizard.bad_answer"),
    ("wizard/src/configuration.js", r"^groups\[\{\}\] has no string id and name$",
     "why GET /api/me's answer cannot be read: the detail of wizard.bad_answer"),
    ("wizard/src/signing-in.js", r"#group-pop:not\(\[hidden\]\)",
     "a CSS selector naming the element #group-pop"),
    ("front/src/penguin_front/groups_again.py", r"^GET /api/me: reading the groups again: ",
     _DETAIL),
    ("front/src/penguin_front/identity.py", r"^Development Group$",
     _GROUP_NAME + " (the development identity's)"),
    ("front/src/penguin_front/identity.py", r"^X-PenguinSlicer-Group$", _HEADER),
    ("front/src/penguin_front/identity.py", r"^the query names more than one group$",
     "the `why` of a `refused` line: " + _LOG),
    ("front/src/penguin_front/identity.py", r"^the header and the query name different groups$",
     "the `why` of a `refused` line: " + _LOG),
    ("front/src/penguin_front/identity.py", r"^no group named$",
     "the `why` of a `refused` line: " + _LOG),
    ("front/src/penguin_front/identity.py", r"^a group the cookie does not list$",
     "the `why` of a `refused` line: " + _LOG),
    ("front/src/penguin_front/log_reading.py", r"^No user or group did anything in this time\.$",
     _OPERATOR + " (the log's report)"),
    ("front/src/penguin_front/log_reading.py", r"^\{\}  \{\} users, \{\} groups$",
     _OPERATOR + " (the log's report)"),
    ("front/src/penguin_front/log_reading.py", r"^    groups: \{\}$",
     _OPERATOR + " (the log's report)"),
    ("front/src/penguin_front/log_reading.py", r"^\(no group\)$",
     _OPERATOR + " (the log's report)"),
    ("front/src/penguin_front/printer.py", r"^no delivery job \{\} in group \{\}$", _DETAIL),
    ("front/src/penguin_front/printer.py",
     r"^no sliced file of slice \{\} for this user in group \{\}$", _DETAIL),
    ("front/src/penguin_front/printer.py",
     r"^a slice job of this user submitted under another group$", _DETAIL),
    ("front/src/penguin_front/renewing.py", r"^  group \{\}  connector \{\}  printer \{\}$",
     _OPERATOR + " (previous-key-connectors)"),
    ("front/src/penguin_front/walk_identity.py", r"^The deploy walk's own group \(made up\)$",
     _GROUP_NAME + " (the deploy walk's)"),
    ("slice/src/penguin_slice/slicer.py",
     r"^a user whose group \(gid \{\}\) the slice service is not a member of$",
     "a Unix group of the slice container's users, in the slice service's start check"),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^the first round reads every group's records; the next tries again$",
     "the `why` of a `records_unread` line: " + _LOG),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^printer \{\} is not the id of group \{\}'s paired printer$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py", r"^; the group has none$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^print stop of \{\} asked in group \{\}; \{\}$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^its connector was paired with another group$",
     "the `why` of a `pairing_ended` line: " + _LOG),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^connector \{\} is paired with another group, whose delivery job \{\} has not ended$",
     _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^group \{\} has a paired-printer record naming connector \{\}$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^delivery job \{\} of group \{\} has not ended \(stage \{\}\)$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^group \{\} has no paired-printer record$", _DETAIL),
    ("delivery/relay/penguin_delivery_relay/service.py",
     r"^delivery job \{\} of this group has not ended$", _DETAIL),
]

CODE_RE = re.compile(r"`((?:slice|front|delivery|wizard|onshape|claude)\.[a-z_]+)`")


def section(text, heading):
    """The text under a heading (## or ###) up to the next heading of the same level or above."""
    level = heading.split(" ", 1)[0]
    start = text.index(heading + "\n")
    rest = text[start + len(heading) + 1:]
    stop = re.search(r"^#{1,%d} " % len(level), rest, re.MULTILINE)
    return rest[: stop.start()] if stop else rest


def kinds(text, to_be_built=False):
    """Code -> 'service' or 'user', from the tables of "Every code and its kind". The rows of
    its subsections headed "To be built" are kinds not yet built: read only with
    `to_be_built`, for the examples under contracts/examples/to-be-built/, where they stand
    over the as-built rows (a code whose kind a build changes)."""
    found, later, inside = {}, {}, False
    for line in section(text, "## Every code and its kind").splitlines():
        if line.startswith("### "):
            inside = line.startswith("### To be built")
            continue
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
            (later if inside else found)[code] = value
    return {**found, **later} if to_be_built else found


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


class _Files:
    """The files under a root as check() reads them, each listed and read once: the self-test
    checks one copy of the tree for each of its cases, and only what a case plants is read
    again (`changed`)."""

    def __init__(self, root):
        self.root, self._listed, self._texts = root, {}, {}

    def under(self, folder, suffixes):
        """Every file of one of the suffixes under the folder (a path from the root), as
        (its path from the root, its path), sorted; none when there is no such folder."""
        key = (folder, suffixes)
        if key not in self._listed:
            base = self.root / folder
            self._listed[key] = sorted(
                (path.relative_to(self.root).as_posix(), path) for path in base.rglob("*")
                if path.suffix in suffixes and path.is_file()) if base.is_dir() else []
        return self._listed[key]

    def text(self, path):
        if path not in self._texts:
            self._texts[path] = path.read_text(encoding="utf-8")
        return self._texts[path]

    def changed(self, path, *, listing):
        """The file at the path was written or removed; `listing`: it came or went."""
        self._texts.pop(path, None)
        if listing:
            for folder, suffixes in list(self._listed):
                if self.root / folder in path.parents:
                    del self._listed[folder, suffixes]


def check(root, files=None):
    files = files or _Files(root)
    faults = []
    text = files.text(root / "contracts" / "error-report.md")
    kind_of = kinds(text)
    kind_to_be_built = kinds(text, to_be_built=True)
    words = service_words(text)
    if set(words) != {"message", "remedy"}:
        faults.append("error-report.md: the service's words table lacks message or remedy")

    wizard_codes = set()
    for _name, path in files.under("wizard/src", (".js",)):
        wizard_codes.update(re.findall(r"""['"](wizard\.[a-z_]+)['"]""", files.text(path)))
    for code in sorted(wizard_codes - set(kind_of)):
        faults.append(f"error-report.md: the wizard's code {code} has no kind")

    for name, path in files.under("contracts/examples", (".json",)):
        found = _example(files.text(path))
        if found is None:
            continue
        found_reports, found_printer_faults = found
        kind_here = kind_to_be_built if name.startswith("contracts/examples/to-be-built/") else kind_of
        for report in found_reports:
            code = report["code"]
            where = f"{name} ({code})"
            kind = _kind(kind_here, code)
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
                                      (CONTRACTION_RE, "the contraction"),
                                      (GROUP_RE, "(not \"Onshape group\") the word"),
                                      (QUOTED_RE, "a name in quotation marks")):
                    hit = pattern.search(report[field])
                    if hit:
                        faults.append(f"{where}: {field} holds {what} {hit.group(0)!r}: "
                                      f"{report[field]!r}")
        for fault in found_printer_faults:
            where = f"{name} (the hint of {fault['code']})"
            for pattern in (NEVER_READ_RE, NOT_THE_CONNECTORS_WORDS_RE, RETIRED_PHRASES_RE,
                            CONTRACTION_RE, GROUP_RE, QUOTED_RE):
                hit = pattern.search(fault["hint"])
                if hit:
                    faults.append(f"{where}: holds {hit.group(0)!r}: {fault['hint']!r}")
    faults.extend(retired_in_sources(files))
    faults.extend(group_in_sources(files))
    faults.extend(kind_tables(root, kind_of))
    return faults


@functools.lru_cache(maxsize=None)
def _example(text):
    """An example's error reports and printer faults, or None when it is not JSON; read once a
    process for each text, as _literals. Only read, never changed."""
    try:
        document = json.loads(text)
    except ValueError:
        return None
    return tuple(reports(document)), tuple(printer_faults(document))


def _kind(kind_of, code):
    """A code's kind by the contract: its tables, and the relay's rule for `delivery.*`."""
    kind = kind_of.get(code)
    if kind is None and code.startswith("delivery."):
        kind = "service" if code == "delivery.request_too_large" else "user"
    return kind


#: The one code of both kinds: the service's without `where.missing_parts`, the user's with it.
#: Each table settles it by the report, so neither is held to one kind for it.
BOTH_KINDS = {"slice.part_missing"}


def kind_tables(root, kind_of):
    """Each code of the slice service's table (CODES, with SERVICE_CODES its codes of the
    service's kind) and of the wizard's (SERVICE_CODES in slicing.js) whose kind there is not
    the contract's. A copy of the repository without the slice service's source (the
    contracts and the wizard's source alone) is checked without it, as retired_in_sources
    passes over a folder the copy lacks."""
    faults = [] if not (root / _SLICE_ERRORS).is_file() else _slice_kinds(root, kind_of)
    return faults + _wizard_kinds(root, kind_of)


def _slice_kinds(root, kind_of):
    import ast
    faults = []
    tree = ast.parse((root / _SLICE_ERRORS).read_text(encoding="utf-8"))
    tables = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "SERVICE_CODES":
                tables["service"] = set(ast.literal_eval(node.value))
            elif node.targets[0].id == "CODES":
                tables["all"] = [ast.literal_eval(key) for key in node.value.keys]
    if set(tables) != {"service", "all"}:
        return [f"{_SLICE_ERRORS}: CODES or SERVICE_CODES not found"]
    for code in sorted(set(tables["all"]) | tables["service"]):
        if code in BOTH_KINDS:
            continue
        kind = _kind(kind_of, code)
        if kind is None:
            faults.append(f"{_SLICE_ERRORS}: {code} has no kind in error-report.md")
        elif (code in tables["service"]) != (kind == "service"):
            faults.append(f"{_SLICE_ERRORS}: {code} is of the kind {kind!r} in error-report.md "
                          f"but {'in' if code in tables['service'] else 'not in'} SERVICE_CODES")
    return faults


def _wizard_kinds(root, kind_of):
    faults = []
    match = re.search(r"SERVICE_CODES = new Set\(\[(.*?)\]\)",
                      (root / _WIZARD_TABLE).read_text(encoding="utf-8"), re.DOTALL)
    if not match:
        return faults + [f"{_WIZARD_TABLE}: SERVICE_CODES not found"]
    wizard = set(re.findall(r"""['"]([a-z]+\.[a-z_]+)['"]""", match.group(1)))
    for code in sorted(wizard | {c for c in kind_of if kind_of[c] == "service"}):
        if code in BOTH_KINDS or code.startswith("claude."):  # answered to Claude, never to the page
            continue
        kind = _kind(kind_of, code)
        if (code in wizard) != (kind == "service"):
            faults.append(f"{_WIZARD_TABLE}: {code} is of the kind {kind!r} in error-report.md "
                          f"but {'in' if code in wizard else 'not in'} SERVICE_CODES")
    return faults


def retired_in_sources(files):
    """Each retired phrase in the code that writes a user's sentences."""
    faults = []
    for folder in SENTENCE_SOURCES:
        for name, path in files.under(folder, (".py", ".js", ".rs")):
            for line, phrase in _retired_hits(files.text(path)):
                faults.append(f"{name}:{line}: holds the retired phrase "
                              f"{phrase!r}")
    return faults


@functools.lru_cache(maxsize=None)
def _retired_hits(text):
    """(line, phrase) of each retired phrase in a source file's text, read once a process for
    each text, as _literals."""
    return tuple((text.count("\n", 0, hit.start()) + 1, " ".join(hit.group(0).split()))
                 for hit in RETIRED_PHRASES_RE.finditer(text))


def group_in_sources(files):
    """Each string literal of the code that writes a user's sentences saying "group" alone,
    but a name (NAME_RE) and the exceptions of GROUP_ALLOWED."""
    faults = []
    for folder in SENTENCE_SOURCES:
        for where, path in files.under(folder, (".py", ".js", ".rs")):
            for line, literal in _literals(path.suffix, files.text(path)):
                if NAME_RE.fullmatch(literal) or not GROUP_RE.search(literal):
                    continue
                if any(file == where and re.search(pattern, literal)
                       for file, pattern, _reason in GROUP_ALLOWED):
                    continue
                faults.append(f"{where}:{line}: says \"group\" alone (say \"Onshape group\"): "
                              f"{literal[:100]!r}")
    return faults


@functools.lru_cache(maxsize=None)
def _literals(suffix, text):
    """The string literals of a source file's text, read once a process for each suffix and
    text: the self-test checks one copy of the tree for each planted fault, and every file but
    the planted one is the same each time."""
    return tuple({".py": _py_literals, ".rs": _rust_literals}.get(suffix, _js_literals)(text))


_JS_WORD_RE = re.compile(r"[A-Za-z_$][\w$]*")
_JS_PLUS_RE = re.compile(r"\s*\+\s*")


def _py_literals(text):
    """(line, text) of each string literal of a Python module but its docstrings: an f-string
    with each of its fields as "{}", strings joined by + as one."""
    import ast
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []

    def joined(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            return "".join(part.value if isinstance(part, ast.Constant) else "{}"
                           for part in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = joined(node.left), joined(node.right)
            if left is not None and right is not None:
                return left + right
        return None

    def visit(node):
        body = getattr(node, "body", None)
        skip = None
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) \
                and body and isinstance(body[0], ast.Expr):
            skip = body[0]
        for child in ast.iter_child_nodes(node):
            if child is skip:
                continue
            literal = joined(child)
            if literal is not None:
                found.append((child.lineno, literal))
                if isinstance(child, ast.JoinedStr):
                    for part in child.values:
                        if isinstance(part, ast.FormattedValue):
                            visit(part)
                continue
            visit(child)

    visit(tree)
    return found


_RUST_RE = re.compile(r"""//[^\n]*|'(?:\\.|[^'\\\n])'|"((?:\\.|[^"\\])*)\"""", re.DOTALL)


def _rust_literals(text):
    """(line, text) of each string literal of a Rust module but its tests': each `{...}` as "{}",
    a line ended by a backslash joined to the next. Comments are passed over."""
    code = text.split("#[cfg(test)]\nmod tests")[0]
    return [(code.count("\n", 0, hit.start()) + 1,
             re.sub(r"\{[^{}]*\}", "{}", re.sub(r"\\\n\s*", "", hit.group(1))).replace('\\"', '"'))
            for hit in _RUST_RE.finditer(code) if hit.group(1) is not None]


def _js_literals(text):
    """(line, text) of each string literal of a JavaScript module: a template literal with each
    `${...}` as "{}" (the literals inside it read too), strings joined by + as one. Comments and
    regular expression literals are passed over."""
    found = []
    pieces = []          # (start, end, line, text) of each top-level literal, for the joins

    def line_at(index):
        return text.count("\n", 0, index) + 1

    def quoted(i, quote):
        out, i = [], i + 1
        while i < len(text) and text[i] != quote:
            if text[i] == "\\":
                out.append(text[i + 1:i + 2])
                i += 2
                continue
            if text[i] == "\n":
                break
            out.append(text[i])
            i += 1
        return "".join(out), i + 1

    def template(i):
        out, i = [], i + 1
        while i < len(text) and text[i] != "`":
            if text[i] == "\\":
                out.append(text[i + 1:i + 2])
                i += 2
            elif text.startswith("${", i):
                out.append("{}")
                i = code(i + 2, "}")
            else:
                out.append(text[i])
                i += 1
        return "".join(out), i + 1

    def code(i, closing, top=False):
        depth, last = 0, ""
        while i < len(text):
            c = text[i]
            if text.startswith("//", i):
                i = text.find("\n", i)
                i = len(text) if i < 0 else i
                continue
            if text.startswith("/*", i):
                i = text.find("*/", i + 2)
                i = len(text) if i < 0 else i + 2
                continue
            if c in "'\"`":
                start = i
                literal, i = quoted(i, c) if c != "`" else template(i)
                if top:
                    pieces.append((start, i, line_at(start), literal))
                else:
                    found.append((line_at(start), literal))
                last = "a"
                continue
            if c == "/" and (not last or last in "(,=:[!&|?{};+-*%<>~^"):
                i += 1
                in_class = False
                while i < len(text) and text[i] != "\n":
                    if text[i] == "\\":
                        i += 2
                        continue
                    if text[i] == "[":
                        in_class = True
                    elif text[i] == "]":
                        in_class = False
                    elif text[i] == "/" and not in_class:
                        break
                    i += 1
                i += 1
                last = "a"
                continue
            if closing and depth == 0 and c == closing:
                return i + 1
            if c in "{([":
                depth += 1
            elif c in "})]":
                depth -= 1
            if not c.isspace():
                last = "a" if (c.isalnum() or c in "_$") else c
                if c.isalpha():
                    # a keyword before a regular expression literal (matched in place: a
                    # slice of the rest of the text for each word made the reader quadratic)
                    word = _JS_WORD_RE.match(text, i).group(0)
                    last = "(" if word in ("return", "typeof", "case", "of", "in") else "a"
                    i += len(word)
                    continue
            i += 1
        return i

    code(0, None, top=True)
    # Literals joined by + only (whitespace and one +) are one sentence.
    index = 0
    while index < len(pieces):
        start, end, line, literal = pieces[index]
        while index + 1 < len(pieces) and \
                _JS_PLUS_RE.fullmatch(text, end, pieces[index + 1][0]):
            index += 1
            end, literal = pieces[index][1], literal + pieces[index][3]
        found.append((line, literal))
        index += 1
    return found


#: The two tables of kinds held to the contract's (check 6).
_SLICE_ERRORS = "slice/src/penguin_slice/errors.py"
_WIZARD_TABLE = "wizard/src/slicing.js"
#: Where a planted source file goes: the front server's, the relay's and the connector's
#: folders of SENTENCE_SOURCES.
_FRONT = "front/src/penguin_front/planted.py"
_RELAY = "delivery/relay/penguin_delivery_relay/planted.py"
_CONNECTOR = "delivery/connector-rust/src/planted.rs"
_WIZARD_PLANTED = "wizard/src/planted.js"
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
     "Ask the administrator of your Onshape group.", None, None, True),
    ("the PenguinSlicer team", "Something failed.",
     "Tell the PenguinSlicer team what you were doing when it happened.", None, None, True),
    ("the PenguinSlicer team in the code", *_FINE,
     (_FRONT, "REMEDY = ('Tell the PenguinSlicer '\n          'team what happened.')\n"), None,
     True),
    ("a group alone in a message", "No printer is paired with this group yet.",
     "Pair a printer in the printer details.", None, None, True),
    ("groups alone in a remedy", "You are not in that Onshape group.",
     "Choose one of your own Groups and try again.", None, None, True),
    ("a group alone in a printer fault's hint", *_FINE, None,
     "Ask someone in your group to clear the fault.", True),
    ("a group alone in the relay's sentences", *_FINE,
     (_RELAY, "MESSAGE = 'This group already has a printer paired.'\n"), None, True),
    ("a group alone in an f-string of the front server's", *_FINE,
     (_FRONT, "MESSAGE = f'{name} is not in this group.'\n"), None, True),
    ("a group alone in the wizard's sentences", *_FINE,
     (_WIZARD_PLANTED, "export const PAIRED = (n) => `Everyone in your group can send to ${n}.`;\n"),
     None, True),
    ("a group alone in a string the wizard concatenates", *_FINE,
     (_WIZARD_PLANTED, "// your Onshape group\nexport const X = 'Ask your ' + 'group.';\n"),
     None, True),
    ("Onshape groups, and group as a name, a comment or a docstring", "You are not in that "
     "Onshape group.", "Choose one of your own Onshape groups and try again.",
     (_FRONT, '"""Each group\'s configuration."""\n'
              "def f(group):\n"
              "    # the group of the request\n"
              "    return {'group': group, 'groups': [], 'code': 'front.group_not_allowed'}\n"),
     None, False),
    ("a group as a name or a comment in the wizard", *_FINE,
     (_WIZARD_PLANTED, "// the group of the page\nconst a = store.get().group;\n"
                       "export const B = { group: 'group', at: '/api/groups' };\n"
                       "const c = `${a}/group`; /* a group */\n"
                       "export const D = 'Everyone in your Onshape group can send to it.';\n"),
     None, False),
    ("a group alone in a file of the allow list, in a phrase it does not name", *_FINE,
     ("front/src/penguin_front/identity.py",
      "GROUP_HEADER = 'X-PenguinSlicer-Group'\nMESSAGE = 'Choose a group.'\n"), None, True),
    ("a phrase of the allow list in its own file", *_FINE,
     ("front/src/penguin_front/identity.py",
      "GROUP_HEADER = 'X-PenguinSlicer-Group'\nWHY = 'no group named'\n"), None, False),
    ("a phrase of the allow list in another file", *_FINE,
     (_FRONT, "WHY = 'no group named'\n"), None, True),
    ("a printer's name in quotation marks", 'Cannot reach "Shop H2S".',
     "Look at the printer's screen.", None, None, True),
    ("a name in typographic quotation marks", *_FINE[:1],
     "Unpair “Shop H2S” in the printer details first.", None, None, True),
    ("a name in typographic single quotation marks", "Cannot reach ‘Shop H2S’.",
     "Look at the printer’s screen.", None, None, True),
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
     (_CONNECTOR, 'const REMEDY: &str = "Ask your administrator.";\n'), None, True),
    ("a \"group\" alone in the connector's code", *_FINE,
     (_CONNECTOR, 'fn f() {\n    say("It is of {n} groups \\\n        here.");\n}\n'), None, True),
    ("a \"group\" alone in the connector's comments and tests alone", *_FINE,
     (_CONNECTOR, '// "a group"\n#[cfg(test)]\nmod tests {\n    const G: &str = "a group";\n}\n'),
     None, False),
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
     (_FRONT, "TEXT = 'The administrator of the Onshape group pairs the printer.'\n"
              "MORE = ('Every user is an ' f'administrator of {group}.')\n"), None, False),
]


#: A subsection "To be built" of "Every code and its kind", planted: `front.configuration_changed`
#: (as built, a code the user can act on) changed to the service's kind, and `front.planted_later`,
#: a code with a kind only there.
_PLANTED_TO_BE_BUILT_KINDS = (
    "contracts/error-report.md", "\n## Actions\n",
    "\n### To be built: a planted build\n\n| Code | Kind | Note | Built in |\n|---|---|---|---|\n"
    "| `front.configuration_changed` | The service's | planted | 9Z |\n"
    "| `front.planted_later` | Can act on | planted | 9Z |\n\n## Actions\n")

#: The kind tables' plantings: (name, the file, the text replaced, its replacement), or (name,
#: [(the file, the text replaced or None for a new file, its replacement or content), ...]).
#: Each moves one code to the other kind in a table that must agree with the contract.
_KIND_CASES = [
    ("a slice service code of the service's kind left out of SERVICE_CODES",
     _SLICE_ERRORS, '"slice.unexpected",\n)', ")"),
    ("a slice service code the user can act on put in SERVICE_CODES",
     _SLICE_ERRORS, '"slice.unexpected",\n)', '"slice.unexpected", "slice.timeout",\n)'),
    ("a wizard code of the service's kind left out of the wizard's table",
     _WIZARD_TABLE, "'wizard.layout_failed', ", ""),
    ("a wizard code the user can act on put in the wizard's table",
     _WIZARD_TABLE, "'wizard.bad_answer', ", "'wizard.bad_answer', 'wizard.part_over_size', "),
    # A kind "To be built" holds for the examples under to-be-built/ only. No contract has a
    # "To be built" section while every shape is built, so these plant one, with its example.
    ("an example to be built of a code whose kind to be built is the service's, without its words",
     [_PLANTED_TO_BE_BUILT_KINDS,
      ("contracts/examples/to-be-built/wizard-front/planted-configuration-changed.json", None,
       '{"code": "front.configuration_changed", "message": "The configuration was not saved.", '
       '"remedy": "Read it again and save again.", "retryable": false, "detail": ""}')]),
    ("an as-built example of a code that has a kind only to be built",
     [_PLANTED_TO_BE_BUILT_KINDS,
      ("contracts/examples/wizard-front/configuration-written.json", '"source": "group"',
       '"source": "group", "error": {"code": "front.planted_later", "message": "That earlier '
       'configuration is no longer kept.", "remedy": "Choose a newer save from the History.", '
       '"retryable": false, "detail": ""}')]),
]


def _copy(here, folder):
    """A copy of what check() reads: the contracts, the wizard's source and the slice service's
    table of codes."""
    import shutil
    copy = Path(folder)
    shutil.copytree(here / "contracts", copy / "contracts")
    shutil.copytree(here / "wizard" / "src", copy / "wizard" / "src")
    (copy / _SLICE_ERRORS).parent.mkdir(parents=True)
    shutil.copy(here / _SLICE_ERRORS, copy / _SLICE_ERRORS)
    return copy


class _Planting:
    """The files one case plants in the copy, put back as they were when the case ends, so
    that each case meets the copy with its own fault alone. One copy serves every case:
    copying the tree for each case cost more than checking it."""

    def __init__(self, files):
        self.files, self.before, self.made = files, {}, []

    def write(self, path, text):
        path = Path(path)
        if path not in self.before:
            self.before[path] = path.read_bytes() if path.exists() else None
        missing = [p for p in path.parents if not p.exists()]
        self.made.extend(missing)          # deepest first
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.files.changed(path, listing=self.before[path] is None)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        for path, data in self.before.items():
            if data is None:
                path.unlink()
            else:
                path.write_bytes(data)
            self.files.changed(path, listing=data is None)
        for folder in self.made:
            folder.rmdir()
        return False


def self_test():
    """Plant each case alone in a copy of the contracts and the wizard's source; return what
    went wrong."""
    import tempfile
    here = Path(__file__).resolve().parent.parent.parent
    wrong = []
    with tempfile.TemporaryDirectory() as folder:
        copy = _copy(here, folder)
        files = _Files(copy)
        for name, *case in _KIND_CASES:
            plantings = case[0] if len(case) == 1 else [tuple(case)]
            with _Planting(files) as planting:
                planted = True
                for path, old, new in plantings:
                    if old is None:
                        planting.write(copy / path, new)
                        continue
                    text = (copy / path).read_text(encoding="utf-8")
                    if text.count(old) != 1:
                        wrong.append(f"{name}: the planting's text is not once in {path}")
                        planted = False
                        break
                    planting.write(copy / path, text.replace(old, new))
                if planted and not check(copy, files):
                    wrong.append(f"{name} was not refused")
        for name, message, remedy, source, hint, wanted in _CASES:
            with _Planting(files) as planting:
                faults = _plant_case(files, planting, message, remedy, source, hint)
            if wanted and not faults:
                wrong.append(f"{name} was not refused")
            if not wanted and faults:
                wrong.append(f"{name} was refused: {faults}")
    return wrong


def _plant_case(files, planting, message, remedy, source, hint):
    """Plant one case of _CASES in the copy and return what check() finds there."""
    copy = files.root
    planted = copy / "contracts" / "examples" / "wizard-front" / "printer-delivery-unknown.json"
    report = json.loads(planted.read_text(encoding="utf-8"))
    report["message"], report["remedy"] = message, remedy
    planting.write(planted, json.dumps(report))
    if source is not None:
        planting.write(copy / source[0], source[1])
    if hint is not None:
        waiting = copy / "contracts" / "examples" / "wizard-front" / "printer-waiting-with-hint.json"
        document = json.loads(waiting.read_text(encoding="utf-8"))
        document["printer"]["current"]["printer_fault"]["hint"] = hint
        planting.write(waiting, json.dumps(document))
    return check(copy, files)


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
