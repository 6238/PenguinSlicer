"""The connector sends the printer's messages (T3.7; contracts/connector-relay.md, "To be
built": printer messages in the telemetry request, their acknowledgement, the event
`printer_messages_dropped` and telemetry's limits).

Built against the contract's shape for what the relay answers, with a fake relay: the
relay's side is another track's. Fake clocks throughout; nothing sleeps."""

import base64
import json
import os
from datetime import datetime, timezone

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import retrying
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.printer_messages import (ACCESS_CODE_MARK, MAX_ENTRY_BYTES,
                                                         PrinterMessages)
from penguin_delivery_connector.relay_client import RelayClient, RelayUnreachable

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt, FakePrinter, FakeRelay

ACCESS_CODE = '40917253'
TOKEN = 'eyJkYWVtb24iOiJkM2Y4YTYxYzA5YjI3ZTQ1MCJ9.signed-token'
CONNECTOR = 'd3f8a61c09b27e450'
WALL = datetime(2026, 11, 28, 18, 12, 41, 204000, tzinfo=timezone.utc).timestamp()
EXAMPLES = os.path.normpath(os.path.join(
    os.path.dirname(__file__), '..', '..', '..', 'contracts', 'examples',
    'connector-relay'))


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as handle:
        return json.load(handle)


class MessagesRelay(FakeRelay):
    """A fake relay of the contract's shape for printer messages: it lists the abilities it
    is given, answers each sync with `printer_messages` as set, and accepts each telemetry
    request through its last report and its last printer message, unless a test queued
    answers of its own (`('accepted', through, printer_messages_through)`, an outcome of
    two, or an exception)."""

    def __init__(self, token=TOKEN, abilities=('printer_messages',)):
        super().__init__(token=token)
        self.relays_abilities = frozenset(abilities)
        self.printer_messages_through = None
        self.send_messages = True
        self.taken = []            # every printer message entry taken, in order taken

    def relay_can(self, ability):
        return ability in self.relays_abilities

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        self.syncs.append(snapshot)
        return {'job': None, 'holds': False, 'stopping': False, 'token': None,
                'printer_messages': self.send_messages}

    def telemetry(self, body, *, token=None):
        self.printer_messages_through = None
        self.telemetry_bodies.append((json.loads(json.dumps(body)), token))
        entries = body.get('printer_messages', [])
        if self.telemetry_answers:
            answer = self.telemetry_answers.pop(0)
            if callable(answer):
                answer = answer(body)       # runs while the request is in flight
            if isinstance(answer, BaseException):
                raise answer
            if len(answer) == 3:
                outcome, through, marked = answer
                self.printer_messages_through = marked
                self.taken += [e for e in entries if e['seq'] <= marked]
                return outcome, through
            return answer
        mark = max([e['seq'] for e in self.taken] + [0])
        self.taken += [e for e in entries if e['seq'] > mark]
        if entries:
            self.printer_messages_through = entries[-1]['seq']
        return 'accepted', body['reports'][-1]['n'] if body['reports'] else 0


class Rig:
    """A store, telemetry and a relay of the contract's shape, on fake clocks."""

    def __init__(self, *, token=TOKEN, abilities=('printer_messages',), max_bytes=None,
                 access_code=ACCESS_CODE):
        self.clock = FakeClock()
        offset = WALL - self.clock()
        self.wall = lambda: self.clock() + offset
        self.relay = MessagesRelay(token=token, abilities=abilities)
        self.store = (PrinterMessages(access_code=access_code, clock=self.clock)
                      if max_bytes is None
                      else PrinterMessages(max_bytes=max_bytes, access_code=access_code,
                                           clock=self.clock))
        self.config = cfg.ConnectorConfig(backend_url='https://relay.test',
                                          connector_id=CONNECTOR, printer_ip='192.168.1.40',
                                          printer_serial='01P00A', access_code=access_code,
                                          token=token or '')
        self.telemetry = tm.Telemetry(
            self.relay, self.config, clock=self.clock, wall=self.wall,
            rand=lambda: 0.0, boot='b71c0e2a',
            platform={'os': 'Linux', 'os_version': '6.8.0', 'machine': 'x86_64',
                      'runtime': 'CPython 3.11.9'},
            printer_messages=self.store)

    def hear(self, payload):
        if isinstance(payload, dict):
            payload = json.dumps(payload).encode()
        self.store.arrived(payload, self.wall())

    def send(self):
        """One request when due, then ten seconds on."""
        sent = self.telemetry.send_due()
        self.clock.advance(tm.EVERY_S)
        return sent

    def bodies(self):
        return [body for body, _token in self.relay.telemetry_bodies]

    def sent_entries(self):
        return [e for body in self.bodies() for e in body.get('printer_messages', [])]


@pytest.fixture
def rig():
    return Rig()


