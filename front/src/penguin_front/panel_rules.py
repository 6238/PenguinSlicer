"""The small rules of a page in Onshape's panel that several modules share (phase 4;
contracts/onshape-front-server.md): the rule for an Onshape host, the page id's form and the
header that carries it, the shape of a value, Onshape's id form, and the framing rule.

Nothing here reads a request but `request_page_id`, nor writes a line.
"""

import re
import uuid
from urllib.parse import urlsplit

#: The headers of a page in Onshape's panel (contracts/onshape-front-server.md, "The headers
#: of a page in Onshape's panel").
IN_HEADER = "X-PenguinSlicer-In"
PAGE_ID_HEADER = "X-PenguinSlicer-Page-Id"
DOCUMENT_HEADER = "X-PenguinSlicer-Onshape-Document"
USER_HEADER = "X-PenguinSlicer-Onshape-User"
COMPANY_HEADER = "X-PenguinSlicer-Onshape-Company"
IN_ONSHAPE = "onshape"

#: A page id: a version 4 UUID in lowercase, as the page's own random id is.
PAGE_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
#: Onshape's id of a document, workspace, version, microversion, element, company or user:
#: 24 hexadecimal characters, either case (PenguinCAM's check in production, SEEN; the form of
#: every id in a document's address).
ONSHAPE_ID = re.compile(r"[0-9a-fA-F]{24}")

#: The framing rule, hosted: every `https` host under `onshape.com` (PenguinCAM's rule, SEEN
#: in production; a company on Onshape's Enterprise plan has a host of its own under that
#: name). `https://*.onshape.com` does not match `https://onshape.com` itself, so both.
ONSHAPE_FRAME_ANCESTORS = "https://onshape.com https://*.onshape.com"


def new_page_id():
    return str(uuid.uuid4())


def is_page_id(value):
    return isinstance(value, str) and PAGE_ID.fullmatch(value) is not None


def is_onshape_id(value):
    return isinstance(value, str) and ONSHAPE_ID.fullmatch(value) is not None


def is_onshape_origin(origin, extra=None):
    """The rule for an Onshape host: `https://`, then the host `onshape.com` or one ending
    `.onshape.com`, no port, no path; or exactly `extra`, the fake Onshape's origin on one
    machine (PENGUIN_ONSHAPE_EXTRA_ORIGIN)."""
    if not isinstance(origin, str):
        return False
    if extra is not None and origin == extra:
        return True
    match = re.fullmatch(r"https://([a-z0-9.-]+)", origin)
    if match is None:
        return False
    host = match.group(1)
    return host == "onshape.com" or (host.endswith(".onshape.com")
                                     and not host.startswith(".") and ".." not in host)


def is_onshape_host(host):
    """Whether a host (no scheme, no port) is `onshape.com` or under it."""
    return isinstance(host, str) and is_onshape_origin("https://" + host.lower())


def origin_of(address):
    """The origin of an absolute address (`scheme://host[:port]`), or None."""
    if not isinstance(address, str):
        return None
    try:
        parts = urlsplit(address)
        parts.port  # noqa: B018 - raises for a port that is not a number
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    return f"{parts.scheme}://{parts.netloc.rsplit('@', 1)[-1]}"


def shape(value):
    """What a value looked like without holding it (contracts/onshape-front-server.md, "The
    shape of a value"): its length, the classes of character it holds, in the order digit,
    lower, upper, other, and whether it holds `{` or `$` (unfilled by Onshape)."""
    text = value if isinstance(value, str) else str(value)
    found = set()
    for character in text:
        if character.isascii() and character.isdigit():
            found.add("digit")
        elif character.isascii() and character.islower():
            found.add("lower")
        elif character.isascii() and character.isupper():
            found.add("upper")
        else:
            found.add("other")
    return {"length": len(text),
            "classes": [c for c in ("digit", "lower", "upper", "other") if c in found],
            "unfilled": "{" in text or "$" in text}


def request_page_id(headers):
    """The page id a request carries in `X-PenguinSlicer-Page-Id`, when in its form; None
    otherwise (a line then leaves `page_id` out)."""
    value = headers.get(PAGE_ID_HEADER)
    return value if is_page_id(value) else None


def frame_ancestors(settings):
    """The `frame-ancestors` of every page answer: hosted, Onshape's hosts; on one machine
    `'self'`; and, on one machine only, the fake Onshape's origin after them."""
    ancestors = ONSHAPE_FRAME_ANCESTORS if settings.hosted else "'self'"
    if settings.onshape_extra_origin is not None:
        ancestors += " " + settings.onshape_extra_origin
    return ancestors
