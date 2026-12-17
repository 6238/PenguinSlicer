"""Additions, the connector's half (the several printers design: rule 3 of "Adding and
removing across a restart", and the results under "When things fail").

A user adds a printer on the page with its serial number, IP address and access code; the
relay hands the addition to its printer connector in a sync answer's `connection_changes`, an
entry with `add` true whose `values` hold the three. The connector:

- takes the access code as a secret at once, before anything else (no line, screen or report
  ever holds it);
- holds one check per addition id: the same addition handed out again (by the other relay of
  a deploy, or after the page repeated it) is ignored while collected, and one whose printer
  it already holds with the same serial answers `applied` at once;
- checks additions off the sync loop, one at a time, in the order collected (`work`, on an
  executor of its own): the certificate at the address within 15 s (the serial check, before
  the access code goes), then the login and a first status within 20 s;
- lists in every sync body's `checking` each addition collected and neither reported nor
  abandoned, waiting or being checked, so the relay keeps sending `forget` until it is gone;
- writes the printer through the settings file's one writer, which writes it only when its id
  was not forgotten in this run and the token it was collected under is the token held now;
- abandons an addition on a `forget` naming it, on the removal of the connector's pairing, or
  at any change of token: nothing written, no result;
- reports each result word in the sync body's `connection_changes` (`{"id", "printer",
  "results": {"add": <word>}, "existing"}`) until a sync carrying it was answered, and names a
  result again when the same addition is handed out again after that.

An addition whose serial matches a printer kept as unknown to PenguinSlicer replaces it
(rule 11; config.SettingsWriter.add).
"""

import re
import threading

from penguin_delivery_connector import certificate as certificate_module
from penguin_delivery_connector import config as config_module
from penguin_delivery_connector import connection_check
from penguin_delivery_connector import observe

APPLIED = 'applied'
REJECTED = 'rejected'
ADDRESS_SILENT = 'address_silent'
ADDRESS_OTHER_SERIAL = 'address_other_serial'
ALREADY_ADDED = 'already_added'
NOT_ACCEPTING = 'not_accepting'
RESULTS = frozenset({APPLIED, REJECTED, ADDRESS_SILENT, ADDRESS_OTHER_SERIAL, ALREADY_ADDED,
                     NOT_ACCEPTING})

#: The serial check at an addition, and the first status after the login (settings that
#: `run --help` does not show: `--serial-check-seconds`, `--first-status-seconds`).
SERIAL_CHECK_SECONDS = 15.0
FIRST_STATUS_SECONDS = 20.0

_ID = re.compile(r'c[0-9a-f]{16}')
_SERIAL = re.compile(r'[0-9A-Za-z]{8,32}')
_ACCESS_CODE = re.compile(r'[!-~]{4,32}')
_HOST = re.compile(r'[A-Za-z0-9.:-]{1,253}')
#: The simulated printer's ports in an addition's address, `host:port,port` (MQTT, then
#: FTPS), taken only from a front server that is not hosted.
_WITH_PORTS = re.compile(r'(?P<host>[A-Za-z0-9.-]{1,253}):(?P<mqtt>[0-9]{1,5}),'
                         r'(?P<ftps>[0-9]{1,5})')


def _ports(match):
    mqtt, ftps = int(match['mqtt']), int(match['ftps'])
    if not (0 < mqtt < 65536 and 0 < ftps < 65536):
        return None
    return {'mqtt': mqtt, 'ftps': ftps}


def read(change, *, ports_allowed):
    """An addition of the contract's shape as (id, printer, serial, host, ports, access code),
    or None. `ports` is None but for the simulated printer's form of the address from a front
    server that is not hosted (`ports_allowed`); from a hosted one that form names the host
    alone."""
    if not isinstance(change, dict) or change.get('add') is not True:
        return None
    ident, printer, values = change.get('id'), change.get('printer'), change.get('values')
    if not (isinstance(ident, str) and _ID.fullmatch(ident)
            and config_module.is_printer_id(printer) and isinstance(values, dict)):
        return None
    serial, address, code = (values.get('serial'), values.get('address'),
                             values.get('access_code'))
    if not (isinstance(serial, str) and _SERIAL.fullmatch(serial)
            and isinstance(code, str) and _ACCESS_CODE.fullmatch(code)
            and isinstance(address, str)):
        return None
    with_ports = _WITH_PORTS.fullmatch(address)
    if with_ports is not None:
        ports = _ports(with_ports)
        if ports is None:
            return None
        return ident, printer, serial, with_ports['host'], (ports if ports_allowed else None), code
    if not _HOST.fullmatch(address):
        return None
    return ident, printer, serial, address, None, code


