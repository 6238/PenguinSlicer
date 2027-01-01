"""Renewing the user's Onshape tokens, from phase 4 (README-details.md, "Renewing Onshape's
tokens"; contracts/wizard-front-server.md, "Renewing Onshape's tokens").

From phase 4 two requests call Onshape for a signed-in user: `POST /api/onshape/parts` and
a `GET /api/me` that reads the user's groups again (`groups_again.py`), whose failure is never the
request's. Onshape's access token lasts an hour, and a renewal spends
the renewal token it used (BELIEVED: Onshape's OAuth guide, "each refresh returns a new
refresh token"), so two renewals of one pair, or an old pair written back over a new one,
would end the sign-in. So:

- `UserCalls` renews before a call when the cookie's own expiry time for the access token is
  within `RENEW_BEFORE_S` or past (`expiring`), and once when Onshape answers a call `401`
  (`unauthorised`); a second `401` is `front.not_signed_in`. The answer to the request sets
  the cookie with the new pair (`g.penguin_extend`, written by `identity.extend_cookie`).
- `Renewals`, one for the front server, runs a user's renewals one at a time, and remembers
  for `SPENT_KEPT_S` which pair replaced a spent renewal token: a request holding that token
  is given the same pair without asking Onshape (`shared`).
- It remembers for `NEWEST_KEPT_S` the newest pair it holds for each user, so that an answer
  that only moves the cookie's thirty days on writes that pair, never the older one its
  request arrived with (`identity.extend_cookie`, the line `cookie_tokens_newer`).
- When Onshape refuses a renewal token, the answer is `503` `front.sign_in_renewing`, a quiet
  retry carrying the browser's newest cookie; a token refused before (remembered for
  `REFUSED_KEPT_S`) is `401` `front.not_signed_in`, and the page shows Connect.

From Sun 2026-12-06 the page's opening `GET /api/me` from Onshape's panel renews tokens that
are expiring before anything else (`opening`, why `opening`): a refusal there is `401`
`front.not_signed_in` at once, so that the page shows Connect before it asks Onshape's page
for a click.

Each case writes one line `onshape_renewal` (`user_key`, `why`, `outcome`, `ms`, `page_id`;
for `refused`, `status` and Onshape's `reason`, cut and without a token). What is remembered
is lost at a restart: a renewal refused because of it is the quiet retry above, but at the
opening `front.not_signed_in`. No line holds a token.
"""

import threading
import zlib
from dataclasses import replace

from flask import g

from .errors import FrontError
from .onshape import OnshapeRefused, OnshapeUnreachable

#: Renew when the access token's expiry, as the cookie holds it, is this near or past
#: (PenguinCAM's margin, SEEN in production).
RENEW_BEFORE_S = 300
#: How long the pair that replaced a spent renewal token is remembered.
SPENT_KEPT_S = 120
#: How long a renewal token Onshape refused is remembered.
REFUSED_KEPT_S = 600
#: How long the newest pair of a user is remembered (*proposed*): the access token's hour.
NEWEST_KEPT_S = 3600
#: The most entries each memory holds (*proposed*), the oldest dropped first: far above the
#: users of one front server in an hour, far below what would strain its memory.
MEMORY_ENTRIES = 10_000
#: The locks a user's renewals take, chosen by the user key (*proposed*): two users may share
#: one, which only makes their renewals wait for each other.
LOCKS = 64


class RenewalUnreachable(Exception):
    """Onshape did not answer a renewal: `front.onshape_unreachable` at the panel's opening,
    `onshape.unreachable` on a pick."""


class _Memory:
    """A map whose entries are forgotten `kept_s` after they were put, at most
    `MEMORY_ENTRIES`, the oldest dropped first (the lock of `Renewals` held)."""

    def __init__(self, kept_s):
        self.kept_s = kept_s
        self._items = {}

    def put(self, key, value, now):
        self._items.pop(key, None)
        self._items[key] = (value, now)
        while len(self._items) > MEMORY_ENTRIES:
            del self._items[next(iter(self._items))]

    def get(self, key, now):
        found = self._items.get(key)
        if found is None:
            return None
        if now - found[1] >= self.kept_s:
            del self._items[key]
            return None
        return found[0]


