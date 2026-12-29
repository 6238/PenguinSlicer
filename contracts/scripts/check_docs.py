#!/usr/bin/env python3
"""The documentation check: holds the documentation sources (docs/user/pages/*.md and
docs/user/help/*.md), their rendered pages and the help texts' module to the product.

The design is docs/specs/2026-12-21-documentation-design-details.md, "The documentation
check". Its ten rules, each a word that starts every fault it prints:

 1. words     no "student", "mentor", "team", "FRC" or "6238"; no contraction; no retired
              phrase; the printer connector's computer never placed by its distance from the
              printer (a bare "beside it" only in a sentence naming a computer or the printer
              connector); "group" only after "Onshape", a line break allowed between. Code
              spans, link targets and the words quoted after "Orca Slicer:" or "The printer
              says:" are not read. Every IPv4 address of a source is in a documentation range;
              a dotted number with a leading zero (firmware 01.08.03.00) is no address.
 2. quotes    every text in straight double quotes is a sentence PenguinSlicer shows, found in
              the places the product writes them (SENTENCE_FILES and SENTENCE_GLOBS), unless it
              follows "Orca Slicer:" or "The printer says:".
 3. bold      every **name** is a name the product shows, from the same places.
 4. links     every link of a page, of a help text, of wizard/src/docs-links.js and every
              address of docs/user/published.json resolves to a page and an anchor on it (read
              from the rendered pages), directly or through docs/user/redirects.json; every
              anchor redirects.json lists exists; no http:// and no link to a file.
 5. coverage  the coverage marks of `errors` name every code a user can act on, every case of
              a printer that cannot be connected to and every standing, and carry
              service-codes; those of `printer-status` name every state of the printer; those
              of the reference pages name every screen a help text covers.
 6. figures   every figure of the limits page equals the constant its key reads (FIGURES).
 7. glossary  every glossary term has a section; on every other page the first use of each
              enforced term is a link to its section.
 8. order     docs/user/order.json names every page once; the contents page links every page
              once; the how-to pages' numbers and Next lines follow the order; a how-to page
              links to no later how-to page.
 9. help      one source for each help text of the module; distinct screen keys; a title of at
              most 40 characters, at most 140 words in at most four blocks, and the link last,
              to /docs/.
10. scene     every string of wizard/tests_browser/docs_scene.py passes rule 1, and every IPv4
              address in it is in a documentation range.

    python3 contracts/scripts/check_docs.py                         # the whole documentation
    python3 contracts/scripts/check_docs.py --only print-parts step-parts   # those sources only
    python3 contracts/scripts/check_docs.py --self-test             # plants each fault

`--only` takes page ids, help ids and `scene`; it reads the whole tree and keeps the faults
of the named sources. Each fault is printed as `<file>:<line>: <rule>: <what to do>`, and the
run exits 1; a clean run prints "ok". Standard library only. It imports its word lists and
its readers of string literals from check_user_words.py, never copying them.
"""
import ast
import fnmatch
import html
import importlib.util
import ipaddress
import json
import re
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIXTURE = HERE / "fixtures" / "docs"


def _load_words():
    spec = importlib.util.spec_from_file_location("check_user_words", HERE / "check_user_words.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_WORDS = _load_words()
CONTRACTION_RE = _WORDS.CONTRACTION_RE
RETIRED_PHRASES_RE = _WORDS.RETIRED_PHRASES_RE        # made from RETIRED_PHRASES
NOT_THE_CONNECTORS_WORDS_RE = _WORDS.NOT_THE_CONNECTORS_WORDS_RE
GROUP_RE = _WORDS.GROUP_RE
NAME_RE = _WORDS.NAME_RE
CODE_RE = _WORDS.CODE_RE
#: The words the documentation never uses (rule 1), in pages, help texts, the scene and, through
#: the pictures command (wizard/tests_browser/docs_pictures.py), the pictures: whole words, any
#: case, with plurals, and 6238 standing alone.
NEVER_USED_RE = re.compile(r"\b(?:students?|mentors?|teams?|FRCs?)\b|(?<!\d)6238(?!\d)",
                           re.IGNORECASE)

# ---- where things live ----------------------------------------------------------------------

USER = "docs/user"
PAGES = f"{USER}/pages"
HELP = f"{USER}/help"
ORDER = f"{USER}/order.json"
REDIRECTS = f"{USER}/redirects.json"
PUBLISHED = f"{USER}/published.json"
RENDERED = "front/src/penguin_front/docs_pages"
HELP_MODULE = "wizard/src/help/screen-help-texts.js"
DOCS_LINKS = "wizard/src/docs-links.js"          # optional until the help icon's unit lands
SCENE = "wizard/tests_browser/docs_scene.py"      # optional until the pictures' unit lands
ERROR_REPORT = "contracts/error-report.md"
RELAY_ERRORS = "delivery/relay/penguin_delivery_relay/errors.py"
OUTAGE_MODEL = "wizard/src/outage-model.js"
PRINTER_MODEL = "wizard/src/printer-model.js"
MODEL_FAMILIES = "delivery/relay/penguin_delivery_relay/model_families.py"
INDEX_HTML = "wizard/src/index.html"

#: The pages the rules name by id.
ERRORS_PAGE, STATUS_PAGE, LIMITS_PAGE = "errors", "printer-status", "limits"

#: Every place the product writes a sentence or a name a user reads (rules 2 and 3), read where
#: it lives: each file is required (a rename fails the check, naming it), each glob may match
#: any number. The wizard's index.html is read for its visible text and its labels.
SENTENCE_FILES = [
    "wizard/src/sentences.js",
    "wizard/src/browser-check.js",
    "wizard/src/service-words.js",
    "wizard/src/geometry/errors.js",
    "wizard/src/preview/preview-errors.js",
    "wizard/src/panel/steps.js",
    INDEX_HTML,
    "front/src/penguin_front/plain_pages.py",
    "front/src/penguin_front/errors.py",
    "slice/src/penguin_slice/errors.py",
    RELAY_ERRORS,
    "delivery/relay/penguin_delivery_relay/pause_warnings.py",
    "delivery/connector/penguin_delivery_connector/telling.py",
    "delivery/connector/penguin_delivery_connector/connection_check.py",
    "delivery/connector/penguin_delivery_connector/__main__.py",
    "delivery/connector/penguin_delivery_connector/run_loop.py",
    "delivery/connector/connector.py",
    ERROR_REPORT,
    "contracts/wizard-front-server.md",
]
SENTENCE_GLOBS = [
    ("wizard/src", "*-sentences.js"),
    ("wizard/src", "errors.js"),
    ("wizard/src", "*-errors.js"),
    ("onshape/src", "*.js"),
    ("contracts/examples", "*.json"),
]


def _constant(name):
    """The regular expression that reads a constant's value: `NAME = 7_200`, `export const NAME
    = 50 * 1024 * 1024;`, and the chained `OTHER = NAME = 20`."""
    return (r"(?m)^(?:export\s+const\s+)?(?:[A-Z][A-Z0-9_]*\s*=\s*)*" + name +
            r"\s*=\s*([0-9][0-9_]*(?:\.[0-9]+)?(?:\s*\*\s*[0-9][0-9_]*(?:\.[0-9]+)?)*)")


#: Rule 6: each figure key of the limits page, the file and the expression that read its
#: constant, what the constant is divided by to give the page's figure, and the page's unit.
FIGURES = {
    "max_instances": ("wizard/src/geometry/constants.js", _constant("MAX_INSTANCES"), 1, ""),
    "max_parts": ("wizard/src/geometry/constants.js", _constant("MAX_PARTS"), 1, ""),
    "part_bytes": ("wizard/src/geometry/constants.js", _constant("MAX_PART_BYTES"), 1048576, "MB"),
    "sliced_file_bytes": ("front/src/penguin_front/sliced.py", _constant("MAX_SLICED_FILE_BYTES"),
                          1048576, "MB"),
    "sliced_file_kept_h": ("wizard/src/page-constants.js", _constant("SLICED_FILE_KEEP_S"), 3600,
                           "hours"),
    "filaments_max": ("wizard/src/config/filaments/filament-model.js", _constant("FILAMENTS_MAX"),
                      1, ""),
    "profiles_max": ("front/src/penguin_front/configuration_formats.py", _constant("MAX_PROFILES"),
                     1, ""),
    "name_chars": ("front/src/penguin_front/configuration_formats.py", _constant("MAX_NAME_CHARS"),
                   1, "characters"),
    "nozzles_max": ("wizard/src/config/printers/printers-model.js", _constant("NOZZLES_MAX"), 1, ""),
    "printers_per_connector": ("delivery/relay/penguin_delivery_relay/printer_records.py",
                               _constant("MAX_PRINTERS"), 1, ""),
    "connectors_max": ("delivery/relay/penguin_delivery_relay/printer_records.py",
                       _constant("MAX_CONNECTORS"), 1, ""),
    "history_kept": ("front/src/penguin_front/configuration_history.py", _constant("KEPT_ENTRIES"),
                     1, ""),
    "news_window_h": ("wizard/src/page-constants.js", _constant("NEWS_WINDOW_H"), 1, "hours"),
    "part_wait_h": ("wizard/src/storage.js", _constant("PLATE_UNUSED_H"), 1, "hours"),
    "upload_s": ("wizard/src/page-constants.js", _constant("UPLOAD_ATTEMPT_TIMEOUT_S"), 1,
                 "seconds"),
    "slice_s": ("slice/src/penguin_slice/limits.py", _constant("PLATE_SLICE_TIMEOUT_S"), 1,
                "seconds"),
    "slices_running": ("slice/src/penguin_slice/limits.py", _constant("DEFAULT_MAX_RUNNING"), 1, ""),
    "slices_waiting": ("slice/src/penguin_slice/limits.py", _constant("DEFAULT_MAX_WAITING"), 1, ""),
    "quiet_print_h": ("delivery/relay/penguin_delivery_relay/deliveries.py",
                      _constant("OUTCOME_UNKNOWN_AFTER_SECONDS"), 3600, "hours"),
    "sign_in_days": ("front/src/penguin_front/cookie.py", _constant("COOKIE_LIFETIME_S"), 86400,
                     "days"),
}

HELP_TITLE_MAX, HELP_WORDS_MAX, HELP_BLOCKS_MAX = 40, 140, 4
DOCUMENTATION_RANGES = [ipaddress.ip_network(n)
                        for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
OTHERS = ("Orca Slicer:", "The printer says:")

# ---- the tree read, with plantings laid over it ----------------------------------------------


class Fault(NamedTuple):
    file: str
    line: int
    rule: str
    what: str

    def __str__(self):
        return f"{self.file}:{self.line}: {self.rule}: {self.what}"


class Tree:
    """The repository's files as the check reads them: `planted` maps a path to the text that
    stands for it, or None for a file taken away (the self-test's plantings)."""

    def __init__(self, root, planted=None):
        self.root, self.planted = Path(root), dict(planted or {})

    def text(self, rel):
        if rel in self.planted:
            if self.planted[rel] is None:
                raise FileNotFoundError(rel)
            return self.planted[rel]
        return (self.root / rel).read_text(encoding="utf-8")

    def has(self, rel):
        if rel in self.planted:
            return self.planted[rel] is not None
        return (self.root / rel).is_file()

    def files(self, folder, pattern, recursive=False):
        base = self.root / folder
        found = set()
        if base.is_dir():
            for path in (base.rglob(pattern) if recursive else base.glob(pattern)):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())
        for rel, text in self.planted.items():
            parent, name = rel.rsplit("/", 1)
            inside = parent == folder or (recursive and parent.startswith(folder + "/"))
            if inside and fnmatch.fnmatch(name, pattern):
                (found.add if text is not None else found.discard)(rel)
        return sorted(found)


def _json(tree, rel, faults, rule):
    try:
        return json.loads(tree.text(rel))
    except FileNotFoundError:
        faults.append(Fault(rel, 1, rule, "the file is missing"))
    except ValueError as error:
        faults.append(Fault(rel, getattr(error, "lineno", 1), rule, f"not JSON: {error}"))
    return None


def _line(text, index):
    return text.count("\n", 0, index) + 1


# ---- the Markdown sources, read without the renderer ------------------------------------------

LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
COMMENT_LINE_RE = re.compile(r"^\s*<!--(.*?)-->\s*$")
COVERS_RE = re.compile(r"^\s*covers:\s*(\S+)((?:\s+\S+)*)\s*$")
FIGURE_MARK_RE = re.compile(r"<!--\s*figure:\s*([A-Za-z0-9_.-]+)\s*-->")
CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1", re.DOTALL)
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
TARGET_RE = re.compile(r"\]\(([^)\s]*)\)")
AUTOLINK_RE = re.compile(r"<https?://[^>\s]*>")
LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]*)\)")
QUOTE_RE = re.compile(r'"([^"]+)"')
CURLY_RE = re.compile(r"[“”]")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)
SENTENCE_END_RE = re.compile(r"[.!?](?:\s|$)")
IPV4_RE = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
# The bare "beside it" of check_user_words.py's placing words is short enough to hold in an
# error report's one sentence, but a page says "the round handle beside it" or "a click beside
# it" of a screen's parts. The rule is only that the printer connector's computer is never placed
# by its distance, so on a page "beside it" is a fault only in a sentence that names a computer or
# the printer connector. Every other placing word ("computer beside", "near the printer", ...) is
# a fault wherever it stands.
BESIDE_IT_RE = re.compile(r"beside\s+it", re.IGNORECASE)
ABOUT_THE_COMPUTER_RE = re.compile(r"\b(?:computers?|printer\s+connectors?)\b", re.IGNORECASE)
# Where a sentence of prose begins or ends: a stop, a colon or a semicolon before a space, a blank
# line, or a list item's start.
# GROUP_RE's look-behind takes one space after "Onshape"; a page wraps its lines and indents a list
# item's next line, so "Onshape" may end one line and "group" begin the next after spaces.
ONSHAPE_BEFORE_RE = re.compile(r"\bOnshape\s+$", re.IGNORECASE)
SENTENCE_BREAK_RE = re.compile(r"[.!?:;](?=\s|$)|\n\s*\n|\n\s*(?:[-*+]|\d+\.)\s")


