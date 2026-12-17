"""Branches of the relay's package that no other test reached once printer delivery's final
fixes had merged (batch printer-closing-leftovers: branch coverage of the package had fallen
from 99.2% at 0df33aa). Each test is a case a caller, a connector or another front server process
can bring about, and asserts what the relay then does.

The engine (relay.py's PrinterRelay) is driven alone on a clock the test moves; the contract's
Relay on the fakes of service_fakes."""

import json
import threading

import pytest

from penguin_delivery_relay import FolderStore, UnknownDelivery, testing
from penguin_delivery_relay import deliveries as dl
from penguin_delivery_relay import relay as relay_module
from penguin_delivery_relay.contract import ConditionFailed, StoreUnavailable
from penguin_delivery_relay.limits import Limit, RateLimiter
from penguin_delivery_relay.relay import PrinterRelay

from service_fakes import ALEX, CONNECTOR, GROUP, Bench, MemoryStore, sliced_file

PRINTER = 'shop'
FILE = 'Gusset_Plate-20261128-1205-j1.gcode.3mf'
IDLE = {'state': 'idle', 'file': ''}


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def engine(clock):
    engine = PrinterRelay(clock=clock, key=lambda code: code if isinstance(code, str) else None)
    engine.note_connector(PRINTER)
    engine.store_status(PRINTER, IDLE)
    return engine


def claimed(engine, job_id='j1'):
    ok, reason, _job = engine.claim_job(PRINTER, job_id=job_id, download_path='/d/x',
                                        filename=FILE, group_number=None)
    assert ok, reason
    return job_id


def started(engine, job_id='j1'):
    claimed(engine, job_id)
    assert engine.store_status(PRINTER, IDLE)['id'] == job_id          # handed out
    assert engine.grant_start(PRINTER, job_id, 'connector-1') == 'start'
    found, _group = engine.finish_job(PRINTER, job_id, ok=True, reason=None)
    assert found
    return job_id


# -- the engine: a job or a printer it does not hold ---------------------------------------

def test_a_held_sync_of_a_printer_with_no_record_is_handed_nothing(engine):
    assert engine.hand_out('another') is None


def test_stop_following_a_delivery_job_of_another_printer_is_unknown(engine):
    job = started(engine)
    assert engine.stop_following('another', job) == 'unknown'
    assert engine.stop_following(PRINTER, 'j-none') == 'unknown'
    assert engine.delivery_report(PRINTER, job)['state'] == 'running'


def test_a_cancel_of_a_delivery_job_of_another_printer_is_unknown(engine):
    job = claimed(engine)
    assert engine.cancel('another', job) == 'unknown'
    assert engine.delivery_report(PRINTER, job)['state'] == 'queued'


def test_the_report_of_a_delivery_job_of_another_printer_is_none(engine):
    job = claimed(engine)
    assert engine.delivery_report('another', job) is None
    assert engine.delivery_report(PRINTER, 'j-none') is None


# -- the engine: a cancel once the job slot is free or the start granted ----------------------

def test_a_cancel_after_the_start_was_acknowledged_is_too_late(engine):
    """The acknowledgement frees the job slot; the delivery job follows the print."""
    job = started(engine)
    assert engine.cancel(PRINTER, job) == 'too_late'
    assert engine.delivery_report(PRINTER, job)['stage'] == 'preparing'


def test_a_cancel_of_a_delivery_job_that_has_ended_is_final(engine):
    job = started(engine)
    engine.store_status(PRINTER, {'state': 'finished', 'file': FILE, 'job_name': FILE,
                                  'percent': 100})
    assert engine.delivery_report(PRINTER, job)['state'] == 'done'
    assert engine.cancel(PRINTER, job) == 'final'


