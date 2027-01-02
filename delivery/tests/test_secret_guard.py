"""The guard of tests/secret_guard.py, which fails any test whose relay hands its log a line
holding a secret, finds each kind of secret in each form a line could carry it. Each test
here plants one such line on purpose, checks that the guard found it, and clears the guard
so that the test itself passes."""

import base64

import pytest

import settings_folder
from records_before_the_rename import OLD_CONNECTOR_KEY  # the connector's old name, spelled once
from service_fakes import ALEX, KEY, Bench, sliced_file


def planted(guard, bench, **fields):
    bench.relay.log('planted', **fields)
    hits = guard.found()
    guard.reset()
    return hits


@pytest.fixture
def paired():
    return Bench().paired()


def test_the_guard_sees_every_line_of_a_whole_delivery(no_secret_in_a_line, paired):
    paired.printing()
    assert len(no_secret_in_a_line.lines) == len(paired.log)
    assert no_secret_in_a_line.found() == []


def test_a_token_in_a_line_is_found(no_secret_in_a_line, paired):
    assert planted(no_secret_in_a_line, paired, note=f'Bearer {paired.token}')


@pytest.mark.parametrize('form', ['B6MQDN77', 'B6MQ-DN77', 'b6mq dn77', 'b6mqdn77'])
def test_a_pairing_code_in_any_of_its_forms_is_found(no_secret_in_a_line, paired, form):
    assert planted(no_secret_in_a_line, paired, typed=form)


def test_a_code_typed_wrong_is_a_secret_too(no_secret_in_a_line):
    bench = Bench()
    assert bench.relay.pair_connector(ALEX, 'QQQQ-RRRR', 'Shop').status == 404
    assert planted(no_secret_in_a_line, bench, typed='QQQQRRRR')


def test_an_access_code_typed_in_an_addition_is_found(no_secret_in_a_line, paired):
    values = {'serial': '0938TESTPRINTR2', 'address': '192.168.1.52', 'access_code': '73915820'}
    paired.relay.add_printer(ALEX, paired.connector_record()['connector'], 'Garage H2S',
                             values, 'c' + '1' * 16)
    assert planted(no_secret_in_a_line, paired, detail='refused 73915820')


def test_a_download_address_is_found(no_secret_in_a_line, paired):
    job = paired.collected()
    download = paired.record(job)['download']
    assert planted(no_secret_in_a_line, paired, path=f'/printer/download/{job}/{download}')


@pytest.mark.parametrize('form', ['raw', 'hex'])
def test_a_secret_key_is_found(no_secret_in_a_line, paired, form):
    text = KEY.decode() if form == 'raw' else KEY.hex()
    assert planted(no_secret_in_a_line, paired, key=text)


def a_settings_folder(tmp_path):
    """A connector's settings, with a token and a printer's access code, and its pairing code."""
    path = tmp_path / 'config.toml'
    settings_folder.save(settings_folder.Settings(
        token='signed-token-0123',
        printers=[settings_folder.Printer(access_code='40917253')]), path)
    settings_folder.save_code(tmp_path / 'pairing-code.json', 'B6MQDN77')
    return path


@pytest.mark.parametrize('secret', ['signed-token-0123', '40917253'])
@pytest.mark.parametrize('how', ['written', 'read'])
def test_a_secret_of_a_connectors_settings_is_found(no_secret_in_a_line, tmp_path, how, secret):
    path = a_settings_folder(tmp_path)
    if how == 'read':                            # as after a connector wrote it
        no_secret_in_a_line.reset()
        settings_folder.load(path)
    assert planted(no_secret_in_a_line, Bench(), detail=f'refused {secret}')


def connector_said(guard, text):
    """A line the connector writes to its screen, and so to its log file."""
    guard.note_screen(text)
    guard.note_log_file(text)
    hits = guard.found()
    guard.reset()
    return hits


def test_a_secret_in_a_log_file_line_is_found(no_secret_in_a_line, tmp_path):
    a_settings_folder(tmp_path)
    no_secret_in_a_line.note_log_file('refused signed-token-0123')
    hits = no_secret_in_a_line.found()
    no_secret_in_a_line.reset()
    assert [(secret, line[0]) for secret, line in hits] == [
        ('signed-token-0123', 'connector log file')]


@pytest.mark.parametrize('secret', ['signed-token-0123', '40917253', 'key'])
def test_a_token_access_code_or_key_on_the_connectors_screen_is_found(
        no_secret_in_a_line, paired, tmp_path, secret):
    a_settings_folder(tmp_path)
    text = KEY.decode() if secret == 'key' else secret
    assert connector_said(no_secret_in_a_line, f'refused {text}')


