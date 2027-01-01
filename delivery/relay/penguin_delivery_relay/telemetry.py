"""Connector telemetry, the relay's half (README-details.md, "Connector telemetry").

`POST /printer/connector/telemetry` (connector_app.py) hands each request to `Intake.take`, which
answers it and turns each report it keeps into one line of component `connector` through the
caller's `log`. The request, its answers and its limits are fixed by
contracts/connector-relay.md; the events and their fields are printer delivery's own list. The
front server only routes the request and writes the lines.

What the relay does with a request:

1. A body over MAX_BODY_BYTES (MAX_PROVEN_BODY_BYTES with a token that verifies), or one not
   of the request's shape, is `400`; the connector drops that request's reports.

Printer messages, the body's second list, are apart from all of the below: taken only from a
verified connector, above a mark of `seq` kept for each key, toward no limit but the day's
ceiling of bytes, and never cut or cleaned (`_take_printer_messages`).
2. The token, when there is one, must verify with either secret key, name the body's
   `connector` and be named by its group's paired-printer record: else `401 repair` (a token
   that does not verify or names another connector) or `403 unpaired`, and nothing is written.
   A request with no token is taken as unproven: `verified` false, `group` null, and only
   the events marked "before pairing" are kept.
3. Requests are counted for the connector (verified) or the address (unverified); past the
   minute's count, `429` with `Retry-After`.
4. Each report, in rising `n`: one this key took already is skipped (a repeat); past the
   minute's count of reports kept the request stops, and `accepted_through` says the last
   one taken, so that the connector sends the rest later; past the day's count it is taken and
   dropped, and one `telemetry_day_full` line says how many when the day is out.
5. A report taken is checked against EVENTS: an event not listed, or a field not in its
   row, is dropped and counted in one `telemetry_unknown` line at most once a minute for
   each connector; every text is cut to its length, and anything that looks like a pairing code
   in its display form is removed; and the report's own fields are fitted to
   MAX_REPORT_BYTES as the log writes them (`fit_fields`), whatever the connector claims to
   have fitted, so that no line is longer than README-details.md says.

The memory of what each key took is bounded: one key for each verified connector (its latest
`boot`), and at most `RelaySettings.telemetry_unverified_keys` unverified keys, the one used
longest ago forgotten first, each forgotten `telemetry_unverified_key_s` after its last
request.
"""

import json
import math
import re
import threading
from collections import OrderedDict
from datetime import datetime, timezone

from .errors import redact
from .limits import Limit

#: The largest telemetry body the relay reads from a request with no token that verifies,
#: and the largest `reports` part of any request (as its compact JSON in UTF-8).
MAX_BODY_BYTES = 32_768
#: The largest telemetry body the relay reads from a request whose token verifies.
MAX_PROVEN_BODY_BYTES = 1_048_576
#: The largest printer message, as its entry's compact JSON in UTF-8: the smallest of the
#: ways a connector may serialise it, so that an entry within the connector's own measure
#: is never refused here.
MAX_PRINTER_MESSAGE_BYTES = 262_144
#: The most reports in one request.
MAX_REPORTS = 50
#: The most characters of each platform field.
MAX_PLATFORM_CHARS = 64
#: The lengths of a report's texts: a plain text, a `detail` and a `trace`.
MAX_TEXT_CHARS = 300
MAX_DETAIL_CHARS = 1000
MAX_TRACE_CHARS = 2000
#: The most bytes of a report's own fields in its line, as the log writes them (JSON with
#: every character outside ASCII escaped, the larger of its two forms): a report over it is
#: fitted (`fit_fields`).
MAX_REPORT_BYTES = 2048
#: The mark of a text the relay shortened to fit, and the separator of a trace's frames.
CUT = '…'
FRAME_SEPARATOR = ' > '
#: The most characters of a report's `at` and of an unknown event's name in its line.
MAX_STAMP_CHARS = 32
MAX_EVENT_CHARS = 64
#: The largest number a report's field keeps (larger is not plain).
MAX_NUMBER = 10 ** 12
#: A `telemetry_unknown` line is written at most this often for each connector.
UNKNOWN_LINE_EVERY_S = 60.0
#: Past this share of the day's bytes of printer messages, a connector's one
#: `printer_messages_near_ceiling` line of the UTC day (contracts/relay-caller.md, "What the
#: front server's Sentry sender reads").
NEAR_CEILING_SHARE = 0.8
#: The delivery jobs whose last removal answer is held; the one heard longest ago goes first.
MAX_REMOVALS = 500

#: The events that name the printer they concern by its id, `printer`, beside their row's
#: fields (contracts/connector-relay.md, To be built, "Telemetry"). The relay reads it as it
#: reads the connector: a field of the line it writes, never one a report may put in another
#: field's place, and dropped unless it is a printer id.
PRINTER_EVENTS = frozenset({'printer_probe', 'printer_certificate', 'printer_connecting',
                            'printer_followed', 'printer_follow_refused',
                            'connection_change', 'printer_values_given'})
PRINTER_RE = re.compile(r'p[0-9a-f]{16}')

