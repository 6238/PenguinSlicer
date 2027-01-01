"""Delivery jobs and their progress reports (contracts/progress-report.md).

A delivery job is one sliced file's way from a send to the end of its print. The relay's
job slot (relay.py) holds a job only until the connector acknowledges the start; the delivery
job here lives on after that, following the print through the printer's own reports, until
it reaches a final state.

States are the contract's: `queued`, `running`, `done`, `failed`, `cancelled`, the last
three final. Stages, in order:

| Stage | State | Comes from |
|---|---|---|
| `waiting_for_connector` | queued | the send; the connector has not collected the job |
| `waiting_for_printer` | running | the connector: the printer is off or unreachable |
| `waiting_for_earlier_print` | running | the connector: an earlier start command still holds the printer |
| `downloading` | running | the connector fetching the sliced file |
| `uploading` | running | the connector sending it to the printer, `fraction` from bytes sent |
| `starting` | running | the start gate passed; the start command and the wait for the printer to report it |
| `start_not_shown` | running | the connector: the printer has the file and has not shown the print yet; `waited_s` beside it |
| `preparing` | running | the start acknowledged, and the printer's reports until it says it prints (a stage of the class printing, or a layer of this print's): any stage of the class preparing, or no stage, in whatever order; `printer_stage`, `printer_stages_seen`, and once they are this print's `percent`, `layer`, `total_layers`, `remaining_min` beside it |
| `printing` | running | the printer's reports once it says it prints, for the rest of the print; the same fields beside it. A connector that passes on no report goes here from its first report |
| `waiting_for_person` | running | the printer's reports: the print is under way, but the printer waits for someone (a pause, a waiting stage); `printer_fault` and `at_the_printer` beside it. Back to `preparing` or `printing` when it resumes |

The printer's report is read by the relay's tables (printer_reading.py); a connector that
passes on no report (one of the previous version) is shown as it reports: its figures as it
gives them, no stage, and its error text as a code alone.

Nothing here waits or reads a clock of its own: every method takes `now` from the relay's
injected clock, and the relay's lock guards every call.
"""

from dataclasses import dataclass
from typing import Optional

from . import errors
from . import faults
from . import printer_reading as pr

QUEUED, RUNNING, DONE, FAILED, CANCELLED = 'queued', 'running', 'done', 'failed', 'cancelled'
FINAL = frozenset({DONE, FAILED, CANCELLED})


@dataclass(frozen=True)
class Ending:
    """How a print the relay followed ended: the final state, who stopped it (with
    `cancelled`), and for `failed` the error report's code and the printer's fault."""
    state: str
    stopped_by: Optional[dict] = None
    code: Optional[str] = None
    fault: Optional[pr.Fault] = None


def is_stop_sign(fault):
    """Is the printer's fault the sign of a stop at its screen: an error of the print whose
    key is one of the cancelling codes (faults.STOP_KEYS)? Believed, not seen from the H2S:
    the spec's table "What is not yet seen from the H2S"."""
    return fault is not None and (fault is pr.STOPPED_AT_THE_PRINTER or (
        fault.kind == 'print_error' and fault.key in faults.STOP_KEYS))


def ending(finished, fault, was_waiting, print_stop=None) -> Ending:
    """The one rule for how a print ended, once the printer's report shows it ended.

    `finished`: the printer reports the print finished. `fault`: the printer's fault at the
    end (printer_reading.Fault, or None). `was_waiting`: the print waited for a person when
    it ended. `print_stop`: the `stopped_by` of a print stop the connector sent to the
    printer for this print (PR-11), or None.

    Finished is `done` whatever stands; a print stop sent is stopped by its user; a
    cancelling code is stopped at the printer, with no fault (the code is the sign of the
    stop); an end while waiting with a fault is `delivery.print_ended_while_waiting`; any
    other is `delivery.print_failed`. A stopped print ends `cancelled`, never a new state,
    so that a relay and a page of the previous deploy read it."""
    if finished:
        return Ending(DONE)
    if print_stop is not None:
        return Ending(CANCELLED, stopped_by=print_stop)
    if is_stop_sign(fault):
        return Ending(CANCELLED, stopped_by={'kind': 'printer'})
    if was_waiting and fault is not None:
        return Ending(FAILED, code='delivery.print_ended_while_waiting', fault=fault)
    return Ending(FAILED, code='delivery.print_failed', fault=fault)

