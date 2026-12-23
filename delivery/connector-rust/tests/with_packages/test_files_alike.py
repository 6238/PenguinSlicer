"""The files of a settings folder are written in the same bytes by both printer connectors, so a user
goes from either to the other and back. The files are held in `../fixtures/`, and one
test on each side holds its connector to them; the Rust one's are in `src/settings_writer.rs`.

It needs the Python connector's packages, so `scripts/harness.sh` runs it, and no suite of the Python
connector does: a key added there waits for nothing here.

`settings-written/` is each form of the settings file written back. `handed-on/` is one settings
folder that goes from the Rust connector to the Python one and back, each changing it.

When a key is added, write them again: with WRITE_ALIKE=1 in the environment run the Rust tests, then
these, then the Rust tests once more (the last of the three folders rests on the second), and read
what git shows as changed."""

import os
import shutil
from pathlib import Path

import pytest
from penguin_delivery_connector import config, last_connection, pairing

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures'
P1, P2, P3, P4 = (f'p000000000000000{n}' for n in (1, 2, 3, 4))


def files(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def hold(made, name):
    if os.environ.get('WRITE_ALIKE'):
        shutil.copytree(made, FIXTURES / name, dirs_exist_ok=True)
    assert files(made) == files(FIXTURES / name)


def test_each_form_of_the_settings_file_is_written_back_as_the_rust_connector_does(tmp_path):
    for file in (FIXTURES / 'settings').glob('*.toml'):
        try:
            settings = config.load_config(str(file))
        except ValueError:
            continue                            # neither connector reads it
        config.save_config(settings, path=str(tmp_path / file.name))
    hold(tmp_path, 'settings-written')


@pytest.fixture
def folder(tmp_path):
    """A copy of one state of the folder handed on, and its settings as read."""
    def copied(name):
        home = tmp_path / name
        shutil.copytree(FIXTURES / 'handed-on' / name, home)
        return home, config.load_config(str(home / 'config.toml'))
    return copied


def test_a_settings_folder_of_the_rust_connector_is_read_changed_and_written(folder):
    home, settings = folder('1-rust')
    assert [p.printer for p in settings.printers] == [P1, P2, '']
    assert (settings.printers[0].name, settings.printers[0].printer_mqtt_port) == ('Shop "1" é\\', 18883)
    assert settings.printers[1].unknown and settings.printers[1].printer_found_at == 1766500000.25
    assert settings.pairing == {'group': 'a-group', 'paired_at': '2026-12-01T00:00:00Z'}
    code = home / 'pairing-code.json'
    assert pairing.load_code(str(code)) == '7F3K9XQ2'

    writer = config.SettingsWriter(settings)
    writer.update(settings.printers[0], printer_ip='192.0.2.77', printer_found_by='discovered',
                  printer_found_at=1766500100.5)
    assert writer.forget(P2)
    writer.update(settings.printers[1], printer=P3)
    writer.set_token('made-up-token-2')
    assert writer.add(config.PrinterSettings(
        printer=P4, name='Lab', printer_ip='192.0.2.5', printer_serial='S4',
        access_code='12345678', printer_model='P1S'), token='made-up-token-2')
    pairing.save_code(str(code), 'Q2XK9F37')
    assert last_connection.moved(str(home), P3)
    path = last_connection.path_in(str(home), P3)
    assert last_connection.save_dict(
        path, last_connection.refreshed(last_connection.load(path), at=1766500060.5))
    hold(home, 'handed-on/2-python')


def test_what_comes_back_from_the_rust_connector_has_lost_nothing(folder):
    _home, sent = folder('2-python')
    home, settings = folder('3-rust')
    sent.printers[2].access_code = '87654321'
    sent.token = ''
    assert settings.to_dict() == sent.to_dict()
    kept = last_connection.load(last_connection.path_in(str(home), P3))
    assert (kept['at'], kept['prefix'], kept['router_mac']) == (1766500120.0, 24, '02:00:00:00:00:01')
    assert pairing.load_code(str(home / 'pairing-code.json')) is None
