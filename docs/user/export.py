"""The export: the rendered documentation as plain files, for a reader who has no repository
(README.md; the design's details, "The export and the cold reader").

    python export.py --out <folder>       make -C docs/user export OUT=<folder>

It writes into `<folder>`, which must be empty or not yet exist:
- every rendered page but the missing-page page, as `<page>.html` (the contents page is
  `index.html`), with each address of `/docs` rewritten to the file beside it: `/docs` to
  `index.html`, `/docs/<page>#<anchor>` to `<page>.html#<anchor>`, and an asset's address
  `/docs/assets/<name>.<hash>.<ext>` to `assets/<name>.<ext>`;
- the stylesheet and every picture under `assets/`, byte for byte;
- `READING-ORDER.txt`: the contents page, the how-to pages in their order, then the reference
  pages in the contents' groups, each with its title and its file;
- `help-texts.txt`: every help text as plain text under its help id and screen keys, for the
  review of voice and audience only (the cold reader's copy leaves it out).

Nothing else: no source, no spec, no address of the repository. A page whose address cannot be
rewritten (an asset under another hash than its file's, a page that is not exported, an address
that is neither `/docs` nor `https://`) is refused, naming the page and the address, and then
nothing is written. Standard library only, but for the renderer's path helpers (render.py,
which imports its Markdown library only to parse).
"""

import argparse
import hashlib
import json
import re
import sys
from html import unescape
from pathlib import Path

import render

LINK = re.compile(r'(\b(?:href|src)=")([^"]*)(")')
ASSET = re.compile(r"/docs/assets/([a-z0-9]+(?:-[a-z0-9]+)*)\.([0-9a-f]{12})(\.[a-z0-9]+)")
PAGE = re.compile(r"/docs(?:/([a-z0-9]+(?:-[a-z0-9]+)*))?(#[A-Za-z0-9_-]+)?")
TITLE = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.S)


class ExportFault(Exception):
    """The export cannot be made; the message says why. Nothing was written."""


def _assets(root):
    """{plain name: bytes} of the stylesheet and every picture: the CSS and PNG files only, since
    the pictures' folder also holds the pictures command's manifest.json, which is no asset."""
    found = {}
    for folder, pattern in ((render.assets_dir(root), "docs.css"), (render.pictures_dir(root), "*.png")):
        for path in sorted(folder.glob(pattern)) if folder.is_dir() else ():
            if path.is_file():
                found[path.name] = path.read_bytes()
    return found

SITE_BAR = re.compile(r'<nav class="site-bar".*?</nav>\n', re.S)


def _rewrite(page, html, pages, assets):
    """`html` without the site's bar, whose links lead out of the documentation, with every address
    rewritten to the files beside it, and the faults found."""
    html = SITE_BAR.sub("", html)
    faults = []

    def one(match):
        target = match.group(2)
        if target.startswith("https://"):
            return match.group(0)
        asset = ASSET.fullmatch(target)
        if asset:
            name, digest, ext = asset.groups()
            data = assets.get(name + ext)
            if data is None:
                faults.append(f"{page}.html: {target} names no asset")
            elif hashlib.sha256(data).hexdigest()[:12] != digest:
                faults.append(f"{page}.html: {target} is not {name}{ext} as rendered")
            return f"{match.group(1)}assets/{name}{ext}{match.group(3)}"
        link = PAGE.fullmatch(target)
        if link:
            name, anchor = link.group(1) or "index", link.group(2) or ""
            if name not in pages:
                faults.append(f"{page}.html: {target} names no page")
            return f"{match.group(1)}{name}.html{anchor}{match.group(3)}"
        faults.append(f"{page}.html: {target} is no address of /docs")
        return match.group(0)

    return LINK.sub(one, html), faults


def _title(html):
    found = TITLE.search(html)
    return unescape(re.sub(r"<[^>]+>", "", found.group(1))).strip() if found else ""


def _reading_order(order, titles):
    lines = ["PenguinSlicer documentation: the reading order", "",
             f"Start with the contents: {titles[order['contents']]}  index.html", "",
             "How-to pages, read these in order:"]
    lines += [f"  {titles[page]}  {page}.html" for page in order["how_to"]]
    lines += ["", "Reference pages, read after the how-to pages:"]
    for group in order["reference"]:
        lines += ["", group["group"]]
        lines += [f"  {titles[page]}  {page}.html" for page in group["pages"]]
    if order.get("unlinked"):
        lines += ["", "Pages no other page links to, for whoever is given the address"]
        lines += [f"  {titles[page]}  {page}.html" for page in order["unlinked"]]
    return "\n".join(lines) + "\n"


def _runs(runs):
    return "".join(run.get("text", run.get("bold", "")) for run in runs)


def _help_texts(module):
    texts = render.help_texts_of_module(module)
    out = ["The help texts, each under its help id and the screens it covers.", ""]
    for help_id, text in texts.items():
        out += [f"{help_id} (screens: {' '.join(text['screens'])})", text["title"], ""]
        for block in text["blocks"]:
            if "p" in block:
                out.append(_runs(block["p"]))
            else:
                out += [f"- {_runs(item)}" for item in block["ul"]]
            out.append("")
        out += [f"{text['link']['text']} ({text['link']['href']})", "", ""]
    return "\n".join(out).rstrip("\n") + "\n"


def export(root, out):
    """Writes the export of the checkout at `root` into `out`; raises ExportFault."""
    root, out = Path(root), Path(out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ExportFault(f"export: {out} is not empty; give an empty or new folder")
    order = json.loads((render.user_dir(root) / "order.json").read_text(encoding="utf-8"))
    names = [order["contents"], *order["how_to"],
             *(page for group in order["reference"] for page in group["pages"]),
             *order.get("unlinked", [])]
    source = render.pages_dir(root)
    html = {}
    for name in names:
        path = source / f"{name}.html"
        if not path.is_file():
            raise ExportFault(f"export: {path.relative_to(root)} is not rendered")
        html[name] = path.read_text(encoding="utf-8")
    assets = _assets(root)
    pages, faults = {}, []
    for name in names:
        pages[name], found = _rewrite(name, html[name], set(names), assets)
        faults += found
    if faults:
        raise ExportFault("export: nothing written:\n" + "\n".join(faults))
    titles = {name: _title(text) for name, text in html.items()}
    module = render.help_module_path(root).read_text(encoding="utf-8")
    help_texts = _help_texts(module)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for name, text in pages.items():
        (out / f"{name}.html").write_text(text, encoding="utf-8")
    for name, data in assets.items():
        (out / "assets" / name).write_bytes(data)
    (out / "READING-ORDER.txt").write_text(_reading_order(order, titles), encoding="utf-8")
    (out / "help-texts.txt").write_text(help_texts, encoding="utf-8")


def main(argv=None):
    parse = argparse.ArgumentParser(prog="export.py", description=__doc__.splitlines()[0])
    parse.add_argument("--out", required=True, help="an empty or new folder")
    args = parse.parse_args(argv)
    if not args.out:
        print("export: give the folder to write into: make -C docs/user export OUT=<folder>",
              file=sys.stderr)
        return 2
    try:
        export(render.ROOT, args.out)
    except ExportFault as fault:
        print(fault, file=sys.stderr)
        return 1
    print(f"export: the documentation is in {Path(args.out).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