BOOT_RE = re.compile(r'[0-9a-f]{8}')
CONNECTOR_RE = re.compile(r'd[0-9a-f]{16}')
DELIVERY_RE = re.compile(r'j[0-9a-f]{8}')
#: A pairing code in its display form: eight of the code's symbols in two groups of four,
#: with a dash or a space between them, upper or lower case.
_SYMBOL = '[0-9A-HJKMNP-TV-Za-hjkmnp-tv-z]'
PAIRING_CODE_RE = re.compile(rf'(?<![0-9A-Za-z]){_SYMBOL}{{4}}[- ]{_SYMBOL}{{4}}(?![0-9A-Za-z])')
REMOVED_CODE = '<code>'

# The kinds of a field: plain texts of three lengths, a number, a whole number, a true or
# false, a delivery job's id, and a word out of a fixed set (a set; a word not in it is
# written 'other' when the set has it, else the field is dropped).
TEXT, DETAIL, TRACE, NUMBER, INT, BOOL, DELIVERY = (
    'text', 'detail', 'trace', 'number', 'int', 'bool', 'delivery')

CONNECT_REASONS = frozenset({'timeout', 'refused', 'tls', 'access_code', 'no_route', 'name',
                             'other'})
RELAY_REASONS = frozenset({'timeout', 'refused', 'tls', 'name', 'challenge', 'http_5xx',
                           'other'})
#: The connector's cases and a port's outcome, as `printer_probe` names them.
CASES = frozenset({'access_code_rejected', 'connected_no_status', 'connector_computer_moved',
                   'other_device', 'blocked_on_computer', 'printer_not_accepting',
                   'no_answer', 'not_known'})
PORT_OUTCOMES = frozenset({'open', 'refused', 'silent', 'no_route', 'not_read'})
DOINGS = frozenset({'starting', 'pairing', 'syncing', 'connecting_printer', 'fetching',
                    'uploading', 'starting_print', 'watching_print', 'saving_settings',
                    'telemetry', 'other'})


#: A word: a note's kind.
WORD = 'word'
WORD_RE = re.compile(r'[a-z][a-z0-9_]{0,63}')
#: The name of a note's own field, and the most of them a line keeps.
OWN_FIELD_RE = re.compile(r'[a-z][a-z0-9_]{0,31}')
MAX_OWN_FIELDS = 8


def _row(level, before_pairing, open_fields=False, **fields):
    """`open_fields`: the event carries fields of its own beside its row's (a note)."""
    return {'level': level, 'before_pairing': before_pairing, 'fields': fields,
            'open': open_fields}


