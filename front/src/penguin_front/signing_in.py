"""Signing in with Onshape, and signing out (README-details.md, "Signing in", "Signing out";
contracts/wizard-front-server.md, "Signing in and signing out").

A sign-in is a **trip**: `GET /signin` sends the browser to Onshape's approval page with a
random value (OAuth's `state`), which it also seals with the cookie key into a short-lived
cookie of the trip's own, `penguinslicer_trip` (hosted `__Host-penguinslicer_trip`), with
the `return` path and the moment the
trip began; `GET /signin/callback` opens that cookie, compares the value, exchanges the code
for the user's two tokens, asks Onshape who the user is and which companies and classrooms
they belong to (the only two calls of a sign-in), sets the cookie and goes back to `return`.
The trip's cookie is removed by every answer of the callback, so a callback used a second
time finds its value spent. Nothing of a trip is kept on the server.

With the development identity on, `/signin` signs in the made-up user at once and nothing
here calls Onshape (`identity.sign_in_dev_identity`).

The callback's two endings are each one function, `_signed_in` and `_failed`. From phase 4 a
trip made in the small window that the Connect button opens (`/signin?window=1&page=<page
id>`, with `press=1` when the browser keeps the sign-in out of the panel) keeps `window`,
`page` and `press` in the trip's cookie, and every ending of it, the
development identity's and a front server not set up for signing in included, is the small
window's last page (`plain_pages.window_end`) with the status that ending has; the trip's
lines (`sign_in_trip`, `sign_in`, `error`) then carry `window` and the `page_id`.

Three failed callbacks in a row with a trip open (`front.sign_in_failed` once the trip's cookie
was found and its value held, or `front.onshape_unreachable`), with no sign-in finished between
them, across every address, write one `sign_in_failing` line (`FailingInARow`).
"""

import hmac
import math
import secrets
import threading
from dataclasses import replace

from flask import g, jsonify, redirect, request

from . import plain_pages
from .answers import target_path
from .claude_users import note_reach
from .connector_routes import client_of
from .context import context
from .cookie import Identity, cookie_name
from .errors import FrontError
from .identity import (APP, DEV_IDENTITY, cookie_attributes, identity_or_none, safe_return,
                       session_cookie_name, set_cookie_for, sign_in_dev_identity)
from .onshape import OnshapeRefused, OnshapeUnreachable, asked_to_wait
from .panel_rules import is_page_id
from .ratelimit import address_key

#: The trip's own cookie on one machine, sent only to `/signin` and below it (so to the
#: callback). Hosted it is `__Host-penguinslicer_trip` with `Path=/` (`_trip_cookie`), as the
#: prefix requires: no other site of the zone can then plant a trip of its own making (one
#: begun in its own browser) and end a user's callback in its sign-in.
TRIP_COOKIE = "penguinslicer_trip"
#: Until when Onshape asked a sign-in of this browser to wait, as a moment: no secret.
WAIT_COOKIE = "penguinslicer_wait"
TRIP_PATH = "/signin"
#: How long a trip may take, from `/signin` to the callback (*proposed*): ten minutes.
SIGNIN_TRIP_S = 600
#: The random value's bytes: 256 bits, written as 43 base64url characters.
STATE_BYTES = 32
#: The most of a value from Onshape's return a line holds.
_LINE_VALUE_CHARS = 200
#: Failed sign-ins (callbacks that end on the failed sign-in page) allowed in any minute from
#: one client's address (an IPv6 address by its /64), and from every address together
#: (*proposed*, the security review's F4). A person makes one trip, and a second after a
#: mistake; past either figure a callback is refused `front.sign_in_limited` before Onshape
#: is asked, so a script cannot make the front server send token exchanges without end. A
#: sign-in that succeeds is not counted, nor a refused one.
SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE = 10
SIGN_IN_FAILURES_PER_MINUTE = 100
#: The key the whole service's failures are counted under.
_EVERY_ADDRESS = "every address"
#: Failed sign-ins in a row, with a trip open and none finished between them, across every
#: address, that make one `sign_in_failing` line (the Sentry design's details, "Which
#: failures are Sentry errors"): a sign-in that cannot finish for anybody. Counted in memory.
SIGN_IN_FAILURES_IN_A_ROW = 3
#: The codes that count: Onshape's own failure on a trip whose cookie was found and whose
#: value held, and Onshape not answering. A refusal by the user, the limit, and a callback with
#: no trip open never count.
_COUNTED = ("front.sign_in_failed", "front.onshape_unreachable")


