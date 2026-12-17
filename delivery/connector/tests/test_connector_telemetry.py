"""Connector telemetry, the connector's half (README-details.md, "Connector telemetry"), on fake
clocks and a fake relay: each situation of the table notes its report, no report holds a
secret or a path of the connector's computer, and the reports go to the relay within their
limits."""

import json
import os
import socket
import ssl
from datetime import datetime, timezone

import pytest

from penguin_delivery_connector import USER_AGENT
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector import telling as tl
from penguin_delivery_connector.relay_client import (ChallengeDetected, RelayClient, RelayError,
                                                  RelayUnreachable, Removed, Unpaired)

import connector_fakes
from connector_fakes import (FakeBambuPrinter, FakeClock, FakeMqtt, FakePrinter, FakeRelay,
                          IDLE, JOB, SUFFIXED, running)

FIXTURES = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'relay',
                                         'tests', 'fixtures', 'telemetry'))
ACCESS_CODE = '40917253'
TOKEN = 'eyJkYWVtb24iOiJkM2Y4YTYxYzA5YjI3ZTQ1MCJ9.signed-token'
CODE = 'B6MQDN77'
CONNECTOR = 'd3f8a61c09b27e450'
#: 2026-11-28T18:02:00Z, the wall clock of these tests' connector.
WALL = datetime(2026, 11, 28, 18, 2, tzinfo=timezone.utc).timestamp()


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding='utf-8') as handle:
        return json.load(handle)


class Wall:
    """The connector's wall clock: the monotonic fake clock plus an offset that a test moves
    alone to show the computer having slept."""

    def __init__(self, clock):
        self.clock = clock
        self.offset = WALL - clock()

    def __call__(self):
        return self.clock() + self.offset


class Connector:
    """One connector's settings, fake relay, clocks and telemetry, in a home under tmp_path."""

    def __init__(self, tmp_path, *, token=TOKEN, pairing_code=''):
        self.home = str(tmp_path / 'home')
        os.makedirs(self.home, exist_ok=True)
        self.config = cfg.ConnectorConfig(backend_url='https://relay.test', connector_id=CONNECTOR,
                                       printer_ip='192.168.1.40', printer_serial='01P00A',
                                       access_code=ACCESS_CODE, token=token,
                                       pairing_code=pairing_code, printer_name='Shop H2S',
                                       printer_model='H2S',
                                       path=os.path.join(self.home, 'config.toml'))
        cfg.save_config(self.config, path=self.config.path)
        self.relay = FakeRelay(token=token or None)
        self.clock = FakeClock()
        self.wall = Wall(self.clock)
        self.downloads = str(tmp_path / 'home' / 'downloads')
        os.makedirs(self.downloads, exist_ok=True)
        self.telemetry = tm.Telemetry(
            self.relay, self.config, clock=self.clock, wall=self.wall,
            rand=lambda: 0.0, boot='b71c0e2a',
            platform={'os': 'Linux', 'os_version': '6.8.0', 'machine': 'x86_64',
                      'runtime': 'CPython 3.11.9'},
            homes=(self.home, '/home/alex'), folders=(self.downloads,))
        self.screen = []
        #: What the connector says: its screen here, no log file, and its telemetry.
        self.telling = tl.Telling(self.screen.append, None, self.telemetry, self.wall)

    def events(self):
        """The events of the first set noted, without the notes of the log file's lines."""
        return [r['event'] for r in self.telemetry.pending() if r['event'] != tm.NOTE]

    def reports(self, event):
        """The fields of every report of `event` the connector noted: those it sent, then those
        it holds unsent."""
        sent = {r['n']: r for body, _token in self.relay.telemetry_bodies
                for r in body['reports']}
        held = {r['n']: r for r in self.telemetry.pending()}
        every = [report for _n, report in sorted({**sent, **held}.items())]
        return [r['fields'] for r in every if r['event'] == event]

    def loop(self, printer=None, **kwargs):
        kwargs.setdefault('executor', rl.InlineExecutor())
        return rl.RunLoop(self.config, self.relay, printer or FakePrinter(),
                          clock=self.clock, sleep=self.clock.sleep,
                          log=lambda *a: self.screen.append(' '.join(map(str, a))),
                          download_dir=self.downloads, rand=lambda: 0.0,
                          telemetry=self.telemetry, **kwargs)

    def link(self):
        """A PrinterLink on the fake library, its connection's steps played by FakeMqtt."""
        mqtt = FakeMqtt()

        def factory(ip, access_code, serial):
            printer = FakeBambuPrinter(ip, access_code, serial)
            printer.mqtt_client = mqtt
            printer.report = dict(connector_fakes.H2S['idle'])
            return printer

        link = pr.PrinterLink('192.168.1.40', '01P00A', ACCESS_CODE,
                              printer_factory=factory, clock=self.clock)
        link.on_connection = tm.PrinterWatch(self.telling, self.clock,
                                             address='192.168.1.40', found_by='discovered')
        link.connect()
        return link, mqtt


@pytest.fixture
def connector(tmp_path):
    return Connector(tmp_path)


# -- the table -----------------------------------------------------------------------------

def test_the_connectors_table_is_the_fixture_files_table():
    examples = fixture('events.json')['reports']
    assert list(tm.EVENTS) == [r['event'] for r in examples]
    for example in examples:
        level, before_pairing, fields = tm.EVENTS[example['event']]
        assert level == example['level'], example['event']
        assert before_pairing is example['before_pairing'], example['event']
        assert list(fields) == list(example['fields']), example['event']


def test_a_report_carries_exactly_its_events_fields_and_its_level(connector):
    connector.telemetry.note('computer_slept', slept_s=40, home='/Users/alex', extra=1)
    connector.telemetry.note('no_such_event', anything=1)
    [report] = connector.telemetry.pending()
    assert report == {'n': 1, 'at': '2026-11-28T18:02:00.000Z', 'event': 'computer_slept',
                      'level': 'info', 'fields': {'slept_s': 40}}


def test_n_rises_by_one_from_1_and_at_is_the_connectors_wall_clock_to_the_millisecond(connector):
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.clock.advance(1.2345)
    connector.telemetry.note('computer_slept', slept_s=41)
    assert [(r['n'], r['at']) for r in connector.telemetry.pending()] == [
        (1, '2026-11-28T18:02:00.000Z'), (2, '2026-11-28T18:02:01.234Z')]