def status(n):
    return {'print': {'command': 'push_status', 'msg': 1, 'sequence_id': str(n),
                      'mc_percent': n % 100}}


# -- the entries -----------------------------------------------------------------------

def test_a_printer_message_is_sent_as_the_object_the_printer_sent_with_its_time_and_seq(rig):
    document = example('telemetry-printer-messages.json')['printer_messages'][0]['message']
    payload = json.dumps(document).encode()
    rig.store.told(True)
    rig.hear(payload)
    rig.send()
    [body] = rig.bodies()
    assert body['printer_messages'] == [{'seq': 1, 'at': '2026-11-28T18:12:41.204Z',
                                         'bytes': len(payload), 'message': document}]
    assert rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES) == []      # acknowledged, forgotten


def test_the_request_has_the_contracts_keys(rig):
    """Every key of the contract's example request, and no other, at each key path."""
    want = example('telemetry-printer-messages.json')
    rig.telemetry.note('printer_connected', attempt=4, took_ms=412, tls_version='TLSv1.2')
    rig.store.told(True, example('sync-answer-idle.json')['printer_messages_filter'])
    rig.hear(want['printer_messages'][0]['message'])
    rig.hear(b'\x00\x13\xffpush_status?')
    rig.hear(want['printer_messages'][0]['message'])        # unchanged: left out
    rig.hear({'system': {'access_code': ACCESS_CODE}})
    rig.send()
    [body] = rig.bodies()
    assert set(body) == set(want)
    keys = set().union(*(set(e) for e in body['printer_messages']))
    assert keys == set().union(*(set(e) for e in want['printer_messages']))
    assert base64.b64decode(body['printer_messages'][1]['raw_base64']) == \
        b'\x00\x13\xffpush_status?'


def test_messages_heard_before_the_first_sync_answer_are_sent_once_it_says_yes(rig):
    """The printer's whole report after the connection arrives before the first sync's
    answer: held, not sent, then sent once the answer says yes."""
    whole = {'print': {'command': 'push_status', 'gcode_state': 'IDLE', 'mc_percent': 0,
                       'ams': {'ams': []}, 'hms': []}}
    rig.hear(whole)
    rig.hear(status(1))
    rig.telemetry.note('computer_slept', slept_s=40)
    rig.send()
    assert 'printer_messages' not in rig.bodies()[0]
    loop = rl.RunLoop(rig.config, rig.relay, FakePrinter(), clock=rig.clock,
                      sleep=rig.clock.sleep, log=lambda *a: None, rand=lambda: 0.0,
                      executor=rl.InlineExecutor(), telemetry=rig.telemetry,
                      download_dir=None)
    loop._post_sync({'state': 'idle'}, None)
    rig.send()
    assert [e['seq'] for e in rig.sent_entries()] == [1, 2]
    assert rig.sent_entries()[0]['message'] == whole


def test_messages_heard_before_the_pairing_are_sent_after_it_and_none_before():
    rig = Rig(token=None)
    rig.hear(status(1))
    rig.store.told(True)              # even told yes, a connector with no token sends none
    rig.telemetry.note('pairing_offered', code_valid_s=600)
    rig.send()
    assert 'printer_messages' not in rig.bodies()[0]
    assert rig.relay.telemetry_bodies[0][1] is None
    rig.relay.token = TOKEN           # paired
    rig.hear(status(2))
    rig.send()
    assert [e['seq'] for e in rig.sent_entries()] == [1, 2]
    assert rig.relay.telemetry_bodies[1][1] == TOKEN


def test_a_sync_answer_without_printer_messages_or_from_the_relay_client_is_no(rig):
    rig.hear(status(1))
    rig.relay.send_messages = None                 # an answer that leaves it out
    loop = rl.RunLoop(rig.config, rig.relay, FakePrinter(), clock=rig.clock,
                      sleep=rig.clock.sleep, log=lambda *a: None, rand=lambda: 0.0,
                      executor=rl.InlineExecutor(), telemetry=rig.telemetry)
    loop._post_sync({'state': 'idle'}, None)
    rig.store.told(True)
    assert rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES) == []     # discarded by the no


def test_while_told_no_nothing_is_held_and_no_dropped_report_is_made(rig):
    rig.hear(status(1))
    rig.store.told(False)
    for n in range(2, 50):
        rig.hear(status(n))
    rig.hear(b'x' * (MAX_ENTRY_BYTES + 1))
    assert rig.store.held_bytes() == 0
    assert rig.store.dropped() is None
    rig.store.told(True)
    assert rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES) == []
    assert rig.telemetry.due() is False
    rig.hear(status(99))
    assert len(rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)) == 1


# -- the relay's filter ----------------------------------------------------------------

