"""No secret in any line the relay hands its caller's log, in any test of the suite.

The conftest installs the guard around every test. While a test runs, it notes every line
the contract's `Relay` hands to the caller's `log` (component `relay` and `connector`), and
every secret that passes through printer delivery: the relay's secret keys (as given, and in
hexadecimal), every token the relay issues, every pairing code the relay is offered or a
user types (as normalised, in its display form and in lower case), every unguessable part
of a download address, and every printer access code, pairing code and token a connector's
settings take, at their creation or set afterwards, and every access code of a connection
change, as the page's call hands it to the relay and as a sync answer hands it to a
connector. It notes too every line a connector's run
loop writes to its screen, which may hold no secret but the pairing code (shown there on
purpose, for the administrator to type). At the test's end it fails the test when any line
holds any of them whole.

It notes as well every report a connector's telemetry keeps to send (connector telemetry,
README-details.md), which may hold none of those secrets, no pairing code, none of the
connector's folders (its home, the user's home, its downloads) and no file's contents (each
sliced file a test's fake relay hands a connector or a test's fake sliced files hold).

A secret shorter than eight characters is not looked for: it would be found by chance. Nor
is a part of one: no part has a length that is both safe to show and sure not to be found
by chance in an id, and no line is built from a cut secret."""

import base64
import importlib.util
import json
import os
import re
import threading


