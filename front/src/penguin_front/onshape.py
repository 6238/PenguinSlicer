"""The front server's client for Onshape (README-details.md, "Signing in" and "Calls to
Onshape").

From phase 3 it does three things: the address of Onshape's approval page for a trip, the
exchange of the code Onshape returns for the user's two tokens, and the calls to Onshape's
interface a sign-in makes (who the user is, and their companies and classrooms). From
phase 4 it also renews the tokens (`renew`, `grant_type=refresh_token`) and makes the calls
of a pick and of a fresh read of the groups through `ask`, which every call goes through:
it writes each call's `onshape_call` line (with the step it served, the hop of a redirect
and Onshape's count of calls left) and so counts it, and, when asked, an `onshape_answer`
line holding the answer.

Where each shape comes from: PenguinCAM's working integration (`onshape_integration.py`,
proven against real Onshape) and Onshape's public documentation (the OAuth guide, and the
OpenAPI description at https://cad.onshape.com/api/openapi, read Sat 2026-12-05). The tests'
stand-in for Onshape (`tests/onshape_standin.py`) says which behaviours were seen and which
are only believed.

When Onshape answers `429` with a `Retry-After`, that is the time it asks PenguinSlicer to
wait, whatever its length: the call ends `onshape.asked_too_often` with the wait, and until it
has passed no call and no renewal is made for that user (`AskedWaits`, in memory).

No secret and no token is ever written to a line: a line names the endpoint, the status and
the user key.
"""

import base64
import json
import math
import re
import threading
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, quote_plus, urlencode, urlsplit

import httpx

from .requests_timing import untimed

#: Onshape's approval page and token exchange where they are SEEN working: on
#: `cad.onshape.com`, with the client's credentials in HTTP Basic at the exchange, as
#: PenguinCAM's integration has used them against real Onshape in production
#: (`onshape_integration.py`). A setting replaces each (PENGUIN_ONSHAPE_AUTHORIZE_URL,
#: PENGUIN_ONSHAPE_TOKEN_URL).
AUTHORIZE_URL = "https://cad.onshape.com/oauth/authorize"
TOKEN_URL = "https://cad.onshape.com/oauth/token"
#: The same two on the host Onshape's OAuth guide documents
#: (https://onshape-public.github.io/docs/auth/oauth/), never seen working with this client:
#: what the two settings are set to, should `cad.onshape.com` stop answering there.
DOCUMENTED_AUTHORIZE_URL = "https://oauth.onshape.com/oauth/authorize"
DOCUMENTED_TOKEN_URL = "https://oauth.onshape.com/oauth/token"
#: Onshape's interface, at the version PenguinCAM's working code calls (`/api/v13`); a setting
#: replaces it (PENGUIN_ONSHAPE_API_URL).
API_URL = "https://cad.onshape.com/api/v13"
#: The three permissions asked (the owner's ruling, Sat 2026-12-05): to read who the user is
#: and their companies and classrooms (`OAuth2ReadPII`), and their documents (`OAuth2Read`,
#: unused until phase 4, asked from the start so that nobody approves the app twice). Nothing
#: to write.
SCOPES = "OAuth2ReadPII OAuth2Read"
#: Who the user is (`id`, `name`), and the companies and classrooms they belong to (`items`,
#: each `id` and `name`), with PenguinCAM's query: active companies only.
SESSION_INFO = "/users/sessioninfo"
COMPANIES = "/companies"
COMPANIES_QUERY = {"activeOnly": "true", "includeAll": "false"}
#: The longest the front server waits for Onshape to answer one request before it treats
#: Onshape as not answering (*proposed*). A sign-in makes three requests in a row.
ONSHAPE_TIMEOUT_S = 10.0
#: The content type of the exchange and the renewal, named as PenguinCAM names it.
FORM_TYPE = "application/x-www-form-urlencoded"
#: The most characters of Onshape's reason for a refused renewal a line keeps.
REASON_CHARS = 200


