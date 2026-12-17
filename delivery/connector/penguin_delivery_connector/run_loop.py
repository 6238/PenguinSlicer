"""The `run` command's loop.

Written as a tick() that does at most one network thing and returns, with every interval
measured on the monotonic clock through an injected `clock`, every wait through an
injected `sleep`, and every jitter drawn from an injected `rand`. That is what makes the
exchange, the sync, the start wait and the backoff testable without sleeping -- and it is
also why a connector's computer with no network time source, or one whose clock is
hours wrong, behaves exactly like any other: the relay never sees the connector's wall clock.

One delivery job runs at a time, on a one-worker executor, so syncs keep going during an
upload and the printer never looks offline while a file is on its way. The job thread
reports its stage through `job_progress`, which the next sync carries to the relay (each
second while a job is taken, with a relay that holds; at most once a second while it
moves, with the older relay). An idle connector's held sync runs on a thread of its own
(`HeldThread`), so the loop goes on watching the printer while the relay holds it.

A delivery job, on the connector:

1. the printer already reports the file: acknowledge, never upload it again;
2. the relay says a start was already granted (to this connector before a restart, or to
   another): never start it again, only wait for the printer's report;
3. wait for a free printer: a whole, fresh picture that shows no print going on, and no
   earlier start command still holding the printer (StartHold);
4. download, checked against the relay's size and checksum, retried with backoff;
5. upload, judged by the printer's own listing, retried with backoff;
6. wait for a free printer again, still cancellable, then ask the relay's start gate; on
   its yes look once more, without waiting, write the note of the start (start_record.py)
   and send the start command only on a free printer. A cancel, a relay that cannot be
   reached, or a note that cannot be written, means the file is never started;
7. hold the printer and watch for the evidence of what became of the command (seen going,
   a proven end, or START_SETTLE_SECONDS of pictures without our print), and acknowledge;
   leave the wait once the relay no longer holds the job (the hold stays, and so does the
   note, so a restarted connector holds the printer too).

Every acknowledgement carries the failure's code (README-details.md lists them; the relay turns
each into an error report), the one line of reason, and the evidence in `detail`. An acknowledgement that
cannot be delivered is queued and sent again, with backoff, until the relay answers.
"""

import json
import os
import random
import re
import secrets
import tempfile
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from penguin_delivery_connector import commands as commands_module
from penguin_delivery_connector import config as config_module
from penguin_delivery_connector import file_removal
from penguin_delivery_connector import pairing
from penguin_delivery_connector import print_sighting
from penguin_delivery_connector import print_stop as print_stop_module
from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector import retrying
from penguin_delivery_connector import start_record
from penguin_delivery_connector import telemetry as telemetry_module
from penguin_delivery_connector import telling as telling_module
from penguin_delivery_connector.relay_client import (
    Cancelled, ChallengeDetected, DownloadCorrupt, RateLimited, RelayError,
    RelayUnreachable, TokenRejected, Unpaired,
)

#: How often an unpaired connector offers its pairing code: the fastest the relay's ten offers
#: a minute for one address allows (the design of Thu 2026-12-03, "Pairing"). No option
#: changes it; a 429 is waited out for its Retry-After.
EXCHANGE_INTERVAL = 6.0
#: The rhythm as built, kept for a relay that does not say it holds (the older relay), and
#: for an idle connector with no runner for a held sync: a sync every this-many seconds when
#: nothing changes, and at most once a second while a delivery job's progress moves.
SYNC_INTERVAL = 5.0
PROGRESS_SYNC_SECONDS = 1.0
# The rhythms of phase 5, with a relay that holds (README-details.md, "How often a connector
# talks to the relay"): idle, one held sync at a time, and the next at once when it is
# answered; a change of the printer's state, a sync at once, whatever else is going on.
#: While the connector takes a delivery job (fetching, uploading, starting it): a sync each
#: second, so the Send step moves smoothly and a cancel reaches the job within a second.
SYNC_TAKING_SECONDS = 1.0
#: While the printer prints, or holds a paused print, whoever started it.
SYNC_PRINTING_SECONDS = 10.0
#: A relay that answers that it is stopping (a deploy): the connector waits a random time up
#: to this long, drawn from `rand`, before its next sync, so that every connector whose held
#: sync closed at that moment does not reach the new front server at once.
RESTART_JITTER_SECONDS = 10.0
# Every wait after a failure is retrying's: from its first wait (`retry_seconds`), growing to
# its ceiling, each spread by its share at a draw from `rand`, so a shop full of connectors
# that lost the relay at the same moment do not return in step.
#
# The settings of "How a start is decided" (the section of that name in README-details.md). Every one
# is a guess until the real H2S is timed.
#
#: After the start command, this long without the printer showing our print and the
#: delivery job's stage becomes `start_not_shown` (non-final, with `waited_s`).
START_SLOW_SECONDS = 60.0
#: After the start command, this long of whole, fresh pictures that do not show our print
#: (idle, another file, an end that is not ours) settles it: the printer did not start the
#: file, and only then may another start command go to the printer. Only time in which the
#: printer is reachable and speaking counts: a printer that is unreachable or silent after
#: the start command may be printing, so silence is waited out (the relay shows the job as
#: stale meanwhile), never judged.
START_SETTLE_SECONDS = 5 * 60.0
#: An end naming our file, never seen going, never counts in the first this-many seconds
#: after the command: a left-over end of the previous print is seen then, and no print ends
#: that fast. After it, an end counts when the main state changed after the command; a
#: connector that lost the printer for this long after the command (or did not send it) takes
#: such an end only once the command is START_SETTLE_SECONDS old.
LEFTOVER_END_SECONDS = 2 * 60.0
START_POLL_SECONDS = 2.0
#: A report older than this is not the printer's word.
FRESH_REPORT_SECONDS = 15.0
#: While its reports are older than that, the printer is asked for a whole report this often.
REPORT_REQUEST_SECONDS = 10.0
#: A wait held by an earlier start stays in its stage (`waiting_for_earlier_print`) while
#: the printer's last whole, fresh picture is at most this old; quieter than that, it is
#: the wait for the printer (`waiting_for_printer`). Proposed: three of the simulated
#: printer's twenty-second reports, so that a slow reporter never flips the stage.
HELD_WORD_SECONDS = 60.0
#: In the start wait, the relay is asked this often whether it still holds the job; once it
#: does not (the caller stopped following it), the connector leaves the wait.
HOLD_CHECK_SECONDS = 30.0
#: The most characters of evidence an acknowledgement carries in `detail`; the relay cuts
#: to the same size. Nothing sent to the relay may grow with the size of a sliced file.
MAX_DETAIL_CHARS = 2000
#: How long a delivery job waits for an unreachable printer before it gives up.
PRINTER_WAIT_SECONDS = 10 * 60.0
PRINTER_POLL_SECONDS = 5.0
#: How long the start gate is asked for before the job is abandoned unstarted.
GATE_WAIT_SECONDS = 10 * 60.0
DOWNLOAD_ATTEMPTS = 3
UPLOAD_ATTEMPTS = 3
LOG_EVERY = 60.0
IDLE_LOG_EVERY = 10 * 60.0
TICK_SECONDS = 1.0

# How many acknowledged job ids to remember. The set only has to outlive the re-offers of a
# job the relay has not yet marked done, so a couple of hundred is generous; unbounded, it
# would be the one structure in the connector that grows for as long as the connector is up.
ACK_MEMORY = 200

# A download path carries a bearer token. It must not travel back to the relay in an
# acknowledgement reason, which is shown to the caller and kept in the job record.
_DOWNLOAD_PATH_RE = re.compile(r'(/download/)[^\s\'"]+')
# The files a delivery job leaves in the download directory: the job id is in the name.
_LEFTOVER_RE = re.compile(r'-j[0-9a-f]{7,8}\.gcode\.3mf(\.part)?$')

# The printer states in which a print named in the report is under way: seeing our file in
# one of them is seeing the print going.
_GOING = (printer_module.RUNNING, printer_module.PAUSED)
# The printer states that are an end of the print named in the report.
_ENDED = (printer_module.FINISHED, printer_module.ERROR)


class StartHold:
    """What the connector knows of one start command, from the moment it is sent until the
    evidence settles what became of it. While a hold is unsettled no other start command
    goes to the printer (see "How a start is decided" in README-details.md).

    `sent_at` is on the connector's monotonic clock. `sent_here` is False for a hold rebuilt
    from the relay or from the note in the connector's home (a restarted connector, or a start
    another process holds): then nothing is known of the printer's state before the
    command. `before_state` is the main state of the last whole, fresh picture before the
    command. `start_known` says whether the command is known to have gone (a hold rebuilt
    after a crash between the gate and the command may stand for a command never sent).
    `recorded` says the note in the connector's home stands for this hold, so settling it
    removes the note. A `remote_name` of None is a hold from a damaged note: which file
    it stood for is unknown, so only a print seen going (any file) or the settle time of
    whole, fresh pictures with no print going settles it."""

    def __init__(self, job_id, remote_name, sent_at, *, sent_here, before_state=None,
                 now=None, start_known=None, recorded=False):
        self.job_id = job_id
        self.remote_name = remote_name
        self.sent_at = sent_at
        self.sent_here = sent_here
        self.start_known = sent_here if start_known is None else start_known
        self.recorded = recorded
        self.last_state = before_state if sent_here else None
        self.state_changed = False
        self.unwatched = not sent_here
        self.counted = 0.0
        # A rebuilt hold counts the time since the gate as already waited: the first whole,
        # fresh picture without our print may settle it.
        self.made_at = now if now is not None else sent_at
        age = max(0.0, self.made_at - sent_at)
        self.required = (START_SETTLE_SECONDS if sent_here
                         else max(0.0, START_SETTLE_SECONDS - age))
        self._last_at = None
        self._first_watch_at = None
        self._last_fresh_at = sent_at
        self.other = None
        #: None while unsettled; then 'going', 'ended' or 'no_print'.
        self.outcome = None
        self.evidence = None

    def take_age(self, age, now):
        """The relay measured the gate `age` seconds ago, on its own clock: a hold rebuilt
        from the note (which counts only what it watched) counts from the gate instead, as
        a hold rebuilt from the relay does: the time from the gate to the first picture it
        watched is taken as already waited. Never later than it already counts."""
        gate_at = now - age
        # The time before the first picture this hold watched is taken as waited, as for
        # any hold rebuilt from the gate's age; what it has counted since is its own.
        anchor = self._first_watch_at if self._first_watch_at is not None else now
        before = max(0.0, anchor - gate_at)
        self.sent_at = min(self.sent_at, gate_at)
        self.required = min(self.required, max(0.0, START_SETTLE_SECONDS - before))

    def _end_counts(self, now):
        """Is an end naming our file, never seen going, the end of this print? Never in the
        first LEFTOVER_END_SECONDS after the command (a left-over end is seen then, and no
        print ends that fast). After that, when the main state changed after the command.
        A connector that could not watch continuously cannot tell a left-over from a real
        end: it takes the end once the command is START_SETTLE_SECONDS old, the same time
        after which a printer that has not shown the print is taken not to have started
        it, so a real end is found and never waited on for ever."""
        age = now - self.sent_at
        if age < LEFTOVER_END_SECONDS:
            return False
        if self.state_changed:
            return True
        return self.unwatched and age >= START_SETTLE_SECONDS

    def watch(self, snapshot, now, fresh, asked_s=0.0):
        """Take one picture into account. Returns the outcome (None while unsettled); a
        settled hold is dropped by its owner, so it is never watched again.

        The time since the last look counts only when that look is recent: a gap longer
        than FRESH_REPORT_SECONDS is time nobody watched the printer (between two delivery
        jobs, say), so the printer may have been silent all through it. `asked_s` is the
        time the start wait itself spent since the last look asking the relay whether it
        still holds the job (up to the client's timeout): the wait was watching all
        through it, so that time does not make the gap too long."""
        dt = 0.0 if self._last_at is None else max(0.0, now - self._last_at)
        if dt > FRESH_REPORT_SECONDS + max(0.0, asked_s):
            dt = 0.0
        if self._last_at is None:
            self._first_watch_at = now
        self._last_at = now
        state = snapshot.get('state')
        if not fresh or state == printer_module.UNRECOGNISED_STATE:
            if now - self._last_fresh_at >= LEFTOVER_END_SECONDS:
                self.unwatched = True
            return None
        self._last_fresh_at = now
        if self.last_state is not None and state != self.last_state:
            self.state_changed = True
        self.last_state = state
        if self.remote_name is None:
            # A damaged note: any print going is the printer moved on (the next job's own
            # look refuses a busy printer); anything else counts towards the settle time.
            if state in _GOING:
                self.outcome, self.evidence = 'going', snapshot
                return self.outcome
            self.counted += dt
            if self.counted >= self.required:
                self.outcome, self.evidence = 'no_print', snapshot
            return self.outcome
        ours = printer_module.reports_file(snapshot, self.remote_name)
        if ours and state in _GOING:
            self.outcome, self.evidence = 'going', snapshot
            return self.outcome
        if ours and state in _ENDED and self._end_counts(now):
            self.outcome, self.evidence = 'ended', snapshot
            return self.outcome
        # Not our print: idle, another file, or an end with our name that is not ours.
        self.counted += dt
        if state in _GOING and snapshot.get('file') and not ours:
            self.other = snapshot
        if self.counted >= self.required:
            self.outcome, self.evidence = 'no_print', snapshot
        return self.outcome


