"""The renderer: every documentation source of docs/user/ into the documentation pages, their
stylesheet and the help texts' module (README.md; the design's details, "The renderer").

    python render.py                  render everything, writing only what changed
    python render.py --check          render into memory; exit 1 naming each output that differs
    python render.py --stub-pictures  a grey picture for each name of pictures.json with no file
    python render.py --versions       check the pinned Markdown library, and nothing else

It writes:
- front/src/penguin_front/docs_pages/<page>.html for each pages/<page>.md;
- front/src/penguin_front/docs_pages/assets/docs.css, from panel.css's #wizard rule;
- front/src/penguin_front/landing.html and docs_pages/assets/landing.css, the landing page, from
  landing/ (its words, its drawing and its style), with the site's bar;
- wizard/src/help/screen-help-texts.js, the help texts as runs of text, never markup;
- the new addresses of published.json, which only grows.

A run with any fault writes nothing: it prints every fault as `<file>:<line>: <what>` and exits 1.

The Markdown library is imported only where a source is parsed, so recorded_inputs() and the
path helpers need nothing but the standard library: the front server's suite loads this file to
compare each page's recorded inputs with its sources now.
"""

import argparse
import hashlib
import json
import re
import struct
import sys
import zlib
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: The Markdown library's versions, held here since the environment sees the system's packages
#: (pyproject.toml): any other version would render other bytes.
PINNED = {"markdown-it-py": "3.0.0", "mdit-py-plugins": "0.4.0"}

#: The help texts' budget (the details, "The help texts").
HELP_TITLE_MAX = 40
HELP_WORDS_MAX = 140
HELP_BLOCKS_MAX = 4

COVERAGE_KINDS = ("codes", "service-codes", "cases", "states", "standings", "screens")
GENERATED = "<!-- generated: settings-table -->"
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
PAGE_LINK_RE = re.compile(rf"^({NAME})\.md(?:#([A-Za-z0-9_-]+))?$")
PICTURE_RE = re.compile(rf"^picture:({NAME})$")
PICTURE_REF_RE = re.compile(rf"\]\(picture:({NAME})\)")
COVERS_RE = re.compile(r"^<!-- covers: (\S+)((?: \S+)*) -->$")
FIGURE_RE = re.compile(r"^<!-- figure: [a-z0-9_.-]+ -->$")
SCREEN_KEY_RE = re.compile(r"^(?:step:[a-z]+|advanced|config:[a-z][a-z0-9_]*/[a-z][a-z0-9_]*)$")
DOCS_LINK_RE = re.compile(rf"""['"`](/docs(?:/{NAME})?(?:#[A-Za-z0-9_-]+)?)['"`]""")
SITE = "PenguinSlicer documentation"
# Cloudflare, in front of the hosted address, puts "[email protected]" and a script in place of every
# address in a page, and the pages run no script. Between these comments it leaves them as they are.
SHOWN_AS_WRITTEN = ("<!--email_off-->", "<!--/email_off-->")
LINK_RULE = "a link is to another page (<page>.md#<anchor>) or https://"
HELP_LINK_RULE = "the last line is [Read more: <page title>](<page>.md#<anchor>)"


# ---- where things are --------------------------------------------------------------------------

def user_dir(root):
    return Path(root) / "docs" / "user"


def pages_dir(root):
    return Path(root) / "front" / "src" / "penguin_front" / "docs_pages"


def assets_dir(root):
    return pages_dir(root) / "assets"


def pictures_dir(root):
    return assets_dir(root) / "pictures"


def help_module_path(root):
    return Path(root) / "wizard" / "src" / "help" / "screen-help-texts.js"


def published_path(root):
    return user_dir(root) / "published.json"


def settings_table_path(root):
    return Path(root) / "slice" / "src" / "penguin_slice" / "settings" / "table.json"


def panel_css_path(root):
    return Path(root) / "wizard" / "src" / "css" / "panel.css"


def type_css_path(root):
    return Path(root) / "wizard" / "src" / "css" / "type.css"


def site_bar_css_path(root):
    return Path(root) / "wizard" / "src" / "css" / "site-bar.css"


def app_page_path(root):
    return Path(root) / "wizard" / "src" / "index.html"


def landing_path(root):
    return Path(root) / "front" / "src" / "penguin_front" / "landing.html"


def docs_links_path(root):
    return Path(root) / "wizard" / "src" / "docs-links.js"


def _rel(root, path):
    return Path(path).relative_to(root).as_posix()


# ---- faults ----------------------------------------------------------------------------------

class RenderFaults(Exception):
    """Every fault of one run, each `<file>:<line>: <what>`."""

    def __init__(self, faults):
        super().__init__("\n".join(faults))
        self.faults = faults


def check_versions(version=metadata.version):
    faults = []
    for name, pinned in PINNED.items():
        try:
            found = version(name)
        except metadata.PackageNotFoundError:
            found = "not installed"
        if found != pinned:
            faults.append(f"{name} is {found}; the renderer is pinned to {pinned}")
    return faults


def _markdown():
    """The one Markdown parser: CommonMark with tables, and the anchors plugin, which is the
    only definition of how a heading becomes an anchor."""
    faults = check_versions()
    if faults:
        raise RenderFaults(faults)
    from markdown_it import MarkdownIt
    from mdit_py_plugins.anchors import anchors_plugin

    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    md.use(anchors_plugin, min_level=1, max_level=3, permalink=False)
    # Every link is a token, so the dialect's own rule refuses `javascript:` and the like by
    # name instead of leaving them as text.
    md.validateLink = lambda url: True
    return md


# ---- pictures ----------------------------------------------------------------------------------

def grey_png(width, height, grey=0xD0):
    """A plain grey PNG, 8-bit greyscale: the stub of a picture not yet taken."""
    row = b"\x00" + bytes([grey]) * width
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(row * height, 9))
            + chunk(b"IEND", b""))


def png_size(data):
    """(width, height) in pixels of a PNG's bytes, or None for anything else."""
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def _pictures(root):
    data = json.loads((user_dir(root) / "pictures.json").read_text(encoding="utf-8"))
    return {p["name"]: p for p in data["pictures"]}


