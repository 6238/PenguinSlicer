"""Who may use PenguinSlicer through Claude, each person's Claude record, and whose a Claude
sign-in is (docs/specs/2027-01-01-claude-prints-design-details.md, "The Claude record", "Reach",
"Records").

The **Claude record**, `claude/users/<user>.json` in the state bucket, holds the person's name
and time zone, the configurations they could use when Onshape was last asked and when that was
(`reach_read_at`, null for the development identity, which is never old), and the list of their
Claude connections, each `{"id", "client", "made_at"}`.

The **record of a Claude sign-in**, `claude/signins/<connection>.json`, is written when a
connection code is first used in it (claude_connecting.py). Until then the sign-in has reached
nobody, and nothing of it is kept:

    {"client", "user", "state", "made_at", "step", "step_at", "codes", "ended_at", "ended_why"}

`user` is whose it is, or null once they pressed End. `state` is `made`, or `ended` once a renewal
token was used late, and then for good. `made_at` is when the record was made. `step` counts the renewals from 1, and `step_at` is when it
was taken. `codes` are the hashes of the connection codes used in it that are not past their time,
each with that time. `ended_at` is when the person pressed End, or when it ended by itself.

**A Claude sign-in is connected to a person only when both records say so.** The two are written one
after the other, and a front server can stop between them: a sign-in that reached a person without
being on their list could not be ended by them. So connecting writes the list first and ending
writes it last.

Every change is written on the condition that nobody else changed the record meanwhile, and is
made again on the record as it then is. Nothing here holds a code or a token. Each moment is a
whole number of seconds since the epoch.
"""

import copy
from dataclasses import dataclass
from urllib.parse import quote

from .acting import CLAUDE, Acting, acting_now
from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .cookie import Identity
from .errors import FrontError, frames_of
from .records import UnreadableRecord, read_record, write_record
from .settings import EVERYONE
from .sliced import utc

KIND, SIGN_IN = "claude_user", "claude_signin"
SIGN_INS = "claude/signins/"
MADE, ENDED = "made", "ended"


class Refused(Exception):
    """A tool call that is not let through. `why`: `token` (no token of ours, or past its time)
    and `reused` (the sign-in ended) are answered `401`, which has Claude renew or sign in again.
    The others are a tool's answer, since a new sign-in would not help: `not_connected`,
    `not_let_in`, `open_penguinslicer`, and of connecting `bad_code`, `too_many_codes` (with
    `wait_s`) and `connected_to_another`. `sign_in` is the token's, when it is one."""

    def __init__(self, why, sign_in=None, wait_s=None):
        super().__init__(why)
        self.why, self.sign_in, self.wait_s = why, sign_in, wait_s


@dataclass(frozen=True)
class SignIn:
    """What an access token says: the id of the Claude sign-in, which is that of its Claude
    connection, the `client`, the step and when it was taken, and whether the sign-in had a
    record when the token was made."""

    connection: str
    client: str
    step: int
    step_at: int
    recorded: bool


@dataclass(frozen=True)
class Found:
    """Whose access token it is: the person's id, the `Acting` their requests are made with,
    the Claude sign-in, and the person's time zone."""

    user: str
    acting: Acting
    sign_in: SignIn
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


def sign_in_name(connection):
    return f"{SIGN_INS}{connection}.json"


def _read(ctx, name, kind):
    try:
        return read_record(ctx["state_bucket"], name, kind, ctx["log"])
    except NotFound:
        return None, None


def read(ctx, user_id):
    """(the person's Claude record, its marker), or (None, None)."""
    return _read(ctx, record_name(user_id), KIND)


def read_sign_in(ctx, connection):
    """(the record of a Claude sign-in, its marker), or (None, None) when it has none."""
    return _read(ctx, sign_in_name(connection), SIGN_IN)


def _change(ctx, name, kind, changed):
    """Change a record: `changed(record)` is given it as it is now (None when there is none) and
    gives the record to write, or None to write nothing. It is asked again, on the newer record,
    when another change was written first. Gives the record as it is after."""
    while True:
        record, marker = _read(ctx, name, kind)
        new = changed(copy.deepcopy(record))
        if new is None:
            return record
        try:
            write_record(ctx["state_bucket"], name, kind, new,
                         **({"if_absent": True} if marker is None else {"if_marker": marker}))
            return new
        except ConditionFailed:
            continue


def change(ctx, user_id, changed):
    """Change the person's Claude record (`_change`)."""
    return _change(ctx, record_name(user_id), KIND, changed)


