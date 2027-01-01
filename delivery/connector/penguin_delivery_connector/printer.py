"""The only module that touches bambulabs_api.

Two jobs. `map_status` turns the printer's own report document into the snapshot: the
printer's main state in the seven-word vocabulary the relay uses, its figures as numbers,
and the printer's report passed on as reported (printer_report.py) -- a pure function of a
dictionary, so a captured fixture pins it. The connector reads nothing of the report but
the main state: the stage, a fault and its weight, and every word about the printer are
the relay's. `PrinterLink` is the thin shim over the library: connect, read, upload,
verify, delete, start.

**One reading for every model** (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"One reading for every model: the connector"). The link reads the printer's family from the
sync answer (`take_family`): every request for a whole report goes through one gate keeping
the family's least gap (`WholeReportGate`), the library's own requests among them; before a
start on a family that reports changes it asks a whole fresh report (`before_start`); the
start is the connector's own message (`start_message`), its `url` and the upload's folder by
the family, its answer kept (`start_answer`); and for a model whose standing is `believed` it
notes the model's answer, the start, its answer and the listing's entry (`on_note`, level
`info`).

The library is imported at the top, as every module of the package imports what it uses:
`connector.py`'s entry imports every module before it runs a command (entry.py), so that a
later reinstall of the package beside a running `run` changes no code `run` goes on to use.

**The library's own log.** bambulabs_api logs through the `bambulabs_api` logger, and some
of its lines look like failures when nothing failed (the H2S's `426 Failure reading
network stream` after an upload that arrived whole). PrinterLink takes that logger over:
nothing from it reaches the console as it is. Lines logged during an upload are kept as the
upload's evidence; warnings and errors at other times are passed to the connector's log as one
plain line beginning "printer library said:", and everything below a warning is dropped.
"""

import json
import logging
import os
import random
import re
import select
import socket
import ssl
import sys
import threading
import time

import bambulabs_api

from penguin_delivery_connector import certificate as certificate_module
from penguin_delivery_connector import chamber_light
from penguin_delivery_connector import printer_report as report_module
from penguin_delivery_connector import warning_answer as warning_module
from penguin_delivery_connector.real_time import RealTime
from penguin_delivery_connector.telemetry import connect_reason
from penguin_delivery_connector.telling import SECRET_MARK

#: The MQTT reason codes of a refused login: 4 and 5 (MQTT 3.1.1, "bad user name or
#: password", "not authorized") and 134 and 135 (MQTT 5): the access code refused.
ACCESS_REFUSED = frozenset({4, 5, 134, 135})

#: The least gap between two requests for a printer's whole report until a sync answer names
#: its family's (docs/specs/2026-12-15-other-bambu-models-design-details.md, "The gate"): the
#: safe figure for a printer that reports changes. A setting, `run --whole-report-seconds`,
#: which also caps the family's figure (so the joined suite's small value holds for every
#: family).
WHOLE_REPORT_SECONDS = 300

#: The request for the printer's whole report, in the printer library's form (its `pushall`,
#: which the H2S answers with its whole report: seen).
PUSHALL_MESSAGE = {'pushing': {'command': 'pushall'}}

#: The most seconds `before_start` waits for a whole report it asked for: the run loop's wait
#: for the printer (run_loop.PRINTER_WAIT_SECONDS; a test holds them equal, since the run loop
#: imports this module and not the other way round). A setting of the link
#: (`before_start_wait_s`), for the suites.
BEFORE_START_WAIT_SECONDS = 10 * 60.0
#: How often that wait looks again, sending a request the gate held once its gap has ended.
BEFORE_START_POLL_SECONDS = 1.0
#: `before_start`'s word when its wait was interrupted: no refusal, and not ready.
INTERRUPTED = object()


class WholeReportGate:
    """The one gate every request for the printer's whole report goes through: at most one
    request in `every_s` seconds on `clock` (the family's `whole_report_every_s`), but for a
    start's, which goes at once and counts as the last (`go`). A request the gate holds is
    kept (`pending`) and sent by the next `tick` once the gap has ended, never dropped; many held requests are one. `want()` holds a request without sending,
    for a thread that must not send (the printer library's own). Thread-safe: the decision
    is taken under a lock and the send made outside it; a send that raises still counts."""

    def __init__(self, clock, every_s=WHOLE_REPORT_SECONDS):
        self._clock = clock
        self.every_s = every_s
        self.pending = False
        self._last = None
        self._lock = threading.Lock()

    def _due(self):
        return self._last is None or self._clock() - self._last >= self.every_s

    def want(self):
        with self._lock:
            self.pending = True

    def claim(self):
        """True, counting a request as sent now, when the gap allows; else the request is
        held and False. For a caller that sends itself and lets its own errors through."""
        with self._lock:
            if not self._due():
                self.pending = True
                return False
            self._last = self._clock()
            self.pending = False
            return True

    def go(self, send):
        """Send now whatever the gap, which begins anew; a held request is this one."""
        with self._lock:
            self._last = self._clock()
            self.pending = False
        self._send(send)

    def ask(self, send):
        """Send now when the gap allows, else hold the request. True when sent."""
        if not self.claim():
            return False
        self._send(send)
        return True

    def tick(self, send):
        """Send a held request when its gap has ended. True when sent."""
        with self._lock:
            if not self.pending or not self._due():
                return False
            self._last = self._clock()
            self.pending = False
        self._send(send)
        return True

    @staticmethod
    def _send(send):
        try:
            send()
        except Exception:                   # noqa: BLE001  (a request never breaks its asker)
            pass

# The only state names that leave this module.
IDLE = 'idle'
RUNNING = 'running'
PAUSED = 'paused'
FINISHED = 'finished'
ERROR = 'error'
UNREACHABLE = 'unreachable'
#: The printer's main state is one this version does not know: nobody can tell whether a
#: print is going on. A new send is refused; a followed print shows as stale.
UNRECOGNISED_STATE = 'unrecognised'

# -- What the printer's main state means for the connector's own rules -------------------
#
# The one table. The connector reads of the printer's report only its main state
# (`gcode_state`), for its three rules: the start gate, the hold of a start, and whether
# the printer is free for a send. Each main state is in one of six classes;
# README-details.md lists them ("What the printer's report means"), and a test checks that
# it names each.
#
# - going: the print is under way;
# - waiting: the printer has paused the print (PAUSE). NEVER an end;
# - ended_well: the print finished;
# - ended_badly: the printer's own state says the print ended without finishing;
# - idle: no print;
# - unrecognised: the main state is the library's placeholder for one it could not read.
#
# Nothing else moves a class: not the stage, not an error of the print, not a health
# report of any level. What a fault weighs, whether a print waits for a person and every
# word about the printer are meaning, and meaning is the relay's (it reads the printer's
# report, passed on whole). A main state not in the table is unrecognised as a whole, its
# raw value kept in the snapshot (`unrecognised`), and it never ends a print.

GOING = 'going'
WAITING = 'waiting'
ENDED_WELL = 'ended_well'
ENDED_BADLY = 'ended_badly'
NO_PRINT = 'idle'
UNRECOGNISED = 'unrecognised'

#: How each class reads in the snapshot's `state`, the seven-word vocabulary the relay uses
#: (with `unreachable`).
CLASS_STATE = {GOING: RUNNING, WAITING: PAUSED, ENDED_WELL: FINISHED, ENDED_BADLY: ERROR,
               NO_PRINT: IDLE, UNRECOGNISED: UNRECOGNISED_STATE}

#: The printer's main state (`gcode_state`) -> its class. The names are bambulabs_api's
#: GcodeState; the upstream check (`make test-upstream`) fails when the library names one
#: this table does not. PREPARE is a real print in its first seconds, so it is going; the
#: library's own UNKNOWN, its placeholder for a state it could not read, is never an end and
#: never free.
PRINTER_VALUES = {
    'IDLE': NO_PRINT,
    'PREPARE': GOING,
    'RUNNING': GOING,
    'PAUSE': WAITING,
    'FINISH': ENDED_WELL,
    'FAILED': ENDED_BADLY,
    'UNKNOWN': UNRECOGNISED,
}

#: Each main state as the snapshot's `state` reads it.
GCODE_STATE_MAP = {value: CLASS_STATE[kind] for value, kind in PRINTER_VALUES.items()}

# The compound extensions a sliced file can carry, longest first.
_EXTENSIONS = ('.gcode.3mf', '.3mf', '.gcode')

#: The plate inside the archive to print. The slice service slices one plate and Orca
#: numbers it 1 (Metadata/plate_1.gcode inside the sliced file). Named rather than written
#: into the start call, so the sliced-file contract can pin the two together once it is
#: written: the connector never imports the slice service, so a test is the only place they
#: meet.
PLATE_NUMBER = 1

#: The places a start can name, the contract's `filament-source-places.json` (read by a test
#: here, as by one of the relay's): the external spool; an AMS unit 0 to 3 with its slots 0 to
#: 3, `ams_mapping` `unit * 4 + slot`; an AMS HT unit 128 to 135 with its one slot, 0, the
#: unit's own number. That the printer draws from the slot the start command names: seen Sun
#: 2026-12-13 for unit 0 slot 0 (`ams_mapping` [0]); other slots and units believed.
EXTERNAL = {'kind': 'external'}
AMS_UNITS = range(0, 4)
AMS_SLOTS = range(0, 4)
AMS_HT_UNITS = range(128, 136)


class Unnamable(ValueError):
    """A job's `print_from` names no place the start command can name."""