# -- what a report never holds ---------------------------------------------------------------

@pytest.mark.parametrize('field', ['message', 'kind', 'where', 'trace'])
def test_no_report_holds_a_secret_whichever_field_it_was_put_in(tmp_path, field):
    connector = Connector(tmp_path, pairing_code=CODE)
    secrets = [ACCESS_CODE, TOKEN, CODE, 'B6MQ-DN77', 'b6mq-dn77', 'B6MQ DN77']
    for secret in secrets:
        fields = {'doing': 'pairing', 'kind': 'E', 'message': 'm', 'where': 'w', 'trace': 't'}
        fields[field] = f'before {secret} after'
        connector.telemetry.note('error', **fields)
    for report in connector.telemetry.pending():
        text = json.dumps(report)
        assert all(secret not in text for secret in secrets)
        assert report['fields'][field] == 'before <secret> after'


def test_no_report_holds_the_home_folders_or_the_downloads_folder(connector):
    connector.telemetry.note('error', doing='saving_settings', kind='OSError',
                          message=f"[Errno 13] Permission denied: '{connector.home}/config.toml'",
                          where='w', trace=f'{connector.downloads}/x.part /home/alex/x')
    [report] = connector.telemetry.pending()
    assert report['fields']['message'] == "[Errno 13] Permission denied: '<home>/config.toml'"
    assert report['fields']['trace'] == '<folder>/x.part <home>/x'


def test_a_secret_and_a_home_folder_are_found_in_any_case(tmp_path):
    connector = Connector(tmp_path, pairing_code=CODE)
    connector.telemetry.note('error', doing='pairing', kind='E', where='w', trace='t',
                          message='code b6MQdn77, key EyJkYWVtb24iOiJkM2Y4YTYxYzA5YjI3ZTQ1MCJ9'
                                  '.SIGNED-token, \\HOME\\Alex\\x and /HOME/ALEX/y')
    [report] = connector.telemetry.pending()
    assert report['fields']['message'] == ('code <secret>, key <secret>, <home>\\x and '
                                           '<home>/y')


def test_the_token_the_relay_hands_later_and_a_refused_token_are_secrets_too(connector):
    connector.relay.token = 'a-new-token-from-the-relay'
    connector.telemetry.note('error', doing='syncing', kind='E',
                          message='a-new-token-from-the-relay', where='w', trace='t')
    assert connector.reports('error')[0]['message'] == '<secret>'


def test_texts_are_cut_to_their_lengths(connector):
    connector.telemetry.note('fetch_failed', delivery='j8f3a2c10', attempt=1, reason='r' * 400,
                          detail='d' * 1200)
    [fields] = connector.reports('fetch_failed')
    assert len(fields['reason']) == 300 and len(fields['detail']) == 1000


def test_an_errors_report_is_fitted_to_2048_bytes_outermost_frames_first(connector):
    frames = [f'penguin_delivery_connector.run_loop:f{i}:{i}' for i in range(60)]
    connector.telemetry.note('error', doing='uploading', kind='OSError', message='m' * 300,
                          where=frames[-1], trace=' > '.join(frames))
    [report] = connector.telemetry.pending()
    assert len(json.dumps(report, ensure_ascii=False, separators=(',', ':')).encode()) <= 2048
    trace = report['fields']['trace']
    assert trace.startswith('… > ') and trace.endswith(frames[-1])
    assert report['fields']['message'] == 'm' * 300


def test_an_error_notes_its_kind_message_where_and_trace_with_no_values_or_paths(connector):
    def inner(secret_value):
        raise OSError(f'disk full writing {connector.home}/x')

    try:
        inner(ACCESS_CODE)
    except OSError as error:
        connector.telemetry.note_error('uploading', error, delivery='j8f3a2c10')
    [fields] = connector.reports('error')
    assert fields['doing'] == 'uploading' and fields['kind'] == 'OSError'
    assert fields['message'] == 'disk full writing <home>/x'
    assert fields['delivery'] == 'j8f3a2c10'
    # This test's own frames are outside the connector: none is named, and `where` says so.
    assert fields['where'] == 'unknown' and 'trace' not in fields


def test_frames_inside_the_connector_are_named_by_module_function_and_line(connector):
    loop = connector.loop()
    loop.relay.sync = None                     # the loop's tick then fails inside the connector
    loop.sleep = lambda seconds: loop.stop()
    loop.run_forever()
    [fields] = connector.reports('error')
    assert fields['kind'] == 'TypeError' and fields['doing'] == 'syncing'
    assert fields['where'].startswith('penguin_delivery_connector.run_loop:_ask_relay:')
    assert [frame.split(':')[1] for frame in fields['trace'].split(' > ')] == [
        'run_forever', 'tick', '_sync', '_post_sync', '_ask_relay']
    assert '/' not in fields['trace'] and '\\' not in fields['trace']


# -- each situation notes its report ---------------------------------------------------------

def test_a_refused_connection_then_a_connection_notes_each_attempt(connector):
    _link, mqtt = connector.link()
    mqtt.attempt_fails(ConnectionRefusedError(111, 'Connection refused'))
    connector.clock.advance(1)
    mqtt.attempt_fails(socket.timeout('timed out'))
    connector.clock.advance(2)
    mqtt.attempt_connects()
    assert connector.events() == ['printer_connecting', 'printer_connect_failed',
                               'printer_connecting', 'printer_connect_failed',
                               'printer_connecting', 'printer_connected']
    connecting = connector.reports('printer_connecting')
    assert connecting[0] == {'attempt': 1, 'printer_address': '192.168.1.40',
                             'found_by': 'discovered'}
    failed = connector.reports('printer_connect_failed')
    assert [(f['attempt'], f['reason'], f['next_try_s']) for f in failed] == [
        (1, 'refused', 1), (2, 'timeout', 2)]
    assert failed[0]['detail'] == '[Errno 111] Connection refused'
    [connected] = connector.reports('printer_connected')
    assert connected == {'attempt': 3, 'took_ms': 0, 'tls_version': 'TLSv1.2'}


