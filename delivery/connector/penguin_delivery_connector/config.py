"""Read and write the connector's config file, `config.toml` in its home (paths.py).

`pair` writes the whole file; `run` rewrites the whole file to change only the token. A
full rewrite is safe because the file carries no comments.

Reading needs no dependency: tomllib is in the standard library from Python 3.11. Only
writing needs tomli_w.
"""

import os
import time
import tomllib
from dataclasses import dataclass, fields
from urllib.parse import urlparse

import tomli_w

from penguin_delivery_connector import paths

DEFAULT_CONFIG_PATH = paths.ConnectorHome(paths.default_home()).config
#: The command a person runs to pair, named in every message that asks for it. The same
#: on Windows, macOS and Linux, for a connector started by hand.
PAIR_COMMAND = "python -m penguin_delivery_connector pair"
#: The command of a first pairing, named where no settings exist yet: the address is
#: required then, and a later `pair` takes the one in the settings it finds.
FIRST_PAIR_COMMAND = f"{PAIR_COMMAND} --backend <PenguinSlicer's address>"
#: The connector has no address of PenguinSlicer of its own: `pair` is told it (`--backend`),
#: and this sentence says so when it is not.
NO_ADDRESS = ("pairing needs PenguinSlicer's address: the address your group opens "
              "PenguinSlicer at, given as --backend, for example "
              f"`{PAIR_COMMAND} --backend https://penguinslicer.popcornpenguins.com`")

# Fields written to the file, in this order. `path` is where the file lives, not part of
# it, and `pairing_code` is never written (see ConnectorConfig).
_FILE_FIELDS = ('backend_url', 'connector_id', 'printer_ip', 'printer_serial', 'access_code',
                'printer_name', 'printer_model', 'token', 'dev')


@dataclass
class ConnectorConfig:
    """Everything the connector needs. The access code and the token are secrets, which is why
    the file is mode 600.

    `connector_id` is made by `pair` and kept for good (pairing.py). `printer_name` and
    `printer_model` are what the printer reported when `pair` found it, offered with the
    pairing code; empty when it did not say. `pairing_code` is the code being offered now,
    in memory only: it lives in the pairing code's own file until the token is collected,
    and is never written to this file. A file written by the connector as built still holds
    its lasting code; it is read into `pairing_code`, and the next write drops it.

    `backend_url` is PenguinSlicer's address, as `pair` was given it; there is no default.
    `former_token` is the token of the pairing `pair --fresh` started over from, offered
    with the new code as the connector's proof that its connector id is its own, and dropped
    once the new token is saved."""

    backend_url: str = ""
    printer_ip: str = ""
    printer_serial: str = ""
    access_code: str = ""
    pairing_code: str = ""
    token: str = ""
    former_token: str = ""
    dev: bool = False
    path: str = DEFAULT_CONFIG_PATH
    connector_id: str = ""
    printer_name: str = ""
    printer_model: str = ""
    #: The printer's MQTT and FTPS ports when they are not the printer's own (8883, 990):
    #: only the simulated printer, run by hand on one machine, needs them. 0 is the
    #: printer's own. Written to the file only when set.
    printer_mqtt_port: int = 0
    printer_ftps_port: int = 0

    def to_dict(self):
        values = {name: getattr(self, name) for name in _FILE_FIELDS}
        # Written only while there is one: from `pair --fresh` until the new token is saved.
        if self.former_token:
            values['former_token'] = self.former_token
        for name in _PORT_FIELDS:
            if getattr(self, name):
                values[name] = getattr(self, name)
        return values

    def printer_ports(self):
        """The ports PrinterLink takes ({'mqtt': n, 'ftps': n}), or None for a real
        printer's own."""
        ports = {key: getattr(self, f'printer_{key}_port') for key in ('mqtt', 'ftps')}
        ports = {key: value for key, value in ports.items() if value}
        return ports or None


_PORT_FIELDS = ('printer_mqtt_port', 'printer_ftps_port')


def _port(value):
    """A port from the file: a whole number from 1 to 65535, else 0 (the printer's own)."""
    return value if (isinstance(value, int) and not isinstance(value, bool)
                     and 0 < value < 65536) else 0