def _plain_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def start_fields(source):
    """The start command's `use_ams` and `ams_mapping` for a job's `print_from`, exactly
    `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`. Raises
    Unnamable for any other shape or number."""
    if source == EXTERNAL and isinstance(source, dict):
        # The one form that has run on the H2S.
        return {'use_ams': False, 'ams_mapping': [0]}
    if not (isinstance(source, dict) and set(source) == {'kind', 'unit', 'slot'}
            and source['kind'] == 'ams'
            and _plain_int(source['unit']) and _plain_int(source['slot'])):
        raise Unnamable(f'not a filament source the start command can name: {source!r:.120}')
    unit, slot = source['unit'], source['slot']
    if unit in AMS_UNITS and slot in AMS_SLOTS:
        return {'use_ams': True, 'ams_mapping': [unit * 4 + slot]}
    if unit in AMS_HT_UNITS and slot == 0:
        return {'use_ams': True, 'ams_mapping': [unit]}
    raise Unnamable(f'no AMS unit {unit} slot {slot} the start command can name')


#: The one look after the start gate (`slot_look`): the chosen slot holds a spool, holds
#: none, or is not known.
SLOT_HOLDS = 'holds'
SLOT_EMPTY = 'empty'
SLOT_NOT_KNOWN = 'not_known'


def _same_id(value, number):
    if isinstance(value, bool):
        return False
    if _plain_int(value):
        return value == number
    return isinstance(value, str) and value.strip() == str(number)


def slot_look(printer_report, source):
    """What the merged printer's report says of the AMS slot `source` names, by one path
    only, `ams.ams[].tray[]`, units and trays matched by their `id`: (SLOT_HOLDS, None) when
    its tray has a `tray_type`, (SLOT_EMPTY, None) when the tray is there with none, else
    (SLOT_NOT_KNOWN, why): `no_units` (no list of units there: a merge after a reconnection,
    or sources in a form the connector does not know), `unit_not_listed` or `slot_not_listed`.
    No presence bit and no material is read: a third form the relay's tables learn needs no
    change here, only this look is then not made. Believed, not yet seen at the H2S: that an
    empty slot's tray carries no `tray_type`."""
    ams = printer_report.get('ams') if isinstance(printer_report, dict) else None
    units = ams.get('ams') if isinstance(ams, dict) else None
    if not isinstance(units, list):
        return SLOT_NOT_KNOWN, 'no_units'
    unit = next((u for u in units if isinstance(u, dict)
                 and _same_id(u.get('id'), source['unit'])), None)
    if unit is None:
        return SLOT_NOT_KNOWN, 'unit_not_listed'
    trays = unit.get('tray')
    tray = next((t for t in trays if isinstance(t, dict)
                 and _same_id(t.get('id'), source['slot'])), None) \
        if isinstance(trays, list) else None
    if tray is None:
        return SLOT_NOT_KNOWN, 'slot_not_listed'
    return (SLOT_EMPTY, None) if tray.get('tray_type') in (None, '') else (SLOT_HOLDS, None)


#: The three outcomes of PrinterLink.delete: REMOVED when the printer confirmed the delete;
#: NOT_ON_PRINTER when it answered that there is no such file, or answered 550 in other words
#: and its listing shows that the file is not there (`_is_not_listed`); UNCONFIRMED for any
#: other answer, or none.
REMOVED = 'removed'
NOT_ON_PRINTER = 'not_on_printer'
UNCONFIRMED = 'unconfirmed'

# The printer's answer that it has no such file: a 550 that says so. A 550 that says
# anything else (a refusal, "Delete operation failed") is by itself no proof of absence.
_NO_SUCH_FILE_RE = re.compile(
    r'^550\b.*\b(no such file|not found|does not exist|doesn\'t exist)', re.IGNORECASE)
# An FTP server's reply begins with its three-digit code.
_FTP_REPLY_RE = re.compile(r'^\d{3}')
# How the library's connect_and_run logs the error it swallows.
_LIBRARY_FAILURE = 'Failed to execute function: '

# A job id is 'j' + hex: the relay builds it as "j" + secrets.token_hex(4), and a leading
# zero can be dropped, so 7 or 8 hex digits -- the same rule the relay applies. Deliberately
# tight: a wider pattern would strip suffixes this connector never wrote, turning a user's
# `part-jaded.gcode.3mf` into `part.gcode.3mf`.
_JOB_ID_RE = re.compile(r'^j[0-9a-f]{7,8}$')

# SSDP: Bambu printers announce themselves to this group and port. Binding the port is not
# enough on Linux -- without joining the group the kernel drops every datagram.
DISCOVERY_PORT = 2021
DISCOVERY_GROUP = '239.255.255.250'


def suffixed_name(filename, job_id):
    """`sample_part.gcode.3mf` + `j8f3a2c1` -> `sample_part-j8f3a2c1.gcode.3mf`.

    The job id is in the name the printer reports back, which is how the connector tells its
    own job from the previous one and how a restarted connector recognises a job already
    running. The wizard strips the suffix for display."""
    for ext in _EXTENSIONS:
        if filename.endswith(ext):
            return f"{filename[:-len(ext)]}-{job_id}{ext}"
    stem, ext = os.path.splitext(filename)
    return f"{stem}-{job_id}{ext}"


def job_in_name(filename):
    """The delivery job's id a name this connector wrote carries (`suffixed_name`), in
    either form the printer reports it, else None."""
    for ext in _EXTENSIONS + ('',):
        if filename.endswith(ext):
            stem = filename[:-len(ext)] if ext else filename
            _head, dash, tail = stem.rpartition('-')
            if dash and _JOB_ID_RE.match(tail):
                return tail
            if ext:
                return None
    return None


def strip_job_suffix(filename):
    """Undo suffixed_name for display. A name this connector did not write is left alone.
    The H2S reports the name without its extension (`subtask_name`), and that form is
    undone too."""
    for ext in _EXTENSIONS + ('',):
        if filename.endswith(ext):
            stem = filename[:-len(ext)] if ext else filename
            head, dash, tail = stem.rpartition('-')
            if dash and _JOB_ID_RE.match(tail):
                return f"{head}{ext}"
            if ext:
                return filename
    return filename


def name_without_extension(remote_name):
    """`sample_part-j8f3a2c1.gcode.3mf` -> `sample_part-j8f3a2c1`: what the H2S reports
    as `subtask_name` for the file it is printing."""
    for ext in _EXTENSIONS:
        if remote_name.endswith(ext):
            return remote_name[:-len(ext)]
    return os.path.splitext(remote_name)[0]


def reports_file(snapshot, remote_name):
    """Does this snapshot say the printer has our uploaded file as its current print?

    The H2S names its print in `subtask_name` without the extension, and puts the G-code
    path inside the archive (`/data/Metadata/plate_1.gcode`) in `gcode_file`. map_status
    keeps the first as `job_name`. A printer that reports the whole name is accepted too.
    The job id is in the name, so the previous print can never be mistaken for ours."""
    names = {snapshot.get('job_name') or '', snapshot.get('file') or ''}
    return bool({remote_name, name_without_extension(remote_name)} & names)


#: Characters Windows forbids in a file name, and control characters. Replaced in every
#: name this connector writes to disk or sends to the printer.
_FORBIDDEN_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED = frozenset({'CON', 'PRN', 'AUX', 'NUL', *(f'COM{n}' for n in range(1, 10)),
                               *(f'LPT{n}' for n in range(1, 10))})


def safe_file_name(name, fallback='sliced_part.gcode.3mf'):
    """A name that is a plain file name on Windows, macOS and Linux: no directory, no
    forbidden character, no reserved device name, no trailing dot or space, at most 120
    characters. The relay sends the name; the connector never trusts it."""
    name = os.path.basename(str(name or '').replace('\\', '/'))
    name = _FORBIDDEN_RE.sub('_', name).strip().rstrip('. ')
    if not name or name.startswith('.'):
        name = fallback
    stem = name.split('.', 1)[0]
    if stem.upper() in _WINDOWS_RESERVED:
        name = f'_{name}'
    if len(name) > 120:
        for ext in _EXTENSIONS:
            if name.endswith(ext):
                name = name[:120 - len(ext)] + ext
                break
        else:
            name = name[:120]
    return name


def _as_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def classify(report):
    """(class, unrecognised values) for one status document: its main state (`gcode_state`)
    read by PRINTER_VALUES, and nothing else.

    - a main state the table knows: its class, whatever else the document says (an error
      of the print or a health report of any level moves no class);
    - a main state the table does not know: unrecognised as a whole, its raw value kept;
    - no main state in the document at all: it says nothing about whether a print is going
      on, whatever its stage code, figures or file name say. Unrecognised as a whole, so it
      is never free (see "How a start is decided" in README-details.md)."""
    raw_state = report.get('gcode_state')
    if raw_state in (None, ''):
        return UNRECOGNISED, [NO_MAIN_STATE]
    kind = PRINTER_VALUES.get(str(raw_state).upper())
    if kind is None:
        return UNRECOGNISED, [f'gcode_state {str(raw_state)[:40]!r}']
    return kind, []


#: What `unrecognised` says of a picture that carries no main state: the printer has sent
#: only partial documents (or none with `gcode_state`) since the connector connected.
NO_MAIN_STATE = 'no main state (gcode_state) reported yet'


