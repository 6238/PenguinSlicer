"""Phase 5's items 7 and 10 on the relay's side: the held wait, staleness at 40 s, the
printer not yet heard from, and how long a printer has been silent, written once to the
paired-printer record and cleared at the connector's next sync.

A held sync is posted on a thread of its own and sleeps on the fake clock; the test moves
the clock, or makes the event that ends the wait (a send, an unpairing, a stop), and then
waits for the answer on an event with a ceiling, never on a duration."""

import threading

import pytest

from penguin_delivery_relay import Asker, RelaySettings, StoreUnavailable
from penguin_delivery_relay import printer_reading
from penguin_delivery_relay import records as rec

from service_fakes import (ALEX, CONNECTOR, GROUP, IDLE, OTHER_CONNECTOR, OTHER_GROUP, SAM, Answered,
                           Bench, MemoryStore, running, sliced_file)

#: The real seconds a test waits for a held sync's answer: a ceiling, reached only by a
#: test that is already failing.
CEILING_S = 10.0
#: The filter every sync answer with `printer_messages` true carries.
FILTER = {'printer_messages_filter': printer_reading.message_filter()}


@pytest.fixture
def bench():
    return Bench()


class Idle:
    """A sync answer with nothing to hand the connector: no job, no stop, no change, no
    removal, as a whole answer of before was compared."""

    def __init__(self, *, stopping):
        self.stopping = stopping

    def __eq__(self, answer):
        return (isinstance(answer, dict) and answer.get('jobs') == []
                and answer.get('job') is None and 'print_stops' not in answer
                and answer.get('connection_changes') == [] and answer.get('forget') == []
                and 'remove' not in answer and answer.get('holds') is True
                and answer.get('stopping') is self.stopping
                and answer.get('printer_messages') is True
                and answer.get('printer_messages_filter') == FILTER['printer_messages_filter'])

    def __repr__(self):
        return f'Idle(stopping={self.stopping})'


class Held:
    """A sync asking to be held, posted on a thread of its own with a test client of its
    own; `answer()` waits for its answer on an event."""

    def __init__(self, bench, snapshot=IDLE, *, token=None, hold=True):
        self.response = None
        self.done = threading.Event()
        client = bench.relay.connector_app.test_client()
        body = dict(snapshot)
        if hold is not None:
            body['hold'] = hold
        body = bench.body(body)
        headers = bench.headers(token)

        def run():
            try:
                self.response = Answered(client.post('/printer/connector/sync', json=body,
                                                     headers=headers))
            finally:
                self.done.set()

        self.thread = threading.Thread(target=run, name='held-sync', daemon=True)
        self.thread.start()

    def answer(self):
        assert self.done.wait(CEILING_S), 'the held sync was never answered'
        self.thread.join(CEILING_S)
        return self.response


def held_sync(bench, snapshot=IDLE, **body):
    """A sync asking to be held, posted on the test's own thread: one the relay must answer
    at once (a hold would sleep on the fake clock until its ceiling, and fail)."""
    return Answered(bench.client.post('/printer/connector/sync',
                                      json=bench.body(dict(snapshot, hold=True, **body)),
                                      headers=bench.headers()))


def unpair(bench):
    """The printer connector removed by Sam (its pairing as the page listed it)."""
    return bench.relay.remove_connector(SAM, CONNECTOR, bench.connector_record()['paired_at'])


def sync_lines(bench):
    return [f for f in bench.log.events('connector_request') if f['route'] == 'sync']


# -- the held wait ------------------------------------------------------------------------

def test_an_idle_connectors_held_sync_is_answered_after_55_s_with_no_job(bench):
    bench.paired()
    held = Held(bench)
    bench.clock.wait_for_sleepers(1)
    bench.clock.advance(55)
    answer = held.answer()
    assert answer.status_code == 200
    assert answer.get_json() == Idle(stopping=False)
    assert sync_lines(bench)[-1]['held_s'] == 55


def test_a_send_during_a_held_sync_answers_it_at_once_with_the_job(bench):
    bench.paired()
    held = Held(bench)
    bench.clock.wait_for_sleepers(1)
    bench.clock.advance(54)                       # still held at 54 s
    job = bench.send()
    answer = held.answer()
    assert answer.get_json()['job']['id'] == job
    # Its collection is written before the held sync is answered.
    assert bench.record(job)['collected_at'] == rec.stamp(bench.clock.now())
    assert sync_lines(bench)[-1]['held_s'] == 54
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'running'