def test_a_cancel_between_the_gate_and_the_connectors_word_is_being_sent(engine):
    """The start is granted and the connector has not said the command went: it may be going."""
    job = claimed(engine)
    engine.store_status(PRINTER, IDLE)
    assert engine.grant_start(PRINTER, job, 'connector-1') == 'start'
    assert engine.cancel(PRINTER, job) == 'being_sent'
    assert engine.delivery_report(PRINTER, job)['stage'] == 'starting'
    assert 'cancel_requested' not in engine.delivery_report(PRINTER, job)


# -- the engine: the sweep --------------------------------------------------------------------

def test_the_sweep_marks_a_print_gone_quiet_stale_and_notes_it(engine, clock):
    job = started(engine)
    engine.drain_transitions()
    engine.drain_touched()
    clock.advance(dl.STALE_AFTER_SECONDS + 1)
    engine.sweep()
    assert job in engine.drain_touched()
    assert engine.delivery_report(PRINTER, job)['stale'] is True


def test_the_sweep_removes_a_record_untouched_for_a_day(engine, clock):
    clock.advance(relay_module.RECORD_TTL_SECONDS + 1)
    assert engine.sweep() == 1
    assert engine.counts()['records'] == 0


# -- the engine: publishing and restoring -----------------------------------------------------

def test_publishing_another_job_than_the_one_held_publishes_nothing(engine):
    ok, _reason, _job = engine.claim_job(PRINTER, job_id='j1', download_path='/d/x',
                                         filename=FILE, group_number=None, published=False)
    assert ok
    engine.publish_job(PRINTER, 'j2')
    assert engine.store_status(PRINTER, IDLE) is None            # still not handed out
    engine.publish_job(PRINTER, 'j1')
    assert engine.store_status(PRINTER, IDLE)['id'] == 'j1'


def restore(engine, job_id, *, allowed_at, sequence=4):
    engine.restore(PRINTER, job_id=job_id, filename=FILE, size=9, sha256='0' * 64,
                   download_path='/d/x', sent_at=allowed_at - 60, collected_at=allowed_at - 30,
                   cancel_asked=False, start_allowed_to='connector-1', start_allowed_at=allowed_at,
                   start_sent=True, sequence=sequence)


def test_a_delivery_job_restored_twice_keeps_the_first_restore(engine, clock):
    restore(engine, 'j1', allowed_at=clock.now - 10, sequence=4)
    first = engine.delivery_report(PRINTER, 'j1')
    restore(engine, 'j1', allowed_at=clock.now - 5, sequence=40)
    assert engine.delivery_report(PRINTER, 'j1') == first
    assert first['sequence'] == 5


def test_the_last_start_granted_stays_the_latest_whatever_order_restores_come_in(
        engine, clock):
    """A restart restores each delivery job of the printer; the gate's last grant is the
    latest of their grants, so an earlier one restored after it does not take its place."""
    restore(engine, 'j2', allowed_at=clock.now - 10)
    restore(engine, 'j1', allowed_at=clock.now - 600)
    claimed(engine, 'j3')
    offered = engine.store_status(PRINTER, IDLE)
    assert offered['previous_start']['id'] == 'j2'
    assert offered['previous_start']['age_s'] == 10


# -- the contract's Relay ---------------------------------------------------------------------

@pytest.fixture
def bench():
    return Bench().paired()


def written_by_another_process(bench, name, **fields):
    """Another front server process writes the record: the store holds the change, this
    relay's memory does not, so its next conditional write meets a new marker."""
    record = json.loads(bench.store.records[name])
    for key, value in fields.items():
        if value is DROP:
            record.pop(key, None)
        else:
            record[key] = value
    bench.store.records[name] = json.dumps(record).encode()


DROP = object()


def paired_name(group=GROUP):
    """The printer connector record, which holds the pairing the paired-printer record held."""
    return f'printer/connectors/{group}/{CONNECTOR}.json'


def delivery_name(job, group=GROUP):
    return f'printer/deliveries/{group}/{job}.json'


def test_a_connector_that_syncs_an_empty_status_is_not_heard_from_yet(bench):
    """A sync whose body carries no status at all: the connector is heard, its printer not."""
    assert bench.sync({}).status_code == 200
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'not_heard_from'


