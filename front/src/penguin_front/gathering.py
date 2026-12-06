"""The log's gathering of the slice service's lines (README-details.md, "The log";
contracts/slice-http-interface.md, "`GET /log?after=<n>`").

The front server is the only thing that writes to the log bucket, so it gathers the slice
service's lines for it: every 5 seconds (`LOG_GATHER_S`) it asks `GET /log?after=<n>`,
passing back the last `n` it received, and asks again at once while the answer held a line
it kept and says `more`, or says `stopping`: a stopping slice service waits to exit until an
asking's `after` reaches its last line, the receipt (contracts/slice-http-interface.md,
"Gathered before it exits"). An answer without `stopping`, from a slice service of the
previous version, is read as not stopping.
The lines it receives are kept by the log (`Log.gather`) for the minute's file, each with the
group added: the group noted beside its slice job, by the following while the slice job is
followed, or else in the slice job's record in the state bucket. A line whose slice job
cannot be placed keeps no group.

- **A changed `process`** (the slice service restarted, its numbering begun again at 1):
  asked again at once from `0`, with a line `slice_log_process_changed`.
- **`dropped` not 0:** a line of the front server's own, `slice_log_lines_dropped`.
- **Where it stopped** (the process and the last `n`) is kept in the state bucket
  (`CURSOR`), so that a front server started later goes on from there and gathers no line
  twice. It is written after each gathering that moved it; the lines gathered are written
  to the log bucket within the minute, so a crash between the two loses at most that
  minute's lines, which stay in the slice service's own output.
- **A slice service that does not answer**, or answers with what is not the log, is said
  once (`slice_log_unavailable`) until it answers again; nothing is gathered meanwhile, and
  the slice service keeps its lines until they are asked for or dropped.
"""

import re
import threading
from collections import OrderedDict

from . import sliced
from .buckets import BadName, BucketUnavailable, ConditionFailed, NotFound
from .every import Every
from .records import UnreadableRecord, read_record, write_record
from .slice_client import SliceUnreachable, json_object

#: Every 5 seconds the slice service's lines are gathered, so that a crash of the slice
#: container loses at most 5 seconds of them, and a stopping slice service, which waits for
#: its lines to be gathered, waits at most about that long.
LOG_GATHER_S = 5
#: Where the gathering stopped, in the state bucket.
CURSOR = "log-cursor/slice.json"
CURSOR_KIND = "log_cursor"
#: The most answers one gathering asks for (*proposed*): at 1,000 lines an answer, ten times
#: the 10,000 lines the slice service keeps. The rest waits for the next gathering.
MAX_ASKS = 100
#: The groups remembered by slice job, so that a record is read once (*proposed*).
GROUPS_KEPT = 10_000
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
#: The cursor's marker when a cursor was there but could not be read: it is written over.
_ANY = object()


class _NotTheLog(Exception):
    """The slice service did not answer with its log."""