def test_the_access_code_refused_is_its_own_reason(connector):
    _link, mqtt = connector.link()
    mqtt.attempt_refused()
    [failed] = connector.reports('printer_connect_failed')
    assert failed['reason'] == 'access_code'
    assert 'printer_connection_lost' not in connector.events()


@pytest.mark.parametrize('error, reason', [
    (ssl.SSLError('wrong version number'), 'tls'),
    (socket.gaierror(-2, 'Name or service not known'), 'name'),
    (OSError(113, 'No route to host'), 'no_route'),
    (OSError(101, 'Network is unreachable'), 'no_route'),
    (TimeoutError('timed out'), 'timeout'),
    (ValueError('odd'), 'other'),
])
def test_each_reason_of_a_failed_connection(connector, error, reason):
    _link, mqtt = connector.link()
    mqtt.attempt_fails(error)
    assert connector.reports('printer_connect_failed')[0]['reason'] == reason


def test_a_connection_lost_and_the_reconnection_after_it(connector):
    _link, mqtt = connector.link()
    mqtt.attempt_connects()
    connector.clock.advance(3600)
    mqtt.drops()
    connector.clock.advance(30)
    mqtt.attempt_fails(ConnectionRefusedError(111, 'Connection refused'))
    connector.clock.advance(17)
    mqtt.attempt_connects()
    [lost] = connector.reports('printer_connection_lost')
    assert lost['connected_s'] == 3600 and lost['reason'] == 'other'
    assert 'Unspecified error' in lost['detail']
    [back] = connector.reports('printer_reconnected')
    assert back == {'out_of_reach_s': 47, 'attempts': 2}


def test_a_cut_off_previous_run_a_clean_one_and_none(tmp_path):
    marker = str(tmp_path / 'running')
    assert tm.previous_run(marker) == 'first'
    assert tm.mark_run(marker, tm.RUNNING)
    assert tm.previous_run(marker) == 'cut_off'
    assert tm.mark_run(marker, tm.STOPPED)
    assert tm.previous_run(marker) == 'clean'
    assert tm.mark_run(str(tmp_path / 'no' / 'such' / 'folder'), tm.RUNNING) is False


def test_a_wall_clock_that_jumps_is_the_computer_having_slept(connector):
    loop = connector.loop()

    def sleep(seconds):
        connector.clock.sleep(seconds)
        connector.wall.offset += 1800          # the wall clock moved; the connector's did not
        loop.stop()

    loop.sleep = sleep
    loop.run_forever()
    assert connector.reports('computer_slept') == [{'slept_s': 1800}]


def test_a_wait_that_runs_late_is_said_at_most_once_in_ten_minutes(connector):
    loop = connector.loop()
    late = []

    def sleep(seconds):
        connector.clock.sleep(seconds + 9)     # asked one second, took ten
        late.append(seconds)
        if len(late) == 3:
            loop.stop()

    loop.sleep = sleep
    loop.run_forever()
    assert connector.reports('connector_late') == [{'asked_s': 1.0, 'took_s': 10.0,
                                              'doing': 'syncing'}]


def test_a_wait_40_s_late_on_both_clocks_is_late_and_not_the_computer_having_slept(connector):
    """Both clocks move 41 s over a wait asked to take one: the connector was late, and the
    wall clock moved no further than its own, so the computer did not sleep."""
    loop = connector.loop()

    def sleep(seconds):
        connector.clock.sleep(seconds + 40)    # the wall clock follows the connector's own
        loop.stop()

    loop.sleep = sleep
    loop.run_forever()
    assert connector.reports('connector_late') == [{'asked_s': 1.0, 'took_s': 41.0,
                                              'doing': 'syncing'}]
    assert connector.reports('computer_slept') == []


def test_a_delivery_job_notes_each_stage_to_the_first_status_after_the_start(connector):
    printer = FakePrinter(starts_running=True)
    loop = connector.loop(printer)
    connector.relay.sync_job = dict(JOB, id='j8f3a2c10', size=9)
    connector.relay.download_errors = [RelayUnreachable('GET /printer/download/<token> failed: '
                                                     'the relay did not answer in time'),
                                    None]
    printer.upload_errors = [pr.UploadFailed('the printer has 3 of 9 bytes', detail='426'),
                             None]
    printer.upload_tls_version = 'TLSv1.2'      # as PrinterLink keeps it from the upload
    loop.tick()
    events = [e for e in connector.events() if e not in ('relay_unreachable',)]
    assert events == ['job_received', 'fetch_failed', 'fetch_done', 'upload_failed',
                      'upload_done', 'gate_answered', 'start_sent', 'first_status_after_start',
                      'job_ended']
    assert connector.reports('job_received') == [{'delivery': 'j8f3a2c10', 'size_bytes': 9}]
    assert connector.reports('fetch_failed')[0]['reason'].endswith('did not answer in time')
    assert connector.reports('fetch_done')[0]['attempts'] == 2
    assert connector.reports('fetch_done')[0]['bytes'] == 9
    assert connector.reports('upload_failed')[0]['reason'] == 'the printer has 3 of 9 bytes'
    assert connector.reports('upload_done')[0]['attempts'] == 2
    assert connector.reports('upload_done')[0]['tls_version'] == 'TLSv1.2'
    assert connector.reports('gate_answered') == [{'delivery': 'j8f3a2c10', 'outcome': 'start',
                                                'took_ms': 0}]
    assert connector.reports('start_sent') == [{'delivery': 'j8f3a2c10', 'after_gate_ms': 0}]
    [first] = connector.reports('first_status_after_start')
    assert first['shows_print'] is True and first['printer_state'] == 'running'
    assert connector.reports('job_ended') == [{'delivery': 'j8f3a2c10', 'ok': True, 'code': '',
                                            'stage': 'starting'}]


class SlowStarter(FakePrinter):
    """A printer that sends fresh, idle pictures for `polls` reports after the start
    command, then shows the print: the start wait sees several fresh status documents."""

    def __init__(self, polls):
        super().__init__()
        self.polls_left = None
        self.polls = polls

    def start(self, remote_name):
        self.polls_left = self.polls
        self.remote_name = remote_name
        return super().start(remote_name)

    def snapshot(self):
        if self.polls_left is not None:
            if self.polls_left == 0:
                self.set(running(self.remote_name))
            self.polls_left -= 1
        return super().snapshot()


