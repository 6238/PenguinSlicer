"""Who is signed in: the development identity, `GET /signin`, the cookie read and extended on
every request, `GET /api/me`, and the check of the current group (README-details.md, "The
development identity", "The cookie", "Groups and the current group").

- `signed_in()` gives the signed-in user's `Identity`, read from the cookie and from nowhere
  else, or refuses `401` `front.not_signed_in`. An answer to a request whose cookie was last
  used more than `COOKIE_EXTEND_AFTER_S` ago carries a new cookie moving the thirty days on.
- `current_group(identity)` gives the current group's id from `X-PenguinSlicer-Group` or, on
  a `GET`, the query parameter `group`, accepted only when the cookie lists it or it is the
  user's own id, their configuration Only me; otherwise
  `403` `front.group_not_allowed` and a `refused` line. A request that acts for a group is
  marked by `acts_for_group`, so the tests find every one of them by themselves.
"""

from dataclasses import replace

from flask import g, redirect, request

from .acting import acting_now
from .answers import target_path
from .context import context
from .cookie import (COOKIE_EXTEND_AFTER_S, COOKIE_LIFETIME_S, COOKIE_SIZE_LINE_BYTES,
                     Identity, cookie_name, cookie_size)
from .errors import FrontError
from .last_printer import last_printer
from .panel_rules import (IN_HEADER, IN_ONSHAPE, USER_HEADER, is_onshape_id, request_page_id,
                          shape)

#: The one `/api/` request a different user at the browser does not refuse.
LINES_PATH = "/api/onshape/lines"

#: The development identity's four fixed values (README-details.md, "Running phase 2 on one
#: machine"), so that a configuration can be written by hand for its group.
DEV_IDENTITY = Identity("dev-user", "Development User",
                        (("dev-group", "Development Group"),), None, 0)
GROUP_HEADER = "X-PenguinSlicer-Group"
GROUP_PARAMETER = "group"
#: The most of a value from the browser a refusal line holds.
_LINE_VALUE_CHARS = 200


def register(app):
    app.add_url_rule("/api/me", "me", me, methods=["GET"])


def sign_in_dev_identity():
    """`GET /signin` with the development identity on: its cookie at once and straight to
    `return`, with no call to Onshape."""
    ctx = context()
    identity = DEV_IDENTITY.used(ctx["clock"].now())
    response = redirect(safe_return(request.args.get("return", "")), 302)
    set_cookie_for(response, identity)
    ctx["log"].write("sign_in", user_key=identity.user_id, user_name=identity.user_name,
                     groups=[{"id": gid, "name": name} for gid, name in identity.groups],
                     dev_identity=True)
    return response


def cookie_attributes(settings):
    """The attributes of every cookie the front server sets, the one decision of them
    (README-details.md, "The cookie"): `HttpOnly` and `Path=/` always; hosted (an `https`
    `PENGUIN_BASE_URL`) `Secure; SameSite=None`, the kind a browser sends to a page embedded
    in another site, as Onshape's panel needs from phase 4 (PenguinCAM's `EMBED_COOKIES`); on
    one machine over plain HTTP `SameSite=Lax` without `Secure`. No `Domain`, ever: a
    hosted cookie's name carries `__Host-` (`session_cookie_name`), which a browser accepts
    only with `Secure`, `Path=/` and no `Domain`."""
    hosted = _hosted(settings)
    return {"path": "/", "httponly": True, "secure": hosted,
            "samesite": "None" if hosted else "Lax"}


def _hosted(settings):
    return settings.base_url.startswith("https://")


def session_cookie_name(settings):
    """The cookie's name: `__Host-penguinslicer` hosted, `penguinslicer` on one machine."""
    return cookie_name(_hosted(settings))


#: The app's address in a browser tab, where a sign-in ends unless it names another page.
APP = "/app"