FILTER = {'ignored_paths': ['print.nozzle_temper', 'print.device.extruder.info[].temp',
                            'print.wifi_signal'],
          'pass_on_every_s': 60}


def idle(temper=20.0, extruders=(18, 19), state='FINISH', **more):
    return {'print': {'command': 'push_status', 'gcode_state': state, 'stg_cur': -1,
                      'nozzle_temper': temper, 'wifi_signal': '-60dBm',
                      'device': {'extruder': {'info': [{'id': n, 'temp': t}
                                                       for n, t in enumerate(extruders)]}},
                      **more}}


def held(rig):
    return rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)


def test_a_message_changed_only_in_an_ignored_path_is_left_out_and_counted_on_the_next(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle())
    rig.hear(idle())                                        # the same
    rig.hear(idle(temper=21.0, extruders=(19, 18)))         # only ignored paths moved
    rig.hear(idle(wifi_signal='-61dBm'))                    # added key at an ignored path
    rig.hear(idle(state='IDLE'))                            # a change that matters
    rig.hear(idle(state='IDLE'))
    entries = held(rig)
    assert [e['seq'] for e in entries] == [1, 2]            # seq counts what is passed on
    assert 'unchanged_left_out' not in entries[0]
    assert entries[1]['unchanged_left_out'] == 3
    assert entries[1]['message'] == idle(state='IDLE')      # passed on whole


def test_a_path_not_ignored_that_changes_passes_the_message_on(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle())
    rig.hear(idle(extruders=(18, 19, 20)))      # a third extruder: its `id` is not ignored
    rig.hear(idle(print_error=0))
    assert len(held(rig)) == 3


def test_a_message_of_another_kind_in_between_hides_no_repeat(rig):
    rig.store.told(True, FILTER)
    answer = {'print': {'command': 'stop', 'result': 'success'}}
    rig.hear(idle())
    rig.hear(answer)                            # first of its kind: passed on
    rig.hear(idle())                            # the same as the last of its own kind
    rig.hear({'info': {'command': 'get_version'}})
    rig.hear(answer)
    rig.hear(b'not json')                       # not an object: always passed on
    rig.hear(b'not json')
    kinds = [e.get('message', 'raw') for e in held(rig)]
    assert kinds == [idle(), answer, {'info': {'command': 'get_version'}}, 'raw', 'raw']
    assert held(rig)[2]['unchanged_left_out'] == 1
    assert held(rig)[3]['unchanged_left_out'] == 1


def test_one_of_each_kind_is_passed_on_at_least_every_interval_by_the_connectors_clock(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle())
    for _ in range(59):
        rig.clock.advance(1.0)
        rig.hear(idle())
    rig.clock.advance(1.0)                      # 60 s since the last passed on
    rig.hear(idle())
    rig.clock.advance(1.0)
    rig.hear(idle())
    entries = held(rig)
    assert [e['seq'] for e in entries] == [1, 2]
    assert entries[1]['unchanged_left_out'] == 59


def test_with_no_filter_every_message_is_passed_on(rig):
    rig.store.told(True)
    for _ in range(3):
        rig.hear(idle())
    assert [e['seq'] for e in held(rig)] == [1, 2, 3]
    assert not any('unchanged_left_out' in e for e in held(rig))


def test_a_new_filter_or_none_starts_afresh_and_a_no_forgets_the_count(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle())
    rig.hear(idle())
    rig.store.told(True, FILTER)                # the same filter: nothing starts again
    rig.hear(idle())
    assert len(held(rig)) == 1
    rig.store.told(True, dict(FILTER, pass_on_every_s=30))
    rig.hear(idle())                            # compared afresh: passed on
    assert held(rig)[-1]['unchanged_left_out'] == 2
    rig.hear(idle())
    rig.store.told(False)
    rig.store.told(True, FILTER)
    rig.hear(idle())
    assert held(rig)[-1] == {'seq': 3, 'at': held(rig)[-1]['at'],
                             'bytes': len(json.dumps(idle()).encode()), 'message': idle()}


def test_the_count_before_an_entry_dropped_as_too_large_goes_on_to_the_next(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle())
    rig.hear(idle())                                        # left out: 1
    rig.hear(idle(pad='x' * MAX_ENTRY_BYTES))               # passed on, dropped as too large
    rig.hear(idle(state='IDLE'))
    assert [(e['seq'], e.get('unchanged_left_out')) for e in held(rig)] == [(1, None), (3, 1)]
    assert rig.store.dropped()['reason'] == 'too_large'


def test_a_memory_drop_starts_the_comparisons_again():
    """What a repeat would be compared with may be the entry dropped: the next is passed on."""
    store = PrinterMessages(max_bytes=600, clock=lambda: 0.0)
    store.told(True, FILTER)
    for state in ('A', 'B', 'C'):
        store.arrived(json.dumps(idle(state=state)).encode(), WALL)
    store.arrived(json.dumps(idle(state='C')).encode(), WALL)
    assert store.dropped()['reason'] == 'memory'
    assert store.waiting(1 << 20)[-1]['seq'] == 4            # the repeat, passed on