#: The first set of events: each one's level, whether a connector with no token may send it,
#: and its fields in the order its line carries them.
EVENTS = {
    'connector_started': _row('info', True, paired=BOOL,
                           previous_run=frozenset({'clean', 'cut_off', 'first'}),
                           relay_host=TEXT, printer_model=TEXT, fetched=BOOL,
                           fetch_error=DETAIL, code_of=TEXT),
    'connector_stopping': _row('info', True,
                            why=frozenset({'keyboard', 'signal', 'unpaired', 'error'}),
                            ran_s=NUMBER),
    'connector_unpaired': _row('warning', True),
    'pairing_offered': _row('info', True, code_valid_s=NUMBER),
    'printer_connecting': _row('info', True, attempt=INT, printer_address=TEXT,
                               found_by=frozenset({'typed', 'discovered', 'entered',
                                                   'searched'})),
    'printer_connected': _row('info', True, attempt=INT, took_ms=NUMBER, tls_version=TEXT),
    'printer_connect_failed': _row('warning', True, attempt=INT, reason=CONNECT_REASONS,
                                   took_ms=NUMBER, next_try_s=NUMBER, detail=DETAIL),
    'printer_connection_lost': _row('warning', True, connected_s=NUMBER,
                                    reason=CONNECT_REASONS, last_document_age_s=NUMBER,
                                    detail=DETAIL),
    'printer_reconnected': _row('info', True, out_of_reach_s=NUMBER, attempts=INT),
    'relay_unreachable': _row('warning', True, for_s=NUMBER, failures=INT,
                              last_reason=RELAY_REASONS, detail=DETAIL),
    'computer_slept': _row('info', True, slept_s=NUMBER),
    'connector_late': _row('warning', True, asked_s=NUMBER, took_s=NUMBER, doing=DOINGS),
    'reports_dropped': _row('warning', True, count=INT,
                            why=frozenset({'memory_full', 'refused', 'too_large'}),
                            since=TEXT),
    'printer_messages_dropped': _row('warning', True, count=INT, bytes=NUMBER,
                                     reason=frozenset({'memory', 'too_large'})),
    'printer_report_cut': _row('warning', True, bytes=NUMBER),
    'connection_checked': _row('warning', True,
                               step=frozenset({'ports', 'system', 'tls', 'login',
                                               'first_message', 'file_port'}),
                               outcome=frozenset({'ok', 'failed', 'not_reached'}),
                               reason=TEXT, took_ms=NUMBER,
                               system=frozenset({'macos', 'windows', 'linux', 'other'}),
                               command=frozenset({'pair', 'status'})),
    'job_received': _row('info', False, delivery=DELIVERY, size_bytes=NUMBER),
    'fetch_done': _row('info', False, delivery=DELIVERY, took_ms=NUMBER, bytes=NUMBER,
                       attempts=INT),
    'fetch_failed': _row('warning', False, delivery=DELIVERY, attempt=INT, reason=TEXT,
                         detail=DETAIL),
    'upload_done': _row('info', False, delivery=DELIVERY, took_ms=NUMBER, bytes=NUMBER,
                        attempts=INT, tls_version=TEXT, send_ms=NUMBER, close_ms=NUMBER,
                        answer_ms=NUMBER, listing_ms=NUMBER),
    'upload_failed': _row('warning', False, delivery=DELIVERY, attempt=INT, reason=TEXT,
                          detail=DETAIL, send_ms=NUMBER, close_ms=NUMBER, answer_ms=NUMBER,
                          listing_ms=NUMBER),
    'gate_answered': _row('info', False, delivery=DELIVERY,
                          outcome=frozenset({'start', 'cancelled', 'refused', 'unknown',
                                             'unreachable'}),
                          took_ms=NUMBER),
    'start_sent': _row('info', False, delivery=DELIVERY, after_gate_ms=NUMBER),
    'first_status_after_start': _row('info', False, delivery=DELIVERY, after_ms=NUMBER,
                                     printer_state=TEXT, shows_print=BOOL,
                                     stage_code=NUMBER),
    'job_ended': _row('info', False, delivery=DELIVERY, ok=BOOL, code=TEXT, stage=TEXT),
    'print_stop_sent': _row('info', False, print_stop=TEXT, watch=TEXT, delivery=DELIVERY,
                            published=BOOL),
    'print_stop_held': _row('info', False, print_stop=TEXT,
                            why=frozenset({'not_known', 'no_print', 'another_watch',
                                           'not_started_here'}),
                            delivery=DELIVERY),
    'warning_answer_sent': _row('info', False, warning_answer=TEXT, watch=TEXT,
                                delivery=DELIVERY, published=BOOL),
    'warning_answer_held': _row('info', False, warning_answer=TEXT,
                                why=frozenset({'not_known', 'another_watch', 'not_paused',
                                               'another_pause', 'stop_sent',
                                               'already_answered', 'not_handed_over',
                                               'withdrawn'}),
                                delivery=DELIVERY),
    'file_removed': _row('info', False, delivery=DELIVERY,
                         outcome=frozenset({'removed', 'not_on_printer', 'unconfirmed',
                                            'refused_name'}),
                         detail=DETAIL),
    # A printer that cannot be connected to (contracts/connector-relay.md, "The five
    # events"): each kept from a paired connector only.
    'printer_probe': _row('info', False, case=CASES, tries=INT, last_reason=CONNECT_REASONS,
                          status_port=PORT_OUTCOMES, status_port_ms=NUMBER,
                          file_port=PORT_OUTCOMES, file_port_ms=NUMBER,
                          ping=frozenset({'answered', 'silent', 'not_read'}), ping_ms=NUMBER,
                          device=frozenset({'printer', 'other', 'none', 'not_read'}),
                          device_digest_now=TEXT, device_digest_then=TEXT,
                          address_now=TEXT, address_then=TEXT, same_network=BOOL,
                          same_router=BOOL, router_digest_now=TEXT, router_digest_then=TEXT,
                          other_serial_end=TEXT, search_addresses=INT, search_found=BOOL,
                          search_ms=NUMBER),
    'printer_certificate': _row('info', False, port=frozenset({'status', 'file'}),
                                serial_end=TEXT, issuer=TEXT, key_digest=TEXT),
    'printer_followed': _row('info', False, **{'from': TEXT, 'to': TEXT,
                                               'found_by': frozenset({'searched',
                                                                      'discovered'})}),
    'printer_follow_refused': _row('warning', False, address=TEXT,
                                   found_by=frozenset({'searched', 'discovered'}),
                                   other_serial_end=TEXT),
    'connection_change': _row('info', False, change_id=TEXT,
                              value=frozenset({'access_code', 'address'}),
                              result=frozenset({'taken', 'applied', 'rejected', 'pending',
                                                'address_silent', 'address_other_serial',
                                                'not_this_printer'})),
    # The connector's answer for a printer's three values (contracts/connector-relay.md, "The
    # three values"): the ask, and the printer beside it; never a value.
    'printer_values_given': _row('info', False, ask=TEXT),
    'error': _row('error', True, doing=DOINGS, kind=TEXT, message=TEXT, where=TEXT,
                  trace=TRACE, delivery=DELIVERY),
    # A line of the connector's log file with no event of its own: its kind, and the line's
    # own fields, each a text, a number or a yes or no (`own_field_kind`).
    'note': _row('info', True, open_fields=True, kind=WORD),
}


def own_field_kind(name, value):
    """The kind a note's own field is kept as, or None when it is not kept: a delivery job's
    id for `delivery`, else a text, a number or a yes or no."""
    if not isinstance(name, str) or not OWN_FIELD_RE.fullmatch(name):
        return None
    if name == 'delivery':
        return DELIVERY
    if isinstance(value, bool):
        return BOOL
    if isinstance(value, (int, float)):
        return NUMBER
    if isinstance(value, str):
        return TEXT
    return None

_LENGTHS = {TEXT: MAX_TEXT_CHARS, DETAIL: MAX_DETAIL_CHARS, TRACE: MAX_TRACE_CHARS}


#: A code id's form: twelve lowercase hexadecimal digits.
CODE_ID_RE = re.compile(r'[0-9a-f]{12}')