def map_status(report, *, printer=None, printer_report=None):
    """Turn one `mqtt_dump()['print']` document into the snapshot the relay stores.

    `printer_report` is the printer's `print` object as the connector merged it
    (printer_report.Merged), passed on as reported within its bound; None passes `report`
    itself. An empty document means no report has arrived over MQTT, which from the
    wizard's point of view is the printer being unreachable from the connector's computer,
    and there is no printer's report to pass on."""
    identity = printer or {'model': None, 'name': None, 'serial': None}
    if not isinstance(report, dict) or not report:
        return {'state': UNREACHABLE, 'file': '', 'job_name': '', 'percent': None,
                'remaining_min': None, 'layer': 0, 'layers': 0, 'stage_code': None,
                'unrecognised': None, 'whole': False, 'printer': identity,
                'printer_report': None, 'printer_report_cut': False}
    passed, cut = report_module.bounded(report if printer_report is None else printer_report)

    kind, unrecognised = classify(report)
    # The H2S puts our name, without its extension, in `subtask_name`; `gcode_file` is the
    # G-code path inside the archive (`/data/Metadata/plate_1.gcode`), which names nothing
    # a person or the start check can use. So `file` prefers the subtask name.
    job_name = str(report.get('subtask_name') or '')
    return {
        'state': CLASS_STATE[kind],
        'unrecognised': '; '.join(unrecognised)[:200] if unrecognised else None,
        'file': job_name or str(report.get('gcode_file') or ''),
        'job_name': job_name,
        # The stage and the figures as the printer reports them, as numbers, for a relay
        # that lists no ability; the relay that does reads them from the printer's report.
        'stage_code': _as_int(report.get('stg_cur')),
        # mc_percent is a whole percent; mc_remaining_time is MINUTES (the library's
        # docstring says seconds, but every Bambu printer documented by OpenBambuAPI
        # reports minutes here). tests/hardware_smoke.py settles it against the real H2S.
        'percent': _as_int(report.get('mc_percent')),
        'remaining_min': _as_int(report.get('mc_remaining_time')),
        'layer': _as_int(report.get('layer_num'), 0),
        'layers': _as_int(report.get('total_layer_num'), 0),
        # The picture carries the printer's main state. PrinterLink.snapshot narrows it to
        # "since the current connection began" (see "How a start is decided").
        'whole': report.get('gcode_state') not in (None, ''),
        'printer': identity,
        'printer_report': passed,
        'printer_report_cut': cut,
    }


class UploadFailed(Exception):
    """The file did not reach the printer whole. `detail` is the evidence for the log."""

    def __init__(self, message, detail=''):
        super().__init__(message)
        self.detail = detail


class UploadCancelled(Exception):
    """The delivery job was cancelled while its file was on its way to the printer."""


#: A socket that moves no byte for this long during an upload is given up on. ftplib has no
#: timeout of its own, so a stalled printer would otherwise hold the job for ever.
UPLOAD_SOCKET_TIMEOUT = 60.0


class _DataConnection:
    """An upload's data connection, as the library opened it: how it is closed, and where its
    time went (`spent`, PrinterLink.upload_spent).

    The library's TLS close (its `unwrap` option) waits for the printer's own. A P1P was
    believed, on Fri 2027-01-01, to answer it only once the connection ends, which took the
    whole UPLOAD_SOCKET_TIMEOUT. So `unwrap` here says the TLS close and ends the sending side
    alone. The library then closes the connection before it reads the printer's answer, and a
    close with the printer's session tickets unread is a reset, which takes what the printer
    has not read yet: so that close is put off to `ended`."""

    def __init__(self, clock, spent):
        self._clock, self._spent = clock, spent
        self._conn = None
        self._part, self._began = None, None

    def opened(self, conn):
        self._next('send_ms')
        if isinstance(conn, ssl.SSLSocket):
            self._conn = conn
            conn.unwrap = self._finish

    def ended(self):
        """The library's upload is over, with the printer's answer or without."""
        self._next(None)
        if self._conn is not None:
            ssl.SSLSocket.close(self._conn)

    def _next(self, part):
        now = self._clock()
        if self._part is not None:
            self._spent[self._part] = int((now - self._began) * 1000)
        self._part, self._began = part, now

    def _finish(self):
        self._next('close_ms')
        conn = self._conn
        conn.close = lambda: None
        conn.settimeout(0)
        while True:
            try:
                ssl.SSLSocket.unwrap(conn)
                break
            except ssl.SSLWantReadError:
                break                       # ours is said; the printer's is not waited for
            except ssl.SSLWantWriteError:
                if not select.select([], [conn], [], UPLOAD_SOCKET_TIMEOUT)[1]:
                    raise TimeoutError('timed out') from None
        socket.socket.shutdown(conn, socket.SHUT_WR)
        self._next('answer_ms')


_LIBRARY_LOGGER = 'bambulabs_api'
# An FTP LIST line: permissions, links, owner, group, size, three date fields, the name.
_LIST_RE = re.compile(r'^\S+\s+\d+\s+\S+\s+\S+\s+(?P<size>\d+)\s+\S+\s+\S+\s+\S+\s+(?P<name>.+)$')


def _is_not_listed(lines, name):
    """Does a listing that came whole show that the file `name` is not in the folder?

    A listing may spell a name otherwise than it was sent: with its folder, in other capitals,
    with letters outside ASCII changed, cut short, or as a short name of DOS (`PART-J~1.3MF`).
    The delivery job's id in the name is plain ASCII and no other file's, so a listing without
    it in any line holds the file only under a name cut before the id or a short one. Each of
    those leaves it open, and so do a name outside ASCII, whose cut form could not be told, a
    line that cannot be read, and an empty listing, which some servers give for a folder that
    is not there."""
    job = job_in_name(name)
    lines = [line.strip() for line in lines]
    lines = [line for line in lines if line and not re.fullmatch(r'total\s+\d+', line)]
    if job is None or not name.isascii() or not lines:
        return False
    for line in lines:
        match = _LIST_RE.match(line)
        if match is None:
            return False
        listed = match.group('name').rpartition('/')[2].lower()
        if not line.startswith('d') and (job in listed or name.lower().startswith(listed)
                                         or re.search(r'~\d', listed)):
            return False
    return True


#: What an upload keeps of the library's log as its evidence: at most this many lines, each
#: at most this long. The library logs every 32 kB block it sends at debug level, with the
#: block's bytes in the line; those records are never made (the logger is set to INFO) and
#: never kept, so the evidence is the same small size for any size of file.
CAPTURE_LINES = 20
CAPTURE_LINE_CHARS = 300


class _LibraryLog(logging.Handler):
    """Takes over bambulabs_api's logger. While an upload runs on a thread, that thread's
    records of INFO and above are kept, bounded, as the upload's evidence; otherwise a
    warning or worse becomes one plain line in the connector's log, and anything quieter is
    dropped."""

    def __init__(self):
        super().__init__(logging.INFO)
        self.forward = None
        self._capturing = {}           # thread id -> list of lines

    def emit(self, record):
        lines = self._capturing.get(threading.get_ident())
        if lines is not None and len(lines) >= CAPTURE_LINES:
            if len(lines) == CAPTURE_LINES:
                lines.append('(more lines from the printer library were dropped)')
            return
        try:
            line = record.getMessage()
        except Exception:              # a malformed record must not break the connector
            line = str(record.msg)
        line = _one_line(line)[:CAPTURE_LINE_CHARS]
        if lines is not None:
            lines.append(line)
            return
        if record.levelno >= logging.WARNING and self.forward is not None:
            self.forward(f'printer library said: {line}')

    def start_capture(self):
        lines = []
        self._capturing[threading.get_ident()] = lines
        return lines

    def stop_capture(self):
        # Not `release`: that is logging.Handler's own, which unlocks the handler.
        self._capturing.pop(threading.get_ident(), None)


_LIBRARY_LOG = _LibraryLog()


def take_over_library_log(forward):
    """Route bambulabs_api's log through `forward` (see the module docstring)."""
    logger = logging.getLogger(_LIBRARY_LOGGER)
    if _LIBRARY_LOG not in logger.handlers:
        logger.addHandler(_LIBRARY_LOG)
    # INFO, not DEBUG: below it the library logs each upload block's bytes and each whole
    # status document, which would cost memory and time for nothing.
    logger.setLevel(logging.INFO)
    logger.propagate = False
    _LIBRARY_LOG.forward = forward
    return _LIBRARY_LOG


class _CountingReader:
    """The file handed to the library's upload: counts the bytes it reads (which ftplib
    sends at once, block by block) for progress, and stops the upload when cancelled."""

    def __init__(self, handle, total, progress, cancelled):
        self._handle = handle
        self.total = total
        self.sent = 0
        self._progress = progress
        self._cancelled = cancelled
        self.was_cancelled = False

    def read(self, size=-1):
        if self._cancelled is not None and self._cancelled():
            self.was_cancelled = True
            raise UploadCancelled('the delivery job was cancelled during the upload')
        data = self._handle.read(size)
        self.sent += len(data)
        if self._progress is not None and data:
            self._progress(self.sent, self.total)
        return data

    def close(self):
        self._handle.close()

    @property
    def closed(self):
        return self._handle.closed