class Block(NamedTuple):
    line: int        # the source's line where the block starts
    kind: str        # heading, para, item or row
    text: str        # its lines, joined by "\n"


class Source(NamedTuple):
    rel: str
    id: str
    text: str
    blocks: list
    marks: list      # (line, kind, [names])
    screens: list    # a help text's screen keys
    body_line: int   # a help text's first line after its front matter


def _blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


def _mask(text, *patterns):
    for pattern in patterns:
        text = pattern.sub(_blank, text)
    return text


def parse_source(rel, text, is_help=False):
    lines = text.split("\n")
    start, screens = 0, []
    if is_help and lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for field in lines[1:i]:
                    key, _, value = field.partition(":")
                    if key.strip() == "screens":
                        screens = value.split()
                start = i + 1
                break
    blocks, marks, current, fence = [], [], None, None

    def close():
        nonlocal current
        if current is not None:
            blocks.append(Block(*current))
            current = None

    for i in range(start, len(lines)):
        line, number = lines[i], i + 1
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            continue
        opening = FENCE_RE.match(line)
        if opening:
            close()
            fence = opening.group(1)
            continue
        if not stripped:
            close()
            continue
        comment = COMMENT_LINE_RE.match(line)
        if comment:
            close()
            covers = COVERS_RE.match(comment.group(1))
            if covers:
                marks.append((number, covers.group(1), covers.group(2).split()))
            continue
        if stripped.startswith("#"):
            close()
            blocks.append(Block(number, "heading", line))
            continue
        if stripped.startswith("|"):
            close()
            if not re.fullmatch(r"\|[\s:|-]*\|?", stripped):
                blocks.append(Block(number, "row", line))
            continue
        if LIST_ITEM_RE.match(line):
            close()
            current = [number, "item", line]
            continue
        if current is None:
            current = [number, "para", line]
        else:
            current[2] += "\n" + line
    close()
    return Source(rel, Path(rel).stem, text, blocks, marks, screens, start + 1)


def _prose(block):
    """A block's text with what no rule reads blanked out: comments, code spans, link targets
    and bare https addresses."""
    return _mask(block.text, COMMENT_RE, CODE_SPAN_RE, AUTOLINK_RE, TARGET_RE)


def _quotes(prose):
    """(start, end, text, others) of each straight double quote of a block's prose: `others` when
    it follows "Orca Slicer:" or "The printer says:" in its sentence."""
    found = []
    for match in QUOTE_RE.finditer(prose):
        before = prose[:match.start()]
        at = max(before.rfind(word) for word in OTHERS)
        others = False
        if at >= 0:
            between = QUOTE_RE.sub(" ", before[at:])
            others = not re.search(r"[.!?]\s", between)
        found.append((match.start(), match.end(), match.group(1), others))
    return found


# ---- the product's sentences and names (rules 2 and 3) ----------------------------------------

PLACEHOLDER = r"(?:(?![.!?](?:\s|$)).){1,60}"
TOKEN_RE = re.compile(r"\$?\{[^{}]{0,80}\}|<[^<>]{1,80}>|\[([^\[\]]*)\]")
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9{<\[])")


def normalize(text):
    text = text.replace("\u00a0", " ").replace("’", "'").replace("‘", "'").replace("**", "")
    return " ".join(text.split())


