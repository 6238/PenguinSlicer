"""Following every slice job, and storing its sliced file and summary (README-details.md,
"Following slice jobs and storing sliced files"; the guide's "The front server follows every
slice job itself").

The front server follows every unfinished slice job itself, page or no page: for each it
holds the slice service's progress stream (`GET /slices/<job>/events`, with the slice job's
user key), on a thread of its own. Every page following that slice job is fed from that one
stream (`subscribe`), so three pages on one slice job cost the slice service one connection.

- **Each report once.** A report whose `sequence` has already been passed on is dropped (the
  slice service repeats its latest report every 15 seconds on a quiet stream).
- **A stream that closes** before a final report, or a slice service that does not answer,
  is tried again after the retry policy's growing waits (retrying.py: 1 s, times 1.414, to
  60 s, for as long as the front server runs), on the front server's clock; the waits start
  afresh only when a stream passes on a new report, never merely by opening. A slice service
  that answers the slice job unknown ends the following: the pages' streams are closed with
  no final report.
- **When a slice ends `done`**, that report is held back from every page while the front
  server fetches the summary and the sliced file, writes the file and then its record in the
  state bucket, and tells the slice service they are stored (`DELETE /slices/<job>/file`);
  only then does every page get the `done` report, carrying `sliced_file`. A step that fails
  (the slice service not answering, the file cut partway, the state bucket not answering) is
  tried again after the same growing waits, from that step: no record is written before its
  file, and the slice service is never told before the record is written.
- **Over `max_file_bytes`** (`Content-Length`, or the bytes counted as they pass, in case it
  lies) the sliced file is not stored: the record is written `failed`, the slice service is
  then still told to delete its copy, and pages get the `done` report as `failed`, with the
  same `sequence` and the error `front.sliced_file_too_large`.
- **A sliced file gone** from the slice service before it was stored (`slice.file_gone`)
  ends the following after writing the record `lost`, which every later ask answers as an
  unknown slice job, so that the page slices again. The write is conditional on the record
  read just before it: a `stored` or `failed` record, written by another front server alive
  at the same time, is never replaced, and its final report is what the pages get.

Each change of a slice job's state or stage, each wait, each storing and each end writes one
log line, with the user key, the current group and the slice job.

For Sentry (the Sentry design's details): a slice service answering the slice job unknown
before any final report is a **slice job lost** with its slice service process (`_lost`: the
mark `sliced/sentry/lost/<job>.json` written with `if_absent`, then `slice_job_lost`, once for
each slice job whatever the front servers); answered unknown after a final `done`, it is the
sliced file that is lost, handled as `slice.file_gone`. A following a submission started
writes **the accepted line** first (`_accept`). The retries of the steps the state bucket
refused count toward the early warning `store-retrying` (early_warnings.py).
"""

import hashlib
import json
import threading
import traceback
from dataclasses import dataclass, field

import httpx

from . import sliced
from .buckets import CHUNK_BYTES, BucketUnavailable, ConditionFailed, NotFound
from .early_warnings import StoreRetries
from .errors import error_report, frames_of
from .keeping import NO_USE, Keeping
from .newest import ALWAYS
from .records import UnreadableRecord, read_record, write_record
from .retrying import Waits
from .slice_client import SliceUnreachable, json_object, log_header, slice_report, user_key_header

FINAL_STATES = ("done", "failed", "cancelled")
#: Where the mark of a lost slice job is kept in the state bucket: three segments under
#: `sliced/`, so that the sweep, which takes only `sliced/<user key>/<leaf>`, never reads one,
#: and the lifecycle rule on `sliced/` removes it.
LOST_MARKS = "sliced/sentry/lost/"


def lost_mark_name(job):
    return f"{LOST_MARKS}{job}.json"
#: How many times a `lost` record's conditional write is tried within one step when the
#: record keeps changing under it (*proposed*); then the step is tried again after a wait.
LOST_WRITE_TRIES = 3
#: The steps of storing that the state bucket refused, whose retries count toward the early
#: warning `store-retrying` (early_warnings.py).
BUCKET_STEPS = ("reading the record", "storing the sliced file", "writing the record")

class _Ended(Exception):
    """The following of a slice job ends here, with no final report for the pages."""


class _Again(Exception):
    """A step of storing failed and is tried again after a wait."""

    def __init__(self, step, why):
        super().__init__(f"{step}: {why}")
        self.step = step
        self.why = why


