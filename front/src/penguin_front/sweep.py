"""The sweep of the sliced files (README-details.md, "Two hours, the sweep, and the
backstop").

Once at start and then every `SWEEP_INTERVAL_S` on the front server's clock, the sweep lists
`sliced/` through the bucket interface, reads each record, and:

- deletes a sliced file that is due, turning its record `expired` (`sliced.expire`, the
  line `sliced_file_expired` with `by` `sweep`), so that a file nobody asks for again is
  still gone on time; a file somebody asks for is refused exactly on time by the request.
  From phase 5 a file its slice's two hours make due is first asked of the relay
  (`keeping.Keeping.use`): one a print still uses is kept, and one printed since is due two
  hours after its last print ended;
- deletes a record `expired` for longer than `EXPIRED_RECORD_KEPT_S`, a `submitted` one
  older than `SUBMITTED_RECORD_KEPT_S` (its slice job never ended `done` and can no longer
  be known), a `failed` one older than `FAILED_RECORD_KEPT_S` from its slice's end, and a
  `lost` one older than `LOST_RECORD_KEPT_S` from its loss, each
  with any sliced file beside it (a front server stopped between storing the file and
  writing its `stored` record leaves the file beside the `submitted` record), with the line
  `sliced_record_deleted` (`state`, `age_s`);
- deletes a sliced file that has no record two hours after it was stored (its `submitted`
  record was never written, or a following started by asking found none), with the line
  `sliced_file_deleted`.

Each sweep, the one at start included, first removes from the state bucket and the log bucket
the temporary files of writes abandoned `ABANDONED_WRITE_S` ago or more (a front server
stopped or killed while it stored a sliced file or wrote a log file), with the line
`abandoned_writes_removed` (`bucket`, `count`, `bytes`, `names`), or `abandoned_writes_failed`.
With `keep_log_within` (a log bucket that is a folder, on one machine), it then holds the log
folder to its ninety days and size (`log_retention.trim`).

A slice job the front server follows is left alone: its storing may be under way. A record
this front server cannot read (a newer format) is left alone, as is any name the front server
does not make. A failure on one file, whether the bucket refuses or the record has a field
missing or malformed, writes `sweep_item_failed` (with the record's group once the record is
read, else none: a sweep has no current group) and the sweep goes on; a malformed record and
its file are left as they are, and fail again at every sweep; a
listing that fails writes `sweep_failed`. Each sweep ends with the line `sweep` and its
counts.

**Its run lines** (the Sentry design's details, "Long work"): each sweep a front server at
work begins writes `sweep_started` with its run id (12 lowercase hexadecimal digits), then
`sweep_progress` (`run`, `elapsed_s`, `checked` so far) each time another `SWEEP_PROGRESS_S`
of its run have passed, judged between two items, and ends with `sweep` carrying `run`,
`duration_s` and the counts of the `counts` callable beside its own, or `sweep_failed`
carrying `run` and `duration_s`; `sweep_item_failed` names the run too. A sweep that runs
past half its interval writes one early warning `run-slow` in that run. The last finish
(`last_outcome`: `ok` or `failed`, and its moment) is kept for the failure check.
"""

import secrets

from . import log_retention, sliced
from .buckets import BucketUnavailable
from .every import Every
from .keeping import Keeping
from .newest import ALWAYS

#: How often the sweep runs (*proposed*): it bounds only how long past its two hours an
#: unasked-for sliced file can exist.
SWEEP_INTERVAL_S = 600
#: How old a write's temporary file must be for the sweep to take it as abandoned (a process
#: ended in the middle of the write): ten minutes, far longer than writing the largest
#: sliced file takes, so a write under way is never removed, and short beside the two hours
#: a sliced file may be kept.
ABANDONED_WRITE_S = 600
#: How often a sweep in progress writes its progress line.
SWEEP_PROGRESS_S = 60
#: The share of its interval past which a sweep in progress warns `run-slow`.
RUN_SLOW_SHARE = 0.5

_RECORD = ".json"
_FILE = ".gcode.3mf"