def reason_of(body, tokens):
    """Onshape's reason for refusing a request to the token address: its `error` and
    `error_description` (OAuth 2's fields; BELIEVED of Onshape), joined by `: `, with the
    tokens of `tokens` and the query of every address hidden (`hidden`), cut to
    `REASON_CHARS`; None when the body gives neither as text."""
    if not isinstance(body, dict):
        return None
    given = [body[k] for k in ("error", "error_description") if _text(body.get(k))]
    if not given:
        return None
    return hidden(": ".join(given), tokens)[:REASON_CHARS]


class OnshapeRefused(Exception):
    """Onshape answered, and refused: the code at the exchange, or a call. `status` is its
    status, or None when its answer could not be read."""

    def __init__(self, what, status, reason=None):
        super().__init__(f"{what}: Onshape answered {status}")
        self.what = what
        self.status = status
        #: Onshape's own reason, from a refusal of the token address (`reason_of`).
        self.reason = reason


class OnshapeUnreachable(Exception):
    """Onshape did not answer: no connection, a time-out (`timed_out`), or, at a sign-in, an
    answer of 429 or 5xx."""

    def __init__(self, what, why, status=None, timed_out=False, bad_location=False,
                 wait_s=None):
        super().__init__(f"{what}: {why}")
        #: The seconds Onshape asked to wait, from a `429` with a `Retry-After`; else None.
        self.wait_s = wait_s
        self.what = what
        self.status = status
        self.timed_out = timed_out
        #: Onshape answered a redirect whose `Location` the HTTP client refused to read: an
        #: answer, not a silence, which the export refuses as `onshape.export_failed`.
        self.bad_location = bad_location


def wait_given(value, now):
    """The whole seconds a `Retry-After` asks for, a count of seconds or an HTTP date read
    against `now`; None when it is absent, past or cannot be read."""
    value = (value or "").strip()
    if value.isascii() and value.isdigit():
        return int(value) or None if len(value) <= 9 else None
    try:
        at = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    left = math.ceil((at if at.tzinfo else at.replace(tzinfo=timezone.utc)).timestamp() - now)
    return left if left > 0 else None


def asked_to_wait(wait_s, why):
    """The refusal of a request while Onshape has asked PenguinSlicer to wait."""
    from .errors import FrontError
    return FrontError("onshape.asked_too_often", why, headers={"Retry-After": str(wait_s)})


class AskedWaits:
    """Until when Onshape asked PenguinSlicer to wait, for each user, in memory only."""

    #: The most users held, the oldest dropped first.
    HELD = 10_000

    def __init__(self, clock):
        self._clock = clock
        self._until = {}
        self._lock = threading.Lock()

    def note(self, user_key, wait_s):
        with self._lock:
            self._until[user_key] = max(self._until.pop(user_key, 0), self._clock.now() + wait_s)
            while len(self._until) > self.HELD:
                del self._until[next(iter(self._until))]

    def left(self, user_key):
        """The whole seconds left of the user's wait, or None when there is none."""
        with self._lock:
            until = self._until.get(user_key)
            left = 0 if until is None else math.ceil(until - self._clock.now())
            if left <= 0:
                self._until.pop(user_key, None)
                return None
            return left


#: The most of an answer's body an `onshape_answer` line holds, as text.
ANSWER_LINE_CHARS = 65_536
#: The most bytes of an answer read from a call that answers JSON (*proposed*: 8 MiB, past
#: the largest assembly definition expected of a robot); reading stops one byte past it and
#: the answer is `too_large`. The export's own limit is the largest STL (picks.py).
MAX_JSON_BYTES = 8 * 1024 * 1024
#: `ask`'s `max_bytes` when none is given: `MAX_JSON_BYTES`, read at the call.
JSON_LIMIT = object()