class PrinterLink:
    """One Bambu printer on the LAN.

    `printer_factory` exists so the tests can substitute a fake for bambulabs_api.Printer
    without the library being installed. `clock` is the monotonic clock the age of the
    printer's report is measured on. `log` receives the library's warnings as plain lines.
    `ports` overrides the printer's MQTT and FTPS ports ({'mqtt': n, 'ftps': n}) for the
    simulated printer; a real printer always uses 8883 and 990.

    `on_printer_message(payload, at)` is called on paho's thread with every message on the
    report topic, as the printer sent it, and the time on `wall_clock` it arrived, before
    the library reads it: so a payload the library cannot read is heard too. It must do no
    I/O; whatever it raises is swallowed."""

    def __init__(self, ip, serial, access_code, *, model=None, name=None,
                 printer_factory=None, clock=time.monotonic, log=None, ports=None,
                 on_printer_message=None, wall_clock=time.time,
                 whole_report_seconds=None, sleep=time.sleep, before_start_wait_s=None,
                 real_time=None):
        self.ip = ip
        #: The least gap between two requests for a whole report (`run
        #: --whole-report-seconds`, hidden from --help), until a sync answer names the
        #: printer's family, and the most it may be after (`take_family`).
        self.whole_report_seconds = (WHOLE_REPORT_SECONDS if whole_report_seconds is None
                                     else whole_report_seconds)
        #: The gate on whole reports: every request for one goes through it.
        self._gate = WholeReportGate(clock, self.whole_report_seconds)
        #: The printer's family as the last sync answer named it (`printer_family`:
        #: `standing`, `start_address`, `upload_folder`, `whole_report_every_s`, `reports`),
        #: None until one names it or while the printer's model is not known.
        self.family = None
        #: Whether any sync answer named the family (`take_family`), even as unknown. A link
        #: never told (a relay without `several_printers`, or a stand-in) is the H2S's, as
        #: every connector was before other models.
        self.family_named = False
        #: The library's own `pushall`, taken over at each connection so that its own
        #: requests go through the gate; None for a stand-in without one.
        self._library_pushall = None
        #: How many reports carrying the main state arrived, how many requests for a whole
        #: report were sent, and how many such reports had arrived when the last was sent:
        #: a report "after the request" is one that moves the first past the third.
        self._main_state_seq = 0
        self._sends = 0
        self._last_send_seq = 0
        self._sleep = sleep
        self.before_start_wait_s = (BEFORE_START_WAIT_SECONDS if before_start_wait_s is None
                                    else before_start_wait_s)
        #: Called with each note for a believed model, and for a status message of a form
        #: the merge does not know, as `telling.Telling.note`: `(kind, text, **fields)`.
        #: Never on the screen; a note at level `info`.
        self.on_note = None
        #: The delivery job of the last start this link published, and the printer's answer
        #: to it (`start_answer`); None before.
        self._start_job = None
        self._start_answer = None
        #: The printer's last answer to the model question, as text, and whether it was noted.
        self._model_answer = None
        self._model_answer_noted = False
        self.serial = serial
        self.access_code = access_code
        self.model = model
        self.name = name
        self._factory = printer_factory
        self._printer = None
        #: The TLS version of the last upload's data connection, or None (not yet, or none).
        self.upload_tls_version = None
        #: Where the time of the last upload went, in milliseconds: `send_ms` (to the last byte
        #: handed over), `close_ms` (the end of the data connection's sending side), `answer_ms`
        #: (the wait for the printer's answer) and `listing_ms`; a part not come to is left out.
        self.upload_spent = {}
        self._clock = clock
        #: What the report's age is measured on (real_time.RealTime): a sleep counts.
        self._real_time = real_time or RealTime(clock)
        self._log = log
        self._ports = ports or {}
        self._on_printer_message = on_printer_message
        self._wall_clock = wall_clock
        self._last_report = None
        self._last_change_at = None
        # When the printer last sent a status document, on `_real_time`; set by the library's
        # message callback. None until one arrives, or when the library offers no callback.
        self._document_at = None
        # Whether a document carrying the main state (`gcode_state`) has arrived since the
        # current connection to the printer began. None when the library offers no hooks
        # (a stand-in): then the merged picture alone decides.
        self._whole_since_connect = None
        #: Whether the printer is connected, as the library's hooks say; True without them.
        self._up = True
        #: Called with no arguments after each status document, on the library's thread.
        self.on_document = None
        #: Called with each fact about the connection, `(kind, **facts)`, on the library's
        #: thread: 'attempting', 'connected', 'failed', 'lost' (telemetry.PrinterWatch).
        self.on_connection = None
        #: The printer's report as the connector merges it from every message, fed by
        #: `_hearing`; None until that hook is installed (a library with no paho client),
        #: when the library's own report is passed on instead.
        self._merged = None
        #: Called with the size in bytes of the printer's report when a snapshot first has
        #: to cut it (`printer_report_cut`), and again only after one has fitted.
        self.on_report_cut = None
        self._cut_said = False
        #: The last `sequence_id` of a stop message in Orca's form: a count from a random
        #: start, so that a stop of this process is not taken for one sent at the printer's
        #: screen or by another program, whose own counts are small (`"285"` was seen).
        self._sequence = random.randrange(STOP_SEQUENCE_FROM, STOP_SEQUENCE_FROM * 2)
        #: The `sequence_id` of the last stop message published, None for the plain form or
        #: none sent; and the printer's answers to a stop heard since (stop_answers).
        self._answers_lock = threading.Lock()
        self.last_stop_sequence = None
        self._stop_sent = False
        self._stop_answers = []
        #: How many answers to a stop were heard since this link began (the run loop syncs
        #: at once when it rises).
        self.stop_answers_heard = 0
        #: The same of a warning answer (answer_warning): the `sequence_id` of the last message
        #: published, None before the first; the printer's replies since; how many were heard.
        self.last_warning_sequence = None
        self._warning_replies = []
        self.warning_replies_heard = 0
        #: The serial check's hooks (certificate.CheckedContext): `on_certificate(port,
        #: certificate)` for each check that passed, `on_other_serial(port, error)` for each
        #: that failed. Read at each connection, so they may be set after the link is made.
        self.on_certificate = None
        self.on_other_serial = None
        #: `on_secure(port, form)`: the form of each connection whose check passed.
        self.on_secure = None
        #: Whether the model was asked of the printer at this connection.
        self._model_asked = False

    def _document_arrived(self, *args):
        """The library's message callback: the printer has just spoken. The library hands
        the MQTT message last; a document that names the main state makes the picture whole
        for this connection."""
        self._document_at = self._real_time.now()
        if self._merged is None and _carries_main_state(args[-1] if args else None):
            # No message hook of its own (`_hearing` counts there): counted here.
            self._main_state_seq += 1
        if self._whole_since_connect is not None and not self._whole_since_connect:
            self._whole_since_connect = _carries_main_state(args[-1] if args else None)
        if self.on_document is not None:
            self.on_document()

    def _connected(self, *args):
        """The library's connect callback (also on its own reconnects): until a document
        with the main state arrives, the merged picture is the last connection's, so it
        is not whole. Its reason code (the fifth argument) says whether the printer took
        the connection or refused it, the access code among the reasons."""
        self._whole_since_connect = False
        if self._merged is not None:
            self._merged.reset()
        code = args[4] if len(args) > 4 else None
        if code is not None and getattr(code, 'is_failure', False):
            value = getattr(code, 'value', None)
            self._tell('failed', reason='access_code' if value in ACCESS_REFUSED else 'other',
                       detail=f'the printer refused the connection: {_one_line(code)}',
                       next_try_s=self._next_try_s())
            return
        self._up = True
        self._tell('connected', tls_version=self._tls_version())
        self._ask_model()
        # The connection's request for a whole report, the connector's own through the gate
        # (the library's own at each connection is turned off: `_take_over_pushall`).
        self._gate.ask(self._publish_pushall)

    def _ask_model(self):
        """Ask the printer its model (MODEL_QUESTION), once a connection; its answer is read
        in `_hearing`. Never raises: it runs on the library's thread."""
        try:
            client = self._printer.mqtt_client
            client._client.publish(client.command_topic, json.dumps(MODEL_QUESTION), qos=0)
            self._model_asked = True
        except Exception:
            pass

    def _hear_model(self, payload):
        if b'get_version' not in payload:
            return
        document = json.loads(payload)
        model = model_in_answer(document)
        if model:
            self.model = model
            # Kept whole for the note of a believed model, whose family a later sync names.
            self._model_answer = json.dumps(document)
            self._model_answer_noted = False
            self._note_model_answer()

    # -- the printer's family -------------------------------------------------------------------

    def take_family(self, family):
        """The printer's family as a sync answer names it (`printer_family`, or None while
        its model is not known): the gate keeps its `whole_report_every_s`, capped by the
        setting (`whole_report_seconds`); the start, the upload and `before_start` follow its
        `start_address`, `upload_folder` and `reports`. Called by the run loop at each sync
        answer that names it. Never raises."""
        self.family = dict(family) if isinstance(family, dict) else None
        self.family_named = True
        every = (self.family or {}).get('whole_report_every_s')
        usable = (isinstance(every, (int, float)) and not isinstance(every, bool)
                  and every > 0)
        self._gate.every_s = (min(every, self.whole_report_seconds) if usable
                              else self.whole_report_seconds)
        self._note_model_answer()

    @property
    def whole_report_gap_s(self):
        """The gate's gap now, in seconds."""
        return self._gate.every_s

    def _believed(self):
        return isinstance(self.family, dict) and self.family.get('standing') == 'believed'

    def _start_address(self):
        """`sdcard` or `store` (the H2S's, and the one used while no family is named)."""
        return 'sdcard' if (self.family or {}).get('start_address') == 'sdcard' else 'store'

    def _folder(self):
        """The family's upload folder as a prefix of the file's name (`models/`), or '' for
        the file store's root. A folder that climbs or names a drive is not followed."""
        folder = (self.family or {}).get('upload_folder')
        if not isinstance(folder, str):
            return ''
        folder = folder.strip().strip('/')
        if not folder or '..' in folder or '\\' in folder or ':' in folder:
            return ''
        return folder + '/'

    # -- the notes for a believed model -------------------------------------------------------

    def _secretless(self, text):
        text = str(text)
        if isinstance(self.access_code, str) and len(self.access_code) >= 4:
            text = text.replace(self.access_code, SECRET_MARK)
        return text

    def _note(self, kind, text, **fields):
        """One note (`on_note`), its texts cleaned of the access code. Never raises: it may
        run on the library's thread."""
        if self.on_note is None:
            return
        try:
            self.on_note(kind, self._secretless(text),
                         **{name: self._secretless(value) if isinstance(value, str) else value
                            for name, value in fields.items()})
        except Exception:                   # noqa: BLE001
            pass

    def _note_model_answer(self):
        if self._model_answer is None or self._model_answer_noted or not self._believed():
            return
        self._model_answer_noted = True
        self._note('believed_model_answer',
                   f'the printer answered the model question: {self._model_answer}',
                   answer=self._model_answer)

    def _tell(self, kind, **facts):
        """Hand one fact about the connection to `on_connection` (telemetry.PrinterWatch).
        Never raises: it runs on the library's thread."""
        if self.on_connection is None:
            return
        try:
            self.on_connection(kind, **facts)
        except Exception:
            pass

    def _paho(self):
        client = getattr(self._printer, 'mqtt_client', None)
        return getattr(client, '_client', None)

    def _next_try_s(self):
        """The wait before the library's next attempt, as its doubling delay will make it."""
        paho = self._paho()
        try:
            delay = paho._reconnect_delay
            low, high = paho._reconnect_min_delay, paho._reconnect_max_delay
            return low if delay is None else min(delay * 2, high)
        except Exception:
            return None

    def _tls_version(self):
        try:
            return self._paho().socket().version()
        except Exception:
            return None

    def _attempting(self, *_args):
        self._tell('attempting')

    def _attempt_failed(self, *_args):
        """The library's callback for an attempt whose connection failed: called inside the
        library's handler of the error, so the error is the one being handled."""
        error = sys.exc_info()[1]
        self._tell('failed', reason=connect_reason(error) if error else 'other',
                   detail=_one_line(error) if error else 'the connection failed',
                   next_try_s=self._next_try_s())

    def _disconnected(self, *args):
        self._up = False
        code = args[4] if len(args) > 4 else None
        age = None if self._document_at is None else int(self._real_time.since(self._document_at))
        self._tell('lost', reason='other', last_document_age_s=age,
                   detail=f'the connection to the printer closed: {_one_line(code)}'
                   if code is not None else 'the connection to the printer closed')

    def _make(self):
        if self._factory is not None:
            printer = self._factory(self.ip, self.access_code, self.serial)
            self._listen(printer)
            self._check_serial(printer)
            self._take_over_pushall(printer)
            return printer
        printer = bambulabs_api.Printer(self.ip, self.access_code, self.serial)
        self._listen(printer)
        self._check_serial(printer)
        self._take_over_pushall(printer)
        # The library parses each status document inside paho's network thread, and paho
        # re-raises a callback's exception there by default: one document that is not JSON
        # would end the thread, and with it every later status, while the socket stays
        # open. Suppressed, paho logs it (to the library's log, demoted) and goes on.
        printer.mqtt_client._client.suppress_exceptions = True
        if 'ftps' in self._ports:
            printer.ftp_client.port = self._ports['ftps']
        if 'mqtt' in self._ports:
            printer.mqtt_client._port = self._ports['mqtt']
        # Shut the upload's data connection down with a TLS close before closing it. Without
        # it, a TLS 1.3 server's session tickets are left unread, the close turns into a
        # reset, and the end of the file can be lost (the listing then refuses the upload).
        # The library's own option; the size check in upload() stays the guard either way.
        printer.ftp_client.ftps.unwrap = True
        return printer

    def _listen(self, printer):
        """Hear every status document as it arrives, through the library's own hook."""
        client = getattr(printer, 'mqtt_client', None)
        if client is not None and hasattr(client, 'on_message_handler'):
            client.on_message_handler = self._document_arrived
        if client is not None and hasattr(client, 'on_connect_handler'):
            client.on_connect_handler = self._connected
            self._whole_since_connect = False
            self._up = False
        if client is not None and hasattr(client, 'on_disconnect_handler'):
            client.on_disconnect_handler = self._disconnected
        # Each attempt and each failed one, from the MQTT library underneath (paho's
        # callbacks): what connector telemetry reports about connecting to the printer.
        paho = getattr(client, '_client', None)
        if paho is not None:
            try:
                paho.on_pre_connect = self._attempting
                paho.on_connect_fail = self._attempt_failed
            except Exception:
                pass
            library_on_message = getattr(paho, 'on_message', None)
            if library_on_message is not None:
                # Rule 4 of the merge asks for a whole report through the gate; a `msg` of a
                # form it does not know is noted.
                self._merged = report_module.Merged(
                    ask_whole=lambda: self._gate.ask(self._publish_pushall),
                    note=lambda text: self._note('printer_report_form', text))
                paho.on_message = self._hearing(library_on_message)

    def _take_over_pushall(self, printer):
        """The printer library's own requests for a whole report go through the gate: its
        request at each connection is turned off (the connector makes its own, `_connected`),
        and its `pushall`, which it calls itself after a silence, only asks the gate; the
        connector sends with the library's own method (`_send_pushall`)."""
        client = getattr(printer, 'mqtt_client', None)
        original = getattr(client, 'pushall', None)
        self._library_pushall = original if callable(original) else None
        if client is None:
            return
        try:
            if hasattr(client, 'pushall_aggressive'):
                client.pushall_aggressive = False
            if self._library_pushall is not None:
                client.pushall = self._library_asks
        except Exception:                   # noqa: BLE001  (a stand-in that refuses is left)
            pass

    def _library_asks(self):
        """The library's `pushall`, as the connector leaves it: a request held by the gate
        and sent by the connector's next tick. The library is told it went."""
        self._gate.want()
        return True

    def _counted_send(self):
        self._sends += 1
        self._last_send_seq = self._main_state_seq

    def _send_pushall(self):
        """A request for a whole report, on the connector's own thread, with the library's
        own method (which waits for the message to leave)."""
        self._counted_send()
        pushall = self._library_pushall or self._require_printer().mqtt_client.pushall
        pushall()

    def _publish_pushall(self):
        """A request for a whole report from the library's thread (the connection's, rule 4
        of the merge): published without waiting, as the library itself publishes there."""
        self._counted_send()
        client = self._require_printer().mqtt_client
        client._client.publish(client.command_topic, json.dumps(PUSHALL_MESSAGE), qos=0)

    def _check_serial(self, printer):
        """The serial check on both of the library's connections (certificate.py): its MQTT
        client's context and its file-port client's are each replaced by one that hands back
        a socket only once the certificate names this link's serial number, so neither sends
        the access code to another device. A stand-in without them is left as it is."""
        paho = self._paho_of(printer)
        context = getattr(paho, '_ssl_context', None)
        if context is not None and not isinstance(context, certificate_module.CheckedContext):
            paho._ssl_context = self._checked(context, 'status')
        ftps = getattr(getattr(printer, 'ftp_client', None), 'ftps', None)
        context = getattr(ftps, 'context', None)
        if context is not None and not isinstance(context, certificate_module.CheckedContext):
            ftps.context = self._checked(context, 'file')

    @staticmethod
    def _paho_of(printer):
        return getattr(getattr(printer, 'mqtt_client', None), '_client', None)

    def _checked(self, inner, port):
        return certificate_module.CheckedContext(
            inner, lambda: self.serial, port,
            on_certificate=lambda p, c: self.on_certificate and self.on_certificate(p, c),
            on_other=lambda p, e: self.on_other_serial and self.on_other_serial(p, e),
            on_secure=lambda p, form: self.on_secure and self.on_secure(p, form))

    def move_to(self, ip, found_by=None):
        """Use the printer at another address from now on: the connection is made again
        there (following, or an address entered on the page). Never raises."""
        self.ip = ip
        if found_by is not None and hasattr(self.on_connection, 'moved'):
            self.on_connection.moved(ip, found_by)
        self._again()

    def use_access_code(self, access_code):
        """Log in with another access code from now on (one the printer accepted): the
        connection is made again with it. Never raises."""
        self.access_code = access_code
        self._again()

    def _again(self):
        if self._printer is None:
            return
        self.disconnect()
        try:
            self.connect()
        except Exception as e:
            if self._log is not None:
                self._log(f'could not connect again to the printer: {_one_line(e)}')

    def _hearing(self, library_on_message):
        """paho's message callback: merge the payload into the connector's own report, hand
        it as sent to `on_printer_message`, then let the library read it with the callback
        this replaced. The library parses the payload before its own hook, so its hook alone
        misses a payload that is not a JSON object; this one misses none."""
        def on_message(client, userdata, message):
            try:
                self._merged.take(bytes(message.payload))
            except Exception:
                pass
            if _carries_main_state(message):
                self._main_state_seq += 1
            try:
                self._hear_stop_answer(bytes(message.payload))
            except Exception:
                pass
            try:
                self._hear_warning_reply(bytes(message.payload))
            except Exception:
                pass
            try:
                self._hear_start_answer(bytes(message.payload))
            except Exception:
                pass
            try:
                self._hear_model(bytes(message.payload))
            except Exception:
                pass
            if self._on_printer_message is not None:
                try:
                    self._on_printer_message(bytes(message.payload), self._wall_clock())
                except Exception:
                    pass
            library_on_message(client, userdata, message)
        return on_message

    def connect(self):
        """Open the MQTT subscription. Deliberately NOT Printer.connect(), which also
        starts the camera: the connector never needs camera frames, and decoding them through
        Pillow is the one avoidable memory cost when the connector's computer is small."""
        take_over_library_log(self._log)
        self._printer = self._make()
        self._printer.mqtt_start()
        return self._printer

    def disconnect(self):
        """Close the MQTT connection, then stop the library's network thread. The
        DISCONNECT wakes that thread at once; stopping it alone waits out its one-second
        poll."""
        if self._printer is not None:
            try:
                self._printer.mqtt_client._client.disconnect()
            except Exception:
                pass
            try:
                self._printer.mqtt_stop()
            except Exception:
                pass
            self._printer = None

    def request_report(self):
        """Ask the printer for its whole status document (the library's `pushall`), through
        the gate: now when its gap allows, else when the gap ends. Used while a wait needs the
        printer's word and its reports have gone quiet. Not connected, nothing is asked.
        Never raises."""
        if self._printer is None:
            return
        self._tick()
        self._gate.ask(self._send_pushall)

    def whole_report(self):
        """Ask the printer for a whole report: the one method every such request of the
        run loop goes through, behind the gate (`request_report`). Never raises."""
        self.request_report()

    def _tick(self):
        """Send a request the gate held, once its gap has ended (on the connector's thread:
        each snapshot, each request, each look of `before_start`)."""
        self._gate.tick(self._send_pushall)

    def before_start(self, job, interrupted=lambda: False):
        """Whether the delivery job may go on to its start, asked once before the start gate:
        None when ready, else `{"code", "reason", "detail"}`, which ends the job unstarted.

        A printer whose family reports its whole report each time (the H2S) is ready, and so
        is one whose family no sync answer ever named (`family_named`: a relay of before, which
        knows only the H2S). Any other (a family that reports changes, or one named as not
        known) is asked one whole report, once and whatever the gate's gap (with no connection,
        as soon as there is one), and the job waits up to `before_start_wait_s` for a report
        carrying the main state that arrived after the request was sent; the chosen filament source is then checked against it
        (`source_refusal`), so a slot emptied by a change after the Send step read it ends the
        job unstarted. `interrupted()` ends the wait at its next look, with INTERRUPTED."""
        if not self.family_named or (isinstance(self.family, dict)
                                     and self.family.get('reports') == 'whole'):
            return None
        sends = self._sends
        deadline = self._clock() + self.before_start_wait_s
        while not (self._sends > sends and self._main_state_seq > self._last_send_seq):
            if self._sends == sends and self._up and self._printer is not None:
                self._gate.go(self._send_pushall)
            if interrupted():
                return INTERRUPTED
            now = self._clock()
            if now >= deadline:
                waited = self.before_start_wait_s
                return {'code': 'delivery.printer_unreachable_at_start',
                        'reason': 'the printer did not answer the request for its whole '
                                  'report before the start',
                        'detail': f'no whole report from the printer in the {waited:g} s '
                                  'after it was asked for one before the start; not started'}
            self._sleep(min(BEFORE_START_POLL_SECONDS, deadline - now))
            self._tick()
        report = self._merged.print if self._merged is not None else self.raw_report()
        return source_refusal(report, job.get('print_from'))

    def start_answer(self, job_id):
        """The printer's answer to the start of this delivery job, `{"command", "result",
        "reason"}` as heard (each text at most ANSWER_TEXT_LIMIT characters), for its
        acknowledgement; None while none was heard for it."""
        with self._answers_lock:
            if job_id is None or job_id != self._start_job or self._start_answer is None:
                return None
            return dict(self._start_answer)

    def _hear_start_answer(self, payload):
        """Keep the printer's answer to the start this link published (`print.command`
        `"project_file"` with a `result`); one heard before any start is not this link's."""
        if b'project_file' not in payload:
            return
        part = json.loads(payload).get('print')
        if not isinstance(part, dict) or part.get('command') != 'project_file' \
                or 'result' not in part:
            return
        answer = {'command': 'project_file'}
        for key in ('result', 'reason'):
            if isinstance(part.get(key), str):
                answer[key] = part[key][:ANSWER_TEXT_LIMIT]
        with self._answers_lock:
            if self._start_job is None:
                return
            self._start_answer = answer
        if self._believed():
            self._note('believed_model_start_answer',
                       f"the printer answered the start: {json.dumps(answer)}",
                       **{key: value for key, value in answer.items() if key != 'command'})

    def _require_printer(self):
        if self._printer is None:
            raise RuntimeError('not connected')
        return self._printer

    @property
    def identity(self):
        return {'model': self.model, 'name': self.name, 'serial': self.serial}

    def raw_report(self):
        """The printer's own report document, or {} when nothing has arrived. Never raises:
        a library that throws, or a document that is not a mapping, must look like an
        unreachable printer, not crash the connector."""
        if self._printer is None:
            return {}
        try:
            if not self._printer.mqtt_client_connected():
                return {}
            dump = self._printer.mqtt_dump()
            report = dump.get('print') if isinstance(dump, dict) else None
            return dict(report) if isinstance(report, dict) else {}
        except Exception:
            return {}

    def current_report(self):
        """The printer's report as merged, or {} while there is no connection to it: what a
        light says now (chamber_light.py)."""
        report = self.raw_report()
        return dict(self._merged.print) if report and self._merged is not None else report

    def snapshot(self):
        """The status snapshot the connector posts in every sync, with `report_age_s`: how
        long ago the printer last sent a status document. A printer whose status stream
        went silent while the socket stays open shows up there, not as fresh figures.

        The age survives a disconnect: the library keeps its last document across one, so
        after a reconnect on which the printer has said nothing the old figures come back
        with their old age, never as new. With the library's message callback the age is
        that of the last document received; without one (a stand-in), of the last change
        in what the library holds, where an unreachable spell in between is no change."""
        self._tick()
        report = self.raw_report()
        now = self._real_time.now()
        if report and (report != self._last_report or self._last_change_at is None):
            self._last_report = report
            self._last_change_at = now
        if self._last_change_at is None:
            self._last_change_at = now
        spoke_at = self._document_at if self._document_at is not None else self._last_change_at
        merged = self._merged.print if self._merged is not None else None
        snapshot = map_status(report, printer=self.identity, printer_report=merged)
        snapshot['report_age_s'] = max(0, int(self._real_time.since(spoke_at)))
        if self._whole_since_connect is False:
            snapshot['whole'] = False
        self._say_cut(snapshot['printer_report_cut'], report if merged is None else merged)
        return snapshot

    def _say_cut(self, cut, whole):
        """`on_report_cut` with the whole report's size when the report is first cut, and
        again only after one has fitted. Never raises."""
        if not cut:
            self._cut_said = False
            return
        if self._cut_said or self.on_report_cut is None:
            return
        self._cut_said = True
        try:
            self.on_report_cut(report_module.size(whole))
        except Exception:
            pass

    def upload(self, local_path, remote_name, *, progress=None, cancelled=None):
        """Send the sliced file to the printer over FTPS under the job-suffixed name, and
        judge the result by the printer's own listing, not by the FTP reply alone.

        `progress(sent, total)` is called as bytes go; `cancelled()` is asked before each
        block, and a True stops the upload with UploadCancelled. Returns a one-line note
        for the log. Raises UploadFailed when the printer does not have the whole file.

        The library catches any failure during the transfer, logs it and returns None
        (the H2S's 426 after a whole file is the common case); a refused connection or
        login raises. Either way, what decides is the size the printer lists."""
        printer = self._require_printer()
        total = os.path.getsize(local_path)
        reader = _CountingReader(open(local_path, 'rb'), total, progress, cancelled)
        self.upload_tls_version = None
        self.upload_spent = {}
        ftps = None
        try:
            ftps = printer.ftp_client.ftps
            ftps.timeout = UPLOAD_SOCKET_TIMEOUT
        except AttributeError:
            pass                                       # a stand-in without one
        data = _DataConnection(self._clock, self.upload_spent)
        noting = self._follow_data(ftps, data)
        lines = _LIBRARY_LOG.start_capture()
        try:
            reply = printer.upload_file(reader, self._folder() + remote_name)
        except Exception as e:
            reader.close()
            if reader.was_cancelled:
                raise UploadCancelled(str(e)) from e
            raise UploadFailed(f'the printer refused the upload: {_one_line(e)}',
                               detail='; '.join(lines)) from e
        finally:
            _LIBRARY_LOG.stop_capture()
            data.ended()
            if noting:
                vars(ftps).pop('ntransfercmd', None)
        if reader.was_cancelled:
            raise UploadCancelled('the delivery job was cancelled during the upload')
        said = '; '.join(lines)
        reply_ok = isinstance(reply, str) and reply.startswith('226')
        began = self._clock()
        listed, entry = self._listed(remote_name)
        self.upload_spent['listing_ms'] = int((self._clock() - began) * 1000)
        if entry is not None and self._believed():
            self._note('believed_model_listing',
                       f"the printer lists the file just sent: {_one_line(entry)}",
                       entry=_one_line(entry))
        if listed == total:
            if reply_ok:
                return f'the printer has all {total} bytes'
            return (f'the printer has all {total} bytes (its FTP server answered '
                    f'{_one_line(reply) if reply else "nothing"}; that is harmless)')
        if listed is None and reply_ok:
            return f'sent {total} bytes; the printer did not list its files to confirm'
        evidence = (f'reply {_one_line(reply) if reply else "none"}; library said: '
                    f'{said or "nothing"}')
        if listed is None:
            raise UploadFailed('the printer did not confirm that the file arrived',
                               detail=evidence)
        raise UploadFailed(f'the printer has {listed} of {total} bytes', detail=evidence)

    def _follow_data(self, ftps, data):
        """Hand the upload's data connection to `data` (_DataConnection), and keep, in `upload_tls_version`, the TLS version of the upload's data connection
        as the library opens it: ftplib's transfer opens it through `ntransfercmd`, which
        is wrapped on this one object for the upload (and unwrapped after), never in the
        library itself. One of the three things the plan names that can break delivery at
        the printer outright; telemetry's `upload_done` carries it. True when wrapped."""
        original = getattr(ftps, 'ntransfercmd', None)
        if not callable(original) or 'ntransfercmd' in vars(ftps):
            return False

        def ntransfercmd(cmd, rest=None):
            conn, size = original(cmd, rest)
            try:
                version = conn.version()
                self.upload_tls_version = version if isinstance(version, str) else None
            except Exception:                          # a plain socket has no version()
                self.upload_tls_version = None
            data.opened(conn)
            return conn, size

        ftps.ntransfercmd = ntransfercmd
        return True

    def remote_size(self, remote_name):
        """The size the printer lists for a file in its upload folder (the family's, else
        its top folder), or None when it does not list one (or cannot be asked)."""
        return self._listed(remote_name)[0]

    def _listed(self, remote_name):
        """(the size the printer lists for the file, its listing line), or (None, None)."""
        folder = self._folder()
        try:
            client = self._require_printer().ftp_client
            listing = client.list_directory(folder) if folder else client.list_directory()
        except Exception:
            return None, None
        if not isinstance(listing, (tuple, list)) or len(listing) != 2:
            return None, None
        for line in listing[1] or []:
            match = _LIST_RE.match(str(line).strip())
            if match and match.group('name') in (remote_name, folder + remote_name):
                return int(match.group('size')), str(line)
        return None, None

    def delete(self, remote_name):
        """Remove a file from the printer. The delete is always sent, and the printer's answer
        to it decides. Only after a 550 that does not say that the file is missing does the
        printer's listing of the folder (`_is_not_listed`). The answer is given without the
        file's name, which may hold a part's. Never raises.

        Returns (outcome, the printer's answer in one line): REMOVED, NOT_ON_PRINTER or
        UNCONFIRMED (see their comment). When the printer gave no reply, the second item
        says what happened instead ("no answer: timed out", "no connection: ..."), and
        is_printer_reply tells the two apart. The library swallows a failed delete and logs the
        FTP server's reply as a failure; that log is kept here as the answer, so the
        connector's log never shows "550 No such file" as an error."""
        lines = _LIBRARY_LOG.start_capture()
        try:
            reply = self._require_printer().delete_file(self._folder() + remote_name)
        except Exception as e:
            return UNCONFIRMED, f'no connection: {_one_line(e)}'
        finally:
            _LIBRARY_LOG.stop_capture()

        def unnamed(text):
            return text.replace(self._folder() + remote_name, '[file]').replace(
                remote_name, '[file]')

        if isinstance(reply, str):
            answer = unnamed(_one_line(reply))
            return (REMOVED if answer[:3] in ('250', '200') else UNCONFIRMED), answer
        failures = [line[len(_LIBRARY_FAILURE):] for line in lines
                    if line.startswith(_LIBRARY_FAILURE)]
        if not failures:
            return UNCONFIRMED, 'no answer'
        answer = unnamed(failures[-1].strip())
        if not is_printer_reply(answer):
            # The error that ended the delete, not a reply: a timeout or a reset gives its
            # text, a connection dropped during the DELE (ftplib's EOFError) gives none.
            return UNCONFIRMED, f'no answer: {answer or "the connection dropped"}'
        if _NO_SUCH_FILE_RE.match(answer):
            return NOT_ON_PRINTER, answer
        if not answer.startswith('550'):
            return UNCONFIRMED, answer
        listing = self._whole_listing()
        if listing is None:
            return UNCONFIRMED, f'{answer}; its listing did not come'
        if _is_not_listed(listing, remote_name):
            return NOT_ON_PRINTER, f'{answer}; its listing does not hold it'
        return UNCONFIRMED, f'{answer}; its listing does not settle it'

    def _whole_listing(self):
        """The lines the printer lists for its upload folder, or None when the listing did not
        come whole: the library then answers None, having logged why, which is kept off the
        connector's log."""
        folder = self._folder()
        _LIBRARY_LOG.start_capture()
        try:
            client = self._require_printer().ftp_client
            client.ftps.timeout = UPLOAD_SOCKET_TIMEOUT
            listing = client.list_directory(folder) if folder else client.list_directory()
            _reply, lines = listing
            return [str(line) for line in lines or []]
        except Exception:
            return None
        finally:
            _LIBRARY_LOG.stop_capture()

    def start(self, remote_name, source=EXTERNAL, build_plate=None):
        """Start the uploaded file from the filament source `source` (a job's `print_from`;
        the external spool by default), on the build plate `build_plate` (a job's own;
        Textured PEI by default). Plate 1 is what the slicer writes.

        `start_fields` makes the command's `use_ams` and `ams_mapping` from it: the external
        spool is `use_ams` false and `[0]`, the one form that has run on the H2S; an AMS
        slot is `use_ams` true and the slot's number. The slice holds one filament, so the
        mapping has one entry. Raises Unnamable for a source it cannot name (the run loop
        checks it before the upload, so this never happens after one).

        Nothing in this call names the plate's material. It travels inside the 3MF, which
        is why a profile change upstream needs no change here.

        The start is the connector's own message (`start_message`) on the library's command
        topic, as the stop is: its fields the H2S's as recorded, its `url` by the family's
        `start_address`. False when the printer is not connected (nothing was sent); a
        message that did not leave within STOP_PUBLISH_LIMIT_S raises, since it may still
        go, and the run loop then lets the printer's own report decide. Its answer is kept
        for `start_answer`."""
        fields = start_fields(source)
        printer = self._require_printer()
        message = start_message(remote_name, fields, self._start_address(), build_plate)
        with self._answers_lock:
            self._start_job = job_in_name(remote_name) or remote_name
            self._start_answer = None
        if not printer.mqtt_client_connected():
            return False
        client = printer.mqtt_client
        text = json.dumps(message)
        info = client._client.publish(client.command_topic, text, qos=0)
        info.wait_for_publish(timeout=STOP_PUBLISH_LIMIT_S)
        if self._believed():
            self._note('believed_model_start', f'the start as published: {text}', message=text,
                       url=message['print']['url'])
        if not info.is_published():
            raise RuntimeError(f'the start message did not leave within '
                               f'{STOP_PUBLISH_LIMIT_S:g} s')
        return True

    def stop(self):
        """Send the printer the one message that stops a print (`stop_message`), on the
        library's command topic through its paho client, and wait up to
        STOP_PUBLISH_LIMIT_S for it to leave. True when it was published; never raises.
        Which print it stops is not this method's to decide: the run loop's rule
        (print_stop.may_stop) is."""
        try:
            printer = self._require_printer()
            if not printer.mqtt_client_connected():
                return False
            client = printer.mqtt_client
            paho = client._client
            sequence = self._next_sequence()
            form = stop_message(STOP_FORM, sequence)
            with self._answers_lock:
                # From here the printer's answers to a stop are kept for the relay to read.
                self.last_stop_sequence = form['print'].get('sequence_id')
                self._stop_sent = True
                self._stop_answers = []
            info = paho.publish(client.command_topic, json.dumps(form),
                                qos=1 if STOP_FORM == 'orca' else 0)
            info.wait_for_publish(timeout=STOP_PUBLISH_LIMIT_S)
            return bool(info.is_published())
        except Exception:
            return False

    def switch_light(self, light, mode):
        """Send the printer the one message that switches a chamber light, `on` or `off`
        (chamber_light.light_message). True when it left; never raises."""
        try:
            printer = self._require_printer()
            if not printer.mqtt_client_connected():
                return False
            client = printer.mqtt_client
            info = client._client.publish(client.command_topic, json.dumps(
                chamber_light.light_message(light, mode, self._next_sequence())), qos=0)
            info.wait_for_publish(timeout=STOP_PUBLISH_LIMIT_S)
            return bool(info.is_published())
        except Exception:
            return False

    def _next_sequence(self):
        self._sequence += 1
        return self._sequence

    def _hear_stop_answer(self, payload):
        """Keep the printer's answer to a stop (`print.command` `"stop"` with a `result`),
        heard after this link published a stop message: what it means, and whether it answers
        this connector's stop or one sent at the printer's screen, is the relay's to judge."""
        if b'"stop"' not in payload:
            return
        answer = stop_answer(json.loads(payload))
        if answer is None:
            return
        with self._answers_lock:
            if not self._stop_sent:
                return
            self.stop_answers_heard += 1
            self._stop_answers.append(answer)
            del self._stop_answers[:-STOP_ANSWERS_KEPT]

    def stop_answers(self):
        """The printer's answers to a stop heard since the last stop message was published,
        oldest first, at most STOP_ANSWERS_KEPT; with the `sequence_id` that message carried
        (None for the plain form). Kept until the next stop message: the run loop names them
        at every sync while the relay still gives that print stop."""
        with self._answers_lock:
            return self.last_stop_sequence, [dict(a) for a in self._stop_answers]


    def answer_warning(self, command, print_error, job_id):
        """Send the printer the one message that answers the warning it paused on
        (`warning_message`), and wait up to STOP_PUBLISH_LIMIT_S for it to leave. True once it was
        handed over, a message that did not leave in time included, since it may still go; False
        when it was not. Never raises. Whether to send it is the run loop's rule
        (warning_answer.why_held).

        At QoS 0, as the start is sent: at QoS 1 the paho client sends a message not yet
        acknowledged again after a reconnection, when the printer may be paused on another
        warning. An answer is sent once or not at all."""
        try:
            printer = self._require_printer()
            if not printer.mqtt_client_connected():
                return False
            client = printer.mqtt_client
            sequence = str(self._next_sequence())
            text = json.dumps(warning_message(command, print_error, job_id, sequence))
            with self._answers_lock:
                self.last_warning_sequence = sequence
                self._warning_replies = []
            info = client._client.publish(client.command_topic, text, qos=0)
            if info.rc != 0:
                return False
        except Exception:
            return False
        try:
            info.wait_for_publish(timeout=STOP_PUBLISH_LIMIT_S)
        except Exception:
            pass
        return True

    def _hear_warning_reply(self, payload):
        """Keep the printer's answer to `ignore` or `resume`, heard after this link published a
        warning answer, and note it whole: no H2S had been seen to answer one from the
        network when this was built (docs/orchestration/printer/h2s-messages.md)."""
        if not any(f'"{command}"'.encode() in payload
                   for command in warning_module.COMMANDS.values()):
            return
        document = json.loads(payload)
        reply = command_answer(document, warning_module.COMMANDS.values())
        if reply is None:
            return
        with self._answers_lock:
            if self.last_warning_sequence is None:
                return
            self.warning_replies_heard += 1
            self._warning_replies.append(reply)
            del self._warning_replies[:-STOP_ANSWERS_KEPT]
        text = json.dumps(document['print'])
        self._note('warning_answer_reply', f'the printer answered: {text}', message=text)

    def warning_replies(self):
        """The printer's answers to `ignore` and `resume` heard since the last warning answer was
        published, oldest first, with the `sequence_id` that message carried."""
        with self._answers_lock:
            return self.last_warning_sequence, [dict(r) for r in self._warning_replies]


