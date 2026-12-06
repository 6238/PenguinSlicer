"""Connector telemetry with both halves together (README-details.md, "Connector telemetry"): one
connector's story, end to end, read from the log alone.

The connector's real RelayClient, RunLoop, Telemetry and PrinterLink talk to the contract's
Relay (`relay.connector_app`) through an in-process session; the printer library underneath
the link is the fake of connector_fakes, whose connection's steps the test plays in order. A
connector starts, cannot reach its printer, reaches it, is paired, loses the printer and gets
it back, receives a delivery job, and fails at the upload with an exception. The test then
reads only the lines the relay handed its caller's log, as the owner would, and finds in
them what happened and why. The reports the connector sent are compared, field by field but
for the times, with the fixture file `scripted-run.json`, which a connector in another
language is checked against."""

import base64
import json
import os

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.printer_messages import PrinterMessages
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_relay import RelaySettings
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop, _Lines
from penguin_delivery_connector.telling import Telling

import connector_fakes
from service_fakes import ALEX, GROUP, Bench, sliced_file
from together.transport import InProcessSession

BASE = 'https://relay.test'
CONNECTOR = 'd3f8a61c09b27e450'
DATA = b'a sliced file, all of it'
FIXTURE = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'relay', 'tests',
                                        'fixtures', 'telemetry', 'scripted-run.json'))
#: The fields not compared with the scripted run's file: those that measure time, which
#: differ from one run of a real connector to another, and an error's `where` and `trace`,
#: whose line numbers move with every change to the code and differ in another language.
IGNORED = {'took_ms', 'after_ms', 'after_gate_ms', 'for_s', 'ran_s', 'connected_s',
           'out_of_reach_s', 'last_document_age_s', 'next_try_s', 'slept_s', 'asked_s',
           'took_s', 'since', 'where', 'trace',
           # On every line, from the request's User-Agent: the head's, not the report's own.
           'code_of'}


class BrokenFtp:
    """The printer library's file transfer, failing inside the library: a fault of its own,
    not one of the network."""

    @property
    def ftps(self):
        raise TypeError("'NoneType' object is not subscriptable")


class Story:
    def __init__(self, tmp_path, *, settings=None, printer_messages=None):
        """`printer_messages`: the connector's store of the printer's messages, wired as
        `run` wires it (the link's hook, telemetry's second list); None for a connector
        that hears none."""
        self.bench = Bench(settings=settings)
        self.relay = self.bench.relay
        self.wall = self.bench.clock
        self.mono = connector_fakes.FakeClock()
        self.session = InProcessSession(self.relay.connector_app)
        self.home = str(tmp_path / 'home')
        os.makedirs(self.home)
        self.config_path = os.path.join(self.home, 'config.toml')
        self.code_path = os.path.join(self.home, 'pairing-code.json')
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR,
                                         printer_ip='192.168.1.40', printer_serial='01P00A',
                                         access_code='40917253', printer_name='Shop H2S',
                                         printer_model='H2S'), path=self.config_path)
        pairing.save_code(self.code_path, 'B6MQDN77')    # what `pair` wrote
        self.screen = []
        self.mqtt = connector_fakes.FakeMqtt()
        self.library = None

        def factory(ip, access_code, serial):
            self.library = connector_fakes.FakeBambuPrinter(ip, access_code, serial)
            self.library.mqtt_client = self.mqtt
            self.library.report = dict(connector_fakes.H2S['idle'])
            return self.library

        self.config = cfg.load_config(self.config_path)
        self.client = RelayClient(BASE, token=None, session=self.session)
        self.downloads = str(tmp_path / 'home' / 'downloads')
        self.telemetry = tm.Telemetry(
            self.client, self.config, clock=self.mono, wall=self.wall.now,
            rand=lambda: 0.0, boot='b71c0e2a',
            platform={'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
                      'runtime': 'CPython 3.12.7'},
            homes=(self.home,), folders=(self.downloads,), printer_messages=printer_messages)
        hook = None if printer_messages is None else printer_messages.arrived
        if printer_messages is not None:
            printer_messages.clock = self.mono     # as `run` gives it the connector's clock
        self.link = pr.PrinterLink('192.168.1.40', '01P00A', '40917253',
                                   printer_factory=factory, clock=self.mono,
                                   on_printer_message=hook, wall_clock=self.wall.now)
        # What the connector says: every line's text to `screen`, as RunLoop's own default
        # does, and the notes to telemetry.
        self.telling = Telling(None, _Lines(self.screen), self.telemetry, self.wall.now)
        self.link.on_connection = tm.PrinterWatch(self.telling, self.mono,
                                                  address='192.168.1.40', found_by='typed')
        self.loop = RunLoop(self.config, self.client, self.link, clock=self.mono,
                            sleep=self.advance, telling=self.telling,
                            executor=InlineExecutor(), download_dir=self.downloads,
                            pairing_code_path=self.code_path, rand=lambda: 0.0,
                            telemetry=self.telemetry)

    def advance(self, seconds):
        self.wall.advance(seconds)
        self.mono.advance(seconds)

    def tick(self, seconds=1):
        self.advance(seconds)
        self.loop.tick()

    def ticks(self, count, seconds=1):
        for _ in range(count):
            self.tick(seconds)


