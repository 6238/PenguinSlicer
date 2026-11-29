"""No secret in any line the relay hands its caller's log, in any test of the suite.

The conftest installs the guard around every test. While a test runs, it notes every line
the contract's `Relay` hands to the caller's `log` (component `relay` and `daemon`), and
every secret that passes through printer delivery: the relay's secret keys (as given, and in
hexadecimal), every token the relay issues, every pairing code the relay is offered or a
user types (as normalised, in its display form and in lower case), every unguessable part
of a download address, and every printer access code, pairing code and token a daemon's
settings take, at their creation or set afterwards. It notes too every line a daemon's run
loop writes to its screen, which may hold no secret but the pairing code (shown there on
purpose, for the administrator to type). At the test's end it fails the test when any line
holds any of them whole.

It notes as well every report a daemon's telemetry keeps to send (daemon telemetry,
README-details.md), which may hold none of those secrets, no pairing code, none of the
daemon's folders (its home, the user's home, its downloads) and no file's contents (each
sliced file a test's fake relay hands a daemon or a test's fake sliced files hold).

A secret shorter than eight characters is not looked for: it would be found by chance. Nor
is a part of one: no part has a length that is both safe to show and sure not to be found
by chance in an id, and no line is built from a cut secret."""

import json
import threading

MIN_SECRET_CHARS = 8
#: The component the guard files the daemon's screen lines under.
DAEMON_SCREEN = 'daemon screen'
#: The component the guard files the daemon's telemetry reports under.
DAEMON_REPORT = 'daemon report'


class SecretGuard:
    def __init__(self):
        self._lock = threading.Lock()
        self.lines = []
        self.secrets = set()
        self.codes = set()          # pairing codes: secret everywhere but the daemon's screen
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
        """A report a daemon's telemetry keeps to send, and the daemon's folders."""
        for folder in folders:
            self.note_secret(folder, into=self.private)
        with self._lock:
            self.lines.append((DAEMON_REPORT, report.get('event'), report))

    def note_contents(self, data):
        """A file's contents, which no report may hold."""
        self.note_secret(bytes(data), into=self.private)

    def note_screen(self, text):
        """A line the daemon writes to its screen. The screen shows the pairing code on
        purpose, for the administrator to type it; every other secret is looked for."""
        with self._lock:
            self.lines.append((DAEMON_SCREEN, None, text))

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
            secrets = (everywhere if component == DAEMON_SCREEN
                       else in_reports if component == DAEMON_REPORT else with_codes)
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
        """Every line the daemon wrote to its screen that says "student", "mentor" or
        "team", in any case (README-details.md, "The words")."""
        import re
        words = re.compile(r'student|mentor|team', re.IGNORECASE)
        with self._lock:
            return [text for component, _event, text in self.lines
                    if component == DAEMON_SCREEN and words.search(text)]

    def reset(self):
        with self._lock:
            self.lines.clear()
            self.secrets.clear()
            self.codes.clear()
            self.private.clear()


GUARD = SecretGuard()


def install(monkeypatch):
    """Wrap the places every secret and every line pass through, for one test."""
    from penguin_delivery_daemon import config as daemon_config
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

    def issue_token(self, daemon, group_id, paired_at):
        token = issue(self, daemon, group_id, paired_at)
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

    # Every value a daemon's settings take, at their creation and each time one is set
    # afterwards (a token saved after a pairing or a renewal, an access code typed later):
    # the dataclass's own __init__ sets each field through __setattr__ too.
    config_setattr = daemon_config.DaemonConfig.__setattr__

    def daemon_config_setattr(self, name, value):
        config_setattr(self, name, value)
        if name in ('access_code', 'token'):
            GUARD.note_secret(value or None)
        elif name == 'pairing_code':
            GUARD.note_code(value or None)

    monkeypatch.setattr(daemon_config.DaemonConfig, '__setattr__', daemon_config_setattr)

    # Every line a daemon's run loop writes to its screen, through the `log` it is given or
    # one a test assigns later. A property, as the conftest's `sleep` is, so that the run
    # loop's __init__ and its defaults stay as written.
    from penguin_delivery_daemon import run_loop

    def get_log(loop):
        return loop.__dict__['_guarded_log']

    def set_log(loop, shown):
        def guarded(*parts):
            GUARD.note_screen(' '.join(str(part) for part in parts))
            return shown(*parts)
        loop.__dict__['_guarded_log'] = guarded

    monkeypatch.setattr(run_loop.RunLoop, 'log', property(get_log, set_log), raising=False)

    # Every report a daemon's telemetry keeps to send, with the daemon's folders.
    from penguin_delivery_daemon import telemetry as daemon_telemetry

    keep = daemon_telemetry.Telemetry._keep

    def keep_report(self, report):
        GUARD.note_report(json.loads(json.dumps(report)), self.homes + self.folders)
        return keep(self, report)

    monkeypatch.setattr(daemon_telemetry.Telemetry, '_keep', keep_report)

    # Every sliced file a test's fake relay hands a daemon, and a test's fake sliced files.
    import daemon_fakes
    import service_fakes

    download = daemon_fakes.FakeRelay.download

    def fake_download(self, *args, **kwargs):
        GUARD.note_contents(self.content)
        return download(self, *args, **kwargs)

    monkeypatch.setattr(daemon_fakes.FakeRelay, 'download', fake_download)
    add = service_fakes.SlicedFiles.add

    def add_file(self, sliced, data=b'sliced file bytes'):
        GUARD.note_contents(data)
        return add(self, sliced, data)

    monkeypatch.setattr(service_fakes.SlicedFiles, 'add', add_file)
    return GUARD