class Sweeper:
    def __init__(self, *, clock, bucket, follower, log, log_bucket=None,
                 interval_s=SWEEP_INTERVAL_S, keeping=None, keep_log_within=False,
                 newest=ALWAYS, counts=dict):
        #: Asked before each sweep whether this front server is still the newest.
        self._newest = newest
        #: Gives more counts for the `sweep` line, beside the sweep's own (the Sentry sender's,
        #: `ctx["sentry_counts"]`); by default none. It must not raise.
        self._counts = counts
        self._clock = clock
        self._bucket = bucket
        self._follower = follower
        self._log = log
        #: The relay's word on a sliced file's prints (from phase 5); without one, none.
        self._keeping = keeping if keeping is not None else Keeping(None, None, log)
        #: The buckets whose abandoned writes each sweep removes, by the name its line gives.
        self._buckets = {"state": bucket}
        if log_bucket is not None:
            self._buckets["log"] = log_bucket
        #: The log bucket held to its ninety days and size by each sweep: a folder's only,
        #: since a hosted bucket's own rule removes its old files.
        self._log_to_trim = log_bucket if keep_log_within else None
        self._interval_s = interval_s
        #: How the last sweep ended, `ok` or `failed`, and its moment; None before the first.
        self.last_outcome = None
        self.every = Every(clock, interval_s, self.sweep, log, "sweep")

    def start(self):
        self.every.start()

    def halt(self):
        """Sweep no more (the front server asked to stop); returns at once."""
        self.every.halt()

    def stop(self, bound_s=None):
        """Sweep no more and wait for a sweep in progress, at most `bound_s` on the clock
        (`Every.stop`): whether it ended."""
        return self.every.stop(bound_s)

    def sweep(self):
        """One sweep; gives its counts, or None when the listing failed or a newer front
        server sweeps."""
        if not self._newest.may_work("sweep"):
            return None
        now = self._clock.now()
        run = _Run(secrets.token_hex(6), now, self._clock, self._log, self._interval_s)
        self._log.write("sweep_started", run=run.id)
        self._remove_abandoned(now)
        if self._log_to_trim is not None:
            log_retention.trim(self._log_to_trim, now, log_retention.LOG_KEEP_DAYS,
                               log_retention.LOG_KEEP_BYTES, self._log)
        try:
            entries = self._bucket.list(sliced.PREFIX)
        except BucketUnavailable as exc:
            self._log.write("sweep_failed", why=str(exc), run=run.id,
                            duration_s=run.elapsed())
            self.last_outcome = ("failed", self._clock.now())
            return None
        records, files = {}, {}
        for entry in entries:
            parts = entry.name[len(sliced.PREFIX):].split("/")
            if len(parts) != 2:
                continue
            user_key, leaf = parts
            for suffix, found in ((_RECORD, records), (_FILE, files)):
                if leaf.endswith(suffix) and len(leaf) > len(suffix):
                    found[(user_key, leaf[:-len(suffix)])] = entry
        followed = self._follower.followed()
        counts = {"checked": 0, "files_expired": 0, "records_deleted": 0, "files_deleted": 0,
                  "failed": 0}
        for (user_key, job) in sorted(set(records) | set(files)):
            run.between_items(counts["checked"])
            if job in followed:
                continue
            counts["checked"] += 1
            seen = {}  # the record's group, once the record is read
            try:
                if (user_key, job) in records:
                    outcome = self._record(user_key, job, now, seen)
                else:
                    outcome = self._lone_file(user_key, job, files[(user_key, job)], now)
            except BucketUnavailable as exc:
                counts["failed"] += 1
                self._log.write("sweep_item_failed", user_key=user_key,
                                group=seen.get("group"), slice=job, why=str(exc),
                                run=run.id)
                continue
            except (KeyError, ValueError, TypeError) as exc:
                # A record of a readable format with a field missing or malformed: it is
                # left as it is, and written at every sweep until somebody looks.
                counts["failed"] += 1
                self._log.write("sweep_item_failed", user_key=user_key,
                                group=seen.get("group"), slice=job,
                                why=f"the record is malformed: {type(exc).__name__}: {exc}",
                                run=run.id)
                continue
            if outcome is not None:
                counts[outcome] += 1
        run.between_items(counts["checked"])
        self._log.write("sweep", **{**self._counts(), **counts, "run": run.id,
                                    "duration_s": run.elapsed()})
        self.last_outcome = ("ok", self._clock.now())
        return counts

    def _remove_abandoned(self, now):
        """Remove each bucket's writes abandoned `ABANDONED_WRITE_S` ago or more, with one
        line for each bucket that held any; a bucket that fails writes its own line."""
        for name, bucket in self._buckets.items():
            try:
                removed = bucket.remove_abandoned(now - ABANDONED_WRITE_S)
            except BucketUnavailable as exc:
                self._log.write("abandoned_writes_failed", bucket=name, why=str(exc))
                continue
            if removed:
                self._log.write("abandoned_writes_removed", bucket=name, count=len(removed),
                                bytes=sum(size for _name, size in removed),
                                names=[n for n, _size in removed][:20])

    def _record(self, user_key, job, now, seen):
        record = sliced.read(self._bucket, user_key, job, self._log)
        state = record.get("state") if record is not None else None
        seen["group"] = record.get("group") if record is not None else None
        if state == "stored":
            # The relay is asked only of a file its slice's two hours would make due: a print
            # can only keep a file longer.
            if not sliced.due(record, now):
                return None
            use = self._keeping.use(record)
            if sliced.due(record, now, use):
                sliced.expire(self._bucket, user_key, record, now, self._log, by="sweep",
                              why="due", use=use)
                return "files_expired"
            return None
        since = {"expired": ("expired_at", sliced.EXPIRED_RECORD_KEPT_S),
                 "submitted": ("submitted_at", sliced.SUBMITTED_RECORD_KEPT_S),
                 "failed": ("slice_ended_at", sliced.FAILED_RECORD_KEPT_S),
                 "lost": ("lost_at", sliced.LOST_RECORD_KEPT_S)}.get(state)
        if since is None:
            return None
        field, kept_s = since
        age = now - sliced.moment_of(record[field])
        if age < kept_s:
            return None
        self._bucket.delete(sliced.file_name(user_key, job))
        self._bucket.delete(sliced.record_name(user_key, job))
        self._log.write("sliced_record_deleted", user_key=user_key, group=record.get("group"),
                        slice=job, state=state, age_s=int(age))
        return "records_deleted"

    def _lone_file(self, user_key, job, entry, now):
        if now - entry.stored_at < sliced.SLICED_FILE_KEPT_S:
            return None
        self._bucket.delete(entry.name)
        self._log.write("sliced_file_deleted", user_key=user_key, slice=job,
                        why="no record", size_bytes=entry.size)
        return "files_deleted"


class _Run:
    """One sweep's run: its id, its start, and what it writes between two items (its progress
    each `SWEEP_PROGRESS_S`, and `run-slow` once past half the interval)."""

    def __init__(self, run_id, started, clock, log, interval_s):
        self.id = run_id
        self._started = started
        self._clock = clock
        self._log = log
        self._interval_s = interval_s
        self._next_progress = SWEEP_PROGRESS_S
        self._warned = False

    def elapsed(self):
        """The seconds since the start, whole."""
        return round(self._clock.now() - self._started)

    def between_items(self, checked):
        elapsed = self._clock.now() - self._started
        if elapsed >= self._next_progress:
            self._log.write("sweep_progress", run=self.id, elapsed_s=round(elapsed),
                            checked=checked)
            while self._next_progress <= elapsed:
                self._next_progress += SWEEP_PROGRESS_S
        if not self._warned and elapsed >= RUN_SLOW_SHARE * self._interval_s:
            self._warned = True
            self._log.write("early_warning", warning="run-slow", subject="sweep", run=self.id,
                            share=round(elapsed / self._interval_s, 3),
                            limit=self._interval_s, duration_s=round(elapsed))