def test_only_the_first_fresh_status_after_the_start_is_noted(connector):
    printer = SlowStarter(polls=6)
    loop = connector.loop(printer)
    connector.relay.sync_job = dict(JOB, id='j8f3a2c10')
    loop.tick()
    assert printer.polls_left < 0                  # the wait saw seven fresh documents
    [first] = connector.reports('first_status_after_start')
    assert first['shows_print'] is False and first['printer_state'] == pr.IDLE
    assert connector.reports('job_ended')[0]['ok'] is True


class LateSpeaker(FakePrinter):
    """A printer whose first fresh status document after the start command was sent three
    seconds before it (as a real printer's latest document usually is), and whose next,
    half a second old, shows the print."""

    def start(self, remote_name):
        self.remote_name = remote_name
        self.after_start = [dict(IDLE, report_age_s=3.0),
                            dict(running(remote_name), report_age_s=0.5)]
        return super().start(remote_name)

    def snapshot(self):
        after = getattr(self, 'after_start', None)
        if after:
            self.set(after.pop(0))
        return super().snapshot()


def test_a_status_document_from_before_the_start_command_is_not_the_first_after_it(connector):
    printer = LateSpeaker()
    loop = connector.loop(printer)
    connector.relay.sync_job = dict(JOB, id='j8f3a2c10')
    loop.tick()
    [first] = connector.reports('first_status_after_start')
    # The start command went at the clock's reading t; the poll two seconds later saw a
    # document half a second old: it was sent 1.5 s after the command.
    assert first == {'delivery': 'j8f3a2c10',
                     'after_ms': int((rl.START_POLL_SECONDS - 0.5) * 1000),
                     'printer_state': pr.RUNNING, 'shows_print': True}


def test_an_acknowledgement_sent_again_is_not_a_second_job_ended(connector):
    loop = connector.loop()
    connector.relay.ack_error = RelayError('ack answered 503')
    loop._ack('j8f3a2c10', False, 'the printer refused', code='delivery.start_refused')
    assert 'j8f3a2c10' in loop.pending_acks       # queued, to be sent again
    connector.clock.advance(3600)
    assert loop._send_due_ack() is True           # the queued acknowledgement goes again
    assert loop.pending_acks == {}
    assert len(connector.relay.acks) == 2
    assert connector.reports('job_ended') == [{'delivery': 'j8f3a2c10', 'ok': False,
                                            'code': 'delivery.start_refused', 'stage': ''}]


def test_a_recent_jobs_end_is_reported_once_past_the_memory_of_200(connector):
    loop = connector.loop()
    ids = [f'j{n:08x}' for n in range(rl.ACK_MEMORY + 1)]
    for job_id in ids:
        loop._ack(job_id, True)
    # ids[1] is the oldest of the latest 200: acknowledged again, it is no second job_ended.
    loop._ack(ids[1], True)
    ended = [f['delivery'] for f in connector.reports('job_ended')]
    assert ended.count(ids[1]) == 1
    # ids[0] is past the memory, forgotten: its end is said again.
    loop._ack(ids[0], True)
    assert [f['delivery'] for f in connector.reports('job_ended')].count(ids[0]) == 2


def test_every_gate_answer_is_noted(connector):
    printer = FakePrinter()
    loop = connector.loop(printer)
    connector.relay.sync_job = dict(JOB, id='j8f3a2c10')
    connector.relay.gate_outcomes = [RelayError('start answered 502'), 'cancelled']
    loop.tick()
    assert [f['outcome'] for f in connector.reports('gate_answered')] == ['unreachable',
                                                                      'cancelled']
    assert connector.reports('job_ended')[0]['code'] == 'delivery.cancelled'


@pytest.mark.parametrize('stage, doing', [
    ('fetch', 'fetching'), ('upload', 'uploading'), ('start', 'starting_print')])
def test_an_exception_in_each_stage_of_a_job_names_what_the_connector_was_doing(connector, stage,
                                                                             doing):
    printer = FakePrinter()
    loop = connector.loop(printer)
    connector.relay.sync_job = dict(JOB, id='j8f3a2c10')
    boom = RuntimeError(f'boom in {stage}')
    if stage == 'fetch':
        connector.relay.download_error = boom
    elif stage == 'upload':
        printer.upload_error = boom
    else:
        connector.relay.gate_outcomes = ['start']
        printer.start_error = boom
    loop.tick()
    [fields] = connector.reports('error')
    assert fields['doing'] == doing and fields['kind'] == 'RuntimeError'
    assert fields['message'] == f'boom in {stage}' and fields['delivery'] == 'j8f3a2c10'


def test_an_exception_of_the_loop_while_pairing_and_one_saving_the_settings(tmp_path):
    connector = Connector(tmp_path, token='', pairing_code=CODE)
    loop = connector.loop()
    connector.relay.exchange = None                # the offer then fails inside the connector
    loop.sleep = lambda seconds: loop.stop()
    loop.run_forever()
    assert connector.reports('error')[0]['doing'] == 'pairing'
    assert connector.reports('pairing_offered') == [{'code_valid_s': 900}]

    paired = Connector(tmp_path / 'b')
    loop = paired.loop()

    def refuse(token, path):
        raise OSError(28, 'No space left on device')

    loop.save_token = refuse
    loop._take_new_token('a-new-token', TOKEN)
    assert paired.reports('error')[0]['doing'] == 'saving_settings'


def test_a_removal_is_noted_once(connector):
    loop = connector.loop()
    loop.writer.config.pairing = {'group': 'g', 'paired_at': '2026-11-21T16:04:52Z'}
    token = connector.relay.token
    connector.relay.sync_error = Removed('sync answered 403', '2026-11-21T16:04:52Z', token)
    loop.tick()
    loop._on_removed(Removed('ack answered 403', '2026-11-21T16:04:52Z', token))
    assert connector.events().count('connector_unpaired') == 1


