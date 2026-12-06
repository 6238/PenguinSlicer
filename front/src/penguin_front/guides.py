"""Guide pages: `GET /guides/<guide>` (README-details.md, "Guide pages";
contracts/wizard-front-server.md, "`GET /guides/<guide>`").

A guide page is a document for people who use PenguinSlicer, served to anyone with the
address: it needs no sign-in, so that a link to it can be passed around. Each is one file of
the folder `guide_pages` beside this module, made from a guide of `docs/guides/` by
`front/scripts/render_guide.py` and read once at start. A page is whole in its one file (its
stylesheet in its head, its fonts in the stylesheet as `data:` addresses) and holds no
script, and its content security policy allows exactly that and nothing fetched.
"""

import re
from pathlib import Path

from flask import Response, request

from .answers import target_path
from .context import context
from .errors import FrontError

FOLDER = Path(__file__).parent / "guide_pages"
#: A guide's name in its address: the file's name without `.html`.
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
#: The policy of a guide page: its own inline stylesheet and the fonts inside it, no script,
#: nothing fetched, no form, and no page may show it in a frame.
CSP = ("default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
_SOURCE = re.compile(rb'<meta name="penguin-guide-source-sha256" content="([0-9a-f]{64})">')


def load(folder=FOLDER):
    """The guide pages of `folder`, as {name: the page's bytes}."""
    return {path.stem: path.read_bytes() for path in sorted(Path(folder).glob("*.html"))
            if NAME.fullmatch(path.stem)}


def source_of(page):
    """The SHA-256 of the Markdown `page` was made from, as the page records it, or None."""
    found = _SOURCE.search(page)
    return None if found is None else found.group(1).decode("ascii")


def register(app):
    app.add_url_rule("/guides/<guide>", "guide_page", page, methods=["GET"])


def page(guide):
    served = context()["guide_pages"].get(guide)
    if served is None:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()} is not offered")
    response = Response(served, 200, content_type="text/html; charset=utf-8")
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