def test_a_job_the_connector_never_collected_ends_at_the_next_status_without_a_round(bench):
    """The engine applies the three minutes lazily; the page's next status settles it into
    the record, between two of the relay's rounds."""
    job = bench.send()
    bench.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
    bench.relay.printer(ALEX)                     # the engine applies the three minutes
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['current'] is None
    assert bench.record(job)['ended'] == 'failed'
    assert printer['last_print']['error']['code'] == 'delivery.job_not_picked_up'


def test_a_cancel_after_the_job_ended_by_itself_says_it_already_finished(bench):
    job = bench.send()
    bench.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
    answer = bench.relay.cancel(ALEX, job)
    assert (answer.status, answer.body['code']) == (409, 'delivery.already_finished')
    assert bench.record(job)['ended'] == 'failed'


def test_the_report_of_a_job_ended_by_itself_carries_how_long_its_file_is_kept(bench):
    job = bench.send()
    bench.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['state'] == 'failed'
    assert report['sliced_file_kept']['slice'] == '5e2b8c19'


def test_a_report_given_after_its_subscription_closed_reaches_no_listener(bench):
    job = bench.collected()
    heard = []
    subscription = bench.relay.subscribe(ALEX, job, heard.append)
    subscription.close()
    first = len(heard)
    subscription._give(dict(bench.relay.delivery(ALEX, job).body['progress'], sequence=999))
    assert len(heard) == first


def test_a_second_start_of_the_relay_starts_no_second_thread(bench):
    bench.relay.start()
    thread = bench.relay._thread
    bench.relay.start()
    assert bench.relay._thread is thread
    bench.relay.stop()
    assert not thread.is_alive()


def test_a_round_that_does_not_end_makes_the_stop_say_so(bench, monkeypatch):
    """The stop waits STOP_CEILING_S for the thread; a round still running then is an
    error, never a stop that pretends the thread ended."""
    entered, release = threading.Event(), threading.Event()

    def held_round():
        entered.set()
        release.wait()

    monkeypatch.setattr(bench.relay, 'tick', held_round)
    monkeypatch.setattr(type(bench.relay), 'STOP_CEILING_S', 0.0)
    bench.relay.start()
    thread = bench.relay._thread
    bench.clock.wait_for_sleepers(1)
    bench.clock.advance(bench.relay.settings.tick_s)
    assert entered.wait(Clock_CEILING)
    with pytest.raises(RuntimeError, match='did not stop'):
        bench.relay.stop()
    release.set()
    thread.join(Clock_CEILING)
    assert not thread.is_alive()


Clock_CEILING = 10.0


def test_a_hold_ended_twice_is_ended_once(bench):
    event = bench.relay.hold_begin((GROUP, CONNECTOR))
    bench.relay.hold_end((GROUP, CONNECTOR), event)
    bench.relay.hold_end((GROUP, CONNECTOR), event)
    assert (GROUP, CONNECTOR) not in bench.relay._holds


def test_the_first_round_skips_records_that_name_no_group(bench):
    """A paired-printer record and a delivery job's record without a group (planted, or
    written by hand) name no group to read; the round reads the rest and is done."""
    job = bench.printing()
    bench.store.records[paired_name('planted')] = json.dumps(
        {'format': 1, 'connector': 'd0000000000000bb'}).encode()
    bench.store.records['printer/deliveries/planted/j0000000000000001.json'] = json.dumps(
        {'format': 1, 'id': 'j0000000000000001'}).encode()
    after = bench.restarted()
    after.relay.tick()
    assert after.relay._all_read is True
    assert after.log.events('records_unread') == []
    assert after.relay.delivery(ALEX, job).body['progress']['state'] == 'running'


def test_a_delivery_record_gone_between_the_listing_and_its_read_is_left_out():
    store = PhantomStore()
    bench = Bench(store=store).paired()
    job = bench.collected()
    store.phantom = delivery_name('j00000000000000ff')
    after = bench.restarted()
    assert after.relay.delivery(ALEX, job).body['progress']['state'] == 'running'


