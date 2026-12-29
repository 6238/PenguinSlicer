"""Serving the wizard's pages: `GET /app` and `GET /assets/<file>` (README-details.md, "Serving
the wizard's pages"; contracts/wizard-front-server.md, "The wizard's built files").

The wizard's build leaves `index.html` and a flat `assets/` folder in `PENGUIN_WIZARD_DIST`.
`load_pages` reads them once, at start: the page with its one placeholder replaced by the
version, and every asset's bytes, so that a rebuild of the folder while the front server
runs changes nothing it serves (the front server is restarted to serve a new build, and an
open page then reloads itself for the new version). A folder without `index.html`, or an
`index.html` without the placeholder, is `PagesUnusable`, which stops the start.

`GET /` is the landing page (landing.py), but with `in=onshape`: the address registered with the
Onshape app is that one, so the page in Onshape's panel is answered there as at `/app`.

Without a sign-in, `GET /app` sends the browser to `/signin` with the path and query to come
back to, and an asset is `401` `front.not_signed_in`, so that no browser without a
signed-in user receives the wizard's code. Every page answer carries the contract's whole
content security policy, whose `frame-ancestors` is `'self'` on one machine and Onshape's
address alone hosted.

Two files every browser and crawler asks of a site by itself are answered with no sign-in:
`GET /favicon.ico`, the wizard's mark from the build's assets, and `GET /robots.txt`, which lets
search engines and AI agents read the landing page and the documentation.
"""

import mimetypes
import re
from dataclasses import dataclass
from urllib.parse import quote

from flask import Response, redirect, request

from .answers import page_file, target_path
from .context import context
from .errors import FrontError
from .identity import identity_or_none, signed_in
from .panel_rules import ONSHAPE_FRAME_ANCESTORS, frame_ancestors
from .settings import SettingError

PLACEHOLDER = "__PENGUINSLICER_VERSION__"
PAGE_CACHE = "private, no-cache"
ASSET_CACHE = "private, max-age=31536000, immutable"
_POLICY = ("default-src 'self'; script-src 'self'; style-src 'self'; "
           "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
           "worker-src 'self' blob:; object-src 'none'; base-uri 'none'; "
           "form-action 'self'; frame-ancestors {ancestors}")
CSP_ONE_MACHINE = _POLICY.format(ancestors="'self'")
#: Hosted, from phase 4: every `https` host under `onshape.com` may frame a page.
CSP_HOSTED = _POLICY.format(ancestors=ONSHAPE_FRAME_ANCESTORS)
#: The kinds of the files a wizard's build makes, named here so that they do not depend on
#: the machine's own table of kinds.
_KINDS = {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
          ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml",
          ".png": "image/png", ".json": "application/json", ".wasm": "application/wasm",
          ".map": "application/json"}


class PagesUnusable(SettingError):
    """The wizard's built folder cannot be served; the message names the folder."""

    def __init__(self, reason):
        super().__init__("PENGUIN_WIZARD_DIST", reason)


@dataclass(frozen=True)
class Pages:
    #: `index.html` with the version in place of the placeholder.
    index: bytes
    #: Each asset's name and bytes.
    assets: dict
    #: From phase 4: each file of the folder `open/` (the Connect page's and the small
    #: window's last page's scripts and style sheet), by name, with its bytes.
    open_files: dict = None
    #: Where in `index` the tags of a page in Onshape's panel are written: just after the
    #: version's tag and the tags of the settings that follow it.
    panel_at: int = 0

    def index_for_panel(self, tags):
        """`index` with `tags` (bytes) written at `panel_at`."""
        return self.index[:self.panel_at] + tags + self.index[self.panel_at:]


#: The page's figure of seconds between its asks of the printer's status, written into the
#: page only when the front server's setting PENGUIN_PRINTER_POLL_S gives one: the page reads
#: it in place of its own (contracts/wizard-front-server.md, "The wizard's built files").
POLL_META = '<meta name="penguinslicer-printer-poll-s" content="{seconds}">'
#: The page's first wait of retrying, written only when PENGUIN_RETRY_FIRST_WAIT_S gives one,
#: after the poll's tag when both are given.
RETRY_META = '<meta name="penguinslicer-retry-first-wait-s" content="{seconds}">'
#: How many times the page's loop guard's ceilings are raised, written only when
#: PENGUIN_LOOP_GUARD_TIMES gives it (a joined run), after the others.
GUARD_META = '<meta name="penguinslicer-loop-guard-times" content="{times}">'


def _figure(seconds):
    """The seconds whole, in the page's form (digits, a point and digits): the setting allows
    six whole digits and three decimals, which `g` would round or write with an exponent."""
    return f"{seconds:.3f}".rstrip("0").rstrip(".")


#: The small scripts of `open/` without which the Connect page and the small window's last
#: page do nothing inside Onshape's panel: a hosted front server does not start without them.
OPEN_NEEDED = ("connect.js", "window-end.js", "again-at.js")


