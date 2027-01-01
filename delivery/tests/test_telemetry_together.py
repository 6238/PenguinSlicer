"""Connector telemetry with both halves together (README-details.md, "Connector telemetry"): one
connector's story, end to end, read from the log alone.

A connector's process (harness/) with its reports on talks to the contract's Relay
(`relay.connector_app`) through an in-process session; the test plays the steps of its
connection to the printer in order. A
connector starts, is paired, has its printer added, cannot reach it, reaches it, loses it and
gets it back, receives a delivery job, and fails at the upload with an exception. The test then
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
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_relay import RelaySettings

import connector_fakes
import joined_steps
from harness import Connector, Messages
from harness.connector import model_answer
from link_faults import CountingPrinter
from service_fakes import ALEX, GROUP, H2S_SERIAL, Bench, sliced_file
from together.transport import InProcessSession

BASE = 'https://relay.test'
CONNECTOR = 'd3f8a61c09b27e450'
#: The three values typed for the story's printer (made up).
VALUES = {'serial': H2S_SERIAL, 'address': '192.168.1.40', 'access_code': '40917253'}
DATA = b'a sliced file, all of it'
#: What the connection to the printer goes through when it is made, and when it is refused.
CONNECTS = [{'connecting': True}, {'connected': True, 'tls_version': 'TLSv1.2'}]
REFUSED = [{'connecting': True}, {'failed': 'refused', 'next_try_s': 1}]
FIXTURE = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'relay', 'tests',
                                        'fixtures', 'telemetry', 'scripted-run.json'))
#: The connector's lines beside the story's reports: its notes, and the printer's messages.
NOT_THE_STORY = ('note', 'printer_message')
#: The fields not compared with the scripted run's file: those that measure time, which
#: differ from one run of a real connector to another, and an error's `where` and `trace`,
#: whose line numbers move with every change to the code and differ in another language.
IGNORED = {'took_ms', 'after_ms', 'after_gate_ms', 'for_s', 'ran_s', 'connected_s',
           'out_of_reach_s', 'last_document_age_s', 'next_try_s', 'slept_s', 'asked_s',
           'took_s', 'since', 'where', 'trace',
           # On every line, from the request's User-Agent: the head's, not the report's own.
           'code_of'}


class Story:
    """One relay on fakes and one connector's process that sends its reports, whose printer says
    only what the test plays."""

    def __init__(self, tmp_path, *, settings=None):
        self.bench = Bench(settings=settings)
        self.relay = self.bench.relay
        self.wall = self.bench.clock
        self.mono = connector_fakes.FakeClock()
        self.home = tmp_path / 'home'
        self.home.mkdir()
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR),
                        path=str(self.home / 'config.toml'))
        pairing.save_code(str(self.home / 'pairing-code.json'), 'B6MQDN77')    # what `pair` wrote
        (self.home / 'running').write_text('running')     # the earlier run was cut off
        self.told = []
        self.heard = Messages(self, CountingPrinter(self), serial=VALUES['serial'])
        self.heard.silent = True
        self.loop = Connector(
            self.home, InProcessSession(self.relay.connector_app), now=self.mono, wall=self,
            sleep=self.advance, printers=[self.heard], rand=[0.0],
            sends=lambda path, body: self.told.append((path, body)),
            answers={'upload': self.upload},
            reports={'boot': 'b71c0e2a', 'platform': {
                'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
                'runtime': 'CPython 3.12.7'}})

    def __call__(self):
        return self.wall.now()

    def upload(self, **_asked):
        """The upload fails inside the connector: a fault of its own, not one of the network."""
        return {'fault': {'kind': 'TypeError',
                          'message': "'NoneType' object is not subscriptable"}}

    def paired(self):
        """The code offered (the story's first tick), typed on the page, collected at the
        next offer."""
        assert self.relay.pair_connector(ALEX, 'B6MQ-DN77', 'Shop').status == 201
        self.ticks(31)

    def added(self):
        """The printer added on the page, handed out, checked and written: the connector
        begins to connect to it."""
        assert self.relay.add_printer(ALEX, CONNECTOR, 'Shop H2S', dict(VALUES),
                                      joined_steps.ADDITION).status == 202
        for _ in range(10):
            self.tick()
            if self.loop.settings.printers:
                return
        raise AssertionError('the printer was never added')

    def printer(self, *events):
        """What the connection to the printer goes through, heard at the next tick."""
        self.heard.more.extend(events)

    def printer_sends(self, payload):
        self.printer({'raw': base64.b64encode(payload).decode()})

    def advance(self, seconds):
        self.wall.advance(seconds)
        self.mono.advance(seconds)

    def tick(self, seconds=1):
        self.advance(seconds)
        self.loop.tick()

    def ticks(self, count, seconds=1):
        for _ in range(count):
            self.tick(seconds)

    def lines_of_reports(self):
        """The event and the fields of each report the relay wrote to the log."""
        return [(event, fields) for component, event, fields in self.bench.log
                if component == 'connector' and event != 'printer_message']


def test_one_connectors_story_end_to_end_read_from_the_log_alone(tmp_path):
    story = Story(tmp_path)
    story.tick()                                  # telemetry at once; the code offered
    story.ticks(12)                               # telemetry's next request, before pairing
    story.paired()                                # the next offer collects the token
    story.added()                                 # the printer's link starts connecting
    story.printer(*REFUSED)
    story.tick()
    story.printer(*REFUSED)
    story.tick()
    story.printer(*CONNECTS, {'message': model_answer('H2S')})
    story.tick(2)
    story.ticks(12)
    # The printer goes away for a while, and comes back.
    story.advance(600)
    story.printer({'connected': False, 'why': 'Keep alive timeout'})
    story.tick(0)
    story.printer(*CONNECTS)
    story.tick(45)
    story.ticks(12)
    # A user sends a print; the connector takes it, fetches it, and the upload fails inside
    # the printer library.
    sliced = sliced_file('5e2b8c19', user=ALEX, data=DATA)
    story.bench.files.add(sliced, DATA)
    story.printer({'message': {'print': connector_fakes.H2S['idle']}})     # whole and fresh
    story.tick()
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
            if component == 'connector' and event not in NOT_THE_STORY] == [
        'connector_started', 'pairing_offered', 'printer_connecting', 'printer_connect_failed',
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
    # Before pairing, its reports name no Onshape group: its start and its code offered.
    before = by_event[('connector', 'connector_started')] + \
        by_event[('connector', 'pairing_offered')]
    assert [(f['verified'], f['group']) for f in before] == [(False, None), (False, None)]
    # Why it could not reach the printer added at first: refused, twice.
    refused = by_event[('connector', 'printer_connect_failed')]
    assert [(f['reason'], f['verified'], f['group']) for f in refused] == [
        ('refused', True, GROUP), ('refused', True, GROUP)]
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
    assert error['where']
    if story.loop.connector == 'python':
        assert error['where'].startswith('penguin_delivery_connector.printer:upload:')
    [ended] = by_event[('connector', 'job_ended')]
    assert (ended['ok'], ended['code'], ended['stage']) == (False, 'delivery.job_failed',
                                                            'uploading')
    # The removal of what the upload may have left says what the printer answered.
    assert by_event[('connector', 'file_removed')][0]['detail']
    [relay_end] = by_event[('relay', 'delivery_ended')]
    assert relay_end['ended'] == 'failed' and relay_end['delivery'] == delivery
    # Read in order of the server's clock, then of n within one boot: the connector's own
    # clock and the server's sit side by side on every line.
    reports = [f for c, e, f in lines if c == 'connector' and e != 'printer_message']
    assert [f['n'] for f in reports] == sorted(f['n'] for f in reports)
    assert all(f['boot'] == 'b71c0e2a' and f['connector_time'].endswith('Z') for f in reports)

    # -- the scripted run's reports, as the fixture file has them ------------------------
    with open(FIXTURE, encoding='utf-8') as handle:
        expected = json.load(handle)['reports']
    sent = [{'event': event, 'fields': {k: v for k, v in fields.items()
                                        if k in tm.EVENTS[event][2] and k not in IGNORED}}
            for component, event, fields in story.bench.log
            if component == 'connector' and event not in NOT_THE_STORY]
    # The file's run knew its printer's model at its start; a connector whose printer comes
    # later says none.
    assert expected[0]['fields'].pop('printer_model') == 'H2S'
    for report in expected:
        report['fields'] = {k: v for k, v in report['fields'].items() if k not in IGNORED}
    expected = [dict(r, fields={k: (delivery if v == '<delivery>' else v)
                                for k, v in r['fields'].items()}) for r in expected]
    assert sent == expected


def test_a_full_memorys_drop_is_the_first_line_the_relay_writes_of_the_next_request(tmp_path):
    """A connector whose memory of 500 reports overflowed says so in a `reports_dropped` that
    takes the first dropped report's `n`, so it is the first line the relay writes of the next
    request, and is not skipped as a repeat."""
    story = Story(tmp_path)
    story.tick()
    story.paired()
    story.added()
    story.printer(*CONNECTS)
    story.ticks(30)                               # every report so far is sent
    before = story.lines_of_reports()
    story.printer(*REFUSED * 260)                 # 520 reports before the next request
    story.tick()
    story.ticks(12)
    lines = story.lines_of_reports()[len(before):]
    event, dropped = lines[0]
    assert (event, dropped['why'], dropped['n']) == ('reports_dropped', 'memory_full',
                                                     before[-1][1]['n'] + 1)
    assert dropped['count'] == 20
    # The reports kept go on from there, in order, with none left out: one more made room for
    # the report that says so.
    kept = [fields['n'] for _event, fields in lines[1:]]
    assert kept[0] == dropped['n'] + dropped['count'] + 1
    assert kept == list(range(kept[0], kept[-1] + 1))


def test_reports_and_printer_messages_made_interleaved_both_arrive_whole_and_a_429_loses_neither(
        tmp_path):
    """The real connector's store and telemetry against the real relay: telemetry reports and
    printer messages made in one interleaved order each arrive whole and in their own order,
    none twice, though the relay answers `429` in the middle (its requests a minute set low
    for the test). (A printer is added only once its connector is paired, so none of its
    messages can be heard before the pairing here; the store's holding of those is
    test_connector_printer_messages.py's.)"""
    story = Story(tmp_path, settings=RelaySettings(telemetry_requests_per_minute=2))
    story.tick()                                  # the code offered
    story.paired()
    story.added()
    story.printer(*CONNECTS)
    sent = []

    def printer_says(i):
        if i % 7 == 3:
            payload = b'"not an object %d"' % i   # travels as raw_base64
        else:
            payload = json.dumps({'print': {'sequence_id': str(i), 'mc_percent': i},
                                  'other': {'n': i}}).encode()
        sent.append(payload)
        story.printer_sends(payload)

    for i in range(5):                            # heard together, before a request
        printer_says(i)
    for i in range(5, 45):
        printer_says(i)
        story.printer({'connecting': True})       # a report of its own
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
    tries = [f['attempt'] for c, e, f in story.bench.log
             if (c, e) == ('connector', 'printer_connecting')]
    assert tries == [1, *range(1, 41)]            # the one that connected, then forty
    assert [e for c, e, _f in story.bench.log if e == 'printer_messages_dropped'] == []


@pytest.mark.parametrize('restart_after', [1, 2, 3])
def test_across_a_restart_of_the_front_server_no_printer_message_is_lost_or_kept_twice(
        tmp_path, restart_after):
    """A paired connector passes on the printer's messages while the front server restarts
    after its `restart_after`-th telemetry request that carried some: the new relay starts
    with no mark, and still every message is written once, in the order the printer sent it,
    some by each process, under the connector's one boot."""
    story = Story(tmp_path)
    story.tick()                                  # the code offered
    story.paired()                                # the next offer collects the token
    story.added()
    story.printer(*CONNECTS)
    benches = [story.bench]
    sent = []
    carried = 0

    def told_through():
        return [f for c, e, f in story.bench.log if e == 'connector_request'
                and f['route'] == 'telemetry' and f.get('printer_messages')]

    for i in range(40):
        payload = json.dumps({'print': {'sequence_id': str(i), 'mc_percent': i}}).encode()
        sent.append(payload)
        story.printer_sends(payload)
        story.tick()
        if len(benches) == 1 and len(told_through()) >= restart_after:
            carried = len(told_through())
            story.relay.stop()                    # the deploy: the old process stops,
            story.bench = story.bench.restarted()  # the new one answers on the same store
            story.relay = story.bench.relay
            story.loop.session = InProcessSession(story.relay.connector_app)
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


def test_the_relays_filter_reaches_the_connector_and_its_count_reaches_the_log(tmp_path):
    """The two halves agree on the filter's names: the real relay's table, sent at the sync,
    makes the real connector leave out a message changed only in a temperature, and the
    count of it is on the next `printer_message` line."""
    story = Story(tmp_path)
    story.tick()
    story.paired()                                # paired, and told yes with the filter
    story.added()
    story.printer(*CONNECTS)
    for temper, state in ((20.0, 'FINISH'), (21.0, 'FINISH'), (22.0, 'FINISH'),
                          (22.0, 'IDLE')):
        story.printer_sends(json.dumps({'print': {'command': 'push_status',
                                                  'gcode_state': state,
                                                  'nozzle_temper': temper}}).encode())
        story.tick()
    story.ticks(12)
    kept = [f for c, e, f in story.bench.log if (c, e) == ('connector', 'printer_message')
            and f['message'].get('print', {}).get('command') == 'push_status'
            and 'nozzle_temper' in f['message']['print']]
    assert [(f['message']['print']['gcode_state'], f.get('unchanged_left_out'))
            for f in kept] == [('FINISH', None), ('IDLE', 2)]
