"""The last print's ending (contracts/relay-caller.md and contracts/wizard-front-server.md, "The
last print's ending"; the design of Mon 2026-12-07): the three rules, the later
first; the times and their forms after a silence or a restart; the paired-printer record, which
keeps the ending across a restart and drops it with the pairing; `fail_reason` read for an
ending and never for a print's fault; the `printer_ending` line; and the simulated printer's
four scenarios of an ending played into the relay. Every step is on the fake clock, with a
store in memory and a list as the log."""

import json
import os
import re

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import records as rec

from service_fakes import (AGENT, ALEX, CONNECTOR, EXAMPLES, GROUP, H2S_SERIAL, IDLE, SAM,
                           Bench, running, same_shape, sliced_file)

SETTLE = 15
E_ID = re.compile(r'e[0-9a-f]{16}')
#: The health reports that stood all day on Sun 2026-12-06: 0500-0200-0003-000A, level 3.
STANDING = [{'attr': 83886592, 'code': 196618}]
#: 0x0300400C as `fail_reason` gives it, in decimal: "The task was canceled."
CANCEL_DECIMAL = '50348044'
#: The connector's state for each main state of the printer.
STATES = {'PREPARE': 'running', 'RUNNING': 'running', 'PAUSE': 'paused',
          'FINISH': 'finished', 'FAILED': 'error', 'IDLE': 'idle'}
SCENARIOS = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'simulator',
                                          'scenarios'))
#: The contract's line for the printer's word alone (relay-caller.md's example
#: log-line-printer-ending.json, its fields).
with open(os.path.join(EXAMPLES, 'relay-caller', 'log-line-printer-ending.json'),
          encoding='utf-8') as _handle:
    PRINTER_WORD_LINE = json.load(_handle)['fields']


def settings(**changed):
    values = dict(status_per_minute=10 ** 6, progress_per_minute=10 ** 6,
                  syncs_per_minute=10 ** 6, connector_requests_per_minute=10 ** 6,
                  changes_per_minute=10 ** 6, end_settle_s=SETTLE)
    values.update(changed)
    return RelaySettings(**values)


@pytest.fixture
def bench():
    return Bench(settings=settings()).paired()


def file_of(job):
    return f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'


def report(bench, main, *, file='', layer=0, layers=74, **fields):
    """One sync carrying the printer's report: `main` its `gcode_state`, `file` the print's
    name (none: the printer names no print)."""
    printer_report = {'gcode_state': main, 'stg_cur': -1, 'mc_percent': 0, 'layer_num': layer,
                      'total_layer_num': layers, 'print_error': 0, 'fail_reason': '0',
                      'hms': STANDING, 'subtask_name': file[:-len('.gcode.3mf')], **fields}
    snapshot = dict(IDLE, state=STATES[main], file=file, job_name=file,
                    printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=printer_report, printer_report_cut=False)
    answer = bench.sync(snapshot)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def ending(bench, asker=ALEX):
    return bench.relay.printer(asker).body['printer']['last_ending']


def recorded(bench):
    return bench.paired_record().get('last_ending')


def stamp(bench, back=0):
    return rec.stamp(bench.clock.now() - back)


def lines(bench, event='printer_ending'):
    return bench.log.events(event)


def printed(bench, job, layer=20):
    """The delivery job's print going at layer `layer` of 74."""
    report(bench, 'RUNNING', file=file_of(job), layer=layer, stg_cur=0, mc_percent=30)


# -- rule 1: a delivery job that ended ------------------------------------------------------

