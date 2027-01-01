"""The user's groups read again from Onshape (README-details.md, "Groups and the current group";
contracts/wizard-front-server.md, "Choosing a printer").

The groups are read at sign-in, and again at a `GET /api/me` once `GROUPS_READ_AGAIN_AFTER_S`
have passed since the last reading, as the cookie says: one call to Onshape's `/companies`
with the tokens in the cookie (renewed as token_renewal.py says), whose answer is kept in the
line `onshape_answer`. The fresh list is written into the cookie in the same answer, and the
answer is `/api/me`'s from the groups the cookie now lists.

A reading signs nobody out: whatever fails (no answer, a failure or a refusal of Onshape's,
the tokens' renewal refused) leaves the answer as the cookie has it, with the tokens renewed
when they were, and a later `GET /api/me` asks again, at most `GROUPS_READS_PER_HOUR` times in
any hour for a user. Each reading writes one line `groups_read_again`, whose `failed` says why
it failed (`too_often` for one not made).
"""

from dataclasses import replace

from flask import g, jsonify, request

from .errors import FrontError
from .identity import me_answer, set_cookie_for
from .onshape import COMPANIES, COMPANIES_QUERY, OnshapeUnreachable, groups_of
from .panel_rules import request_page_id
from .ratelimit import RateLimit
from .token_renewal import RenewalUnreachable, UserCalls

#: How long a reading of a user's groups holds: 30 days.
GROUPS_READ_AGAIN_AFTER_S = 2_592_000
#: The most readings of one user's groups in any hour.
GROUPS_READS_PER_HOUR = 4
HOUR_S = 3600


def register(app):
    ctx = app.extensions["penguin_front"]
    ctx["groups_reads"] = RateLimit(ctx["clock"], GROUPS_READS_PER_HOUR, window_s=HOUR_S)


def groups_due(ctx, identity):
    """Whether the cookie's groups are to be read again: 30 days after their last reading, or
    now when the cookie does not say when that was. Never for an identity without Onshape's
    tokens."""
    return identity.tokens is not None and ctx["onshape"] is not None and (
        identity.groups_read_at is None
        or ctx["clock"].now() - identity.groups_read_at >= GROUPS_READ_AGAIN_AFTER_S)


def groups_read_again(ctx, identity):
    page_id = request_page_id(request.headers)
    calls = UserCalls(ctx, identity, page_id=page_id)
    line = {**({"page_id": page_id} if page_id else {}), "user_key": identity.user_id}

    def as_it_is(failed, **extra):
        """The answer as the cookie has it (with the renewed tokens, when renewed)."""
        ctx["log"].write("groups_read_again", **line, calls=calls.calls, failed=failed, **extra)
        return me_answer(calls.identity)

    if ctx["groups_reads"].take(identity.user_id) is not None:
        return as_it_is("too_often")
    try:
        answer = calls.ask(COMPANIES, step="groups", query=COMPANIES_QUERY, keep_answer=True)
    except (OnshapeUnreachable, RenewalUnreachable):
        return as_it_is("front.onshape_unreachable")
    except FrontError as exc:
        return as_it_is(exc.code)
    if answer.status == 429 or answer.status >= 500:
        return as_it_is("front.onshape_unreachable", status=answer.status)
    body = answer.json()
    if not 200 <= answer.status < 300 or not isinstance(body, dict):
        return as_it_is("refused", status=answer.status)
    fresh = groups_of(body)
    now = int(ctx["clock"].now())
    read = replace(calls.identity, groups_read_at=now,
                   groups=tuple(fresh) or ((identity.user_id, identity.user_name),)).used(now)
    response = jsonify({})
    set_cookie_for(response, read)
    kept = response.penguin_cookie["kept"]
    # The cookie is set here: nothing more moves it on in this answer.
    g.penguin_extend = None
    g.penguin_identity = replace(read, groups=read.groups[:kept])
    response.set_data(jsonify(me_answer(g.penguin_identity)).get_data())
    ctx["log"].write("groups_read_again", **line, groups=len(fresh), kept=kept,
                     calls=calls.calls)
    return response
