"""The relay's working memory: the engine of the contract's `Relay` (service.py).

One record per printer, keyed by the connector id (the `key` the Relay gives the engine),
holding the connector's last snapshot and the printer's one job slot, and every delivery job's
progress (deliveries.py), all behind one lock and against an injected clock. Nothing here
is written anywhere: the Relay writes what must outlast a restart to its records and
rebuilds the engine from them (`restore`).

Free of Flask imports, so it unit-tests without an app.
"""

import copy
import json
import re
import secrets
import threading
import time
import unicodedata
from collections import namedtuple, deque

from . import deliveries as dl
from . import errors
from . import outage
from . import printer_reading as pr
from .records import copied

#: The connector's run: eight lowercase hexadecimal digits, as its telemetry names it.
BOOT_RE = re.compile(r'[0-9a-f]{8}')

# Crockford base32 without I, L, O and U, so no two symbols look alike when a user reads
# the code off the connector's console and types it in.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH = 8

# A snapshot is fresh for two minutes.
STATUS_ONLINE_SECONDS = 120
# Records and snapshots are dropped a day after anything last touched them.
RECORD_TTL_SECONDS = 24 * 60 * 60
STATUS_TTL_SECONDS = 24 * 60 * 60
# Job deadlines: pick-up and confirmation.
JOB_PENDING_TIMEOUT_SECONDS = 3 * 60
JOB_HANDED_OUT_TIMEOUT_SECONDS = 15 * 60
# Every record and delivery job is swept at most this often, so a record nobody reads
# again still goes when its day is up.
SWEEP_EVERY_SECONDS = 60

#: What the relay keeps of a connector's snapshot: these fields only, each string cut to
#: MAX_SNAPSHOT_TEXT characters and each number kept only when it is a plain finite one.
#: The snapshot is stored, served in every status answer and logged, so nothing in it may
#: grow with what a connector sends.
SNAPSHOT_TEXT = ('state', 'file', 'job_name', 'error', 'stage', 'stage_label', 'waiting_for',
                 'waiting_label', 'at_the_printer', 'unrecognised')
SNAPSHOT_NUMBERS = ('percent', 'remaining_min', 'layer', 'layers', 'stage_code',
                    'report_age_s')
SNAPSHOT_PRINTER = ('model', 'name', 'serial')
MAX_SNAPSHOT_TEXT = 200
MAX_SNAPSHOT_NUMBER = 10 ** 9
#: The largest printer's report a connector sends (contracts/connector-relay.md), and so the
#: largest the relay keeps of a snapshot's `printer_report`.
MAX_PRINTER_REPORT_BYTES = 49_152
#: The connector process's name at the start gate, as stored.
MAX_INSTANCE_CHARS = 64
#: The printer states in which a new send may go ahead: no print, or the last print ended,
#: well or badly. Every other state refuses it (see PrinterRelay._refusal).
FREE_STATES = frozenset({'idle', 'finished', 'error'})


def _bounded_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or abs(value) > MAX_SNAPSHOT_NUMBER:       # NaN, infinity, huge
        return None
    return value


def snapshot_text(value):
    """A text of a connector's snapshot as the relay keeps it: control, format and direction
    characters (a line break, a right-to-left override, a zero-width space) removed, as
    from the printer's name at the offer, then cut to MAX_SNAPSHOT_TEXT. These texts reach
    every user of the group, inside sentences, so nothing in them may move or hide the
    text around them."""
    kept = ''.join(ch for ch in value[:MAX_SNAPSHOT_TEXT * 4]
                   if not unicodedata.category(ch).startswith('C'))
    return kept[:MAX_SNAPSHOT_TEXT]


def bounded_snapshot(snapshot):
    """The part of a connector's snapshot the relay keeps (see SNAPSHOT_TEXT), or None."""
    if not isinstance(snapshot, dict):
        return None
    kept = {}
    for key in SNAPSHOT_TEXT:
        value = snapshot.get(key)
        if isinstance(value, str):
            kept[key] = snapshot_text(value)
        elif value is None and key in snapshot:
            kept[key] = None
    for key in SNAPSHOT_NUMBERS:
        if key in snapshot:
            kept[key] = _bounded_number(snapshot.get(key))
    printer = snapshot.get('printer')
    if isinstance(printer, dict):
        kept['printer'] = {key: snapshot_text(printer[key])
                           if isinstance(printer.get(key), str) else None
                           for key in SNAPSHOT_PRINTER}
        # A printer that cannot be connected to (outage.py): its address and how it was
        # found, kept only from a connector that sends them.
        if any(key in printer for key in ('address', 'found_by', 'found_age_s')):
            kept['printer'].update(outage.read_printer(printer))
    # The connector's run, its system, its outage and a followed printer (outage.py), each
    # kept only in the forms the contract fixes, and only when the connector sends it.
    boot = snapshot.get('boot')
    if isinstance(boot, str) and BOOT_RE.fullmatch(boot):
        kept['boot'] = boot
    if 'os' in snapshot:
        kept['os'] = outage.system(snapshot.get('os'))
    if 'outage' in snapshot:
        kept['outage'] = outage.read_outage(snapshot.get('outage'))
    if 'followed' in snapshot:
        kept['followed'] = outage.read_followed(snapshot.get('followed'))
    if 'printer_report' in snapshot:
        kept['printer_report'] = bounded_report(snapshot.get('printer_report'))
        kept['printer_report_cut'] = snapshot.get('printer_report_cut') is True
    return kept


