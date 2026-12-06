"""Only the newest front server does background work (README-details.md, "Two front servers
at once"; docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").

At Railway a deploy starts the new front server while the old one serves, and the old one is
told to stop only after the new one serves; both then live on one set of buckets for up to the
draining time. Each front server writes, when it starts, the record `NAME` in the state
bucket: its own mark (`boot`, made at random for the process), the moment it started and its
version. Before each round of background work (a new following of a slice job, collecting at
start, gathering the slice service's lines, the sweep) it reads the record (`may_work`). One
that finds another's mark there stands down at once: it runs every action given to
`on_stand_down` (which halts its loops and tells the relay), writes the line
`front_server_stood_down`, does no more background work, and goes on answering the requests
it still receives. So two front servers overlap in background work for at most one round.

- **An application that never started** (`claim` never called, as in a test that builds one)
  reads nothing and does every piece of background work it is asked to.
- **A start whose write failed** (`newest_record_unwritten`) tries again before each round,
  only over no record or one whose `started_at` is not later than its own, so that a front
  server that failed to write at its start never takes the place of one started after it.
- **A state bucket that does not answer** leaves the front server working as it was, said once
  (`newest_record_unread`) until it answers again: each piece of background work is harmless
  done twice for a round, as the design requires.
- **A record this front server cannot read** (a newer format) was written by a newer front
  server: it stands down.
"""

import secrets
import threading

from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .log import utc_milliseconds
from .records import UnreadableRecord, read_record, write_record

#: The record of the newest front server, in the state bucket.
NAME = "front-servers/newest.json"
KIND = "newest_front_server"


class Always:
    """For a part built without a front server's record (a test's own): always at work."""

    stood_down = False

    @staticmethod
    def may_work(_work):
        return True


ALWAYS = Always()


class Newest:
    def __init__(self, *, bucket, clock, log, version=None, boot=None):
        self._bucket = bucket
        self._clock = clock
        self._log = log
        self._version = version
        #: This process's mark, written in the record.
        self.boot = boot or secrets.token_hex(8)
        self.started_at = None
        # None: never claimed (reads nothing); False: the start's write failed; True: written.
        self._claimed = None
        self._stood_down = False
        self._unread = False
        self._lock = threading.Lock()
        self._actions = []

    @property
    def stood_down(self):
        return self._stood_down

    def on_stand_down(self, action):
        """Run `action()` once, when this front server stands down."""
        self._actions.append(action)

    def _record(self):
        return {"boot": self.boot, "started_at": self.started_at, "version": self._version}

    def claim(self):
        """At the front server's start: write the record, this front server now the newest.
        Gives whether it was written."""
        with self._lock:
            self.started_at = utc_milliseconds(self._clock.now())
            try:
                write_record(self._bucket, NAME, KIND, self._record())
            except BucketUnavailable as exc:
                self._claimed = False
                self._log.write("newest_record_unwritten", boot=self.boot, detail=str(exc))
                return False
            self._claimed = True
        self._log.write("front_server_newest", boot=self.boot, started_at=self.started_at)
        return True

    def may_work(self, work):
        """Whether this front server is still the newest, read from the state bucket: before
        each round of background work (`work` names it, for the line). False from the moment
        it found a newer one."""
        with self._lock:
            if self._stood_down:
                return False
            if self._claimed is None:
                return True
            try:
                record, marker = read_record(self._bucket, NAME, KIND, self._log)
            except NotFound:
                record, marker = None, None
            except UnreadableRecord:
                newer = {"boot": None, "started_at": None}
                return self._stand_down(work, newer)
            except BucketUnavailable as exc:
                if not self._unread:
                    self._unread = True
                    self._log.write("newest_record_unread", boot=self.boot, work=work,
                                    detail=str(exc))
                return True
            self._unread = False
            if record is not None and record.get("boot") == self.boot:
                self._claimed = True
                return True
            if record is not None and (self._claimed or not self._earlier(record)):
                return self._stand_down(work, record)
            # No record (removed by hand), or the start's write failed and the record is of
            # a front server started before this one: written now, if nobody writes first.
            condition = {"if_absent": True} if marker is None else {"if_marker": marker}
            try:
                write_record(self._bucket, NAME, KIND, self._record(), **condition)
            except (ConditionFailed, BucketUnavailable):
                return True             # read again before the next round
            self._claimed = True
            return True

    def _earlier(self, record):
        """Whether `record` is of a front server that started before this one."""
        started = record.get("started_at")
        return isinstance(started, str) and started < self.started_at

    def _stand_down(self, work, record):
        """Caller holds the lock. Gives False."""
        self._stood_down = True
        actions, self._actions = self._actions, []
        self._log.write("front_server_stood_down", boot=self.boot, started_at=self.started_at,
                        newer_boot=record.get("boot"), newer_started_at=record.get("started_at"),
                        work=work)
        for action in actions:
            action()
        return False