def test_kinds_past_the_most_remembered_are_always_passed_on(rig):
    rig.store.told(True, FILTER)
    for _ in range(2):
        for n in range(70):
            rig.hear({f'k{n}': {'command': 'x'}})
    assert len(held(rig)) == 70 + (70 - 64)


def test_the_comparison_is_of_json_so_true_is_not_1(rig):
    rig.store.told(True, FILTER)
    rig.hear(idle(flag=1))
    rig.hear(idle(flag=True))
    rig.hear(idle(flag=1.0))
    assert len(held(rig)) == 3


@pytest.mark.parametrize('given, wrong', [
    ('everything', 'not an object'),
    ([], 'not an object'),
    ({'pass_on_every_s': 60}, 'ignored_paths is not a list'),
    ({'ignored_paths': 'print.nozzle_temper', 'pass_on_every_s': 60}, 'not a list'),
    ({'ignored_paths': ['print.x'] * 65, 'pass_on_every_s': 60}, 'more than 64'),
    ({'ignored_paths': ['p.' + 'x' * 199], 'pass_on_every_s': 60}, 'over 200 characters'),
    ({'ignored_paths': [7], 'pass_on_every_s': 60}, 'not a text'),
    ({'ignored_paths': [None], 'pass_on_every_s': 60}, 'not a text'),
    ({'ignored_paths': [''], 'pass_on_every_s': 60}, 'form'),
    ({'ignored_paths': ['print..temp'], 'pass_on_every_s': 60}, 'form'),
    ({'ignored_paths': ['print.info[0].temp'], 'pass_on_every_s': 60}, 'form'),
    ({'ignored_paths': ['print.[]'], 'pass_on_every_s': 60}, 'form'),
    ({'ignored_paths': ['print.a[]b'], 'pass_on_every_s': 60}, 'form'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': 0}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': -60}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': 3601}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': float('nan')}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': float('inf')}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': 10 ** 400}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': True}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp'], 'pass_on_every_s': '60'}, 'pass_on_every_s'),
    ({'ignored_paths': ['print.temp']}, 'pass_on_every_s'),
])
def test_a_malformed_filter_is_no_filter_and_named(rig, given, wrong):
    assert wrong in rig.store.told(True, given)
    rig.hear(idle())
    rig.hear(idle())
    assert len(held(rig)) == 2
    assert rig.store.told(True, given) is None              # named once, not at every sync


@pytest.mark.parametrize('every_s', [1, 3600, 2.5])
def test_a_filter_at_its_bounds_is_read(every_s):
    paths = ['p.' + 'x' * 198] * 63 + ['a[][].b']           # 64 paths, one of 200 characters
    assert PrinterMessages().told(True, {'ignored_paths': paths,
                                         'pass_on_every_s': every_s}) is None


def test_a_path_through_lists_of_lists_reaches_every_item(rig):
    rig.store.told(True, {'ignored_paths': ['a[][].b'], 'pass_on_every_s': 60})
    rig.hear({'a': [[{'b': 1, 'c': 1}], [{'b': 2}]]})
    rig.hear({'a': [[{'b': 5, 'c': 1}], [{'b': 6}]]})       # only `b` moved: left out
    rig.hear({'a': [[{'b': 5, 'c': 2}], [{'b': 6}]]})
    assert [e.get('unchanged_left_out') for e in held(rig)] == [None, 1]


def test_a_malformed_filter_from_the_sync_is_said_once_as_a_note(rig):
    loop = rl.RunLoop(rig.config, rig.relay, FakePrinter(), clock=rig.clock,
                      sleep=rig.clock.sleep, log=lambda *a: None, rand=lambda: 0.0,
                      executor=rl.InlineExecutor(), telemetry=rig.telemetry)
    bad = {'ignored_paths': ['print.temp'], 'pass_on_every_s': 10 ** 9}
    answer = rig.relay.sync_answer

    def with_filter(snapshot, job_progress=None, *, hold=False):
        return dict(answer(snapshot, job_progress, hold=hold), printer_messages_filter=bad)

    rig.relay.sync_answer = with_filter
    for _ in range(3):
        loop._post_sync({'state': 'idle'}, None)
    rig.hear(idle())
    rig.hear(idle())
    rig.send()
    notes = [r['fields'] for body in rig.bodies() for r in body['reports']
             if r['event'] == 'note'
             and r['fields'].get('kind') == 'printer_messages_filter_unread']
    assert len(notes) == 1 and 'pass_on_every_s' in notes[0]['reason']
    assert len(rig.sent_entries()) == 2


