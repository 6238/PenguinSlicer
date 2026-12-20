"""The settings file as a list of printers, and its one writer (the several printers design,
"The printer connector's own computer", and rule 10 of "Adding and removing across a
restart").

Each `[[printers]]` table holds one printer the connector keeps; a home of before (flat
`printer_*` fields) is read as one entry with no id and written in the new form at the first
write. While `run` runs, one writer owns the list: an addition, a `forget`, a followed address,
a change of access code, a new token or pairing are each made by it, under one lock, and the
file is written whole after each, so no write puts back a printer just forgotten or drops one
just added."""
import os
import threading
import tomllib

import pytest

from penguin_delivery_connector import config as cfg

P1, P2, P3 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f', 'p4d7a2c90e1f3b685'
EARLIER = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-11-21T16:04:52Z'}
NEW = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-12-18T09:12:04Z'}


def entry(printer, serial, *, pairing=EARLIER['paired_at'], **more):
    return cfg.PrinterSettings(printer=printer, pairing=pairing, name=f'Printer {serial[-2:]}',
                               printer_ip='192.168.1.41', printer_serial=serial,
                               access_code='87654321', **more)


def settings(tmp_path, *printers, token='tok-1', pairing=EARLIER):
    return cfg.ConnectorConfig(backend_url='https://penguinslicer.example', token=token,
                               connector_id='d3f8a61c09b27e450', pairing=dict(pairing),
                               printers=list(printers),
                               path=os.path.join(str(tmp_path), 'config.toml'))


def read(path):
    with open(path, 'rb') as fh:
        return tomllib.load(fh)


def test_every_field_of_every_printer_survives_a_round_trip(tmp_path):
    second = entry(P2, '01S00C00000002', unknown=True, printer_model='P1S',
                   printer_found_by='searched', printer_found_at=1797586200.0,
                   printer_mqtt_port=18883, printer_ftps_port=1990)
    written = settings(tmp_path, entry(P1, '0938AB000000001', printer_model='H2S'), second)
    cfg.save_config(written)
    back = cfg.load_config(written.path)
    assert back.pairing == EARLIER and back.token == 'tok-1'
    assert back.connector_id == 'd3f8a61c09b27e450'
    assert [vars(p) for p in back.printers] == [vars(p) for p in written.printers]
    assert os.stat(written.path).st_mode & 0o777 == 0o600


def test_the_file_holds_the_designs_keys_and_no_former_token(tmp_path):
    written = settings(tmp_path, entry(P1, '0938AB000000001'))
    written.pairing_code = '7K3MQ9XW'
    cfg.save_config(written)
    data = read(written.path)
    assert set(data) == {'backend_url', 'connector_id', 'token', 'pairing', 'printers'}
    assert set(data['pairing']) == {'group', 'paired_at'}
    assert set(data['printers'][0]) == {'printer', 'pairing', 'unknown', 'name', 'printer_ip',
                                        'printer_serial', 'access_code', 'printer_model'}


def test_a_home_of_before_is_read_as_one_printer_and_written_anew(tmp_path):
    path = tmp_path / 'config.toml'
    path.write_text('backend_url = "https://penguinslicer.example"\n'
                    'connector_id = "d3f8a61c09b27e450"\nprinter_ip = "192.168.1.41"\n'
                    'printer_serial = "0938AB000000001"\naccess_code = "87654321"\n'
                    'printer_name = "Shop H2S"\nprinter_model = "H2S"\ntoken = "tok-1"\n'
                    'former_token = "old"\nprinter_found_by = "searched"\n'
                    'printer_found_at = 1797586200.0\nprinter_mqtt_port = 18883\n')
    before = cfg.load_config(str(path))
    assert len(before.printers) == 1
    only = before.printers[0]
    assert (only.printer, only.pairing, only.unknown) == ('', '', False)
    assert (only.printer_ip, only.printer_serial, only.access_code, only.name,
            only.printer_model, only.printer_found_by, only.printer_mqtt_port) == (
        '192.168.1.41', '0938AB000000001', '87654321', 'Shop H2S', 'H2S', 'searched', 18883)
    assert before.pairing is None and before.token == 'tok-1'
    cfg.save_config(before)
    data = read(str(path))
    assert 'printer_ip' not in data and 'former_token' not in data
    assert data['printers'][0]['printer_serial'] == '0938AB000000001'


def test_a_home_with_no_printer_reads_an_empty_list(tmp_path):
    path = tmp_path / 'config.toml'
    path.write_text('backend_url = "https://penguinslicer.example"\n')
    assert cfg.load_config(str(path)).printers == []