def test_one_connectors_story_end_to_end_read_from_the_log_alone(tmp_path):
    story = Story(tmp_path)
    # The connector starts, as `run` does: its first report, then the printer's connection.
    story.telemetry.note('connector_started', paired=False, previous_run='cut_off',
                         relay_host='relay.test', printer_model='H2S')
    story.link.connect()
    story.mqtt.attempt_fails(ConnectionRefusedError(111, 'Connection refused'))
    story.tick()                                  # telemetry at once; the code offered
    story.advance(1)
    story.mqtt.attempt_fails(ConnectionRefusedError(111, 'Connection refused'))
    story.advance(2)
    story.mqtt.attempt_connects()
    story.ticks(12)                               # telemetry's next request, before pairing
    assert story.relay.pair(ALEX, 'B6MQ-DN77').status == 201
    story.ticks(30)                               # the next offer collects the token
    story.ticks(12)
    # The printer goes away for a while, and comes back.
    story.advance(600)
    story.mqtt.drops('Keep alive timeout')
    story.advance(45)
    story.mqtt.attempt_connects()
    story.ticks(12)
    # A user sends a print; the connector takes it, fetches it, and the upload fails inside
    # the printer library.
    story.library.ftp_client = BrokenFtp()
    sliced = sliced_file('5e2b8c19', user=ALEX, data=DATA)
    story.bench.files.add(sliced, DATA)
    story.mqtt.speaks(story.library.report)       # the printer's status, whole and fresh
    answer = story.relay.send(ALEX, sliced)
    assert answer.status == 202
    delivery = answer.body['delivery']['id']
    story.ticks(30)

    # -- what a person reading only the log finds ---------------------------------------
    lines = [(component, event, fields) for component, event, fields in story.bench.log
             if fields.get('connector') == CONNECTOR]
    # What the connector's log file holds beyond the first set of events: its notes, each
    # with its kind (the line's text stays on the connector's computer).
    kinds = [fields['kind'] for component, event, fields in lines
             if component == 'connector' and event == 'note']
    for kind in ('pairing_waiting', 'idle', 'fetching', 'uploading', 'ack_sent'):
        assert kind in kinds, kind
    # What the connector said happened on its computer, in the order of its `n`.
    assert [event for component, event, _fields in lines
            if component == 'connector' and event != 'note'] == [
        'connector_started', 'printer_connecting', 'printer_connect_failed', 'pairing_offered',
        'printer_connecting', 'printer_connect_failed', 'printer_connecting',
        'printer_connected', 'printer_connection_lost', 'printer_connecting',
        'printer_connected', 'printer_reconnected', 'job_received', 'fetch_done', 'error',
        'job_ended', 'file_removed']             # what the broken upload may have left
    # What the relay saw of the same connector, under the same id.
    relay_saw = [event for component, event, _fields in lines if component == 'relay'
                 and event in ('token_collected', 'send', 'delivery_ended')]
    assert relay_saw == ['token_collected', 'send', 'delivery_ended']
    by_event = {}
    for component, event, fields in lines:
        by_event.setdefault((component, event), []).append(fields)
    # Why it could not reach the printer at first: refused, twice, before pairing.
    refused = by_event[('connector', 'printer_connect_failed')]
    assert [(f['reason'], f['verified'], f['group']) for f in refused] == [
        ('refused', False, None), ('refused', False, None)]
    # The previous run was cut off; the connector's computer and its code, here unpacked and
    # so with no code id or build time (a packed one's: test_abilities_together.py).
    started = by_event[('connector', 'connector_started')][0]
    assert (started['previous_run'], started['os'], started['build_time']) == (
        'cut_off', 'Windows', None)
    assert 'connector_version' not in started
    # After pairing, every report is the paired connector's, with its group.
    after = by_event[('connector', 'printer_reconnected')][0]
    assert (after['verified'], after['group'], after['out_of_reach_s']) == (True, GROUP, 45)
    # The delivery job: received, fetched whole, then the exception, where and what.
    assert by_event[('connector', 'job_received')][0]['delivery'] == delivery
    assert by_event[('connector', 'fetch_done')][0]['bytes'] == len(DATA)
    [error] = by_event[('connector', 'error')]
    assert (error['doing'], error['kind'], error['delivery']) == ('uploading', 'TypeError',
                                                                  delivery)
    assert error['message'] == "'NoneType' object is not subscriptable"
    assert error['where'].startswith('penguin_delivery_connector.printer:upload:')
    [ended] = by_event[('connector', 'job_ended')]
    assert (ended['ok'], ended['code'], ended['stage']) == (False, 'delivery.job_failed',
                                                            'uploading')
    [relay_end] = by_event[('relay', 'delivery_ended')]
    assert relay_end['ended'] == 'failed' and relay_end['delivery'] == delivery
    # Read in order of the server's clock, then of n within one boot: the connector's own
    # clock and the server's sit side by side on every line.
    reports = [f for c, _e, f in lines if c == 'connector']
    assert [f['n'] for f in reports] == sorted(f['n'] for f in reports)
    assert all(f['boot'] == 'b71c0e2a' and f['connector_time'].endswith('Z') for f in reports)

    # -- the scripted run's reports, as the fixture file has them ------------------------
    with open(FIXTURE, encoding='utf-8') as handle:
        expected = json.load(handle)['reports']
    sent = [{'event': event, 'fields': {k: v for k, v in fields.items()
                                        if k in tm.EVENTS[event][2] and k not in IGNORED}}
            for component, event, fields in story.bench.log
            if component == 'connector' and event != 'note']      # the first set's alone
    for report in expected:
        report['fields'] = {k: v for k, v in report['fields'].items() if k not in IGNORED}
    expected = [dict(r, fields={k: (delivery if v == '<delivery>' else v)
                                for k, v in r['fields'].items()}) for r in expected]
    assert sent == expected