class Gatherer:
    def __init__(self, *, clock, slice_client, bucket, follower, log, every_s=LOG_GATHER_S):
        """`every_s`: the seconds between two gatherings (the setting PENGUIN_LOG_GATHER_S)."""
        self._slice = slice_client
        self._bucket = bucket
        self._follower = follower
        self._log = log
        self._lock = threading.Lock()
        self._process = None
        self._after = 0
        self._cursor_read = False
        self._saved = None
        # The cursor's marker as last read or written: None when there was none (the next
        # write only if still absent); `_ANY` when one was there but unreadable (overwritten).
        self._marker = None
        self._unavailable = False
        self._resumed = False   # the line `slice_log_resumed` written, once for each start
        self._gathered = 0
        self._groups = OrderedDict()
        self.loop = Every(clock, every_s, self.gather_once, log, "gather")

    def start(self):
        self.loop.start()

    def halt(self):
        """Gather no more (the front server asked to stop); returns at once."""
        self.loop.halt()

    def stop(self):
        self.loop.stop()

    def gather_once(self):
        """Gather every line the slice service holds after the last one received."""
        with self._lock:
            if not self._read_cursor():
                return
            try:
                self._gather()
            finally:
                self._save_cursor()

    def _gather(self):
        lookups, began = {}, self._after
        try:
            self._gather_from(lookups)
        finally:
            if not self._resumed and not self._unavailable:
                self._resumed = True
                self._log.write("slice_log_resumed", process=self._process, after=began,
                                lines=self._gathered)

    def _gather_from(self, lookups):
        self._gathered = 0
        for _ask in range(MAX_ASKS):
            try:
                process, lines, dropped, more, stopping = self._ask(self._after)
            except _NotTheLog as exc:
                if not self._unavailable:
                    self._log.write("slice_log_unavailable", why=str(exc), after=self._after)
                self._unavailable = True
                return
            self._unavailable = False
            if process != self._process:
                previous, self._process = self._process, process
                if previous is not None:
                    self._log.write("slice_log_process_changed", previous=previous,
                                    process=process, after=self._after)
                    if self._after != 0:
                        self._after = 0
                        continue
            if dropped:
                self._log.write("slice_log_lines_dropped", process=process,
                                after=self._after, dropped=dropped)
            # Lines are numbered from 1 with none skipped but the dropped, so no line of this
            # answer can carry a number past `highest`.
            kept, unreadable = [], 0
            highest = self._after + dropped + len(lines)
            for line in lines:
                n = line.get("n") if isinstance(line, dict) else None
                if not isinstance(n, int) or isinstance(n, bool) or n <= self._after \
                        or n > highest:
                    unreadable += 1
                    continue
                kept.append(self._placed(line, lookups))
                self._after = n
            if unreadable:
                self._log.write("slice_log_lines_unreadable", process=process,
                                count=unreadable)
            self._log.gather(kept)
            self._gathered += len(kept)
            # An answer that kept no line leaves `after` where it was: asked again, the slice
            # service would answer the same, so the rest waits for the next gathering. A
            # stopping slice service is asked again at once after a line kept, so that the
            # next asking's `after` is its receipt of those lines.
            if not kept or not (more or stopping):
                return

    def _ask(self, after):
        try:
            raw = self._slice.send("GET", "/log", again=True, params={"after": str(after)})
        except SliceUnreachable as exc:
            raise _NotTheLog(str(exc)) from None
        if raw.status != 200:
            raise _NotTheLog(f"GET /log answered {raw.status}")
        answer = json_object(raw.body)
        if answer is None:
            raise _NotTheLog("GET /log answered with what is not the log")
        process, lines = answer.get("process"), answer.get("lines")
        dropped, more = answer.get("dropped"), answer.get("more")
        # `stopping` is left out by a slice service of the previous version: not stopping.
        stopping = answer.get("stopping", False)
        if not isinstance(process, str) or not process or not isinstance(lines, list) \
                or not isinstance(dropped, int) or isinstance(dropped, bool) or dropped < 0 \
                or not isinstance(more, bool) or not isinstance(stopping, bool):
            raise _NotTheLog("GET /log answered with what is not the log: "
                             f"{raw.body[:200]!r}")
        return process, lines, dropped, more, stopping

    # Placing a line in its group.

    def _placed(self, line, lookups):
        line = dict(line)
        line.pop("group", None)
        # Every gathered line is the slice service's, whatever component it names.
        line["component"] = "slice"
        group = self._group(line.get("user_key"), line.get("job"), lookups)
        if group is not None:
            line["group"] = group
        return line

    def _group(self, user_key, job, lookups):
        if not isinstance(job, str) or not _ID.fullmatch(job) or not isinstance(user_key, str):
            return None
        key = (user_key, job)
        followed, group = self._follower.group_of(user_key, job)
        if followed:
            return group
        if key in self._groups:
            return self._groups[key]
        if key not in lookups:
            lookups[key] = self._recorded_group(user_key, job)
            if lookups[key] is not None:
                self._groups[key] = lookups[key]
                while len(self._groups) > GROUPS_KEPT:
                    self._groups.popitem(last=False)
        return lookups[key]

    def _recorded_group(self, user_key, job):
        try:
            sliced.check_user_key(user_key)
            record = sliced.read(self._bucket, user_key, job, self._log)
        except (BadName, BucketUnavailable):
            return None
        group = record.get("group") if record is not None else None
        return group if isinstance(group, str) else None

    # Where the gathering stopped.

    def _read_cursor(self):
        """Read where an earlier front server stopped, once; False when the state bucket
        does not answer, so that this gathering takes nothing rather than lines again."""
        if self._cursor_read:
            return True
        try:
            record, marker = read_record(self._bucket, CURSOR, CURSOR_KIND, self._log)
        except NotFound:
            record, marker = None, None
        except UnreadableRecord:
            record, marker = None, _ANY
        except BucketUnavailable as exc:
            self._log.write("slice_log_cursor_unreadable", detail=str(exc))
            return False
        self._cursor_read = True
        self._marker = marker
        if record is not None:
            process, after = record.get("process"), record.get("after")
            if isinstance(process, str) and isinstance(after, int) \
                    and not isinstance(after, bool) and after >= 0:
                self._process, self._after = process, after
                self._saved = (process, after)
        return True

    def _save_cursor(self):
        now = (self._process, self._after)
        if self._process is None or now == self._saved:
            return
        # Written only if nobody wrote it since this front server read or wrote it: at a
        # deploy two front servers are alive for the draining time, and the one stopping must
        # never move the cursor back past lines the new one has gathered
        # (docs/specs/2026-12-05-phase-3-hosting-design.md, "The front service").
        condition = {} if self._marker is _ANY else \
            {"if_absent": True} if self._marker is None else {"if_marker": self._marker}
        try:
            marker = write_record(self._bucket, CURSOR, CURSOR_KIND,
                                  {"process": self._process, "after": self._after},
                                  **condition)
        except ConditionFailed:
            # Another front server moved it: read it again at the next gathering, which goes
            # on from there (a line gathered by both is in the log twice, told apart by
            # nothing worse than its repetition).
            self._log.write("slice_log_cursor_moved", process=self._process,
                            after=self._after)
            self._cursor_read = False
            self._saved = None
            return
        except BucketUnavailable as exc:
            self._log.write("slice_log_cursor_unwritten", process=self._process,
                            after=self._after, detail=str(exc))
            return
        self._saved, self._marker = now, marker
