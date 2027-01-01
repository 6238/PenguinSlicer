"""Connector telemetry, the connector's half (README-details.md, "Connector telemetry").

The connector notes a **report** about itself as each thing of the first set of events happens
(`Telemetry.note`), keeps the reports in its memory, at most QUEUE_REPORTS, and sends them to
the relay in a request of their own, `POST /printer/connector/telemetry`, at most one every
EVERY_S seconds and one at a time (`Telemetry.send_due`, called by the run loop between its
syncs; the held sync has a thread of its own, so it never delays a report).

What a report never holds: the printer's access code, the token, a pairing code, the
contents of any file, the settings file's text, the environment, or a path on the connector's
computer. Every text a report carries passes through `clean`, which replaces each of the
secrets the connector holds, wherever it appears, by `<secret>`, the connector's home and the
user's home by `<home>` and the connector's other folders by `<folder>`, and cuts the text to
its length. Nothing in this module reads a file.

`PrinterWatch` turns what the printer library says about its connection (each attempt, a
success, a failure with its reason, a loss) into the reports about connecting to the
printer. `RelayWatch` turns the run loop's failed and answered requests into one
`relay_unreachable` report once the relay answers again.

The reports' names and fields are those of the relay's table (relay/telemetry.py); the
fixture files in delivery/relay/tests/fixtures/telemetry/ keep the two halves, and any
connector in another language, to the same list.
"""

import errno
import json
import platform as platform_module
import random
import re
import secrets as secrets_module
import socket
import ssl
import threading
import time
from collections import deque
from datetime import datetime, timezone

from penguin_delivery_connector import retrying
from penguin_delivery_connector.relay_client import ChallengeDetected, RelayError, RelayUnreachable

#: The most reports kept in memory, unsent.
QUEUE_REPORTS = 500
#: The shortest time between two requests.
EVERY_S = 10.0
#: The most reports in one request, and the most bytes of its body; MAX_BODY_BYTES also
#: bounds the reports of a request that carries printer messages.
MAX_REPORTS = 50
MAX_BODY_BYTES = 32_768
#: The most bytes of a request that carries printer messages (printer_messages.py): sent
#: only with a token, to a relay that lists `printer_messages`.
MAX_PROVEN_BODY_BYTES = 1_048_576
#: The ability a relay lists when it takes printer messages.
PRINTER_MESSAGES = 'printer_messages'
#: The most bytes of one report as JSON (UTF-8).
MAX_REPORT_BYTES = 2048
#: The lengths of a report's texts.
MAX_TEXT_CHARS = 300
MAX_DETAIL_CHARS = 1000
MAX_TRACE_CHARS = 2000
#: A failed request waits retrying's waits (from retrying.FIRST_WAIT_S, growing to its
#: ceiling, each spread at random), as the sync does; EVERY_S is the rhythm of requests that
#: are answered, not a floor under those waits.
#: A Retry-After longer than this is not waited for whole.
MAX_RETRY_AFTER = 300.0
#: The wall clock moving this much further than the connector's own clock between two looks is
#: the computer having slept.
SLEPT_S = 30.0
#: A wait taking this much longer than asked is the connector running late; said at most once
#: in LATE_EVERY_S.
LATE_S = 5.0
LATE_EVERY_S = 10 * 60.0

#: What replaces a secret, a home folder and another of the connector's folders in a text.
SECRET, HOME, FOLDER = '<secret>', '<home>', '<folder>'

