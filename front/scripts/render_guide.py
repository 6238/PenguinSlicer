"""Render one guide of `docs/guides/` as the page the front server serves at
`GET /guides/<guide>` (README-details.md, "Guide pages").

    python3 front/scripts/render_guide.py docs/guides/petg-profiles.md

The page is one file with nothing fetched from anywhere: the stylesheet is in its head and
the four fonts are in the stylesheet as `data:` addresses, and it holds no script. It is
written to `front/src/penguin_front/guide_pages/<the guide's name>.html` and committed; the
front server's image is built from that file and never runs this script.

The look is the owner's house style for documents, and the renderer and stylesheet are those
of the owner's document viewer, read from where the machine this is run on keeps them
(`--viewer`, `--share`). Run it where they exist, with a Python that has `markdown-it-py`,
whenever the guide's Markdown changes: the page records the SHA-256 of the Markdown it was
made from, and the front server's suite fails while the two disagree.

A guide that is served must be readable by itself: this script refuses one that links to a
file beside it, since such a link leads nowhere from the served page.
"""

import argparse
import hashlib
import html
import importlib.machinery
import importlib.util
import re
import sys
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]
OUT = CHECKOUT / "front" / "src" / "penguin_front" / "guide_pages"
#: The line of the page that records what it was made from; `guides.source_of` reads it.
SOURCE_META = '<meta name="penguin-guide-source-sha256" content="%s">'


def load_viewer(path, share):
    loader = importlib.machinery.SourceFileLoader("house_viewer", str(path))
    spec = importlib.util.spec_from_loader("house_viewer", loader)
    viewer = importlib.util.module_from_spec(spec)
    loader.exec_module(viewer)
    viewer.SHARE = str(share)
    return viewer


def render(markdown, viewer):
    title = re.search(r"^# (.+)$", markdown, re.M)
    if title is None:
        raise SystemExit("the guide has no first heading to take its title from")
    relative = [target for target in re.findall(r"\]\(([^)\s]+)", markdown)
                if not target.startswith(("https://", "#"))]
    if relative:
        raise SystemExit("the guide links to what the served page cannot reach: "
                         + ", ".join(sorted(set(relative))))
    body, mermaid = viewer.render_markdown(markdown)
    if mermaid or "<script" in body.lower():
        raise SystemExit("the guide holds a diagram or a script, which the served page's "
                         "content security policy does not allow")
    head = viewer.page_head(title.group(1).strip())
    stamp = SOURCE_META % hashlib.sha256(markdown.encode("utf-8")).hexdigest()
    head = head.replace("<title>", stamp + "\n<title>", 1)
    if stamp not in head:
        raise SystemExit("the viewer's head has no <title> to put the record before")
    return head + body + "\n</body>\n</html>\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("guide", type=Path, help="the guide's Markdown file")
    parser.add_argument("--viewer", type=Path, default=Path("/usr/local/bin/viewer-http"))
    parser.add_argument("--share", type=Path, default=Path("/usr/local/share/viewer"))
    args = parser.parse_args(argv)
    page = render(args.guide.read_text(encoding="utf-8"), load_viewer(args.viewer, args.share))
    OUT.mkdir(exist_ok=True)
    out = OUT / (args.guide.stem + ".html")
    out.write_text(page, encoding="utf-8")
    print(f"{out.relative_to(CHECKOUT)}: {len(page.encode('utf-8'))} bytes, "
          f"title {html.unescape(re.search('<title>(.*?)</title>', page).group(1))!r}")


if __name__ == "__main__":
    sys.exit(main())