def change_sign_in(ctx, connection, changed):
    """Change the record of a Claude sign-in (`_change`)."""
    return _change(ctx, sign_in_name(connection), SIGN_IN, changed)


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
    line `claude_reach_not_noted`, and the next `GET /api/me` notes it. Of a person who is not let
    in nothing is read."""
    if not let_in(ctx["settings"], identity.user_id) or acting_now() is not None:
        return
    reach = reach_of(identity)
    try:
        change(ctx, identity.user_id,
               lambda record: None if record is None else with_reach(record, reach))
    except (BucketUnavailable, UnreadableRecord) as exc:
        ctx["log"].write("claude_reach_not_noted", user_key=identity.user_id, **frames_of(exc))


# Claude connections.

def connected_to(ctx, connection, sign_in):
    """(the person the Claude sign-in with the record `sign_in` is connected to, their Claude
    record), or (None, None)."""
    if sign_in is None or sign_in["user"] is None:
        return None, None
    record, _marker = read(ctx, sign_in["user"])
    return (None, None) if connection_in(record, connection) is None else (sign_in["user"], record)


def put_on_list(ctx, taken, connection, client, anew):
    """Have the connection on the list of the person whose connection code was taken, with what
    the code's record `taken` says of them; made now when it is `anew` or was not there."""
    now = int(ctx["clock"].now())
    reach = {name: taken[name] for name in ("name", "reach_read_at", "configurations")}

    def listed(record):
        new = {**reach, "connections": []} if record is None else \
            with_reach(record, reach) or record
        new = {**new, "time_zone": taken["time_zone"]}
        if anew or connection_in(new, connection) is None:
            new["connections"] = [
                *(one for one in new["connections"] if one["id"] != connection),
                {"id": connection, "client": client, "made_at": now}]
        return None if new == record else new

    change(ctx, taken["user"], listed)


def connection_of(ctx, access_token):
    """The `Found` of an access token, or `Refused`. A state bucket that does not answer is
    `front.state_bucket_unreachable`, never a refusal: Claude would take that for the end of
    its sign-in."""
    from . import claude_tokens

    sign_in = claude_tokens.opened_access(ctx, access_token)
    if sign_in is None:
        raise Refused("token")
    try:
        return found_of(ctx, sign_in)
    except (BucketUnavailable, UnreadableRecord) as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"reading a Claude sign-in: {exc}") from None


def found_of(ctx, sign_in):
    """The `Found` of the person a `SignIn` is connected to now, or `Refused`."""
    from .groups_again import GROUPS_READ_AGAIN_AFTER_S

    kept, _marker = read_sign_in(ctx, sign_in.connection)
    if kept is None and sign_in.recorded:
        raise Refused("token", sign_in)          # cleared up since: it must begin anew
    if kept is not None and kept["state"] != MADE:
        raise Refused("reused", sign_in)
    user, record = connected_to(ctx, sign_in.connection, kept)
    if user is None:
        raise Refused("not_connected", sign_in)
    if not let_in(ctx["settings"], user):
        raise Refused("not_let_in", sign_in)
    now, read_then = ctx["clock"].now(), record["reach_read_at"]
    if read_then is not None and now - read_then >= GROUPS_READ_AGAIN_AFTER_S:
        raise Refused("open_penguinslicer", sign_in)
    groups = tuple((one["id"], one["name"]) for one in record["configurations"]
                   if one["id"] != user)
    identity = Identity(user, record["name"], groups or ((user, record["name"]),), None,
                        int(now), read_then)
    return Found(user, Acting(identity, CLAUDE, sign_in.connection), sign_in, record["time_zone"])


def connections(ctx, user_id):
    """The person's Claude connections as the Claude screen lists them, the newest first."""
    record, _marker = read(ctx, user_id)
    shown = []
    for one in reversed((record or {}).get("connections", [])):
        kept, _marker = read_sign_in(ctx, one["id"])
        if kept is None or kept["user"] != user_id:
            continue                             # listed and not connected yet, or no longer
        shown.append({
            "id": one["id"], "client": one["client"], "made_at": utc(one["made_at"]),
            "last_used_at": utc(max(one["made_at"], kept["step_at"])),
            "ended": None if kept["state"] == MADE
            else {"at": utc(kept["ended_at"]), "why": kept["ended_why"]}})
    return shown


def end(ctx, user_id, connection):
    """End the person's Claude connection of that id: Claude's next call answers that it is not
    connected, and a new connection code may connect the sign-in to anyone. Nothing, when it is
    none of theirs."""
    record, _marker = read(ctx, user_id)
    listed = connection_in(record, connection)
    if listed is None:
        return
    now = int(ctx["clock"].now())

    def nobodys(kept):
        if kept is None or kept["user"] != user_id:
            return None
        return {**kept, "user": None, "ended_at": now}

    change_sign_in(ctx, connection, nobodys)
    # This entry alone: a new code may have connected the sign-in to the person again meanwhile.
    change(ctx, user_id, lambda record: None if connection_in(record, connection) != listed else {
        **record, "connections": [one for one in record["connections"] if one != listed]})
    ctx["log"].write("claude_connection", what="ended", connection=connection,
                     client=listed["client"], why="by_person", user_key=user_id)