class _TooLarge(Exception):
    def __init__(self, count):
        super().__init__(count)
        self.count = count


@dataclass
class _Followed:
    user_key: str
    job: str
    group: str | None
    #: The highest `sequence` of the slice service's reports passed on.
    last_sequence: int = 0
    #: The latest report as pages see it.
    latest: dict | None = None
    subscribers: list = field(default_factory=list)
    closed: bool = False
    #: When the `done` report first reached this following, kept across a fault while
    #: storing so that the `done` handled again keeps the moment the slice ended.
    ended_at: str | None = None
    #: The plate's one-line description, from the submission or its `submitted` record.
    description: str | None = None
    #: When the following began, and when it first heard the slice job past `queued`, on the
    #: front server's clock: a lost slice job's times, as far as the following knows them.
    started_at: float | None = None
    running_at: float | None = None
    #: Whether a final `done` reached this following: a loss after it is the sliced file's.
    done_seen: bool = False
    #: Given only by a submission (slices.py): the accepted line's fields and a callable
    #: giving (the profile's name, how many profiles match), called on this thread.
    accepted: dict | None = None


@dataclass
class _Storing:
    """How far the storing of one slice job's sliced file has got."""

    done: dict
    checked: bool = False
    #: A `stored` or `failed` record found by the check, written before this storing began.
    found: dict | None = None
    summary: dict | None = None
    file_stored: bool = False
    size_bytes: int | None = None
    #: The SHA-256 of the sliced file's bytes, counted as they passed to the state bucket.
    sha256: str | None = None
    too_large: int | None = None
    #: The record once written, False before.
    recorded: dict | bool = False


class Subscription:
    """A page's place on a followed slice job: `latest`, the latest report as pages see it
    when the page subscribed (None before the first), and `cancel()`."""

    def __init__(self, latest, cancel):
        self.latest = latest
        self.cancel = cancel


