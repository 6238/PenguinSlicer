"""No secret in any line the relay hands its caller's log, in any test of the suite.

The conftest installs the guard around every test. While a test runs, it notes every line
the contract's `Relay` hands to the caller's `log` (component `relay` and `daemon`), and
every secret that passes through printer delivery: the relay's secret keys (as given, and in
hexadecimal), every token the relay issues, every pairing code the relay is offered or a
user types (as normalised, in its display form and in lower case), every unguessable part
of a download address, and every printer access code, pairing code and token a daemon's
settings take, at their creation or set afterwards. At the test's end it fails the test
when any line holds any of them whole.

A secret shorter than eight characters is not looked for: it would be found by chance. Nor
is a part of one: no part has a length that is both safe to show and sure not to be found
by chance in an id, and no line is built from a cut secret."""

import json
import threading

MIN_SECRET_CHARS = 8


class SecretGuard:
    def __init__(self):
        self._lock = threading.Lock()
        self.lines = []
        self.secrets = set()

    # -- what is noted --------------------------------------------------------------------

    def note_secret(self, value):
        if isinstance(value, (bytes, bytearray)):
            self.note_secret(bytes(value).hex())
            try:
                value = bytes(value).decode('latin-1')
            except Exception:       # every byte decodes as latin-1; kept for safety
                return
        if isinstance(value, str) and len(value) >= MIN_SECRET_CHARS:
            with self._lock:
                self.secrets.add(value)

    def note_code(self, code):
        """A pairing code, in every form a line could carry it."""
        if not isinstance(code, str):
            return
        self.note_secret(code)
        self.note_secret(code.lower())
        if len(code) == 8:
            self.note_secret(f'{code[:4]}-{code[4:]}')
            self.note_secret(f'{code[:4]} {code[4:]}')
            self.note_secret(f'{code[:4]}-{code[4:]}'.lower())

    def note_line(self, component, event, fields):
        with self._lock:
            self.lines.append((component, event, fields))

    # -- the check ------------------------------------------------------------------------

    def found(self):
        """Every (secret, line) where a line holds a secret noted in this test."""
        with self._lock:
            lines = list(self.lines)
            secrets = sorted(self.secrets)
        hits = []
        for component, event, fields in lines:
            try:
                text = json.dumps([component, event, fields], default=repr)
            except Exception:       # a line that is not JSON is checked as its repr
                text = repr((component, event, fields))
            lowered = text.lower()
            for secret in secrets:
                if secret in text or secret.lower() in lowered:
                    hits.append((secret, (component, event, fields)))
        return hits

    def reset(self):
        with self._lock:
            self.lines.clear()
            self.secrets.clear()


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

    def issue_token(self, daemon, group_id):
        token = issue(self, daemon, group_id)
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
            GUARD.note_secret(value.strip())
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
    return GUARD