def _pattern(text):
    """(regular expression, literal words outside optional parts, every literal word) of a
    sentence with its placeholders, or None for a plain string."""
    parts, plain, every, holes = [], [], [], False
    position = 0
    for match in TOKEN_RE.finditer(text):
        inner = match.group(1)
        if inner is not None and "|" not in inner and "{" not in inner:
            continue                                  # a bracket of the sentence itself
        literal = text[position:match.start()]
        parts.append(re.escape(literal))
        plain += WORD_RE.findall(literal)
        every += WORD_RE.findall(literal)
        if inner is None:
            parts.append(PLACEHOLDER)
        else:
            choices = []
            for choice in inner.split("|"):
                sub = _pattern(choice)
                choices.append(sub[0] if sub else re.escape(choice))
                every += WORD_RE.findall(TOKEN_RE.sub(" ", choice))
            parts.append("(?:" + "|".join(choices) + ")" + ("?" if len(choices) == 1 else ""))
        holes = True
        position = match.end()
    if not holes:
        return None
    literal = text[position:]
    parts.append(re.escape(literal))
    plain += WORD_RE.findall(literal)
    every += WORD_RE.findall(literal)
    return "".join(parts), plain, every


class Sentences:
    """Every sentence (or name) the product shows, for matching a quote: plain strings in a set,
    sentences with placeholders in buckets by their longest literal word."""

    def __init__(self, min_words, split):
        self.min_words, self.split = min_words, split
        self.exact, self.buckets, self.loose = {}, defaultdict(list), []

    def add(self, literal, where):
        text = normalize(literal)
        if not text:
            return
        variants = [text]
        if self.split:
            pieces = SPLIT_RE.split(text)
            variants += [" ".join(pieces[i:j]) for i in range(len(pieces))
                         for j in range(i + 1, len(pieces) + 1) if (i, j) != (0, len(pieces))]
        for variant in variants:
            pattern = _pattern(variant)
            if pattern is None:
                if len(WORD_RE.findall(variant)) >= self.min_words:
                    self.exact.setdefault(variant, where)
                continue
            regex, plain, every = pattern
            if len(every) < self.min_words or not plain:
                continue
            entry = [regex, None, variant, where]
            key = max(plain, key=len).lower()
            self.buckets[key].append(entry)

    def _candidates(self, quote):
        for word in {w.lower() for w in WORD_RE.findall(quote)}:
            yield from self.buckets.get(word, ())

    def match(self, quote):
        if quote in self.exact:
            return True
        for entry in self._candidates(quote):
            if entry[1] is None:
                entry[1] = re.compile(entry[0])
            if entry[1].fullmatch(quote):
                return True
        return False

    def nearest(self, quote):
        """The product's sentence most like a quote that matched none, with where it is."""
        best, best_ratio = None, 0.6
        words = {w.lower() for w in WORD_RE.findall(quote)}
        pool = [(t, w) for t, w in self.exact.items()
                if words & {x.lower() for x in WORD_RE.findall(t)}]
        pool += [(e[2], e[3]) for e in self._candidates(quote)]
        for text, where in pool[:4000]:
            ratio = SequenceMatcher(None, quote, text).ratio()
            if ratio > best_ratio:
                best, best_ratio = (text, where), ratio
        return best


def _js_literals(text):
    return _WORDS._literals(".js", text)


def _py_literals(text):
    return _WORDS._literals(".py", text)


def _json_sentences(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("message", "remedy", "hint") and isinstance(item, str):
                yield item
            else:
                yield from _json_sentences(item)
    elif isinstance(value, list):
        for item in value:
            yield from _json_sentences(item)


HTML_TEXT_RE = re.compile(r">([^<>]+)<")
HTML_LABEL_RE = re.compile(r"""\b(?:title|aria-label|placeholder|value|alt)="([^"]*)\"""")
MD_QUOTE_RE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')


def _texts_of(rel, text):
    """(line, text) of each sentence or name a product file holds."""
    if rel.endswith(".js"):
        return list(_js_literals(text))
    if rel.endswith(".py"):
        return list(_py_literals(text))
    if rel.endswith(".json"):
        try:
            return [(1, s) for s in _json_sentences(json.loads(text))]
        except ValueError:
            return []
    if rel.endswith(".html"):
        found = []
        for regex in (HTML_TEXT_RE, HTML_LABEL_RE):
            for match in regex.finditer(text):
                value = html.unescape(match.group(1)).strip()
                if value:
                    found.append((_line(text, match.start()), value))
        return found
    return [(_line(text, m.start()), (m.group(1) or m.group(2)).replace("`", ""))
            for m in MD_QUOTE_RE.finditer(text)]


def product_texts(tree, faults):
    """The sentences (three literal words or more, split into sentences) and the names (one word
    or more) of every place the product writes text a user reads."""
    sentences, names = Sentences(3, True), Sentences(1, False)
    files = list(SENTENCE_FILES)
    for rel in SENTENCE_FILES:
        if not tree.has(rel):
            faults.append(Fault(rel, 1, "sources", "the check reads the product's sentences from "
                                "this file, which is gone: change SENTENCE_FILES in "
                                "contracts/scripts/check_docs.py to where they live now"))
            files.remove(rel)
    for folder, pattern in SENTENCE_GLOBS:
        files += [rel for rel in tree.files(folder, pattern, recursive=True) if rel not in files]
    for rel in files:
        text = tree.text(rel)
        for line, literal in _texts_of(rel, text):
            where = f"{rel}:{line}"
            sentences.add(literal, where)
            names.add(literal, where)
    return sentences, names


# ---- the rendered pages -----------------------------------------------------------------------

ID_RE = re.compile(r'\sid="([^"]+)"')
A_HREF_RE = re.compile(r'<a\s[^>]*?href="([^"]*)"')
LINK_HREF_RE = re.compile(r'<link\s[^>]*?href="([^"]*)"')
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.DOTALL)
H2_RE = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>', re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
PAGE_HREF_RE = re.compile(r"/docs(?:/([a-z0-9]+(?:-[a-z0-9]+)*))?(?:#([A-Za-z0-9_-]+))?")


class Rendered(NamedTuple):
    rel: str
    ids: set
    links: list      # (line, href, where): where is "nav", "next" or "body"
    h1: str
    headings: dict   # an h2's text: its id


def parse_rendered(rel, text):
    links = []
    for match in A_HREF_RE.finditer(text):
        start = text.rfind("\n", 0, match.start()) + 1
        line_text = text[start:text.find("\n", match.start())]
        where = ("nav" if 'class="docs-nav"' in line_text else
                 "next" if 'class="docs-next"' in line_text else "body")
        links.append((_line(text, match.start()), html.unescape(match.group(1)), where))
    h1 = H1_RE.search(text)
    headings = {html.unescape(TAG_RE.sub("", m.group(2))).strip(): m.group(1)
                for m in H2_RE.finditer(text)}
    return Rendered(rel, {html.unescape(i) for i in ID_RE.findall(text)}, links,
                    html.unescape(TAG_RE.sub("", h1.group(1))).strip() if h1 else "", headings)


# ---- the run ----------------------------------------------------------------------------------


class Docs:
    """Everything the rules read, once a run."""

    def __init__(self, tree, faults):
        self.tree = tree
        self.order = _json(tree, ORDER, faults, "order") or {}
        self.redirects = _json(tree, REDIRECTS, faults, "links") or {}
        self.published = _json(tree, PUBLISHED, faults, "links") or {}
        self.pages = {Path(rel).stem: parse_source(rel, tree.text(rel))
                      for rel in tree.files(PAGES, "*.md")}
        self.helps = {Path(rel).stem: parse_source(rel, tree.text(rel), is_help=True)
                      for rel in tree.files(HELP, "*.md")}
        self.rendered = {Path(rel).stem: parse_rendered(rel, tree.text(rel))
                         for rel in tree.files(RENDERED, "*.html")}
        self.how_to = list(self.order.get("how_to", []))
        self.reference = [p for group in self.order.get("reference", [])
                          for p in group.get("pages", [])]
        #: Pages that no page's navigation and no other page links to, for whoever is given
        #: the address.
        self.unlinked = list(self.order.get("unlinked", []))
        self.not_found = self.order.get("not_found", "not-found")
        self.contents = self.order.get("contents", "index")
        self.glossary = self.order.get("glossary", "glossary")

    def page_rel(self, page):
        return self.pages[page].rel if page in self.pages else f"{PAGES}/{page}.md"

    def where_in_source(self, page, needles):
        """The line of a page's source that holds the first of `needles` found, else 1."""
        source = self.pages.get(page)
        if source is None:
            return 1
        for needle in needles:
            at = source.text.find(needle)
            if at >= 0:
                return _line(source.text, at)
        return 1

    def resolve(self, href):
        """None when an address resolves, else what is wrong with it, in plain words."""
        if href.startswith("https://"):
            return None
        if href.startswith("http://"):
            return f"{href} is an http:// link: write https://"
        if href.startswith("/docs/assets/"):
            return None
        if href in ("/", "/app"):      # the site's bar: the landing page and the app
            return None
        match = PAGE_HREF_RE.fullmatch(href)
        if not match:
            return (f"{href} is not a documentation page or an https:// address: link a page "
                    "as [label](<page>.md#<anchor>), never a file")
        page, anchor = match.group(1) or self.contents, match.group(2)
        if match.group(1) == self.contents:
            return f"{href}: the contents page is /docs, never /docs/{self.contents}"
        if page == self.not_found:
            return f"{href}: the missing-page page is never linked"
        if page not in self.rendered:
            return f"{href}: there is no documentation page {page}"
        if anchor and anchor not in self.rendered[page].ids:
            return (f"{href}: the page {page} has no heading with the anchor {anchor}: keep the "
                    "heading, link the page's top, or render the page again")
        return None