def _says_more(new, held):
    """Does the fault `new` of a later report, while an end is held, say more than the
    `held` one: a fault where there was none, or an error of the print where there was only
    a health report?"""
    if new is None:
        return False
    if held is None:
        return True
    return new.kind == 'print_error' and held.kind != 'print_error'


STAGES = (
    ('waiting_for_connector', 'Waiting for the printer connector'),
    ('waiting_for_printer', 'Waiting for the printer to answer'),
    ('waiting_for_earlier_print',
     'Waiting for the printer to show that no earlier print is about to start'),
    ('downloading', 'Fetching the file'),
    ('uploading', 'Sending the file to the printer'),
    ('starting', 'Starting the print'),
    ('start_not_shown', 'The printer has the file and has not shown the print yet'),
    ('preparing', 'Preparing'),
    ('printing', 'Printing'),
    ('waiting_for_person', 'The printer is waiting for someone'),
)
STAGE_LABELS = dict(STAGES)
#: The stages a connector may report for a job it holds; the two below are the relay's.
CONNECTOR_STAGES = frozenset({'waiting_for_printer', 'waiting_for_earlier_print', 'downloading',
                           'uploading', 'starting', 'start_not_shown'})
#: Past the start gate, before the printer's report shows the print.
STARTING = frozenset({'starting', 'start_not_shown'})
#: The stages in which the relay follows the print through the printer's own reports.
FOLLOWING = frozenset({'preparing', 'printing', 'waiting_for_person'})
#: The stages in which the printer's minutes left give an expected finish.
UNDER_WAY = frozenset({'preparing', 'printing'})
#: The phases of a delivery job's progress lines (`Delivery.progress_due`): the sliced file
#: fetched or uploaded, and the print followed (FOLLOWING, whose names are the printer's
#: stage classes, printer_reading.STAGE_CLASSES).
TRANSFER, PRINT = 'transfer', 'print'
TRANSFER_STAGES = frozenset({'downloading', 'uploading'})
#: The figures of a `delivery_progress` line, each None where it does not apply.
PROGRESS_FIGURES = ('stage_class', 'bytes', 'share', 'layer', 'percent', 'restored')
#: Past the start gate, this long with no fresh word (the connector silent, or the printer
#: unreachable or quiet) and the relay stops following the delivery job by itself: it ends
#: `failed` with `delivery.outcome_unknown`, which says the outcome is not known. The one
#: place where time ends a delivery job.
OUTCOME_UNKNOWN_AFTER_SECONDS = 24 * 60 * 60

#: How far through the whole delivery job each stage begins and ends, for `fraction`.
#: The print itself is most of it; the split before it is a convention, not a measurement.
STAGE_SPAN = {
    'waiting_for_connector': (0.0, 0.0),
    'waiting_for_printer': (0.0, 0.0),
    'waiting_for_earlier_print': (0.0, 0.0),
    'downloading': (0.0, 0.02),
    'uploading': (0.02, 0.08),
    'starting': (0.08, 0.10),
    'start_not_shown': (0.08, 0.10),
    'preparing': (0.10, 0.10),
    'printing': (0.10, 1.0),
    'waiting_for_person': (0.10, 1.0),
}

#: No word from the connector for longer than this, and a running report is marked stale:
#: four missed syncs at the ten seconds a printing connector syncs (README-details.md, "How
#: often a connector talks to the relay").
STALE_AFTER_SECONDS = 40
#: The printer's own report unchanged for this long during a print, and it is marked stale.
PRINTER_QUIET_SECONDS = 60
#: A print the printer's own reports stop showing as under way (another file, no file, or
#: idle with ours still named), for this long, has vanished, but for a finish that names no
#: file (Delivery.finished_without_a_name). Only reports count: an
#: unreachable printer or a silent connector never makes a print vanish.
PRINT_VANISH_SECONDS = 120
#: A print taken up from its record after a restart, its start command said sent, that this
#: process has not yet seen under way: the command may have gone a moment before the
#: restart, and a printer has the connector's five minutes to show it (START_SETTLE_SECONDS of
#: run_loop.py), so it vanishes only after this long of reports that do not show it. Once
#: seen under way, PRINT_VANISH_SECONDS again.
RESTORED_VANISH_SECONDS = 300
#: The printer states in which a print of ours is under way or has ended with a report.
_FOLLOWED = frozenset({'running', 'paused', 'finished', 'error'})
#: The snapshot state of a printer whose main state the connector does not know. A followed
#: print under it is never ended or vanished, and counts as stale (so stop-following works).
UNRECOGNISED_STATE = 'unrecognised'
#: A final delivery job's last report is kept this long for a late caller, whatever ended
#: it (the 24-hour rule included): a caller that polls slowly still learns how it ended.
FINAL_TTL_SECONDS = 24 * 60 * 60
#: A print the printer's report shows ended other than finished, with no sign yet of a stop,
#: is held this long before the rule decides how it ended, so that a cancelling code that
#: comes after the end is read as the stop it is. Seen on Sat 2026-12-05: a stop at the H2S's
#: screen went FAILED with no code, and 0x0300400C came 4.6 s later. While held, the job is
#: live, so the connector's syncs are not held and its next report comes within a second.
END_SETTLE_SECONDS = 15