def warning_message(command, print_error, job_id, sequence):
    """The message that answers the warning a print paused on: `ignore` passes it, `resume` has
    the printer look again. The form Bambu Studio and OrcaSlicer send (`err` the report's
    `print_error` in decimal, `job_id` the report's own). BELIEVED: the H2S was seen to take both
    commands only from its own screen (Fri 2026-12-18)."""
    return {'print': {'command': command, 'err': str(print_error), 'param': 'reserve',
                      'job_id': job_id, 'sequence_id': sequence}}


#: Which form of the stop message the connector sends. "orca": Orca's, with `param` and a
#: `sequence_id`, at QoS 1. SEEN to stop the H2S on Sat 2026-12-05, while it printed (a stop
#: while it prepares or waits for a person is still believed). The same day the H2S had
#: answered the printer library's plain form
#: (`{"print": {"command": "stop"}}`, QoS 0, the form "library") with `result` "FAIL" and
#: `reason` "ERROR COMMAND" and went on, while every command it accepted carried a
#: `sequence_id` (a stop and a resume at its screen, the library's start). Changing the form
#: is this constant and `stop_message`, nothing else.
STOP_FORM = 'orca'
#: The most seconds the connector waits for the stop message to leave.
STOP_PUBLISH_LIMIT_S = 5.0
#: The lowest first `sequence_id` of a link's stop messages (the first is from this to twice
#: it, at random): far above the counts the printer's screen was seen to use.
STOP_SEQUENCE_FROM = 10 ** 8
#: The most answers to a stop the link keeps (an answer is a few short fields).
STOP_ANSWERS_KEPT = 5
#: The fields of an answer to a stop kept, each a text of at most ANSWER_TEXT_LIMIT
#: characters, an integer, or a yes or no; anything else is left out.
STOP_ANSWER_FIELDS = ('result', 'reason', 'err_code', 'sequence_id', 'is_from_mqtt')
ANSWER_TEXT_LIMIT = 80