def test_a_held_syncs_answer_keeps_a_newer_snapshot(bench):
    """A print started at the printer's screen while an idle sync is held: the connector's
    unheld sync says running, and the held sync's end at 55 s does not put idle back."""
    bench.paired()
    held = Held(bench)
    bench.clock.wait_for_sleepers(1)
    assert bench.sync(running('Bracket.gcode.3mf')).status_code == 200
    bench.clock.advance(55)
    assert held.answer().get_json()['job'] is None
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'printing'
    snapshot, _at = bench.relay.engine.printer_status((GROUP, bench.printer_id))
    assert snapshot['state'] == 'running'


def test_a_send_between_the_syncs_look_and_the_hold_is_handed_out_at_once(bench):
    """The exact order: the sync stores its status and finds no job, a send is published,
    and only then is the hold's event registered. The look made after the registration
    finds the job, and the sync is answered without the clock moving."""
    bench.paired()
    bench.files.add(sliced_file())
    original = bench.relay.hold_begin
    sent = []

    def hold_begin(connector):
        if not sent:
            sent.append(bench.send())
        return original(connector)

    bench.relay.hold_begin = hold_begin
    answer = held_sync(bench)
    assert answer.get_json()['job']['id'] == sent[0]
    assert bench.clock.calls == 0
    assert sync_lines(bench)[-1]['held_s'] == 0


def test_a_send_to_another_groups_printer_does_not_end_a_held_sync(bench):
    bench.paired()
    mine = bench.token
    elsewhere = Asker(SAM.user_key, SAM.user_name, OTHER_GROUP)
    assert bench.offer(code='C0DE2222', connector=OTHER_CONNECTOR).status_code == 404
    assert bench.relay.pair_connector(elsewhere, 'C0DE2222', 'Shop').status == 201
    assert bench.offer(code='C0DE2222', connector=OTHER_CONNECTOR).status_code == 200
    first = bench.printer_id
    bench.printer_added(elsewhere, connector=bench.relay.read_token(bench.token)[0])
    assert bench.sync(token=bench.token).status_code == 200
    bench.printer_id = first
    held = Held(bench, token=mine)
    bench.clock.wait_for_sleepers(1)
    sliced = sliced_file('7a7a7a7a', user=elsewhere)
    bench.files.add(sliced)
    assert bench.relay.send(elsewhere, sliced).status == 202
    bench.clock.advance(55)
    assert held.answer().get_json()['job'] is None
    assert sync_lines(bench)[-1]['held_s'] == 55     # held its whole wait, never woken


def test_a_job_already_waiting_is_handed_out_at_once_without_a_hold(bench):
    bench.paired()
    job = bench.send()
    answer = held_sync(bench)
    assert answer.get_json()['job']['id'] == job
    assert bench.clock.calls == 0


@pytest.mark.parametrize('snapshot', [
    running('Bracket.gcode.3mf'),
    dict(running('Bracket.gcode.3mf'), state='paused'),
], ids=['printing', 'paused'])
def test_no_sync_is_held_while_the_printer_is_printing(bench, snapshot):
    bench.paired()
    answer = held_sync(bench, snapshot)
    assert answer.get_json() == Idle(stopping=False)
    assert bench.clock.calls == 0
    assert 'held_s' not in sync_lines(bench)[-1]


def test_no_sync_is_held_while_the_connector_holds_a_delivery_job(bench):
    bench.paired()
    job = bench.collected()
    answer = held_sync(bench, job_progress={'id': job, 'stage': 'downloading'})
    assert answer.get_json()['job']['id'] == job
    bench.start(job)
    bench.ack(job)
    # Past the start, a print the relay follows: still nothing held, though the printer
    # reported idle in between.
    answer = held_sync(bench)
    assert answer.status_code == 200
    assert bench.clock.calls == 0


def test_no_sync_is_held_that_carries_a_delivery_jobs_progress(bench):
    """A sync carrying `job_progress` is answered at once though the relay knows of no
    live delivery job of that connector (a job the connector still reports after it ended)."""
    bench.paired()
    answer = held_sync(bench, job_progress={'id': 'j99999999', 'stage': 'downloading'})
    assert answer.status_code == 200
    assert bench.clock.calls == 0
    assert 'held_s' not in sync_lines(bench)[-1]


