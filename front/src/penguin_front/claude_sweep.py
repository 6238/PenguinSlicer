"""Clearing up after Claude (docs/specs/2027-01-01-claude-prints-design-details.md, "Records"):
what is past its time under `claude/` in the state bucket, every ten minutes, by the newest front
server alone.

- connection codes past their time;
- uploads and addresses past theirs, an upload nothing was sent to with the line `claude_file`
  `never_arrived`, which is how a workspace that may not reach the address shows;
- followings after `FOLLOWING_KEPT_S`;
- Claude sign-ins that ended by themselves a week ago, and those connected to nobody that were not
  renewed for a week; then the Claude connections on a person's list whose sign-in is gone or is not
  theirs, and a Claude record with none;
- plates unused for a week, and each person's past the `PLATES_KEPT` last used.

A record of a newer format is left alone. One that fails writes `claude_sweep_failed`, and the rest
goes on.
"""

from urllib.parse import unquote

from . import claude_codes, claude_following, claude_plates, claude_users
from .buckets import BucketUnavailable, NotFound
from .claude_files import ADDRESSES, UPLOADS
from .every import Every
from .records import UnreadableRecord, read_record

EVERY_S = 600
FOLLOWING_KEPT_S = 8 * 86_400
#: How long an ended Claude connection stays on the list, and its sign-in's record with it; and how
#: old one on the list without a sign-in must be: connecting writes the list first.
ENDED_KEPT_S, LISTED_ALONE_S = 7 * 86_400, 600
PLATE_UNUSED_S, PLATES_KEPT = 7 * 86_400, 20
#: How old a part's bytes without a plate must be: a plate's parts are written before it is.
PART_ALONE_S = 3600
CODES, CODE_OF, USERS = "claude/codes/", "claude/code-of/", "claude/users/"
_RECORD = ".json"


class ClaudeSweep:
    def __init__(self, ctx):
        self._ctx = ctx
        self._bucket = ctx["state_bucket"]
        self._clock = ctx["clock"]
        self._log = ctx["log"]

    def sweep(self):
        """One round; gives how many of each were removed, or None when a newer front server does
        it."""
        if not self._ctx["newest"].may_work("claude_sweep"):
            return None
        removed = {name: self._each(name, work) for name, work in (
            ("codes", self._codes), ("uploads", self._uploads), ("addresses", self._addresses),
            ("followings", self._followings), ("signins", self._signins),
            ("connections", self._connections),
            ("plates", self._plates))}
        if any(removed.values()):
            self._log.write("claude_sweep", **removed)
        return removed

    def _each(self, name, work):
        """How many things `work()` removed: it gives, for each, a callable that says whether it
        removed it."""
        count = 0
        try:
            for one in work():
                try:
                    count += bool(one())
                except (NotFound, UnreadableRecord):
                    pass                     # gone meanwhile, or not ours to judge
                except (BucketUnavailable, KeyError, TypeError) as exc:
                    self._failed(name, exc)
        except BucketUnavailable as exc:
            self._failed(name, exc)
        return count

    def _failed(self, name, exc):
        self._log.write("claude_sweep_failed", what=name, why=f"{type(exc).__name__}: {exc}")

    def _records(self, prefix, kind, past):
        """For each record under `prefix`: remove it when `past(record, entry)` says so."""
        for entry in self._bucket.list(prefix):
            if not entry.name.endswith(_RECORD):
                continue

            def one(entry=entry):
                record, _marker = read_record(self._bucket, entry.name, kind, self._log)
                if not past(record, entry):
                    return False
                self._bucket.delete(entry.name)
                return True

            yield one

    def _codes(self):
        now = self._clock.now()
        yield from self._records(CODES, "claude_code", lambda record, _e: now >= record["good_until"])
        # Which code is a person's: of no use once the longest-lived code is past its time.
        yield from self._records(CODE_OF, "claude_code_of",
                                 lambda _r, entry: now >= entry.stored_at + claude_codes.GOOD_S)

    def _uploads(self):
        now = self._clock.now()

        def past(record, entry):
            if now < record["kept_until"]:
                return False
            name = entry.name.removesuffix(_RECORD)
            upload = name.removeprefix(UPLOADS)
            try:
                self._bucket.open(name).close()
            except NotFound:
                self._log.write("claude_file", what="never_arrived", upload=upload,
                                route=record["route"], user_key=record["user"])
            self._bucket.delete(name)        # its bytes first: the record is what finds them
            return True

        return self._records(UPLOADS, "claude_upload", past)

    def _addresses(self):
        now = self._clock.now()
        return self._records(ADDRESSES, "claude_address", lambda record, _e: now >= record["kept_until"])

    def _followings(self):
        now = self._clock.now()
        return self._records(claude_following.PREFIX, claude_following.KIND,
                             lambda record, _e: now >= record["made_at"] + FOLLOWING_KEPT_S)

    def _signins(self):
        now = self._clock.now()

        def past(record, _entry):
            if record["state"] == claude_users.ENDED:
                return now >= record["ended_at"] + ENDED_KEPT_S
            return record["user"] is None and now >= ENDED_KEPT_S + max(
                record["step_at"], record["ended_at"] or 0)

        return self._records(claude_users.SIGN_INS, claude_users.SIGN_IN, past)

    def _connections(self):
        now = self._clock.now()
        for entry in self._bucket.list(USERS):
            user = unquote(entry.name.removeprefix(USERS).removesuffix(_RECORD))

            def one(entry=entry, user=user):
                record, _marker = claude_users.read(self._ctx, user)
                over = [c for c in record["connections"] if now >= c["made_at"] + LISTED_ALONE_S
                        and not self._is_theirs(c["id"], user)]

                def without(record):
                    return record and {**record, "connections": [
                        c for c in record["connections"] if c not in over]}

                if over:
                    record = claude_users.change(self._ctx, user, without)
                if record is not None and not record["connections"]:
                    self._bucket.delete(entry.name)
                return bool(over)

            yield one

    def _is_theirs(self, connection, user):
        kept, _marker = claude_users.read_sign_in(self._ctx, connection)
        return kept is not None and kept["user"] == user

    def _plates(self):
        now, people = self._clock.now(), {}
        for entry in self._bucket.list(claude_plates.PREFIX):
            user, plate, leaf = entry.name.removeprefix(claude_plates.PREFIX).split("/", 2)
            people.setdefault(user, {}).setdefault(plate, {})[leaf] = entry
        for plates in people.values():
            # A plate's record is written again when its time last used moves on, so the moment it
            # was stored is that time.
            kept = sorted((files for files in plates.values() if claude_plates.RECORD in files),
                          key=lambda files: files[claude_plates.RECORD].stored_at, reverse=True)
            gone = [files for n, files in enumerate(kept) if n >= PLATES_KEPT
                    or now >= files[claude_plates.RECORD].stored_at + PLATE_UNUSED_S]
            gone += [files for files in plates.values() if claude_plates.RECORD not in files
                     and all(now >= e.stored_at + PART_ALONE_S for e in files.values())]
            for files in gone:
                def one(files=files):
                    # The record first, so that no plate is ever there without its parts.
                    for leaf in sorted(files, key=lambda leaf: leaf != claude_plates.RECORD):
                        self._bucket.delete(files[leaf].name)
                    return True

                yield one


def register(ctx):
    sweep = ClaudeSweep(ctx)
    ctx["loops"].append(Every(ctx["clock"], EVERY_S, sweep.sweep, ctx["log"], "claude_sweep"))
    return sweep
