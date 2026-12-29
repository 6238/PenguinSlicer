"""The documentation site: `GET /docs`, `GET /docs/<page>` and
`GET /docs/assets/<name>.<hash>.<ext>` (docs/specs/2026-12-21-documentation-design-details.md,
"Serving"; contracts/wizard-front-server.md, "The user documentation").

The pages are the files of the folder `docs_pages` beside this module, rendered from
`docs/user/` by its renderer and committed; nothing is rendered here. The folder is read once
per process (`load`, keyed by the folder's path), so every application a process makes shares
the one read; a folder without its two pages stops the start (`DocsUnusable`, naming it).

- Served to anyone: no sign-in is read and no cookie is set. Every answer carries `nosniff` and
  `Referrer-Policy: no-referrer`.
- A page answer carries the page policy (`CSP`: its own stylesheet and pictures, no script,
  form or frame), `Cache-Control: no-cache` and an `ETag` of its bytes, answering `304` to a
  matching `If-None-Match`.
- An asset is the stylesheet or a picture (`ASSET_KINDS`), served only under its first 12
  hexadecimal characters of SHA-256 in this
  release, with a year's `immutable` cache; any other hash or name is `404`
  `front.no_such_request`, so no cache can keep one release's bytes under another's address.
- A name that is no page answers `404` with the missing-page page and the line
  `docs_not_found`; a page moved inside `/docs` (`MOVED`) answers `301` to its new name.
- Each page answered writes `docs_page` (`page`, `from`: `help` when the query holds
  `from=help`, else null). `docs_page` and `docs_not_found` together are held to
  `DOCS_LINES_PER_HOUR` in each hour of the clock; the rest are counted and one
  `docs_lines_dropped` (`count`) is written when the hour ends (the round every
  `DOCS_LINES_ROUND_S`, or the next line) or at the stop. No line carries an address, a user or
  a cookie.
"""

import hashlib
import math
import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from flask import Response, redirect, request

from .answers import page_file, target_path
from .context import EXTENSION, context
from .errors import FrontError
from .every import Every
from .settings import SettingError

FOLDER = Path(__file__).parent / "docs_pages"
#: A page's name in its address, and an asset's: lower-case letters, digits, single hyphens.
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ASSET = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*)\.([0-9a-f]{12})\.([a-z0-9]+)")
#: The two pages served only as `/docs` and as the body of a missing page.
CONTENTS, NOT_FOUND = "index", "not-found"
CSP = ("default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")
PAGE_CACHE = "no-cache"
ASSET_CACHE = "public, max-age=31536000, immutable"
#: The kinds an asset may be: the stylesheet and the pictures, nothing else (the pictures
#: command's `manifest.json` beside the pictures is its own record, never served).
ASSET_KINDS = {".css": "text/css", ".png": "image/png"}
#: A redirect's cache (*proposed*: a day, so a mistake in the table is not kept for ever).
REDIRECT_CACHE = "public, max-age=86400"
#: The pages moved inside `/docs`, `{old name: new name}`: the page rows of
#: `docs/user/redirects.json`'s `docs`, held equal to them by the suite. The front server's
#: image holds `front/` only, so the rows are written here as well as there.
MOVED = {"printer-connector-program": "set-up-a-printer"}
#: The longest name a `docs_not_found` line keeps.
ASKED_CHARS = 64
#: The most `docs_page` and `docs_not_found` lines in one hour of the clock (*proposed*).
DOCS_LINES_PER_HOUR = 600
#: How often the round looks whether the hour has ended.
DOCS_LINES_ROUND_S = 60
HOUR_S = 3600


class DocsUnusable(SettingError):
    """The documentation folder cannot be served; the message names the folder."""

    def __init__(self, reason):
        super().__init__("docs_pages", reason)


@dataclass
class Docs:
    """The documentation folder as read: {name: page bytes}, their ETags, and the assets
    {address name: (bytes, kind)} under this release's hashes."""

    pages: dict
    etags: dict = field(default_factory=dict)
    assets: dict = field(default_factory=dict)

    def asset(self, name):
        """(bytes, kind) of the asset addressed `<name>.<hash>.<ext>`, or None."""
        return self.assets.get(name)


_LOADED = {}
_LOCK = threading.Lock()


def load(folder=FOLDER):
    """The documentation of `folder`, read once per process and shared."""
    key = os.path.abspath(folder)
    with _LOCK:
        if key not in _LOADED:
            _LOADED[key] = _read(Path(folder))
        return _LOADED[key]


def etag_of(data):
    return hashlib.sha256(data).hexdigest()[:32]