@pytest.mark.parametrize('end, ended, fault, stopped_by', [
    (dict(main='FINISH', layer=74), 'done', None, None),
    (dict(main='FAILED', print_error=0x0300400C), 'stopped', None, {'kind': 'printer'}),
    (dict(main='FAILED', print_error=0x03004001), 'failed', '0300-4001', None),
])
def test_a_delivery_job_ending(bench, end, ended, fault, stopped_by):
    job = bench.printing()
    printed(bench, job)
    bench.clock.advance(9)
    report(bench, end.pop('main'), file=file_of(job), **end)
    if ended == 'failed':
        bench.clock.advance(SETTLE)
        bench.relay.tick()
    shown = ending(bench)
    assert (shown['id'], shown['ended'], shown['from_penguinslicer'], shown['delivery']) == (
        job, ended, True, job)
    assert shown['sender'] == {'name': 'Alex Chen', 'you': True}
    assert ending(bench, SAM)['sender'] == {'name': 'Alex Chen', 'you': False}
    assert shown['description'] == '8 instances of Gusset Plate'
    assert shown['stopped_by'] == stopped_by
    assert (shown['printer_fault'] or {}).get('code') == fault
    # When the relay first read the end, not when its wait for a cancelling code ran out.
    back = SETTLE if ended == 'failed' else 0
    assert (shown['ended_at'], shown['ended_after']) == (stamp(bench, back),
                                                         stamp(bench, back + 9))
    assert shown['ended_age_s'] == back
    assert recorded(bench)['rule'] == 'delivery_job'
    assert recorded(bench)['sender'] == {'user_key': ALEX.user_key, 'name': 'Alex Chen'}


@pytest.mark.parametrize('restarted', [False, True])
def test_a_print_that_finished_in_a_silence_at_a_printer_that_then_names_no_file(bench, restarted):
    """A P1P, Fri 2027-01-01: last heard preparing at 26 %, the connector's computer asleep for 25
    minutes, and then FINISH at 100 % with no file named, which ended the delivery job failed."""
    job = bench.printing()
    report(bench, 'RUNNING', file=file_of(job), stg_cur=1, mc_percent=26)
    if restarted:
        bench = bench.restarted()
    bench.clock.advance(1494)
    report(bench, 'FINISH', stg_cur=255, mc_percent=100, layer=74)
    progress = bench.relay.delivery(ALEX, job).body['progress']
    assert (progress['state'], progress['percent']) == ('done', 100)
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['state'], printer['last_print']['ended']) == ('free', 'done')
    # A span, from the last report of the print going; after a restart a bound.
    shown = printer['last_ending']
    assert (shown['id'], shown['ended'], shown['ended_at'], shown['ended_after']) == (
        job, 'done', stamp(bench), None if restarted else stamp(bench, 1494))
    [line] = lines(bench)
    assert (line['ended'], line['rule'], line['main_state']) == ('done', 'delivery_job', 'FINISH')


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as handle:
        return json.load(handle)


def test_the_ending_has_the_contracts_shape(bench):
    """The seam with the page: the printer object, the record and the line of a failed delivery
    job have the keys of the contract's examples, which the page's suite reads."""
    job = bench.printing()
    printed(bench, job)
    report(bench, 'FAILED', file=file_of(job), print_error=0x03004001)
    bench.clock.advance(SETTLE)
    bench.relay.tick()
    printer = bench.relay.printer(SAM).body['printer']
    same_shape(printer, example('wizard-front/printer-free-news-failed.json')['printer'],
               'printer')
    record = example('relay-caller/paired-printer-record-last-ending.json')
    same_shape(recorded(bench), record['last_ending'], 'record')
    [line] = lines(bench)
    same_shape(line, dict(example('relay-caller/log-line-printer-ending.json')['fields'],
                          printer=bench.printer_id), 'line')


def test_a_print_stopped_from_the_page_ends_stopped_by_its_user(bench):
    bench.agent = dict(AGENT)
    job = bench.printing()
    printed(bench, job)
    assert bench.relay.stop_print(SAM, job).status == 202
    stop = bench.paired_record()['print_stop']['id']
    bench.sync(dict(running(file_of(job)), print_stops_sent=[stop],
                    watching={'id': 'w' + '1' * 16, 'job': job}))
    report(bench, 'FAILED', file=file_of(job))
    assert ending(bench)['stopped_by'] == {'kind': 'user', 'name': 'Sam Rivera', 'you': False}
    assert ending(bench, SAM)['stopped_by']['you'] is True
    assert recorded(bench)['stopped_by'] == {'kind': 'user', 'user_key': SAM.user_key,
                                             'name': 'Sam Rivera'}


def test_no_print_is_no_ending(bench):
    # A cancel before the start.
    job = bench.send()
    assert bench.relay.cancel(ALEX, job).status == 200
    assert recorded(bench) is None
    # A send that failed before its start was sent.
    job = bench.collected()
    bench.ack(job, ok=False, reason='upload refused', code='delivery.upload_failed')
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'failed'
    assert recorded(bench) is None and ending(bench) is None
    assert lines(bench) == []


# -- rule 2: a print seen at the printer -----------------------------------------------------