class PhantomStore(MemoryStore):
    """A listing that names one record more than the store then holds: removed by another
    process between the listing and the read."""

    phantom = None

    def list(self, prefix):
        names = super().list(prefix)
        if self.phantom and self.phantom.startswith(prefix):
            names.append(self.phantom)
        return sorted(names)


def test_a_delivery_record_without_its_sender_is_unreadable(bench):
    job = bench.collected()
    written_by_another_process(bench, delivery_name(job), sender=DROP)
    after = bench.restarted()
    with pytest.raises(StoreUnavailable):
        after.relay.printer(ALEX)
    [line] = after.log.events('record_unreadable')
    assert 'sender' in line['error']


def test_a_record_that_keeps_changing_under_the_relay_is_a_store_failure(bench):
    """Three writes each meet another process's newer record: the cancel is not answered
    as written."""
    job = bench.collected()
    store = bench.store
    real_put = store.put

    def contended(name, data, *, if_marker=None, if_absent=False):
        if name == delivery_name(job) and if_marker is not None:
            written_by_another_process(bench, name, sequence=json.loads(
                store.records[name]).get('sequence', 0) + 1)
        return real_put(name, data, if_marker=if_marker, if_absent=if_absent)

    store.put = contended
    with pytest.raises(StoreUnavailable, match='kept changing'):
        bench.relay.cancel(ALEX, job)


def test_a_send_whose_record_name_is_taken_frees_the_printer_and_is_a_store_failure(bench):
    store = bench.store
    real_put = store.put

    def taken(name, data, *, if_marker=None, if_absent=False):
        if if_absent and name.startswith('printer/deliveries/'):
            raise ConditionFailed(name)
        return real_put(name, data, if_marker=if_marker, if_absent=if_absent)

    store.put = taken
    sliced = sliced_file()
    bench.files.add(sliced)
    with pytest.raises(StoreUnavailable, match='already exists'):
        bench.relay.send(ALEX, sliced)
    store.put = real_put
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'
    assert bench.relay.send(ALEX, sliced).status == 202


def test_a_token_whose_payload_names_no_group_is_asked_to_pair_again(bench):
    bad = bench.relay._serializer(bench.keys.current).dumps({'connector': CONNECTOR, 'group': ''})
    answer = bench.sync(token=bad)
    assert (answer.status_code, answer.get_json()) == (401, {'error': 'repair'})


def test_a_start_another_process_already_wrote_for_this_connector_is_answered_yes(bench):
    """Two front server processes: the other one wrote this connector's start to the record
    first. This one's write meets it, finds the same connector process, and answers yes."""
    job = bench.collected()
    bench.uploading(job)
    written_by_another_process(bench, delivery_name(job), start_allowed_to=bench.instance,
                               start_allowed_at='2026-11-28T18:12:30Z')
    assert bench.start(job).get_json() == {'start': True, 'outcome': 'start'}


def test_a_fetch_names_its_delivery_job_among_others_after_a_restart(bench):
    first = bench.printing()
    bench.finish(first)
    second = bench.collected(sliced=sliced_file('6f3c9d20'))
    path = bench.sync().get_json()['job']['download_path']
    after = bench.restarted()
    assert path.split('/')[3] == second
    answer = after.fetch(path)
    assert (answer.status_code, answer.data) == (200, b'sliced file bytes')


def test_a_fetch_whose_record_names_no_group_finds_nothing(bench):
    after = bench.restarted()
    after.store.records['printer/deliveries/planted/j000000aa.json'] = json.dumps(
        {'format': 1, 'id': 'j000000aa'}).encode()
    assert after.fetch('/printer/download/j000000aa/' + 'a' * 32).status_code == 404
    assert after.fetch('/printer/download/j000000bb/' + 'a' * 32).status_code == 404