class _Addition:
    def __init__(self, ident, printer, serial, host, ports, code, token):
        self.id = ident
        self.printer = printer
        self.serial = serial
        self.host = host
        self.ports = ports
        self.code = code
        self.token = token
        self.abandoned = False


def _same_serial(one, other):
    return str(one or '').strip().upper() == str(other or '').strip().upper()


class Additions:
    """The additions the connector holds. `writer` the settings file's one writer;
    `check(host, ports, serial, access_code)` gives a result word (`check_printer`'s);
    `executor.submit(fn)` runs a check off the sync loop; `note(kind, text, **fields)` writes
    the log file's line and its report; `add_secret(code)` makes an access code a secret of
    the whole run; `on_added(entry)` is called with each printer written; `token()` is the
    token held now; `ports_allowed` whether the simulated printer's ports may travel in an
    address."""

    def __init__(self, *, writer, check, executor, note, add_secret, on_added, token,
                 ports_allowed):
        self.writer = writer
        self.check = check
        self.executor = executor
        self.note = note
        self.add_secret = add_secret
        self.on_added = on_added
        self.token = token
        self.ports_allowed = ports_allowed
        self._lock = threading.Lock()
        self._queue = []
        self._running = None
        self._results = []
        #: id -> the report of an addition finished in this run, named again when the relay
        #: hands it out again.
        self._finished = {}
        self._unread_said = None
        self._version = 0

    # -- from the sync answer ---------------------------------------------------------------

    def given(self, change):
        """One entry of a sync answer's `connection_changes` with `add` true. Never raises."""
        taken = read(change, ports_allowed=self.ports_allowed)
        if taken is None:
            shown = repr(sorted(change)) if isinstance(change, dict) else type(change).__name__
            if self._unread_said != shown:
                self._unread_said = shown
                self.note('addition_unread', "PenguinSlicer gave an addition of a printer of a "
                          "shape this version does not read; it is not taken",
                          keys=shown[:120])
            return
        ident, printer, serial, host, ports, code = taken
        # Before anything else: a value that came is a secret from now on.
        self.add_secret(code)
        with self._lock:
            if ident in self._finished:
                report = self._finished[ident]
                if report not in self._results:
                    self._results.append(report)
                    self._version += 1
                return
            if any(a.id == ident and not a.abandoned for a in self._collected()):
                return
        held = self.writer.entry(printer)
        if held is not None and _same_serial(held.printer_serial, serial):
            self._report(ident, printer, APPLIED)
            return
        with self._lock:
            self._queue.append(_Addition(ident, printer, serial, host, ports, code,
                                         self.token()))
            self._version += 1
        self.note('addition_collected', f'collected the addition {ident} of printer {printer}',
                  printer=printer, addition=ident)

    def _collected(self):
        return ([self._running] if self._running is not None else []) + self._queue

    def checking(self):
        """The sync body's `checking`: the printer id of every addition collected and neither
        reported nor abandoned, the one being checked first."""
        with self._lock:
            return [a.printer for a in self._collected() if not a.abandoned]

    def reports(self):
        """The sync body's `connection_changes` entries of the additions reported and not yet
        carried by an answered sync."""
        with self._lock:
            return [dict(r, results=dict(r['results'])) for r in self._results]

    def synced(self, sent):
        """A sync carrying `sent` (entries of `reports`) was answered."""
        ids = {(r.get('id'), r.get('results', {}).get('add')) for r in sent or ()}
        with self._lock:
            self._results = [r for r in self._results
                             if (r['id'], r['results']['add']) not in ids]

    def news(self):
        """Moves at each collection and result: a sync is due at once."""
        with self._lock:
            return self._version

    # -- abandoning -------------------------------------------------------------------------

    def forget(self, printer):
        """A `forget` naming `printer`: every collected addition of it is abandoned."""
        with self._lock:
            for addition in self._collected():
                if addition.printer == printer:
                    addition.abandoned = True
            self._queue = [a for a in self._queue if not a.abandoned]
            self._version += 1

    def abandon_all(self):
        """The connector's pairing was removed, or its token changed: every collected addition
        is abandoned."""
        with self._lock:
            for addition in self._collected():
                addition.abandoned = True
            self._queue = []
            self._version += 1

    # -- the checks, one at a time ----------------------------------------------------------

    def work(self):
        """Start the next check when none is running (on the run loop's tick)."""
        with self._lock:
            if self._running is not None or not self._queue:
                return
            addition = self._queue.pop(0)
            self._running = addition
        self.executor.submit(lambda: self._run(addition))

    def _run(self, addition):
        try:
            self._check(addition)
        finally:
            with self._lock:
                if self._running is addition:
                    self._running = None
                self._version += 1

    def _gone(self, addition):
        return (addition.abandoned or addition.token != self.token()
                or addition.printer in self.writer.forgotten)

    def _check(self, addition):
        if self._gone(addition):
            return
        other = next((e for e in list(self.writer.config.printers)
                      if e.printer != addition.printer and not e.unknown
                      and _same_serial(e.printer_serial, addition.serial)), None)
        if other is not None:
            self._report(addition.id, addition.printer, ALREADY_ADDED, existing=other.printer)
            return
        try:
            result = self.check(addition.host, addition.ports, addition.serial, addition.code)
        except Exception as error:          # noqa: BLE001  (a check that breaks is a refusal)
            self.note('addition_check_failed', f'the check of the addition {addition.id} '
                      f'failed: {error.__class__.__name__}', printer=addition.printer,
                      addition=addition.id)
            result = NOT_ACCEPTING
        if result not in RESULTS:
            result = NOT_ACCEPTING
        if self._gone(addition):
            self._abandoned(addition)
            return
        if result != APPLIED:
            self._report(addition.id, addition.printer, result)
            return
        ports = addition.ports or {}
        entry = config_module.PrinterSettings(
            printer=addition.printer, printer_ip=addition.host,
            printer_serial=addition.serial, access_code=addition.code,
            printer_found_by='typed', printer_mqtt_port=ports.get('mqtt', 0),
            printer_ftps_port=ports.get('ftps', 0))
        try:
            written = self.writer.add(entry, token=addition.token)
        except (OSError, ValueError) as error:
            # Made in memory, not on the disk: the printer runs, and the next write of the
            # settings file holds it.
            self.note('addition_not_saved', f'the settings file could not be written for '
                      f'printer {addition.printer} ({error.__class__.__name__})',
                      printer=addition.printer, addition=addition.id)
            written = self.writer.entry(addition.printer) is entry
        if not written:
            if self._gone(addition):
                self._abandoned(addition)
                return
            self.note('addition_not_written', f'the addition {addition.id} was not written: '
                      f'this printer connector holds {config_module.MAX_PRINTERS} printers',
                      printer=addition.printer, addition=addition.id)
            return
        self._report(addition.id, addition.printer, APPLIED)
        self.on_added(entry)

    def _abandoned(self, addition):
        self.note('addition_abandoned', f'the addition {addition.id} was abandoned',
                  printer=addition.printer, addition=addition.id)

    def _report(self, ident, printer, result, *, existing=None):
        report = {'id': ident, 'printer': printer, 'results': {'add': result},
                  'existing': existing}
        with self._lock:
            self._finished[ident] = report
            # A finished addition is kept only as long as the relay may hand it out again
            # (its ten minutes); the newest hundred are plenty for ten printers.
            while len(self._finished) > 100:
                self._finished.pop(next(iter(self._finished)))
            if report not in self._results:
                self._results.append(report)
            self._version += 1
        self.note('addition_checked', f'the addition {ident} of printer {printer}: {result}',
                  printer=printer, addition=ident, result=result, existing=existing)