def test_the_relay_out_of_reach_is_noted_once_it_answers_with_how_long_and_why(connector):
    loop = connector.loop()
    # Out of reach for telemetry's own request too (the first failed try is a note to send);
    # telemetry's next request is answered, after the sync's last failure.
    connector.relay.telemetry_answers = [RelayUnreachable('telemetry failed: no answer')]
    connector.relay.sync_error = ChallengeDetected('expected JSON from the relay')
    loop.tick()
    connector.clock.advance(60)
    connector.relay.sync_error = RelayUnreachable('POST /printer/connector/sync failed: the relay '
                                               'did not answer in time')
    loop.tick()
    connector.clock.advance(60)
    assert 'relay_unreachable' not in connector.events()
    loop.tick()
    [fields] = connector.reports('relay_unreachable')
    assert fields['failures'] == 3 and fields['last_reason'] == 'timeout'
    assert fields['for_s'] == 120              # from the first failure to the answer


@pytest.mark.parametrize('text, reason', [
    ('sync answered 502 (PenguinSlicer or a proxy in front of it failed)', 'http_5xx'),
    ('POST /printer/connector/sync failed: PenguinSlicer refused the connection', 'refused'),
    ('POST /printer/connector/sync failed: the secure connection to PenguinSlicer failed (TLS)',
     'tls'),
    ("POST /printer/connector/sync failed: PenguinSlicer's name could not be looked up (DNS)",
     'name'),
    ('sync answered 418', 'other'),
])
def test_each_reason_of_the_relay_out_of_reach(text, reason):
    assert tm.relay_reason(RelayUnreachable(text)) == reason


def test_a_page_in_front_of_the_relay_is_the_reason_challenge():
    assert tm.relay_reason(ChallengeDetected('expected JSON from the relay')) == 'challenge'


def test_an_older_relay_answering_404_is_not_the_relay_out_of_reach(connector):
    """The older relay has no telemetry route: its 404 is an answer. The reports are kept
    and sent again with the backoff, and no relay_unreachable is noted for it."""
    connector.telemetry.watch = tm.RelayWatch(connector.telling, connector.clock)
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.relay.telemetry_answers = [RelayError('telemetry answered 404'),
                                      RelayError('telemetry answered 404')]
    connector.telemetry.send_due()
    connector.clock.advance(10)
    connector.telemetry.send_due()
    assert len(connector.relay.telemetry_bodies) == 2
    connector.telemetry.watch.answered()              # the next sync is answered
    assert [r['event'] for r in connector.telemetry.pending()] == ['computer_slept']
    assert 'relay_unreachable' not in connector.events()


def test_a_page_in_front_of_the_relay_answering_telemetry_is_the_relay_out_of_reach(connector):
    """A ChallengeDetected is a RelayError, yet the page that raised it is not the relay:
    the relay is out of reach, and said so once it answers."""
    connector.telemetry.watch = tm.RelayWatch(connector.telling, connector.clock)
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.relay.telemetry_answers = [ChallengeDetected('expected JSON from the relay')]
    connector.telemetry.send_due()
    connector.clock.advance(30)
    connector.telemetry.watch.answered()
    [fields] = connector.reports('relay_unreachable')
    assert fields['failures'] == 1 and fields['last_reason'] == 'challenge'
    assert fields['for_s'] == 30


# -- sending ---------------------------------------------------------------------------------

def test_the_first_report_after_a_start_goes_at_once_then_one_request_in_ten_seconds(connector):
    connector.telemetry.note('computer_slept', slept_s=40)
    assert connector.telemetry.send_due() is True
    connector.telemetry.note('computer_slept', slept_s=41)
    connector.clock.advance(9.9)
    assert connector.telemetry.send_due() is False
    connector.clock.advance(0.1)
    assert connector.telemetry.send_due() is True
    assert len(connector.relay.telemetry_bodies) == 2
    body, token = connector.relay.telemetry_bodies[0]
    assert token == TOKEN
    assert body == {'connector': CONNECTOR, 'boot': 'b71c0e2a',
                    'platform': {'os': 'Linux', 'os_version': '6.8.0', 'machine': 'x86_64',
                                 'runtime': 'CPython 3.11.9'},
                    'reports': [{'n': 1, 'at': '2026-11-28T18:02:00.000Z',
                                 'event': 'computer_slept', 'level': 'info',
                                 'fields': {'slept_s': 40}}]}
    assert connector.telemetry.pending() == []


def test_at_most_50_reports_a_request_and_the_rest_at_the_next(connector):
    for n in range(70):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.telemetry.send_due()
    assert len(connector.relay.telemetry_bodies[0][0]['reports']) == 50
    assert len(connector.telemetry.pending()) == 20


def test_a_body_stays_within_32768_bytes_and_the_rest_go_in_the_next_request(connector):
    """Twenty errors of about two kilobytes each are about 40 KB: the first request takes
    as many as fit within the relay's 32,768 bytes, as the relay client sends the body, and
    the next request the rest."""
    frames = [f'penguin_delivery_connector.run_loop:f{i}:{i}' for i in range(60)]
    for _ in range(20):
        connector.telemetry.note('error', doing='uploading', kind='OSError', message='m' * 300,
                              where=frames[-1], trace=' > '.join(frames))
    queued = connector.telemetry.pending()
    assert sum(len(json.dumps(r).encode()) for r in queued) > 32_768
    connector.telemetry.send_due()
    first, _token = connector.relay.telemetry_bodies[0]
    assert len(json.dumps(first).encode()) <= 32_768
    sent = len(first['reports'])
    assert 0 < sent < 20
    connector.clock.advance(10)
    connector.telemetry.send_due()
    second, _token = connector.relay.telemetry_bodies[1]
    assert [r['n'] for r in second['reports']] == list(range(sent + 1, 21))
    assert connector.telemetry.pending() == []


def test_a_body_of_non_ascii_errors_stays_within_32768_bytes_as_the_client_sends_it(connector):
    """An operating system's message in another language: each character is 3 bytes in
    UTF-8 and 6 as the relay client's JSON escapes it. The body is measured as it is sent,
    so the relay never answers it 'request too large'."""
    frames = [f'penguin_delivery_connector.run_loop:f{i}:{i}' for i in range(60)]
    for _ in range(20):
        connector.telemetry.note('error', doing='uploading', kind='OSError',
                              message='拒否' * 150, where=frames[-1],
                              trace=' > '.join(frames))
    connector.telemetry.send_due()
    first, _token = connector.relay.telemetry_bodies[0]
    assert len(json.dumps(first).encode()) <= 32_768
    sent = len(first['reports'])
    assert 0 < sent < 20
    connector.clock.advance(10)
    connector.telemetry.send_due()
    second, _token = connector.relay.telemetry_bodies[1]
    assert len(json.dumps(second).encode()) <= 32_768
    assert [r['n'] for r in second['reports']][0] == sent + 1
    assert sent + len(second['reports']) == 20