def test_a_fetch_naming_no_delivery_id_finds_nothing(bench, monkeypatch):
    """Refused on its shape alone: the store is never searched for it."""
    listed = []
    real_list = bench.store.list
    monkeypatch.setattr(bench.store, 'list', lambda prefix: listed.append(prefix) or
                        real_list(prefix))
    assert bench.relay.find_download('../paired') is None
    assert listed == []
    assert bench.fetch('/printer/download/not-an-id/' + 'a' * 32).status_code == 404


def test_a_silence_not_written_when_another_process_unpaired_the_group(bench):
    """The round writes the time a silent connector went quiet; the group was unpaired by
    another process meanwhile, so nothing is written and no offline line either."""
    del bench.store.records[paired_name()]
    bench.clock.advance(bench.relay.settings.online_s + 1)
    bench.relay.tick()
    assert bench.log.events('connector_offline') == []
    assert paired_name() not in bench.store.records


def silent(bench):
    bench.clock.advance(bench.relay.settings.online_s + 1)
    bench.relay.tick()
    assert bench.paired_record()['silent_since'] is not None


def test_a_silence_cleared_when_another_process_unpaired_the_group_writes_nothing(bench):
    silent(bench)
    del bench.store.records[paired_name()]
    bench.relay.clear_silence(CONNECTOR, GROUP)
    assert paired_name() not in bench.store.records


def test_a_silence_another_process_already_cleared_is_not_written_again(bench):
    silent(bench)
    written_by_another_process(bench, paired_name(), silent_since=None)
    writes = len(bench.store.writes)
    bench.relay.clear_silence(CONNECTOR, GROUP)
    assert len(bench.store.writes) == writes
    assert bench.paired_record()['silent_since'] is None


def test_a_silence_cleared_while_the_store_fails_is_written_in_the_log(bench):
    silent(bench)
    bench.store.fail_writes = True
    bench.relay.clear_silence(CONNECTOR, GROUP)
    [line] = bench.log.events('record_write_failed')
    assert line['what'] == 'silent_since'


def test_a_held_sync_that_meets_the_relays_stop_is_answered_at_once(bench, monkeypatch):
    """The relay stops between the sync's look and its wait: no sync is held after a stop."""
    real = bench.relay.may_hold

    def then_stopped(*args):
        held = real(*args)
        bench.relay.stop()
        return held

    monkeypatch.setattr(bench.relay, 'may_hold', then_stopped)
    answer = bench.sync(dict(IDLE_SNAPSHOT, hold=True))
    assert answer.status_code == 200
    assert answer.get_json()['job'] is None and answer.get_json()['stopping'] is True
    [line] = [fields for fields in bench.log.events('connector_request')
              if fields.get('route') == 'sync'][-1:]
    assert line.get('held_s') is None                    # never held


IDLE_SNAPSHOT = {'state': 'idle', 'file': '', 'percent': None, 'remaining_min': None,
                 'layer': 0, 'layers': 0, 'error': None}


def test_a_report_given_its_fraction_alone_is_reported_in_its_stage(bench):
    """A connector that names how far its fetch is with a fraction, and no bytes."""
    job = bench.collected()
    bench.sync(progress={'id': job, 'stage': 'downloading', 'fraction': 0.5})
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert (report['stage'], report['fraction']) == ('downloading', 0.01)
    assert 'bytes_sent' not in report


def test_a_delivery_job_that_has_ended_never_changes_again():
    clock = Clock()
    delivery = dl.Delivery('j1', PRINTER, filename=FILE, group_number=None, now=clock.now)
    delivery.cancel(clock.now)
    ended = dict(delivery.report)
    assert delivery._change(clock.now, state=dl.RUNNING) is False
    delivery.fail(clock.now, {'code': 'delivery.job_failed'})
    assert delivery.report == ended and delivery.state == dl.CANCELLED


def test_a_limit_counted_only_on_some_answers_says_how_long_is_left():
    clock = Clock()
    limiter = RateLimiter(clock)
    limit = Limit(2, 60.0)
    assert limiter.hit('wrong', 'user:a', limit) is None
    assert limiter.hit('wrong', 'user:a', limit) is None
    clock.advance(15)
    assert limiter.blocked('wrong', 'user:a', limit) == 45
    limiter.give_back('wrong', 'user:a')
    assert limiter.blocked('wrong', 'user:a', limit) is None