def stub_pictures(root):
    """Writes a grey picture, twice the listed width by 0.625 of it, for each picture of
    pictures.json that has no file; returns the files written."""
    written = []
    for name, picture in _pictures(root).items():
        path = pictures_dir(root) / f"{name}.png"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            width = 2 * int(picture["width"])
            path.write_bytes(grey_png(width, width * 5 // 8))
            written.append(path)
    return written


def asset_address(path, data):
    """`/docs/assets/<name>.<first 12 hexadecimal characters of the SHA-256>.<ext>`: the one
    address of an asset in this release; the file keeps its plain name in its folder."""
    path = Path(path)
    return f"/docs/assets/{path.stem}.{hashlib.sha256(data).hexdigest()[:12]}{path.suffix}"


# ---- the recorded inputs (standard library only) ------------------------------------------------

def _order(root):
    return json.loads((user_dir(root) / "order.json").read_text(encoding="utf-8"))


def _source_title(text):
    found = re.search(r"^# (.+)$", text, re.M)
    return found.group(1).strip() if found else ""


def recorded_inputs(root, page, css=None):
    """The SHA-256 a page records in its meta `penguin-docs-inputs`: over its Markdown,
    order.json, docs.css, the bytes of each picture it shows, the table of settings when it has
    the generated part, and every page's title line, which the site's navigation shows. Each part is
    hashed alone and the hash taken over the lines `<label>\\t<sha256 of the part>\\n`, in this
    order: page, order.json, docs.css, picture:<name> (sorted by name), settings-table, titles.
    `css` stands for docs.css's bytes when they are not yet written."""
    root = Path(root)
    user = user_dir(root)
    source = (user / "pages" / f"{page}.md").read_bytes()
    text = source.decode("utf-8")
    parts = [("page", source),
             ("order.json", (user / "order.json").read_bytes()),
             ("docs.css", css if css is not None else (assets_dir(root) / "docs.css").read_bytes())]
    for name in sorted(set(PICTURE_REF_RE.findall(text))):
        picture = pictures_dir(root) / f"{name}.png"
        parts.append((f"picture:{name}", picture.read_bytes() if picture.exists() else b""))
    if any(line.strip() == GENERATED for line in text.splitlines()):
        parts.append(("settings-table", settings_table_path(root).read_bytes()))
    titles = "".join(f"{path.stem}\t{_source_title(path.read_text(encoding='utf-8'))}\n"
                     for path in sorted((user / "pages").glob("*.md")))
    parts.append(("titles", titles.encode("utf-8")))
    lines = "".join(f"{label}\t{hashlib.sha256(data).hexdigest()}\n" for label, data in parts)
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


# ---- docs.css ------------------------------------------------------------------------------------

CSS_BODY = """html { background: var(--panel); color: var(--ink); }
body { margin: 0; font-family: var(--font-sans); font-size: var(--text-lead); line-height: var(--lh-lead); font-weight: var(--weight-regular); }
a { color: #0b5cd5; text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 2px; }

.site-jump p { margin: 0; }
/* a narrow window's way to the navigation, which is under the page there */
.site-jump { margin: 0; padding: var(--space-5) var(--space-6) 0; font-size: var(--text-body); line-height: var(--lh-body); }

/* three columns: every page, the page, the page's sections */
.site { display: grid; grid-template-columns: 272px minmax(0, 1fr) 224px; align-items: start; max-width: 1480px; }
.site-nav, .page-toc { position: sticky; top: 48px; max-height: calc(100vh - 48px); overflow-y: auto; box-sizing: border-box; font-size: var(--text-body); line-height: var(--lh-body); }
.site-nav { padding: var(--space-6) var(--space-6) var(--space-7) var(--space-7); border-right: 1px solid var(--line); }
.page-toc { padding: var(--space-7) var(--space-7) var(--space-8) var(--space-6); }
.docs { min-width: 0; max-width: 60rem; padding: var(--space-7) var(--space-8) var(--space-8); }

/* a capital label: the navigation's groups, the section list's head, a table's headers */
.nav-label, .page-toc h2, th { font-size: var(--text-small); line-height: var(--lh-small); font-weight: var(--weight-strong); letter-spacing: var(--caps-spacing); text-transform: uppercase; color: var(--muted); }
.nav-label, .page-toc h2 { margin: var(--space-6) 0 var(--space-3); }
.nav-label:first-child, .page-toc h2 { margin-top: 0; }
.nav-group { margin: var(--space-4) 0 var(--space-1); font-size: var(--text-body); line-height: var(--lh-body); font-weight: var(--weight-strong); color: var(--ink); }
.site-nav ol, .site-nav ul, .page-toc ul { list-style: none; margin: 0; padding: 0; }
.site-nav li, .page-toc li { margin: 0; }
.site-nav a, .page-toc a { display: block; padding: var(--space-1) var(--space-4); margin: 0 calc(0px - var(--space-4)); border-radius: 6px; color: var(--ink); }
.site-nav a:hover, .page-toc a:hover { background: var(--hover); text-decoration: none; }
.site-nav a[aria-current="page"] { background: #ddeafd; color: #0b3d91; font-weight: var(--weight-strong); }
.page-toc a { color: var(--muted); }
.page-toc a:hover { color: var(--ink); }

/* the page */
.docs-crumb { margin: 0 0 var(--space-4); font-size: var(--text-body); line-height: var(--lh-body); color: var(--muted); }
h1 { font-size: var(--text-h1); line-height: var(--lh-h1); font-weight: var(--weight-strong); margin: 0 0 var(--space-7); }
.docs h2 { font-size: var(--text-h2); line-height: var(--lh-h2); font-weight: var(--weight-strong); margin: var(--space-8) 0 var(--space-5); padding-top: var(--space-7); border-top: 1px solid var(--line); }
.docs h3 { font-size: var(--text-title); line-height: var(--lh-title); font-weight: var(--weight-strong); margin: var(--space-8) 0 var(--space-4); }
h1, .docs h2, .docs h3 { scroll-margin-top: 64px; }
.docs p, .docs ul, .docs ol, .docs pre, .docs blockquote, .table-wrap { margin: 0 0 var(--space-6); }
.docs > p, .docs > ul, .docs > ol, .docs > blockquote { max-width: 50rem; }
.docs ul, .docs ol { padding-left: var(--space-7); }
.docs li + li { margin-top: var(--space-2); }
.docs li > ul, .docs li > ol { margin: var(--space-2) 0 0; }
.docs li > p { margin: 0 0 var(--space-4); }
strong { font-weight: var(--weight-strong); }
code { font-family: var(--font-mono); font-size: 0.875em; background: var(--panel-2); padding: 1px 4px; border-radius: 4px; overflow-wrap: break-word; }
pre { overflow-x: auto; background: var(--panel-2); padding: var(--space-5) var(--space-6); border-radius: 6px; font-size: var(--text-body); line-height: var(--lh-body); }
pre code { padding: 0; background: none; font-size: inherit; }
blockquote { border-left: 3px solid var(--line); padding-left: var(--space-5); color: var(--muted); }
img { display: block; max-width: 100%%; height: auto; border: 1px solid var(--line); border-radius: 6px; margin: var(--space-6) 0 var(--space-7); }

/* tables: as wide as the page allows, scrolling inside themselves when they need more; a column
   of short values never wraps, and the columns of sentences share the rest by how much they hold */
.table-wrap { overflow-x: auto; }
table { width: 100%%; border-collapse: collapse; font-size: var(--text-body); line-height: var(--lh-body); }
th, td { text-align: left; vertical-align: top; padding: var(--space-4) var(--space-6) var(--space-4) 0; border-bottom: 1px solid var(--line); }
th:last-child, td:last-child { padding-right: 0; }
th { vertical-align: bottom; border-bottom: 2px solid var(--line); }
td.cell-short, th.cell-short { white-space: nowrap; }
td.cell-text, th.cell-text { min-width: 14rem; }
td.cell-mid, th.cell-mid { min-width: 7rem; }
td code { overflow-wrap: anywhere; }
%(widths)s
/* previous and next, under a how-to page */
.docs-step { display: flex; justify-content: space-between; gap: var(--space-7); margin: var(--space-8) 0 0; padding-top: var(--space-6); border-top: 1px solid var(--line); max-width: 50rem; }
.docs-step p { margin: 0; }
.docs-step .docs-next { margin-left: auto; text-align: right; }
.docs-step span { display: block; font-size: var(--text-small); line-height: var(--lh-small); color: var(--muted); }

/* narrower windows: first the section list goes, then the navigation moves under the page */
@media (max-width: 1359px) {
  .site { grid-template-columns: 272px minmax(0, 1fr); }
  .page-toc { display: none; }
}
@media (min-width: 900px) {
  .site-jump { display: none; }
}
@media (max-width: 899px) {
  .site { display: flex; flex-direction: column; align-items: stretch; }
  .site-nav { order: 2; }
  .docs { padding: var(--space-7) var(--space-6) var(--space-8); }
  .site-nav { position: static; max-height: none; border-right: 0; border-top: 1px solid var(--line); padding: var(--space-7) var(--space-6) var(--space-8); scroll-margin-top: 48px; }
}
"""

WIDTH_STEPS = range(10, 95, 5)


def _tokens(root, name):
    """The head of a style sheet of the site: what made it, then the type scale of the wizard's
    type.css (its :root block, whole) and the colours of panel.css's #wizard rule."""
    scale_path = type_css_path(root)
    scale = re.search(r"^:root\s*\{(.*?)^\}", scale_path.read_text(encoding="utf-8"), re.S | re.M)
    path = panel_css_path(root)
    rule = re.search(r"^#wizard\s*\{(.*?)^\}", path.read_text(encoding="utf-8"), re.S | re.M)
    props = [(name, value) for name, value in
             re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", rule.group(1) if rule else "")
             if value.strip().startswith(("#", "rgb"))]
    faults = []
    if scale is None or "--text-lead" not in scale.group(1):
        faults.append(f"{_rel(root, scale_path)}:1: no :root rule with the type scale to make "
                      f"{name} from")
    if not props:
        faults.append(f"{_rel(root, path)}:1: no #wizard rule with colours to make {name} from")
    if faults:
        raise RenderFaults(faults)
    lines = ["/* Made by docs/user/render.py from wizard/src/css/type.css (the type scale) and",
             "   wizard/src/css/panel.css (the #wizard rule's colours): do not edit; run",
             "   `make -C docs/user render`. */",
             ":root {"]
    lines += [line.rstrip() for line in scale.group(1).strip("\n").split("\n")]
    lines += [""] + [f"  {name}: {value.strip()};" for name, value in props]
    lines.append("}")
    return "\n".join(lines) + "\n" + site_bar_css_path(root).read_text(encoding="utf-8")


def docs_css(root):
    """docs.css: the scale and the colours, the site's bar, and the documentation's own rules,
    which name a size, a line height, a weight or a spacing step only through the type scale."""
    widths = "".join(f"col.w{step} {{ width: {step}%; }}\n" for step in WIDTH_STEPS)
    return (_tokens(root, "docs.css") + CSS_BODY % {"widths": widths}).encode("utf-8")


# ---- the table of settings, generated ------------------------------------------------------------

def _escape_md(text):
    """Text as Markdown that reads as itself: every ASCII punctuation character escaped, which
    CommonMark allows for each, and no line break."""
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", " ".join(str(text).split()))


def _figure(value):
    number = float(value)
    return str(int(number)) if number.is_integer() else str(value)


def _values(row):
    if row["kind"] == "choice":
        return ", ".join(c["label"] for c in row.get("choices", []))
    low, high = row.get("min"), row.get("max")
    if low is not None and high is not None:
        text = f"{_figure(low)} to {_figure(high)}"
    elif low is not None:
        text = f"more than {_figure(low)}" if row.get("min_exclusive") else f"{_figure(low)} or more"
    elif high is not None:
        text = f"up to {_figure(high)}"
    else:
        text = "any number"
    form = row.get("number_form")
    if form == "integer":
        text += ", whole numbers"
    elif form == "decimal_or_percent":
        text += ", or a percentage"
    if row.get("nil_allowed"):
        text += f", or {row.get('nil_label') or 'none'}"
    return text


def _nozzle(row):
    words = []
    if row.get("follows_nozzle"):
        words.append("Follows the nozzle")
    if row.get("per_variant"):
        words.append("Set per flow")
    return "; ".join(words)


def settings_markdown(table):
    """Every setting a user can change, from the table of settings: a `###` heading and a table
    for each section and group, in the table's order, settings before filament settings."""
    groups = {}
    for row in table["settings"] + table["filament_settings"]:
        groups.setdefault((row["section"], row["group"]), []).append(row)
    out = []
    for (section, group), rows in groups.items():
        out += ["", f"### {_escape_md(section)}: {_escape_md(group)}", "",
                "| Setting | Unit | Values | Nozzle | Orca Slicer's explanation |",
                "|---|---|---|---|---|"]
        for row in rows:
            unit = "%" if row.get("number_form") == "percent" else row.get("unit", "")
            cells = [row.get("full_label") or row["label"], unit, _values(row), _nozzle(row),
                     "Orca Slicer: " + row.get("explanation", "")]
            out.append("| " + " | ".join(_escape_md(c) for c in cells) + " |")
    out.append("")
    return out


# ---- parsing ---------------------------------------------------------------------------------------

@dataclass
class Page:
    page: str
    path: Path
    text: str
    tokens: list = field(default_factory=list)
    ids: set = field(default_factory=set)
    title: str = ""
    display: str = ""         # the title as shown: a how-to page's with its number
    marker: int = -1         # the 0-based line of the generated part's marker
    inserted: int = 0         # the lines that replaced it

    def line(self, token_line):
        """The source's 1-based line of a parsed line, the generated part counted as its
        marker's line."""
        if self.marker < 0 or token_line < self.marker:
            return token_line + 1
        if token_line < self.marker + self.inserted:
            return self.marker + 1
        return token_line - self.inserted + 2


def _parse_page(md, root, page, path, table, faults):
    text = path.read_text(encoding="utf-8")
    entry = Page(page, path, text)
    lines = text.split("\n")
    markers = [i for i, line in enumerate(lines) if line.strip() == GENERATED]
    for extra in markers[1:]:
        faults.append(f"{_rel(root, path)}:{extra + 1}: the generated part is used once a page")
    if markers:
        generated = settings_markdown(table)
        entry.marker, entry.inserted = markers[0], len(generated)
        lines = lines[:markers[0]] + generated + lines[markers[0] + 1:]
    entry.tokens = md.parse("\n".join(lines))
    entry.ids = {t.attrGet("id") for t in entry.tokens if t.type == "heading_open"}
    if entry.tokens and entry.tokens[0].type == "heading_open" and entry.tokens[0].tag == "h1":
        entry.title = "".join(c.content for c in entry.tokens[1].children
                              if c.type in ("text", "code_inline"))
    return entry


def _where(root, entry, token):
    line = entry.line(token.map[0]) if token.map else 1
    return f"{_rel(root, entry.path)}:{line}"


def _resolve(target, pages, not_found):
    """(href, address, fault) of a link's target: href the served address, address the
    published form `<page>` or `<page>#<anchor>`."""
    found = PAGE_LINK_RE.match(target)
    if not found:
        return None, None, LINK_RULE
    page, anchor = found.groups()
    if page not in pages or page == not_found:
        return None, None, f"no documentation page {page}"
    if anchor is not None and anchor not in pages[page].ids:
        return None, None, f"{page} has no anchor {anchor}"
    base = "/docs" if page == "index" else f"/docs/{page}"
    suffix = f"#{anchor}" if anchor else ""
    return base + suffix, page + suffix, None


def _check_page(root, entry, pages, pictures, not_found, faults):
    """The page dialect over one parsed page: each refusal is a fault naming its line. Links
    and pictures are resolved in place for rendering."""
    tokens = entry.tokens
    titled = bool(tokens) and tokens[0].type == "heading_open" and tokens[0].tag == "h1"
    if not titled:
        faults.append(f"{_rel(root, entry.path)}:1: the title is the only # heading, and the "
                      "first line")
    for index, token in enumerate(tokens):
        where = _where(root, entry, token)
        if token.type == "heading_open":
            if token.tag not in ("h1", "h2", "h3"):
                faults.append(f"{where}: no heading deeper than ###")
            elif token.tag == "h1" and index != 0 and titled:
                faults.append(f"{where}: the title is the only # heading, and the first line")
        elif token.type == "html_block":
            content = token.content.strip()
            mark = COVERS_RE.match(content)
            if not mark:
                faults.append(f"{where}: HTML is not part of the dialect: {content[:60]}")
            elif mark.group(1) not in COVERAGE_KINDS:
                faults.append(f"{where}: a coverage mark's kind is one of "
                              f"{', '.join(COVERAGE_KINDS)}: {mark.group(1)}")
            elif mark.group(1) == "service-codes" and mark.group(2).strip():
                faults.append(f"{where}: service-codes takes no names: it stands for every code "
                              "of the service's kind")
        elif token.type == "fence" and token.info.strip().split()[:1] == ["mermaid"]:
            faults.append(f"{where}: no diagram: the pages run no script")
        elif token.type == "inline":
            html = [c for c in token.children or []
                    if c.type == "html_inline" and not FIGURE_RE.match(c.content.strip())]
            if html:
                faults.append(f"{where}: HTML is not part of the dialect: {html[0].content[:60]}")
            for child in token.children or []:
                _check_inline(root, child, where, pages, pictures, not_found, faults)


def _check_inline(root, child, where, pages, pictures, not_found, faults):
    if child.type == "html_inline":
        return
    elif child.type == "link_open":
        target = child.attrGet("href") or ""
        if target.startswith("https://"):
            return
        href, _address, fault = _resolve(target, pages, not_found)
        if fault:
            faults.append(f"{where}: {fault}" + (f": {target}" if fault == LINK_RULE else ""))
        else:
            child.attrSet("href", href)
    elif child.type == "image":
        source = child.attrGet("src") or ""
        found = PICTURE_RE.match(source)
        if not found:
            faults.append(f"{where}: a picture is ![<what it shows>](picture:<name>): {source}")
            return
        name = found.group(1)
        if name not in pictures:
            faults.append(f"{where}: the picture {name} is not in pictures.json")
            return
        path = pictures_dir(root) / f"{name}.png"
        data = path.read_bytes() if path.exists() else None
        size = png_size(data) if data is not None else None
        if size is None:
            faults.append(f"{where}: the picture {name} is not taken: no {_rel(root, path)}"
                          if data is None else f"{where}: {_rel(root, path)} is not a PNG")
            return
        width = int(pictures[name]["width"])
        child.meta["picture"] = {"src": asset_address(path, data), "width": width,
                                 "height": round(size[1] * width / size[0])}


# ---- rendering a page ---------------------------------------------------------------------------

def _render_image(self, tokens, idx, options, env):
    from markdown_it.common.utils import escapeHtml
    token = tokens[idx]
    picture = token.meta["picture"]
    alt = self.renderInlineAsText(token.children, options, env)
    return (f'<img src="{picture["src"]}" alt="{escapeHtml(alt)}" '
            f'width="{picture["width"]}" height="{picture["height"]}">')


def _render_code_inline(self, tokens, idx, options, env):
    """A code span holding a whole straight-quoted sentence is a message quoted as the screen
    shows it, set as the page's other quoted messages are, in the text's own type; any other
    code span is code. (The documentation check reads no code span, so this is how a page
    quotes a sentence the check has no source for.)"""
    from markdown_it.common.utils import escapeHtml
    content = tokens[idx].content
    if len(content) > 2 and content[0] == '"' and content[-1] == '"':
        return escapeHtml(content)
    return f"<code>{escapeHtml(content)}</code>"


def _inline_text(token):
    return "".join(c.content for c in (token.children or []) if c.type in ("text", "code_inline"))


SHORT_CELL = 26        # a column whose longest cell is this many characters or fewer never wraps
SENTENCES = 60         # a column whose cells average this many characters holds sentences
TEXT_SHARE_POWER = 0.5  # columns of sentences share the width by this power of what they hold


def _lay_tables(tokens):
    """Gives each table its wrapper, its columns' widths and each cell its class, from what the
    cells hold: a column of short values keeps each on one line and takes only the room it
    needs; the other columns share the rest by the square root of their average length, so a
    long column is wider and no column is a ribbon. Of those, a column of sentences is never
    under 14 rem and a column of names and phrases never under 7 rem."""
    from markdown_it.token import Token

    out, i = [], 0
    while i < len(tokens):
        token = tokens[i]
        if token.type != "table_open":
            out.append(token)
            i += 1
            continue
        end = next(j for j in range(i, len(tokens)) if tokens[j].type == "table_close")
        body, columns, column, heads = tokens[i:end + 1], [], 0, []
        for j, cell in enumerate(body):
            if cell.type == "tr_open":
                column = 0
            elif cell.type in ("th_open", "td_open"):
                while len(columns) <= column:
                    columns.append([])
                if cell.type == "td_open":
                    columns[column].append(len(_inline_text(body[j + 1])))
                else:
                    heads.append(len(_inline_text(body[j + 1])))
                column += 1
        short = [max(lengths, default=0) <= SHORT_CELL and head <= SHORT_CELL
                 for lengths, head in zip(columns, heads)]
        weights = [0 if is_short else (sum(lengths) / max(len(lengths), 1)) ** TEXT_SHARE_POWER
                   for is_short, lengths in zip(short, columns)]
        # the short columns' room, in hundredths of the table: about one for each character
        taken = sum(min(max(lengths, default=0) + 3, 24) * 0.9
                    for is_short, lengths in zip(short, columns) if is_short)
        left, total = max(100 - taken, 40), sum(weights)
        cols = []
        for is_short, weight in zip(short, weights):
            if is_short or not total or sum(1 for w in weights if w) < 2:
                cols.append("<col>")
            else:
                step = min(max(int(round(left * weight / total / 5.0)) * 5, 10), 90)
                cols.append(f'<col class="w{step}">')
        column = 0
        for cell in body:
            if cell.type == "tr_open":
                column = 0
            elif cell.type in ("th_open", "td_open"):
                lengths = columns[column]
                sentences = sum(lengths) / max(len(lengths), 1) >= SENTENCES
                cell.attrSet("class", "cell-short" if short[column]
                             else "cell-text" if sentences else "cell-mid")
                column += 1
        wrap_open = Token("html_block", "", 0, content='<div class="table-wrap">\n')
        colgroup = Token("html_block", "", 0, content=f"<colgroup>{''.join(cols)}</colgroup>\n")
        wrap_close = Token("html_block", "", 0, content="</div>\n")
        out += [wrap_open, body[0], colgroup, *body[1:], wrap_close]
        i = end + 1
    return out


def site_bar(root, current):
    """The site's bar as the app's page has it (its one source), for the page at `current`: that
    page marked, and every link opening in the same tab."""
    text = app_page_path(root).read_text(encoding="utf-8")
    found = re.search(r'<nav class="site-bar".*?</nav>\n', text, re.S)
    if found is None:
        raise RenderFaults([f"{_rel(root, app_page_path(root))}:1: no nav.site-bar to make the "
                            "site's bar from"])
    bar = found.group(0)
    for of_the_app in (' hidden>', ' target="_blank" rel="noopener"', ' aria-current="page"'):
        bar = bar.replace(of_the_app, ">" if of_the_app.endswith(">") else "")
    return bar.replace(f'href="{current}"', f'href="{current}" aria-current="page"')


def landing(root):
    """The landing page's files, {path: bytes}: landing/landing.html with the site's bar, its style
    sheet and its pictures (`picture:<name>`, the documentation's own) at their addresses."""
    source = user_dir(root) / "landing"
    css = (_tokens(root, "landing.css")
           + (source / "landing.css").read_text(encoding="utf-8")).encode("utf-8")
    css_path = assets_dir(root) / "landing.css"
    text = (source / "landing.html").read_text(encoding="utf-8")
    text = text.replace("{site-bar}\n", site_bar(root, "/"))
    text = text.replace("{landing.css}", asset_address(css_path, css))
    faults = []

    def picture(match):
        path = pictures_dir(root) / f"{match.group(1)}.png"
        if not path.is_file():
            faults.append(f"{_rel(root, source / 'landing.html')}:1: no picture {match.group(1)}")
            return ""
        data = path.read_bytes()
        width, height = png_size(data)
        return (f'src="{asset_address(path, data)}" width="{width // 2}" '
                f'height="{height // 2}"')

    text = re.sub(rf'src="picture:({NAME})"', picture, text)
    if faults:
        raise RenderFaults(faults)
    text = text.replace("<body>", f"<body>{SHOWN_AS_WRITTEN[0]}")
    text = text.replace("</body>", f"{SHOWN_AS_WRITTEN[1]}</body>")
    return {css_path: css, landing_path(root): text.encode("utf-8")}


def _nav_title(page, pages, order):
    return order.get("nav_titles", {}).get(page) or pages[page].title


def _site_nav(entry, pages, order):
    """The navigation every page carries: the how-to pages in their order, then the reference
    pages by group. One link a line, each line marked `docs-nav` for the documentation check."""
    from markdown_it.common.utils import escapeHtml

    def item(page, label):
        current = ' aria-current="page"' if page == entry.page else ""
        return f'<li class="docs-nav"><a href="/docs/{page}"{current}>{escapeHtml(label)}</a></li>'

    lines = ['<nav class="site-nav" id="all-pages" aria-label="All pages">',
             '<p class="nav-label">How-to</p>', "<ol>"]
    lines += [item(page, f"{number}. {_nav_title(page, pages, order)}")
              for number, page in enumerate(order["how_to"], 1)]
    lines += ["</ol>", '<p class="nav-label">Reference</p>']
    for group in order["reference"]:
        lines += [f'<p class="nav-group">{escapeHtml(group["group"])}</p>', "<ul>"]
        lines += [item(page, _nav_title(page, pages, order)) for page in group["pages"]]
        lines.append("</ul>")
    lines.append("</nav>")
    return "\n".join(lines) + "\n"


def _page_toc(md, tokens, address):
    """The list of a page's sections (its second-level headings), when it has two or more."""
    from markdown_it.common.utils import escapeHtml

    heads = [(tokens[i].attrGet("id"), _inline_text(tokens[i + 1]))
             for i, t in enumerate(tokens) if t.type == "heading_open" and t.tag == "h2"]
    if len(heads) < 2:
        return ""
    lines = ['<nav class="page-toc" aria-label="On this page">', "<h2>On this page</h2>", "<ul>"]
    lines += [f'<li class="docs-nav"><a href="{address}#{anchor}">{escapeHtml(text)}</a></li>'
              for anchor, text in heads]
    lines += ["</ul>", "</nav>"]
    return "\n".join(lines) + "\n"


def _crumb(entry, order):
    from markdown_it.common.utils import escapeHtml

    how_to = order["how_to"]
    if entry.page in how_to:
        return (f'<p class="docs-crumb">How-to · page {how_to.index(entry.page) + 1} of '
                f"{len(how_to)}</p>\n")
    for group in order["reference"]:
        if entry.page in group["pages"]:
            return f'<p class="docs-crumb">Reference · {escapeHtml(group["group"])}</p>\n'
    return ""


def _page_html(md, root, entry, pages, order, css, css_address):
    from markdown_it.common.utils import escapeHtml
    from markdown_it.token import Token

    how_to = order["how_to"]
    tokens = entry.tokens
    number = how_to.index(entry.page) + 1 if entry.page in how_to else None
    if number is not None:
        tokens[1].children.insert(0, Token("text", "", 0, content=f"{number}. "))
    title = md.renderer.renderInlineAsText(tokens[1].children, md.options, {})
    head_title = title if entry.page == order["contents"] else f"{title} · {SITE}"
    address = ("/docs" if entry.page in (order["contents"], order["not_found"])
               else f"/docs/{entry.page}")
    toc = _page_toc(md, tokens, address)
    body = md.renderer.render(_lay_tables(tokens), md.options, {})
    ending = ""
    if number is not None:
        steps = []
        if number > 1:
            before = how_to[number - 2]
            steps.append(f'<p class="docs-nav"><span>Previous</span><a href="/docs/'
                         f'{before}">{escapeHtml(f"{number - 1}. " + pages[before].title)}</a></p>')
        if number < len(how_to):
            following = how_to[number]
            steps.append(f'<p class="docs-next"><span>Next</span><a href="/docs/'
                         f'{following}">{escapeHtml(f"{number + 1}. " + pages[following].title)}'
                         "</a></p>")
        ending = '<div class="docs-step">\n' + "\n".join(steps) + "\n</div>\n"
    inputs = recorded_inputs(root, entry.page, css=css)
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<meta name="penguin-docs-inputs" content="{inputs}">\n'
            f"<title>{escapeHtml(head_title)}</title>\n"
            f'<link rel="stylesheet" href="{css_address}">\n'
            f"</head>\n<body>{SHOWN_AS_WRITTEN[0]}\n"
            f"{site_bar(root, '/docs')}"
            f'<div class="site-jump"><p class="docs-nav"><a id="site-jump" href="{address}#all-pages">All pages</a></p></div>\n'
            '<div class="site">\n'
            f"{_site_nav(entry, pages, order)}"
            f'<main class="docs">\n{_crumb(entry, order)}{body}{ending}</main>\n'
            f"{toc}</div>\n{SHOWN_AS_WRITTEN[1]}</body>\n</html>\n").encode("utf-8")


# ---- help texts -------------------------------------------------------------------------------------

def _front_matter(text):
    """(screens, body, lines of front matter) or None when the front matter is missing or holds
    anything but `screens`."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None
    fields = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    if set(fields) != {"screens"} or not fields["screens"]:
        return None
    return fields["screens"].split(), "\n".join(lines[end + 1:]), end + 1


def _runs(children, where, faults):
    """The runs of an inline's children: {text} and {bold}, adjacent text joined; anything else
    is a fault."""
    runs, bold = [], None
    def add(kind, text):
        if runs and kind in runs[-1]:
            runs[-1][kind] += text
        else:
            runs.append({kind: text})
    for child in children:
        if child.type in ("text", "softbreak"):
            text = child.content if child.type == "text" else " "
            if bold is None:
                add("text", text)
            else:
                bold += text
        elif child.type == "strong_open" and bold is None:
            bold = ""
        elif child.type == "strong_close" and bold is not None:
            runs.append({"bold": bold})
            bold = None
        elif child.type == "html_inline":
            faults.append(f"{where}: a help text holds no HTML")
            return runs
        elif child.type == "image":
            faults.append(f"{where}: a help text holds no picture")
            return runs
        elif child.type == "link_open":
            faults.append(f"{where}: the only link is the last line")
            return runs
        else:
            faults.append(f"{where}: a help text holds only text and **bold**")
            return runs
    return runs


def _help_text(md, root, path, pages, faults):
    """One help text as the module holds it, with its link's published address; None after a
    fault."""
    rel = _rel(root, path)
    source = path.read_bytes()
    parsed = _front_matter(source.decode("utf-8"))
    if parsed is None:
        faults.append(f"{rel}:1: a help text starts with front matter holding screens")
        return None
    screens, body, offset = parsed
    count = len(faults)
    for key in screens:
        if not SCREEN_KEY_RE.match(key):
            faults.append(f"{rel}:2: a screen key is step:<step>, advanced or "
                          f"config:<section>/<screen>: {key}")
    tokens = md.parse(body)
    at = lambda token: f"{rel}:{offset + (token.map[0] if token.map else 0) + 1}"
    if not (tokens and tokens[0].type == "heading_open" and tokens[0].tag == "h1"):
        faults.append(f"{rel}:{offset + 1}: a help text starts with its # title")
        return None
    title = "".join(c.content for c in tokens[1].children if c.type in ("text", "code_inline"))
    if len(title) > HELP_TITLE_MAX:
        faults.append(f"{at(tokens[0])}: the title has {len(title)} characters; at most "
                      f"{HELP_TITLE_MAX}")
    blocks, index, lists = [], 3, 0
    while index < len(tokens):
        token = tokens[index]
        if token.type == "paragraph_open":
            blocks.append(("p", token, tokens[index + 1]))
            index += 3
        elif token.type == "bullet_list_open":
            lists += 1
            close = next(i for i in range(index + 1, len(tokens))
                         if tokens[i].type == "bullet_list_close" and tokens[i].level == token.level)
            items, inner = [], tokens[index + 1:close]
            for i, t in enumerate(inner):
                if t.type in ("bullet_list_open", "ordered_list_open") or (
                        t.type not in ("list_item_open", "list_item_close", "paragraph_open",
                                       "paragraph_close", "inline")):
                    faults.append(f"{at(t if t.map else token)}: a help text holds only "
                                  "paragraphs and one bullet list")
                    return None
                if t.type == "inline":
                    items.append(t)
            blocks.append(("ul", token, items))
            index = close + 1
        else:
            rule = {"heading_open": "a help text has no heading but its title",
                    "table_open": "a help text holds no table",
                    "html_block": "a help text holds no HTML"}.get(
                        token.type, "a help text holds only paragraphs and one bullet list")
            faults.append(f"{at(token)}: {rule}")
            return None
    if lists > 1:
        faults.append(f"{rel}:{offset + 1}: at most one bullet list")
    last = blocks.pop() if blocks else None
    link = None
    children = last[2].children if last and last[0] == "p" else []
    if (len(children) >= 2 and children[0].type == "link_open"
            and children[-1].type == "link_close"
            and all(c.type in ("text", "softbreak") for c in children[1:-1])):
        target = children[0].attrGet("href") or ""
        href, address, fault = _resolve(target, pages, "not-found")
        words = "".join(c.content if c.type == "text" else " " for c in children[1:-1])
        if fault == LINK_RULE:
            faults.append(f"{at(last[1])}: {HELP_LINK_RULE}")
        elif fault:
            faults.append(f"{at(last[1])}: {fault}")
        else:
            page = address.split("#")[0]
            want = f"Read more: {_display_title(page, pages)}"
            if words != want:
                faults.append(f'{at(last[1])}: the link\'s words are "{want}"')
            link = {"text": words, "href": href, "address": address}
    else:
        faults.append(f"{at(last[1]) if last else rel + ':1'}: {HELP_LINK_RULE}")
    out_blocks, words = [], 0
    for kind, token, content in blocks:
        where = at(token)
        if kind == "p":
            runs = _runs(content.children, where, faults)
            out_blocks.append({"p": runs})
            words += sum(len(next(iter(r.values())).split()) for r in runs)
        else:
            items = [_runs(item.children, where, faults) for item in content]
            out_blocks.append({"ul": items})
            words += sum(len(next(iter(r.values())).split()) for runs in items for r in runs)
    if len(out_blocks) > HELP_BLOCKS_MAX:
        faults.append(f"{rel}:{offset + 1}: the body has {len(out_blocks)} blocks; at most "
                      f"{HELP_BLOCKS_MAX}")
    if words > HELP_WORDS_MAX:
        faults.append(f"{rel}:{offset + 1}: the body has {words} words; at most {HELP_WORDS_MAX}")
    if len(faults) > count or link is None:
        return None
    return {"title": title, "screens": screens, "blocks": out_blocks,
            "link": {"text": link["text"], "href": link["href"]},
            "source": hashlib.sha256(source).hexdigest()}, link["address"]


def _display_title(page, pages):
    """A page's title as a help text's link names it: the source's title, without a how-to
    page's number ("Read more: Set up a printer")."""
    return pages[page].title


def help_module(texts):
    body = json.dumps(dict(sorted(texts.items())), indent=2, ensure_ascii=False)
    return ("// Made by docs/user/render.py from docs/user/help/*.md: do not edit; run\n"
            "// `make -C docs/user render`. For each help id: title, screens (its screen keys),\n"
            "// blocks ({p: [runs]} or {ul: [[runs], ...]}, a run being {text} or {bold}, drawn as\n"
            "// text), link ({text, href}) and source (the SHA-256 of its Markdown).\n"
            f"export const SCREEN_HELP_TEXTS = Object.freeze({body});\n").encode("utf-8")


def help_texts_of_module(module):
    """The help texts a module holds, read back (for tests)."""
    start = module.index("Object.freeze(") + len("Object.freeze(")
    return json.loads(module[start:module.rindex(");")])


# ---- the whole run --------------------------------------------------------------------------------

@dataclass
class Result:
    outputs: dict          # path: bytes, every output with what it must hold
    strays: list           # rendered pages whose source is gone


def _redirect_faults(root, pages):
    faults = []
    data = json.loads((user_dir(root) / "redirects.json").read_text(encoding="utf-8"))
    for row in data.get("guides", []):
        page, _, own = row["to"].removeprefix("/docs/").partition("#")
        page = page if row["to"] != "/docs" else "index"
        if page not in pages:
            faults.append(f"docs/user/redirects.json:1: {row['from']}: no documentation page {page}")
            continue
        for anchor in ([own] if own else []) + list(row.get("anchors", [])):
            if anchor not in pages[page].ids:
                faults.append(f"docs/user/redirects.json:1: {row['from']}: {page} has no anchor "
                              f"{anchor}")
    for row in data.get("docs", []):
        _href, _address, fault = _resolve(f"{row['to'].replace('#', '.md#', 1)}"
                                          if "#" in row["to"] else f"{row['to']}.md", pages, "")
        if fault:
            faults.append(f"docs/user/redirects.json:1: {row['from']}: {fault}")
    return faults


def render(root=ROOT):
    """Every output, in memory. Raises RenderFaults with every fault of the run."""
    root = Path(root)
    md = _markdown()
    md.add_render_rule("image", _render_image)
    md.add_render_rule("code_inline", _render_code_inline)
    order = _order(root)
    pictures = _pictures(root)
    table = json.loads(settings_table_path(root).read_text(encoding="utf-8"))
    faults = []
    css = docs_css(root)
    css_address = asset_address(assets_dir(root) / "docs.css", css)
    pages = {}
    for path in sorted((user_dir(root) / "pages").glob("*.md")):
        pages[path.stem] = _parse_page(md, root, path.stem, path, table, faults)
    labels = order.get("nav_titles", {})
    if not isinstance(labels, dict):
        faults.append("docs/user/order.json:1: nav_titles is an object of page id to label")
        order["nav_titles"] = labels = {}
    for page, label in sorted(labels.items()):
        if page not in pages:
            faults.append(f"docs/user/order.json:1: nav_titles names {page}, which is no page")
        elif not isinstance(label, str) or not label.strip():
            faults.append(f"docs/user/order.json:1: the nav_titles label of {page} is empty")
    for page, entry in pages.items():
        number = order["how_to"].index(page) + 1 if page in order["how_to"] else None
        entry.display = f"{number}. {entry.title}" if number else entry.title
    for entry in pages.values():
        _check_page(root, entry, pages, pictures, order["not_found"], faults)
    faults += _redirect_faults(root, pages)
    texts, addresses = {}, set()
    for path in sorted((user_dir(root) / "help").glob("*.md")):
        made = _help_text(md, root, path, pages, faults)
        if made:
            texts[path.stem], address = made
            addresses.add(address)
    if faults:
        raise RenderFaults(faults)
    outputs = {assets_dir(root) / "docs.css": css, help_module_path(root): help_module(texts),
               **landing(root)}
    for page, entry in pages.items():
        outputs[pages_dir(root) / f"{page}.html"] = _page_html(md, root, entry, pages, order,
                                                               css, css_address)
    links = docs_links_path(root)
    if links.exists():
        for found in DOCS_LINK_RE.findall(links.read_text(encoding="utf-8")):
            rest = found.removeprefix("/docs").removeprefix("/")
            addresses.add(rest if not rest.startswith("#") and rest else "index" + rest)
    published = json.loads(published_path(root).read_text(encoding="utf-8"))
    if not addresses <= set(published["addresses"]):
        published["addresses"] = sorted(set(published["addresses"]) | addresses)
        outputs[published_path(root)] = (json.dumps(published, indent=2, ensure_ascii=False)
                                         + "\n").encode("utf-8")
    strays = [p for p in sorted(pages_dir(root).glob("*.html")) if p.stem not in pages] \
        if pages_dir(root).is_dir() else []
    return Result(outputs, strays)


def _differences(root, result):
    lines = []
    for path, data in result.outputs.items():
        if not path.exists() or path.read_bytes() != data:
            lines.append(f"{_rel(root, path)} differs from its sources")
    lines += [f"{_rel(root, p)} has no source" for p in result.strays]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--stub-pictures", action="store_true")
    mode.add_argument("--versions", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.versions:
        faults = check_versions()
        print("\n".join(faults) if faults else "render: markdown-it-py 3.0.0 and "
              "mdit-py-plugins 0.4.0, as pinned")
        return 1 if faults else 0
    if args.stub_pictures:
        written = stub_pictures(root)
        print(f"render: {len(written)} stub pictures written")
        return 0
    try:
        result = render(root)
    except RenderFaults as faults:
        print("\n".join(faults.faults))
        print(f"render: {len(faults.faults)} faults; nothing written")
        return 1
    differences = _differences(root, result)
    if args.check:
        print("\n".join(differences) if differences else "render-check: every output is current")
        return 1 if differences else 0
    written = 0
    for path, data in result.outputs.items():
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            written += 1
    for stray in result.strays:
        stray.unlink()
    print(f"render: {sum(1 for p in result.outputs if p.suffix == '.html')} pages; {written} "
          f"files written, {len(result.strays)} removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
