"""Only the newest front server does background work (README-details.md, "Two front servers
at once"; docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").

At Railway a deploy starts the new front server while the old one serves, and the old one is
told to stop only after the new one serves; both then live on one set of buckets for up to the
draining time. The record `NAME` in the state bucket names the front server at work: its own
mark (`boot`, made at random for the process), the moment it claimed the work, its version,
and `round`, the number of the round at which it last wrote it.

- **Claimed only once Railway gives it traffic.** The running server arms its `Newest` at
  its start (`arm`): until it claims, it does no background work and reads nothing. It
  claims (`claim`, line `front_server_newest`) at its first request that is not a health
  check, before that request is handled, or once its health route has answered success
  (`traffic`), never at the start of the process: a new front server whose health check
  never passes, or that dies before Railway gives it traffic, never silences the old one.
- **Read before each round.** Before each round of background work (a new following of a
  slice job, collecting at start, gathering the slice service's lines, the sweep) a front
  server at work reads the record (`may_work`). One that finds another's mark there
  **stands down**: it runs every action given to `on_stand_down` (the relay told), writes
  `front_server_stood_down`, does no more background work, and goes on answering requests.
- **Refreshed each round, taken up again when stale.** Its own round (`round`, every
  `every_s` seconds, the gathering's interval, on a thread `start` begins) writes the record
  again with the next `round` under the marker it read. A front server stood down reads the
  record at each of its own rounds; found unchanged at `STALE_ROUNDS` rounds in a row, the
  front server named there has stopped writing it (it died, or never got its traffic after
  all): this one writes its own record under the stale one's marker, so that of two taking
  it up at once only one does, writes `front_server_took_up`, runs every action given to
  `on_take_up` (the background work started again, the relay told) and works again. A
  record with no `round` is a previous release's, which never refreshes it: never stale.
- **An application that is never armed nor claimed** (a test that builds one) reads nothing
  and does every piece of background work it is asked to.
- **A claim whose write failed** (`newest_record_unwritten`) tries again before each round,
  only over no record or one whose `started_at` is not later than its own, so that a front
  server that failed to write its claim never takes the place of one that claimed after it.
- **A state bucket that does not answer** leaves the front server working as it was, said once
  (`newest_record_unread`) until it answers again: each piece of background work is harmless
  done twice for a round, as the design requires. A refresh that cannot be written is said
  once (`newest_record_unrefreshed`) until one is.
- **A record this front server cannot read** (a newer format) was written by a newer front
  server: it stands down, and never takes such a record up.
- **Halted at the stop** (`halt`): it claims nothing more and takes nothing up again.
- **Its stop marked** (`mark_stopped`, called once the drain is over): `stopped_at` written
  in its record, under the marker it read, only while the record is still its own, so a
  front server stood down never writes over the newer one's. Every record of this release
  carries `stops_marked`, so that a reader can tell a record of a release that marks its
  stops from one of before, which never does.
- **A holder that died is said** (`front_server_restarted`, the Sentry design's details,
  "Front server restarted without a stop"): at the claim, the record it replaces is read
  first, and at a take-up the stale one is in hand; one that carries `stops_marked`, no
  `stopped_at`, and a `refreshed_at` at least `STALE_ROUNDS` rounds old was left by a front
  server that died without its stop. Its times are written in Pacific as the error's title
  needs them. A record without `stops_marked` (today's release, before this one) is never
  judged.
"""

import secrets
import threading
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .buckets import BucketUnavailable, ConditionFailed, NotFound
from .every import Every
from .log import utc_milliseconds
from .records import UnreadableRecord, read_record, write_record

PACIFIC = ZoneInfo("America/Los_Angeles")

#: The record of the newest front server, in the state bucket.
NAME = "front-servers/newest.json"
KIND = "newest_front_server"
#: The rounds in a row at which a front server stood down must find the record unchanged
#: before it takes the work up again (*proposed*): at the gathering's 5 s, 30 s without a
#: refresh, six of the newest's rounds missed, far more than one slow write of the state
#: bucket, and well inside the old front server's draining time of 45 s.
STALE_ROUNDS = 6
#: The seconds between two rounds, unless given: the gathering's interval (LOG_GATHER_S).
ROUND_S = 5


class Always:
    """For a part built without a front server's record (a test's own): always at work."""

    stood_down = False
    working = True

    @staticmethod
    def may_work(_work):
        return True


ALWAYS = Always()