def at_printer(bench, file='Bracket.gcode.3mf'):
    """A print someone started on the printer's screen, seen going."""
    report(bench, 'RUNNING', file=file, stg_cur=0, layer=51, mc_percent=60)
    bench.relay.printer(ALEX)              # its figures this print's once seen going
    report(bench, 'RUNNING', file=file, stg_cur=0, layer=51, mc_percent=61)


def test_a_print_seen_at_the_printer(bench):
    at_printer(bench)
    bench.clock.advance(8)
    report(bench, 'FAILED', file='Bracket.gcode.3mf', layer=51, print_error=0x03004001)
    # Held for a cancelling code, as a delivery job's end is.
    assert recorded(bench) is None
    assert bench.relay.may_hold((GROUP, bench.printer_id), {'state': 'error'}, None, None) is False
    bench.clock.advance(SETTLE)
    bench.relay.tick()
    shown = ending(bench)
    assert E_ID.fullmatch(shown['id'])
    assert (shown['ended'], shown['from_penguinslicer'], shown['sender'], shown['description'],
            shown['delivery'], shown['stopped_by']) == ('failed', False, None, None, None, None)
    assert shown['printer_fault']['code'] == '0300-4001'
    assert (shown['ended_at'], shown['ended_after']) == (stamp(bench, SETTLE),
                                                         stamp(bench, SETTLE + 8))
    assert recorded(bench)['rule'] == 'seen_at_printer'


@pytest.mark.parametrize('end, ended, stopped_by', [
    (dict(main='FINISH', layer=74), 'done', None),
    (dict(main='FINISH', layer=74, file=''), 'done', None),       # a P1P names no file then
    (dict(main='FAILED', fail_reason=CANCEL_DECIMAL), 'stopped', {'kind': 'printer'}),
])
def test_a_print_seen_at_the_printer_finished_or_stopped_is_read_at_once(bench, end, ended,
                                                                         stopped_by):
    at_printer(bench)
    report(bench, **{'file': 'Bracket.gcode.3mf', **end})
    shown = ending(bench)
    assert (shown['ended'], shown['stopped_by']) == (ended, stopped_by)


def test_a_cancelling_code_after_the_end_is_a_stop_at_the_printer(bench):
    at_printer(bench)
    report(bench, 'FAILED', file='Bracket.gcode.3mf')
    bench.clock.advance(4.6)
    report(bench, 'FAILED', file='Bracket.gcode.3mf', print_error=0x0300400C)
    assert ending(bench)['stopped_by'] == {'kind': 'printer'}
    assert ending(bench)['ended_at'] == stamp(bench, 4.6)


def test_each_print_at_the_printer_has_its_own_id(bench):
    at_printer(bench)
    report(bench, 'FINISH', file='Bracket.gcode.3mf', layer=74)
    first = ending(bench)['id']
    at_printer(bench)
    report(bench, 'FINISH', file='Bracket.gcode.3mf', layer=74)
    assert E_ID.fullmatch(ending(bench)['id']) and ending(bench)['id'] != first
    assert len(lines(bench)) == 2


def test_a_print_no_longer_followed_keeps_its_sender(bench):
    job = bench.printing()
    bench.clock.advance(712)                    # stale: no word from the printer
    assert bench.relay.stop_following(ALEX, job).status == 200
    shown = ending(bench)
    assert (shown['id'], shown['ended']) == (job, 'stopped_following')
    # The print goes on at the printer, now no delivery job's, and finishes.
    printed(bench, job, layer=60)
    bench.clock.advance(30)
    report(bench, 'FINISH', file=file_of(job), layer=74)
    shown = ending(bench)
    assert E_ID.fullmatch(shown['id'])
    assert (shown['ended'], shown['from_penguinslicer'], shown['delivery'],
            shown['description']) == ('done', True, job, '8 instances of Gusset Plate')
    assert shown['sender'] == {'name': 'Alex Chen', 'you': True}
    assert (shown['layer'], shown['total_layers']) == (74, 74)


# -- rule 3: the printer's word alone ---------------------------------------------------------