def test_giving_back_a_request_after_its_window_closed_changes_nothing():
    clock = Clock()
    limiter = RateLimiter(clock)
    limit = Limit(1, 60.0)
    limiter.give_back('wrong', 'user:a')                 # no window at all
    assert limiter.hit('wrong', 'user:a', limit) is None
    clock.advance(61)
    limiter.give_back('wrong', 'user:a')                 # its window has closed
    assert limiter.hit('wrong', 'user:a', limit) is None
    assert limiter.hit('wrong', 'user:a', limit) is not None


def test_the_folder_store_never_lists_a_record_still_being_written(tmp_path):
    store = FolderStore(str(tmp_path))
    store.put('printer/paired/g.json', b'{"format": 1}')
    (tmp_path / 'printer' / 'paired' / f'h.json{FolderStore.TEMP_SUFFIX}').write_bytes(b'{')
    assert store.list('printer/') == ['printer/paired/g.json']


def test_the_stores_check_catches_a_store_that_finds_a_missing_record():
    class Forgiving(MemoryStore):
        def get(self, name):
            return b'{"format": 1}', 'm'

    with pytest.raises(AssertionError, match='did not raise NotFound'):
        testing.a_missing_record_is_not_found(Forgiving())


def telemetry_body(fields):
    return {'connector': CONNECTOR, 'boot': 'b71c0e2a', 'version': '1.1.0',
            'platform': {'os': 'Linux', 'os_version': '6', 'machine': 'x', 'runtime': 'c'},
            'reports': [{'n': 1, 'at': '2026-11-28T18:02:09.880Z', 'event': 'connector_stopping',
                         'level': 'info', 'fields': fields}]}


def telemetry_lines(bench):
    return [fields for component, event, fields in bench.log
            if component == 'connector' and event == 'connector_stopping']


def test_a_telemetry_word_that_is_not_text_is_left_out_of_its_line(bench):
    answer = bench.client.post('/printer/connector/telemetry', json=telemetry_body(
        {'why': 7, 'ran_s': 12}), headers=bench.headers())
    assert answer.status_code == 200
    [line] = telemetry_lines(bench)
    assert 'why' not in line and line['ran_s'] == 12


def test_a_telemetry_report_with_fields_of_null_is_a_line_of_its_head(bench):
    answer = bench.client.post('/printer/connector/telemetry', json=telemetry_body(None),
                               headers=bench.headers())
    assert answer.status_code == 200
    [line] = telemetry_lines(bench)
    assert 'why' not in line and 'ran_s' not in line and line['connector'] == CONNECTOR


def test_a_cancel_another_process_already_marked_is_not_marked_again(bench):
    job = bench.collected()
    written_by_another_process(bench, delivery_name(job), cancel_asked_at='2026-11-28T18:12:31Z')
    answer = bench.relay.cancel(ALEX, job)
    assert answer.status == 202
    assert bench.record(job)['cancel_asked_at'] == '2026-11-28T18:12:31Z'


def ended_unwritten(bench):
    """A delivery job the connector never collected, ended by its three minutes while the
    store refuses every write: the engine knows it ended, its record does not."""
    job = bench.send()
    bench.store.fail_writes = True
    bench.clock.advance(relay_module.JOB_PENDING_TIMEOUT_SECONDS + 1)
    bench.relay.tick()
    assert bench.record(job)['ended'] is None
    assert bench.relay.engine.facts(job)['final'] is True
    return job


def test_a_print_ended_but_not_yet_written_is_not_the_groups_live_one(bench):
    """The page's status tries to write the end it finds; once the store takes it, the
    print is the group's last, not its current one."""
    job = ended_unwritten(bench)
    bench.relay.printer(ALEX)
    assert bench.record(job)['ended'] is None             # the store still refuses
    bench.store.fail_writes = False
    printer = bench.relay.printer(ALEX).body['printer']
    assert bench.record(job)['ended'] == 'failed'
    assert printer['current'] is None and printer['last_print']['delivery'] == job


