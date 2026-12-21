"""The old guide pages' addresses: `GET /guides/<guide>`, a permanent redirect to the
documentation page that holds the guide now (docs/specs/2026-12-21-documentation-design-
details.md, "Redirects, the anchors they keep, and published addresses";
contracts/wizard-front-server.md, "To be built: the user documentation").

Each answers `301` with its `Location` and a day's cache. A `Location` carries no fragment but
the one its row names, so a browser keeps the old address's fragment
(`/guides/printer-connector#restart-it` lands on `/docs/run-the-printer-connector#restart-it`).
Any other name is `404` `front.no_such_request`. The redirects have no end date: the old
addresses are public, printed in pages of before and in links people kept.

The rows are `docs/user/redirects.json`'s `guides`, with the anchors each new page keeps; the
front server's image holds `front/` only, so they are written here as well, and the suite holds
the two equal (tests/test_docs.py).
"""

from flask import redirect, request

from .answers import page_file, target_path
from .docs import REDIRECT_CACHE
from .errors import FrontError

#: {old guide's name: the new address}.
REDIRECTS = {
    "printer-connector": "/docs/run-the-printer-connector",
    "bambu-lab-printer-ready": "/docs/printer-models",
    "first-prints-on-a-new-model": "/docs/printer-models#first-prints-on-a-new-model",
    "petg-profiles": "/docs/built-in-profiles",
}


def register(app):
    app.add_url_rule("/guides/<guide>", "guide_redirect", moved, methods=["GET"])


def moved(guide):
    location = REDIRECTS.get(guide)
    if location is None:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()} is not offered")
    response = page_file(redirect(location, 301), REDIRECT_CACHE)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
