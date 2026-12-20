"""Printer messages, the connector's store (contracts/connector-relay.md,
printer messages in the telemetry request).

Every message the printer sends on its report topic is heard (`PrinterLink`'s
`on_printer_message`, on paho's thread) and kept here until the relay says it has taken it
(`printer_messages_through` in the telemetry answer). Telemetry's request carries the
waiting entries beside its reports, only when the relay listed `printer_messages`, the
connector is paired and the relay's last sync answer said to send them.

The store is where the messages are while the server cannot be reached, and the access
code is known only here: that is why this is the connector's and not the relay's. It does
nothing else with a message: it neither reads nor cleans it, but for the access code and
the comparison the relay's filter asks for.

Three states, from each sync answer (`told`): not yet told (the state at start: messages
are held), told yes (held and offered for sending), told no (what is held is discarded,
and each message is discarded as it arrives, uncounted).

With a yes the relay may send a filter (`printer_messages_filter`): key paths to leave out
of a comparison, and an interval. A message that is a JSON object and equal, those paths
left out, to the last one of its kind passed on is left out, unless that one was passed on
at least the interval ago; the next entry passed on counts it (`unchanged_left_out`). The
paths are the relay's data: the connector holds no list of its own, and with no filter it
passes on every message.
"""

import base64
import copy
import json
import math
import re
import threading
import time
from collections import deque

from penguin_delivery_connector.telemetry import stamp

#: The most bytes one entry may have as serialised; a larger one is dropped (`too_large`).
MAX_ENTRY_BYTES = 262_144
#: The most bytes held, all entries together, as serialised; past it the oldest go
#: (`memory`).
MAX_HELD_BYTES = 8_388_608
#: What replaces the access code inside a message.
ACCESS_CODE_MARK = '[access code]'
#: The deepest a message travels as `message`, the object itself counted as one level: the
#: front server's log writes a value whole to 64 levels, the line being the first. A deeper
#: one travels as `raw_base64`, whole.
MAX_MESSAGE_DEPTH = 63
#: The filter's bounds: the most paths, the most characters of one, and the least and the
#: most seconds of its interval. A filter past any of them is read as no filter.
MAX_IGNORED_PATHS = 64
MAX_IGNORED_PATH_CHARS = 200
MIN_PASS_ON_EVERY_S = 1
MAX_PASS_ON_EVERY_S = 3600
#: The most kinds of message remembered for the comparison; a message of a kind past them is
#: always passed on, so a printer of many kinds cannot grow the memory.
MAX_KINDS = 64
#: One step of an ignored path: a key, then `[]` for each list it goes into.
_STEP = re.compile(r'([^.\[\]]+)((?:\[\])*)')

_NOT_TOLD, _YES, _NO = 'not_told', 'yes', 'no'


class Filter:
    """The relay's filter, read: each path as its steps (key, lists gone into), and the
    interval in seconds. `given` is what the relay sent, to tell a new filter from the same."""

    def __init__(self, given, paths, every_s):
        self.given = given
        self.paths = paths
        self.every_s = every_s

    def reduced(self, message):
        """`message` as compared: canonical JSON of it without the ignored paths."""
        if self.paths:
            message = copy.deepcopy(message)
            for steps in self.paths:
                _remove(message, steps)
        return json.dumps(message, sort_keys=True, separators=(',', ':'))


def _remove(node, steps):
    """Remove the path's leaves from `node` in place; a path that is not there is nothing."""
    key, lists = steps[0]
    if not isinstance(node, dict) or key not in node:
        return
    if len(steps) == 1:
        del node[key]
        return
    found = [node[key]]
    for _ in range(lists):
        found = [item for inner in found if isinstance(inner, list) for item in inner]
    for inner in found:
        _remove(inner, steps[1:])


