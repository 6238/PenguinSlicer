"""The relay as the contract's `Relay` (contracts/relay-caller.md), run inside its caller's
process.

    relay = Relay(store=..., sliced_files=..., clock=..., log=..., secret_keys=...,
                  settings=RelaySettings())
    relay.start()
    relay.printer(asker) -> Answer
    relay.connector_app      # the WSGI application for every path under /printer/
    relay.stop()

The relay's working memory is the engine of the code as built (`PrinterRelay` and
`Delivery`, keyed here by `(group, printer id)`). What must outlast a restart is in the store:
a printer connector record and a printer record for each of a group's printer connectors and
printers (printer_records.py) and a record for each delivery job, written at the moments the
contract names. The relay reads a group's records the first time a call or a connector's
request needs them and keeps them in memory; the store stays the record of truth, and every
check that decides a hand-out, a start or a removal reads the printer record from the store.
The paired-printer record of before is read only to be upgraded, then removed at the end of
the overlap.

Locks: the relay's own lock guards its memory and is held only briefly, never while it
calls the store, the sliced files, the log or a listener. The store's conditional writes
are what keeps two writers of one record apart (`_update`).
"""

import copy
import functools
import hashlib
import hmac
import re
import secrets
import sys
import threading
import traceback
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Optional

from itsdangerous import URLSafeSerializer

from . import abilities
from . import connection_change as cc
from . import deliveries as dl
from . import endings as en
from . import errors
from . import kinds
from . import model_families as mf
from . import outage as og
from . import plate_fit
from . import printer_reading as pr
from . import printer_records as prc
from . import printer_values as pv
from . import prusalink_reading
from .camera_pictures import Pictures
from . import records as rec
from .contract import (MIN_KEY_BYTES, Answer, ConditionFailed, NotFound, PlateNeeds,
                       RelaySettings, SliceUse, StoreUnavailable, UnknownDelivery, person,
                       via_of)
from .limits import Limit, RateLimiter
from .moving import Moving
from .pause_warnings import at_the_printer
from .relay import (BOOT_RE, PrinterRelay, bounded_report, held_value, new_job_id,
                    normalize_code)
from .warning_answers import WarningAnswers

#: A connector id: `d` and sixteen lowercase hexadecimal digits.
CONNECTOR_ID_RE = re.compile(r'd[0-9a-f]{16}')
#: A delivery job's id: `j` and eight lowercase hexadecimal digits.
DELIVERY_ID_RE = re.compile(r'j[0-9a-f]{8}')
#: The id of one unbroken watch of a print by the connector: `w` and sixteen digits.
WATCH_ID_RE = re.compile(r'w[0-9a-f]{16}')
#: A print stop's id: `s` and sixteen lowercase hexadecimal digits.
PRINT_STOP_ID_RE = re.compile(r's[0-9a-f]{16}')
#: The states of a print stop that is still on its way: given at each sync.
LIVE_STOP = frozenset({'asked', 'given', 'sent'})
#: The most ids of a sync's `print_stops_sent` the relay reads (the connector names one).
MAX_SENT_IDS = 20
#: The most names of files to remove one sync answer gives (contracts/connector-relay.md,
#: `remove`).
MAX_FILES_TO_REMOVE = 20
#: The token's salt, apart from the code as built's (whose tokens carry a pairing code).
TOKEN_SALT = 'penguinslicer-connector-token'
#: The most characters of an id a page sent that a line of the log carries.
MAX_ID_CHARS = 64
#: The most characters of the printer's name and model a paired-printer record keeps.
MAX_PRINTER_TEXT = 64
#: The name of a printer that sent neither its name nor its model.
UNNAMED_PRINTER = 'Bambu Lab printer'
#: The most results for a connection change not held that the relay remembers having written
#: a line for.
MAX_DROPPED = 200
#: How much later than the recorded time of loss the connector's own measure (`run`) of the
#: loss must be to move it: its ages are whole seconds, read a sync apart.
LOST_AT_MOVES_S = 60


#: The ability that stands for the whole several-printers release (contracts/connector-relay.md).
SEVERAL_PRINTERS = 'several_printers'


def model_marks():
    """The sync answer's `model_marks`, from the relay's one table (printer_reading)."""
    return pr.model_marks()


def _printer_text(value):
    """A printer's name or model as a connector offered it, as the record keeps it: control,
    format and direction characters (a line break, a right-to-left override, a zero-width
    space) removed, then trimmed and cut to MAX_PRINTER_TEXT; None when nothing is left.
    Every page shows the name, so nothing in it may move or hide the text around it."""
    if not isinstance(value, str):
        return None
    kept = ''.join(ch for ch in value if not unicodedata.category(ch).startswith('C'))
    kept = kept.strip()[:MAX_PRINTER_TEXT]
    return kept or None
#: The stages of a delivery job, and the printer object's `state` each gives (rule 5).
STAGE_STATES = {
    'waiting_for_connector': 'sending', 'waiting_for_printer': 'sending',
    'waiting_for_earlier_print': 'sending', 'downloading': 'sending',
    'uploading': 'sending', 'starting': 'starting', 'start_not_shown': 'starting',
    'preparing': 'preparing', 'printing': 'printing', 'waiting_for_person': 'waiting_for_person',
}
#: A delivery job record's marks of what has been seen of its print (printer_reading.Seen).
MARKS = ('printer_stages_seen', 'figures_first', 'figures_given')
#: The printer's own states that say no print is going on: the printer is free in each,
#: however its last print ended (the state `failed` is retired).
FREE_STATES = frozenset({'idle', 'finished', 'error'})
#: The ways a delivery job ended, as `last_print.ended` and a record's `ended` say.
ENDINGS = frozenset({'done', 'failed', 'cancelled', 'stopped_following', 'given_up'})


#: The most characters of a stack trace a line carries: its innermost frames are kept.
MAX_TRACE_CHARS = 4000


def trace_text():
    """The stack trace of the exception being handled, cut to its last MAX_TRACE_CHARS
    characters (the innermost frames and the exception itself)."""
    text = traceback.format_exc()
    return text if len(text) <= MAX_TRACE_CHARS else '…' + text[-(MAX_TRACE_CHARS - 1):]


def connector_key(value):
    """A connector id when it is one, else None."""
    if isinstance(value, str) and CONNECTOR_ID_RE.fullmatch(value):
        return value
    return None


def printer_key(value):
    """The engine's key for one printer: `(group, printer id)`, else None.

    Everything the relay holds for a printer (its job slot, its status, its marks) is reached
    through the group as well as the printer's id, so that a record planted in the store, or
    left over, never shares any of it with another group's. What the relay holds for a printer
    connector (its held syncs, its last sync, its abilities) is keyed `(group, connector id)`."""
    if (isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], str)
            and value[0] and isinstance(value[1], str)
            and prc.PRINTER_ID_RE.fullmatch(value[1])):
        return value
    return None


def connector_id_for_code(code):
    """The connector id of a connector that offers a pairing code without one (a connector as built,
    whose code lasts): taken from the code, so that it is the same at every offer."""
    return 'd' + hashlib.sha256(f'penguinslicer-connector:{code}'.encode()).hexdigest()[:16]


#: The connector's User-Agent: its code id, then its build time when it knows one.
_AGENT_RE = re.compile(r'penguinslicer-connector/([0-9a-f]{12})'
                       r'(?: \(built ([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)\))?')


def code_from_agent(agent):
    """`{'code_of', 'build_time'}` from the connector's User-Agent
    (`penguinslicer-connector/<code id> (built <build time>)`), each None when not known: a
    connector of before code ids (which sent a version number there), one run from a
    checkout, or anything not of that exact form. A build time that names no real moment is
    not known; the code id is kept."""
    match = _AGENT_RE.fullmatch(agent) if isinstance(agent, str) else None
    if match is None:
        return {'code_of': None, 'build_time': None}
    built = match.group(2)
    if built is not None:
        try:
            datetime.strptime(built, '%Y-%m-%dT%H:%M:%SZ')
        except ValueError:
            built = None
    return {'code_of': match.group(1), 'build_time': built}


def wait_sentence(retry_after):
    """The remedy of a `429`: the wait in seconds up to 30, as a minute from 31 to 60."""
    if retry_after <= 30:
        unit = 'second' if retry_after == 1 else 'seconds'
        return f'Wait {retry_after} {unit}, then try again.'
    return 'Wait a minute, then try again.'


def read_watching(value):
    """A sync's `watching`, `{"id", "job"}`, when it has the contract's form, else None."""
    if not isinstance(value, dict):
        return None
    watch, job = value.get('id'), value.get('job')
    if not isinstance(watch, str) or not WATCH_ID_RE.fullmatch(watch):
        return None
    if job is not None and not (isinstance(job, str) and DELIVERY_ID_RE.fullmatch(job)):
        return None
    return {'id': watch, 'job': job}


def read_sent_ids(value):
    """The print stops' ids among the first MAX_SENT_IDS of a sync's `print_stops_sent`."""
    if not isinstance(value, list):
        return frozenset()
    return frozenset(item for item in value[:MAX_SENT_IDS]
                     if isinstance(item, str) and PRINT_STOP_ID_RE.fullmatch(item))


#: The most answers of a sync's `print_stop_answers` the relay reads (the connector keeps five).
MAX_STOP_ANSWERS = 5
#: The most characters of an answer's `reason` and `sequence_id` the relay keeps.
MAX_ANSWER_TEXT = 80


def read_stop_answers(value):
    """A sync's `print_stop_answers` as `(print stop id, sequence_id sent, [answer, ...])`, or
    None when it is not of the contract's form. Each answer keeps `result` (upper case),
    `reason` when a text, `sequence_id` as text whenever it is given, and `is_from_mqtt`
    when a yes or no; one with no text `result` is passed over."""
    if not isinstance(value, dict):
        return None
    stop_id, sequence, answers = value.get('id'), value.get('sequence_id'), value.get('answers')
    if not (isinstance(stop_id, str) and PRINT_STOP_ID_RE.fullmatch(stop_id)):
        return None
    if sequence is not None and not isinstance(sequence, str):
        return None
    if not isinstance(answers, list):
        return None
    read = []
    for answer in answers[:MAX_STOP_ANSWERS]:
        if not isinstance(answer, dict) or not isinstance(answer.get('result'), str):
            continue
        kept = {'result': answer['result'][:MAX_ANSWER_TEXT].upper()}
        if isinstance(answer.get('reason'), str):
            kept['reason'] = answer['reason'][:MAX_ANSWER_TEXT]
        # Any `sequence_id` the answer carries is kept, as text: one of another form (a
        # number) is still an answer to a command that carried it, never one with none.
        if answer.get('sequence_id') is not None:
            kept['sequence_id'] = str(answer['sequence_id'])[:MAX_ANSWER_TEXT]
        if isinstance(answer.get('is_from_mqtt'), bool):
            kept['is_from_mqtt'] = answer['is_from_mqtt']
        read.append(kept)
    return stop_id, (sequence[:MAX_ANSWER_TEXT] if sequence else None), read


def answers_our_stop(answer, sequence, kind=kinds.BAMBU):
    """Is this answer of the printer to the stop message the connector sent? The rule, in one
    place: it carries the `sequence_id` that message carried; or it carries none and says it
    came over MQTT, as the H2S's answer to a stop sent with no `sequence_id` did on Sat
    2026-12-05. A stop at the printer's screen is echoed with a `sequence_id` of its own.
    PrusaLink answers the request that asks, so an answer of a Prusa's is always ours."""
    if kind == kinds.PRUSA:
        return True
    if answer.get('sequence_id') is not None:
        return sequence is not None and answer['sequence_id'] == sequence
    return answer.get('is_from_mqtt') is True


def _stop_user(stop):
    """A print stop's `stopped_by` for the delivery job's record."""
    asked_by = stop.get('asked_by') or {}
    return {'kind': 'user', 'user_key': asked_by.get('user_key'), 'name': asked_by.get('name'),
            **via_of(asked_by)}


def _count_key(asker):
    """What a limit counts an asker's requests under: what is asked through Claude has a count
    of its own, and never takes from the page's."""
    return f'{asker.via or "user"}:{asker.user_key}'


def _without_send_stage(report):
    """A refusal of a send carries no `where`: no delivery job exists, and a send is no
    stage (the contract's example of a busy printer)."""
    if report.get('where') == {'stage': 'send'}:
        report = dict(report)
        del report['where']
    return report


class _Abort(Exception):
    """A change to a record that should not be written, carrying why."""

    def __init__(self, outcome):
        super().__init__(outcome)
        self.outcome = outcome


class RecordGone(StoreUnavailable):
    """A delivery job's record was gone from the store when the relay wrote it."""


def _uncounted_on_store_failure(method):
    """A call that raises StoreUnavailable has changed nothing (contracts/relay-caller.md),
    its count toward a limit included: each request `_hit` counted during it is taken
    back."""

    @functools.wraps(method)
    def call(self, *args, **kwargs):
        counted = []
        outer = getattr(self._counting, 'hits', None)
        self._counting.hits = counted
        try:
            return method(self, *args, **kwargs)
        except StoreUnavailable:
            for name, key in counted:
                self.limiter.give_back(name, key)
            raise
        finally:
            self._counting.hits = outer

    return call


@dataclass
class _Delivery:
    """What the relay knows of one delivery job beside the engine: its record and marker,
    its group and connector, the last report its listeners were given."""

    group: str
    record: dict
    marker: Optional[str]
    #: How many times `record` was replaced (as `_Group.moves`).
    moves: int = 0
    notified: int = 0
    stopped_following_asked: bool = False
    ended_logged: bool = False
    #: Whether its last report was stale ("No news from the printer since …"): each change
    #: writes a line of its own, `delivery_quiet` or `delivery_heard_again`.
    quiet: bool = False
    #: The name the connector's acknowledgement gave its file on the printer, until it is
    #: written to the record as `printer_file` with the acknowledgement's moment.
    printer_file: Optional[str] = None
    #: Whether `filament_source_not_used` was written for it: once in a process.
    source_not_used_logged: bool = False
    #: Whether its record, written before printers had ids, was read with its `printer` filled
    #: in memory only, until the upgrade writes it.
    printer_filled: bool = False

    @property
    def id(self):
        return self.record['id']

    @property
    def connector(self):
        return self.record['connector']

    @property
    def printer_id(self):
        """The id of the printer it was sent to: the record's `printer`, set when the record
        is read for one written before printers had ids (the connector record's
        `upgraded_printer`)."""
        return self.record.get('printer')

    @property
    def printer(self):
        """The engine's key of the printer it was sent to (printer_key)."""
        return (self.group, self.record.get('printer'))

    @property
    def sender_key(self):
        return self.record['sender']['user_key']

    @property
    def ended(self):
        return self.record.get('ended')


#: The most times a reading that was overtaken is made again in one call.
READ_TRIES = 5


@dataclass
class _Group:
    """A group's records as this relay holds them: each printer connector record and each
    printer record by id with its marker, its delivery jobs' ids, and the paired-printer record
    of before while it is still in the store (`legacy`), until the end of the overlap."""
    connectors: dict = field(default_factory=dict)
    connector_markers: dict = field(default_factory=dict)
    printers: dict = field(default_factory=dict)
    printer_markers: dict = field(default_factory=dict)
    deliveries: set = field(default_factory=set)
    #: (kind, id) -> how many times that record in memory was changed or taken out: a
    #: reading or a write that finds it moved since it began was overtaken (`_take`).
    moves: dict = field(default_factory=dict)
    legacy: Optional[dict] = None
    legacy_marker: Optional[str] = None


@dataclass
class _Addition:
    """An addition's typed values, held in memory only until its connector collects it (lists
    it in `checking` or reports its result) or its ten minutes pass."""
    addition: str
    connector: str
    values: dict
    held_at: float


@dataclass
class _Heard:
    """What the relay heard since it started (its memory only): of one printer connector in
    `Relay._heard` (its requests, its abilities, its run), and of one printer in
    `Relay._seen` (the print it watches, what was seen going and ending, its notices)."""

    any_at: Optional[float] = None
    last_sync: Optional[float] = None
    #: Its code id and build time from its last request heard (`code_from_agent`), kept for
    #: the printer object; they decide nothing.
    code_of: Optional[str] = None
    build_time: Optional[str] = None
    #: The abilities the connector listed in its last request heard (abilities.py).
    abilities: frozenset = frozenset()
    #: The print the connector watched at its last sync (`watching`), or None.
    watching: Optional[dict] = None
    #: The pause its report showed at its last sync, when a warning answer may be given for it,
    #: with `since`, when this relay first heard of it (pause_warnings.pause_of); and whether
    #: a sync has said so since the relay started.
    pause: Optional[dict] = None
    #: What that report said of the pause, whoever watched the print (pause_warnings.shown_by).
    pause_shown: object = None
    pause_known: bool = False
    #: The connector's run at its last sync: the sync body's `boot`, else (a connector of
    #: before) the `boot` of its latest telemetry request whose token verified; None when
    #: neither has been heard.
    boot: Optional[str] = None
    #: The run in which the relay last saw the printer connected (a sync in a state other
    #: than `unreachable`), for the time of loss of a connector that sends no `outage`.
    connected_boot: Optional[str] = None
    #: The print last seen going at the printer (README-details.md, "The last print's
    #: ending"): `at` the last sync that showed it going, `name`, `at_printer` (no delivery
    #: job going names it), `id` its ending's id, `layer` and `total_layers`; None once its end
    #: is read. In memory only: after a restart, a print that ended in a silence was never seen
    #: going by this process.
    going: Optional[dict] = None
    #: A print seen going at the printer and shown ended, while the relay waits for a
    #: cancelling code (`end_settle_s`): `first_at`, `going`, `fault`; None otherwise.
    end_held: Optional[dict] = None
    #: Each health report of level 1 or 2 standing in the current stretch with no print going:
    #: its key -> (when first read, its Fault); and the keys whose `printer_notice` `came` line
    #: was written. In memory only: after a restart the 30 seconds count again.
    standing: dict = field(default_factory=dict)
    notices_came: set = field(default_factory=set)


@dataclass
class _Offer:
    """A connector's offer of a pairing code: `at` its last repeat, `first_at` the first offer
    of this code by this connector, from which the code's fifteen minutes count, `address`
    the address it came from, `pairing` the earlier pairing the offer names
    (`(group, paired_at)`) or None."""

    code_hash: str
    at: float
    first_at: float = 0.0
    address: Optional[str] = None
    pairing: Optional[tuple] = None

    def on_offer(self, now, settings):
        return (now - self.at <= settings.offer_fresh_s
                and now - self.first_at <= settings.code_life_s)


class Subscription:
    """A page following one delivery job: `first`, then the listener for each new report;
    `close()` any number of times, from any thread."""

    def __init__(self, relay, delivery_id, listener, asker=None):
        self._relay = relay
        self.delivery_id = delivery_id
        self._listener = listener
        #: Who follows it: each report is given as this user reads it (`stopped_by.you`).
        self._asker = asker
        self._lock = threading.Lock()
        self._last = -1
        self._closed = False
        self.first = None

    @property
    def closed(self):
        return self._closed

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
        self._relay._unsubscribe(self)

    def _give(self, report):
        """Hand one report to the listener when it is newer than the last given; close
        after a final one. Returns nothing; the listener runs outside every lock."""
        with self._lock:
            if self._closed:
                return
            if report is not None and report['sequence'] <= self._last:
                return
            if report is not None:
                self._last = report['sequence']
            final = report is None or report['state'] in dl.FINAL
        if report is not None and self._asker is not None:
            report = self._relay._shown_report(report, self._asker, self.delivery_id)
        self._listener(report)
        if final:
            self.close()