def bounded_report(report):
    """The printer's report as the relay keeps it: an object of at most
    MAX_PRINTER_REPORT_BYTES as compact JSON in UTF-8, else None. It is read by the relay's
    tables (printer_reading.py) and never shown or logged as it is."""
    if not isinstance(report, dict):
        return None
    try:
        size = len(json.dumps(report, separators=(',', ':'), ensure_ascii=False,
                              allow_nan=False).encode('utf-8'))
    except (TypeError, ValueError):
        return None
    return report if size <= MAX_PRINTER_REPORT_BYTES else None


# Emitted on every change of a delivery job's state or stage, for the log.
#: `printer_codes`: the printer's codes at its last report, so that every line of a print
#: waiting, stopping or failing holds them.
Transition = namedtuple('Transition',
                        'code job_id group_number state stage error_code printer_codes')


def normalize_code(value):
    """The canonical form of a pairing code, or None when it is not one.

    Accepts what a user might type: lower case, a dash or spaces, an int of an all-digit
    code. O becomes 0; I and L become 1.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        return None
    cleaned = value.strip().upper().replace('-', '').replace(' ', '')
    cleaned = cleaned.replace('O', '0').replace('I', '1').replace('L', '1')
    if len(cleaned) != CODE_LENGTH:
        return None
    if any(ch not in ALPHABET for ch in cleaned):
        return None
    return cleaned


# The job id the connector bakes into the uploaded file name, e.g. the '-j8f3a2c1' in
# 'sample_part-j8f3a2c1.gcode.3mf'. Anchored on the extension so only a real suffix matches.
# new_job_id() draws eight hex digits; a seven-digit id such as 'j8f3a2c1' is
# accepted too, so a name written by hand from the documentation still reads back cleanly.
# The H2S reports the name without its extension (`subtask_name`), so a suffix at the very
# end is a suffix too. A Prusa's file ends in '.gcode'.
_JOB_SUFFIX_RE = re.compile(r'-j[0-9a-fA-F]{7,8}(?=(\.gcode(\.3mf)?)?$)')
#: A delivery job's id inside a name the printer reports.
_JOB_IDS_RE = re.compile(r'(?<=-)j[0-9a-f]{7,8}(?![0-9a-f])')


def strip_job_suffix(name):
    """The printer's reported file name with the job id taken back out.

    The connector uploads 'sample_part-j8f3a2c1.gcode.3mf' so the printer's own display names
    the job; a user reading the page should see 'sample_part.gcode.3mf'. Any other
    name -- one printed from an SD card, say -- is left exactly as the printer reported it."""
    if not isinstance(name, str):
        return name
    return _JOB_SUFFIX_RE.sub('', name)


def new_job_id():
    """A short opaque job id, e.g. 'j8f3a2c1'. It is also baked into the file name the
    connector uploads, so the printer's reported name identifies the job."""
    return 'j' + secrets.token_hex(4)


#: The shortest value `values_in_hand` gives: a shorter text would be replaced inside every
#: word of an event, and names no serial number, address or access code.
MIN_VALUE_CHARS = 4


def held_value(value):
    """`value` when it is a text the relay's `values_in_hand` gives: at least MIN_VALUE_CHARS
    characters, and not the word an address that is not private travels as."""
    if isinstance(value, str) and len(value) >= MIN_VALUE_CHARS and value != outage.PUBLIC:
        return value
    return None


def snapshot_values(snapshot):
    """The serial numbers and addresses a snapshot (or a sync's body) names: the printer's
    `serial` and `address`, a followed printer's `from` and `to`, and the outage's computer's
    `address_now` and `address_then` (contracts/connector-relay.md). Never raises."""
    if not isinstance(snapshot, dict):
        return set()

    def part(holder, key):
        value = holder.get(key) if isinstance(holder, dict) else None
        return value if isinstance(value, dict) else None

    printer, followed = part(snapshot, 'printer'), part(snapshot, 'followed')
    computer = part(part(snapshot, 'outage'), 'computer')
    found = [(printer, 'serial'), (printer, 'address'), (followed, 'from'), (followed, 'to'),
             (computer, 'address_now'), (computer, 'address_then')]
    return {kept for holder, key in found if holder is not None
            for kept in [held_value(holder.get(key))] if kept is not None}


class _Record:
    """One printer, keyed by its connector id. Plain attributes; every access happens under
    PrinterRelay's single lock."""

    __slots__ = ('connector_seen_at', 'status', 'status_received_at', 'job', 'touched_at',
                 'latest_delivery', 'last_grant', 'reading', 'at_printer', 'at_printer_print')

    def __init__(self, now):
        self.connector_seen_at = None
        self.status = None
        self.status_received_at = None
        #: The relay's reading of the printer's report at the last sync, or None for a
        #: connector that passes on no report.
        self.reading = None
        #: The marks of a print going on at the printer (printer_reading.Seen), and which
        #: print they are of; in memory only, begun again after a restart.
        self.at_printer = None
        self.at_printer_print = None
        self.job = None                 # {'id','download_path','filename','created_at',
                                        #  'state','group_number','handed_out_at'}
        self.touched_at = now
        self.latest_delivery = None     # the id of this printer's most recent delivery job
        self.last_grant = None          # {'id', 'filename', 'at'}: the last start granted


