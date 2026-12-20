"""Read and write the connector's settings file, `config.toml` in its home (paths.py).

The file (contracts/connector-relay.md, To be built; the several printers design's "The
printer connector's own computer"): at its top level `backend_url`, `connector_id`, `token`
and `pairing` (the Onshape group and `paired_at` of the pairing the connector holds); then one
`[[printers]]` table for each printer it holds, each with the printer's id, the `pairing` it
was added or kept under, whether it is `unknown` to PenguinSlicer, its name in the Onshape
group, and its IP address, serial number, access code, model, how its address was found and
its ports.

A home of before (flat `printer_*` fields, one printer) is read as one `[[printers]]` entry
whose `printer` is empty, and written in the new form at the first write; its id comes from
the relay's `assign`.

**One writer** (rule 10 of the design's "Adding and removing across a restart"): while `run`
runs, `SettingsWriter` owns the printers list and writes the file whole after each change it
is given, so no write puts back a printer just forgotten or drops one just added. `pair`
refuses to start while `run` runs (pairing.RunLock), so it never writes beside it. The file
carries no comments, so a whole rewrite loses nothing.

Reading needs no dependency: tomllib is in the standard library from Python 3.11. Only
writing needs tomli_w.
"""

import os
import re
import threading
import time
import tomllib
from dataclasses import dataclass

import tomli_w

from penguin_delivery_connector import commands as commands_module
from penguin_delivery_connector import paths

DEFAULT_CONFIG_PATH = paths.ConnectorHome(paths.default_home()).config
#: The connector has no address of PenguinSlicer of its own: `connector.py` gives the one it
#: was downloaded from, and this sentence says so when there is none.
NO_ADDRESS = ("there is no address of PenguinSlicer: download connector.py again from the "
              "address your Onshape group opens PenguinSlicer at, and start it from there")

#: The most printers a connector holds: the relay's figure, which bounds the sync body.
MAX_PRINTERS = 10
#: How a printer came to its address: typed into the addition, heard announcing itself,
#: entered in a connection change, or found by the search.
FOUND_BY = ('typed', 'discovered', 'entered', 'searched')
_PRINTER_ID = re.compile(r'p[0-9a-f]{16}')


def is_printer_id(value):
    return isinstance(value, str) and _PRINTER_ID.fullmatch(value) is not None


@dataclass
class PrinterSettings:
    """One `[[printers]]` table: a printer the connector holds. The access code is a secret,
    which is why the file is mode 600.

    `printer` is the printer's id (`p` and sixteen lowercase hexadecimal digits), empty for
    the printer of a home of before until the relay's `assign`. `pairing` is the `paired_at`
    of the pairing it was added or kept under (empty for that printer of before). `unknown`
    marks a printer PenguinSlicer has no record of (rule 11): kept, never connected to for
    printing. `name` is the Onshape group's name for it, from the sync answer, for the screen.
    The field names of the address, serial, access code, model, how the address was found and
    the ports are the ones the connector's code reads them by (looking.py)."""

    printer: str = ""
    pairing: str = ""
    unknown: bool = False
    name: str = ""
    printer_ip: str = ""
    printer_serial: str = ""
    access_code: str = ""
    printer_model: str = ""
    #: `entered` or `searched` with the time, in seconds since 1970 by this computer's clock,
    #: when the connector took an address other than the one typed; empty and 0 otherwise.
    printer_found_by: str = ""
    printer_found_at: float = 0.0
    #: The printer's MQTT and FTPS ports when they are not the printer's own (8883, 990):
    #: only the simulated printer, on one machine, needs them. 0 is the printer's own.
    printer_mqtt_port: int = 0
    printer_ftps_port: int = 0

    def printer_ports(self):
        """The ports PrinterLink takes ({'mqtt': n, 'ftps': n}), or None for a real
        printer's own."""
        ports = {key: getattr(self, f'printer_{key}_port') for key in ('mqtt', 'ftps')}
        ports = {key: value for key, value in ports.items() if value}
        return ports or None

    def to_dict(self):
        """The table as written: every field but the empty optional ones."""
        values = {'printer': self.printer, 'pairing': self.pairing, 'unknown': bool(self.unknown),
                  'name': self.name, 'printer_ip': self.printer_ip,
                  'printer_serial': self.printer_serial, 'access_code': self.access_code,
                  'printer_model': self.printer_model}
        if self.printer_found_by:
            values['printer_found_by'] = self.printer_found_by
            values['printer_found_at'] = float(self.printer_found_at or 0.0)
        for name in _PORT_FIELDS:
            if getattr(self, name):
                values[name] = getattr(self, name)
        return values


