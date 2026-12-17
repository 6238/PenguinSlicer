"""The relay as the contract's `Relay` (contracts/relay-caller.md), run inside its caller's
process.

    relay = Relay(store=..., sliced_files=..., clock=..., log=..., secret_keys=...,
                  settings=RelaySettings())
    relay.start()
    relay.printer(asker) -> Answer
    relay.connector_app      # the WSGI application for every path under /printer/
    relay.stop()

The relay's working memory is the engine of the code as built (`PrinterRelay` and
`Delivery`, keyed here by connector id). What must outlast a restart is in the store: the
paired-printer record of each group and a record for each delivery job, written at the
moments the contract names. The relay reads a group's records the first time a call or a
connector's request needs them and keeps them in memory; the store stays the record of truth.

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
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from itsdangerous import URLSafeSerializer

from . import abilities
from . import connection_change as cc
from . import deliveries as dl
from . import endings as en
from . import errors
from . import model_families as mf
from . import outage as og
from . import plate_fit
from . import printer_reading as pr
from . import printer_values as pv
from . import records as rec
from .contract import (MIN_KEY_BYTES, Answer, ConditionFailed, NotFound, PlateNeeds,
                       RelaySettings, SliceUse, StoreUnavailable, UnknownDelivery)
from .limits import Limit, RateLimiter
from .relay import (BOOT_RE, PrinterRelay, bounded_report, held_value, new_job_id,
                    normalize_code)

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
    """The engine's key for one printer: `(group, connector id)`, else None.

    Everything the relay holds for a printer (its job slot, its status, its held syncs, its
    last sync, its limits and its telemetry) is reached through the group as well as the
    connector, so that a paired-printer record planted in the store, or left over, never
    shares any of it with another group's: a connector id is chosen by the connector, the group
    by the relay's own signature on the token."""
    if (isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], str)
            and value[0] and connector_key(value[1])):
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


def answers_our_stop(answer, sequence):
    """Is this answer of the printer to the stop message the connector sent? The rule, in one
    place: it carries the `sequence_id` that message carried; or it carries none and says it
    came over MQTT, as the H2S's answer to a stop sent with no `sequence_id` did on Sat
    2026-12-05. A stop at the printer's screen is echoed with a `sequence_id` of its own."""
    if answer.get('sequence_id') is not None:
        return sequence is not None and answer['sequence_id'] == sequence
    return answer.get('is_from_mqtt') is True


def _stop_user(stop):
    """A print stop's `stopped_by` for the delivery job's record."""
    asked_by = stop.get('asked_by') or {}
    return {'kind': 'user', 'user_key': asked_by.get('user_key'), 'name': asked_by.get('name')}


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

    @property
    def id(self):
        return self.record['id']

    @property
    def connector(self):
        return self.record['connector']

    @property
    def printer(self):
        """The engine's key of the printer it was sent to (printer_key)."""
        return (self.group, self.record['connector'])

    @property
    def sender_key(self):
        return self.record['sender']['user_key']

    @property
    def ended(self):
        return self.record.get('ended')


@dataclass
class _Group:
    paired: Optional[dict] = None
    paired_marker: Optional[str] = None
    deliveries: set = field(default_factory=set)


