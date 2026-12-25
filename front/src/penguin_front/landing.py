"""The landing page: `GET /` (contracts/wizard-front-server.md, "The landing page").

One file, `landing.html` beside this module, rendered from `docs/user/landing/` by the
documentation's renderer and committed; its style sheet and pictures are assets of the
documentation site (docs.py), under their hashed names. It is read once, at the start.

Served to anyone, as the documentation is: no sign-in is read, no cookie is set, `no-cache` with
an `ETag`. Its policy lets it load its own style sheet and pictures, and run its one inline script
by that script's SHA-256 alone. Each answer writes `landing_page`, held to the documentation
site's count of lines an hour.

With `in=onshape` the answer is the page in Onshape's panel (panel.py): that address is the one
registered with the Onshape app.
"""

import base64
import hashlib
import re
from pathlib import Path

from flask import Response, request

from .answers import page_file
from .context import EXTENSION, context
from .docs import PAGE_CACHE, etag_of
from .panel import panel_page

FILE = Path(__file__).parent / "landing.html"
_SCRIPT = re.compile(rb"<script>(.*?)</script>", re.S)
_POLICY = ("default-src 'none'; style-src 'self'; img-src 'self'; script-src {scripts}; "
           "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def policy_of(page):
    """The page policy, naming each inline script of `page` by its hash."""
    hashes = [base64.b64encode(hashlib.sha256(script).digest()).decode("ascii")
              for script in _SCRIPT.findall(page)]
    return _POLICY.format(scripts=" ".join(f"'sha256-{found}'" for found in hashes) or "'none'")


def register(app):
    page = FILE.read_bytes()
    app.extensions[EXTENSION]["landing"] = (page, etag_of(page), policy_of(page))
    app.add_url_rule("/", "landing_page", landing_page, methods=["GET"])


def landing_page():
    if request.args.get("in") == "onshape":
        return panel_page()
    page, tag, policy = context()["landing"]
    context()["docs_lines"].write("landing_page")
    if request.if_none_match.contains_weak(tag):
        response = Response(status=304)
    else:
        response = Response(page, 200, content_type="text/html; charset=utf-8")
    response.set_etag(tag)
    response.headers["Content-Security-Policy"] = policy
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return page_file(response, PAGE_CACHE)
