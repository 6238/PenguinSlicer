"""The log's writer (README-details.md, "The log"; docs/architecture.md, "Reading what
happened").

Each line is one JSON object: `time` (UTC, RFC 3339, to the millisecond, as the slice
service's lines are), `component`, `event`, then whatever the line concerns. The front
server's own lines (`write`) and the lines it writes for another component (`write_as`:
component `wizard` for the page's reports, and from phase 5 `relay` and `connector` for the
relay that runs in its process, through `relaying.relay_log`) go to standard output at once;
the lines it gathers from the slice service (`gather`) are already in the slice service's
own output and are not printed again.

Every line is also kept, and about once a minute (`LOG_FLUSH_S`) everything kept since the
last file is written as one new file of newline-separated JSON in the log bucket, named
`<YYYY>/<MM>/<DD>/<HHMMSS>-<8 hex digits>.jsonl` in UTC. A file is created only if its name
is free and is never written again. A failure to write the log never changes an answer: a
file that cannot be written leaves its lines kept for the next minute (at most
`MAX_PENDING_LINES` and `MAX_PENDING_BYTES`, the oldest dropped first and counted in a line
of their own), and the failure is said on standard output only.

A line written with `printed=False` is kept for the file and not printed: from PR-3 the
printer's messages, which are too many and too large for standard output. Each minute's file
then begins with a line `printer_messages_kept` (`count`, `bytes`), which is printed, so that
standard output shows they arrive.

With a sender to Sentry (`sentry`, set by the application), every line written through
`write_as` is handed to it once kept (`sentry.Sender.route`), and so are the two lines the
log writes of its own failures (`log_bucket_unwritable`, `log_lines_dropped`); a line whose
row can make a Sentry error first gets an `incident`, whether or not a limit then holds the
error back. The gathered lines are never handed on: the slice service sends its own. After
each minute's file, the sender's round (`Sender.round`) writes its record of faults sent.

What a line keeps depends on the Onshape group in use (`reduced_log.Record`): whole for a group
whose record is kept in full, reduced for every other and for none known. It is decided here,
once, before a line is printed, kept or handed to Sentry.

A request that holds values no line may carry (a printer's serial number, IP address and
access code, or a Prusa's address, username and password, typed for an addition or a connection
change, or fetched for a printer's screen) holds them in its thread (`withholding`): while it
does, every line that thread
writes through `write_as` has each of them, wherever it stands in any text of the line (a
field's name or value, a trace), written as `WITHHELD` before the line is printed, kept or
handed to Sentry. A value shorter than `SHORTEST_WITHHELD` characters (3, the relay's shortest
username) is not looked for: it would match by chance and garble the line. The relay refuses
each such value but a password.
"""

import json
import math
import secrets
import threading
from datetime import datetime, timezone

from .buckets import ConditionFailed
from .reduced_log import Record

#: About once a minute, the gathered lines are written as one file.
LOG_FLUSH_S = 60
#: The most lines kept while the log bucket cannot be written: several hours of a busy
#: front server's lines, far below what would strain its memory.
MAX_PENDING_LINES = 100_000
#: The most bytes of lines kept while the log bucket cannot be written: 64 MB, so that a
#: few hours of printer messages (at most 256 kB each) cannot strain the server's memory
#: before the line bound is reached. A line's text is ASCII (`json.dumps` escapes the rest),
#: so its length is its bytes.
MAX_PENDING_BYTES = 67_108_864
#: Attempts at a free file name before a minute's file waits for the next minute.
NAME_ATTEMPTS = 5


#: The line written in place of a printer's messages in the reduced record.
PRINTER_STATE = "printer_state"

#: What a withheld value is written as, by this writer and by the relay's log
#: (`relaying.relay_log`).
WITHHELD = "<withheld by the front server>"
#: The shortest value a thread's `withholding` looks for. The values it holds are a printer's
#: serial number (8 to 32 characters), IP address (7 at least), access code (from 4 characters,
#: `connection_change.ACCESS_CODE_RE`), username (from 3, `MIN_USERNAME_CHARS`) and password, so
#: every value it may hold is looked for but a password of one or two characters.
SHORTEST_WITHHELD = 3

#: The values each thread holds (`withholding`): a list of callables, each giving values.
_HELD = threading.local()


class withholding:
    """`with log.withholding(values):` while the block runs, every line this thread writes
    through `Log.write_as` has each text `values()` gives at that line (at least
    `SHORTEST_WITHHELD` characters long) written as `WITHHELD`, wherever it stands. For a
    request that holds a printer's three values; `printer.py` enters it for the rest of the
    request and leaves it when the request ends, so that the error line and the trace of a
    failure inside the request are covered too."""

    def __init__(self, values):
        self._values = values

    def __enter__(self):
        _HELD.values = [*(getattr(_HELD, "values", None) or []), self._values]
        return self

    def __exit__(self, *_exc):
        held = list(getattr(_HELD, "values", None) or [])
        for n in range(len(held) - 1, -1, -1):
            if held[n] is self._values:
                del held[n]
                break
        _HELD.values = held
        return False