_PORT_FIELDS = ('printer_mqtt_port', 'printer_ftps_port')
_TEXT_FIELDS = ('printer', 'pairing', 'name', 'printer_ip', 'printer_serial', 'access_code',
                'printer_model', 'printer_found_by')
#: The fields of a home of before that name its one printer (`printer_name` was the name the
#: printer announced, and becomes the entry's name until the sync answer gives the Onshape
#: group's).
_BEFORE = {'printer_ip': 'printer_ip', 'printer_serial': 'printer_serial',
           'access_code': 'access_code', 'printer_name': 'name',
           'printer_model': 'printer_model', 'printer_found_by': 'printer_found_by',
           'printer_found_at': 'printer_found_at', 'printer_mqtt_port': 'printer_mqtt_port',
           'printer_ftps_port': 'printer_ftps_port'}


class ConnectorConfig:
    """Everything the connector keeps. The token is a secret, which is why the file is mode
    600.

    `connector_id` is made once and kept for good (pairing.py). `pairing` is `{"group",
    "paired_at"}` of the pairing the connector holds, or None; it is kept when the token is
    forgotten, so the next pairing code is offered with it (the earlier pairing). `printers`
    is the list of PrinterSettings. `pairing_code` is the code being offered now, in memory
    only: it lives in the pairing code's own file until the token is collected, and is never
    written to this file (a file of before that still holds one has it read here, and the
    next write drops it).

    The keyword arguments and attributes named after one printer's fields (`printer_ip`,
    `printer_serial`, `access_code`, `printer_name`, `printer_model`, `printer_found_by`,
    `printer_found_at`, the ports) are the first printer's: the shorthand of a connector with
    one printer, which the suites and the status command use. Setting one when no printer is
    held makes the first."""

    def __init__(self, backend_url='', token='', path=DEFAULT_CONFIG_PATH, connector_id='',
                 pairing=None, printers=None, pairing_code='', former_token='', **printer):
        self.backend_url = backend_url
        self.token = token
        self.path = path
        self.connector_id = connector_id
        self.pairing = pairing
        self.printers = list(printers or [])
        self.pairing_code = pairing_code
        unknown = set(printer) - set(_BEFORE)
        if unknown:
            raise TypeError(f'ConnectorConfig got unexpected keyword arguments {sorted(unknown)}')
        if any(value for value in printer.values()):
            entry = PrinterSettings()
            for key, value in printer.items():
                setattr(entry, _BEFORE[key], value)
            self.printers.insert(0, entry)

    def __repr__(self):                     # never the token or an access code
        return (f'ConnectorConfig(backend_url={self.backend_url!r}, '
                f'connector_id={self.connector_id!r}, printers={len(self.printers)})')

    def first(self):
        """The first printer held, or None."""
        return self.printers[0] if self.printers else None

    def printer_entry(self, printer_id):
        """The printer held under this id, or None (never matches an empty id)."""
        if not printer_id:
            return None
        return next((p for p in self.printers if p.printer == printer_id), None)

    def printer_ports(self):
        first = self.first()
        return first.printer_ports() if first is not None else None

    def to_dict(self):
        values = {'backend_url': self.backend_url, 'connector_id': self.connector_id,
                  'token': self.token}
        if self.pairing:
            values['pairing'] = {'group': self.pairing.get('group') or '',
                                 'paired_at': self.pairing.get('paired_at') or ''}
        values['printers'] = [entry.to_dict() for entry in self.printers]
        return values


def _first_field(name):
    def get(self):
        first = self.first()
        return getattr(first if first is not None else PrinterSettings(), name)

    def put(self, value):
        if not self.printers:
            self.printers.append(PrinterSettings())
        setattr(self.printers[0], name, value)
    return property(get, put)