def load_pages(folder, version, printer_poll_s=None, retry_first_wait_s=None,
               require_open=False, loop_guard_times=None):
    """`printer_poll_s`: when given, the page's asks of the printer's status come this many
    seconds apart (`POLL_META`, after the version's tag). `retry_first_wait_s`: when given, the
    page's first wait of retrying (`RETRY_META`, after those). `require_open` (a hosted front
    server): a folder whose `open/` lacks a file of `OPEN_NEEDED` cannot be served."""
    index_path = folder / "index.html"
    try:
        text = index_path.read_bytes().decode("utf-8")
    except OSError as exc:
        raise PagesUnusable(f"{folder} has no index.html the front server can read: "
                            f"{exc.strerror}") from None
    except UnicodeDecodeError:
        raise PagesUnusable(f"{index_path} is not UTF-8") from None
    if PLACEHOLDER not in text:
        raise PagesUnusable(f"{index_path} holds no version placeholder {PLACEHOLDER}")
    assets = {}
    folder_of_assets = folder / "assets"
    if folder_of_assets.is_dir():
        for path in sorted(folder_of_assets.iterdir()):
            if path.is_file() and not path.name.startswith("."):
                assets[path.name] = path.read_bytes()
    open_files = {}
    folder_of_open = folder / "open"
    if folder_of_open.is_dir():
        for path in sorted(folder_of_open.iterdir()):
            if path.is_file() and not path.name.startswith("."):
                open_files[path.name] = path.read_bytes()
    missing = [name for name in OPEN_NEEDED if name not in open_files]
    if require_open and missing:
        raise PagesUnusable(f"{folder_of_open} lacks {', '.join(missing)}: the wizard's "
                            "built folder open/ must hold the Connect page's scripts")
    tags ="".join(tag.format(seconds=_figure(seconds))
                   for tag, seconds in ((POLL_META, printer_poll_s),
                                        (RETRY_META, retry_first_wait_s))
                   if seconds is not None)
    if loop_guard_times is not None:
        tags += GUARD_META.format(times=int(loop_guard_times))
    # Just after the tag that holds the placeholder: the settings' tags, then (in a page of
    # Onshape's panel) the panel's.
    end = text.find(">", text.index(PLACEHOLDER)) + 1
    if end == 0 and not tags:
        end = text.index(PLACEHOLDER) + len(PLACEHOLDER)
    elif end == 0:
        raise PagesUnusable(f"{index_path} has no end to the tag that holds the version "
                            f"placeholder, after which the page's settings are written")
    text = text[:end] + tags + text[end:]
    head = text[:end + len(tags)].replace(PLACEHOLDER, version)
    return Pages(text.replace(PLACEHOLDER, version).encode("utf-8"), assets, open_files,
                 len(head.encode("utf-8")))


def register(app):
    app.add_url_rule("/app", "wizard_page", page, methods=["GET"])
    app.add_url_rule("/app/", "wizard_page_slash", slash, methods=["GET"])
    app.add_url_rule("/assets/<file>", "wizard_asset", asset, methods=["GET"])
    app.add_url_rule("/favicon.ico", "favicon", favicon, methods=["GET"])
    app.add_url_rule("/robots.txt", "robots", robots, methods=["GET"])


#: The file for crawlers (the owner's decision of Fri 2026-12-25): the landing page and the
#: documentation are open to search engines and AI agents; what needs a sign-in has nothing for them.
#: `Content-Signal` says the pages may be searched, and read by an AI that answers someone.
#: Cloudflare puts a block of its own before this one, for the whole domain.
ROBOTS = """User-agent: *
Content-Signal: search=yes, ai-input=yes
Disallow: /api/
Disallow: /app
Disallow: /signin
Allow: /
"""
#: The wizard's mark in the build's `assets/`: `favicon.<hash>.svg`.
_MARK = re.compile(r"favicon\.[0-9a-f]+\.svg")


def favicon():
    """`GET /favicon.ico`: the wizard's mark, with no sign-in, which a browser asks of every
    site by itself; `404` when the build holds none."""
    found = sorted(name for name in context()["pages"].assets if _MARK.fullmatch(name))
    if not found:
        raise FrontError("front.no_such_request",
                         "GET /favicon.ico: this release's build holds no mark")
    response = Response(context()["pages"].assets[found[0]], 200,
                        content_type=_KINDS[".svg"])
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def robots():
    """`GET /robots.txt`: what crawlers may read, with no sign-in."""
    return Response(ROBOTS, 200, mimetype="text/plain")


def policy(settings):
    """The content security policy of every page answer: `frame-ancestors` Onshape's hosts
    alone hosted (an `https` `PENGUIN_BASE_URL`), so that only Onshape's panel may show a
    page in a frame, and `'self'` on one machine, with the fake Onshape's origin after them
    when PENGUIN_ONSHAPE_EXTRA_ORIGIN gives one (one machine only)."""
    return _POLICY.format(ancestors=frame_ancestors(settings))


def slash():
    """`GET /app/`: to `/app`, its query kept."""
    query = request.query_string.decode("latin-1")
    return redirect("/app" + ("?" + query if query else ""), 308)


def page():
    if request.args.get("in") == "onshape":
        # From phase 4: a page in Onshape's panel (panel.py), whatever it answers.
        from .panel import panel_page
        return panel_page()
    if identity_or_none() is None:
        # Bytes throughout: WSGI gives the path as Latin-1 text standing for its bytes, and
        # the query is bytes, so each byte is percent-encoded once, as it was sent.
        query = request.query_string
        back = target_path().encode("latin-1") + (b"?" + query if query else b"")
        return redirect("/signin?return=" + quote(back, safe=""), 302)
    response = Response(context()["pages"].index, 200, mimetype="text/html")
    response.headers["Content-Security-Policy"] = policy(context()["settings"])
    return page_file(response, PAGE_CACHE)


def asset(file):
    signed_in()
    data = context()["pages"].assets.get(file)
    if data is None:
        raise FrontError("front.no_such_request",
                         f"GET /assets/{file}: this release has no such file")
    suffix = file[file.rfind("."):] if "." in file else ""
    kind = _KINDS.get(suffix) or mimetypes.guess_type(file)[0] or "application/octet-stream"
    response = Response(data, 200, content_type=kind)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return page_file(response, ASSET_CACHE)