class Newest:
    def __init__(self, *, bucket, clock, log, version=None, boot=None, every_s=ROUND_S):
        self._bucket = bucket
        self._clock = clock
        self._log = log
        self._version = version
        #: This process's mark, written in the record.
        self.boot = boot or secrets.token_hex(8)
        self.started_at = None
        # None: never claimed; False: the claim's write failed; True: written.
        self._claimed = None
        #: Armed by the running server: no work until the claim.
        self._waiting = False
        self._halted = False
        self._stood_down = False
        self._unread = False
        self._unrefreshed = False
        #: The number written in the record at this front server's last write of it.
        self._round = 0
        #: Stood down: (boot, round) of the record last read, and the rounds in a row it
        #: has been found the same since.
        self._seen = None
        self._unchanged = 0
        self._lock = threading.Lock()
        self._down_actions = []
        self._up_actions = []
        self.loop = Every(clock, every_s, self.round, log, "newest")

    @property
    def stood_down(self):
        return self._stood_down

    @property
    def working(self):
        """Whether this process has claimed the background work and is not stood down."""
        return self._claimed is not None and not self._stood_down

    def on_stand_down(self, action):
        """Run `action()` each time this front server stands down."""
        self._down_actions.append(action)

    def on_take_up(self, action):
        """Run `action()` each time this front server takes up the work: at its claim, and
        when it takes the work up again after standing down."""
        self._up_actions.append(action)

    def _record(self):
        return {"boot": self.boot, "started_at": self.started_at, "version": self._version,
                "round": self._round,
                "refreshed_at": utc_milliseconds(self._clock.now()), "stops_marked": True}

    # The running server's.

    def arm(self):
        """At the running server's start: no background work until `claim`."""
        with self._lock:
            self._waiting = True

    def start(self):
        """Begin this front server's own rounds."""
        self.loop.start()

    def halt(self):
        """At the stop: claim nothing more, take nothing up again, end the rounds."""
        with self._lock:
            self._halted = True
            self._waiting = False
        self.loop.halt()

    def stop(self, bound_s=None):
        """Halt, and wait for the rounds' thread to end, at most `bound_s` on the clock:
        whether it ended."""
        self.halt()
        return self.loop.stop(bound_s)

    def traffic(self):
        """Railway gives this front server traffic (a request that is not a health check, or
        a health check answered success): it claims, once, if armed."""
        if self._waiting:
            self.claim()

    def claim(self):
        """Write the record, this front server now the newest. Gives whether it was
        written. Refused once halted."""
        with self._lock:
            if self._halted:
                return False
            self._waiting = False
            self.started_at = utc_milliseconds(self._clock.now())
            self._judge(self._replaced())
            try:
                write_record(self._bucket, NAME, KIND, self._record())
            except BucketUnavailable as exc:
                self._claimed = False
                self._log.write("newest_record_unwritten", boot=self.boot, detail=str(exc))
                self._take_up()
                return False
            self._claimed = True
            self._log.write("front_server_newest", boot=self.boot, started_at=self.started_at)
            self._take_up()
        return True

    # Before each round of background work.

    def may_work(self, work):
        """Whether this front server is still the newest, read from the state bucket: before
        each round of background work (`work` names it, for the line). False before its claim
        and while stood down."""
        with self._lock:
            return self._check(work)[0]

    def _check(self, work):
        """Caller holds the lock. (may work, the record's marker when the record is this
        front server's)."""
        if self._stood_down or self._waiting:
            return False, None
        if self._claimed is None:
            return True, None
        try:
            record, marker = read_record(self._bucket, NAME, KIND, self._log)
        except NotFound:
            record, marker = None, None
        except UnreadableRecord:
            newer = {"boot": None, "started_at": None}
            return self._stand_down(work, newer), None
        except BucketUnavailable as exc:
            if not self._unread:
                self._unread = True
                self._log.write("newest_record_unread", boot=self.boot, work=work,
                                detail=str(exc))
            return True, None
        self._unread = False
        if record is not None and record.get("boot") == self.boot:
            self._claimed = True
            return True, marker
        if record is not None and (self._claimed or not self._earlier(record)):
            return self._stand_down(work, record), None
        # No record (removed by hand), or the claim's write failed and the record is of a
        # front server that claimed before this one: written now, if nobody writes first.
        condition = {"if_absent": True} if marker is None else {"if_marker": marker}
        try:
            marker = write_record(self._bucket, NAME, KIND, self._record(), **condition)
        except (ConditionFailed, BucketUnavailable):
            return True, None           # read again before the next round
        self._claimed = True
        return True, marker

    def _earlier(self, record):
        """Whether `record` is of a front server that claimed before this one."""
        started = record.get("started_at")
        return isinstance(started, str) and started < self.started_at

    def _stand_down(self, work, record):
        """Caller holds the lock. Gives False."""
        self._stood_down = True
        self._seen = _seen(record)
        self._unchanged = 0
        self._log.write("front_server_stood_down", boot=self.boot, started_at=self.started_at,
                        newer_boot=record.get("boot"), newer_started_at=record.get("started_at"),
                        work=work)
        for action in self._down_actions:
            action()
        return False

    def _take_up(self):
        """Caller holds the lock."""
        for action in self._up_actions:
            action()

    # This front server's own round.

    def round(self):
        """One round: the record refreshed by the front server at work, or read by one stood
        down, which takes the work up again once it is stale."""
        with self._lock:
            if self._halted or self._waiting or self._claimed is None:
                return
            if self._stood_down:
                self._watch()
                return
            works, marker = self._check("refresh")
            if works and marker is not None:
                self._refresh(marker)

    def _refresh(self, marker):
        """Caller holds the lock."""
        self._round += 1
        try:
            write_record(self._bucket, NAME, KIND, self._record(), if_marker=marker)
        except ConditionFailed:
            return                      # another wrote it: the next read says who
        except BucketUnavailable as exc:
            if not self._unrefreshed:
                self._unrefreshed = True
                self._log.write("newest_record_unrefreshed", boot=self.boot, detail=str(exc))
            return
        self._unrefreshed = False

    def _watch(self):
        """Caller holds the lock; this front server is stood down."""
        try:
            record, marker = read_record(self._bucket, NAME, KIND, self._log)
        except NotFound:
            record, marker = None, None
        except UnreadableRecord:
            self._seen, self._unchanged = None, 0         # a newer release's: never stale
            return
        except BucketUnavailable:
            return                                        # read again next round
        if record is not None and record.get("boot") != self.boot:
            seen = _seen(record)
            if seen is None or seen != self._seen:       # moved, or never refreshed
                self._seen, self._unchanged = seen, 0
                return
            self._unchanged += 1
            if self._unchanged < STALE_ROUNDS:
                return
        # No record, its own, or another's not written for STALE_ROUNDS rounds: taken up, if
        # nobody writes it first.
        self._round += 1
        condition = {"if_absent": True} if marker is None else {"if_marker": marker}
        try:
            write_record(self._bucket, NAME, KIND, self._record(), **condition)
        except ConditionFailed:
            self._seen, self._unchanged = None, 0
            return
        except BucketUnavailable:
            return
        self._stood_down = False
        self._claimed = True
        self._seen, self._unchanged = None, 0
        stale = record or {}
        self._log.write("front_server_took_up", boot=self.boot, stale_boot=stale.get("boot"),
                        stale_round=stale.get("round"), rounds=STALE_ROUNDS)
        if stale.get("boot") != self.boot:
            self._judge(record)
        self._take_up()

    # Whether the holder before stopped, and this one's own stop.

    def _replaced(self):
        """Caller holds the lock. The record a claim is about to replace, or None when there
        is none, it cannot be read, or the state bucket does not answer (no verdict then)."""
        try:
            record, _marker = read_record(self._bucket, NAME, KIND, self._log)
        except (NotFound, UnreadableRecord, BucketUnavailable):
            return None
        return record

    def _judge(self, record):
        """Caller holds the lock. `front_server_restarted` when `record`, being replaced, was
        left by a front server of a release that marks its stops which neither stopped nor
        refreshed it for `STALE_ROUNDS` rounds."""
        if not isinstance(record, dict) or record.get("stops_marked") is not True \
                or record.get("stopped_at") is not None or record.get("boot") == self.boot:
            return
        refreshed = _moment_of(record.get("refreshed_at"))
        now = self._clock.now()
        if refreshed is None or now - refreshed < STALE_ROUNDS * self.loop.seconds:
            return
        refreshed_text, seen_text = pacific_span(refreshed, now)
        self._log.write("front_server_restarted", stale_boot=record.get("boot"),
                        refreshed_at=refreshed_text, seen_at=seen_text,
                        stale_version=record.get("version"))

    def mark_stopped(self):
        """At the end of the drain: `stopped_at` written in the record, under the marker
        read, only while the record is still this front server's. Nothing when it never
        claimed, was stood down by a newer one, or the state bucket does not answer (a holder
        whose stop cannot be marked is then taken for one that died: one error, stated)."""
        with self._lock:
            if self._claimed is None:
                return
            try:
                record, marker = read_record(self._bucket, NAME, KIND, self._log)
            except (NotFound, UnreadableRecord, BucketUnavailable):
                return
            if record.get("boot") != self.boot:
                return
            stopped = {key: value for key, value in record.items() if key != "format"}
            stopped["stopped_at"] = utc_milliseconds(self._clock.now())
            stopped["stops_marked"] = True
            try:
                write_record(self._bucket, NAME, KIND, stopped, if_marker=marker)
            except (ConditionFailed, BucketUnavailable):
                return


def _moment_of(text):
    """The seconds of a record's UTC moment (`utc_milliseconds`'s form), or None."""
    if not isinstance(text, str):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def pacific_span(start, end):
    """Two moments as the restart's title shows them, in Pacific: the first with its day
    (`Fri 11-27 11:14`), the second as `HH:MM` when it falls on the same day, else with its
    own."""
    first = datetime.fromtimestamp(start, timezone.utc).astimezone(PACIFIC)
    second = datetime.fromtimestamp(end, timezone.utc).astimezone(PACIFIC)
    with_day = "%a %m-%d %H:%M"
    return (first.strftime(with_day),
            second.strftime("%H:%M" if second.date() == first.date() else with_day))


def _seen(record):
    """What a front server stood down compares from round to round: the record's mark and
    round; None for a record with no round (a previous release's, never stale)."""
    number = record.get("round")
    if not isinstance(number, int) or isinstance(number, bool):
        return None
    return (record.get("boot"), number)