def _code_id_in_place(name, fields, value):
    """Whether a report's own `code_of` (`connector_started`'s) may stand on its line: only
    when the User-Agent named none (a connector of before code ids, which sends one there),
    and only of the code id's exact form. Every other field the relay puts on the line, the
    connector, its group, `verified` and the head, no report replaces."""
    return (name == 'code_of' and fields.get('code_of') is None
            and isinstance(value, str) and CODE_ID_RE.fullmatch(value) is not None)


def ascii_text(value, limit):
    """A platform field as its line carries it: a string of at most `limit`
    characters, each outside printable ASCII written `?`; 'unknown' for anything else."""
    if not isinstance(value, str) or not value:
        return 'unknown'
    return ''.join(ch if ' ' <= ch <= '~' else '?' for ch in value[:limit])


def clean_text(value, limit, newest_end=False):
    """A report's text as its line carries it: cut (kept from its end when `newest_end`, as
    a trace is), with anything that looks like a pairing code in its display form, a
    download address's secret part or a bearer token removed; None for anything that is not
    a string."""
    if not isinstance(value, str):
        return None
    if newest_end:
        text = PAIRING_CODE_RE.sub(REMOVED_CODE, value[-limit * 2:])
        return TOKEN_RE.sub(REMOVED_TOKEN, redact(text))[-limit:]
    text = PAIRING_CODE_RE.sub(REMOVED_CODE, value[:limit * 2])
    return TOKEN_RE.sub(REMOVED_TOKEN, redact(text))[:limit]


#: Anything of the form of a connector's token, bare (two runs of URL-safe base64 joined by a
#: dot, the signed payload and its signature): a report's text never carries one.
TOKEN_RE = re.compile(r'[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}')
REMOVED_TOKEN = '<token>'


def written_size(fields):
    """The bytes of `fields` as the log writes them: JSON with each character outside ASCII
    escaped, never fewer bytes than the same JSON in UTF-8."""
    return len(json.dumps(fields, allow_nan=False))