class FailingInARow:
    """The failed sign-ins in a row, with a trip open: `failed(code)` at each, `finished()` at
    each sign-in; the line `sign_in_failing` (`codes`) at the third, and the count begins
    again."""

    def __init__(self, log):
        self._log = log
        self._codes = []
        self._lock = threading.Lock()

    def failed(self, code):
        with self._lock:
            self._codes.append(code)
            if len(self._codes) < SIGN_IN_FAILURES_IN_A_ROW:
                return
            codes, self._codes = self._codes, []
        self._log.write("sign_in_failing", codes=codes)

    def finished(self):
        with self._lock:
            self._codes = []


def register(app):
    from .context import EXTENSION

    ctx = app.extensions[EXTENSION]
    ctx["sign_ins_failing"] = FailingInARow(ctx["log"])
    app.add_url_rule("/signin", "signin", signin, methods=["GET"])
    app.add_url_rule("/signin/callback", "signin_callback", callback, methods=["GET"])
    app.add_url_rule("/api/signout", "signout", signout, methods=["POST"])
    app.add_url_rule("/signed-out", "signed_out", signed_out, methods=["GET"])


def _window_of_request():
    """(whether the trip is made in the small window, the page id that opened it or None):
    `window=1`, and with it `page` in a page id's form (phase 4)."""
    window = request.args.get("window") == "1"
    page = request.args.get("page") if window else None
    return window, page if is_page_id(page) else None


def _trip_fields(window, page_id, press=False):
    """The fields of the trip's lines: `window`, and `page_id` when known."""
    return {"window": window, **({"page_id": page_id} if page_id else {})}


def signin():
    """`GET /signin?return=<path>[&window=1&page=<page id>[&press=1]]`: the trip's start."""
    ctx = context()
    window, page_id = _window_of_request()
    press = window and request.args.get("press") == "1"
    g.penguin_trip = {"window": window, "page_id": page_id, "press": press}
    if ctx["settings"].dev_identity:
        if window:
            return _dev_identity_in_window(ctx, page_id, press)
        return sign_in_dev_identity()
    return_to = safe_return(request.args.get("return", ""))
    if ctx["onshape"] is None:
        return _not_set_up(ctx, return_to)
    left = _wait_left(ctx)
    if left is not None:
        return _failed(ctx, asked_to_wait(
            left, f"Onshape asked to wait; {left} s are left, and no trip was begun"), return_to)
    state = secrets.token_urlsafe(STATE_BYTES)
    fields = {"state": state, "return": return_to, "began": int(ctx["clock"].now())}
    if window:
        fields["window"] = True
        if page_id:
            fields["page"] = page_id
        if press:
            fields["press"] = True
    trip = ctx["cookie_key"].seal_fields(fields)
    response = redirect(ctx["onshape"].approval_address(state), 302)
    name, attributes = _trip_cookie(ctx)
    response.set_cookie(name, trip, max_age=SIGNIN_TRIP_S, **attributes)
    ctx["log"].write("sign_in_trip", return_path=return_to[:_LINE_VALUE_CHARS],
                     **_trip_fields(window, page_id))
    return response


def _wait_left(ctx):
    """The seconds left of a wait Onshape asked for, or None: of the signed-in user's, or of a
    sign-in of this browser's that met it before anybody was known (`WAIT_COOKIE`, the moment
    it ends)."""
    identity = identity_or_none()
    found = [] if identity is None else [ctx["onshape"].waits.left(identity.user_id) or 0]
    held = request.cookies.get(_cookie_of(ctx, WAIT_COOKIE)[0], "")
    if held.isascii() and held.isdigit() and len(held) <= 12:
        found.append(math.ceil(int(held) - ctx["clock"].now()))
    left = max(found, default=0)
    return left if left > 0 else None


def _dev_identity_in_window(ctx, page_id, press):
    """`/signin?window=1` with the development identity on: its cookie, and the small
    window's last page, signed in, at once."""
    identity = DEV_IDENTITY.used(ctx["clock"].now())
    response = plain_pages.window_end(None, press=press)
    set_cookie_for(response, identity)
    ctx["log"].write("sign_in", user_key=identity.user_id, user_name=identity.user_name,
                     groups=[{"id": gid, "name": name} for gid, name in identity.groups],
                     dev_identity=True, **_trip_fields(True, page_id))
    return response