def _read(folder):
    if not folder.is_dir():
        raise DocsUnusable(f"the documentation folder {folder} is not a folder")
    pages = {path.stem: path.read_bytes() for path in sorted(folder.glob("*.html"))
             if NAME.fullmatch(path.stem)}
    missing = [f"{name}.html" for name in (CONTENTS, NOT_FOUND) if name not in pages]
    if missing:
        raise DocsUnusable(f"the documentation folder {folder} has no {' and no '.join(missing)}")
    assets = {}
    for place in (folder / "assets", folder / "assets" / "pictures"):
        for path in sorted(place.glob("*")) if place.is_dir() else ():
            kind = ASSET_KINDS.get(path.suffix)
            if not path.is_file() or kind is None or not NAME.fullmatch(path.stem):
                continue
            data = path.read_bytes()
            plain = f"{path.stem}{path.suffix}"
            if any(other == plain for other, _ in assets.values()):
                raise DocsUnusable(f"the documentation folder {folder} holds two assets named "
                                   f"{plain}")
            name = f"{path.stem}.{hashlib.sha256(data).hexdigest()[:12]}{path.suffix}"
            assets[name] = (plain, (data, kind))
    return Docs(pages=pages, etags={name: etag_of(data) for name, data in pages.items()},
                assets={name: served for name, (_plain, served) in assets.items()})


class DocsLines:
    """The lines of the documentation site, held to `per_hour` in each hour of the clock."""

    def __init__(self, clock, log, per_hour=DOCS_LINES_PER_HOUR):
        self.per_hour = per_hour
        self._clock = clock
        self._log = log
        self._lock = threading.Lock()
        self._hour = None
        self._written = 0
        self._dropped = 0
        self.loop = Every(clock, DOCS_LINES_ROUND_S, self.round, log, "docs_lines")

    def _roll(self):
        """Under the lock: a new hour starts its count again; gives the count dropped in the
        hour that ended, to be written."""
        hour = math.floor(self._clock.now() / HOUR_S)
        if hour == self._hour:
            return 0
        dropped, self._hour, self._written, self._dropped = self._dropped, hour, 0, 0
        return dropped

    def write(self, event, **fields):
        with self._lock:
            dropped = self._roll()
            kept = self._written < self.per_hour
            if kept:
                self._written += 1
            else:
                self._dropped += 1
        if dropped:
            self._log.write("docs_lines_dropped", count=dropped)
        if kept:
            self._log.write(event, **fields)

    def round(self):
        """The count of an hour that has ended, written once."""
        with self._lock:
            dropped = self._roll()
        if dropped:
            self._log.write("docs_lines_dropped", count=dropped)

    def stop(self):
        """At the stop: the count of this hour so far, written once."""
        with self._lock:
            dropped, self._dropped = self._dropped, 0
        if dropped:
            self._log.write("docs_lines_dropped", count=dropped)


def register(app):
    ctx = app.extensions[EXTENSION]
    ctx["docs"] = load()
    ctx["docs_lines"] = lines = DocsLines(ctx["clock"], ctx["log"])
    ctx["loops"].append(lines.loop)
    ctx["at_drain_end"].append(lines.stop)
    app.add_url_rule("/docs", "docs_contents", contents, methods=["GET"])
    app.add_url_rule("/docs/", "docs_slash", slash, methods=["GET"])
    app.add_url_rule("/docs/<page>", "docs_page", page, methods=["GET"])
    app.add_url_rule("/docs/assets/<file>", "docs_asset", asset, methods=["GET"])


def _safe(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _page_answer(name, status):
    served = context()["docs"]
    data, tag = served.pages[name], served.etags[name]
    if status == 200 and request.if_none_match.contains_weak(tag):
        response = Response(status=304)
    else:
        response = Response(data, status, content_type="text/html; charset=utf-8")
    if status == 200:
        response.set_etag(tag)
    response.headers["Content-Security-Policy"] = CSP
    return _safe(page_file(response, PAGE_CACHE))


def _served(name):
    context()["docs_lines"].write("docs_page", page=name,
                                  **{"from": "help" if request.args.get("from") == "help"
                                     else None})
    return _page_answer(name, 200)


def contents():
    return _served(CONTENTS)


def slash():
    return _safe(redirect("/docs", 308))


def page(page):
    served = context()["docs"]
    if NAME.fullmatch(page) and page not in (CONTENTS, NOT_FOUND) and page in served.pages:
        return _served(page)
    if page in MOVED:
        return _safe(page_file(redirect(f"/docs/{MOVED[page]}", 301), REDIRECT_CACHE))
    asked = re.sub(r"[^a-z0-9-]", "?", page)[:ASKED_CHARS]
    context()["docs_lines"].write("docs_not_found", asked=asked)
    return _page_answer(NOT_FOUND, 404)


def asset(file):
    found = context()["docs"].asset(file) if ASSET.fullmatch(file) else None
    if found is None:
        raise FrontError("front.no_such_request",
                         f"{request.method} {target_path()} is not offered")
    data, kind = found
    return _safe(page_file(Response(data, 200, content_type=kind), ASSET_CACHE))