class Follower:
    def __init__(self, *, clock, slice_client, bucket, log,
                 max_file_bytes=sliced.MAX_SLICED_FILE_BYTES, keeping=None, newest=ALWAYS):
        #: The relay's word on a stored sliced file's prints, for its details (phase 5).
        self._keeping = keeping if keeping is not None else Keeping(None, None, log)
        #: Asked before each new following whether this front server is still the newest.
        self._newest = newest
        self._clock = clock
        self._slice = slice_client
        self._bucket = bucket
        self._log = log
        self._max_file_bytes = max_file_bytes
        #: The retries of the state bucket while storing, for the early warning.
        self._store_retries = StoreRetries(clock, log)
        self._lock = threading.Lock()
        self._jobs = {}
        #: The followings' threads still running: each removes itself as it ends, so the set
        #: does not grow for the life of the process.
        self._threads = set()
        self._stopping = threading.Event()
        #: Set by `halt` (and `stop`): no new following starts.
        self._halted = threading.Event()
        #: The followings storing a sliced file now, and an event set while there are none.
        self._storing = 0
        self._none_storing = threading.Event()
        self._none_storing.set()
        #: Told the number of slice jobs followed whenever it changes, so that the web
        #: server can count the followings' threads among its own (`server.serve`).
        self.on_count = None
        self._count_lock = threading.Lock()

    # What the rest of the front server asks of it.

    def follow(self, user_key, job, group, *, ended_at=None, description=None, accepted=None):
        """Follow `job` of `user_key`, noting `group` beside it, unless it is followed
        already. `ended_at`, for a slice job that has already ended (collecting at start),
        is when the slice service says it ended, from which the two hours count; otherwise
        they count from when the following hears that it is done. `description`, the plate's
        one-line description written at the submission, goes into the stored record; without
        one, the `submitted` record's is taken when the sliced file is stored. Gives whether
        a following started now: never once this front server has stopped being the newest
        (`newest.Newest`), which it reads before each new following. `accepted`, given only by
        a submission, makes the following's thread write the accepted line first
        (`_accept`)."""
        if not self._note_followed(job, ended_at):
            return False
        if not self._newest.may_work("following"):
            return False
        with self._lock:
            if not self._note_followed_locked(job, ended_at):
                return False
            followed = _Followed(user_key, job, group, ended_at=ended_at,
                                 description=description, started_at=self._clock.now(),
                                 accepted=accepted)
            self._jobs[job] = followed
            thread = threading.Thread(target=self._run, args=(followed,),
                                      name=f"follow-{job}", daemon=True)
            self._threads.add(thread)
        thread.start()
        self._count_changed()
        return True

    def _note_followed(self, job, ended_at):
        with self._lock:
            return self._note_followed_locked(job, ended_at)

    def _note_followed_locked(self, job, ended_at):
        """Caller holds the lock. Whether a new following of `job` may start: not when it is
        followed already, or no following starts any more."""
        existing = self._jobs.get(job)
        if existing is not None and ended_at is not None:
            # Followed already, started by a page's asking with no end time: the slice
            # service's own end time (the collector's) is the one the record keeps, if it is
            # not yet written.
            existing.ended_at = ended_at
        return existing is None and not self._halted.is_set()

    def _count_changed(self):
        with self._count_lock:
            tell = self.on_count
            if tell is not None:
                with self._lock:
                    count = len(self._jobs)
                tell(count)

    def followed(self):
        """The slice jobs followed now, by id."""
        with self._lock:
            return set(self._jobs)

    def whose(self, job):
        """The user key `job` is followed for, or None when it is not followed."""
        with self._lock:
            followed = self._jobs.get(job)
            return followed.user_key if followed is not None else None

    def group_of(self, user_key, job):
        """(True, the group noted beside `job`) while it is followed for `user_key`;
        otherwise (False, None). For the log's gathering of the slice service's lines."""
        with self._lock:
            followed = self._jobs.get(job)
            if followed is None or followed.user_key != user_key:
                return False, None
            return True, followed.group

    def states(self):
        """The `state` of the latest report pages see of each slice job followed (None for
        one with no report yet), for the once-a-minute line on how full the server is."""
        with self._lock:
            return [(f.latest or {}).get("state") for f in self._jobs.values()]

    def subscribe(self, user_key, job, deliver):
        """Give every report pages are to see of `job` to `deliver(report)`, then
        `deliver(None)` when the following ends; None when `job` is not followed for
        `user_key`. `deliver` is called on the following's thread and must not block."""
        with self._lock:
            followed = self._jobs.get(job)
            if followed is None or followed.user_key != user_key:
                return None
            followed.subscribers.append(deliver)

            def cancel():
                with self._lock:
                    if deliver in followed.subscribers:
                        followed.subscribers.remove(deliver)

            return Subscription(followed.latest, cancel)

    def latest(self, user_key, job):
        """The latest report pages are to see of `job`, while it is followed for
        `user_key`; otherwise None."""
        with self._lock:
            followed = self._jobs.get(job)
            if followed is None or followed.user_key != user_key:
                return None
            return followed.latest

    def as_pages_see(self, user_key, job, report):
        """`report`, a report of the slice service's about `job`, as pages are to see it: a
        `done` report is held back until its sliced file is stored, and is then the stored
        `done` report with `sliced_file`; until then it is the latest report before it. While
        the slice job is followed, the following's latest report is what pages see of a
        `done` not found stored, a final one included (between its delivery and the
        following's end)."""
        latest = self.latest(user_key, job)
        if report.get("state") != "done":
            if latest is not None and latest.get("sequence", 0) > report.get("sequence", 0):
                return latest
            return report
        try:
            record = sliced.read(self._bucket, user_key, job, self._log)
        except BucketUnavailable:
            record = None
        if record is not None and record.get("state") in ("stored", "failed"):
            return self._final_report(record)
        if latest is not None:
            return latest
        return held_back(report)

    def stop(self):
        """Follow nothing more: every following ends at its next wait or when its stream
        next closes. A slice job is never touched; a front server started later follows it
        again."""
        self._halted.set()
        self._stopping.set()
        self._clock.wake()

    def halt(self):
        """Start no new following (the front server asked to stop); the followings in
        progress go on until `stop`."""
        self._halted.set()

    def finish_storing(self, bound_s):
        """After `stop`: wait, for at most `bound_s` on the front server's clock, until no
        following is storing a sliced file, so that a stop seldom cuts a write of the state
        bucket short (the sweep removes what one leaves). Gives whether none is."""
        if self._none_storing.is_set():
            return True
        return self._clock.sleep(bound_s, self._none_storing)

    def _storing_changed(self, by):
        with self._lock:
            self._storing += by
            if self._storing == 0:
                self._none_storing.set()
            else:
                self._none_storing.clear()
        self._clock.wake()

    def join(self):
        """Wait for every following's thread to end (after `stop`)."""
        with self._lock:
            threads = list(self._threads)
        for thread in threads:
            thread.join()

    # Following one slice job.

    def _run(self, followed):
        self._line("slice_followed", followed)
        waits = Waits()
        try:
            self._accept(followed)
            while True:
                try:
                    if self._read_stream(followed, waits):
                        return
                    why = "the stream closed before a final report"
                except _Ended:
                    return
                except _Again as exc:
                    why = str(exc)
                except (SliceUnreachable, httpx.TransportError) as exc:
                    why = f"{type(exc).__name__}: {exc}"
                except Exception as exc:  # a fault of the front server's: logged, tried again
                    why = f"{type(exc).__name__}: {exc}"
                    self._line("following_failed", followed,
                               trace="".join(traceback.format_exception(exc)),
                               **frames_of(exc))
                if self._stopping.is_set():
                    return
                wait = waits.take()
                self._line("slice_stream_reopening", followed, why=why, wait_s=wait)
                if self._sleep(wait):
                    return
        finally:
            self._close(followed)
            with self._lock:
                self._threads.discard(threading.current_thread())

    def _accept(self, followed):
        """The accepted line of a following a submission started, once, on this thread: the
        group's configuration is read here, never on the submit request. A fault finding the
        profile still writes the line, naming none."""
        if followed.accepted is None:
            return
        try:
            name, matching = followed.accepted["profile"]()
        except Exception as exc:  # a fault of the front server's: written, the line still comes
            name, matching = None, None
            self._line("following_failed", followed,
                       trace="".join(traceback.format_exception(exc)), **frames_of(exc))
        self._line("slice_accepted", followed, **followed.accepted["fields"],
                   profile_name=name, profiles_matching=matching)

    def _read_stream(self, followed, waits):
        """Read the slice job's progress stream once; True when the following has ended."""
        with self._slice.stream(f"/slices/{followed.job}/events",
                                self._headers(followed), again=True) as answer:
            if answer.status_code != 200:
                self._refused(followed, answer.status_code, answer.read(), "the stream")
            # The waits start afresh only when the stream brings a report past the last one
            # passed on (as the page's following does): a stream that opens and ends with
            # nothing new, or fails after opening, is a failure like any other.
            for report in reports_of(answer.iter_lines()):
                if self._stopping.is_set():
                    return True
                sequence = report.get("sequence")
                if not isinstance(sequence, int) or isinstance(sequence, bool):
                    raise ValueError(f"a progress report without a sequence: {report!r:.200}")
                if sequence <= followed.last_sequence:
                    continue
                followed.last_sequence = sequence
                if report.get("state") == "done":
                    try:
                        self._store(followed, report)
                    except Exception:
                        # A fault while storing: the stream opened again gives this `done`
                        # report again, which must then not be dropped as already passed on.
                        followed.last_sequence = sequence - 1
                        raise
                    return True
                # a new report passed on (a `done` whose storing failed is not one: it is
                # given again by the next stream)
                waits.reset()
                self._publish(followed, report)
                if report.get("state") in FINAL_STATES:
                    error = report.get("error")
                    self._line("slice_ended", followed, state=report["state"],
                               cancel_reason=report.get("cancel_reason"),
                               code=error.get("code") if isinstance(error, dict) else None)
                    return True
        return False

    def _refused(self, followed, status, body, what):
        """A failure answer of the slice service's about the slice job: unknown or its file
        gone ends the following; any other is tried again."""
        report = slice_report(body)
        code = report["code"] if report is not None else None
        if code == "slice.unknown_job":
            self._line("slice_unknown", followed, detail=f"{what}: answered {status} {code}")
            if not followed.done_seen:
                # Lost with its slice service process before any final report: said once
                # for each slice job (`_lost`). After a final `done` the slice service had
                # sent its own finish, and what is lost is the sliced file, as below.
                self._lost(followed)
                raise _Ended()
        if code in ("slice.file_gone", "slice.unknown_job"):
            # Gone without being stored, as far as this following knows: nothing can ever
            # finish it here. The `lost` record makes every later ask answer it unknown, so
            # the page slices again, and is written before the pages' streams close; a write
            # that fails is tried again from the start. But another front server alive at
            # the same time (a deploy) may have stored it and told the slice service, which
            # is why it is gone: a `stored` or `failed` record is never replaced by `lost`
            # (docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service"), and
            # its final report is what the pages get.
            found = self._write_lost(followed, f"{what}: answered {status} {code}")
            if found is not None:
                self._line("sliced_file_already_stored", followed, state=found.get("state"))
                self._publish(followed, self._final_report(found))
            raise _Ended()
        raise _Again(what, f"answered {status} {code or 'with no report of the slice service'}")

    # Storing the sliced file and its summary.

    def _store(self, followed, done):
        with self._lock:
            followed.done_seen = True
            if followed.ended_at is None:
                followed.ended_at = sliced.utc(self._clock.now())
        storing = _Storing(done)
        waits = Waits()
        self._storing_changed(+1)
        try:
            while True:
                try:
                    self._store_steps(followed, storing)
                    return
                except _Again as again:
                    wait = waits.take()
                    self._line("sliced_file_retry", followed, step=again.step, why=again.why,
                               wait_s=wait)
                    if again.step in BUCKET_STEPS:
                        self._store_retries.note(followed.job)
                    if self._sleep(wait):
                        return
        finally:
            self._store_retries.ended(followed.job)
            self._storing_changed(-1)

    def _store_steps(self, followed, storing):
        """Each step not yet done, in order; `_Again` from the step that failed."""
        job, user_key = followed.job, followed.user_key
        if not storing.checked:
            try:
                record = sliced.read(self._bucket, user_key, job, self._log)
            except BucketUnavailable as exc:
                raise _Again("reading the record", str(exc)) from None
            storing.checked = True
            if record is not None and record.get("state") in ("stored", "failed"):
                storing.found = record
            elif record is not None and isinstance(record.get("description"), str):
                with self._lock:
                    followed.description = followed.description or record["description"]
        if storing.found is not None:
            # Stored already, by this front server before a restart or an earlier one, which
            # may have stopped before its delete went out: the slice service is told again
            # (the delete is idempotent) before the pages get the record's final report.
            self._delete(followed)
            self._line("sliced_file_already_stored", followed,
                       state=storing.found.get("state"))
            self._publish(followed, self._final_report(storing.found))
            return
        if storing.summary is None:
            storing.summary = self._summary(followed)
        if not storing.file_stored and storing.too_large is None:
            self._fetch_file(followed, storing)
        if storing.too_large is not None:
            self._refuse_too_large(followed, storing)
            return
        if storing.recorded is False:
            fields = {"file": storing.summary.get("file") or f"{job}.gcode.3mf",
                      "size_bytes": storing.size_bytes, "summary": storing.summary,
                      "slice_ended_at": self._ended_at(followed),
                      "stored_at": sliced.utc(self._clock.now()), "report": storing.done,
                      "sha256": storing.sha256}
            if followed.description is not None:
                fields["description"] = followed.description
            storing.recorded = self._write(followed, "stored", fields)
        self._delete(followed)
        ended = sliced.moment_of(storing.recorded["slice_ended_at"])
        self._line("sliced_file_stored", followed, size_bytes=storing.size_bytes,
                   stored_after_s=int(self._clock.now() - ended))
        self._publish(followed, sliced.final_report(storing.recorded, self._clock.now()))

    def _final_report(self, record):
        """A record stored before now, as pages see it: a print may use it already."""
        use = self._keeping.use(record) if record.get("state") == "stored" else NO_USE
        return sliced.final_report(record, self._clock.now(), use)

    def _ended_at(self, followed):
        """When the slice ended, as the record is to keep it: the moment the `done` report
        first reached the following, or the slice service's own end time when the collector
        gave it since."""
        with self._lock:
            return followed.ended_at

    def _headers(self, followed):
        """Whose slice job it is, and whether its group's record is kept in full: a following
        is no request, so the client cannot tell."""
        return {**user_key_header(followed.user_key),
                **log_header(self._slice.in_full(followed.group))}

    def _summary(self, followed):
        path = f"/slices/{followed.job}/summary"
        try:
            raw = self._slice.send("GET", path, again=True,
                                   headers=self._headers(followed))
        except SliceUnreachable as exc:
            raise _Again("fetching the summary", str(exc)) from None
        if raw.status != 200:
            self._refused(followed, raw.status, raw.body, "fetching the summary")
        summary = json_object(raw.body)
        if summary is None:
            raise _Again("fetching the summary", "the summary is not a JSON object")
        return summary

    def _fetch_file(self, followed, storing):
        path = f"/slices/{followed.job}/file"
        try:
            with self._slice.stream(path, self._headers(followed),
                                    again=True) as answer:
                if answer.status_code != 200:
                    self._refused(followed, answer.status_code, answer.read(),
                                  "fetching the sliced file")
                stated = answer.headers.get("Content-Length", "")
                if stated.isdigit() and int(stated) > self._max_file_bytes:
                    storing.too_large = int(stated)
                    return
                counted = _Counted(answer.iter_raw(CHUNK_BYTES), self._max_file_bytes)
                self._bucket.put(sliced.file_name(followed.user_key, followed.job), counted)
        except _TooLarge as exc:
            storing.too_large = exc.count
            return
        except (SliceUnreachable, httpx.TransportError) as exc:
            raise _Again("fetching the sliced file", f"{type(exc).__name__}: {exc}") from None
        except BucketUnavailable as exc:
            raise _Again("storing the sliced file", str(exc)) from None
        storing.size_bytes = counted.count
        storing.sha256 = counted.sha256.hexdigest()
        storing.file_stored = True

    def _refuse_too_large(self, followed, storing):
        """Write the record `failed`, then tell the slice service to delete its copy: a front
        server stopped between the two leaves a `failed` record beside a copy the next one
        collects and deletes, never a done slice job with no copy and no record. A delete
        tried again does not write the record again."""
        limit = self._max_file_bytes
        if storing.recorded is False:
            failed = dict(storing.done, state="failed", error=error_report(
                "front.sliced_file_too_large",
                f"the sliced file is at least {storing.too_large:,} bytes, over the limit of "
                f"{limit:,}"))
            storing.recorded = self._write(followed, "failed", {
                "slice_ended_at": self._ended_at(followed), "report": failed})
        self._delete(followed)
        self._line("sliced_file_too_large", followed, size_bytes=storing.too_large,
                   limit_bytes=limit)
        self._publish(followed, storing.recorded["report"])

    def _write(self, followed, state, fields):
        """Write the slice job's record in `state`; gives the record written."""
        record = {"slice": followed.job, "group": followed.group, "state": state, **fields}
        try:
            write_record(self._bucket, sliced.record_name(followed.user_key, followed.job),
                         sliced.KIND, record)
        except BucketUnavailable as exc:
            raise _Again("writing the record", str(exc)) from None
        return record

    def _write_lost(self, followed, detail):
        """Write the slice job's record `lost`, only over no record or one that is neither
        `stored` nor `failed`: the write is conditional on what was read (absent, or its
        marker), and a write refused because the record changed meanwhile reads it again.
        Gives the `stored` or `failed` record found instead, or None once `lost` is written
        (or a record this front server cannot read is left as it is). A store that fails is
        `_Again`."""
        name = sliced.record_name(followed.user_key, followed.job)
        for _attempt in range(LOST_WRITE_TRIES):
            try:
                record, marker = read_record(self._bucket, name, sliced.KIND, self._log)
            except NotFound:
                record, marker = None, None
            except UnreadableRecord:
                # A newer front server's record: never written over by this one.
                self._line("sliced_file_lost", followed, detail=detail, recorded=False)
                return None
            except BucketUnavailable as exc:
                raise _Again("writing the record", str(exc)) from None
            if record is not None and record.get("state") in ("stored", "failed"):
                return record
            self._line("sliced_file_lost", followed, detail=detail)
            # Only the storing of a `done` asks for the summary or the file, so the moment the
            # slice ended is known.
            fields = {"slice": followed.job, "group": followed.group, "state": "lost",
                      "lost_at": sliced.utc(self._clock.now()),
                      "slice_ended_at": self._ended_at(followed)}
            condition = {"if_absent": True} if marker is None else {"if_marker": marker}
            try:
                write_record(self._bucket, name, sliced.KIND, fields, **condition)
            except ConditionFailed:
                continue
            except BucketUnavailable as exc:
                raise _Again("writing the record", str(exc)) from None
            return None
        raise _Again("writing the record", f"it changed {LOST_WRITE_TRIES} times while "
                                           "the lost record was written")

    def _lost(self, followed):
        """A slice job lost with its slice service process (the Sentry design's details,
        "Slice job lost"): its mark written with `if_absent` on this thread, then one
        `slice_job_lost` (`job`, `waited_s` and `duration_s` as far as this following knows,
        `marked`). A mark that exists already (another front server, or this one before a
        restart, met the loss first) says nothing; a state bucket that does not answer says
        it all the same, `marked` false: at most once for each front server alive."""
        now = self._clock.now()
        mark = json.dumps({"job": followed.job, "lost_at": sliced.utc(now)}).encode()
        try:
            self._bucket.put(lost_mark_name(followed.job), mark, if_absent=True)
            marked = True
        except ConditionFailed:
            return
        except BucketUnavailable:
            marked = False
        started = followed.started_at if followed.started_at is not None else now
        running = followed.running_at if followed.running_at is not None else now
        self._line("slice_job_lost", followed, job=followed.job,
                   waited_s=round(running - started), duration_s=round(now - started),
                   marked=marked)

    def _delete(self, followed):
        path = f"/slices/{followed.job}/file"
        try:
            # Never made twice on a new connection: there it would reach a new slice service
            # process, whose "unknown" would be taken for a delete while the old process
            # still holds its copy. A failure is tried again after a wait, as a step.
            raw = self._slice.send("DELETE", path, again=False,
                                   headers=self._headers(followed))
        except SliceUnreachable as exc:
            raise _Again("telling the slice service the file is stored", str(exc)) from None
        report = slice_report(raw.body) if raw.status != 200 else None
        if raw.status == 200 or (report is not None and report["code"] == "slice.unknown_job"):
            return  # deleted; or the slice service no longer knows it, and holds no copy
        raise _Again("telling the slice service the file is stored",
                     f"answered {raw.status} {report['code'] if report else 'with no report'}")

    # Passing reports to pages.

    def _publish(self, followed, report):
        with self._lock:
            previous = followed.latest
            followed.latest = report
            subscribers = list(followed.subscribers)
            if followed.running_at is None and report.get("state") != "queued":
                followed.running_at = self._clock.now()
        if previous is None or (previous.get("state"), previous.get("stage")) != \
                (report.get("state"), report.get("stage")):
            self._line("slice_progress", followed, state=report.get("state"),
                       stage=report.get("stage"), sequence=report.get("sequence"))
        for deliver in subscribers:
            deliver(report)
        if report.get("state") in FINAL_STATES:
            self._close(followed)

    def _close(self, followed):
        with self._lock:
            if followed.closed:
                return
            followed.closed = True
            subscribers, followed.subscribers = followed.subscribers, []
            del self._jobs[followed.job]
        self._count_changed()
        for deliver in subscribers:
            deliver(None)

    def _sleep(self, seconds):
        return self._clock.sleep(seconds, self._stopping)

    def _line(self, event, followed, **fields):
        self._log.write(event, user_key=followed.user_key, group=followed.group,
                        slice=followed.job, **fields)


