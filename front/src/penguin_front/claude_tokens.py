"""The authorization code and the two tokens of a Claude sign-in
(docs/specs/2027-01-01-claude-prints-design-details.md, "Sign-in, exactly").

Each is sealed as the page's cookie is, under a key of its own derived from the cookie key
(`KEY_INFO`), and says what it is (`kind`), so that none is good in another's place, nor a cookie
in place of any. None names a person: the record of the Claude sign-in does (claude_users.py), and
while there is none the sign-in has reached nobody.

Each token says its step, and whether the sign-in had a record when it was made (`recorded`). While
there is no record each renewal gives the next step and nothing is written. So Claude can be some
steps ahead of a record that was made from an earlier access token of the same sign-in: a later step
is then the current one, for as long as an access token lasts after the record was made. Later than that
it can only be a copy, and the sign-in ends. A token made once there was a record is never ahead of it,
and is good for nothing when that record is gone.

A renewal token made while there was no record is good for `UNUSED_S` while there is none. Once there
is one, the steps alone say which token is good.
"""

import base64
import hashlib
import hmac
import re

from .claude_users import ENDED, MADE, SignIn, change_sign_in, read_sign_in

KEY_INFO = b"penguinslicer claude"
#: How long an authorization code, an access token, and the step before the current one are
#: good.
CODE_S = 60
ACCESS_S = 3600
STEP_BEFORE_S = 300
#: How long a renewal token of a sign-in connected to nobody yet is good.
UNUSED_S = 7 * 86_400
#: A PKCE verifier's form (RFC 7636).
_VERIFIER = re.compile(r"[A-Za-z0-9._~-]{43,128}")


class NotGranted(Exception):
    """No tokens for this authorization code or renewal token: `why`, for the line."""

    def __init__(self, why, connection=None, client=None):
        super().__init__(why)
        self.why, self.connection, self.client = why, connection, client


def resource(settings):
    """PenguinSlicer's address for Claude, which every token is good at and nowhere else."""
    return settings.base_url + "/mcp"


def _opened(ctx, text, kind):
    fields, _previous = ctx["claude_key"].open_fields(text)
    return fields if isinstance(fields, dict) and fields.get("kind") == kind else None


def opened_access(ctx, text):
    """The `SignIn` an access token is of, or None when it is none of ours or past its time."""
    fields = _opened(ctx, text, "access")
    if fields is None or fields["resource"] != resource(ctx["settings"]) \
            or ctx["clock"].now() >= fields["until"]:
        return None
    return SignIn(fields["connection"], fields["client"], fields["step"], fields["step_at"],
                  fields["recorded"])


def authorization_code(ctx, connection, client, redirect_uri, challenge):
    return ctx["claude_key"].seal_fields({
        "kind": "code", "connection": connection, "client": client,
        "redirect_uri": redirect_uri, "challenge": challenge,
        "resource": resource(ctx["settings"]), "until": int(ctx["clock"].now()) + CODE_S})


def _pair(ctx, sign_in):
    """The answer with the two tokens of a step of a Claude sign-in."""
    key = ctx["claude_key"]
    of = {"connection": sign_in.connection, "client": sign_in.client, "step": sign_in.step,
          "recorded": sign_in.recorded}
    now = int(ctx["clock"].now())
    return {
        "access_token": key.seal_fields({
            "kind": "access", **of, "step_at": sign_in.step_at,
            "resource": resource(ctx["settings"]),
            "until": now + ACCESS_S}),
        "token_type": "Bearer", "expires_in": ACCESS_S,
        "refresh_token": key.seal_fields({
            "kind": "renewal", **of, **({} if sign_in.recorded else {"until": now + UNUSED_S})}),
        "scope": "print"}


def _line(ctx, what, connection, client, kept):
    ctx["log"].write("claude_connection", what=what, connection=connection, client=client,
                     user_key=None if kept is None else kept["user"])


def exchange(ctx, code, client, redirect_uri, verifier, asked_for):
    """The first tokens, for the authorization code; the same again for the same code and the right
    verifier while the code is good, since an answer can be lost, but not once the sign-in's record
    knows of a renewal. `asked_for` is the `resource` sent, or None. Otherwise `NotGranted`, which
    changes nothing."""
    fields = _opened(ctx, code, "code")
    if fields is None:
        raise NotGranted("not an authorization code")
    connection, its_client = fields["connection"], fields["client"]
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("utf-8", "replace")).digest()).decode().rstrip("=")
    for wrong, why in (
            (ctx["clock"].now() >= fields["until"], "the code is past its time"),
            (client != its_client, "another client"),
            (redirect_uri != fields["redirect_uri"], "another redirect address"),
            (fields["resource"] != resource(ctx["settings"])
             or asked_for not in (None, fields["resource"]), "another resource"),
            (not _VERIFIER.fullmatch(verifier)
             or not hmac.compare_digest(challenge, fields["challenge"]), "a wrong verifier")):
        if wrong:
            raise NotGranted(why, connection, its_client)
    kept, _marker = read_sign_in(ctx, connection)
    if kept is not None and (kept["state"] != MADE or kept["step"] > 1):
        raise NotGranted("the code was used", connection, its_client)
    _line(ctx, "signed_in", connection, its_client, kept)
    return _pair(ctx, SignIn(connection, its_client, 1, int(ctx["clock"].now()),
                             kept is not None))


def renew(ctx, token, client):
    """The next tokens, for the renewal token: of the next step for the current one, of the
    current step again for the one before within `STEP_BEFORE_S`, since an answer can be lost.
    An older one, the one before later than that, or one ahead of a record made `ACCESS_S` ago,
    means that two hold it: the sign-in ends, and with it the Claude connection. Otherwise `NotGranted`. `client` is the one the request
    names, or None."""
    fields = _opened(ctx, token, "renewal")
    if fields is None:
        raise NotGranted("not a renewal token")
    connection, its_client, step = fields["connection"], fields["client"], fields["step"]
    if client not in (None, its_client):
        raise NotGranted("another client", connection, its_client)
    now, done = int(ctx["clock"].now()), {}

    def renewed(kept):
        if kept is None:
            if fields["recorded"]:
                raise NotGranted("the sign-in was cleared up", connection, its_client)
            if now >= fields["until"]:
                raise NotGranted("connected to nobody and not used for a week", connection, its_client)
            done["what"] = "renewed"
            return None
        if kept["state"] != MADE or (step > kept["step"] and fields["recorded"]):
            raise NotGranted("the sign-in ended", connection, its_client)
        if step == kept["step"] or (step > kept["step"] and now < kept["made_at"] + ACCESS_S):
            done["what"] = "renewed"
            return {**kept, "step": step + 1, "step_at": now}
        if step == kept["step"] - 1 and now - kept["step_at"] <= STEP_BEFORE_S:
            done["what"] = "renewed_again"
            return None
        done["what"] = "ended_reused"
        return {**kept, "state": ENDED, "ended_at": now, "ended_why": "reused"}

    kept = change_sign_in(ctx, connection, renewed)
    _line(ctx, done["what"], connection, its_client, kept)
    if done["what"] == "ended_reused":
        raise NotGranted("the renewal token was used before", connection, its_client)
    if kept is None:
        return _pair(ctx, SignIn(connection, its_client, step + 1, now, False))
    return _pair(ctx, SignIn(connection, its_client, kept["step"], kept["step_at"], True))