#: The question for the printer's model, asked at each connection, and where its answer
#: names the model: BELIEVED, from OpenBambuAPI's account of `get_version`, not yet seen at the
#: H2S (the session at the H2S lists it). A calibration run changes these two, never the
#: code that reads them.
MODEL_QUESTION = {'info': {'sequence_id': '0', 'command': 'get_version'}}
MODEL_ANSWER = {'command': 'get_version', 'modules': 'module', 'module_name': 'ota',
                'field': 'product_name'}
#: The words a model is named with that are not the model's own.
_MODEL_PREFIX = re.compile(r'^\s*bambu\s*lab\s+', re.IGNORECASE)


def model_in_answer(document):
    """The model the printer named in its answer to MODEL_QUESTION (`H2S`), or None."""
    info = document.get('info') if isinstance(document, dict) else None
    if not isinstance(info, dict) or info.get('command') != MODEL_ANSWER['command']:
        return None
    modules = info.get(MODEL_ANSWER['modules'])
    if not isinstance(modules, list):
        return None
    for module in modules:
        if isinstance(module, dict) and module.get('name') == MODEL_ANSWER['module_name']:
            named = module.get(MODEL_ANSWER['field'])
            if isinstance(named, str) and named.strip():
                return _MODEL_PREFIX.sub('', named).strip()[:64] or None
    return None