#: The first set of events: (level, may a connector with no token send it, its fields).
EVENTS = {
    'connector_started': ('info', True, ('paired', 'previous_run', 'relay_host', 'printer_model',
                                         'fetched', 'fetch_error', 'code_of')),
    'connector_stopping': ('info', True, ('why', 'ran_s')),
    'connector_unpaired': ('warning', True, ()),
    'pairing_offered': ('info', True, ('code_valid_s',)),
    'printer_connecting': ('info', True, ('attempt', 'printer_address', 'found_by')),
    'printer_connected': ('info', True, ('attempt', 'took_ms', 'tls_version')),
    'printer_connect_failed': ('warning', True,
                               ('attempt', 'reason', 'took_ms', 'next_try_s', 'detail')),
    'printer_connection_lost': ('warning', True,
                                ('connected_s', 'reason', 'last_document_age_s', 'detail')),
    'printer_reconnected': ('info', True, ('out_of_reach_s', 'attempts')),
    'relay_unreachable': ('warning', True, ('for_s', 'failures', 'last_reason', 'detail')),
    'computer_slept': ('info', True, ('slept_s',)),
    'connector_late': ('warning', True, ('asked_s', 'took_s', 'doing')),
    'reports_dropped': ('warning', True, ('count', 'why', 'since')),
    'printer_messages_dropped': ('warning', True, ('count', 'bytes', 'reason')),
    'printer_report_cut': ('warning', True, ('bytes',)),
    'connection_checked': ('warning', True,
                           ('step', 'outcome', 'reason', 'took_ms', 'system', 'command')),
    'job_received': ('info', False, ('delivery', 'size_bytes')),
    'fetch_done': ('info', False, ('delivery', 'took_ms', 'bytes', 'attempts')),
    'fetch_failed': ('warning', False, ('delivery', 'attempt', 'reason', 'detail')),
    'upload_done': ('info', False, ('delivery', 'took_ms', 'bytes', 'attempts', 'tls_version',
                                    'send_ms', 'close_ms', 'answer_ms', 'listing_ms')),
    'upload_failed': ('warning', False, ('delivery', 'attempt', 'reason', 'detail', 'send_ms',
                                         'close_ms', 'answer_ms', 'listing_ms')),
    'gate_answered': ('info', False, ('delivery', 'outcome', 'took_ms')),
    'start_sent': ('info', False, ('delivery', 'after_gate_ms')),
    'first_status_after_start': ('info', False,
                                 ('delivery', 'after_ms', 'printer_state', 'shows_print',
                                  'stage_code')),
    'job_ended': ('info', False, ('delivery', 'ok', 'code', 'stage')),
    'print_stop_sent': ('info', False, ('print_stop', 'watch', 'delivery', 'published')),
    'print_stop_held': ('info', False, ('print_stop', 'why', 'delivery')),
    'warning_answer_sent': ('info', False, ('warning_answer', 'watch', 'delivery', 'published')),
    'warning_answer_held': ('info', False, ('warning_answer', 'why', 'delivery')),
    'file_removed': ('info', False, ('delivery', 'outcome', 'detail')),
    # A printer that cannot be connected to (outage.py, looking.py, connection_change.py).
    'printer_probe': ('info', False,
                      ('case', 'tries', 'last_reason', 'status_port', 'status_port_ms',
                       'file_port', 'file_port_ms', 'ping', 'ping_ms', 'device',
                       'device_digest_now', 'device_digest_then', 'address_now',
                       'address_then', 'same_network', 'same_router', 'router_digest_now',
                       'router_digest_then', 'other_serial_end', 'search_addresses',
                       'search_found', 'search_ms')),
    'printer_certificate': ('info', False, ('port', 'serial_end', 'issuer', 'key_digest')),
    'printer_followed': ('info', False, ('from', 'to', 'found_by')),
    'printer_follow_refused': ('warning', False, ('address', 'found_by', 'other_serial_end')),
    'connection_change': ('info', False, ('change_id', 'value', 'result')),
    # The answer for a printer's three values (contracts/connector-relay.md, "The three
    # values"): the ask and, beside it, the printer; never a value.
    'printer_values_given': ('info', False, ('ask',)),
    'error': ('error', True, ('doing', 'kind', 'message', 'where', 'trace', 'delivery')),
    'note': ('info', True, ('kind',)),
}

#: The printer events that name the printer by its id, `printer`, beside their row's fields
#: (contracts/connector-relay.md, To be built, "Telemetry", and the answer for a printer's
#: three values); the relay reads it from these seven (its own `PRINTER_EVENTS`). A note
#: names it as one of its own fields.
PRINTER_EVENTS = frozenset({'printer_probe', 'printer_certificate', 'printer_connecting',
                            'printer_followed', 'printer_follow_refused',
                            'connection_change', 'printer_values_given'})
_PRINTER_ID = re.compile(r'p[0-9a-f]{16}')

#: The event of a line of the log file with no event of its own (telling.py): its `kind`, a
#: word, and the line's own fields, cleaned as every field is.
NOTE = 'note'
ERROR = 'error'
#: The events that carry fields of their own beside their row's.
OPEN_EVENTS = frozenset({NOTE})
#: A note's kind, and the name of each of its own fields: a word.
WORD_RE = re.compile(r'[a-z][a-z0-9_]{0,63}')
FIELD_RE = re.compile(r'[a-z][a-z0-9_]{0,31}')
#: The most fields of a note's own.
MAX_NOTE_FIELDS = 8

#: The most characters of `connector_started`'s `fetch_error`, the last lines of `uv`'s error.
MAX_FETCH_ERROR_CHARS = 400

_LENGTHS = {'detail': MAX_DETAIL_CHARS, 'trace': MAX_TRACE_CHARS,
            'fetch_error': MAX_FETCH_ERROR_CHARS}

#: The packages whose frames a trace names: the connector's and the printer library's.
TRACED_PACKAGES = ('penguin_delivery_connector', 'bambulabs_api')