def _check_user_words():
    """contracts/scripts/check_user_words.py, for its list of the words of before the
    connector's rename, so that the list lives once."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'contracts',
                        'scripts', 'check_user_words.py')
    spec = importlib.util.spec_from_file_location('check_user_words', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: The words of before the connector's rename (contracts' NOT_THE_CONNECTORS_WORDS), as
#: patterns matched as whole words, case ignored.
NOT_THE_CONNECTORS_WORDS = tuple(_check_user_words().NOT_THE_CONNECTORS_WORDS)
#: The words no line of the connector's screen says (README-details.md, "The words").
SCREEN_OLD_WORDS = re.compile(r'student|mentor|team|\b(?:'
                              + '|'.join(NOT_THE_CONNECTORS_WORDS) + r')\b', re.IGNORECASE)

MIN_SECRET_CHARS = 8
#: The component the guard files the connector's screen lines under.
CONNECTOR_SCREEN = 'connector screen'
#: The component the guard files the lines of the connector's log file under.
CONNECTOR_LOG_FILE = 'connector log file'
#: A screen line begins with the date and the time: `2026-12-04 20:51:07 `.
SCREEN_DATED = re.compile(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ')
#: What no screen line holds: a route (the relay's and the front server's own paths), a
#: delivery job's id, and the name of a print's file (a sliced file, as sent, downloaded or
#: on the printer). The settings' folder, which a person may need to find, is not a print's.
SCREEN_ROUTE = re.compile(r'/printer/|/connector/|/download/|(?<![.\w])/connector\.py')
SCREEN_DELIVERY = re.compile(r'(?<![0-9A-Za-z])j[0-9a-f]{7,8}(?![0-9A-Za-z])')
SCREEN_FILE = re.compile(r'\.(?:gcode|3mf|part)(?![0-9A-Za-z])', re.IGNORECASE)
#: The component the guard files the connector's telemetry reports under.
CONNECTOR_REPORT = 'connector report'
#: The component the guard files the printer messages a connector offers to send under.
CONNECTOR_PRINTER_MESSAGE = 'connector printer message'


class SecretGuard:
    def __init__(self):
        self._lock = threading.Lock()
        self._here = threading.local()
        self.unreported_notes = []
        self.lines = []
        self.secrets = set()
        self.codes = set()          # pairing codes: secret everywhere but the connector's screen
        self.private = set()        # folders and file contents: never in a report

    # -- what is noted --------------------------------------------------------------------

    def note_secret(self, value, *, into=None):
        into = self.secrets if into is None else into
        if isinstance(value, (bytes, bytearray)):
            self.note_secret(bytes(value).hex(), into=into)
            try:
                value = bytes(value).decode('latin-1')
            except Exception:       # every byte decodes as latin-1; kept for safety
                return
        if isinstance(value, str) and len(value) >= MIN_SECRET_CHARS:
            with self._lock:
                into.add(value)

    def note_code(self, code):
        """A pairing code, in every form a line could carry it."""
        if not isinstance(code, str):
            return
        self.note_secret(code, into=self.codes)
        self.note_secret(code.lower(), into=self.codes)
        if len(code) == 8:
            self.note_secret(f'{code[:4]}-{code[4:]}', into=self.codes)
            self.note_secret(f'{code[:4]} {code[4:]}', into=self.codes)
            self.note_secret(f'{code[:4]}-{code[4:]}'.lower(), into=self.codes)

    def note_line(self, component, event, fields):
        with self._lock:
            self.lines.append((component, event, fields))

    def note_report(self, report, folders):
        """A report a connector's telemetry keeps to send, and the connector's folders."""
        for folder in folders:
            self.note_secret(folder, into=self.private)
        with self._lock:
            self.lines.append((CONNECTOR_REPORT, report.get('event'), report))

    def note_printer_message(self, entry):
        """A printer message a connector offers to send: no secret, the access code above
        all, in its object or in its raw bytes (decoded from base64 to be looked in)."""
        seen = dict(entry)
        raw = seen.pop('raw_base64', None)
        if isinstance(raw, str):
            seen['raw'] = base64.b64decode(raw).decode('latin-1')
        with self._lock:
            self.lines.append((CONNECTOR_PRINTER_MESSAGE, None, seen))

    def note_contents(self, data):
        """A file's contents, which no report may hold."""
        self.note_secret(bytes(data), into=self.private)

    def note_screen(self, text):
        """A line the connector writes to its screen. The screen shows the pairing code on
        purpose, for the administrator to type it; every other secret is looked for."""
        with self._lock:
            self.lines.append((CONNECTOR_SCREEN, None, text))

    def note_log_file(self, text):
        """A line the connector writes to its log file, which holds every screen line (the
        pairing code among them) and every note: every other secret is looked for."""
        with self._lock:
            self.lines.append((CONNECTOR_LOG_FILE, None, text))

    def kept_here(self):
        """How many reports connector telemetry has kept on this thread."""
        return getattr(self._here, 'kept', 0)

    def note_kept(self):
        self._here.kept = self.kept_here() + 1

    def note_unreported(self, kind, text):
        """A note made while connector telemetry was there that kept no report."""
        with self._lock:
            self.unreported_notes.append((kind, text))

    def unreported(self):
        with self._lock:
            return list(self.unreported_notes)

    def screen_faults(self):
        """Every line the connector wrote to its screen that does not begin with a date and
        a time, or that holds a route, a delivery job's id or a file's name (README-details.md,
        "The connector's screen while it runs")."""
        with self._lock:
            shown = [text for component, _event, text in self.lines
                     if component == CONNECTOR_SCREEN]
        faults = []
        for text in shown:
            if not SCREEN_DATED.match(text):
                faults.append((text, 'does not begin with a date and a time'))
            elif SCREEN_ROUTE.search(text):
                faults.append((text, 'holds a route'))
            elif SCREEN_DELIVERY.search(text):
                faults.append((text, "holds a delivery job's id"))
            elif SCREEN_FILE.search(text):
                faults.append((text, "holds a file's name"))
        return faults

    # -- the check ------------------------------------------------------------------------

    def found(self):
        """Every (secret, line) where a line holds a secret noted in this test."""
        with self._lock:
            lines = list(self.lines)
            everywhere = sorted(self.secrets)
            with_codes = sorted(self.secrets | self.codes)
            in_reports = sorted(self.secrets | self.codes | self.private)
        hits = []
        for component, event, fields in lines:
            secrets = (everywhere if component in (CONNECTOR_SCREEN, CONNECTOR_LOG_FILE,
                                                   CONNECTOR_PRINTER_MESSAGE)
                       else in_reports if component == CONNECTOR_REPORT else with_codes)
            try:
                text = json.dumps([component, event, fields], default=repr)
            except Exception:       # a line that is not JSON is checked as its repr
                text = repr((component, event, fields))
            lowered = text.lower()
            for secret in secrets:
                if secret in text or secret.lower() in lowered:
                    hits.append((secret, (component, event, fields)))
        return hits

    def old_words(self):
        """Every line the connector wrote to its screen that says "student", "mentor" or
        "team", or a word of before the rename, in any case (README-details.md, "The
        words")."""
        with self._lock:
            return [text for component, _event, text in self.lines
                    if component == CONNECTOR_SCREEN and SCREEN_OLD_WORDS.search(text)]

    def reset(self):
        with self._lock:
            self.lines.clear()
            self.unreported_notes.clear()
            self.secrets.clear()
            self.codes.clear()
            self.private.clear()


