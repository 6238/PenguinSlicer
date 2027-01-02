"""Requests from other sites (README-details.md, "Requests from other sites";
contracts/wizard-front-server.md, "The wizard's mark and the origin").

Hosted (an `https` `PENGUIN_BASE_URL`), every request that changes something (every method
but `GET` and `HEAD`, the connector's requests under `/printer/` apart, which go to the relay
before the application sees them, and the owner's signature of a connector version, which a script sends and
only the owner can make, `connector_signing`) must carry the wizard's mark, `X-PenguinSlicer-Wizard: 1`,
which no other site's page can add, since the front server lets no other site make such a
request, and must come from the front server's own address: its `Origin`, when present, is
that address exactly; when absent, `Sec-Fetch-Site` is `same-origin`. A request failing
either is answered `403` `front.not_from_wizard`, with a `refused` line. A request the front
server makes itself for a person (acting.py) needs neither, and is let through only to the
endpoints of `acting.ALLOWED`.

On one machine neither is checked, as the guide says ("Requests from other sites"): there is
no other site and no real cookie to protect, and the address a browser uses there
(`localhost`, a forwarded port) need not be `PENGUIN_BASE_URL`, which would refuse every
honest request. The page sends the mark everywhere from phase 2.
"""

from flask import request

from .acting import ALLOWED, acting_now
from .answers import target_path
from .connector_signing import SIGNING
from .context import context
from .errors import FrontError

MARK_HEADER = "X-PenguinSlicer-Wizard"
MARK = "1"
#: The endpoints that no page of the wizard's asks, each with a check of its own: a script with
#: the owner's signature, Claude's connecting page (`from_elsewhere`), and Claude with a sealed
#: code, a token or a secret address.
EXEMPT = frozenset({SIGNING, "claude_connect", "claude_token", "claude_file"})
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
    if acting_now() is not None:
        if request.url_rule is not None and request.endpoint not in ALLOWED:
            raise FrontError("front.no_such_request",
                             f"{request.method} {target_path()} is not asked for a person")
        return
    if request.method in UNCHANGING or request.url_rule is None or request.endpoint in EXEMPT \
            or not settings.base_url.startswith("https://"):
        return
    why = "no wizard's mark" if request.headers.get(MARK_HEADER) != MARK else from_elsewhere()
    if why is None:
        return
    write_refused(why)
    raise FrontError("front.not_from_wizard", f"{request.method} {target_path()}: {why}")


def from_elsewhere():
    """Why the request did not come from the front server's own address, or None when it did,
    and always on one machine."""
    settings = context()["settings"]
    origin = request.headers.get("Origin")
    if not settings.hosted or origin == settings.base_url:
        return None
    if origin is not None:
        return "an Origin other than the front server's own address"
    if request.headers.get("Sec-Fetch-Site") != "same-origin":
        return "no Origin, and Sec-Fetch-Site is not same-origin"
    return None


def write_refused(why):
    """The line of a request refused as not from the front server's own address."""
    context()["log"].write(
        "refused", reason="not_from_wizard", why=why, method=request.method, path=target_path(),
        origin=_cut(request.headers.get("Origin")),
        sec_fetch_site=_cut(request.headers.get("Sec-Fetch-Site")))


def _cut(value):
    return value if value is None else value[:_LINE_VALUE_CHARS]