class InlineExecutor:
    """Runs the job on the calling thread. Used by the tests, so no thread is involved."""

    def submit(self, fn, *args, **kwargs):
        fn(*args, **kwargs)

    def shutdown(self, wait=True):
        pass


class HeldThread:
    """The runner of the held sync in `run`: each held sync on a thread of its own, so the
    loop goes on watching the printer while the relay holds the sync. A background thread: a
    held sync still out when the connector stops is left to its time limit."""

    def submit(self, fn):
        threading.Thread(target=fn, name='held-sync', daemon=True).start()


class _JobEnded(Exception):
    """Internal: the delivery job has been acknowledged (or abandoned); stop here."""


class _Stopped(_JobEnded):
    """Internal: the connector is stopping. The job ends here unacknowledged and its file is
    never started by this process; the relay offers the job to the next one."""


def _capped(text, limit=MAX_DETAIL_CHARS):
    if not isinstance(text, str) or len(text) <= limit:
        return text
    note = f' ... [{len(text) - limit} more characters cut]'
    return text[:limit - len(note)] + note


class _Lines:
    """A log file that hands each line's text to `log` (a test's list, or print)."""

    def __init__(self, log):
        self.log = log

    def write(self, text):
        self.log(text)


#: The screen's words for a delivery job that ended before it printed, by the code of its
#: acknowledgement: the connector's own short sentence for the step that failed, after the line
#: that the print could not be sent (README-details.md, "The connector's screen while it
#: runs"). A code not here gets that line alone.
FAILED_STEP_WORDS = {
    'delivery.download_failed': 'This computer could not download the file.',
    'delivery.download_corrupt': 'This computer could not download the file.',
    'delivery.upload_failed': 'The printer did not take the file.',
    'delivery.printer_busy_at_start': 'The printer was busy.',
    'delivery.earlier_start_unsettled': 'The printer was busy.',
    'delivery.filament_source_empty_at_start': 'The filament source was empty.',
    'delivery.filament_source_unnamable': 'The filament source cannot be used.',
    'delivery.printer_unreachable_at_start': 'The printer did not respond.',
    'delivery.printer_state_unrecognised_at_start': 'The printer did not start the print.',
    'delivery.start_not_recorded': 'This computer could not save a file.',
    'delivery.start_refused': 'The printer did not start the print.',
    'delivery.start_timeout': 'The printer did not start the print.',
    'delivery.start_other_file': 'The printer did not start the print.',
    'delivery.printer_error_at_start': 'The printer did not start the print.',
    'delivery.cancelled': 'Someone cancelled it in PenguinSlicer.',
    'delivery.job_failed': 'Something went wrong on this computer.',
}
#: The screen's lines of a delivery job.
ARRIVED = 'A print arrived from PenguinSlicer.'
NOT_SENT = 'The print could not be sent to the printer.'


def not_sent_line(code):
    words = FAILED_STEP_WORDS.get(code)
    return f'{NOT_SENT} {words}' if words else NOT_SENT