def _address_href(address, contents):
    page, _, anchor = address.partition("#")
    base = "/docs" if page in ("", contents) else f"/docs/{page}"
    return base + (f"#{anchor}" if anchor else "")


def rule_words(docs, faults):
    checks = [
        (NEVER_USED_RE,
         'is a word the documentation never uses: the reader is "you", the others are "other '
         'users"'),
        (CONTRACTION_RE, 'is a contraction: write it out ("cannot", "it is")'),
        (RETIRED_PHRASES_RE, 'is a retired phrase: say "the computer running the printer '
         'connector", and never send the reader to an administrator or a team'),
        (NOT_THE_CONNECTORS_WORDS_RE, "places the printer connector's computer by its distance: "
         'say "on the same network as the printer"'),
        (GROUP_RE, 'stands alone: write "Onshape group"'),
    ]
    for source in list(docs.pages.values()) + list(docs.helps.values()):
        for block in source.blocks:
            prose = _prose(block)
            for start, end, _text, others in _quotes(prose):
                if others:
                    prose = prose[:start] + re.sub(r"[^\n]", " ", prose[start:end]) + prose[end:]
            for regex, what in checks:
                for hit in regex.finditer(prose):
                    if (regex is NOT_THE_CONNECTORS_WORDS_RE
                            and BESIDE_IT_RE.fullmatch(hit.group(0))
                            and not ABOUT_THE_COMPUTER_RE.search(_sentence_at(prose, hit))):
                        continue
                    if regex is GROUP_RE and ONSHAPE_BEFORE_RE.search(prose, 0, hit.start()):
                        continue      # "Onshape" at a line's end, "group" on the next
                    faults.append(Fault(source.rel, block.line + prose.count("\n", 0, hit.start()),
                                        "words", f'"{" ".join(hit.group(0).split())}" {what}'))
            for hit in CURLY_RE.finditer(prose):
                faults.append(Fault(source.rel, block.line + prose.count("\n", 0, hit.start()),
                                    "words", "a typographic quotation mark: quote the product's "
                                    'sentences in straight double quotes (")'))
        _addresses(source.rel, source.text, faults, "words")


def _sentence_at(prose, hit):
    """The sentence of `prose` that holds `hit`, from the break before it to the break after."""
    start = 0
    for brk in SENTENCE_BREAK_RE.finditer(prose, 0, hit.start()):
        start = brk.end()
    after = SENTENCE_BREAK_RE.search(prose, hit.end())
    return prose[start:after.start() if after else len(prose)]


def _addresses(rel, text, faults, rule):
    for hit in IPV4_RE.finditer(text):
        if any(int(part) > 255 for part in hit.groups()):
            continue
        if any(len(part) > 1 and part.startswith("0") for part in hit.groups()):
            continue      # a version such as firmware 01.08.03.00, never an address
        address = ipaddress.ip_address(hit.group(0))
        if not any(address in network for network in DOCUMENTATION_RANGES):
            faults.append(Fault(rel, _line(text, hit.start()), rule,
                                f"the IP address {hit.group(0)} is not in a range set aside for "
                                "documentation: use one of 192.0.2.0/24, 198.51.100.0/24 or "
                                "203.0.113.0/24"))


def _undo_markdown(text):
    return re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", text)


def rule_quotes_and_bold(docs, sentences, names, faults):
    for source in list(docs.pages.values()) + list(docs.helps.values()):
        for block in source.blocks:
            prose = _prose(block)
            for start, _end, text, others in _quotes(prose):
                if others:
                    continue
                quote = normalize(_undo_markdown(text))
                if sentences.match(quote):
                    continue
                near = sentences.nearest(quote)
                hint = (f'; the nearest the product shows is "{near[0]}" ({near[1]})'
                        if near else "")
                faults.append(Fault(
                    source.rel, block.line + prose.count("\n", 0, start), "quotes",
                    f'"{quote}" is not a sentence PenguinSlicer shows: copy it exactly as the code '
                    "writes it, quote one piece of a sentence the code builds, or say it without "
                    f"quotation marks{hint}"))
            for match in BOLD_RE.finditer(prose):
                name = normalize(_undo_markdown(match.group(1)))
                if names.match(name):
                    continue
                faults.append(Fault(
                    source.rel, block.line + prose.count("\n", 0, match.start()), "bold",
                    f'"{name}" is in bold but is no name the product shows: write a control, step '
                    "or screen name exactly as the wizard shows it, or drop the bold"))


def rule_links(docs, faults):
    for page, source in docs.pages.items():
        if page not in docs.rendered:
            faults.append(Fault(source.rel, 1, "links", f"{RENDERED}/{page}.html is missing: run "
                                "make -C docs/user render"))
    for page, rendered in docs.rendered.items():
        if page not in docs.pages:
            faults.append(Fault(rendered.rel, 1, "links", f"the page has no source "
                                f"{PAGES}/{page}.md: run make -C docs/user render"))
            continue
        text = docs.tree.text(rendered.rel)
        for href in LINK_HREF_RE.findall(text):
            if not href.startswith("/docs/assets/"):
                faults.append(Fault(docs.page_rel(page), 1, "links",
                                    f"the page links the stylesheet {href}, not under /docs/assets/: "
                                    "render it again"))
        for _line_no, href, _where in rendered.links:
            wrong = docs.resolve(href)
            if wrong:
                target = href.removeprefix("/docs/").replace("#", ".md#", 1)
                needles = [f"({target})", f"({target}.md)", f"({href})", href]
                faults.append(Fault(docs.page_rel(page), docs.where_in_source(page, needles),
                                    "links", wrong))
    if docs.tree.has(HELP_MODULE):
        module = _help_module(docs, faults)
        for help_id, entry in (module or {}).items():
            href = (entry.get("link") or {}).get("href", "")
            wrong = docs.resolve(href) if href.startswith("/docs") else (
                f"{href or 'nothing'} is not a /docs/ address: the last line links a "
                "documentation page as [Read more: <title>](<page>.md#<anchor>)")
            if wrong:
                source = docs.helps.get(help_id)
                rel = source.rel if source else HELP_MODULE
                faults.append(Fault(rel, _last_line(source.text) if source else 1, "links", wrong))
    if docs.tree.has(DOCS_LINKS):
        text = docs.tree.text(DOCS_LINKS)
        for line, literal in _js_literals(text):
            if literal.startswith(("/", "http")):
                wrong = docs.resolve(literal) if literal.startswith(("/docs", "http")) else (
                    f"{literal} is not a /docs address")
                if wrong:
                    faults.append(Fault(DOCS_LINKS, line, "links", wrong))
    rows = {row.get("from"): row.get("to") for row in docs.redirects.get("docs", [])}
    for address in docs.published.get("addresses", []):
        final, seen = address, set()
        while final not in seen:
            seen.add(final)
            page, _, anchor = final.partition("#")
            if final in rows:
                final = rows[final]
            elif page in rows and "#" not in rows[page]:
                final = rows[page] + (f"#{anchor}" if anchor else "")
            else:
                break
        wrong = docs.resolve(_address_href(final, docs.contents))
        if wrong:
            page = address.partition("#")[0]
            rel = docs.page_rel(page) if page in docs.pages else PUBLISHED
            heading = address.partition("#")[2]
            faults.append(Fault(rel, 1, "links", f"{address} was linked from the wizard or a help "
                                f"text and no longer resolves ({wrong}): keep the heading "
                                f"{heading or 'and page'}, or add a row to {REDIRECTS} under docs"))
    for row in docs.redirects.get("guides", []):
        target = row.get("to", "")
        for anchor in row.get("anchors", []):
            page = target.removeprefix("/docs/").partition("#")[0]
            wrong = docs.resolve(f"{target.partition('#')[0]}#{anchor}")
            if wrong:
                faults.append(Fault(docs.page_rel(page), 1, "links",
                                    f"{row.get('from')} redirects here and old links use the anchor "
                                    f"{anchor}: keep the heading that makes it ({wrong})"))


def _last_line(text):
    lines = text.rstrip("\n").split("\n")
    return len(lines)


def _help_module(docs, faults):
    text = docs.tree.text(HELP_MODULE)
    try:
        start = text.index("Object.freeze(") + len("Object.freeze(")
        return json.loads(text[start:text.rindex(");")])
    except ValueError:
        faults.append(Fault(HELP_MODULE, 1, "help", "the help texts' module cannot be read: run "
                            "make -C docs/user render"))
        return None