class PrinterRelay:
    """Every printer record the process knows about, behind one lock.

    Expiry is lazy: there is no thread. Each read applies the job deadlines, drops a
    day-old snapshot and deletes a record nothing has touched for a day, all against the
    injected clock -- which is what makes the deadlines testable without sleeping.
    """

    def __init__(self, clock=time.time, key=normalize_code, stale_after_s=dl.STALE_AFTER_SECONDS,
                 end_settle_s=dl.END_SETTLE_SECONDS):
        """`key` turns what a caller names a printer by into the key of its record, or
        None: the contract's `Relay` (service.py) gives the connector id's check.
        `stale_after_s` and `end_settle_s`: each delivery job's (the relay's settings)."""
        self._clock = clock
        self._key = key
        self._stale_after_s = stale_after_s
        self._end_settle_s = end_settle_s
        self._lock = threading.RLock()
        #: The ids of the delivery jobs that changed since the last `drain_touched`.
        self._touched = set()
        self._records = {}
        self._deliveries = {}           # job id -> Delivery
        self._transitions = deque()
        self._last_sweep = None

    # -- housekeeping -----------------------------------------------------------------

    def _touch(self, record):
        record.touched_at = self._clock()

    def _is_fresh(self, record, now):
        """Is this record's snapshot inside the two-minute window? Caller holds the lock.

        The single definition of "online": ping and _refusal both read it, so the connector's
        status command and a send refusal can never disagree about the same instant. The
        comparison is on the raw float -- truncating the age to whole seconds first would
        call a 120.5 second old snapshot fresh in one place and stale in another."""
        if record.status_received_at is None:
            return False
        return now - record.status_received_at <= STATUS_ONLINE_SECONDS

    def _expire(self, code, record):
        """Apply every lazy deadline to one record. Caller holds the lock.

        Returns False when the record itself has expired and should be dropped."""
        now = self._clock()
        if now - record.touched_at > RECORD_TTL_SECONDS:
            return False
        if record.status_received_at is not None and now - record.status_received_at > STATUS_TTL_SECONDS:
            record.status = None
            record.status_received_at = None
        job = record.job
        if job is not None:
            if job['state'] == 'pending' and now - job['created_at'] > JOB_PENDING_TIMEOUT_SECONDS:
                self._finish(code, record, job, ok=False,
                             reason='printer did not pick up the job',
                             error_code='delivery.job_not_picked_up')
            elif (job['state'] == 'handed_out' and not job.get('start_granted_to')
                  and now - job['handed_out_at'] > JOB_HANDED_OUT_TIMEOUT_SECONDS):
                # Only a job whose start was never granted ends on this deadline: from
                # here the start gate answers 'unknown', so the file can never be started,
                # and the evidence for the ending is the gate itself. A job past the gate
                # is never ended by a timer: the print may be running while the link is
                # down, so it stays in progress (marked stale) until the connector or the
                # printer's own report says how it went.
                self._finish(code, record, job, ok=False,
                             reason='printer did not confirm the job',
                             error_code=('delivery.cancelled' if job.get('cancel_requested')
                                         else 'delivery.job_not_confirmed'),
                             detail=f'no start asked for within '
                                    f'{JOB_HANDED_OUT_TIMEOUT_SECONDS} s of the hand-out',
                             fields={'minutes': JOB_HANDED_OUT_TIMEOUT_SECONDS // 60})
        return True

    def _finish(self, code, record, job, *, ok, reason, error_code=None, detail=None,
                fields=None, variant=None):
        """Record a job's outcome and clear the job slot. Caller holds the lock.

        The delivery job lives on: an ok start moves it to `printing`, a cancel to
        `cancelled`, anything else to `failed` with its error report."""
        now = self._clock()
        record.job = None
        report = None if ok else errors.error_report(reason, code=error_code, detail=detail,
                                                     fields=fields, variant=variant)
        if error_code == 'delivery.cancelled':
            report = None
        delivery = self._deliveries.get(job['id'])
        if delivery is not None:
            if ok:
                delivery.started(now)
            elif delivery.stage in dl.FOLLOWING and not delivery.final:
                # The printer's own report already named this job's file as its print:
                # that outranks a failure the connector reported about the start, so the
                # delivery job goes on following the print.
                pass
            elif error_code == 'delivery.cancelled':
                delivery.cancel(now)
            else:
                delivery.fail(now, report)
            self._note(delivery)

    def _note(self, delivery):
        """Queue the delivery job's new transitions for the log and mark it touched, for the
        Relay's next settle. Caller holds the lock.

        A delivery job that has ended, by whatever route (the printer's report, the
        caller's stop-following, the day without word), frees its job slot here, so the
        printer's queue never waits on an acknowledgement that may never come."""
        if delivery.final:
            record = self._records.get(delivery.code)
            if (record is not None and record.job is not None
                    and record.job['id'] == delivery.job_id):
                record.job = None
        for state, stage in delivery.transitions:
            error_code = (delivery.error or {}).get('code') if state == dl.FAILED else None
            self._transitions.append(Transition(delivery.code, delivery.job_id,
                                                delivery.group_number, state, stage,
                                                error_code, list(delivery.printer_codes)))
        delivery.transitions.clear()
        self._touched.add(delivery.job_id)

    def drain_touched(self):
        """Take and clear the ids of the delivery jobs that changed since the last call."""
        with self._lock:
            items = set(self._touched)
            self._touched.clear()
        return items

    def drain_transitions(self):
        """Take and clear the delivery jobs' transitions since the last call."""
        with self._lock:
            items = list(self._transitions)
            self._transitions.clear()
        return items

    def _get(self, code, create=False):
        """The live record for a code, expiring it first. Caller holds the lock."""
        if code is None:
            return None
        record = self._records.get(code)
        if record is not None and not self._expire(code, record):
            del self._records[code]
            record = None
        if record is None and create:
            record = _Record(self._clock())
            self._records[code] = record
        return record

    # -- the connector heard ----------------------------------------------------------------

    def note_connector(self, code):
        """A request carrying a valid token for this connector arrived. Creates its record
        when there is none (after a restart, say).

        Returns the key, or None if it was not one -- a malformed key makes no record and
        raises nothing."""
        code = self._key(code)
        if code is None:
            return None
        with self._lock:
            record = self._get(code, create=True)
            record.connector_seen_at = self._clock()
            self._touch(record)
        return code

    # -- writes ------------------------------------------------------------------------

    def _refusal(self, record):
        """Why a send cannot go ahead right now, or None. Caller holds the lock.

        The text is what a caller shows, so it reads as a sentence to a user."""
        now = self._clock()
        if record.connector_seen_at is None:
            return ("The connector's computer has not reported since the service "
                    'started; check the setup guide.')
        if record.status_received_at is None:
            return 'No printer reporting yet; try again in a moment.'
        if not self._is_fresh(record, now):
            age = now - record.status_received_at
            return f'Printer offline, last seen {int(age // 60)} min ago'
        status = record.status or {}
        state = status.get('state')
        if state == 'running':
            percent = status.get('percent')
            name = self._own_print_name(record, status)
            text = f'Printer busy, printing {name}' if name else 'Printer busy'
            if isinstance(percent, int) and not isinstance(percent, bool):
                return f'{text} at {percent} percent'
            return text
        if state == 'paused':
            name = self._own_print_name(record, status)
            return f'Paused, {name}' if name else 'Paused'
        if state == 'unreachable':
            return "Printer unreachable from the connector's computer"
        if state not in FREE_STATES:
            # The connector's own word that it cannot read the printer (`unrecognised`), or a
            # state this relay does not know: nobody can tell whether a print is going on.
            raw = status.get('unrecognised') or f'state {state!r}'
            return f'Printer state not recognised: {raw}'
        # Idle, or its last print ended (well or badly): the printer is free. The connector
        # still starts the file only on a fresh report that shows no print going on.
        if record.job is not None:
            return 'A job is already on its way to the printer'
        return None

    def _own_print_name(self, record, status):
        """The name of the print the printer reports, when it is a print this relay sent it:
        its file name carries the id of a delivery job of this printer. None for a print the
        printer was not sent from PenguinSlicer, whose name (the printer's own) is never
        shown. Caller holds the lock."""
        named = status.get('file') or status.get('job_name')
        if not isinstance(named, str) or not named:
            return None
        for job_id in _JOB_IDS_RE.findall(named):
            delivery = self._deliveries.get(job_id)
            if delivery is not None and record is self._records.get(delivery.code):
                return strip_job_suffix(named)
        return None

    def claim_job(self, code, *, job_id, download_path, filename, group_number, size=None,
                  sha256=None, published=True, print_from=None, build_plate=None):
        """Store a pending job, or refuse with a reason. `print_from`: the filament source the
        send named, and `build_plate` the build plate sliced for (None: Textured PEI), kept in
        the job for `connector_app.wire_job`.

        The whole check-and-store is one lock acquisition, so two callers pressing Send at
        the same instant cannot both win. Returns (ok, reason, job). `size` and `sha256`
        travel to the connector, which checks the download against them.

        A job claimed with `published=False` holds the printer's slot but is handed to no
        connector until `publish_job`; `forget_job` takes it back as if it had never been
        claimed. The contract's `Relay` claims so, writes the delivery job's record, and
        only then publishes it (service.py)."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None:
                return False, 'No printer paired', None
            refusal = self._refusal(record)
            if refusal is not None:
                return False, refusal, None
            now = self._clock()
            job = {'id': job_id, 'download_path': download_path, 'filename': filename,
                   'created_at': now, 'state': 'pending',
                   'group_number': group_number, 'handed_out_at': None, 'size': size,
                   'sha256': sha256, 'cancel_requested': False, 'start_granted_to': None,
                   'published': bool(published)}
            if print_from is not None:
                job['print_from'] = dict(print_from)
            if build_plate is not None:
                job['build_plate'] = build_plate
            record.job = job
            record.latest_delivery = job_id
            delivery = dl.Delivery(job_id, code, filename=filename, group_number=group_number,
                                   now=now, stale_after_s=self._stale_after_s,
                                   end_settle_s=self._end_settle_s)
            self._deliveries[job_id] = delivery
            self._note(delivery)
            self._touch(record)
            return True, None, dict(job)

    def store_status(self, code, snapshot, progress=None, reading=None):
        """Store a sync's snapshot and hand out the job, if any.

        `progress` is the connector's word on the job it holds: {id, stage, bytes_sent,
        bytes_total}. `reading` is the relay's reading of the printer's report the sync
        carried (printer_reading.read), None for a connector that passes on none. Returns the
        job the connector should act on -- a pending job promoted to handed_out, or the
        handed_out job again for a connector that restarted mid-job -- else None."""
        code = self._key(code)
        if code is None:
            return None
        with self._lock:
            record = self._get(code, create=True)
            now = self._clock()
            record.status = bounded_snapshot(snapshot)
            record.status_received_at = now
            record.reading = reading
            self._touch(record)
            status = record.status or {}
            self._mark_at_printer(record, status, reading)
            self._follow_prints(code, status, progress, now, reading)
            return self._offer_job(record, now)

    @staticmethod
    def _mark_at_printer(record, status, reading):
        """The marks of the print going on at the printer, begun when it is first seen (a
        new print: the printer going after it was not, or another file). Caller holds the
        lock."""
        if reading is None or status.get('state') not in ('running', 'paused'):
            record.at_printer = record.at_printer_print = None
            return
        which = status.get('file') or status.get('job_name') or reading.name
        if record.at_printer is None or record.at_printer_print != which:
            record.at_printer = pr.Seen()
            record.at_printer_print = which
        record.at_printer.take(reading)

    def printer_reading(self, code):
        """(the reading of the printer's report at the last sync or None, a copy of the
        marks of the print going on at the printer or None)."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None:
                return None, None
            return record.reading, copy.deepcopy(record.at_printer)

    def hand_out(self, code):
        """The job a sync answers with, as `store_status` would hand it out, without
        storing a snapshot: what a held sync answers with when its wait ends (the connector
        may have posted a newer snapshot meanwhile, which must not be overwritten)."""
        code = self._key(code)
        if code is None:
            return None
        with self._lock:
            record = self._get(code)
            if record is None:
                return None
            return self._offer_job(record, self._clock())

    def _offer_job(self, record, now):
        """Hand out the record's published job (a pending one becomes handed_out), with
        what a restarted connector needs; None when there is none. Caller holds the lock."""
        job = record.job
        if job is None or not job.get('published', True):
            return None
        if job['state'] == 'pending':
            job['state'] = 'handed_out'
            job['handed_out_at'] = now
            delivery = self._deliveries.get(job['id'])
            if delivery is not None:
                delivery.handed_out(now)
                self._note(delivery)
        offered = dict(job)
        # What a restarted connector needs to rebuild its hold on the printer: the gate's
        # age for this job, and the printer's last start granted to an earlier one.
        if job.get('start_granted_at') is not None:
            offered['start_granted_age_s'] = int(now - job['start_granted_at'])
        last = record.last_grant
        if last is not None and last['id'] != job['id']:
            offered['previous_start'] = {'id': last['id'], 'filename': last['filename'],
                                         'age_s': int(now - last['at'])}
            # The relay followed that print to the printer's own report of its end: a
            # restarted connector need not hold the printer for it.
            earlier = self._deliveries.get(last['id'])
            if earlier is not None and earlier.state == dl.DONE:
                offered['previous_start']['ended'] = True
        return offered

    def _follow_prints(self, code, status, progress, now, reading=None):
        """Every live delivery job of this printer hears the sync. Caller holds the lock."""
        for delivery in list(self._deliveries.values()):
            if delivery.code != code or delivery.final:
                continue
            delivery.heard(now)
            delivery.printer_word(status)
            delivery.figures_read(reading)
            if (isinstance(progress, dict) and progress.get('id') == delivery.job_id):
                delivery.connector_progress(progress, now)
            if delivery.stage in dl.STARTING and delivery.printer_shows_it_going(status):
                # The printer shows this job's file going before the connector's
                # acknowledgement arrived (it may be on its way through a link that is
                # down): the printer's own report is the evidence that it started. An end
                # naming the file is not: it may be the previous print's, left over, and
                # only the connector can tell (see "How a start is decided").
                delivery.started(now)
            delivery.print_report(status, now, reading)
            delivery.refresh(now)
            self._note(delivery)

    def finish_job(self, code, job_id, *, ok, reason, error_code=None, detail=None,
                   fields=None, variant=None):
        """Record an acknowledgement. Returns (found, group_number); found False means the
        connector acked a job this relay no longer holds, which the connector treats as final.

        `error_code` is the connector's code for the failure, `detail` its evidence, `fields`
        the figures that fill its sentence (errors.connector_fields keeps the known ones),
        `variant` the sentence of a code that has several (errors.VARIANTS)."""
        code = self._key(code)
        if code is None:
            return False, None
        with self._lock:
            record = self._get(code)
            if record is None or record.job is None or record.job['id'] != job_id:
                return False, None
            job = record.job
            group_number = job.get('group_number')
            if not isinstance(error_code, str) or not error_code:
                error_code = None
            # The caller cancelled and the job stopped before the start, whatever stopped
            # it: the caller asked for a cancel, and a cancel is what happened.
            if not ok and job['cancel_requested'] and job['start_granted_to'] is None:
                error_code = 'delivery.cancelled'
            self._finish(code, record, job, ok=bool(ok), reason=reason,
                         error_code=None if ok else error_code, detail=detail,
                         fields=fields, variant=variant)
            self._touch(record)
            return True, group_number

    # -- the start gate and cancellation -------------------------------------------------

    def grant_start(self, code, job_id, instance):
        """May the connector start this job's file on the printer now? One of:

        - 'start': yes. Granted once, to one connector process (`instance`); the same process
          asking again (a repeated request) is answered 'start' again;
        - 'cancelled': the caller cancelled it, never start it;
        - 'refused': another connector process holds the grant: never start it a second time;
        - 'unknown': the relay holds no such job (finished, expired, or the relay restarted);
        - 'no_instance': the request named no connector process, so no grant could keep the
          start to one process: refused, and nothing is granted.

        From the grant on, a cancel is refused: the file may be printing."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None or record.job is None or record.job['id'] != job_id:
                return 'unknown'
            if not isinstance(instance, str) or not instance.strip():
                return 'no_instance'
            job = record.job
            if job['cancel_requested']:
                return 'cancelled'
            instance = instance[:MAX_INSTANCE_CHARS]
            if job['start_granted_to'] is None:
                job['start_granted_to'] = instance
                job['start_granted_at'] = self._clock()
                record.last_grant = {'id': job_id, 'filename': job['filename'],
                                     'at': job['start_granted_at']}
                delivery = self._deliveries.get(job_id)
                if delivery is not None:
                    delivery.gate_passed = True
                    delivery.connector_progress({'stage': 'starting'}, self._clock())
                    self._note(delivery)
                self._touch(record)
                return 'start'
            return 'start' if job['start_granted_to'] == instance else 'refused'

    def stop_following(self, code, job_id):
        """The caller stops following a delivery job past the start gate whose report is
        stale. One of 'stopped' (it ends `failed`, `delivery.outcome_unknown`, and its job
        slot is freed), 'fresh' (the printer is still reporting it: refused, the print can
        only be stopped at the printer), 'not_shown' (past the gate, fresh word, and the
        printer has not shown the print yet: refused, the connector is still watching),
        'not_started' (before the gate: cancel it instead), 'final', 'unknown'.

        A later send is still guarded by the printer's own report: a printer that is busy,
        or that cannot be heard, refuses it."""
        code = self._key(code)
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.code != code:
                return 'unknown'
            self._get(code)                  # applies the job slot's lazy deadlines
            now = self._clock()
            if not delivery.final and delivery.refresh(now):
                self._note(delivery)
            if delivery.final:
                return 'final'
            if not delivery.gate_passed:
                return 'not_started'
            if delivery.stale_age is None:
                # Fresh word: following the print, the printer reports it; before that, the
                # printer has not shown it yet, and nobody may be told it is running.
                return 'fresh' if delivery.stage in dl.FOLLOWING else 'not_shown'
            delivery.outcome_unknown(now, 'the caller stopped following it')
            self._note(delivery)
            return 'stopped'

    def cancel(self, code, job_id):
        """The caller cancels a delivery job. Returns one of 'cancelled' (it was still
        waiting for the connector: done at once), 'cancelling' (the connector holds it: it stops
        on its next sync, and the job ends as cancelled once it has), 'being_sent' (the start
        was granted and the connector has not yet said the command went: it may be going now),
        'too_late' (the start command was sent, or the printer showed the print), 'final'
        (already over), 'unknown'."""
        code = self._key(code)
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.code != code:
                return 'unknown'
            record = self._get(code)
            job = record.job if record is not None else None
            if job is None or job['id'] != job_id:
                if delivery.final:
                    return 'final'
                return 'too_late' if delivery.start_sent else 'being_sent'
            if job['start_granted_to'] is not None:
                return 'too_late' if delivery.start_sent else 'being_sent'
            if job['state'] == 'pending':
                self._finish(code, record, job, ok=False, reason='cancelled',
                             error_code='delivery.cancelled')
                self._touch(record)
                return 'cancelled'
            job['cancel_requested'] = True
            delivery.cancel_requested = True
            delivery._emit(self._clock())
            self._note(delivery)
            self._touch(record)
            return 'cancelling'

    # -- delivery reports ---------------------------------------------------------------

    def delivery_report(self, code, job_id):
        """The latest progress report of one of this printer's delivery jobs, or None."""
        code = self._key(code)
        with self._lock:
            self._get(code)                  # applies the job slot's lazy deadlines
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.code != code:
                return None
            if delivery.refresh(self._clock()):
                self._note(delivery)
            return copied(delivery.report)

    def sweep(self):
        """Drop every expired record and every final delivery job past its keeping time,
        at most once a minute on the relay's clock. Returns how many went."""
        with self._lock:
            now = self._clock()
            if self._last_sweep is not None and now - self._last_sweep < SWEEP_EVERY_SECONDS:
                return 0
            self._last_sweep = now
            removed = 0
            # Delivery jobs first: one past the gate with a day of no fresh word ends as
            # `delivery.outcome_unknown` here, before its printer's record can go.
            for delivery in list(self._deliveries.values()):
                if delivery.refresh(now):
                    self._note(delivery)
            for code in list(self._records):
                if self._get(code) is None:
                    removed += 1
            for job_id, delivery in list(self._deliveries.items()):
                if delivery.final and now - delivery.finished_at > dl.FINAL_TTL_SECONDS:
                    del self._deliveries[job_id]
                    removed += 1
                elif not delivery.final and delivery.code not in self._records:
                    # Its printer's record went after a day with nothing from anyone. The
                    # delivery job is not dropped: it ends here and keeps its final report
                    # for FINAL_TTL_SECONDS, so a caller polling only the job route learns
                    # how it ended instead of being told there is no record.
                    self._end_orphan(delivery, now)
            return removed

    def _end_orphan(self, delivery, now):
        """End a live delivery job whose printer's record expired. Caller holds the lock.

        Past the start gate the print may have run: `delivery.outcome_unknown`. Before it,
        the file was never started, and the job slot's own deadlines say why."""
        if delivery.gate_passed:
            delivery.outcome_unknown(now, 'the printer\'s record expired after a day '
                                          'without word')
        elif delivery.state == dl.QUEUED:
            delivery.fail(now, errors.report_for_code(
                'delivery.job_not_picked_up',
                detail='the printer\'s record expired before the job was collected'))
        else:
            delivery.fail(now, errors.report_for_code(
                'delivery.job_not_confirmed',
                detail='the printer\'s record expired before a start was asked for',
                minutes=JOB_HANDED_OUT_TIMEOUT_SECONDS // 60))
        self._note(delivery)

    def counts(self):
        """How many records and delivery jobs the relay holds, for tests and support."""
        with self._lock:
            return {'records': len(self._records), 'deliveries': len(self._deliveries)}

    def ping(self, code):
        """Read-only health answer for the connector's status command.

        Stores nothing: it is no word of the connector's run, so the record's `connector_seen_at`
        is left as it was."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None:
                return {'ok': True, 'waiting': True, 'online': False}
            return {'ok': True,
                    'waiting': record.connector_seen_at is None,
                    'online': self._is_fresh(record, self._clock())}

    # -- for the contract's Relay (service.py) --------------------------------------------

    def publish_job(self, code, job_id):
        """Let the connector be handed a job claimed with `published=False`."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is not None and record.job is not None and record.job['id'] == job_id:
                record.job['published'] = True

    def forget_job(self, code, job_id):
        """Take back a job claimed with `published=False` as if it had never been claimed:
        its slot, its delivery job, its transitions and its touch."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is not None and record.job is not None and record.job['id'] == job_id:
                record.job = None
            self._deliveries.pop(job_id, None)
            self._touched.discard(job_id)
            kept = [step for step in self._transitions if step.job_id != job_id]
            self._transitions.clear()
            self._transitions.extend(kept)

    def end_job(self, code, job_id, report):
        """End a delivery job that has not ended with `report` as its final report (its
        printer removed, its connector in need of a restart), wherever it stands, its slot
        freed. Returns whether it ended it."""
        code = self._key(code)
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.final or delivery.code != code:
                return False
            record = self._records.get(code)
            if record is not None and record.job is not None and record.job['id'] == job_id:
                record.job = None
            delivery.fail(self._clock(), report)
            self._note(delivery)
            return True

    def print_stop_sent(self, job_id, stopped_by):
        """The connector told the printer to stop this delivery job's print, for the user in
        `stopped_by` (`{"kind": "user", "user_key", "name"}`): a print that then ends other
        than finished ends stopped by that user. Returns whether the job is held."""
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.final:
                return False
            delivery.print_stop_by = dict(stopped_by)
            return True

    def print_stop_withdrawn(self, job_id):
        """The reverse of `print_stop_sent`: the print stop sent for this delivery job did not
        stop the print (the printer went on) or was replaced, so its end is again decided by
        the ordinary rule. Returns whether the job is held."""
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None or delivery.final:
                return False
            delivery.print_stop_by = None
            return True

    def peek_start(self, code, job_id, instance):
        """What `grant_start` would answer now, changing nothing: 'start' (and whether it
        would be the first yes), 'cancelled', 'refused', 'unknown' or 'no_instance'.
        Returns (outcome, first)."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None or record.job is None or record.job['id'] != job_id:
                return 'unknown', False
            if not isinstance(instance, str) or not instance.strip():
                return 'no_instance', False
            job = record.job
            if job['cancel_requested']:
                return 'cancelled', False
            instance = instance[:MAX_INSTANCE_CHARS]
            if job['start_granted_to'] is None:
                return 'start', True
            return ('start' if job['start_granted_to'] == instance else 'refused'), False

    def facts(self, job_id):
        """What the contract's Relay records of one delivery job, as plain data, or None:
        its state and stage, whether the connector collected it, whether the start gate was
        passed and the start command said sent, whether a cancel is marked, its report and,
        once final, when it ended."""
        with self._lock:
            delivery = self._deliveries.get(job_id)
            if delivery is None:
                return None
            record = self._records.get(delivery.code)
            job = (record.job if record is not None and record.job is not None
                   and record.job['id'] == job_id else None)
            return {
                'state': delivery.state,
                'stage': delivery.stage,
                'final': delivery.final,
                'collected': delivery.state != dl.QUEUED or (
                    job is not None and job['state'] == 'handed_out'),
                'gate_passed': delivery.gate_passed,
                'start_sent': delivery.start_sent,
                'cancel_requested': delivery.cancel_requested or bool(
                    job is not None and job['cancel_requested']),
                'finished_at': delivery.finished_at,
                'going_at': delivery.going_at,
                'end_read_at': delivery.end_read_at,
                'sequence': delivery.sequence,
                'report': copied(delivery.report),
                'marks': delivery.seen.as_record(),
                'printer_codes': list(delivery.printer_codes),
            }

    def printer_status(self, code):
        """(the connector's last snapshot or None, when it arrived or None), applying the lazy
        deadlines first."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None:
                return None, None
            # The printer's report is read through `printer_reading`, never by a caller:
            # it is not copied out at every status answer.
            status = None if record.status is None else {
                key: value for key, value in record.status.items() if key != 'printer_report'}
            return copied(status), record.status_received_at

    def refusal_for(self, code):
        """Why a send to this printer cannot go ahead now, as `claim_job` would say it, or
        None. Changes nothing."""
        code = self._key(code)
        with self._lock:
            record = self._get(code)
            if record is None:
                return 'No printer paired'
            return self._refusal(record)

    def restore(self, code, *, job_id, filename, size, sha256, download_path, sent_at,
                collected_at, cancel_asked, start_allowed_to, start_allowed_at, start_sent,
                sequence, marks=None, print_from=None, build_plate=None):
        """Rebuild a delivery job that has not ended from its record, after a restart.
        `marks`: the record itself, or anything holding its marks of what has been seen of
        the print (printer_reading.Seen.from_record).

        Its slot is held again while the start command has not been said sent, with the
        deadlines counted from `sent_at` and `collected_at`; its report goes on from the
        record's `sequence` plus one, with the print's figures left out until the connector's
        next sync. Nothing is noted for the log or the streams."""
        code = self._key(code)
        with self._lock:
            if job_id in self._deliveries:
                return
            record = self._get(code, create=True)
            now = self._clock()
            delivery = dl.Delivery(job_id, code, filename=filename, group_number=None, now=now,
                                   stale_after_s=self._stale_after_s,
                                   end_settle_s=self._end_settle_s)
            if collected_at is not None:
                delivery.state = dl.RUNNING
                delivery.running_since = collected_at
            delivery.cancel_requested = bool(cancel_asked) and start_allowed_to is None
            if start_allowed_to is not None:
                delivery.gate_passed = True
                delivery.start_granted_to = start_allowed_to
                delivery.state = dl.RUNNING
                delivery.stage = 'starting'
            if marks is not None:
                delivery.seen = pr.Seen.from_record(marks)
            if start_sent:
                delivery.start_sent = True
                # Printing once a stage of the class printing was marked, else preparing,
                # until the connector's next sync brings the printer's word.
                delivery.stage = ('printing' if delivery.seen.printing_begun(pr.NOTHING)
                                  else 'preparing')
                # The printer may not have shown it yet: it has its five minutes.
                delivery.vanish_after_s = dl.RESTORED_VANISH_SECONDS
                # The connector's acknowledgement, given once the print is seen, wrote
                # `printer_file`; a stage is marked only while the printer shows the print.
                if not (delivery.seen.stages or (marks or {}).get('printer_file')):
                    allowed_at = now if start_allowed_at is None else start_allowed_at
                    delivery.left_over_until = allowed_at + dl.RESTORED_VANISH_SECONDS
                # Did the relay itself see it going? A stage says so; a Prusa reports none, and
                # its figures, this print's once it is shown, say so beside the acknowledgement.
                delivery.last_seen_going = bool(delivery.seen.stages) or (
                    delivery.seen.figures_given
                    and bool((marks or {}).get('printer_file')))
            delivery.sequence = int(sequence)
            # Its next progress line says it was taken up after a restart.
            delivery.progress_restored = True
            delivery.transitions.clear()
            delivery._emit(now)
            delivery.transitions.clear()
            self._deliveries[job_id] = delivery
            if start_allowed_at is not None:
                if (record.last_grant is None or record.last_grant['at'] < start_allowed_at):
                    record.last_grant = {'id': job_id, 'filename': filename,
                                         'at': start_allowed_at}
            if not start_sent and record.job is None:
                record.job = {
                    'id': job_id, 'download_path': download_path, 'filename': filename,
                    'created_at': sent_at,
                    'state': 'pending' if collected_at is None else 'handed_out',
                    'group_number': None, 'handed_out_at': collected_at, 'size': size,
                    'sha256': sha256, 'cancel_requested': bool(cancel_asked),
                    'start_granted_to': start_allowed_to, 'published': True}
                if print_from is not None:
                    record.job['print_from'] = dict(print_from)
                if build_plate is not None:
                    record.job['build_plate'] = build_plate
                if start_allowed_at is not None:
                    record.job['start_granted_at'] = start_allowed_at
            record.latest_delivery = job_id
            self._touch(record)

    def progress_due(self, transfer_s, print_s):
        """`[(job id, figures)]` of each delivery job whose progress line is due now
        (deliveries.Delivery.progress_due), in the order of their ids."""
        with self._lock:
            now = self._clock()
            due = []
            for job_id in sorted(self._deliveries):
                figures = self._deliveries[job_id].progress_due(now, transfer_s, print_s)
                if figures is not None:
                    due.append((job_id, figures))
            return due

    def named_values(self):
        """Every serial number and address the snapshots this engine keeps name (the
        printer's `serial` and `address`, a followed printer's `from` and `to`, the outage's
        computer's `address_now` and `address_then`): the texts as kept, for the relay's
        `values_in_hand`."""
        with self._lock:
            snapshots = [record.status for record in self._records.values()
                         if isinstance(record.status, dict)]
        return {value for snapshot in snapshots for value in snapshot_values(snapshot)}

    def tick(self):
        """Apply every lazy deadline now, to every record and every delivery job that has
        not ended, then sweep. What the contract's Relay does every five seconds."""
        with self._lock:
            now = self._clock()
            for code in list(self._records):
                self._get(code)
            for delivery in list(self._deliveries.values()):
                if not delivery.final and delivery.refresh(now):
                    self._note(delivery)
        self.sweep()
