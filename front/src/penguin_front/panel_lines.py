"""`POST /api/onshape/lines`: the page's lines, from phase 4 (README-details.md, "The page's
lines"; contracts/onshape-front-server.md, `POST /api/onshape/lines`).

What happens in a page in Onshape's panel is kept in the log, so that a fault met there is
understood from the log alone. The page sends its lines in batches; the front server
writes one line of component `onshape`, event `panel_<kind>`, for each line it keeps, with
the line's own fields checked against `KINDS`: a string cut to its length, a field of the
wrong type or off its list left out, a field not named dropped.

Without a sign-in only the kinds of `UNSIGNED_KINDS` are kept, counted for the client's
address and for every address together. Each limit's excess is dropped and counted, and a
batch that had lines dropped writes one line `panel_lines_dropped`. The answer is `204`
whenever the batch could be read, never `401`.
"""

from flask import Response, request

from .answers import body_up_to, json_body
from .connector_routes import client_of
from .context import context
from .errors import FrontError
from .identity import identity_or_none
from .panel_rules import request_page_id
from .ratelimit import RateLimit, address_key
from .version import is_version

PATH = "/api/onshape/lines"
MAX_LINES_REQUEST_BYTES = 65_536
MAX_BATCH_LINES = 50
#: The limits, each counted over the last hour (contracts/onshape-front-server.md).
PANEL_LINES_PER_PAGE_PER_HOUR = 600
PANEL_LINES_PER_USER_PER_HOUR = 3_000
PANEL_LINES_PER_ADDRESS_PER_HOUR = 120
PANEL_LINES_UNSIGNED_PER_HOUR = 2_000
HOUR_S = 3600
_EVERY_ADDRESS = "every address"

#: The panel context's field names, which `context_fields` may hold.
CONTEXT_FIELDS = ("document_id", "workspace_id", "version_id", "workspace_or_version",
                  "workspace_or_version_id", "element_id", "configuration",
                  "configuration_unfilled", "server", "company_id", "user_id")


def _text(chars):
    return ("text", chars)


def _one_of(*values):
    return ("one_of", values)


WHOLE = ("whole",)
FLAG = ("flag",)
FLAG_OR_NULL = ("flag_or_null",)
TEXT_OR_NULL_100 = ("text_or_null", 100)
SHAPE = ("shape",)
FIELDS = ("fields",)
MESSAGE = ("message", 16_384)

#: Each kind's fields and their checks.
KINDS = {
    "opened": {"home": _one_of("wizard", "connect"), "context_fields": FIELDS,
               "width_px": WHOLE, "framed": FLAG, "ancestor_origin": TEXT_OR_NULL_100,
               "target": _one_of("ancestor", "server", "any"), "target_origin": _text(100),
               "storage": _one_of("kept", "refused", "unknown"),
               "storage_access": FLAG_OR_NULL},
    "signin_window": {"state": _one_of("pressed", "opened", "blocked", "message", "closed",
                                       "still_open_180"),
                      "ms": WHOLE, "outcome": _one_of("signed_in", "sign_in_failed"),
                      "code": _text(64)},
    "signin_check": {"after": _one_of("message", "closed", "still_open_180"),
                     "outcome": _one_of("signed_in", "not_signed_in", "no_answer"),
                     "ms": WHOLE},
    "storage_access": {"when": _one_of("start", "press"),
                       "outcome": _one_of("signed_in", "not_signed_in", "no_answer",
                                          "refused"),
                       "ms": WHOLE},
    "script_fault": {"where": _one_of("connect", "window_end", "browser_half"),
                     "detail": _text(300)},
    "message_heard": {"origin": _text(100), "accepted": FLAG,
                      "why_not": _one_of("not_parent", "origin", "not_an_object"),
                      "message": MESSAGE, "cut": FLAG, "repeats": WHOLE},
    "message_sent": {"target_origin": _text(100), "message": MESSAGE, "cut": FLAG},
    "user_guard": {"state": _one_of("fired", "used", "cleared"), "panel_user": SHAPE,
                   "user": SHAPE},
    "group_chosen": {"how": _one_of("company", "not_in_company", "remembered", "no_company")},
    "pick_heard": {"message_id": _text(64), "status": _text(40), "picks": WHOLE},
    "pick_sent": {"pick_number": WHOLE},
    "pick_repeat": {"pick_number": WHOLE, "of_pick": WHOLE},
    "pick_ended": {"pick_number": WHOLE, "outcome": _one_of("part", "refused", "stopped"),
                   "code": _text(64), "ms": WHOLE},
    "width": {"width_px": WHOLE},
}
#: The kinds kept without a sign-in.
UNSIGNED_KINDS = ("opened", "signin_window", "signin_check", "storage_access", "script_fault",
                  "message_sent")