#: The start's `sequence_id`, as the start the H2S took on Sat 2026-12-05 carried it (the
#: printer library's figure; seen in its echo).
START_SEQUENCE_ID = '10000000'


#: The build plate a start names when its job names none.
TEXTURED_PEI = 'textured_plate'


def start_message(remote_name, fields, start_address='store', build_plate=None):
    """The start of `remote_name`, field for field the one the H2S took on Sat 2026-12-05
    (its echo in the scenario `first_print_at_the_h2s`, seen), but `url`: `ftp:///<name>`
    for `start_address` `store` (seen) and `file:///sdcard/<name>` for `sdcard` (claim, the
    P1 and A1 families). `fields` are `start_fields`'s `use_ams` and `ams_mapping`.
    `build_plate` is the job's word, None meaning TEXTURED_PEI, the only one seen; the others
    are believed, being those Orca writes in the sliced file."""
    url = (f'file:///sdcard/{remote_name}' if start_address == 'sdcard'
           else f'ftp:///{remote_name}')
    return {'print': {
        'command': 'project_file',
        'param': f'Metadata/plate_{PLATE_NUMBER}.gcode',
        'file': remote_name,
        'bed_leveling': True,
        'bed_type': build_plate or TEXTURED_PEI,
        'flow_cali': True,
        'vibration_cali': True,
        'url': url,
        'layer_inspect': False,
        'sequence_id': START_SEQUENCE_ID,
        'use_ams': bool(fields['use_ams']),
        'ams_mapping': list(fields['ams_mapping']),
        'skip_objects': None,
    }}


