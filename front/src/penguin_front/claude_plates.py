"""The plates Claude works on, in the state bucket, each its person's alone
(docs/specs/2027-01-01-claude-prints-design-details.md, "Claude plates" and "Records").

A plate is `claude/plates/<user>/<plate>/plate.json`, `document` and `last_used_at`, with the bytes of
its parts beside it. `document` is the engine's own, kept as it came. Every change of it is written
with the marker of the record it was made from: a plate changed meanwhile raises `PlateMoved`, and the
caller makes its change again on the newer one.

`last_used_at` is moved on here, at most once an hour. Such a move changes the record and not the
plate, so a save that meets one is written all the same.
"""

import re
from dataclasses import dataclass

from .buckets import ConditionFailed, NotFound
from .claude_users import path_part
from .records import UnreadableRecord, read_record, write_record

PREFIX = "claude/plates/"
KIND = "claude_plate"
RECORD = "plate.json"
#: How old the time a plate was last used must be before looking at it moves it on.
USED_AGAIN_AFTER_S = 3600
_PLATE = re.compile(r"[A-Za-z0-9-]{1,64}")
_PART = re.compile(r"[0-9a-f]{64}\.[a-z]{1,8}")


class NoPlate(LookupError):
    """The person has no such plate."""


class PlateMoved(Exception):
    """The plate was changed since it was opened."""


@dataclass(frozen=True)
class Opened:
    """A plate as it was read: what it holds, and the marker of its record."""
    plate: str
    document: dict
    last_used_at: int
    marker: str


def folder(user, plate=""):
    return f"{PREFIX}{path_part(user)}/{plate}"


class ClaudePlates:
    def __init__(self, *, bucket, clock, log):
        self._bucket = bucket
        self._clock = clock
        self._log = log

    def open(self, user, plate):
        """The person's plate, its time last used moved on when that is due."""
        opened = self._read(user, plate)
        now = int(self._clock.now())
        if now - opened.last_used_at < USED_AGAIN_AFTER_S:
            return opened
        try:
            marker = self._write(user, plate, opened.document, now, if_marker=opened.marker)
        except ConditionFailed:              # another request moved it on, or changed the plate
            return self._read(user, plate)
        return Opened(plate, opened.document, now, marker)

    def _read(self, user, plate):
        if not isinstance(plate, str) or not _PLATE.fullmatch(plate):
            raise NoPlate(plate)
        try:
            record, marker = read_record(self._bucket, f"{folder(user, plate)}/{RECORD}", KIND,
                                         self._log)
        except (NotFound, UnreadableRecord):
            raise NoPlate(plate) from None
        return Opened(plate, record["document"], record["last_used_at"], marker)

    def _write(self, user, plate, document, now, **condition):
        return write_record(self._bucket, f"{folder(user, plate)}/{RECORD}", KIND,
                            {"document": document, "last_used_at": now}, **condition)

    def save(self, user, plate, document, new_parts=(), opened=None):
        """Write `document` as the person's `plate`, made from `opened` (None: a new plate), its new
        parts' bytes first, so that a plate never names a part that is not there. `new_parts` is
        `[(sha256, units, bytes)]`. Gives the plate as `Opened`."""
        if not _PLATE.fullmatch(plate):
            raise ValueError(f"no plate may be named {plate!r}")
        for sha256, units, data in new_parts:
            try:
                self._bucket.put(self._part_name(user, plate, sha256, units), data,
                                 if_absent=True)
            except ConditionFailed:
                pass                         # the same bytes, there already
        now = int(self._clock.now())
        while True:
            condition = {"if_absent": True} if opened is None else {"if_marker": opened.marker}
            try:
                return Opened(plate, document, now,
                              self._write(user, plate, document, now, **condition))
            except ConditionFailed:
                if opened is None:
                    raise PlateMoved(plate) from None
            try:
                found = self._read(user, plate)
            except NoPlate:
                raise PlateMoved(plate) from None
            if found.document != opened.document:
                raise PlateMoved(plate)
            opened = found                   # only its time last used was moved on

    @staticmethod
    def _part_name(user, plate, sha256, units):
        part = f"{sha256}.{units}"
        if not _PART.fullmatch(part):
            raise ValueError(f"no part may be named {part!r}")
        return f"{folder(user, plate)}/parts/{part}"

    def part(self, user, plate, sha256, units):
        """The bytes of one part of the person's plate; `NoPlate` when they are not there."""
        try:
            return self._bucket.get(self._part_name(user, plate, sha256, units))[0]
        except (NotFound, ValueError):
            raise NoPlate(f"{plate}: {sha256}.{units}") from None

    def listing(self, user):
        """The person's plates as `Opened`, the one last used first; one thrown away while they are
        read is left out."""
        found = []
        for entry in self._bucket.list(folder(user)):
            plate, _, leaf = entry.name[len(folder(user)):].partition("/")
            if leaf == RECORD:
                try:
                    found.append(self._read(user, plate))
                except NoPlate:
                    pass
        return sorted(found, key=lambda opened: opened.last_used_at, reverse=True)