def safe_return(value):
    """`value` when it is a path of this site (a single leading `/`, no backslash, which a
    browser reads as a slash, and no control character); otherwise the app, `/app`. `/`, the
    landing page, needs no sign-in and becomes the app too, its query kept (but for the panel's): a page of a release from before the landing page, when the
    app was at `/`, asks to come back there."""
    if not value.startswith("/") or value.startswith("//") or "\\" in value \
            or any(ord(c) < 0x20 or ord(c) == 0x7f for c in value):
        return APP
    path, mark, query = value.partition("?")
    if path == "/" and "in=onshape" not in query.split("&"):
        return APP + mark + query
    return value


def me():
    """`GET /api/me`: the signed-in user, their groups and configurations, from the cookie,
    and the printer they last sent to; from phase 4, inside Onshape's panel, with the tokens
    renewed first when they are expiring (`token_renewal.opening`); and 30 days after the
    groups were last read, from the groups read again from Onshape (`groups_read_again`)."""
    from .groups_again import groups_due, groups_read_again

    identity = signed_in()
    ctx = context()
    if request.headers.get(IN_HEADER) == IN_ONSHAPE and identity.tokens is not None \
            and ctx["onshape"] is not None:
        # The sign-in checked when the panel opens (token_renewal.opening).
        from .token_renewal import opening
        identity = opening(ctx, identity, request_page_id(request.headers))
    if groups_due(ctx, identity):
        return groups_read_again(ctx, identity)
    return me_answer(identity)


def me_answer(identity):
    """The answer of `GET /api/me`, and the person's Claude record brought up to date with the
    groups it lists (`claude_users.note_reach`). `claude` is there, true, for a person who may
    use PenguinSlicer through Claude."""
    from .claude_users import let_in, note_reach

    ctx = context()
    note_reach(ctx, identity)
    return {"user": {"id": identity.user_id, "name": identity.user_name},
            "groups": [{"id": gid, "name": name} for gid, name in identity.groups],
            "configurations": [{"id": cid, "name": name}
                               for cid, name in identity.configurations],
            "last_printer": last_printer(ctx, identity.user_id),
            **({"claude": True} if let_in(ctx["settings"], identity.user_id) else {})}


def identity_or_none():
    """The signed-in user's `Identity`, or None; notes a cookie due to be extended. A cookie
    only the previous cookie key reads is due at once: its answer writes it again with the
    current key, and the use writes the line `cookie_previous_key` (README-details.md, "Two
    cookie keys, and replacing one")."""
    if "penguin_identity" in g:
        return g.penguin_identity
    acting = acting_now()
    if acting is not None:
        # Asked by the front server itself for a person (acting.py): no cookie is looked at.
        g.penguin_identity = acting.identity
        return acting.identity
    ctx = context()
    now = ctx["clock"].now()
    identity, previous = ctx["cookie_key"].open_noting_key(
        request.cookies.get(session_cookie_name(ctx["settings"]), ""), now)
    g.penguin_identity = identity
    if identity is not None and previous:
        ctx["log"].write("cookie_previous_key", user_key=identity.user_id,
                         path=target_path())
        g.penguin_extend = identity.used(now)
    elif identity is not None and now - identity.used_at > COOKIE_EXTEND_AFTER_S:
        g.penguin_extend = identity.used(now)
    return identity


def signed_in():
    """The signed-in user's `Identity`, or `401` `front.not_signed_in`. From phase 4, on an
    `/api/` request other than `POST /api/onshape/lines`, an `X-PenguinSlicer-Onshape-User`
    of Onshape's id form that is not, letter case set aside, the cookie's user is a different
    person at the browser: `front.not_signed_in`, and the line `panel_user_mismatch` with the
    two ids' shapes. A value of any other form is ignored."""
    identity = identity_or_none()
    if identity is None:
        raise FrontError("front.not_signed_in",
                         f"{request.method} {request.path}: no cookie this front server can "
                         "read and in date")
    # No browser, and so nobody else at it, when the front server asks for a person itself.
    panel_user = None if acting_now() is not None else request.headers.get(USER_HEADER)
    if request.path.startswith("/api/") and request.path != LINES_PATH \
            and is_onshape_id(panel_user) and panel_user.lower() != identity.user_id.lower():
        page_id = request_page_id(request.headers)
        context()["log"].write("panel_user_mismatch",
                               **({"page_id": page_id} if page_id else {}),
                               user_key=identity.user_id, panel_user=shape(panel_user),
                               user=shape(identity.user_id), method=request.method,
                               path=target_path())
        raise FrontError("front.not_signed_in",
                         f"{request.method} {request.path}: Onshape names another user than "
                         "the cookie's")
    return identity


