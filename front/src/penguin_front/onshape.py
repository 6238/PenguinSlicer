"""The front server's client for Onshape (README-details.md, "Signing in" and "Calls to
Onshape").

From phase 3 it does three things: the address of Onshape's approval page for a trip, the
exchange of the code Onshape returns for the user's two tokens, and the calls to Onshape's
interface a sign-in makes (who the user is, and their companies and classrooms). Phase 4's
calls for a user's documents are added here, through `call`, which writes every call's
`onshape_call` line and so counts it; renewing the tokens (`grant_type=refresh_token`) is
phase 4's and is not built.

Where each shape comes from: PenguinCAM's working integration (`onshape_integration.py`,
proven against real Onshape) and Onshape's public documentation (the OAuth guide, and the
OpenAPI description at https://cad.onshape.com/api/openapi, read Sat 2026-12-05). The tests'
stand-in for Onshape (`tests/onshape_standin.py`) says which behaviours were seen and which
are only believed.

No secret and no token is ever written to a line: a line names the endpoint, the status and
the user key.
"""

import base64
import threading
from urllib.parse import urlencode

import httpx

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


class OnshapeRefused(Exception):
    """Onshape answered, and refused: the code at the exchange, or a call. `status` is its
    status, or None when its answer could not be read."""

    def __init__(self, what, status):
        super().__init__(f"{what}: Onshape answered {status}")
        self.what = what
        self.status = status


class OnshapeUnreachable(Exception):
    """Onshape did not answer: no connection, a time-out, or an answer of 429 or 5xx."""

    def __init__(self, what, why, status=None):
        super().__init__(f"{what}: {why}")
        self.what = what
        self.status = status


class Onshape:
    """The client for one Onshape app. `log` takes `write(event, **fields)`; `clock` times
    each request for its line; `recorder`, given only by the calibration command, is told the
    shape of every answer (calibration.py)."""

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
                "Authorization": f"Basic {basic}"}, data={
                "grant_type": "authorization_code", "code": code,
                "redirect_uri": self.redirect_uri})
        except OnshapeUnreachable as exc:
            self._log.write("onshape_token", status=exc.status, ms=self._ms_since(started),
                            detail=str(exc))
            raise
        body = _json(answer)
        if self.recorder is not None:
            self.recorder.token_answer(answer.status_code, body)
        self._log.write("onshape_token", status=answer.status_code,
                        ms=self._ms_since(started))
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

    def call(self, path, tokens, *, user_key=None, query=None):
        """One call to Onshape's interface with the user's access token: the JSON it answers.
        Every call writes one `onshape_call` line naming it (`endpoint`, `status`, `user_key`
        when known, `ms`), which is how the year's calls are counted."""
        started = self._clock.now()
        try:
            answer = self._send(path, "GET", self.api_url + path, params=query, headers={
                "Authorization": f"Bearer {tokens['access']}",
                "Accept": "application/json"})
        except OnshapeUnreachable as exc:
            self._log.write("onshape_call", endpoint=path, status=exc.status,
                            user_key=user_key, ms=self._ms_since(started), detail=str(exc))
            raise
        body = _json(answer)
        if self.recorder is not None:
            self.recorder.call_answer(path, answer.status_code, body)
        line = {"endpoint": path, "status": answer.status_code,
                "ms": self._ms_since(started)}
        if user_key is None and path == SESSION_INFO and isinstance(body, dict) \
                and _text(body.get("id")):
            user_key = body["id"]
        self._log.write("onshape_call", **line, user_key=user_key)
        _refusal_or_none(path, answer)
        if body is None:
            raise OnshapeRefused(f"{path} answered with no JSON", answer.status_code)
        return body

    def who(self, tokens):
        """(the user's Onshape id, their name) from `/users/sessioninfo`."""
        body = self.call(SESSION_INFO, tokens)
        if not isinstance(body, dict) or not _text(body.get("id")):
            raise OnshapeRefused(f"{SESSION_INFO} gave no user id", 200)
        name = body.get("name")
        return body["id"], name if isinstance(name, str) and name.strip() else body["id"]

    def groups(self, tokens, user_key):
        """The user's companies and classrooms in Onshape's order, as (id, name) pairs; an
        item without a usable id is left out, and one without a name is named by its id. An
        answer with no `items` list reads as no group."""
        body = self.call(COMPANIES, tokens, user_key=user_key, query=COMPANIES_QUERY)
        items = body.get("items") if isinstance(body, dict) else None
        found, seen = [], set()
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict) or not _text(item.get("id")) \
                    or item["id"] in seen:
                continue
            seen.add(item["id"])
            name = item.get("name")
            found.append((item["id"], name if isinstance(name, str) and name.strip()
                          else item["id"]))
        return found

    def _send(self, what, method, url, **kwargs):
        try:
            answer = self._client().request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise OnshapeUnreachable(what, f"no answer from Onshape: {type(exc).__name__}") \
                from None
        if answer.status_code == 429 or answer.status_code >= 500:
            raise OnshapeUnreachable(what, f"Onshape answered {answer.status_code}",
                                     answer.status_code)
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