def _normalize_url(url):
    return (url or "").strip().rstrip('/')


def check_backend_url(url, *, dev):
    """Raise ValueError unless this is a URL the connector may talk to.

    A plain-HTTP backend is refused unless `pair` was given --dev, which writes dev = true.
    The flag exists because a development server is reached from the connector's computer
    by the development machine's LAN address, not by localhost, so a hostname rule
    would not do."""
    if not _normalize_url(url):
        raise ValueError(NO_ADDRESS)
    parsed = urlparse(_normalize_url(url))
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise ValueError(f"{url!r} is not a backend URL; it must start with https://")
    if parsed.scheme == 'http' and not dev:
        raise ValueError(
            f"Refusing a plain-HTTP backend URL ({url}). Re-run pair with --dev if this is "
            "a development server you trust on your own network.")


def load_config(path=DEFAULT_CONFIG_PATH):
    """Parse the config file. Raises FileNotFoundError when it is not there yet.

    Unknown keys are ignored rather than fatal, so a config written by a newer connector does
    not stop an older one."""
    with open(path, 'rb') as fh:
        data = tomllib.load(fh)
    known = {f.name for f in fields(ConnectorConfig)} - {'path'}
    values = {k: v for k, v in data.items() if k in known}
    for name in ('connector_id', 'printer_name', 'printer_model', 'pairing_code', 'token',
                 'former_token', 'printer_ip', 'printer_serial', 'access_code',
                 'backend_url'):
        # A hand edit that wrote a number or a list where text belongs is no value.
        if name in values and not isinstance(values[name], str):
            del values[name]
    values['backend_url'] = _normalize_url(values.get('backend_url'))
    # Fail closed: only a real TOML boolean turns dev on. A hand-edited dev = "false" is a
    # string, and a truthy one, so anything that is not a boolean has to mean "not dev".
    values['dev'] = values.get('dev') is True
    for name in _PORT_FIELDS:
        values[name] = _port(values.get(name))
    return ConnectorConfig(path=path, **values)


def save_config(config, path=None):
    """Write the whole file atomically, mode 600, creating its directory if needed."""
    path = path or config.path or DEFAULT_CONFIG_PATH
    config.backend_url = _normalize_url(config.backend_url)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    # Write a temporary file and rename it over the old one, rather than truncating the live
    # file: a crash mid-write would otherwise lose the printer's IP, serial and access code,
    # which only a second `pair` run can restore. The temporary file is created 0600, so the access code is never world-readable.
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
    """Change only the token, and drop the former token once a new one is saved: it was
    kept only as proof until then. Everything else is read back and written out
    unchanged."""
    config = load_config(path)
    config.token = token or ""
    if token:
        config.former_token = ""
    save_config(config, path=path)
    return config


def wait_for_config(path=DEFAULT_CONFIG_PATH, *, sleep=time.sleep, clock=time.monotonic,
                    log=print, interval=5.0, log_every=60.0):
    """Block until the config file can be read, then return it.

    `run` may be started before `pair` has been run. Waiting beats exiting: whoever started
    it sees why it waits. The same goes for a file that is there but unreadable (a wrong
    owner) or unparseable (a half-finished hand edit, or a `pair` that died mid-write): wait
    and say why, because the fix is a person at the connector's computer either way. Logs once at
    the start and then once a minute, on the monotonic clock, so a connector's computer with
    no network time source behaves like any other."""
    started = clock()
    last_log = None
    while True:
        try:
            return load_config(path)
        except FileNotFoundError:
            reason = f"run `{FIRST_PAIR_COMMAND}` first"
        except UnicodeDecodeError:
            # Saved by an editor in another encoding (Notepad's "Unicode" is UTF-16).
            reason = ("cannot read it: it is not saved as UTF-8 text; save it as UTF-8, "
                      f"or run `{PAIR_COMMAND}` again")
        except (OSError, tomllib.TOMLDecodeError) as exc:
            reason = f"cannot read it: {exc}"
        now = clock()
        if last_log is None or now - last_log >= log_every:
            waited = int(now - started)
            log(f"waiting for {path} -- {reason} (waited {waited}s)")
            last_log = now
        sleep(interval)

