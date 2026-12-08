"""A connection change, the connector's half (README-details.md, "A connection change";
contracts/connector-relay.md, "A printer that cannot be connected to").

A user enters a new access code or a new IP address for the paired printer on the page; the
relay carries it in the sync answer's `connection_change` (`{"id", "printer", "values"}`).
The connector:

1. takes it at once (`given`), and from that moment replaces the new access code in
   everything it passes on (telemetry, printer messages, its log file, its screen), for its
   whole run, before any try (`add_secret`);
2. names the change's `id` in every sync after it took it (`report`), each value's result
   `null` until it has one, until each value has a final result and a sync carrying it was
   answered (`synced`), and in any case for `kept_s` (the relay's ten minutes) after the
   last result became final: during a deploy the sync that carried the results may have
   been answered by a relay that does not hold the change. Once every result is final the
   values are forgotten and only the results kept, for `kept_s`; a change given again under
   its `id` in that time is named again with them (the time starting again), never tried
   again;
3. tries the values on the looking thread (`work`), the address first:
   - an **address** is tried at once, once, for up to 15 seconds: the handshake on the
     status port and the serial check, nothing sent after it. `applied` (the paired
     printer is there: written to the settings, the standing connection moved to it),
     `address_silent` (no certificate was read) or `address_other_serial` (another serial
     number, whose last 4 characters travel as `other_serial_end`);
   - an **access code** is tried at once on a connection of its own, a login and nothing
     more, whether or not the printer is connected, behind the serial check. `applied`
     (accepted: written to the settings, and the standing connection made again with it),
     `rejected` (nothing changes) or `pending` (the status port did not open, or the login
     got no answer): kept in memory until the process ends, and tried first when the
     printer next answers, then `applied` or `rejected` under the same `id`.

   A change naming another serial number than the connector's printer's is tried in no
   part: each value's result is `not_this_printer`.

A wrong value never replaces one that works: a value is written to the settings only after
the printer accepted it, or after the serial check passed at the address. A change taken
twice (the same `id`) is tried once.

The access code never leaves this module but toward the printer's login, and never goes back
to the relay in any form.
"""

import re
import threading

ACCESS_CODE, ADDRESS = 'access_code', 'address'
APPLIED, REJECTED, PENDING = 'applied', 'rejected', 'pending'
ADDRESS_SILENT, ADDRESS_OTHER_SERIAL = 'address_silent', 'address_other_serial'
NOT_THIS_PRINTER = 'not_this_printer'
#: The event's word for a change taken.
TAKEN = 'taken'
#: The results that are final; `pending` is the one that is not.
FINAL = frozenset({APPLIED, REJECTED, ADDRESS_SILENT, ADDRESS_OTHER_SERIAL, NOT_THIS_PRINTER})
#: How long a finished change's results are kept and named: the relay's ten minutes of a
#: change waiting to be collected (`RelaySettings.connection_change_hold_s`).
KEPT_S = 600.0

_ID = re.compile(r'c[0-9a-f]{16}')
#: An access code: 4 to 32 printable ASCII characters, no space (the contract's figure).
_ACCESS_CODE = re.compile(r'[!-~]{4,32}')
#: An IP address or a host name: letters, digits, dots, hyphens and colons, at most 253.
_ADDRESS = re.compile(r'[A-Za-z0-9.:-]{1,253}')


def read(change):
    """The sync answer's `connection_change` as (id, printer, values), or None when it is not
    of the contract's shape (then it is not taken, and said once)."""
    if not isinstance(change, dict):
        return None
    ident, printer, values = change.get('id'), change.get('printer'), change.get('values')
    if not (isinstance(ident, str) and _ID.fullmatch(ident) and isinstance(printer, str)
            and printer and isinstance(values, dict) and values
            and set(values) <= {ACCESS_CODE, ADDRESS}):
        return None
    code = values.get(ACCESS_CODE)
    if ACCESS_CODE in values and not (isinstance(code, str) and _ACCESS_CODE.fullmatch(code)):
        return None
    address = values.get(ADDRESS)
    if ADDRESS in values and not (isinstance(address, str) and _ADDRESS.fullmatch(address)):
        return None
    return ident, printer, dict(values)


class Change:
    """One change the connector took: its values (in memory only), and each value's result."""

    def __init__(self, ident, values):
        self.id = ident
        self.values = values
        self.results = {name: None for name in (ADDRESS, ACCESS_CODE) if name in values}
        self.other_serial_end = None
        self.tried = set()
        #: When every result became final (or it was given again since), on the clock.
        self.final_at = None
        #: A sync carrying every final result was answered 200.
        self.answered = False

    def final(self):
        return all(result in FINAL for result in self.results.values())

    def report(self):
        return {'id': self.id, 'results': dict(self.results),
                'other_serial_end': self.other_serial_end}