def held_here():
    """The texts this thread withholds now, longest first, so that a longer one is withheld
    whole before a shorter one inside it."""
    found = set()
    for give in getattr(_HELD, "values", None) or []:
        try:
            found.update(value for value in give()
                         if isinstance(value, str) and len(value) >= SHORTEST_WITHHELD)
        except Exception:  # noqa: BLE001 - a holder that cannot say holds nothing back
            pass
    return sorted(found, key=len, reverse=True)


def _replaced(value, held):
    """`value`, as `jsonable` made it, with each of `held` in any text (a name or a value)
    written as `WITHHELD`."""
    if isinstance(value, str):
        for text in held:
            if text in value:
                value = value.replace(text, WITHHELD)
        return value
    if isinstance(value, list):
        return [_replaced(item, held) for item in value]
    if isinstance(value, dict):
        return {_replaced(key, held): _replaced(item, held) for key, item in value.items()}
    return value


def _file_suffix():
    """The random part of a file's name, so two files of one second never share one."""
    return secrets.token_hex(4)


def line_text(line):
    """A line as one JSON object, whatever its fields hold: a value JSON cannot hold (an
    object, `NaN` or an infinity) is written as its text, a key that is not text as its
    text, and as a note a value or key with no text (an integer too long for its digits, an
    object whose text fails), a container whose items cannot be read, a value met again
    inside itself, and one nested past `MAX_DEPTH`, so writing a line never fails."""
    return json.dumps(jsonable(line), allow_nan=False)


def jsonable(value):
    """`value` as the log writes it, taken as a line (level 0): only text, numbers, `True`,
    `False`, `None`, objects of text keys and lists, new, with no value met twice inside
    itself and nothing past `MAX_DEPTH`. `line_text` of it is `line_text` of `value`."""
    return _jsonable(value, 0, set())


#: How deep a value is written before the rest of it is a note.
MAX_DEPTH = 64


def _too_long(value):
    """The note for an integer past the interpreter's limit on digits (4,300 by default),
    which has no text; None for any other integer."""
    try:
        int.__repr__(value)
    except ValueError:
        return f"<int of {value.bit_length()} bits, too long to write>"
    return None


def as_text(value):
    """`value` as text, or a note when it has none: an integer too long for its digits, or
    an object whose `__str__` fails."""
    if isinstance(value, int) and (note := _too_long(value)) is not None:
        return note
    try:
        return str(value)
    except Exception:  # noqa: BLE001 - writing a line never fails
        return f"<{type(value).__name__} that cannot be written as text>"


def _jsonable(value, depth, holding):
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, int):  # bool is an int
        return _too_long(value) or value
    if value is None or isinstance(value, str):
        return value
    if not isinstance(value, (dict, list, tuple)):
        return as_text(value)
    if id(value) in holding:
        return f"<{type(value).__name__} holding itself>"
    if depth >= MAX_DEPTH:
        return f"<{type(value).__name__} nested past {MAX_DEPTH} levels>"
    holding.add(id(value))
    try:
        if isinstance(value, dict):
            return {k if isinstance(k, str) else as_text(k): _jsonable(v, depth + 1, holding)
                    for k, v in value.items()}
        return [_jsonable(v, depth + 1, holding) for v in value]
    except Exception:  # noqa: BLE001 - a container whose items cannot be read; never fails
        return f"<{type(value).__name__} that cannot be read>"
    finally:
        holding.discard(id(value))


