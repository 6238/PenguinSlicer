"""The user's groups read again from Onshape, from phase 4 (README-details.md, "Groups and
the current group"; contracts/wizard-front-server.md, "Inside Onshape's panel", `GET
/api/me`).

Only `GET /api/me` with `X-PenguinSlicer-In: onshape` and `X-PenguinSlicer-Onshape-Company`
naming a company the cookie does not list comes here: one call to Onshape's `/companies`
with the tokens in the cookie (renewed as token_renewal.py says), whose answer is kept in
the line `onshape_answer`. The fresh list is written into the cookie in the same answer, the
company placed straight after the first group when Onshape lists it, so that the cut to
3,800 bytes keeps it; the answer is `/api/me`'s from the groups the cookie now lists. What
the browser says is never proof: only Onshape's answer adds a group.

Onshape not answering (no answer, `429`, 500 or above) is `503` `front.onshape_unreachable`,
a quiet retry; any other refusal of Onshape's leaves the answer as the cookie has it. Each
read writes one line `groups_read_again`.

The front server bounds these reads itself, since the page's memory of a day is in the
browser's storage, which a browser may refuse and a script ignores: a company Onshape did
not list for the user is not read again for `NOT_IN_COMPANY_S`, and a user is read again at
most `GROUPS_READS_PER_HOUR` times in any hour. Past either, the answer is as the cookie has
it, with no call, and the line says why (`failed` `not_in_company` or `too_often`).
"""

import threading
from dataclasses import replace

from flask import g, jsonify, request

from .errors import FrontError
from .identity import me_answer, set_cookie_for
from .onshape import COMPANIES, COMPANIES_QUERY, OnshapeUnreachable, groups_of
from .panel_rules import request_page_id
from .ratelimit import RateLimit
from .token_renewal import RenewalUnreachable, UserCalls

#: The most reads again of one user's groups in any hour (*proposed*).
GROUPS_READS_PER_HOUR = 4
HOUR_S = 3600
#: How long a company Onshape did not list for a user is not read again (*proposed*: a day,
#: as the page's own memory), and the most such pairs remembered, the oldest dropped first.
NOT_IN_COMPANY_S = 86_400
NOT_IN_COMPANY_ENTRIES = 10_000


class NotInCompany:
    """The companies Onshape did not list for a user when it was last asked, for
    `NOT_IN_COMPANY_S`, in memory only; every `note` drops the pairs past their time."""

    def __init__(self, clock):
        self._clock = clock
        self._pairs = {}
        self._lock = threading.Lock()

    def note(self, user_key, company):
        now = self._clock.now()
        key = (user_key, company.lower())
        with self._lock:
            self._pairs.pop(key, None)
            # The oldest is first (a pair noted again goes to the end), so the first pair
            # still within its time ends the look.
            while self._pairs:
                oldest = next(iter(self._pairs))
                if now - self._pairs[oldest] < NOT_IN_COMPANY_S:
                    break
                del self._pairs[oldest]
            self._pairs[key] = now
            while len(self._pairs) > NOT_IN_COMPANY_ENTRIES:
                del self._pairs[next(iter(self._pairs))]

    def knows(self, user_key, company):
        with self._lock:
            at = self._pairs.get((user_key, company.lower()))
            return at is not None and self._clock.now() - at < NOT_IN_COMPANY_S

    def held(self):
        """How many pairs are remembered (for the tests)."""
        with self._lock:
            return len(self._pairs)


def register(app):
    ctx = app.extensions["penguin_front"]
    ctx["groups_reads"] = RateLimit(ctx["clock"], GROUPS_READS_PER_HOUR, window_s=HOUR_S)
    ctx["not_in_company"] = NotInCompany(ctx["clock"])


def groups_read_again(ctx, identity, company):
    page_id = request_page_id(request.headers)
    calls = UserCalls(ctx, identity, page_id=page_id)
    line = {**({"page_id": page_id} if page_id else {}), "user_key": identity.user_id,
            "company": company}

    def failed(code, **extra):
        ctx["log"].write("groups_read_again", **line, calls=calls.calls, failed=code, **extra)

    if ctx["not_in_company"].knows(identity.user_id, company):
        failed("not_in_company")
        return me_answer(identity)
    if ctx["groups_reads"].take(identity.user_id) is not None:
        failed("too_often")
        return me_answer(identity)
    try:
        answer = calls.ask(COMPANIES, step="groups", query=COMPANIES_QUERY, keep_answer=True)
    except (OnshapeUnreachable, RenewalUnreachable) as exc:
        failed("front.onshape_unreachable")
        raise FrontError("front.onshape_unreachable",
                         f"GET /api/me: reading the groups again: {exc}") from None
    except FrontError as exc:
        failed(exc.code)
        raise
    identity = calls.identity
    if answer.status == 429 or answer.status >= 500:
        failed("front.onshape_unreachable", status=answer.status)
        raise FrontError("front.onshape_unreachable",
                         f"GET /api/me: reading the groups again: Onshape answered "
                         f"{answer.status}")
    body = answer.json()
    if not 200 <= answer.status < 300 or not isinstance(body, dict):
        # The answer as the cookie has it (with the renewed tokens, when renewed).
        failed("refused", status=answer.status)
        return me_answer(identity)
    fresh = groups_of(body)
    given = len(fresh)
    if not fresh:
        fresh = [(identity.user_id, identity.user_name)]
    found = next((i for i, (gid, _name) in enumerate(fresh)
                  if gid.lower() == company.lower()), None)
    if found is None:
        ctx["not_in_company"].note(identity.user_id, company)
    if found is not None and found > 1:
        fresh.insert(1, fresh.pop(found))
    read = replace(identity, groups=tuple(fresh)).used(ctx["clock"].now())
    response = jsonify({})
    set_cookie_for(response, read)
    kept = response.penguin_cookie["kept"]
    # The cookie is set here: nothing more moves it on in this answer.
    g.penguin_extend = None
    g.penguin_identity = replace(read, groups=read.groups[:kept])
    response.set_data(jsonify(me_answer(g.penguin_identity)).get_data())
    ctx["log"].write("groups_read_again", **line, found=found is not None, groups=given,
                     kept=kept, calls=calls.calls)
    return response