def callback():
    """`GET /signin/callback`: Onshape's return. Every answer removes the trip's cookie."""
    ctx = context()
    if ctx["settings"].dev_identity:
        # No trip is made to Onshape with the development identity on: nothing comes back.
        raise FrontError("front.no_such_request",
                         "GET /signin/callback: the development identity is on, and no trip "
                         "to Onshape is made")
    if ctx["onshape"] is None:
        return _not_set_up(ctx, APP)
    recorder = ctx["onshape"].recorder
    if recorder is not None:
        recorder.callback(request.args)
    trip, why = _open_trip(ctx)
    return_to = trip["return"] if trip is not None else APP
    page = trip.get("page") if trip is not None else None
    g.penguin_trip = {"window": trip is not None and trip.get("window") is True,
                      "page_id": page if is_page_id(page) else None,
                      "press": trip is not None and trip.get("press") is True}
    address = address_key(client_of(request.environ, ctx["settings"])[0])
    try:
        # Counted first, given back below when the sign-in succeeds: what stays counted is
        # the failures.
        _take_a_failure(ctx, address)
        if why is not None:
            raise FrontError("front.sign_in_failed", why)
        error = request.args.get("error")
        if error is not None:
            if error == "access_denied":
                raise FrontError("front.sign_in_refused",
                                 "Onshape answered access_denied: the user refused")
            raise FrontError("front.sign_in_failed",
                             f"Onshape answered the error {error[:_LINE_VALUE_CHARS]!r}")
        code = request.args.get("code", "")
        if not code:
            raise FrontError("front.sign_in_failed", "Onshape's return carries no code")
        identity, calls = _ask_onshape(ctx, code)
    except FrontError as exc:
        if why is None and exc.report["code"] in _COUNTED:
            ctx["sign_ins_failing"].failed(exc.report["code"])
        return _failed(ctx, exc, return_to)
    ctx["sign_in_failures"].give_back(address)
    ctx["sign_in_failures_all"].give_back(_EVERY_ADDRESS)
    response = _signed_in(ctx, identity, return_to, calls)
    _remove_trip(ctx, response)
    return response


def _take_a_failure(ctx, address):
    """Count one possible failure for `address` and for the whole service, or raise
    `front.sign_in_limited` past either limit, counting nothing (the address's is given back
    when the whole service's refuses)."""
    wait = ctx["sign_in_failures"].take(address)
    which = "this client's address"
    if wait is None:
        wait = ctx["sign_in_failures_all"].take(_EVERY_ADDRESS)
        which = "the whole service"
        if wait is not None:
            ctx["sign_in_failures"].give_back(address)
    if wait is not None:
        limit = SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE if which.startswith("this") \
            else SIGN_IN_FAILURES_PER_MINUTE
        raise FrontError("front.sign_in_limited",
                         f"more than {limit} failed sign-ins in a minute from {which}; "
                         "Onshape was not asked", headers={"Retry-After": str(wait)})


def _open_trip(ctx):
    """(the trip's sealed fields, None) when the trip's cookie is ours, in date and its value
    is the one Onshape returned; otherwise (the fields or None, why not)."""
    fields, _previous = ctx["cookie_key"].open_fields(
        request.cookies.get(_trip_cookie(ctx)[0], ""))
    if not isinstance(fields, dict) or not isinstance(fields.get("state"), str) \
            or not isinstance(fields.get("return"), str) \
            or not isinstance(fields.get("began"), int):
        return None, "no trip's cookie this front server can read: the trip was not begun " \
                     "in this browser, or its callback was used already"
    trip = {**fields, "return": safe_return(fields["return"])}
    if ctx["clock"].now() - fields["began"] >= SIGNIN_TRIP_S:
        return trip, f"the trip began more than {SIGNIN_TRIP_S} s ago"
    if not hmac.compare_digest(request.args.get("state", "").encode(),
                               fields["state"].encode()):
        return trip, "the returned value is not the one sent out"
    return trip, None


def _ask_onshape(ctx, code):
    """(the signed-in `Identity`, the calls made): the code exchanged for tokens, then who
    the user is and their groups. A user in no company or classroom is a group of one: their
    own Onshape id, named by their name."""
    onshape = ctx["onshape"]
    # The calls of the interface made so far, each counted as it is made (the token exchange
    # is not one of them), for the sign-in's line and the calibration's record.
    g.penguin_onshape_calls = 0
    left = _wait_left(ctx)
    if left is not None:
        raise asked_to_wait(left, f"Onshape asked to wait; {left} s are left, and no call was "
                                  "made")
    try:
        tokens = onshape.exchange(code)
        g.penguin_onshape_calls += 1
        user_id, user_name = onshape.who(tokens)
        g.penguin_onshape_calls += 1
        groups = onshape.groups(tokens, user_id)
    except OnshapeUnreachable as exc:
        raise FrontError("front.onshape_unreachable", str(exc)) from None
    except OnshapeRefused as exc:
        raise FrontError("front.sign_in_failed", str(exc)) from None
    if not groups:
        groups = [(user_id, user_name)]
    now = int(ctx["clock"].now())
    stored = {"access": tokens["access"], "refresh": tokens["refresh"],
              "expires_at": now + tokens["expires_in"]}
    return Identity(user_id, user_name, tuple(groups), stored, now, now), 2