def source_refusal(printer_report, source):
    """The refusal of a start from `source` (a job's `print_from`) by the whole report read
    before it, or None: the external spool, or no choice, is never refused; an AMS slot the
    report shows with no spool is `delivery.filament_source_empty`, one it does not list
    `delivery.filament_source_gone`, as the relay's rules for a send (plate_fit.source_refusal)
    have them."""
    if not (isinstance(source, dict) and source.get('kind') == 'ams'
            and _plain_int(source.get('unit')) and _plain_int(source.get('slot'))):
        return None
    look, why = slot_look(printer_report, source)
    named = f"AMS unit {source['unit']} slot {source['slot']}"
    if look == SLOT_EMPTY:
        return {'code': 'delivery.filament_source_empty',
                'reason': 'the chosen filament slot holds no spool',
                'detail': f"{named} has no material in the printer's whole report before the "
                          'start; not started'}
    if look == SLOT_NOT_KNOWN:
        return {'code': 'delivery.filament_source_gone',
                'reason': 'the printer no longer reports the chosen filament source',
                'detail': f"{named} is not in the printer's whole report before the start "
                          f'({why}); not started'}
    return None


def stop_message(form, sequence):
    """The stop message of each form."""
    if form == 'orca':
        return {'print': {'command': 'stop', 'param': '', 'sequence_id': str(sequence)}}
    return {'print': {'command': 'stop'}}


def stop_answer(document):
    """The printer's answer to a stop in a message (`command_answer`), or None."""
    return command_answer(document, ('stop',))


def command_answer(document, commands):
    """The printer's answer to one of `commands` in a message, as passed on to the relay: the
    fields of STOP_ANSWER_FIELDS that are plain, or None when the message is no such answer (no
    such `print.command`, or no `result`)."""
    part = document.get('print') if isinstance(document, dict) else None
    if not isinstance(part, dict) or part.get('command') not in commands \
            or 'result' not in part:
        return None
    answer = {}
    for key in STOP_ANSWER_FIELDS:
        value = part.get(key)
        if isinstance(value, bool) or (isinstance(value, int) and abs(value) <= 2 ** 53):
            answer[key] = value
        elif isinstance(value, str):
            answer[key] = value[:ANSWER_TEXT_LIMIT]
    return answer


def _carries_main_state(message):
    """Does this MQTT message's status document name the printer's main state? Never
    raises: a message that is not JSON names nothing."""
    try:
        document = json.loads(getattr(message, 'payload', b'') or b'')
        report = document.get('print') if isinstance(document, dict) else None
        return isinstance(report, dict) and report.get('gcode_state') not in (None, '')
    except Exception:
        return False


def is_printer_reply(answer):
    """Is this text a reply from the printer's FTP server (three digits first), rather
    than a description of a delete it never answered?"""
    return _FTP_REPLY_RE.match(answer) is not None


def _one_line(value):
    text = str(value) or value.__class__.__name__
    return text.splitlines()[0][:200] if text.splitlines() else text[:200]


def discover(timeout=5.0, *, sock_factory=None, clock=None):
    """Listen for Bambu printers announcing themselves on UDP 2021.

    Returns a list of {'serial', 'model', 'name', 'ip'}. Many networks do not pass on
    broadcasts, so `pair` treats an empty list as normal and asks for an IP address.

    `clock` is the monotonic clock the deadline is measured on, injected by the tests.

    PROVISIONAL: the exact SSDP header names are not yet confirmed on the H2S. The parser below
    accepts any `Key: value` header line and reads the ones Bambu is documented to send, so
    an unexpected name shows up as a missing field rather than a crash."""
    clock = clock or time.monotonic
    if sock_factory is not None:
        sock = sock_factory()
    else:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('', DISCOVERY_PORT))
    # Join the SSDP group on every interface. A network (or a container) that refuses
    # membership is not fatal: some setups deliver the announcements to the plain bound
    # port anyway, so fall through and listen rather than give up.
    try:
        mreq = socket.inet_aton(DISCOVERY_GROUP) + socket.inet_aton('0.0.0.0')
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    except OSError:
        pass
    sock.settimeout(1.0)

    found = {}
    deadline = clock() + timeout
    try:
        while clock() < deadline:
            try:
                data, addr = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                # A real socket error (the interface went away, the socket was closed)
                # will not fix itself; spinning on it until the deadline helps nobody.
                break
            seen = read_announcement(data, addr[0])
            if seen is not None:
                found[seen['serial']] = seen
    finally:
        try:
            sock.close()
        except Exception:
            pass
    return list(found.values())


def read_announcement(data, ip):
    """One announcement's {'serial', 'model', 'name', 'ip'}, or None when it names no serial.
    PROVISIONAL, as `discover` says: the header names are not yet confirmed on the H2S."""
    headers = {}
    for line in bytes(data).decode('utf-8', 'replace').splitlines():
        key, sep, value = line.partition(':')
        if sep:
            headers[key.strip().lower()] = value.strip()
    serial = headers.get('usn') or headers.get('devserial.bambu.com')
    if not serial:
        return None
    return {'serial': serial, 'model': headers.get('devmodel.bambu.com', ''),
            'name': headers.get('devname.bambu.com', ''), 'ip': ip}


def announcement_socket():
    """The socket `run` listens on for the printer's announcement while an outage lasts:
    bound to UDP 2021, joined to the group where the system lets it, with a short timeout
    so that closing it ends the listener. Raises OSError when the port cannot be bound."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('', DISCOVERY_PORT))
    except OSError:
        sock.close()
        raise
    try:
        mreq = socket.inet_aton(DISCOVERY_GROUP) + socket.inet_aton('0.0.0.0')
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    except OSError:
        pass
    sock.settimeout(1.0)
    return sock