def test_a_full_memorys_drop_is_the_first_line_the_relay_writes_of_the_next_request(tmp_path):
    """The real relay, without a token: a connector whose memory of 500 overflowed says so in a
    `reports_dropped` that takes the dropped report's `n`, so it is the first line the
    relay writes of that request, and is not skipped as a repeat."""
    bench = Bench()
    config = cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR)
    client = RelayClient(BASE, token=None, session=InProcessSession(bench.relay.connector_app))
    mono = connector_fakes.FakeClock()
    telemetry = tm.Telemetry(client, config, clock=mono, wall=bench.clock.now,
                             rand=lambda: 0.0, boot='b71c0e2a',
                             platform={'os': 'Linux', 'os_version': '6.8.0',
                                       'machine': 'x86_64', 'runtime': 'CPython 3.11.9'},
                             homes=(str(tmp_path),))
    for n in range(501):
        telemetry.note('computer_slept', slept_s=n)
    assert telemetry.send_due() is True
    lines = [(event, fields) for component, event, fields in bench.log if component == 'connector']
    assert lines[0][0] == 'reports_dropped'
    assert (lines[0][1]['n'], lines[0][1]['count'], lines[0][1]['why']) == (1, 1, 'memory_full')
    assert [fields['n'] for _event, fields in lines[1:]] == list(range(3, 32))