#: A body's head as the connector of these tests sends it, with no reports.
HEAD = {'connector': CONNECTOR, 'boot': 'b71c0e2a',
        'platform': {'os': 'Linux', 'os_version': '6.8.0', 'machine': 'x86_64',
                     'runtime': 'CPython 3.11.9'},
        'reports': []}


def _as_sent(body):
    return len(json.dumps(body).encode())


@pytest.mark.parametrize('over', [0, 1])
def test_a_body_is_filled_to_32768_bytes_exactly_and_never_one_byte_more(tmp_path, over):
    """49 errors sized so the body holding all of them is `32,768 + over` bytes as the relay
    client sends it, its head and the ', ' between reports counted: at 32,768 all 49 go in
    one request; one byte more and the 49th waits for the next, the 48 filling the body with
    no room for it."""
    trace = ' > '.join(f'penguin_delivery_connector.run_loop:f{i}:{i}' for i in range(10))

    def note(connector, lengths):
        for length in lengths:
            connector.telemetry.note('error', doing='uploading', kind='OSError',
                                  message='m' * length, where='penguin_delivery_connector.x:f:1',
                                  trace=trace)

    probe = Connector(tmp_path / 'probe')
    note(probe, [0] * 49)
    bare = _as_sent({**HEAD, 'reports': probe.telemetry.pending()})
    lengths = [0] * 49
    room = tm.MAX_BODY_BYTES + over - bare
    for index in range(49):
        lengths[index] = min(tm.MAX_TEXT_CHARS, room)
        room -= lengths[index]
    assert room == 0
    connector = Connector(tmp_path / 'real')
    note(connector, lengths)
    queued = connector.telemetry.pending()
    assert len(queued) == 49
    assert _as_sent({**HEAD, 'reports': queued}) == tm.MAX_BODY_BYTES + over
    connector.telemetry.send_due()
    first, _token = connector.relay.telemetry_bodies[0]
    assert _as_sent(first) <= tm.MAX_BODY_BYTES
    assert len(first['reports']) == 49 - over
    assert [r['n'] for r in connector.telemetry.pending()] == ([49] if over else [])


class WireSession:
    """A session that builds each request as `requests` puts it on the wire and keeps its
    body's bytes, answering every telemetry request `200 {"accepted_through": n}`."""

    def __init__(self):
        self.bodies = []
        self.headers = {}

    def post(self, url, *, json=None, data=None, headers=None, **_kwargs):
        import requests
        prepared = requests.Request('POST', url, json=json, data=data,
                                    headers=headers).prepare()
        self.bodies.append(prepared.body)
        last = len(self.bodies) * 1000             # accepts every report it was sent
        response = requests.Response()
        response.status_code = 200
        response.headers['Content-Type'] = 'application/json'
        response._content = b'{"accepted_through": %d}' % last
        return response


def test_the_body_filled_to_the_limit_is_32768_bytes_on_the_wire(tmp_path):
    """The connector's measure is of the bytes the real relay client hands `requests`: a body
    the connector filled to 32,768 bytes is 32,768 bytes as `requests` sends it, never one
    more, so the relay's 400 for a larger body never meets an honest connector."""
    trace = ' > '.join(f'penguin_delivery_connector.run_loop:f{i}:{i}' for i in range(10))
    connector = Connector(tmp_path / 'wire')
    wire = WireSession()
    connector.telemetry.relay = RelayClient('https://relay.test', token=TOKEN, session=wire)
    probe = Connector(tmp_path / 'probe')
    for each in (probe, connector):
        lengths = [0] * 49
        if each is connector:
            bare = _as_sent({**HEAD, 'reports': probe.telemetry.pending()})
            room = tm.MAX_BODY_BYTES - bare
            for index in range(49):
                lengths[index] = min(tm.MAX_TEXT_CHARS, room)
                room -= lengths[index]
        for length in lengths:
            each.telemetry.note('error', doing='uploading', kind='OSError',
                                message='m' * length, where='penguin_delivery_connector.x:f:1',
                                trace=trace)
    connector.telemetry.send_due()
    assert [len(body) for body in wire.bodies] == [tm.MAX_BODY_BYTES]
    assert connector.telemetry.pending() == []


def test_accepted_through_forgets_only_what_it_names(connector):
    for n in range(5):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.relay.telemetry_answers = [('accepted', 3)]
    connector.telemetry.send_due()
    assert [r['n'] for r in connector.telemetry.pending()] == [4, 5]


def test_the_501st_report_drops_the_oldest_and_a_reports_dropped_begins_the_next_request(
        connector):
    for n in range(501):
        connector.telemetry.note('computer_slept', slept_s=n)
    pending = connector.telemetry.pending()
    assert len(pending) == 500 and pending[0]['n'] == 2
    connector.relay.telemetry_answers = [('accepted', 0)]
    connector.telemetry.send_due()
    # The report of the drop takes the `n` of the report it says was dropped, so it begins
    # the request; holding it in a full memory drops one more, said in the next.
    body, _ = connector.relay.telemetry_bodies[0]
    first, second = body['reports'][:2]
    assert (first['n'], first['event']) == (1, 'reports_dropped')
    assert first['fields'] == {'count': 1, 'why': 'memory_full',
                               'since': '2026-11-28T18:02:00.000Z'}
    assert second['n'] == 3
    connector.clock.advance(10)
    connector.telemetry.send_due()
    body, _ = connector.relay.telemetry_bodies[1]
    assert [(r['n'], r['event']) for r in body['reports'][:3]] == [
        (1, 'reports_dropped'), (2, 'reports_dropped'), (4, 'computer_slept')]
    assert [f['count'] for f in connector.reports('reports_dropped')] == [1, 1]