def read_filter(given):
    """(Filter or None, what is wrong or None). None given is no filter and nothing wrong;
    anything not of the contract's shape, or past a bound, is no filter and named."""
    if given is None:
        return None, None
    if not isinstance(given, dict):
        return None, 'not an object'
    paths, every_s = given.get('ignored_paths'), given.get('pass_on_every_s')
    if not isinstance(paths, list):
        return None, 'ignored_paths is not a list'
    if len(paths) > MAX_IGNORED_PATHS:
        return None, f'more than {MAX_IGNORED_PATHS} ignored paths'
    # The range alone: NaN and the infinities are outside it, and an integer too large for
    # a float compares without converting.
    if (isinstance(every_s, bool) or not isinstance(every_s, (int, float))
            or not MIN_PASS_ON_EVERY_S <= every_s <= MAX_PASS_ON_EVERY_S):
        return None, (f'pass_on_every_s is not a number from {MIN_PASS_ON_EVERY_S} to '
                      f'{MAX_PASS_ON_EVERY_S}')
    read = []
    for path in paths:
        if not isinstance(path, str):
            return None, 'an ignored path is not a text'
        if len(path) > MAX_IGNORED_PATH_CHARS:
            return None, f'an ignored path is over {MAX_IGNORED_PATH_CHARS} characters'
        steps = []
        for step in path.split('.'):
            match = _STEP.fullmatch(step)
            if match is None:
                return None, 'an ignored path is not of the form a.b[].c'
            steps.append((match.group(1), len(match.group(2)) // 2))
        read.append(tuple(steps))
    return Filter(given, tuple(read), float(every_s)), None


def _kind(message):
    """A message's kind: its top-level keys, each with its `command` when it has one."""
    return json.dumps([[key, value.get('command') if isinstance(value, dict) else None]
                       for key, value in sorted(message.items())], sort_keys=True)


def _size(entry):
    """The bytes of `entry` as the relay client sends it (JSON, its default spaces, every
    character outside ASCII escaped), the measure telemetry fills its body by."""
    return len(json.dumps(entry).encode('ascii'))


def _refuse_constant(name):
    raise ValueError(f'{name} is not JSON')


def _finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f'{text} is past the range of a double')
    return value


def _deeper_than(value, limit):
    """Whether `value` holds objects and lists nested more than `limit` levels, itself
    counted; without recursion, so any depth json.loads returns is measured."""
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if depth > limit:
            return True
        children = item.values() if isinstance(item, dict) else item
        stack.extend((child, depth + 1) for child in children
                     if isinstance(child, (dict, list)))
    return False


def _parse_object(payload):
    """The payload as a JSON object, or None when it is not one the relay can read back and
    the front server's log write whole: not UTF-8, not JSON, NaN, Infinity or a number past
    a double's range, JSON that is not an object, or one nested deeper than
    MAX_MESSAGE_DEPTH."""
    try:
        value = json.loads(payload.decode('utf-8'), parse_constant=_refuse_constant,
                           parse_float=_finite_float)
    except (ValueError, RecursionError):
        return None
    if not isinstance(value, dict) or _deeper_than(value, MAX_MESSAGE_DEPTH):
        return None
    return value


class _Replacer:
    """The access code replaced wherever it is inside a JSON object: in a text, in a key,
    and as a number equal to it."""

    def __init__(self, code):
        self.code = code
        self.number = int(code) if code.isdigit() else None
        self.found = False

    def text(self, value):
        if self.code in value:
            self.found = True
            return value.replace(self.code, ACCESS_CODE_MARK)
        return value

    def walk(self, value):
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, dict):
            return {self.text(key): self.walk(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.walk(item) for item in value]
        if (self.number is not None and isinstance(value, (int, float))
                and not isinstance(value, bool) and value == self.number):
            self.found = True
            return ACCESS_CODE_MARK
        return value


class PrinterMessages:
    """The printer's messages, held until the relay has taken them.

    `arrived` is called on paho's thread; the rest on telemetry's and the run loop's. One
    lock guards everything."""

    def __init__(self, max_bytes: int = MAX_HELD_BYTES, access_code: str = '', *,
                 clock=time.monotonic):
        self.max_bytes = max_bytes
        self.access_code = access_code or ''
        #: Access codes a connection change brought (add_access_code).
        self.more_access_codes = ()
        #: The connector's clock, for the filter's interval.
        self.clock = clock
        self._lock = threading.Lock()
        self._state = _NOT_TOLD
        self._seq = 0
        #: (entry, size) oldest first.
        self._held = deque()
        self._held_bytes = 0
        #: reason -> [count, bytes] dropped and not yet said.
        self._dropped = {}
        #: The relay's filter (None: every message passed on), and the canonical JSON of the
        #: last `printer_messages_filter` given, to tell a new one from the same.
        self._filter = None
        self._filter_given = None
        #: kind -> (the last passed-on message of that kind as compared, when passed on).
        self._last = {}
        #: Messages left out as unchanged since the last entry passed on.
        self._left_out = 0

    # -- from paho's thread ------------------------------------------------------------

    def arrived(self, payload: bytes, at: float, printer: str | None = None) -> None:
        """One message as the printer sent it, heard at `at` (the wall clock), from the
        printer whose id is `printer` (None for the printer of before its id). Gives it its
        `seq`, counted for the whole connector, and appends it with `printer`, unless the
        relay's filter leaves it out as unchanged against that printer's own last message of
        its kind, which is counted for the next entry; never raises."""
        try:
            self._arrived(bytes(payload), at, printer)
        except Exception:                   # noqa: BLE001  (never into paho's thread)
            pass

    def _arrived(self, payload, at, printer=None):
        with self._lock:
            if self._state == _NO:
                return
            message_filter = self._filter
        document, raw, found = self._read(payload)
        compared = None
        if message_filter is not None and document is not None:
            compared = ((printer, _kind(document)), message_filter.reduced(document))
        now = self.clock() if compared is not None else None
        with self._lock:
            if self._state == _NO:
                return
            if compared is not None and self._filter is message_filter:
                last = self._last.get(compared[0])
                if (last is not None and last[0] == compared[1]
                        and now - last[1] < message_filter.every_s):
                    self._left_out += 1
                    return
            else:
                compared = None
            self._seq += 1
            entry = {'seq': self._seq, 'at': stamp(at), 'bytes': len(payload)}
            if printer:
                entry['printer'] = printer
            if self._left_out:
                entry['unchanged_left_out'] = self._left_out
            if document is not None:
                entry['message'] = document
            else:
                entry['raw_base64'] = base64.b64encode(raw).decode('ascii')
            if found:
                entry['access_code_found'] = True
            size = _size(entry)
            if size > MAX_ENTRY_BYTES:
                self._count('too_large', len(payload))
                return
            self._left_out = 0
            if compared is not None and (compared[0] in self._last
                                         or len(self._last) < MAX_KINDS):
                self._last[compared[0]] = (compared[1], now)
            self._held.append((entry, size))
            self._held_bytes += size
            while self._held_bytes > self.max_bytes and self._held:
                oldest, oldest_size = self._held.popleft()
                self._held_bytes -= oldest_size
                # What a repeat would be compared with may be what was dropped: start again.
                self._last.clear()
                self._count('memory', oldest['bytes'])

    def _read(self, payload):
        """(the payload as a JSON object or None, its bytes when it is not one, whether the
        access code was found), the access code replaced in either."""
        found = False
        codes = [code for code in (self.access_code, *self.more_access_codes) if code]
        document = _parse_object(payload)
        if document is not None:
            for access_code in codes:
                replacer = _Replacer(access_code)
                document = replacer.walk(document)
                found = found or replacer.found
            return document, None, found
        raw = payload
        for access_code in codes:
            code = access_code.encode('utf-8')
            if code in raw:
                found = True
                raw = raw.replace(code, ACCESS_CODE_MARK.encode('ascii'))
        return None, raw, found

    def add_access_code(self, access_code):
        """Another access code to replace in every message passed on, for the whole run: one
        a connection change brought, before any try of it."""
        if access_code and access_code not in self.more_access_codes:
            self.more_access_codes = (*self.more_access_codes, access_code)

    def _count(self, reason, payload_bytes):
        counted = self._dropped.setdefault(reason, [0, 0])
        counted[0] += 1
        counted[1] += payload_bytes

    # -- from the run loop and telemetry -----------------------------------------------

    def told(self, yes: bool, message_filter=None) -> str | None:
        """The relay's word at a sync: send them (yes) or not (no), and with a yes its
        `printer_messages_filter` (None: no filter). No discards what is held, uncounted,
        and every message as it arrives until a yes. A filter that differs from the last
        one given starts the comparisons afresh. Returns what is wrong with a filter given
        anew that is not of the contract's shape, which is then no filter; else None."""
        given = None if not yes or message_filter is None else message_filter
        try:
            key = None if given is None else json.dumps(given, sort_keys=True)
        except (TypeError, ValueError, RecursionError):
            key = f'unreadable {id(given)}'     # never from a sync answer read as JSON
        problem = None
        with self._lock:
            self._state = _YES if yes else _NO
            if not yes:
                self._held.clear()
                self._held_bytes = 0
                self._dropped.clear()
                self._left_out = 0
            if key != self._filter_given:
                try:
                    self._filter, problem = read_filter(given)
                except Exception:              # noqa: BLE001  (no shape may stop a sync)
                    self._filter, problem = None, 'not readable'
                self._filter_given = key
                self._last.clear()
        return problem

    def waiting(self, room_bytes: int) -> list[dict]:
        """The entries to send, oldest first, as many as fit `room_bytes` as serialised with
        the ', ' between them. Empty unless told yes. Removes nothing."""
        with self._lock:
            if self._state != _YES:
                return []
            chosen, used = [], 0
            for entry, size in self._held:
                grown = used + size + (2 if chosen else 0)
                if grown > room_bytes:
                    break
                chosen.append(entry)
                used = grown
            return chosen

    def acknowledged(self, through: int) -> None:
        """The relay has taken every entry at or below `through`: forget them."""
        if not isinstance(through, int) or isinstance(through, bool):
            return
        with self._lock:
            while self._held and self._held[0][0]['seq'] <= through:
                _entry, size = self._held.popleft()
                self._held_bytes -= size

    def dropped(self) -> dict | None:
        """One `printer_messages_dropped` telemetry report's fields, for one reason, when
        anything was dropped for it since the last call; None when nothing was."""
        with self._lock:
            if not self._dropped:
                return None
            reason = sorted(self._dropped)[0]
            count, total = self._dropped.pop(reason)
            return {'count': count, 'bytes': total, 'reason': reason}

    def has_dropped(self) -> bool:
        """Whether anything was dropped and not yet said; takes nothing."""
        with self._lock:
            return bool(self._dropped)

    def held_bytes(self) -> int:
        with self._lock:
            return self._held_bytes