def _signed_in(ctx, identity, return_to, calls):
    """The ending of a sign-in: the cookie, the `sign_in` line, and back to `return`; in the
    small window, its last page in place of going back."""
    trip = g.get("penguin_trip") or {"window": False, "page_id": None}
    response = plain_pages.window_end(None, press=trip.get("press", False)) \
        if trip["window"] else redirect(return_to, 302)
    set_cookie_for(response, identity)
    cookie = response.penguin_cookie
    # With the groups the cookie kept: Claude reaches none the page would not show.
    note_reach(ctx, replace(identity, groups=identity.groups[:cookie["kept"]]))
    ctx["sign_ins_failing"].finished()
    ctx["log"].write("sign_in", user_key=identity.user_id, user_name=identity.user_name,
                     groups=[{"id": gid, "name": name} for gid, name in identity.groups],
                     dev_identity=False, onshape_calls=calls, cookie_bytes=cookie["bytes"],
                     groups_kept=cookie["kept"], **_trip_fields(**trip))
    recorder = ctx["onshape"].recorder
    if recorder is not None:
        recorder.signed_in(cookie, calls, len(identity.groups))
    return response


def _not_set_up(ctx, return_to):
    """The reduced form's answer to `/signin` and its callback: signing in is not set up (the
    Onshape app's identifier or secret not given), so the failed sign-in page at once, with
    `front.sign_in_unavailable` and its `error` line; nothing is sent to Onshape."""
    return _failed(ctx, FrontError(
        "front.sign_in_unavailable",
        f"{request.path}: signing in with Onshape is not set up on this front server "
        "(PENGUIN_ONSHAPE_CLIENT_ID or PENGUIN_ONSHAPE_CLIENT_SECRET not given); nothing was "
        "sent to Onshape"), return_to)


def _failed(ctx, exc, return_to):
    """The ending of a failed trip: the failed sign-in page with the report, its `error`
    line, and the trip's cookie removed."""
    report = exc.report
    wait_s = int(exc.headers["Retry-After"]) if exc.code == "onshape.asked_too_often" \
        and "Retry-After" in exc.headers else None
    if wait_s is not None:
        report = {**report, "remedy": plain_pages.again_in(wait_s)}
    trip = g.get("penguin_trip") or {"window": False, "page_id": None}
    # The `error` line every error report answered writes (app.py), here for a page: never
    # the query, which carries Onshape's code.
    ctx["log"].write("error", code=report["code"], status=exc.status, method=request.method,
                     path=target_path(), detail=report["detail"], **_trip_fields(**trip))
    recorder = ctx["onshape"].recorder if ctx["onshape"] is not None else None
    if recorder is not None:
        recorder.failed(report["code"], g.get("penguin_onshape_calls", 0))
    if trip["window"]:
        response = plain_pages.window_end(report, exc.status, wait_s=wait_s)
    else:
        response = plain_pages.failed_sign_in(report, exc.status, return_to, wait_s)
    response.headers.update(exc.headers)
    if wait_s is not None:
        name, attributes = _cookie_of(ctx, WAIT_COOKIE)
        response.set_cookie(name, str(math.ceil(ctx["clock"].now() + wait_s)), max_age=wait_s,
                            **attributes)
    _remove_trip(ctx, response)
    return response


def _trip_cookie(ctx):
    return _cookie_of(ctx, TRIP_COOKIE)


def _cookie_of(ctx, name):
    """(the cookie's name, its attributes), for the two cookies of a trip: hosted
    `__Host-<name>` at `Path=/`, which the prefix requires; on one machine `<name>` at
    `/signin`."""
    attributes = cookie_attributes(ctx["settings"])
    if attributes["secure"]:
        return cookie_name(True, name), attributes
    return name, {**attributes, "path": TRIP_PATH}


def _remove_trip(ctx, response):
    name, attributes = _trip_cookie(ctx)
    response.delete_cookie(name, **attributes)


def signout():
    """`POST /api/signout`: the cookie removed. No call to Onshape, no sign-in needed; a
    second sign-out answers the same."""
    ctx = context()
    identity = identity_or_none()
    response = jsonify({})
    response.delete_cookie(session_cookie_name(ctx["settings"]),
                           **cookie_attributes(ctx["settings"]))
    ctx["log"].write("sign_out", user_key=None if identity is None else identity.user_id)
    return response


def signed_out():
    """`GET /signed-out`: the plain page after signing out."""
    return plain_pages.signed_out()
