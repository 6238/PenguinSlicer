"""The guard of tests/secret_guard.py, which fails any test whose relay hands its log a line
holding a secret, finds each kind of secret in each form a line could carry it. Each test
here plants one such line on purpose, checks that the guard found it, and clears the guard
so that the test itself passes."""

import pytest

from penguin_delivery_daemon.config import DaemonConfig
from penguin_delivery_daemon.run_loop import RunLoop

from daemon_fakes import FakePrinter, FakeRelay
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
    assert bench.relay.pair(ALEX, 'QQQQ-RRRR').status == 404
    assert planted(no_secret_in_a_line, bench, typed='QQQQRRRR')


def test_a_download_address_is_found(no_secret_in_a_line, paired):
    job = paired.collected()
    download = paired.record(job)['download']
    assert planted(no_secret_in_a_line, paired, path=f'/printer/download/{job}/{download}')


@pytest.mark.parametrize('form', ['raw', 'hex'])
def test_a_secret_key_is_found(no_secret_in_a_line, paired, form):
    text = KEY.decode() if form == 'raw' else KEY.hex()
    assert planted(no_secret_in_a_line, paired, key=text)


def test_a_printers_access_code_is_found(no_secret_in_a_line, paired):
    DaemonConfig(backend_url='https://relay.test', access_code='40917253')
    assert planted(no_secret_in_a_line, paired, detail='access code 40917253 refused')


@pytest.mark.parametrize('field, value', [('access_code', '58203917'),
                                          ('token', 'a-token-saved-later-0123')])
def test_a_secret_set_in_a_daemons_settings_after_their_creation_is_found(
        no_secret_in_a_line, paired, field, value):
    config = DaemonConfig(backend_url='https://relay.test')
    setattr(config, field, value)
    assert planted(no_secret_in_a_line, paired, detail=f'refused {value}')


def daemon_said(guard, text, config=None):
    """A line the daemon's run loop writes to its screen, through the `log` it was given."""
    shown = []
    config = config or DaemonConfig(backend_url='https://relay.test', token='signed-token-0123',
                                    access_code='40917253', pairing_code='B6MQDN77')
    loop = RunLoop(config, FakeRelay(token=config.token), FakePrinter(), log=shown.append)
    loop.log(text)
    assert shown == [text]                 # the line still reaches the screen
    hits = guard.found()
    guard.reset()
    return hits


@pytest.mark.parametrize('secret', ['signed-token-0123', '40917253', 'key'])
def test_a_token_access_code_or_key_on_the_daemons_screen_is_found(
        no_secret_in_a_line, paired, secret):
    text = KEY.decode() if secret == 'key' else secret
    assert daemon_said(no_secret_in_a_line, f'refused {text}')


def test_the_pairing_code_on_the_daemons_screen_is_not_a_finding(no_secret_in_a_line):
    """The screen shows the code on purpose, for the administrator to type it."""
    assert daemon_said(no_secret_in_a_line, 'Pairing code: B6MQ-DN77') == []


def test_a_line_without_a_secret_is_not_found(no_secret_in_a_line, paired):
    paired.files.add(sliced_file())
    paired.relay.send(ALEX, sliced_file())
    assert planted(no_secret_in_a_line, paired, note='nothing secret here') == []