class RunLoop:
    """One printer, one relay, one delivery job at a time."""

    def __init__(self, config, relay, printer, *, clock=time.monotonic, sleep=None,
                 log=print, executor=None, download_dir=None,
                 save_token=config_module.save_token, rand=random.random, instance=None,
                 start_record_path=None, stopping=None, pairing_code_path=None,
                 new_code=pairing.generate_pairing_code, held_executor=None, telemetry=None,
                 exchange_interval=EXCHANGE_INTERVAL,
                 sync_printing_seconds=SYNC_PRINTING_SECONDS,
                 restart_jitter_seconds=RESTART_JITTER_SECONDS,
                 tick_seconds=TICK_SECONDS, sync_taking_seconds=SYNC_TAKING_SECONDS,
                 start_poll_seconds=START_POLL_SECONDS,
                 retry_seconds=retrying.FIRST_WAIT_S,
                 commands=commands_module.DEFAULT, telling=None, looking=None):
        """`telling`: the one object that says everything (telling.py): the screen's lines
        and the notes of the log file and telemetry. None, which only a test may choose,
        makes one whose log file is `log`, called with every line's text (the screen's and
        the notes'), and with no screen.

        `looking`: the looking at the network when the printer cannot be reached, and a
        connection change (looking.Looking); None, which only a test may choose, looks at
        nothing and sends none of its keys."""
        self.config = config
        self.looking = looking
        #: What the looking had to say at the last sync (`Looking.news`): a change of case, a
        #: following or a result makes a sync due at once.
        self._news_synced = None
        if telling is None:
            telling = telling_module.Telling(
                None, _Lines(log), telemetry,
                telemetry.wall if telemetry is not None else clock)
        self.telling = telling
        #: What the main loop sees of a print going on the printer (print_sighting.py).
        self.sighting = print_sighting.PrintSighting(telling, clock)
        #: The print stops this process acted on (print_stop.py), in memory only.
        self.print_stops = print_stop_module.Acted()
        #: The last (print stop, why) said held back, so each is said once.
        self._stop_held_said = None
        #: The print stop whose stop message this process published last (the printer's
        #: answers the link keeps are to that message), and how many answers the link had
        #: heard at the last sync: a new one is synced at once.
        self._answers_for = None
        self._answers_synced = 0
        #: The files the relay named to remove from the printer, and what became of each
        #: (file_removal.py).
        self.named_files = file_removal.Named()
        #: The name each delivery job of this process wrote, or may have written, on the
        #: printer, for its acknowledgement's `printer_file`; kept while the job runs.
        self._printer_files = {}
        #: The commands as this computer takes them, for the lines that name one.
        self.commands = commands
        #: How often the pairing code is offered for a token: EXCHANGE_INTERVAL, six seconds,
        #: unless `run --pairing-offer-seconds` gives another (a setting for the suites, which
        #: wait on no real time; the help a person reads does not show it).
        self.exchange_interval = float(exchange_interval)
        #: The sync's rhythm while the printer prints (SYNC_PRINTING_SECONDS), and the longest
        #: wait after a relay that says it is stopping (RESTART_JITTER_SECONDS), unless
        #: `run --sync-printing-seconds` and `run --restart-jitter-seconds` give others
        #: (settings for the joined suite, which waits on no real time).
        self.sync_printing_seconds = float(sync_printing_seconds)
        self.restart_jitter_seconds = float(restart_jitter_seconds)
        #: The loop's sleep between two looks at the printer, and the longest piece of a
        #: job's wait (TICK_SECONDS); the sync's rhythm while the connector takes a delivery
        #: job (SYNC_TAKING_SECONDS); and the look at the printer after the start command
        #: (START_POLL_SECONDS); and the first wait after a failed request, growing from
        #: there to retrying's ceiling (retrying.FIRST_WAIT_S); unless `run --tick-seconds`,
        #: `run --sync-taking-seconds`, `run --start-poll-seconds` and `run --retry-seconds` give
        #: others (settings for the joined suite).
        self.tick_seconds = float(tick_seconds)
        self.sync_taking_seconds = float(sync_taking_seconds)
        self.start_poll_seconds = float(start_poll_seconds)
        self.retry_seconds = float(retry_seconds)
        #: Connector telemetry (telemetry.py): the reports this loop notes and sends between
        #: its syncs. None notes nothing, which only a test may choose.
        self.telemetry = telemetry
        self.relay_watch = telemetry_module.RelayWatch(telling, clock)
        self.loop_watch = None
        if telemetry is not None:
            telemetry.watch = self.relay_watch
            self.loop_watch = telemetry_module.LoopWatch(telemetry, clock, telemetry.wall)
        #: Delivery jobs whose end was reported, and the moments of the job in flight that
        #: its reports measure from (the start gate's yes; the start command's moment is
        #: its hold's `sent_at`). The ids are kept ACK_MEMORY at most, the oldest forgotten
        #: first.
        self._ended_reported = set()
        self._ended_order = deque()
        self._gate_yes_at = None
        self._first_status_seen = False
        #: Runs a held sync (`submit(fn)`): `HeldThread` in `run`. None, which the tests
        #: choose unless they test the held sync, keeps an idle connector on the rhythm as
        #: built (a sync every SYNC_INTERVAL), with every request on the loop's thread.
        self.held_executor = held_executor
        #: The relay's last answer said it holds an idle sync (the contract's relay does,
        #: the older relay says nothing): the rhythms of phase 5 apply.
        self.relay_holds = False
        #: A held sync is out; only a change of the printer's state posts another sync.
        self.held_in_flight = False
        #: After a relay said it is stopping: no sync before this time (monotonic).
        self.quiet_until = None
        # Handing a job on is decided under this lock: a held sync's answer arrives on its
        # own thread while the loop's own sync may bring the same job.
        self._hand_lock = threading.RLock()
        #: The pairing code's own file (pairing.py); None keeps the code in memory only,
        #: which only a test may choose.
        self.pairing_code_path = pairing_code_path
        self.new_code = new_code
        #: When the code being offered was first offered, on the monotonic clock: its
        #: fifteen minutes count from then. None until it is offered.
        self.code_first_at = None
        #: The relay said this connector has been unpaired; it sends nothing until a new code
        #: is there, and this turns False only when that code's token is collected. Its
        #: line on the screen is written once, when this turns True.
        self.unpaired = False
        #: The code whose token was collected: dead, never offered again, even when its file
        #: could not be removed.
        self.used_code = None
        self.last_not_paired_log_at = None
        self.relay = relay
        self.printer = printer
        self.clock = clock
        # Set by stop(). The default sleep is a wait on it, so stopping ends every wait of
        # the tick loop and of the job thread at once. A test passes an event of its fake
        # clock (set, is_set, wait), whose timed wait is on that clock.
        self.stopping = stopping if stopping is not None else threading.Event()
        self.sleep = sleep if sleep is not None else self.stopping.wait
        self.rand = rand
        # Names this process to the relay's start gate, so a second connector with a copied
        # configuration, or this one after a restart, can never start the file again.
        self.instance = instance or secrets.token_hex(8)
        self.executor = executor if executor is not None else ThreadPoolExecutor(max_workers=1)
        self.download_dir = download_dir or tempfile.gettempdir()
        self.save_token = save_token

        self.backoff = self.retry_seconds
        self.backoff_until = None
        self.last_error_kind = None
        self.last_exchange_at = None
        self.last_exchange_log_at = None
        self.next_exchange_at = None
        self.last_sync_at = None
        self.last_state = None
        self.last_idle_log_at = None
        self.running_job_id = None
        self.acked_job_ids = set()
        self._acked_order = deque()
        self._deferred_logged = set()
        self._lock = threading.Lock()
        self.job_progress = None
        self._sent_progress = None
        self.cancel_requested = set()
        self.pending_acks = {}          # job id -> dict(ok, reason, code, detail, due, wait)
        #: The last start command's StartHold while it is unsettled, else None.
        self.hold = None
        #: Where the note of a start command is kept (start_record.py); None keeps none,
        #: which only a test that does not restart the connector may choose.
        self.start_record_path = start_record_path
        self.clean_download_dir()
        self._hold_from_note()

    # -- the note of a start command (start_record.py) ------------------------------------

    def _hold_from_note(self):
        """A note left by an earlier process holds the printer from now on: its command
        may have gone, and the printer has not shown what became of it. Its time counts
        from the first picture it watches (the note's clock time is never trusted), unless
        the relay later gives the gate's age. A damaged note holds the printer too; only a note about another
        printer (the connector was paired again since) is set aside."""
        if self.start_record_path is None:
            return
        note = start_record.load(self.start_record_path)
        if note is None:
            return
        now = self.clock()
        if isinstance(note, start_record.Damaged):
            self.hold = StartHold(None, None, now, sent_here=False, now=now,
                                  start_known=False, recorded=True)
            self._tell('start_note_damaged',
                       f"the note of the last start command ({self.start_record_path}) "
                       f"{note.reason}; no print starts until the printer has shown, over "
                       f"{int(START_SETTLE_SECONDS)} s of whole, fresh reports, that no print "
                       "of it is going", reason=note.reason)
            return
        serial = self.config.printer_serial or ''
        if note['printer'] and serial and note['printer'] != serial:
            self._tell('start_note_other_printer',
                       f"the note of the last start command names another printer "
                     f"({note['printer']}); this connector is paired with {serial}, so the "
                     "note is set aside")
            start_record.clear(self.start_record_path)
            return
        self.hold = StartHold(note['job_id'], note['remote_name'], now, sent_here=False,
                              now=now, start_known=note['phase'] == start_record.SENT,
                              recorded=True)
        self._tell('start_note_held',
                   f"an earlier run of this connector "
                   + ("sent" if note['phase'] == start_record.SENT else "was sending")
                   + f" the printer a start command for {note['remote_name']} (job "
                   f"{note['job_id']}); no other print starts until the printer shows what "
                   "became of it", delivery=note['job_id'], phase=note['phase'])

    def _note_start(self, job_id, remote_name, phase):
        """Write the note. Raises OSError when it could not be written."""
        if self.start_record_path is None:
            return
        start_record.save(self.start_record_path, job_id=job_id, remote_name=remote_name,
                          printer=self.config.printer_serial, phase=phase)

    def _drop_hold(self, hold):
        """The evidence settled `hold`: no longer held, and its note goes."""
        if self.hold is hold:
            self.hold = None
        if hold.recorded and self.start_record_path is not None:
            if not start_record.clear(self.start_record_path):
                self._tell('start_note_not_removed',
                           f"could not remove {self.start_record_path}; the next run of this "
                         "connector holds the printer for a few minutes for nothing")

    # -- helpers -----------------------------------------------------------------------

    def _due(self, last, interval):
        return last is None or self.clock() - last >= interval

    def _blocked(self):
        return self.backoff_until is not None and self.clock() < self.backoff_until

    def _jittered(self, seconds):
        return retrying.spread(seconds, self.rand())

    def _fail(self, kind, message, *, error=None):
        """Log, name the failure, and back off, growing to retrying's ceiling, spread at a
        draw. `error`, a failed request to the relay, counts toward the relay being out of
        reach."""
        self.last_error_kind = kind
        wait = self._jittered(self.backoff)
        self._tell('relay_failed', f"{kind}: {message}; retrying in {wait:.0f}s",
                   failure=kind, wait_s=round(wait, 1),
                   reason=telemetry_module.relay_reason(error) if error is not None else None)
        self.backoff_until = self.clock() + wait
        self.backoff = retrying.next_wait(self.backoff)
        if error is not None and self.relay_watch is not None:
            self.relay_watch.failed(error)

    def _succeeded(self):
        if self.last_error_kind is not None:
            self._tell('relay_answering', "PenguinSlicer is answering again",
                       failure=self.last_error_kind)
        self.backoff = self.retry_seconds
        self.backoff_until = None
        self.last_error_kind = None
        if self.relay_watch is not None:
            self.relay_watch.answered()

    # -- connector telemetry (telemetry.py) ---------------------------------------------------

    def _say(self, text):
        """A line on the screen (and in the log file): only what the person needs."""
        self.telling.say(text)

    def _tell(self, kind, text, /, **fields):
        """A line of the log file, and its telemetry report (telling.py)."""
        self.telling.note(kind, text, **fields)

    def _note(self, event, /, **fields):
        """A telemetry event, with its line in the log file: the event and its fields but
        its `detail`, which the lines around it say in their own words."""
        said = ', '.join(f'{name} {value}' for name, value in fields.items()
                         if value is not None and name != 'detail')
        self.telling.note(event, f'{event}: {said}' if said else event, **fields)

    def _note_error(self, doing, error, delivery=None):
        """An exception caught: its traceback in the log file, its report to the server."""
        self.telling.note_error(doing, error, delivery=delivery)

    #: What the connector is doing in each stage of a delivery job, for an error's `doing`.
    _DOING = {'downloading': 'fetching', 'uploading': 'uploading',
              'starting': 'starting_print', 'start_not_shown': 'watching_print'}

    def _doing(self, job_id=None):
        with self._lock:
            progress = self.job_progress if self.job_progress and (
                job_id is None or self.job_progress.get('id') == job_id) else None
        if progress is None:
            return 'other' if job_id else ('syncing' if self.relay.token else 'pairing')
        return self._DOING.get(progress.get('stage'), 'other')

    def clean_download_dir(self):
        """Remove what a delivery job of an earlier process left behind: a connector that died
        mid-job leaves its download. Only names a delivery job writes are touched."""
        try:
            names = os.listdir(self.download_dir)
        except OSError:
            return []
        removed = []
        for name in names:
            if _LEFTOVER_RE.search(name):
                self._discard(os.path.join(self.download_dir, name))
                removed.append(name)
        if removed:
            self._tell('leftovers_removed', f"removed {len(removed)} file(s) an earlier run "
                       f"left in {self.download_dir}", count=len(removed))
        return removed

    # -- the parts of a tick -------------------------------------------------------------

    def _current_code(self):
        """The pairing code to offer now, or None. A code in the pairing code's file that is
        not the one in memory (`pair` was run while this connector runs) is taken up, with
        fifteen minutes of its own."""
        if self.pairing_code_path is not None:
            in_file = pairing.load_code(self.pairing_code_path)
            if in_file is not None and in_file == self.used_code:
                # Its token was collected, and its file could not be removed then.
                if pairing.clear_code(self.pairing_code_path):
                    self._tell('used_code_removed',
                               f"removed {self.pairing_code_path}: the code in it was used")
                in_file = None
            if in_file is not None and in_file != self.config.pairing_code:
                self.config.pairing_code = in_file
                self.code_first_at = None
                self.last_exchange_at = None
                self.next_exchange_at = None
                # Still unpaired: a `403 unpaired` that arrives now answers a request of
                # the old pairing. Only the collection of this code's token pairs again.
        code = self.config.pairing_code
        return code if pairing.is_pairing_code(code) else None

    def _show_code(self, code, *, first=''):
        minutes = int(pairing.PAIRING_CODE_SECONDS // 60)
        self._say(f"{first or 'Pairing code'}: {pairing.format_pairing_code(code)}. Type it into "
                  f"PenguinSlicer, in the printer details, within {minutes} minutes.")

    def _make_new_code(self):
        """A new pairing code, written to its file (or kept in memory when the file cannot
        be written) and offered at once."""
        code = self.new_code()
        if self.pairing_code_path is not None:
            try:
                pairing.save_code(self.pairing_code_path, code)
            except OSError as e:
                self._tell('code_not_written',
                           f"could not write {self.pairing_code_path} ({e}); the new code is "
                           "kept in memory only, and a restart of the connector loses it",
                           error=e.__class__.__name__)
        self.config.pairing_code = code
        self.code_first_at = self.clock()
        self.last_exchange_at = None
        self.next_exchange_at = None
        return code

    def _pairing(self):
        """Offer the pairing code until a user has typed it. With no code (never paired, or
        unpaired), offer nothing and note every ten minutes how to pair (the screen said it
        when the connector was unpaired)."""
        code = self._current_code()
        if code is None:
            if self._due(self.last_not_paired_log_at, IDLE_LOG_EVERY):
                self.last_not_paired_log_at = self.clock()
                self._tell('not_paired',
                           f"the printer connector is not paired and sends nothing to "
                           f"PenguinSlicer: run {self.commands.say('pair')} on this computer, "
                           "then type the code it shows into PenguinSlicer")
            return
        now = self.clock()
        if self.code_first_at is None:
            self.code_first_at = now
            self._show_code(code)
            self._note('pairing_offered', code_valid_s=int(pairing.PAIRING_CODE_SECONDS))
        elif now - self.code_first_at >= pairing.PAIRING_CODE_SECONDS:
            old = code
            code = self._make_new_code()
            minutes = int(pairing.PAIRING_CODE_SECONDS // 60)
            self._show_code(code, first=f"The pairing code {pairing.format_pairing_code(old)} "
                                        f"ran out after {minutes} minutes. The new pairing "
                                        "code")
            self._note('pairing_offered', code_valid_s=int(pairing.PAIRING_CODE_SECONDS))
        self._exchange(code)

    def _offered(self):
        """What the connector offers beside its code: only what it knows."""
        offered = {}
        if pairing.is_connector_id(self.config.connector_id):
            offered['connector'] = self.config.connector_id
        for key in ('printer_name', 'printer_model'):
            value = pairing.printer_text(getattr(self.config, key, ''))
            if value:
                offered[key] = value
        # The former pairing's token, kept by `pair --fresh`: the proof that the connector id
        # is this connector's own while its former group's record still names it.
        if getattr(self.config, 'former_token', ''):
            offered['former_token'] = self.config.former_token
        return offered

    def _forget_token(self):
        self.relay.token = None
        self.config.token = ''
        self.save_token('', self.config.path)

    def _on_unpaired(self):
        """The relay answered `403 unpaired`, to the sync, an acknowledgement or the start
        gate: blank the token, forget any code and every queued acknowledgement, and say so
        once. From then on the connector sends nothing until `pair` writes a new code; its
        line that it is not paired waits its ten minutes after this one."""
        # Decided under the lock: the job thread's start gate and the main loop's sync can
        # both be answered at once, and only the first of them blanks and says anything.
        with self._lock:
            already = self.unpaired
            self.unpaired = True
            self.pending_acks.clear()
        if already:
            return
        self._forget_token()
        self.config.pairing_code = ''
        self.code_first_at = None
        self.last_not_paired_log_at = self.clock()
        self._note('connector_unpaired')
        self._say("The printer connector has been unpaired in PenguinSlicer and sends nothing "
                  "more to it. To pair it again, run "
                  f"{self.commands.say('pair')} on this computer and type the code it "
                  "shows into PenguinSlicer, in the printer details.")

    def _exchange(self, code):
        """Offer the pairing code for a token, every six seconds (`exchange_interval`)
        until a user has typed it; then never again unless the relay refuses the token."""
        if self.next_exchange_at is not None and self.clock() < self.next_exchange_at:
            return
        if not self._due(self.last_exchange_at, self.exchange_interval):
            return
        self.last_exchange_at = self.clock()
        try:
            token = self.relay.exchange(code, **self._offered())
        except RateLimited as e:
            self.next_exchange_at = self.clock() + e.retry_after
            self._tell('pairing_rate_limited',
                       f"pairing is rate limited; waiting {e.retry_after:.0f}s",
                       wait_s=round(e.retry_after, 1))
            return
        except ChallengeDetected as e:
            self._fail('challenge', str(e), error=e)
            return
        except RelayError as e:
            self._fail('network', str(e), error=e)
            return
        self.next_exchange_at = None
        if not token:
            # Once a minute, not at every offer: this is the normal state between
            # running `pair` and the pairing code reaching the caller.
            if self._due(self.last_exchange_log_at, LOG_EVERY):
                self.last_exchange_log_at = self.clock()
                self._tell('pairing_waiting',
                           f"waiting for the pairing code {pairing.format_pairing_code(code)} "
                           "to be typed into PenguinSlicer")
            return
        self.save_token(token, self.config.path)
        self.config.token = token
        self.config.former_token = ''           # saving the token dropped it from the file
        # The code is dead once its token is collected: kept nowhere from now on.
        self.config.pairing_code = ''
        self.used_code = code
        self.code_first_at = None
        # Paired again: the next `403 unpaired` unpairs this pairing, with all the first
        # one did (the token blanked, the line written).
        self.unpaired = False
        # Acknowledgements queued under an earlier pairing belong to it, not to this one.
        with self._lock:
            self.pending_acks.clear()
        if self.pairing_code_path is not None \
                and not pairing.clear_code(self.pairing_code_path):
            self._tell('used_code_not_removed',
                       f"could not remove {self.pairing_code_path}; the code in it is used "
                       "and opens nothing")
        self._succeeded()
        self._say("The printer connector is paired with PenguinSlicer.")

    def _progress_due(self):
        with self._lock:
            progress = self.job_progress
        return (progress is not None and progress != self._sent_progress
                and self._due(self.last_sync_at, PROGRESS_SYNC_SECONDS))

    def _answer_unsynced(self):
        """Has the printer answered a stop since the last sync? Then a sync is due at once,
        so that the relay hears a refusal without waiting out the sync's rhythm."""
        return getattr(self.printer, 'stop_answers_heard', 0) != self._answers_synced

    def _sync_due(self, state, state_changed):
        """Is a sync due now? 'held' when an idle connector's held sync is to be posted."""
        if self._answer_unsynced() and not self.held_in_flight:
            return True
        if self.looking is not None and self.looking.news() != self._news_synced:
            # A change of case, a following or a result: at once, as a change of state is,
            # held sync or not.
            return True
        if not self.relay_holds:
            # The rhythm as built, for the older relay.
            return (state_changed or self._due(self.last_sync_at, SYNC_INTERVAL)
                    or self._progress_due())
        if self.running_job_id is not None:
            # Taking a delivery job outranks printing: while the job waits for a free
            # printer, or for evidence after its start, the printer reads `running`, and a
            # cancel must still reach the connector within a second.
            return state_changed or self._due(self.last_sync_at, self.sync_taking_seconds)
        if state in _GOING:
            return state_changed or self._due(self.last_sync_at, self.sync_printing_seconds)
        if self.held_executor is None:
            return state_changed or self._due(self.last_sync_at, SYNC_INTERVAL)
        if self.held_in_flight:
            # The held sync is out: only a change of state posts a further one, unheld.
            return state_changed
        return 'held'

    def _sync(self):
        """Post the snapshot and the job's progress at the rhythm the printer's state and
        the relay call for; hand any returned job on."""
        snapshot = self.printer.snapshot()
        # Every picture the main loop takes: a print started, and how it ended.
        self.sighting.sees(snapshot, whole=snapshot.get('whole') is not False,
                           fresh=self._fresh(snapshot))
        state_changed = snapshot.get('state') != self.last_state
        if self.quiet_until is not None:
            # The random wait after a deploy holds back every sync but one: a change of the
            # printer's state is synced at once, whatever else is going on, and ends it.
            # So is the printer's answer to a stop.
            if self.clock() < self.quiet_until and not state_changed \
                    and not self._answer_unsynced():
                return
            self.quiet_until = None
            self.last_sync_at = None            # the wait is over: a sync is due now
        due = self._sync_due(snapshot.get('state'), state_changed)
        if not due:
            return
        self.last_sync_at = self.clock()
        self.last_state = snapshot.get('state')
        if due == 'held':
            self._begin_held(snapshot)
            return
        with self._lock:
            progress = dict(self.job_progress) if self.job_progress else None
        self._post_sync(snapshot, progress)

    def _begin_held(self, snapshot):
        """Post an idle connector's sync asking to be held, on its runner: the relay answers
        it when a delivery job arrives, or after its held wait with nothing."""
        self.held_in_flight = True

        def held():
            try:
                self._post_sync(snapshot, None, hold=True)
            except Exception as e:              # nothing may kill the held sync's runner
                self._fail('unexpected', repr(e))
                self._note_error('syncing', e)      # the traceback, in the log file only
            finally:
                self.held_in_flight = False

        self.held_executor.submit(held)

    def _relay_can(self, ability):
        can = getattr(self.relay, 'relay_can', None)
        return bool(can is not None and can(ability))

    def _ask_relay(self, snapshot, progress, hold):
        """The sync's answer, {job, holds, stopping, printer_messages, print_stop}. A relay
        client with only `sync` (a stand-in of the tests) is a relay that does not hold.
        To a relay that lists `print_stop`, the body names the print watched (`watching`)
        and the print stop sent (`print_stops_sent`); to one that lists `remove_files`, the
        files named to remove that are gone from the printer (`removed`)."""
        self._answers_synced = getattr(self.printer, 'stop_answers_heard', 0)
        snapshot = self._with_new_keys(snapshot)
        if self._relay_can('print_stop'):
            snapshot = dict(snapshot, watching=self.sighting.watching(),
                            print_stops_sent=self.print_stops.sent_ids(),
                            print_stop_answers=self._print_stop_answers())
        if self._relay_can('remove_files'):
            snapshot = dict(snapshot, removed=self.named_files.removed())
        answer = getattr(self.relay, 'sync_answer', None)
        if answer is None:
            return {'job': self.relay.sync(snapshot, progress), 'holds': False,
                    'stopping': False}, snapshot.get('connection_change')
        return answer(snapshot, progress, hold=hold), snapshot.get('connection_change')

    def _with_new_keys(self, snapshot):
        """The keys of a printer that cannot be connected to, sent whatever the relay lists (a
        relay that does not know them drops them): `boot` and `os` when telemetry is there,
        and the looking's (`Looking.snapshot_keys`) when it is."""
        added = {}
        if self.telemetry is not None:
            added['boot'] = self.telemetry.boot
            added['os'] = str((self.telemetry.platform or {}).get('os') or '')[:64] or None
        if self.looking is not None:
            self._news_synced = self.looking.news()
            added.update(self.looking.snapshot_keys(snapshot))
        return dict(snapshot, **added) if added else snapshot

    def _take_change(self, answer, sent):
        """The sync answer's connection change (connection_change.py), and the change's
        results the sync carried, now heard."""
        if self.looking is None:
            return
        changes = self.looking.changes
        changes.synced(sent)
        changes.given(answer.get('connection_change'))

    def _print_stop_answers(self):
        """The sync body's `print_stop_answers`: the printer's answers to the stop message this
        process published for the print stop the relay last gave, with the `sequence_id` that
        message carried; None when there is none. Passed on as heard: whether an answer is
        to this connector's stop, and what it means, is the relay's to judge."""
        given = self.print_stops.last_given
        answers_of = getattr(self.printer, 'stop_answers', None)
        if given is None or given != self._answers_for or answers_of is None:
            return None
        sequence, answers = answers_of()
        if not answers:
            return None
        return {'id': given, 'sequence_id': sequence, 'answers': answers}

    def _post_sync(self, snapshot, progress, *, hold=False):
        """One sync and its answer, on the loop's thread or on the held sync's."""
        sent_token = self.relay.token
        try:
            answer, sent_change = self._ask_relay(snapshot, progress, hold)
        except Unpaired:
            self._on_unpaired()
            return
        except TokenRejected:
            # Decided under the lock: the loop's sync and the held sync, both sent with the
            # old token, can both be refused, and only the first makes a new code. A refusal
            # of a token that is no longer the connector's (the user paired again while a held
            # sync was out) leaves the new one alone. The code is made before the token is
            # blanked, so the loop never finds no token and no code in between.
            with self._lock:
                if not self.relay.token or self.relay.token != sent_token:
                    return
                code = self._make_new_code()
                self._forget_token()
            self._say("PenguinSlicer no longer accepts this printer connector's pairing. Unpair "
                      "the printer in PenguinSlicer, then type the new pairing code there.")
            self._show_code(code)
            return
        except RateLimited as e:
            self._tell('relay_rate_limited',
                       f"PenguinSlicer is rate limiting us; waiting {e.retry_after:.0f}s",
                       wait_s=round(e.retry_after, 1))
            self.backoff_until = self.clock() + e.retry_after
            return
        except ChallengeDetected as e:
            self._fail('challenge', str(e), error=e)
            return
        except RelayError as e:
            self._fail('network', str(e), error=e)
            return
        if not hold:
            self._sent_progress = progress
        self._succeeded()
        self._take_new_token(answer.get('token'), sent_token)
        self.relay_holds = answer.get('holds') is True
        store = getattr(self.telemetry, 'printer_messages', None)
        if store is not None:
            # The relay's word decides whether the printer's messages are sent (left out:
            # no) and which are left out as unchanged; the connector keeps no rule of its own
            # about either. A filter it cannot read is no filter, said once.
            problem = store.told(answer.get('printer_messages') is True,
                                 answer.get('printer_messages_filter'))
            if problem is not None:
                self._tell('printer_messages_filter_unread',
                           f"the server's filter of the printer's messages is not of the "
                           f"contract's shape ({problem}); passing on every message",
                           reason=problem)
        if answer.get('stopping') is True:
            wait = self.restart_jitter_seconds * max(0.0, min(1.0, self.rand()))
            self.quiet_until = self.clock() + wait
            self._tell('relay_stopping', f"PenguinSlicer is stopping (a new version of it is "
                       f"starting); syncing again in {wait:.0f}s", wait_s=round(wait, 1))
        self._on_print_stop(answer)
        self._take_change(answer, sent_change)
        self.named_files.given(answer.get('remove') or [])
        job = answer.get('job')
        if job:
            self._maybe_start_job(job)
        elif (self.running_job_id is None and not self.sighting.watching_ours()
              and self._due(self.last_idle_log_at, IDLE_LOG_EVERY)):
            # The log file only, and never while a print this connector sent is going.
            self.last_idle_log_at = self.clock()
            self._tell('idle', f"nothing sent to print: waiting for a print from PenguinSlicer "
                       f"(the printer reports {snapshot.get('state')})",
                       printer_state=snapshot.get('state'))

    def _on_print_stop(self, answer):
        """A print stop the relay gave: the stop message once, only when the rule holds
        (print_stop.may_stop); otherwise nothing is sent and nothing is said to the relay,
        which lapses the print stop at its minute."""
        if answer.get('print_stop_dropped'):
            self._tell('print_stop_dropped', "PenguinSlicer gave a print stop of a shape this "
                       "version does not know; it is not acted on")
        stop = answer.get('print_stop')
        self.print_stops.last_given = stop['id'] if stop else None
        if stop is None or stop['id'] in self.print_stops:
            return
        watch, whole, fresh, started = self.sighting.state()
        if not print_stop_module.may_stop(stop, watch, whole, fresh, self.print_stops,
                                          started):
            why = print_stop_module.why_held(stop, watch, whole, fresh, started)
            if self._stop_held_said != (stop['id'], why):
                self._stop_held_said = (stop['id'], why)
                self._note('print_stop_held', print_stop=stop['id'], why=why,
                           delivery=stop['job'])
            return
        if not self.print_stops.claim(stop['id']):
            return                           # the other thread's answer is acting on it
        try:
            published = self.printer.stop() is True
        except Exception as e:               # a stand-in's stop may raise; the link's never
            self._note_error('other', e, delivery=stop['job'])
            published = False
        self.print_stops.add(stop['id'], published)
        if published:
            self._answers_for = stop['id']
        self._note('print_stop_sent', print_stop=stop['id'], watch=watch.id,
                   delivery=stop['job'] or watch.job, published=published)
        if published:
            self._say('Stopping the print, as asked in PenguinSlicer.')

    def _take_new_token(self, token, sent_token):
        """The relay's secret key was replaced and this connector's token was signed with the
        previous one: the sync's answer carries a new token. It is saved to the settings
        file first and used only once saved, so that the connector never runs on a token its
        next start would not read; one that cannot be saved is left, and the relay hands it
        again at the next sync. Decided under the lock: the loop's sync and the held sync
        may both carry it, and a token the user replaced meanwhile (paired again) is kept."""
        if not isinstance(token, str) or not token:
            return
        with self._lock:
            if self.relay.token != sent_token or token == sent_token:
                return
            try:
                self.save_token(token, self.config.path)
            except (OSError, ValueError) as e:
                # ValueError: a settings file that no longer parses (tomllib's
                # TOMLDecodeError, or bytes that are not UTF-8), read back by save_token.
                self._tell('token_not_saved',
                           f"could not save the new token PenguinSlicer gave this connector "
                           f"({e}); using the old one, which PenguinSlicer still accepts, and "
                           "trying again at the next sync")
                self._note_error('saving_settings', e)
                return
            self.relay.token = token
            self.config.token = token
        self._tell('token_renewed', "PenguinSlicer's secret key was replaced: saved the new "
                   "token it gave this connector")

    def _send_due_ack(self):
        """Send one queued acknowledgement whose wait is over. True when one was tried."""
        now = self.clock()
        with self._lock:
            due = [(entry['due'], job_id) for job_id, entry in self.pending_acks.items()
                   if entry['due'] <= now]
        if not due:
            return False
        _due, job_id = min(due)
        with self._lock:
            entry = self.pending_acks.pop(job_id)
        self._ack(job_id, entry['ok'], entry['reason'], code=entry['code'],
                  detail=entry['detail'], fields=entry.get('fields'), wait=entry['wait'],
                  printer_file=entry.get('printer_file'))
        return True

    def tick(self):
        """One pass. Does at most one network thing of its own, then returns; a telemetry
        request, when one is due, goes first and apart (its waits are its own, not the
        sync's backoff)."""
        if self.telemetry is not None:
            self.telemetry.send_due()
        if self.looking is not None:
            # The looking at the network hands its work to a thread of its own: never the
            # sync's waits, and never held back by them.
            self.looking.tick()
        if self._blocked():
            return
        if not self.relay.token:
            self._pairing()
            return
        if self._send_due_ack():
            return
        self._sync()
        self._remove_named_file()

    # -- printed files removed from the printer (file_removal.py) -------------------------

    def _start_note_name(self):
        """The file the note of a start names, None when there is no note, or
        file_removal.UNREADABLE_NOTE when it cannot be read."""
        if self.hold is not None:
            return (self.hold.remote_name if self.hold.remote_name is not None
                    else file_removal.UNREADABLE_NOTE)
        if self.start_record_path is None:
            return None
        note = start_record.load(self.start_record_path)
        if isinstance(note, start_record.Damaged):
            return file_removal.UNREADABLE_NOTE
        return note['remote_name'] if note else None

    def _remove_named_file(self):
        """At most one file the relay named, removed now if the moment is free
        (file_removal.may_remove); a name not of the connector's own form is refused and
        said once. Nothing is removed that no sync answer named."""
        name = self.named_files.next_name()
        delete = getattr(self.printer, 'delete', None)
        if name is None or delete is None:
            return
        delivery = printer_module.job_in_name(name) if isinstance(name, str) else None
        if not file_removal.own_name(name):
            self.named_files.refuse(name)
            self._tell('file_removed', f"PenguinSlicer named {name!r:.200} to remove from the "
                       "printer, which is not a name this connector writes; not removed",
                       delivery=delivery, outcome=file_removal.REFUSED_NAME)
            return
        # Held from the check through the delete: a held sync's answer hands a job on from its
        # own thread, and the job's upload shares the printer library's one file connection.
        with self._hand_lock:
            snapshot = self.printer.snapshot()
            whole = (snapshot.get('whole') is not False
                     and snapshot.get('state') != printer_module.UNREACHABLE)
            if not file_removal.may_remove(name, snapshot, whole, self._fresh(snapshot),
                                           self.hold, self.running_job_id,
                                           self._start_note_name()):
                return
            outcome, answer = delete(name)
        self.named_files.tried(name, outcome)
        if outcome == printer_module.REMOVED:
            text = f"removed {name} from the printer, as PenguinSlicer asked"
        elif outcome == printer_module.NOT_ON_PRINTER:
            text = f"{name} was not on the printer"
        else:
            text = (f"could not confirm that {name} was removed from the printer ({answer}); "
                    "trying again later")
        self._tell('file_removed', text, delivery=delivery, outcome=outcome,
                   detail=self._one_line(answer))

    def preflight(self):
        """Refuse an address the connector must not talk to.

        load_config and save_config deliberately do not enforce this -- a config file the
        connector cannot use must still be readable by `status` -- so the check belongs here,
        once, before the first request."""
        config_module.check_backend_url(self.config.backend_url)

    def stop(self):
        """Stop the loop and the job thread's waits. A job in flight ends at its next wait,
        unacknowledged, and is never started by this process (see _Stopped)."""
        self.stopping.set()

    def _check_stop(self):
        if self.stopping.is_set():
            raise _Stopped()

    def run_forever(self):
        """Never exits on a single failure; returns once stop() has been called."""
        self.preflight()
        while not self.stopping.is_set():
            try:
                self.tick()
            except Exception as e:                  # nothing may kill the loop
                self._fail('unexpected', repr(e))
                self._note_error(self._doing(), e)  # the traceback, in the log file only
            look = self.loop_watch.before() if self.loop_watch is not None else None
            self.sleep(self.tick_seconds)
            if look is not None:
                self.loop_watch.after(look, self.tick_seconds, self._doing())

    # -- handing a job on --------------------------------------------------------------

    def _maybe_start_job(self, job):
        """Hand a job to the job thread, unless this process has already dealt with it.

        The relay re-offers a handed-out job on every sync until it is acknowledged, so the
        guard runs on every sync and not only after a restart: the set of acknowledged ids
        covers a job already finished, a queued acknowledgement one whose answer is on its
        way, and running_job_id the one in flight. A re-offer carrying `cancel` reaches the
        running job as a cancel request. Decided under one lock, since a held sync's
        answer arrives on its own thread."""
        with self._hand_lock:
            self._hand_on(job)

    def _hand_on(self, job):
        job_id = job.get('id')
        if not job_id or job_id in self.acked_job_ids:
            return
        with self._lock:
            if job_id in self.pending_acks:
                return
        if job.get('cancel'):
            if job_id == self.running_job_id:
                if job_id not in self.cancel_requested:
                    self._tell('cancel_requested', f"job {job_id}: cancel requested; "
                               "stopping before the print starts", delivery=job_id)
                self.cancel_requested.add(job_id)
                return
            if self.running_job_id is None and not job.get('start_granted'):
                self._tell('cancelled_before_start',
                           f"job {job_id}: cancelled before it was started here",
                           delivery=job_id)
                self._ack(job_id, False, 'cancelled', code='delivery.cancelled')
                return
        if self.running_job_id is not None:
            # Once per deferred job, not once per sync: the relay re-offers it every five
            # seconds, and a log full of the same line hides everything else.
            if job_id != self.running_job_id and job_id not in self._deferred_logged:
                self._deferred_logged.add(job_id)
                self._tell('job_deferred', f"job {job_id} offered while "
                           f"{self.running_job_id} is still running; leaving it for the next "
                           "sync", delivery=job_id)
            return
        self._deferred_logged.discard(job_id)
        self.running_job_id = job_id
        size = job.get('size')
        self._say(ARRIVED)
        self._note('job_received', delivery=job_id,
                   size_bytes=size if isinstance(size, int) else None)
        self.executor.submit(self.handle_job, job)

    def _ack(self, job_id, ok, reason=None, *, code=None, detail=None, fields=None,
             wait=None, printer_file=None):
        """Acknowledge, and remember the job only when the answer was definite.

        A False answer means the relay no longer holds the job (404), which the connector
        treats as final rather than retrying. A RelayError is transient: the
        acknowledgement is queued and sent again after a backoff, and the id is NOT
        remembered, so the job is not lost if this process dies before it is delivered
        (the relay re-offers it, and a new process acknowledges from the printer's own
        report without uploading a second time).

        `detail` is cut to MAX_DETAIL_CHARS here, where every acknowledgement is built;
        `fields` are the figures the relay fills the failure's sentence with. `printer_file`,
        the name the job wrote (or may have written) on the printer, goes to a relay that
        lists `remove_files`, which names it back to remove once the job has ended; a job
        that ended before its upload names none."""
        detail = _capped(detail)
        if printer_file is None:
            printer_file = self._printer_files.get(job_id)
        extra = ({'printer_file': printer_file}
                 if printer_file and self._relay_can('remove_files') else {})
        # The printer's answer to the start, when the link heard one (unit 2N): the relay
        # reads a refusal from it (contracts/connector-relay.md, To be built).
        answered = getattr(self.printer, 'start_answer', None)
        start_answer = answered(job_id) if answered is not None else None
        if start_answer is not None:
            extra['start_answer'] = start_answer
        if job_id not in self._ended_reported:
            if len(self._ended_order) >= ACK_MEMORY:
                self._ended_reported.discard(self._ended_order.popleft())
            self._ended_order.append(job_id)
            self._ended_reported.add(job_id)
            with self._lock:
                progress = self.job_progress if self.job_progress and \
                    self.job_progress.get('id') == job_id else None
            self._note('job_ended', delivery=job_id, ok=bool(ok), code=code or '',
                       stage=(progress or {}).get('stage') or '')
            if not ok:
                # Once for each delivery job that ended before it printed, with the step.
                self._say(not_sent_line(code))
        try:
            held = self.relay.ack(job_id, ok, reason, code=code, detail=detail,
                                  fields=fields, **extra)
        except Unpaired:
            # Nobody is waiting for this answer any more: it is not queued.
            self._on_unpaired()
            return
        except RelayError as e:
            wait = retrying.next_wait(wait) if wait else self.retry_seconds
            jittered = self._jittered(wait)
            with self._lock:
                self.pending_acks[job_id] = {'ok': ok, 'reason': reason, 'code': code,
                                             'detail': detail, 'fields': fields,
                                             'wait': wait, 'printer_file': printer_file,
                                             'due': self.clock() + jittered}
            self._tell('ack_failed', f"could not acknowledge {job_id}: {e}; will try again "
                       f"in {jittered:.0f}s", delivery=job_id, wait_s=round(jittered, 1),
                       reason=telemetry_module.relay_reason(e))
            return
        self._remember_acked(job_id)
        self._tell('ack_sent', f"job {job_id}: PenguinSlicer has been told "
                   f"{'it started' if ok else 'it did not start: ' + str(reason)}",
                   delivery=job_id, ok=bool(ok), held=bool(held))
        if not held:
            self._tell('job_not_held', f"PenguinSlicer no longer holds job {job_id}; "
                       "treating it as finished", delivery=job_id)

    def _remember_acked(self, job_id):
        """Add an id to the bounded set of jobs this process has finished with."""
        if job_id in self.acked_job_ids:
            return
        if len(self._acked_order) >= ACK_MEMORY:
            self.acked_job_ids.discard(self._acked_order.popleft())
        self._acked_order.append(job_id)
        self.acked_job_ids.add(job_id)

    def handle_job(self, job):
        """Run one delivery job, and free the slot however it ends.

        The slot is cleared in a finally: a job that raises before its first acknowledgement
        -- a malformed job document, a printer link that throws -- must not leave the connector
        refusing every later job until someone restarts it. It is cleared only while this
        job still owns it, so a job finishing late cannot blank the slot of the one that
        has since taken it."""
        job_id = job.get('id')
        try:
            self._run_job(job)
        except _Stopped:
            self._tell('job_left_for_next_run', f"job {job_id}: the connector is stopping; "
                       "the next run takes the job up where PenguinSlicer and the printer say "
                       "it is", delivery=job_id)
        except _JobEnded:
            pass
        except Exception as e:
            # The traceback goes to the log file only; the report names the error.
            self.telling.note_error(self._doing(job_id), e, delivery=job_id,
                                    said=f"job {job_id} failed unexpectedly: {e!r}")
            if job_id and job_id not in self.acked_job_ids:
                self._ack(job_id, False, self._one_line(e), code='delivery.job_failed',
                          detail=self._one_line(repr(e)))
        finally:
            with self._lock:
                if self.job_progress and self.job_progress.get('id') == job_id:
                    self.job_progress = None
            self.cancel_requested.discard(job_id)
            self._printer_files.pop(job_id, None)
            if self.running_job_id == job_id:
                self.running_job_id = None

    # -- one delivery job ----------------------------------------------------------------

    def _stage(self, job_id, stage, **fields):
        with self._lock:
            self.job_progress = {'id': job_id, 'stage': stage, **fields}

    def _end(self, job_id, ok, reason=None, *, code=None, detail=None, fields=None):
        """Acknowledge and stop the job here."""
        self._ack(job_id, ok, reason, code=code, detail=detail, fields=fields)
        raise _JobEnded()

    def _cancelled(self, job_id):
        return job_id in self.cancel_requested

    def _interrupted(self, job_id):
        """Should a transfer stop now: the job cancelled, or the connector stopping."""
        return self._cancelled(job_id) or self.stopping.is_set()

    def _end_cancelled(self, job_id, remote_name=None):
        if remote_name is not None:
            self._remove_from_printer(job_id, remote_name)
        self._tell('cancelled', f"job {job_id}: cancelled; it was never started on the "
                   "printer", delivery=job_id)
        self._end(job_id, False, 'cancelled', code='delivery.cancelled')

    def _remove_from_printer(self, job_id, remote_name):
        delete = getattr(self.printer, 'delete', None)
        if delete is None:
            return
        # The line is worded from the printer's answer to the delete, never from a listing.
        outcome, answer = delete(remote_name)
        if outcome == printer_module.REMOVED:
            self._tell('file_removed', f"job {job_id}: removed {remote_name} from the "
                       "printer", delivery=job_id, outcome=outcome)
        elif outcome == printer_module.NOT_ON_PRINTER:
            self._tell('file_removed', f"job {job_id}: {remote_name} was not on the printer",
                       delivery=job_id, outcome=outcome)
        else:
            # "it answered" only for a reply; otherwise the answer says what happened.
            said = (f"it answered: {answer}" if printer_module.is_printer_reply(answer)
                    else answer)
            self._tell('file_removed', f"job {job_id}: warning: could not confirm that "
                       f"{remote_name} was removed from the printer ({said}); it is harmless "
                       "there, but can be deleted on its screen", delivery=job_id,
                       outcome=outcome)

    def _wait(self, job_id, seconds):
        """Wait in the job thread, a second at a time, ending early on a cancel."""
        end = self.clock() + seconds
        while self.clock() < end:
            self._check_stop()
            if self._cancelled(job_id):
                return True
            self.sleep(min(self.tick_seconds, end - self.clock()))
        self._check_stop()
        return self._cancelled(job_id)

    def _run_job(self, job):
        job_id = job['id']
        # The filename comes from the relay: it is made a plain file name, safe on every
        # operating system, before it becomes the name on the printer or on disk.
        remote_name = printer_module.suffixed_name(
            printer_module.safe_file_name(job['filename']), job_id)

        self._adopt_previous_start(job)
        # 1. The printer is already printing this job: a connector that died after the start
        #    command must not print the part a second time.
        if self._acknowledge_if_going(
                job_id, remote_name,
                note=f"the printer already has {remote_name}; not uploading it again"):
            return
        # 2. A start was granted before (to an earlier run of this connector, or to another
        #    connector with the same pairing): whatever happened, never start it again. The
        #    hold is rebuilt from the gate's age, as the relay measured it. The note in the
        #    connector's home naming this job means the same, whatever the relay says. A job
        #    with a start granted and no `previous_start` is the relay's last start on this
        #    printer, so a damaged or out-of-date note gives way to it.
        if job.get('start_granted') and not isinstance(job.get('previous_start'), dict):
            self._note_overtaken(job_id, remote_name, job.get('start_granted_age_s'))
        if job.get('start_granted') or (self.hold is not None
                                        and self.hold.job_id == job_id):
            self._tell('start_already_granted', f"job {job_id}: the start was already "
                       "granted, so it is never started again from here; waiting for the "
                       "printer to report it", delivery=job_id)
            # A start granted means the file was uploaded: its acknowledgement names it.
            self._printer_files[job_id] = remote_name
            self._stage(job_id, 'starting')
            self._await_start(job_id, remote_name,
                              self._rebuilt_hold(job_id, remote_name,
                                                 job.get('start_granted_age_s')))
            return
        if job.get('cancel'):
            self._end_cancelled(job_id)
        # The filament source, as the relay chose it: left out is the external spool, and
        # the start command as built. A place the start cannot name is refused here, before
        # anything is fetched or uploaded.
        source = job.get('print_from', printer_module.EXTERNAL)
        try:
            printer_module.start_fields(source)
        except printer_module.Unnamable as e:
            self._end(job_id, False, 'the printer connector cannot start a print from the '
                      'chosen filament source', code='delivery.filament_source_unnamable',
                      detail=f'{self._one_line(e)}; not uploaded')

        self._await_free_printer(job_id)                                 # 3
        dest = os.path.join(self.download_dir, remote_name)
        try:
            self._download(job_id, job, dest)                            # 4
            self._upload(job_id, dest, remote_name)                      # 5
        finally:
            self._discard(dest)
        self._before_start(job, remote_name)                             # 5a
        self._gate(job_id, remote_name)                                  # 6
        self._start(job_id, remote_name,                                 # 7
                    job['print_from'] if 'print_from' in job else None)

    def _whole_report(self):
        """Ask the printer for a whole report, through the link's one method for it
        (`whole_report`, behind which unit 2N's gate sits); a stand-in link with only
        `request_report` is asked that."""
        request = getattr(self.printer, 'whole_report', None) or \
            getattr(self.printer, 'request_report', None)
        if request is not None:
            request()

    def _before_start(self, job, remote_name):
        """The link's word before the start gate (`before_start(job)`): None goes on; a
        refusal `{"code", "reason", "detail"}` removes the file and ends the job unstarted
        with its code, before the gate is asked, so no start is ever granted for it."""
        ask = getattr(self.printer, 'before_start', None)
        refusal = ask(job) if ask is not None else None
        if not refusal:
            return
        job_id = job['id']
        self._remove_from_printer(job_id, remote_name)
        self._end(job_id, False, refusal.get('reason') or 'not started',
                  code=refusal.get('code') or 'delivery.job_failed',
                  detail=refusal.get('detail'))

    def _rebuilt_hold(self, job_id, remote_name, age_s):
        """A StartHold for a start this process did not send, `age_s` after the gate. When
        this process already holds the printer for this job (from the note in its home, or
        its own command), that hold is kept (it knows whether the command went); one
        rebuilt from the note takes the gate's age."""
        now = self.clock()
        usable = (isinstance(age_s, (int, float)) and not isinstance(age_s, bool)
                  and age_s >= 0)
        age = float(age_s) if usable else 0.0
        hold = self.hold
        if hold is not None and hold.job_id == job_id:
            if usable and not hold.sent_here:
                hold.take_age(age, now)
            return hold
        return StartHold(job_id, remote_name, now - age, sent_here=False, now=now)

    def _adopt_previous_start(self, job):
        """A restarted connector has no hold in memory: the relay names the printer's last
        start granted (`previous_start`), and an earlier job this process has not settled
        holds the printer until the evidence settles it."""
        previous = job.get('previous_start')
        if not isinstance(previous, dict):
            return
        previous_id = previous.get('id')
        if (not isinstance(previous_id, str) or previous_id == job.get('id')
                or previous_id in self.acked_job_ids
                or not isinstance(previous.get('filename'), str)):
            return
        name = printer_module.suffixed_name(
            printer_module.safe_file_name(previous['filename']), previous_id)
        if previous.get('ended') is True:
            # The relay followed that print to the printer's own report of its end: it is
            # settled, and a hold this process rebuilt for it goes too. So does a hold from
            # a note naming another start: the relay's last start is the note's or a later
            # one, granted only once the note's had settled (`_note_overtaken`).
            hold = self.hold
            if hold is not None and not hold.sent_here and (
                    hold.job_id == previous_id or hold.recorded):
                self._drop_hold(hold)
            self._tell('earlier_print_ended', f"job {job.get('id')}: the printer's earlier "
                       f"print {name} (job {previous_id}) has ended, as PenguinSlicer saw",
                       delivery=job.get('id'))
            return
        if self.hold is not None:
            if self._note_overtaken(previous_id, name, previous.get('age_s')):
                return
            # The note already holds the printer for that start: take the gate's age.
            age = previous.get('age_s')
            if (self.hold.job_id == previous_id and not self.hold.sent_here
                    and isinstance(age, (int, float)) and not isinstance(age, bool)
                    and age >= 0):
                self.hold.take_age(float(age), self.clock())
            return
        self.hold = self._rebuilt_hold(previous_id, name, previous.get('age_s'))
        self._tell('earlier_start_held', f"job {job.get('id')}: the printer was sent {name} "
                   f"(job {previous_id}) before this process started; no other print starts "
                   "until the printer shows what became of it", delivery=job.get('id'))

    def _note_overtaken(self, job_id, remote_name, age_s):
        """The relay names `job_id` as the printer's last start granted. A hold from a note
        that is damaged, or that names another job, gives way to it: a note is written only
        after its own grant, so the relay's last grant is the note's start or a later one,
        and a later one was granted only once the note's start had settled. The printer
        stays held, now by the start the relay names, whose own evidence settles it; the
        note is removed when it does. True when the hold was replaced."""
        hold = self.hold
        if (hold is None or not hold.recorded or hold.sent_here
                or (hold.remote_name is not None and hold.job_id == job_id)):
            return False
        replaced = self._rebuilt_hold(job_id, remote_name, age_s)
        replaced.recorded = True
        self.hold = replaced
        self._tell('start_note_overtaken', "the note of the last start command "
                 + ('could not be read' if hold.remote_name is None
                    else f'names an earlier start ({hold.remote_name}, job {hold.job_id})')
                 + f"; PenguinSlicer's last start on this printer is {remote_name} (job "
                 f"{job_id}), so the printer is held for that one until it shows what became "
                 "of it", delivery=job_id)
        return True

    def _watch_foreign_hold(self, job_id, snapshot):
        """Feed a picture to a hold left by another delivery job. True while it holds."""
        hold = self.hold
        if hold is None or hold.job_id == job_id:
            return False
        outcome = hold.watch(snapshot, self.clock(), self._fresh(snapshot))
        if outcome is None:
            return True
        self._drop_hold(hold)
        if hold.remote_name is None:
            self._tell('earlier_start_settled', "the start command of the unreadable note is "
                       "settled: " + ('the printer is printing a file' if outcome == 'going'
                                      else 'the printer showed no print going'),
                       outcome=outcome)
            return False
        self._tell('earlier_start_settled', f"the earlier start of {hold.remote_name} (job "
                   f"{hold.job_id}) is settled: "
                   + {'going': 'the printer is printing it',
                      'ended': 'the printer reports it ended',
                      'no_print': 'the printer did not start it'}[outcome],
                   outcome=outcome, delivery=hold.job_id)
        return False

    def _await_free_printer(self, job_id, remote_name=None):
        """Wait for a free printer: a whole, fresh picture (younger than
        FRESH_REPORT_SECONDS) that shows no print going on (idle, or its last print ended,
        well or badly), with no earlier start command still holding the printer. Called
        when the job arrives, between upload attempts, and after the upload, before the
        start gate is asked -- so every wait comes before the gate, where a cancel still
        ends the job, and two different files can never overlap on a printer that went
        quiet or was slow to show the last print.

        Without a whole, fresh picture (the printer unreachable, its status stream quiet,
        or only partial documents since the connector connected) the printer is asked for a
        whole report every REPORT_REQUEST_SECONDS, and the job waits in the stage
        `waiting_for_printer`; held by an earlier start, in `waiting_for_earlier_print`.
        After PRINTER_WAIT_SECONDS of that the job ends unstarted. A fresh report of a print
        going on, or of a state this version does not know, ends it unstarted at once. With
        `remote_name`, the uploaded file is removed from the printer whenever it ends."""
        waited_from = self.clock()
        last_log = None
        last_request = None
        # What the printer said during this wait, for the reason if it ends: the seconds
        # of whole, fresh pictures, and when the last one came.
        fresh_s = 0.0
        last_fresh_at = None
        last_look = None
        while True:
            if self._cancelled(job_id):
                self._end_cancelled(job_id, remote_name)
            snapshot = self.printer.snapshot()
            state = snapshot.get('state')
            held = self._watch_foreign_hold(job_id, snapshot)
            now = self.clock()
            if self._fresh(snapshot):
                if last_look is not None and last_fresh_at == last_look:
                    fresh_s += now - last_look
                last_fresh_at = now
                self._refuse_if_not_free(job_id, snapshot, remote_name)
                if not held:
                    return snapshot
            last_look = now
            waited = now - waited_from
            if waited >= PRINTER_WAIT_SECONDS:
                self._end_unstarted_after_wait(job_id, remote_name, snapshot, held,
                                               waited, fresh_s, last_fresh_at)
            if held and last_fresh_at is not None and now - last_fresh_at <= HELD_WORD_SECONDS:
                # One stage while the printer speaks now and then: a report that has aged
                # past its freshness between two of a slow printer's reports is asked for
                # again here, without changing the stage the user reads. A printer quiet
                # for longer is the wait for the printer.
                self._stage(job_id, 'waiting_for_earlier_print')
                if not self._fresh(snapshot) and (
                        last_request is None or now - last_request >= REPORT_REQUEST_SECONDS):
                    last_request = now
                    self._whole_report()
                if last_log is None or now - last_log >= LOG_EVERY:
                    last_log = now
                    what =(f"{self.hold.remote_name}, sent before this one"
                            if self.hold.remote_name is not None
                            else "the start command named in an unreadable note")
                    self._tell('waiting_for_earlier_print', f"job {job_id}: waiting for the "
                               f"printer to show what became of {what} ({int(waited)}s so far)",
                               delivery=job_id, waited_s=int(waited))
                self._wait(job_id, PRINTER_POLL_SECONDS)
                continue
            self._stage(job_id, 'waiting_for_printer')
            if last_request is None or now - last_request >= REPORT_REQUEST_SECONDS:
                last_request = now
                self._whole_report()
            if last_log is None or now - last_log >= LOG_EVERY:
                last_log = now
                if state == printer_module.UNREACHABLE:
                    self._tell('waiting_for_printer', f"job {job_id}: waiting for the printer "
                               f"to answer ({int(waited)}s so far)", delivery=job_id,
                               waited_s=int(waited), printer_state=state)
                else:
                    self._tell('waiting_for_printer', f"job {job_id}: waiting for a fresh "
                               f"report from the printer (its last is "
                               f"{snapshot.get('report_age_s')} s old) before going on "
                               f"({int(waited)}s so far)", delivery=job_id,
                               waited_s=int(waited), printer_state=state,
                               report_age_s=snapshot.get('report_age_s'))
            self._wait(job_id, PRINTER_POLL_SECONDS)

    def _end_unstarted_after_wait(self, job_id, remote_name, snapshot, held, waited,
                                  fresh_s, last_fresh_at):
        """PRINTER_WAIT_SECONDS without a free printer: end the job unstarted, with the
        reason that is true. An earlier start still holding the printer is the reason
        whenever the printer answered at all during the wait (a printer that answers on and
        off is not "unreachable for ten minutes"); a printer that never answered is. (With
        no hold, the first whole, fresh picture ends the wait, so a printer that answered
        at all and no hold never reach here.)"""
        minutes = int(PRINTER_WAIT_SECONDS // 60)
        now = self.clock()
        if remote_name is not None:
            self._remove_from_printer(job_id, remote_name)
        last = (f"the last report: {self._snapshot_detail(snapshot)}, "
                f"{snapshot.get('report_age_s')!r} s old")
        if last_fresh_at is None:
            answered = f'no whole, fresh report from the printer in the {int(waited)} s waited'
        else:
            answered = (f'whole, fresh reports from the printer for {int(fresh_s)} s of the '
                        f'{int(waited)} s waited, the last {int(now - last_fresh_at)} s ago')
        if held and last_fresh_at is not None:
            hold = self.hold
            what = (f'job {hold.job_id} ({hold.remote_name})' if hold.remote_name
                    else 'the file named in an unreadable note')
            sent = 'was sent' if hold.start_known else 'may have been sent'
            self._end(job_id, False,
                      f'the printer did not show within {minutes} min what became of the '
                      'print sent before this one',
                      code='delivery.earlier_start_unsettled',
                      detail=f'{what} {sent} a start command {int(now - hold.sent_at)} s '
                             f'ago; {int(hold.counted)} s of the {int(hold.required)} s of '
                             'whole, fresh reports that settle it have come, none showing '
                             f'that print going; {answered}; {last}',
                      fields={'minutes': minutes})
        # Here the printer gave no whole, fresh picture in the whole wait: one would have
        # freed it (no hold) or made the hold the reason (above).
        self._end(job_id, False, f'the printer did not answer for {minutes} min',
                  code='delivery.printer_unreachable_at_start',
                  detail=f'{answered}; {last}', fields={'minutes': minutes})

    def _refuse_if_not_free(self, job_id, snapshot, remote_name):
        """End the job unstarted when a fresh picture shows a print going on, or a main
        state this version does not know (a picture with no main state is never fresh, so
        it never reaches here). With `remote_name`, the uploaded file is removed."""
        state = snapshot.get('state')
        if remote_name is not None and self._acknowledge_if_going(job_id, remote_name,
                                                                   snapshot):
            raise _JobEnded()
        if state in _GOING:
            fields = self._busy_fields(snapshot)
            if remote_name is not None:
                self._remove_from_printer(job_id, remote_name)
                reason = f"someone started {fields['name']} at the printer before this print"
            else:
                reason = f"the printer is busy with {fields['name']}"
                if 'percent' in fields:
                    reason += f" at {fields['percent']} percent"
            self._end(job_id, False, reason, code='delivery.printer_busy_at_start',
                      detail=self._snapshot_detail(snapshot), fields=fields)
        if state == printer_module.UNRECOGNISED_STATE:
            value = snapshot.get('unrecognised') or f'state {state!r}'
            if remote_name is not None:
                self._remove_from_printer(job_id, remote_name)
            self._tell('printer_state_unrecognised', f"job {job_id}: the printer reports "
                       f"something this version does not know ({value}); the print is not "
                       "started", delivery=job_id, value=str(value))
            self._end(job_id, False,
                      f'the printer reported something this version does not know: '
                      f'{value}', code='delivery.printer_state_unrecognised_at_start',
                      detail=f'{value}; {self._snapshot_detail(snapshot)}')

    def _download(self, job_id, job, dest):
        self._stage(job_id, 'downloading')
        self._tell('fetching', f"job {job_id}: downloading the sliced file", delivery=job_id)
        size = job.get('size') if isinstance(job.get('size'), int) else None

        def progress(received, total):
            self._stage(job_id, 'downloading', bytes_sent=received, bytes_total=total)

        wait = self.retry_seconds
        attempt = 0
        tries = 0               # every try, answered or not, for telemetry's reports
        began = self.clock()
        unreachable_since = None
        while attempt < DOWNLOAD_ATTEMPTS:
            tries += 1
            try:
                self.relay.download(job['download_path'], dest, size=size,
                                    sha256=job.get('sha256'), progress=progress,
                                    cancelled=lambda: self._interrupted(job_id))
                self._note('fetch_done', delivery=job_id,
                           took_ms=int((self.clock() - began) * 1000),
                           bytes=self._size_of(dest), attempts=tries)
                return
            except Cancelled:
                self._check_stop()
                self._end_cancelled(job_id)
            except RelayError as e:
                self._note('fetch_failed', delivery=job_id, attempt=tries,
                           reason=self._one_line(e), detail=self._one_line(repr(e)))
                self._fetch_failed(job_id, e, attempt, unreachable_since)
                if isinstance(e, RelayUnreachable):
                    if unreachable_since is None:
                        unreachable_since = self.clock()
                else:
                    attempt += 1
                    unreachable_since = None
                wait = self._fetch_wait(job_id, e, wait)

    def _fetch_failed(self, job_id, e, attempt, unreachable_since):
        """End the delivery job when its fetch has failed for good. No answer from the relay
        itself (most often a deploy of the front server) is waited for as the start gate
        is, for up to GATE_WAIT_SECONDS, and counts as no attempt: only a fetch the relay
        answered counts toward the three, and an answered fetch shows the relay is back, so
        a later outage is waited for its own ten minutes."""
        if isinstance(e, RelayUnreachable):
            if (unreachable_since is not None
                    and self.clock() - unreachable_since >= GATE_WAIT_SECONDS):
                self._end(job_id, False, self._one_line(e), code='delivery.download_failed',
                          detail=f'PenguinSlicer could not be reached for '
                                 f'{int(GATE_WAIT_SECONDS // 60)} minutes; last: '
                                 f'{self._one_line(e)}')
            return
        if attempt + 1 == DOWNLOAD_ATTEMPTS:
            corrupt = isinstance(e, DownloadCorrupt)
            self._end(job_id, False, self._one_line(e),
                      code='delivery.download_corrupt' if corrupt
                      else 'delivery.download_failed',
                      detail=f'{DOWNLOAD_ATTEMPTS} attempts; last: {self._one_line(e)}')

    def _fetch_wait(self, job_id, e, wait):
        """The wait before the next try at the fetch; a cancel during it ends the job."""
        pause = self._jittered(wait)
        if isinstance(e, RelayUnreachable):
            self._tell('fetch_retry', f"job {job_id}: waiting for PenguinSlicer before "
                       f"fetching the sliced file ({self._one_line(e)}); asking again in "
                       f"{pause:.0f}s", delivery=job_id, wait_s=round(pause, 1),
                       answered=False)
        else:
            self._tell('fetch_retry', f"job {job_id}: the download did not work "
                       f"({self._one_line(e)}); trying again in {pause:.0f}s",
                       delivery=job_id, wait_s=round(pause, 1), answered=True)
        if self._wait(job_id, pause):
            self._end_cancelled(job_id)
        return retrying.next_wait(wait)

    @staticmethod
    def _size_of(path):
        try:
            return os.path.getsize(path)
        except OSError:
            return None

    def _upload(self, job_id, dest, remote_name):
        self._tell('uploading', f"job {job_id}: uploading to the printer as {remote_name}",
                   delivery=job_id)
        # From the first byte the file may be on the printer: every acknowledgement from
        # here names it, so the relay can name it back to remove whatever became of it.
        self._printer_files[job_id] = remote_name

        def progress(sent, total):
            self._stage(job_id, 'uploading', bytes_sent=sent, bytes_total=total)

        self._stage(job_id, 'uploading', bytes_sent=0, bytes_total=os.path.getsize(dest))
        wait = self.retry_seconds
        began = self.clock()
        for attempt in range(1, UPLOAD_ATTEMPTS + 1):
            try:
                note = self.printer.upload(dest, remote_name, progress=progress,
                                           cancelled=lambda: self._interrupted(job_id))
                self._tell('uploaded', f"job {job_id}: uploaded; {note}", delivery=job_id)
                tls = getattr(self.printer, 'upload_tls_version', None)
                self._note('upload_done', delivery=job_id,
                           took_ms=int((self.clock() - began) * 1000),
                           bytes=self._size_of(dest), attempts=attempt,
                           tls_version=tls if isinstance(tls, str) else None)
                return
            except printer_module.UploadCancelled:
                if self.stopping.is_set():
                    self._remove_from_printer(job_id, remote_name)
                    raise _Stopped()
                self._end_cancelled(job_id, remote_name)
            except (printer_module.UploadFailed, OSError) as e:
                detail = getattr(e, 'detail', '') or self._one_line(repr(e))
                self._note('upload_failed', delivery=job_id, attempt=attempt,
                           reason=self._one_line(e), detail=detail)
                if attempt == UPLOAD_ATTEMPTS:
                    self._remove_from_printer(job_id, remote_name)
                    self._end(job_id, False, self._one_line(e), code='delivery.upload_failed',
                              detail=f'{UPLOAD_ATTEMPTS} attempts; last: {detail}')
                pause = self._jittered(wait)
                self._tell('upload_retry', f"job {job_id}: the upload did not work "
                           f"({self._one_line(e)}); trying again in {pause:.0f}s",
                           delivery=job_id, attempt=attempt, wait_s=round(pause, 1))
                if self._wait(job_id, pause):
                    self._end_cancelled(job_id, remote_name)
                self._await_free_printer(job_id, remote_name)
                self._stage(job_id, 'uploading', bytes_sent=0,
                            bytes_total=os.path.getsize(dest))
                wait = retrying.next_wait(wait)

    def _gate(self, job_id, remote_name):
        """Ask the relay's start gate until it answers. A file is started only on its yes:
        a cancel, an unknown job, or a relay that cannot be reached for GATE_WAIT_SECONDS
        each mean it is never started.

        Before each ask the printer must be free on a whole, fresh picture (a wait for one
        is cancellable, and the gate is not asked meanwhile), and is asked for a whole
        report, so its answer arrives while the gate's answer travels: the one look after
        the gate then finds a fresh picture whenever the printer is answering."""
        started = self.clock()
        wait = self.retry_seconds
        while True:
            self._check_stop()
            self._await_free_printer(job_id, remote_name)
            self._whole_report()
            self._stage(job_id, 'starting')
            asked = self.clock()
            try:
                outcome = self.relay.start_gate(job_id, self.instance)
            except Unpaired:
                # The group unpaired this connector: the file is never started from here.
                self._on_unpaired()
                self._remove_from_printer(job_id, remote_name)
                self._tell('not_started_unpaired', f"job {job_id}: not started: "
                           "PenguinSlicer no longer accepts this connector for the printer",
                           delivery=job_id)
                raise _JobEnded()
            except RelayError as e:
                self._note('gate_answered', delivery=job_id, outcome='unreachable',
                           took_ms=int((self.clock() - asked) * 1000))
                if self.clock() - started >= GATE_WAIT_SECONDS:
                    self._remove_from_printer(job_id, remote_name)
                    self._end(job_id, False, 'PenguinSlicer could not be reached to start the print',
                              code='delivery.job_failed', detail=self._one_line(e))
                pause = self._jittered(wait)
                self._tell('gate_retry', f"job {job_id}: waiting for PenguinSlicer before "
                           f"starting the print ({self._one_line(e)}); asking again in "
                           f"{pause:.0f}s", delivery=job_id, wait_s=round(pause, 1))
                self._wait(job_id, pause)
                wait = retrying.next_wait(wait)
                continue
            self._note('gate_answered', delivery=job_id, outcome=outcome,
                       took_ms=int((self.clock() - asked) * 1000))
            if outcome == 'start':
                self._gate_yes_at = self.clock()
                return
            if outcome == 'cancelled':
                self._end_cancelled(job_id, remote_name)
            if outcome == 'unknown':
                self._remove_from_printer(job_id, remote_name)
                self._tell('not_started_not_held', f"job {job_id}: PenguinSlicer no longer "
                           "holds this job, so it is not started", delivery=job_id)
                raise _JobEnded()
            # refused: another connector process holds the start.
            self._tell('start_held_elsewhere', f"job {job_id}: another connector holds the "
                       "start of this job; not starting it here", delivery=job_id)
            self._await_start(job_id, remote_name)
            return

    def _start(self, job_id, remote_name, source=None):
        """Past the gate: one look, no wait, then the start command or none at all.

        Every wait came before the gate, where a cancel still ends the job. Here the
        printer's picture is read once: on a free printer the command goes; otherwise it
        does not, the file is removed, and the failure is acknowledged with a code that
        says the print was not started -- which is true.

        `source` is the job's `print_from` (None: the job named none, and the command is
        sent as built). An AMS slot is looked for in the same picture (`_slot_empty`)."""
        snapshot = self.printer.snapshot()
        # Started already (by another connector with the same pairing, say): never again.
        if self._acknowledge_if_going(
                job_id, remote_name, snapshot,
                note=f"the printer is already printing {remote_name}; not starting it again"):
            raise _JobEnded()
        held = self._watch_foreign_hold(job_id, snapshot)
        if not self._fresh(snapshot):
            self._remove_from_printer(job_id, remote_name)
            self._end(job_id, False, 'the printer stopped answering just before the start',
                      code='delivery.printer_unreachable_at_start',
                      detail=f'past the start gate, no whole, fresh report: '
                             f'{self._snapshot_detail(snapshot)}, '
                             f"{snapshot.get('report_age_s')!r} s old; not started")
        self._refuse_if_not_free(job_id, snapshot, remote_name)
        if held:
            self._remove_from_printer(job_id, remote_name)
            hold = self.hold
            self._end(job_id, False, 'an earlier start still holds the printer',
                      code='delivery.earlier_start_unsettled',
                      detail=f'job {hold.job_id} '
                             + ('was sent' if hold.start_known else 'may have been sent')
                             + ' a start command and the printer has not shown what became '
                             'of it; not started')
        if self._slot_empty(job_id, source, snapshot):
            self._remove_from_printer(job_id, remote_name)
            self._end(job_id, False, 'the chosen filament slot holds no spool',
                      code='delivery.filament_source_empty_at_start',
                      detail=f"AMS unit {source['unit']} slot {source['slot']} has no "
                             "material in the printer's report; not started")
        self._stage(job_id, 'starting')
        # The last moment a stop can come in before the command: after it, never.
        self._check_stop()
        # The note goes to the disk before the command, so a connector that dies from here on
        # still holds the printer when it starts again, whatever the relay remembers.
        try:
            self._note_start(job_id, remote_name, start_record.SENDING)
        except OSError as e:
            self._note_error('starting_print', e, delivery=job_id)
            self._remove_from_printer(job_id, remote_name)
            self._end(job_id, False,
                      'could not save the note of the start command, so it was not sent',
                      code='delivery.start_not_recorded',
                      detail=f'{self.start_record_path}: {self._one_line(e)}; not started')
        self._tell('starting', f"job {job_id}: starting the print", delivery=job_id)
        before_state = snapshot.get('state')
        try:
            accepted = (self.printer.start(remote_name) if source is None
                        else self.printer.start(remote_name, source))
        except Exception as e:
            # The command may or may not have reached the printer: never send it twice.
            # The printer's own report decides.
            self.telling.note_error('starting_print', e, delivery=job_id,
                                    said=f"job {job_id}: the start command may not have "
                                    f"reached the printer ({self._one_line(e)}); waiting for "
                                    "the printer to report it")
            accepted = True
        if not accepted:
            # Refused: nothing holds the printer, so the note goes.
            if self.start_record_path is not None:
                start_record.clear(self.start_record_path)
            self._end(job_id, False, 'the printer refused the print start command',
                      code='delivery.start_refused')
        try:
            self._note_start(job_id, remote_name, start_record.SENT)
        except OSError as e:
            # The note that says "sending" stays: a restarted connector still holds the
            # printer, and only says less than it could about whether the command went.
            self._tell('start_note_not_marked', f"job {job_id}: could not mark the note of "
                       f"the start command as sent ({self._one_line(e)}); it still holds the "
                       "printer", delivery=job_id)
        hold = StartHold(job_id, remote_name, self.clock(), sent_here=True,
                         before_state=before_state,
                         recorded=self.start_record_path is not None)
        self.hold = hold
        self._first_status_seen = False
        self.sighting.started(job_id)
        self._note('start_sent', delivery=job_id,
                   after_gate_ms=None if self._gate_yes_at is None
                   else int((hold.sent_at - self._gate_yes_at) * 1000))
        self._stage(job_id, 'starting', start_sent=True)
        self._tell('start_accepted', f"job {job_id}: start accepted; waiting for the printer "
                   f"to report {remote_name}", delivery=job_id)
        self._await_start(job_id, remote_name, hold)

    def _slot_empty(self, job_id, source, snapshot):
        """The one look after the gate for a chosen AMS slot: True only when the merged
        printer's report lists the slot's tray and it holds no material
        (`printer.slot_look`). A slot not known starts the print, said in the note
        `filament_source_not_seen`: the look fails open, and never stands between the
        relay's tables and a send. The external spool is not looked for."""
        if not isinstance(source, dict) or source.get('kind') != 'ams':
            return False
        look, why = printer_module.slot_look(snapshot.get('printer_report'), source)
        if look == printer_module.SLOT_NOT_KNOWN:
            self._note('filament_source_not_seen', delivery=job_id, why=why,
                       unit=source['unit'], slot=source['slot'])
        return look == printer_module.SLOT_EMPTY

    def _await_start(self, job_id, remote_name, hold=None):
        """Hold the printer and wait for the evidence of what became of the start command
        (see "How a start is decided" in README-details.md): the print seen going, a proven end of
        ours, or START_SETTLE_SECONDS of whole, fresh pictures that do not show our print.
        A start that silently did nothing is reported, never shown as a success, and an end
        left over from the previous print is never taken for ours.

        While the printer is unreachable or its picture is old or not whole, nothing is
        counted -- it may be printing our file -- and it is asked for a whole report every
        REPORT_REQUEST_SECONDS. A wait with no end is honest here: the relay marks the job
        stale, and the job goes on the moment the printer speaks. After START_SLOW_SECONDS
        the stage says the printer has the file and has not shown the print yet."""
        if hold is None:
            hold = self._rebuilt_hold(job_id, remote_name, None)
        if self.hold is None or self.hold.job_id == job_id:
            self.hold = hold
        last_request = None
        last_log = None
        last_slow_log = None
        last_hold_check = self.clock()
        asked_s = 0.0
        while True:
            self._check_stop()
            snapshot = self.printer.snapshot()
            now = self.clock()
            fresh = self._fresh(snapshot)
            self._note_first_status(job_id, remote_name, hold, snapshot, now, fresh)
            outcome = hold.watch(snapshot, now, fresh, asked_s=asked_s)
            asked_s = 0.0
            if outcome is not None:
                self._drop_hold(hold)
                self._settled(job_id, remote_name, hold)
            if now - last_hold_check >= HOLD_CHECK_SECONDS:
                last_hold_check = now
                still_holds = self._relay_still_holds(job_id)
                asked_s = self.clock() - now      # the ask may take the client's timeout
                if not still_holds:
                    # The caller stopped following it, or the relay dropped it: nobody
                    # waits for this answer any more. The file is left where it is (it may
                    # be printing). The hold stays: the next delivery job waits for it to
                    # settle before its own start command can go.
                    self._tell('job_not_held', f"job {job_id}: PenguinSlicer no longer holds "
                               "this job; no longer waiting for the printer to report it (the "
                               "printer stays held until it shows what became of the start)",
                               delivery=job_id)
                    raise _JobEnded()
            if not fresh:
                if last_request is None or now - last_request >= REPORT_REQUEST_SECONDS:
                    last_request = now
                    self._whole_report()
                if last_log is None or now - last_log >= LOG_EVERY:
                    last_log = now
                    self._tell('waiting_for_start', f"job {job_id}: waiting for the printer "
                               "to report the print; it is not answering just now, so the wait "
                               "is not counted", delivery=job_id, answering=False)
            waited = now - hold.sent_at
            if waited >= START_SLOW_SECONDS:
                # `start_sent` only when this process knows the command went: a hold
                # rebuilt after a restart may stand for a command that was never sent.
                self._stage(job_id, 'start_not_shown', start_sent=hold.start_known,
                            waited_s=int(waited))
                if last_slow_log is None or now - last_slow_log >= LOG_EVERY:
                    last_slow_log = now
                    self._tell('waiting_for_start', f"job {job_id}: the printer has "
                               f"{remote_name} and has not shown the print yet ({int(waited)}s "
                               f"since the start command, {int(hold.counted)}s of fresh reports "
                               "without it)", delivery=job_id, answering=True,
                               waited_s=int(waited), counted_s=int(hold.counted))
            self.sleep(self.start_poll_seconds)

    def _note_first_status(self, job_id, remote_name, hold, snapshot, now, fresh):
        """`first_status_after_start`: the first whole, fresh status document the printer
        sent after this process's start command, with how long it took to come and whether
        it showed the print: the timing the session at the H2S is to measure, from every
        printer. Only a hold whose command this process sent counts: `_rebuilt_hold` hands
        back the latest hold, whose `sent_at` is that command's moment, or one marked not
        sent here."""
        if self._first_status_seen or not hold.sent_here or not fresh:
            return
        age = snapshot.get('report_age_s')
        spoke_at = now - age if isinstance(age, (int, float)) else now
        if spoke_at < hold.sent_at:
            return                      # the document came before the command
        self._first_status_seen = True
        state = snapshot.get('state')
        self._note('first_status_after_start', delivery=job_id,
                   after_ms=int((spoke_at - hold.sent_at) * 1000), printer_state=state,
                   shows_print=bool(state in _GOING
                                    and printer_module.reports_file(snapshot, remote_name)),
                   stage_code=snapshot.get('stage_code')
                   if isinstance(snapshot.get('stage_code'), int) else None)

    def _settled(self, job_id, remote_name, hold):
        """Acknowledge what the evidence says became of the start command."""
        snapshot = hold.evidence
        if hold.outcome == 'going':
            self._ack(job_id, True)
            raise _JobEnded()
        if hold.outcome == 'ended':
            if snapshot.get('state') == printer_module.FINISHED:
                self._ack(job_id, True)
                raise _JobEnded()
            numbers = self._fault_numbers(snapshot)
            self._end(job_id, False, f"printer error: {numbers or 'unknown'}",
                      code='delivery.printer_error_at_start',
                      detail=self._snapshot_detail(snapshot),
                      fields={'error': numbers})
        seconds = int(START_SETTLE_SECONDS)
        if hold.other is not None:
            name = printer_module.strip_job_suffix(hold.other.get('file') or '')
            self._end(job_id, False, f'the printer started {name} instead',
                      code='delivery.start_other_file',
                      detail=self._snapshot_detail(hold.other), fields={'name': name})
        self._end(job_id, False, f'the printer did not start the file within {seconds}s',
                  code='delivery.start_timeout',
                  detail=f'{int(hold.counted)} s of whole, fresh reports from the printer '
                         + ('after the start command' if hold.start_known
                            else 'after the start gate (this process cannot know whether '
                                 'the start command was sent)')
                         + f' never showed {remote_name}; the last: '
                         f'{self._snapshot_detail(snapshot)}',
                  fields={'seconds': seconds})

    def _relay_still_holds(self, job_id):
        """Does the relay still hold this job? Asked through the start gate, which answers
        'unknown' once the relay no longer holds it. Any other answer, or no answer, is
        taken as yes: only the relay's own word ends the wait."""
        try:
            return self.relay.start_gate(job_id, self.instance) != 'unknown'
        except Unpaired:
            self._on_unpaired()
            return False
        except RelayError:
            return True

    @staticmethod
    def _fresh(snapshot):
        """Is this snapshot a whole, fresh picture: the printer's own recent word, with its
        main state reported since the connector connected?"""
        if snapshot.get('state') == printer_module.UNREACHABLE:
            return False
        if snapshot.get('whole') is False:
            return False
        age = snapshot.get('report_age_s')
        return not isinstance(age, (int, float)) or age <= FRESH_REPORT_SECONDS

    @staticmethod
    def _busy_fields(snapshot):
        fields = {'name': printer_module.strip_job_suffix(snapshot.get('file') or '')
                  or 'a file'}
        if isinstance(snapshot.get('percent'), int):
            fields['percent'] = snapshot['percent']
        return fields

    def _acknowledge_if_going(self, job_id, remote_name, snapshot=None, *, note=None):
        """Acknowledge when a whole, fresh picture shows our file going (or waiting for a
        person). `note` is logged when it does. An end naming our file is not enough here:
        only StartHold can tell this print's end from one left over before its start.

        The file name carries the job id, so this cannot mistake the previous print for
        ours -- which is what lets a restarted connector recognise a job it already started."""
        if snapshot is None:
            snapshot = self.printer.snapshot()
        if not (self._fresh(snapshot) and snapshot.get('state') in _GOING
                and printer_module.reports_file(snapshot, remote_name)):
            return False
        if note:
            self._tell('already_going', note, delivery=job_id)
        if self.hold is not None and self.hold.job_id == job_id:
            self._drop_hold(self.hold)
        self._ack(job_id, True, printer_file=remote_name)
        return True

    @classmethod
    def _snapshot_detail(cls, snapshot):
        return (f"state {snapshot.get('state')}, file {snapshot.get('file')!r}, "
                f"faults {cls._fault_numbers(snapshot) or 'none'}, "
                f"stage {snapshot.get('stage_code')!r}, {snapshot.get('percent')!r} percent")

    @staticmethod
    def _fault_numbers(snapshot):
        """The printer's fault fields as it reported them, numbers and all, for the log and
        the acknowledgement's detail: `print_error` when set, and `hms` when not empty; None
        when neither is. What they mean is the relay's to read."""
        report = snapshot.get('printer_report')
        if not isinstance(report, dict):
            return None
        parts = []
        if report.get('print_error') not in (None, 0, '0', ''):
            parts.append(f"print_error {report.get('print_error')!r}"[:60])
        if report.get('hms') not in (None, []):
            parts.append(f"hms {json.dumps(report.get('hms'), default=str)}"[:140])
        return '; '.join(parts) or None

    @staticmethod
    def _discard(path):
        """The sliced file is the relay's copy, not the connector's computer's: it goes as soon as the
        printer has it, so a small disk cannot fill up with old prints."""
        try:
            os.unlink(path)
        except OSError:
            pass

    @staticmethod
    def _one_line(error):
        """One line for the status line; the traceback belongs in the log only.

        A download path is a bearer token, and this string goes back to the relay and to
        the caller, so any that survived into the message is redacted first."""
        text = str(error) or error.__class__.__name__
        text = _DOWNLOAD_PATH_RE.sub(r'\1<token>', text)
        return text.splitlines()[0][:200]
