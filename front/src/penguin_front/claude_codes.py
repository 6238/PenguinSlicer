"""Connection codes: what the Claude screen shows and the person tells Claude
(docs/specs/2027-01-01-claude-prints-design-details.md, "Connecting by a code", "Records").

A code is eight symbols of the relay's pairing alphabet, read as the relay reads a pairing code.
It is good for 15 minutes and works once, and a person's new one ends the one before. The state
bucket holds its SHA-256 alone: `claude/codes/<hash>.json` with whose it is, what they could use
when it was made and which Claude sign-in used it (`used`, null until then), and
`claude/code-of/<user>.json` with the hash of the one that counts.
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
#: The wrong codes of one Claude sign-in in any ten minutes, after which it may try none; and those
#: answered as wrong, in any minute, to one address and to all together. Claude's servers share
#: addresses, so these two refuse no right code.
WRONG_PER_SIGN_IN = 5
WRONG_PER_SIGN_IN_S = 600
WRONG_PER_ADDRESS = 30
WRONG_PER_MINUTE = 60
_EVERY_SIGN_IN = "every sign-in"


class NotTaken(Exception):
    """A code that connects nothing. `why`, for the line: `wrong` (no code PenguinSlicer gave),
    `no_longer_good` (past its time, used, or a newer one was given) or `too_many`, with
    `wait_s`."""

    def __init__(self, why, wait_s=None):
        super().__init__(why)
        self.why, self.wait_s = why, wait_s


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
                  "good_until": good_until, "used": None}, if_absent=True)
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
    return record["good_until"] if record["used"] is None and _in_time(ctx, record) else None


def _in_time(ctx, record):
    return ctx["clock"].now() < record["good_until"]


def take(ctx, told, connection, used_before, address):
    """Use the code `told` in the Claude sign-in `connection`: gives (its hash, its record), or
    `NotTaken`. Only one sign-in gets it, and that one gets it again: when its hash is among
    `used_before`, whatever became of the code since, and otherwise while it is good, since the
    front server may have stopped before it was done with it.

    A sign-in past its count of wrong codes may try none. The counts of its `address` and of all
    refuse no right code: they only answer a wrong one `too_many`."""
    mine = ctx["claude_wrong_codes"]
    # Counted before the code is looked at, so that many at once are counted too, and given
    # back when it was not wrong.
    wait = mine.take(connection)
    if wait is not None:
        raise NotTaken("too_many", wait)
    wrong = False
    try:
        return _taken(ctx, normalize_code(told), connection, used_before)
    except NotTaken:
        wrong = True
        # The address first: what it sends past its own count does not fill everybody's.
        wait = ctx["claude_wrong_codes_address"].take(address_key(address))
        if wait is None:
            wait = ctx["claude_wrong_codes_all"].take(_EVERY_SIGN_IN)
        if wait is not None:
            raise NotTaken("too_many", wait) from None
        raise
    finally:
        if not wrong:
            mine.give_back(connection)


def _taken(ctx, code, connection, used_before):
    if code is None:
        raise NotTaken("wrong")
    digest = hashlib.sha256(code.encode()).hexdigest()
    bucket, log = ctx["state_bucket"], ctx["log"]
    try:
        record, marker = read_record(bucket, _name(digest), CODE, log)
        if record["used"] == connection and digest in used_before:
            return digest, record
        of, _marker = read_record(bucket, _name_of(record["user"]), CODE_OF, log)
    except NotFound:
        raise NotTaken("wrong") from None
    if of["hash"] != digest or record["used"] not in (None, connection) \
            or not _in_time(ctx, record) or not let_in(ctx["settings"], record["user"]):
        raise NotTaken("no_longer_good")
    if record["used"] is None:
        try:
            write_record(bucket, _name(digest), CODE, {**record, "used": connection},
                         if_marker=marker)
        except ConditionFailed:
            # Another call was first: the same one made twice at once, or another sign-in's.
            return _taken(ctx, code, connection, used_before)
    return digest, record