def _contract_codes(tree, faults):
    """(every code the contract and the relay's table name, the codes a user can act on and
    sees, the codes of the service's kind)."""
    try:
        text = tree.text(ERROR_REPORT)
        section = _WORDS.section(text, "## Every code and its kind")
    except (FileNotFoundError, ValueError):
        faults.append(Fault(ERROR_REPORT, 1, "coverage", 'the check reads "## Every code and its '
                            'kind" here, which is gone'))
        return set(), set(), set()
    kind_of = _WORDS.kinds(text)
    notes, named, later = {}, set(), False
    for row in section.splitlines():
        if row.startswith("### "):
            later = row.startswith("### To be built")
            continue
        if later:
            continue
        named.update(CODE_RE.findall(row))
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) >= 3 and CODE_RE.search(cells[0]):
            for code in CODE_RE.findall(cells[0]):
                notes[code] = cells[2]
    try:
        tree_ = ast.parse(tree.text(RELAY_ERRORS))
        for node in tree_.body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
                    and node.targets[0].id == "CODES" and isinstance(node.value, ast.Dict):
                named.update(ast.literal_eval(k) for k in node.value.keys)
    except (FileNotFoundError, SyntaxError):
        faults.append(Fault(RELAY_ERRORS, 1, "coverage", "the check reads printer delivery's codes "
                            "(CODES) here, which are gone"))
    every = named | set(kind_of)
    service = {c for c in every if _WORDS._kind(kind_of, c) == "service"}
    shown = {c for c in every if _WORDS._kind(kind_of, c) == "user"
             and not notes.get(c, "").startswith(("Never shown", "Nothing:"))}
    return every, shown, service


def _js_list(tree, rel, pattern, faults, what):
    try:
        match = re.search(pattern, tree.text(rel), re.DOTALL)
    except FileNotFoundError:
        match = None
    if not match:
        faults.append(Fault(rel, 1, "coverage", f"the check reads {what} here, which is gone: "
                            "change contracts/scripts/check_docs.py to where it lives now"))
        return []
    return re.findall(r"""['"]?([a-z_]+)['"]?\s*(?=[,:\]}]|$)""", match.group(1).strip())


def rule_coverage(docs, faults):
    every, shown, _service = _contract_codes(docs.tree, faults)
    cases = _js_list(docs.tree, OUTAGE_MODEL, r"export const CASES = \[(.*?)\]", faults, "CASES")
    restart = _js_list(docs.tree, OUTAGE_MODEL, r"export const NEEDS_RESTART = ('[a-z_]+')",
                       faults, "NEEDS_RESTART")
    states = _js_list(docs.tree, PRINTER_MODEL, r"PRINTER_STATES = new Set\(\[(.*?)\]\)", faults,
                      "PRINTER_STATES")
    before = _js_list(docs.tree, PRINTER_MODEL, r"OF_BEFORE = \{(.*?)\}", faults, "OF_BEFORE")
    before = before[0::2]                       # its keys, not the states they are read as
    standings = []
    try:
        for node in ast.parse(docs.tree.text(MODEL_FAMILIES)).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
                    and node.targets[0].id == "STANDINGS":
                standings = list(ast.literal_eval(node.value))
    except (FileNotFoundError, SyntaxError):
        pass
    if not standings:
        faults.append(Fault(MODEL_FAMILIES, 1, "coverage", "the check reads STANDINGS here, which "
                            "is gone"))
    screens = {key: help_id for help_id, source in sorted(docs.helps.items())
               for key in source.screens}
    valid = {"codes": every, "cases": set(cases) | set(restart),
             "states": set(states) - set(before), "standings": set(standings),
             "screens": set(screens), "service-codes": set()}
    required = {ERRORS_PAGE: {"codes": shown, "cases": valid["cases"],
                              "standings": valid["standings"]},
                STATUS_PAGE: {"states": valid["states"]}}
    covered = defaultdict(lambda: defaultdict(set))
    last_line = defaultdict(lambda: 1)
    screens_covered = set()
    for page, source in docs.pages.items():
        for line, kind, names in source.marks:
            last_line[(page, kind)] = line
            if kind not in valid:
                faults.append(Fault(source.rel, line, "coverage", f"{kind} is no kind of coverage "
                                    f"mark: one of {', '.join(sorted(valid))}"))
                continue
            if kind == "screens" and page not in docs.reference:
                faults.append(Fault(source.rel, line, "coverage", "a screens mark belongs under the "
                                    "section of a reference page that covers the screen"))
            for name in names:
                if name not in valid[kind]:
                    why = (" (a state only a front server of before sends: the page shows it as "
                           "another)" if kind == "states" and name in before else "")
                    faults.append(Fault(source.rel, line, "coverage",
                                        f"{name} is not one of the product's {kind}{why}: check "
                                        "the spelling, or drop it"))
            covered[page][kind].update(names)
            covered[page][kind].add("") if kind == "service-codes" else None
            if kind == "screens" and page in docs.reference:
                screens_covered.update(names)
    for page, kinds in required.items():
        rel = docs.page_rel(page)
        for kind, names in kinds.items():
            missing = sorted(names - covered[page][kind])
            if missing:
                faults.append(Fault(rel, last_line[(page, kind)], "coverage",
                                    f"no coverage mark names these {kind} ({len(missing)}): "
                                    f"{' '.join(missing)}: describe each where the reader meets it "
                                    f"and name it in that section's <!-- covers: {kind} ... --> "
                                    "line"))
    if "" not in covered[ERRORS_PAGE]["service-codes"]:
        faults.append(Fault(docs.page_rel(ERRORS_PAGE), 1, "coverage", "no <!-- covers: "
                            "service-codes --> mark: put it under the section on \"Something went "
                            "wrong inside PenguinSlicer.\""))
    for key in sorted(set(screens) - screens_covered):
        help_id = screens[key]
        faults.append(Fault(docs.helps[help_id].rel, 2, "coverage",
                            f"no reference page marks the screen {key}: add <!-- covers: screens "
                            f"{key} --> under the section of the reference page that covers it"))


def _value(expression):
    result = 1.0
    for factor in expression.split("*"):
        result *= float(factor.strip().replace("_", ""))
    return result


def rule_figures(docs, faults):
    source = docs.pages.get(LIMITS_PAGE)
    if source is None:
        return
    seen = {}
    for number, line in enumerate(source.text.split("\n"), start=1):
        for match in FIGURE_MARK_RE.finditer(line):
            key = match.group(1)
            if key in seen:
                faults.append(Fault(source.rel, number, "figures", f"the figure {key} is on the "
                                    f"page twice (line {seen[key]}): keep one"))
            seen[key] = number
            if key not in FIGURES:
                faults.append(Fault(source.rel, number, "figures", f"{key} is no figure key: one of "
                                    f"{', '.join(sorted(FIGURES))}"))
                continue
            rel, regex, divisor, unit = FIGURES[key]
            try:
                found = re.search(regex, docs.tree.text(rel))
            except FileNotFoundError:
                found = None
            if not found:
                faults.append(Fault(source.rel, number, "figures", f"the figure {key} reads its "
                                    f"constant from {rel}, which no longer holds it: change FIGURES "
                                    "in contracts/scripts/check_docs.py"))
                continue
            want = round(_value(found.group(1)) / divisor, 6)
            cell = line[:match.start()].rsplit("|", 1)[-1]
            written = re.findall(r"[0-9][0-9,]*(?:\.[0-9]+)?", cell)
            have = float(written[-1].replace(",", "")) if written else None
            if have != want:
                shown = f"{want:g}" + (f" {unit}" if unit else "")
                faults.append(Fault(source.rel, number, "figures", f"the figure {key} is {shown} "
                                    f"in the code ({rel}), not {written[-1] if written else 'absent'}"
                                    f": write {shown} before its mark"))
    for key in sorted(set(FIGURES) - set(seen)):
        faults.append(Fault(source.rel, 1, "figures", f"the figure {key} is not on the page: give it "
                            f"a row, with <!-- figure: {key} --> after the figure"))


def _term_re(term):
    return re.compile(r"(?<![\w-])" + r"\s+".join(map(re.escape, term.split())) +
                      r"(?:s|es)?(?![\w-])", re.IGNORECASE)


def rule_glossary(docs, faults):
    terms = docs.order.get("glossary_terms", [])
    glossary = docs.pages.get(docs.glossary)
    if glossary is not None:
        headings = {b.text.strip().lstrip("#").strip() for b in glossary.blocks
                    if b.kind == "heading" and b.text.strip().startswith("## ")}
        for term in terms:
            if term not in headings:
                faults.append(Fault(glossary.rel, 1, "glossary", f'the term "{term}" has no section: '
                                    f"add a heading ## {term}"))
    rendered = docs.rendered.get(docs.glossary)
    anchors = rendered.headings if rendered else {}
    enforced = [(term, _term_re(term)) for term in docs.order.get("enforced_terms", [])]
    skip = {docs.glossary, docs.contents, docs.not_found}
    for page, source in docs.pages.items():
        if page in skip:
            continue
        first = {}
        for index, block in enumerate(source.blocks):
            if block.kind == "heading":
                continue
            text = _mask(block.text, COMMENT_RE, CODE_SPAN_RE)
            events = []
            for match in LINK_RE.finditer(text):
                if match.group(1):
                    continue
                target = match.group(3)
                if target.startswith(f"{docs.glossary}.md#"):
                    for term, regex in enforced:
                        if regex.search(match.group(2)):
                            events.append((match.start(), term, target.split("#", 1)[1]))
            masked = _mask(text, LINK_RE, BOLD_RE, QUOTE_RE, AUTOLINK_RE)
            for term, regex in enforced:
                for match in regex.finditer(masked):
                    events.append((match.start(), term, None))
            for position, term, anchor in sorted(events, key=lambda e: e[0]):
                if term not in first:
                    first[term] = (block.line + text.count("\n", 0, position), anchor)
        for term, (line, anchor) in first.items():
            want = anchors.get(term)
            if anchor is None:
                faults.append(Fault(source.rel, line, "glossary", f'the first use of "{term}" on this '
                                    f"page is not a link to the glossary: write [{term}]"
                                    f"({docs.glossary}.md#{want or '<its anchor>'})"))
            elif want and anchor != want:
                faults.append(Fault(source.rel, line, "glossary", f'"{term}" links the glossary at '
                                    f"#{anchor}: its section is #{want}"))