@pytest.mark.parametrize('text', ['ask your team', 'a Mentor', 'STUDENTS',
                                  f'Start the {OLD_CONNECTOR_KEY}.',
                                  'the computer beside the printer'])
def test_an_old_word_on_the_screen_fails_the_test_that_wrote_it(no_secret_in_a_line, text):
    no_secret_in_a_line.note_screen(f'{text} to pair it')
    assert no_secret_in_a_line.old_words() == [f'{text} to pair it']
    no_secret_in_a_line.reset()


def test_an_old_word_only_in_the_log_file_is_not_a_screen_finding(no_secret_in_a_line):
    no_secret_in_a_line.note_log_file('ask your team')
    assert no_secret_in_a_line.old_words() == []


@pytest.mark.parametrize('text, fault', [
    ('a print arrived', 'does not begin with a date and a time'),
    ('2026-12-04 20:51:07 asked /printer/connector/sync', 'holds a route'),
    ('2026-12-04 20:51:07 job j8f3a2c1 ended', "holds a delivery job's id"),
    ('2026-12-04 20:51:07 sent part-j8f3a2c1.gcode.3mf', "holds a delivery job's id"),
    ('2026-12-04 20:51:07 sent part.gcode.3mf', "holds a file's name"),
    ('2026-12-04 20:51:07 sent the file part.gcode', "holds a file's name"),
])
def test_a_screen_line_out_of_its_rules_is_found(no_secret_in_a_line, text, fault):
    """The scans of the screen's lines over the whole suite (secret_guard.screen_faults)."""
    no_secret_in_a_line.note_screen(text)
    assert no_secret_in_a_line.screen_faults() == [(text, fault)]
    no_secret_in_a_line.reset()


def test_a_screen_line_within_its_rules_is_no_finding(no_secret_in_a_line):
    no_secret_in_a_line.note_screen(
        '2026-12-04 20:51:07 The printer connector is running for PenguinSlicer at '
        'https://print.example:8443, with the printer Shop H2S.')
    assert no_secret_in_a_line.screen_faults() == []


def test_the_pairing_code_on_the_connectors_screen_is_not_a_finding(
        no_secret_in_a_line, tmp_path):
    """The screen shows the code on purpose, for the administrator to type it, and the log
    file holds every screen line."""
    a_settings_folder(tmp_path)
    assert connector_said(no_secret_in_a_line, 'Pairing code: B6MQ-DN77') == []


def report_sent(guard, text):
    """A report a connector sends, whose home is a user's folder."""
    guard.note_report({'n': 1, 'event': 'error', 'level': 'error', 'fields': {'message': text}},
                      ('/home/alex-the-user',))
    hits = guard.found()
    guard.reset()
    return hits


@pytest.mark.parametrize('text', ['signed-token-0123', '40917253', 'B6MQ-DN77', 'b6mqdn77',
                                  '/home/alex-the-user/config.toml'])
def test_a_secret_a_pairing_code_or_a_folder_in_a_connectors_report_is_found(
        no_secret_in_a_line, tmp_path, text):
    a_settings_folder(tmp_path)
    assert report_sent(no_secret_in_a_line, f'failed: {text}')


def test_a_files_contents_in_a_connectors_report_is_found(no_secret_in_a_line):
    no_secret_in_a_line.note_contents(b'G1 X10 Y10 ; a sliced file')
    assert report_sent(no_secret_in_a_line, 'G1 X10 Y10 ; a sliced file')


@pytest.mark.parametrize('raw', [b'{"system": {"access_code": "40917253"}}',
                                 b'\xff garbled 40917253'])
def test_the_access_code_in_a_printer_message_a_connector_sends_is_found(
        no_secret_in_a_line, tmp_path, raw):
    """In the message's object or in its raw bytes."""
    a_settings_folder(tmp_path)
    no_secret_in_a_line.note_printer_message({'raw_base64': base64.b64encode(raw).decode()})
    hits = no_secret_in_a_line.found()
    no_secret_in_a_line.reset()
    assert [secret for secret, _line in hits] == ['40917253']


def test_a_report_without_a_secret_is_not_found(no_secret_in_a_line):
    assert report_sent(no_secret_in_a_line, 'disk full writing <home>/config.toml') == []


def test_a_line_without_a_secret_is_not_found(no_secret_in_a_line, paired):
    paired.files.add(sliced_file())
    paired.relay.send(ALEX, sliced_file())
    assert planted(no_secret_in_a_line, paired, note='nothing secret here') == []