@dataclass
class _Heard:
    """What the relay heard from one connector since it started (its memory only)."""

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
    the address it came from, `proof` the (group, paired_at) of the paired-printer record
    naming its connector id that the offer was proven against (its token or its code), None
    when no record named the connector id as it was offered."""

    code_hash: str
    printer_name: str
    printer_model: Optional[str]
    at: float
    first_at: float = 0.0
    address: Optional[str] = None
    proof: Optional[tuple] = None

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
        self._lock = threading.RLock()
        self._groups = {}               # group -> _Group, once its records are read
        self._deliveries = {}           # delivery id -> _Delivery
        self._heard = {}                # (group, connector id) -> _Heard
        #: (connector id, code hash) -> _Offer: each code a connector id offers is an offer of its
        #: own, so that a stranger offering under that id never displaces the connector's.
        self._offers = {}
        #: (connector id, code hash) -> (first offer, last offer): when each code a connector
        #: offers was first offered, so its fifteen minutes count from then.
        self._first_offers = {}
        self._hashes = None             # code hash -> (group, connector), once scanned
        #: connector id -> the group whose paired-printer record names it, once scanned: a
        #: connector id belongs to at most one group at any moment.
        self._connectors = None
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
        #: group -> (connector, ending, reading) of a last ending the store did not take,
        #: written again at the next round.
        self._endings_due = {}
        #: group -> the connection change the relay holds for its paired printer
        #: (connection_change.Change), in memory only (README-details.md, "A connection
        #: change").
        self._changes = {}
        #: (group, connector) -> the case of its outage this process last wrote or saw, for
        #: `printer_case` at each change of it.
        self._cases = {}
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
        self.telemetry = Intake(self)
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
        """A frozen set of the serial numbers, addresses and access codes the relay holds at
        this moment (contracts/relay-caller.md, "What the front server's Sentry sender
        reads"): each paired-printer record's `printer_serial` as loaded, the serials and
        addresses named by the syncs being answered and by the snapshots the engine keeps of
        them, and the values of the connection changes passing through or held. Memory
        only; never raises: a fault part way gives what was gathered before it."""
        found = set()
        try:
            with self._lock:
                records = [group.paired for group in self._groups.values()
                           if isinstance(group.paired, dict)]
                changes = list(self._changes.values())
                passing = [value for values in self._passing.values() for value in values]
            found.update(passing)
            for record in records:
                found.add(record.get('printer_serial'))
            for change in changes:
                found.add(change.serial)
                found.update((change.values or {}).values())
            found.update(self.engine.named_values())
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
            # A connection change's ten minutes and its hour after it ended (in memory only:
            # a relay stood down does this too, through its calls and syncs).
            self._change_step(group_id, group)
        for group_id, group in groups:
            if group.paired is not None and group.paired.get('print_stop') is not None:
                # A print stop's minute and its thirty seconds, between the syncs and the
                # status requests that also apply them.
                self._print_stop_step(group_id)
        def uncollected(paired):
            return (paired is not None and paired.get('token_collected_at') is None
                    and now - rec.seconds_of(paired['paired_at'])
                    >= self.settings.token_collection_s)

        for group_id, group in groups:
            paired = group.paired
            if uncollected(paired) and self._others_may_write():
                # The token may have been collected through the other front server: the
                # record is read again before the pairing is undone.
                self._read_group_again(group_id, group)
                paired = group.paired
            if uncollected(paired):
                try:
                    self._remove_paired(group_id, paired)
                except StoreUnavailable as error:
                    self.log('record_remove_failed', group=group_id, error=str(error))
                    continue
                self.log('pairing_undone', group=group_id, connector=paired['connector'],
                         why='the connector did not collect its token within '
                             f'{int(self.settings.token_collection_s // 60)} minutes')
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
            folders = {}
            for name in self.store.list(rec.DELIVERIES_PREFIX):
                folder = name[len(rec.DELIVERIES_PREFIX):].split('/', 1)[0]
                folders.setdefault(folder, name)
            for name in folders.values():
                record, _marker = self._read(name, 'delivery job\'s record')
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
        `online_s`), has the time of its last sync written to its group's paired-printer
        record, once: a record that holds that time already is left alone, and a store that
        refuses the write is written in the log and tried again at the next round. A connector
        not heard since the start has no time to write; the printer object then counts its
        silence "at least" from the start."""
        for group_id, group in groups:
            with self._lock:
                paired = group.paired
                connector = paired.get('connector') if paired is not None else None
                heard = self._heard.get((group_id, connector)) if connector is not None else None
                last_sync = heard.last_sync if heard is not None else None
            if (last_sync is None or paired.get('token_collected_at') is None
                    or now - last_sync <= self.settings.online_s):
                continue
            stamp = rec.stamp(last_sync)
            if paired.get('silent_since') == stamp:
                continue

            # The change made on the last attempt, empty when the record needed none (re-paired
            # with another connector, or the time already written by another process). The
            # update returns only after writing a change, so a change left here was written.
            made = []

            def change(record, connector=connector, stamp=stamp, made=made):
                made.clear()
                if record.get('connector') != connector or record.get('silent_since') == stamp:
                    return None
                record['silent_since'] = stamp
                made.append(record)
                return record

            try:
                self._update_paired(group_id, change)
            except _Abort:
                continue                          # unpaired meanwhile
            except StoreUnavailable as error:
                self.log('record_write_failed', group=group_id, connector=connector,
                         what='silent_since', error=str(error))
                continue
            if made:                              # this process wrote the time
                self.log('connector_offline', group=group_id, connector=connector,
                         silent_since=stamp)
                # An outage held: its case is the relay's own from now on.
                with self._lock:
                    previous = self._cases.get((group_id, connector))
                if previous is not None or made[0].get('printer_lost_at') is not None:
                    self._case_line(group_id, connector, og.CONNECTOR_OFFLINE, previous)

    def clear_silence(self, connector, group_id):
        """The connector has synced again: a time of silence in its group's paired-printer
        record is cleared to null. A store that refuses it is written in the log, and the
        next sync tries again (the record in memory still holds the time)."""
        group = self._group(group_id)
        with self._lock:
            paired = group.paired
            if (paired is None or paired.get('connector') != connector
                    or paired.get('silent_since') is None):
                return

        def change(record):
            if record.get('connector') != connector or record.get('silent_since') is None:
                return None
            record['silent_since'] = None
            return record

        try:
            self._update_paired(group_id, change)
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
        """Is this sync one to hold? Only an idle connector's: no job to hand it, no delivery
        job of its own that has not ended, no progress of one, and a printer that is not
        printing (nothing is held during a print, whoever started it)."""
        if job is not None or progress is not None or self._stopped:
            return False
        if self.change_waiting(printer):            # a connection change to give at once
            return False
        with self._lock:
            heard = self._heard.get(printer)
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
        paired, paired_marker = self._read(rec.paired_name(group_id), 'paired-printer record')
        found = []
        for name in self.store.list(rec.deliveries_prefix(group_id)):
            record, marker = self._read(name, 'delivery job\'s record')
            if record is not None:
                try:
                    self._check_delivery_record(record)
                except rec.Unreadable as error:
                    self.log('record_unreadable', name=name, error=str(error))
                    raise StoreUnavailable(f'{name}: {error}') from error
                found.append((record, marker))
        restore = []
        with self._lock:
            group = self._groups.get(group_id)
            if group is not None:
                return group
            group = _Group(paired=paired, paired_marker=paired_marker)
            for record, marker in found:
                delivery = _Delivery(group=group_id, record=record, marker=marker,
                                     notified=int(record.get('sequence') or 0),
                                     ended_logged=record.get('ended') is not None)
                self._deliveries[delivery.id] = delivery
                group.deliveries.add(delivery.id)
                if delivery.ended is None:
                    restore.append(delivery)
            self._groups[group_id] = group
            if paired is not None and paired.get('code_hash') and self._hashes is not None:
                self._hashes[paired['code_hash']] = (group_id, paired['connector'])
            if paired is not None and self._connectors is not None:
                self._connectors.setdefault(paired['connector'], group_id)
        for delivery in restore:
            self._restore(delivery)
        stop = paired.get('print_stop') if paired is not None else None
        if isinstance(stop, dict) and stop.get('state') == 'sent' and stop.get('job'):
            # The connector said before the restart that it told the printer to stop it.
            self.engine.print_stop_sent(stop['job'], _stop_user(stop))
        if restore:
            self._settle([d.id for d in restore])
        return group

    # -- what another front server's relay wrote (README-details.md, "Two relays at once") --

    def _read_group_again(self, group_id, group):
        """Take what the store holds of a group this relay holds in memory and another
        front server's relay wrote: a paired-printer record whose marker is not the one held
        (made, changed or removed there), and every delivery job's record not held (a send
        made there). A delivery job this relay is making itself (its engine knows it before
        its record is written) is left to that call. A store that fails leaves the memory as
        it is, with a `records_unread` line: the call goes on from what is held."""
        try:
            paired, paired_marker = self._read(rec.paired_name(group_id),
                                               'paired-printer record')
            found = []
            for name in self.store.list(rec.deliveries_prefix(group_id)):
                delivery_id = name[len(rec.deliveries_prefix(group_id)):-len('.json')]
                with self._lock:
                    held = delivery_id in self._deliveries
                if held or self.engine.facts(delivery_id) is not None:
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
        except StoreUnavailable as error:
            self.log('records_unread', group=group_id, error=str(error),
                     why='reading again what another front server may have written; the '
                         'relay goes on from what it holds')
            return False
        self._take_paired(group_id, group, paired, paired_marker)
        restore = []
        with self._lock:
            for record, marker in found:
                if record['id'] in self._deliveries:  # pragma: no cover - a race
                    continue        # another request's reading took it in between
                delivery = _Delivery(group=group_id, record=record, marker=marker,
                                     notified=int(record.get('sequence') or 0),
                                     ended_logged=record.get('ended') is not None)
                self._deliveries[delivery.id] = delivery
                group.deliveries.add(delivery.id)
                if delivery.ended is None:
                    restore.append(delivery)
        for record, _marker in found:
            self.log('record_found', group=group_id, delivery=record['id'],
                     why='written by another front server\'s relay')
        for delivery in restore:
            self._restore(delivery)
        if restore:
            self._settle([d.id for d in restore])
        return True

    def _take_paired(self, group_id, group, paired, marker):
        """Hold the paired-printer record read from the store, when it is not the one held,
        with the index of code hashes and connector ids kept to it."""
        with self._lock:
            if marker == group.paired_marker:
                return
            current = group.paired
            group.paired, group.paired_marker = paired, marker
            if self._hashes is not None:
                if current is not None and current.get('code_hash'):
                    self._hashes.pop(current['code_hash'], None)
                if paired is not None and paired.get('code_hash'):
                    self._hashes[paired['code_hash']] = (group_id, paired['connector'])
            if self._connectors is not None:
                if current is not None and self._connectors.get(current['connector']) == group_id:
                    del self._connectors[current['connector']]
                if paired is not None:
                    self._connectors[paired['connector']] = group_id
        self.log('record_found', group=group_id,
                 connector=(paired or current or {}).get('connector'),
                 paired=paired is not None, why='the paired-printer record in the store is not '
                                                'the one held')
        stop = paired.get('print_stop') if paired is not None else None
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
            self._hashes, self._connectors = None, None
        read = [self._read_group_again(group_id, group) for group_id, group in groups]
        self._reread_after_overlap = all(read)

    @staticmethod
    def _check_delivery_record(record):
        for key in ('id', 'group', 'connector', 'slice', 'file', 'sha256', 'download',
                    'sent_at'):
            if not isinstance(record.get(key), str):
                raise rec.Unreadable(f'a delivery job\'s record without {key}')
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
            if isinstance(record.get('print_from'), dict) else None)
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
                current, marker = delivery.record, delivery.marker
            new = change(copy.deepcopy(current))
            if new is None:
                return current
            try:
                written = self.store.put(name, rec.encode(new), if_marker=marker)
            except ConditionFailed:
                fresh, fresh_marker = self._read(name, 'delivery job\'s record')
                if fresh is None:
                    self._record_gone(delivery)
                    raise RecordGone(f'{name} is gone') from None
                with self._lock:
                    delivery.record, delivery.marker = fresh, fresh_marker
                continue
            with self._lock:
                delivery.record, delivery.marker = new, written
            return new
        raise StoreUnavailable(f'{name} kept changing under the relay')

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

    def _update_paired(self, group_id, change):
        """The same for a group's paired-printer record."""
        name = rec.paired_name(group_id)
        group = self._group(group_id)
        for _attempt in range(3):
            with self._lock:
                current, marker = group.paired, group.paired_marker
            if current is None:
                raise _Abort('unpaired')
            new = change(copy.deepcopy(current))
            if new is None:
                return current
            try:
                written = self.store.put(name, rec.encode(new), if_marker=marker)
            except ConditionFailed:
                fresh, fresh_marker = self._read(name, 'paired-printer record')
                with self._lock:
                    group.paired, group.paired_marker = fresh, fresh_marker
                continue
            with self._lock:
                group.paired, group.paired_marker = new, written
                if self._hashes is not None:
                    if current.get('code_hash'):
                        self._hashes.pop(current['code_hash'], None)
                    if new.get('code_hash'):
                        self._hashes[new['code_hash']] = (group_id, new['connector'])
            return new
        raise StoreUnavailable(f'{name} kept changing under the relay')

    def _remove_paired(self, group_id, paired):
        self.store.delete(rec.paired_name(group_id))
        with self._lock:
            # The printer's connection change goes with its pairing, in any state, and so
            # do the last ending (in the record) and what is held in memory toward one.
            self._changes.pop(group_id, None)
            self._endings_due.pop(group_id, None)
            heard = self._heard.get((group_id, paired['connector']))
            if heard is not None:
                heard.going, heard.end_held = None, None
            group = self._groups.get(group_id)
            if group is not None:
                group.paired, group.paired_marker = None, None
            if self._hashes is not None and paired.get('code_hash'):
                self._hashes.pop(paired['code_hash'], None)
            if self._connectors is not None and self._connectors.get(paired['connector']) == group_id:
                del self._connectors[paired['connector']]

    def _code_hashes(self):
        return self._index()[0]

    def _index(self):
        """(code hash -> (group, connector), connector id -> group): every code hash a
        paired-printer record holds, and which group's record names each connector id. Read
        from the store once, then kept by this relay's own writes. Two records naming one
        connector id (planted, or written before a connector id was kept to one group) are a
        `connector_in_two_groups` line; the one held in memory, else the first read, is the
        connector's group."""
        with self._lock:
            if self._hashes is not None and self._connectors is not None:
                return dict(self._hashes), dict(self._connectors)
        hashes, connectors, twice = {}, {}, []
        for name in self.store.list(rec.PAIRED_PREFIX):
            record, _marker = self._read(name, 'paired-printer record')
            if record is None or not isinstance(record.get('group'), str):
                continue
            if record.get('code_hash'):
                hashes[record['code_hash']] = (record['group'], record['connector'])
            connector = record.get('connector')
            if connector in connectors and connectors[connector] != record['group']:
                twice.append((connector, connectors[connector], record['group']))
            else:
                connectors[connector] = record['group']
        with self._lock:
            if self._hashes is None or self._connectors is None:
                self._hashes, self._connectors = hashes, connectors
            for group_id, group in self._groups.items():
                paired = group.paired
                if paired is None:
                    continue
                if paired.get('code_hash'):
                    self._hashes[paired['code_hash']] = (group_id, paired['connector'])
                self._connectors[paired['connector']] = group_id
            found = dict(self._hashes), dict(self._connectors)
        for connector, first, second in twice:
            self.log('connector_in_two_groups', connector=connector, group=first, other_group=second)
        return found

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
            self.log('delivery_stage', delivery=step.job_id, connector=step.code[1],
                     group=delivery.group if delivery else None,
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
                report = copy.deepcopy(facts['report'])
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
                     delivery=delivery.id, connector=delivery.connector, slice=record['slice'],
                     ended=record.get('ended') or self._ending(delivery, facts),
                     stopped_by=((facts['report'] or {}).get('stopped_by') or {}).get('kind'),
                     code=((facts['report'] or {}).get('error') or {}).get('code'),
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
            subscription._give(copy.deepcopy(report))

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
        key = f'user:{asker.user_key}'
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
                 user_key=asker.user_key, user_name=asker.user_name)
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
                 user_key=asker.user_key, user_name=asker.user_name, **fields)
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

    def _live(self, group_id):
        """The group's delivery job that has not ended, or None (there is at most one)."""
        live = [d for d in self._of_group(group_id) if d.ended is None]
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
            report = copy.deepcopy(delivery.record['final_report'])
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
                                    'you': stopped_by.get('user_key') == asker.user_key}
        if report.get('state') in dl.FINAL:
            return report
        group = self._group(asker.group)
        with self._lock:
            paired = group.paired
            stop = copy.deepcopy(paired.get('print_stop')) if paired is not None else None
            heard = self._heard.get((asker.group, paired['connector'])) \
                if paired is not None else None
            can_stop = heard is not None and 'print_stop' in heard.abilities
        if self._names(stop, delivery_id):
            report['print_stop'] = self._print_stop_shown(stop, asker)
        if report.get('at_the_printer') and can_stop:
            report['at_the_printer'] = errors.AT_THE_PRINTER_WITH_STOP
        return report

    # -- the printer object --------------------------------------------------------------

    #: The printer object's fields of a printer that cannot be connected to
    #: (contracts/wizard-front-server.md, "A printer that cannot be connected to"), each null
    #: with `no_printer`.
    UNREACHABLE_FIELDS = ('id', 'serial_end', 'address', 'address_source', 'connector_os',
                          'paired', 'outage', 'followed', 'connection_change')

    def _printer_object(self, asker, group):
        """The printer object: the fields as built, then those of a printer that cannot be
        connected to (`_unreachable_fields`), from the same paired-printer record."""
        with self._lock:
            paired = copy.deepcopy(group.paired)
        printer = self._printer_object_as_built(asker, group, paired)
        printer.update(self._unreachable_fields(asker, group, paired, printer['state']))
        printer['last_ending'] = None
        printer['printer_notice'] = None
        if paired is not None:
            now = self.clock.now()
            # The record's last ending, the same for every user of the group, in every state
            # but no_printer; a record of before has none.
            printer['last_ending'] = en.for_page(paired.get('last_ending'), asker.user_key, now)
            notice = self._notice_step((asker.group, paired['connector']), now)
            if printer['state'] == 'free' and notice is not None:
                printer['printer_notice'] = notice.as_object()
        # The model's standing and the printer's warnings (model_families).
        printer.update(mf.printer_fields(paired))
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
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
        can_stop = heard is not None and 'print_stop' in heard.abilities
        stop = paired.get('print_stop') if isinstance(paired.get('print_stop'), dict) else None
        live = self._live(asker.group)
        # Named from the paired-printer record, and from the connector's last sync this
        # process holds for what the record does not name. The one snapshot read here names
        # the printer and gives its state below: a sync that stores its snapshot while this
        # object is built (its time already the last sync's) must not give a state its name
        # was not read with ("Bambu Lab printer" shown Free, before the serial was seen).
        snapshot, _received = self.engine.printer_status((asker.group, connector))
        printer = dict(empty, name=self._shown_name(paired, snapshot),
                       pairing='complete' if paired.get('token_collected_at')
                       else 'awaiting_connector',
                       last_print=self._last_print(asker, group, now))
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
        if not snapshot:
            printer['state'] = 'not_heard_from'
            return printer
        reading, seen = self.engine.printer_reading((asker.group, connector))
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
            watching = heard.watching if heard is not None else None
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
    def _shown_name(paired, snapshot):
        """The printer's name as the printer object gives it: the name the printer announced;
        else "Bambu Lab" and the model the printer gave, else the relay's table's from the
        serial number's first 3 characters; else "Bambu Lab printer".

        The record's `printer_name` holds the announced name, or "Bambu Lab" and the model
        when none was announced (as the offer and `_printer_heard` write it), or "Bambu Lab
        printer" (or nothing) when neither was known. Its `printer_model` and
        `printer_serial` are kept from the syncs, so that the name stays across a restart of
        the front server; the last sync this process holds stands in for what the record
        does not name yet."""
        stored = paired.get('printer_name')
        if isinstance(stored, str) and stored and stored != UNNAMED_PRINTER:
            return stored
        named = snapshot.get('printer') if isinstance(snapshot, dict) else None
        named = named if isinstance(named, dict) else {}
        model = paired.get('printer_model') or named.get('model')
        serial = paired.get('printer_serial') or named.get('serial')
        known = pr.model_name(model, serial)
        return f'Bambu Lab {known}' if known else UNNAMED_PRINTER

    @staticmethod
    def _outdated(listed):
        """Out of date: the relay lists an ability the connector did not. Its code id decides
        nothing."""
        return not set(abilities.RELAYS) <= listed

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
            'sender': {'name': record['sender'].get('name'), 'you': you},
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
            'at_the_printer': self._at_the_printer(offered) if waiting else None,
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
            'at_the_printer': self._at_the_printer(offered) if waiting else None,
            'stale': False, 'stale_age_s': None,
        }

    @staticmethod
    def _at_the_printer(offered):
        """The relay's sentence at the printer, offering Stop print when the print can be
        stopped from here."""
        return errors.AT_THE_PRINTER_WITH_STOP if offered else errors.AT_THE_PRINTER

    # -- the print stop ----------------------------------------------------------------------

    @staticmethod
    def _names(stop, delivery_id):
        """Does the group's print stop name this delivery job?"""
        return (isinstance(stop, dict) and delivery_id is not None
                and (stop.get('print') == delivery_id or stop.get('job') == delivery_id))

    def _print_stop_shown(self, stop, asker):
        """The page's `print_stop`: its state, who asked (`you` by user key), when, and with
        `lapsed` or `not_stopped` the error report that says why it did not stop the print."""
        asked_by = stop.get('asked_by') or {}
        state = stop.get('state')
        what = (f'delivery job {stop["job"]}' if stop.get('job')
                else f'the print watched as {stop.get("watch")}')
        error = None
        if state == 'lapsed':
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
                       and asked_by.get('user_key') == asker.user_key},
                'asked_at': stop.get('asked_at'), 'error': error}

    def _stop_line(self, event, group_id, connector, stop, **fields):
        asked_by = stop.get('asked_by') or {}
        self.log(event, group=group_id, connector=connector, print_stop=stop.get('id'),
                 print=stop.get('print'), delivery=stop.get('job'), watch=stop.get('watch'),
                 user_key=asked_by.get('user_key'), user_name=asked_by.get('name'), **fields)

    def _print_stop_verdict(self, group_id, connector, stop, now):
        """What is due to the group's print stop now: None, `('drop', why, stopped)` when its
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
            snapshot, _received = self.engine.printer_status((group_id, connector))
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

    def _print_stop_step(self, group_id):
        """Apply what is due to the group's print stop (its print ended, its minute, its
        thirty seconds), write it and its line, and return the print stop as it stands
        after, or None. A store that refuses the write is a `record_write_failed` line, and
        the next sync, round or status request applies it again."""
        group = self._group(group_id)
        with self._lock:
            paired = group.paired
            stop = copy.deepcopy(paired.get('print_stop')) if paired is not None else None
            connector = paired['connector'] if paired is not None else None
        if not isinstance(stop, dict):
            return None
        verdict = self._print_stop_verdict(group_id, connector, stop, self.clock.now())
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
                del record['print_stop']
            else:
                current['state'] = verdict[0]
            made.append(True)
            return record

        try:
            written = self._update_paired(group_id, change)
        except _Abort:
            return None
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what=f'print stop {verdict[0]}', error=str(error))
            return stop
        if made:
            if verdict[0] == 'drop':
                if verdict[2]:
                    with self._lock:
                        self._stopped_here[(group_id, connector)] = _stop_user(stop)
                self._stop_line('print_stop_dropped', group_id, connector, stop,
                                why=verdict[1], state=stop.get('state'))
            else:
                self._stop_line(f'print_stop_{verdict[0]}', group_id, connector, stop)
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
            heard = self._heard.setdefault(printer, _Heard())
            heard.watching = watching
            if body.get('state') in ('running', 'paused'):
                self._stopped_here.pop(printer, None)
        sent = read_sent_ids(body.get('print_stops_sent'))
        group_id, connector = printer
        try:
            group = self._group(group_id)
        except StoreUnavailable:
            if sent:
                raise                              # as before: the sync's word is not lost
            return
        with self._lock:
            paired = group.paired
            stop = copy.deepcopy(paired.get('print_stop')) if paired is not None else None
        # Before this report's end is read: a print stop another process found not obeyed.
        self._withdraw_if_not_stopped(stop)
        if not sent:
            return
        if (not isinstance(stop, dict) or paired.get('connector') != connector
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
            self._update_paired(group_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='print stop sent', error=str(error))
        if stop.get('job'):
            self.engine.print_stop_sent(stop['job'], _stop_user(stop))
        if made:
            self._stop_line('print_stop_sent', group_id, connector, stop)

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
        ours = next((a for a in answers if answers_our_stop(a, sequence)), None)
        if ours is None:
            return
        group_id, connector = printer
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
            made.append(copy.deepcopy(current))
            return record

        try:
            written = self._update_paired(group_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            # The connector names the answers again at the next sync.
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='print stop answered', error=str(error))
            return
        if not made:
            return
        if refused:
            self._stop_line('print_stop_refused', group_id, connector, made[0],
                            result=ours['result'], reason=ours.get('reason'))
            self._withdraw_if_not_stopped(written.get('print_stop'))
        else:
            self._stop_line('print_stop_accepted', group_id, connector, made[0],
                            result=ours['result'], reason=ours.get('reason'))

    def print_stop_for_sync(self, printer, can_stop):
        """The sync answer's `print_stop` for this connector, or None: the group's print stop
        while it is asked, given or sent, to a connector that lists `print_stop`, and never
        while the connector watches a print other than the one the print stop names. The
        first giving is written (`given`, `given_at`) and is a line."""
        group_id, connector = printer
        stop = self._print_stop_step(group_id)
        if not isinstance(stop, dict) or stop.get('state') not in LIVE_STOP or not can_stop:
            return None
        group = self._group(group_id)
        with self._lock:
            paired = group.paired
            heard = self._heard.get(printer)
            watching = heard.watching if heard is not None else None
        if paired is None or paired.get('connector') != connector:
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
                self._update_paired(group_id, change)
            except _Abort:
                return None
            except StoreUnavailable as error:
                # Given all the same: the connector acts on it once, and the next sync
                # writes the giving.
                self.log('record_write_failed', group=group_id, connector=connector,
                         what='print stop given', error=str(error))
            if made:
                self._stop_line('print_stop_given', group_id, connector, stop)
        return {'id': stop['id'], 'watch': stop.get('watch'), 'job': stop.get('job')}

    def _ended_within_keep(self, deliveries, now):
        ended = [d for d in deliveries if d.ended is not None
                 and now - rec.seconds_of(d.record['ended_at']) <= self.settings.record_keep_s]
        return max(ended, key=lambda d: d.record['ended_at']) if ended else None

    def _under_pairing(self, group, deliveries):
        """The delivery jobs sent under the group's pairing that holds now (sent at or after
        its `paired_at`); none while the group has no printer. A last print belongs to the
        pairing it was sent under: a page opened after a new pairing never shows the
        earlier pairing's (contracts/wizard-front-server.md, `last_print`)."""
        with self._lock:
            paired_at = None if group.paired is None else group.paired['paired_at']
        if paired_at is None:
            return []
        since = rec.seconds_of(paired_at)
        return [d for d in deliveries if rec.seconds_of(d.record['sent_at']) >= since]

    def _last_print(self, asker, group, now):
        delivery = self._ended_within_keep(
            self._under_pairing(group, self._of_group(asker.group)), now)
        if delivery is None:
            return None
        record = delivery.record
        final = record.get('final_report') or {}
        you = delivery.sender_key == asker.user_key
        stopped_by = self._stopped_by(asker, record)
        ended = 'stopped' if stopped_by is not None else record['ended']
        return {
            'sender': {'name': record['sender'].get('name'), 'you': you},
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
                    'you': stopped_by.get('user_key') == asker.user_key}
        if stopped_by.get('kind') == 'printer':
            return {'kind': 'printer'}
        return None

    # -- the last print's ending and the printer notice (README-details.md) ----------------

    def _write_ending(self, group_id, connector, ending, reading):
        """Write `ending` into the group's paired-printer record when it takes the place of the
        one the record holds (endings.replaces), by a conditional write, and its
        `printer_ending` line once, by the process that wrote it. A record of another
        connector, or none, takes nothing. A store that refuses it is a `record_write_failed`
        line, and the next round writes it again. True when this process wrote it."""
        made = []

        def change(record):
            made.clear()
            if record.get('connector') != connector \
                    or not en.replaces(record.get('last_ending'), ending, self.clock.now()):
                return None
            record['last_ending'] = dict(ending)
            made.append(True)
            return record

        try:
            self._update_paired(group_id, change)
        except _Abort:
            return False
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='last_ending', error=str(error))
            with self._lock:
                self._endings_due[group_id] = (connector, ending, reading)
            return False
        with self._lock:
            due = self._endings_due.get(group_id)
            if due is not None and due[1] is ending:
                del self._endings_due[group_id]
        if made:
            self.log_fields('printer_ending', en.log_fields(
                group_id, connector, ending, reading.given if reading is not None else None,
                reading.health if reading is not None else ()))
        return bool(made)

    def _write_endings_due(self):
        """A round writes again each last ending the store refused."""
        with self._lock:
            due = list(self._endings_due.items())
        for group_id, (connector, ending, reading) in due:
            with self._lock:
                if self._endings_due.get(group_id, (None, None))[1] is not ending:
                    continue
                del self._endings_due[group_id]
            self._write_ending(group_id, connector, ending, reading)

    def _under_current_pairing(self, delivery):
        """Is the delivery job one of its group's pairing that holds now?"""
        with self._lock:
            group = self._groups.get(delivery.group)
            paired = group.paired if group is not None else None
        if paired is None or paired.get('connector') != delivery.connector:
            return False
        return rec.seconds_of(delivery.record['sent_at']) >= rec.seconds_of(paired['paired_at'])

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
        self._write_ending(delivery.group, delivery.connector, ending, reading)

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
        group_id, connector = printer
        try:
            if state in ('running', 'paused'):
                self._going_seen(printer, snapshot, reading, now)
            elif state in FREE_STATES:
                with self._lock:
                    heard = self._heard.setdefault(printer, _Heard())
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
            self.log('records_unread', group=group_id, connector=connector, error=str(error),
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
        group_id, connector = printer
        name = self._print_name(snapshot, reading)
        at_printer = not any(d.ended is None for d in self._jobs_named(group_id, name))
        _reading, seen = self.engine.printer_reading(printer)
        given = seen is not None and seen.figures_given and reading is not None
        with self._lock:
            heard = self._heard.setdefault(printer, _Heard())
            going = heard.going
            heard.end_held = None
        if going is None or going['name'] != name or going['at_printer'] != at_printer:
            group = self._group(group_id)
            with self._lock:
                paired = group.paired or {}
            previous = en.readable(paired.get('last_ending'))
            going = {'name': name, 'at_printer': at_printer,
                     'id': en.new_id(group_id, connector, paired.get('paired_at'), name,
                                     previous['id'] if previous else None),
                     'layer': None, 'total_layers': None}
        going = dict(going, at=now)
        if given:
            going['layer'], going['total_layers'] = reading.layer, reading.total_layers
        with self._lock:
            heard.going = going

    def _stop_user_for(self, printer):
        """The user of a print stop sent for the print going at the printer, held in the
        paired-printer record or in memory once dropped, or None."""
        group_id, _connector = printer
        with self._lock:
            group = self._groups.get(group_id)
            stop = (group.paired or {}).get('print_stop') if group is not None else None
            heard = self._heard.get(printer)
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
        group_id, connector = printer
        state = snapshot.get('state') if snapshot is not None else None
        with self._lock:
            heard = self._heard.get(printer)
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
        self._write_ending(group_id, connector, ending, reading)

    def _printer_word(self, printer, snapshot, reading):
        """Rule `printer_word`: the printer reports FAILED with no delivery job going and no
        print of its own seen ending; written when the record knows no ending, or one the
        printer contradicts."""
        group_id, connector = printer
        if self._live(group_id) is not None:
            return
        if reading is not None:
            fault = reading.end_fault
        else:
            fault = pr.fault_from_text((snapshot or {}).get('error'))
            fault = fault if fault is not None and fault.kind == 'print_error' else None
        if dl.is_stop_sign(fault):
            ending = en.printer_word('stopped', None)
        else:
            ending = en.printer_word('failed', fault.as_object() if fault is not None else None)
        with self._lock:
            group = self._groups.get(group_id)
            current = (group.paired or {}).get('last_ending') if group is not None else None
        if en.replaces(current, ending, self.clock.now()):
            self._write_ending(group_id, connector, ending, reading)

    def _notice_step(self, printer, now, stand=None):
        """The printer notice of this printer now, a Fault or None, and its lines: with
        `stand` (key -> Fault, the health reports of level 1 or 2 a sync's report holds, `{}`
        while a print goes), each stretch begun, kept or ended; then each report that has stood
        `printer_notice_after_s` comes (`printer_notice` `came`), and each gone goes (`went`).
        The most serious is the notice: the lowest level, the first read of equals."""
        group_id, connector = printer
        lines = []
        with self._lock:
            heard = self._heard.get(printer)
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
            self.log('printer_notice', group=group_id, connector=connector, notice=notice,
                     code=fault.code_shown, level=fault.level, stood_s=int(stood))
        if not shown:
            return None
        return min(shown, key=lambda item: (item[0], item[1]))[2]

    def _ending_round(self):
        """A round's work for the last ending and the notice: each held end of a print at
        the printer whose wait is over decided on the last reading, each notice's 30 seconds
        counted, each ending the store refused written again."""
        now = self.clock.now()
        with self._lock:
            printers = list(self._heard)
        for printer in printers:
            with self._lock:
                held = self._heard[printer].end_held
            if held is not None:
                snapshot, _received = self.engine.printer_status(printer)
                reading, _seen = self.engine.printer_reading(printer)
                try:
                    self._end_at_printer(printer, snapshot, reading, now)
                except StoreUnavailable as error:
                    self.log('records_unread', group=printer[0], connector=printer[1],
                             error=str(error), why='reading the last ending; the next round '
                                                   'tries again')
            self._notice_step(printer, now)
        self._write_endings_due()

    # -- a printer that cannot be connected to (README-details.md) -------------------------

    @staticmethod
    def _id_of(paired):
        """The printer's id of a paired-printer record (outage.printer_id), or None."""
        if paired is None:
            return None
        return og.printer_id(paired['group'] if isinstance(paired.get('group'), str) else '',
                             paired['connector'], paired.get('paired_at'))

    def _unreachable_fields(self, asker, group, paired, state):
        """The printer object's fields of a printer that cannot be connected to, every one
        present: from the paired-printer record (the id, who paired, the computer's system,
        the time of the last connection), the last snapshot this process holds (the address
        and how it was found, the outage, a followed printer), and the connection change it
        holds in memory. Every age is moved on to now."""
        shown = dict.fromkeys(self.UNREACHABLE_FIELDS)
        if paired is None:
            return shown
        now = self.clock.now()
        connector = paired['connector']
        snapshot, received = self.engine.printer_status((asker.group, connector))
        snapshot = snapshot or {}
        moved = int(now - received) if received is not None else 0
        named = snapshot.get('printer') if isinstance(snapshot.get('printer'), dict) else {}
        shown['id'] = self._id_of(paired)
        shown['serial_end'] = og.serial_end(paired.get('printer_serial')
                                            or named.get('serial'))
        shown['address'] = named.get('address')
        if shown['address'] is not None:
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
        if state == 'offline':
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
        change = self._change_step(asker.group, group)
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
        """After a sync's snapshot is stored: what the paired-printer record keeps of it
        (the serial number, the model and the name, the computer's system, the time of the
        last connection, who entered the address in use) written when it differs, and the
        lines of an outage (`printer_outage`, `printer_case`, `printer_connected`). A store
        that refuses the write is a `record_write_failed` line; the next sync tries again."""
        group_id, connector = printer
        snapshot, received = self.engine.printer_status(printer)
        if not snapshot:
            return
        group = self._group(group_id)
        with self._lock:
            paired = copy.deepcopy(group.paired)
            heard = self._heard.setdefault(printer, _Heard())
            connected_boot = heard.connected_boot
        if paired is None or paired.get('connector') != connector:
            return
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

        def change(record):
            made.clear()
            if record.get('connector') != connector:
                return None
            before = copy.deepcopy(record)
            self._printer_heard(record, named, snapshot)
            # The model the sync names, for `printer_model_not_yet_seen` (model_families,
            # once for each printer id: a write tried again repeats nothing).
            if record.get('printer_model'):
                mf.model_seen(self._id_of(record), record['printer_model'], self.log)
            if state == 'unreachable':
                recorded = record.get('printer_lost_at')
                source = (kept or {}).get('last_message_from')
                since = lost
                if source in ('file', 'pair') and record.get('paired_at') is not None:
                    # An age read from the file compares two readings of the computer's
                    # wall clock, which may be wrong: never before the pairing.
                    since = max(lost, rec.seconds_of(record['paired_at']))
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
            self._update_paired(group_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='printer', error=str(error))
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
            self.log('printer_outage', group=group_id, connector=connector, case=case,
                     lost_at=lost_at, lost_at_least=least,
                     last_message_from=(kept or {}).get('last_message_from'))
        elif state == 'unreachable' and previous is not None and previous != case:
            self._case_line(group_id, connector, case, previous, kept)
        if ended:
            _what, lost_at, _least = ended[0]
            followed = snapshot.get('followed')
            self.log('printer_connected', group=group_id, connector=connector,
                     lost_at=lost_at, out_s=max(0, int(now - rec.seconds_of(lost_at))),
                     found_by=named.get('found_by'), followed=followed is not None)

    def _case_line(self, group_id, connector, case, previous, kept=None):
        """`printer_case`: the outage's case changed (the relay's `connector_offline`
        included)."""
        with self._lock:
            self._cases[(group_id, connector)] = case
        kept = kept or {}
        self.log('printer_case', group=group_id, connector=connector, case=case,
                 previous=previous, tries=kept.get('tries'), last_reason=kept.get('last_reason'),
                 rejected_age_s=kept.get('rejected_age_s'))

    @staticmethod
    def _printer_heard(record, named, snapshot):
        """The paired-printer record's printer fields from a sync, each changed only when the
        sync names a value that differs: the serial number, the model (and the name made of
        it, while the record holds no announced name), the announced name, and the computer's
        system."""
        serial = named.get('serial')
        if isinstance(serial, str) and serial and record.get('printer_serial') != serial:
            record['printer_serial'] = serial[:MAX_PRINTER_TEXT]
        model = _printer_text(named.get('model'))
        if model is not None and record.get('printer_model') != model:
            old = record.get('printer_model')
            made_of_old = {UNNAMED_PRINTER, ''} | (
                {f'Bambu Lab {pr.model_name(old, None) or old}'[:MAX_PRINTER_TEXT]}
                if old else set())
            if (record.get('printer_name') or '') in made_of_old:
                record['printer_name'] = \
                    f'Bambu Lab {pr.model_name(model, None) or model}'[:MAX_PRINTER_TEXT]
            record['printer_model'] = model
        name = _printer_text(named.get('name'))
        if name is not None and record.get('printer_name') != name:
            record['printer_name'] = name
        system = snapshot.get('os')
        if isinstance(system, str) and system and record.get('connector_os') != system:
            record['connector_os'] = system

    # A connection change (README-details.md, "A connection change").

    def _change_line(self, group_id, change, **fields):
        """`connection_change`: one line at each change of its state and each result. Never a
        value: only their names."""
        with self._lock:
            heard = self._heard.get((group_id, change.connector))
            listed = heard.abilities if heard is not None else frozenset()
        self.log('connection_change', group=group_id, connector=change.connector,
                 user_key=change.by.get('user_key'), change_id=change.id,
                 values=list(change.names), state=change.state,
                 results={name: change.results.get(name) for name in change.names},
                 connector_abilities=self._lists_change(listed, change.names), **fields)

    @staticmethod
    def _lists_change(listed, names=cc.VALUES):
        """Does a connector listing `listed` take a change of these values?"""
        needed = {abilities.CONNECTION_CHANGE} | {abilities.CONNECTION_VALUES[n] for n in names}
        return needed <= set(listed)

    def _change_step(self, group_id, group):
        """The group's connection change after its deadlines (ten minutes uncollected: it
        ends `not_collected`; an hour after it ended: forgotten) and after the group's
        pairing (another pairing, or none: forgotten), or None. Returns the change held."""
        now = self.clock.now()
        with self._lock:
            change = self._changes.get(group_id)
            if change is None:
                return None
            if change.printer != self._id_of(group.paired):
                del self._changes[group_id]
                return None
            if change.ended:
                if now - change.ended_at >= self.settings.connection_change_kept_s:
                    del self._changes[group_id]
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
        group_id, connector = printer
        with self._lock:
            change = self._changes.get(group_id)
            return change is not None and change.state == cc.SENDING \
                and change.connector == connector

    def change_heard(self, printer, report, boot, previous_boot):
        """A sync's `connection_change` (`report`, the body's as it came) and its run: the
        change it names collected, its results taken (done once every value has a final one,
        and the address's `applied` written to the record as who entered it); a change
        collected by an earlier run that this run's first sync does not name is `forgotten`;
        a result for a change the relay does not hold is one
        `connection_change_result_dropped` line and dropped."""
        group_id, connector = printer
        group = self._group(group_id)
        self._change_step(group_id, group)
        read = cc.read_report(report)
        now = self.clock.now()
        lines = []
        entered = None
        with self._lock:
            change = self._changes.get(group_id)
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
            self._dropped_line(group_id, connector, read)
        if entered is not None:
            self._address_entered(group_id, connector, entered)

    def _dropped_line(self, group_id, connector, read):
        key = (group_id, connector, read[0], tuple(sorted(read[1].items())))
        with self._lock:
            if key in self._dropped:
                return
            self._dropped[key] = True
            while len(self._dropped) > MAX_DROPPED:
                del self._dropped[next(iter(self._dropped))]
        self.log('connection_change_result_dropped', group=group_id, connector=connector,
                 change_id=read[0], results=dict(read[1]))

    def _address_entered(self, group_id, connector, entered):
        def change(record):
            if record.get('connector') != connector or record.get('address_entered') == entered:
                return None
            record['address_entered'] = entered
            return record

        try:
            self._update_paired(group_id, change)
        except _Abort:
            return
        except StoreUnavailable as error:
            self.log('record_write_failed', group=group_id, connector=connector,
                     what='address_entered', error=str(error))

    def change_for_sync(self, printer, listed):
        """The sync answer's `connection_change` for this printer, or None: a change held and
        not yet collected, given only to a connector that lists `connection_change` and the
        ability of each of its values. One that a connector without them syncs to is
        `too_old`."""
        group_id, connector = printer
        self._change_step(group_id, self._group(group_id))
        with self._lock:
            change = self._changes.get(group_id)
            if change is None or change.connector != connector or change.state != cc.SENDING:
                return None
            if self._lists_change(listed, change.names):
                if change.serial is None:
                    snapshot, _at = self.engine.printer_status(printer)
                    named = (snapshot or {}).get('printer') or {}
                    change.serial = named.get('serial') if isinstance(named, dict) else None
                return change.for_sync()
            change.end(cc.TOO_OLD, self.clock.now())
        self._change_line(group_id, change)
        return None

    def connection_change(self, asker, printer, values, change=None, entered_age_s=0):
        """`POST /api/printer/connection-change` (contracts/relay-caller.md, "The call for a
        connection change"): a new access code, IP address or both for the group's paired
        printer, held in memory for its connector. Nothing of it is written to the store,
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
        with self._lock:
            paired = copy.deepcopy(group.paired)
        held_id = self._id_of(paired)
        if paired is None or not isinstance(printer, str) or printer != held_id:
            shown = printer[:MAX_ID_CHARS] if isinstance(printer, str) else None
            return self._refused('connection_change', asker, 404, errors.report_for_code(
                'delivery.printer_unknown',
                detail=f'printer {shown} is not the id of group {asker.group}\'s paired printer'
                + ('; the group has none' if paired is None else '')))
        values = values if isinstance(values, dict) else {}
        names = tuple(name for name in cc.VALUES if name in values)
        connector = paired['connector']
        if 'access_code' in values:
            why = cc.access_code_refusal(values['access_code'])
            if why is not None:
                return self._refused('connection_change', asker, 422, errors.report_for_code(
                    'delivery.access_code_invalid', detail=why), connector=connector)
        if 'address' in values:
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
        self._change_step(asker.group, group)
        made = None
        with self._lock:
            current = self._changes.get(asker.group)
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
                    serial=paired.get('printer_serial'), names=names,
                    values={name: values[name] for name in names},
                    by={'user_key': asker.user_key, 'name': asker.user_name},
                    asked_at=asked_at, results=dict.fromkeys(names))
                self._changes[asker.group] = made
        if made is not None:
            self._change_line(asker.group, made)
            # A held sync of the connector is answered now, to give it at once.
            self._wake_holds((asker.group, connector))
            # Ten minutes from its entry: one entered long ago ends now.
            self._change_step(asker.group, group)
        return Answer(202, {'printer': self._printer_object(asker, group)})

    # -- the calls for a page's requests -------------------------------------------------

    @_uncounted_on_store_failure
    def printer(self, asker, plate: Optional[PlateNeeds] = None):
        """`GET /api/printer`; with `plate`, what a sliced plate needs, the printer object
        carries `for_plate`, the verdict a send of that plate would meet as far as the
        nozzle goes."""
        limited = self._status_limited('printer', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        self._print_stop_step(asker.group)        # its minute and its thirty seconds
        printer = self._printer_object(asker, group)
        if plate is not None:
            reading, can_choose = self._reading(asker, group)
            # The sources are offered only as the printer object shows them: none while it
            # shows none (offline, or no report).
            sources = reading.sources if reading is not None \
                and printer['filament_sources'] is not None else None
            printer['for_plate'] = plate_fit.for_plate(
                plate, reading.nozzle if reading is not None else None, sources,
                can_choose=can_choose)
        self.log('printer', status=200, group=asker.group, user_key=asker.user_key,
                 state=printer['state'])
        return Answer(200, {'printer': printer})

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
        self._print_stop_step(asker.group)
        with self._lock:
            paired = copy.deepcopy(group.paired)
        connector = paired['connector'] if paired is not None else None
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
        watching = heard.watching if heard is not None else None
        if isinstance(print_id, str) and DELIVERY_ID_RE.fullmatch(print_id):
            delivery = self._of_askers_group(asker, print_id)
            self._live(asker.group)                # an end the engine holds is written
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
            job = watching['job'] if self._going_delivery(asker, group, watching['job']) \
                else None
            watch = print_id
        else:
            self.log('delivery_unknown', group=asker.group, user_key=asker.user_key,
                     delivery=print_id[:MAX_ID_CHARS] if isinstance(print_id, str) else None)
            raise UnknownDelivery(print_id)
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
                'asked_by': {'user_key': asker.user_key, 'name': asker.user_name},
                'asked_at': rec.stamp(now), 'given_at': None, 'sent_at': None,
                'state': 'asked'}
            made.append(record['print_stop'])
            return record

        try:
            self._update_paired(asker.group, change)
        except _Abort:
            return self._nothing_printing(asker, print_id, connector, None)
        if made:
            for old in replaced:
                if old.get('job') and old.get('job') != job:
                    # Its print is no longer the one going: it no longer decides that end.
                    self.engine.print_stop_withdrawn(old['job'])
                self._stop_line('print_stop_dropped', asker.group, connector, old,
                                why='a print stop of another print replaced it',
                                state=old.get('state'))
            self._stop_line('print_stop_asked', asker.group, connector, made[0])
            # A held sync of the connector is answered now, to give it at once.
            self._wake_holds((asker.group, connector))
        self.log('stop_print', status=202, group=asker.group, user_key=asker.user_key,
                 user_name=asker.user_name, connector=connector, delivery=job,
                 print_stop=made[0]['id'] if made else None, repeat=not made or None)
        return Answer(202, {'printer': self._printer_object(asker, group)})

    def _going_delivery(self, asker, group, job):
        """Is `job` the asker's group's delivery job, sent under the pairing that holds now,
        that has not ended (an end the engine holds is written first)?"""
        if job is None:
            return False
        live = self._live(asker.group)
        return live is not None and live.id == job and bool(self._under_pairing(group, [live]))

    def _nothing_printing(self, asker, print_id, connector, watching):
        held = (f'the relay holds watch {watching["id"]}' if watching is not None
                else 'the relay holds no watch of a print')
        return self._refused('stop_print', asker, 409, errors.report_for_code(
            'delivery.nothing_printing',
            detail=f'print stop of {print_id} asked in group {asker.group}; {held}'
                   + (f' for connector {connector}' if connector else '')))

    def pair(self, asker, code):
        """Each typing is counted toward the user's wrong codes before it is looked at, and
        given back when it was not a wrong one, so that typings in flight together cannot
        pass the limit between its check and its count."""
        key = f'user:{asker.user_key}'
        held = self.limiter.hit('wrong_code', key,
                                Limit(self.settings.wrong_codes_per_minute, 60.0))
        if held is not None:
            retry = max(1, min(60, int(-(-held // 1))))
            return self._limited('pair', asker, retry, 'Too many wrong codes.',
                                 f'{self.settings.wrong_codes_per_minute} wrong pairing '
                                 'codes from this user in the last minute, the limit')
        self._counting.ended = None
        self._counting.wrong = False
        try:
            answer = self._pair(asker, code)
        except BaseException:
            self.limiter.give_back('wrong_code', key)
            raise
        if not self._counting.wrong:
            self.limiter.give_back('wrong_code', key)
        return answer

    def _pair(self, asker, code):
        normal = normalize_code(code)
        group = self._group(asker.group)
        hashed = rec.code_hash(normal) if normal else None
        with self._lock:
            paired = copy.deepcopy(group.paired)
        # 2: the same code typed again by this group before the connector collected its token.
        if paired is not None and hashed is not None and paired.get('code_hash') == hashed:
            self.log('pair', status=201, group=asker.group, user_key=asker.user_key,
                     connector=paired['connector'], repeat=True)
            return Answer(201, {'printer': self._printer_object(asker, group)})
        # 1: no connector offers it now, two connectors offer it, or another group's record holds
        # it. Of two connectors offering one code neither is chosen: whoever only saw the code
        # on a screen could otherwise offer it too and become the group's connector.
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
                'no connector is offering the code typed, or its hash is in a paired-printer '
                'record')
            return self._refused('pair', asker, 404, report)
        (offer_connector, chosen), = offering.items()
        # 3: the group already has a printer.
        if paired is not None:
            return self._already_paired(asker, paired)
        # 4: a connector id belongs to one group at a time: the connector another group's record
        # names leaves that group, which then has no printer paired.
        _hashes, connectors = self._index()
        owner = connectors.get(offer_connector)
        if owner is not None and owner != asker.group:
            refusal = self._end_pairing_elsewhere(asker, owner, offer_connector, chosen)
            if refusal is not None:
                return refusal
        record = {
            'format': rec.FORMAT, 'group': asker.group, 'connector': offer_connector,
            'printer_name': chosen.printer_name, 'printer_model': chosen.printer_model,
            'paired_by': {'user_key': asker.user_key, 'name': asker.user_name},
            'paired_at': rec.stamp(now), 'code_hash': hashed, 'token_collected_at': None,
            'token_key': None, 'silent_since': None,
        }
        name = rec.paired_name(asker.group)
        try:
            try:
                marker = self.store.put(name, rec.encode(record), if_absent=True)
            except ConditionFailed:
                fresh, fresh_marker = self._read(name, 'paired-printer record')
                with self._lock:
                    group.paired, group.paired_marker = fresh, fresh_marker
                if fresh is not None and fresh.get('code_hash') == hashed:
                    self._counting.ended = None
                    return Answer(201, {'printer': self._printer_object(asker, group)})
                if fresh is not None:
                    self._restore_ended_pairing()
                    return self._already_paired(asker, fresh)
                raise StoreUnavailable(f'{name} came and went while it was written') from None
        except StoreUnavailable:
            self._restore_ended_pairing()
            raise
        with self._lock:
            group.paired, group.paired_marker = record, marker
            if self._hashes is not None:
                self._hashes[hashed] = (asker.group, offer_connector)
            if self._connectors is not None:
                self._connectors[offer_connector] = asker.group
            ended = getattr(self._counting, 'ended', None)
            self._counting.ended = None
        if ended is not None:
            self.log('pairing_ended', group=ended[0], connector=offer_connector,
                     by_group=asker.group, user_key=asker.user_key,
                     why='its connector was paired with another group')
        self.log('pair', status=201, group=asker.group, user_key=asker.user_key,
                 connector=offer_connector)
        return Answer(201, {'printer': self._printer_object(asker, group)})

    def _end_pairing_elsewhere(self, asker, owner, connector, offer):
        """The connector a typed code names is the one another group's paired-printer record
        names: that record is removed first, so that no moment has two records naming one
        connector, and the connector's held sync for that group is answered (its next request is
        refused unpaired). Only an offer proven against that very record (made with its
        token, or its code) does so: any other offer on file under the connector id, such as
        a stranger's made before the record named the connector, is refused as a wrong code
        is, and counted. A delivery job of that group that has not ended keeps it, as an
        unpairing would be refused: the code is then refused as a wrong one is, without
        being counted. Returns the refusal, or None once the record is removed (kept in
        `_counting.ended` so that a failed write of the new record puts it back)."""
        group = self._group(owner)
        with self._lock:
            paired = copy.deepcopy(group.paired)
        if paired is None or paired.get('connector') != connector:
            with self._lock:                      # the index was behind the record
                if self._connectors is not None and self._connectors.get(connector) == owner:
                    del self._connectors[connector]
            return None
        if offer.proof != (owner, paired.get('paired_at')):
            self._counting.wrong = True
            report = errors.report_for_code(
                'delivery.pairing_code_unknown',
                detail='no connector is offering the code typed, or its hash is in a '
                       'paired-printer record')
            return self._refused('pair', asker, 404, report, connector=connector)
        live = self._live(owner)
        if live is not None:
            report = errors.report_for_code(
                'delivery.pairing_code_unknown',
                detail=f'connector {connector} is paired with another group, whose delivery job '
                       f'{live.id} has not ended')
            return self._refused('pair', asker, 404, report, connector=connector)
        self._remove_paired(owner, paired)
        self._counting.ended = (owner, paired)
        self._wake_holds((owner, connector))
        return None

    def _restore_ended_pairing(self):
        """The new paired-printer record was not written: the record removed for it is put
        back, so that the call changes nothing. One the store will not take back either is
        a `record_write_failed` line, and that group has no printer paired."""
        ended = getattr(self._counting, 'ended', None)
        self._counting.ended = None
        if ended is None:
            return
        owner, paired = ended
        try:
            marker = self.store.put(rec.paired_name(owner), rec.encode(paired), if_absent=True)
        except (StoreUnavailable, ConditionFailed) as error:
            self.log('record_write_failed', group=owner, connector=paired['connector'],
                     what='paired-printer record put back', error=str(error))
            return
        group = self._group(owner)
        with self._lock:
            group.paired, group.paired_marker = paired, marker
            if self._connectors is not None:
                self._connectors[paired['connector']] = owner

    def _already_paired(self, asker, paired):
        report = errors.report_for_code(
            'delivery.already_paired', name=paired['printer_name'],
            detail=f'group {asker.group} has a paired-printer record naming connector '
                   f'{paired["connector"]}')
        return self._refused('pair', asker, 409, report, connector=paired['connector'])

    @_uncounted_on_store_failure
    def unpair(self, asker):
        limited = self._changes_limited('unpair', asker)
        if limited is not None:
            return limited
        group = self._group(asker.group)
        with self._lock:
            paired = copy.deepcopy(group.paired)
        live = self._live(asker.group)
        if live is not None:
            report = errors.report_for_code(
                'delivery.unpair_while_printing',
                name=paired['printer_name'] if paired else None,
                detail=f'delivery job {live.id} of group {asker.group} has not ended '
                       f'(stage {self._report(live)["stage"]})')
            return self._refused('unpair', asker, 409, report, delivery=live.id)
        if paired is not None:
            self._remove_paired(asker.group, paired)
            # A held sync of the connector is answered now; its next one is refused unpaired.
            self._wake_holds((asker.group, paired['connector']))
            self.log('unpair', status=200, group=asker.group, user_key=asker.user_key,
                     connector=paired['connector'])
        else:
            self.log('unpair', status=200, group=asker.group, user_key=asker.user_key)
        return Answer(200, {'printer': self._printer_object(asker, group)})

    @_uncounted_on_store_failure
    def send(self, asker, sliced_file, print_from: Optional[dict] = None):
        """`POST /api/printer/send`. `print_from`: the filament source's place, as the page
        sent it; None is the external spool."""
        group = self._group(asker.group)
        live = self._live(asker.group)
        if (live is not None and live.record['slice'] == sliced_file.slice
                and live.sender_key == asker.user_key):
            limited = self._status_limited('send', asker)
            if limited is not None:
                return limited
            self._log_send(self._send_choice(asker, group, sliced_file, print_from),
                           status=202, group=asker.group, user_key=asker.user_key,
                           delivery=live.id, slice=sliced_file.slice, repeat=True)
            return Answer(202, {'delivery': self._delivery_object(live, asker)})
        limited = self._changes_limited('send', asker)
        if limited is not None:
            return limited
        # What the plate needs, the printer offers and the relay preselects, at this moment,
        # for the line `send` alone: it decides nothing.
        choice = self._send_choice(asker, group, sliced_file, print_from)
        with self._lock:
            paired = copy.deepcopy(group.paired)
        refusal = self._send_refusal(asker, paired, live, sliced_file.needs, print_from)
        if refusal is not None:
            return self._send_refused(asker, refusal, choice, slice=sliced_file.slice)
        # Past the refusals, `print_from` is None or a place of one of the two forms.
        print_from = plate_fit.place_of(print_from)
        connector = paired['connector']
        printer = (asker.group, connector)
        with self._lock:
            # A delivery job's id is the relay's alone, and never two jobs' at once.
            delivery_id = new_job_id()
            while delivery_id in self._deliveries or self.engine.facts(delivery_id):
                delivery_id = new_job_id()
        download = secrets.token_hex(16)
        ok, reason, _job = self.engine.claim_job(
            printer, job_id=delivery_id, download_path=self.download_path(delivery_id, download),
            filename=sliced_file.file, group_number=None, size=sliced_file.size_bytes,
            sha256=sliced_file.sha256, published=False, print_from=print_from)
        if not ok:
            report = _without_send_stage(errors.error_report(reason))
            return self._send_refused(asker, report, choice, slice=sliced_file.slice)
        now = self.clock.now()
        record = {
            'format': rec.FORMAT, 'id': delivery_id, 'group': asker.group, 'connector': connector,
            'slice': sliced_file.slice, 'file': sliced_file.file,
            'size_bytes': sliced_file.size_bytes, 'sha256': sliced_file.sha256,
            'sender': {'user_key': asker.user_key, 'name': asker.user_name},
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
        self._wake_holds(printer)           # a held sync of that connector is answered now
        self._settle([delivery_id])
        self._log_send(choice, status=202, group=asker.group, user_key=asker.user_key,
                       delivery=delivery_id, connector=connector, slice=sliced_file.slice,
                       size_bytes=sliced_file.size_bytes)
        return Answer(202, {'delivery': self._delivery_object(delivery, asker)})

    #: The fields of the line `send` about the choice of filament source, each `null` when
    #: there is nothing to say (contracts/relay-caller.md, "The line of a send").
    SEND_CHOICE_FIELDS = ('needs', 'sources', 'nozzle', 'preselected', 'print_from',
                          'changed')

    def _send_choice(self, asker, group, sliced_file, print_from):
        """The line `send`'s six fields, from the plate's needs and the relay's reading of the
        paired printer's last report, by `plate_fit.choices`, the rule the printer's status
        preselects with. `sources`, `nozzle` and `preselected` are `null` with no report.
        Never raises: a fault here writes `send_choice_failed` and every field `null`, and
        changes no answer."""
        try:
            reading, can_choose = self._reading(asker, group)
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
        """The line `send`: its fields as ever, each left out when unset, then the six about
        the choice, each named, `null` among them."""
        kept = {key: value for key, value in fields.items() if value is not None}
        self.log_fields('send', dict(kept, **choice))

    def _send_refused(self, asker, report, choice, **fields):
        """A send refused, logged as `_refused` logs every refusal, with the choice."""
        self._log_send(choice, status=409, code=report['code'], group=asker.group,
                       user_key=asker.user_key, user_name=asker.user_name, **fields)
        return Answer(409, report)

    def _reading(self, asker, group):
        """The relay's reading of the paired printer's report at its connector's last sync
        (None when there is none), and whether that connector lists `filament_sources`."""
        with self._lock:
            paired = group.paired
            connector = paired['connector'] if paired is not None else None
            heard = self._heard.get((asker.group, connector))
            can_choose = heard is not None and 'filament_sources' in heard.abilities
        if connector is None:
            return None, False
        reading, _seen = self.engine.printer_reading((asker.group, connector))
        return reading, can_choose

    def _send_refusal(self, asker, paired, live, needs=None, print_from=None):
        """The report of the first thing in the way of a send, or None: the contract's
        order."""
        if paired is None:
            return _without_send_stage(errors.report_for_code(
                'delivery.not_paired', detail=f'group {asker.group} has no paired-printer '
                                              'record'))
        connector = paired['connector']
        with self._lock:
            heard = copy.copy(self._heard.get((asker.group, connector)))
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
        reason = self.engine.refusal_for((asker.group, connector))
        if reason is not None:
            return _without_send_stage(errors.error_report(reason))
        if live is not None:
            return _without_send_stage(errors.report_for_code(
                'delivery.job_in_flight',
                detail=f'delivery job {live.id} of this group has not ended'))
        reading, _seen = self.engine.printer_reading((asker.group, connector))
        refusal = plate_fit.nozzle_refusal(needs,
                                           reading.nozzle if reading is not None else None)
        if refusal is not None:
            return refusal
        # The printer's model against the plate and the storage card (model_families).
        refusal = mf.send_refusal(paired, needs)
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
    def mine(self, asker):
        limited = self._status_limited('mine', asker)
        if limited is not None:
            return limited
        own = [d for d in self._of_group(asker.group) if d.sender_key == asker.user_key]
        live = self._live(asker.group)
        if live is not None and live.sender_key != asker.user_key:
            live = None
        last = self._ended_within_keep(self._under_pairing(self._group(asker.group), own),
                                       self.clock.now())
        body = {'live': self._delivery_object(live, asker) if live is not None else None,
                'last_print': self._delivery_object(last, asker) if last is not None
                else None}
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
        same = [d for d in self._of_group(group_id) if d.record['slice'] == slice_id]
        live = self._live(group_id)
        ends = [rec.seconds_of(d.record['ended_at']) for d in same if d.record.get('ended_at')]
        return SliceUse(live=live is not None and live.record['slice'] == slice_id,
                        last_ended_at=max(ends) if ends else None)

    def previous_key_connectors(self):
        if self._keys.previous is None:
            return []
        fingerprint = rec.key_fingerprint(bytes(self._keys.previous))
        found = []
        for name in self.store.list(rec.PAIRED_PREFIX):
            record, _marker = self._read(name, 'paired-printer record')
            if record is not None and record.get('token_key') == fingerprint:
                found.append({'group': record['group'], 'connector': record['connector'],
                              'printer_name': record['printer_name']})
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

    def key_used(self, connector, group_id, which, route, paired_at=None):
        """After a token has passed the gate. A token under the previous key writes a
        `previous_key_used` line, and a token that names no pairing (issued before tokens
        did) a `token_reissued` line; each returns the new token, signed with the current
        key, that the sync's answer hands the connector. A token under the current key moves
        its group's paired-printer record's `token_key` to the current key when it still
        shows another: the connector has saved its new token. A store that refuses that write
        is a `record_write_failed` line, and the next request tries again."""
        if which == 'previous' or paired_at is None:
            group = self._group(group_id)
            with self._lock:
                paired = group.paired
                pairing = paired.get('paired_at') if paired is not None else None
            if which == 'previous':
                self.log('previous_key_used', connector=connector, group=group_id, route=route)
            else:
                self.log('token_reissued', connector=connector, group=group_id, route=route,
                         why='the token named no pairing')
            return self.issue_token(connector, group_id, pairing)
        current = rec.key_fingerprint(bytes(self._keys.current))
        group = self._group(group_id)
        with self._lock:
            paired = group.paired
            if paired is None or paired.get('token_key') == current:
                return None
            was = paired.get('token_key')

        moved = []          # empty when another process moved it first

        def change(record):
            moved.clear()
            if record.get('connector') != connector or record.get('token_key') == current:
                return None
            record['token_key'] = current
            moved.append(record)
            return record

        try:
            self._update_paired(group_id, change)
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
        printer_object = body.get('printer')
        printer_object = printer_object if isinstance(printer_object, dict) else {}
        # The fault tables' key (model_families.table_key): the serial's first three
        # characters, until 2M keys them by model.
        key = mf.table_key(printer_object.get('model'), printer_object.get('serial'))
        return pr.read(bounded_report(body.get('printer_report')), key,
                       self._unread.for_printer(group=printer[0], connector=printer[1]))

    def values_asked(self, printer):
        """The asks for a printer's three values to put in this connector's sync answer
        (printer_values.asks_for), `[]` when none."""
        return pv.asks_for(printer[0], printer[1])

    def answer_printer_values(self, printer, body):
        """A connector's answer to an ask for the three values (printer_values.answer): True
        when an ask this relay holds took it."""
        return pv.answer(printer[0], printer[1], body, self.log)

    def sync_printers(self, printer):
        """The sync answer's `printers` for a connector that lists `several_printers`
        (contracts/connector-relay.md, To be built): its one printer as built, with no id
        yet, its name and its family's facts (model_families.printer_family). Unit 2R lists
        each printer of the connector."""
        with self._lock:
            group = self._groups.get(printer[0])
            paired = copy.deepcopy(group.paired) if group is not None else None
        if paired is None or paired.get('connector') != printer[1]:
            return []
        snapshot, _received = self.engine.printer_status(printer)
        named = snapshot.get('printer') if isinstance(snapshot, dict) else None
        named = named if isinstance(named, dict) else {}
        model = paired.get('printer_model') or named.get('model')
        return [{'printer': None, 'name': self._shown_name(paired, snapshot),
                 'printer_family': mf.printer_family(model)}]

    def start_answered(self, answer):
        """The code a printer's answer to the start ends its delivery job with
        (model_families.start_refusal), or None."""
        return mf.start_refusal(answer)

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

    def paired_connector(self, connector, group_id, paired_at=None):
        """Is this connector the one the group's paired-printer record names, with its token
        collected, and was the token issued for this pairing? A token that names no
        pairing (issued before tokens did) is taken for the pairing the record holds, and
        the sync hands its connector one that names it. Before a no, the group's records
        are read again from the store: the pairing may have been made, or its token
        collected, through another front server alive at the same time (a deploy)."""
        group = self._group(group_id)
        if self._names_connector(group, connector, paired_at):
            return True
        self._read_group_again(group_id, group)
        return self._names_connector(group, connector, paired_at)

    def _names_connector(self, group, connector, paired_at):
        with self._lock:
            paired = group.paired
            return (paired is not None and paired.get('connector') == connector
                    and paired.get('token_collected_at') is not None
                    and (paired_at is None or paired_at == paired.get('paired_at')))

    def _may_offer(self, connector, owner, hashed, token):
        """May an offer under a connector id that a group's paired-printer record names be on
        offer? Only the connector's own: one carrying its token for that pairing (`pair
        --fresh` keeps the former token for this), or, before the token is collected, the
        code whose hash the record holds. Anyone else offering that connector id is a
        stranger, whose code must never name the connector. Returns (may, proof): `proof` the
        (group, paired_at) of the record the offer was proven against, None when no
        record names the connector."""
        group = self._group(owner)
        with self._lock:
            paired = copy.deepcopy(group.paired)
        if paired is None or paired.get('connector') != connector:
            return True, None
        proof = (owner, paired.get('paired_at'))
        if paired.get('token_collected_at') is None:
            return paired.get('code_hash') == hashed, proof
        identity = self.read_token_and_key(token)
        return (identity is not None and identity[0] == connector and identity[1] == owner
                and identity[3] in (None, paired.get('paired_at'))), proof

    def offer(self, body, agent, token=None, address=None, *, listed=frozenset()):
        """A connector offers its pairing code, with its former token when it has one, and
        the abilities it lists (`listed`), kept once the offer collects its token.
        Returns (token, connector, group, why): the token when a paired-printer record names
        this connector and holds the code's hash, else None with `why` the log's code for it
        (`not_paired`, or `connector_id_taken` for an offer under a connector id another connector
        holds)."""
        code = normalize_code(body.get('code'))
        if code is None:
            return None, None, None, 'not_paired'
        connector = connector_key(body.get('connector')) or connector_id_for_code(code)
        model = _printer_text(body.get('printer_model'))
        name = _printer_text(body.get('printer_name')) or (
            f'Bambu Lab {pr.model_name(model, None) or model}'[:MAX_PRINTER_TEXT] if model
            else UNNAMED_PRINTER)
        hashed = rec.code_hash(code)
        now = self.clock.now()
        with self._lock:
            if hashed in self._used:
                # A code is used once: offered again, it is not on offer.
                return None, connector, None, 'not_paired'
        hashes, connectors = self._index()
        owner = connectors.get(connector)
        proof = None
        if owner is not None:
            may, proof = self._may_offer(connector, owner, hashed, token)
            if not may:
                return None, connector, None, 'connector_id_taken'
        with self._lock:
            # The first offer of this code by this connector, whatever else it offered in
            # between: other codes under the same connector id never restart its count.
            first = self._first_offers.get((connector, hashed))
            first_at = first[0] if first is not None else now
            self._first_offers[(connector, hashed)] = (first_at, now)
            # A new code from the same connector id and the same address replaces its earlier
            # ones (the connector shows only its newest); one from another address never does.
            for (other, other_hash), earlier in list(self._offers.items()):
                if (other == connector and other_hash != hashed and address is not None
                        and earlier.address == address):
                    del self._offers[(other, other_hash)]
            self._offers[(connector, hashed)] = _Offer(hashed, name, model, now, first_at,
                                                    address, proof)
        found = hashes.get(hashed)
        if (found is None or found[1] != connector) and self._others_may_write():
            # A pairing made through another front server alive at the same time (a deploy)
            # is in the store, not in the index: it is read afresh before the answer.
            with self._lock:
                self._hashes, self._connectors = None, None
            found = self._index()[0].get(hashed)
        if found is None or found[1] != connector:
            return None, connector, None, 'not_paired'
        group_id = found[0]
        key = rec.key_fingerprint(bytes(self._keys.current))
        made = []

        def change(paired):
            made.clear()
            if paired.get('code_hash') != hashed or paired.get('connector') != connector:
                raise _Abort('changed')
            if now - rec.seconds_of(paired['paired_at']) >= self.settings.token_collection_s:
                # Past the fifteen minutes the round removes such a record in: never
                # collected now, whether or not the round has reached it.
                raise _Abort('late')
            paired['code_hash'] = None
            paired['token_collected_at'] = rec.stamp(now)
            paired['token_key'] = key
            made.append(paired)
            return paired

        try:
            self._update_paired(group_id, change)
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
        return (self.issue_token(connector, group_id, made[0]['paired_at']), connector, group_id,
                None)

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

    def start_gate(self, printer, delivery_id, instance):
        """The start gate of the code as built, with its yes written to the delivery job's
        record before it is answered: a store that fails the write raises
        StoreUnavailable, and no yes is given. Of two front server processes at once, only
        the one whose write holds the record's marker gives it."""
        outcome, first = self.engine.peek_start(printer, delivery_id, instance)
        with self._lock:
            delivery = self._deliveries.get(delivery_id)
            if delivery is not None and delivery.printer != printer:
                delivery = None
        if outcome == 'start' and first and delivery is not None:
            now = self.clock.now()
            name = instance[:64]

            def change(record):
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
        self._settle([delivery_id] if delivery is not None else ())
        return outcome

    def live_of_connector(self, printer):
        """The ids of this printer's (`(group, connector)`) delivery jobs whose record has not
        ended: a sync settles them all, so that a repeat of a sync answered 503 writes the
        moment the first one brought, which the engine no longer counts as a change."""
        with self._lock:
            return [d.id for d in self._deliveries.values()
                    if d.printer == printer and d.ended is None]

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
        """This pairing's delivery jobs whose file the connector is to remove, oldest end
        first: ended, sent to this connector under the group's pairing that holds now, with a
        `printer_file` and no `file_removed_at`. A record is removed a day after its delivery
        job ended, so a file not reported removed within that day is never named again."""
        group_id, connector = printer
        group = self._group(group_id)
        with self._lock:
            paired = group.paired
        if paired is None or paired.get('connector') != connector:
            return []
        named = [d for d in self._under_pairing(group, self._of_group(group_id))
                 if d.connector == connector and d.ended is not None
                 and isinstance(d.record.get('printer_file'), str)
                 and d.record.get('file_removed_at') is None]
        return sorted(named, key=lambda d: (rec.seconds_of(d.record.get('ended_at')) or 0.0,
                                            d.id))

    def files_to_remove(self, printer):
        """The sync answer's `remove`: at most MAX_FILES_TO_REMOVE names, oldest first."""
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
                   f'{errors.exception_text(error)}')
        self._settle([delivery.id])

    @staticmethod
    def same_download(delivery, download):
        return isinstance(download, str) and hmac.compare_digest(
            delivery.record['download'].encode(), download.encode())