def rule_order(docs, faults):
    listed = [docs.contents, docs.not_found] + docs.how_to + docs.reference + docs.unlinked
    counts = defaultdict(int)
    for page in listed:
        counts[page] += 1
    for page in sorted(p for p, n in counts.items() if n > 1):
        faults.append(Fault(ORDER, 1, "order", f"{page} is named {counts[page]} times: name each "
                            "page once"))
    for page in sorted(set(listed) - set(docs.pages)):
        faults.append(Fault(ORDER, 1, "order", f"{page} has no source {PAGES}/{page}.md"))
    for page in sorted(set(docs.pages) - set(listed)):
        faults.append(Fault(docs.page_rel(page), 1, "order", f"{ORDER} does not name this page: add "
                            "it to how_to or to a group of reference"))
    for page, rendered in sorted(docs.rendered.items()):
        for _line_no, href, _where in rendered.links:
            match = PAGE_HREF_RE.fullmatch(href)
            if match and match.group(1) in docs.unlinked and match.group(1) != page:
                faults.append(Fault(docs.page_rel(page), 1, "order", f"links {match.group(1)}, "
                                    "which order.json names under unlinked: no page links it yet"))
    if docs.glossary not in docs.reference:
        faults.append(Fault(ORDER, 1, "order", f"the glossary {docs.glossary} is in no group of "
                            "reference"))
    contents = docs.rendered.get(docs.contents)
    if contents is not None:
        linked = defaultdict(int)
        for _line_no, href, where in contents.links:
            match = PAGE_HREF_RE.fullmatch(href)
            if where == "body" and match and match.group(1):
                linked[match.group(1)] += 1
        for page in docs.how_to + docs.reference:
            if linked[page] != 1:
                faults.append(Fault(docs.page_rel(docs.contents), 1, "order",
                                    f"the contents page links {page} {linked[page]} times: list "
                                    "every page once"))
    for number, page in enumerate(docs.how_to, start=1):
        rendered = docs.rendered.get(page)
        if rendered is None:
            continue
        if not rendered.h1.startswith(f"{number}. "):
            faults.append(Fault(docs.page_rel(page), 1, "order", f'the title reads "{rendered.h1}", '
                                f"not number {number}: render the page again"))
        want = [f"/docs/{docs.how_to[number]}"] if number < len(docs.how_to) else []
        nexts = [href for _l, href, where in rendered.links if where == "next"]
        if nexts != want:
            faults.append(Fault(docs.page_rel(page), 1, "order", f"the page's Next links "
                                f"{nexts or 'nothing'}, not {want or 'nothing'}: render the page "
                                "again"))
        later = set(docs.how_to[number:])
        for _line_no, href, where in rendered.links:
            match = PAGE_HREF_RE.fullmatch(href)
            if where == "body" and match and match.group(1) in later:
                target = match.group(1)
                faults.append(Fault(docs.page_rel(page),
                                    docs.where_in_source(page, [f"({target}.md"]), "order",
                                    f"a how-to page links only to earlier how-to pages, and "
                                    f"{target} comes later: say it without the link, or link a "
                                    "reference page"))


def _words_of(runs):
    return sum(len(next(iter(run.values())).split()) for run in runs)


def rule_help(docs, faults):
    module = _help_module(docs, faults) if docs.tree.has(HELP_MODULE) else None
    if module is None:
        if not docs.tree.has(HELP_MODULE):
            faults.append(Fault(HELP_MODULE, 1, "help", "the help texts' module is missing: run "
                                "make -C docs/user render"))
        return
    for help_id in sorted(set(module) - set(docs.helps)):
        faults.append(Fault(HELP_MODULE, 1, "help", f"the module holds {help_id}, which has no "
                            f"source {HELP}/{help_id}.md: run make -C docs/user render"))
    owner = {}
    for help_id, source in sorted(docs.helps.items()):
        if help_id not in module:
            faults.append(Fault(source.rel, 1, "help", "the help texts' module does not hold this "
                                "help text: run make -C docs/user render"))
            continue
        for key in source.screens:
            if key in owner:
                faults.append(Fault(source.rel, 2, "help", f"the screen {key} is also "
                                    f"{owner[key]}'s: each screen has one help text"))
            owner.setdefault(key, help_id)
        entry = module[help_id]
        title = entry.get("title", "")
        if len(title) > HELP_TITLE_MAX:
            faults.append(Fault(source.rel, source.body_line, "help", f"the title has {len(title)} "
                                f"characters: at most {HELP_TITLE_MAX}"))
        blocks = entry.get("blocks", [])
        if len(blocks) > HELP_BLOCKS_MAX:
            faults.append(Fault(source.rel, source.body_line, "help", f"the body has {len(blocks)} "
                                f"blocks: at most {HELP_BLOCKS_MAX}"))
        words = sum(_words_of(b["p"]) if "p" in b else sum(_words_of(i) for i in b.get("ul", []))
                    for b in blocks)
        if words > HELP_WORDS_MAX:
            faults.append(Fault(source.rel, source.body_line, "help", f"the body has {words} words: "
                                f"at most {HELP_WORDS_MAX}; cut it"))
        last = source.text.rstrip("\n").split("\n")[-1].strip()
        if not re.fullmatch(r"\[Read more: [^\]]+\]\([a-z0-9-]+\.md(?:#[A-Za-z0-9_-]+)?\)", last):
            faults.append(Fault(source.rel, _last_line(source.text), "help", "the last line is "
                                "the link [Read more: <page title>](<page>.md#<anchor>)"))
        if not entry.get("link", {}).get("href", "").startswith("/docs/"):
            faults.append(Fault(source.rel, _last_line(source.text), "help", "the link goes to a "
                                "/docs/ page"))


def rule_scene(docs, faults):
    if not docs.tree.has(SCENE):
        return
    text = docs.tree.text(SCENE)
    checks = [NEVER_USED_RE, CONTRACTION_RE, RETIRED_PHRASES_RE, NOT_THE_CONNECTORS_WORDS_RE]
    for line, literal in _py_literals(text):
        for regex in checks:
            hit = regex.search(literal)
            if hit:
                faults.append(Fault(SCENE, line, "scene", f'"{hit.group(0)}" in {literal[:60]!r} '
                                    "is a word no picture may show: use the scene's made-up words"))
        if not NAME_RE.fullmatch(literal) and GROUP_RE.search(literal):
            faults.append(Fault(SCENE, line, "scene", f'{literal[:60]!r} says "group" alone: write '
                                '"Onshape group"'))
    _addresses(SCENE, text, faults, "scene")


RULES = [rule_words, rule_links, rule_coverage, rule_figures, rule_glossary, rule_order,
         rule_help, rule_scene]


def _only_files(docs, only):
    files = set()
    for name in only:
        if name == "scene":
            files.add(SCENE)
        files.update({f"{PAGES}/{name}.md", f"{RENDERED}/{name}.html", f"{HELP}/{name}.md"})
    return files


def check(root=ROOT, only=None, planted=None):
    """Every fault of the tree at `root`, sorted; with `only`, those of the named sources (and
    any fault of the check's own sources). Raises ValueError for a name of `only` that is no
    page, help text or `scene`."""
    tree = Tree(root, planted)
    faults = []
    docs = Docs(tree, faults)
    if only:
        unknown = [n for n in only if n != "scene" and n not in docs.pages and n not in docs.helps]
        if unknown:
            raise ValueError(f"no documentation page or help text named {', '.join(unknown)}")
    sentences, names = product_texts(tree, faults)
    rule_quotes_and_bold(docs, sentences, names, faults)
    for rule in RULES:
        rule(docs, faults)
    if only:
        keep = _only_files(docs, only)
        faults = [f for f in faults if f.file in keep or f.rule == "sources"]
    return sorted(set(faults), key=lambda f: (f.file, f.line, f.rule, f.what))


# ---- the self-test ----------------------------------------------------------------------------