def clean(text, secrets=(), homes=(), folders=(), limit=MAX_TEXT_CHARS):
    """`text` with every secret replaced by `<secret>`, every home folder by `<home>`, every
    other folder of the connector's by `<folder>`, each found in any case (a Windows path names
    one folder in any case), cut to `limit` characters. A secret or a folder shorter than
    four characters is left: it would be found by chance."""
    if not isinstance(text, str):
        text = str(text)
    for secret in sorted({s for s in secrets if isinstance(s, str) and len(s) >= 4},
                         key=len, reverse=True):
        text = re.sub(re.escape(secret), SECRET, text, flags=re.IGNORECASE)
    # The longest path first, so that a folder inside a home is named as the folder.
    marked = [(p, HOME) for p in homes] + [(p, FOLDER) for p in folders]
    for path, mark in sorted(((p, m) for p, m in marked if isinstance(p, str) and len(p) >= 4),
                             key=lambda item: len(item[0]), reverse=True):
        for form in {path, path.replace('\\', '/'), path.replace('/', '\\')}:
            text = re.sub(re.escape(form), mark.replace('\\', r'\\'), text,
                          flags=re.IGNORECASE)
    return text[:limit]


def clean_trace(text, secrets=(), homes=(), folders=(), limit=MAX_TRACE_CHARS):
    """A trace cleaned as `clean` does, kept from its newest end: its outermost frames go
    first when it is too long."""
    text = clean(text, secrets, homes, folders, limit=len(str(text)) + 1)
    if len(text) <= limit:
        return text
    frames = text.split(' > ')
    while len(frames) > 1 and len('… > ' + ' > '.join(frames)) > limit:
        frames = frames[1:]
    return ('… > ' + ' > '.join(frames))[-limit:]


def pairing_code_forms(code):
    """Every form a pairing code could take in a text."""
    if not isinstance(code, str) or not code:
        return []
    forms = [code]
    if len(code) == 8:
        forms += [f'{code[:4]}-{code[4:]}', f'{code[:4]} {code[4:]}']
    return forms


def frames_of(error):
    """The frames of an exception's traceback inside the connector and the printer library, as
    `module:function:line`, newest last; no values, no paths."""
    frames = []
    tb = getattr(error, '__traceback__', None)
    while tb is not None:
        code = tb.tb_frame.f_code
        module = _module_of(code.co_filename)
        if module is not None:
            frames.append(f'{module}:{code.co_name}:{tb.tb_lineno}')
        tb = tb.tb_next
    return frames


def error_fields(doing, error, *, delivery=None):
    """The `error` report's fields for an exception caught: its kind, its message, the
    innermost frame inside the connector and the frames inside the connector and the printer
    library."""
    frames = frames_of(error)
    own = [f for f in frames if f.startswith('penguin_delivery_connector')]
    return {'doing': doing, 'kind': error.__class__.__name__, 'message': _one_line(error),
            'where': (own or frames or ['unknown'])[-1], 'trace': ' > '.join(frames) or None,
            'delivery': delivery}


def _module_of(filename):
    parts = filename.replace('\\', '/').split('/')
    for index, part in enumerate(parts):
        if part in TRACED_PACKAGES:
            rest = [p for p in parts[index + 1:]]
            if not rest:
                return part
            rest[-1] = rest[-1][:-3] if rest[-1].endswith('.py') else rest[-1]
            return '.'.join([part] + rest)
    return None