def test_a_drop_said_after_the_relay_took_past_its_n_is_said_with_a_new_n(connector):
    """The second drop of a full memory (n 2) is said after the relay took through 51:
    the relay would skip a report numbered 2, so it is said with a new `n`."""
    for n in range(501):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.telemetry.send_due()                  # accepted through its last, 51
    assert connector.relay.telemetry_bodies[0][0]['reports'][-1]['n'] == 51
    connector.clock.advance(10)
    connector.telemetry.send_due()
    [dropped] = [r for r in connector.telemetry.pending() if r['event'] == 'reports_dropped']
    assert dropped['n'] == 502 and dropped['fields']['count'] == 1


def test_a_report_dropped_while_its_request_is_in_flight_is_said_with_a_new_n(connector):
    """A report the memory drops while a request holding it is in flight may yet be taken
    by the relay, which then skips any later report of its `n`: the drop is said with a new
    `n`, in its turn."""
    for n in range(500):
        connector.telemetry.note('computer_slept', slept_s=n)

    def in_flight(body):
        connector.telemetry.note('computer_slept', slept_s=500)    # drops n 1, in this body
        return 'accepted', body['reports'][-1]['n']

    connector.relay.telemetry_answers = [in_flight]
    connector.telemetry.send_due()
    assert [r['n'] for r in connector.relay.telemetry_bodies[0][0]['reports']] == \
        list(range(1, 51))
    connector.clock.advance(10)
    connector.telemetry.send_due()
    [dropped] = [r for r in connector.telemetry.pending() if r['event'] == 'reports_dropped']
    assert dropped['n'] == 502 and dropped['fields']['count'] == 1
    assert connector.telemetry.pending()[-1] == dropped


def test_a_drop_of_the_very_n_the_relay_took_through_is_said_with_a_new_n(connector):
    """The boundary: the relay took through n 1, and n 1 is the report the memory dropped
    while that request was in flight. The relay skips a later report numbered 1, so the
    drop is said with a new `n`."""
    connector.telemetry.note('computer_slept', slept_s=0)

    def in_flight(body):
        for n in range(500):                      # the 501st report drops n 1
            connector.telemetry.note('computer_slept', slept_s=n + 1)
        return 'accepted', 1

    connector.relay.telemetry_answers = [in_flight]
    connector.telemetry.send_due()
    connector.clock.advance(10)
    connector.telemetry.send_due()
    [dropped] = connector.reports('reports_dropped')
    sent = [r for body, _ in connector.relay.telemetry_bodies[1:] for r in body['reports']]
    held = connector.telemetry.pending()
    [report] = [r for r in sent + held if r['event'] == 'reports_dropped']
    assert report['n'] == 502 and dropped['count'] == 1


def test_a_429_frees_the_numbers_it_sent_so_a_drop_begins_the_next_request(connector):
    """A 429 took nothing: the numbers of its request are free again, so a report the
    memory then drops is said in its own `n`, at the head of the next request."""
    for n in range(500):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.relay.telemetry_answers = [('rate_limited', 10.0)]
    connector.telemetry.send_due()
    connector.telemetry.note('computer_slept', slept_s=500)      # drops n 1
    connector.clock.advance(10)
    connector.relay.telemetry_answers = [('accepted', 0)]
    connector.telemetry.send_due()
    body, _ = connector.relay.telemetry_bodies[1]
    assert (body['reports'][0]['n'], body['reports'][0]['event']) == (1, 'reports_dropped')


def test_a_429_waits_its_retry_after_and_keeps_its_reports(connector):
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.relay.telemetry_answers = [('rate_limited', 41.0)]
    connector.telemetry.send_due()
    assert len(connector.telemetry.pending()) == 1
    connector.clock.advance(40.9)
    assert connector.telemetry.send_due() is False
    connector.clock.advance(0.1)
    assert connector.telemetry.send_due() is True
    assert connector.telemetry.pending() == []


def test_a_400_drops_its_reports_and_counts_them_in_the_next(connector):
    for n in range(3):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.relay.telemetry_answers = [('refused', None)]
    connector.telemetry.send_due()
    assert connector.telemetry.pending() == []
    connector.telemetry.note('computer_slept', slept_s=3)
    connector.clock.advance(10)
    connector.telemetry.send_due()
    body, _ = connector.relay.telemetry_bodies[1]
    # The report of the drop begins the request, in the `n` of the first report refused.
    assert [(r['n'], r['event']) for r in body['reports']] == [
        (1, 'reports_dropped'), (4, 'computer_slept')]
    assert body['reports'][0]['fields']['count'] == 3
    assert body['reports'][0]['fields']['why'] == 'refused'


def test_a_report_too_large_to_fit_is_dropped_and_counted(connector):
    connector.telemetry.note('fetch_failed', delivery='j8f3a2c10', attempt=1,
                          reason='"' * 300, detail='"' * 1000)
    connector.telemetry.note('printer_connect_failed', attempt=1, reason='"' * 300,
                          detail='"' * 1000)
    # Each quote is two bytes as JSON: the detail is shortened until the report fits.
    for report in connector.telemetry.pending():
        assert len(json.dumps(report, separators=(',', ':')).encode()) <= 2048
    oversized = {'n': 1, 'at': 'x', 'event': 'job_ended', 'level': 'info',
                 'fields': {'code': '"' * 2000}}
    assert tm.fit(oversized) is None
    # A trace of one frame cannot be shortened: 2,000 quotes are 4,000 bytes as JSON. The
    # report is dropped, and the next request says so.
    connector.telemetry.send_due()
    connector.clock.advance(10)
    connector.telemetry.note('error', doing='other', kind='E', message='m', where='w',
                          trace='"' * 2000)
    assert connector.events() == []
    connector.telemetry.send_due()
    [dropped] = connector.reports('reports_dropped')
    assert dropped == {'count': 1, 'why': 'too_large', 'since': '2026-11-28T18:02:10.000Z'}


def test_since_is_the_time_of_the_first_drop_not_of_the_report_dropped(connector):
    for n in range(500):
        connector.telemetry.note('computer_slept', slept_s=n)
    connector.clock.advance(60)
    connector.telemetry.note('computer_slept', slept_s=500)      # drops the one noted at 18:02
    connector.clock.advance(60)
    connector.telemetry.note('computer_slept', slept_s=501)
    connector.relay.telemetry_answers = [('accepted', 0)]
    connector.telemetry.send_due()
    [dropped] = connector.reports('reports_dropped')
    assert dropped['count'] == 2 and dropped['since'] == '2026-11-28T18:03:00.000Z'