def utc_milliseconds(moment):
    stamp = datetime.fromtimestamp(moment, timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.") + f"{stamp.microsecond // 1000:03d}Z"


class Log:
    def __init__(self, clock, stdout, bucket, *, flush_s=LOG_FLUSH_S,
                 max_pending=MAX_PENDING_LINES, max_pending_bytes=MAX_PENDING_BYTES,
                 on_flush=None, record=None):
        self.clock = clock
        #: What a line keeps, by the Onshape group in use (`reduced_log.Record`): every line
        #: written or gathered passes it before it is printed, kept or handed to Sentry.
        self.record = record or Record()
        self.stdout = stdout
        self.bucket = bucket
        self.flush_s = flush_s
        self.max_pending = max_pending
        self.max_pending_bytes = max_pending_bytes
        self.on_flush = on_flush
        #: The sender to Sentry (`sentry.Sender`), or None: nothing routed.
        self.sentry = None
        self._pending = []
        self._pending_bytes = 0
        self._dropped = 0
        self._unprinted = 0
        self._unprinted_bytes = 0
        self._lock = threading.Lock()
        self._flush_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    # Writing lines.

    def write(self, event, /, **fields):
        """One line of the front server's own; gives the line as written."""
        return self.write_as("front", event, **fields)

    def write_as(self, component, event, printed=True, /, **fields):
        """One line written for `component`; gives the line as written. With `printed`
        false it is kept for the file only and counted in the minute's
        `printer_messages_kept` (a field named `printed` is a field like any other)."""
        line = {"time": utc_milliseconds(self.clock.now()), "component": component,
                "event": event}
        line.update((k, v) for k, v in fields.items() if k not in line)
        held = held_here()
        if held:
            line = _replaced(jsonable(line), held)
        whole = jsonable(line)
        line = self.record.kept(whole)
        if line is None:
            return whole
        event = line["event"]
        printed = printed or event == PRINTER_STATE
        fields = {k: v for k, v in line.items() if k not in ("time", "component", "event")}
        sender = self.sentry
        if sender is not None and "incident" not in line \
                and sender.would_error(component, event, fields):
            line["incident"] = secrets.token_hex(6)
        text = line_text(line)
        if printed:
            self._print(text)
        else:
            with self._lock:
                self._unprinted += 1
                self._unprinted_bytes += len(text)
        self._keep([text])
        written = json.loads(text)
        if sender is not None:
            sender.route(json.loads(text))
        return written

    def _own_failure(self, line):
        """One of the log's lines about its own failure, as text, routed like every line
        written through `write_as` (it is printed, not written through it)."""
        line = self.record.kept(line)
        sender = self.sentry
        if sender is not None:
            line["incident"] = secrets.token_hex(6)
            sender.route(dict(line))
        return json.dumps(line)

    def gather(self, lines):
        """Keep lines another component wrote (each already a dict with its component)."""
        self._keep([line_text(self.record.kept(jsonable(line))) for line in lines])

    def _print(self, text):
        with self._lock:
            try:
                self.stdout.write(text + "\n")
                self.stdout.flush()
            except (OSError, ValueError):
                pass  # a closed standard output never changes an answer

    def _keep(self, texts, *, first=False):
        with self._lock:
            if first:
                self._pending[:0] = texts
            else:
                self._pending.extend(texts)
            self._pending_bytes += sum(len(text) for text in texts)
            self._trim()

    def _trim(self):
        """Drop the oldest kept lines past either bound, counting them (the lock held)."""
        over = max(0, len(self._pending) - self.max_pending)
        size = self._pending_bytes - sum(len(text) for text in self._pending[:over])
        while size > self.max_pending_bytes:
            size -= len(self._pending[over])
            over += 1
        if over > 0:
            del self._pending[:over]
            self._pending_bytes = size
            self._dropped += over

    # Writing files.

    def flush(self):
        """Write everything kept since the last file as one new file; gives its name, or
        None when there was nothing to write or the file could not be written."""
        with self._flush_lock:
            with self._lock:
                count, self._unprinted = self._unprinted, 0
                size, self._unprinted_bytes = self._unprinted_bytes, 0
            if count:
                kept = line_text({"time": utc_milliseconds(self.clock.now()),
                                  "component": "front", "event": "printer_messages_kept",
                                  "count": count, "bytes": size})
                self._print(kept)
                self._keep([kept], first=True)
            with self._lock:
                texts, self._pending = self._pending, []
                self._pending_bytes = 0
                dropped, self._dropped = self._dropped, 0
            if not texts and not dropped:
                return None
            note = [self._own_failure({
                "time": utc_milliseconds(self.clock.now()), "component": "front",
                "event": "log_lines_dropped", "dropped": dropped})] if dropped else []
            name = self._write_file(note + texts, kept=len(texts))
            if name is None:
                with self._lock:
                    self._dropped += dropped
                self._keep(texts, first=True)
            return name

    def _write_file(self, texts, *, kept):
        """Write `texts` as one new file; on failure say so, with `kept`, the lines kept for
        the next minute (the note of dropped lines is not one of them: it is made again)."""
        stamp = datetime.fromtimestamp(self.clock.now(), timezone.utc)
        body = ("\n".join(texts) + "\n").encode()
        failure = None
        for _attempt in range(NAME_ATTEMPTS):
            name = stamp.strftime("%Y/%m/%d/%H%M%S-") + _file_suffix() + ".jsonl"
            try:
                self.bucket.put(name, body, if_absent=True)
                return name
            except ConditionFailed as exc:
                failure = exc
            except Exception as exc:  # noqa: BLE001 - no failure of the log reaches a user
                failure = exc
                break
        self._print(self._own_failure({"time": utc_milliseconds(self.clock.now()),
                                       "component": "front", "event": "log_bucket_unwritable",
                                       "lines_kept": kept, "detail": str(failure)}))
        return None

    # The minute's loop.

    def start(self):
        """Write a file about once a minute until `stop`."""
        self._thread = threading.Thread(target=self._run, name="log-writer", daemon=True)
        self._thread.start()

    def _run(self):
        while not self.clock.sleep(self.flush_s, self._stop):
            self.flush()
            if self.sentry is not None:
                try:
                    self.sentry.round()
                except Exception:  # noqa: BLE001 - the record waits for the next minute
                    pass
            if self.on_flush is not None:
                self.on_flush()

    def stop(self):
        """End the loop and write what has been gathered."""
        self._stop.set()
        self.clock.wake()
        if self._thread is not None:
            self._thread.join()
            self._thread = None
        self.flush()
