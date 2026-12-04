"""Phase 5's item 11 on the connector's side: a sync answered with a new token (the relay's
secret key was replaced, and this connector's token was signed with the previous key) has the
token saved to the settings file and used from then on. A token that cannot be saved is not
used, so that the connector never runs on a token its next start would not have; the relay
hands it again at the next sync."""

import pytest

from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop

from connector_fakes import FakeClock, FakePrinter
from test_connector_relay_client import FakeResponse, FakeSession
from test_connector_rhythms import HoldingRelay


class RenewingRelay(HoldingRelay):
    """A relay whose sync answers carry `token` while the connector still sends the old one."""

    def __init__(self):
        super().__init__(token='old-token')
        self.sent_tokens = []

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        self.sent_tokens.append(self.token)
        answer = super().sync_answer(snapshot, job_progress, hold=hold)
        if self.token == 'old-token':
            answer['token'] = 'new-token'
        return answer


def make_loop(tmp_path, relay, save_token):
    clock = FakeClock()
    config = ConnectorConfig(backend_url='https://relay.test', token='old-token',
                          path=str(tmp_path / 'config.toml'))
    logged = []
    loop = RunLoop(config, relay, FakePrinter(), clock=clock, sleep=clock.sleep,
                   log=lambda *a: logged.append(' '.join(str(x) for x in a)),
                   executor=InlineExecutor(), download_dir=str(tmp_path),
                   rand=lambda: 0.0, save_token=save_token)
    return loop, clock, logged


def test_a_new_token_in_a_syncs_answer_is_saved_and_used_from_then_on(tmp_path):
    relay = RenewingRelay()
    saved = []
    loop, clock, logged = make_loop(tmp_path, relay, lambda token, path: saved.append(token))
    loop.tick()
    assert saved == ['new-token']
    assert loop.config.token == 'new-token' and relay.token == 'new-token'
    clock.advance(5)
    loop.tick()
    assert relay.sent_tokens == ['old-token', 'new-token']
    assert saved == ['new-token']                  # saved once
    assert [line for line in logged if 'new token' in line] == [
        "PenguinSlicer's secret key was replaced: saved the new token it gave this connector"]
    assert not any('new-token' in line or 'old-token' in line for line in logged)


def test_a_new_token_that_cannot_be_saved_is_not_used_and_is_taken_at_the_next_sync(tmp_path):
    relay = RenewingRelay()
    attempts = []

    def save_token(token, path):
        attempts.append(token)
        if len(attempts) == 1:
            raise OSError('No space left on device')

    loop, clock, logged = make_loop(tmp_path, relay, save_token)
    loop.tick()
    assert loop.config.token == 'old-token' and relay.token == 'old-token'
    assert any('could not save the new token' in line for line in logged)
    clock.advance(5)
    loop.tick()                                    # the relay hands it again
    assert attempts == ['new-token', 'new-token']
    assert relay.token == 'new-token'


class PairedAgainMeanwhileRelay(HoldingRelay):
    """A relay whose one sync, sent with the old pairing's token, is answered with a new
    token after the user paired the printer again: between the send and the answer, the
    connector's token became the new pairing's (which may belong to another group)."""

    def __init__(self):
        super().__init__(token='old-token')

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        answer = super().sync_answer(snapshot, job_progress, hold=hold)
        self.token = 'new-pairing-token'
        answer['token'] = 'renewed-old-token'
        return answer


def test_a_token_the_user_replaced_by_pairing_again_meanwhile_is_kept(tmp_path):
    relay = PairedAgainMeanwhileRelay()
    saved = []
    loop, _clock, logged = make_loop(tmp_path, relay, lambda token, path: saved.append(token))
    loop.tick()
    assert saved == []
    assert relay.token == 'new-pairing-token'
    assert not any('new token' in line for line in logged)


def test_a_settings_file_that_no_longer_parses_leaves_the_old_token_in_use(tmp_path):
    relay = RenewingRelay()

    def save_token(token, path):
        raise ValueError('Invalid value (at line 3, column 9)')   # tomllib.TOMLDecodeError

    loop, _clock, logged = make_loop(tmp_path, relay, save_token)
    loop.tick()
    assert loop.config.token == 'old-token' and relay.token == 'old-token'
    assert any('could not save the new token' in line for line in logged)


def test_a_token_that_is_not_a_string_is_ignored(tmp_path):
    relay = HoldingRelay(token='old-token')
    relay.answers = [{'token': 17}, {'token': ''}]
    saved = []
    loop, clock, _logged = make_loop(tmp_path, relay, lambda token, path: saved.append(token))
    loop.tick()
    clock.advance(5)
    loop.tick()
    assert saved == [] and relay.token == 'old-token'


def test_the_client_hands_the_answers_token_on():
    session = FakeSession(FakeResponse(200, {'job': None, 'holds': True, 'stopping': False,
                                             'token': 'new-token'}))
    client = RelayClient('https://relay.test', token='old-token', session=session)
    assert client.sync_answer({'state': 'idle'})['token'] == 'new-token'
    # The client itself does not switch: the run loop does, once the token is saved.
    assert client.token == 'old-token'


@pytest.mark.parametrize('value', [None, 17, '', ['x']])
def test_the_client_reads_no_token_from_an_answer_without_a_string(value):
    body = {'job': None, 'holds': True, 'stopping': False}
    if value is not None:
        body['token'] = value
    session = FakeSession(FakeResponse(200, body))
    client = RelayClient('https://relay.test', token='old-token', session=session)
    assert client.sync_answer({'state': 'idle'})['token'] is None