FS = f"{PAGES}/first-steps.md"
NS = f"{PAGES}/next-steps.md"
AS = f"{PAGES}/a-screen.md"
ER = f"{PAGES}/errors.md"
LI = f"{PAGES}/limits.md"
PS = f"{PAGES}/printer-status.md"
GL = f"{PAGES}/glossary.md"
IX = f"{PAGES}/index.md"
SP = f"{HELP}/step-parts.md"
CP = f"{HELP}/config-printers.md"
FSH = f"{RENDERED}/first-steps.html"
NSH = f"{RENDERED}/next-steps.html"
ASH = f"{RENDERED}/a-screen.html"
IXH = f"{RENDERED}/index.html"
GLH = f"{RENDERED}/glossary.html"
P1 = "configuration. When PenguinSlicer cannot reach it"     # a line of first-steps.md to plant on
A1 = "The list of printers shows every printer"              # a line of a-screen.md to plant on

#: Each planting: (name, [(file, text found once, its replacement; or None for a new file and
#: its text, or the text None to take the file away)], the (rule, file) of the fault the check
#: must find there, or None when the check must find nothing).
PLANTINGS = [
    # 1. words
    ("a banned word", [(FS, P1, "configuration. A student says that when PenguinSlicer cannot "
                                "reach it")], ("words", FS)),
    ("a banned word's plural in a help text", [(SP, "Add the parts", "Teams add the parts")],
     ("words", SP)),
    ("FRC", [(AS, A1, "The FRC list of printers shows every printer")], ("words", AS)),
    ("the number of the robotics group", [(AS, A1, "The 6238 list of printers shows every printer")],
     ("words", AS)),
    ("a contraction outside a quote", [(NS, "again if you skipped", "again if you didn't skip")],
     ("words", NS)),
    ("a retired phrase", [(AS, A1, "Ask an administrator. " + A1)], ("words", AS)),
    ("the computer placed beside the printer", [(FS, "runs on a computer on the same network as",
                                                 "runs on a computer beside the printer, on")],
     ("words", FS)),
    ("the printer connector placed beside it", [(AS, A1, "Keep the printer connector beside it. "
                                                 + A1)], ("words", AS)),
    ("the computer placed beside it, in a list item", [(AS, A1, "Plug it in.\n\n- The computer "
                                                        "that runs it stays beside it.\n\n" + A1)],
     ("words", AS)),
    ("a screen's part beside it", [(AS, A1, "Press the ? button beside it. A click beside it "
                                            "closes the help. " + A1)], None),
    ("beside it, the computer named in another sentence", [(AS, A1, "Use the computer. The "
                                                            "handle beside it turns the part. "
                                                            + A1)], None),
    ("a firmware version with leading zeros", [(AS, A1, "Firmware 01.08.03.00 or later works. "
                                                + A1)], None),
    ("group alone", [(AS, A1, "Your group sees it. " + A1)], ("words", AS)),
    ("Onshape group across a wrapped list item", [(AS, A1, "Read this.\n\n- Your [Onshape\n  group]"
                                                   "(glossary.md#onshape-group) sees it.\n\n"
                                                   + A1)], None),
    ("a typographic quotation mark", [(AS, A1, "“Free” shows. " + A1)], ("words", AS)),
    ("an address outside the documentation ranges", [(AS, A1, "Type `10.1.2.3` there. " + A1)],
     ("words", AS)),
    ("a banned word in a code span or a link target", [(AS, A1, "The `team` file and "
                                                        "[this](https://example.com/team). " + A1)],
     None),
    ("an address in a documentation range", [(AS, A1, "Type 192.0.2.44 there. " + A1)], None),
    # 2. quotes
    ("a quote the product never shows", [(AS, A1, '"The printer is on fire right now." ' + A1)],
     ("quotes", AS)),
    ("a quote with one word changed", [(AS, "then send this one.", "then send that one.")],
     ("quotes", AS)),
    ("a quote of a short name", [(AS, A1, '"Add printer" is a button. ' + A1)], ("quotes", AS)),
    ("a sentence found only in a docstring", [(AS, A1, '"This docstring sentence is never shown to '
                                                       'anyone." ' + A1)], ("quotes", AS)),
    ("a placeholder never swallows a sentence's end",
     [(ER, "printing bracket, 40 percent done.", "printing bracket. It is late, 40 percent done.")],
     ("quotes", ER)),
    ("a quote in a help text", [(CP, "then send this one.", "then send those.")], ("quotes", CP)),
    ("a quote after The printer says: is not read",
     [(AS, A1, 'The printer says: "Front cover open." ' + A1)], None),
    ("one sentence of a sentence of two", [(AS, A1, '"Look at the printer\'s screen." ' + A1)], None),
    ("the other choice of a sentence's optional part",
     [(ER, "printing bracket, 40 percent done.", "printing a file.")], None),
    ("a sentence of a new sentence file", [
        ("wizard/src/sentences/planted-sentences.js", None,
         "export const PLANTED = 'The planted sentence reads well.';\n"),
        (AS, A1, '"The planted sentence reads well." ' + A1)], None),
    ("a sentence of the Onshape panel", [(AS, A1, '"Click a part in Onshape to add it here." ' + A1)],
     None),
    ("a name of a sentence file in a folder of the Onshape integration", [
        ("onshape/src/open/open-sentences.js", None, "export const CONNECT = 'Connect';\n"),
        (AS, A1, "Press **Connect**. " + A1)], None),
    ("a sentence of a new errors file of the wizard", [
        ("wizard/src/config/planted-errors.js", None,
         "export const M = 'The planted file holds ${size} of nozzle.';\n"),
        (AS, A1, '"The planted file holds 0.6 mm of nozzle." ' + A1)], None),
    ("a file name filled in a sentence", [(AS, A1, '"The printer is busy printing bracket.stl." '
                                                   + A1)], None),
    ("a sentence of the contract's examples", [(AS, A1, '"The printer is busy printing bracket." '
                                                        + A1)], None),
    ("a sentence of the page's markup", [(AS, A1, '"Add parts from Onshape to begin." ' + A1)], None),
    ("a line the printer connector prints from its command line",
     [(AS, A1, '"The printer connector is paired. Leave this window open." ' + A1)], None),
    ("a line of the printer connector's run loop",
     [(AS, A1, '"PenguinSlicer stopped answering." ' + A1)], None),
    ("a line of the downloaded connector.py",
     [(AS, A1, '"Fetching the printer connector\'s code from PenguinSlicer." ' + A1)], None),
    ("double quotes inside a code span are not read",
     [(AS, A1, 'Type `uv run connector.py --name "My shop"` there. ' + A1)], None),
    ("double quotes inside a code block are not read",
     [(AS, A1, '```\nuv run connector.py --name "My shop"\n```\n\n' + A1)], None),
    ("a sentence of a sentence file that is gone", [("wizard/src/service-words.js", None, None)],
     ("sources", "wizard/src/service-words.js")),
    # 3. bold
    ("a bold name in none of the product's places", [(FS, "Press **Send**", "Press **Sned**")],
     ("bold", FS)),
    ("a bold name in a help text", [(SP, "press **Send**", "press **Go**")], ("bold", SP)),
    ("a bold name of the page's labels", [(AS, A1, "Type in **Search filaments**. " + A1)], None),
    ("a bold step name of the steps' table", [(AS, A1, "Go to the **Layout** step. " + A1)], None),
    ("a bold step name in none of the places", [(AS, A1, "Go to the **Arrange** step. " + A1)],
     ("bold", AS)),
    # 4. links
    ("a link to a missing anchor", [(FSH, "/docs/a-screen#the-list", "/docs/a-screen#the-lists")],
     ("links", FS)),
    ("a link to a missing page", [(FSH, 'href="/docs/a-screen"', 'href="/docs/b-screen"')],
     ("links", FS)),
    ("an http link", [(FSH, "https://example.com/team", "http://example.com/team")], ("links", FS)),
    ("a link to a file", [(FSH, "https://example.com/team", "notes.txt")], ("links", FS)),
    ("a link to the contents by its id", [(FSH, 'href="/docs/a-screen"', 'href="/docs/index"')],
     ("links", FS)),
    ("a page not rendered", [(f"{RENDERED}/printer-status.html", None, None)], ("links", PS)),
    ("a rendered page without a source", [(f"{RENDERED}/old.html", None,
                                           '<h1 id="old">Old</h1>\n')],
     ("links", f"{RENDERED}/old.html")),
    ("an address of the link module that does not resolve",
     [(DOCS_LINKS, "'/docs/first-steps'", "'/docs/first-step'")], ("links", DOCS_LINKS)),
    ("a published address whose anchor is gone",
     [(PUBLISHED, '"first-steps",', '"first-steps",\n    "first-steps#gone",')], ("links", FS)),
    ("a heading a redirect and a published address keep, gone",
     [(ASH, 'id="the-list"', 'id="the-lists"')], ("links", AS)),
    ("a redirect inside /docs to a page that is gone",
     [(REDIRECTS, '"to": "a-screen"', '"to": "b-screen"')], ("links", PUBLISHED)),
    ("a help text's link that does not resolve",
     [(HELP_MODULE, '"/docs/a-screen#the-list"', '"/docs/a-screen#nowhere"')], ("links", CP)),
    # 5. coverage
    ("a code not covered", [(ER, "<!-- covers: codes wizard.part_over_size -->", "")],
     ("coverage", ER)),
    ("a new code of printer delivery", [(RELAY_ERRORS, "CODES = {", "CODES = {\n    "
                                         "'delivery.planted': Code('A planted code.', 'Do it.', "
                                         "False),")], ("coverage", ER)),
    ("a new case", [(OUTAGE_MODEL, "'not_known',", "'not_known', 'planted_case',")],
     ("coverage", ER)),
    ("a new standing", [(MODEL_FAMILIES, "('seen', 'believed')", "('seen', 'believed', 'planted')")],
     ("coverage", ER)),
    ("a new state", [(PRINTER_MODEL, "'heating',", "'heating', 'planted',")], ("coverage", PS)),
    ("a state of before named", [(PS, "free printing offline", "free printing offline heating")],
     ("coverage", PS)),
    ("a name that is no code", [(ER, "codes delivery.printer_busy", "codes delivery.printer_bsy")],
     ("coverage", ER)),
    ("no service-codes mark", [(ER, "<!-- covers: service-codes -->", "")], ("coverage", ER)),
    ("a screen of a help text no reference page marks",
     [(SP, "screens: step:parts", "screens: step:parts step:planted")], ("coverage", SP)),
    ("a screens mark on a how-to page", [(NS, "# Next steps\n",
                                          "# Next steps\n\n<!-- covers: screens step:parts -->\n")],
     ("coverage", NS)),
    ("a code the contract marks never shown needs no mark", [(ER, "codes delivery.printer_busy",
                                                              "codes delivery.printer_busy "
                                                              "delivery.already_paired")], None),
    # 6. figures
    ("a figure unlike its constant", [(LI, "| 150 <!-- figure: max_instances -->",
                                       "| 200 <!-- figure: max_instances -->")], ("figures", LI)),
    ("a figure in its page's unit, wrong", [(LI, "7.5 MB <!--", "7.6 MB <!--")], ("figures", LI)),
    ("a figure key the check does not know", [(LI, "figure: max_parts", "figure: max_partz")],
     ("figures", LI)),
    ("a constant renamed", [("wizard/src/storage.js", "PLATE_UNUSED_H", "PLATE_UNUSED_HOURS")],
     ("figures", LI)),
    ("a chained constant changed", [("front/src/penguin_front/configuration_formats.py",
                                     "MAX_PROFILES = 20", "MAX_PROFILES = 30")], ("figures", LI)),
    ("a figure missing from the page", [(LI, "| Saves the History keeps | 100 <!-- figure: "
                                             "history_kept --> | Older saves go. |\n", "")],
     ("figures", LI)),
    # 7. glossary
    ("an enforced term's first use without its link",
     [(AS, A1, "Each printer connector serves printers. " + A1)], ("glossary", AS)),
    ("an enforced term linked at another section",
     [(AS, "[Onshape group](glossary.md#onshape-group)", "[Onshape group](glossary.md#sliced-file)")],
     ("glossary", AS)),
    ("a glossary term without its section", [(GL, "## sliced file", "## sliced files")],
     ("glossary", GL)),
    ("a term in a link to another page is not its first use",
     [(AS, A1, "See [the printer connector](first-steps.md). " + A1)], None),
    # 8. order
    ("a link to an unlinked page", [(ORDER, '"contents": "index"',
                                     '"unlinked": ["limits"], "contents": "index"')], ("order", IX)),
    ("a page order.json does not name", [(f"{PAGES}/stray.md", None, "# Stray\n"),
                                         (f"{RENDERED}/stray.html", None, '<h1 id="stray">Stray</h1>')],
     ("order", f"{PAGES}/stray.md")),
    ("a page named twice", [(ORDER, '"pages": ["errors",', '"pages": ["errors", "errors",')],
     ("order", ORDER)),
    ("a page the contents does not list", [(IXH, '<li><a href="/docs/limits">Limits and figures</a>'
                                                 '</li>\n', "")], ("order", IX)),
    ("a how-to page linking a later one", [(FSH, 'href="/docs/a-screen">Keep',
                                            'href="/docs/next-steps">Keep'),
                                           (FS, "(a-screen.md) for every", "(next-steps.md) for every")],
     ("order", FS)),
    ("a how-to page's number", [(NSH, "<h1 id=\"next-steps\">2. Next steps", "<h1 id=\"next-steps\">"
                                                                             "3. Next steps")],
     ("order", NS)),
    ("a how-to page's Next", [(FSH, 'Next: <a href="/docs/next-steps">', 'Next: <a href="/docs/a-screen">')],
     ("order", FS)),
    # 9. help
    ("a help text the module lacks", [(f"{HELP}/step-layout.md", None,
                                       "---\nscreens: step:layout\n---\n# The Layout step\n\nIt lays "
                                       "out parts.\n\n[Read more: A screen](a-screen.md)\n")],
     ("help", f"{HELP}/step-layout.md")),
    ("a screen with two help texts", [(CP, "screens: config:printers/list",
                                       "screens: config:printers/list step:parts")], ("help", SP)),
    ("a title too long", [(HELP_MODULE, '"title": "Printers"', '"title": "Printers, printer connectors '
                                                               'and every nozzle"')], ("help", CP)),
    ("a body too long", [(HELP_MODULE, '"The list shows every printer. ',
                          '"' + "word " * 140 + 'The list shows every printer. ')], ("help", CP)),
    ("too many blocks", [(HELP_MODULE, '"blocks": [{"p": [{"text": "Add',
                          '"blocks": [{"p": []}, {"p": []}, {"p": []}, {"p": []}, {"p": [{"text": '
                          '"Add')], ("help", SP)),
    ("a link that is not last", [(SP, "[Read more: First steps](first-steps.md)",
                                  "[Read more: First steps](first-steps.md)\n\nMore text.")],
     ("help", SP)),
    ("a link outside /docs/", [(HELP_MODULE, '"href": "/docs/first-steps"',
                                '"href": "https://example.com/first-steps"')], ("help", SP)),
    # 10. scene
    ("a banned word in the scene", [(SCENE, '"Sam Rivera"', '"Sam Rivera of the team"')],
     ("scene", SCENE)),
    ("group alone in the scene", [(SCENE, '"Quillmont Makers"', '"The Quillmont group"')],
     ("scene", SCENE)),
    ("an address outside the documentation ranges in the scene", [(SCENE, "192.0.2.10", "10.0.0.7")],
     ("scene", SCENE)),
    ("a JSON key group in the scene", [(SCENE, '"ip": "192.0.2.10"',
                                        '"ip": "192.0.2.10", "group": "quillmont"')], None),
]