def check_printer(*, read_certificate, login=None, serial_check_s=SERIAL_CHECK_SECONDS,
                  first_status_s=FIRST_STATUS_SECONDS):
    """The check of an addition at the printer, as `check(host, ports, serial, access_code)`:
    the certificate at the status port within `serial_check_s` (no certificate,
    `address_silent`; another serial, `address_other_serial`); then, behind the serial check,
    the login (refused, `rejected`; the port refused or no answer, `not_accepting`) and a
    first status under the serial within `first_status_s` (none, `not_accepting`); else
    `applied`. `read_certificate(host, port, limit_s)` is observe.Tools' and `login` is
    connection_check.mqtt_login's form."""
    login = login or connection_check.mqtt_login

    def check(host, ports, serial, access_code):
        port = (ports or {}).get('mqtt') or observe.STATUS_PORT
        try:
            found = read_certificate(host, port, serial_check_s)
        except (OSError, ValueError):
            found = None
        if found is None or not getattr(found, 'common_name', None):
            return ADDRESS_SILENT
        if not certificate_module.same_serial(found, serial):
            return ADDRESS_OTHER_SERIAL
        context = certificate_module.CheckedContext(certificate_module.unverified_context(),
                                                    serial, 'status')
        try:
            session = login(host, port, access_code, connection_check.LOGIN_LIMIT_S,
                            context=context)
        except connection_check.LoginRefused:
            return REJECTED
        except (OSError, ValueError):
            return NOT_ACCEPTING
        try:
            heard = session.first_message(serial, first_status_s)
        except (OSError, ValueError):
            heard = False
        finally:
            session.close()
        return APPLIED if heard else NOT_ACCEPTING

    return check
