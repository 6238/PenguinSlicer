"""A page in Onshape's panel, from phase 4 (README-details.md, "Inside Onshape's panel";
contracts/onshape-front-server.md, "The page id", "The Connect page", "What the front server
writes into a page", `GET /open/<file>`).

- `GET /` with `in=onshape` makes a page id, whatever it answers: the page for Safari, the
  wizard's page (signed in) with the panel's tags written into it, or the **Connect page**
  (no readable cookie), a plain page of the front server's whose one script is the Onshape
  integration's. Every such load writes the line `panel_page`, so that a page whose code
  never runs, or that cannot sign in, still leaves a record.
- `GET /open/<file>` serves the files of the wizard's built folder `open/`, the Connect
  page's and the small window's last page's scripts and their style sheet, with no sign-in:
  they hold none of the wizard's code and no secret.
"""

import mimetypes
import re
from html import escape

from flask import Response, request

from . import plain_pages
from .answers import page_file
from .context import context
from .errors import FrontError
from .identity import identity_or_none, session_cookie_name
from .pages import PAGE_CACHE, _KINDS, _figure, policy
from .panel_rules import (ONSHAPE_ID, is_onshape_origin, is_page_id, new_page_id, origin_of,
                          shape)

#: The most parameters of the query `panel_page` describes, and the most of a name it holds.
PANEL_PAGE_PARAMETERS = 24
PANEL_PAGE_NAME_CHARS = 40
#: The most characters of a value `panel_page` holds, where it holds one.
PANEL_PAGE_VALUE_CHARS = 100
#: The parameters whose value `panel_page` holds whatever it is: none can carry a secret.
VALUES_KEPT = ("in", "workspaceOrVersion", "locale", "after")
FETCH_HEADER_CHARS = 40
USER_AGENT_CHARS = 200
OPEN_CACHE = "no-cache"

PAGE_ID_META = '<meta name="penguinslicer-page-id" content="{}">'
EXTRA_ORIGIN_META = '<meta name="penguinslicer-onshape-extra-origin" content="{}">'
LINES_S_META = '<meta name="penguinslicer-panel-lines-s" content="{}">'

#: The Connect page, exactly as the contract gives it; `{tags}` are the page id's tag and
#: those that follow it.
CONNECT_PAGE = (
    "<!doctype html>\n"
    '<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>\n'
    '<meta name="penguinslicer-version" content="{version}">\n'
    "{tags}\n"
    '<link rel="stylesheet" href="/open/open.css"></head>\n'
    '<body data-penguinslicer-page="connect">\n'
    "<header><h1>PenguinSlicer</h1></header>\n"
    "<main>\n"
    '<p id="connect-message" hidden></p>\n'
    '<p id="connect-remedy" hidden></p>\n'
    '<p><button id="connect" type="button">Connect</button></p>\n'
    "</main>\n"
    '<script type="module" src="/open/connect.js"></script>\n'
    "</body></html>\n")


def register(app):
    app.add_url_rule("/open/<file>", "open_file", open_file, methods=["GET"])


def panel_tags(settings, page_id):
    """The tags a page in Onshape's panel carries after the version's and the settings'
    (contracts/onshape-front-server.md, "What the front server writes into a page"), one
    each line."""
    tags = [PAGE_ID_META.format(escape(page_id))]
    if settings.onshape_extra_origin is not None:
        tags.append(EXTRA_ORIGIN_META.format(escape(settings.onshape_extra_origin)))
    if settings.panel_lines_s is not None:
        tags.append(LINES_S_META.format(_figure(settings.panel_lines_s)))
    return "\n".join(tags)


def panel_page():
    """`GET /` with `in=onshape`: the page id, the line, and the page."""
    ctx = context()
    settings = ctx["settings"]
    page_id = new_page_id()
    sent = request.cookies.get(session_cookie_name(settings))
    identity = identity_or_none()
    cookie = "none" if not sent else ("read" if identity is not None else "unreadable")
    if plain_pages.is_safari(request.headers.get("User-Agent")):
        answer, response = "needs_chrome", plain_pages.needs_chrome()
    elif identity is not None:
        answer = "wizard"
        tags = panel_tags(settings, page_id).encode("utf-8")
        response = Response(ctx["pages"].index_for_panel(tags), 200, mimetype="text/html")
        response.headers["Content-Security-Policy"] = policy(settings)
        page_file(response, PAGE_CACHE)
    else:
        answer = "connect"
        html = CONNECT_PAGE.format(version=escape(ctx["version"]),
                                   tags=panel_tags(settings, page_id))
        response = Response(html, 200, mimetype="text/html")
        response.headers["Content-Security-Policy"] = policy(settings)
        page_file(response, PAGE_CACHE)
    line = {"page_id": page_id, "answer": answer, "cookie": cookie}
    if identity is not None:
        line["user_key"] = identity.user_id
    line["parameters"] = parameters_seen(request.args, settings)
    line["sec_fetch_site"] = _cut(request.headers.get("Sec-Fetch-Site"), FETCH_HEADER_CHARS)
    line["sec_fetch_dest"] = _cut(request.headers.get("Sec-Fetch-Dest"), FETCH_HEADER_CHARS)
    line["referer_origin"] = _cut(origin_of(request.headers.get("Referer")),
                                  PANEL_PAGE_VALUE_CHARS)
    line["user_agent"] = _cut(request.headers.get("User-Agent"), USER_AGENT_CHARS)
    after = request.args.get("after")
    if is_page_id(after):
        line["after"] = after
    ctx["log"].write("panel_page", **line)
    return response


def parameters_seen(args, settings):
    """Each parameter of the query, at most `PANEL_PAGE_PARAMETERS`: its name and the shape
    of its value, and the value itself where it can hold no secret: an id of Onshape's form,
    one of `VALUES_KEPT`, or a `server` that passes the rule for an Onshape host."""
    seen = []
    for name, value in args.items(multi=True):
        if len(seen) >= PANEL_PAGE_PARAMETERS:
            break
        entry = {"name": name[:PANEL_PAGE_NAME_CHARS], **shape(value)}
        if ONSHAPE_ID.fullmatch(value) or name in VALUES_KEPT \
                or (name == "server" and is_onshape_origin(value,
                                                           settings.onshape_extra_origin)):
            entry["value"] = value[:PANEL_PAGE_VALUE_CHARS]
        seen.append(entry)
    return seen


def _cut(value, chars):
    return None if value is None else value[:chars]


def open_file(file):
    """`GET /open/<file>`: one of the small scripts or their style sheet, no sign-in."""
    data = (context()["pages"].open_files or {}).get(file)
    if data is None or not re.fullmatch(r"[A-Za-z0-9._-]+", file):
        raise FrontError("front.no_such_request",
                         f"GET /open/{file}: the wizard's built folder open/ has no such file")
    suffix = file[file.rfind("."):] if "." in file else ""
    kind = _KINDS.get(suffix) or mimetypes.guess_type(file)[0] or "application/octet-stream"
    response = Response(data, 200, content_type=kind)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return page_file(response, OPEN_CACHE)
