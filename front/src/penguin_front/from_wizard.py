"""Requests from other sites (README-details.md, "Requests from other sites";
contracts/wizard-front-server.md, "The wizard's mark and the origin").

Hosted (an `https` `PENGUIN_BASE_URL`), every request that changes something (every method
but `GET` and `HEAD`, the connector's requests under `/printer/` apart, which go to the relay
before the application sees them, and the owner's signature of a connector version, which a script sends and
only the owner can make, `connector_signing`) must carry the wizard's mark, `X-PenguinSlicer-Wizard: 1`,
which no other site's page can add, since the front server lets no other site make such a
request, and must come from the front server's own address: its `Origin`, when present, is
that address exactly; when absent, `Sec-Fetch-Site` is `same-origin`. A request failing
either is answered `403` `front.not_from_wizard`, with a `refused` line.

On one machine neither is checked, as the guide says ("Requests from other sites"): there is
no other site and no real cookie to protect, and the address a browser uses there
(`localhost`, a forwarded port) need not be `PENGUIN_BASE_URL`, which would refuse every
honest request. The page sends the mark everywhere from phase 2.
"""

from flask import request

from .answers import target_path
from .connector_signing import SIGNING
from .context import context
from .errors import FrontError

MARK_HEADER = "X-PenguinSlicer-Wizard"
MARK = "1"
#: The methods that change nothing, and so need no mark.
UNCHANGING = ("GET", "HEAD")
#: The most of a value from the browser a refusal line holds.
_LINE_VALUE_CHARS = 200


def register(app):
    app.before_request(check)


def check():
    """Before every request the application offers, hosted: a changing one without the mark,
    or from another address, is refused. A request no route matches is left to be answered
    `404` as any other."""
    settings = context()["settings"]
    if request.method in UNCHANGING or request.url_rule is None or request.endpoint == SIGNING \
            or not settings.base_url.startswith("https://"):
        return
    why = None
    if request.headers.get(MARK_HEADER) != MARK:
        why = "no wizard's mark"
    else:
        origin = request.headers.get("Origin")
        if origin is not None and origin != settings.base_url:
            why = "an Origin other than the front server's own address"
        elif origin is None and request.headers.get("Sec-Fetch-Site") != "same-origin":
            why = "no Origin, and Sec-Fetch-Site is not same-origin"
    if why is None:
        return
    path = target_path()
    context()["log"].write(
        "refused", reason="not_from_wizard", why=why, method=request.method, path=path,
        origin=_cut(request.headers.get("Origin")),
        sec_fetch_site=_cut(request.headers.get("Sec-Fetch-Site")))
    raise FrontError("front.not_from_wizard", f"{request.method} {path}: {why}")


def _cut(value):
    return value if value is None else value[:_LINE_VALUE_CHARS]
