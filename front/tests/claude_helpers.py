"""Claude's side of the sign-in, as the tests of it share it: a front server with people let
in, a person's browser, and the requests Claude makes."""

import base64
import hashlib
from dataclasses import replace
from urllib.parse import parse_qs, urlencode, urlsplit

from flask import Response

from front_helpers import Lines, front
from penguin_front import claude_connecting, claude_tokens, claude_users
from penguin_front.cookie import Identity
from penguin_front.identity import session_cookie_name, set_cookie_for

ENGINE = "/usr/bin/node"
CLAUDE = "https://claude.ai/oauth/mcp-oauth-client-metadata"
CLAUDE_CODE = "https://claude.ai/oauth/claude-code-client-metadata"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"
VERIFIER = "a-verifier-only-the-tests-use-" + "0123456789" * 2
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode().rstrip("=")
#: Two people, each in groups of their own; the first is let in by `claude_front`.
ANNA = Identity("person-a", "Person A", (("group-1", "Group One"), ("group-2", "Group Two")),
                {"access": "made-up-access-a"}, 0)
BEN = Identity("person-b", "Person B", (("group-3", "Group Three"),),
               {"access": "made-up-access-b"}, 0)
HOSTED = {"PENGUIN_DEV_IDENTITY": None, "PENGUIN_RELAY_SECRET_KEY": "5a" * 32,
          "PENGUIN_BASE_URL": "https://penguinslicer.example"}


def claude_front(tmp_path, clock, log=None, users="person-a", **extra):
    """A front server that lets `users` in through Claude."""
    return front(tmp_path, clock, log or Lines(), **{
        "PENGUIN_CLAUDE_USERS": users, "PENGUIN_ENGINE": ENGINE, **extra})


def context_of(app):
    return app.extensions["penguin_front"]


def browser(app, person, read_at=None):
    """A browser signed in as `person`, their groups read from Onshape at `read_at` (now)."""
    ctx, client = context_of(app), app.test_client()
    now = ctx["clock"].now()
    client.person = replace(person, groups_read_at=int(now if read_at is None else read_at)).used(now)
    with app.test_request_context("/"):
        answer = Response()
        set_cookie_for(answer, client.person)
    name = session_cookie_name(ctx["settings"])
    value = answer.headers["Set-Cookie"].split(";")[0].partition("=")[2]
    client.set_cookie(name, value, secure=ctx["settings"].hosted)
    client.cookie = value
    return client


def new_code(client):
    answer = client.post("/api/claude/code", json={"time_zone": "America/Los_Angeles"})
    assert answer.status_code == 201, answer.get_data(as_text=True)
    return answer.get_json()["code"]


def connect_path(client_id=CLAUDE, redirect_uri=CALLBACK, **changed):
    """The address Claude opens; a value of None in `changed` leaves that parameter out."""
    asked = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
             "code_challenge": CHALLENGE, "code_challenge_method": "S256", "state": "a state/&",
             "scope": "print offline_access", **changed}
    return "/claude/connect?" + urlencode({k: v for k, v in asked.items() if v is not None})


def answer_of(response):
    """What the browser is sent back to Claude with."""
    assert response.status_code == 303, response.get_data(as_text=True)
    return {k: v[0] for k, v in parse_qs(urlsplit(response.headers["Location"]).query).items()}


def authorization(app, path=None):
    """The authorization code of a new Claude sign-in."""
    return answer_of(app.test_client().get(path or connect_path()))["code"]


def ask_tokens(app, **form):
    return app.test_client().post("/claude/token", data=form)


def exchange(app, code, **changed):
    return ask_tokens(app, **{"grant_type": "authorization_code", "code": code,
                              "client_id": CLAUDE, "redirect_uri": CALLBACK,
                              "code_verifier": VERIFIER, **changed})


def renew(app, token, **changed):
    return ask_tokens(app, **{"grant_type": "refresh_token", "refresh_token": token,
                              "client_id": CLAUDE, **changed})


def renewed(app, tokens):
    answer = renew(app, tokens["refresh_token"])
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return answer.get_json()


def signed_in(app):
    """A Claude sign-in that reaches nobody yet: its first tokens."""
    answer = exchange(app, authorization(app))
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return answer.get_json()


def sign_in_of(app, tokens):
    return claude_tokens.opened_access(context_of(app), tokens["access_token"])


#: Where a request of Claude's comes from, when a test says nothing of it.
ADDRESS = "192.0.2.1"


def tell(app, tokens, code, address=ADDRESS):
    """What telling Claude the connection code comes to: `"ok"`, or why it is refused."""
    try:
        claude_connecting.connect(context_of(app), sign_in_of(app, tokens), code, address)
    except claude_users.Refused as exc:
        return exc.why
    return "ok"


def connected(app, person=ANNA, tokens=None):
    """A Claude connection of `person`'s, made as a person makes it: its tokens."""
    tokens = tokens or signed_in(app)
    assert tell(app, tokens, new_code(browser(app, person))) == "ok"
    return tokens


def end(app, tokens, person=ANNA):
    """`person` presses End."""
    answer = browser(app, person).delete(
        "/api/claude/connections/" + sign_in_of(app, tokens).connection)
    assert answer.status_code == 204


def use(app, tokens):
    """What a tool call with this access token comes to: `"ok"`, or why it is refused."""
    try:
        claude_users.connection_of(context_of(app), tokens["access_token"])
    except claude_users.Refused as exc:
        return exc.why
    return "ok"