def test_reports_and_printer_messages_made_interleaved_both_arrive_whole_and_a_429_loses_neither(
        tmp_path):
    """The real connector's store and telemetry against the real relay: telemetry reports and
    printer messages made in one interleaved order each arrive whole and in their own order,
    none twice, though the relay answers `429` in the middle (its requests a minute set low
    for the test) and some messages were heard before the pairing."""
    story = Story(tmp_path, printer_messages=PrinterMessages(access_code='40917253'),
                  settings=RelaySettings(telemetry_requests_per_minute=2))
    story.link.connect()
    story.mqtt.attempt_connects()
    story.mqtt._client.suppress_exceptions = True   # as the link sets it on the real client
    sent = []

    def printer_says(i):
        if i % 7 == 3:
            payload = b'"not an object %d"' % i   # travels as raw_base64
        else:
            payload = json.dumps({'print': {'sequence_id': str(i), 'mc_percent': i},
                                  'other': {'n': i}}).encode()
        sent.append(payload)
        story.mqtt.delivers(payload)

    for i in range(5):                            # heard before the pairing: held, not sent
        printer_says(i)
    story.tick()
    assert [e for c, e, _f in story.bench.log if e == 'printer_message'] == []
    assert story.relay.pair(ALEX, 'B6MQ-DN77').status == 201
    story.ticks(31)                               # the next offer collects the token
    for i in range(5, 45):
        printer_says(i)
        story.telemetry.note('computer_slept', slept_s=i)
        story.tick()
    story.ticks(180)

    limited = [f for c, e, f in story.bench.log if e == 'connector_request'
               and f['route'] == 'telemetry' and f['status'] == 429]
    assert limited, 'the test means a 429 in the middle'
    kept = [f for c, e, f in story.bench.log if (c, e) == ('connector', 'printer_message')]
    assert [f['seq'] for f in kept] == list(range(1, len(sent) + 1))
    for fields, payload in zip(kept, sent):
        assert fields['bytes'] == len(payload)
        assert (fields['connector'], fields['group'], fields['boot']) == (CONNECTOR, GROUP,
                                                                          'b71c0e2a')
        if 'message' in fields:
            assert fields['message'] == json.loads(payload)
        else:
            assert base64.b64decode(fields['raw_base64']) == payload
    slept = [f['slept_s'] for c, e, f in story.bench.log
             if (c, e) == ('connector', 'computer_slept')]
    assert slept == list(range(5, 45))
    assert story.telemetry.printer_messages.held_bytes() == 0
    assert [e for c, e, _f in story.bench.log if e == 'printer_messages_dropped'] == []


class RestartingSession:
    """The connector's session to the front server's address, which a restart moves to a new
    process: the relay's marks of what it took were in the old one's memory."""

    def __init__(self, app):
        self.current = InProcessSession(app)

    def use_app(self, app):
        self.current = InProcessSession(app)

    def post(self, url, **kwargs):
        return self.current.post(url, **kwargs)

    def get(self, url, **kwargs):
        return self.current.get(url, **kwargs)


