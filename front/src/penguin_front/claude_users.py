"""Who may use PenguinSlicer through Claude, and each person's Claude record
(docs/specs/2027-01-01-claude-prints-design-details.md, "The Claude record", "Reach",
"Records").

The **Claude record**, `claude/users/<user>.json` in the state bucket, holds the person's name
and time zone, the configurations they could use when Onshape was last asked and when that was
(`reach_read_at`, null for the development identity, which is never old), and their Claude
connections:

    {"id", "client", "state", "made_at", "step", "step_at", "ended_at", "ended_why"}

`client` is `claude` or `claude_code`. `state` is `waiting` from the connection code being taken
until Claude exchanges its authorization code, then `made`, and `ended` once a renewal token was
used late. A connection the person ends is taken out. `step` counts the renewals from 1, and
`step_at` is when it was taken. Each moment is a whole number of seconds since the epoch.

Every change is written on the condition that nobody else changed the record meanwhile, and is
made again on the record as it then is (`change`). Nothing here holds a code or a token.
"""

import copy
import secrets
from dataclasses import dataclass
from urllib.parse import quote

from .acting import CLAUDE, Acting, acting_now
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .cookie import Identity
from .errors import FrontError, frames_of
from .records import UnreadableRecord, read_record, write_record
from .settings import EVERYONE
from .sliced import utc

KIND = "claude_user"
WAITING, MADE, ENDED = "waiting", "made", "ended"
#: A connection's id: `cc_` and 16 random characters.
_ID_CHARACTERS = "abcdefghijklmnopqrstuvwxyz0123456789"


class Refused(Exception):
    """A tool call that is not let through. `why`: `token` (no token of ours, or past its
    time) and `ended` are answered `401`, which has Claude renew or ask the person to connect
    again; `not_let_in` and `open_penguinslicer` are a tool's answer, which a new sign-in
    would not change."""

    def __init__(self, why):
        super().__init__(why)
        self.why = why


@dataclass(frozen=True)
class Found:
    """Whose access token it is: the person's id, the `Acting` their requests are made with,
    the Claude connection's `client`, and the person's time zone."""

    user: str
    acting: Acting
    client: str
    time_zone: str


def let_in(settings, user_id):
    """Whether the person may use PenguinSlicer through Claude: nobody, while
    PENGUIN_CLAUDE_USERS or PENGUIN_ENGINE has no value."""
    return settings.claude_offered and (settings.claude_users == EVERYONE
                                        or user_id in settings.claude_users)


def path_part(user_id):
    """`user_id` as one part of a record's name, whatever its form: percent-encoded, a leading
    full stop too, which no name of the bucket may begin with."""
    part = quote(user_id, safe="")
    return "%2E" + part[1:] if part.startswith(".") else part


def record_name(user_id):
    return f"claude/users/{path_part(user_id)}.json"


def read(ctx, user_id):
    """(the person's Claude record, its marker), or (None, None)."""
    try:
        return read_record(ctx["state_bucket"], record_name(user_id), KIND, ctx["log"])
    except NotFound:
        return None, None


def change(ctx, user_id, changed):
    """Change the person's Claude record: `changed(record)` is given it as it is now (None when
    there is none) and gives the record to write, or None to write nothing. It is asked again,
    on the newer record, when another change was written first. Gives the record as it is
    after."""
    while True:
        record, marker = read(ctx, user_id)
        new = changed(copy.deepcopy(record))
        if new is None:
            return record
        try:
            write_record(ctx["state_bucket"], record_name(user_id), KIND, new,
                         **({"if_absent": True} if marker is None else {"if_marker": marker}))
            return new
        except ConditionFailed:
            continue


def connection_in(record, connection):
    """The connection of that id in a Claude record, or None."""
    return next((one for one in (record or {}).get("connections", [])
                 if one["id"] == connection), None)


# Reach: the configurations a person could use, and when Onshape said so.

def read_at(identity):
    """When the identity's groups were read from Onshape: for a cookie that does not say, when
    it was last moved on; None for the development identity, whose groups are never old."""
    if identity.groups_read_at is not None or identity.tokens is None:
        return identity.groups_read_at
    return identity.used_at


def reach_of(identity):
    """What a record holds of an identity: the person's name, their configurations and when
    those were read."""
    return {"name": identity.user_name, "reach_read_at": read_at(identity),
            "configurations": [{"id": cid, "name": name}
                               for cid, name in identity.configurations]}