_EXTRAS = ('printer_stage', 'printer_stage_label', 'printer_stages_seen', 'percent', 'layer',
           'total_layers', 'remaining_min', 'bytes_sent', 'bytes_total', 'cancel_requested',
           'printer_fault', 'at_the_printer', 'unrecognised', 'waited_s', 'stopped_by')
#: The printer states in which the printer's own report shows a print under way.
_GOING = frozenset({'running', 'paused'})


#: The largest figure of a connector's report the relay takes, as for its snapshot.
MAX_NUMBER = 10 ** 9


def _number(value):
    """A plain finite figure of at most MAX_NUMBER, else None: JSON as Flask reads it
    takes `Infinity`, `NaN` and `1e400`, which no figure of a delivery job may be."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or abs(value) > MAX_NUMBER:       # NaN, infinity, huge
        return None
    return value


class Delivery:
    """One delivery job. Plain attributes; the relay's lock guards every access."""

    def __init__(self, job_id, code, *, filename, group_number, now,
                 stale_after_s=STALE_AFTER_SECONDS, end_settle_s=END_SETTLE_SECONDS):
        self.job_id = job_id
        #: The connector's silence past which a running report is stale (the relay's setting
        #: `stale_after_s`, STALE_AFTER_SECONDS by default).
        self.stale_after_s = stale_after_s
        #: How long an end with no sign of a stop is held (the relay's setting
        #: `end_settle_s`, END_SETTLE_SECONDS by default).
        self.end_settle_s = end_settle_s
        #: While such an end is held: when the printer's report first showed it, and what the
        #: rule decides from then (`_Held`); None otherwise. In memory only: after a restart
        #: the next report that shows the end holds it again.
        self.held_end = None
        self.code = code
        self.filename = filename
        self.group_number = group_number
        self.created_at = now
        self.running_since = None
        self.state = QUEUED
        self.stage = 'waiting_for_connector'
        self.stage_fraction = None
        self.extras = {}
        self.error = None
        self.sequence = 0
        self.last_word_at = now
        self.printer_quiet_s = None
        self.printer_unreachable = False
        self.printer_unrecognised = False
        self.not_seen_since = None
        #: When the printer's own report last showed this print under way, in this process;
        #: None until it has. While the printer's reports stop showing a print they showed,
        #: the figures kept are from then, and the report is stale, aged from this moment.
        self.last_shown_at = None
        #: How long the printer's reports may not show the print before it has vanished:
        #: PRINT_VANISH_SECONDS, or RESTORED_VANISH_SECONDS for a print taken up from its
        #: record after a restart until this process has seen it under way.
        self.vanish_after_s = PRINT_VANISH_SECONDS
        #: Taken up from its record after a restart with its start command said sent and
        #: nothing that says the print was ever seen: until this moment an end naming its file
        #: may be the previous print's, left over (print_report). None once the print is seen.
        self.left_over_until = None
        #: When the printer's report last showed this print going (`running` or `paused`), in
        #: this process: the last end's `ended_after`; None until it has (after a restart, an
        #: ending learned in a silence is a bound).
        self.going_at = None
        #: The printer's report showed this print going, in this process or by its record's
        #: marks, and no other print since: from then a finish that names no file is this
        #: print's (finished_without_a_name). Another print seen is remembered in memory only.
        self.last_seen_going = False
        #: When the printer's report first showed this print ended (finished or failed), the
        #: start of an end's hold: the last ending's `ended_at`; None until it has.
        self.end_read_at = None
        self.finished_at = None
        self.stale_age = None
        self.cancel_requested = False
        self.start_granted_to = None
        #: The start gate was passed (or the printer named the file): from here the file
        #: may be printing, so only the printer's word, or stop_following, ends the job.
        self.gate_passed = False
        #: The connector said the start command went to the printer (or the printer showed the
        #: print). Between the gate and this, nobody may be told the print started, nor that
        #: the command went: a connector that died in between cannot know whether it did.
        self.start_sent = False
        #: The marks of what has been seen of this print (printer_reading.Seen), kept in
        #: the delivery job's record so that a restart loses none.
        self.seen = pr.Seen()
        #: The printer's codes at its last report while this job printed, for the log.
        self.printer_codes = ()
        #: `{"kind": "user", "user_key", "name"}` once the connector said it told the printer
        #: to stop this print (the relay's print stop, PR-11): from then on a print that ends
        #: other than finished, or that the printer no longer shows, ends stopped by that user.
        self.print_stop_by = None
        #: When the job last had fresh word (not stale), for OUTCOME_UNKNOWN_AFTER_SECONDS.
        self.fresh_at = now
        self.report = None
        self.transitions = []          # (state, stage) in order, for the log and the tests
        #: Its progress lines (`progress_due`): the phase the last round saw (TRANSFER, PRINT
        #: or None), since when, and whether the next round writes the line of a delivery job
        #: taken up from its record after a restart. In memory only.
        self.progress_phase = None
        self.progress_at = None
        self.progress_restored = False
        self._emit(now)

    # -- the report ---------------------------------------------------------------------

    @property
    def final(self):
        return self.state in FINAL

    def _fraction(self):
        if self.state == DONE:
            return 1.0
        if self.stage_fraction is None or self.state in FINAL:
            return None
        low, high = STAGE_SPAN[self.stage]
        return round(low + (high - low) * max(0.0, min(1.0, self.stage_fraction)), 4)

    def _build(self, now):
        report = {
            'job': self.job_id,
            'state': self.state,
            'stage': self.stage,
            'stage_label': STAGE_LABELS[self.stage],
            'elapsed_s': round(now - self.running_since, 1) if self.running_since else 0.0,
            'sequence': self.sequence,
            'file': self.filename,
        }
        fraction = self._fraction()
        if fraction is not None:
            report['fraction'] = fraction
        remaining = self.extras.get('remaining_min')
        if self.stage in UNDER_WAY and remaining is not None and self.state == RUNNING:
            report['expected_s'] = round(report['elapsed_s'] + 60 * remaining, 1)
        for key in _EXTRAS:
            if self.extras.get(key) is not None:
                report[key] = self.extras[key]
        if self.state in FINAL:
            # Always on a final report: the fault the print ended with, null when none.
            report['printer_fault'] = self.extras.get('printer_fault')
        if self.cancel_requested and not self.final:
            report['cancel_requested'] = True
        if self.stale_age is not None:
            report['stale'] = True
            report['stale_age_s'] = int(self.stale_age)
        if self.error is not None:
            report['error'] = self.error
        return report

    def _emit(self, now):
        """A new report: the sequence goes up by one, and the transition is recorded when
        the state or the stage changed."""
        previous = self.report
        self.sequence += 1
        self.report = self._build(now)
        if previous is None or (previous['state'], previous['stage']) != (self.state, self.stage):
            self.transitions.append((self.state, self.stage))
        return self.report

    def _change(self, now, **values):
        """Apply values; emit a report only if anything a caller sees changed."""
        if self.final:
            return False
        before = (self.state, self.stage, self.stage_fraction, dict(self.extras),
                  self.cancel_requested, self.stale_age is not None)
        for key, value in values.items():
            if key == 'extras':
                self.extras.update(value)
            else:
                setattr(self, key, value)
        after = (self.state, self.stage, self.stage_fraction, dict(self.extras),
                 self.cancel_requested, self.stale_age is not None)
        if before == after:
            return False
        if self.state in FINAL:
            self.finished_at = now
            self.stale_age = None
        self._emit(now)
        return True

    # -- events -------------------------------------------------------------------------

    def handed_out(self, now):
        if self.state == QUEUED:
            self.running_since = now
            self._change(now, state=RUNNING)

    def heard(self, now):
        """The connector spoke for this job's printer. The stale marker is worked out again by
        `refresh`, after the sync's snapshot has been read: a connector that speaks for a
        printer it cannot reach is word, but not word from the printer."""
        self.last_word_at = now

    def printer_has_it(self, snapshot):
        """Does the printer's report name this job's file as a print under way or ended?"""
        return snapshot.get('state') in _FOLLOWED and self._names_us(snapshot)

    def printer_shows_it_going(self, snapshot):
        """Does the printer's report name this job's file as a print under way? Only this
        moves a job past the gate to `printing` on the printer's word: an end naming the
        file may be the previous print's, left over (see "How a start is decided"), so an
        end before the print was seen comes from the connector's acknowledgement."""
        return snapshot.get('state') in _GOING and self._names_us(snapshot)

    def _names_us(self, snapshot):
        return (self.job_id in (snapshot.get('job_name') or '')
                or self.job_id in (snapshot.get('file') or ''))

    @staticmethod
    def _names_a_file(snapshot, reading):
        return bool(snapshot.get('file') or snapshot.get('job_name')
                    or (reading is not None and reading.name))

    def finished_without_a_name(self, snapshot, reading):
        """Does the printer's report say that this print finished, though it names no file (a
        P1P after its finish, seen Fri 2027-01-01; a Prusa's connector started again)? Only
        a whole finish, 100 percent, after a report that showed this print going and none that
        showed another: a finish there before that is the previous print's, left over."""
        percent = reading.percent if reading is not None else _number(snapshot.get('percent'))
        return (self.last_seen_going and self.held_end is None
                and snapshot.get('state') == 'finished' and percent == 100
                and not self._names_a_file(snapshot, reading))

    def connector_progress(self, progress, now):
        """A stage the connector reports for the job it holds. Anything else is ignored."""
        stage = progress.get('stage')
        if not isinstance(stage, str) or stage not in CONNECTOR_STAGES or self.stage in FOLLOWING:
            return
        # The start gate is passed once: once this relay knows the start was allowed, a stage
        # from before it is never taken again. A sync whose progress was copied before the
        # connector asked the gate may be taken after the gate's yes (the two requests race),
        # and must not take the stage back to Sending. `starting` and `start_not_shown` are
        # taken whether or not this relay gave the yes: at a deploy another relay may have.
        if self.gate_passed and stage not in STARTING:
            return
        extras = {}
        sent, total = _number(progress.get('bytes_sent')), _number(progress.get('bytes_total'))
        fraction = None
        if sent is not None and total:
            fraction = max(0.0, min(1.0, sent / total))
            extras = {'bytes_sent': int(sent), 'bytes_total': int(total)}
        elif _number(progress.get('fraction')) is not None:
            fraction = max(0.0, min(1.0, progress['fraction']))
        # Only the connector's explicit word: a connector restarted between the gate and the
        # command reports `start_not_shown` with `start_sent` false, because it cannot know.
        if self.gate_passed and progress.get('start_sent') is True:
            self.start_sent = True
        waited = _number(progress.get('waited_s'))
        if stage == 'start_not_shown' and waited is not None:
            extras['waited_s'] = int(max(0, waited))
        if stage != self.stage:
            self.extras.pop('bytes_sent', None)
            self.extras.pop('bytes_total', None)
            self.extras.pop('waited_s', None)
        if self.state == QUEUED:
            self.running_since = now
        self._change(now, state=RUNNING, stage=stage, stage_fraction=fraction, extras=extras)

    def started(self, now):
        """The connector acknowledged the start, or the printer's report named the file: from
        here the printer's reports lead. A second word of the same changes nothing."""
        self.gate_passed = True
        self.start_sent = True
        if self.stage in FOLLOWING:
            return
        self.extras.pop('bytes_sent', None)
        self.extras.pop('bytes_total', None)
        self.extras.pop('waited_s', None)
        if self.running_since is None:
            self.running_since = now
        self.not_seen_since = None
        # Preparing until the printer says it prints (print_report): a printer starts every
        # print with its preparation, and only its own word moves the job on.
        self._change(now, state=RUNNING, stage='preparing', stage_fraction=0.0)

    def fail(self, now, report):
        self.error = report
        self._change(now, state=FAILED)

    def cancel(self, now):
        self._change(now, state=CANCELLED)

    def outcome_unknown(self, now, why):
        """Stop following a delivery job past the start gate whose word has gone: final
        `failed`, with a report that says the outcome is not known (never that the print
        failed)."""
        age = int(self.stale_age) if self.stale_age is not None else 0
        self.fail(now, errors.report_for_code(
            'delivery.outcome_unknown',
            detail=f'{why}; last stage {self.stage}; no fresh word for {age} s'))

    def printer_word(self, snapshot):
        """What the sync's snapshot says of the printer itself: whether it is reachable,
        and how old its own report is (`report_age_s`, measured by the connector from the
        last document the printer sent)."""
        self.printer_quiet_s = _number(snapshot.get('report_age_s'))
        self.printer_unreachable = snapshot.get('state') == 'unreachable'
        self.printer_unrecognised = snapshot.get('state') == UNRECOGNISED_STATE

    def figures_read(self, reading):
        """The relay's reading of the printer's report at a sync, from the start's being
        allowed on: the first figures, and whether they are this print's yet. A stage is
        marked only once the printer shows this print (print_report)."""
        if self.final or not self.gate_passed or reading is None:
            return
        self.seen.take(reading, steps=False)

    def print_report(self, snapshot, now, reading=None):
        """The printer's snapshot while this job prints, with the relay's reading of the
        printer's report when the connector passed one on (None for a connector of the
        previous version)."""
        if self.final or self.stage not in FOLLOWING:
            return
        state = snapshot.get('state')
        if self.printer_unreachable:
            return                                    # the stale marker tells it, at once
        if self.printer_unrecognised:
            # The printer's main state is one this version does not know: whether the
            # print goes on cannot be told. Never an end and never a vanish; the report
            # keeps its last figures, names the value, and is marked stale, so the caller
            # can stop following it.
            self._change(now, extras={'unrecognised': snapshot.get('unrecognised')
                                      or f'state {state!r}'})
            return
        if (not self.printer_has_it(snapshot)
                and not self.finished_without_a_name(snapshot, reading)):
            # Another file, no file, or the printer idle with ours still named: the print
            # is not under way. Counted only while the printer reports.
            if state in _GOING or (self._names_a_file(snapshot, reading)
                                   and not self._names_us(snapshot)):
                self.last_seen_going = False            # another print
            if self.held_end is not None:
                # It was shown ended: a cancelling code now is still the sign of its stop
                # (a printer that names no file once a print is over), else the held end
                # stands and settles in its time.
                if reading is not None and is_stop_sign(reading.end_fault):
                    extras = self.held_end[2]
                    self.held_end = None
                    self._ended(now, Ending(CANCELLED, stopped_by={'kind': 'printer'}), extras)
                else:
                    self._end_settled(now)
                return
            if self.print_stop_by is not None:
                # The printer was told to stop it and shows it no more: stopped by that
                # user, at once (whether the H2S ends a stopped print FAILED or IDLE is
                # believed, not seen).
                self.extras.pop('printer_fault', None)
                self.extras.pop('at_the_printer', None)
                self.extras['stopped_by'] = self.print_stop_by
                self._change(now, state=CANCELLED)
                return
            if self.not_seen_since is None:
                self.not_seen_since = now
            elif now - self.not_seen_since >= self.vanish_after_s:
                self.fail(now, errors.report_for_code(
                    'delivery.print_vanished',
                    detail=f"printer reports state {state!r}, file "
                           f"{snapshot.get('job_name') or snapshot.get('file')!r}"))
            return
        if self._may_be_left_over(state, now):
            return
        self.not_seen_since = None
        self.last_shown_at = now
        self.vanish_after_s = PRINT_VANISH_SECONDS          # seen: the usual rule from here
        if state in _GOING:
            # Going again: an end shown before is no end, and its moment goes with it.
            self.going_at = now
            self.last_seen_going = True
            self.end_read_at = None
            self.left_over_until = None
        elif self.end_read_at is None:
            self.end_read_at = now
        if reading is not None:
            self.seen.take(reading)
            given = self.seen.figures_given
            stage = reading.stage
            extras = {
                'printer_stage': stage[0] if stage else None,
                'printer_stage_label': stage[1] if stage else None,
                'printer_stages_seen': list(self.seen.stages),
                'percent': reading.percent if given else None,
                'layer': reading.layer if given else None,
                'total_layers': reading.total_layers if given else None,
                'remaining_min': reading.remaining_min if given else None,
            }
            fault = reading.fault
            self.printer_codes = reading.all_codes
            waiting = state == 'paused' or reading.waiting
            under_way = 'printing' if self.seen.printing_begun(reading) else 'preparing'
        else:
            # A connector of the previous version: its figures as it reports them, no
            # stage, and its error text as a code alone.
            extras = {
                'printer_stage': None, 'printer_stage_label': None, 'printer_stages_seen': [],
                'percent': _number(snapshot.get('percent')),
                'layer': _number(snapshot.get('layer')),
                'total_layers': _number(snapshot.get('layers')) or None,
                'remaining_min': _number(snapshot.get('remaining_min')),
            }
            fault = pr.fault_from_text(snapshot.get('error'))
            self.printer_codes = (fault.code_shown,) if fault else ()
            waiting = state == 'paused'
            under_way = 'printing'          # no stage to tell the preparation by
        if state in ('finished', 'error'):
            # An end is no wait: what the wait showed goes, and the rule decides how it ended.
            # Its code is looked for in `print_error`, then in `fail_reason`, which keeps the
            # last code after `print_error` clears (printer_reading.END_FAULT_FIELDS); else
            # the fault as read, a health report.
            was_waiting = self.stage == 'waiting_for_person'
            if reading is not None and reading.end_fault is not None:
                fault = reading.end_fault
            end = ending(state == 'finished', fault, was_waiting, self.print_stop_by)
            if end.state != FAILED:
                self.held_end = None
                self._ended(now, end, extras)
                return
            codes = ', '.join(self.printer_codes) or 'with no code'
            waited = ' while it waited for a person, with no cancelling code' \
                if was_waiting else ''
            detail = (f"printer error {codes}{waited}; stage "
                      f"{snapshot.get('stage_code')!r}; {snapshot.get('percent')!r} percent")
            # No sign of a stop yet: held, until a cancelling code arrives or `end_settle_s`
            # has passed since the end was first shown (here, or at `refresh`). The verdict
            # is the latest report's when it says more of the fault (an error of the print
            # where there was none, or a fault where there was none), so that a fault that
            # comes after the end is kept and one that clears is not lost.
            if self.held_end is None:
                self.held_end = (now, end, dict(extras), detail)
            elif _says_more(end.fault, self.held_end[1].fault):
                self.held_end = (self.held_end[0], end, dict(extras), detail)
            self._end_settled(now)
            return
        # Going, or waiting for a person: an end held is no end.
        self.held_end = None
        self._going_or_waiting(now, fault, waiting, extras, snapshot, under_way)

    def _may_be_left_over(self, state, now):
        """Is this end, which names our file, perhaps the previous print's with our name
        already on it? After a restart the relay cannot ask the connector, whose wait for the
        start it no longer holds, so it keeps the connector's own rule for a start nobody
        watched ("How a start is decided"): such an end counts only once the start is five
        minutes old. A print the connector told to stop was seen."""
        return (self.left_over_until is not None and now < self.left_over_until
                and state not in _GOING and self.print_stop_by is None)

    def _ended(self, now, end, extras, detail=''):
        """The print ended as `end` (an Ending) says: the report's final state, with the
        figures of the print kept (the layer at which it stopped is what a user is told)."""
        self.extras.pop('printer_fault', None)
        self.extras.pop('at_the_printer', None)
        if end.state == DONE:
            # A finished print was printed, whatever stage the reports last showed.
            self.extras.update(extras)
            self._change(now, state=DONE, stage='printing', stage_fraction=1.0)
            return
        self.extras.update({key: value for key, value in extras.items()
                            if value is not None})
        if end.state == CANCELLED:
            self.extras['stopped_by'] = end.stopped_by
            self._change(now, state=CANCELLED)
            return
        if end.fault is not None:
            self.extras['printer_fault'] = end.fault.as_object()
        self.fail(now, errors.report_for_code(end.code, detail=detail))

    def _end_settled(self, now):
        """An end held for END_SETTLE_SECONDS with no sign of a stop: the rule's verdict
        from when it was first shown. True when it ended the job."""
        if self.held_end is None or self.final:
            return False
        since, end, extras, detail = self.held_end
        if now - since < self.end_settle_s:
            return False
        self.held_end = None
        self._ended(now, end, extras, detail)
        return True

    def _going_or_waiting(self, now, fault, waiting, extras, snapshot, under_way):
        """Preparing, printing, or waiting for a person (a pause, or a stage the printer
        waits in). Never an end: the stage says so, with the printer's fault and what to do
        at the printer, and returns to preparing or printing (`under_way`) when the print
        resumes."""
        extras.update({
            'printer_fault': fault.as_object() if waiting and fault else None,
            # The page's own words for this warning are the service's (pause_warnings.py).
            'at_the_printer': errors.AT_THE_PRINTER if waiting else None,
            'unrecognised': snapshot.get('unrecognised') or None,
        })
        percent = extras['percent']
        stage = 'waiting_for_person' if waiting else under_way
        if stage == 'preparing':
            # The printer's percent during its preparation is the slicer's estimate of the
            # time behind it, not of the print: the job stands at the print's start.
            fraction = 0.0
        else:
            fraction = None if percent is None else percent / 100.0
        self._change(now, stage=stage, stage_fraction=fraction, extras=extras)

    def _stale_age(self, now):
        """How old the last word is, when it is too old to show as fresh; else None.

        The connector silent for `stale_after_s`; during the print, the printer
        unreachable (at once) or its own report unchanged for PRINTER_QUIET_SECONDS. The
        age is the printer's, measured by the connector from the last document it received,
        plus the time since the connector last spoke. And at once, while the printer's own
        reports no longer show a print they showed (the vanish rule's two minutes): the
        figures are from the last report that showed it, and the age counts from then."""
        silent = now - self.last_word_at
        if self.state == RUNNING and silent > self.stale_after_s:
            return silent
        if (self.stage in FOLLOWING and self.not_seen_since is not None
                and self.last_shown_at is not None):
            return now - self.last_shown_at
        if self.stage in STARTING or self.stage in FOLLOWING:
            quiet = self.printer_quiet_s or 0
            if (self.printer_unreachable or self.printer_unrecognised
                    or quiet >= PRINTER_QUIET_SECONDS):
                return quiet + silent
        return None

    def progress_due(self, now, transfer_s, print_s):
        """The figures of this delivery job's `delivery_progress` line when one is due at this
        round, else None (contracts/relay-caller.md, "What the front server's Sentry sender
        reads"): every `transfer_s` while the sliced file is fetched or uploaded, with
        `bytes` and `share`; every `print_s` while it prints, with `stage_class`, `layer` and
        `percent`; at once, `restored` true, at the first round after it was taken up from
        its record. A phase's interval counts from the round that first saw it; a field that
        does not apply is None. Never one once it has ended."""
        if self.final:
            return None
        phase = (TRANSFER if self.stage in TRANSFER_STAGES
                 else PRINT if self.stage in FOLLOWING else None)
        restored, self.progress_restored = self.progress_restored, False
        if not restored:
            if phase != self.progress_phase:
                self.progress_phase, self.progress_at = phase, now
                return None
            interval = transfer_s if phase == TRANSFER else print_s
            if phase is None or now - self.progress_at < interval:
                return None
        self.progress_phase, self.progress_at = phase, now
        figures = dict.fromkeys(PROGRESS_FIGURES)
        figures['restored'] = restored
        if phase == TRANSFER:
            figures['bytes'] = self.extras.get('bytes_sent')
            figures['share'] = (None if self.stage_fraction is None
                                else round(max(0.0, min(1.0, self.stage_fraction)), 4))
        elif phase == PRINT:
            figures['stage_class'] = (pr.class_of_name(self.extras.get('printer_stage'))
                                      or self.stage)
            figures['layer'] = self.extras.get('layer')
            figures['percent'] = self.extras.get('percent')
        return figures

    def refresh(self, now):
        """Apply the lazy rule, staleness. Returns True on a new report.

        Silence never ends a delivery job: a print may run while the link or the printer
        is quiet, and when word returns the report goes on from it. Only evidence that the
        print has ended ends one (the printer's own report, the connector's acknowledgement, or
        a start gate that was never passed). The one exception: past the gate, a day with
        no fresh word at all, when the relay stops following it (`delivery.outcome_unknown`,
        which says the outcome is not known)."""
        if self.final:
            return False
        if self._end_settled(now):
            return True
        self.stale_age = self._stale_age(now)
        if self.stale_age is None:
            self.fresh_at = now
        elif self.gate_passed and now - self.fresh_at >= OUTCOME_UNKNOWN_AFTER_SECONDS:
            self.outcome_unknown(now, f'the relay stopped following it after '
                                      f'{OUTCOME_UNKNOWN_AFTER_SECONDS // 3600} h')
            return True
        if (self.stale_age is not None) != bool(self.report.get('stale')):
            self._emit(now)
            return True
        if self.stale_age is not None:
            self.report = dict(self.report, stale_age_s=int(self.stale_age))
        return False