def test_the_relay_clients_sync_answer_hands_the_filter_on_as_sent():
    payload = example('sync-answer-idle.json')
    client = RelayClient('https://relay.test', token=TOKEN, session=Session(Answer(200, payload)))
    assert client.sync_answer({'state': 'idle'})['printer_messages_filter'] == \
        payload['printer_messages_filter']
    del payload['printer_messages_filter']                  # a relay of before the filter
    client = RelayClient('https://relay.test', token=TOKEN, session=Session(Answer(200, payload)))
    assert client.sync_answer({'state': 'idle'})['printer_messages_filter'] is None


# -- what a failure keeps --------------------------------------------------------------

def test_a_request_that_fails_after_the_entries_were_read_loses_none_and_sends_none_twice(rig):
    rig.store.told(True)
    for n in range(1, 4):
        rig.hear(status(n))

    def fails(body):
        rig.hear(status(4))          # heard while the request is out
        return RelayUnreachable('no answer')

    rig.relay.telemetry_answers = [fails]
    rig.send()
    rig.clock.advance(retrying.CEILING_S)
    rig.send()
    rig.clock.advance(retrying.CEILING_S)
    rig.send()
    first, second = rig.bodies()[:2]
    assert [e['seq'] for e in first['printer_messages']] == [1, 2, 3]
    assert [e['seq'] for e in second['printer_messages']] == [1, 2, 3, 4]
    assert [e['seq'] for e in rig.relay.taken] == [1, 2, 3, 4]       # none twice


@pytest.mark.parametrize('answer', [('rate_limited', 30.0), ('refused', None)])
def test_a_429_and_a_400_forget_no_printer_message(rig, answer):
    rig.store.told(True)
    rig.hear(status(1))
    rig.hear(status(2))
    rig.relay.telemetry_answers = [answer]
    rig.send()
    rig.clock.advance(tm.MAX_RETRY_AFTER)
    rig.send()
    first, second = rig.bodies()
    assert [e['seq'] for e in first['printer_messages']] == [1, 2]
    assert second['printer_messages'] == first['printer_messages']
    assert rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES) == []


def test_a_lost_answer_sends_the_same_seq_again(rig):
    """The relay took the entries but its answer never arrived: the same entries go again
    under the same `seq`, and the relay's mark passes over them."""
    rig.store.told(True)
    rig.hear(status(1))
    rig.relay.telemetry_answers = [RelayUnreachable('the answer was lost')]
    rig.send()
    rig.relay.taken += rig.bodies()[0]['printer_messages']      # the relay had taken it
    rig.clock.advance(retrying.CEILING_S)
    rig.send()
    first, second = rig.bodies()
    assert first['printer_messages'] == second['printer_messages']
    assert [e['seq'] for e in rig.relay.taken] == [1]


def test_an_answer_that_takes_part_forgets_only_through_its_mark(rig):
    rig.store.told(True)
    for n in range(1, 5):
        rig.hear(status(n))
    rig.relay.telemetry_answers = [('accepted', 0, 2)]
    rig.send()
    assert [e['seq'] for e in rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)] == [3, 4]


def test_an_accepted_answer_without_a_mark_forgets_no_printer_message(rig):
    rig.store.told(True)
    rig.hear(status(1))
    rig.relay.telemetry_answers = [('accepted', 0)]
    rig.send()
    assert [e['seq'] for e in rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)] == [1]


# -- volume and limits -----------------------------------------------------------------

def test_twenty_messages_a_second_for_a_minute_reach_the_relay_with_none_dropped(rig):
    rig.store.told(True)
    filler = 'x' * 1900
    heard = 0
    for _second in range(60):
        for _ in range(20):
            heard += 1
            rig.hear({'print': {'sequence_id': str(heard), 'pad': filler}})
        rig.clock.advance(1)
        rig.telemetry.send_due()
    for _ in range(6):
        rig.send()
    assert [e['seq'] for e in rig.relay.taken] == list(range(1, 1201))
    assert all(1900 < e['bytes'] < 2100 for e in rig.relay.taken)
    assert rig.store.dropped() is None
    assert 'printer_messages_dropped' not in [r['event'] for b in rig.bodies()
                                              for r in b['reports']]


def _payload_of_entry_size(size, rig):
    """A message whose entry serialises to exactly `size` bytes: its pad is one byte of the
    entry for each character."""
    def payload(pad):
        return json.dumps({'print': {'pad': 'y' * pad}}).encode()

    probe = PrinterMessages()
    probe.told(True)
    near = 200_000                   # `bytes` has as many digits as at the size sought
    probe.arrived(payload(near), rig.wall())
    pad = near + size - len(json.dumps(probe.waiting(1 << 30)[0]))
    return payload(pad), payload(pad + 1)


