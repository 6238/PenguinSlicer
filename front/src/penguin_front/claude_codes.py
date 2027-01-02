"""Connection codes: what the Claude screen shows and a person types on the connecting page
(docs/specs/2027-01-01-claude-prints-design-details.md, "Sign-in, exactly", "Records").

A code is eight symbols of the relay's pairing alphabet, read as the relay reads a pairing code.
It is good for 15 minutes and works once, and a person's new one ends the one before. The state
bucket holds its SHA-256 alone: `claude/codes/<hash>.json` with whose it is and what they could
use when it was made, and `claude/code-of/<user>.json` with the hash of the one that counts.
"""

import hashlib
import secrets

from penguin_delivery_relay.relay import ALPHABET, CODE_LENGTH, normalize_code

from .buckets import ConditionFailed, NotFound
from .claude_users import let_in, path_part, reach_of
from .errors import FrontError
from .ratelimit import address_key
from .records import read_record, write_record

CODE, CODE_OF = "claude_code", "claude_code_of"
#: How long a code is good.
GOOD_S = 15 * 60
#: The codes one person may ask for in an hour.
ASKED_PER_HOUR = 10
HOUR_S = 3600
#: The wrong codes taken in any minute from one address, and from all together.
WRONG_PER_ADDRESS_PER_MINUTE = 10
WRONG_PER_MINUTE = 60
_EVERY_ADDRESS = "every address"


class NotTaken(Exception):
    """A typed code that connects nothing. `why`: `wrong` (no code PenguinSlicer gave),
    `no_longer_good` (past its time, used, or a newer one was given) or `too_many`."""

    def __init__(self, why):
        super().__init__(why)
        self.why = why


def _name(digest):
    return f"claude/codes/{digest}.json"


def _name_of(user_id):
    return f"claude/code-of/{path_part(user_id)}.json"


def make(ctx, identity, time_zone):
    """(a new connection code for the person, until when it is good). The one before is no
    longer good."""
    wait = ctx["claude_codes_asked"].take(identity.user_id)
    if wait is not None:
        refusal = FrontError("front.too_many_requests",
                             f"{ASKED_PER_HOUR} connection codes asked for within an hour",
                             headers={"Retry-After": str(wait)})
        refusal.report.update(
            message=f"You asked for {ASKED_PER_HOUR} connection codes within an hour.",
            remedy="Ask for another one later.")
        raise refusal
    code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
    digest = hashlib.sha256(code.encode()).hexdigest()
    good_until = int(ctx["clock"].now()) + GOOD_S
    write_record(ctx["state_bucket"], _name(digest), CODE,
                 {"user": identity.user_id, **reach_of(identity), "time_zone": time_zone,
                  "good_until": good_until, "used": False}, if_absent=True)
    # Last: until it is written the code before still counts, and from then on this one alone.
    write_record(ctx["state_bucket"], _name_of(identity.user_id), CODE_OF, {"hash": digest})
    ctx["log"].write("claude_connection", what="code_made", user_key=identity.user_id)
    return code, good_until


def good_until(ctx, user_id):
    """Until when the person's code is good, or None when they have none that is."""
    try:
        of, _marker = read_record(ctx["state_bucket"], _name_of(user_id), CODE_OF, ctx["log"])
        record, _marker = read_record(ctx["state_bucket"], _name(of["hash"]), CODE, ctx["log"])
    except NotFound:
        return None
    return record["good_until"] if _unspent(ctx, record) else None


def _unspent(ctx, record):
    return not record["used"] and ctx["clock"].now() < record["good_until"]


def take(ctx, typed, address):
    """Use the code `typed` on the connecting page from `address`, and give its record; or
    `NotTaken`. Only one of two who type it at once gets it."""
    counts = ((ctx["claude_wrong_codes"], address_key(address)),
              (ctx["claude_wrong_codes_all"], _EVERY_ADDRESS))
    # Counted before the code is looked at, so that many at once are counted too, and given
    # back when it was right.
    counted = []
    for limit, key in counts:
        if limit.take(key) is not None:
            for earlier, its in counted:
                earlier.give_back(its)
            raise NotTaken("too_many")
        counted.append((limit, key))
    record = _taken(ctx, normalize_code(typed))
    for limit, key in counted:
        limit.give_back(key)
    return record


def _taken(ctx, code):
    if code is None:
        raise NotTaken("wrong")
    digest = hashlib.sha256(code.encode()).hexdigest()
    bucket, log = ctx["state_bucket"], ctx["log"]
    try:
        record, marker = read_record(bucket, _name(digest), CODE, log)
        of, _marker = read_record(bucket, _name_of(record["user"]), CODE_OF, log)
    except NotFound:
        raise NotTaken("wrong") from None
    if of["hash"] != digest or not _unspent(ctx, record) \
            or not let_in(ctx["settings"], record["user"]):
        raise NotTaken("no_longer_good")
    try:
        write_record(bucket, _name(digest), CODE, {**record, "used": True}, if_marker=marker)
    except ConditionFailed:
        raise NotTaken("no_longer_good") from None
    return record
