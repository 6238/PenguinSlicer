"""The files of a printer connector's settings folder, as the joined tests write them for a
connector to start from and read what it left: the settings file, the pairing code's file and
the note of a start. The connector's own reading and writing of them is held byte by byte in
its own tests (connector-rust/tests/fixtures/settings/)."""

import dataclasses
import json
import os
import tomllib

from secret_guard import GUARD

#: What a note of a start says of its command: whether it went is not known, and it went.
SENDING, SENT = 'sending', 'sent'


@dataclasses.dataclass
class Printer:
    """One printer of the settings file."""

    printer: str = ''
    pairing: str = ''
    unknown: bool = False
    name: str = ''
    printer_ip: str = ''
    printer_serial: str = ''
    access_code: str = ''
    printer_model: str = ''


@dataclasses.dataclass
class Settings:
    """`config.toml`. `pairing` is `{"group", "paired_at"}`, or None before the first."""

    backend_url: str = ''
    connector_id: str = ''
    token: str = ''
    pairing: dict | None = None
    printers: list = dataclasses.field(default_factory=list)


def save(settings, path):
    lines = [f'{name} = {json.dumps(getattr(settings, name))}'
             for name in ('backend_url', 'connector_id', 'token')]
    tables = [('[pairing]', settings.pairing)] if settings.pairing else []
    tables += [('[[printers]]', dataclasses.asdict(printer)) for printer in settings.printers]
    for heading, table in tables:
        lines += ['', heading, *(f'{name} = {json.dumps(value)}' for name, value in table.items())]
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('\n'.join(lines) + '\n')
    _note_secrets(settings)


def load(path):
    with open(path, 'rb') as handle:
        data = tomllib.load(handle)
    fields = {field.name for field in dataclasses.fields(Printer)}
    settings = Settings(
        **{name: data.get(name, '') for name in ('backend_url', 'connector_id', 'token')},
        pairing=data.get('pairing'),
        printers=[Printer(**{name: value for name, value in table.items() if name in fields})
                  for table in data.get('printers', ())])
    _note_secrets(settings)
    return settings


def _note_secrets(settings):
    GUARD.note_secret(settings.token or None)
    for printer in settings.printers:
        GUARD.note_secret(printer.access_code or None)


def save_code(path, code):
    """The code `pair` was given, or made, kept until its token is collected."""
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump({'format': 1, 'code': code}, handle)
    GUARD.note_code(code)


def load_code(path):
    """The pairing code kept, or None."""
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)['code']
    except FileNotFoundError:
        return None


def save_note(path, *, job_id, remote_name, printer, phase):
    """The note of a start, as an earlier process of the connector left it."""
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump({'version': 1, 'job_id': job_id, 'remote_name': remote_name,
                   'printer': printer, 'phase': phase, 'written_at': '2026-11-28T18:00:00Z'},
                  handle)


def load_note(path):
    """The note of a start as it is on the disk, or None."""
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except FileNotFoundError:
        return None