for _legacy, _field in _BEFORE.items():
    setattr(ConnectorConfig, _legacy, _first_field(_field))


def _port(value):
    """A port from the file: a whole number from 1 to 65535, else 0 (the printer's own)."""
    return value if (isinstance(value, int) and not isinstance(value, bool)
                     and 0 < value < 65536) else 0


def _normalize_url(url):
    return (url or "").strip().rstrip('/')


#: An address of PenguinSlicer: `http` or `https`, a host of letters, digits, dots and
#: hyphens or a bracketed IPv6 literal, an optional port, and nothing else. No path:
#: PenguinSlicer is served at the root of its address. The same form the front server holds
#: the address it writes into `connector.py` to.
_ADDRESS = re.compile(
    r'(?i:https?)://(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::(?P<port>[0-9]{1,5}))?')


def check_backend_url(url):
    """Raise ValueError unless this is an address the connector may talk to. `http://` is
    taken as readily as `https://`, with no option and no warning: a person who sets up a
    plain connection is taken to know it is not private."""
    address = _normalize_url(url)
    if not address:
        raise ValueError(NO_ADDRESS)
    form = _ADDRESS.fullmatch(address)
    if form is None or (form['port'] is not None and not 0 < int(form['port']) < 65536):
        raise ValueError(f"{url!r} is not an address of PenguinSlicer: it must be http:// or "
                         "https:// with a host, an optional port and no path")


def same_address(one, other):
    """Do these two name the same PenguinSlicer? Compared as written, but for a trailing
    slash, the scheme's and the host's case."""
    def plain(url):
        scheme, _, rest = _normalize_url(url).partition('://')
        return scheme.lower(), rest.lower()
    return plain(one) == plain(other)


def _text(value):
    """A text from the file; a hand edit that wrote a number or a list where text belongs is
    no value."""
    return value if isinstance(value, str) else ''


def _read_printer(table):
    """One `[[printers]]` table, or a home of before's flat fields, as PrinterSettings."""
    entry = PrinterSettings()
    for name in _TEXT_FIELDS:
        setattr(entry, name, _text(table.get(name)))
    entry.unknown = table.get('unknown') is True
    for name in _PORT_FIELDS:
        setattr(entry, name, _port(table.get(name)))
    found_at = table.get('printer_found_at')
    if entry.printer_found_by not in ('entered', 'searched', 'discovered'):
        entry.printer_found_by, found_at = '', 0.0
    entry.printer_found_at = (float(found_at) if isinstance(found_at, (int, float))
                              and not isinstance(found_at, bool) else 0.0)
    if not is_printer_id(entry.printer):
        entry.printer = ''
    return entry


class PrintersNotAList(ValueError):
    """The settings file's `printers` is there but is not a list of `[[printers]]` tables
    (`[printers]` typed for `[[printers]]`, say): read as no printer, the next write would drop
    every printer's values, so it is refused as a file that cannot be parsed is."""

    def __init__(self):
        super().__init__('Its printers are written as one [printers] table. Each printer is its '
                         'own [[printers]] table, with two brackets on each side.')


def load_config(path=DEFAULT_CONFIG_PATH):
    """Parse the settings file. Raises FileNotFoundError when it is not there yet.

    Unknown keys are ignored rather than fatal, so a file written by a newer connector does
    not stop an older one. A home of before's flat `printer_*` fields are read as the one
    printer of a list (its `printer` empty), and a `former_token` of before is dropped."""
    with open(path, 'rb') as fh:
        data = tomllib.load(fh)
    pairing = data.get('pairing')
    if isinstance(pairing, dict) and _text(pairing.get('paired_at')):
        pairing = {'group': _text(pairing.get('group')),
                   'paired_at': _text(pairing.get('paired_at'))}
    else:
        pairing = None
    tables = data.get('printers')
    if tables is not None and not isinstance(tables, list):
        raise PrintersNotAList()
    if isinstance(tables, list):
        printers = [_read_printer(t) for t in tables if isinstance(t, dict)][:MAX_PRINTERS]
    else:
        before = {_BEFORE[key]: value for key, value in data.items() if key in _BEFORE}
        printers = [_read_printer(before)] if any(
            before.get(k) for k in ('printer_ip', 'printer_serial', 'access_code')) else []
    return ConnectorConfig(path=path, backend_url=_normalize_url(_text(data.get('backend_url'))),
                           connector_id=_text(data.get('connector_id')),
                           token=_text(data.get('token')), pairing=pairing, printers=printers,
                           pairing_code=_text(data.get('pairing_code')))