def with_reach(record, reach):
    """`record` with `reach`'s name, and its configurations unless they were read before the
    record's own; None when that changes nothing."""
    then, now = record["reach_read_at"], reach["reach_read_at"]
    older = then is not None and (now is None or now < then)
    new = {**record, **({"name": reach["name"]} if older else reach)}
    return None if new == record else new


def note_reach(ctx, identity):
    """Bring the person's Claude record up to date with the configurations their sign-in now
    lists, when they have one. It never fails the request it is part of: what stops it is the
    line `claude_reach_not_noted`, and the next `GET /api/me` notes it."""
    if not ctx["settings"].claude_offered or acting_now() is not None:
        return
    reach = reach_of(identity)
    try:
        change(ctx, identity.user_id,
               lambda record: None if record is None else with_reach(record, reach))
    except (BucketUnavailable, UnreadableRecord) as exc:
        ctx["log"].write("claude_reach_not_noted", user_key=identity.user_id, **frames_of(exc))


# Claude connections.

def add_connection(ctx, taken, client):
    """Add a `waiting` Claude connection for the person whose connection code was taken;
    `taken` is the code's record. Gives its id."""
    connection = "cc_" + "".join(secrets.choice(_ID_CHARACTERS) for _ in range(16))
    now = int(ctx["clock"].now())
    reach = {name: taken[name] for name in ("name", "reach_read_at", "configurations")}

    def added(record):
        record = {**reach, "connections": []} if record is None else \
            with_reach(record, reach) or record
        return {**record, "time_zone": taken["time_zone"], "connections": [
            *record["connections"],
            {"id": connection, "client": client, "state": WAITING, "made_at": now, "step": 0,
             "step_at": now, "ended_at": None, "ended_why": None}]}

    change(ctx, taken["user"], added)
    return connection


def connection_of(ctx, access_token):
    """The `Found` of an access token, or `Refused`. A state bucket that does not answer is
    `front.state_bucket_unreachable`, never a refusal: Claude would take that for the end of
    its connection."""
    from . import claude_tokens
    from .groups_again import GROUPS_READ_AGAIN_AFTER_S

    fields = claude_tokens.opened_access(ctx, access_token)
    if fields is None:
        raise Refused("token")
    user = fields["user"]
    try:
        record, _marker = read(ctx, user)
    except (BucketUnavailable, UnreadableRecord) as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"reading a Claude record: {exc}") from None
    connection = connection_in(record, fields["connection"])
    if connection is None or connection["state"] != MADE:
        raise Refused("ended")
    if not let_in(ctx["settings"], user):
        raise Refused("not_let_in")
    now, read_then = ctx["clock"].now(), record["reach_read_at"]
    if read_then is not None and now - read_then >= GROUPS_READ_AGAIN_AFTER_S:
        raise Refused("open_penguinslicer")
    groups = tuple((one["id"], one["name"]) for one in record["configurations"]
                   if one["id"] != user)
    identity = Identity(user, record["name"], groups or ((user, record["name"]),), None,
                        int(now), read_then)
    return Found(user, Acting(identity, CLAUDE, connection["id"]), connection["client"],
                 record["time_zone"])


def connections(ctx, user_id):
    """The person's Claude connections as the Claude screen lists them, the newest first."""
    record, _marker = read(ctx, user_id)
    made = [one for one in (record or {}).get("connections", []) if one["state"] != WAITING]
    return [{"id": one["id"], "client": one["client"], "made_at": utc(one["made_at"]),
             "last_used_at": utc(one["step_at"]),
             "ended": None if one["state"] == MADE
             else {"at": utc(one["ended_at"]), "why": one["ended_why"]}}
            for one in reversed(made)]


def end(ctx, user_id, connection):
    """End the person's Claude connection of that id: Claude's next call is refused. Nothing,
    when it is none of theirs."""
    ended = []

    def without(record):
        ended[:] = [found] if (found := connection_in(record, connection)) else []
        return None if not ended else {**record, "connections": [
            one for one in record["connections"] if one["id"] != connection]}

    change(ctx, user_id, without)
    for one in ended:
        ctx["log"].write("claude_connection", what="ended", connection=one["id"],
                         client=one["client"], why="by_person", user_key=user_id)