def test_a_message_of_the_largest_size_is_sent_and_one_byte_more_is_dropped_and_said(rig):
    rig.store.told(True)
    largest, larger = _payload_of_entry_size(MAX_ENTRY_BYTES, rig)
    rig.hear(largest)
    rig.hear(larger)
    rig.send()
    [body] = rig.bodies()
    assert [e['seq'] for e in body['printer_messages']] == [1]
    assert len(json.dumps(body['printer_messages'][0])) == MAX_ENTRY_BYTES
    [dropped] = [r for r in body['reports'] if r['event'] == 'printer_messages_dropped']
    assert dropped['fields'] == {'count': 1, 'bytes': len(largest) + 1, 'reason': 'too_large'}
    assert dropped['level'] == 'warning'


def test_a_long_silence_of_the_server_drops_the_oldest_printer_messages_first_and_says_how_many():
    """The server out of reach long enough for the held messages to pass the store's bound:
    the oldest go first, counted in one report; the telemetry reports are kept, so that the
    silence happened is not lost."""
    rig = Rig(max_bytes=5_000)
    rig.store.told(True)
    rig.relay.telemetry_answers = [RelayUnreachable('no answer')] * 30
    for n in range(1, 101):
        rig.hear(status(n))
        rig.telemetry.note('computer_slept', slept_s=n)
        rig.clock.advance(1)
        rig.telemetry.send_due()
    rig.relay.telemetry_answers = []
    rig.clock.advance(retrying.CEILING_S)
    while rig.send():
        pass
    seqs = [e['seq'] for e in rig.relay.taken]
    assert seqs == sorted(seqs) and seqs[-1] == 100 and seqs[0] > 1
    # A failed request's reports go again: each report once, by its number.
    reports = list({r['n']: r for b in rig.bodies() for r in b['reports']}.values())
    dropped = [r['fields'] for r in reports if r['event'] == 'printer_messages_dropped']
    assert sum(f['count'] for f in dropped) == seqs[0] - 1
    assert {f['reason'] for f in dropped} == {'memory'}
    slept = sorted({r['fields']['slept_s'] for r in reports if r['event'] == 'computer_slept'})
    assert slept == list(range(1, 101))


def test_a_silence_longer_than_the_reports_memory_with_the_store_full_keeps_the_early_reports():
    """The store full and a message a second, polled every second, for longer than the
    reports' memory holds reports: drops are said once per request made, not once per poll,
    so the reports from the start of the silence are still there to send."""
    rig = Rig(max_bytes=2_000)
    rig.store.told(True)
    rig.relay.telemetry_answers = [RelayUnreachable('no answer')] * 10_000
    rig.telemetry.note('computer_slept', slept_s=7)
    for second in range(tm.QUEUE_REPORTS * 3):
        rig.hear({'print': {'n': second, 'pad': 'x' * 200}})
        rig.telemetry.send_due()
        rig.clock.advance(1)
    queued = rig.telemetry.pending()
    assert queued[0]['event'] == 'computer_slept'
    said = [r for r in queued if r['event'] == 'printer_messages_dropped']
    assert 0 < len(said) <= len(rig.relay.telemetry_bodies)
    assert 'memory_full' not in rig.telemetry._dropped


# -- the access code -------------------------------------------------------------------

def test_the_access_code_inside_a_message_is_replaced_and_marked(rig):
    rig.store.told(True)
    rig.hear({'system': {'command': 'get_access_code', 'access_code': ACCESS_CODE,
                         'note': f'code is {ACCESS_CODE}.', ACCESS_CODE: 'as a key',
                         'as_number': int(ACCESS_CODE), 'list': [int(ACCESS_CODE), 7],
                         'as_float': float(ACCESS_CODE), 'other': 40917254}})
    rig.hear(b'{"system": {"as_exponent": 4.0917253e7}}')
    rig.hear(status(1))
    [first, exponent, second] = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert exponent['message'] == {'system': {'as_exponent': ACCESS_CODE_MARK}}
    assert exponent['access_code_found'] is True
    assert first['access_code_found'] is True
    system = first['message']['system']
    assert system['access_code'] == ACCESS_CODE_MARK
    assert system['note'] == f'code is {ACCESS_CODE_MARK}.'
    assert system[ACCESS_CODE_MARK] == 'as a key'
    assert system['as_number'] == ACCESS_CODE_MARK
    assert system['list'] == [ACCESS_CODE_MARK, 7] and system['other'] == 40917254
    assert system['as_float'] == ACCESS_CODE_MARK
    assert ACCESS_CODE not in json.dumps(first)
    assert 'access_code_found' not in second