@pytest.mark.parametrize('fields, ended, fault', [
    ({'fail_reason': CANCEL_DECIMAL}, 'stopped', None),
    ({'print_error': 0x07008011}, 'failed', '0700-8011'),
    ({}, 'failed', None),
])
def test_the_printers_word_alone(bench, fields, ended, fault):
    report(bench, 'FAILED', **fields)
    shown = ending(bench)
    assert (shown['id'], shown['ended'], shown['from_penguinslicer'], shown['ended_at'],
            shown['ended_after'], shown['ended_age_s'], shown['layer']) == (
        None, ended, None, None, None, None, None)
    assert (shown['printer_fault'] or {}).get('code') == fault
    # Written once for the print: the same word again writes nothing.
    report(bench, 'FAILED', **fields)
    assert len(lines(bench)) == 1


def test_finish_alone_is_no_last_ending(bench):
    report(bench, 'FINISH', layer=74)
    assert ending(bench) is None


def test_the_printers_word_replaces_a_known_done_and_no_other(bench):
    job = bench.printing()
    bench.finish(job)
    assert ending(bench)['ended'] == 'done'
    report(bench, 'FAILED', print_error=0x07008011)
    assert (ending(bench)['id'], ending(bench)['ended']) == (None, 'failed')
    # A later stop read from fail_reason is another word, written once.
    report(bench, 'FAILED', fail_reason=CANCEL_DECIMAL)
    assert ending(bench)['ended'] == 'stopped'
    assert [line['ended'] for line in lines(bench)] == ['done', 'failed', 'stopped']


def test_the_printers_word_never_replaces_a_known_failure(bench):
    at_printer(bench)
    report(bench, 'FAILED', file='Bracket.gcode.3mf', fail_reason=CANCEL_DECIMAL)
    kept = ending(bench)
    report(bench, 'FAILED', fail_reason=CANCEL_DECIMAL)
    report(bench, 'FAILED', print_error=0x07008011)
    assert ending(bench) == kept


# -- the times ---------------------------------------------------------------------------------

def test_exact_span_and_bound(bench):
    # Exact: the end read within seconds of the last report of the print going.
    job = bench.printing()
    printed(bench, job)
    bench.clock.advance(5)
    bench.finish(job)
    shown = ending(bench)
    assert rec.seconds_of(shown['ended_at']) - rec.seconds_of(shown['ended_after']) == 5
    # A span: the printer connector silent for nine hours while a print at the printer went.
    at_printer(bench)
    bench.clock.advance(9 * 3600)
    report(bench, 'FAILED', file='Bracket.gcode.3mf', fail_reason=CANCEL_DECIMAL)
    shown = ending(bench)
    assert rec.seconds_of(shown['ended_at']) - rec.seconds_of(shown['ended_after']) == 9 * 3600
    # A bound: the relay restarted while the printer was silent.
    job = bench.printing()
    printed(bench, job)
    later = bench.restarted()
    later.clock.advance(3600)
    later.finish(job)
    shown = ending(later)
    assert (shown['ended_at'], shown['ended_after']) == (stamp(later), None)


def test_an_end_shown_then_going_again_is_no_end(bench):
    # A delivery job's print shown FAILED once, going again five seconds later, finished two
    # hours after: its time is the finish's, never the moment of the flicker.
    job = bench.printing()
    printed(bench, job)
    report(bench, 'FAILED', file=file_of(job), print_error=0x03004001)
    bench.clock.advance(5)
    printed(bench, job, layer=21)
    bench.clock.advance(7200)
    printed(bench, job, layer=73)
    bench.clock.advance(3)
    report(bench, 'FINISH', file=file_of(job), layer=74)
    shown = ending(bench)
    assert (shown['ended'], shown['ended_at'], shown['ended_after']) == (
        'done', stamp(bench), stamp(bench, 3))


def test_a_restart_in_a_silence_gives_a_bound(bench):
    job = bench.printing()
    printed(bench, job)
    later = bench.restarted()
    later.clock.advance(7200)
    report(later, 'FAILED', file=file_of(job), print_error=0x03004001)
    later.clock.advance(SETTLE)
    later.relay.tick()
    shown = ending(later)
    assert (shown['ended'], shown['ended_after']) == ('failed', None)
    assert shown['ended_at'] == stamp(later, SETTLE)


# -- fail_reason ------------------------------------------------------------------------------