def test_a_hand_edited_table_keeps_only_what_is_of_its_form(tmp_path):
    path = tmp_path / 'config.toml'
    path.write_text('[[printers]]\nprinter = "not-an-id"\nprinter_ip = 7\nunknown = "yes"\n'
                    'printer_mqtt_port = 70000\nprinter_found_by = "guessed"\n'
                    'printer_found_at = 3.0\n'
                    '[pairing]\ngroup = "g"\n')
    read_back = cfg.load_config(str(path))
    only = read_back.printers[0]
    assert (only.printer, only.printer_ip, only.unknown, only.printer_mqtt_port,
            only.printer_found_by, only.printer_found_at) == ('', '', False, 0, '', 0.0)
    assert read_back.pairing is None


def test_printers_written_as_one_table_are_refused_and_the_file_never_rewritten(tmp_path):
    """`[printers]` typed for `[[printers]]` is no list: read as no printer, the next write
    would drop every printer's values from the file (the stage 2 review's N1). It is refused as
    a file that cannot be parsed is, with a plain sentence naming no value, and `run` waits."""
    path = os.path.join(str(tmp_path), 'config.toml')
    text = ('backend_url = "https://penguinslicer.example"\nconnector_id = "d3f8a61c09b27e450"\n'
            'token = "tok-1"\n\n[printers]\nprinter = "p2179899153f1b1a3"\n'
            'printer_ip = "192.168.1.41"\nprinter_serial = "0938TESTPRINTR1"\n'
            'access_code = "87654321"\n')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    with pytest.raises(cfg.PrintersNotAList) as raised:
        cfg.load_config(path)
    said = str(raised.value)
    assert said == ('Its printers are written as one [printers] table. Each printer is its own '
                    '[[printers]] table, with two brackets on each side.')
    assert '0938TESTPRINTR1' not in said and '87654321' not in said
    logged, slept = [], []

    def sleep(_s):
        slept.append(1)
        if len(slept) == 2:
            raise KeyboardInterrupt      # the person stops it; the wait never ends by itself

    with pytest.raises(KeyboardInterrupt):
        cfg.wait_for_config(path, sleep=sleep, clock=lambda: 0.0, log=logged.append)
    assert logged == [f'waiting for {path} -- cannot read it: {said}']
    with open(path, encoding='utf-8') as fh:
        assert fh.read() == text


def test_the_shorthand_names_the_first_printer(tmp_path):
    config = cfg.ConnectorConfig(printer_ip='10.0.0.42', printer_serial='01P00A',
                                 access_code='12345678', printer_mqtt_port=18883)
    assert len(config.printers) == 1 and config.printers[0].printer_ip == '10.0.0.42'
    assert config.printer_ports() == {'mqtt': 18883}
    assert cfg.ConnectorConfig().printer_ip == '' and cfg.ConnectorConfig().printers == []
    with pytest.raises(TypeError):
        cfg.ConnectorConfig(printer_colour='red')
    assert '12345678' not in repr(config)


class _Recording:
    def __init__(self):
        self.written = []

    def __call__(self, config):
        self.written.append([vars(p).copy() for p in config.printers])


def test_an_addition_is_written_under_the_token_held_now():
    config = settings('/x')
    save = _Recording()
    writer = cfg.SettingsWriter(config, save=save)
    added = entry(P2, '01S00C00000002', pairing='')
    assert writer.add(added, token='tok-1') is True
    assert config.printers == [added] and added.pairing == EARLIER['paired_at']
    assert len(save.written) == 1


def test_an_addition_under_another_token_or_a_forgotten_id_is_never_written():
    config = settings('/x')
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.add(entry(P2, '01S00C00000002'), token='tok-0') is False
    writer.forget(P3)
    assert writer.add(entry(P3, '01S00C00000003'), token='tok-1') is False
    assert writer.add(entry('', '01S00C00000004'), token='tok-1') is False
    assert config.printers == []


def test_an_addition_replaces_an_unknown_printer_of_the_same_serial():
    unknown = entry(P1, '01S00C00000002', unknown=True)
    config = settings('/x', unknown)
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.add(entry(P2, '01s00c00000002'), token='tok-1') is True
    assert [p.printer for p in config.printers] == [P2]


def test_no_room_past_ten_printers():
    held = [entry(f'p{n:016x}', f'01S00C0000{n:04d}') for n in range(10)]
    config = settings('/x', *held)
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.add(entry(P2, '01S00C00009999'), token='tok-1') is False