def test_a_relay_out_of_reach_keeps_the_reports_and_waits_the_backoff(connector):
    connector.telemetry.watch = tm.RelayWatch(connector.telling, connector.clock)
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.relay.telemetry_answers = [RelayUnreachable('telemetry failed: refused'),
                                      RelayUnreachable('telemetry failed: refused')]
    connector.telemetry.send_due()
    connector.clock.advance(0.89)
    assert connector.telemetry.send_due() is False
    connector.clock.advance(0.01)                       # 1 s, the draw's tenth off
    connector.telemetry.send_due()
    connector.clock.advance(1.27)
    assert connector.telemetry.send_due() is False
    connector.clock.advance(0.01)
    assert connector.telemetry.send_due() is True       # 1.414 s, a tenth off
    assert len(connector.relay.telemetry_bodies) == 3
    assert [r['event'] for r in connector.telemetry.pending()] == ['relay_unreachable']


def test_a_refused_token_sends_the_reports_again_without_it(connector):
    connector.telemetry.note('computer_slept', slept_s=40)
    connector.relay.telemetry_answers = [('repair', None)]
    connector.telemetry.send_due()
    assert connector.telemetry.send_due() is True
    assert [token for _, token in connector.relay.telemetry_bodies] == [TOKEN, None]
    connector.relay.token = 'a-token-after-pairing-again'
    connector.telemetry.note('computer_slept', slept_s=41)
    connector.clock.advance(10)
    connector.telemetry.send_due()
    assert connector.relay.telemetry_bodies[-1][1] == 'a-token-after-pairing-again'


def test_a_connector_with_no_token_sends_unproven(tmp_path):
    connector = Connector(tmp_path, token='')
    connector.telemetry.note('connector_started', paired=False, previous_run='first')
    connector.telemetry.send_due()
    assert connector.relay.telemetry_bodies[0][1] is None


def test_no_request_is_in_flight_twice(connector):
    connector.telemetry.note('computer_slept', slept_s=40)
    inner = []

    def telemetry(body, *, token=None):
        inner.append(connector.telemetry.send_due())
        return 'accepted', body['reports'][-1]['n']

    connector.relay.telemetry = telemetry
    connector.telemetry.send_due()
    assert inner == [False]


def test_a_held_sync_out_does_not_delay_a_report(connector):
    held = []
    loop = connector.loop(held_executor=type('Held', (), {'submit': lambda s, fn: held.append(fn)})())
    loop.relay_holds = True
    loop.tick()                                # the held sync is out, its answer not yet in
    assert loop.held_in_flight and len(held) == 1
    connector.telemetry.note('computer_slept', slept_s=40)
    loop.tick()
    assert len(connector.relay.telemetry_bodies) == 1


def test_a_note_never_raises(connector):
    connector.telemetry.wall = None               # anything at all failing inside
    connector.telemetry.note('computer_slept', slept_s=40)
    assert connector.telemetry.pending() == []


# -- the relay client's request ----------------------------------------------------------------

class Response:
    def __init__(self, status, body=None, headers=None):
        self.status_code = status
        self._body = body
        self.headers = {'Content-Type': 'application/json', **(headers or {})}
        self.text = json.dumps(body)

    def json(self):
        return self._body


class Session:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, headers=None, timeout=None, json=None, allow_redirects=True):
        assert allow_redirects is False, 'the connector follows no redirect'
        self.calls.append((url, headers, timeout, json))
        return self.response


@pytest.mark.parametrize('response, outcome', [
    (Response(200, {'accepted_through': 17}), ('accepted', 17)),
    (Response(401, {'error': 'repair'}), ('repair', None)),
    (Response(403, {'error': 'unpaired'}), ('unpaired', None)),
    (Response(400, {'error': 'reports is not a list of 1 to 50 reports'}), ('refused', None)),
    (Response(429, {'error': 'rate limited'}, {'Retry-After': '41'}), ('rate_limited', 41.0)),
])
def test_the_relay_clients_telemetry_request_reads_each_answer(response, outcome):
    session = Session(response)
    client = RelayClient('https://relay.test', token='the-loops-token', session=session)
    assert client.telemetry({'reports': []}, token='the-token') == outcome
    url, headers, timeout, _body = session.calls[0]
    assert url == 'https://relay.test/printer/connector/telemetry'
    assert headers['Authorization'] == 'Bearer the-token' and timeout == 10.0
    assert headers['User-Agent'] == USER_AGENT


def test_the_relay_clients_telemetry_request_without_a_token_sends_none():
    session = Session(Response(200, {'accepted_through': 1}))
    client = RelayClient('https://relay.test', token='the-loops-token', session=session)
    client.telemetry({'reports': []})
    assert 'Authorization' not in session.calls[0][1]


@pytest.mark.parametrize('response, error', [
    (Response(502, {'error': 'bad gateway'}), RelayUnreachable),
    (Response(200, {'accepted': 'yes'}), RelayError),
    (Response(404, {'error': 'not found'}), RelayError),
])
def test_the_relay_clients_telemetry_request_raises_for_anything_else(response, error):
    client = RelayClient('https://relay.test', session=Session(response))
    with pytest.raises(error):
        client.telemetry({'reports': []})


# -- the platform ------------------------------------------------------------------------------

def test_the_platform_names_macos_and_windows_and_the_runtime():
    def facts(system, release='', version='', mac='', win=''):
        return tm.platform_facts(system=lambda: system, release=lambda: release,
                                 version=lambda: version, machine=lambda: 'arm64',
                                 implementation=lambda: 'CPython', python=lambda: '3.12.7',
                                 mac_ver=lambda: (mac, '', ''),
                                 win32_ver=lambda: ('10', win, '', ''))
    assert facts('Darwin', '23.6.0', mac='14.6') == {
        'os': 'macOS', 'os_version': '14.6', 'machine': 'arm64', 'runtime': 'CPython 3.12.7'}
    assert facts('Windows', '10', win='10.0.19045')['os_version'] == '10.0.19045'
    assert facts('Linux', '6.8.0')['os'] == 'Linux'
    assert facts('', '')['os'] == 'unknown'