def _plant(root, edits):
    """The planted texts of one planting, or the reason it cannot be planted."""
    tree, planted = Tree(root), {}
    for rel, old, new in edits:
        if old is None:
            planted[rel] = new
            continue
        text = planted.get(rel, tree.text(rel))
        if text.count(old) != 1:
            return None, f"the planting's text {old!r} is not once in {rel}"
        planted[rel] = text.replace(old, new)
    return planted, None


def self_test(root=FIXTURE):
    """What went wrong: the fixture tree clean, then each planting found where it must be."""
    wrong = [f"the fixture tree is not clean: {fault}" for fault in check(root)]
    for name, edits, wanted in PLANTINGS:
        planted, why = _plant(root, edits)
        if why:
            wrong.append(f"{name}: {why}")
            continue
        faults = check(root, planted=planted)
        if wanted is None and faults:
            wrong.append(f"{name}: refused: {[str(f) for f in faults]}")
        elif wanted is not None and not any((f.rule, f.file) == wanted for f in faults):
            wrong.append(f"{name}: not found as {wanted}: {[str(f) for f in faults]}")
    planted, _ = _plant(root, [(AS, A1, "A student. " + A1)])
    if check(root, only=["first-steps", "step-parts"], planted=planted):
        wrong.append("--only kept a fault of a source it does not name")
    if not check(root, only=["a-screen"], planted=planted):
        wrong.append("--only lost a fault of the source it names")
    try:
        check(root, only=["no-such-page"])
        wrong.append("--only took a name that is no page or help text")
    except ValueError:
        pass
    return wrong


def main(argv):
    args = argv[1:]
    if args == ["--self-test"]:
        wrong = self_test()
        for line in wrong:
            print(line)
        if wrong:
            return 1
        print("ok")
        return 0
    only = None
    if args[:1] == ["--only"]:
        only = args[1:]
        if not only:
            print("check_docs.py: --only takes one or more page ids, help ids or scene")
            return 1
    elif args:
        print("usage: check_docs.py [--only <page or help id> ...] [--self-test]")
        return 1
    try:
        faults = check(ROOT, only=only)
    except ValueError as error:
        print(f"check_docs.py: {error}: the ids are the names of docs/user/pages/*.md and "
              "docs/user/help/*.md, and scene")
        return 1
    for fault in faults:
        print(fault)
    if faults:
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