def acts_for_group(view):
    """Mark `view` as a request that acts for a group."""
    view.penguin_acts_for_group = True
    return view


def current_group(identity):
    """The current group's id, accepted only when it is a configuration of the user's."""
    header = request.headers.get(GROUP_HEADER)
    queries = request.args.getlist(GROUP_PARAMETER) if request.method in ("GET", "HEAD") \
        else []
    query = queries[0] if queries else None
    named = header if header is not None else query
    why = None
    if len(set(queries)) > 1:
        why = "the query names more than one group"
    elif header is not None and query is not None and header != query:
        why = "the header and the query name different groups"
    elif named is None or named == "":
        why = "no group named"
    elif identity.group_name(named) is None:
        why = "a group the cookie does not list"
    if why is not None:
        raise group_not_allowed(identity, why, header=_cut(header), query=_cut(query))
    g.penguin_group = named
    return named


def group_not_allowed(identity, why, **shown):
    """The refusal `403` `front.group_not_allowed`, its line `refused` written with `shown`, what
    the request named."""
    path = target_path()
    context()["log"].write("refused", reason="group_not_allowed", why=why,
                           user_key=identity.user_id, method=request.method, path=path, **shown)
    return FrontError("front.group_not_allowed", f"{request.method} {path}: {why}")


def _cut(value):
    return value if value is None else value[:_LINE_VALUE_CHARS]


def set_cookie_for(response, identity):
    """Set the cookie holding `identity` on `response`: its groups cut, in their order, to
    those that keep the cookie under its line (`CookieKey.seal_fitted`), with a line
    `groups_dropped` when any is dropped, and a line `cookie_large` when the cookie still
    reaches the line (a first group that alone passes it)."""
    ctx = context()
    name = session_cookie_name(ctx["settings"])
    value, kept = ctx["cookie_key"].seal_fitted(identity, name)
    response.set_cookie(name, value, max_age=COOKIE_LIFETIME_S,
                        **cookie_attributes(ctx["settings"]))
    size = cookie_size(value, name)
    dropped = len(identity.groups) - len(kept.groups)
    if dropped:
        ctx["log"].write("groups_dropped", user_key=identity.user_id, kept=len(kept.groups),
                         dropped=dropped, bytes=size)
    if size >= COOKIE_SIZE_LINE_BYTES:
        ctx["log"].write("cookie_large", bytes=size, user_key=identity.user_id,
                         groups=len(kept.groups))
    response.penguin_cookie = {"bytes": size, "kept": len(kept.groups), "dropped": dropped}
    return response


def extend_cookie(response):
    """After every answer: the new cookie moving the thirty days on, when one is due and the
    answer does not already set the cookie. From phase 4 it carries the newest pair of
    Onshape's tokens this front server holds for the user, never an older one its request
    arrived with (token_renewal.py), and says so in the line `cookie_tokens_newer`. An answer
    to the front server's own request for a person (acting.py) never carries one."""
    if acting_now() is not None:
        return response
    extended = g.get("penguin_extend")
    if extended is None:
        return response
    ctx = context()
    name = session_cookie_name(ctx["settings"])
    if not any(value.startswith(name + "=") for value in response.headers.getlist("Set-Cookie")):
        renewals = ctx.get("renewals")
        newer = renewals.newer_than(extended) if renewals is not None else None
        if newer is not None:
            extended = replace(extended, tokens=newer)
            page_id = request_page_id(request.headers)
            ctx["log"].write("cookie_tokens_newer", **({"page_id": page_id} if page_id else {}),
                             user_key=extended.user_id, path=target_path())
        set_cookie_for(response, extended)
    return response