def test_forget_removes_the_printer_and_a_later_update_does_not_put_it_back():
    held = entry(P1, '0938AB000000001')
    config = settings('/x', held)
    save = _Recording()
    writer = cfg.SettingsWriter(config, save=save)
    assert writer.forget(P1) is True
    assert writer.update(held, printer_ip='192.168.1.77') is False
    writer.save_entry(held)
    assert config.printers == [] and save.written == [[]]
    assert writer.forget(P1) is False


def test_a_followed_address_and_a_forget_from_two_threads_lose_nothing():
    """Rule 10's ordering: a followed IP address written while a `forget` is applied, and
    while an addition is written; neither write loses or restores a printer."""
    staying, going = entry(P1, '0938AB000000001'), entry(P2, '01S00C00000002')
    config = settings('/x', staying, going)
    seen = []
    gate = threading.Event()

    def save(c):
        seen.append(sorted(p.printer for p in c.printers))
        gate.wait(0.01)

    writer = cfg.SettingsWriter(config, save=save)
    threads = [threading.Thread(target=writer.forget, args=(P2,)),
               threading.Thread(target=writer.update, args=(staying,),
                                kwargs={'printer_ip': '192.168.1.77'}),
               threading.Thread(target=writer.update, args=(going,),
                                kwargs={'printer_ip': '192.168.1.78'}),
               threading.Thread(target=writer.add, args=(entry(P3, '01S00C00000003'),),
                                kwargs={'token': 'tok-1'})]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    gate.set()
    assert sorted(p.printer for p in config.printers) == [P1, P3]
    assert staying.printer_ip == '192.168.1.77'
    assert P2 not in seen[-1]


def test_pairing_again_keeps_the_printers_the_answer_names():
    a, b = entry(P1, '0938AB000000001'), entry(P2, '01S00C00000002')
    config = settings('/x', a, b)
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.paired('tok-2', NEW, kept=[P1, P2]) == []
    assert [(p.printer, p.pairing, p.unknown) for p in config.printers] == [
        (P1, NEW['paired_at'], False), (P2, NEW['paired_at'], False)]
    assert config.token == 'tok-2' and config.pairing == NEW


def test_pairing_again_with_the_earlier_pairing_removed_clears_its_printers():
    older_unknown = entry(P3, '01S00C00000003', pairing='2026-10-01T00:00:00Z', unknown=True)
    config = settings('/x', entry(P1, '0938AB000000001'), older_unknown)
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.paired('tok-2', NEW, kept=[], earlier_removed=True) == [P1]
    assert [p.printer for p in config.printers] == [P3]
    assert P1 in writer.forgotten


def test_pairing_again_with_no_record_of_the_earlier_keeps_its_printers_as_unknown():
    legacy = entry('', '0938AB000000009', pairing='')
    config = settings('/x', entry(P1, '0938AB000000001'), legacy)
    writer = cfg.SettingsWriter(config, save=_Recording())
    writer.paired('tok-2', NEW, kept=[])
    assert [(p.printer, p.unknown) for p in config.printers] == [(P1, True), ('', False)]


def test_an_answer_that_says_nothing_of_the_printers_keeps_them_all():
    config = settings('/x', entry(P1, '0938AB000000001'))
    writer = cfg.SettingsWriter(config, save=_Recording())
    writer.paired('tok-2', NEW, keep_all=True)
    assert [(p.printer, p.pairing, p.unknown) for p in config.printers] == [
        (P1, NEW['paired_at'], False)]


def test_the_removal_of_the_pairing_forgets_its_printers_and_the_token_only():
    of_now = entry(P1, '0938AB000000001')
    legacy = entry('', '0938AB000000009', pairing='')
    older = entry(P3, '01S00C00000003', pairing='2026-10-01T00:00:00Z', unknown=True)
    config = settings('/x', of_now, legacy, older)
    writer = cfg.SettingsWriter(config, save=_Recording())
    assert writer.removed(EARLIER['paired_at']) == [P1, '']
    assert config.printers == [older] and config.token == ''
    assert config.pairing == EARLIER


def test_a_write_that_fails_raises_and_keeps_the_change_in_memory():
    config = settings('/x', entry(P1, '0938AB000000001'))

    def refuse(_config):
        raise OSError('disk full')

    writer = cfg.SettingsWriter(config, save=refuse)
    with pytest.raises(OSError):
        writer.forget(P1)
    assert config.printers == [] and P1 in writer.forgotten