def test_the_access_code_inside_a_payload_that_is_not_json_is_replaced_in_its_bytes_and_marked(rig):
    rig.store.told(True)
    payload = b'\xff garbled ' + ACCESS_CODE.encode() + b' end'
    rig.hear(payload)
    [entry] = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert entry['access_code_found'] is True
    assert entry['bytes'] == len(payload)
    assert base64.b64decode(entry['raw_base64']) == \
        b'\xff garbled ' + ACCESS_CODE_MARK.encode() + b' end'


def test_bytes_that_are_not_utf8_travel_as_base64(rig):
    rig.store.told(True)
    for payload in (b'\xc3\x28{"a": 1}', b'[1, 2]', b'"text"', b'{"a": NaN}', b''):
        rig.hear(payload)
    entries = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert [base64.b64decode(e['raw_base64']) for e in entries] == \
        [b'\xc3\x28{"a": 1}', b'[1, 2]', b'"text"', b'{"a": NaN}', b'']
    assert all('message' not in e for e in entries)


def test_a_number_past_a_doubles_range_travels_as_base64_and_the_request_still_serialises(rig):
    """`1e999` parses to an infinity, which no JSON body may hold: held as a `message` it
    would stop every later request at serialising."""
    import requests
    rig.store.told(True)
    payload = b'{"print": {"nozzle_temper": 1e999}}'
    rig.hear(payload)
    [entry] = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert 'message' not in entry
    assert base64.b64decode(entry['raw_base64']) == payload
    requests.Request('POST', 'https://relay.test/printer/telemetry',
                     json={'printer_messages': [entry]}).prepare()


def nested(depth):
    """A JSON object of `depth` levels of objects, the outermost counted."""
    return (b'{"a":' * depth) + b'1' + (b'}' * depth)


def test_a_message_nested_deeper_than_the_log_writes_whole_travels_as_base64():
    """The front server's log writes a message whole to 63 levels; deeper, and a message
    so deep the access code's replacement cannot walk it, goes as its bytes, never lost."""
    rig = Rig()
    rig.store.told(True)
    for depth in (63, 64, 600, 5000):
        rig.hear(nested(depth).replace(b'1}', ACCESS_CODE.encode() + b'}', 1))
    entries = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert [e['seq'] for e in entries] == [1, 2, 3, 4]
    assert 'message' in entries[0] and 'raw_base64' not in entries[0]
    for entry, depth in zip(entries[1:], (64, 600, 5000)):
        assert base64.b64decode(entry['raw_base64']) == \
            nested(depth).replace(b'1}', ACCESS_CODE_MARK.encode() + b'}', 1)
        assert entry['access_code_found'] is True
    assert all(e['access_code_found'] is True for e in entries)
    assert rig.store.dropped() is None


# -- the body's sizes ------------------------------------------------------------------

def test_a_request_never_passes_1048576_bytes_and_its_reports_never_pass_32768_or_50(rig):
    rig.store.told(True)
    for n in range(80):
        rig.telemetry.note('error', doing='uploading', kind='OSError', message='m' * 300,
                           where='penguin_delivery_connector.x:f:1')
    for n in range(1, 601):
        rig.hear({'print': {'sequence_id': str(n), 'pad': 'p' * 4000}})
    while rig.send():
        pass
    assert len(rig.bodies()) > 2
    for body in rig.bodies():
        assert len(json.dumps(body).encode()) <= tm.MAX_PROVEN_BODY_BYTES
        reports_only = {k: v for k, v in body.items() if k != 'printer_messages'}
        assert len(json.dumps(reports_only).encode()) <= tm.MAX_BODY_BYTES
        assert len(body['reports']) <= tm.MAX_REPORTS
    first = rig.bodies()[0]
    assert len(json.dumps(first).encode()) > tm.MAX_PROVEN_BODY_BYTES - 4200   # filled
    assert [e['seq'] for e in rig.relay.taken] == list(range(1, 601))


def test_the_body_filled_with_printer_messages_is_at_most_1048576_bytes_on_the_wire(rig):
    """Measured as the real relay client hands the body to `requests`."""
    import requests

    class Wire:
        def __init__(self):
            self.bodies = []

        def post(self, url, *, json=None, data=None, headers=None, **_kwargs):
            prepared = requests.Request('POST', url, json=json, headers=headers).prepare()
            self.bodies.append(prepared.body)
            response = requests.Response()
            response.status_code = 200
            response.headers['Content-Type'] = 'application/json'
            response.headers['X-PenguinSlicer-Abilities'] = 'printer_messages'
            seqs = [e['seq'] for e in json.get('printer_messages', [])]
            response._content = (b'{"accepted_through": 0, "printer_messages_through": %d}'
                                 % (seqs[-1] if seqs else 0))
            return response

        def request(self, method, url, **kwargs):
            return self.post(url, **kwargs)

    wire = Wire()
    client = RelayClient('https://relay.test', token=TOKEN, session=wire)
    client.relays_abilities = frozenset({'printer_messages'})
    rig.telemetry.relay = client
    rig.store.told(True)
    for n in range(1, 401):
        rig.hear({'print': {'sequence_id': str(n), 'pad': 'é' * 1000}})
    rig.send()
    assert len(wire.bodies) == 1
    assert tm.MAX_PROVEN_BODY_BYTES - 7000 < len(wire.bodies[0]) <= tm.MAX_PROVEN_BODY_BYTES
    sent = len(json.loads(wire.bodies[0])['printer_messages'])
    assert [e['seq'] for e in rig.store.waiting(1 << 30)][0] == sent + 1