def _shorten(fields, name, limit, *, from_start):
    """Cut the text `fields[name]` until `fields` fits `limit` or nothing of the text is
    left, marked by CUT: its start goes when `from_start` (a trace's outermost end), else
    its end."""
    value = fields[name]
    while value and written_size(fields) > limit:
        over = written_size(fields) - limit
        # An escaped character is at most 12 bytes: cut what that many would be, at least.
        keep = max(0, len(value) - max(1, over // 12))
        value = value[len(value) - keep:] if from_start else value[:keep]
        fields[name] = CUT + value if from_start else value + CUT


def fit_fields(fields, kinds):
    """A report's own fields fitted to MAX_REPORT_BYTES as the log writes them, as the connector
    fits its report: the outermost frames of `trace` first (its newest frame kept), then
    `detail`, then `message`, then each other text, the longest first and `kind` last of
    those of equal length, and last the newest frame of `trace` itself. Words, numbers and
    ids are never cut; the first set of events has no row whose fields other than texts
    come near the limit. No row of the first set holds both `detail` and `message`, so
    their order between them is never seen."""
    if written_size(fields) <= MAX_REPORT_BYTES:
        return fields
    trace = fields.get('trace')
    if isinstance(trace, str) and FRAME_SEPARATOR in trace:
        frames = trace.split(FRAME_SEPARATOR)
        while len(frames) > 1 and written_size(fields) > MAX_REPORT_BYTES:
            frames = frames[1:]
            fields['trace'] = CUT + FRAME_SEPARATOR + FRAME_SEPARATOR.join(frames)
    texts = [name for name, kind in kinds.items()
             if kind in _LENGTHS and isinstance(fields.get(name), str)]
    order = [name for name in ('detail', 'message') if name in texts]
    order += sorted((name for name in texts if name not in order and name != 'trace'),
                    key=lambda name: (-written_size(fields[name]), name == 'kind'))
    for name in order:
        _shorten(fields, name, MAX_REPORT_BYTES, from_start=False)
    if 'trace' in texts:
        _shorten(fields, 'trace', MAX_REPORT_BYTES, from_start=True)
    return fields


def _plain_number(value, whole):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if abs(value) > MAX_NUMBER:
        return None
    if whole:
        return int(value) if float(value).is_integer() else None
    return value


def field_value(kind, value):
    """(kept, value): whether the field is written, and as what."""
    if kind in _LENGTHS:
        text = clean_text(value, _LENGTHS[kind], newest_end=(kind == TRACE))
        return text is not None, text
    if kind in (NUMBER, INT):
        number = _plain_number(value, kind == INT)
        return number is not None, number
    if kind == BOOL:
        return isinstance(value, bool), value
    if kind == DELIVERY:
        ok = isinstance(value, str) and DELIVERY_RE.fullmatch(value) is not None
        return ok, value
    if kind == WORD:
        return isinstance(value, str) and WORD_RE.fullmatch(value) is not None, value
    # a fixed set of words
    if not isinstance(value, str):
        return False, None
    if value in kind:
        return True, value
    return ('other' in kind), 'other'


def utc_day(seconds):
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime('%Y-%m-%d')


def utc_stamp(seconds):
    """A moment as the line `printer_messages_day` names it: `2026-12-18T08:00:03Z`."""
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def printer_id(value):
    """`value` when it is a printer id, else None."""
    return value if isinstance(value, str) and PRINTER_RE.fullmatch(value) else None


def _none_added(group, connector, printer):
    """No printer is known to be `added`: every message counts under its connector."""
    return False


class BadRequest(ValueError):
    """A body that is not the request's shape: answered `400` with this text."""


def compact_size(value):
    """The bytes of `value` as its compact JSON in UTF-8."""
    return len(json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))


def _printer_messages(entries):
    """The list `printer_messages` checked for its shape: entries in rising `seq` from 1,
    each with `at`, `bytes` and exactly one of `message` (an object) and `raw_base64`."""
    if entries is None:
        return None
    if not isinstance(entries, list):
        raise BadRequest('printer_messages is not a list')
    last = 0
    for entry in entries:
        seq = entry.get('seq') if isinstance(entry, dict) else None
        if isinstance(seq, bool) or not isinstance(seq, int) or not last < seq <= MAX_NUMBER:
            raise BadRequest('the printer messages are not in rising seq from 1')
        last = seq
        has_message, has_raw = 'message' in entry, 'raw_base64' in entry
        if has_message == has_raw or (has_message and not isinstance(entry['message'], dict)) \
                or (has_raw and not isinstance(entry['raw_base64'], str)):
            raise BadRequest(f'printer message {seq} is not an object with a message or '
                             'raw_base64')
        size = entry.get('bytes')
        if _plain_number(size, True) is None or size < 0:
            raise BadRequest(f'printer message {seq} has no bytes')
        if compact_size(entry) > MAX_PRINTER_MESSAGE_BYTES:
            raise BadRequest(f'printer message {seq} is over {MAX_PRINTER_MESSAGE_BYTES} bytes')
    return entries


def parse(body):
    """The request's body checked for its shape: (connector, boot, head, reports,
    printer_messages), each report a dict with `n`, `at`, `event`, `fields`, and
    `printer_messages` None when the body has no such list. Raises BadRequest."""
    if not isinstance(body, dict):
        raise BadRequest('the body is not a JSON object')
    connector = body.get('connector')
    if not isinstance(connector, str) or not CONNECTOR_RE.fullmatch(connector):
        raise BadRequest('connector is not a connector id')
    boot = body.get('boot')
    if not isinstance(boot, str) or not BOOT_RE.fullmatch(boot):
        raise BadRequest('boot is not eight hexadecimal digits')
    platform = body.get('platform')
    if not isinstance(platform, dict):
        raise BadRequest('platform is not an object')
    printer_messages = _printer_messages(body.get('printer_messages'))
    reports = body.get('reports')
    least = 0 if printer_messages else 1        # with printer messages, reports may be empty
    if not isinstance(reports, list) or not least <= len(reports) <= MAX_REPORTS:
        raise BadRequest(f'reports is not a list of 1 to {MAX_REPORTS} reports')
    if compact_size(reports) > MAX_BODY_BYTES:
        raise BadRequest(f'reports are over {MAX_BODY_BYTES} bytes')
    last = 0
    for report in reports:
        if not isinstance(report, dict):
            raise BadRequest('a report is not an object')
        n = report.get('n')
        if isinstance(n, bool) or not isinstance(n, int) or not last < n <= MAX_NUMBER:
            raise BadRequest('the reports are not in rising n from 1')
        last = n
        if not isinstance(report.get('event'), str):
            raise BadRequest(f'report {n} has no event')
        fields = report.get('fields', {})
        if fields is None:
            fields = {}
        if not isinstance(fields, dict):
            raise BadRequest(f'report {n}\'s fields are not an object')
    # The body's `version`, sent by a connector of before code ids, is retired and not read
    # (contracts/connector-relay.md); the route puts the code id and build time first.
    head = {'os': ascii_text(platform.get('os'), MAX_PLATFORM_CHARS),
            'os_version': ascii_text(platform.get('os_version'), MAX_PLATFORM_CHARS),
            'machine': ascii_text(platform.get('machine'), MAX_PLATFORM_CHARS),
            'runtime': ascii_text(platform.get('runtime'), MAX_PLATFORM_CHARS)}
    return connector, boot, head, reports, printer_messages


class _Key:
    """What the relay took from one key: the `boot`, the highest `n` taken, the highest
    printer message's `seq` taken, and the counts of unknown events and fields, and of
    printer messages refused, not yet written in a line."""

    __slots__ = ('boot', 'taken', 'printed', 'used_at', 'unknown', 'unknown_line_at',
                 'refused', 'refused_line_at', 'connector', 'runtime')

    def __init__(self, connector, boot, now):
        self.connector = connector
        self.boot = boot
        self.taken = 0
        self.printed = 0
        self.used_at = now
        self.unknown = {}
        self.unknown_line_at = None
        self.refused = 0
        self.refused_line_at = None
        self.runtime = None


class Intake:
    """The relay's memory of telemetry: keys, counts and the day's figures."""

    def __init__(self, relay, printer_added=None):
        self._relay = relay
        self._settings = relay.settings
        self._clock = relay.clock
        self._limiter = relay.limiter
        self._lock = threading.Lock()
        #: Whether a printer id names a printer record `added` for this connector in this
        #: group: `printer_added(group, connector, printer) -> bool`, read from the relay's
        #: memory at each printer message. Its messages count toward a day's ceiling of their
        #: own; any other's count under their connector's key.
        self.printer_added = printer_added or _none_added
        #: The moment this relay's counts began: a count of the day it started is counted
        #: since then, a later day's since that day's start.
        self._started_at = self._clock.now()
        self._verified = {}                 # connector id -> _Key
        self._unverified = OrderedDict()    # (address, connector, boot) -> _Key, oldest first
        self._day = None
        self._day_counts = {}               # ('connector', id) | ('address', a) | ('relay',) -> n
        self._day_dropped = {}              # the same keys -> reports dropped past the day's
        #: The printer messages' keys (`_message_key`) whose `printer_messages_near_ceiling`
        #: line was written this UTC day, and those that reached the day's ceiling.
        self._day_near = set()
        self._day_capped = set()
        #: The UTC hour (seconds // 3600) of the last `printer_messages_day` lines, and the
        #: printer messages' keys that took a message since.
        self._hour = None
        self._hour_sent = set()
        #: The last answer to a file's removal and how many times it came, by delivery job.
        self._removals = OrderedDict()

    # -- the day ----------------------------------------------------------------------------

    def roll(self, now=None):
        """At a new UTC hour, the hour's `printer_messages_day` lines; at a new UTC day, one
        `telemetry_day_full` line for each count that dropped reports during the day that
        ended, and every day's count from zero."""
        now = self._clock.now() if now is None else now
        self._hour_lines(now)
        today = utc_day(now)
        with self._lock:
            if self._day == today:
                return
            ended, dropped = self._day, self._day_dropped
            self._day, self._day_counts, self._day_dropped = today, {}, {}
            self._day_near = set()
            self._day_capped = set()
        for key, count in sorted(dropped.items(), key=lambda item: repr(item[0])):
            fields = {
                'connector': key[1] if key[0] in ('connector', 'printer_messages') else None,
                'scope': key[0], 'count': count, 'day': ended}
            if key[0] == 'printer_messages' and key[3] is not None:
                fields['printer'] = key[3]
            self._relay.log_fields('telemetry_day_full', fields)

    # -- the day's ceiling on printer messages, per printer ----------------------------------

    def _message_key(self, group, connector, printer):
        """The key a printer message counts under: `('printer_messages', connector, group,
        printer)` for a printer whose record is `added`, else the connector's own,
        `('printer_messages', connector, group, None)`."""
        if printer is not None:
            try:
                if self.printer_added(group, connector, printer) is True:
                    return ('printer_messages', connector, group, printer)
            except Exception:       # noqa: BLE001 - a check that fails counts it as unknown
                pass
        return ('printer_messages', connector, group, None)

    def _counted_since(self, now):
        day_start = (now // 86400) * 86400
        return utc_stamp(max(self._started_at, day_start))

    def _day_line(self, key, now, *, capped):
        """One `printer_messages_day` line (contracts/relay-caller.md, To be built). Called
        with the lock held."""
        return {'group': key[2], 'connector': key[1], 'printer': key[3],
                'bytes_today': self._day_counts.get(key, 0),
                'ceiling': self._settings.telemetry_printer_message_day_bytes,
                'capped': capped, 'counted_since': self._counted_since(now)}

    def _hour_lines(self, now):
        """At a new UTC hour: one `printer_messages_day` line for each key that took a
        printer message in the hour that ended, with the day's count, written before a new
        day's counts begin."""
        hour = int(now // 3600)
        with self._lock:
            if self._hour is None:
                self._hour = hour
                return
            if hour == self._hour:
                return
            self._hour = hour
            sent, self._hour_sent = self._hour_sent, set()
            last = (hour * 3600) - 1                 # a moment of the hour that ended
            lines = [self._day_line(key, last, capped=key in self._day_capped)
                     for key in sorted(sent, key=lambda k: (k[2], k[1], k[3] or ''))]
        for fields in lines:
            self._relay.log_fields('printer_messages_day', fields)

    def _day_full(self, keys, caps):
        """Counts one report toward each of `keys`' day; True when any is full (the report
        is then dropped, and counted as dropped for the first that is full)."""
        for key, cap in zip(keys, caps):
            if self._day_counts.get(key, 0) >= cap:
                self._day_dropped[key] = self._day_dropped.get(key, 0) + 1
                return True
        for key in keys:
            self._day_counts[key] = self._day_counts.get(key, 0) + 1
        return False

    def boot_of(self, group, connector):
        """The `boot` of this paired connector's latest telemetry request whose token verified,
        or None: the run of a connector of before, whose sync names none."""
        with self._lock:
            key = self._verified.get((group, connector))
            return key.boot if key is not None else None

    def runtime_of(self, group, connector):
        """The `platform.runtime` of the same request, or None."""
        with self._lock:
            key = self._verified.get((group, connector))
            return key.runtime if key is not None else None

    # -- keys -------------------------------------------------------------------------------

    def _key(self, verified, connector, boot, address, now, group=None):
        settings = self._settings
        with self._lock:
            if verified:
                # Kept for the group and the connector, as everything of a printer is.
                key = self._verified.get((group, connector))
                if key is None or key.boot != boot:
                    # One process at a time: a new boot's key replaces the old one.
                    key = self._verified[(group, connector)] = _Key(connector, boot, now)
                key.used_at = now
                return key
            for name in [name for name, old in self._unverified.items()
                         if now - old.used_at >= settings.telemetry_unverified_key_s]:
                del self._unverified[name]
            name = (address, connector, boot)
            key = self._unverified.pop(name, None)
            if key is None:
                key = _Key(connector, boot, now)
            key.used_at = now
            self._unverified[name] = key
            while len(self._unverified) > settings.telemetry_unverified_keys:
                self._unverified.popitem(last=False)
            return key

    def unverified_keys(self):
        with self._lock:
            return len(self._unverified)

    # -- unknown events and fields -----------------------------------------------------------

    def _count_unknown(self, key, event):
        name = ascii_text(event, MAX_EVENT_CHARS)
        key.unknown[name] = key.unknown.get(name, 0) + 1

    def _unknown_lines(self, key, now):
        if not key.unknown:
            return
        if key.unknown_line_at is not None and now - key.unknown_line_at < UNKNOWN_LINE_EVERY_S:
            return
        key.unknown_line_at = now
        counts, key.unknown = key.unknown, {}
        for event, count in sorted(counts.items()):
            self._relay.log_fields('telemetry_unknown',
                                   {'connector': key.connector, 'event': event, 'count': count})

    def flush(self, now=None):
        """The relay's round: the day's lines, and every `telemetry_unknown` line due."""
        now = self._clock.now() if now is None else now
        self.roll(now)
        with self._lock:
            keys = list(self._verified.values()) + list(self._unverified.values())
        for key in keys:
            self._unknown_lines(key, now)
            self._refused_line(key, now)

    def _refused_line(self, key, now):
        """The printer messages refused while the setting is off: one line a minute at most
        for each connector."""
        if not key.refused:
            return
        if key.refused_line_at is not None and now - key.refused_line_at < UNKNOWN_LINE_EVERY_S:
            return
        key.refused_line_at = now
        count, key.refused = key.refused, 0
        self._relay.log_fields('printer_messages_refused',
                               {'connector': key.connector, 'count': count})

    # -- a request --------------------------------------------------------------------------

    def limited(self, verified, connector, address, group=None):
        """Counts one request; the Retry-After in whole seconds when it is past the minute's
        count, else None."""
        settings = self._settings
        if verified:
            retry = self._limiter.hit('telemetry', f'connector:{group}/{connector}',
                                      Limit(settings.telemetry_requests_per_minute, 60.0))
        else:
            retry = self._limiter.hit('telemetry', f'address:{address}',
                                      Limit(settings.telemetry_unverified_requests_per_minute,
                                            60.0))
        return None if retry is None else max(1, math.ceil(retry))

    def take(self, *, connector, boot, head, reports, group, address, printer_messages=None):
        """The reports and printer messages of one request whose token (or its absence) was
        settled: written within the limits. Returns (`accepted_through`,
        `printer_messages_through`), the second None when the request had no list."""
        now = self._clock.now()
        self.roll(now)
        verified = group is not None
        key = self._key(verified, connector, boot, address, now, group)
        key.runtime = head['runtime']
        through = self._take_reports(key, reports, head, group, address, verified)
        printed = None
        if printer_messages is not None:
            printed = self._take_printer_messages(key, printer_messages, group, verified)
        self._unknown_lines(key, now)
        self._refused_line(key, now)
        return through, printed

    def _take_printer_messages(self, key, entries, group, verified):
        """Each entry above the key's mark: written, or dropped (no token, the setting off,
        the day's ceiling), the mark moving either way. They count toward no limit on
        telemetry reports."""
        settings = self._settings
        lines = []
        for entry in entries:
            seq = entry['seq']
            if seq <= key.printed:
                continue                    # taken already: a repeat
            key.printed = seq
            if not verified:
                continue                    # only a paired connector's are taken
            if not settings.printer_messages:
                key.refused += 1
                continue
            printer = printer_id(entry.get('printer'))
            day = self._message_key(group, key.connector, printer)
            size = compact_size(entry)
            limit = settings.telemetry_printer_message_day_bytes
            now = self._clock.now()
            reached, dropped, near = None, False, False
            with self._lock:
                if self._day_counts.get(day, 0) + size > limit:
                    dropped = True
                    self._day_dropped[day] = self._day_dropped.get(day, 0) + 1
                    if day not in self._day_capped:
                        self._day_capped.add(day)
                        self._hour_sent.add(day)
                        reached = self._day_line(day, now, capped=True)
                else:
                    self._day_counts[day] = today = self._day_counts.get(day, 0) + size
                    self._hour_sent.add(day)
                    near = (today > NEAR_CEILING_SHARE * limit and day not in self._day_near)
                    if near:
                        self._day_near.add(day)
            if reached is not None:
                # Once, when this key reaches the day's ceiling.
                self._relay.log_fields('printer_messages_day', reached)
            if dropped:
                continue
            if near:
                self._relay.log('printer_messages_near_ceiling', connector=key.connector,
                                group=group, printer=day[3], bytes_today=today, limit=limit,
                                share=round(today / limit, 4))
            fields = {'connector': key.connector, 'group': group}
            if printer is not None:
                fields['printer'] = printer
            fields.update({'boot': key.boot, 'seq': seq,
                           'connector_time': ascii_text(entry.get('at'), MAX_STAMP_CHARS),
                           'bytes': entry['bytes']})
            # How many messages the connector left out as unchanged before this one: written
            # only when a whole number from 1 to 10**12; any other value is left off.
            left_out = _plain_number(entry.get('unchanged_left_out'), True)
            if left_out is not None and left_out > 0:
                fields['unchanged_left_out'] = left_out
            if 'message' in entry:
                fields['message'] = entry['message']
            else:
                fields['raw_base64'] = entry['raw_base64']
            if entry.get('access_code_found') is True:
                fields['access_code_found'] = True
            lines.append(fields)
        for fields in lines:
            self._relay.log_connector('printer_message', fields)
        return key.printed

    def _take_reports(self, key, reports, head, group, address, verified):
        """The telemetry reports of one request, as built before printer messages. Returns
        `accepted_through`."""
        settings = self._settings
        connector = key.connector
        through = key.taken
        lines = []
        for report in reports:
            n = report['n']
            if n <= key.taken:
                through = max(through, n)
                continue                    # taken already: a repeat
            if verified:
                full = self._limiter.hit('telemetry_reports', f'connector:{group}/{connector}',
                                         Limit(settings.telemetry_reports_per_minute, 60.0))
            else:
                full = self._limiter.hit(
                    'telemetry_reports', f'address:{address}',
                    Limit(settings.telemetry_unverified_reports_per_minute, 60.0))
                if full is None:
                    full = self._limiter.hit(
                        'telemetry_reports', 'relay',
                        Limit(settings.telemetry_relay_unverified_reports_per_minute, 60.0))
                    if full is not None:
                        self._limiter.give_back('telemetry_reports', f'address:{address}')
            if full is not None:
                break                       # the rest is sent again later
            key.taken = through = n
            with self._lock:
                if verified:
                    dropped = self._day_full([('connector', connector)],
                                             [settings.telemetry_reports_per_day])
                else:
                    dropped = self._day_full(
                        [('relay',), ('address', address)],
                        [settings.telemetry_relay_unverified_reports_per_day,
                         settings.telemetry_unverified_reports_per_day])
            if dropped:
                continue
            line = self._line(key, report, head, group, verified)
            if line is not None:
                lines.append(line)
        for event, fields in lines:
            self._relay.log_connector(event, fields)
        return through

    def _line(self, key, report, head, group, verified):
        event = report['event']
        row = EVENTS.get(event)
        if row is None:
            self._count_unknown(key, event)
            return None
        if not verified and not row['before_pairing']:
            return None                     # a connector with no token cannot send it
        sent = report.get('fields') or {}
        fields = {'connector': key.connector, 'group': group, 'verified': verified,
                  **head, 'boot': key.boot, 'n': report['n'],
                  'connector_time': ascii_text(report.get('at'), MAX_STAMP_CHARS),
                  'level': row['level']}
        if event in PRINTER_EVENTS and 'printer' not in row['fields'] and 'printer' in sent:
            # The printer the event concerns (contracts/connector-relay.md, To be built): the
            # relay's own field of the line, kept only as a printer id.
            sent = {name: value for name, value in sent.items() if name != 'printer'}
            printer = printer_id((report.get('fields') or {}).get('printer'))
            if printer is not None:
                fields['printer'] = printer
        kinds = dict(row['fields'])
        if row['open']:
            # A note's own fields, in the order sent: the first MAX_OWN_FIELDS of a kind
            # the line keeps; the rest are unknown.
            for name in sent:
                if name in kinds:
                    continue
                kind = own_field_kind(name, sent[name])
                if kind is not None and len(kinds) - len(row['fields']) < MAX_OWN_FIELDS:
                    kinds[name] = kind
        unknown = [name for name in sent if name not in kinds]
        for _name in unknown:
            self._count_unknown(key, event)
        own = {}
        for name, kind in kinds.items():
            if name not in sent:
                continue
            if name in fields and not _code_id_in_place(name, fields, sent[name]):
                continue        # never replaces what the relay puts on the line itself
            kept, value = field_value(kind, sent[name])
            if kept:
                own[name] = value
        fields.update(fit_fields(own, kinds))
        if event == 'file_removed' and not self._removal_said(key, group, fields):
            return None
        return event, fields

    def _removal_said(self, key, group, fields):
        """Whether a `file_removed` line is written. The printer connector tries a removal again
        by the retry policy while a sync still names the file, so the same answer for the same delivery job
        is written the first time and then at its 10th, 100th, ... try, with `tries`; another
        answer at once, with `earlier_tries`, how often the one before it came."""
        delivery = fields.get('delivery')
        if delivery is None:
            return True
        place = (group, key.connector, delivery)
        said = (fields.get('outcome'), fields.get('detail'))
        with self._lock:
            before, tries = self._removals.pop(place, (None, 0))
            if before is not None and before != said:
                fields['earlier_tries'] = tries
                tries = 0
            tries += 1
            self._removals[place] = (said, tries)
            while len(self._removals) > MAX_REMOVALS:
                self._removals.popitem(last=False)
        fields['tries'] = tries
        return tries == 10 ** (len(str(tries)) - 1)
