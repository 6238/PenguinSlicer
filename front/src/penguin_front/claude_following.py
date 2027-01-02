"""The following of a print for Claude, answered only once there is news
(docs/specs/2027-01-01-claude-prints-design-details.md, "Following a print").

A following is the record `claude/followings/<id>.json` and nothing else: no thread and no memory of
this process, so that any front server answers for it. Claude asks for it every half minute
(`tasks/get`); each time the print is read, and the first time there is news the answer is written
and is the answer from then on.

What a print's state is here is what the tool `see_print` says of it.
"""

from .buckets import ConditionFailed, NotFound
from .claude_files import new_id
from .records import UnreadableRecord, read_record, write_record
from .sliced import utc

PREFIX = "claude/followings/"
KIND = "claude_following"
POLL_MS = 30_000
TTL_S = 7 * 86_400


def seen_of(print):
    """What of a print's state is not news while it stays so: whether it needs a person, and for
    which warning."""
    return {"needs_person": bool(print.get("needs_person")),
            "warning": (print.get("warning") or {}).get("id")}


def is_news(seen, print):
    """Whether `print` is news to somebody who saw `seen`: it ended; it needs a person where it did
    not, or for another warning; the need is over. A report from before the printer fell silent
    is none."""
    if print.get("ending"):
        return True
    if print.get("stale"):
        return False
    now = seen_of(print)
    return now != seen if now["needs_person"] else seen["needs_person"]


def state_line(print):
    """The print's state in one sentence, as `see_print` says it."""
    lines = print.get("lines") or []
    return lines[0]["text"] if lines else str(print.get("state"))


class Followings:
    def __init__(self, *, bucket, clock, log):
        self._bucket = bucket
        self._clock = clock
        self._log = log

    def begin(self, user, print_id, seen):
        following = new_id("follow.")
        record = {"user": user, "print": print_id, "made_at": int(self._clock.now()), "seen": seen}
        write_record(self._bucket, f"{PREFIX}{following}.json", KIND, record, if_absent=True)
        return following, record

    def _read(self, user, following):
        if not following.startswith("follow.") or not following[7:].isalnum() \
                or not following.isascii():
            return None, None
        try:
            record, marker = read_record(self._bucket, f"{PREFIX}{following}.json", KIND, self._log)
        except (NotFound, UnreadableRecord):
            return None, None
        return (record, marker) if record["user"] == user \
            and self._clock.now() < record["made_at"] + TTL_S else (None, None)

    def find(self, user, following):
        """The person's following of that id, or None."""
        return self._read(user, following)[0]

    def _settle(self, user, following, **settled):
        """Write how the following ended, unless it has ended already; gives it as it is then."""
        while True:
            record, marker = self._read(user, following)
            if record is None or "answer" in record or "cancelled" in record:
                return record
            try:
                write_record(self._bucket, f"{PREFIX}{following}.json", KIND,
                             {**record, **settled}, if_marker=marker)
                return {**record, **settled}
            except ConditionFailed:
                continue

    def answer(self, user, following, result):
        return self._settle(user, following, answer=result)

    def cancel(self, user, following):
        return self._settle(user, following, cancelled=True)


def task(following, record, now, message=None):
    """The protocol's task for a following, as it stands at `now`."""
    status = "completed" if "answer" in record else \
        "cancelled" if "cancelled" in record else "working"
    return {"taskId": following, "status": status, "createdAt": utc(record["made_at"]),
            "lastUpdatedAt": utc(now), "ttlMs": TTL_S * 1000, "pollIntervalMs": POLL_MS,
            **({"statusMessage": message} if message else {}),
            **({"result": record["answer"]} if status == "completed" else {})}
