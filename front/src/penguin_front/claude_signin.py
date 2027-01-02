"""Claude's sign-in to PenguinSlicer, and the Claude screen's three requests
(docs/specs/2027-01-01-claude-prints-design-details.md, "Sign-in, exactly", "The page's
requests").

It is OAuth 2.1 as the Model Context Protocol asks for it: metadata, the connecting page where
the person types the connection code the Claude screen shows, and the exchange and renewal of
tokens, with PKCE. Only the two programs of `CLIENTS` are known, by the addresses of the
metadata documents Claude publishes; the documents are never fetched.

While PENGUIN_CLAUDE_USERS or PENGUIN_ENGINE has no value none of these requests is offered.
"""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit

from flask import Response, jsonify, request

from . import claude_codes, claude_page, claude_tokens, claude_users
from .answers import body_up_to, json_body
from .buckets import BucketUnavailable
from .claude_codes import NotTaken
from .claude_tokens import NotGranted
from .connector_routes import client_of
from .context import EXTENSION, context
from .errors import FrontError
from .from_wizard import from_elsewhere, write_refused
from .identity import signed_in
from .printer import hold
from .ratelimit import RateLimit
from .records import UnreadableRecord
from .sliced import utc

RESOURCE_METADATA = "/.well-known/oauth-protected-resource/mcp"
SCOPE = "print"
#: The most of a value from elsewhere a line holds, and the most a form may be.
_LINE_VALUE_CHARS = 200
_FORM_BYTES = 65_536
#: A PKCE challenge of S256: 32 bytes in base64url.
_CHALLENGE = re.compile(r"[A-Za-z0-9_-]{43}")
_TIME_ZONE = re.compile(r"[A-Za-z0-9_+:/-]{1,64}")
#: The addresses on the person's own computer, which a program there may be given any port of
#: (RFC 8252).
_ON_THIS_COMPUTER = re.compile(r"http://(?:localhost|127\.0\.0\.1)(:[0-9]{1,5})?/callback")


@dataclass(frozen=True)
class Client:
    """A program of Claude's: its word in the Claude record and the lines, its name, and the
    addresses an answer may go to."""

    word: str
    name: str
    redirect_uris: tuple


#: By `client_id`, as Anthropic's two metadata documents said on Sat 2027-01-02 (recorded in
#: front/tests/claude_clients.json, which a test holds this table to). A change there shows as a
#: `claude_signin_refused` line with what was sent, and is a change here.
CLIENTS = {
    "https://claude.ai/oauth/mcp-oauth-client-metadata": Client(
        "claude", "Claude", ("https://claude.ai/api/mcp/auth_callback",)),
    "https://claude.ai/oauth/claude-code-client-metadata": Client(
        "claude_code", "Claude Code",
        ("http://localhost/callback", "http://127.0.0.1/callback")),
}


def register(app):
    ctx = app.extensions[EXTENSION]
    if not ctx["settings"].claude_offered:
        return
    clock = ctx["clock"]
    ctx["claude_key"] = ctx["cookie_key"].under(claude_tokens.KEY_INFO)
    ctx["claude_codes_asked"] = RateLimit(clock, claude_codes.ASKED_PER_HOUR,
                                          window_s=claude_codes.HOUR_S)
    ctx["claude_wrong_codes"] = RateLimit(clock, claude_codes.WRONG_PER_ADDRESS_PER_MINUTE)
    ctx["claude_wrong_codes_all"] = RateLimit(clock, claude_codes.WRONG_PER_MINUTE)
    for path, name, view, method in (
            (RESOURCE_METADATA, "claude_resource", resource_metadata, "GET"),
            ("/.well-known/oauth-protected-resource", "claude_resource_short",
             resource_metadata, "GET"),
            ("/.well-known/oauth-authorization-server", "claude_server", server_metadata, "GET"),
            ("/claude/token", "claude_token", token, "POST"),
            ("/api/claude", "claude_read", claude_read, "GET"),
            ("/api/claude/code", "claude_code", claude_code, "POST"),
            ("/api/claude/connections/<connection>", "claude_end", claude_end, "DELETE")):
        app.add_url_rule(path, name, view, methods=[method])
    app.add_url_rule("/claude/connect", "claude_connect", connect, methods=["GET", "POST"])


# Metadata.

def challenge(settings):
    """The `WWW-Authenticate` header of a `401` of PenguinSlicer's address for Claude, which
    tells Claude where to sign in."""
    return f'Bearer resource_metadata="{settings.base_url}{RESOURCE_METADATA}", scope="{SCOPE}"'