def _size(report):
    return len(json.dumps(report, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def _sent_size(report):
    """The bytes of `report` as the relay client sends it: JSON with its default spaces and
    every character outside ASCII escaped, never fewer than `_size`."""
    return len(json.dumps(report).encode('ascii'))


def fit(report, limit=MAX_REPORT_BYTES):
    """The report fitted to `limit` bytes: the outermost frames of `trace` dropped first,
    then `detail` shortened, then `message`, each ending in `…`. None when it still does not
    fit."""
    fields = report['fields']
    if _size(report) <= limit:
        return report
    trace = fields.get('trace')
    if isinstance(trace, str) and trace:
        frames = trace.split(' > ')
        while len(frames) > 1 and _size(report) > limit:
            frames = frames[1:]
            fields['trace'] = '… > ' + ' > '.join(frames)
    for name in ('detail', 'message'):
        value = fields.get(name)
        while isinstance(value, str) and len(value) > 1 and _size(report) > limit:
            over = _size(report) - limit
            keep = max(0, len(value) - max(over, len(value) // 8, 1) - 1)
            value = value[:keep] + '…'      # keep 0 leaves '…' alone, and the loop ends
            fields[name] = value
    return report if _size(report) <= limit else None


def platform_facts(*, system=platform_module.system, release=platform_module.release,
                   version=platform_module.version, machine=platform_module.machine,
                   implementation=platform_module.python_implementation,
                   python=platform_module.python_version, mac_ver=platform_module.mac_ver,
                   win32_ver=platform_module.win32_ver):
    """`os` (Windows, macOS, Linux or the system's own name), `os_version`, `machine` and
    `runtime`, each a string of at most 64 characters."""
    name = system() or 'unknown'
    os_version = release() or ''
    if name == 'Darwin':
        name, os_version = 'macOS', mac_ver()[0] or os_version
    elif name == 'Windows':
        os_version = win32_ver()[1] or version() or os_version
    return {'os': name[:64], 'os_version': (os_version or 'unknown')[:64],
            'machine': (machine() or 'unknown')[:64],
            'runtime': f'{implementation()} {python()}'[:64]}


def stamp(seconds):
    """UTC, RFC 3339 to the millisecond: when the connector noted a report, by its own clock."""
    moment = datetime.fromtimestamp(seconds, tz=timezone.utc)
    return moment.strftime('%Y-%m-%dT%H:%M:%S.') + f'{moment.microsecond // 1000:03d}Z'


def relay_reason(error):
    """A failed request to the relay in one of `relay_unreachable`'s few words."""
    name = error.__class__.__name__
    text = str(error)
    if name == 'ChallengeDetected':
        return 'challenge'
    if ' answered 5' in text and 'failed)' in text:
        return 'http_5xx'
    if 'in time' in text or 'timed out' in text.lower():
        return 'timeout'
    if 'refused' in text:
        return 'refused'
    if 'TLS' in text or 'SSL' in text:
        return 'tls'
    if 'DNS' in text or 'could not be looked up' in text:
        return 'name'
    return 'other'


def connect_reason(error):
    """A failed connection to the printer in one of `printer_connect_failed`'s few words."""
    if isinstance(error, (socket.timeout, TimeoutError)):
        return 'timeout'
    if isinstance(error, ConnectionRefusedError):
        return 'refused'
    if isinstance(error, (ssl.SSLError, ssl.CertificateError)):
        return 'tls'
    if isinstance(error, socket.gaierror):
        return 'name'
    number = getattr(error, 'errno', None)
    if number in (errno.EHOSTUNREACH, errno.ENETUNREACH, getattr(errno, 'EHOSTDOWN', -1)):
        return 'no_route'
    if number == errno.ECONNREFUSED:
        return 'refused'
    if number == errno.ETIMEDOUT:
        return 'timeout'
    return 'other'


def _answered(error):
    """Did the relay answer, with a status the telemetry request does not expect (a 404 from
    the older relay, which has no telemetry route)? No answer, a 5xx and a page in front of
    the relay are the relay out of reach; anything that is not the relay client's is too."""
    return (isinstance(error, RelayError)
            and not isinstance(error, (RelayUnreachable, ChallengeDetected)))


def _one_line(error):
    text = str(error) if not isinstance(error, str) else error
    lines = text.splitlines()
    return lines[0] if lines else ''


#: What the marker of a run holds: a run going on (or cut off), and one that stopped on
#: purpose.
RUNNING, STOPPED = 'running\n', 'stopped\n'


def previous_run(path):
    """How the previous run ended, from the marker in the connector's home: `first` (no marker:
    this connector has not run here before), `clean` (it stopped on purpose) or `cut_off` (a
    crash, a power cut, the window closed). A marker that cannot be read is `cut_off`."""
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read(64)
    except FileNotFoundError:
        return 'first'
    except (OSError, ValueError):
        return 'cut_off'
    return 'clean' if text == STOPPED else 'cut_off'


def mark_run(path, text):
    """Write the marker. Never raises: a home that cannot be written loses only the word on
    the next start."""
    try:
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return True
    except OSError:
        return False


class Telemetry:
    """The connector's reports: noted as things happen, kept in memory, sent to the relay.

    `relay` is the RelayClient (its `token` and `telemetry`); `config` the connector's settings
    (its access code, token and pairing code are the secrets `clean` removes; the connector
    id is not a secret, and every report's body carries it);
    `clock` the monotonic clock every wait is measured on; `wall` the wall clock a report's
    `at` is read from; `folders` the connector's folders besides the homes (its downloads)."""

    def __init__(self, relay, config, *, clock=time.monotonic, wall=time.time,
                 rand=random.random, boot=None, platform=None, homes=(), folders=(),
                 printer_messages=None):
        self.relay = relay
        #: The store of the printer's messages (printer_messages.PrinterMessages), sent
        #: beside the reports; None sends none.
        self.printer_messages = printer_messages
        self.config = config
        self.clock = clock
        self.wall = wall
        self.rand = rand
        self.boot = boot or secrets_module.token_hex(4)
        self.platform = platform if platform is not None else platform_facts()
        self.homes = tuple(h for h in homes if h)
        self.folders = tuple(f for f in folders if f)
        self._lock = threading.Lock()
        self._sending = threading.Lock()
        self._queue = deque()
        #: Secrets beside the settings' (add_secret).
        self._more_secrets = []
        self._n = 0
        #: why -> [count, since, first]: reports dropped and not yet said; `first` is the
        #: `n` of the first of them, which the report saying so takes unless the relay may
        #: have taken that `n` already.
        self._dropped = {}
        #: The highest `n` the relay may have taken: the `accepted_through` of an answered
        #: request, the last `n` of one in flight or unanswered; 0 before the first.
        self._in_flight_through = 0
        self._next_at = None            # None: at once (the first report after a start)
        self._backoff = retrying.FIRST_WAIT_S
        #: A token the relay refused (401 or 403): never sent with a report again.
        self._refused_token = None
        self.requests = 0
        self.last_answer = None
        #: The RelayWatch the run loop attaches: telemetry's own requests count toward the
        #: relay being out of reach, as the loop's do.
        self.watch = None

    # -- noting a report --------------------------------------------------------------------

    def secrets(self):
        config = self.config
        # Every printer's access code (the several printers design), and the token.
        codes = [getattr(entry, 'access_code', None)
                 for entry in list(getattr(config, 'printers', None) or ())]
        found = [*codes, getattr(config, 'access_code', None), getattr(config, 'token', None),
                 getattr(self.relay, 'token', None), self._refused_token]
        found += pairing_code_forms(getattr(config, 'pairing_code', None))
        found += self._more_secrets
        return [value for value in found if value]

    def add_secret(self, value):
        """One more secret every text is cleaned of, for the whole run: an access code a
        connection change brought, before any try of it."""
        if isinstance(value, str) and value and value not in self._more_secrets:
            self._more_secrets.append(value)

    def clean(self, text, limit=MAX_TEXT_CHARS):
        return clean(text, self.secrets(), self.homes, self.folders, limit)

    def note(self, event, **fields):
        """Note one report. Never raises: telemetry must never break what it reports on."""
        try:
            self._note(event, fields)
        except Exception:                   # noqa: BLE001  (a fault here is never the connector's)
            pass

    def _note(self, event, fields):
        row = EVENTS.get(event)
        if row is None:
            return
        level, _before_pairing, names = row
        if event in OPEN_EVENTS:
            kind = fields.get('kind')
            fields = dict(fields, kind=kind if isinstance(kind, str)
                          and WORD_RE.fullmatch(kind) else 'other')
            # Its own fields: a text, a number or a yes or no each, the first
            # MAX_NOTE_FIELDS of them, as the relay keeps them.
            own = [name for name, value in fields.items()
                   if name not in names and name != '_n' and isinstance(name, str)
                   and FIELD_RE.fullmatch(name)
                   and isinstance(value, (str, int, float, bool))]
            names = tuple(names) + tuple(own[:MAX_NOTE_FIELDS])
        kept = {}
        printer = fields.get('printer')
        if event in PRINTER_EVENTS and isinstance(printer, str) and _PRINTER_ID.fullmatch(
                printer):
            kept['printer'] = printer
        for name in names:
            value = fields.get(name)
            if value is None:
                continue
            if isinstance(value, str) and name == 'trace':
                value = clean_trace(value, self.secrets(), self.homes, self.folders)
            elif isinstance(value, str):
                value = self.clean(value, _LENGTHS.get(name, MAX_TEXT_CHARS))
            elif isinstance(value, float):
                value = round(value, 3)
            kept[name] = value
        with self._lock:
            slot = fields.get('_n')
            if slot is None:
                self._n += 1
                slot = self._n
            report = {'n': slot, 'at': stamp(self.wall()), 'event': event, 'level': level,
                      'fields': kept}
            fitted = fit(report)
            if fitted is None:
                self._count_dropped('too_large', 1, slot)
                return
            self._keep(fitted)

    def _keep(self, report):
        """One report into the memory, in order of `n`; past QUEUE_REPORTS the oldest goes,
        counted, but never a report that says what was dropped."""
        if self._queue and self._queue[-1]['n'] > report['n']:
            ordered = sorted([*self._queue, report], key=lambda r: r['n'])
            self._queue.clear()
            self._queue.extend(ordered)
        else:
            self._queue.append(report)
        while len(self._queue) > QUEUE_REPORTS:
            oldest = next(r for r in self._queue if r['event'] != 'reports_dropped')
            self._queue.remove(oldest)
            self._count_dropped('memory_full', 1, oldest['n'])

    def _count_dropped(self, why, count, first):
        """Count `count` reports dropped for `why`, the first of them numbered `first`;
        `since` is the time of the first drop not yet said, by the connector's wall clock."""
        entry = self._dropped.setdefault(why, [0, stamp(self.wall()), first])
        entry[0] += count

    def note_error(self, doing, error, *, delivery=None):
        """An exception the connector caught: its kind, its message, the innermost frame inside
        the connector and the frames inside the connector and the printer library."""
        self.note(ERROR, **error_fields(doing, error, delivery=delivery))

    def pending(self):
        with self._lock:
            return list(self._queue)

    # -- sending ----------------------------------------------------------------------------

    def due(self):
        # The store's drops are only asked about here, and said (taken into a report) by
        # _send alone: said at each poll, a full store would make a report a second and
        # push the oldest reports out of the memory.
        with self._lock:
            has = bool(self._queue) or bool(self._dropped)
        if not has and self.printer_messages is not None:
            has = self.printer_messages.has_dropped()
        if not has and self._printer_messages_go(self._token()):
            has = bool(self.printer_messages.waiting(MAX_PROVEN_BODY_BYTES))
        return has and (self._next_at is None or self.clock() >= self._next_at)

    def _printer_messages_go(self, token):
        """Printer messages go in this request: there is a store, the connector has a token
        to send them with, and the relay's last answer listed `printer_messages`. (The store
        itself offers none until the relay's sync answer said to send them.)"""
        if self.printer_messages is None or not token:
            return False
        can = getattr(self.relay, 'relay_can', None)
        return bool(can is not None and can(PRINTER_MESSAGES))

    def _say_printer_messages_dropped(self):
        """Each reason the store dropped printer messages for since it was last asked, as a
        `printer_messages_dropped` report."""
        if self.printer_messages is None:
            return
        while True:
            fields = self.printer_messages.dropped()
            if fields is None:
                return
            self.note('printer_messages_dropped', **fields)

    def send_due(self):
        """Send one request when one is due. True when a request was made."""
        if not self.due():
            return False
        if not self._sending.acquire(blocking=False):
            return False                    # one request in flight at a time
        try:
            self._send()
        finally:
            self._sending.release()
        return True

    def flush(self):
        """At a stop: one last request, whatever the time since the last."""
        self._next_at = None
        return self.send_due()

    def _say_dropped(self):
        """The reports dropped since the last request, said in a report of their own for
        each reason. The report takes the `n` of the first report it counts, free since that
        one was dropped and never taken by the relay, so it stands where that report stood:
        at the head of the next request for a full memory or a refused request. When the
        relay may have taken that `n` (the report was in a request in flight), it takes the
        next `n`, in its turn."""
        with self._lock:
            dropped, self._dropped = self._dropped, {}
            taken = self._in_flight_through
        for why, (count, since, slot) in sorted(dropped.items()):
            self.note('reports_dropped', count=count, why=why, since=since,
                      _n=slot if slot > taken else None)

    def _body(self, token=None):
        """The next request's body, measured as the relay client sends it: its head and as
        many of the oldest reports as keep it within MAX_BODY_BYTES; then, when printer
        messages go (`_printer_messages_go`), the list `printer_messages` with as many of
        the oldest waiting as keep the whole within MAX_PROVEN_BODY_BYTES."""
        # No `version`: retired (contracts/connector-relay.md); the code id and build time
        # go in every request's User-Agent.
        body = {'connector': getattr(self.config, 'connector_id', None), 'boot': self.boot,
                'platform': dict(self.platform), 'reports': []}
        with self._lock:
            reports, size = body['reports'], _sent_size(body)
            for report in self._queue:
                if len(reports) == MAX_REPORTS:
                    break
                grown = size + _sent_size(report) + (2 if reports else 0)    # ', '
                if grown > MAX_BODY_BYTES:
                    break
                reports.append(report)
                size = grown
        if self._printer_messages_go(token):
            body['printer_messages'] = []
            room = MAX_PROVEN_BODY_BYTES - _sent_size(body)
            entries = self.printer_messages.waiting(room)
            if entries:
                body['printer_messages'] = entries
            else:
                del body['printer_messages']
        return body

    def _token(self):
        token = getattr(self.relay, 'token', None)
        return token if token and token != self._refused_token else None

    def _send(self):
        self._say_printer_messages_dropped()
        self._say_dropped()
        token = self._token()
        body = self._body(token)
        if not body['reports'] and not body.get('printer_messages'):    # pragma: no cover
            # Only a guard: due() needs a report, a drop or a waiting printer message, a
            # drop is said in a report, and one report is at most 2,048 bytes, so a body
            # never comes out empty.
            return
        self.requests += 1
        now = self.clock()
        with self._lock:
            before = self._in_flight_through
            if body['reports']:
                self._in_flight_through = max(before, body['reports'][-1]['n'])
        try:
            outcome, value = self.relay.telemetry(body, token=token)
        except Exception as error:          # noqa: BLE001  (any failure: keep and wait)
            self.last_answer = ('failed', relay_reason(error))
            if self.watch is not None:
                if _answered(error):
                    # An answer outside the protocol (the older relay's 404): the relay is
                    # within reach, only without this route.
                    self.watch.answered()
                else:
                    self.watch.failed(error)
            self._wait_after_failure(now)
            return
        self.last_answer = (outcome, value)
        if self.watch is not None:
            self.watch.answered()
        if outcome in ('accepted', 'rate_limited'):
            # Answered: the relay took through `accepted_through`, or nothing (a 429).
            taken = value if outcome == 'accepted' and isinstance(value, int) else before
            with self._lock:
                self._in_flight_through = max(before, taken)
        if outcome == 'accepted':
            self._forget_through(value)
            if body.get('printer_messages'):
                # Printer messages are forgotten only at or below the relay's mark, and only
                # from an accepted request: every other outcome sends them again.
                self.printer_messages.acknowledged(
                    getattr(self.relay, 'printer_messages_through', None))
            self._backoff = retrying.FIRST_WAIT_S
            self._next_at = now + EVERY_S
        elif outcome in ('repair', 'removed'):
            # From now on unproven: the reports go again, without the token.
            self._refused_token = token
            self._next_at = now
        elif outcome == 'unpaired':
            # A bare 403 (rule 8): no record named the token's pairing, which may pass (a
            # front server of before during a deploy). The token is kept, and the reports go
            # again with it after the one retry policy's wait.
            self._wait_after_failure(now)
        elif outcome == 'refused':
            sent = body['reports']
            if sent:
                self._forget_through(sent[-1]['n'])
            with self._lock:
                # A refused request was taken in no part: its numbers are free again.
                self._in_flight_through = before
                if sent:
                    self._count_dropped('refused', len(sent), sent[0]['n'])
            self._next_at = now + EVERY_S
        elif outcome == 'rate_limited':
            self._next_at = now + max(EVERY_S, min(float(value or 60.0), MAX_RETRY_AFTER))
        else:
            self._wait_after_failure(now)

    def _forget_through(self, through):
        if not isinstance(through, int) or isinstance(through, bool):
            return
        with self._lock:
            while self._queue and self._queue[0]['n'] <= through:
                self._queue.popleft()

    def _wait_after_failure(self, now):
        self._next_at = now + retrying.spread(self._backoff, self.rand())
        self._backoff = retrying.next_wait(self._backoff)


#: The screen's lines for the server not answering, and for the printer not answering: one
#: when it begins (telling.SINCE becomes the time of day), one when it ends.
RELAY_SILENT = 'PenguinSlicer has not answered since {since}.'
RELAY_BACK = 'PenguinSlicer is answering again, {after}.'
#: `{printer}` is the printer's name in the Onshape group, or "The printer" before the relay
#: has named it.
PRINTER_SILENT = '{printer} has not answered since {since}.'
PRINTER_BACK = '{printer} is answering again, {after}.'
THE_PRINTER = 'The printer'


def _ended(telling, words):
    return lambda seconds: words.replace('{after}', telling.after(seconds))


class PrinterTelling:
    """The connector's telling (telling.py) as one printer's code uses it: every note names
    the printer's id (`printer`, the several printers design), and a lasting condition is this
    printer's own. `printer_id` may be set later (the printer of before, once assigned)."""

    def __init__(self, telling, printer_id=None):
        self.telling = telling
        self.printer_id = printer_id or None

    @property
    def wall(self):
        return self.telling.wall

    @property
    def telemetry(self):
        return getattr(self.telling, 'telemetry', None)

    def after(self, seconds):
        return self.telling.after(seconds)

    def say(self, text):
        self.telling.say(text)

    def note(self, kind, text, /, **fields):
        if fields.get('printer') is None and self.printer_id:
            fields['printer'] = self.printer_id
        self.telling.note(kind, text, **fields)

    def note_error(self, doing, error, *, delivery=None, said=None):
        self.telling.note_error(doing, error, delivery=delivery, said=said)

    def add_secret(self, value):
        told = getattr(self.telling, 'add_secret', None)
        if told is not None:
            told(value)

    def lasting(self, key, began, ended):
        return self.telling.lasting(f'{key} {self.printer_id or ""}'.strip(), began, ended)


class RelayWatch:
    """The relay out of reach: one line on the screen when the first request fails, one when
    it answers again (`telling.lasting`), and the report, noted once it answers again, with
    for how long, how many requests failed and the last reason. `telling` is the Telling
    (telling.py) of the connector's screen, log file and telemetry."""

    def __init__(self, telling, clock):
        self.telling = telling
        self.clock = clock
        self.silence = telling.lasting('server', RELAY_SILENT, _ended(telling, RELAY_BACK))
        self._since = None
        self._failures = 0
        self._last = None

    def failed(self, error):
        if self._since is None:
            self._since = self.clock()
        self._failures += 1
        self._last = error
        self.silence.begin()

    def answered(self):
        if self._since is None:
            return
        error = self._last
        for_s = round(self.clock() - self._since, 1)
        self.telling.note('relay_unreachable',
                          f'PenguinSlicer answered again after {for_s} s and '
                          f'{self._failures} failed request(s); the last: {_one_line(error)}',
                          for_s=for_s, failures=self._failures,
                          last_reason=relay_reason(error), detail=_one_line(error))
        self._since, self._failures, self._last = None, 0, None
        self.silence.end()


class PrinterWatch:
    """What the printer library says about its connection: each attempt, its success or
    failure with the reason and the wait before the next, a connection lost, and the first
    connection after a loss, each a line of the log file and its report; and one line on the
    screen when the printer stops answering (or does not answer at the start) and one when
    it answers again (`telling.lasting`). Called on the library's own thread."""

    def __init__(self, telling, clock, *, address, found_by, name=''):
        self.telling = telling
        self.clock = clock
        self.address = address
        self.found_by = found_by
        named = name or THE_PRINTER
        self.silence = telling.lasting('printer', PRINTER_SILENT.replace('{printer}', named),
                                       _ended(telling, PRINTER_BACK.replace('{printer}',
                                                                            named)))
        self._lock = threading.Lock()
        self.attempt = 0
        self._attempt_at = None
        self._connected_at = None
        self._lost_at = None

    def __call__(self, kind, **facts):
        try:
            with self._lock:
                getattr(self, f'_{kind}')(**facts)
        except Exception:                   # noqa: BLE001  (never the library's thread)
            pass

    def moved(self, address, found_by):
        """The connector uses the printer at another address from now on (following, or an
        address entered on the page): `printer_connecting` names it and how it was found."""
        with self._lock:
            self.address = address
            self.found_by = found_by

    def _attempting(self):
        self.attempt += 1
        self._attempt_at = self.clock()
        self.telling.note('printer_connecting',
                          f'connecting to the printer at {self.address} (attempt '
                          f'{self.attempt})',
                          attempt=self.attempt, printer_address=self.address,
                          found_by=self.found_by)

    def _took_ms(self):
        return None if self._attempt_at is None else int((self.clock() - self._attempt_at) * 1000)

    def _failed(self, reason, detail=None, next_try_s=None):
        self.telling.note('printer_connect_failed',
                          f'the printer at {self.address} did not answer ({reason}'
                          + (f': {detail}' if detail else '') + ')'
                          + (f'; trying again in {next_try_s} s' if next_try_s is not None
                             else ''),
                          attempt=self.attempt, reason=reason, took_ms=self._took_ms(),
                          next_try_s=next_try_s, detail=detail)
        self.silence.begin()

    def _connected(self, tls_version=None):
        now = self.clock()
        self.telling.note('printer_connected', f'connected to the printer at {self.address}',
                          attempt=self.attempt, took_ms=self._took_ms(),
                          tls_version=tls_version)
        if self._lost_at is not None:
            self.telling.note('printer_reconnected',
                              f'the printer at {self.address} answered again after '
                              f'{int(now - self._lost_at)} s',
                              out_of_reach_s=round(now - self._lost_at, 1),
                              attempts=self.attempt)
            self._lost_at = None
        self.silence.end()
        self._connected_at = now
        self.attempt = 0

    def _lost(self, reason='other', detail=None, last_document_age_s=None):
        if self._connected_at is None:
            return                          # the end of a refused attempt, said already
        now = self.clock()
        self.telling.note('printer_connection_lost',
                          f'the printer at {self.address} stopped answering ({reason}'
                          + (f': {detail}' if detail else '') + ')',
                          connected_s=round(now - self._connected_at, 1), reason=reason,
                          last_document_age_s=last_document_age_s, detail=detail)
        self._connected_at = None
        self._lost_at = now
        self.silence.begin()


class LoopWatch:
    """The computer having slept, and the connector running late, seen around one wait: the
    wall clock moving SLEPT_S further than the connector's own clock, or the wait taking LATE_S
    longer than asked (said at most once in LATE_EVERY_S)."""

    def __init__(self, telemetry, clock, wall):
        self.telemetry = telemetry
        self.clock = clock
        self.wall = wall
        self._late_at = None

    def before(self):
        return self.clock(), self.wall()

    def after(self, look, asked_s, doing):
        own_at, wall_at = look
        took = self.clock() - own_at
        moved = self.wall() - wall_at
        if moved - took > SLEPT_S:
            self.telemetry.note('computer_slept', slept_s=round(moved - took, 1))
        if took - asked_s > LATE_S:
            now = self.clock()
            if self._late_at is None or now - self._late_at >= LATE_EVERY_S:
                self._late_at = now
                self.telemetry.note('connector_late', asked_s=round(asked_s, 3),
                                    took_s=round(took, 3), doing=doing)