def test_a_stop_from_the_page_reads_stopped_from_fail_reason(bench):
    """The case reported: a print stopped, the relay restarted between, then FAILED with
    print_error already cleared and the cancelling code in fail_reason alone. The stop is read
    at once, never held for its fifteen seconds and never read as a failure."""
    job = bench.printing()
    printed(bench, job)
    later = bench.restarted()
    report(later, 'FAILED', file=file_of(job), print_error=0, fail_reason=CANCEL_DECIMAL)
    shown = ending(later)
    assert (shown['ended'], shown['stopped_by'], shown['printer_fault']) == (
        'stopped', {'kind': 'printer'}, None)
    progress = later.relay.delivery(ALEX, job).body['progress']
    assert (progress['state'], progress['stopped_by']) == ('cancelled', {'kind': 'printer'})
    assert later.relay.printer(ALEX).body['printer']['state'] == 'free'


def test_fail_reason_is_read_only_for_an_ending(bench):
    # The next print's preparation, fail_reason still holding the last print's code
    # (0700-8011, decimal), print_error 0: no fault while it goes, none waiting, no notice.
    job = bench.printing()
    report(bench, 'RUNNING', file=file_of(job), stg_cur=13, fail_reason='117473297', hms=[])
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['current']['printer_fault'] is None
    assert bench.relay.delivery(ALEX, job).body['progress'].get('printer_fault') is None
    report(bench, 'PAUSE', file=file_of(job), stg_cur=16, fail_reason='117473297', hms=[])
    assert bench.relay.printer(ALEX).body['printer']['current']['printer_fault'] is None
    report(bench, 'RUNNING', file=file_of(job), stg_cur=0, layer=3, fail_reason='0')
    bench.finish(job)
    report(bench, 'FINISH', layer=74, fail_reason='117473297')
    bench.clock.advance(120)
    report(bench, 'FINISH', layer=74, fail_reason='117473297')
    assert bench.relay.printer(ALEX).body['printer']['printer_notice'] is None


# -- the record --------------------------------------------------------------------------------

def test_the_ending_survives_a_restart(bench):
    job = bench.printing()
    bench.finish(job)
    before = ending(bench)
    later = bench.restarted()
    later.clock.advance(600)
    assert ending(later) == dict(before, ended_age_s=600)


def test_a_record_of_before(bench):
    # The bench's paired-printer record is one written before this change: no last_ending.
    assert 'last_ending' not in bench.paired_record()
    assert ending(bench) is None
    report(bench, 'FAILED', fail_reason=CANCEL_DECIMAL)
    assert (ending(bench)['id'], ending(bench)['ended']) == (None, 'stopped')


def test_another_write_of_the_record_keeps_the_ending(bench):
    job = bench.printing()
    bench.finish(job)
    # Another front server's write of the whole record, a key this one does not know included.
    name = f'printer/printers/{GROUP}/{bench.printer_id}.json'
    record = json.loads(bench.store.records[name])
    bench.store.put(name, rec.encode(dict(record, unknown_key=stamp(bench))))
    later = bench.restarted()
    assert ending(later)['id'] == job


def test_an_ending_held_in_the_future_is_replaced(bench):
    # A record whose ending lies ahead of the clock (a clock stepped back, a damaged record)
    # does not hold back the next ending.
    job = bench.printing()
    bench.finish(job)
    name = f'printer/printers/{GROUP}/{bench.printer_id}.json'
    record = json.loads(bench.store.records[name])
    ahead = dict(record['last_ending'], ended_at=stamp(bench, -10 ** 8), ended_after=None)
    bench.store.put(name, rec.encode(dict(record, last_ending=ahead)))
    later = bench.restarted()
    report(later, 'IDLE')
    job = later.printing()
    later.finish(job)
    shown = ending(later)
    assert (shown['id'], shown['ended_at'], shown['ended_age_s']) == (job, stamp(later), 0)


def test_removing_the_printer_removes_the_ending(bench):
    job = bench.printing()
    bench.finish(job)
    assert bench.relay.remove_printer(ALEX, bench.printer_id).body == {'removed': True}
    assert bench.relay.printer(ALEX).body['printer']['last_ending'] is None
    assert bench.relay.printers(ALEX).body['printers'] == []


def test_an_ending_the_store_refused_is_written_at_the_next_round(bench):
    job = bench.printing()
    bench.store.fail_writes = True
    assert bench.sync(dict(running(file_of(job), 100), state='finished')).status_code == 503
    bench.store.fail_writes = False
    assert recorded(bench) is None
    bench.relay.tick()
    assert recorded(bench)['id'] == job
    assert len(lines(bench)) == 1