class Changes:
    """The change the connector holds, at most one: a later one replaces it (the relay holds
    one for each printer and gives the latest).

    `serial()` is the paired printer's serial number; `add_secret(code)` makes a new access
    code one of the secrets every text is cleaned of; `note(event, text, **fields)` writes the
    log file's line and the telemetry report; `clock()` the monotonic clock; `kept_s` how long
    a finished change's results are kept and named (the relay's ten minutes)."""

    def __init__(self, *, serial, add_secret, note, clock, kept_s=KEPT_S):
        self.serial = serial
        self.add_secret = add_secret
        self.note = note
        self.clock = clock
        self.kept_s = kept_s
        self._lock = threading.Lock()
        self.current = None
        self._seen = set()
        #: id -> the finished Change (values forgotten), while its results are kept.
        self._kept = {}
        self._unread_said = None
        #: The access code kept after a `pending`: (change id, code). Tried first when the
        #: printer next answers.
        self.pending = None
        #: Bumped at each result, so a sync is due at once.
        self.version = 0

    def given(self, change):
        """The sync answer's `connection_change` (None: none). Never raises."""
        if change is None:
            return
        taken = read(change)
        if taken is None:
            shown = repr(sorted(change)) if isinstance(change, dict) else type(change).__name__
            if self._unread_said != shown:
                self._unread_said = shown
                self.note('connection_change_unread',
                          "PenguinSlicer gave a change of the printer's connection of a shape "
                          "this version does not read; it is not taken", keys=shown[:120])
            return
        ident, printer, values = taken
        with self._lock:
            if ident in self._seen:
                self._given_again(ident)
                return
            self._seen.add(ident)
        # Before anything else, even a change for another printer: a value that came is a
        # secret from now on.
        if ACCESS_CODE in values:
            self.add_secret(values[ACCESS_CODE])
        change = Change(ident, values)
        for name in change.results:
            self._note(change, name, TAKEN)
        if printer.strip().upper() != str(self.serial() or '').strip().upper():
            change.tried = set(change.results)          # nothing of it is ever tried
            for name in change.results:
                self._result(change, name, NOT_THIS_PRINTER)
        with self._lock:
            self.current = change
            if self.pending is not None and ACCESS_CODE in values:
                self.pending = None          # a later access code replaces one kept
            self.version += 1

    def _given_again(self, ident):
        """A change seen in this run given again (under the lock): when its results are kept
        and no unfinished change is held, it is named again with them, the time starting
        again; otherwise nothing."""
        self._forget_old()
        kept = self._kept.get(ident)
        if kept is None or (self.current is not None and not self.current.final()):
            return
        kept.final_at = self.clock()
        kept.answered = False
        self.current = kept
        self.version += 1

    def _finished(self, change):
        """Every result of `change` is final (under the lock): its values forgotten, its
        results kept."""
        change.values = None
        change.final_at = self.clock()
        self._forget_old()
        self._kept[change.id] = change

    def _forget_old(self):
        now = self.clock()
        for ident in [i for i, c in self._kept.items() if now - c.final_at >= self.kept_s]:
            del self._kept[ident]

    def _note(self, change, name, result):
        self.note('connection_change',
                  f'connection_change: change {change.id}, {name.replace("_", " ")}: {result}',
                  change_id=change.id, value=name, result=result)

    def _result(self, change, name, result):
        change.results[name] = result
        self._note(change, name, result)
        with self._lock:
            if change.final():
                self._finished(change)
            self.version += 1

    def report(self):
        """The sync body's `connection_change`, or None: the change held, until every result
        is final and a sync carrying them was answered, and for `kept_s` after they became
        final."""
        with self._lock:
            change = self.current
            if change is not None and change.final() and change.answered \
                    and self.clock() - change.final_at >= self.kept_s:
                self.current = change = None
            return None if change is None else change.report()

    def synced(self, sent):
        """A sync carrying `sent` (a `report`) was answered 200: a change whose every result
        was final in it is answered (named still while its results are kept)."""
        if not sent:
            return
        with self._lock:
            change = self.current
            if (change is not None and change.id == sent.get('id') and change.final()
                    and all(r in FINAL for r in (sent.get('results') or {}).values())):
                change.answered = True

    # -- the tries, on the looking thread ---------------------------------------------------

    def work(self, printer_answered=False):
        """The next value to try, as (change, name), or None. A value kept `pending` is tried
        again only once the printer answered since."""
        with self._lock:
            change = self.current
            if change is not None:
                for name in (ADDRESS, ACCESS_CODE):
                    if name in change.results and name not in change.tried:
                        change.tried.add(name)
                        return change, name
            if self.pending is not None and printer_answered:
                ident, _code = self.pending
                if change is not None and change.id == ident \
                        and change.results.get(ACCESS_CODE) == PENDING:
                    return change, ACCESS_CODE
        return None

    def try_value(self, change, name, *, try_address, try_access_code):
        """Try one value: `try_address(address)` gives (result, other serial's end);
        `try_access_code(code)` gives a result. Each writes the settings itself when the value
        is applied."""
        value = change.values[name]
        if name == ADDRESS:
            result, other = try_address(value)
            if result == ADDRESS_OTHER_SERIAL:
                change.other_serial_end = other
            self._result(change, name, result)
            return result
        result = try_access_code(value)
        with self._lock:
            self.pending = (change.id, value) if result == PENDING else None
        if result != change.results.get(name) or result != PENDING:
            self._result(change, name, result)
        return result
