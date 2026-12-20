"""The guard of tests/secret_guard.py, which fails any test whose relay hands its log a line
holding a secret, finds each kind of secret in each form a line could carry it. Each test
here plants one such line on purpose, checks that the guard found it, and clears the guard
so that the test itself passes."""

import pytest

from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.telling import Telling

from connector_fakes import FakeRelay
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


def test_an_access_code_handed_to_a_connector_in_an_addition_is_found(no_secret_in_a_line):
    from penguin_delivery_connector import additions
    from penguin_delivery_connector.config import SettingsWriter
    writer = SettingsWriter(ConnectorConfig(backend_url='https://relay.test'),
                            save=lambda config: None)
    taken = additions.Additions(writer=writer, check=None, executor=None,
                                note=lambda *a, **k: None, add_secret=lambda code: None,
                                on_added=None, token=lambda: 't', ports_allowed=False)
    taken.given({'id': 'c' + '2' * 16, 'printer': 'p' + '2' * 16, 'add': True,
                 'values': {'serial': '0938TESTPRINTR2', 'address': '192.168.1.52',
                            'access_code': '81726354'}})
    assert connector_said(no_secret_in_a_line, 'refused 81726354')


def test_a_download_address_is_found(no_secret_in_a_line, paired):
    job = paired.collected()
    download = paired.record(job)['download']
    assert planted(no_secret_in_a_line, paired, path=f'/printer/download/{job}/{download}')


@pytest.mark.parametrize('form', ['raw', 'hex'])
def test_a_secret_key_is_found(no_secret_in_a_line, paired, form):
    text = KEY.decode() if form == 'raw' else KEY.hex()
    assert planted(no_secret_in_a_line, paired, key=text)


def test_a_printers_access_code_is_found(no_secret_in_a_line, paired):
    ConnectorConfig(backend_url='https://relay.test', access_code='40917253')
    assert planted(no_secret_in_a_line, paired, detail='access code 40917253 refused')


@pytest.mark.parametrize('field, value', [('access_code', '58203917'),
                                          ('token', 'a-token-saved-later-0123')])
def test_a_secret_set_in_a_connectors_settings_after_their_creation_is_found(
        no_secret_in_a_line, paired, field, value):
    config = ConnectorConfig(backend_url='https://relay.test')
    setattr(config, field, value)
    assert planted(no_secret_in_a_line, paired, detail=f'refused {value}')


class LogFile:
    def __init__(self):
        self.lines = []

    def write(self, text):
        self.lines.append(text)


def a_telling(shown, log_file=None):
    return Telling(shown.append, log_file, None, lambda: 1796417467.0)


def connector_said(guard, text, config=None):
    """A line the connector writes to its screen, through the one object that says everything."""
    shown = []
    config = config or ConnectorConfig(backend_url='https://relay.test', token='signed-token-0123',
                                    access_code='40917253', pairing_code='B6MQDN77')
    a_telling(shown).say(text)
    assert [line[20:] for line in shown] == [text]      # the line still reaches the screen
    hits = guard.found()
    guard.reset()
    return hits


def test_a_secret_in_a_log_file_line_fails_the_test_that_wrote_it(no_secret_in_a_line):
    ConnectorConfig(backend_url='https://relay.test', token='signed-token-0123',
                    access_code='40917253')
    log_file = LogFile()
    a_telling([], log_file).note('relay_failed', 'refused signed-token-0123')
    assert log_file.lines == ['refused signed-token-0123']
    hits = no_secret_in_a_line.found()
    no_secret_in_a_line.reset()
    assert [secret for secret, _line in hits] == ['signed-token-0123']
    assert hits[0][1][0] == 'connector log file'


def test_the_pairing_code_in_a_log_file_line_is_not_a_finding(no_secret_in_a_line):
    """The log file holds every screen line, the pairing code's among them."""
    ConnectorConfig(backend_url='https://relay.test', pairing_code='B6MQDN77')
    a_telling([], LogFile()).say('pairing code: B6MQ-DN77')
    assert no_secret_in_a_line.found() == []


@pytest.mark.parametrize('secret', ['signed-token-0123', '40917253', 'key'])
def test_a_token_access_code_or_key_on_the_connectors_screen_is_found(
        no_secret_in_a_line, paired, secret):
    text = KEY.decode() if secret == 'key' else secret
    assert connector_said(no_secret_in_a_line, f'refused {text}')


@pytest.mark.parametrize('text', ['ask your team', 'a Mentor', 'STUDENTS',
                                  f'Start the {OLD_CONNECTOR_KEY}.',
                                  'the computer beside the printer'])