def save_config(config, path=None):
    """Write the whole file atomically, mode 600, creating its directory if needed."""
    path = path or config.path or DEFAULT_CONFIG_PATH
    config.backend_url = _normalize_url(config.backend_url)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    # Write a temporary file and rename it over the old one, rather than truncating the live
    # file: a crash mid-write would otherwise lose the printers' addresses, serials and access
    # codes, which only adding each printer again restores. The temporary file is created
    # 0600, so an access code is never world-readable.
    tmp = f"{path}.tmp"
    try:
        handle = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, 'wb') as fh:
            tomli_w.dump(config.to_dict(), fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)   # in case the temporary file already existed, looser
        os.replace(tmp, path)
    except BaseException:
        # Leave no half-written file behind for the next writer to reuse.
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    config.path = path


def save_token(token, path=DEFAULT_CONFIG_PATH):
    """Change only the token. Everything else is read back and written out unchanged. For a
    process with no SettingsWriter (the commands but `run`); `run` changes the token through
    its writer."""
    config = load_config(path)
    config.token = token or ""
    save_config(config, path=path)
    return config


class SettingsWriter:
    """The one writer of the settings file while `run` runs (rule 10): it owns `config`, the
    connector's settings in memory, and writes the file whole after each change it makes.
    Every change is made under one lock, so two changes from two threads (an addition's check,
    a `forget` from a sync answer, a followed IP address from the looking) never lose or put
    back a printer.

    `save(config)` writes the file (save_config at the config's path; a test's fake). A write
    that fails raises OSError (or ValueError) to the caller, and the change stays made in
    memory: the next change writes it with the rest.

    The ids forgotten in this run are kept (`forgotten`): an addition is never written under
    one of them, whatever arrives late."""

    def __init__(self, config, *, save=None):
        self.config = config
        self._save = save or (lambda c: save_config(c, path=c.path))
        self._lock = threading.RLock()
        self.forgotten = set()

    def _write(self):
        self._save(self.config)

    def entry(self, printer_id):
        with self._lock:
            return self.config.printer_entry(printer_id)

    def set_token(self, token):
        """A new token (or none). The pairing held stays: a forgotten token's next pairing
        code is offered with it."""
        with self._lock:
            self.config.token = token or ''
            self._write()

    def paired(self, token, pairing, *, kept=None, earlier_removed=False, keep_all=False):
        """A pairing code's token was collected: the token, the new `pairing` (`{"group",
        "paired_at"}`), and what the answer says of the printers held (rule 9):
        `earlier_removed` clears every printer of the earlier pairing; else the printers named
        in `kept` stay under the new pairing, and the others of the earlier pairing become
        unknown to PenguinSlicer (rule 11). `keep_all` (an answer that says nothing of them)
        keeps every printer as it is, under the new pairing. A printer of a home of before
        (no id) is never made unknown: the relay assigns it its id. Returns the ids
        cleared."""
        with self._lock:
            earlier = (self.config.pairing or {}).get('paired_at') or ''
            new = (pairing or {}).get('paired_at') or ''
            cleared = []
            kept_ids = set(kept or ())
            staying = []
            for entry in self.config.printers:
                of_earlier = entry.pairing in ('', earlier) and not entry.unknown
                if earlier_removed and of_earlier:
                    cleared.append(entry.printer)
                    if entry.printer:
                        self.forgotten.add(entry.printer)
                    continue
                if keep_all or entry.printer in kept_ids or not entry.printer:
                    if of_earlier or entry.printer in kept_ids:
                        entry.pairing = new
                        entry.unknown = False
                elif of_earlier:
                    entry.unknown = True
                staying.append(entry)
            self.config.printers = staying
            self.config.token = token or ''
            self.config.pairing = dict(pairing) if pairing else None
            self._write()
            return cleared

    def removed(self, pairing):
        """The relay said this pairing (its `paired_at`) was removed: forget the token and
        every printer of that pairing; printers of earlier pairings kept as unknown stay.
        Returns the ids forgotten."""
        with self._lock:
            gone = [e for e in self.config.printers
                    if not e.unknown and e.pairing in ('', pairing)]
            for entry in gone:
                if entry.printer:
                    self.forgotten.add(entry.printer)
            self.config.printers = [e for e in self.config.printers if e not in gone]
            self.config.token = ''
            self._write()
            return [e.printer for e in gone]

    def add(self, entry, *, token):
        """Write an addition's printer: only when its id was not forgotten in this run, the
        token it was collected under is the one held now, and there is room. A printer held as
        unknown with the same serial is replaced by it (rule 11). True when written."""
        with self._lock:
            if (not entry.printer or entry.printer in self.forgotten
                    or token != self.config.token or not token):
                return False
            serial = entry.printer_serial.strip().upper()
            others = [e for e in self.config.printers
                      if e.printer != entry.printer
                      and not (e.unknown and e.printer_serial.strip().upper() == serial)]
            if len(others) >= MAX_PRINTERS:
                return False
            entry.pairing = (self.config.pairing or {}).get('paired_at') or ''
            entry.unknown = False
            self.config.printers = [*others, entry]
            self._write()
            return True

    def forget(self, printer_id):
        """A `forget` naming this id: it joins the ids forgotten in this run and leaves the
        file. True when a printer was held under it."""
        with self._lock:
            self.forgotten.add(printer_id)
            held = self.config.printer_entry(printer_id)
            if held is None:
                return False
            self.config.printers = [e for e in self.config.printers if e is not held]
            self._write()
            return True

    def update(self, entry, **changes):
        """Change fields of a printer still held (a followed IP address, an access code a
        connection change brought, its name, its model, its id from `assign`). A printer no
        longer held changes nothing: a change never puts back a printer just forgotten. True
        when written."""
        with self._lock:
            if not any(e is entry for e in self.config.printers):
                return False
            if all(getattr(entry, k) == v for k, v in changes.items()):
                return True
            for key, value in changes.items():
                setattr(entry, key, value)
            self._write()
            return True

    def save_entry(self, entry):
        """Write the file after a change made to a held printer's entry in place (the
        looking's form); a printer no longer held writes nothing. Never raises to the looking:
        a failure is the caller's to note."""
        with self._lock:
            if any(e is entry for e in self.config.printers):
                self._write()