@pytest.mark.parametrize('restart_after', [1, 2, 3])
def test_across_a_restart_of_the_front_server_no_printer_message_is_lost_or_kept_twice(
        tmp_path, restart_after):
    """A paired connector passes on the printer's messages while the front server restarts
    after its `restart_after`-th telemetry request that carried some: the new relay starts
    with no mark, and still every message is written once, in the order the printer sent it,
    some by each process, under the connector's one boot."""
    story = Story(tmp_path, printer_messages=PrinterMessages(access_code='40917253'))
    session = RestartingSession(story.relay.connector_app)
    story.client._session = session
    story.link.connect()
    story.mqtt.attempt_connects()
    story.mqtt._client.suppress_exceptions = True   # as the link sets it on the real client
    story.tick()                                  # the code offered
    assert story.relay.pair(ALEX, 'B6MQ-DN77').status == 201
    story.ticks(31)                               # the next offer collects the token
    benches = [story.bench]
    sent = []
    carried = 0

    def told_through():
        return [f for c, e, f in story.bench.log if e == 'connector_request'
                and f['route'] == 'telemetry' and f.get('printer_messages')]

    for i in range(40):
        payload = json.dumps({'print': {'sequence_id': str(i), 'mc_percent': i}}).encode()
        sent.append(payload)
        story.mqtt.delivers(payload)
        story.tick()
        if len(benches) == 1 and len(told_through()) >= restart_after:
            carried = len(told_through())
            story.relay.stop()                    # the deploy: the old process stops,
            story.bench = story.bench.restarted()  # the new one answers on the same store
            story.relay = story.bench.relay
            session.use_app(story.relay.connector_app)
            benches.append(story.bench)
    story.ticks(120)

    assert len(benches) == 2 and carried >= restart_after
    kept = [f for bench in benches for c, e, f in bench.log if (c, e) == ('connector', 'printer_message')]
    first = [f for c, e, f in benches[0].log if (c, e) == ('connector', 'printer_message')]
    second = [f for c, e, f in benches[1].log if (c, e) == ('connector', 'printer_message')]
    assert first and second, 'each process of the front server keeps some'
    assert len({f['boot'] for f in kept}) == 1
    by_seq = sorted(kept, key=lambda f: f['seq'])
    assert [f['seq'] for f in by_seq] == list(range(1, len(sent) + 1))
    assert [f['message'] for f in by_seq] == [json.loads(p) for p in sent]
    assert story.telemetry.printer_messages.held_bytes() == 0


def test_the_relays_filter_reaches_the_connector_and_its_count_reaches_the_log(tmp_path):
    """The two halves agree on the filter's names: the real relay's table, sent at the sync,
    makes the real connector leave out a message changed only in a temperature, and the
    count of it is on the next `printer_message` line."""
    story = Story(tmp_path, printer_messages=PrinterMessages(access_code='40917253'))
    story.link.connect()
    story.mqtt.attempt_connects()
    story.mqtt._client.suppress_exceptions = True
    story.tick()
    assert story.relay.pair(ALEX, 'B6MQ-DN77').status == 201
    story.ticks(31)                               # paired, and told yes with the filter
    for temper, state in ((20.0, 'FINISH'), (21.0, 'FINISH'), (22.0, 'FINISH'),
                          (22.0, 'IDLE')):
        story.mqtt.delivers(json.dumps({'print': {'command': 'push_status',
                                                  'gcode_state': state,
                                                  'nozzle_temper': temper}}).encode())
        story.tick()
    story.ticks(12)
    kept = [f for c, e, f in story.bench.log if (c, e) == ('connector', 'printer_message')
            and f['message'].get('print', {}).get('command') == 'push_status'
            and 'nozzle_temper' in f['message']['print']]
    assert [(f['message']['print']['gcode_state'], f.get('unchanged_left_out'))
            for f in kept] == [('FINISH', None), ('IDLE', 2)]