def test_a_sync_that_does_not_ask_to_be_held_is_answered_at_once(bench):
    bench.paired()
    answer = bench.sync()
    assert answer.get_json() == Idle(stopping=False)
    # Only `true` asks: a connector as built sends no `hold` and is answered at once.
    for hold in (False, 'yes', 1, None, [True]):
        response = bench.client.post('/printer/connector/sync', json=dict(IDLE, hold=hold),
                                     headers=bench.headers())
        assert response.status_code == 200
    assert bench.clock.calls == 0
    # The field is the connector's request, never part of the printer's status.
    snapshot, _at = bench.relay.engine.printer_status((GROUP, bench.printer_id))
    assert 'hold' not in snapshot


def test_a_new_held_sync_of_a_connector_ends_its_earlier_one(bench):
    """One held sync per connector: a connector re-posting after a proxy cut its connection, or
    a token used twice, holds one request thread, not one per sync."""
    bench.paired()
    first = Held(bench)
    bench.clock.wait_for_sleepers(1)
    second = Held(bench)
    assert first.answer().get_json() == Idle(stopping=False)
    assert sync_lines(bench)[-1]['held_s'] == 0
    bench.clock.wait_for_sleepers(1)
    bench.clock.advance(55)
    assert second.answer().get_json()['job'] is None
    assert sync_lines(bench)[-1]['held_s'] == 55
    assert bench.relay._holds == {}


def replaced_hold(bench):
    """A connector's held sync replaced by its re-post: the first is answered and ends its own
    hold, and the second is then the one held."""
    bench.paired()
    first = Held(bench)
    bench.clock.wait_for_sleepers(1)
    second = Held(bench)
    assert first.answer().get_json()['job'] is None
    bench.clock.wait_for_sleepers(1)
    return second


def test_a_send_after_a_replaced_hold_answers_the_new_one_at_once(bench):
    """The replaced hold's own end leaves the new hold registered, so a send still ends it."""
    second = replaced_hold(bench)
    job = bench.send()
    assert second.answer().get_json()['job']['id'] == job
    assert sync_lines(bench)[-1]['held_s'] == 0


def test_a_stop_after_a_replaced_hold_answers_the_new_one_at_once(bench):
    second = replaced_hold(bench)
    bench.relay.stop()
    assert second.answer().get_json() == Idle(stopping=True)


def test_an_unpairing_after_a_replaced_hold_answers_the_new_one_at_once(bench):
    second = replaced_hold(bench)
    assert unpair(bench).status == 200
    assert second.answer().get_json()['job'] is None


def test_a_stop_answers_every_held_sync_at_once_and_none_is_held_after(bench):
    bench.paired()
    elsewhere = Asker(SAM.user_key, SAM.user_name, OTHER_GROUP)
    mine = bench.token
    assert bench.offer(code='C0DE2222', connector=OTHER_CONNECTOR).status_code == 404
    assert bench.relay.pair_connector(elsewhere, 'C0DE2222', 'Shop').status == 201
    assert bench.offer(code='C0DE2222', connector=OTHER_CONNECTOR).status_code == 200
    first, second = Held(bench, token=mine), Held(bench, token=bench.token)
    bench.clock.wait_for_sleepers(2)
    bench.relay.stop()
    for held in (first, second):
        assert held.answer().get_json() == Idle(stopping=True)
    answer = held_sync(bench)
    assert answer.get_json() == Idle(stopping=True)
    assert bench.clock.calls == 2


def test_an_unpairing_during_a_held_sync_answers_it_and_the_next_sync_is_refused(bench):
    bench.paired()
    held = Held(bench)
    bench.clock.wait_for_sleepers(1)
    assert unpair(bench).status == 200
    assert held.answer().get_json()['job'] is None
    assert bench.sync().status_code == 403


def test_the_held_wait_is_a_setting(bench):
    short = Bench(settings=RelaySettings(held_wait_s=5))
    short.paired()
    held = Held(short)
    short.clock.wait_for_sleepers(1)
    short.clock.advance(5)
    assert held.answer().get_json()['job'] is None
    assert sync_lines(short)[-1]['held_s'] == 5