def register(app):
    ctx = app.extensions["penguin_front"]
    clock = ctx["clock"]
    ctx["panel_lines"] = {
        "page": RateLimit(clock, PANEL_LINES_PER_PAGE_PER_HOUR, window_s=HOUR_S),
        "user": RateLimit(clock, PANEL_LINES_PER_USER_PER_HOUR, window_s=HOUR_S),
        "address": RateLimit(clock, PANEL_LINES_PER_ADDRESS_PER_HOUR, window_s=HOUR_S),
        "all": RateLimit(clock, PANEL_LINES_UNSIGNED_PER_HOUR, window_s=HOUR_S),
    }
    app.add_url_rule(PATH, "onshape_lines", lines_route, methods=["POST"])


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def checked(value, check):
    """(whether the field is kept, its value as written)."""
    kind = check[0]
    if kind == "text":
        return (True, value[:check[1]]) if isinstance(value, str) else (False, None)
    if kind == "one_of":
        return (value in check[1] and isinstance(value, str)), value
    if kind == "whole":
        return _whole(value), value
    if kind == "flag":
        return isinstance(value, bool), value
    if kind == "flag_or_null":
        return value is None or isinstance(value, bool), value
    if kind == "text_or_null":
        if value is None:
            return True, None
        return (True, value[:check[1]]) if isinstance(value, str) else (False, None)
    if kind == "fields":
        if not isinstance(value, list):
            return False, None
        return True, [name for name in value if name in CONTEXT_FIELDS][:12]
    if kind == "shape":
        if not isinstance(value, dict) or not _whole(value.get("length")) \
                or not isinstance(value.get("classes"), list) \
                or not isinstance(value.get("unfilled"), bool):
            return False, None
        classes = [c for c in ("digit", "lower", "upper", "other") if c in value["classes"]]
        return True, {"length": value["length"], "classes": classes,
                      "unfilled": value["unfilled"]}
    if kind == "message":
        return (True, value[:check[1]]) if isinstance(value, str) else (False, None)
    raise AssertionError(kind)  # pragma: no cover - every check is named above


def fields_of(kind, line):
    """The kind's own fields of `line`, as checked."""
    out = {}
    for name, check in KINDS[kind].items():
        if name not in line:
            continue
        keep, value = checked(line[name], check)
        if keep:
            out[name] = value
    if "message" in out and isinstance(line.get("message"), str) \
            and len(line["message"]) > MESSAGE[1]:
        out["cut"] = True
    return out


def _bad(why):
    raise FrontError("front.bad_request", f"POST {PATH}: {why}")


def lines_route():
    ctx = context()
    page_id = request_page_id(request.headers)
    if page_id is None:
        _bad("no X-PenguinSlicer-Page-Id in a page id's form")
    body = json_body(body_up_to(MAX_LINES_REQUEST_BYTES, f"POST {PATH}"))
    if not isinstance(body, dict):
        _bad("the body is not a JSON object")
    lines = body.get("lines")
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_BATCH_LINES:
        _bad(f"lines is not a list of 1 to {MAX_BATCH_LINES} lines")
    for line in lines:
        if not isinstance(line, dict) or not _whole(line.get("seq")) \
                or not _whole(line.get("at_ms")) or not isinstance(line.get("kind"), str):
            _bad("a line without a whole seq, a whole at_ms or a kind")
    page_dropped = body.get("dropped") if _whole(body.get("dropped")) else 0
    identity = identity_or_none()
    limits = ctx["panel_lines"]
    dropped = {"by_page": 0, "by_user": 0, "by_address": 0, "by_all": 0, "not_allowed": 0,
               "unknown": 0}
    page_version = request.headers.get("X-PenguinSlicer-Page", "")
    who = {"user_key": identity.user_id} if identity is not None else {"signed_in": False}
    address = address_key(client_of(request.environ, ctx["settings"])[0])
    for line in lines:
        kind = line["kind"]
        if kind not in KINDS:
            dropped["unknown"] += 1
            continue
        if identity is None and kind not in UNSIGNED_KINDS:
            dropped["not_allowed"] += 1
            continue
        if not _take(limits, identity, page_id, address, dropped):
            continue
        ctx["log"].write_as("onshape", f"panel_{kind}", page_id=page_id, seq=line["seq"],
                            at_ms=line["at_ms"], **who,
                            **({"page_version": page_version} if is_version(page_version)
                               else {}),
                            **fields_of(kind, line))
    if any(dropped.values()) or page_dropped:
        ctx["log"].write("panel_lines_dropped", page_id=page_id, **who, **dropped,
                         page_dropped=page_dropped)
    return Response(status=204)


def _take(limits, identity, page_id, address, dropped):
    """Whether one more line is kept under the limits; a line over one is counted in
    `dropped` under that limit."""
    if identity is not None:
        if limits["page"].take((identity.user_id, page_id)) is not None:
            dropped["by_page"] += 1
            return False
        if limits["user"].take(identity.user_id) is not None:
            limits["page"].give_back((identity.user_id, page_id))
            dropped["by_user"] += 1
            return False
        return True
    if limits["address"].take(address) is not None:
        dropped["by_address"] += 1
        return False
    if limits["all"].take(_EVERY_ADDRESS) is not None:
        limits["address"].give_back(address)
        dropped["by_all"] += 1
        return False
    return True