class Renewals:
    """What one front server remembers of its renewals."""

    def __init__(self, clock):
        self._clock = clock
        self._guard = threading.Lock()
        self._locks = [threading.Lock() for _ in range(LOCKS)]
        self._spent = _Memory(SPENT_KEPT_S)
        self._refused = _Memory(REFUSED_KEPT_S)
        self._newest = _Memory(NEWEST_KEPT_S)

    def _lock_of(self, user_key):
        return self._locks[zlib.crc32(user_key.encode("utf-8", "replace")) % LOCKS]

    def renew(self, onshape, identity, why, log, page_id=None):
        """The user's new tokens in the cookie's form (`access`, `refresh`, `expires_at`), or
        a refusal: `FrontError` `front.sign_in_renewing` or `front.not_signed_in`, or
        `RenewalUnreachable`."""
        user = identity.user_id
        refresh = (identity.tokens or {}).get("refresh")
        started = self._clock.now()
        line = {"user_key": user, "why": why, **({"page_id": page_id} if page_id else {})}

        def written(outcome, **extra):
            log.write("onshape_renewal", **line, outcome=outcome,
                      ms=round((self._clock.now() - started) * 1000), **extra)

        if not isinstance(refresh, str) or not refresh:
            written("refused_again", detail="the cookie holds no renewal token")
            raise FrontError("front.not_signed_in",
                             "the cookie holds no renewal token of Onshape's to renew with")
        with self._lock_of(user):
            now = self._clock.now()
            with self._guard:
                shared = self._spent.get(refresh, now)
                refused = self._refused.get(refresh, now)
            if shared is not None:
                written("shared")
                return dict(shared)
            if refused is not None:
                written("refused_again")
                raise FrontError("front.not_signed_in",
                                 "Onshape refused this renewal token before; the sign-in is "
                                 "over")
            try:
                fresh = onshape.renew(refresh, access=(identity.tokens or {}).get("access"),
                                      user_key=user)
            except FrontError as exc:              # Onshape asked to wait
                written("unreachable", detail=exc.report["detail"])
                raise
            except OnshapeUnreachable as exc:
                written("unreachable", detail=str(exc))
                raise RenewalUnreachable(str(exc)) from None
            except OnshapeRefused as exc:
                with self._guard:
                    self._refused.put(refresh, True, self._clock.now())
                written("refused", status=exc.status, reason=exc.reason)
                raise FrontError("front.sign_in_renewing",
                                 f"Onshape refused the renewal token of this cookie "
                                 f"({exc.status}); another answer may have renewed it") \
                    from None
            now = self._clock.now()
            tokens = {"access": fresh["access"],
                      "refresh": fresh["refresh"] or refresh,
                      "expires_at": int(now) + fresh["expires_in"]}
            with self._guard:
                self._spent.put(refresh, tokens, now)
                self._newest.put(user, tokens, now)
            written("renewed")
            return dict(tokens)

    def newer_than(self, identity):
        """The newest pair this front server holds for the user, when it is newer than the
        cookie's (a later expiry); None otherwise."""
        if identity.tokens is None:
            return None
        with self._guard:
            newest = self._newest.get(identity.user_id, self._clock.now())
        if newest is None or newest.get("refresh") == identity.tokens.get("refresh"):
            return None
        mine = identity.tokens.get("expires_at")
        if isinstance(mine, int) and mine >= newest["expires_at"]:
            return None
        return dict(newest)


def expiring(ctx, identity):
    """Whether the cookie's access token's hour has passed or is within `RENEW_BEFORE_S`."""
    expires = (identity.tokens or {}).get("expires_at")
    return isinstance(expires, int) and expires - ctx["clock"].now() <= RENEW_BEFORE_S


def opening(ctx, identity, page_id):
    """The sign-in checked when the panel opens: the identity with renewed tokens when they
    are expiring (the answer sets the cookie with them), else as it is. Onshape refusing is
    `front.not_signed_in`; not answering, `front.onshape_unreachable`."""
    if not expiring(ctx, identity):
        return identity
    try:
        tokens = ctx["renewals"].renew(ctx["onshape"], identity, "opening", ctx["log"],
                                       page_id)
    except RenewalUnreachable as exc:
        raise FrontError("front.onshape_unreachable",
                         f"GET /api/me: renewing the tokens at the panel's opening: {exc}") \
            from None
    except FrontError as exc:
        if exc.code != "front.sign_in_renewing":
            raise
        raise FrontError("front.not_signed_in",
                         "GET /api/me: Onshape refused to renew the tokens at the panel's "
                         "opening") from None
    renewed = replace(identity, tokens=tokens).used(ctx["clock"].now())
    g.penguin_identity = renewed
    g.penguin_extend = renewed
    return renewed


class UserCalls:
    """One request's calls to Onshape for the signed-in user, with the tokens of its cookie,
    renewed as the rules above say. `calls` counts the calls made."""

    def __init__(self, ctx, identity, *, page_id=None, pick_number=None):
        self._ctx = ctx
        self.identity = identity
        self.page_id = page_id
        self.pick_number = pick_number
        self.calls = 0
        self._renewed_on_401 = False

    def _renew(self, why):
        tokens = self._ctx["renewals"].renew(self._ctx["onshape"], self.identity, why,
                                             self._ctx["log"], self.page_id)
        self.identity = replace(self.identity, tokens=tokens).used(self._ctx["clock"].now())
        # The answer sets the cookie with the new pair (identity.extend_cookie).
        g.penguin_identity = self.identity
        g.penguin_extend = self.identity

    def ask(self, target, *, step, **kwargs):
        """One call (`Onshape.ask`) with fresh tokens: renewed first when they are expiring,
        and once more when Onshape answers `401`, the call made again; a second `401` is
        `front.not_signed_in`."""
        if expiring(self._ctx, self.identity):
            self._renew("expiring")
        answer = self._ask(target, step, kwargs)
        # A download after an export's redirect is not renewed for: its `401` is the
        # export's failure (*proposed*; a renewal there would need the export made again).
        if answer.status == 401 and step != "download" and kwargs.get("authorised", True):
            if self._renewed_on_401:
                raise FrontError("front.not_signed_in",
                                 f"Onshape answered 401 to {answer.endpoint} again after a "
                                 "renewal")
            self._renewed_on_401 = True
            self._renew("unauthorised")
            answer = self._ask(target, step, kwargs)
            if answer.status == 401:
                raise FrontError("front.not_signed_in",
                                 f"Onshape answered 401 to {answer.endpoint} with the renewed "
                                 "tokens")
        return answer

    def _ask(self, target, step, kwargs):
        self.calls += 1
        return self._ctx["onshape"].ask(target, self.identity.tokens, step=step,
                                        user_key=self.identity.user_id, page_id=self.page_id,
                                        pick_number=self.pick_number, **kwargs)