GUARD = SecretGuard()


def install(monkeypatch):
    """Wrap the places every secret and every line pass through, for one test."""
    from penguin_delivery_connector import config as connector_config
    from penguin_delivery_relay import service

    GUARD.reset()
    made = service.Relay.__init__

    def init(self, *args, **kwargs):
        keys = kwargs.get('secret_keys')
        if keys is not None:
            GUARD.note_secret(keys.current)
            if keys.previous is not None:
                GUARD.note_secret(keys.previous)
        log = kwargs.get('log')
        if log is not None:
            def guarded(component, event, fields, log=log):
                GUARD.note_line(component, event, dict(fields))
                return log(component, event, fields)
            kwargs['log'] = guarded
        made(self, *args, **kwargs)

    monkeypatch.setattr(service.Relay, '__init__', init)

    issue = service.Relay.issue_token

    def issue_token(self, connector, group_id, paired_at):
        token = issue(self, connector, group_id, paired_at)
        GUARD.note_secret(token)
        return token

    monkeypatch.setattr(service.Relay, 'issue_token', issue_token)

    path = service.Relay.download_path

    def download_path(delivery_id, download):
        GUARD.note_secret(download)
        return path(delivery_id, download)

    monkeypatch.setattr(service.Relay, 'download_path', staticmethod(download_path))

    normalize = service.normalize_code

    def normalize_code(value):
        code = normalize(value)
        GUARD.note_code(code)
        if isinstance(value, str) and code is not None:
            GUARD.note_secret(value.strip(), into=GUARD.codes)
        return code

    monkeypatch.setattr(service, 'normalize_code', normalize_code)

    # Every value a connector's settings take, at their creation and each time one is set
    # afterwards (a token saved after a pairing or a renewal, an access code typed later):
    # the dataclass's own __init__ sets each field through __setattr__ too.
    config_setattr = connector_config.ConnectorConfig.__setattr__

    def connector_config_setattr(self, name, value):
        config_setattr(self, name, value)
        if name in ('access_code', 'token'):
            GUARD.note_secret(value or None)
        elif name == 'pairing_code':
            GUARD.note_code(value or None)

    monkeypatch.setattr(connector_config.ConnectorConfig, '__setattr__', connector_config_setattr)

    # Each printer's access code in the settings file, a printer of the list
    # (config.PrinterSettings), at its creation and each time it is set: the first printer's
    # shorthand on ConnectorConfig sets it there.
    settings_setattr = connector_config.PrinterSettings.__setattr__

    def printer_settings_setattr(self, name, value):
        settings_setattr(self, name, value)
        if name == 'access_code':
            GUARD.note_secret(value or None)

    monkeypatch.setattr(connector_config.PrinterSettings, '__setattr__',
                        printer_settings_setattr)

    # Every access code of an addition: as the page's call hands it to the relay, and as a
    # sync answer hands it to a connector (the several printers design, rule 1 and rule 3),
    # before either side does anything with it.
    from penguin_delivery_connector import additions as connector_additions

    add_call = service.Relay.add_printer

    def add_printer(self, asker, connector, name, values, *args, **kwargs):
        if isinstance(values, dict):
            GUARD.note_secret(values.get('access_code'))
        return add_call(self, asker, connector, name, values, *args, **kwargs)

    monkeypatch.setattr(service.Relay, 'add_printer', add_printer)
    addition_given = connector_additions.Additions.given

    def given_addition(self, change):
        values = change.get('values') if isinstance(change, dict) else None
        if isinstance(values, dict):
            GUARD.note_secret(values.get('access_code'))
        return addition_given(self, change)

    monkeypatch.setattr(connector_additions.Additions, 'given', given_addition)

    # Every access code of a connection change: as the page's call hands it to the relay, and
    # as a sync answer hands it to a connector (contracts/relay-caller.md, "The call for a
    # connection change"; contracts/connector-relay.md, "A printer that cannot be connected
    # to"), before either side does anything with it.
    from penguin_delivery_connector import connection_change as connector_change

    change_call = service.Relay.connection_change

    def connection_change(self, asker, printer, values, *args, **kwargs):
        if isinstance(values, dict):
            GUARD.note_secret(values.get('access_code'))
        return change_call(self, asker, printer, values, *args, **kwargs)

    monkeypatch.setattr(service.Relay, 'connection_change', connection_change)
    given = connector_change.Changes.given

    def given_change(self, change):
        values = change.get('values') if isinstance(change, dict) else None
        if isinstance(values, dict):
            GUARD.note_secret(values.get('access_code'))
        return given(self, change)

    monkeypatch.setattr(connector_change.Changes, 'given', given_change)

    # Every line the connector writes, through the one object that says everything
    # (telling.py): each line on its screen, each line of its log file, and each note, which
    # must keep a telemetry report whenever connector telemetry is there.
    from penguin_delivery_connector import telemetry as connector_telemetry
    from penguin_delivery_connector import telling as connector_telling

    show = connector_telling.Telling._show
    write = connector_telling.Telling._write
    note = connector_telling.Telling.note

    def guarded_show(self, line):
        GUARD.note_screen(line)
        return show(self, line)

    def guarded_write(self, text):
        GUARD.note_log_file(text)
        return write(self, text)

    def guarded_note(self, kind, text, /, **fields):
        watched = isinstance(self.telemetry, connector_telemetry.Telemetry)
        before = GUARD.kept_here()
        result = note(self, kind, text, **fields)
        if watched and GUARD.kept_here() == before:
            GUARD.note_unreported(kind, text)
        return result

    monkeypatch.setattr(connector_telling.Telling, '_show', guarded_show)
    monkeypatch.setattr(connector_telling.Telling, '_write', guarded_write)
    monkeypatch.setattr(connector_telling.Telling, 'note', guarded_note)

    # Every report a connector's telemetry keeps to send, with the connector's folders.
    keep = connector_telemetry.Telemetry._keep

    def keep_report(self, report):
        GUARD.note_report(json.loads(json.dumps(report)), self.homes + self.folders)
        GUARD.note_kept()
        return keep(self, report)

    monkeypatch.setattr(connector_telemetry.Telemetry, '_keep', keep_report)

    # Every printer message a connector offers to send, its raw bytes decoded, for the
    # access code and every other secret.
    from penguin_delivery_connector import printer_messages as connector_printer_messages

    waiting = connector_printer_messages.PrinterMessages.waiting

    def offered(self, room_bytes):
        entries = waiting(self, room_bytes)
        for entry in entries:
            GUARD.note_printer_message(entry)
        return entries

    monkeypatch.setattr(connector_printer_messages.PrinterMessages, 'waiting', offered)

    # Every sliced file a test's fake relay hands a connector, and a test's fake sliced files.
    import connector_fakes
    import service_fakes

    download = connector_fakes.FakeRelay.download

    def fake_download(self, *args, **kwargs):
        GUARD.note_contents(self.content)
        return download(self, *args, **kwargs)

    monkeypatch.setattr(connector_fakes.FakeRelay, 'download', fake_download)
    add = service_fakes.SlicedFiles.add

    def add_file(self, sliced, data=b'sliced file bytes'):
        GUARD.note_contents(data)
        return add(self, sliced, data)

    monkeypatch.setattr(service_fakes.SlicedFiles, 'add', add_file)
    return GUARD
