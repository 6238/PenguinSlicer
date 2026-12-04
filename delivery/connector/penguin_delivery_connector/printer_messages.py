"""Printer messages, the connector's store (contracts/connector-relay.md,
printer messages in the telemetry request).

Every message the printer sends on its report topic is heard (`PrinterLink`'s
`on_printer_message`, on paho's thread) and kept here until the relay says it has taken it
(`printer_messages_through` in the telemetry answer). Telemetry's request carries the
waiting entries beside its reports, only when the relay listed `printer_messages`, the
connector is paired and the relay's last sync answer said to send them.

The store is where the messages are while the server cannot be reached, and the access
code is known only here: that is why this is the connector's and not the relay's. It does
nothing else with a message: it neither reads nor cleans it, but for the access code.

Three states, from each sync answer (`told`): not yet told (the state at start: messages
are held), told yes (held and offered for sending), told no (what is held is discarded,
and each message is discarded as it arrives, uncounted).
"""

import base64
import json
import math
import threading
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

_NOT_TOLD, _YES, _NO = 'not_told', 'yes', 'no'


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

    def __init__(self, max_bytes: int = MAX_HELD_BYTES, access_code: str = ''):
        self.max_bytes = max_bytes
        self.access_code = access_code or ''
        self._lock = threading.Lock()
        self._state = _NOT_TOLD
        self._seq = 0
        #: (entry, size) oldest first.
        self._held = deque()
        self._held_bytes = 0
        #: reason -> [count, bytes] dropped and not yet said.
        self._dropped = {}

    # -- from paho's thread ------------------------------------------------------------

    def arrived(self, payload: bytes, at: float) -> None:
        """One message as the printer sent it, heard at `at` (the wall clock). Gives it its
        `seq` and appends it; never raises."""
        try:
            self._arrived(bytes(payload), at)
        except Exception:                   # noqa: BLE001  (never into paho's thread)
            pass

    def _arrived(self, payload, at):
        with self._lock:
            if self._state == _NO:
                return
            self._seq += 1
            seq = self._seq
        entry = self._entry(seq, payload, at)
        size = _size(entry)
        with self._lock:
            if self._state == _NO:
                return
            if size > MAX_ENTRY_BYTES:
                self._count('too_large', len(payload))
                return
            self._held.append((entry, size))
            self._held_bytes += size
            while self._held_bytes > self.max_bytes and self._held:
                oldest, oldest_size = self._held.popleft()
                self._held_bytes -= oldest_size
                self._count('memory', oldest['bytes'])

    def _entry(self, seq, payload, at):
        entry = {'seq': seq, 'at': stamp(at), 'bytes': len(payload)}
        found = False
        document = _parse_object(payload)
        if document is not None:
            if self.access_code:
                replacer = _Replacer(self.access_code)
                document = replacer.walk(document)
                found = replacer.found
            entry['message'] = document
        else:
            raw = payload
            if self.access_code:
                code = self.access_code.encode('utf-8')
                if code in raw:
                    found = True
                    raw = raw.replace(code, ACCESS_CODE_MARK.encode('ascii'))
            entry['raw_base64'] = base64.b64encode(raw).decode('ascii')
        if found:
            entry['access_code_found'] = True
        return entry

    def _count(self, reason, payload_bytes):
        counted = self._dropped.setdefault(reason, [0, 0])
        counted[0] += 1
        counted[1] += payload_bytes

    # -- from the run loop and telemetry -----------------------------------------------

    def told(self, yes: bool) -> None:
        """The relay's word at a sync: send them (yes) or not (no). No discards what is
        held, uncounted, and every message as it arrives until a yes."""
        with self._lock:
            self._state = _YES if yes else _NO
            if not yes:
                self._held.clear()
                self._held_bytes = 0
                self._dropped.clear()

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