def resource_metadata():
    settings = context()["settings"]
    return jsonify({
        "resource": claude_tokens.resource(settings), "resource_name": "PenguinSlicer",
        "authorization_servers": [settings.base_url], "scopes_supported": [SCOPE],
        "bearer_methods_supported": ["header"]})


def server_metadata():
    base = context()["settings"].base_url
    return jsonify({
        "issuer": base, "authorization_endpoint": base + "/claude/connect",
        "token_endpoint": base + "/claude/token",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["none"],
        "client_id_metadata_document_supported": True,
        "authorization_response_iss_parameter_supported": True,
        "scopes_supported": [SCOPE, "offline_access"]})


# The connecting page.

def _goes_back(client, redirect_uri):
    """Whether an answer may go to `redirect_uri`: one of the client's, exactly, but for the
    port of one on the person's own computer."""
    local = _ON_THIS_COMPUTER.fullmatch(redirect_uri)
    if local and local.group(1):
        redirect_uri = redirect_uri.replace(local.group(1), "", 1)
    return redirect_uri in client.redirect_uris


def connect():
    """`GET` and `POST /claude/connect`: the page, and the connection code typed on it. A
    request of a program or an address not in the table is answered here and nowhere else; any
    other fault goes back to the program, as OAuth asks."""
    ctx = context()
    settings = ctx["settings"]
    asked = parse_qs(request.query_string.decode("latin-1"), keep_blank_values=True)
    repeated = any(len(values) > 1 for values in asked.values())
    asked = {name: values[0] for name, values in asked.items()}
    client_id, redirect_uri = asked.get("client_id", ""), asked.get("redirect_uri", "")
    client = CLIENTS.get(client_id)
    if client is None or repeated or not _goes_back(client, redirect_uri):
        _refused_line(ctx, "client" if client is None else "repeated" if repeated
                      else "redirect_uri", client_id, redirect_uri)
        return claude_page.refusal(claude_page.UNKNOWN_CLIENT, 400)

    def back(**answer):
        state = {"state": asked["state"]} if "state" in asked else {}
        # 303, so that the browser asks for it with a GET; the address stands in its header
        # alone, never in a page.
        return Response(status=303, headers={"Location": redirect_uri + "?" + urlencode(
            {**answer, **state, "iss": settings.base_url})})

    fault = _fault(settings, asked)
    if fault is not None:
        error, why = fault
        _refused_line(ctx, why, client_id, redirect_uri)
        return back(error=error, error_description=why)
    shown = (client.name, urlsplit(client_id).hostname, urlsplit(redirect_uri).hostname,
             _ON_THIS_COMPUTER.fullmatch(redirect_uri) is not None)
    if request.method == "GET":
        return claude_page.form(*shown)
    elsewhere = from_elsewhere()
    if elsewhere is not None:
        write_refused(elsewhere)
        return claude_page.refusal(claude_page.FROM_ELSEWHERE, 403)
    typed = _form().get("code", "")
    hold(lambda: [typed])
    try:
        taken = claude_codes.take(ctx, typed, client_of(request.environ, settings)[0])
        connection = claude_users.add_connection(ctx, taken, client.word)
    except NotTaken as exc:
        ctx["log"].write("claude_connection", what="code_wrong", client=client.word, why=exc.why)
        return claude_page.form(*shown, not_taken=exc.why)
    except (BucketUnavailable, UnreadableRecord) as exc:
        _not_reached(ctx, exc)
        return claude_page.refusal(claude_page.NOT_NOW, 503)
    return back(code=claude_tokens.authorization_code(
        ctx, taken["user"], connection, client.word, redirect_uri, asked["code_challenge"]))


def _fault(settings, asked):
    """(OAuth's error, why) of a request to connect from a known program, or None."""
    if asked.get("response_type") != "code":
        return "unsupported_response_type", "response_type is not code"
    if asked.get("code_challenge_method") != "S256" \
            or not _CHALLENGE.fullmatch(asked.get("code_challenge", "")):
        return "invalid_request", "no code_challenge of S256"
    if asked.get("resource", claude_tokens.resource(settings)) != claude_tokens.resource(settings):
        return "invalid_target", "another resource"
    return None


