"""Connector telemetry, the relay's half (README-details.md, "Connector telemetry").

`POST /printer/connector/telemetry` (connector_app.py) hands each request to `Intake.take`, which
answers it and turns each report it keeps into one line of component `connector` through the
caller's `log`. The request, its answers and its limits are fixed by
contracts/connector-relay.md; the events and their fields are printer delivery's own list. The
front server only routes the request and writes the lines.

What the relay does with a request:

1. A body over MAX_BODY_BYTES, or one not of the request's shape, is `400`; the connector drops
   that request's reports.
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

#: The largest telemetry body the relay reads.
MAX_BODY_BYTES = 32_768
#: The most reports in one request.
MAX_REPORTS = 50
#: The most characters of the connector's version, and of each platform field.
MAX_VERSION_CHARS = 32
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
DOINGS = frozenset({'starting', 'pairing', 'syncing', 'connecting_printer', 'fetching',
                    'uploading', 'starting_print', 'watching_print', 'saving_settings',
                    'telemetry', 'other'})


def _row(level, before_pairing, **fields):
    return {'level': level, 'before_pairing': before_pairing, 'fields': fields}


#: The first set of events: each one's level, whether a connector with no token may send it,
#: and its fields in the order its line carries them.
EVENTS = {
    'connector_started': _row('info', True, paired=BOOL,
                           previous_run=frozenset({'clean', 'cut_off', 'first'}),
                           relay_host=TEXT, printer_model=TEXT),
    'connector_stopping': _row('info', True,
                            why=frozenset({'keyboard', 'signal', 'unpaired', 'error'}),
                            ran_s=NUMBER),
    'connector_unpaired': _row('warning', True),
    'pairing_offered': _row('info', True, code_valid_s=NUMBER),
    'printer_connecting': _row('info', True, attempt=INT, printer_address=TEXT,
                               found_by=frozenset({'typed', 'discovered'})),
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
    'job_received': _row('info', False, delivery=DELIVERY, size_bytes=NUMBER),
    'fetch_done': _row('info', False, delivery=DELIVERY, took_ms=NUMBER, bytes=NUMBER,
                       attempts=INT),
    'fetch_failed': _row('warning', False, delivery=DELIVERY, attempt=INT, reason=TEXT,
                         detail=DETAIL),
    'upload_done': _row('info', False, delivery=DELIVERY, took_ms=NUMBER, bytes=NUMBER,
                        attempts=INT, tls_version=TEXT),
    'upload_failed': _row('warning', False, delivery=DELIVERY, attempt=INT, reason=TEXT,
                          detail=DETAIL),
    'gate_answered': _row('info', False, delivery=DELIVERY,
                          outcome=frozenset({'start', 'cancelled', 'refused', 'unknown',
                                             'unreachable'}),
                          took_ms=NUMBER),
    'start_sent': _row('info', False, delivery=DELIVERY, after_gate_ms=NUMBER),
    'first_status_after_start': _row('info', False, delivery=DELIVERY, after_ms=NUMBER,
                                     printer_state=TEXT, shows_print=BOOL,
                                     stage_code=NUMBER),
    'job_ended': _row('info', False, delivery=DELIVERY, ok=BOOL, code=TEXT, stage=TEXT),
    'error': _row('error', True, doing=DOINGS, kind=TEXT, message=TEXT, where=TEXT,
                  trace=TRACE, delivery=DELIVERY),
}

_LENGTHS = {TEXT: MAX_TEXT_CHARS, DETAIL: MAX_DETAIL_CHARS, TRACE: MAX_TRACE_CHARS}


def ascii_text(value, limit):
    """A version or a platform field as its line carries it: a string of at most `limit`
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
    # a fixed set of words
    if not isinstance(value, str):
        return False, None
    if value in kind:
        return True, value
    return ('other' in kind), 'other'


def utc_day(seconds):
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime('%Y-%m-%d')


class BadRequest(ValueError):
    """A body that is not the request's shape: answered `400` with this text."""


def parse(body):
    """The request's body checked for its shape: (connector, boot, version, platform, reports),
    each report a dict with `n`, `at`, `event`, `fields`. Raises BadRequest."""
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
    reports = body.get('reports')
    if not isinstance(reports, list) or not 1 <= len(reports) <= MAX_REPORTS:
        raise BadRequest(f'reports is not a list of 1 to {MAX_REPORTS} reports')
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
    head = {'connector_version': ascii_text(body.get('version'), MAX_VERSION_CHARS),
            'os': ascii_text(platform.get('os'), MAX_PLATFORM_CHARS),
            'os_version': ascii_text(platform.get('os_version'), MAX_PLATFORM_CHARS),
            'machine': ascii_text(platform.get('machine'), MAX_PLATFORM_CHARS),
            'runtime': ascii_text(platform.get('runtime'), MAX_PLATFORM_CHARS)}
    return connector, boot, head, reports


class _Key:
    """What the relay took from one key: the `boot`, the highest `n` taken, and the counts
    of unknown events and fields not yet written in a line."""

    __slots__ = ('boot', 'taken', 'used_at', 'unknown', 'unknown_line_at', 'connector')

    def __init__(self, connector, boot, now):
        self.connector = connector
        self.boot = boot
        self.taken = 0
        self.used_at = now
        self.unknown = {}
        self.unknown_line_at = None


class Intake:
    """The relay's memory of telemetry: keys, counts and the day's figures."""

    def __init__(self, relay):
        self._relay = relay
        self._settings = relay.settings
        self._clock = relay.clock
        self._limiter = relay.limiter
        self._lock = threading.Lock()
        self._verified = {}                 # connector id -> _Key
        self._unverified = OrderedDict()    # (address, connector, boot) -> _Key, oldest first
        self._day = None
        self._day_counts = {}               # ('connector', id) | ('address', a) | ('relay',) -> n
        self._day_dropped = {}              # the same keys -> reports dropped past the day's

    # -- the day ----------------------------------------------------------------------------

    def roll(self, now=None):
        """At a new UTC day: one `telemetry_day_full` line for each count that dropped
        reports during the day that ended, and every day's count from zero."""
        now = self._clock.now() if now is None else now
        today = utc_day(now)
        with self._lock:
            if self._day == today:
                return
            ended, dropped = self._day, self._day_dropped
            self._day, self._day_counts, self._day_dropped = today, {}, {}
        for key, count in sorted(dropped.items(), key=lambda item: repr(item[0])):
            self._relay.log_fields('telemetry_day_full', {
                'connector': key[1] if key[0] == 'connector' else None, 'scope': key[0],
                'count': count, 'day': ended})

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

    def take(self, *, connector, boot, head, reports, group, address):
        """The reports of one request whose token (or its absence) was settled: written
        within the limits. Returns `accepted_through`."""
        settings = self._settings
        now = self._clock.now()
        self.roll(now)
        verified = group is not None
        key = self._key(verified, connector, boot, address, now, group)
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
        self._unknown_lines(key, now)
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
        unknown = [name for name in sent if name not in row['fields']]
        for _name in unknown:
            self._count_unknown(key, event)
        own = {}
        for name, kind in row['fields'].items():
            if name not in sent:
                continue
            kept, value = field_value(kind, sent[name])
            if kept:
                own[name] = value
        fields.update(fit_fields(own, row['fields']))
        return event, fields