class Answer:
    """One answer of Onshape's interface: its status, headers and body (at most the bytes
    asked, `too_large` past them), and the `endpoint` its line named."""

    def __init__(self, status, headers, body, too_large, endpoint):
        self.status = status
        self.headers = headers
        self.body = body
        self.too_large = too_large
        self.endpoint = endpoint

    def json(self):
        try:
            return json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None

    def rate_limit_remaining(self):
        """Onshape's `X-Rate-Limit-Remaining` as a whole number, or None (BELIEVED to be on
        every answer: Onshape's documentation of errors)."""
        value = self.headers.get("X-Rate-Limit-Remaining", "")
        return int(value) if value.isdigit() and len(value) < 12 else None

    def location(self):
        return self.headers.get("Location")

    def kept(self, tokens=None):
        """The fields of the `onshape_answer` line: the body as text, its first
        `ANSWER_LINE_CHARS` characters, `cut`, its whole length; for a redirect no body (it
        may repeat the signed address), its length, and the host and path it points to,
        without its query; `retry_after` on a `429`. In a kept body the request's two
        tokens (`tokens`) and the query of every address are replaced (`hidden`)."""
        redirect = 300 <= self.status < 400
        text = "" if redirect else hidden(self.body.decode("utf-8", "replace"), tokens)
        fields = {"body": text[:ANSWER_LINE_CHARS], "cut": len(text) > ANSWER_LINE_CHARS
                  or self.too_large, "bytes": len(self.body)}
        location = self.location()
        if redirect and location is not None:
            parts = urlsplit(location)
            fields["location_host"] = parts.hostname
            fields["location_path"] = parts.path
        if self.status == 429:
            fields["retry_after"] = self.headers.get("Retry-After")
        return fields


#: An address with a query, written plainly or with JSON's escaped slashes: the query is
#: what may carry a signature or a token.
_ADDRESS_QUERY = re.compile(r"""(https?:(?:\\?/){2}[^\s"'<>?#\\]*)\?[^\s"'<>#\\]*""")


#: A secret-bearing field written as `name=value` (a form, or a query with no address before
#: it): the value is what may be a code, a token or the client's secret.
_SECRET_FIELD = re.compile(
    r"(?<![A-Za-z0-9_])(code|token|access_token|refresh_token|client_secret)=[^\s&\"'<>]*")
#: The shortest value taken for a secret: every token and secret Onshape gives is far longer,
#: so a shorter one (a test's) never hides ordinary words.
SECRET_MIN_CHARS = 8
_MARKS = (("access", "[access token]"), ("refresh", "[renewal token]"),
          ("secret", "[client secret]"))


def hidden(text, tokens):
    """`text` with the access token, renewal token and client's secret of `tokens` replaced
    by `[access token]`, `[renewal token]` and `[client secret]`, as written and
    percent-encoded; the value of every `code=`, `token=`, `access_token=`, `refresh_token=`
    and `client_secret=` by `[hidden]`; and the query of every address by `[query]`: what an
    `onshape_answer` line or a renewal's reason may hold of a body Onshape wrote."""
    for field, mark in _MARKS:
        value = (tokens or {}).get(field)
        if isinstance(value, str) and len(value) >= SECRET_MIN_CHARS:
            for form in {value, quote(value, safe=""), quote_plus(value, safe="")}:
                text = text.replace(form, mark)
    text = _ADDRESS_QUERY.sub(r"\1?[query]", text)
    return _SECRET_FIELD.sub(r"\1=[hidden]", text)


class _TooSlow(httpx.TimeoutException):
    """The call's own time limit passed while its answer was still arriving: httpx's time
    limit bounds each read, not the whole answer."""


def _read_up_to(response, max_bytes, clock, deadline):
    """(the body, whether it passed `max_bytes`): reading stops past `max_bytes`, and
    `_TooSlow` is raised when a further piece arrives once `deadline` on `clock` has
    passed (the first piece is bounded by httpx's own time limit of a read)."""
    pieces, size = [], 0
    for piece in response.iter_bytes():
        if pieces and clock.now() >= deadline:
            raise _TooSlow("the answer was still arriving when the call's time ran out")
        pieces.append(piece)
        size += len(piece)
        if max_bytes is not None and size > max_bytes:
            return b"".join(pieces)[:max_bytes + 1], True
    return b"".join(pieces), False