def test_a_held_sync_answered_with_a_job_whose_collection_fails_is_503(bench):
    bench.paired()
    bench.files.add(sliced_file())
    held = Held(bench)
    bench.clock.wait_for_sleepers(1)
    original = bench.store.put
    calls = []

    def put(name, data, **kw):
        calls.append(name)
        if len(calls) == 2:                       # the send's record passes, the collection fails
            raise StoreUnavailable('the fake store failed the collection')
        return original(name, data, **kw)

    bench.store.put = put
    job = bench.send()
    answer = held.answer()
    assert (answer.status_code, answer.get_json()) == (503, {'error': 'store unavailable'})
    bench.store.put = original
    assert bench.sync().get_json()['job']['id'] == job
    assert bench.record(job)['collected_at'] is not None


# -- staleness, online and not yet heard from ----------------------------------------------

def test_a_print_silent_40_s_is_fresh_and_41_s_stale(bench):
    bench.paired()
    bench.printing()
    bench.clock.advance(40)
    current = bench.relay.printer(ALEX).body['printer']['current']
    assert (current['stale'], current['stale_age_s']) == (False, None)
    bench.clock.advance(1)
    current = bench.relay.printer(ALEX).body['printer']['current']
    assert (current['stale'], current['stale_age_s']) == (True, 41)


def test_a_connector_silent_two_minutes_is_online_and_one_more_second_offline(bench):
    bench.paired()
    bench.clock.advance(120)
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'
    bench.clock.advance(1)
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['silent_for_s']) == ('offline', 121)


def test_a_paired_connector_not_yet_heard_from_refuses_a_send_then_reads_offline(bench):
    bench.connector_paired()                      # its token collected, no sync yet
    bench.printer_added()
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'not_heard_from'
    bench.files.add(sliced_file())
    assert bench.relay.send(ALEX, sliced_file()).body['code'] == 'delivery.connector_never_reported'
    bench.clock.advance(121)
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'offline'


# -- how long a printer has been silent ---------------------------------------------------

def paired_writes(bench, group=GROUP):
    return bench.store.writes.count(f'printer/connectors/{group}/{CONNECTOR}.json')


def test_a_connector_gone_offline_writes_the_time_of_its_last_sync_once(bench):
    bench.paired()
    last_sync = bench.clock.now()
    before = paired_writes(bench)
    bench.clock.advance(120)
    bench.relay.tick()
    assert paired_writes(bench) == before        # online still: nothing written
    for _ in range(12 * 60):                      # an hour of rounds, 5 s apart
        bench.clock.advance(5)
        bench.relay.tick()
    assert paired_writes(bench) == before + 1
    assert bench.paired_record()['silent_since'] == rec.stamp(last_sync)
    lines = bench.log.events('connector_offline')
    assert len(lines) == 1 and lines[0]['silent_since'] == rec.stamp(last_sync)
    assert lines[0]['connector'] and lines[0]['group'] == GROUP


def test_after_a_restart_the_silence_is_counted_from_the_recorded_time(bench):
    bench.paired()
    last_sync = bench.clock.now()
    bench.clock.advance(125)
    bench.relay.tick()
    after = bench.restarted()
    after.relay._started_at = after.clock.now()
    after.clock.advance(121)
    after.relay.tick()
    printer = after.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['silent_at_least']) == ('offline', False)
    assert printer['silent_for_s'] == int(after.clock.now() - last_sync)
    # A recorded time that survives a restart is used as it is: nothing more is written.
    assert after.store.writes.count(f'printer/connectors/{GROUP}/{CONNECTOR}.json') == \
        bench.store.writes.count(f'printer/connectors/{GROUP}/{CONNECTOR}.json')


def test_a_connector_silent_from_just_before_a_restart_is_silent_at_least_since_it(bench):
    bench.paired()
    bench.clock.advance(60)                       # silent, but not yet offline
    after = bench.restarted()
    after.relay._started_at = after.clock.now()
    writes = after.store.writes.count(f'printer/connectors/{GROUP}/{CONNECTOR}.json')
    for _ in range(30):                           # 150 s of rounds
        after.clock.advance(5)
        after.relay.tick()
    printer = after.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['silent_for_s'], printer['silent_at_least']) == (
        'offline', 150, True)
    assert after.store.writes.count(f'printer/connectors/{GROUP}/{CONNECTOR}.json') == writes
    assert after.paired_record()['silent_since'] is None


