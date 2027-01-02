"""The authorization code and the two tokens of a Claude connection
(docs/specs/2027-01-01-claude-prints-design-details.md, "Sign-in, exactly").

Each is sealed as the page's cookie is, under a key of its own derived from the cookie key
(`KEY_INFO`), and says what it is (`kind`), so that none is good in another's place, nor a cookie
in place of any. The state bucket holds none of them: a Claude connection's record
(claude_users.py) says which step its renewals have reached, and that is all that is kept.
"""

import base64
import hashlib
import hmac
import re

from .claude_users import ENDED, MADE, WAITING, change, connection_in

KEY_INFO = b"penguinslicer claude"
#: How long an authorization code, an access token, and the step before the current one are
#: good.
CODE_S = 60
ACCESS_S = 3600
STEP_BEFORE_S = 300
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
    """What an access token holds, or None when it is none of ours or past its time."""
    fields = _opened(ctx, text, "access")
    if fields is None or fields["resource"] != resource(ctx["settings"]) \
            or ctx["clock"].now() >= fields["until"]:
        return None
    return fields


def authorization_code(ctx, user, connection, client, redirect_uri, challenge):
    return ctx["claude_key"].seal_fields({
        "kind": "code", "user": user, "connection": connection, "client": client,
        "redirect_uri": redirect_uri, "challenge": challenge,
        "resource": resource(ctx["settings"]), "until": int(ctx["clock"].now()) + CODE_S})


def _pair(ctx, user, connection):
    """The answer with the two tokens of a connection's current step."""
    now, key = int(ctx["clock"].now()), ctx["claude_key"]
    return {
        "access_token": key.seal_fields({
            "kind": "access", "user": user, "connection": connection["id"],
            "resource": resource(ctx["settings"]), "until": now + ACCESS_S}),
        "token_type": "Bearer", "expires_in": ACCESS_S,
        "refresh_token": key.seal_fields({
            "kind": "renewal", "user": user, "connection": connection["id"],
            "step": connection["step"]}),
        "scope": "print"}


def _line(ctx, what, user, connection, **extra):
    ctx["log"].write("claude_connection", what=what, connection=connection["id"],
                     client=connection["client"], user_key=user, **extra)


def _changed(ctx, user, connection, decide):
    """Ask `decide(the connection as it is now)` for (the connection as it is to be, or None to
    write nothing, and what happened), and write it. Gives (the connection after, what
    happened). A connection no longer there is `NotGranted`."""
    decided = {}

    def changed(record):
        found = connection_in(record, connection)
        if found is None:
            raise NotGranted("no such connection", connection)
        new, decided["what"] = decide(found)
        decided["connection"] = new or found
        return None if new is None else {**record, "connections": [
            new if one["id"] == connection else one for one in record["connections"]]}

    change(ctx, user, changed)
    return decided["connection"], decided["what"]


def exchange(ctx, code, client, redirect_uri, verifier, asked_for):
    """The first tokens, for the authorization code: once, and again for the same code and the
    right verifier while the code is good and no renewal has been made, since an answer can be
    lost. `asked_for` is the `resource` sent, or None. Otherwise `NotGranted`, which changes
    nothing."""
    fields = _opened(ctx, code, "code")
    if fields is None:
        raise NotGranted("not an authorization code")
    connection, user = fields["connection"], fields["user"]
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("utf-8", "replace")).digest()).decode().rstrip("=")
    for wrong, why in (
            (ctx["clock"].now() >= fields["until"], "the code is past its time"),
            (client != fields["client"], "another client"),
            (redirect_uri != fields["redirect_uri"], "another redirect address"),
            (fields["resource"] != resource(ctx["settings"])
             or asked_for not in (None, fields["resource"]), "another resource"),
            (not _VERIFIER.fullmatch(verifier)
             or not hmac.compare_digest(challenge, fields["challenge"]), "a wrong verifier")):
        if wrong:
            raise NotGranted(why, connection, fields["client"])
    now = int(ctx["clock"].now())

    def made(found):
        if found["state"] == WAITING:
            return {**found, "state": MADE, "made_at": now, "step": 1, "step_at": now}, "made"
        if found["state"] == MADE and found["step"] == 1:
            return None, "renewed_again"
        raise NotGranted("the code was used", connection, found["client"])

    connection, what = _changed(ctx, user, connection, made)
    _line(ctx, what, user, connection)
    return _pair(ctx, user, connection)


def renew(ctx, token, client):
    """The next tokens, for the renewal token: of the next step for the current one, of the
    current step again for the one before within `STEP_BEFORE_S`, since an answer can be lost.
    An older one, or the one before later than that, means that two hold it: the connection
    ends. Otherwise `NotGranted`. `client` is the one the request names, or None."""
    fields = _opened(ctx, token, "renewal")
    if fields is None:
        raise NotGranted("not a renewal token")
    connection, user, step = fields["connection"], fields["user"], fields["step"]
    now = int(ctx["clock"].now())

    def renewed(found):
        if client not in (None, found["client"]):
            raise NotGranted("another client", connection, found["client"])
        if found["state"] != MADE or step > found["step"]:
            raise NotGranted("the connection ended", connection, found["client"])
        if step == found["step"]:
            return {**found, "step": step + 1, "step_at": now}, "renewed"
        if step == found["step"] - 1 and now - found["step_at"] <= STEP_BEFORE_S:
            return None, "renewed_again"
        return {**found, "state": ENDED, "ended_at": now, "ended_why": "reused"}, "ended_reused"

    found, what = _changed(ctx, user, connection, renewed)
    _line(ctx, what, user, found)
    if what == "ended_reused":
        raise NotGranted("the renewal token was used before", connection, found["client"])
    return _pair(ctx, user, found)