def groups_of(body):
    """The companies and classrooms of a `/companies` answer in Onshape's order, as (id,
    name) pairs; an item without a usable id is left out, and one without a name is named by
    its id. An answer with no `items` list reads as no group."""
    items = body.get("items") if isinstance(body, dict) else None
    found, seen = [], set()
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not _text(item.get("id")) or item["id"] in seen:
            continue
        seen.add(item["id"])
        name = item.get("name")
        found.append((item["id"], name if isinstance(name, str) and name.strip()
                      else item["id"]))
    return found


class Onshape:
    """The client for one Onshape app. `log` takes `write(event, **fields)`; `clock` times
    each request for its line; `recorder`, given only by the calibration command, is told the
    shape of every answer (calibration.py)."""

    #: Times each call, not a whole export (requests_timing.Timing.out, set by the
    #: application); none by default.
    timer = None

    def __init__(self, *, client_id, client_secret, redirect_uri, log, clock,
                 authorize_url=None, token_url=None, api_url=None, recorder=None,
                 timeout_s=ONSHAPE_TIMEOUT_S):
        self._clock = clock
        self._client_id = client_id
        self._client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.authorize_url = authorize_url or AUTHORIZE_URL
        self.token_url = token_url or TOKEN_URL
        self.api_url = api_url or API_URL
        self._log = log
        self.recorder = recorder
        self._timeout_s = timeout_s
        self.waits = AskedWaits(clock)
        from .retrying import (GUARD_ONSHAPE_PER_PAGE, GUARD_ONSHAPE_PER_USER,
                               GUARD_USER_LATCH_S, LoopGuard)
        # the loop guard on the calls of one user and of one page (retrying.LoopGuard)
        self._guards = {"user": LoopGuard(clock, GUARD_ONSHAPE_PER_USER,
                                          latch_s=GUARD_USER_LATCH_S),
                        "page": LoopGuard(clock, GUARD_ONSHAPE_PER_PAGE, latch_s=None)}
        # Made at the first request: making one reads the system's certificates (about 8 ms),
        # which a front server that never signs anyone in need not pay.
        self._http = None
        self._lock = threading.Lock()

    def _client(self):
        with self._lock:
            if self._http is None:
                self._http = httpx.Client(timeout=self._timeout_s, follow_redirects=False)
            return self._http

    def approval_address(self, state):
        """The address of Onshape's approval page for a trip carrying `state`."""
        return self.authorize_url + "?" + urlencode({
            "response_type": "code", "client_id": self._client_id,
            "redirect_uri": self.redirect_uri, "scope": SCOPES, "state": state})

    def exchange(self, code):
        """The user's tokens for `code`: {"access", "refresh", "expires_in"}. The client
        authenticates with HTTP Basic, as PenguinCAM's working code does, and the
        `redirect_uri` given to the approval page is given again, as Onshape's OAuth guide
        asks. Writes one `onshape_token` line, which is not a call of the yearly allowance:
        the allowance counts the calls to Onshape's interface (Onshape's limits page)."""
        basic = base64.b64encode(f"{self._client_id}:{self._client_secret}".encode()).decode()
        started = self._clock.now()
        try:
            answer = self._send("the token exchange", "POST", self.token_url, headers={
                "Authorization": f"Basic {basic}", "Content-Type": FORM_TYPE}, data={
                "grant_type": "authorization_code", "code": code,
                "redirect_uri": self.redirect_uri})
        except OnshapeUnreachable as exc:
            self._log.write("onshape_token", status=exc.status, ms=self._ms_since(started),
                            grant="authorization_code", detail=str(exc))
            self._told_to_wait(exc.wait_s, str(exc), None)
            raise
        body = _json(answer)
        if self.recorder is not None:
            self.recorder.token_answer(answer.status_code, body)
        self._log.write("onshape_token", status=answer.status_code,
                        ms=self._ms_since(started), grant="authorization_code")
        _refusal_or_none("the token exchange", answer)
        if not isinstance(body, dict) or not _text(body.get("access_token")):
            raise OnshapeRefused("the token exchange gave no access token", answer.status_code)
        expires = body.get("expires_in")
        return {"access": body["access_token"],
                "refresh": body.get("refresh_token") if _text(body.get("refresh_token"))
                else None,
                # Onshape's figure is an hour (its OAuth guide); PenguinCAM assumes 3600 when
                # the answer gives none.
                "expires_in": expires if isinstance(expires, int) and
                not isinstance(expires, bool) else 3600}

    def _told_to_wait(self, wait_s, why, user_key):
        """Raises the refusal when Onshape asked to wait `wait_s`, remembered for the user."""
        if wait_s is None:
            return
        if user_key:
            self.waits.note(user_key, wait_s)
        raise asked_to_wait(wait_s, f"{why} with Retry-After {wait_s} s")

    def _still_waiting(self, user_key):
        """Raises the refusal while the user's wait lasts: no call is made."""
        left = self.waits.left(user_key) if user_key else None
        if left is not None:
            raise asked_to_wait(left, f"Onshape asked to wait; {left} s are left, and no call "
                                      "was made")

    def renew(self, refresh, access=None, user_key=None):
        """New tokens for the renewal token `refresh` (`grant_type=refresh_token`, phase 4):
        {"access", "refresh", "expires_in"}, as `exchange` gives. The request is PenguinCAM's
        `refresh_access_token`, seen working in production, in every respect: a `POST` to
        the token address, the client's id and secret in HTTP Basic, the form
        `application/x-www-form-urlencoded` of `grant_type` and `refresh_token` only. A
        refusal carries Onshape's reason (`reason_of`), with the renewal token, the cookie's
        access token `access` and the client's secret hidden. Writes one `onshape_token` line with
        `grant` `refresh_token`; not a call of the yearly allowance (BELIEVED: Onshape's
        limits page counts calls to its interface)."""
        self._still_waiting(user_key)
        basic = base64.b64encode(f"{self._client_id}:{self._client_secret}".encode()).decode()
        started = self._clock.now()
        try:
            answer = self._send("the renewal", "POST", self.token_url, headers={
                "Authorization": f"Basic {basic}", "Content-Type": FORM_TYPE}, data={
                "grant_type": "refresh_token", "refresh_token": refresh})
        except OnshapeUnreachable as exc:
            self._log.write("onshape_token", status=exc.status, ms=self._ms_since(started),
                            grant="refresh_token", detail=str(exc))
            self._told_to_wait(exc.wait_s, str(exc), user_key)
            raise
        body = _json(answer)
        self._log.write("onshape_token", status=answer.status_code,
                        ms=self._ms_since(started), grant="refresh_token")
        if not 200 <= answer.status_code < 300:
            raise OnshapeRefused("the renewal", answer.status_code,
                                 reason_of(body, {"refresh": refresh, "access": access,
                                                  "secret": self._client_secret}))
        if not isinstance(body, dict) or not _text(body.get("access_token")):
            raise OnshapeRefused("the renewal gave no access token", answer.status_code)
        expires = body.get("expires_in")
        return {"access": body["access_token"],
                "refresh": body.get("refresh_token") if _text(body.get("refresh_token"))
                else None,
                "expires_in": expires if isinstance(expires, int) and
                not isinstance(expires, bool) else 3600}

    def endpoint_of(self, url):
        """What a line names a call by: the path under Onshape's interface without its query
        (`/parts/d/...`), or, for an address elsewhere, its host and path without its query.
        A redirect's signed query never reaches a line."""
        bare = url.split("#", 1)[0].split("?", 1)[0]
        if bare.startswith(self.api_url + "/"):
            return bare[len(self.api_url):]
        parts = urlsplit(bare)
        return f"{parts.hostname or ''}{parts.path}"

    def _guarded(self, step, user_key, page_id):
        """The loop guard: past its ceiling for the user or the page, the call is refused,
        unmade, `front.too_many_requests`, and the first refusal of a trip writes one
        `loop_guard_tripped` line."""
        from datetime import datetime, timezone

        from .errors import FrontError

        for scope, key in (("user", user_key), ("page", page_id)):
            if not key:
                continue
            check = self._guards[scope].check(key)
            if check.allowed:
                continue
            until = ("the page reloads" if check.until is None else
                     datetime.fromtimestamp(check.until, timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"))
            if check.first:
                self._log.write("loop_guard_tripped", where="onshape", scope=scope,
                                step=step, count=check.count, until=until,
                                **({"user_key": user_key} if user_key else {}),
                                **({"page_id": page_id} if page_id else {}))
            wait = 300 if check.until is None else \
                max(1, round(check.until - self._clock.now()))
            raise FrontError("front.too_many_requests",
                             f"the loop guard stopped calls to Onshape from this {scope} "
                             f"until {until}",
                             headers={"Retry-After": str(wait)})

    def ask(self, target, tokens, *, step, user_key=None, page_id=None, pick_number=None,
            query=None, hop=None, accept="application/json", keep_answer=False,
            authorised=True, timeout_s=None, max_bytes=JSON_LIMIT):
        """One call to Onshape's interface: `target` a path under it, or (a redirect's hop) an
        absolute address. The user's access token goes with it when `authorised`. Gives an
        `Answer` whatever the status, reading at most `max_bytes` of the body
        (`MAX_JSON_BYTES` unless given; past it, `too_large`); raises `OnshapeUnreachable` only when Onshape did not answer (no
        connection, a time-out), and `onshape.asked_too_often` when it asked to wait or a wait
        it asked for lasts. Writes one `onshape_call` line, which is how the year's
        calls are counted, and with `keep_answer` one `onshape_answer` line holding the answer
        (but an STL's bytes: a `200` of `export` or `download`)."""
        self._still_waiting(user_key)
        self._guarded(step, user_key, page_id)
        url = target if "://" in target else self.api_url + target
        endpoint = self.endpoint_of(url)
        headers = {"Accept": accept}
        if authorised:
            headers["Authorization"] = f"Bearer {tokens['access']}"
        line = {"endpoint": endpoint, "step": step,
                **({"hop": hop} if hop is not None else {}),
                **({"page_id": page_id} if page_id else {}),
                **({"pick_number": pick_number} if pick_number is not None else {})}
        started = self._clock.now()
        timeout = self._timeout_s if timeout_s is None else max(0.001, timeout_s)
        if max_bytes is JSON_LIMIT:
            max_bytes = MAX_JSON_BYTES
        try:
            with (self.timer or untimed)("onshape", f"onshape:{step}", "GET") as timed, \
                    self._client().stream("GET", url, params=query, headers=headers,
                                          timeout=timeout) as response:
                timed.status = response.status_code
                body, too_large = _read_up_to(response, max_bytes, self._clock,
                                              started + timeout)
                timed.bytes = len(body) if isinstance(body, (bytes, bytearray)) else None
        except httpx.HTTPError as exc:
            why = f"no answer from Onshape: {type(exc).__name__}"
            self._log.write("onshape_call", **line, status=None, user_key=user_key,
                            ms=self._ms_since(started), rate_limit_remaining=None, detail=why)
            raise OnshapeUnreachable(endpoint, why, timed_out=isinstance(
                exc, httpx.TimeoutException), bad_location=isinstance(
                exc, httpx.RemoteProtocolError) and "location header" in str(exc)) from None
        answer = Answer(response.status_code, response.headers, body, too_large, endpoint)
        if user_key is None and target == SESSION_INFO:
            found = answer.json()
            if isinstance(found, dict) and _text(found.get("id")):
                user_key = found["id"]
        self._log.write("onshape_call", **line, status=answer.status, user_key=user_key,
                        ms=self._ms_since(started),
                        rate_limit_remaining=answer.rate_limit_remaining())
        if keep_answer and not (answer.status == 200 and step in ("export", "download")):
            self._log.write("onshape_answer", **answer.kept(tokens), step=step,
                            **{k: v for k, v in line.items() if k in ("hop", "page_id",
                                                                      "pick_number")},
                            endpoint=endpoint, status=answer.status, user_key=user_key)
        if answer.status == 429:
            self._told_to_wait(wait_given(answer.headers.get("Retry-After"), self._clock.now()),
                               f"{endpoint}: Onshape answered 429", user_key)
        return answer

    def call(self, path, tokens, *, user_key=None, query=None, step=None):
        """One call to Onshape's interface with the user's access token: the JSON it answers.
        Every call writes one `onshape_call` line naming it (`endpoint`, `status`, `user_key`
        when known, `ms`, `step`), which is how the year's calls are counted. A `429` or an
        answer of 500 or above is `OnshapeUnreachable`, any other status not 2xx
        `OnshapeRefused`."""
        answer = self.ask(path, tokens, step=step, user_key=user_key, query=query)
        body = answer.json()
        if self.recorder is not None:
            self.recorder.call_answer(path, answer.status, body)
        if answer.status == 429 or answer.status >= 500:
            raise OnshapeUnreachable(path, f"Onshape answered {answer.status}", answer.status)
        if not 200 <= answer.status < 300:
            raise OnshapeRefused(path, answer.status)
        if answer.too_large:
            raise OnshapeRefused(f"{path} answered more than {MAX_JSON_BYTES:,} bytes",
                                 answer.status)
        if body is None:
            raise OnshapeRefused(f"{path} answered with no JSON", answer.status)
        return body

    def who(self, tokens):
        """(the user's Onshape id, their name) from `/users/sessioninfo`."""
        body = self.call(SESSION_INFO, tokens, step="who")
        if not isinstance(body, dict) or not _text(body.get("id")):
            raise OnshapeRefused(f"{SESSION_INFO} gave no user id", 200)
        name = body.get("name")
        return body["id"], name if isinstance(name, str) and name.strip() else body["id"]

    def groups(self, tokens, user_key):
        """The user's companies and classrooms in Onshape's order, as (id, name) pairs; an
        item without a usable id is left out, and one without a name is named by its id. An
        answer with no `items` list reads as no group."""
        return groups_of(self.call(COMPANIES, tokens, user_key=user_key,
                                   query=COMPANIES_QUERY, step="groups"))

    def _send(self, what, method, url, **kwargs):
        operation = {"the token exchange": "token_exchange", "the renewal": "renewal"}.get(
            what, "other")
        try:
            with (self.timer or untimed)("onshape", f"onshape:{operation}", method) as timed:
                answer = self._client().request(method, url, **kwargs)
                timed.status = answer.status_code
        except httpx.HTTPError as exc:
            raise OnshapeUnreachable(what, f"no answer from Onshape: {type(exc).__name__}") \
                from None
        if answer.status_code == 429 or answer.status_code >= 500:
            raise OnshapeUnreachable(
                what, f"Onshape answered {answer.status_code}", answer.status_code,
                wait_s=wait_given(answer.headers.get("Retry-After"), self._clock.now())
                if answer.status_code == 429 else None)
        return answer

    def _ms_since(self, started):
        return round((self._clock.now() - started) * 1000)


def _refusal_or_none(what, answer):
    if not 200 <= answer.status_code < 300:
        raise OnshapeRefused(what, answer.status_code)


def _json(answer):
    try:
        return answer.json()
    except ValueError:
        return None


def _text(value):
    return isinstance(value, str) and value != ""