def test_the_report_of_a_print_ended_but_not_yet_written_says_how_long_its_file_is_kept(
        bench):
    job = ended_unwritten(bench)
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['state'] == 'failed'
    assert report['sliced_file_kept']['expires_in_s'] > 0
    assert bench.files.expiry_calls[-1][3] == bench.relay.engine.facts(job)['finished_at']


def test_a_cancel_of_a_print_ended_but_not_yet_written_says_it_already_finished(bench):
    job = ended_unwritten(bench)
    answer = bench.relay.cancel(ALEX, job)
    assert (answer.status, answer.body['code']) == (409, 'delivery.already_finished')


def test_after_a_day_of_a_store_refusing_writes_the_report_is_what_the_record_knows(bench):
    """The engine keeps a final report a day; past it, with the end never written, the
    page is told what the delivery job's record holds."""
    job = ended_unwritten(bench)
    bench.clock.advance(dl.FINAL_TTL_SECONDS + relay_module.SWEEP_EVERY_SECONDS + 1)
    bench.relay.engine.sweep()
    assert bench.relay.engine.facts(job) is None
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert (report['job'], report['state'], report['stage']) == (job, 'queued',
                                                                 'waiting_for_connector')
    # Neither a cancel nor stop-following can act on a delivery job the engine no longer
    # holds: each is the request's 404, as for a delivery job never known.
    bench.store.fail_writes = False
    with pytest.raises(UnknownDelivery):
        bench.relay.cancel(ALEX, job)
    with pytest.raises(UnknownDelivery):
        bench.relay.stop_following(ALEX, job)


def test_a_paired_record_that_keeps_changing_under_the_relay_is_written_in_the_log(bench):
    store = bench.store
    real_put = store.put

    renamed = []

    def contended(name, data, *, if_marker=None, if_absent=False):
        if name == paired_name() and if_marker is not None:
            renamed.append(1)
            written_by_another_process(bench, name, printer_name=f'Shop H2S {len(renamed)}')
        return real_put(name, data, if_marker=if_marker, if_absent=if_absent)

    store.put = contended
    bench.clock.advance(bench.relay.settings.online_s + 1)
    bench.relay.tick()
    [line] = bench.log.events('record_write_failed')
    assert line['what'] == 'silent_since' and 'kept changing' in line['error']
    assert bench.log.events('connector_offline') == []


def test_an_offer_after_another_process_paired_the_group_again_is_not_collected():
    """The code was typed here; before the connector's offer collects its token, another
    front server process paired the group again with another code. The offer is refused,
    and the other pairing stands."""
    bench = Bench()
    assert bench.offer().status_code == 404
    assert bench.relay.pair_connector(ALEX, 'b6mq dn77', 'Shop').status == 201
    written_by_another_process(bench, paired_name(), code_hash='f' * 64)
    answer = bench.offer()
    assert (answer.status_code, answer.get_json()) == (404, {'error': 'not paired'})
    assert bench.connector_record()['code_hash'] == 'f' * 64
    assert bench.connector_record()['token_collected_at'] is None


def test_a_stream_whose_print_ends_as_it_opens_with_the_sliced_files_failing_ends_unreported(
        bench):
    """The print ends between the stream's first report and its joining the listeners, and
    the sliced files cannot say how long the file is kept: the stream is told it is over
    with no report, and the page asks the delivery job again."""
    job = bench.printing()
    heard = []

    def ends_now():
        bench.finish(job)
        bench.files.failing = True

    bench.log.once('subscribe', ends_now)
    subscription = bench.relay.subscribe(ALEX, job, heard.append)
    assert subscription.first['state'] == 'running'
    assert heard[-1:] == [None] or heard == []
    bench.files.failing = False
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'done'