def test_an_old_word_on_the_screen_fails_the_test_that_wrote_it(no_secret_in_a_line, text):
    shown = []
    a_telling(shown).say(f'{text} to pair it')
    assert no_secret_in_a_line.old_words() == shown
    assert shown[0].endswith(f' {text} to pair it')
    no_secret_in_a_line.reset()


def test_an_old_word_only_in_the_log_file_is_not_a_screen_finding(no_secret_in_a_line):
    a_telling([], LogFile()).note('relay_failed', 'ask your team')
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
    shown = []
    a_telling(shown).say('The printer connector is running for PenguinSlicer at '
                         'https://print.example:8443, with the printer Shop H2S.')
    assert no_secret_in_a_line.screen_faults() == []


def test_the_pairing_code_on_the_connectors_screen_is_not_a_finding(no_secret_in_a_line):
    """The screen shows the code on purpose, for the administrator to type it."""
    assert connector_said(no_secret_in_a_line, 'Pairing code: B6MQ-DN77') == []


def report_kept(guard, text, *, homes=('/home/alex-the-user',),
                folders=('/tmp/connector-downloads',)):
    """A report a connector's telemetry keeps, put past its cleaning on purpose."""
    from penguin_delivery_connector import telemetry as tm
    config = ConnectorConfig(backend_url='https://relay.test', token='signed-token-0123',
                          access_code='40917253', pairing_code='B6MQDN77')
    telemetry = tm.Telemetry(FakeRelay(token=config.token), config,
                             clock=lambda: 0.0, wall=lambda: 0.0, boot='00000001',
                             platform={}, homes=homes, folders=folders)
    telemetry._keep({'n': 1, 'at': 'x', 'event': 'error', 'level': 'error',
                     'fields': {'message': text}})
    hits = guard.found()
    guard.reset()
    return hits


@pytest.mark.parametrize('text', ['signed-token-0123', '40917253', 'B6MQ-DN77', 'b6mqdn77',
                                  '/home/alex-the-user/config.toml',
                                  '/tmp/connector-downloads/x.part'])
def test_a_secret_a_pairing_code_or_a_folder_in_a_connectors_report_is_found(
        no_secret_in_a_line, text):
    assert report_kept(no_secret_in_a_line, f'failed: {text}')


def test_a_files_contents_in_a_connectors_report_is_found(no_secret_in_a_line):
    import secret_guard
    no_secret_in_a_line.note_contents(b'G1 X10 Y10 ; a sliced file')
    assert report_kept(no_secret_in_a_line, 'G1 X10 Y10 ; a sliced file')
    assert secret_guard.CONNECTOR_REPORT == 'connector report'


@pytest.mark.parametrize('payload', [b'{"system": {"access_code": "40917253"}}',
                                     b'\xff garbled 40917253'])
def test_the_access_code_in_a_printer_message_offered_to_send_is_found(
        no_secret_in_a_line, payload):
    """A store that knows no access code to replace (planted: the connector's own store is
    given it) offers the message whole; the guard finds the code in its object and in its
    raw bytes."""
    from penguin_delivery_connector.printer_messages import PrinterMessages
    ConnectorConfig(backend_url='https://relay.test', access_code='40917253')
    store = PrinterMessages(access_code='')
    store.told(True)
    store.arrived(payload, 1_765_000_000.0)
    assert len(store.waiting(1 << 20)) == 1
    hits = no_secret_in_a_line.found()
    no_secret_in_a_line.reset()
    assert [secret for secret, _line in hits] == ['40917253']


def test_a_printer_message_with_its_access_code_replaced_is_not_found(no_secret_in_a_line):
    from penguin_delivery_connector.printer_messages import PrinterMessages
    ConnectorConfig(backend_url='https://relay.test', access_code='40917253')
    store = PrinterMessages(access_code='40917253')
    store.told(True)
    store.arrived(b'\xff garbled 40917253', 1_765_000_000.0)
    assert len(store.waiting(1 << 20)) == 1
    assert no_secret_in_a_line.found() == []


def test_a_report_without_a_secret_is_not_found(no_secret_in_a_line):
    assert report_kept(no_secret_in_a_line, 'disk full writing <home>/config.toml') == []


def test_a_line_without_a_secret_is_not_found(no_secret_in_a_line, paired):
    paired.files.add(sliced_file())
    paired.relay.send(ALEX, sliced_file())
    assert planted(no_secret_in_a_line, paired, note='nothing secret here') == []