def test_a_store_that_fails_the_write_leaves_the_printer_offline_and_says_so(bench):
    bench.paired()
    last_sync = bench.clock.now()
    bench.store.fail_writes = True
    bench.clock.advance(125)
    bench.relay.tick()
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'offline'
    failed = [f for f in bench.log.events('record_write_failed') if f.get('what') == 'silent_since']
    assert len(failed) == 1 and failed[0]['group'] == GROUP
    assert bench.paired_record()['silent_since'] is None
    bench.store.fail_writes = False
    bench.clock.advance(5)
    bench.relay.tick()                            # tried again at the next round
    assert bench.paired_record()['silent_since'] == rec.stamp(last_sync)


def test_the_next_sync_puts_the_printer_back_and_clears_the_recorded_time(bench):
    bench.paired()
    bench.clock.advance(125)
    bench.relay.tick()
    assert bench.paired_record()['silent_since'] is not None
    assert bench.sync().status_code == 200
    assert bench.paired_record()['silent_since'] is None
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['silent_for_s']) == ('free', None)
    writes = paired_writes(bench)
    bench.sync()
    assert paired_writes(bench) == writes          # cleared once, not at every sync


def test_a_clearing_that_fails_is_tried_again_at_the_next_sync(bench):
    bench.paired()
    bench.clock.advance(125)
    bench.relay.tick()
    bench.store.fail_writes = True
    assert bench.sync().status_code == 200        # the sync is answered all the same
    assert bench.paired_record()['silent_since'] is not None
    failed = [f for f in bench.log.events('record_write_failed') if f.get('what') == 'silent_since']
    assert failed
    bench.store.fail_writes = False
    bench.sync()
    assert bench.paired_record()['silent_since'] is None


def test_a_second_outage_writes_its_own_time(bench):
    bench.paired()
    bench.clock.advance(125)
    bench.relay.tick()
    bench.sync()
    second = bench.clock.now()
    bench.clock.advance(125)
    bench.relay.tick()
    assert bench.paired_record()['silent_since'] == rec.stamp(second)


def test_a_connector_paired_again_and_awaiting_its_token_is_never_written_offline(bench):
    """The relay remembers when it last heard a connector across an unpairing. Paired again
    with the same connector, its new record awaits the token: no silence is written to it,
    since the new pairing has not been heard from at all."""
    bench.paired()
    assert unpair(bench).status == 200
    assert bench.offer(code='C0DE3333').status_code == 404
    assert bench.relay.pair_connector(ALEX, 'C0DE3333', 'Shop').status == 201
    assert bench.connector_record()['connector'] == CONNECTOR
    bench.clock.advance(125)                      # past two minutes, within the 15 for the token
    bench.relay.tick()
    assert bench.connector_record()['silent_since'] is None
    assert bench.log.events('connector_offline') == []


def test_a_time_another_process_wrote_first_is_left_alone_and_not_written_in_the_log(bench):
    """During a deploy two front server processes may both have heard the connector. When the
    other one writes the time first, this one finds it on its conditional write's retry,
    writes nothing and writes no `connector_offline` line: one line per outage."""
    bench.paired()
    last_sync = bench.clock.now()
    name = f'printer/connectors/{GROUP}/{CONNECTOR}.json'
    record = bench.connector_record()
    record['silent_since'] = rec.stamp(last_sync)
    bench.store.put(name, rec.encode(record))     # the other process, behind this one's back
    writes = paired_writes(bench)
    bench.clock.advance(125)
    bench.relay.tick()
    assert paired_writes(bench) == writes
    assert bench.paired_record()['silent_since'] == rec.stamp(last_sync)
    assert bench.log.events('connector_offline') == []


def test_the_offline_rule_is_written_by_the_relays_own_round(bench):
    """`start()` runs the round on the clock: the offline time is written without a call."""
    bench = Bench(start=False)
    bench.relay.start()
    try:
        bench.paired()
        last_sync = bench.clock.now()
        for _ in range(26):                       # 130 s of rounds, 5 s apart
            bench.clock.round(5)
        bench.clock.round(5)
        assert bench.paired_record()['silent_since'] == rec.stamp(last_sync)
    finally:
        bench.relay.stop()