class _Counted:
    """The pieces of a sliced file, counted and hashed (SHA-256) as they pass; past `limit`,
    `_TooLarge`."""

    def __init__(self, pieces, limit):
        self._pieces = pieces
        self._limit = limit
        self.count = 0
        self.sha256 = hashlib.sha256()

    def __iter__(self):
        for piece in self._pieces:
            self.count += len(piece)
            if self.count > self._limit:
                raise _TooLarge(self.count)
            self.sha256.update(piece)
            yield piece


def held_back(done):
    """What pages see of a `done` report while its sliced file is not yet stored: the slice
    service's last report before it, `running` at the same stage, one `sequence` earlier."""
    report = dict(done, state="running", sequence=done.get("sequence", 1) - 1)
    report.pop("sliced_file", None)
    return report


def reports_of(lines):
    """The progress reports of a stream of server-sent events (`event: progress`, its
    `data` one JSON object); comments and other events are passed over."""
    kind, data = "message", []
    for line in lines:
        if line == "":
            if kind == "progress" and data:
                report = json.loads("\n".join(data))
                if not isinstance(report, dict):
                    raise ValueError(f"a progress report that is not an object: {report!r:.200}")
                yield report
            kind, data = "message", []
            continue
        if line.startswith(":"):
            continue
        name, _, value = line.partition(":")
        value = value[1:] if value.startswith(" ") else value
        if name == "event":
            kind = value
        elif name == "data":
            data.append(value)