class Relay:
    """The relay of contracts/relay-caller.md."""

    def __init__(self, *, store, sliced_files, clock, log, secret_keys, settings=None,
                 history=None):
        current = secret_keys.current
        if not isinstance(current, (bytes, bytearray)) or len(current) < MIN_KEY_BYTES:
            raise ValueError(f'the relay\'s secret key must be at least {MIN_KEY_BYTES} bytes')
        previous = secret_keys.previous
        if previous is not None and (not isinstance(previous, (bytes, bytearray))
                                     or len(previous) < MIN_KEY_BYTES):
            raise ValueError(f'the relay\'s previous secret key must be at least '
                             f'{MIN_KEY_BYTES} bytes')
        self.store = store
        self.sliced_files = sliced_files
        self.clock = clock
        self._log_function = log
        self._keys = secret_keys
        self.settings = settings if settings is not None else RelaySettings()
        #: The caller's history writer, `history(group, user, entry, lines)` answering whether
        #: the entry is written (contracts/relay-caller.md, To be built), or None for none.
        #: Kept here by unit 2A; unit 2R calls it.
        self.history = history
        self.engine = PrinterRelay(clock=clock.now, key=printer_key,
                                   stale_after_s=self.settings.stale_after_s,
                                   end_settle_s=self.settings.end_settle_s)
        self.limiter = RateLimiter(clock.now)
        #: The `printer_report_unread` lines, at most once an hour for each printer and path.
        self._unread = pr.Unread(lambda **fields: self.log('printer_report_unread', **fields),
                                 clock.now)
        #: The camera pictures asked for and held, in memory (camera_pictures.py).
        self.pictures = Pictures(self)
        self.moving = Moving(self)
        #: Answering a printer's warning from the page (warning_answers.py).
        self.warning_answers = WarningAnswers(self)
        self._lock = threading.RLock()
        self._groups = {}               # group -> _Group, once its records are read
        self._deliveries = {}           # delivery id -> _Delivery
        self._heard = {}                # (group, connector id) -> _Heard
        self._seen = {}                 # (group, printer id) -> _Heard
        #: (group, printer id) -> _Addition: the typed values of an addition, until collected.
        self._additions = {}
        #: (group, connector id) of each connector whose last sync lacked `several_printers`:
        #: its printers read `connector_needs_restart` until it syncs with it.
        self._needs_restart = set()
        #: (group, printer id) of each printer a connector listed that the relay has no record
        #: of, so that `printer_unknown_to_relay` is written once in a process.
        self._unknown_logged = set()
        #: (connector id, code hash) -> _Offer: each code a connector id offers is an offer of its
        #: own, so that a stranger offering under that id never displaces the connector's.
        self._offers = {}
        #: (connector id, code hash) -> (first offer, last offer): when each code a connector
        #: offers was first offered, so its fifteen minutes count from then.
        self._first_offers = {}
        #: code hash -> (group, connector) of each printer connector record whose pairing
        #: waits for its token, once scanned; and how many times it was dropped.
        self._hashes = None
        self._hashes_dropped = 0
        #: Whether a round has read every group's records since the start, so that its
        #: sweeps reach the groups nobody has asked about since.
        self._all_read = False
        self._used = set()              # the hashes of the codes whose token was collected
        self._subscriptions = {}        # delivery id -> [Subscription]
        self._acks_unwritten = set()    # delivery ids whose ack was answered 503
        self._counting = threading.local()   # the limit hits of the call on this thread
        #: (group, connector id) -> the events of its held syncs: set to end each wait at once
        #: (a delivery job published for it, its group unpaired, the relay stopping).
        self._holds = {}
        #: The printers (`(group, connector)`) whose print ended after the connector told the
        #: printer to stop it, until the printer shows a print again, and who asked
        #: (`{"kind": "user", "user_key", "name"}`): a print seen at the printer ends stopped by
        #: that user.
        self._stopped_here = {}
        #: (group, printer) -> (connector, ending, reading) of a last ending the store did not
        #: take, written again at the next round.
        self._endings_due = {}
        #: (group, printer) -> the connection change the relay holds for that printer
        #: (connection_change.Change), in memory only (README-details.md, "A connection
        #: change").
        self._changes = {}
        #: (group, printer) -> the case of its outage this process last wrote or saw, for
        #: `printer_case` at each change of it.
        self._cases = {}
        #: What each Prusa last said of itself.
        self._stated = {}
        #: The results for a change the relay does not hold that it wrote a
        #: `connection_change_result_dropped` line for, so that one repeated at every sync
        #: writes one line: at most MAX_DROPPED kept, the oldest forgotten first.
        self._dropped = {}
        self._started_at = None
        #: The clock's moment at which the last tick finished without an exception; None
        #: before the first (contracts/relay-caller.md, "What the front server's Sentry
        #: sender reads").
        self.last_tick_at = None
        #: The serial numbers, addresses and access codes each request or call being answered
        #: holds (`values_in_hand`): a token -> a frozenset, removed when it is answered.
        self._passing = {}
        #: When the last taking up again began its overlap (`take_up`); None: the start's.
        self._overlap_from = None
        #: Set by `stand_down`, cleared by `take_up`: a newer front server's relay writes
        #: the store now.
        self._stood_down = False
        #: Whether the round after the overlap (`settings.overlap_s` after the start) has read
        #: every group held once more.
        self._reread_after_overlap = False
        self._stopping = threading.Event()
        self._stopped = False
        self._thread = None
        from .telemetry import Intake
        #: Connector telemetry's memory: what each key took, and the day's counts.
        self.telemetry = Intake(self, printer_added=self.printer_is_added)
        from .connector_app import make_connector_app
        self.connector_app = make_connector_app(self)

    # -- the log -----------------------------------------------------------------------

    def log(self, event, **fields):
        """One of the relay's lines, handed to the caller's `log`. Never raises."""
        kept = {key: value for key, value in fields.items() if value is not None}
        try:
            self._log_function('relay', event, self._for_sentry(event, kept))
        except Exception:      # the caller's log never raises; a fault there is not ours
            pass

    def log_fields(self, event, fields):
        """One of the relay's lines with its fields as given, a null among them (connector
        telemetry's lines name `connector` null for a count of the whole relay)."""
        try:
            self._log_function('relay', event, self._for_sentry(event, dict(fields)))
        except Exception:
            pass

    @staticmethod
    def _for_sentry(event, fields):
        """What the front server's Sentry sender reads on a line (contracts/relay-caller.md):
        `error_kind` beside a code of the error report's, and on a line of
        `errors.EXCEPTION_EVENTS` written while an exception is handled (each is written in
        its `except`), that exception's fields beside the `error` and `trace` text."""
        kind = errors.kind_of(fields.get('code'))
        if kind is not None:
            fields['error_kind'] = kind
        if event in errors.EXCEPTION_EVENTS and 'exception_class' not in fields:
            handled = sys.exc_info()[1]
            if handled is not None:
                fields.update(errors.exception_fields(handled))
        return fields

    def log_connector(self, event, fields):
        try:
            self._log_function('connector', event, dict(fields))
        except Exception:
            pass

    # -- the values the front server's Sentry gate replaces ------------------------------

    def values_in_hand(self):
        """A frozen set of the serial numbers, addresses and access codes passing through the
        relay's memory at this moment (contracts/relay-caller.md, To be built:
        "`values_in_hand()`, amended"): the values of the requests and calls being answered
        that name them, of the additions and connection changes held, and the three values
        fetched for a printer's screen while they wait (printer_values). No record holds one,
        so none is read from a record. Memory only; never raises: a fault part way gives what
        was gathered before it."""
        found = set()
        try:
            with self._lock:
                changes = list(self._changes.values())
                additions = [held.values for held in self._additions.values()]
                passing = [value for values in self._passing.values() for value in values]
            found.update(passing)
            for change in changes:
                found.add(change.serial)
                found.update((change.values or {}).values())
            for values in additions:
                found.update(values.values())
            # the three values fetched for a printer's screen while they pass (printer_values)
            found.update(pv.values_in_hand())
        except Exception:       # the gate reads it at each event: it must never fail one
            pass
        return frozenset(value for value in map(held_value, found) if value is not None)

    def hold_values(self, values):
        """Hold `values` (serial numbers, addresses, access codes) in hand while a request or
        a call that names them is answered; returns the token `release_values` takes."""
        token = object()
        with self._lock:
            self._passing[token] = frozenset(v for v in values if isinstance(v, str))
        return token

    def release_values(self, token):
        with self._lock:
            self._passing.pop(token, None)

    # -- start, tick and stop ------------------------------------------------------------

    @property
    def started_at(self):
        return self._started_at

    def start(self):
        """Note the start and start the relay's own thread, which does `tick` every
        `settings.tick_s` seconds on the clock until `stop`."""
        with self._lock:
            if self._thread is not None:
                return
            self._started_at = self.clock.now()
            self._thread =threading.Thread(target=self._run, name='relay-tick', daemon=True)
        self.log('relay_started', started_at=rec.stamp(self._started_at))
        self._thread.start()

    def _run(self):
        while not self.clock.sleep(self.settings.tick_s, self._stopping):
            try:
                self.tick()
            except Exception as error:      # the thread must outlive any one round
                self.log('tick_failed', error=errors.exception_text(error),
                         trace=trace_text())

    #: How long `stop` waits for the relay's thread to end before it says it did not.
    STOP_CEILING_S = 10.0

    def stop(self):
        """Every held sync answered at once, every listener told `None`, the thread ended;
        from then on no sync is held."""
        with self._lock:
            self._stopped = True
            thread = self._thread
            subscriptions = [s for subs in self._subscriptions.values() for s in subs]
            self._subscriptions = {}
            holds = [event for events in self._holds.values() for event in events]
        self._stopping.set()
        for event in holds:
            event.set()
        self.clock.wake()
        for subscription in subscriptions:
            subscription._give(None)
        if thread is not None:
            thread.join(self.STOP_CEILING_S)
            if thread.is_alive():
                raise RuntimeError(f'the relay\'s thread did not stop within '
                                   f'{self.STOP_CEILING_S:g} s')
        self.log('relay_stopped', listeners=len(subscriptions))

    @property
    def stopping(self):
        return self._stopped

    def stand_down(self):
        """The front server found a newer one alive on the same store (a deploy): from now
        on the relay's rounds write nothing to the store (no deadline's moment, no record
        removed, no pairing undone, no silence written), the newer relay's rounds doing that
        work, and it reads the store before it answers that it does not know a delivery job,
        a connector or a pairing. It goes on answering every request it still receives, until
        `take_up`. Nothing when stood down already."""
        with self._lock:
            if self._stood_down:
                return
            self._stood_down = True
        self.log('relay_stood_down', why='a newer front server\'s relay holds the store')

    def take_up(self):
        """The front server stood down has taken the background work up again (the newer one
        stopped writing its record: it died, or never got its traffic): the relay's rounds
        write again, as after a start, with an overlap of `settings.overlap_s` from now in
        which it reads the store again at each need, and the first round after it reads
        every group held again, for what the other relay wrote meanwhile. Nothing when not
        stood down."""
        with self._lock:
            if not self._stood_down:
                return
            self._stood_down = False
            self._overlap_from = self.clock.now()
            self._reread_after_overlap = False
        self.log('relay_took_up', why='the newer front server stopped writing its record')

    def _others_may_write(self):
        """Whether another front server's relay may be writing the store now: for
        `settings.overlap_s` after the start or after taking up again, and all the while it
        is stood down."""
        if self._stood_down:
            return True
        since = self._overlap_from if self._overlap_from is not None else self._started_at
        return since is not None and self.clock.now() - since < self.settings.overlap_s

    def tick(self):
        """One round of the relay's own work, at once: every deadline applied, every moment
        the store has not yet taken written again, records past their day removed, a
        pairing whose token was not collected in time undone, and each delivery job's
        progress line that is due. A store that fails is written in the log and tried again
        at the next round. Once stood down, a round only writes the connectors' telemetry's
        counts to the log. A round that ends without an exception sets `last_tick_at`."""
        self._round()
        self.last_tick_at = self.clock.now()

    def _round(self):
        now = self.clock.now()
        if self._stood_down:
            self.telemetry.flush(now)
            return
        self.engine.tick()
        self.pictures.tick()
        self.telemetry.flush(now)
        if not self._all_read:
            self._read_every_group()
        if (self._all_read and not self._reread_after_overlap and self.settings.overlap_s > 0
                and not self._others_may_write()):
            self._read_held_groups_again()
        with self._lock:
            live = [d.id for d in self._deliveries.values() if d.ended is None]
            ended = [d for d in self._deliveries.values() if d.ended is not None]
            groups = list(self._groups.items())
            for connector, offer in list(self._offers.items()):
                # Kept until its connector has been silent for a code's whole life, so that
                # its first offer stays known and a code repeated past its fifteen minutes
                # stays refused. At sixty offers a minute for the relay, that is at most
                # some nine hundred offers in memory.
                if now - offer.at > self.settings.code_life_s:
                    del self._offers[connector]
            for key, (_first_at, last_at) in list(self._first_offers.items()):
                # The same rule for each code's first offer: one entry for each offer at
                # most, so at most some nine hundred more.
                if now - last_at > self.settings.code_life_s:
                    del self._first_offers[key]
        self._settle(live)
        for delivery in ended:
            ended_at = rec.seconds_of(delivery.record['ended_at'])
            if now - ended_at <= self.settings.record_keep_s:
                continue
            try:
                self.store.delete(rec.delivery_name(delivery.group, delivery.id))
            except StoreUnavailable as error:
                self.log('record_remove_failed', group=delivery.group,
                         delivery=delivery.id, error=str(error))
                continue
            with self._lock:
                self._deliveries.pop(delivery.id, None)
                self._acks_unwritten.discard(delivery.id)
                group = self._groups.get(delivery.group)
                if group is not None:
                    group.deliveries.discard(delivery.id)
            self.log('record_removed', group=delivery.group, delivery=delivery.id,
                     why='a day after its delivery job ended')
        self._note_silences(groups, now)
        self._ending_round()
        for group_id, group in groups:
            with self._lock:
                printers = [pid for pid, record in group.printers.items()
                            if record.get('state') == 'added']
            for printer_id in printers:
                # A connection change's ten minutes and its hour after it ended (in memory
                # only: a relay stood down does this too, through its calls and syncs).
                self._change_step(group_id, printer_id)
                with self._lock:
                    stop = (group.printers.get(printer_id) or {}).get('print_stop')
                if stop is not None:
                    # A print stop's minute and its thirty seconds, between the syncs and the
                    # status requests that also apply them.
                    self._print_stop_step(group_id, printer_id)
                self.warning_answers.step(group_id, printer_id)
        for group_id, group in groups:
            self._undo_uncollected(group_id, group, now)
            self._printers_round(group_id, group, now)
        self._progress_lines()

    def _progress_lines(self):
        """Each delivery job's `delivery_progress` line that is due (deliveries.py,
        `Delivery.progress_due`): every `delivery_transfer_progress_s` while its sliced file is
        fetched or uploaded, every `delivery_print_progress_s` while it prints, and one marked
        `restored` after it was taken up from its record. A field that does not apply is
        null."""
        for job_id, figures in self.engine.progress_due(
                self.settings.delivery_transfer_progress_s,
                self.settings.delivery_print_progress_s):
            with self._lock:
                delivery = self._deliveries.get(job_id)
            if delivery is None:
                continue
            self.log_fields('delivery_progress', dict(
                delivery=job_id, connector=delivery.connector, group=delivery.group,
                user_key=delivery.sender_key, slice=delivery.record.get('slice'), **figures))

    def _read_every_group(self):
        """The first round after a start reads every group's records, so that a record
        past its day and a pairing whose token was not collected in time are removed in a
        group nobody has asked about since the restart. A store that fails is written in
        the log and the next round tries again. Once the overlap after the start is over
        (`_read_held_groups_again`) the relay is the store's only writer, so its memory
        stays whole."""
        try:
            groups = set()
            for name in self.store.list(rec.PAIRED_PREFIX):
                record, _marker = self._read(name, 'paired-printer record')
                if record is not None and isinstance(record.get('group'), str):
                    groups.add(record['group'])
            for prefix, kind in ((rec.DELIVERIES_PREFIX, 'delivery job\'s record'),
                                 (prc.CONNECTORS_PREFIX, 'printer connector record'),
                                 (prc.PRINTERS_PREFIX, 'printer record')):
                folders = {}
                for name in self.store.list(prefix):
                    folder = name[len(prefix):].split('/', 1)[0]
                    folders.setdefault(folder, name)
                for name in folders.values():
                    record, _marker = self._read(name, kind)
                    if record is not None and isinstance(record.get('group'), str):
                        groups.add(record['group'])
            for group_id in sorted(groups):
                self._group(group_id)
            self._index()
        except StoreUnavailable as error:
            self.log('records_unread', error=str(error),
                     why='the first round reads every group\'s records; the next tries again')
            return
        self._all_read = True

    # -- how long a printer has been silent ------------------------------------------------

    def _note_silences(self, groups, now):
        """Each connector this process has heard sync, gone offline since (no sync within
        `online_s`), has the time of its last sync written to its printer connector record,
        once: a record that holds that time already is left alone, and a store that refuses
        the write is written in the log and tried again at the next round. A connector not
        heard since the start has no time to write; the printer object then counts its silence
        "at least" from the start. Each of its printers with an outage held then reads the
        relay's own case, `connector_offline`."""
        for group_id, group in groups:
            with self._lock:
                connectors = [rec.copied(record) for record in group.connectors.values()
                              if record.get('state') == 'paired']
            for connector_record in connectors:
                connector = connector_record['connector']
                with self._lock:
                    heard = self._heard.get((group_id, connector))
                    last_sync = heard.last_sync if heard is not None else None
                if (last_sync is None or connector_record.get('token_collected_at') is None
                        or now - last_sync <= self.settings.online_s):
                    continue
                stamp = rec.stamp(last_sync)
                if connector_record.get('silent_since') == stamp:
                    continue
                made = []

                def change(record, stamp=stamp, made=made):
                    made.clear()
                    if record.get('state') != 'paired' or record.get('silent_since') == stamp:
                        return None
                    record['silent_since'] = stamp
                    made.append(record)
                    return record

                try:
                    self._update_connector(group_id, connector, change)
                except _Abort:
                    continue                          # removed meanwhile
                except StoreUnavailable as error:
                    self.log('record_write_failed', group=group_id, connector=connector,
                             what='silent_since', error=str(error))
                    continue
                if not made:                          # another process wrote the time
                    continue
                self.log('connector_offline', group=group_id, connector=connector,
                         silent_since=stamp)
                for printer_id in self._printers_of(group_id, connector):
                    # An outage held: its case is the relay's own from now on.
                    with self._lock:
                        previous = self._cases.get((group_id, printer_id))
                        lost = (group.printers.get(printer_id) or {}).get('printer_lost_at')
                    if previous is not None or lost is not None:
                        self._case_line(group_id, connector, og.CONNECTOR_OFFLINE, previous,
                                        printer_id=printer_id)

    def clear_silence(self, connector, group_id):
        """The connector has synced again: a time of silence in its printer connector record
        is cleared to null. A store that refuses it is written in the log, and the next sync
        tries again (the record in memory still holds the time)."""
        group = self._group(group_id)
        with self._lock:
            record = group.connectors.get(connector)
            if record is None or record.get('silent_since') is None:
                return

        def change(record):
            if record.get('silent_since') is None:
                return None
            record['silent_since'] = None
            return record

        try:
            self._update_connector(group_id, connector, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='silent_since', error=str(error))

    # -- the held wait ---------------------------------------------------------------------

    def hold_begin(self, printer):
        """An event for one held sync of this printer (`(group, connector)`), or None when the
        relay has stopped (from then on no sync is held). A printer has one held sync at a
        time: a new one ends the earlier, so that a connector re-posting after a proxy cut its
        connection, or a token used twice, holds one request thread and not one per
        sync."""
        with self._lock:
            if self._stopped:
                return None
            earlier = list(self._holds.get(printer, ()))
            event = threading.Event()
            self._holds[printer] = {event}
        for old in earlier:
            old.set()
        if earlier:
            self.clock.wake()
        return event

    def hold_end(self, printer, event):
        with self._lock:
            events = self._holds.get(printer)
            if events is not None:
                events.discard(event)
                if not events:
                    del self._holds[printer]

    def _wake_holds(self, printer):
        """End every held sync of this printer at once: there is something to tell it."""
        with self._lock:
            events = list(self._holds.get(printer, ()))
        for event in events:
            event.set()
        if events:
            self.clock.wake()

    def may_hold(self, printer, snapshot, progress, job):
        """May this printer's part of a sync be held? Only an idle printer's: no job to hand
        it, no delivery job of its own that has not ended, no progress of one, and a printer
        that is not printing (nothing is held during a print, whoever started it). A sync is
        held only when every printer it names may be (`connector_may_hold` for the rest)."""
        if job is not None or progress is not None or self._stopped:
            return False
        if self.change_waiting(printer):            # a connection change to give at once
            return False
        with self._lock:
            heard = self._seen.get(printer)
            if heard is not None and heard.end_held is not None:
                # An end at the printer waits for a cancelling code, as a delivery job's held
                # end keeps it live: the next report comes within a second.
                return False
        if (snapshot or {}).get('state') in ('running', 'paused'):
            return False
        return not self.live_of_connector(printer)

    # -- the store -----------------------------------------------------------------------

    def _read(self, name, kind):
        """(record, marker), or (None, None) when there is none. A record that cannot be
        read is a `record_unreadable` line and StoreUnavailable. A paired-printer record
        without its connector id (one written before the rename, under the old key) cannot
        be read: no old form is kept."""
        try:
            data, marker = self.store.get(name)
        except NotFound:
            return None, None
        try:
            record = rec.decode(data, kind=kind)
            if kind == 'paired-printer record' and not isinstance(record.get('connector'), str):
                raise rec.Unreadable(f'{kind} without connector')
            return record, marker
        except rec.Unreadable as error:
            self.log('record_unreadable', name=name, error=str(error))
            raise StoreUnavailable(f'{name}: {error}') from error

    def _group(self, group_id):
        """The group's records, read from the store the first time they are needed; while
        another front server's relay may be writing the store (`_others_may_write`), read
        again at each need for what that one wrote."""
        with self._lock:
            group = self._groups.get(group_id)
        if group is not None:
            if self._others_may_write():
                self._read_group_again(group_id, group)
            return group
        connectors, printers, legacy = self._load_records(group_id)
        found = self._load_deliveries(group_id)
        with self._lock:
            group = self._groups.get(group_id)
            if group is not None:
                return group
            group = _Group()
            for connector, (record, marker) in connectors.items():
                group.connectors[connector], group.connector_markers[connector] = record, marker
            for printer_id, (record, marker) in printers.items():
                group.printers[printer_id], group.printer_markers[printer_id] = record, marker
            group.legacy, group.legacy_marker = legacy
            self._groups[group_id] = group
            if self._hashes is not None:
                for record in group.connectors.values():
                    if prc.waiting_code(record):
                        self._hashes[record['code_hash']] = (group_id, record['connector'])
        # The paired-printer record of before becomes a printer connector record and a
        # printer record, before any delivery job is taken up (each names its printer).
        self._upgrade(group_id, group)
        restore = self._take_deliveries(group_id, group, found)
        if group.legacy is not None:
            # Each delivery job record of before, now held, gains its printer.
            self._upgrade(group_id, group)
        for delivery in restore:
            self._restore(delivery)
        with self._lock:
            stops = [record.get('print_stop') for record in group.printers.values()]
        for stop in stops:
            if isinstance(stop, dict) and stop.get('state') == 'sent' and stop.get('job'):
                # The connector said before the restart that it told the printer to stop it.
                self.engine.print_stop_sent(stop['job'], _stop_user(stop))
        if restore:
            self._settle([d.id for d in restore])
        return group

    def _load_records(self, group_id):
        """The group's printer connector records and printer records, each id -> (record,
        marker), and its paired-printer record of before as (record, marker)."""
        connectors, printers = {}, {}
        for name in self.store.list(prc.connectors_prefix(group_id)):
            record, marker = self._read(name, 'printer connector record')
            if record is not None and connector_key(record.get('connector')) \
                    and record.get('group') == group_id:
                connectors[record['connector']] = (record, marker)
        for name in self.store.list(prc.printers_prefix(group_id)):
            record, marker = self._read(name, 'printer record')
            if (record is not None and isinstance(record.get('printer'), str)
                    and prc.PRINTER_ID_RE.fullmatch(record['printer'])
                    and record.get('group') == group_id):
                printers[record['printer']] = (record, marker)
        legacy = self._read(rec.paired_name(group_id), 'paired-printer record')
        return connectors, printers, legacy

    def _load_deliveries(self, group_id, skip=lambda delivery_id: False):
        found = []
        for name in self.store.list(rec.deliveries_prefix(group_id)):
            delivery_id = name[len(rec.deliveries_prefix(group_id)):-len('.json')]
            if skip(delivery_id):
                continue
            record, marker = self._read(name, 'delivery job\'s record')
            if record is None:
                continue
            try:
                self._check_delivery_record(record)
            except rec.Unreadable as error:
                self.log('record_unreadable', name=name, error=str(error))
                raise StoreUnavailable(f'{name}: {error}') from error
            found.append((record, marker))
        return found

    def _take_deliveries(self, group_id, group, found):
        """Hold the delivery jobs' records read; returns those to take up (not ended). A
        record written before printers had ids is read as naming its connector record's
        `upgraded_printer`, else the printer of the paired-printer record of before."""
        restore = []
        with self._lock:
            for record, marker in found:
                if record['id'] in self._deliveries:
                    continue        # another request's reading took it in between
                filled = not isinstance(record.get('printer'), str)
                if filled:
                    record['printer'] = self._upgraded_printer(group_id, group,
                                                               record['connector'])
                delivery = _Delivery(group=group_id, record=record, marker=marker,
                                     notified=int(record.get('sequence') or 0),
                                     ended_logged=record.get('ended') is not None,
                                     printer_filled=filled)
                self._deliveries[delivery.id] = delivery
                group.deliveries.add(delivery.id)
                if delivery.ended is None and printer_key(delivery.printer):
                    restore.append(delivery)
        return restore

    @staticmethod
    def _upgraded_printer(group_id, group, connector):
        """The printer id a delivery job record of before stands for. Caller holds the lock."""
        record = group.connectors.get(connector) or {}
        if isinstance(record.get('upgraded_printer'), str):
            return record['upgraded_printer']
        legacy = group.legacy
        if isinstance(legacy, dict) and legacy.get('connector') == connector:
            return og.printer_id(group_id, connector, legacy.get('paired_at'))
        return None

    # -- what another front server's relay wrote (README-details.md, "Two relays at once") --

    def _read_group_again(self, group_id, group):
        """Take what the store holds of a group this relay holds in memory and another
        front server's relay wrote: each printer connector record and printer record whose
        marker is not the one held (made, changed or removed there), the paired-printer record
        of before, and every delivery job's record not held (a send made there). A delivery
        job this relay is making itself (its engine knows it before its record is written) is
        left to that call. A store that fails leaves the memory as it is, with a
        `records_unread` line: the call goes on from what is held."""

        def held(delivery_id):
            with self._lock:
                if delivery_id in self._deliveries:
                    return True
            return self.engine.facts(delivery_id) is not None

        with self._lock:
            seen = dict(group.moves)
        try:
            connectors, printers, legacy = self._load_records(group_id)
            found = self._load_deliveries(group_id, skip=held)
            self._take_records(group_id, group, connectors, printers, legacy, seen)
        except StoreUnavailable as error:
            self.log('records_unread', group=group_id, error=str(error),
                     why='reading again what another front server may have written; the '
                         'relay goes on from what it holds')
            return False
        restore = self._take_deliveries(group_id, group, found)
        for record, _marker in found:
            self.log('record_found', group=group_id, delivery=record['id'],
                     why='written by another front server\'s relay')
        for delivery in restore:
            self._restore(delivery)
        if restore:
            self._settle([d.id for d in restore])
        return True

    def _take_records(self, group_id, group, connectors, printers, legacy, seen):
        """Hold the records read from the store wherever their marker is not the one held,
        with the index of code hashes kept to them; a print stop another relay said sent is
        told to the engine. `seen`: the group's `moves` before the reading. A record that moved
        since is read once more on its own."""
        found = []
        for kind, held, read in (('connector', group.connectors, connectors),
                                 ('printer', group.printers, printers)):
            with self._lock:
                keys = set(held) | set(read)
            for key in sorted(keys):
                before = seen.get((kind, key), 0)
                taken = self._take(group_id, group, kind, key, before,
                                   *read.get(key, (None, None)))
                if taken is None:
                    self._read_held(group_id, group, kind, key)
                elif taken:
                    found.append((kind, key, read.get(key) is not None))
        with self._lock:
            group.legacy, group.legacy_marker = legacy
            stops = [record.get('print_stop') for record in group.printers.values()]
        for kind, which, there in found:
            self.log('record_found', group=group_id, **{kind: which}, present=there,
                     why=f'the {kind} record in the store is not the one held')
        for stop in stops:
            if isinstance(stop, dict) and stop.get('state') == 'sent' and stop.get('job'):
                self.engine.print_stop_sent(stop['job'], _stop_user(stop))

    def _read_held_groups_again(self):
        """The first round once the overlap after the start is over: every group held is
        read again, and the index of code hashes and connector ids is read afresh at its
        next need, so that what the previous front server's relay wrote in its last seconds
        is held. From then on this relay is the store's only writer. A group the store fails
        to give is tried again at the next round."""
        with self._lock:
            groups = list(self._groups.items())
            self._drop_index()
        read = [self._read_group_again(group_id, group) for group_id, group in groups]
        self._reread_after_overlap = all(read)

    @staticmethod
    def _check_delivery_record(record):
        for key in ('id', 'group', 'connector', 'slice', 'file', 'sha256', 'download',
                    'sent_at'):
            if not isinstance(record.get(key), str):
                raise rec.Unreadable(f'a delivery job\'s record without {key}')
        if record.get('printer') is not None and not (
                isinstance(record['printer'], str) and prc.PRINTER_ID_RE.fullmatch(record['printer'])):
            raise rec.Unreadable('a delivery job\'s record naming a printer that is not an id')
        sender = record.get('sender')
        if not isinstance(sender, dict) or not isinstance(sender.get('user_key'), str):
            raise rec.Unreadable('a delivery job\'s record without its sender')
        if record.get('ended') is not None and record['ended'] not in ENDINGS:
            raise rec.Unreadable(f'a delivery job\'s record ended {record["ended"]!r:.40}')
        for key in ('sent_at', 'collected_at', 'cancel_asked_at', 'start_allowed_at',
                    'start_sent_at', 'ended_at'):
            rec.seconds_of(record.get(key))

    def _restore(self, delivery):
        record = delivery.record
        self.engine.restore(
            delivery.printer, job_id=record['id'], filename=record['file'],
            size=record.get('size_bytes'), sha256=record['sha256'],
            download_path=self.download_path(record['id'], record['download']),
            sent_at=rec.seconds_of(record['sent_at']),
            collected_at=rec.seconds_of(record.get('collected_at')),
            cancel_asked=record.get('cancel_asked_at') is not None,
            start_allowed_to=record.get('start_allowed_to'),
            start_allowed_at=rec.seconds_of(record.get('start_allowed_at')),
            start_sent=record.get('start_sent_at') is not None,
            sequence=int(record.get('sequence') or 0), marks=record,
            print_from=record.get('print_from')
            if isinstance(record.get('print_from'), dict) else None,
            build_plate=(record.get('needs') or {}).get('build_plate'))
        self.log('delivery_restored', group=delivery.group, delivery=delivery.id,
                 connector=delivery.connector, slice=record['slice'],
                 user_key=delivery.sender_key)
        if record.get('collected_at') is None and record.get('cancel_asked_at') is not None:
            # A cancel written before a restart, of a delivery job the connector had not
            # collected: it ends cancelled now, as it would have then.
            self.engine.cancel(delivery.printer, record['id'])

    def _update(self, delivery, change):
        """Write a change to a delivery job's record: `change(record)` gives the new
        record, None for no change, or raises _Abort. Kept apart from another writer by
        the store's marker: on a conflict the record is read again and the change worked
        out again."""
        name = rec.delivery_name(delivery.group, delivery.id)
        for _attempt in range(3):
            with self._lock:
                current, marker, seen = delivery.record, delivery.marker, delivery.moves
            new = change(rec.copied(current))
            if new is None:
                return current
            try:
                written = self.store.put(name, rec.encode(new), if_marker=marker)
            except ConditionFailed:
                if self._read_delivery(delivery) is None:
                    raise RecordGone(f'{name} is gone') from None
                continue
            if not self._take_delivery(delivery, seen, new, written):
                # Overtaken, as `_written`.
                try:
                    self._read_delivery(delivery)
                except StoreUnavailable:
                    with self._lock:
                        delivery.record, delivery.marker = new, written
                        delivery.moves += 1
            return new
        raise StoreUnavailable(f'{name} kept changing under the relay')

    def _take_delivery(self, delivery, seen, record, marker):
        """`_take` of a delivery job's record: whether it is now what is held."""
        with self._lock:
            if marker != delivery.marker:
                if delivery.moves != seen:
                    return False
                delivery.record, delivery.marker = record, marker
                delivery.moves += 1
            return True

    def _read_delivery(self, delivery):
        """`_read_held` of a delivery job's record; None when it is gone, the delivery job
        then forgotten."""
        for _attempt in range(READ_TRIES):
            with self._lock:
                seen = delivery.moves
            record, marker = self._read(rec.delivery_name(delivery.group, delivery.id),
                                        'delivery job\'s record')
            if record is None:
                self._record_gone(delivery)
                return None
            if self._take_delivery(delivery, seen, record, marker):
                break
        return record

    def _record_gone(self, delivery):
        """A delivery job's record has gone from the store (removed by another front server
        process a day after the delivery job ended, or by hand): the relay forgets the
        delivery job, and each of its listeners is told `None` once."""
        with self._lock:
            known = self._deliveries.pop(delivery.id, None) is not None
            self._acks_unwritten.discard(delivery.id)
            group = self._groups.get(delivery.group)
            if group is not None:
                group.deliveries.discard(delivery.id)
            subscriptions = self._subscriptions.pop(delivery.id, [])
        self.engine.forget_job(delivery.printer, delivery.id)
        if known:
            self.log('record_gone', group=delivery.group, delivery=delivery.id,
                     connector=delivery.connector, listeners=len(subscriptions))
        for subscription in subscriptions:
            subscription._give(None)

    # -- a record in memory and in the store --------------------------------------------------
    #
    # A record changes in memory only here (and at a group's first reading, before anything
    # else can hold it). A reading of the store, or a write to it, is done some time before its
    # outcome is held, and another thread may hold a later one in between; the store's markers
    # say that two contents differ, not which is later. So whoever reads or writes notes first
    # how often the record moved in memory, and holds the outcome only when it has not moved
    # since; else the record is read again (README-details.md, "A reading that was overtaken").

    @staticmethod
    def _place(group_id, group, kind, key):
        """(name in the store, label, records held, markers held) of a record."""
        if kind == 'connector':
            return prc.connector_name(group_id, key), 'printer connector record', \
                group.connectors, group.connector_markers
        return prc.printer_name(group_id, key), 'printer record', \
            group.printers, group.printer_markers

    def _hold(self, group_id, group, kind, key, record, marker):
        """Hold the record (None: hold none), the index of code hashes kept to it. Caller
        holds the lock."""
        _name, _label, held, markers = self._place(group_id, group, kind, key)
        current = held.pop(key, None)
        markers.pop(key, None)
        if record is not None:
            held[key], markers[key] = record, marker
        if kind == 'connector' and self._hashes is not None:
            if current is not None \
                    and self._hashes.get(current.get('code_hash')) == (group_id, key):
                del self._hashes[current['code_hash']]
            if record is not None and prc.waiting_code(record):
                self._hashes[record['code_hash']] = (group_id, key)
        group.moves[(kind, key)] = group.moves.get((kind, key), 0) + 1

    def _take(self, group_id, group, kind, key, seen, record, marker):
        """Hold what the store gave or took, when the record has not moved in memory since
        `seen`. True when that changed the memory, False when it held it already, None when it
        was overtaken: nothing is held then."""
        markers = self._place(group_id, group, kind, key)[3]
        with self._lock:
            if marker == markers.get(key):
                return False
            if group.moves.get((kind, key), 0) != seen:
                return None
            self._hold(group_id, group, kind, key, record, marker)
            return True

    def _read_held(self, group_id, group, kind, key):
        """The record read from the store at this moment, taken into memory; None when there
        is none. Overtaken READ_TRIES times, the reading is given and the memory left to those
        that overtook it."""
        name, label, _held, _markers = self._place(group_id, group, kind, key)
        for _attempt in range(READ_TRIES):
            with self._lock:
                seen = group.moves.get((kind, key), 0)
            record, marker = self._read(name, label)
            if self._take(group_id, group, kind, key, seen, record, marker) is not None:
                break
        return record

    def _written(self, group_id, group, kind, key, seen, record, marker):
        """Hold what this relay just wrote (None: removed). Overtaken, the store says what is
        latest; a store that fails that reading leaves what was written, for the write is done."""
        if self._take(group_id, group, kind, key, seen, record, marker) is not None:
            return
        try:
            self._read_held(group_id, group, kind, key)
        except StoreUnavailable:
            with self._lock:
                self._hold(group_id, group, kind, key, record, marker)

    def _update_record(self, group_id, kind, key, change):
        """Write a change to one of the group's printer connector records (`kind`
        'connector') or printer records ('printer'): `change(record)` gives the new record,
        None for no change, or raises _Abort. The record is written with `revision` one more,
        kept apart from another writer by the store's marker: on a conflict the record is
        read again and the change worked out again. _Abort('gone') when there is no record."""
        group = self._group(group_id)
        name, _label, held, markers = self._place(group_id, group, kind, key)
        for _attempt in range(4):
            with self._lock:
                current, marker = held.get(key), markers.get(key)
                seen = group.moves.get((kind, key), 0)
            if current is None:
                raise _Abort('gone')
            new = change(rec.copied(current))
            if new is None:
                return current
            new['revision'] = int(current.get('revision') or 0) + 1
            try:
                written = self.store.put(name, rec.encode(new), if_marker=marker)
            except ConditionFailed:
                self._read_held(group_id, group, kind, key)
                continue
            self._written(group_id, group, kind, key, seen, new, written)
            return new
        raise StoreUnavailable(f'{name} kept changing under the relay')

    def _update_connector(self, group_id, connector, change):
        return self._update_record(group_id, 'connector', connector, change)

    def _update_printer(self, group_id, printer_id, change):
        return self._update_record(group_id, 'printer', printer_id, change)

    def _change_connector(self, group_id, connector, change):
        """`_update_connector`, None when the record is gone."""
        try:
            return self._update_connector(group_id, connector, change)
        except _Abort:
            return None

    def _write_new(self, group_id, kind, key, record):
        """Write a record that must not exist yet (`if_absent`): True when written, False when
        one was there (then read into memory)."""
        group = self._group(group_id)
        name, _label, _held, _markers = self._place(group_id, group, kind, key)
        with self._lock:
            seen = group.moves.get((kind, key), 0)
        try:
            marker = self.store.put(name, rec.encode(record), if_absent=True)
        except ConditionFailed:
            self._read_held(group_id, group, kind, key)
            return False
        self._written(group_id, group, kind, key, seen, record, marker)
        return True

    def _fresh_printer(self, group_id, printer_id):
        """The printer record read from the store at this moment (every check that decides a
        hand-out, a start, an addition or a removal reads it so), taken into memory; None
        when there is none."""
        group = self._group(group_id)
        if not isinstance(printer_id, str) or not prc.PRINTER_ID_RE.fullmatch(printer_id):
            return None
        return rec.copied(self._read_held(group_id, group, 'printer', printer_id))

    def _fresh_connector(self, group_id, connector):
        group = self._group(group_id)
        return rec.copied(self._read_held(group_id, group, 'connector', connector))

    def _code_hashes(self):
        return self._index()

    def _index(self):
        """code hash -> (group, connector): the code hash of every printer connector record
        whose pairing waits for its token. Read from the store once, then kept by this relay's
        own writes and readings."""
        for _attempt in range(READ_TRIES):
            with self._lock:
                if self._hashes is not None:
                    return dict(self._hashes)
                dropped = self._hashes_dropped
            hashes = {}
            for name in self.store.list(prc.CONNECTORS_PREFIX):
                record, _marker = self._read(name, 'printer connector record')
                if (record is not None and isinstance(record.get('group'), str)
                        and prc.waiting_code(record) and connector_key(record.get('connector'))):
                    hashes[record['code_hash']] = (record['group'], record['connector'])
            with self._lock:
                for group_id, group in self._groups.items():
                    for record in group.connectors.values():
                        if prc.waiting_code(record):
                            hashes[record['code_hash']] = (group_id, record['connector'])
                if self._hashes_dropped == dropped:
                    if self._hashes is None:
                        self._hashes = hashes
                    return dict(self._hashes)
        return hashes

    def _drop_index(self):
        """Have the index read afresh at its next need: a reading of it begun before this is
        not kept. Caller holds the lock."""
        self._hashes = None
        self._hashes_dropped += 1

    # -- records: what the calls share -----------------------------------------------------

    def _printers_of(self, group_id, connector, states=('added',)):
        """The ids of the group's printer records naming this connector, in these states."""
        with self._lock:
            group = self._groups.get(group_id)
            if group is None:
                return []
            return sorted(pid for pid, record in group.printers.items()
                          if record.get('connector') == connector
                          and record.get('state') in states)

    def _printer_record(self, group_id, printer_id):
        """A copy of the printer record held in memory, or None."""
        with self._lock:
            group = self._groups.get(group_id)
            record = group.printers.get(printer_id) if group is not None else None
            return rec.copied(record)

    def _connector_record(self, group_id, connector):
        with self._lock:
            group = self._groups.get(group_id)
            record = group.connectors.get(connector) if group is not None else None
            return rec.copied(record)

    def _connector_of(self, printer):
        """The connector id of a printer (`(group, printer id)`), from its record, or None."""
        if not printer_key(printer):
            return None
        with self._lock:
            group = self._groups.get(printer[0])
            record = group.printers.get(printer[1]) if group is not None else None
            return record.get('connector') if record is not None else None

    def _paired_view(self, group_id, printer_id):
        """The printer record of an `added` printer, joined with its printer connector record's
        pairing (`paired_by`, `paired_at`, `token_collected_at`, `silent_since`,
        `connector_os`): what one printer's object and its sync are worked out from, as the
        paired-printer record was. None when the printer is not `added`."""
        with self._lock:
            group = self._groups.get(group_id)
            if group is None:
                return None
            record = group.printers.get(printer_id)
            if record is None or record.get('state') != 'added':
                return None
            connector = group.connectors.get(record.get('connector')) or {}
            view = rec.copied(record)
        for key in ('paired_by', 'paired_at', 'token_collected_at', 'silent_since',
                    'connector_os', 'token_key'):
            view[key] = rec.copied(connector.get(key))
        view['connector_name'] = connector.get('name')
        view['connector_state'] = connector.get('state')
        return view

    def _added_printers(self, group_id):
        """The group's printers `added`, by name then id."""
        with self._lock:
            group = self._groups.get(group_id)
            if group is None:
                return []
            added = [record for record in group.printers.values()
                     if record.get('state') == 'added']
        return [record['printer'] for record in sorted(
            added, key=lambda r: (prc.name_key(r.get('name') or ''), r['printer']))]

    def _wake_connector(self, group_id, connector):
        if connector is not None:
            self._wake_holds((group_id, connector))

    def _wake_printer(self, printer):
        self._wake_connector(printer[0], self._connector_of(printer))

    # -- after the engine moved: the records, the log and the listeners -----------------

    def _settle(self, ids=(), *, strict=False):
        """Write each changed delivery job's new moments to its record, write its lines,
        and give each listener its new report. With `strict`, a moment the store did not
        take raises StoreUnavailable once everything else is done, so that the request that
        brought it is not answered as if it were written (the relay's round writes it
        again); a record found gone raises RecordGone, so that the request is not answered
        about a delivery job the relay has just forgotten."""
        touched = self.engine.drain_touched() | set(ids)
        unwritten = []
        gone = []
        for step in self.engine.drain_transitions():
            delivery = self._deliveries.get(step.job_id)
            self.log('delivery_stage', delivery=step.job_id,
                     connector=delivery.connector if delivery else None,
                     printer=step.code[1], group=delivery.group if delivery else None,
                     user_key=delivery.sender_key if delivery else None,
                     state=step.state, stage=step.stage, code=step.error_code,
                     **self._codes_of_a_fault(step.state, step.stage, step.printer_codes))
        for delivery_id in sorted(touched):
            with self._lock:
                delivery = self._deliveries.get(delivery_id)
            if delivery is None:
                continue
            facts = self.engine.facts(delivery_id)
            if facts is None:
                continue
            written = self._write_moments(delivery, facts)
            if written == 'gone':
                gone.append(delivery_id)
                continue
            if written == 'failed':
                unwritten.append(delivery_id)
            self._note_quiet(delivery, facts)
            self._tell(delivery, facts)
        if strict and gone:
            raise RecordGone(f'the records of delivery jobs {", ".join(gone)} are gone')
        if strict and unwritten:
            raise StoreUnavailable(f'the moments of delivery jobs {", ".join(unwritten)} '
                                   'were not written')

    @staticmethod
    def _codes_of_a_fault(state, stage, codes):
        """`printer_codes` for a line that records a print waiting, stopping or failing (the
        printer's codes at its last report, empty when it set none); nothing for any other
        line."""
        if stage == 'waiting_for_person' or state in (dl.FAILED, dl.CANCELLED):
            return {'printer_codes': list(codes)}
        return {}

    def _note_quiet(self, delivery, facts):
        """A print gone quiet (its report marked stale: no word from the connector, or the
        printer's own report unchanged or out of reach) writes `delivery_quiet`, and its
        word coming back `delivery_heard_again`: the moment the page starts and stops
        saying "No news from the printer", readable from the log alone, a connector whose
        computer slept included."""
        report = facts['report'] or {}
        stale = bool(report.get('stale')) and not facts['final']
        if stale == delivery.quiet:
            return
        delivery.quiet = stale
        fields = dict(group=delivery.group, delivery=delivery.id, connector=delivery.connector,
                      user_key=delivery.sender_key, stage=report.get('stage'))
        if stale:
            self.log('delivery_quiet', stale_age_s=report.get('stale_age_s'), **fields)
        else:
            self.log('delivery_heard_again', **fields)

    def _ending(self, delivery, facts):
        state = facts['state']
        if state == dl.DONE:
            return 'done'
        if state == dl.CANCELLED:
            return 'cancelled'
        error = (facts['report'] or {}).get('error') or {}
        if error.get('code') == 'delivery.outcome_unknown':
            return 'stopped_following' if delivery.stopped_following_asked else 'given_up'
        return 'failed'

    def _write_moments(self, delivery, facts):
        """'written' (or nothing to write), 'failed' when the store did not take it, or
        'gone' when the record had gone (its listeners told None, the job forgotten)."""
        now = self.clock.now()
        outcome = 'written'

        def change(record):
            changed = False
            if facts['collected'] and record.get('collected_at') is None:
                record['collected_at'] = rec.stamp(now)
                changed = True
            if facts['start_sent'] and record.get('start_sent_at') is None:
                record['start_sent_at'] = rec.stamp(now)
                changed = True
            if delivery.printer_file is not None and record.get('printer_file') is None:
                record['printer_file'] = delivery.printer_file
                changed = True
            # The marks of what has been seen of the print, each left out when unset, so
            # that a restart loses none.
            for key in MARKS:
                if key in facts['marks'] and record.get(key) != facts['marks'][key]:
                    record[key] = facts['marks'][key]
                    changed = True
            if facts['final'] and record.get('ended') is None:
                record['ended'] = self._ending(delivery, facts)
                record['ended_at'] = rec.stamp(facts['finished_at'] or now)
                report = rec.copied(facts['report'])
                report.pop('sliced_file_kept', None)
                record['final_report'] = report
                if report.get('stopped_by') is not None:
                    # A stopped print: `ended` stays `cancelled`, which a relay of the
                    # previous deploy reads; who stopped it is beside it.
                    record['stopped_by'] = report['stopped_by']
                changed = True
            if not changed:
                return None
            record['sequence'] = facts['sequence']
            return record

        try:
            self._update(delivery, change)
        except RecordGone:
            return 'gone'
        except StoreUnavailable as error:
            self.log('record_write_failed', group=delivery.group, delivery=delivery.id,
                     error=str(error))
            outcome = 'failed'
        if facts['final'] and not delivery.ended_logged:
            delivery.ended_logged = True
            record = delivery.record
            sent = rec.seconds_of(record['sent_at'])
            start = rec.seconds_of(record.get('start_sent_at'))
            end = facts['finished_at'] or now
            self.log('delivery_ended', group=delivery.group, user_key=delivery.sender_key,
                     **via_of(record['sender']),
                     delivery=delivery.id, connector=delivery.connector,
                     printer=delivery.printer_id, slice=record['slice'],
                     ended=record.get('ended') or self._ending(delivery, facts),
                     stopped_by=((facts['report'] or {}).get('stopped_by') or {}).get('kind'),
                     code=((facts['report'] or {}).get('error') or {}).get('code'),
                     detail=((facts['report'] or {}).get('error') or {}).get('detail'),
                     **self._codes_of_a_fault(facts['state'], facts['stage'],
                                              facts['printer_codes']),
                     to_printer_s=None if start is None else int(round(start - sent)),
                     printed_s=None if start is None else int(round(end - start)),
                     size_bytes=record.get('size_bytes'))
            # Rule `delivery_job`: the last ending, once in this process; another relay
            # that wrote it first leaves its id in the record, which this write then keeps.
            self._delivery_ending(delivery, facts)
        return outcome

    def _tell(self, delivery, facts):
        report = facts['report']
        if report is None or report['sequence'] <= delivery.notified:
            return
        delivery.notified = report['sequence']
        with self._lock:
            subscriptions = list(self._subscriptions.get(delivery.id, ()))
        if not subscriptions:
            return
        if report['state'] in dl.FINAL:
            try:
                report = dict(report, sliced_file_kept=self._kept(delivery))
            except StoreUnavailable as error:
                # A final report goes out with `sliced_file_kept` or not at all: the stream
                # closes without it and the page asks again.
                self.log('listener_closed', delivery=delivery.id, error=str(error))
                report = None
        for subscription in subscriptions:
            subscription._give(rec.copied(report))

    def _unsubscribe(self, subscription):
        with self._lock:
            subs = self._subscriptions.get(subscription.delivery_id)
            if subs and subscription in subs:
                subs.remove(subscription)
                if not subs:
                    del self._subscriptions[subscription.delivery_id]

    # -- what the calls share ------------------------------------------------------------

    def _hit(self, name, asker, count):
        """None when the request is within its limit, else the whole seconds to wait."""
        key = _count_key(asker)
        retry = self.limiter.hit(name, key, Limit(count, 60.0))
        if retry is None:
            hits = getattr(self._counting, 'hits', None)
            if hits is not None:
                hits.append((name, key))
            return None
        return max(1, min(60, int(-(-retry // 1))))

    def _limited(self, call, asker, retry, message, detail):
        report = {'code': 'delivery.rate_limited', 'message': message,
                  'remedy': wait_sentence(retry), 'retryable': True,
                  'detail': f'{detail}; retry after {retry} s'}
        self.log(call, status=429, code='delivery.rate_limited', group=asker.group,
                 user_key=asker.user_key, user_name=asker.user_name, via=asker.via)
        return Answer(429, report, {'Retry-After': str(retry)})

    def _status_limited(self, call, asker):
        retry = self._hit('status', asker, self.settings.status_per_minute)
        if retry is None:
            return None
        return self._limited(call, asker, retry, 'Too many questions about the printer.',
                             f'{self.settings.status_per_minute} status requests from this '
                             'user in the last minute, the limit')

    def _changes_limited(self, call, asker):
        retry = self._hit('changes', asker, self.settings.changes_per_minute)
        if retry is None:
            return None
        return self._limited(call, asker, retry,
                             'Too many sends and other changes to the printer.',
                             f'{self.settings.changes_per_minute} sends, cancels, '
                             'stop-followings and unpairings from this user in the last '
                             'minute, the limit')

    def _refused(self, call, asker, status, report, **fields):
        """Every error a user is shown is logged with its code, the user key and name, the
        group and the delivery job when there is one."""
        self.log(call, status=status, code=report['code'], group=asker.group,
                 user_key=asker.user_key, user_name=asker.user_name, via=asker.via, **fields)
        return Answer(status, report)

    def _of_askers_group(self, asker, delivery_id):
        """A delivery job of the asker's current group, whoever sent it, or UnknownDelivery:
        a delivery job is its group's, and there are no permissions inside a group. Another
        group's is answered as one not known."""
        group = self._group(asker.group)
        delivery, known = self._held_delivery(group, delivery_id)
        if not known and isinstance(delivery_id, str) and DELIVERY_ID_RE.fullmatch(delivery_id):
            # Not held: the store is read before the answer that it is not known, for a send
            # made through another front server alive at the same time (a deploy).
            self._read_group_again(asker.group, group)
            delivery, known = self._held_delivery(group, delivery_id)
        if not known or delivery.group != asker.group:
            # The id as the page sent it, cut as the front server cuts it: whatever a page
            # sends, the line stays short.
            self.log('delivery_unknown', group=asker.group, user_key=asker.user_key,
                     delivery=delivery_id[:MAX_ID_CHARS] if isinstance(delivery_id, str)
                     else None)
            raise UnknownDelivery(delivery_id)
        return delivery

    def _held_delivery(self, group, delivery_id):
        with self._lock:
            delivery = self._deliveries.get(delivery_id) if isinstance(delivery_id, str) \
                else None
            return delivery, delivery is not None and delivery.id in group.deliveries

    def _of_group(self, group_id):
        group = self._group(group_id)
        with self._lock:
            return [self._deliveries[i] for i in group.deliveries if i in self._deliveries]

    def _live(self, group_id, printer_id=None):
        """The printer's delivery job that has not ended, or None (there is at most one); with
        no printer named, the group's latest."""
        live = [d for d in self._of_group(group_id) if d.ended is None
                and (printer_id is None or d.printer_id == printer_id)]
        for delivery in live:
            facts = self.engine.facts(delivery.id)
            if facts is not None and facts['final']:
                self._settle([delivery.id])
        live = [d for d in live if d.ended is None]
        return max(live, key=lambda d: d.record['sent_at']) if live else None

    def _kept(self, delivery):
        """`sliced_file_kept` of a final report, from the caller's reckoning."""
        same = [d for d in self._of_group(delivery.group)
                if d.record['slice'] == delivery.record['slice']]
        live = any(d.ended is None and d.id != delivery.id for d in same)
        ends = [rec.seconds_of(d.record['ended_at']) for d in same
                if d.record.get('ended_at')]
        facts = self.engine.facts(delivery.id)
        if delivery.record.get('ended_at') is None and facts and facts['finished_at']:
            ends.append(facts['finished_at'])
        return self.sliced_files.expiry(delivery.sender_key, delivery.record['slice'],
                                        print_live=live,
                                        last_print_ended_at=max(ends) if ends else None)

    def _report(self, delivery):
        """The delivery job's current progress report, final ones with
        `sliced_file_kept`."""
        if delivery.ended is None:
            report = self.engine.delivery_report(delivery.printer, delivery.id)
            self._settle([delivery.id])
        else:
            report = None
        if delivery.ended is not None:
            report = rec.copied(delivery.record['final_report'])
        if report is None:
            # The engine no longer holds it (its printer's day without word, between two
            # rounds): what the record knows.
            report = self._report_from_record(delivery)
        if report['state'] in dl.FINAL:
            report['sliced_file_kept'] = self._kept(delivery)
        return report

    def _report_from_record(self, delivery):
        record = delivery.record
        begun = pr.Seen.from_record(record).printing_begun(pr.NOTHING)
        stage = (('printing' if begun else 'preparing') if record.get('start_sent_at') else
                 'starting' if record.get('start_allowed_at') else 'waiting_for_connector')
        state = 'running' if record.get('collected_at') else 'queued'
        return {'job': delivery.id, 'state': state, 'stage': stage,
                'stage_label': dl.STAGE_LABELS[stage], 'elapsed_s': 0.0,
                'sequence': int(record.get('sequence') or 0), 'file': record['file']}

    def _delivery_object(self, delivery, asker, report=None):
        report = report if report is not None else self._report(delivery)
        return {'id': delivery.id, 'slice': delivery.record['slice'],
                'sent_at': delivery.record['sent_at'],
                'ended_at': delivery.record.get('ended_at'),
                'progress': self._shown_report(report, asker, delivery.id)}

    def _shown_report(self, report, asker, delivery_id):
        """A delivery job's progress report as this user is given it: `stopped_by` of a
        print stop from PenguinSlicer as `{"kind": "user", "name", "you"}`, `you` by user key
        (the record keeps the user key); while it goes on, the group's print stop that names
        it, and the sentence at the printer that offers Stop print when the connector can
        stop a print."""
        report = dict(report)
        stopped_by = report.get('stopped_by')
        if isinstance(stopped_by, dict) and stopped_by.get('kind') == 'user':
            report['stopped_by'] = {'kind': 'user', 'name': stopped_by.get('name'),
                                    'you': stopped_by.get('user_key') == asker.user_key,
                                    **via_of(stopped_by)}
        self._group(asker.group)
        with self._lock:
            delivery = self._deliveries.get(delivery_id)
        if report.get('state') in dl.FINAL:
            lapsed = (delivery.record.get('print_stop_after_removal')
                      if delivery is not None else None)
            if isinstance(lapsed, dict) and isinstance(lapsed.get('stop'), dict):
                report['print_stop'] = self._print_stop_shown(lapsed['stop'], asker,
                                                              removal=lapsed)
            return report
        printer_id = delivery.printer_id if delivery is not None else None
        record = self._printer_record(asker.group, printer_id) or {}
        stop = rec.copied(record.get('print_stop'))
        with self._lock:
            heard = self._heard.get((asker.group, record.get('connector')))
            can_stop = heard is not None and 'print_stop' in heard.abilities
        if self._names(stop, delivery_id):
            report['print_stop'] = self._print_stop_shown(stop, asker)
        if report.get('at_the_printer'):
            report['at_the_printer'] = at_the_printer(
                (report.get('printer_fault') or {}).get('code'), can_stop,
                mf.record_model(record))
        return report

    # -- the printer object --------------------------------------------------------------

    #: The printer object's fields of a printer that cannot be connected to
    #: (contracts/wizard-front-server.md, "A printer that cannot be connected to"), each null
    #: with `no_printer`.
    UNREACHABLE_FIELDS = ('id', 'serial_end', 'address', 'address_source', 'connector_os',
                          'paired', 'outage', 'followed', 'connection_change')

    def _printer_object(self, asker, group, printer_id=None, *, listed=False):
        """The printer object of one printer (`added`), or of none: the fields as built, then
        those of a printer that cannot be connected to (`_unreachable_fields`), from the same
        records. With `listed`, as `GET /api/printers` lists it (contracts/wizard-front-server.md,
        To be built): no `address`, and its printer connector, model, nozzles and revision."""
        paired = self._paired_view(asker.group, printer_id) if printer_id is not None else None
        printer = self._printer_object_as_built(asker, group, paired)
        printer.update(self._unreachable_fields(asker, group, paired, printer['state']))
        if printer['current'] is not None:
            current = printer['current']
            if current['at_the_printer'] is not None:
                current['at_the_printer'] = at_the_printer(
                    (current['printer_fault'] or {}).get('code'), current['stop_offered'],
                    mf.record_model(paired))
            printer['current']['pause_warning'] = self.warning_answers.for_page(
                asker, printer_id, paired['connector'], printer['current']['print']) \
                if printer['state'] == 'waiting_for_person' else None
        printer['last_ending'] = None
        printer['printer_notice'] = None
        if paired is not None:
            now = self.clock.now()
            # The record's last ending, the same for every user of the group, in every state
            # but no_printer; a record of before has none.
            printer['last_ending'] = en.for_page(paired.get('last_ending'), asker.user_key, now)
            notice = self._notice_step((asker.group, printer_id), now)
            if printer['state'] == 'free' and notice is not None:
                printer['printer_notice'] = notice.as_object()
        # The model's standing and the printer's warnings (model_families), the warnings from
        # the reading of its last report.
        reading = self.engine.printer_reading((asker.group, printer_id))[0] \
            if paired is not None else None
        printer.update(mf.printer_fields(paired, reading=reading))
        printer['camera'] = self.pictures.camera(asker.group, printer_id) \
            if paired is not None else None
        if listed:
            printer.pop('address', None)
            printer['outage'] = og.listed_outage(printer['outage'])
            printer['followed'] = og.listed_followed(printer['followed'])
            printer['printer_connector'] = {'id': paired['connector'],
                                            'name': paired.get('connector_name')}
            printer['kind'] = kinds.kind_of(paired)
            printer['model'] = paired.get('model')
            if printer['kind'] == kinds.PRUSA:
                with self._lock:
                    stated = self._stated.get((asker.group, printer_id), {}).get('stated_model')
                printer['stated_model'] = stated if stated != paired.get('model') else None
            printer['nozzles'] = rec.copied(paired.get('nozzles') or [])
            printer['revision'] = paired.get('revision')
        return printer

    def _printer_object_as_built(self, asker, group, paired):
        now = self.clock.now()
        empty = {'state': 'no_printer', 'name': None, 'pairing': None, 'silent_for_s': None,
                 'silent_at_least': None, 'current': None, 'last_print': None,
                 'connector': None, 'nozzle': None, 'filament_sources': None,
                 'for_plate': None}
        if paired is None:
            return empty
        connector = paired['connector']
        printer_id = paired['printer']
        key = (asker.group, printer_id)
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
            seen = copy.copy(self._seen.get(key))
            needs_restart = (asker.group, connector) in self._needs_restart
        can_stop = heard is not None and 'print_stop' in heard.abilities
        stop = paired.get('print_stop') if isinstance(paired.get('print_stop'), dict) else None
        live = self._live(asker.group, printer_id)
        # The one snapshot read here gives the state below: a sync that stores its snapshot
        # while this object is built must not give a state it was not read with.
        snapshot, _received = self.engine.printer_status(key)
        printer = dict(empty, name=paired.get('name') or prc.UNNAMED,
                       pairing='complete' if paired.get('token_collected_at')
                       else 'awaiting_connector',
                       last_print=self._last_print(asker, group, now, printer_id))
        printer['nozzle'] = rec.copied(paired.get('nozzle'))
        if heard is not None and heard.any_at is not None:
            printer['connector'] = {'code_of': heard.code_of, 'build_time': heard.build_time,
                                    'outdated': self._outdated(heard.abilities)}
        report = self._report(live) if live is not None else None
        if live is not None:
            printer['current'] = self._current_of_delivery(asker, live, report, can_stop, stop)
        if paired.get('token_collected_at') is None:
            printer['state'] = 'not_heard_from'
            printer['current'] = None
            return printer
        collected = rec.seconds_of(paired['token_collected_at'])
        since = max(collected, self._started_at if self._started_at is not None else collected)
        last_sync = heard.last_sync if heard is not None else None
        if last_sync is None:
            if now - since > self.settings.online_s:
                printer['state'] = 'offline'
                silent_since = rec.seconds_of(paired.get('silent_since'))
                if silent_since is not None:
                    printer['silent_for_s'] = int(now - silent_since)
                    printer['silent_at_least'] = False
                elif self._started_at is not None and since == self._started_at \
                        and self._started_at > collected:
                    printer['silent_for_s'] = int(now - self._started_at)
                    printer['silent_at_least'] = True
                else:
                    printer['silent_for_s'] = int(now - since)
                    printer['silent_at_least'] = False
            else:
                printer['state'] = 'not_heard_from'
            return printer
        if now - last_sync > self.settings.online_s:
            printer['state'] = 'offline'
            printer['silent_for_s'] = int(now - last_sync)
            printer['silent_at_least'] = False
            return printer
        if needs_restart:
            # Its connector synced without `several_printers`: offline, with the case
            # `connector_needs_restart` (`_unreachable_fields`).
            printer['state'] = 'offline'
            return printer
        if not kinds.can_serve(heard.abilities, paired):
            # A Prusa whose connector was put back to an earlier program: offline, with the
            # case `connector_lacks_kind`.
            printer['state'] = 'offline'
            return printer
        if not snapshot:
            printer['state'] = 'not_heard_from'
            return printer
        watching = seen.watching if seen is not None else None
        reading, seen = self.engine.printer_reading(key)
        if reading is not None:
            printer['nozzle'] = plate_fit.nozzle_object(reading.nozzle)
            printer['filament_sources'] = plate_fit.source_objects(
                reading.sources, can_choose='filament_sources' in heard.abilities)
        if live is not None:
            stage = report['stage'] if report['state'] not in dl.FINAL else 'printing'
            printer['state'] = STAGE_STATES.get(stage, 'sending')
            return printer
        main = snapshot.get('state')
        if main == 'unreachable':
            printer['state'] = 'unreachable'
        elif main in ('running', 'paused'):
            current = self._current_at_the_printer(
                snapshot, reading, seen, watching['id'] if watching else None, can_stop,
                stop, asker)
            if current['at_the_printer'] is not None:           # waiting for a person
                printer['state'] = 'waiting_for_person'
            elif reading is not None and seen is not None and not seen.printing_begun(reading):
                printer['state'] = 'preparing'
            else:
                printer['state'] = 'printing'
            printer['current'] = current
        elif main in FREE_STATES:
            # No print going: the printer is free, whatever its main state (IDLE, FINISH or
            # FAILED) and whatever its last print did. How that print ended is the last
            # ending; a serious message standing on its screen is the printer notice. Seen:
            # FAILED stood about 18 h 44 min after a print stopped from the page, and the
            # printer took the next print straight from it.
            printer['state'] = 'free'
        else:
            printer['state'] = 'not_understood'
        return printer

    @staticmethod
    def _outdated(listed):
        """Out of date: the relay lists an ability the connector did not, a Prusa's aside, which
        a connector with no Prusa does without. Its code id decides
        nothing."""
        return not set(abilities.RELAYS) - {kinds.ABILITY, kinds.MODELS_ABILITY} <= listed

    @staticmethod
    def _figure(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return value

    def _current_of_delivery(self, asker, delivery, report, can_stop=False, stop=None):
        record = delivery.record
        you = delivery.sender_key == asker.user_key
        waiting = report.get('stage') == 'waiting_for_person'
        stale = bool(report.get('stale'))
        stages = report.get('printer_stages_seen')
        # Stop print once the start was allowed, to a connector that can stop a print.
        allowed = record.get('start_allowed_at') is not None or bool(
            (self.engine.facts(delivery.id) or {}).get('gate_passed'))
        offered = bool(can_stop and allowed and report.get('state') not in dl.FINAL)
        return {
            'from_penguinslicer': True,
            'sender': {'name': record['sender'].get('name'), 'you': you,
                       **via_of(record['sender'])},
            'description': record.get('description'),
            'delivery': delivery.id,
            'sent_at': record['sent_at'],
            'print': delivery.id,
            'stop_offered': offered,
            'print_stop': self._print_stop_shown(stop, asker)
            if self._names(stop, delivery.id) else None,
            'percent': self._figure(report.get('percent')),
            'sent_percent': self._sent_percent(report),
            'layer': self._figure(report.get('layer')),
            'total_layers': self._figure(report.get('total_layers')),
            'remaining_min': self._figure(report.get('remaining_min')),
            'printer_stages_seen': list(stages) if isinstance(stages, list) else [],
            'printer_fault': report.get('printer_fault') if waiting else None,
            'at_the_printer': errors.AT_THE_PRINTER if waiting else None,
            'stale': stale,
            'stale_age_s': int(report['stale_age_s']) if stale and 'stale_age_s' in report
            else None,
        }

    @classmethod
    def _sent_percent(cls, report):
        """`current.sent_percent`: the share of the sliced file the connector has uploaded to
        the printer, in whole percent rounded down, from the bytes its report names while
        it uploads; None before the upload begins and after it (the contract's printer
        object). Nothing is estimated: no bytes, no figure."""
        if report.get('state') in dl.FINAL or report.get('stage') != 'uploading':
            return None
        sent, total = cls._figure(report.get('bytes_sent')), cls._figure(report.get('bytes_total'))
        if sent is None or not total or total < 0:
            return None
        return int(max(0, min(100, sent * 100 // total)))

    def _current_at_the_printer(self, snapshot, reading, seen, watch=None, can_stop=False,
                                stop=None, asker=None):
        """`current` for a print not sent from PenguinSlicer: from the relay's reading of the
        printer's report and its marks of the print (`seen`); for a connector that passes on
        no report, its figures as it reports them, no stages, and its error as a code
        alone. The name the printer gives the print is never in it. `watch` is the id of the
        connector's watch of it, the id a print stop names, or None."""
        offered = bool(can_stop and watch is not None)
        shown = None
        if watch is not None and isinstance(stop, dict) and (
                stop.get('print') == watch or stop.get('watch') == watch):
            shown = self._print_stop_shown(stop, asker)
        if reading is not None:
            given = seen is not None and seen.figures_given
            waiting = snapshot.get('state') == 'paused' or reading.waiting
            fault = reading.fault
            figures = {
                'percent': reading.percent if given else None,
                'layer': reading.layer if given else None,
                'total_layers': reading.total_layers if given else None,
                'remaining_min': reading.remaining_min if given else None,
            }
            stages = list(seen.stages) if seen is not None else []
        else:
            waiting = snapshot.get('state') == 'paused'
            fault = pr.fault_from_text(snapshot.get('error'))
            figures = {
                'percent': self._figure(snapshot.get('percent')),
                'layer': self._figure(snapshot.get('layer')),
                'total_layers': self._figure(snapshot.get('layers')) or None,
                'remaining_min': self._figure(snapshot.get('remaining_min')),
            }
            stages = []
        return {
            'from_penguinslicer': False, 'sender': None, 'description': None,
            'delivery': None, 'sent_at': None,
            'print': watch, 'stop_offered': offered, 'print_stop': shown,
            'percent': figures['percent'],
            'sent_percent': None,
            'layer': figures['layer'],
            'total_layers': figures['total_layers'],
            'remaining_min': figures['remaining_min'],
            'printer_stages_seen': stages,
            'printer_fault': fault.as_object() if waiting and fault else None,
            'at_the_printer': errors.AT_THE_PRINTER if waiting else None,
            'stale': False, 'stale_age_s': None,
        }

    # -- the print stop ----------------------------------------------------------------------

    @staticmethod
    def _names(stop, delivery_id):
        """Does the group's print stop name this delivery job?"""
        return (isinstance(stop, dict) and delivery_id is not None
                and (stop.get('print') == delivery_id or stop.get('job') == delivery_id))

    def _print_stop_shown(self, stop, asker, removal=None):
        """The page's `print_stop`: its state, who asked (`you` by user key), when, and with
        `lapsed` or `not_stopped` the error report that says why it did not stop the print.
        `removal`: the removal of its printer that lapsed it before the connector took it
        (`{"remover", "name", "connector", "printer", "removed_at"}`), then
        `delivery.stop_after_removal`."""
        asked_by = stop.get('asked_by') or {}
        state = stop.get('state')
        what = (f'delivery job {stop["job"]}' if stop.get('job')
                else f'the print watched as {stop.get("watch")}')
        error = None
        if state == 'lapsed' and removal is not None:
            remover = removal.get('remover')
            error = errors.report_for_code(
                'delivery.stop_after_removal', remover=remover,
                name=removal.get('name') if remover else None,
                detail=f'print stop {stop.get("id")} of {what} was not taken by connector '
                       f'{removal.get("connector")} before printer {removal.get("printer")} '
                       f'was removed at {removal.get("removed_at")}')
        elif state == 'lapsed':
            given = (f'was given at {stop["given_at"]}' if stop.get('given_at')
                     else 'was never given to the connector')
            error = errors.report_for_code(
                'delivery.print_stop_lapsed',
                detail=f'print stop {stop.get("id")} of {what} asked at {stop.get("asked_at")} '
                       f'{given} and was not sent to the printer within '
                       f'{self.settings.print_stop_lapse_s:g} s')
        elif state == 'not_stopped' and isinstance(stop.get('refused'), dict):
            refused = stop['refused']
            error = errors.report_for_code(
                'delivery.printer_refused_stop',
                detail=f'print stop {stop.get("id")} of {what} was sent to the printer at '
                       f'{stop.get("sent_at")}; the printer answered {refused.get("result")!r} '
                       f'with the reason {refused.get("reason")!r}')
        elif state == 'not_stopped':
            error = errors.report_for_code(
                'delivery.printer_did_not_stop',
                detail=f'print stop {stop.get("id")} of {what} was sent to the printer at '
                       f'{stop.get("sent_at")}; the printer still showed the print '
                       f'{self.settings.printer_not_stopped_s:g} s later')
        return {'state': state,
                'by': {'name': asked_by.get('name'),
                       'you': asker is not None
                       and asked_by.get('user_key') == asker.user_key, **via_of(asked_by)},
                'asked_at': stop.get('asked_at'), 'error': error}

    def _stop_line(self, event, group_id, connector, stop, **fields):
        asked_by = stop.get('asked_by') or {}
        self.log(event, group=group_id, connector=connector, print_stop=stop.get('id'),
                 print=stop.get('print'), delivery=stop.get('job'), watch=stop.get('watch'),
                 user_key=asked_by.get('user_key'), user_name=asked_by.get('name'), **fields)

    def _print_stop_verdict(self, group_id, printer_id, stop, now):
        """What is due to a printer's print stop now: None, `('drop', why, stopped)` when its
        print has ended (`stopped`: after the connector sent it, so the print was stopped
        from here), `('lapsed',)` or `('not_stopped',)`."""
        state = stop.get('state')
        job = stop.get('job')
        ended, going = None, False
        if job is not None:
            with self._lock:
                delivery = self._deliveries.get(job)
            if delivery is None or delivery.group != group_id:
                ended = 'ended'
            else:
                if delivery.ended is None:
                    facts = self.engine.facts(job)
                    if facts is not None and facts['final']:
                        self._settle([job])
                if delivery.ended is not None:
                    ended = 'finished' if delivery.ended == 'done' else 'ended'
                going = ended is None
        else:
            snapshot, _received = self.engine.printer_status((group_id, printer_id))
            main = (snapshot or {}).get('state')
            if main in ('running', 'paused'):
                going = True
            elif main == 'finished':
                ended = 'finished'
            elif main in ('idle', 'error'):
                ended = 'ended'
        if ended == 'finished':
            return ('drop', 'the print finished first', False)
        if ended == 'ended':
            return ('drop', 'the print ended', state == 'sent')
        asked = rec.seconds_of(stop.get('asked_at'))
        sent = rec.seconds_of(stop.get('sent_at'))
        if state in ('asked', 'given') and asked is not None \
                and now - asked >= self.settings.print_stop_lapse_s:
            return ('lapsed',)
        if state == 'sent' and going and sent is not None \
                and now - sent >= self.settings.printer_not_stopped_s:
            return ('not_stopped',)
        return None

    def _print_stop_step(self, group_id, printer_id):
        """Apply what is due to a printer's print stop (its print ended, its minute, its
        thirty seconds), write it and its line, and return the print stop as it stands
        after, or None. A store that refuses the write is a `record_write_failed` line, and
        the next sync, round or status request applies it again."""
        self._group(group_id)
        record = self._printer_record(group_id, printer_id) or {}
        stop = rec.copied(record.get('print_stop'))
        connector = record.get('connector')
        if not isinstance(stop, dict) or record.get('state') != 'added':
            return None
        verdict = self._print_stop_verdict(group_id, printer_id, stop, self.clock.now())
        if verdict is None:
            self._withdraw_if_not_stopped(stop)
            return stop
        made = []

        def change(record):
            made.clear()
            current = record.get('print_stop')
            if not isinstance(current, dict) or (current.get('id'), current.get('state')) != (
                    stop.get('id'), stop.get('state')):
                return None
            if verdict[0] == 'drop':
                record['print_stop'] = None
            else:
                current['state'] = verdict[0]
            made.append(True)
            return record

        try:
            written = self._update_printer(group_id, printer_id, change)
        except _Abort:
            return None
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what=f'print stop {verdict[0]}', error=str(error))
            return stop
        if made:
            if verdict[0] == 'drop':
                if verdict[2]:
                    with self._lock:
                        self._stopped_here[(group_id, printer_id)] = _stop_user(stop)
                self._stop_line('print_stop_dropped', group_id, connector, stop,
                                why=verdict[1], state=stop.get('state'), printer=printer_id)
            else:
                self._stop_line(f'print_stop_{verdict[0]}', group_id, connector, stop,
                                printer=printer_id)
        self._withdraw_if_not_stopped(written.get('print_stop'))
        return written.get('print_stop')

    def _withdraw_if_not_stopped(self, stop):
        """A print stop the printer did not obey no longer decides how its print ends: the
        engine forgets who it was sent for, so that a later failure keeps its fault and a
        stop at the printer's screen is the printer's (the ordinary rule). Idempotent, and
        applied wherever the record is read as `not_stopped`, so that every front server
        process sharing the store forgets it."""
        if isinstance(stop, dict) and stop.get('state') == 'not_stopped' and stop.get('job'):
            self.engine.print_stop_withdrawn(stop['job'])

    def print_stop_heard(self, printer, body):
        """A sync's word on the print stop, read before its snapshot so that a print stop
        sent is known before an end in the same report: the print the connector watches, and
        the print stops it says it sent (`print_stops_sent`). An id named again changes
        nothing. A store that refuses the write is a line, and the next sync names it
        again; the delivery job learns it at once either way."""
        watching = read_watching(body.get('watching'))
        with self._lock:
            heard = self._seen.setdefault(printer, _Heard())
            heard.watching = watching
            if body.get('state') in ('running', 'paused'):
                self._stopped_here.pop(printer, None)
        sent = read_sent_ids(body.get('print_stops_sent'))
        group_id, printer_id = printer
        try:
            self._group(group_id)
        except StoreUnavailable:
            if sent:
                raise                              # as before: the sync's word is not lost
            return
        paired = self._printer_record(group_id, printer_id) or {}
        connector = paired.get('connector')
        stop = rec.copied(paired.get('print_stop'))
        # Before this report's end is read: a print stop another process found not obeyed.
        self._withdraw_if_not_stopped(stop)
        if not sent:
            return
        if (not isinstance(stop, dict) or paired.get('state') != 'added'
                or stop.get('id') not in sent
                or stop.get('state') not in ('asked', 'given', 'lapsed')):
            return
        now = self.clock.now()
        made = []

        def change(record):
            made.clear()
            current = record.get('print_stop')
            if (record.get('connector') != connector or not isinstance(current, dict)
                    or current.get('id') != stop['id']
                    or current.get('state') not in ('asked', 'given', 'lapsed')):
                return None
            current['state'] = 'sent'
            current['sent_at'] = rec.stamp(now)
            made.append(True)
            return record

        try:
            self._update_printer(group_id, printer_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what='print stop sent', error=str(error))
        if stop.get('job'):
            self.engine.print_stop_sent(stop['job'], _stop_user(stop))
        if made:
            self._stop_line('print_stop_sent', group_id, connector, stop, printer=printer_id)

    def print_stop_answered(self, printer, body):
        """A sync's `print_stop_answers`: the printer's answers to a stop, heard by the
        connector after it sent the stop message of the print stop they name. Read after
        `print_stop_heard`, so that a print stop sent and answered in one sync is known sent.
        The first answer to this connector's own message (answers_our_stop) decides: a
        `result` other than `SUCCESS` ends the print stop at once as not stopped, refused by
        the printer, with the printer's `reason` kept (`print_stop_refused`); a `SUCCESS` is
        a line (`print_stop_accepted`), and the print's end decides the rest. Each once: a
        repeat of the answer at a later sync changes nothing."""
        read = read_stop_answers(body.get('print_stop_answers'))
        if read is None:
            return
        stop_id, sequence, answers = read
        group_id, printer_id = printer
        kind = kinds.kind_of(self._printer_record(group_id, printer_id))
        ours = next((a for a in answers if answers_our_stop(a, sequence, kind)), None)
        if ours is None:
            return
        connector = self._connector_of(printer)
        refused = ours['result'] != 'SUCCESS'
        now = self.clock.now()
        made = []

        def change(record):
            made.clear()
            current = record.get('print_stop')
            if (record.get('connector') != connector or not isinstance(current, dict)
                    or current.get('id') != stop_id
                    or current.get('state') not in ('asked', 'given', 'sent', 'lapsed')):
                return None
            if refused and current.get('accepted_at') is not None:
                # The printer took the stop already: a refusal read later (its success
                # left the connector's last five answers) changes nothing.
                return None
            if refused:
                current['state'] = 'not_stopped'
                current['refused'] = {'result': ours['result'],
                                      'reason': ours.get('reason'),
                                      'at': rec.stamp(now)}
            elif current.get('accepted_at') is None:
                current['accepted_at'] = rec.stamp(now)
            else:
                return None
            made.append(rec.copied(current))
            return record

        try:
            written = self._update_printer(group_id, printer_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            # The connector names the answers again at the next sync.
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what='print stop answered', error=str(error))
            return
        if not made:
            return
        if refused:
            self._stop_line('print_stop_refused', group_id, connector, made[0],
                            result=ours['result'], reason=ours.get('reason'),
                            printer=printer_id)
            self._withdraw_if_not_stopped(written.get('print_stop'))
        else:
            self._stop_line('print_stop_accepted', group_id, connector, made[0],
                            result=ours['result'], reason=ours.get('reason'),
                            printer=printer_id)

    def print_stop_for_sync(self, printer, can_stop):
        """The print stop to give this printer in the sync answer's `print_stops`, or None:
        its print stop while it is asked, given or sent, to a connector that lists
        `print_stop`, and never while the connector watches a print other than the one the
        print stop names. The first giving is written (`given`, `given_at`) and is a line."""
        group_id, printer_id = printer
        stop = self._print_stop_step(group_id, printer_id)
        if not isinstance(stop, dict) or stop.get('state') not in LIVE_STOP or not can_stop:
            return None
        self._group(group_id)
        paired = self._printer_record(group_id, printer_id) or {}
        connector = paired.get('connector')
        with self._lock:
            heard = self._seen.get(printer)
            watching = heard.watching if heard is not None else None
        if paired.get('state') != 'added':
            return None
        if (stop.get('watch') is not None and watching is not None
                and watching['id'] != stop['watch']):
            return None
        if stop.get('state') == 'asked':
            now = self.clock.now()
            made = []

            def change(record):
                made.clear()
                current = record.get('print_stop')
                if not isinstance(current, dict) or current.get('id') != stop['id'] \
                        or current.get('state') != 'asked':
                    return None
                current['state'] = 'given'
                current['given_at'] = current.get('given_at') or rec.stamp(now)
                made.append(True)
                return record

            try:
                self._update_printer(group_id, printer_id, change)
            except _Abort:
                return None
            except StoreUnavailable as error:
                # Given all the same: the connector acts on it once, and the next sync
                # writes the giving.
                self.log('record_write_failed', group=group_id, connector=connector,
                         printer=printer_id, what='print stop given', error=str(error))
            if made:
                self._stop_line('print_stop_given', group_id, connector, stop,
                                printer=printer_id)
        return {'id': stop['id'], 'printer': printer_id, 'watch': stop.get('watch'),
                'job': stop.get('job')}

    def _ended_within_keep(self, deliveries, now):
        ended = [d for d in deliveries if d.ended is not None
                 and now - rec.seconds_of(d.record['ended_at']) <= self.settings.record_keep_s]
        return max(ended, key=lambda d: d.record['ended_at']) if ended else None

    def _under_pairing(self, group, deliveries, printer_id=None):
        """The delivery jobs sent to a printer that is `added` now (to `printer_id` when it is
        named); none for a printer removed. A printer's id is its addition's, so a last print
        belongs to the printer it was sent to: a page never shows a removed printer's
        (contracts/wizard-front-server.md, `last_print`)."""
        with self._lock:
            added = {pid for pid, record in group.printers.items()
                     if record.get('state') == 'added'}
        return [d for d in deliveries if d.printer_id in added
                and (printer_id is None or d.printer_id == printer_id)]

    def _last_print(self, asker, group, now, printer_id=None):
        delivery = self._ended_within_keep(
            self._under_pairing(group, self._of_group(asker.group), printer_id), now)
        if delivery is None:
            return None
        record = delivery.record
        final = record.get('final_report') or {}
        you = delivery.sender_key == asker.user_key
        stopped_by = self._stopped_by(asker, record)
        ended = 'stopped' if stopped_by is not None else record['ended']
        return {
            'sender': {'name': record['sender'].get('name'), 'you': you,
                       **via_of(record['sender'])},
            'description': record.get('description'),
            'delivery': delivery.id,
            'sent_at': record['sent_at'],
            'ended_at': record['ended_at'],
            'ended': ended,
            'stopped_by': stopped_by,
            'error': final.get('error') if ended not in ('done', 'cancelled', 'stopped')
            else None,
            # A cancelling code is the sign of a stop, not a fault.
            'printer_fault': final.get('printer_fault') if ended != 'stopped' else None,
            'layer': self._figure(final.get('layer')),
            'total_layers': self._figure(final.get('total_layers')),
        }

    @staticmethod
    def _stopped_by(asker, record):
        """`last_print.stopped_by` of a stopped print's record (`ended` `cancelled` with
        `stopped_by`), else None: `{"kind": "printer"}`, or for a print stop from
        PenguinSlicer `{"kind": "user", "name", "you"}`, `you` by user key."""
        stopped_by = record.get('stopped_by')
        if record.get('ended') != 'cancelled' or not isinstance(stopped_by, dict):
            return None
        if stopped_by.get('kind') == 'user':
            return {'kind': 'user', 'name': stopped_by.get('name'),
                    'you': stopped_by.get('user_key') == asker.user_key, **via_of(stopped_by)}
        if stopped_by.get('kind') == 'printer':
            return {'kind': 'printer'}
        return None

    # -- the last print's ending and the printer notice (README-details.md) ----------------

    def _write_ending(self, printer, ending, reading):
        """Write `ending` into the printer record (`(group, printer id)`) when it takes the
        place of the one the record holds (endings.replaces), by a conditional write, and its
        `printer_ending` line once, by the process that wrote it. A record not `added` takes
        nothing. A store that refuses it is a `record_write_failed` line, and the next round
        writes it again. True when this process wrote it."""
        group_id, printer_id = printer
        connector = self._connector_of(printer)
        made = []

        def change(record):
            made.clear()
            if record.get('state') != 'added' \
                    or not en.replaces(record.get('last_ending'), ending, self.clock.now()):
                return None
            record['last_ending'] = dict(ending)
            made.append(True)
            return record

        try:
            self._update_printer(group_id, printer_id, change)
        except _Abort:
            return False
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what='last_ending', error=str(error))
            with self._lock:
                self._endings_due[printer] = (connector, ending, reading)
            return False
        with self._lock:
            due = self._endings_due.get(printer)
            if due is not None and due[1] is ending:
                del self._endings_due[printer]
        if made:
            fields = en.log_fields(
                group_id, connector, ending, reading.given if reading is not None else None,
                reading.health if reading is not None else ())
            self.log_fields('printer_ending', dict(fields, printer=printer_id))
        return bool(made)

    def _write_endings_due(self):
        """A round writes again each last ending the store refused."""
        with self._lock:
            due = list(self._endings_due.items())
        for printer, (_connector, ending, reading) in due:
            with self._lock:
                if self._endings_due.get(printer, (None, None))[1] is not ending:
                    continue
                del self._endings_due[printer]
            self._write_ending(printer, ending, reading)

    def _under_current_pairing(self, delivery):
        """Is the delivery job's printer `added` now (a removed printer takes no ending)?"""
        record = self._printer_record(delivery.group, delivery.printer_id)
        return record is not None and record.get('state') == 'added'

    def _delivery_ending(self, delivery, facts):
        """Rule `delivery_job`: a delivery job of the pairing that holds now ended; its ending
        is written when it was a print (endings.from_delivery)."""
        record = delivery.record
        ended = record.get('ended') or self._ending(delivery, facts)
        final = record.get('final_report') or facts['report']
        if record.get('stopped_by') is None and isinstance((final or {}).get('stopped_by'), dict):
            record = dict(record, stopped_by=final['stopped_by'])
        if record.get('start_sent_at') is None and facts['start_sent']:
            record = dict(record, start_sent_at=rec.stamp(self.clock.now()))
        ending = en.from_delivery(record, ended, final, end_read_at=facts.get('end_read_at'),
                                  going_at=facts.get('going_at'),
                                  finished_at=facts['finished_at'] or self.clock.now())
        if ending is None or not self._under_current_pairing(delivery):
            return
        reading, _seen = self.engine.printer_reading(delivery.printer)
        self._write_ending(delivery.printer, ending, reading)

    def _print_name(self, snapshot, reading):
        """The name the printer gives the print going: the connector's file or job name, else
        the printer's report's."""
        named = snapshot.get('file') or snapshot.get('job_name')
        if isinstance(named, str) and named:
            return named[:pr.MAX_NAME_CHARS]
        return reading.name if reading is not None else None

    def _jobs_named(self, group_id, name):
        """The group's delivery jobs whose id the print's name carries."""
        if not isinstance(name, str):
            return []
        with self._lock:
            return [self._deliveries[i] for i in set(DELIVERY_ID_RE.findall(name))
                    if i in self._deliveries and self._deliveries[i].group == group_id]

    def printer_seen(self, printer, snapshot, reading):
        """A sync's snapshot, after the engine took it: the print going at the printer noted,
        an end of a print seen at the printer read (rule `seen_at_printer`), the printer's
        word alone (rule `printer_word`), and the printer notice's stretches. A store that
        fails is a line; the next sync or round tries again."""
        if not isinstance(snapshot, dict):
            return
        now = self.clock.now()
        state = snapshot.get('state')
        group_id, printer_id = printer
        try:
            if state in ('running', 'paused'):
                self._going_seen(printer, snapshot, reading, now)
            elif state in FREE_STATES:
                with self._lock:
                    heard = self._seen.setdefault(printer, _Heard())
                    going = heard.going
                    if going is not None and not going['at_printer']:
                        heard.going = None          # a delivery job's: rule 1 reads its end
                    elif going is not None and heard.end_held is None:
                        heard.end_held = {'first_at': now, 'going': going, 'fault': None,
                                          'stopped_by': None}
                        heard.going = None
                if heard.end_held is not None:
                    self._end_at_printer(printer, snapshot, reading, now)
                elif state == 'error':
                    self._printer_word(printer, snapshot, reading)
        except StoreUnavailable as error:
            self.log('records_unread', group=group_id, connector=self._connector_of(printer),
                     printer=printer_id, error=str(error),
                     why='reading the last ending; the next sync tries again')
        if state in ('running', 'paused'):
            self._notice_step(printer, now, stand={})
        elif state in FREE_STATES and reading is not None:
            self._notice_step(printer, now, stand={
                fault.key: fault for fault in reading.health
                if fault.level in pr.SERIOUS_LEVELS})

    def _going_seen(self, printer, snapshot, reading, now):
        """A print going: the delivery job's when a live one of the group is named by it,
        else one at the printer, whose ending's id is fixed when it is first seen."""
        group_id, printer_id = printer
        name = self._print_name(snapshot, reading)
        at_printer = not any(d.ended is None for d in self._jobs_named(group_id, name))
        _reading, seen = self.engine.printer_reading(printer)
        given = seen is not None and seen.figures_given and reading is not None
        with self._lock:
            heard = self._seen.setdefault(printer, _Heard())
            going = heard.going
            heard.end_held = None
        if going is None or going['name'] != name or going['at_printer'] != at_printer:
            self._group(group_id)
            paired = self._printer_record(group_id, printer_id) or {}
            previous = en.readable(paired.get('last_ending'))
            going = {'name': name, 'at_printer': at_printer,
                     'id': en.new_id(group_id, printer_id, paired.get('added_at'), name,
                                     previous['id'] if previous else None),
                     'layer': None, 'total_layers': None}
        going = dict(going, at=now)
        if given:
            going['layer'], going['total_layers'] = reading.layer, reading.total_layers
        with self._lock:
            heard.going = going

    def _stop_user_for(self, printer):
        """The user of a print stop sent for the print going at the printer, held in the
        printer record or in memory once dropped, or None."""
        stop = (self._printer_record(*printer) or {}).get('print_stop')
        with self._lock:
            heard = self._seen.get(printer)
            watching = heard.watching if heard is not None else None
            kept = self._stopped_here.get(printer)
        if (isinstance(stop, dict) and stop.get('state') == 'sent' and watching is not None
                and watching['id'] in (stop.get('watch'), stop.get('print'))):
            return _stop_user(stop)
        return kept

    def _end_at_printer(self, printer, snapshot, reading, now):
        """Rule `seen_at_printer`: a print seen going at the printer, shown ended, read by a
        delivery job's rules. FINISH is `done`; a print stop sent for it, or a cancelling code
        (in `print_error`, then `fail_reason`), is `stopped`; FAILED with neither is held for
        `end_settle_s` from when it was first shown, then `failed` with the fault that says
        most. A printer back at IDLE with neither ends nothing (believed: not seen)."""
        group_id, _printer_id = printer
        state = snapshot.get('state') if snapshot is not None else None
        with self._lock:
            heard = self._seen.get(printer)
            held = heard.end_held if heard is not None else None
        if held is None:
            return
        if reading is not None:
            fault = reading.end_fault or reading.fault
        else:
            fault = pr.fault_from_text((snapshot or {}).get('error'))
        stopper = held['stopped_by'] or self._stop_user_for(printer)
        if stopper is not None:
            held['stopped_by'] = stopper
        if dl._says_more(fault, held['fault']):
            held['fault'] = fault
        going = held['going']
        ended, stopped_by = None, None
        if state == 'finished':
            ended = 'done'
        elif stopper is not None:
            ended, stopped_by = 'stopped', stopper
        elif dl.is_stop_sign(fault):
            ended, stopped_by = 'stopped', {'kind': 'printer'}
        elif state == 'error' and now - held['first_at'] >= self.settings.end_settle_s:
            ended = 'failed'
        elif state == 'idle' and now - held['first_at'] >= self.settings.end_settle_s:
            with self._lock:
                if heard.end_held is held:
                    heard.end_held = None
            return
        if ended is None:
            return
        with self._lock:
            if heard.end_held is not held:
                return
            heard.end_held = None
        job = next((d.record for d in self._jobs_named(group_id, going['name'])
                    if d.ended in ('stopped_following', 'given_up')), None)
        layer, total = going['layer'], going['total_layers']
        if ended == 'done' and reading is not None and reading.layer is not None:
            layer, total = reading.layer, reading.total_layers or total
        ending = en.seen_at_printer(
            going['id'], ended, stopped_by=stopped_by,
            fault=held['fault'].as_object() if held['fault'] is not None else None,
            layer=layer, total_layers=total, ended_at=held['first_at'],
            ended_after=going['at'], job=job)
        if reading is None:
            reading, _seen = self.engine.printer_reading(printer)
        self._write_ending(printer, ending, reading)

    def _printer_word(self, printer, snapshot, reading):
        """Rule `printer_word`: the printer reports FAILED with no delivery job going and no
        print of its own seen ending; written when the record knows no ending, or one the
        printer contradicts."""
        group_id, printer_id = printer
        if self._live(group_id, printer_id) is not None:
            return
        if reading is not None and reading.own_figures and reading.end_fault is None:
            return              # PrusaLink's ERROR names a fault of the printer, not of a print
        if reading is not None:
            fault = reading.end_fault
        else:
            fault = pr.fault_from_text((snapshot or {}).get('error'))
            fault = fault if fault is not None and fault.kind == 'print_error' else None
        if dl.is_stop_sign(fault):
            ending = en.printer_word('stopped', None)
        else:
            ending = en.printer_word('failed', fault.as_object() if fault is not None else None)
        current = (self._printer_record(group_id, printer_id) or {}).get('last_ending')
        if en.replaces(current, ending, self.clock.now()):
            self._write_ending(printer, ending, reading)

    def _notice_step(self, printer, now, stand=None):
        """The printer notice of this printer now, a Fault or None, and its lines: with
        `stand` (key -> Fault, the health reports of level 1 or 2 a sync's report holds, `{}`
        while a print goes), each stretch begun, kept or ended; then each report that has stood
        `printer_notice_after_s` comes (`printer_notice` `came`), and each gone goes (`went`).
        The most serious is the notice: the lowest level, the first read of equals."""
        group_id, printer_id = printer
        lines = []
        with self._lock:
            heard = self._seen.get(printer)
            if heard is None:
                return None
            if stand is not None:
                for key in list(heard.standing):
                    if key not in stand:
                        first, fault = heard.standing.pop(key)
                        if key in heard.notices_came:
                            heard.notices_came.discard(key)
                            lines.append(('went', fault, now - first))
                for key, fault in stand.items():
                    heard.standing.setdefault(key, (now, fault))
            shown = []
            for key, (first, fault) in heard.standing.items():
                if now - first < self.settings.printer_notice_after_s:
                    continue
                shown.append((fault.level, first, fault))
                if key not in heard.notices_came:
                    heard.notices_came.add(key)
                    lines.append(('came', fault, now - first))
        for notice, fault, stood in lines:
            self.log('printer_notice', group=group_id, connector=self._connector_of(printer),
                     printer=printer_id, notice=notice, code=fault.code_shown,
                     level=fault.level, stood_s=int(stood))
        if not shown:
            return None
        return min(shown, key=lambda item: (item[0], item[1]))[2]

    def _ending_round(self):
        """A round's work for the last ending and the notice: each held end of a print at
        the printer whose wait is over decided on the last reading, each notice's 30 seconds
        counted, each ending the store refused written again."""
        now = self.clock.now()
        with self._lock:
            printers = list(self._seen)
        for printer in printers:
            with self._lock:
                held = self._seen[printer].end_held
            if held is not None:
                snapshot, _received = self.engine.printer_status(printer)
                reading, _seen = self.engine.printer_reading(printer)
                try:
                    self._end_at_printer(printer, snapshot, reading, now)
                except StoreUnavailable as error:
                    self.log('records_unread', group=printer[0],
                             connector=self._connector_of(printer), printer=printer[1],
                             error=str(error), why='reading the last ending; the next round '
                                                   'tries again')
            self._notice_step(printer, now)
        self._write_endings_due()

    # -- a printer that cannot be connected to (README-details.md) -------------------------

    def _unreachable_fields(self, asker, group, paired, state):
        """The printer object's fields of a printer that cannot be connected to, every one
        present: from the printer record and its printer connector record (the id, the end of
        the serial number, who paired, the computer's system, the time of the last
        connection), the last snapshot this process holds (how the address was found, the
        outage, a followed printer; never an address), and the connection change it holds in
        memory. Every age is moved on to now."""
        shown = dict.fromkeys(self.UNREACHABLE_FIELDS)
        if paired is None:
            return shown
        now = self.clock.now()
        connector = paired['connector']
        printer_id = paired['printer']
        snapshot, received = self.engine.printer_status((asker.group, printer_id))
        snapshot = snapshot or {}
        moved = int(now - received) if received is not None else 0
        named = snapshot.get('printer') if isinstance(snapshot.get('printer'), dict) else {}
        shown['id'] = printer_id
        shown['serial_end'] = paired.get('serial_end')
        if named.get('found_by') is not None:
            found_by = named.get('found_by')
            age = named.get('found_age_s')
            entered = paired.get('address_entered')
            by = None
            if found_by == 'entered' and isinstance(entered, dict) \
                    and isinstance(entered.get('by'), dict):
                by = {'name': entered['by'].get('name'),
                      'you': entered['by'].get('user_key') == asker.user_key}
            shown['address_source'] = {
                'found_by': found_by,
                'age_s': age + moved if age is not None and found_by in og.FOUND_WITH_AGE
                else None,
                'by': by}
        shown['connector_os'] = paired.get('connector_os') or snapshot.get('os')
        paired_by = paired.get('paired_by') if isinstance(paired.get('paired_by'), dict) else {}
        shown['paired'] = {'by': {'name': paired_by.get('name'),
                                  'you': paired_by.get('user_key') == asker.user_key},
                           'at': paired.get('paired_at')}
        lost_at = paired.get('printer_lost_at')
        lost_at_least = bool(paired.get('printer_lost_at_least'))
        with self._lock:
            needs_restart = (asker.group, connector) in self._needs_restart
        if state == 'offline' and needs_restart:
            shown['outage'] = og.connector_case(og.CONNECTOR_NEEDS_RESTART)
        elif state == 'offline' and self.connector_online(asker.group, connector) \
                and not self.serves(asker.group, paired):
            shown['outage'] = og.connector_case(og.CONNECTOR_LACKS_KIND)
        elif state == 'offline':
            shown['outage'] = og.offline_object(lost_at, lost_at_least)
        elif state == 'unreachable':
            kept = snapshot.get('outage')
            if lost_at is None and received is not None:
                # The record's write has not been taken yet: the same rule from the sync held.
                age = (kept or {}).get('last_message_age_s')
                lost_at = rec.stamp(received - age) if age is not None else rec.stamp(received)
                lost_at_least = age is None
            shown['outage'] = og.unreachable_object(kept, moved, lost_at, lost_at_least)
        shown['followed'] = og.followed_object(snapshot.get('followed'), moved)
        change = self._change_step(asker.group, printer_id)
        if change is not None:
            shown['connection_change'] = change.shown(asker.user_key, rec.stamp)
        return shown

    # The connector's run, its outage and the record (at each sync).

    def sync_boot(self, printer, body):
        """The connector's run of this sync (`(group, connector)`): the body's `boot`, else the
        `boot` of its latest telemetry request whose token verified; kept in what the relay
        heard. Returns (this run, the run of its previous sync)."""
        boot = body.get('boot') if isinstance(body, dict) else None
        if not (isinstance(boot, str) and BOOT_RE.fullmatch(boot)):
            boot = self.telemetry.boot_of(*printer)
        with self._lock:
            heard = self._heard.setdefault(printer, _Heard())
            previous = heard.boot
            if boot is not None:
                heard.boot = boot
        return boot, previous

    def outage_heard(self, printer, boot):
        """After a sync's snapshot of one printer (`(group, printer id)`) is stored: what its
        printer record keeps of it (the model, the nozzle fitted and the first into its list
        of nozzles, the time of the last connection, who entered the address in use) written
        when it differs, and the lines of an outage (`printer_outage`, `printer_case`,
        `printer_connected`). A store that refuses the write is a `record_write_failed` line;
        the next sync tries again."""
        group_id, printer_id = printer
        snapshot, received = self.engine.printer_status(printer)
        if not snapshot:
            return
        self._group(group_id)
        paired = self._printer_record(group_id, printer_id)
        with self._lock:
            heard = self._seen.setdefault(printer, _Heard())
            connected_boot = heard.connected_boot
        if paired is None or paired.get('state') != 'added':
            return
        connector = paired['connector']
        reading, _seen = self.engine.printer_reading(printer)
        now = received if received is not None else self.clock.now()
        state = snapshot.get('state')
        named = snapshot.get('printer') if isinstance(snapshot.get('printer'), dict) else {}
        kept = snapshot.get('outage') if state == 'unreachable' else None
        case = (kept or {}).get('case') or og.NOT_KNOWN

        if state == 'unreachable':
            age = (kept or {}).get('last_message_age_s')
            report_age = snapshot.get('report_age_s')
            if age is not None:
                lost, least = now - age, False
            elif kept is None and boot is not None and connected_boot == boot \
                    and isinstance(report_age, (int, float)) and report_age >= 0:
                # A connector of before, seen connected earlier in this very run: its
                # report's age counts from its last message.
                lost, least = now - report_age, False
            else:
                lost, least = now, True
        elif state is not None and boot is not None:
            with self._lock:
                heard.connected_boot = boot
        made = []
        paired_at = (self._connector_record(group_id, connector) or {}).get('paired_at')

        def change(record):
            made.clear()
            if record.get('state') != 'added':
                return None
            before = rec.copied(record)
            self._printer_heard(record, named, reading)
            # The model the sync names, for `printer_model_not_yet_seen` (model_families,
            # once for each printer id: a write tried again repeats nothing).
            if record.get('model'):
                mf.model_seen(printer_id, record['model'], self.log, group=group_id,
                              connector=connector, printer_name=record.get('name'))
            if state == 'unreachable':
                recorded = record.get('printer_lost_at')
                source = (kept or {}).get('last_message_from')
                since = lost
                if source in ('file', 'pair') and paired_at is not None:
                    # An age read from the file compares two readings of the computer's
                    # wall clock, which may be wrong: never before the pairing.
                    since = max(lost, rec.seconds_of(paired_at))
                # The connector's own measure of a later loss: the printer was connected
                # again while the connector could not reach PenguinSlicer, then lost again.
                later = (recorded is not None and not least and source == 'run'
                         and since - rec.seconds_of(recorded) > LOST_AT_MOVES_S)
                if recorded is None or later:
                    record['printer_lost_at'] = rec.stamp(since)
                    record.pop('printer_lost_at_least', None)
                    if least:
                        record['printer_lost_at_least'] = True
                    made.append(('began', record['printer_lost_at'], least))
            elif state is not None and record.get('printer_lost_at') is not None:
                made.append(('ended', record.pop('printer_lost_at'),
                             record.pop('printer_lost_at_least', False)))
            if named.get('found_by') is not None and named.get('found_by') != 'entered':
                record.pop('address_entered', None)
            return None if record == before else record

        try:
            self._update_printer(group_id, printer_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what='printer', error=str(error))
            made.clear()
        with self._lock:
            previous = self._cases.get(printer)
            if state == 'unreachable':
                self._cases[printer] = case
            elif state is not None:
                self._cases.pop(printer, None)
        began = [m for m in made if m[0] == 'began']
        ended = [m for m in made if m[0] == 'ended']
        if began:
            _what, lost_at, least = began[0]
            self.log('printer_outage', group=group_id, connector=connector, printer=printer_id,
                     case=case, lost_at=lost_at, lost_at_least=least,
                     last_message_from=(kept or {}).get('last_message_from'))
        elif state == 'unreachable' and previous is not None and previous != case:
            self._case_line(group_id, connector, case, previous, kept, printer_id=printer_id)
        if ended:
            _what, lost_at, _least = ended[0]
            followed = snapshot.get('followed')
            self.log('printer_connected', group=group_id, connector=connector,
                     printer=printer_id, lost_at=lost_at,
                     out_s=max(0, int(now - rec.seconds_of(lost_at))),
                     found_by=named.get('found_by'), followed=followed is not None)

    def _case_line(self, group_id, connector, case, previous, kept=None, *, printer_id=None):
        """`printer_case`: the outage's case of one printer changed (the relay's
        `connector_offline` included)."""
        with self._lock:
            self._cases[(group_id, printer_id)] = case
        kept = kept or {}
        self.log('printer_case', group=group_id, connector=connector, printer=printer_id,
                 case=case, previous=previous, tries=kept.get('tries'),
                 last_reason=kept.get('last_reason'), rejected_age_s=kept.get('rejected_age_s'))

    @staticmethod
    def _printer_heard(record, named, reading):
        """The printer record's fields from a sync, each changed only when the sync names a
        value that differs: the model ("Bambu Lab " and the connector's short form), the nozzle
        fitted (`nozzle`), and that nozzle into an empty list of nozzles, a `null` flow written
        as standard."""
        # A Prusa's model is the one a person chose.
        model = _printer_text(named.get('model')) if kinds.kind_of(record) == kinds.BAMBU else None
        # The one form for a listed model, else "Bambu Lab " and the text as the connector
        # sent it (model_families.one_form).
        model = (mf.one_form(model) or
                 prc.long_model(model[:MAX_PRINTER_TEXT - len(prc.MODEL_PREFIX)])) \
            if model else None
        if model is not None and record.get('model') != model:
            record['model'] = model
        nozzle = plate_fit.nozzle_object(reading.nozzle) if reading is not None else None
        nozzle = prc.read_nozzle(nozzle, flow_may_be_null=True) if nozzle else None
        if nozzle is not None:
            if record.get('nozzle') != nozzle:
                record['nozzle'] = nozzle
            if not record.get('nozzles'):
                listed = prc.listed_nozzle(nozzle)
                if listed is not None:
                    record['nozzles'] = [listed]

    def connector_system(self, group_id, connector, system):
        """The computer's system a sync names, written to the printer connector record when
        it differs. A store that refuses it is a line; the next sync tries again."""
        system = og.system(system)
        record = self._connector_record(group_id, connector)
        if not system or record is None or record.get('connector_os') == system:
            return

        def change(record):
            if record.get('connector_os') == system:
                return None
            record['connector_os'] = system
            return record

        try:
            self._update_connector(group_id, connector, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='connector_os', error=str(error))

    # A connection change (README-details.md, "A connection change").

    def _change_line(self, group_id, change, **fields):
        """`connection_change`: one line at each change of its state and each result. Never a
        value: only their names."""
        with self._lock:
            heard = self._heard.get((group_id, change.connector))
            listed = heard.abilities if heard is not None else frozenset()
        self.log('connection_change', group=group_id, connector=change.connector,
                 printer=change.printer, user_key=change.by.get('user_key'), change_id=change.id,
                 kind=kinds.kind_of(self._printer_record(group_id, change.printer)),
                 values=list(change.names), state=change.state,
                 results={name: change.results.get(name) for name in change.names},
                 connector_abilities=self._lists_change(listed, change.names), **fields)

    # A kind of printer its connector may not serve (kinds.py).

    def serves(self, group_id, record):
        """Does the connector of this printer record list what a printer of its kind needs, in
        the last request the relay heard from it?"""
        if kinds.kind_of(record) == kinds.BAMBU:
            return True
        with self._lock:
            heard = self._heard.get((group_id, record.get('connector')))
            return heard is not None and kinds.can_serve(heard.abilities, record)

    def _unserved(self, group_id, connector):
        """The ids of this connector's printer records, in any state, of a kind it cannot
        serve as it is."""
        return {pid for pid in self._printers_of(group_id, connector, prc.PRINTER_STATES)
                if not self.serves(group_id, self._printer_record(group_id, pid))}

    def _adds(self, group_id, connector, needed=(kinds.ABILITY,)):
        """The word of `adds` for a Prusa that needs those abilities, the system it was worked out for
        and which of them the connector does not list."""
        system = (self._connector_record(group_id, connector) or {}).get('connector_os')
        with self._lock:
            heard = self._heard.get((group_id, connector))
            listed = heard.abilities if heard is not None else frozenset()
            synced = heard is not None and heard.last_sync is not None
        return kinds.adds_word(
            listed, needed, heard=synced, system=system,
            program_abilities=self.settings.program_abilities), system, \
            [name for name in needed if name not in listed]

    def _lacks_kind(self, group_id, connector, on, *, printer=None, job=None, model=None):
        """The report `delivery.connector_lacks_kind` for what was asked (`on`) of a printer, or of
        one of `model` to be added, with its line."""
        record = {'kind': kinds.PRUSA, 'model': model} if printer is None \
            else self._printer_record(group_id, printer) or {}
        word, system, lacks = self._adds(group_id, connector, kinds.needs(record))
        self.log('connector_lacks_kind', group=group_id, connector=connector, printer=printer,
                 kind=kinds.PRUSA, model=record.get('model'), why=word, on=on)
        return kinds.lacks_kind(
            word, on, connector=connector, system=system, job=job, lacks=lacks,
            model=record.get('model'),
            name=(self._connector_record(group_id, connector) or {}).get('name'))

    def _build_plate_refusal(self, group_id, connector, needs):
        """plate_fit.build_plate_refusal for the group's connector, naming it; None while it has
        not been heard from, when what it lists is not known."""
        with self._lock:
            heard = self._heard.get((group_id, connector))
            listed = heard.abilities if heard is not None else None
        if listed is None:
            return None
        return plate_fit.build_plate_refusal(
            needs, can_name='build_plate' in listed,
            connector_name=(self._connector_record(group_id, connector) or {}).get('name'))

    @staticmethod
    def _lists_change(listed, names=cc.VALUES):
        """Does a connector listing `listed` take a change of these values?"""
        needed = {abilities.CONNECTION_CHANGE} | {abilities.CONNECTION_VALUES[n] for n in names}
        return needed <= set(listed)

    def _change_step(self, group_id, printer_id):
        """A printer's connection change after its deadlines (ten minutes uncollected: it
        ends `not_collected`; an hour after it ended: forgotten) and after its printer record
        (not `added`, or on another connector: forgotten), or None. Returns the change held."""
        now = self.clock.now()
        key = (group_id, printer_id)
        record = self._printer_record(group_id, printer_id) or {}
        with self._lock:
            change = self._changes.get(key)
            if change is None:
                return None
            if record.get('state') != 'added' or record.get('connector') != change.connector:
                del self._changes[key]
                return None
            if change.ended:
                if now - change.ended_at >= self.settings.connection_change_kept_s:
                    del self._changes[key]
                    return None
                return change
            expired = (change.state == cc.SENDING
                       and now - change.asked_at >= self.settings.connection_change_hold_s)
            if expired:
                change.end(cc.NOT_COLLECTED, now)
        if expired:
            self._change_line(group_id, change)
        return change

    def change_waiting(self, printer):
        """Is a connection change held for this printer that its connector has not collected?
        Such a sync is answered at once, never held."""
        with self._lock:
            change = self._changes.get(printer)
            return change is not None and change.state == cc.SENDING

    def change_heard(self, printer, report, boot, previous_boot):
        """A sync's report of a printer's connection change (`report`, its entry of
        `connection_changes` as it came) and its run: the change it names collected, its
        results taken (done once every value has a final one, and the address's `applied`
        written to the record as who entered it); a change collected by an earlier run that
        this run's first sync does not name is `forgotten`; a result for a change the relay
        does not hold is one `connection_change_result_dropped` line and dropped."""
        group_id, printer_id = printer
        connector = self._connector_of(printer)
        self._group(group_id)
        self._change_step(group_id, printer_id)
        read = cc.read_report(report)
        now = self.clock.now()
        lines = []
        entered = None
        with self._lock:
            change = self._changes.get(printer)
            if change is not None and change.connector != connector:
                change = None
            named = read is not None and change is not None and read[0] == change.id
            if change is not None and not named and change.state == cc.COLLECTED \
                    and boot is not None and boot != change.collected_boot \
                    and previous_boot != boot:
                # The connector restarted before it tried every value.
                change.end(cc.FORGOTTEN, now)
                lines.append(change)
            if named and not change.ended:
                if change.state == cc.SENDING:
                    change.state = cc.COLLECTED
                    change.values = None
                    change.collected_boot = boot
                    lines.append(change)
                if cc.take_results(change, read[1], read[2]):
                    if cc.all_final(change):
                        change.state = cc.DONE
                        change.ended_at = now
                    if change.results.get('address') == 'applied':
                        entered = {'by': dict(change.by), 'at': rec.stamp(now)}
                    if not lines:
                        lines.append(change)
        for each in lines:
            self._change_line(group_id, each)
        if read is not None and not named and any(r is not None for r in read[1].values()):
            self._dropped_line(group_id, connector, read, printer_id)
        if entered is not None:
            self._address_entered(printer, entered)

    def _dropped_line(self, group_id, connector, read, printer_id=None):
        key = (group_id, connector, read[0], tuple(sorted(read[1].items())))
        with self._lock:
            if key in self._dropped:
                return
            self._dropped[key] = True
            while len(self._dropped) > MAX_DROPPED:
                del self._dropped[next(iter(self._dropped))]
        self.log('connection_change_result_dropped', group=group_id, connector=connector,
                 printer=printer_id, change_id=read[0], results=dict(read[1]))

    def _address_entered(self, printer, entered):
        group_id, printer_id = printer

        def change(record):
            if record.get('state') != 'added' or record.get('address_entered') == entered:
                return None
            record['address_entered'] = entered
            return record

        try:
            self._update_printer(group_id, printer_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=self._connector_of(printer),
                     printer=printer_id, what='address_entered', error=str(error))

    def change_for_sync(self, printer, listed):
        """A printer's entry of the sync answer's `connection_changes`, or None: a change held
        and not yet collected, given only to a connector that lists `connection_change` and
        the ability of each of its values, as `{"id", "printer", "add": false, "values"}`. One
        that a connector without them syncs to is `too_old`."""
        group_id, printer_id = printer
        self._group(group_id)
        self._change_step(group_id, printer_id)
        with self._lock:
            change = self._changes.get(printer)
            if change is None or change.state != cc.SENDING:
                return None
            if self._lists_change(listed, change.names):
                return {'id': change.id, 'printer': printer_id, 'add': False,
                        'values': dict(change.values or {})}
            change.end(cc.TOO_OLD, self.clock.now())
        self._change_line(group_id, change)
        return None

    def connection_change(self, asker, printer, values, change=None, entered_age_s=0):
        """`POST /api/printer/connection-change` (contracts/relay-caller.md, "The call for a
        connection change"): a new access code, IP address or both for one printer of the
        group (`printer`, its id), held in memory for its connector, the later replacing the
        earlier for that printer. Nothing of it is written to the store,
        and no value is in any line or answer. What the user typed is in hand
        (`values_in_hand`) while the call passes, refused or not."""
        token = self.hold_values(values.values() if isinstance(values, dict) else ())
        try:
            return self._connection_change(asker, printer, values, change, entered_age_s)
        finally:
            self.release_values(token)

    @_uncounted_on_store_failure
    def _connection_change(self, asker, printer, values, change, entered_age_s):
        limited = self._changes_limited('connection_change', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        paired = self._paired_view(asker.group, printer) if isinstance(printer, str) else None
        held_id = printer
        if paired is None:
            shown = printer[:MAX_ID_CHARS] if isinstance(printer, str) else None
            return self._refused('connection_change', asker, 404, errors.report_for_code(
                'delivery.printer_unknown',
                detail=f'printer {shown} is no printer of Onshape group {asker.group} that is added'))
        values = values if isinstance(values, dict) else {}
        kind = kinds.kind_of(paired)
        if set(values) & set(cc.ALL_VALUES) - set(kinds.VALUES[kind]):
            raise ValueError('a connection change names a value of another kind of printer')
        names = tuple(name for name in (cc.PRUSA_VALUES if kind == kinds.PRUSA else cc.VALUES)
                      if name in values)
        connector = paired['connector']
        if kind == kinds.PRUSA:
            if not self.serves(asker.group, paired) and self._heard_from(asker.group, connector):
                return self._refused('connection_change', asker, 409, self._lacks_kind(
                    asker.group, connector, 'change', printer=printer), connector=connector)
            why = cc.prusa_refusal(values)
            if why is not None:
                return self._refused('connection_change', asker, 422, errors.report_for_code(
                    why[0], detail=why[1], variant=kind), connector=connector)
            values = {name: values[name] for name in names}
        if 'access_code' in values:
            why = cc.access_code_refusal(values['access_code'])
            if why is not None:
                return self._refused('connection_change', asker, 422, errors.report_for_code(
                    'delivery.access_code_invalid', detail=why), connector=connector)
        if 'address' in values and kind == kinds.BAMBU:
            why = cc.address_refusal(values['address'])
            if why is not None:
                return self._refused('connection_change', asker, 422, errors.report_for_code(
                    'delivery.address_invalid', detail=why), connector=connector)
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
        if heard is not None and heard.any_at is not None \
                and not self._lists_change(heard.abilities, names):
            needed = [abilities.CONNECTION_CHANGE] + [abilities.CONNECTION_VALUES[n]
                                                      for n in names]
            listed = ','.join(sorted(heard.abilities)) or 'nothing'
            return self._refused('connection_change', asker, 409, errors.report_for_code(
                'delivery.connection_change_unavailable',
                detail=f'connector {connector} listed {listed} in its last request; the change '
                       f'needs {" and ".join(needed)}'), connector=connector)
        now = self.clock.now()
        age = entered_age_s if isinstance(entered_age_s, int) \
            and not isinstance(entered_age_s, bool) else 0
        asked_at = now - max(0, min(age, int(self.settings.connection_change_hold_s)))
        self._change_step(asker.group, held_id)
        key = (asker.group, held_id)
        made = None
        with self._lock:
            current = self._changes.get(key)
            if change is not None and not (isinstance(change, str)
                                           and cc.CHANGE_ID_RE.fullmatch(change)):
                change = None
            if change is not None and current is not None and current.id == change:
                pass                        # sent again: held already, changes nothing
            elif change is not None and current is not None and not (
                    current.ended and current.asked_at <= asked_at):
                pass                        # another user's replaced it: changes nothing
            else:
                change_id = change if change is not None else cc.new_id()
                made = cc.Change(
                    id=change_id, printer=held_id, connector=connector,
                    serial=None, names=names,
                    values={name: values[name] for name in names},
                    by={'user_key': asker.user_key, 'name': asker.user_name},
                    asked_at=asked_at, results=dict.fromkeys(names))
                self._changes[key] = made
        if made is not None:
            self._change_line(asker.group, made)
            # A held sync of the connector is answered now, to give it at once.
            self._wake_holds((asker.group, connector))
            # Ten minutes from its entry: one entered long ago ends now.
            self._change_step(asker.group, held_id)
        return Answer(202, {'printer': self._printer_object(asker, group, held_id)})

    # -- the calls for a page's requests -------------------------------------------------

    @_uncounted_on_store_failure
    def printer(self, asker, plate: Optional[PlateNeeds] = None):
        """`GET /api/printer`, kept for pages of before: the printer object of the group's
        first printer by name whose model's standing is `seen` or `believed`, or `no_printer`;
        with `plate`, what a sliced plate needs, it carries `for_plate`, the verdict a send of
        that plate would meet."""
        limited = self._status_limited('printer', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        printer_id = next((pid for pid in self._added_printers(asker.group)
                           if mf.model_standing((self._printer_record(asker.group, pid) or {})
                                                .get('model')) in ('seen', 'believed')), None)
        printer = self._shown_printer(asker, group, printer_id, plate)
        self.log('printer', status=200, group=asker.group, user_key=asker.user_key,
                 printer=printer_id, state=printer['state'])
        return Answer(200, {'printer': printer})

    def _shown_printer(self, asker, group, printer_id, plate=None, *, listed=False):
        """One printer's object with its print stop's deadlines applied, and with `plate`
        its `for_plate`."""
        if printer_id is not None:
            self._print_stop_step(asker.group, printer_id)    # its minute and thirty seconds
            self.warning_answers.step(asker.group, printer_id)
        printer = self._printer_object(asker, group, printer_id, listed=listed)
        if plate is not None and printer_id is not None:
            reading, can_choose = self._reading(asker, printer_id)
            # The sources are offered only as the printer object shows them: none while it
            # shows none (offline, or no report).
            sources = reading.sources if reading is not None \
                and printer['filament_sources'] is not None else None
            printer['for_plate'] = plate_fit.for_plate(
                plate, reading.nozzle if reading is not None else None, sources,
                can_choose=can_choose,
                model_refusal=mf.send_refusal(self._paired_view(asker.group, printer_id),
                                              plate, reading=reading),
                connector_refusal=self._build_plate_refusal(
                    asker.group, self._connector_of((asker.group, printer_id)), plate))
        elif plate is not None:
            printer['for_plate'] = plate_fit.for_plate(plate, None, None, can_choose=False)
        return printer

    @_uncounted_on_store_failure
    def stop_print(self, asker, print_id):
        """`POST /api/printer/print-stop`: a print stop of the print `print_id` names (a
        delivery job's id, or the id of the connector's watch of a print not sent from
        PenguinSlicer), written to the paired-printer record before the answer. One live
        print stop for a printer: a second press for the same print answers with it."""
        limited = self._changes_limited('stop_print', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        printer_id = None
        if isinstance(print_id, str) and DELIVERY_ID_RE.fullmatch(print_id):
            printer_id = self._of_askers_group(asker, print_id).printer_id
        elif isinstance(print_id, str) and WATCH_ID_RE.fullmatch(print_id):
            with self._lock:
                printer_id = next((pid for (gid, pid), seen in self._seen.items()
                                   if gid == asker.group and seen.watching is not None
                                   and seen.watching['id'] == print_id), None)
        if printer_id is not None:
            self._print_stop_step(asker.group, printer_id)
        paired = self._paired_view(asker.group, printer_id) if printer_id else None
        connector = paired['connector'] if paired is not None else None
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
            seen = copy.copy(self._seen.get((asker.group, printer_id)))
        watching = seen.watching if seen is not None else None
        if isinstance(print_id, str) and DELIVERY_ID_RE.fullmatch(print_id):
            delivery = self._of_askers_group(asker, print_id)
            self._live(asker.group, printer_id)    # an end the engine holds is written
            what = f'delivery job {delivery.id}'
            if delivery.ended is not None:
                return self._refused('stop_print', asker, 409, errors.report_for_code(
                    'delivery.already_finished',
                    detail=f'print stop of {what} asked; it ended {delivery.ended} at '
                           f'{delivery.record.get("ended_at")}'), delivery=delivery.id)
            if paired is None:
                return self._nothing_printing(asker, print_id, connector, watching)
            facts = self.engine.facts(delivery.id) or {}
            if delivery.record.get('start_allowed_at') is None and not facts.get('gate_passed'):
                return self._refused('stop_print', asker, 409, errors.report_for_code(
                    'delivery.not_started',
                    detail=f'print stop of {what} asked; the start was not yet allowed'),
                    delivery=delivery.id)
            job = delivery.id
            watch = watching['id'] if watching is not None and watching['job'] == job \
                else None
        elif isinstance(print_id, str) and WATCH_ID_RE.fullmatch(print_id):
            if paired is None or watching is None or watching['id'] != print_id:
                return self._nothing_printing(asker, print_id, connector, watching)
            what = f'the print watched as {print_id}'
            # The watch's job only while that delivery job of this group's pairing is going:
            # a reprint at the screen of a file sent earlier names an ended (or forgotten)
            # delivery job, and its stop is judged from the printer's state alone.
            job = watching['job'] \
                if self._going_delivery(asker, group, watching['job'], printer_id) else None
            watch = print_id
        else:
            self.log('delivery_unknown', group=asker.group, user_key=asker.user_key,
                     delivery=print_id[:MAX_ID_CHARS] if isinstance(print_id, str) else None)
            raise UnknownDelivery(print_id)
        if heard is not None and not kinds.can_serve(heard.abilities, paired):
            return self._refused('stop_print', asker, 409, self._lacks_kind(
                asker.group, connector, 'stop', printer=printer_id), delivery=job)
        if heard is None or 'print_stop' not in heard.abilities:
            return self._refused('stop_print', asker, 409, errors.report_for_code(
                'delivery.print_stop_unavailable',
                detail=f'print stop of {what} asked; connector {connector} did not list '
                       'print_stop in its last request'), delivery=job)
        now = self.clock.now()
        stop_id = 's' + secrets.token_hex(8)
        made, replaced = [], []

        def change(record):
            made.clear()
            replaced.clear()
            current = record.get('print_stop')
            if isinstance(current, dict) and current.get('state') in LIVE_STOP:
                if current.get('print') == print_id or (job is not None
                                                        and current.get('job') == job):
                    return None                    # the same print's: answered with it
                replaced.append(current)
            record['print_stop'] = {
                'id': stop_id, 'print': print_id, 'watch': watch, 'job': job,
                'asked_by': person(asker),
                'asked_at': rec.stamp(now), 'given_at': None, 'sent_at': None,
                'state': 'asked'}
            made.append(record['print_stop'])
            return record

        try:
            self._update_printer(asker.group, printer_id, change)
        except _Abort:
            return self._nothing_printing(asker, print_id, connector, None)
        if made:
            for old in replaced:
                if old.get('job') and old.get('job') != job:
                    # Its print is no longer the one going: it no longer decides that end.
                    self.engine.print_stop_withdrawn(old['job'])
                self._stop_line('print_stop_dropped', asker.group, connector, old,
                                why='a print stop of another print replaced it',
                                state=old.get('state'), printer=printer_id)
            self._stop_line('print_stop_asked', asker.group, connector, made[0],
                            printer=printer_id)
            # A held sync of the connector is answered now, to give it at once.
            self._wake_holds((asker.group, connector))
        self.log('stop_print', status=202, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, via=asker.via, connector=connector, printer=printer_id,
                 delivery=job, print_stop=made[0]['id'] if made else None,
                 repeat=not made or None)
        return Answer(202, {'printer': self._printer_object(asker, group, printer_id)})

    @_uncounted_on_store_failure
    def answer_warning(self, asker, print_id, warning, answer):
        """`POST /api/printer/warning-answer` (warning_answers.WarningAnswers.answer)."""
        return self.warning_answers.answer(asker, print_id, warning, answer)

    def stopping_print(self, printer):
        """Is a print stop of this printer (`(group, printer id)`) on its way?"""
        stop = (self._printer_record(*printer) or {}).get('print_stop')
        return isinstance(stop, dict) and stop.get('state') in LIVE_STOP

    def change_printer(self, printer, change, what):
        """Write a change to a printer record (`_update_record`), for a rule kept outside this
        module: the record as it stands, or None when there is none or the store refused, then
        with a line naming `what`; with `what` None, StoreUnavailable is the caller's."""
        try:
            return self._update_printer(*printer, change)
        except _Abort:
            return None
        except StoreUnavailable as error:
            if what is None:
                raise
            self.log('record_write_failed', group=printer[0], printer=printer[1],
                     connector=self._connector_of(printer), what=what, error=str(error))
            return None

    def _going_delivery(self, asker, group, job, printer_id):
        """Is `job` the printer's delivery job, sent while it is `added`, that has not ended
        (an end the engine holds is written first)?"""
        if job is None:
            return False
        live = self._live(asker.group, printer_id)
        return live is not None and live.id == job and bool(self._under_pairing(group, [live]))

    def _nothing_printing(self, asker, print_id, connector, watching):
        held = (f'the relay holds watch {watching["id"]}' if watching is not None
                else 'the relay holds no watch of a print')
        return self._refused('stop_print', asker, 409, errors.report_for_code(
            'delivery.nothing_printing',
            detail=f'print stop of {print_id} asked in group {asker.group}; {held}'
                   + (f' for connector {connector}' if connector else '')))

    # -- the Printers section's writes (several printers' details) -------------------------

    def pair_connector(self, asker, code, name):
        """`POST /api/printer/connectors`: pair the printer connector offering `code` with the
        asker's group, named `name`. Each typing is counted toward the user's wrong codes
        before it is looked at, and given back when it was not a wrong one, so that typings in
        flight together cannot pass the limit between its check and its count; a right code
        counts toward the user's changes a minute."""
        key = _count_key(asker)
        held = self.limiter.hit('wrong_code', key,
                                Limit(self.settings.wrong_codes_per_minute, 60.0))
        if held is not None:
            retry = max(1, min(60, int(-(-held // 1))))
            return self._limited('pair_connector', asker, retry, 'Too many wrong codes.',
                                 f'{self.settings.wrong_codes_per_minute} wrong pairing '
                                 'codes from this user in the last minute, the limit')
        self._counting.wrong = False
        try:
            answer = self._pair_connector(asker, code, name)
        except BaseException:
            self.limiter.give_back('wrong_code', key)
            raise
        if not self._counting.wrong:
            self.limiter.give_back('wrong_code', key)
        return answer

    @_uncounted_on_store_failure
    def _pair_connector(self, asker, code, name):
        normal = normalize_code(code)
        group = self._group(asker.group)
        hashed = rec.code_hash(normal) if normal else None
        with self._lock:
            repeat = next((dict(record) for record in group.connectors.values()
                           if hashed is not None and record.get('code_hash') == hashed
                           and record.get('state') == 'paired'), None)
        # The same code typed again by this group before the connector collected its token.
        if repeat is not None:
            self.log('pair_connector', status=201, group=asker.group, user_key=asker.user_key,
                     connector=repeat['connector'], repeat=True)
            return Answer(201, {'connector': repeat['connector']})
        # No connector offers it now, two connectors offer it, or a record holds it. Of two
        # connectors offering one code neither is chosen: whoever only saw the code on a
        # screen could otherwise offer it too and become the group's printer connector.
        now = self.clock.now()
        offering = {}
        if hashed is not None:
            with self._lock:
                for (connector, code_hash), offer in self._offers.items():
                    if code_hash == hashed and offer.on_offer(now, self.settings):
                        offering[connector] = offer
            if offering and hashed in self._code_hashes():
                offering = {}
        if len(offering) != 1:
            self._counting.wrong = True
            report = errors.report_for_code(
                'delivery.pairing_code_unknown',
                detail=f'{len(offering)} connectors offer the code typed' if offering else
                'no connector is offering the code typed, or its hash is in a printer '
                'connector record')
            return self._refused('pair_connector', asker, 404, report)
        (connector, _offer), = offering.items()
        # A pairing with a right code counts toward the user's changes a minute.
        limited = self._changes_limited('pair_connector', asker)
        if limited is not None:
            return limited
        refused = self._name_refused('pair_connector', asker, name)
        if refused is not None:
            return refused
        name = name.strip()
        current = self._fresh_connector(asker.group, connector)
        if current is not None and current.get('state') == 'paired' \
                and current.get('code_hash') == hashed:
            # Written by another front server's relay at the same moment: a repeat.
            self.log('pair_connector', status=201, group=asker.group, user_key=asker.user_key,
                     connector=connector, repeat=True)
            return Answer(201, {'connector': connector})
        self.moving.finish_before(asker.group, connector)
        with self._lock:
            others = [record for cid, record in group.connectors.items()
                      if cid != connector and record.get('state') == 'paired']
        if any(prc.name_key(record.get('name') or '') == prc.name_key(name) for record in others):
            return self._refused('pair_connector', asker, 409, errors.report_for_code(
                'delivery.connector_name_taken', name=name,
                detail=f'another printer connector of Onshape group {asker.group} has that name'),
                connector=connector)
        if len(others) >= prc.MAX_CONNECTORS:
            return self._refused('pair_connector', asker, 409, errors.report_for_code(
                'delivery.too_many_connectors',
                detail=f'Onshape group {asker.group} has {len(others)} printer connectors paired'),
                connector=connector)
        pairing = {'name': name, 'state': 'paired', 'paired_by': prc.user(asker),
                   'paired_at': rec.stamp(now), 'code_hash': hashed,
                   'token_collected_at': None, 'token_key': None, 'silent_since': None,
                   'removed_pairing': None, 'removed_by': None, 'removed_at': None}
        lines = [{'what': 'printer_connector', 'how': 'added', 'name': name}]
        if current is None:
            record = dict({'format': rec.FORMAT, 'group': asker.group, 'connector': connector,
                           'revision': 1, 'connector_os': None, 'upgraded_printer': None,
                           'renamed_by': None, 'renamed_at': None, 'history_due': None},
                          **pairing)
            prc.add_due(record, prc.user(asker), lines)
            if not self._write_new(asker.group, 'connector', connector, record):
                raise StoreUnavailable(f'the printer connector record of {connector} came '
                                       'while it was written')
        else:
            # Pairing an id whose record is `paired`, `removed` or `moved` replaces its pairing
            # (rule 9 of the details): its printers stay with it; the pairing before is kept
            # beside it, so that a token never collected puts it back (`_undo_uncollected`).
            def change(record):
                before = {key: value for key, value in record.items()
                          if key not in ('before_pairing', 'history_due', 'history_waiting')}
                record.pop('moved', None)
                record.update(pairing)
                record['before_pairing'] = before
                prc.add_due(record, prc.user(asker), lines)
                return record

            try:
                self._update_connector(asker.group, connector, change)
            except _Abort:
                raise StoreUnavailable(f'the printer connector record of {connector} went '
                                       'while it was written') from None
        self._write_history_due(asker.group, 'connector', connector)
        self.log('pair_connector', status=201, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, connector=connector,
                 again=current is not None or None)
        return Answer(201, {'connector': connector})

    def _name_refused(self, call, asker, name, **fields):
        """The refusal of a typed name (`delivery.name_invalid` by the rule broken), or None."""
        why = prc.name_refusal(name)
        if why is None:
            return None
        return self._refused(call, asker, 422, errors.report_for_code(
            'delivery.name_invalid', variant=why[0], detail=why[1]), **fields)

    @_uncounted_on_store_failure
    def rename_connector(self, asker, connector, name):
        """`PATCH /api/printer/connectors/<id>`: last write wins, `renamed_by` and
        `renamed_at` kept, and a history entry for each rename that changed the name."""
        limited = self._changes_limited('rename_connector', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        current = self._fresh_connector(asker.group, connector) \
            if connector_key(connector) else None
        if current is None or current.get('state') != 'paired':
            return self._refused('rename_connector', asker, 404, errors.report_for_code(
                'delivery.connector_unknown',
                detail=f'no printer connector of Onshape group {asker.group} is paired under that id'))
        refused = self._name_refused('rename_connector', asker, name, connector=connector)
        if refused is not None:
            return refused
        name = name.strip()
        with self._lock:
            taken = any(prc.name_key(record.get('name') or '') == prc.name_key(name)
                        for cid, record in group.connectors.items()
                        if cid != connector and record.get('state') == 'paired')
        if taken:
            return self._refused('rename_connector', asker, 409, errors.report_for_code(
                'delivery.connector_name_taken', name=name,
                detail=f'another printer connector of Onshape group {asker.group} has that name'),
                connector=connector)
        now = self.clock.now()

        def change(record):
            if record.get('state') != 'paired':
                raise _Abort('gone')
            if record.get('name') == name:
                return None
            old = record.get('name')
            record['name'] = name
            record['renamed_by'] = prc.user(asker)
            record['renamed_at'] = rec.stamp(now)
            prc.add_due(record, prc.user(asker), [{'what': 'printer_connector',
                                                    'how': 'renamed', 'name': name,
                                                    'old_name': old}])
            return record

        try:
            written = self._update_connector(asker.group, connector, change)
        except _Abort:
            return self._refused('rename_connector', asker, 404, errors.report_for_code(
                'delivery.connector_unknown',
                detail=f'printer connector {connector} was removed meanwhile'))
        self._write_history_due(asker.group, 'connector', connector)
        self._wake_connector(asker.group, connector)        # its new name on its screen
        self.log('rename_connector', status=200, group=asker.group, user_key=asker.user_key,
                 connector=connector)
        return Answer(200, {'connector': connector, 'name': written['name'],
                            'revision': written['revision'], 'configuration': asker.group})

    @_uncounted_on_store_failure
    def move_connector(self, asker, connector, to, name=None, *, from_name, to_name):
        """`PATCH /api/printer/connectors/<id>` with another `configuration`: the printer
        connector and all its printers go to the configuration `to`, which the front server
        has checked, named `name` there (None: as now). `from_name` and `to_name`: the two
        configurations' names, for the histories (moving.py)."""
        if to == asker.group:
            raise ValueError('a printer connector is moved to another configuration')
        return self.moving.move(asker, connector_key(connector), to, name, from_name, to_name)

    @_uncounted_on_store_failure
    def remove_connector(self, asker, connector, pairing):
        """`DELETE /api/printer/connectors/<id>?pairing=<paired.at>` (rule 9): one write, the
        connector record `removed`, then everything else completed from that record by
        whichever relay next reads it. Never refused for what its printers are doing."""
        limited = self._changes_limited('remove_connector', asker)
        if limited is not None:
            return limited
        self._group(asker.group)
        current = self._fresh_connector(asker.group, connector) \
            if connector_key(connector) else None
        if (current is None or current.get('state') != 'paired'
                or current.get('paired_at') != pairing):
            if current is not None:
                self._complete_connector(asker.group, connector)
            self.log('remove_connector', status=200, group=asker.group,
                     user_key=asker.user_key, connector=connector_key(connector),
                     removed=False)
            return Answer(200, {'removed': False})
        now = self.clock.now()

        def change(record):
            if record.get('state') != 'paired' or record.get('paired_at') != pairing:
                raise _Abort('changed')
            with self._lock:
                group = self._groups.get(asker.group)
                printers = [dict(p) for p in group.printers.values()
                            if p.get('connector') == connector
                            and p.get('state') in ('adding', 'added')]
            lines = [{'what': 'printer_connector', 'how': 'removed',
                      'name': record.get('name')}]
            lines += [{'what': 'printer', 'how': 'removed', 'name': p.get('name'),
                       'connector_name': record.get('name')}
                      for p in sorted(printers, key=lambda p: p['printer'])]
            record.update({'state': 'removed', 'removed_pairing': record.get('paired_at'),
                           'removed_by': prc.user(asker), 'removed_at': rec.stamp(now),
                           'code_hash': None, 'token_collected_at': None, 'token_key': None,
                           'before_pairing': None})
            prc.add_due(record, prc.user(asker), lines)
            return record

        try:
            self._update_connector(asker.group, connector, change)
        except _Abort:
            self._complete_connector(asker.group, connector)
            return Answer(200, {'removed': False})
        self._complete_connector(asker.group, connector)
        self._wake_connector(asker.group, connector)
        self.log('remove_connector', status=200, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, connector=connector, removed=True)
        return Answer(200, {'removed': True})

    def _complete_connector(self, group_id, connector):
        """What a printer connector record `removed` leaves due, each step safe to repeat:
        each printer record naming it and not `ended` written `ended` (no history entry: the
        connector's names them), each live delivery job on those printers ended, and the
        history entry written. A store that fails is a line; the next tick goes on."""
        record = self._connector_record(group_id, connector)
        if record is None or record.get('state') != 'removed':
            return
        remover = record.get('removed_by') or {}
        for printer_id in self._printers_of(group_id, connector,
                                            ('adding', 'added', 'removing')):
            def change(printer, at=record.get('removed_at')):
                if printer.get('state') == 'ended':
                    return None
                if printer.get('state') == 'adding':
                    printer['result'] = 'removed'
                    printer['result_at'] = at
                printer.update({'removed_by': dict(remover), 'removed_at': at,
                                'why': 'connector_removed'})
                return prc.ended(printer)

            try:
                self._update_printer(group_id, printer_id, change)
            except _Abort:
                continue
            except StoreUnavailable as error:
                self.log('record_write_failed', group=group_id, connector=connector,
                         printer=printer_id, what='ended with its connector', error=str(error))
                continue
            with self._lock:
                self._additions.pop((group_id, printer_id), None)
            self._end_removed_jobs(group_id, printer_id, remover,
                                   f'the printer connector {record.get("name")}')
        self._write_history_due(group_id, 'connector', connector)

    @_uncounted_on_store_failure
    def add_printer(self, asker, connector, name, values, addition, kind=kinds.BAMBU, model=None):
        """`POST /api/printer/printers` (rule 1): the printer record `adding`, named by the
        addition's id, written before its values are held; a repeat of one addition answered
        from the record alone. The typed values are in hand (`values_in_hand`) while the call
        passes, and held in memory only until the connector collects them."""
        token = self.hold_values(values.values() if isinstance(values, dict) else ())
        try:
            return self._add_printer(asker, connector, name, values, addition, kind, model)
        finally:
            self.release_values(token)

    def _addition_answer(self, asker, record):
        """The answer to an addition whose record exists, from the record alone."""
        body = {'addition': record.get('addition'), 'printer': record['printer']}
        state = record.get('state')
        if state in ('removing', 'ended') and record.get('why') == 'removed':
            return self._was_removed('add_printer', asker, record, 'list')
        if state == 'added':
            body['result'] = 'applied'
        elif record.get('result') is not None:
            body['result'] = record['result']
        self.log('add_printer', status=202, group=asker.group, user_key=asker.user_key,
                 connector=record.get('connector'), printer=record['printer'], repeat=True,
                 result=body.get('result'))
        return Answer(202, body)

    def _was_removed(self, call, asker, record, variant):
        """`404 delivery.printer_was_removed`, naming who removed it, carrying its id."""
        remover = (record.get('removed_by') or {}).get('name')
        report = errors.report_for_code(
            'delivery.printer_was_removed', variant=variant, remover=remover,
            name=record.get('name') if remover else None,
            detail=f'printer {record["printer"]} of Onshape group {asker.group} is '
                   f'{record.get("state")} since {record.get("removed_at")}')
        report['where'] = {'printer': record['printer']}
        return self._refused(call, asker, 404, report, printer=record['printer'])

    def _add_printer(self, asker, connector, name, values, addition, kind, model):
        if kind not in kinds.VALUES:
            raise ValueError('a printer added is of a kind the contract names')
        if kind == kinds.PRUSA:
            model = kinds.FIRST_MODEL if model is None else model
            if model not in kinds.MODELS:
                raise ValueError('a Prusa added is of a model the contract names')
        elif model is not None:
            raise ValueError('a person chooses the model of a Prusa alone')
        limited = self._changes_limited('add_printer', asker)
        if limited is not None:
            return limited
        if not (isinstance(addition, str) and prc.ADDITION_ID_RE.fullmatch(addition)):
            raise ValueError('an addition is named by `c` and sixteen hexadecimal digits')
        group = self._group(asker.group)
        printer_id = prc.printer_id_for(asker.group, addition)
        existing = self._fresh_printer(asker.group, printer_id)
        values = values if isinstance(values, dict) else {}
        if existing is not None:
            if existing.get('state') == 'adding':
                with self._lock:
                    if (asker.group, printer_id) not in self._additions and \
                            self._values_refusal(values, kinds.kind_of(existing)) is None:
                        self._additions[(asker.group, printer_id)] = _Addition(
                            addition, existing['connector'], dict(values), self.clock.now())
                self._wake_connector(asker.group, existing['connector'])
            return self._addition_answer(asker, existing)
        current = self._fresh_connector(asker.group, connector) \
            if connector_key(connector) else None
        if current is None or current.get('state') != 'paired':
            return self._refused('add_printer', asker, 404, errors.report_for_code(
                'delivery.connector_unknown',
                detail=f'no printer connector of Onshape group {asker.group} is paired under that id'))
        with self._lock:
            heard = self._heard.get((asker.group, connector))
            last_sync = heard.last_sync if heard is not None else None
        if last_sync is None or self.clock.now() - last_sync > self.settings.online_s:
            return self._refused('add_printer', asker, 409, errors.report_for_code(
                'delivery.connector_offline', name=current.get('name'),
                detail=f'printer connector {connector} has not synced within '
                       f'{int(self.settings.online_s)} s'), connector=connector)
        if not kinds.can_serve(heard.abilities, {'kind': kind, 'model': model}):
            return self._refused('add_printer', asker, 409, self._lacks_kind(
                asker.group, connector, 'add', model=model), connector=connector)
        refused = self._name_refused('add_printer', asker, name, connector=connector)
        if refused is not None:
            return refused
        name = name.strip()
        why = self._values_refusal(values, kind)
        if why is not None:
            code, detail = why
            return self._refused('add_printer', asker, 422,
                                 errors.report_for_code(code, detail=detail, variant=kind),
                                 connector=connector)
        with self._lock:
            records = list(group.printers.values())
        live = [r for r in records if r.get('state') in ('adding', 'added')]
        if any(prc.name_key(r.get('name') or '') == prc.name_key(name) for r in live):
            return self._refused('add_printer', asker, 409, errors.report_for_code(
                'delivery.printer_name_taken', name=name,
                detail=f'another printer of Onshape group {asker.group} has that name'),
                connector=connector)
        if sum(1 for r in live if r.get('connector') == connector) >= prc.MAX_PRINTERS:
            return self._refused('add_printer', asker, 409, errors.report_for_code(
                'delivery.too_many_printers', name=current.get('name'),
                detail=f'printer connector {connector} serves {prc.MAX_PRINTERS} printers'),
                connector=connector)
        if sum(1 for r in live if r.get('connector') == connector
               and r.get('state') == 'adding') >= prc.MAX_ADDITIONS:
            return self._limited('add_printer', asker, 60,
                                 'This printer connector is already adding '
                                 f'{prc.MAX_ADDITIONS} printers.',
                                 f'{prc.MAX_ADDITIONS} additions held for printer connector '
                                 f'{connector}, the limit')
        now = self.clock.now()
        record = {
            'format': rec.FORMAT, 'group': asker.group, 'printer': printer_id,
            'addition': addition, 'connector': connector, 'name': name, 'state': 'adding',
            'why': None, 'result': None, 'result_at': None, 'asked_at': rec.stamp(now),
            'revision': 1, 'added_by': prc.user(asker), 'added_at': None,
            'renamed_by': None, 'renamed_at': None, 'removed_by': None, 'removed_at': None,
            'history_due': None, 'serial_end': prc.serial_end(values.get('serial')),
            'model': None, 'nozzle': None, 'nozzles': [], 'changed_by': None,
            'changed_at': None, 'last_ending': None, 'print_stop': None,
            'printer_lost_at': None, 'printer_lost_at_least': None, 'address_entered': None,
        }
        if kind == kinds.PRUSA:
            record.update(kind=kind, model=model)
            if model == kinds.FIRST_MODEL:
                # The size it is sold with, until PrusaLink tells another: some never tell one. Its
                # list takes the first one told.
                record['nozzle'] = {'diameter_mm': 0.4, 'flow': 'standard'}
        if not self._write_new(asker.group, 'printer', printer_id, record):
            existing = self._printer_record(asker.group, printer_id)
            if existing is None:
                raise StoreUnavailable(f'the printer record {printer_id} came and went')
            return self._addition_answer(asker, existing)
        with self._lock:
            self._additions[(asker.group, printer_id)] = _Addition(
                addition, connector, dict(values), now)
        self._wake_connector(asker.group, connector)
        self.log('add_printer', status=202, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, connector=connector, printer=printer_id)
        return Answer(202, {'addition': addition, 'printer': printer_id})

    @staticmethod
    def _values_refusal(values, kind):
        """(code, detail) refusing an addition's typed values, or None. No refusal names any
        part of a value, its length or its characters."""
        if kind == kinds.PRUSA:
            return cc.prusa_refusal({name: values.get(name) for name in cc.PRUSA_VALUES})
        if set(values) != {'serial', 'address', 'access_code'}:
            return 'delivery.serial_invalid', 'the addition does not hold its three values'
        why = prc.serial_refusal(values['serial'])
        if why is not None:
            return 'delivery.serial_invalid', why
        if cc.access_code_refusal(values['access_code']) is not None:
            return ('delivery.access_code_invalid',
                    'the access code typed is not of the printer\'s form')
        if cc.address_refusal(values['address']) is not None:
            return 'delivery.address_invalid', 'the IP address typed is not one'
        return None

    @_uncounted_on_store_failure
    def update_printer(self, asker, printer, save, name=None, nozzles_added=None,
                       nozzles_removed=None):
        """`PATCH /api/printer/printers/<id>`: a printer's form. Its removals then its additions
        applied to the list of nozzles as the record holds it at the write; a nozzle added that
        the list holds, or removed that it does not, changes nothing; a rename last write wins.
        A repeated `save` answers as the first and writes nothing. One history entry, a line
        for each change the write made."""
        limited = self._changes_limited('update_printer', asker)
        if limited is not None:
            return limited
        self._group(asker.group)
        if not (isinstance(save, str) and prc.SAVE_ID_RE.fullmatch(save)):
            raise ValueError('a save is named by 20 characters of [a-z0-9]')
        current = self._fresh_printer(asker.group, printer)
        if current is None or current.get('state') == 'adding':
            return self._refused('update_printer', asker, 404, errors.report_for_code(
                'delivery.printer_unknown',
                detail=f'no printer of Onshape group {asker.group} is added under that id'))
        if current.get('state') in ('removing', 'ended'):
            return self._was_removed('update_printer', asker, current, 'list')
        if current.get('saved') == save:
            return Answer(200, self._form_answer(current))
        if name is not None:
            refused = self._name_refused('update_printer', asker, name, printer=printer)
            if refused is not None:
                return refused
            name = name.strip()
            with self._lock:
                group = self._groups.get(asker.group)
                taken = any(prc.name_key(r.get('name') or '') == prc.name_key(name)
                            for pid, r in group.printers.items()
                            if pid != printer and r.get('state') in ('adding', 'added'))
            if taken:
                return self._refused('update_printer', asker, 409, errors.report_for_code(
                    'delivery.printer_name_taken', name=name,
                    detail=f'another printer of Onshape group {asker.group} has that name'),
                    printer=printer)
        added = self._nozzles_read(nozzles_added)
        removed = self._nozzles_read(nozzles_removed)
        if added is None or removed is None:
            return self._refused('update_printer', asker, 422, errors.report_for_code(
                'delivery.nozzles_invalid', detail='a nozzle sent is not of the form'),
                printer=printer)
        now = self.clock.now()
        refusal = []

        def change(record):
            refusal.clear()
            if record.get('state') != 'added':
                raise _Abort('removed')
            if record.get('saved') == save:
                return None
            lines = []
            if name is not None and record.get('name') != name:
                lines.append({'what': 'printer', 'how': 'renamed', 'name': name,
                              'old_name': record.get('name')})
                record['name'] = name
                record['renamed_by'] = prc.user(asker)
                record['renamed_at'] = rec.stamp(now)
            nozzles = [dict(n) for n in record.get('nozzles') or []]
            shown_name = record.get('name')
            for nozzle in removed:
                if any(prc.nozzle_key(n) == prc.nozzle_key(nozzle) for n in nozzles):
                    nozzles = [n for n in nozzles if prc.nozzle_key(n) != prc.nozzle_key(nozzle)]
                    lines.append({'what': 'nozzle', 'how': 'removed', 'name': shown_name,
                                  'nozzle': dict(nozzle)})
            for nozzle in added:
                if not any(prc.nozzle_key(n) == prc.nozzle_key(nozzle) for n in nozzles):
                    nozzles.append(dict(nozzle))
                    lines.append({'what': 'nozzle', 'how': 'added', 'name': shown_name,
                                  'nozzle': dict(nozzle)})
            if added or removed:
                why = prc.nozzles_refusal(nozzles)
                if why is not None:
                    refusal.append(why)
                    return None
            record['nozzles'] = nozzles
            record['saved'] = save
            if lines:
                record['changed_by'] = prc.user(asker)
                record['changed_at'] = rec.stamp(now)
                prc.add_due(record, prc.user(asker), lines)
            return record

        try:
            written = self._update_printer(asker.group, printer, change)
        except _Abort:
            return self._was_removed('update_printer', asker,
                                     self._printer_record(asker.group, printer) or current,
                                     'list')
        if refusal:
            return self._refused('update_printer', asker, 422, errors.report_for_code(
                'delivery.nozzles_invalid', detail=refusal[0]), printer=printer)
        self._write_history_due(asker.group, 'printer', printer)
        self._wake_connector(asker.group, written.get('connector'))     # its name
        self.log('update_printer', status=200, group=asker.group, user_key=asker.user_key,
                 printer=printer, connector=written.get('connector'))
        return Answer(200, self._form_answer(self._printer_record(asker.group, printer)
                                             or written))

    @staticmethod
    def _form_answer(record):
        return {'printer': record['printer'], 'name': record.get('name'),
                'revision': record.get('revision'),
                'nozzles': rec.copied(record.get('nozzles') or [])}

    @staticmethod
    def _nozzles_read(value):
        """A list of nozzles a page sent (at most 8), or None when it is not one."""
        if value is None:
            return []
        if not isinstance(value, list) or len(value) > prc.MAX_NOZZLES:
            return None
        read = [prc.read_nozzle(item) for item in value]
        return None if any(item is None for item in read) else read

    @_uncounted_on_store_failure
    def remove_printer(self, asker, printer):
        """`DELETE /api/printer/printers/<id>` (rule 6): one decision written once, the record
        `removing`, then everything else completed from the record by whichever relay next
        reads it. Never refused for what the printer is doing."""
        limited = self._changes_limited('remove_printer', asker)
        if limited is not None:
            return limited
        self._group(asker.group)
        current = self._fresh_printer(asker.group, printer) if isinstance(printer, str) else None
        if current is None or current.get('state') not in ('adding', 'added'):
            if current is not None:
                self._complete_printer(asker.group, printer)
            self.log('remove_printer', status=200, group=asker.group, user_key=asker.user_key,
                     printer=printer if current is not None else None, removed=False)
            return Answer(200, {'removed': False})
        now = self.clock.now()
        connector_name = (self._connector_record(asker.group, current['connector'])
                          or {}).get('name')

        def change(record):
            if record.get('state') not in ('adding', 'added'):
                raise _Abort('removed')
            if record['state'] == 'adding':
                record['result'] = 'removed'
                record['result_at'] = rec.stamp(now)
            record.update({'state': 'removing', 'why': 'removed',
                           'removed_by': prc.user(asker), 'removed_at': rec.stamp(now)})
            line = {'what': 'printer', 'how': 'removed', 'name': record.get('name')}
            if connector_name:
                line['connector_name'] = connector_name
            prc.add_due(record, prc.user(asker), [line])
            return record

        try:
            self._update_printer(asker.group, printer, change)
        except _Abort:
            self._complete_printer(asker.group, printer)
            return Answer(200, {'removed': False})
        self._complete_printer(asker.group, printer)
        self._wake_connector(asker.group, current['connector'])     # `forget` at once
        self.log('remove_printer', status=200, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, connector=current['connector'], printer=printer,
                 removed=True)
        return Answer(200, {'removed': True})

    def _complete_printer(self, group_id, printer_id):
        """What a printer record `removing` leaves due, each step safe to repeat: the
        addition's values dropped, each live delivery job ended with
        `delivery.printer_removed`, a print stop not yet taken ended, and the history entry
        written."""
        record = self._printer_record(group_id, printer_id)
        if record is None or record.get('state') not in ('removing', 'ended'):
            return
        with self._lock:
            self._additions.pop((group_id, printer_id), None)
            # Its connection change goes with it, in any state.
            self._changes.pop((group_id, printer_id), None)
        if record.get('state') == 'removing' and record.get('why') == 'removed':
            remover = record.get('removed_by') or {}
            self._end_removed_jobs(group_id, printer_id, remover, record.get('name'))
            self._stop_after_removal(group_id, printer_id)
        self._write_history_due(group_id, 'printer', printer_id)

    def _stop_after_removal(self, group_id, printer_id):
        """A print stop not yet taken by the connector when its printer was removed ends
        `lapsed` with `delivery.stop_after_removal`."""
        record = self._printer_record(group_id, printer_id) or {}
        stop = record.get('print_stop')
        if not isinstance(stop, dict) or stop.get('state') not in ('asked', 'given'):
            return

        def change(record):
            current = record.get('print_stop')
            if not isinstance(current, dict) or current.get('state') not in ('asked', 'given'):
                return None
            current['state'] = 'lapsed'
            current['after_removal'] = True
            return record

        try:
            self._update_printer(group_id, printer_id, change)
        except (_Abort, StoreUnavailable):
            return
        if stop.get('job'):
            self.engine.print_stop_withdrawn(stop['job'])
        self._stop_line('print_stop_lapsed', group_id, record.get('connector'), stop,
                        printer=printer_id, why='its printer was removed')

    def _end_removed_jobs(self, group_id, printer_id, remover, name,
                          code='delivery.printer_removed', why=None):
        """End each live delivery job on a printer no longer `added` with
        `delivery.printer_removed`, or `delivery.printer_moved` with `why` its detail's words
        when `remover` moved it, its `detail` read from the job's record at the ending's
        own conditional write (`not_started`, `starting`, `printing`), so that of a start
        granted at the gate and this ending decided at once, exactly one wins."""
        with self._lock:
            live = [d for d in self._deliveries.values()
                    if d.group == group_id and d.printer_id == printer_id and d.ended is None]
        printer = self._printer_record(group_id, printer_id) or {}
        stop = printer.get('print_stop')
        for delivery in live:
            facts = self.engine.facts(delivery.id) or {}
            how = []
            # A print stop of this job not yet taken by the connector: shown on the job's
            # final report as `lapsed` with `delivery.stop_after_removal`.
            untaken = (rec.copied(stop) if isinstance(stop, dict)
                       and stop.get('state') in ('asked', 'given')
                       and self._names(stop, delivery.id) else None)

            def change(record, facts=facts, how=how, untaken=untaken):
                how.clear()
                if record.get('ended') is not None or record.get('printer_removed'):
                    how.append(record.get('printer_removed'))
                    return None
                seen = pr.Seen.from_record(record)
                if record.get('start_allowed_at') is None and not facts.get('gate_passed'):
                    detail = 'not_started'
                elif (seen.stages or record.get('figures_first') is not None
                      or facts.get('stage') in dl.FOLLOWING):
                    detail = 'printing'
                else:
                    detail = 'starting'
                record['printer_removed'] = detail
                if untaken is not None:
                    record['print_stop_after_removal'] = {
                        'stop': dict(untaken, state='lapsed', after_removal=True),
                        'remover': remover.get('name'), 'name': name,
                        'connector': printer.get('connector'), 'printer': printer_id,
                        'removed_at': printer.get('removed_at')}
                how.append(detail)
                return record

            try:
                self._update(delivery, change)
            except RecordGone:
                continue
            except StoreUnavailable as error:
                self.log('record_write_failed', group=group_id, delivery=delivery.id,
                         printer=printer_id, what='printer removed', error=str(error))
                continue
            detail = how[0] if how else 'not_started'
            if detail is None:
                continue
            report = errors.report_for_code(
                code, variant=detail, remover=remover.get('name'),
                name=name if remover.get('name') else None,
                detail=f'{detail}: ' + (why or f'printer {printer_id} of delivery job '
                                               f'{delivery.id} was removed'))
            self.engine.end_job(delivery.printer, delivery.id, report)
            self._settle([delivery.id])

    def _hand_history(self, group_id, user, entry, lines):
        """One history entry to the caller's writer: whether it is written, now or by an
        earlier giving of the same id, or there is no writer."""
        if self.history is None:
            return True
        try:
            return bool(self.history(group_id, user, entry, lines))
        except Exception as error:      # the writer's fault fails nothing
            self.log('configuration_history_failed', group=group_id, entry=entry,
                     error=errors.exception_text(error))
            return False

    def _write_history_due(self, group_id, kind, key):
        """Hand each history entry a record holds due to the caller's writer, and clear it
        from the record once the writer answered that it is written. A writer that fails, or
        answers no, leaves it for the next repeat or tick (`configuration_history_failed`)."""
        if self.history is None:
            return
        record = self._connector_record(group_id, key) if kind == 'connector' \
            else self._printer_record(group_id, key)
        if record is None:
            return
        entries = [entry for entry in [record.get('history_due')] +
                   list(record.get('history_waiting') or []) if isinstance(entry, dict)]
        written = []
        for entry in entries:
            if not self._hand_history(group_id, entry.get('user'), entry.get('entry'),
                                      entry.get('lines')):
                break
            written.append(entry.get('entry'))
        if not written:
            return

        def change(record):
            due = record.get('history_due')
            waiting = list(record.get('history_waiting') or [])
            kept = [e for e in [due] + waiting if isinstance(e, dict)
                    and e.get('entry') not in written]
            if len(kept) == len([e for e in [due] + waiting if isinstance(e, dict)]):
                return None
            record['history_due'] = kept[0] if kept else None
            if kept[1:]:
                record['history_waiting'] = kept[1:]
            else:
                record.pop('history_waiting', None)
            return record

        try:
            self._update_record(group_id, kind, key, change)
        except (_Abort, StoreUnavailable):
            pass        # written again at the next tick: the writer recognises the entry

    # -- `GET /api/printers` -----------------------------------------------------------------

    @_uncounted_on_store_failure
    def printers(self, asker, plate: Optional[PlateNeeds] = None, configurations=None):
        """`GET /api/printers` (contracts/wizard-front-server.md): the group's
        printers `added` by name, its printer connectors paired, its additions (each record
        `adding`, and each whose result was written within the last 10 minutes) and its
        removals; with `plate`, each printer's `for_plate`. Never a typed value.
        `configurations`: the same over each of these ids in this order, in place of the
        asker's group, each item with `configuration`; counted once."""
        limited = self._status_limited('printers', asker)
        if limited is not None:
            return limited
        if configurations is None:
            body = self._printers_of_group(asker, plate)
        else:
            body = {'printers': [], 'connectors': [], 'additions': [], 'removed': []}
            for configuration in configurations:
                found = self._printers_of_group(replace(asker, group=configuration), plate)
                for key, items in found.items():
                    body[key] += [dict(item, configuration=configuration) for item in items]
        self.log('printers', status=200, group=asker.group, user_key=asker.user_key,
                 printers=len(body['printers']), connectors=len(body['connectors']))
        return Answer(200, body)

    def _printers_of_group(self, asker, plate):
        """The four lists of `GET /api/printers` for the asker's group."""
        group = self._group(asker.group)
        now = self.clock.now()
        printers = [self._shown_printer(asker, group, printer_id, plate, listed=True)
                    for printer_id in self._added_printers(asker.group)]
        with self._lock:
            connectors = [rec.copied(r) for r in group.connectors.values()
                          if r.get('state') == 'paired']
            records = [rec.copied(r) for r in group.printers.values()]
        return {
            'printers': printers,
            'connectors': [self._connector_object(asker, record, now) for record in sorted(
                connectors, key=lambda r: (prc.name_key(r.get('name') or ''), r['connector']))],
            'additions': [self._addition_object(asker, record) for record in sorted(
                records, key=lambda r: (r.get('asked_at') or '', r['printer']))
                if self._addition_listed(record, now)],
            'removed': [{'printer': record['printer'], 'name': record.get('name'),
                         'by': self._by(asker, record.get('removed_by'))}
                        for record in sorted(records, key=lambda r: r['printer'])
                        if record.get('state') in ('removing', 'ended')
                        and record.get('why') in ('removed', 'connector_removed',
                                                  'not_on_connector')],
        }

    @staticmethod
    def _by(asker, who):
        if not isinstance(who, dict):
            return None
        return {'name': who.get('name'), 'you': who.get('user_key') == asker.user_key}

    @staticmethod
    def _addition_listed(record, now):
        if record.get('addition') is None or record.get('why') == 'moved':
            return False             # a printer of the upgrade was never an addition
        if record.get('state') == 'adding':
            return True
        at = rec.seconds_of(record.get('result_at'))
        return at is not None and now - at <= prc.RESULT_LISTED_S

    def _addition_object(self, asker, record):
        return {'id': record.get('addition'), 'printer': record['printer'],
                'kind': kinds.kind_of(record), 'connector': record.get('connector'), 'name': record.get('name'),
                'state': record.get('state'), 'result': record.get('result'),
                'existing': record.get('existing'), 'by': self._by(asker, record.get('added_by')),
                'asked_at': record.get('asked_at')}

    def _connector_object(self, asker, record, now):
        connector = record['connector']
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
        shown = {'id': connector, 'name': record.get('name'), 'revision': record.get('revision'),
                 'state': 'offline', 'silent_for_s': None, 'silent_at_least': None,
                 'connector_os': record.get('connector_os'),
                 'paired': {'by': self._by(asker, record.get('paired_by')),
                            'at': record.get('paired_at')},
                 'connector': None,
                 'adds': {kinds.PRUSA: self._adds(asker.group, connector)[0],
                          kinds.MODELS_ABILITY: self._adds(asker.group, connector,
                                                           kinds.ALL_ABILITIES)[0]}}
        if heard is not None and heard.any_at is not None:
            shown['connector'] = {'code_of': heard.code_of, 'build_time': heard.build_time,
                                  'outdated': self._outdated(heard.abilities)}
        if record.get('token_collected_at') is None:
            shown['state'] = 'pairing'
            return shown
        last_sync = heard.last_sync if heard is not None else None
        collected = rec.seconds_of(record['token_collected_at'])
        if last_sync is not None and now - last_sync <= self.settings.online_s:
            shown['state'] = 'online'
        elif last_sync is not None:
            shown['silent_for_s'], shown['silent_at_least'] = int(now - last_sync), False
        else:
            since = max(collected, self._started_at if self._started_at is not None
                        else collected)
            silent_since = rec.seconds_of(record.get('silent_since'))
            if now - since <= self.settings.online_s:
                shown['state'] = 'not_heard_from'
            elif silent_since is not None:
                shown['silent_for_s'], shown['silent_at_least'] = int(now - silent_since), False
            else:
                shown['silent_for_s'] = int(now - since)
                shown['silent_at_least'] = since != collected
        return shown

    # -- the connector's sync, by printer (connector_app.py) -----------------------------------

    def connector_synced(self, connector, listed):
        """A sync of this connector (`(group, connector id)`) passed the gate: whether it lists
        `several_printers`. One without it gets the case `connector_needs_restart` for its
        printers, keeps nothing of its snapshot, and each live delivery job of its printers
        not yet started ends with `delivery.connector_needs_restart`."""
        group_id, connector_id = connector
        if SEVERAL_PRINTERS in listed:
            with self._lock:
                self._needs_restart.discard(connector)
            self._synced_without_kind(group_id, connector_id, listed)
            return True
        with self._lock:
            first = connector not in self._needs_restart
            self._needs_restart.add(connector)
        for printer_id in self._printers_of(group_id, connector_id):
            self._end_not_started(group_id, printer_id, lambda _job: errors.report_for_code(
                'delivery.connector_needs_restart',
                detail=f'connector {connector_id} synced without several_printers'))
            if first:
                with self._lock:
                    previous = self._cases.get((group_id, printer_id))
                self._case_line(group_id, connector_id, og.CONNECTOR_NEEDS_RESTART, previous,
                                printer_id=printer_id)
        return False

    def _end_not_started(self, group_id, printer_id, report_of):
        """End each live delivery job of a printer not yet started with `report_of(its id)`;
        one whose print may be going stays live."""
        with self._lock:
            live = [d for d in self._deliveries.values()
                    if d.group == group_id and d.printer_id == printer_id and d.ended is None]
        for delivery in live:
            facts = self.engine.facts(delivery.id) or {}
            if delivery.record.get('start_allowed_at') is not None or facts.get('gate_passed'):
                continue
            self.engine.end_job(delivery.printer, delivery.id, report_of(delivery.id))
            self._settle([delivery.id])

    def _synced_without_kind(self, group_id, connector_id, listed):
        """A sync that lists too little for a Prusa of this connector: each delivery job of
        such a printer not yet started ends with `delivery.connector_lacks_kind`, and its case
        is a line the first time."""
        for printer_id in self._printers_of(group_id, connector_id):
            if kinds.can_serve(listed, self._printer_record(group_id, printer_id)):
                continue
            self._end_not_started(group_id, printer_id, lambda job, pid=printer_id:
                                  self._lacks_kind(group_id, connector_id, 'job', printer=pid,
                                                   job=job))
            with self._lock:
                previous = self._cases.get((group_id, printer_id))
            if previous != og.CONNECTOR_LACKS_KIND:
                self._case_line(group_id, connector_id, og.CONNECTOR_LACKS_KIND, previous,
                                printer_id=printer_id)

    def _of_known_kind(self, group_id, connector_id, entry):
        """Is an entry's kind of printer one the relay knows? One line a process for a printer
        of any other."""
        if entry.get('kind') is None or entry['kind'] in (kinds.BAMBU, kinds.PRUSA):
            return True
        key = (group_id, entry['printer'], 'kind')
        with self._lock:
            first = key not in self._unknown_logged
            self._unknown_logged.add(key)
        if first:
            self.log('printer_kind_unknown', group=group_id, connector=connector_id,
                     printer=entry['printer'], kind=errors.reason_text(entry['kind'], 40))
        return False

    def sync_records(self, connector, entries, reports, checking):
        """What a sync of `several_printers` says of the printer records (rules 2 to 6, 9
        and 11 of several printers' details), before its printers' snapshots are read:
        `entries` its `printers` (each with its id, or null for a legacy printer), `reports`
        its `connection_changes`, `checking` its additions collected. Returns
        `(snapshots, assign)`: `[(printer id, entry)]` of the entries of printers `added` on
        this connector, and the printer id a legacy printer is given (`assign`), or None."""
        group_id, connector_id = connector
        self._group(group_id)
        checking = {p for p in checking if isinstance(p, str)} if isinstance(checking, list) \
            else set()
        listed, assign, snapshots = set(), None, []
        for entry in entries:
            printer_id = entry.get('printer')
            if printer_id is None:
                upgraded = (self._connector_record(group_id, connector_id)
                            or {}).get('upgraded_printer')
                if upgraded is None:
                    continue
                printer_id = assign = upgraded
            if not (isinstance(printer_id, str) and prc.PRINTER_ID_RE.fullmatch(printer_id)):
                continue
            listed.add(printer_id)
            if self._of_known_kind(group_id, connector_id, entry):
                snapshots.append((printer_id, entry))
        with self._lock:
            for printer_id in checking | listed:
                held = self._additions.get((group_id, printer_id))
                if held is not None and printer_id in checking \
                        and held.connector == connector_id:
                    del self._additions[(group_id, printer_id)]      # collected
        for report in reports:
            results = report.get('results') if isinstance(report, dict) else None
            if isinstance(results, dict) and 'add' in results \
                    and isinstance(report.get('printer'), str):
                if results.get('add') == 'applied':
                    # The connector holds it: never settled by this sync, so that a record
                    # expired meanwhile is forgotten by the connector (rule 5).
                    listed.add(report['printer'])
                with self._lock:
                    self._additions.pop((group_id, report['printer']), None)
                self._addition_result(group_id, connector_id, report['printer'],
                                      results.get('add'), report.get('existing'),
                                      report.get('serial_end'), report)
        for printer_id in sorted(listed):
            record = self._printer_record(group_id, printer_id)
            if record is None:
                record = self._fresh_printer(group_id, printer_id)
            if record is None:
                self._unknown_printer(group_id, connector_id, printer_id)
            elif record.get('connector') != connector_id \
                    and record.get('state') in ('adding', 'added'):
                self.log('printer_listed_by_other_connector', group=group_id,
                         connector=connector_id, printer=printer_id)
            elif record.get('state') == 'adding':
                self._addition_result(group_id, connector_id, printer_id, 'applied', None)
        unserved = self._unserved(group_id, connector_id)
        # A connector that cannot serve a Prusa never names one: what it leaves out says
        # nothing of it.
        self._settle_removals(group_id, connector_id, listed | unserved, checking)
        self._kept_check(group_id, connector_id, listed, checking, unserved)
        kept = [(printer_id, entry) for printer_id, entry in snapshots
                if printer_id not in unserved and (self._printer_record(group_id, printer_id) or {}).get('state') == 'added'
                and (self._printer_record(group_id, printer_id) or {}).get('connector')
                == connector_id]
        return kept, assign

    def _unknown_printer(self, group_id, connector_id, printer_id):
        """Rule 11: a printer the connector lists that the relay has no record of. Its
        snapshot is kept nowhere; one line a process."""
        with self._lock:
            if (group_id, printer_id) in self._unknown_logged:
                return
            self._unknown_logged.add((group_id, printer_id))
        self.log('printer_unknown_to_relay', group=group_id, connector=connector_id,
                 printer=printer_id)

    def _addition_result(self, group_id, connector_id, printer_id, result, existing,
                         serial_end=None, report=None):
        """An addition's result heard (rule 4), by whichever relay hears it: `applied`
        writes the record `adding` to `added`, with the end of a Prusa's serial number
        (`serial_end`), which only its connector knows; any other writes the result and the record to
        `removing`, so that the connector is told to forget anything under that id."""
        if result not in prc.ADDITION_RESULTS or result in ('not_added', 'removed'):
            return
        record = self._fresh_printer(group_id, printer_id)
        if record is None or record.get('connector') != connector_id \
                or record.get('state') != 'adding':
            return
        now = self.clock.now()
        connector_name = (self._connector_record(group_id, connector_id) or {}).get('name')

        def change(record):
            if record.get('state') != 'adding':
                return None
            record['result'] = result
            record['result_at'] = rec.stamp(now)
            if result == 'applied':
                record['state'] = 'added'
                record['added_at'] = rec.stamp(now)
                if kinds.kind_of(record) == kinds.PRUSA:
                    record['serial_end'] = prc.serial_end(og.serial_end(serial_end))
                line = {'what': 'printer', 'how': 'added', 'name': record.get('name')}
                if connector_name:
                    line['connector_name'] = connector_name
                prc.add_due(record, record.get('added_by') or {}, [line])
            else:
                record['state'] = 'removing'
                record['why'] = result
                if result == 'already_added' and isinstance(existing, str) \
                        and prc.PRINTER_ID_RE.fullmatch(existing):
                    record['existing'] = existing
            return record

        try:
            self._update_printer(group_id, printer_id, change)
        except (_Abort, StoreUnavailable) as error:
            self.log('record_write_failed', group=group_id, connector=connector_id,
                     printer=printer_id, what=f'addition {result}', error=str(error))
            return
        self.log('printer_addition', group=group_id, connector=connector_id,
                 printer=printer_id, kind=kinds.kind_of(record), result=result,
                 **self._check_of_a_prusa(record, report))
        if kinds.kind_of(record) == kinds.PRUSA:
            self._prusa_stated((group_id, printer_id), record, (report or {}).get('version'))
        self._write_history_due(group_id, 'printer', printer_id)

    @staticmethod
    def _check_of_a_prusa(record, report):
        """For the line of a Prusa's addition: its chosen model, what PrusaLink said of itself and, when
        it did not answer as PrusaLink does, how."""
        if kinds.kind_of(record) != kinds.PRUSA:
            return {}
        report = report or {}
        said = prusalink_reading.stated(report.get('version')) or {}
        return dict(said, model=record.get('model'),
                    detail=errors.reason_text(report.get('detail'), errors.MAX_DETAIL_CHARS) or None)

    def _prusa_stated(self, printer, record, version):
        """One line `prusa_stated` when what a Prusa says of itself changed, and the first time."""
        said = prusalink_reading.stated(version)
        with self._lock:
            if said is None or self._stated.get(printer) == said:
                return
            self._stated[printer] = said
        self.log('prusa_stated', group=printer[0], connector=record.get('connector'),
                 printer=printer[1], model=record.get('model'), **said)

    def _settle_removals(self, group_id, connector_id, listed, checking):
        """Rule 6's settling: the first sync of a record's connector that neither lists the
        printer nor names it in `checking` writes the record `removing` to `ended`."""
        for printer_id in self._printers_of(group_id, connector_id, ('removing',)):
            if printer_id in listed or printer_id in checking:
                continue
            self._write_history_due(group_id, 'printer', printer_id)

            def change(record):
                if record.get('state') != 'removing':
                    return None
                return prc.ended(record)

            try:
                self._update_printer(group_id, printer_id, change)
            except (_Abort, StoreUnavailable) as error:
                self.log('record_write_failed', group=group_id, connector=connector_id,
                         printer=printer_id, what='settled', error=str(error))
                continue
            self.log('printer_settled', group=group_id, connector=connector_id,
                     printer=printer_id)

    def _kept_check(self, group_id, connector_id, listed, checking, unserved=frozenset()):
        """At the first sync of a new pairing (rule 9), each printer `added` it kept that the
        sync does not list ends `not_on_connector`, so that no printer stays on the page that
        is in no settings file. One the connector cannot serve as it is (`unserved`) stays to
        be checked at the first sync of one that can."""
        record = self._connector_record(group_id, connector_id) or {}
        kept = record.get('kept_check')
        if not kept:
            return
        later = [printer_id for printer_id in kept if printer_id in unserved] or None
        if later == kept:
            return
        for printer_id in kept:
            if printer_id in listed or printer_id in checking or printer_id in unserved:
                continue

            def change(printer):
                if printer.get('state') != 'added' or printer.get('connector') != connector_id:
                    return None
                printer['why'] = 'not_on_connector'
                printer['removed_at'] = rec.stamp(self.clock.now())
                return prc.ended(printer)

            try:
                self._update_printer(group_id, printer_id, change)
            except (_Abort, StoreUnavailable):
                continue
            self._end_removed_jobs(group_id, printer_id, {}, None)
            self.log('printer_not_on_connector', group=group_id, connector=connector_id,
                     printer=printer_id)

        def clear(record):
            if not record.get('kept_check'):
                return None
            record['kept_check'] = later
            return record

        try:
            self._update_connector(group_id, connector_id, clear)
        except (_Abort, StoreUnavailable):
            pass

    def forget_for(self, connector):
        """The sync answer's `forget`: each printer record of this connector `removing`, of a
        kind it can serve."""
        unserved = self._unserved(*connector)
        return [pid for pid in self._printers_of(connector[0], connector[1], ('removing',))
                if pid not in unserved]

    def additions_for(self, connector):
        """The additions to hand this connector (rule 2): each whose values this relay holds
        and whose record, read from the store for this answer, is `adding` and names this
        connector; otherwise its values are dropped."""
        group_id, connector_id = connector
        with self._lock:
            held = [(pid, a) for (gid, pid), a in self._additions.items()
                    if gid == group_id and a.connector == connector_id]
        given = []
        for printer_id, addition in sorted(held, key=lambda item: item[0]):
            record = self._fresh_printer(group_id, printer_id)
            if record is None or record.get('state') != 'adding' \
                    or record.get('connector') != connector_id:
                with self._lock:
                    self._additions.pop((group_id, printer_id), None)
                continue
            if not self.serves(group_id, record):
                continue
            entry = {'id': addition.addition, 'printer': printer_id, 'add': True}
            if kinds.kind_of(record) == kinds.PRUSA:
                entry['kind'] = kinds.PRUSA
                if self._lists(connector, kinds.MODELS_ABILITY):
                    entry['model'] = pr.listed_model(record.get('model'))
            given.append(dict(entry, values=dict(addition.values)))
        return given

    def _lists(self, connector, ability):
        with self._lock:
            heard = self._heard.get(tuple(connector))
            return heard is not None and ability in heard.abilities

    def connector_may_hold(self, connector):
        """May this connector's sync be held, beside each of its printers' word? Not while an
        addition, a removal (`forget`) or a connection change waits for it; what waits for a
        printer of a kind it cannot serve is never given to it, and keeps nothing waiting."""
        group_id, connector_id = connector
        if (self._connector_record(group_id, connector_id) or {}).get('state') == 'moved':
            return False            # moved since its request was let in: nothing wakes it here
        unserved = self._unserved(group_id, connector_id)
        with self._lock:
            if any(gid == group_id and a.connector == connector_id and pid not in unserved
                   for (gid, pid), a in self._additions.items()):
                return False
        if self.forget_for(connector) or self.values_asked(connector) \
                or self.pictures.waiting(*connector):
            return False
        return not any(self.change_waiting((group_id, pid))
                       for pid in self._printers_of(group_id, connector_id)
                       if pid not in unserved)

    def connector_ping(self, connector):
        """The connector's status command's answer: `online` when one of its printers'
        snapshots is fresh, `waiting` while none of its printers has been heard."""
        answers = [self.engine.ping((connector[0], printer_id))
                   for printer_id in self._printers_of(*connector)]
        heard = [a for a in answers if not a.get('waiting')]
        return {'ok': True, 'waiting': not heard,
                'online': any(a.get('online') for a in heard)}

    def connector_name_of(self, connector):
        return (self._connector_record(*connector) or {}).get('name')

    # -- the relay's round for the records ---------------------------------------------------

    def _undo_uncollected(self, group_id, group, now):
        """A pairing whose token was not collected within `token_collection_s` is undone: a
        new record is deleted, and a pairing that replaced an earlier one puts that one back
        (`before_pairing`)."""
        def uncollected(record):
            return (record is not None and record.get('state') == 'paired'
                    and record.get('token_collected_at') is None
                    and now - rec.seconds_of(record['paired_at'])
                    >= self.settings.token_collection_s)

        with self._lock:
            waiting = [cid for cid, record in group.connectors.items() if uncollected(record)]
        for connector in waiting:
            record = self._fresh_connector(group_id, connector) if self._others_may_write() \
                else self._connector_record(group_id, connector)
            if not uncollected(record):
                continue
            before = record.get('before_pairing')
            try:
                if isinstance(before, dict):
                    def change(current, before=before):
                        if not uncollected(current):
                            return None
                        restored = dict(before)
                        restored['history_due'] = current.get('history_due')
                        if current.get('history_waiting'):
                            restored['history_waiting'] = current['history_waiting']
                        return restored
                    self._update_connector(group_id, connector, change)
                else:
                    with self._lock:
                        seen = group.moves.get(('connector', connector), 0)
                    self.store.delete(prc.connector_name(group_id, connector))
                    self._written(group_id, group, 'connector', connector, seen, None, None)
            except (_Abort, StoreUnavailable) as error:
                self.log('record_remove_failed', group=group_id, connector=connector,
                         error=str(error))
                continue
            self.log('pairing_undone', group=group_id, connector=connector,
                     why='the connector did not collect its token within '
                         f'{int(self.settings.token_collection_s // 60)} minutes')

    def _printers_round(self, group_id, group, now):
        """A round's work for the group's records: the upgrade tried again, the paired-printer
        record of before removed once the overlap is over, each addition past its ten minutes
        expired (rule 5), each removal completed (rules 6 and 9), each history entry due
        written, each ended record past its day deleted (rule 7). Every step safe to repeat;
        a store that fails is a line and the next round goes on."""
        try:
            self._upgrade(group_id, group)
            self._end_of_overlap(group_id, group)
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, what='upgrade', error=str(error))
        with self._lock:
            printers = [rec.copied(r) for r in group.printers.values()]
            connectors = [rec.copied(r) for r in group.connectors.values()]
        for record in printers:
            printer_id = record['printer']
            try:
                if record.get('state') == 'adding':
                    asked = rec.seconds_of(record.get('asked_at'))
                    if asked is not None and now - asked >= self.settings.connection_change_hold_s:
                        self._expire_addition(group_id, printer_id, now)
                elif record.get('state') == 'removing':
                    self._complete_printer(group_id, printer_id)
                elif record.get('state') == 'ended':
                    at = rec.seconds_of(record.get('removed_at')) \
                        or rec.seconds_of(record.get('result_at'))
                    if at is None or now - at >= prc.ENDED_KEEP_S:
                        with self._lock:
                            seen = group.moves.get(('printer', printer_id), 0)
                        self.store.delete(prc.printer_name(group_id, printer_id))
                        self._written(group_id, group, 'printer', printer_id, seen, None, None)
                        self.log('printer_record_removed', group=group_id, printer=printer_id,
                                 why='a day after it ended')
                if record.get('state') in ('added', 'removing') and (
                        record.get('history_due') or record.get('history_waiting')):
                    self._write_history_due(group_id, 'printer', printer_id)
            except StoreUnavailable as error:
                self.log('record_write_failed', group=group_id, printer=printer_id,
                         what='round', error=str(error))
        for record in connectors:
            try:
                if record.get('state') == 'removed':
                    self._complete_connector(group_id, record['connector'])
                elif self.moving.due(record):
                    self.moving.finish(group_id, record['connector'])
                elif record.get('history_due') or record.get('history_waiting'):
                    self._write_history_due(group_id, 'connector', record['connector'])
            except StoreUnavailable as error:
                self.log('record_write_failed', group=group_id, connector=record['connector'],
                         what='round', error=str(error))
        with self._lock:
            for key, held in list(self._additions.items()):
                if key[0] == group_id and \
                        now - held.held_at >= self.settings.connection_change_hold_s:
                    del self._additions[key]

    def _expire_addition(self, group_id, printer_id, now):
        """Rule 5: an addition 600 s past its first request, with no result, ends `removing`
        with `not_added`; a conditional write, so that of it and a completion exactly one
        wins."""
        def change(record):
            asked = rec.seconds_of(record.get('asked_at'))
            if record.get('state') != 'adding' or asked is None \
                    or now - asked < self.settings.connection_change_hold_s:
                return None
            record.update({'state': 'removing', 'why': 'not_added', 'result': 'not_added',
                           'result_at': rec.stamp(now)})
            return record

        try:
            written = self._update_printer(group_id, printer_id, change)
        except _Abort:
            return
        with self._lock:
            self._additions.pop((group_id, printer_id), None)
        if written.get('state') == 'removing':
            self._wake_connector(group_id, written.get('connector'))
            self.log('printer_addition', group=group_id, connector=written.get('connector'),
                     printer=printer_id, kind=kinds.kind_of(written), result='not_added')

    # -- the paired-printer record of before (the moment this ships) --------------------------

    def _upgrade(self, group_id, group):
        """At a group's first reading (`start()`, `take_up()`, any call), a paired-printer
        record of before with no printer connector record for its connector becomes one, and
        a printer record (`added`, the id of the rule as built, the moved fields), each written
        `if_absent`; each delivery job record of the group gains `printer`. A refused write is
        tried again at each round. Line `printer_record_upgraded`."""
        with self._lock:
            legacy = rec.copied(group.legacy)
        if not isinstance(legacy, dict) or not connector_key(legacy.get('connector')):
            return
        connector = legacy['connector']
        printer_id = og.printer_id(group_id, connector, legacy.get('paired_at'))
        with self._lock:
            done = connector in group.connectors and printer_id in group.printers
        if done:
            self._upgrade_deliveries(group_id, printer_id, connector)
            return
        try:
            paired_by = legacy.get('paired_by') if isinstance(legacy.get('paired_by'), dict) \
                else {}
            system = og.system(legacy.get('connector_os'))
            owner = _printer_text(paired_by.get('name')) or 'Someone'
            name = (f"{owner}'s {system} computer" if system else f"{owner}'s computer")
            name = name[:prc.MAX_NAME_CHARS].strip()
            connector_record = {
                'format': rec.FORMAT, 'group': group_id, 'connector': connector, 'name': name,
                'state': 'paired', 'revision': 1, 'paired_by': rec.copied(paired_by) or None,
                'paired_at': legacy.get('paired_at'), 'code_hash': legacy.get('code_hash'),
                'token_collected_at': legacy.get('token_collected_at'),
                'token_key': legacy.get('token_key'), 'silent_since': legacy.get('silent_since'),
                'connector_os': legacy.get('connector_os'), 'upgraded_printer': printer_id,
                'renamed_by': None, 'renamed_at': None, 'history_due': None}
            known = pr.model_name(legacy.get('printer_model'), legacy.get('printer_serial'))
            moved = {key: rec.copied(legacy.get(key)) for key in prc.MOVED}
            printer_record = dict({
                'format': rec.FORMAT, 'group': group_id, 'printer': printer_id,
                'addition': None, 'connector': connector,
                'name': f'Bambu Lab {known}' if known else prc.UNNAMED, 'state': 'added',
                'why': None, 'result': None, 'result_at': None, 'asked_at': None,
                'revision': 1, 'added_by': rec.copied(paired_by) or None,
                'added_at': legacy.get('paired_at'), 'renamed_by': None, 'renamed_at': None,
                'removed_by': None, 'removed_at': None, 'history_due': None,
                'serial_end': prc.serial_end(legacy.get('printer_serial')),
                'model': prc.long_model(known), 'nozzle': None, 'nozzles': [],
                'changed_by': None, 'changed_at': None, 'upgrade_copy': moved}, **moved)
            self._write_new(group_id, 'connector', connector, connector_record)
            self._write_new(group_id, 'printer', printer_id, printer_record)
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     printer=printer_id, what='upgrade', error=str(error))
            return
        self.log('printer_record_upgraded', group=group_id, connector=connector,
                 printer=printer_id)
        self._upgrade_deliveries(group_id, printer_id, connector)

    def _upgrade_deliveries(self, group_id, printer_id, connector):
        """Each delivery job record of the group without `printer` gains it."""
        with self._lock:
            deliveries = [d for d in self._deliveries.values() if d.group == group_id
                          and d.connector == connector
                          and (d.printer_filled or d.record.get('printer') is None)]
        for delivery in deliveries:
            def change(record):
                record['printer'] = printer_id
                return record
            try:
                self._update(delivery, change)
            except StoreUnavailable:
                continue                   # read as `upgraded_printer` meanwhile
            delivery.printer_filled = False

    def _end_of_overlap(self, group_id, group):
        """At the end of the overlap (`overlap_s`), the moved fields are copied again from the
        paired-printer record when it changed since the first copy (written by the previous
        front server), and the record, which holds the whole serial number, is removed. A
        refused removal is tried again at each round; line `paired_printer_record_removed`."""
        with self._lock:
            legacy = rec.copied(group.legacy)
        if not isinstance(legacy, dict) or self._others_may_write():
            return
        fresh, _marker = self._read(rec.paired_name(group_id), 'paired-printer record')
        connector = (fresh or legacy).get('connector')
        printer_id = og.printer_id(group_id, connector, (fresh or legacy).get('paired_at'))
        record = self._printer_record(group_id, printer_id)
        if record is None and fresh is not None:
            return                          # the upgrade is not written yet
        if fresh is not None and record is not None:
            moved = {key: rec.copied(fresh.get(key)) for key in prc.MOVED}
            if moved != record.get('upgrade_copy'):
                def change(current, moved=moved):
                    if current.get('upgrade_copy') == moved:
                        return None
                    current.update(rec.copied(moved))
                    current['upgrade_copy'] = moved
                    return current
                try:
                    self._update_printer(group_id, printer_id, change)
                except _Abort:
                    pass
        self.store.delete(rec.paired_name(group_id))
        with self._lock:
            group.legacy, group.legacy_marker = None, None
        self.log('paired_printer_record_removed', group=group_id, connector=connector)

    @_uncounted_on_store_failure
    def send(self, asker, sliced_file, print_from: Optional[dict] = None, printer=None):
        """`POST /api/printer/deliveries`. `print_from`: the filament source's place, as the
        page sent it; None is the external spool. `printer`: the printer's id; left out, the
        group's printer when it has exactly one."""
        group = self._group(asker.group)
        printer_id, refusal = self._send_printer(asker, printer)
        if refusal is not None:
            choice = dict.fromkeys(self.SEND_CHOICE_FIELDS)
            if refusal['code'] == 'delivery.printer_not_named':
                return self._send_refused(asker, refusal, choice, slice=sliced_file.slice)
            self._log_send(choice, status=404, code=refusal['code'], group=asker.group,
                           user_key=asker.user_key, user_name=asker.user_name, via=asker.via,
                           slice=sliced_file.slice)
            return Answer(404, refusal)
        live = self._live(asker.group, printer_id) if printer_id is not None else None
        if (live is not None and live.record['slice'] == sliced_file.slice
                and live.sender_key == asker.user_key):
            limited = self._status_limited('send', asker)
            if limited is not None:
                return limited
            self._log_send(self._send_choice(asker, printer_id, sliced_file, print_from),
                           status=202, group=asker.group, user_key=asker.user_key,
                           via=asker.via, delivery=live.id, printer=printer_id, slice=sliced_file.slice,
                           repeat=True)
            return Answer(202, {'delivery': self._delivery_object(live, asker)})
        limited = self._changes_limited('send', asker)
        if limited is not None:
            return limited
        # What the plate needs, the printer offers and the relay preselects, at this moment,
        # for the line `send` alone: it decides nothing.
        choice = self._send_choice(asker, printer_id, sliced_file, print_from)
        paired = self._paired_view(asker.group, printer_id) if printer_id is not None else None
        refusal = self._send_refusal(asker, paired, live, sliced_file.needs, print_from)
        if refusal is not None:
            return self._send_refused(asker, refusal, choice, kind=kinds.kind_of(paired),
                                      slice=sliced_file.slice)
        # Past the refusals, `print_from` is None or a place of one of the two forms.
        print_from = plate_fit.place_of(print_from)
        connector = paired['connector']
        printer = (asker.group, printer_id)
        with self._lock:
            # A delivery job's id is the relay's alone, and never two jobs' at once.
            delivery_id = new_job_id()
            while delivery_id in self._deliveries or self.engine.facts(delivery_id):
                delivery_id = new_job_id()
        download = secrets.token_hex(16)
        ok, reason, _job = self.engine.claim_job(
            printer, job_id=delivery_id, download_path=self.download_path(delivery_id, download),
            filename=sliced_file.file, group_number=None, size=sliced_file.size_bytes,
            sha256=sliced_file.sha256, published=False, print_from=print_from,
            build_plate=plate_fit.other_build_plate(sliced_file.needs))
        if not ok:
            report = _without_send_stage(errors.error_report(reason))
            return self._send_refused(asker, report, choice, slice=sliced_file.slice)
        now = self.clock.now()
        record = {
            'format': rec.FORMAT, 'id': delivery_id, 'group': asker.group, 'connector': connector,
            'printer': printer_id, 'slice': sliced_file.slice, 'file': sliced_file.file,
            'size_bytes': sliced_file.size_bytes, 'sha256': sliced_file.sha256,
            'sender': person(asker),
            'description': sliced_file.description, 'sent_at': rec.stamp(now),
            'collected_at': None, 'cancel_asked_at': None, 'start_allowed_at': None,
            'start_allowed_to': None, 'start_sent_at': None, 'download': download,
            'sequence': 1, 'ended_at': None, 'ended': None, 'final_report': None,
        }
        # Each left out when unset, so that a relay of the previous deploy reads the record.
        if print_from is not None:
            record['print_from'] = print_from
        if sliced_file.needs is not None:
            record['needs'] = plate_fit.needs_object(sliced_file.needs)
        name = rec.delivery_name(asker.group, delivery_id)
        try:
            marker = self.store.put(name, rec.encode(record), if_absent=True)
        except (StoreUnavailable, ConditionFailed) as error:
            self.engine.forget_job(printer, delivery_id)
            if isinstance(error, StoreUnavailable):
                raise
            raise StoreUnavailable(f'{name} already exists') from None
        delivery = _Delivery(group=asker.group, record=record, marker=marker)
        with self._lock:
            self._deliveries[delivery_id] = delivery
            group.deliveries.add(delivery_id)
        self.engine.publish_job(printer, delivery_id)
        self._wake_connector(asker.group, connector)   # its held sync is answered now
        self._settle([delivery_id])
        self._log_send(choice, status=202, group=asker.group, user_key=asker.user_key,
                       via=asker.via,
                       delivery=delivery_id, connector=connector, printer=printer_id,
                       slice=sliced_file.slice, size_bytes=sliced_file.size_bytes)
        return Answer(202, {'delivery': self._delivery_object(delivery, asker)})

    def _send_printer(self, asker, printer):
        """(the printer a send goes to, or None when the group has none; a refusal, or None),
        the contract's refusals before `delivery.not_paired`: `delivery.printer_unknown` and
        `delivery.printer_was_removed` for a printer named, `delivery.printer_not_named` for
        none named with several. A printer named is read from the store, so that one removed
        through the other relay of a deploy is refused."""
        if printer is None:
            added = self._added_printers(asker.group)
            if len(added) > 1:
                return None, errors.report_for_code(
                    'delivery.printer_not_named',
                    detail=f'Onshape group {asker.group} has {len(added)} printers')
            return (added[0] if added else None), None
        record = self._fresh_printer(asker.group, printer) if isinstance(printer, str) else None
        if record is not None and record.get('state') == 'added':
            return printer, None
        if record is not None and record.get('removed_by'):
            answer = self._was_removed('send', asker, record, 'send')
            return None, answer.body
        shown = printer[:MAX_ID_CHARS] if isinstance(printer, str) else None
        return None, errors.report_for_code(
            'delivery.printer_unknown',
            detail=f'printer {shown} is no printer of Onshape group {asker.group} that is added')

    #: The fields of the line `send` about the choice of filament source, each `null` when
    #: there is nothing to say (contracts/relay-caller.md, "The line of a send").
    SEND_CHOICE_FIELDS = ('needs', 'sources', 'nozzle', 'preselected', 'print_from',
                          'changed')

    def _send_choice(self, asker, printer_id, sliced_file, print_from):
        """The line `send`'s six fields, from the plate's needs and the relay's reading of the
        printer's last report, by `plate_fit.choices`, the rule the printer's status
        preselects with. `sources`, `nozzle` and `preselected` are `null` with no report.
        Never raises: a fault here writes `send_choice_failed` and every field `null`, and
        changes no answer."""
        try:
            reading, can_choose = self._reading(asker, printer_id)
            return plate_fit.send_choice(
                sliced_file.needs, reading.nozzle if reading is not None else None,
                reading.sources if reading is not None else None, print_from,
                can_choose=can_choose)
        except Exception as error:      # the line must never cost the send its answer
            self.log('send_choice_failed', group=asker.group, user_key=asker.user_key,
                     slice=sliced_file.slice, error=errors.exception_text(error),
                     trace=trace_text())
            return dict.fromkeys(self.SEND_CHOICE_FIELDS)

    def _log_send(self, choice, **fields):
        """The line `send`: its fields as ever, each left out when unset, with the printer's
        kind, then the six about the choice, each named, `null` among them."""
        if fields.get('printer') is not None:
            fields['kind'] = self.kind_of((fields['group'], fields['printer']))
        kept = {key: value for key, value in fields.items() if value is not None}
        self.log_fields('send', dict(kept, **choice))

    def _send_refused(self, asker, report, choice, **fields):
        """A send refused, logged as `_refused` logs every refusal, with the choice."""
        self._log_send(choice, status=409, code=report['code'], group=asker.group,
                       user_key=asker.user_key, user_name=asker.user_name, via=asker.via,
                       **fields)
        return Answer(409, report)

    def _reading(self, asker, printer_id):
        """The relay's reading of the printer's report at its connector's last sync (None when
        there is none), and whether that connector lists `filament_sources`."""
        connector = self._connector_of((asker.group, printer_id)) if printer_id else None
        with self._lock:
            heard = self._heard.get((asker.group, connector))
            can_choose = heard is not None and 'filament_sources' in heard.abilities
        if connector is None:
            return None, False
        reading, _seen = self.engine.printer_reading((asker.group, printer_id))
        return reading, can_choose

    def _send_refusal(self, asker, paired, live, needs=None, print_from=None):
        """The report of the first thing in the way of a send, or None: the contract's
        order."""
        if paired is None:
            return _without_send_stage(errors.report_for_code(
                'delivery.not_paired', detail=f'Onshape group {asker.group} has no printer'))
        connector = paired['connector']
        key = (asker.group, paired['printer'])
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
            needs_restart = (asker.group, connector) in self._needs_restart
        if needs_restart:
            return _without_send_stage(errors.report_for_code(
                'delivery.connector_needs_restart',
                detail=f'connector {connector} synced without several_printers'))
        now = self.clock.now()
        if paired.get('token_collected_at') is None or heard is None \
                or heard.last_sync is None:
            return _without_send_stage(errors.report_for_code(
                'delivery.connector_never_reported',
                detail=f'connector {connector} has not synced since its token was collected or '
                       'since the front server started'))
        age = now - heard.last_sync
        if age > self.settings.online_s:
            return _without_send_stage(errors.report_for_code(
                'delivery.connector_silent', minutes=int(age // 60),
                detail=f'connector {connector} last synced {int(age)} s ago'))
        if not kinds.can_serve(heard.abilities, paired):
            return self._lacks_kind(asker.group, connector, 'send', printer=paired['printer'])
        reason = self.engine.refusal_for(key)
        if reason is not None:
            return _without_send_stage(errors.error_report(reason))
        if live is not None:
            return _without_send_stage(errors.report_for_code(
                'delivery.job_in_flight',
                detail=f'delivery job {live.id} of this printer has not ended'))
        reading, _seen = self.engine.printer_reading(key)
        # The printer's model against the plate and the storage card (model_families), before
        # the nozzle's.
        refusal = mf.send_refusal(paired, needs, reading=reading)
        if refusal is not None:
            return refusal
        refusal = plate_fit.nozzle_refusal(needs,
                                           reading.nozzle if reading is not None else None)
        if refusal is None:
            refusal = self._build_plate_refusal(asker.group, connector, needs)
        if refusal is not None:
            return refusal
        return plate_fit.source_refusal(
            print_from, reading.sources if reading is not None else None,
            can_choose='filament_sources' in heard.abilities)

    @_uncounted_on_store_failure
    def delivery(self, asker, delivery_id):
        retry = self._hit('progress', asker, self.settings.progress_per_minute)
        if retry is not None:
            return self._limited('delivery', asker, retry,
                                 'Too many questions about your print.',
                                 f'{self.settings.progress_per_minute} requests for delivery '
                                 f'job {delivery_id} from this user in the last minute, the '
                                 'limit')
        delivery = self._of_askers_group(asker, delivery_id)
        report = self._report(delivery)
        self.log('delivery', status=200, group=asker.group, user_key=asker.user_key,
                 delivery=delivery.id, state=report['state'], stage=report['stage'])
        return Answer(200, {'progress': self._shown_report(report, asker, delivery.id)})

    @_uncounted_on_store_failure
    def cancel(self, asker, delivery_id):
        limited = self._changes_limited('cancel', asker)
        if limited is not None:
            return limited
        delivery = self._of_askers_group(asker, delivery_id)
        answer = self._cancel_answer(asker, delivery, None)
        if answer is not None:
            return answer
        facts = self.engine.facts(delivery.id) or {}
        if facts.get('gate_passed'):
            return self._cancel_answer(asker, delivery, 'too_late' if facts.get('start_sent')
                                       else 'being_sent')
        now = self.clock.now()

        def change(record):
            if record.get('start_allowed_at') is not None:
                raise _Abort('too_late' if record.get('start_sent_at') else 'being_sent')
            if record.get('cancel_asked_at') is not None:
                return None
            record['cancel_asked_at'] = rec.stamp(now)
            return record

        try:
            self._update(delivery, change)
        except _Abort as abort:
            return self._cancel_answer(asker, delivery, abort.outcome)
        outcome = self.engine.cancel(delivery.printer, delivery.id)
        self._settle([delivery.id])
        return self._cancel_answer(asker, delivery, outcome)

    def _cancel_answer(self, asker, delivery, outcome):
        """The answer to a cancel for the engine's outcome; with None, the answer when the
        delivery job has already ended or its cancel is already marked, else None."""
        facts = self.engine.facts(delivery.id) or {}
        if outcome is None or outcome == 'final':
            if delivery.ended is not None or facts.get('final'):
                if delivery.ended is None:
                    self._settle([delivery.id])
                ended = delivery.ended or self._ending(delivery, facts)
                if ended == 'cancelled' and not delivery.record.get('stopped_by'):
                    return self._ok('cancel', asker, delivery, 200)
                return self._refused('cancel', asker, 409, errors.report_for_code(
                    'delivery.already_finished', detail=f'delivery job {delivery.id} has '
                                                        f'ended {ended}'),
                    delivery=delivery.id)
            if facts.get('cancel_requested'):
                return self._ok('cancel', asker, delivery, 202)
            if outcome is None:
                return None
        if outcome == 'cancelled':
            return self._ok('cancel', asker, delivery, 200)
        if outcome == 'cancelling':
            return self._ok('cancel', asker, delivery, 202)
        if outcome == 'too_late':
            return self._refused('cancel', asker, 409, errors.report_for_code(
                'delivery.cancel_too_late', detail=f'the start command of delivery job '
                                                   f'{delivery.id} was sent to the printer'),
                delivery=delivery.id)
        if outcome == 'being_sent':
            return self._refused('cancel', asker, 409, errors.report_for_code(
                'delivery.start_being_sent', detail=f'delivery job {delivery.id} passed the '
                                                    'start gate; the connector has not yet said '
                                                    'the command went'),
                delivery=delivery.id)
        raise UnknownDelivery(delivery.id)

    def _ok(self, call, asker, delivery, status):
        report = self._report(delivery)
        self.log(call, status=status, group=asker.group, user_key=asker.user_key,
                 delivery=delivery.id, state=report['state'], stage=report['stage'])
        return Answer(status, {'progress': self._shown_report(report, asker, delivery.id)})

    @_uncounted_on_store_failure
    def stop_following(self, asker, delivery_id):
        limited = self._changes_limited('stop_following', asker)
        if limited is not None:
            return limited
        delivery = self._of_askers_group(asker, delivery_id)
        if delivery.ended is not None:
            return self._stop_following_ended(asker, delivery)
        stopped_before = delivery.stopped_following_asked     # a repeat after a failed write
        delivery.stopped_following_asked = True
        outcome = self.engine.stop_following(delivery.printer, delivery.id)
        if outcome != 'stopped' and not (outcome == 'final' and stopped_before):
            delivery.stopped_following_asked = False
        # The end is written before the stop-following is answered; a store that does not
        # take it raises, and the page's repeat finds the delivery job ended in memory and
        # writes it then.
        self._settle([delivery.id], strict=True)
        if outcome == 'stopped':
            return self._ok('stop_following', asker, delivery, 200)
        if outcome == 'final':
            return self._stop_following_ended(asker, delivery)
        code, detail = {
            'fresh': ('delivery.still_reporting',
                      f'delivery job {delivery.id} has fresh word from the printer'),
            'not_shown': ('delivery.start_not_shown_yet',
                          f'delivery job {delivery.id} has fresh word from the printer, '
                          'which has not shown the print yet'),
            'not_started': ('delivery.not_started',
                            f'delivery job {delivery.id} has not passed the start gate'),
        }.get(outcome, (None, None))
        if code is None:
            raise UnknownDelivery(delivery.id)
        return self._refused('stop_following', asker, 409,
                             errors.report_for_code(code, detail=detail),
                             delivery=delivery.id)

    def _stop_following_ended(self, asker, delivery):
        # Called with a delivery job whose end is in its record: stop_following has settled
        # it strictly, and a write that failed or found the record gone has raised.
        if delivery.ended == 'stopped_following':
            return self._ok('stop_following', asker, delivery, 200)
        return self._refused('stop_following', asker, 409, errors.report_for_code(
            'delivery.already_finished', detail=f'delivery job {delivery.id} has ended '
                                                f'{delivery.ended}'), delivery=delivery.id)

    @_uncounted_on_store_failure
    def mine(self, asker, configurations=None):
        """`GET /api/printer/mine`: the user's delivery jobs in the asker's group. With
        `configurations`, in each of these ids: `lives` holds each one's in this order, `live`
        the latest sent and `last_print` the last ended of them all, each with
        `configuration` and `printer`, the id of the one it was sent to; counted once."""
        limited = self._status_limited('mine', asker)
        if limited is not None:
            return limited
        lives, ended = [], []
        for group_id in [asker.group] if configurations is None else configurations:
            self._live(group_id)                   # an end the engine holds is written
            own = [d for d in self._of_group(group_id) if d.sender_key == asker.user_key]
            lives += sorted((d for d in own if d.ended is None),
                            key=lambda d: (d.record['sent_at'], d.id))
            ended += self._under_pairing(self._group(group_id), own)
        live = max(lives, key=lambda d: (d.record['sent_at'], d.id)) if lives else None
        last = self._ended_within_keep(ended, self.clock.now())

        def shown(delivery):
            if delivery is None:
                return None
            shown = self._delivery_object(delivery, replace(asker, group=delivery.group))
            return shown if configurations is None else dict(
                shown, configuration=delivery.group, printer=delivery.printer_id)

        body = {'live': shown(live), 'lives': [shown(d) for d in lives],
                'last_print': shown(last)}
        self.log('mine', status=200, group=asker.group, user_key=asker.user_key,
                 delivery=live.id if live is not None else None)
        return Answer(200, body)

    def subscribe(self, asker, delivery_id, listener):
        delivery = self._of_askers_group(asker, delivery_id)
        subscription = Subscription(self, delivery.id, listener, asker)
        first = self._report(delivery)
        subscription.first = self._shown_report(first, asker, delivery.id)
        subscription._last = first['sequence']
        # This line is written between `first` and joining the list, outside the lock: the
        # tests run a sync from the log function here to make a report in that window.
        self.log('subscribe', status=200, group=asker.group, user_key=asker.user_key,
                 delivery=delivery.id, sequence=first['sequence'])
        if first['state'] in dl.FINAL:
            subscription._closed = True
            return subscription
        with self._lock:
            if self._stopped:
                stopped = True
            else:
                stopped = False
                self._subscriptions.setdefault(delivery.id, []).append(subscription)
        if stopped:
            subscription._give(None)
            return subscription
        # A report made between `first` and joining the list is handed over now.
        facts = self.engine.facts(delivery.id)
        if facts is not None and facts['sequence'] > first['sequence']:
            self._settle([delivery.id])
            if facts['final']:
                try:
                    report = dict(facts['report'], sliced_file_kept=self._kept(delivery))
                except StoreUnavailable:
                    report = None
            else:
                report = facts['report']
            subscription._give(report)
        return subscription

    # -- what the front server asks for itself ----------------------------------------

    def slice_use(self, group_id, slice_id):
        self._live(group_id)                       # an end the engine holds is written
        same = [d for d in self._of_group(group_id) if d.record['slice'] == slice_id]
        ends = [rec.seconds_of(d.record['ended_at']) for d in same if d.record.get('ended_at')]
        return SliceUse(live=any(d.ended is None for d in same),
                        last_ended_at=max(ends) if ends else None)

    def previous_key_connectors(self):
        if self._keys.previous is None:
            return []
        fingerprint = rec.key_fingerprint(bytes(self._keys.previous))
        found = []
        for name in self.store.list(prc.CONNECTORS_PREFIX):
            record, _marker = self._read(name, 'printer connector record')
            if (record is not None and record.get('state') == 'paired'
                    and record.get('token_key') == fingerprint):
                found.append({'group': record['group'], 'connector': record['connector'],
                              'name': record.get('name')})
        return found

    # -- what the connector's requests use (connector_app.py) --------------------------------

    @staticmethod
    def download_path(delivery_id, download):
        return f'/printer/download/{delivery_id}/{download}'

    def _serializer(self, key):
        return URLSafeSerializer(bytes(key), salt=TOKEN_SALT)

    def issue_token(self, connector, group_id, paired_at):
        """The connector's token: its connector id, its group and the `paired_at` of the pairing
        it was issued for, signed with the current key. The pairing's time makes each
        pairing's token its own, so that a token of an earlier pairing of the same connector
        into the same group never works again once it is unpaired."""
        return self._serializer(self._keys.current).dumps(
            {'connector': connector, 'group': group_id, 'paired': paired_at})

    def read_token(self, token):
        """(connector, group) for a token signed with either secret key, else None."""
        found = self.read_token_and_key(token)
        return found[:2] if found is not None else None

    def read_token_and_key(self, token):
        """(connector, group, which, paired_at) for a token signed with either secret key,
        `which` being 'current' or 'previous', `paired_at` None for a token issued before
        tokens named their pairing; else None."""
        if not isinstance(token, str) or not token:
            return None
        for which, key in (('current', self._keys.current), ('previous', self._keys.previous)):
            if key is None:
                continue
            try:
                payload = self._serializer(key).loads(token)
            except Exception:       # a bad signature or payload is just "no"
                continue
            if (isinstance(payload, dict) and connector_key(payload.get('connector'))
                    and isinstance(payload.get('group'), str) and payload['group']):
                paired = payload.get('paired')
                return (payload['connector'], payload['group'], which,
                        paired if isinstance(paired, str) else None)
        return None

    def key_used(self, connector, group_id, which, route, paired_at=None, named=None):
        """After a token has passed the gate. A token under the previous key writes a
        `previous_key_used` line, and a token that names no pairing (issued before tokens
        did) or a configuration its connector was moved from (`named`, where `group_id` is
        the one it is in) a `token_reissued` line; each returns the new token, signed with the
        current key, that the sync's answer hands the connector. A token under the current key moves
        its group's paired-printer record's `token_key` to the current key when it still
        shows another: the connector has saved its new token. A store that refuses that write
        is a `record_write_failed` line, and the next request tries again."""
        self._group(group_id)
        paired = self._connector_record(group_id, connector)
        was_moved = named not in (None, group_id)
        if which == 'previous' or paired_at is None or was_moved:
            pairing = paired.get('paired_at') if paired is not None else None
            if which == 'previous':
                self.log('previous_key_used', connector=connector, group=group_id, route=route)
            else:
                self.log('token_reissued', connector=connector, group=group_id, route=route,
                         why='the printer connector was moved' if was_moved
                         else 'the token named no pairing')
            return self.issue_token(connector, group_id, pairing)
        current = rec.key_fingerprint(bytes(self._keys.current))
        if paired is None or paired.get('token_key') == current:
            return None
        was = paired.get('token_key')

        moved = []          # empty when another process moved it first

        def change(record):
            moved.clear()
            if record.get('state') != 'paired' or record.get('token_key') == current:
                return None
            record['token_key'] = current
            moved.append(record)
            return record

        try:
            self._update_connector(group_id, connector, change)
        except _Abort:
            return None
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector, what='token_key',
                     error=str(error))
            return None
        if moved:
            self.log('token_key_moved', connector=connector, group=group_id, was=was,
                     token_key=current)
        return None

    def heard(self, printer, agent, listed, *, sync=False):
        """A request of the connector of this printer (`(group, connector)`) passed the gate,
        listing the abilities `listed` (each request's list replaces the last). `listed` has no
        default: a caller that left it out would wipe the connector's abilities."""
        now = self.clock.now()
        with self._lock:
            heard = self._heard.setdefault(printer, _Heard())
            heard.any_at = now
            code = code_from_agent(agent)
            heard.code_of, heard.build_time = code['code_of'], code['build_time']
            heard.abilities = frozenset(listed)
            if sync:
                heard.last_sync = now

    def read_report(self, printer, body):
        """The relay's reading of the printer's report a sync's body carries
        (printer_reading.read), or None when the body carries none: a connector of the
        previous version, shown as it reports. A connector that lists `fault_codes` always
        sends `printer_report`, `null` before the printer's first message."""
        if not isinstance(body, dict) or 'printer_report' not in body:
            return None
        unread = self._unread.for_printer(group=printer[0], connector=self._connector_of(printer))
        record = self._printer_record(*printer) if printer_key(printer) else None
        if kinds.kind_of(record) == kinds.PRUSA:
            report = bounded_report(body.get('printer_report'))
            self._prusa_stated(printer, record, (report or {}).get('version'))
            return prusalink_reading.read(report, unread, pr.listed_model(record.get('model')))
        printer_object = body.get('printer')
        printer_object = printer_object if isinstance(printer_object, dict) else {}
        # The fault tables' key, by model (model_families.table_key): no sync of several
        # printers names any character of a serial number.
        key = mf.table_key(printer_object.get('model'), printer_object.get('serial'))
        return pr.read(bounded_report(body.get('printer_report')), key, unread)

    def values_asked(self, connector):
        """The asks for a printer's three values to put in this connector's sync answer
        (printer_values.asks_for), this relay's own only, for printers of a kind it can serve;
        `[]` when none."""
        asked = pv.asks_for(connector[0], connector[1], relay=self)
        unserved = self._unserved(*connector) if asked else ()
        return [ask for ask in asked if ask['printer'] not in unserved]

    @_uncounted_on_store_failure
    def printer_values(self, asker, printer):
        """`GET /api/printer/printers/<id>/values` (contracts/relay-caller.md, To be built):
        the user's questions a minute, the printer record `added` in the asker's group (read
        from the store), then printer_values.fetch with its connector and the connector's
        name. Never retried here."""
        limited = self._status_limited('printer_values', asker)
        if limited is not None:
            return limited
        self._group(asker.group)
        record = self._fresh_printer(asker.group, printer) if isinstance(printer, str) else None
        if record is None or record.get('state') != 'added':
            shown = printer[:MAX_ID_CHARS] if isinstance(printer, str) else None
            return self._refused('printer_values', asker, 404, errors.report_for_code(
                'delivery.printer_unknown',
                detail=f'printer {shown} is no printer of Onshape group {asker.group} that is added'))
        if self.connector_online(asker.group, record['connector']) \
                and not self.serves(asker.group, record):
            return self._refused('printer_values', asker, 409, self._lacks_kind(
                asker.group, record['connector'], 'values', printer=printer), printer=printer)
        name = (self._connector_record(asker.group, record['connector']) or {}).get('name')
        return pv.fetch(self, asker, printer, record['connector'], name)

    def printer_is_added(self, group_id, connector, printer_id):
        """For the day's ceiling (telemetry.Intake.printer_added): is this printer's record
        `added` on this connector, in memory? Never raises."""
        try:
            record = self._printer_record(group_id, printer_id)
        except Exception:          # telemetry must never fail on it
            return False
        return bool(record is not None and record.get('state') == 'added'
                    and record.get('connector') == connector)

    def answer_printer_values(self, printer, body):
        """A connector's answer to an ask for the three values (printer_values.answer): True
        when an ask this relay holds took it."""
        return pv.answer(printer[0], printer[1], body, self.log)

    def sync_printers(self, connector_key_):
        """The sync answer's `printers` for a connector (`(group, connector)`,
        contracts/connector-relay.md, To be built): each of its printers `added`, by id, with
        its name for the connector's screen, a Prusa's `kind` and its family's facts
        (model_families.printer_family); none of a kind the connector cannot serve."""
        group_id, connector = connector_key_
        listed = []
        for printer_id in self._printers_of(group_id, connector):
            record = self._printer_record(group_id, printer_id) or {}
            if not self.serves(group_id, record):
                continue
            entry = {'printer': printer_id, 'name': record.get('name')}
            if kinds.kind_of(record) == kinds.PRUSA:
                entry['kind'] = kinds.PRUSA
            listed.append(dict(entry, printer_family=mf.printer_family(record.get('model'))))
        return listed

    def start_answered(self, answer):
        """The code a printer's answer to the start ends its delivery job with
        (model_families.start_refusal), or None."""
        return mf.start_refusal(answer)

    @_uncounted_on_store_failure
    def ask_picture(self, asker, printer):
        """`POST /api/printer/printers/<id>/pictures` (contracts/relay-caller.md, "Camera
        pictures"): the user's asks a minute, the printer's record, then camera_pictures."""
        retry = self._hit('pictures', asker, self.settings.pictures_per_minute)
        if retry is not None:
            return self._limited('ask_picture', asker, retry, 'Too many camera pictures.',
                                 f'{self.settings.pictures_per_minute} pictures asked for by '
                                 'this user in the last minute, the limit')
        self._group(asker.group)
        record = self._fresh_printer(asker.group, printer) if isinstance(printer, str) else None
        if record is None or record.get('state') != 'added':
            shown = printer[:MAX_ID_CHARS] if isinstance(printer, str) else None
            return self._refused('ask_picture', asker, 404, errors.report_for_code(
                'delivery.printer_unknown',
                detail=f'printer {shown} is no printer of Onshape group {asker.group} that is added'))
        name = (self._connector_record(asker.group, record['connector']) or {}).get('name')
        return self.pictures.ask(asker, record, name)

    def picture(self, asker, printer, picture):
        """`GET /api/printer/printers/<id>/pictures/<picture>`: camera_pictures, for the asker
        only."""
        limited = self._status_limited('picture', asker)
        return limited if limited is not None else self.pictures.fetch(asker, printer, picture)

    def _heard_from(self, group_id, connector):
        """Whether the relay heard a request of the connector since it started."""
        with self._lock:
            heard = self._heard.get((group_id, connector))
            return heard is not None and heard.any_at is not None

    def kind_of(self, printer):
        """The kind of a printer (`(group, printer id)`)."""
        return kinds.kind_of(self._printer_record(*printer) if printer_key(printer) else None)

    def failure_variant(self, printer, detail):
        """The sentence of a print's failure at a printer, by its kind (kinds.failure_variant)
        and a Bambu Lab printer's own answer (model_families.failure_variant)."""
        record = self._printer_record(*printer) if printer_key(printer) else None
        if kinds.kind_of(record) == kinds.PRUSA:
            return kinds.failure_variant(record, detail)
        return mf.failure_variant((record or {}).get('model'), detail)

    def connector_online(self, group_id, connector):
        """Whether this relay heard a sync of the connector within `online_s`, in memory."""
        with self._lock:
            heard = self._heard.get((group_id, connector))
            last_sync = heard.last_sync if heard is not None else None
        return last_sync is not None and self.clock.now() - last_sync <= self.settings.online_s

    def connector_can(self, connector_id: str, ability: str) -> bool:
        """Did this connector list `ability` in the last request the relay heard from it? False
        while it has not been heard from since the relay started. A connector id belongs to one
        group at a time; should this process have heard it under two, its latest request
        counts."""
        with self._lock:
            heard = [h for (_group, connector), h in self._heard.items()
                     if connector == connector_id and h.any_at is not None]
        if not heard:
            return False
        return ability in max(heard, key=lambda h: h.any_at).abilities

    def offer(self, body, agent, token=None, address=None, *, listed=frozenset()):
        """A connector offers its pairing code, with the earlier pairing it holds
        (`pairing`), and the abilities it lists (`listed`), kept once the offer collects its
        token. Returns (answer, connector, group, why): the answer that gives the token
        (`{"token", "connector_name", "kept", "earlier_removed"}`) when a printer connector
        record of a group names this connector and holds the code's hash, else None with `why`
        the log's code for it (`not_paired`)."""
        code = normalize_code(body.get('code'))
        if code is None:
            return None, None, None, 'not_paired'
        connector = connector_key(body.get('connector')) or connector_id_for_code(code)
        earlier = body.get('pairing')
        earlier = ((earlier['group'], earlier['paired_at'])
                   if isinstance(earlier, dict) and isinstance(earlier.get('group'), str)
                   and isinstance(earlier.get('paired_at'), str) else None)
        hashed = rec.code_hash(code)
        now = self.clock.now()
        with self._lock:
            if hashed in self._used:
                # A code is used once: offered again, it is not on offer.
                return None, connector, None, 'not_paired'
        hashes = self._index()
        with self._lock:
            # The first offer of this code by this connector, whatever else it offered in
            # between: other codes under the same connector id never restart its count.
            first = self._first_offers.get((connector, hashed))
            first_at = first[0] if first is not None else now
            self._first_offers[(connector, hashed)] = (first_at, now)
            # A new code from the same connector id and the same address replaces its earlier
            # ones (the connector shows only its newest); one from another address never does.
            for (other, other_hash), offered in list(self._offers.items()):
                if (other == connector and other_hash != hashed and address is not None
                        and offered.address == address):
                    del self._offers[(other, other_hash)]
            self._offers[(connector, hashed)] = _Offer(hashed, now, first_at, address, earlier)
        found = hashes.get(hashed)
        if (found is None or found[1] != connector) and self._others_may_write():
            # A pairing made through another front server alive at the same time (a deploy)
            # is in the store, not in the index: it is read afresh before the answer.
            with self._lock:
                self._drop_index()
            found = self._index().get(hashed)
        if found is None or found[1] != connector:
            return None, connector, None, 'not_paired'
        group_id = found[0]
        self._group(group_id)
        key = rec.key_fingerprint(bytes(self._keys.current))
        made, replaced = [], []

        def change(record):
            made.clear()
            if record.get('code_hash') != hashed or record.get('state') != 'paired':
                raise _Abort('changed')
            if now - rec.seconds_of(record['paired_at']) >= self.settings.token_collection_s:
                # Past the fifteen minutes the round undoes such a pairing in: never collected
                # now, whether or not the round has reached it.
                raise _Abort('late')
            replaced.clear()
            replaced.append(record.get('before_pairing'))
            record['code_hash'] = None
            record['token_collected_at'] = rec.stamp(now)
            record['token_key'] = key
            record['before_pairing'] = None
            # The printers kept under the new pairing: at its first sync, one of them the
            # connector does not list ends `not_on_connector` (rule 9).
            record['kept_check'] = self._printers_of(group_id, connector)
            made.append(record)
            return record

        try:
            self._update_connector(group_id, connector, change)
        except _Abort:
            return None, connector, group_id, 'not_paired'
        with self._lock:
            for offered in [k for k in self._offers if k[0] == connector]:
                del self._offers[offered]
            self._used.add(hashed)
        # Heard from as the group's connector from the offer that collects its token on; the
        # offers before it are a stranger's (the printer object's `connector` is null until
        # then).
        self.heard((group_id, connector), agent, listed)
        earlier_removed = False
        if earlier is not None:
            # The earlier pairing's record, `removed` with that pairing, followed through its
            # moves: in this same group, the record the new pairing replaced; in another, the
            # record there.
            def read(place):
                if place == group_id:
                    return replaced[0] if replaced else None
                return self._read(prc.connector_name(place, connector),
                                  'printer connector record')[0] if place else None

            _place, before = self.moving.follow(earlier[0], read)
            earlier_removed = bool(isinstance(before, dict)
                                   and before.get('state') == 'removed'
                                   and before.get('removed_pairing') == earlier[1])
        answer = {'token': self.issue_token(connector, group_id, made[0]['paired_at']),
                  'connector_name': made[0].get('name'),
                  'kept': [pid for pid in made[0].get('kept_check') or []
                           if kinds.can_serve(listed, self._printer_record(group_id, pid))],
                  'earlier_removed': earlier_removed}
        return answer, connector, group_id, None

    def find_download(self, delivery_id):
        """The delivery job a fetch names, reading its group's records when they are not
        in memory (a fetch after a restart, before the connector's next sync)."""
        if not isinstance(delivery_id, str) or not DELIVERY_ID_RE.fullmatch(delivery_id):
            return None
        with self._lock:
            delivery = self._deliveries.get(delivery_id)
        if delivery is not None:
            return delivery
        for name in self.store.list(rec.DELIVERIES_PREFIX):
            if name.endswith(f'/{delivery_id}.json'):
                record, _marker = self._read(name, 'delivery job\'s record')
                if record is not None and isinstance(record.get('group'), str):
                    self._group(record['group'])
                    with self._lock:
                        return self._deliveries.get(delivery_id)
        return None

    def start_gate(self, connector, delivery_id, instance):
        """The start gate of the code as built, with its yes written to the delivery job's
        record before it is answered: a store that fails the write raises
        StoreUnavailable, and no yes is given. Of two front server processes at once, only
        the one whose write holds the record's marker gives it. `connector` is the asking
        connector's `(group, connector id)`: a job id names its printer. The printer record is
        read from the store at each ask, and a job on a printer whose record is not `added` is
        refused; a job ended by its printer's removal at its own conditional write is refused
        too, so that of a grant and that ending decided at once, exactly one wins."""
        group_id, connector_id = connector
        self._group(group_id)
        with self._lock:
            delivery = self._deliveries.get(delivery_id) if isinstance(delivery_id, str) \
                else None
            if delivery is not None and (delivery.group != group_id
                                         or delivery.connector != connector_id):
                delivery = None
        if delivery is None:
            return 'unknown'
        printer = delivery.printer
        outcome, first = self.engine.peek_start(printer, delivery_id, instance)
        if outcome == 'start':
            record = self._fresh_printer(group_id, delivery.printer_id)
            if record is None or record.get('state') != 'added' \
                    or delivery.record.get('printer_removed'):
                return 'refused'
        if outcome == 'start' and first:
            now = self.clock.now()
            name = instance[:64]

            def change(record):
                if record.get('printer_removed'):
                    raise _Abort('refused')
                if record.get('cancel_asked_at') is not None:
                    raise _Abort('cancelled')
                if record.get('start_allowed_to') is not None:
                    raise _Abort('start' if record['start_allowed_to'] == name
                                 else 'refused')
                record['start_allowed_at'] = rec.stamp(now)
                record['start_allowed_to'] = name
                return record

            try:
                self._update(delivery, change)
            except _Abort as abort:
                if abort.outcome != 'start':
                    return abort.outcome
        outcome = self.engine.grant_start(printer, delivery_id, instance)
        self._settle([delivery_id])
        return outcome

    def live_of_connector(self, printer):
        """The ids of this printer's (`(group, printer id)`) delivery jobs whose record has
        not ended: a sync settles them all, so that a repeat of a sync answered 503 writes the
        moment the first one brought, which the engine no longer counts as a change."""
        with self._lock:
            return [d.id for d in self._deliveries.values()
                    if d.printer == printer and d.ended is None]

    def job_printer(self, connector, delivery_id):
        """The printer (`(group, printer id)`) of a delivery job of this connector
        (`(group, connector id)`), or None: job ids are unique across printers."""
        with self._lock:
            delivery = self._deliveries.get(delivery_id) if isinstance(delivery_id, str) \
                else None
            if delivery is None or (delivery.group, delivery.connector) != tuple(connector):
                return None
            return delivery.printer

    def source_used(self, printer, reading):
        """After a start that named a filament source, the source the printer's report shows
        loaded is compared with the one named, once the print is going (the printer's own
        stage `printing`, or a layer printed: before that the printer may still be loading
        the filament). When they differ, one line, `filament_source_not_used`, with both
        places; nothing a user sees changes. Whether the H2S obeys the slot a start names is
        believed, not seen: this line is how a run at the printer shows it."""
        if reading is None or not reading.sources:
            return
        loaded = next((s.place for s in reading.sources if s.loaded), None)
        if loaded is None:
            return
        with self._lock:
            named = [d for d in self._deliveries.values()
                     if d.printer == printer and d.ended is None
                     and not d.source_not_used_logged
                     and isinstance(d.record.get('print_from'), dict)]
        for delivery in named:
            facts = self.engine.facts(delivery.id)
            report = (facts or {}).get('report') or {}
            if facts is None or facts['final'] or not facts['start_sent']:
                continue
            if report.get('printer_stage') != 'printing' and not (report.get('layer') or 0):
                continue
            if plate_fit.place_of(loaded) == plate_fit.place_of(delivery.record['print_from']):
                continue
            delivery.source_not_used_logged = True
            self.log('filament_source_not_used', group=delivery.group, delivery=delivery.id,
                     connector=delivery.connector, named=delivery.record['print_from'],
                     loaded=dict(loaded))

    def ack_unwritten(self, printer, delivery_id):
        """Is this a repeat of the connector's acknowledgement of a delivery job of its own
        whose moment the store did not take, which was answered 503?"""
        with self._lock:
            delivery = self._deliveries.get(delivery_id) if isinstance(delivery_id, str) \
                else None
            return (delivery_id in self._acks_unwritten and delivery is not None
                    and delivery.printer == printer)

    # -- files on the printer (contracts/connector-relay.md, `printer_file`, `remove`) ------

    def keep_printer_file(self, printer, delivery_id, name):
        """The acknowledgement of this printer's (`(group, connector)`) delivery job gave
        `name`, already checked as a plain name, for its file on the printer: it is written to
        the record with the acknowledgement's moment (`_write_moments`), as given. The relay
        holds no copy of the rule that makes the name."""
        with self._lock:
            delivery = self._deliveries.get(delivery_id)
            if delivery is not None and delivery.printer == printer:
                delivery.printer_file = name

    def _files_named(self, printer):
        """This printer's delivery jobs whose file the connector is to remove, oldest end
        first: ended, sent to it under this connector, in its configuration or in one it was
        moved from, with a `printer_file` and no `file_removed_at`. A record is removed a day
        after its delivery job ended, so a file not reported removed within that day is never
        named again."""
        group_id, printer_id = printer
        self._group(group_id)
        record = self._printer_record(group_id, printer_id) or {}
        if record.get('state') != 'added':
            return []
        named = [d for place in [group_id] + list(record.get('moved_from') or [])
                 for d in self._of_group(place)
                 if d.printer_id == printer_id
                 and d.connector == record.get('connector') and d.ended is not None
                 and isinstance(d.record.get('printer_file'), str)
                 and d.record.get('file_removed_at') is None]
        return sorted(named, key=lambda d: (rec.seconds_of(d.record.get('ended_at')) or 0.0,
                                            d.id))

    def files_to_remove(self, printer):
        """A printer's names for the sync answer's `remove`, oldest first."""
        return [d.record['printer_file'] for d in self._files_named(printer)[:MAX_FILES_TO_REMOVE]]

    def files_removed(self, printer, removed):
        """The sync body's `removed`: each name of a file the relay names that the connector
        reports removed, or not on the printer, gets `file_removed_at`. Any other name, and any
        item that is not a text, changes nothing. A write the store does not take is a line;
        the connector reports the name again at each sync while the relay names it."""
        if not isinstance(removed, list) or not removed:
            return
        names = {name for name in removed if isinstance(name, str)}
        now = self.clock.now()

        def change(record):
            if record.get('file_removed_at') is not None:
                return None
            record['file_removed_at'] = rec.stamp(now)
            return record

        for delivery in self._files_named(printer):
            if delivery.record['printer_file'] not in names:
                continue
            try:
                self._update(delivery, change)
            except RecordGone:
                continue
            except StoreUnavailable as error:
                self.log('record_write_failed', group=delivery.group, delivery=delivery.id,
                         what='file removed', error=str(error))
                continue
            self.log('printer_file_removed', group=delivery.group,
                     connector=delivery.connector, delivery=delivery.id)

    def note_ack_unwritten(self, delivery_id, *, written):
        with self._lock:
            if written:
                self._acks_unwritten.discard(delivery_id)
            elif delivery_id in self._deliveries:
                self._acks_unwritten.add(delivery_id)

    def fetch_gone(self, delivery, error):
        """The sliced file of a delivery job was gone at the connector's fetch: the delivery
        job fails unstarted with `delivery.download_failed`."""
        self.engine.finish_job(
            delivery.printer, delivery.id, ok=False,
            reason='the sliced file was gone when the connector fetched it',
            error_code='delivery.download_failed',
            detail=f'the sliced file of slice {delivery.record["slice"]} is no longer kept: '
                   f'{errors.exception_text(error)}',
            variant=self.failure_variant(delivery.printer, None))
        self._settle([delivery.id])

    @staticmethod
    def same_download(delivery, download):
        return isinstance(download, str) and hmac.compare_digest(
            delivery.record['download'].encode(), download.encode())