def test_a_relay_that_lists_no_abilities_gets_a_request_of_32768_bytes_at_most_and_no_list():
    rig = Rig(abilities=())
    rig.store.told(True)
    for n in range(1, 30):
        rig.hear(status(n))
    for n in range(60):
        rig.telemetry.note('error', doing='uploading', kind='OSError', message='m' * 300,
                           where='penguin_delivery_connector.x:f:1')
    while rig.send():
        pass
    for body in rig.bodies():
        assert 'printer_messages' not in body
        assert len(json.dumps(body).encode()) <= tm.MAX_BODY_BYTES
    assert len(rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)) == 29      # kept, unsent


def test_telemetrys_rhythm_stays_one_request_in_ten_seconds(rig):
    rig.store.told(True)
    rig.hear(status(1))
    assert rig.telemetry.send_due() is True
    rig.hear(status(2))
    rig.clock.advance(tm.EVERY_S - 0.1)
    assert rig.telemetry.send_due() is False
    rig.clock.advance(0.1)
    assert rig.telemetry.send_due() is True


# -- the relay client ------------------------------------------------------------------

class Answer:
    def __init__(self, status, payload, headers=None):
        self.status_code = status
        self._payload = payload
        self.headers = {'Content-Type': 'application/json', **(headers or {})}
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class Session:
    def __init__(self, answer):
        self.answer = answer
        self.sent = []

    def request(self, method, url, **kwargs):
        self.sent.append(kwargs.get('json'))
        return self.answer

    post = lambda self, url, **kwargs: self.request('POST', url, **kwargs)  # noqa: E731


def test_the_relay_clients_telemetry_reads_the_contracts_answer():
    answer = example('telemetry-answer-printer-messages.json')
    client = RelayClient('https://relay.test', token=TOKEN, session=Session(Answer(200, answer)))
    assert client.telemetry({'reports': []}, token=TOKEN) == ('accepted', 18)
    assert client.printer_messages_through == 3
    client._session = Session(Answer(200, {'accepted_through': 4}))
    client.telemetry({'reports': []}, token=TOKEN)
    assert client.printer_messages_through is None
    client._session = Session(Answer(200, {'accepted_through': 4,
                                           'printer_messages_through': True}))
    client.telemetry({'reports': []}, token=TOKEN)
    assert client.printer_messages_through is None


@pytest.mark.parametrize('given, read', [(True, True), (False, False), (None, False),
                                         ('yes', False), ('missing', False)])
def test_the_relay_clients_sync_answer_reads_printer_messages(given, read):
    payload = example('sync-answer-idle.json')
    assert payload['printer_messages'] is True      # the example says to send them
    if given == 'missing':
        payload.pop('printer_messages', None)
    else:
        payload['printer_messages'] = given
    client = RelayClient('https://relay.test', token=TOKEN, session=Session(Answer(200, payload)))
    assert client.sync_answer({'state': 'idle'})['printer_messages'] is read


# -- the wiring ------------------------------------------------------------------------

def test_the_printer_link_feeds_the_store_from_pahos_thread(rig):
    mqtt = FakeMqtt()

    def factory(ip, access_code, serial):
        printer = FakeBambuPrinter(ip, access_code, serial)
        printer.mqtt_client = mqtt
        return printer

    link = pr.PrinterLink('192.168.1.40', '01P00A', ACCESS_CODE, printer_factory=factory,
                          clock=rig.clock, wall_clock=rig.wall,
                          on_printer_message=rig.store.arrived)
    link.connect()
    mqtt._client.suppress_exceptions = True
    rig.store.told(True)
    mqtt.delivers(b'{"print": {"gcode_state": "IDLE"}}')
    mqtt.delivers(b'not json')
    entries = rig.store.waiting(tm.MAX_PROVEN_BODY_BYTES)
    assert [('message' in e, e['seq']) for e in entries] == [(True, 1), (False, 2)]


def test_arrived_never_raises():
    store = PrinterMessages()
    store.told(True)
    store.arrived(None, 0.0)                 # not bytes at all
    store.arrived(b'{}', float('nan'))        # a time that cannot be stamped
    assert store.waiting(1 << 20) == []