def wait_for_config(path=DEFAULT_CONFIG_PATH, *, sleep=time.sleep, clock=time.monotonic,
                    log=print, interval=5.0, log_every=60.0,
                    commands=commands_module.DEFAULT, repeat=None):
    """Block until the config file can be read, then return it.

    `run` may be started before `pair` has been run. Waiting beats exiting: whoever started
    it sees why it waits. The same goes for a file that is there but unreadable (a wrong
    owner) or unparseable (a half-finished hand edit, or a `pair` that died mid-write): wait
    and say why, because the fix is a person at the connector's computer either way. Says
    why through `log` at the start and whenever the reason changes, and then once a minute
    through `repeat` (`log` when None) with how long it has waited, on the monotonic clock,
    so a connector's computer with no network time source behaves like any other."""
    repeat = repeat or log
    started = clock()
    last_log = None
    last_reason = None
    while True:
        try:
            return load_config(path)
        except FileNotFoundError:
            reason = f"run {commands.say('pair')} first"
        except UnicodeDecodeError:
            # Saved by an editor in another encoding (Notepad's "Unicode" is UTF-16).
            reason = ("cannot read it: it is not saved as UTF-8 text; save it as UTF-8, "
                      f"or run {commands.say('pair')} again")
        except (OSError, tomllib.TOMLDecodeError, PrintersNotAList) as exc:
            reason = f"cannot read it: {exc}"
        now = clock()
        if reason != last_reason:
            log(f"waiting for {path} -- {reason}")
            last_log, last_reason = now, reason
        elif now - last_log >= log_every:
            repeat(f"waiting for {path} -- {reason} (waited {int(now - started)}s)")
            last_log = now
        sleep(interval)