def _refused_line(ctx, why, client_id, redirect_uri):
    try:
        host = urlsplit(redirect_uri).hostname or ""
    except ValueError:
        host = ""
    ctx["log"].write("claude_signin_refused", why=why, client_id=client_id[:_LINE_VALUE_CHARS],
                     redirect_host=host[:_LINE_VALUE_CHARS])


def _not_reached(ctx, exc):
    """The line of a state bucket that did not answer, or answered what cannot be read: the
    answer itself has a form of its own, which is no error report."""
    ctx["log"].write("error", code="front.state_bucket_unreachable", status=503,
                     method=request.method, path=request.path, detail=str(exc))


def _form():
    """The request's form, each field once; a field sent twice is as if not sent, and so is
    every field of a form too large to be one."""
    fields = {}
    try:
        sent = body_up_to(_FORM_BYTES, "a form").decode("utf-8", "replace")
    except FrontError:
        return fields
    for name, value in parse_qsl(sent, keep_blank_values=True):
        fields[name] = None if name in fields else value
    return {name: value for name, value in fields.items() if value is not None}


# The exchange and the renewal.

def token():
    """`POST /claude/token`: the tokens for an authorization code or a renewal token."""
    ctx = context()
    form = _form()
    hold(lambda: [form.get(name) for name in ("code", "refresh_token", "code_verifier")])
    kind, client_id = form.get("grant_type"), form.get("client_id")
    # The client's word; None when none is named, and the word of no client for one not known.
    word = CLIENTS[client_id].word if client_id in CLIENTS else None if client_id is None else ""
    needed = {"authorization_code": ("code", "client_id", "redirect_uri", "code_verifier"),
              "refresh_token": ("refresh_token",)}.get(kind)
    try:
        if needed is None:
            return _no_tokens(ctx, "unsupported_grant_type", "another grant_type")
        missing = [name for name in needed if not form.get(name)]
        if missing:
            return _no_tokens(ctx, "invalid_request", f"no {missing[0]}")
        if kind == "refresh_token":
            return jsonify(claude_tokens.renew(ctx, form["refresh_token"], word))
        return jsonify(claude_tokens.exchange(ctx, form["code"], word, form["redirect_uri"],
                                              form["code_verifier"], form.get("resource")))
    except NotGranted as exc:
        return _no_tokens(ctx, "invalid_grant", exc.why, exc.connection, exc.client)
    except (BucketUnavailable, UnreadableRecord) as exc:
        _not_reached(ctx, exc)
        return _token_error("temporarily_unavailable", 503)


def _no_tokens(ctx, error, why, connection=None, client=None):
    ctx["log"].write("claude_connection", what="refused", connection=connection, client=client,
                     why=why)
    return _token_error(error, 400)


def _token_error(error, status):
    response = jsonify({"error": error})
    response.status_code = status
    return response


# The Claude screen's requests.

def _person():
    """Who is signed in, when they are let in; to anybody else these requests do not exist."""
    identity = signed_in()
    if not claude_users.let_in(context()["settings"], identity.user_id):
        raise FrontError("front.no_such_request",
                         f"{request.method} {request.path}: this user is not let in")
    return identity


def _reaching(work):
    """`work()`, its failure to reach the state bucket as the page's error report."""
    try:
        return work()
    except (BucketUnavailable, UnreadableRecord) as exc:
        raise FrontError("front.state_bucket_unreachable", str(exc)) from None


def claude_read():
    """`GET /api/claude`: the address for Claude, whether a connection code is good, and the
    person's Claude connections."""
    identity, ctx = _person(), context()
    until = _reaching(lambda: claude_codes.good_until(ctx, identity.user_id))
    return {"address": claude_tokens.resource(ctx["settings"]),
            "code": None if until is None else {"good_until": utc(until)},
            "connections": _reaching(lambda: claude_users.connections(ctx, identity.user_id))}


def claude_code():
    """`POST /api/claude/code`: a new connection code, in this answer only."""
    identity, body = _person(), json_body()
    time_zone = body.get("time_zone") if isinstance(body, dict) else None
    if not isinstance(time_zone, str) or not _TIME_ZONE.fullmatch(time_zone):
        raise FrontError("front.bad_request", "time_zone is not the name of a time zone")
    code, until = _reaching(lambda: claude_codes.make(context(), identity, time_zone))
    hold(lambda: [code])
    return {"code": code, "good_until": utc(until)}, 201


def claude_end(connection):
    """`DELETE /api/claude/connections/<id>`."""
    identity = _person()
    _reaching(lambda: claude_users.end(context(), identity.user_id, connection))
    return Response(status=204)