# -- the log -----------------------------------------------------------------------------------

def test_the_printer_ending_line(bench):
    report(bench, 'FAILED', fail_reason=CANCEL_DECIMAL, print_error=0)
    assert lines(bench) == [dict(PRINTER_WORD_LINE, printer=bench.printer_id)]
    job = bench.printing()
    printed(bench, job)
    bench.finish(job)
    line = lines(bench)[-1]
    assert (line['ending_id'], line['rule'], line['ended'], line['delivery'],
            line['main_state']) == (job, 'delivery_job', 'done', job, 'FINISH')


# -- the scenarios of the simulated printer ----------------------------------------------------

def scenario(name):
    with open(os.path.join(SCENARIOS, f'{name}.json'), encoding='utf-8') as handle:
        return json.load(handle)


def play(bench, status, file=''):
    """One status of a scenario as the connector passes it on."""
    filled = json.loads(json.dumps(status).replace('{subtask}', file[:-len('.gcode.3mf')])
                        .replace('{file}', file))
    main = filled.get('gcode_state', 'IDLE')
    named = file if filled.get('subtask_name') else ''
    snapshot = dict(IDLE, state=STATES[main], file=named, job_name=named,
                    printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=filled, printer_report_cut=False)
    assert bench.sync(snapshot).status_code == 200


def play_messages(bench, status, messages, file=''):
    """Each whole message merged into the status, as the connector merges them, played with
    its own `after_s` on the clock. Returns the status at the end."""
    status = dict(status)
    for item in messages:
        bench.clock.advance(item['after_s'])
        part = item['message'].get('print') or {}
        if part.get('command') not in (None, 'push_status'):
            continue
        status.update({k: v for k, v in part.items() if k != 'command'})
        play(bench, status, file)
    return status


def test_each_scenario_played_through():
    # stopped_then_idle: a print stopped from the page, then FAILED with the code in
    # fail_reason standing for hours: stopped by its user, the printer free throughout, and
    # a send taken straight from FAILED.
    bench = Bench(settings=settings()).paired()
    found = scenario('stopped_then_idle')
    job = bench.printing()
    status = play_messages(bench, found['idle'], found['messages_after_start'], file_of(job))
    assert bench.relay.stop_print(SAM, job).status == 202
    stop = bench.paired_record()['print_stop']['id']
    bench.sync(dict(running(file_of(job)), print_stops_sent=[stop]))
    play_messages(bench, status, found['stopped'], file_of(job))
    shown = ending(bench)
    assert (shown['id'], shown['ended'], shown['stopped_by']['name']) == (
        job, 'stopped', 'Sam Rivera')
    assert bench.relay.printer(ALEX).body['printer']['state'] == 'free'
    assert len(lines(bench)) == 1
    assert bench.relay.send(ALEX, sliced_file('6f3c9d20')).status == 202

    # idle_prompt: a level 2 report for 10 s while idle is no notice.
    bench = Bench(settings=settings()).paired()
    found = scenario('idle_prompt')
    play(bench, found['idle'])
    play_messages(bench, found['idle'], found['messages_before_start'])
    assert bench.log.events('printer_notice') == []
    assert bench.relay.printer(ALEX).body['printer']['printer_notice'] is None

    # failed_by_itself: a code in fail_reason, print_error 0: failed with that fault, after
    # its fifteen seconds' wait for a cancelling code.
    bench = Bench(settings=settings()).paired()
    found = scenario('failed_by_itself')
    job = bench.printing()
    play_messages(bench, found['idle'], found['messages_after_start'], file_of(job))
    bench.clock.advance(SETTLE)
    bench.relay.tick()
    shown = ending(bench)
    assert (shown['id'], shown['ended'], shown['printer_fault']['code'], shown['layer']) == (
        job, 'failed', '0300-4006', 51)
    assert shown['printer_fault']['message'] == 'The nozzle is clogged.'

    # failed_before_pairing: the first report already FAILED: the printer's word alone.
    bench = Bench(settings=settings()).paired()
    play(bench, scenario('failed_before_pairing')['idle'])
    shown = ending(bench)
    assert (shown['id'], shown['ended'], shown['ended_at'], shown['printer_fault']) == (
        None, 'failed', None, None)
