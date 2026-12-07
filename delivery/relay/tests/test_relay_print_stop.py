"""The relay's print stop (PR-11, T11.4; the design of Thu 2026-12-03, "Stopping a print";
contracts/relay-caller.md and contracts/connector-relay.md, "To be built").

Any user of the group asks the relay to stop the print going on; the relay writes the print
stop to the paired-printer record before it answers, gives it at each sync to a connector that
lists `print_stop`, learns from the sync's `print_stops_sent` that the connector told the
printer, lapses it a minute after the asking when the connector did not, and calls the
printer not stopped thirty seconds after the sending when the print is still going. A print
that ends after the sending ends stopped by the user who asked; one that finishes first ends
done, and the print stop is dropped. Every step is on the fake clock."""

import re

import pytest

from penguin_delivery_relay import RelaySettings, StoreUnavailable, UnknownDelivery, errors
from penguin_delivery_relay import records as rec

from service_fakes import (AGENT, ALEX, ALEX_ELSEWHERE, IDLE, NO_STOP_AGENT, SAM, Bench, example,
                           running)

#: The connector of this version, which can stop a print.
STOPPING = dict(AGENT)
#: Two watches of the connector's: `w` and sixteen hexadecimal digits.
W1 = 'w' + '1' * 16
W2 = 'w' + '2' * 16
STOP_ID = re.compile(r's[0-9a-f]{16}')
STOP_SENTENCE = errors.AT_THE_PRINTER + ' To stop the print instead, press Stop print.'


@pytest.fixture
def bench():
    bench = Bench()
    bench.agent = dict(STOPPING)
    return bench.paired()


def file_of(job):
    return f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'


def sync(bench, snapshot=IDLE, *, watch=None, job=None, sent=(), progress=None, answers=None):
    """One sync of the connector: its snapshot, the print it watches, the print stops it
    has sent and the printer's answers to its stop message. Returns the answer's body."""
    body = dict(snapshot)
    body['watching'] = None if watch is None else {'id': watch, 'job': job}
    body['print_stops_sent'] = list(sent)
    body['print_stop_answers'] = answers
    answer = bench.sync(body, progress)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def going(bench, job, **fields):
    """A sync while the printer prints the delivery job, watched as W1."""
    return sync(bench, running(file_of(job)), watch=W1, job=job, **fields)


def printing(bench, asker=ALEX):
    job = bench.printing(asker)
    going(bench, job)
    return job


def ended(job, state='error'):
    return dict(running(file_of(job)), state=state)


def current(bench, asker=ALEX):
    return bench.relay.printer(asker).body['printer']['current']


def stop_record(bench):
    return bench.paired_record().get('print_stop')


# -- the spec's table "What happens to a print stop", one test for each row -----------------

@pytest.mark.parametrize('after', ['error', 'idle'])
def test_the_connector_tells_the_printer_and_the_print_ends_stopped_by_that_user(bench, after):
    job = printing(bench)
    answer = bench.relay.stop_print(SAM, job)
    assert answer.status == 202
    stop = stop_record(bench)
    assert STOP_ID.fullmatch(stop['id'])
    assert stop == {'id': stop['id'], 'print': job, 'watch': W1, 'job': job,
                    'asked_by': {'user_key': SAM.user_key, 'name': 'Sam Rivera'},
                    'asked_at': rec.stamp(bench.clock.now()), 'given_at': None,
                    'sent_at': None, 'state': 'asked'}
    shown = answer.body['printer']['current']
    assert (shown['print'], shown['stop_offered']) == (job, True)
    assert shown['print_stop'] == {'state': 'asked', 'by': {'name': 'Sam Rivera', 'you': True},
                                   'asked_at': stop['asked_at'], 'error': None}
    assert current(bench, ALEX)['print_stop']['by'] == {'name': 'Sam Rivera', 'you': False}

    given = going(bench, job)['print_stop']
    assert given == {'id': stop['id'], 'watch': W1, 'job': job}
    assert stop_record(bench)['state'] == 'given'
    # Given again after it was sent, so that a connector whose word was lost says it again.
    assert going(bench, job, sent=[stop['id']])['print_stop'] == given
    assert stop_record(bench)['state'] == 'sent'

    end = ended(job) if after == 'error' else IDLE
    assert 'print_stop' not in sync(bench, end, sent=[stop['id']])
    final = bench.relay.delivery(ALEX, job).body['progress']
    assert (final['state'], final['stopped_by'], final['printer_fault']) == (
        'cancelled', {'kind': 'user', 'name': 'Sam Rivera', 'you': False}, None)
    assert bench.relay.delivery(SAM, job).body['progress']['stopped_by']['you'] is True
    record = bench.record(job)
    assert (record['ended'], record['stopped_by']) == (
        'cancelled', {'kind': 'user', 'user_key': SAM.user_key, 'name': 'Sam Rivera'})
    assert 'print_stop' not in bench.paired_record()
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'free'
    assert (printer['last_print']['ended'], printer['last_print']['stopped_by']) == (
        'stopped', {'kind': 'user', 'name': 'Sam Rivera', 'you': False})


def test_a_print_stop_pressed_before_the_printer_shows_the_print_is_held_then_sent(bench):
    job = bench.collected()
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    assert current(bench, SAM)['stop_offered'] is True
    assert bench.relay.stop_print(SAM, job).status == 202
    stop = stop_record(bench)
    assert (stop['watch'], stop['job']) == (None, job)
    held = {'id': stop['id'], 'watch': None, 'job': job}
    assert sync(bench)['print_stop'] == held
    assert bench.ack(job).status_code == 200
    assert going(bench, job)['print_stop'] == held
    going(bench, job, sent=[stop['id']])
    sync(bench, ended(job), sent=[stop['id']])
    assert bench.record(job)['stopped_by'] == {'kind': 'user', 'user_key': SAM.user_key,
                                               'name': 'Sam Rivera'}


def test_the_printer_did_not_stop_at_thirty_seconds_after_sent(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    going(bench, job, sent=[stop_id])
    bench.clock.advance(29)
    assert going(bench, job, sent=[stop_id])['print_stop']['id'] == stop_id
    assert stop_record(bench)['state'] == 'sent'
    bench.clock.advance(1)
    assert 'print_stop' not in going(bench, job, sent=[stop_id])
    assert stop_record(bench)['state'] == 'not_stopped'
    shown = current(bench, SAM)
    assert shown['stop_offered'] is True
    assert shown['print_stop']['state'] == 'not_stopped'
    error = shown['print_stop']['error']
    assert (error['code'], error['message'], error['remedy'], error['retryable']) == (
        'delivery.printer_did_not_stop', 'The printer did not stop.',
        "Stop the print at the printer's screen.", True)
    assert stop_id in error['detail']
    # Stop print is offered again, and pressing it makes a new print stop.
    assert bench.relay.stop_print(ALEX, job).status == 202
    again = stop_record(bench)
    assert (again['state'], again['asked_by']['name']) == ('asked', 'Alex Chen')
    assert again['id'] != stop_id


#: The H2S's answer to the plain stop it refused on Sat 2026-12-05, and its echo of a stop it
#: took (seen of a stop at its screen, with its own `sequence_id`).
REFUSED = {'result': 'FAIL', 'reason': 'ERROR COMMAND', 'is_from_mqtt': True}
SEQUENCE = '123456789'


def answered(stop_id, *answers, sequence=SEQUENCE):
    return {'id': stop_id, 'sequence_id': sequence, 'answers': list(answers)}


def test_a_refusal_by_the_printer_ends_the_print_stop_at_once_with_its_reason(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    # Sent and refused in one sync, no time passing: the thirty seconds are not waited out.
    after = going(bench, job, sent=[stop_id], answers=answered(stop_id, REFUSED, sequence=None))
    assert 'print_stop' not in after
    stop = stop_record(bench)
    assert (stop['state'], stop['refused']['result'], stop['refused']['reason']) == (
        'not_stopped', 'FAIL', 'ERROR COMMAND')
    shown = current(bench, SAM)['print_stop']
    error = shown['error']
    assert (error['code'], error['message'], error['remedy'], error['retryable']) == (
        'delivery.printer_refused_stop', 'The printer refused to stop the print.',
        "The print can be stopped at the printer's screen.", True)
    assert "'ERROR COMMAND'" in error['detail']
    # The contract's example, but for its ids and times.
    told = example('wizard-front/printer-print-stop-refused.json')['printer']['current']
    assert set(shown) == set(told['print_stop'])
    assert {k: v for k, v in error.items() if k != 'detail'} == {
        k: v for k, v in told['print_stop']['error'].items() if k != 'detail'}
    lines = [f for _c, event, f in bench.log if event == 'print_stop_refused']
    assert [(f['print_stop'], f['result'], f['reason']) for f in lines] == [
        (stop_id, 'FAIL', 'ERROR COMMAND')]
    # The answer repeated at the next sync changes nothing and says nothing again.
    going(bench, job, sent=[stop_id], answers=answered(stop_id, REFUSED, sequence=None))
    assert len([1 for _c, event, _f in bench.log if event == 'print_stop_refused']) == 1
    # The stop no longer decides the end: a stop at the screen is the printer's.
    sync(bench, dict(ended(job), printer_report={'gcode_state': 'FAILED',
                                                  'print_error': 0x0300400C}))
    assert bench.record(job)['stopped_by'] == {'kind': 'printer'}


def test_the_contracts_example_of_a_refusal_is_read_as_one():
    from penguin_delivery_relay import service
    body = example('connector-relay/sync-body-stop-answered.json')
    stop_id, sequence, answers = service.read_stop_answers(body['print_stop_answers'])
    assert stop_id in body['print_stops_sent']
    assert [service.answers_our_stop(a, sequence) for a in answers] == [True]
    assert answers[0]['result'] == 'FAIL'


@pytest.mark.parametrize('answer, sequence, ours', [
    ({'result': 'FAIL', 'sequence_id': SEQUENCE}, SEQUENCE, True),
    ({'result': 'FAIL', 'sequence_id': '285'}, SEQUENCE, False),       # the screen's own stop
    ({'result': 'FAIL', 'is_from_mqtt': True}, None, True),            # as seen, no sequence
    ({'result': 'FAIL', 'is_from_mqtt': True}, SEQUENCE, True),
    ({'result': 'FAIL'}, None, False),
    ({'result': 'FAIL', 'is_from_mqtt': False}, None, False),
    ({'result': 'FAIL', 'sequence_id': '285'}, None, False),
])
def test_an_answer_is_to_the_connectors_stop_by_its_sequence_id_or_over_mqtt_with_none(
        answer, sequence, ours):
    from penguin_delivery_relay import service
    assert service.answers_our_stop(answer, sequence) is ours


def test_an_answer_not_to_the_connectors_stop_or_to_another_print_stop_changes_nothing(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    screen = {'result': 'FAIL', 'reason': 'ERROR COMMAND', 'sequence_id': '285'}
    going(bench, job, sent=[stop_id], answers=answered(stop_id, screen))
    going(bench, job, sent=[stop_id], answers=answered('s' + '9' * 16, REFUSED))
    # A `sequence_id` of another form is still a sequence id, never the case of none.
    numbered = {'result': 'FAIL', 'sequence_id': 285, 'is_from_mqtt': True}
    going(bench, job, sent=[stop_id], answers=answered(stop_id, numbered))
    assert stop_record(bench)['state'] == 'sent'


@pytest.mark.parametrize('result', ['ERROR', 'fail', '', 'ok'])
def test_any_result_but_success_is_a_refusal(bench, result):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    going(bench, job, sent=[stop_id],
          answers=answered(stop_id, {'result': result, 'sequence_id': SEQUENCE}))
    assert stop_record(bench)['refused']['result'] == result.upper()


def test_a_refusal_read_after_the_printer_took_the_stop_changes_nothing(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    echo = {'result': 'SUCCESS', 'sequence_id': SEQUENCE}
    going(bench, job, sent=[stop_id], answers=answered(stop_id, echo))
    # The success left the connector's last five; a refusal to the same message is read.
    going(bench, job, sent=[stop_id],
          answers=answered(stop_id, {'result': 'FAIL', 'sequence_id': SEQUENCE}))
    stop = stop_record(bench)
    assert stop['state'] == 'sent' and 'refused' not in stop


def test_a_success_is_a_line_once_and_the_print_ends_stopped_by_that_user(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    echo = {'result': 'SUCCESS', 'reason': 'SUCCESS', 'sequence_id': SEQUENCE,
            'is_from_mqtt': True}
    going(bench, job, sent=[stop_id], answers=answered(stop_id, echo))
    going(bench, job, sent=[stop_id], answers=answered(stop_id, echo))
    stop = stop_record(bench)
    assert (stop['state'], stop['accepted_at']) == ('sent', rec.stamp(bench.clock.now()))
    lines = [f for _c, event, f in bench.log if event == 'print_stop_accepted']
    assert [(f['print_stop'], f['result']) for f in lines] == [(stop_id, 'SUCCESS')]
    sync(bench, ended(job), sent=[stop_id], answers=answered(stop_id, echo))
    assert bench.record(job)['stopped_by']['kind'] == 'user'


@pytest.mark.parametrize('value', [
    None, [], 'FAIL', {'id': 'nope', 'sequence_id': None, 'answers': [REFUSED]},
    {'id': 's' + '4' * 16, 'sequence_id': 7, 'answers': [REFUSED]},
    {'id': 's' + '4' * 16, 'sequence_id': None, 'answers': {'result': 'FAIL'}},
    {'id': 's' + '4' * 16, 'sequence_id': None, 'answers': [{'result': 3}, 'x', None]},
])
def test_answers_of_another_shape_are_read_as_none(value):
    from penguin_delivery_relay import service
    read = service.read_stop_answers(value)
    assert read is None or read[2] == []


def test_only_the_first_five_answers_are_read_and_their_texts_are_cut():
    from penguin_delivery_relay import service
    many = [{'result': 'fail', 'reason': 'r' * 500}] * 9
    stop_id, sequence, read = service.read_stop_answers(
        {'id': 's' + '4' * 16, 'sequence_id': 'x' * 500, 'answers': many})
    assert len(read) == service.MAX_STOP_ANSWERS
    assert read[0] == {'result': 'FAIL', 'reason': 'r' * service.MAX_ANSWER_TEXT}
    assert len(sequence) == service.MAX_ANSWER_TEXT


def test_it_lapses_at_sixty_seconds_and_not_at_fifty_nine(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    bench.clock.advance(59)
    bench.relay.tick()
    assert stop_record(bench)['state'] == 'given'
    bench.clock.advance(1)
    bench.relay.tick()
    assert stop_record(bench)['state'] == 'lapsed'
    assert 'print_stop' not in going(bench, job)
    error = current(bench, SAM)['print_stop']['error']
    assert (error['code'], error['message'], error['remedy'], error['retryable']) == (
        'delivery.print_stop_lapsed', 'The print could not be stopped from here.',
        "Stop it at the printer's screen.", True)
    assert stop_id in error['detail']
    assert len(bench.log.events('print_stop_lapsed')) == 1
    # The print goes on; the print stop is gone with it when it ends.
    bench.finish(job)
    assert 'print_stop' not in bench.paired_record()


def test_it_lapses_on_a_status_request_between_two_rounds(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    bench.clock.advance(60)
    assert current(bench, ALEX)['print_stop']['state'] == 'lapsed'
    assert stop_record(bench)['state'] == 'lapsed'


def test_a_print_that_finishes_first_ends_done_and_the_print_stop_is_dropped(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    bench.finish(job)
    assert bench.record(job)['ended'] == 'done'
    assert 'stopped_by' not in bench.record(job)
    assert 'print_stop' not in bench.paired_record()
    dropped = bench.log.events('print_stop_dropped')
    assert [line['print_stop'] for line in dropped] == [stop_id]
    assert dropped[0]['why'] == 'the print finished first'


def test_a_print_that_finishes_after_the_stop_was_sent_still_ends_done(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job, sent=[stop_id])
    sync(bench, ended(job, 'finished'), sent=[stop_id])
    assert bench.record(job)['ended'] == 'done'
    assert 'print_stop' not in bench.paired_record()


# -- written before it is answered, and across restarts ---------------------------------------

def test_it_is_written_before_it_is_answered_and_a_store_failure_changes_nothing(bench):
    job = printing(bench)
    bench.store.fail_writes = True
    with pytest.raises(StoreUnavailable):
        bench.relay.stop_print(SAM, job)
    bench.store.fail_writes = False
    assert 'print_stop' not in bench.paired_record()
    assert 'print_stop' not in going(bench, job)
    assert current(bench, SAM)['print_stop'] is None
    assert bench.log.events('print_stop_asked') == []
    # Nothing was counted: the user's ten presses a minute are all still there.
    for _ in range(10):
        assert bench.relay.stop_print(SAM, job).status == 202
    # Once answered, the record holds it.
    assert stop_record(bench)['state'] == 'asked'


def test_after_a_restart_of_the_relay_it_is_given_again_and_its_minute_counts_from_when_it_was_asked(
        bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    first = stop_record(bench)
    going(bench, job)
    given_at = stop_record(bench)['given_at']
    bench.clock.advance(40)
    bench = bench.restarted()
    assert going(bench, job)['print_stop'] == {'id': first['id'], 'watch': W1, 'job': job}
    assert stop_record(bench)['given_at'] == given_at
    bench.clock.advance(19)
    bench.relay.tick()
    assert stop_record(bench)['state'] == 'given'
    bench.clock.advance(1)
    bench.relay.tick()
    assert stop_record(bench)['state'] == 'lapsed'


def test_a_print_stops_id_named_as_sent_twice_is_one_fact(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    going(bench, job, sent=[stop_id])
    sent_at = stop_record(bench)['sent_at']
    bench.clock.advance(5)
    going(bench, job, sent=[stop_id, stop_id])
    assert stop_record(bench)['sent_at'] == sent_at
    assert len(bench.log.events('print_stop_sent')) == 1


def test_a_relay_restarted_after_the_connector_sent_learns_it_at_the_next_sync_and_the_print_ends_stopped_by_that_user(
        bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    # The connector tells the printer; the sync that would have said so is lost to a deploy,
    # and the next one, to the new relay, says it with the printer's report of the end.
    bench = bench.restarted()
    sync(bench, ended(job), sent=[stop_id])
    record = bench.record(job)
    assert (record['ended'], record['stopped_by']) == (
        'cancelled', {'kind': 'user', 'user_key': SAM.user_key, 'name': 'Sam Rivera'})
    assert 'print_stop' not in bench.paired_record()


def test_a_print_stop_written_as_sent_before_a_restart_ends_the_print_stopped_by_that_user(
        bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job, sent=[stop_id])
    bench = bench.restarted()
    # The connector, restarted too, has no word of what it sent.
    sync(bench, ended(job))
    assert bench.record(job)['stopped_by']['kind'] == 'user'


# -- one print stop, for its own print only ---------------------------------------------------

def test_a_print_stop_naming_the_first_prints_watch_is_never_given_for_a_second_print(bench):
    at_printer = running('Bracket.gcode.3mf')
    sync(bench, at_printer, watch=W1)
    shown = current(bench, SAM)
    assert (shown['from_penguinslicer'], shown['print'], shown['stop_offered']) == (
        False, W1, True)
    assert bench.relay.stop_print(SAM, W1).status == 202
    stop_id = stop_record(bench)['id']
    assert sync(bench, at_printer, watch=W1)['print_stop'] == {'id': stop_id, 'watch': W1,
                                                                'job': None}
    # The same file printed again: a new watch, and the first print's stop is never given.
    for _ in range(3):
        assert 'print_stop' not in sync(bench, at_printer, watch=W2)
    assert current(bench, SAM)['print_stop'] is None
    answer = bench.relay.stop_print(SAM, W1)
    assert (answer.status, answer.body['code']) == (409, 'delivery.nothing_printing')


def test_a_print_started_at_the_printer_is_stopped_and_the_printer_reads_free(bench):
    at_printer = running('Bracket.gcode.3mf')
    sync(bench, at_printer, watch=W1)
    assert bench.relay.stop_print(ALEX, W1).status == 202
    stop_id = stop_record(bench)['id']
    sync(bench, at_printer, watch=W1)
    sync(bench, at_printer, watch=W1, sent=[stop_id])
    sync(bench, dict(at_printer, state='error'), sent=[stop_id])
    assert 'print_stop' not in bench.paired_record()
    printer = bench.relay.printer(SAM).body['printer']
    assert (printer['state'], printer['current']) == ('free', None)
    assert bench.log.events('print_stop_dropped')[-1]['why'] == 'the print ended'


@pytest.mark.parametrize('kept', [True, False])
def test_a_reprint_at_the_screen_of_a_sent_file_is_stopped_by_its_watch_alone(bench, kept):
    # The file PenguinSlicer sent earlier, started again at the printer's screen: its name
    # still carries the ended delivery job's id, which the connector's watch names.
    job = printing(bench)
    sync(bench, ended(job, 'finished'))
    assert bench.record(job)['ended'] == 'done'
    sync(bench, IDLE)
    if not kept:                                  # the ended job's record is gone after a day
        bench.clock.advance(bench.relay.settings.record_keep_s + 1)
        bench.relay.tick()
    again = running(file_of(job))
    sync(bench, again, watch=W2, job=job)
    shown = current(bench, SAM)
    assert (shown['from_penguinslicer'], shown['print'], shown['stop_offered']) == (
        False, W2, True)
    assert bench.relay.stop_print(SAM, W2).status == 202
    stop = stop_record(bench)
    assert (stop['print'], stop['watch'], stop['job']) == (W2, W2, None)
    assert sync(bench, again, watch=W2, job=job)['print_stop'] == {
        'id': stop['id'], 'watch': W2, 'job': None}
    sync(bench, again, watch=W2, job=job, sent=[stop['id']])
    assert stop_record(bench)['state'] == 'sent'
    sync(bench, dict(again, state='error'), sent=[stop['id']])
    assert 'print_stop' not in bench.paired_record()
    assert bench.log.events('print_stop_dropped')[-1]['why'] == 'the print ended'
    if kept:
        assert 'stopped_by' not in bench.record(job)
        assert bench.record(job)['ended'] == 'done'


def _not_stopped(bench, job):
    """A print stop of the job sent to the printer, which goes on printing past the thirty
    seconds; then an hour of the print going on."""
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job)
    going(bench, job, sent=[stop_id])
    bench.clock.advance(30)
    going(bench, job, sent=[stop_id])
    assert stop_record(bench)['state'] == 'not_stopped'
    bench.clock.advance(3600)
    going(bench, job)


@pytest.mark.parametrize('restart', [False, True])
def test_a_print_the_printer_did_not_stop_that_later_fails_ends_failed_with_its_fault(
        bench, restart):
    job = printing(bench)
    _not_stopped(bench, job)
    if restart:
        bench = bench.restarted()
    sync(bench, dict(ended(job), error='PRINT_ERROR_0300800A'))
    final = bench.relay.delivery(ALEX, job).body['progress']
    assert final['state'] == 'failed'
    assert 'stopped_by' not in final
    assert final['printer_fault']['code'] == '0300-800A'
    assert final['error']['code'] == 'delivery.print_failed'
    last = bench.relay.printer(ALEX).body['printer']['last_print']
    assert (last['ended'], last['stopped_by']) == ('failed', None)
    assert last['printer_fault']['code'] == '0300-800A'


@pytest.mark.parametrize('restart', [False, True])
def test_a_print_the_printer_did_not_stop_that_is_stopped_at_its_screen_is_stopped_by_the_printer(
        bench, restart):
    job = printing(bench)
    _not_stopped(bench, job)
    if restart:
        bench = bench.restarted()
    sync(bench, dict(ended(job), error='PRINT_ERROR_0300400C'))
    final = bench.relay.delivery(ALEX, job).body['progress']
    assert (final['state'], final['stopped_by']) == ('cancelled', {'kind': 'printer'})
    assert bench.record(job)['stopped_by'] == {'kind': 'printer'}


def test_two_users_pressing_at_once_make_one_print_stop(bench):
    job = printing(bench)
    # A second front server process on the same store, which has heard the connector and
    # read the group's records before either press.
    other = bench.restarted()
    going(other, job)
    alex = bench.relay.stop_print(ALEX, job)
    sam = other.relay.stop_print(SAM, job)
    assert (alex.status, sam.status) == (202, 202)
    assert sam.body['printer']['current']['print_stop']['by'] == {'name': 'Alex Chen',
                                                                  'you': False}
    asked = bench.log.events('print_stop_asked') + other.log.events('print_stop_asked')
    assert len(asked) == 1
    stop_id = stop_record(bench)['id']
    # In one process the same: a second press answers with the same one.
    assert bench.relay.stop_print(SAM, job).status == 202
    assert stop_record(bench)['id'] == stop_id
    assert len(bench.log.events('print_stop_asked')) == 1


def test_nothing_printing_and_already_finished_and_unavailable_are_each_refused_with_their_code(
        bench):
    answer = bench.relay.stop_print(SAM, W2)
    assert answer.status == 409
    assert {key: answer.body[key] for key in ('code', 'message', 'remedy', 'retryable')} == {
        'code': 'delivery.nothing_printing',
        'message': 'Nothing is printing now, so there is nothing to stop.',
        'remedy': "Look at the printer's status at the top of the panel.", 'retryable': False}

    job = bench.collected()
    answer = bench.relay.stop_print(SAM, job)
    assert (answer.status, answer.body['code'], answer.body['action']) == (
        409, 'delivery.not_started', 'cancel')
    assert answer.body['message'] == ('This print has not been started on the printer yet, so '
                                      'it can still be cancelled.')
    bench.uploading(job)
    bench.start(job)
    bench.ack(job)
    going(bench, job)
    bench.finish(job)
    answer = bench.relay.stop_print(SAM, job)
    assert (answer.status, answer.body['code'], answer.body['message']) == (
        409, 'delivery.already_finished',
        'This print has already ended, so there is nothing to cancel, stop or stop following.')

    bench.agent = dict(NO_STOP_AGENT)             # a connector that cannot stop a print
    job = printing(bench)
    answer = bench.relay.stop_print(SAM, job)
    assert answer.status == 409
    assert {key: answer.body[key] for key in ('code', 'message', 'remedy', 'retryable')} == {
        'code': 'delivery.print_stop_unavailable',
        'message': 'This printer connector is out of date and cannot stop a print from '
                   'PenguinSlicer.',
        'remedy': "Stop the print on the printer's screen. Restart the printer connector to "
                  'update it, so that later prints can be stopped from PenguinSlicer.',
        'retryable': False}
    assert 'print_stop' not in bench.paired_record()

    for nonsense in ('', 'x', 'j' + 'z' * 8, W1 + '0', 'W' + '1' * 16, 'j00000000'):
        with pytest.raises(UnknownDelivery):
            bench.relay.stop_print(SAM, nonsense)


def test_any_user_of_the_group_may_stop_and_another_group_cannot(bench):
    job = printing(bench)
    with pytest.raises(UnknownDelivery):
        bench.relay.stop_print(ALEX_ELSEWHERE, job)
    answer = bench.relay.stop_print(ALEX_ELSEWHERE, W1)
    assert (answer.status, answer.body['code']) == (409, 'delivery.nothing_printing')
    assert 'print_stop' not in bench.paired_record()
    assert bench.relay.stop_print(SAM, job).status == 202
    assert stop_record(bench)['asked_by']['user_key'] == SAM.user_key


def test_a_connector_without_the_ability_is_given_none_and_none_is_offered(bench):
    job = printing(bench)
    assert bench.relay.stop_print(SAM, job).status == 202      # asked while it could
    bench.agent = dict(NO_STOP_AGENT)  # the connector started again, of the previous version
    assert 'print_stop' not in going(bench, job)
    shown = current(bench, SAM)
    assert (shown['print'], shown['stop_offered']) == (job, False)
    assert stop_record(bench)['state'] == 'asked'
    answer = bench.relay.stop_print(SAM, job)
    assert (answer.status, answer.body['code']) == (409, 'delivery.print_stop_unavailable')
    # A print started at the printer has no id such a connector names.
    bench.finish(job)
    sync(bench, running('Bracket.gcode.3mf'))
    shown = current(bench, SAM)
    assert (shown['print'], shown['stop_offered']) == (None, False)


def test_the_presses_are_counted_with_the_users_other_changes(bench):
    job = printing(bench, SAM)
    for _ in range(9):                 # the send was the first of Sam's ten
        assert bench.relay.stop_print(SAM, job).status == 202
    answer = bench.relay.stop_print(SAM, job)
    assert (answer.status, answer.body['code']) == (429, 'delivery.rate_limited')
    assert 'Retry-After' in answer.headers


# -- what the page and the connector are given ------------------------------------------------

def test_a_delivery_jobs_report_carries_its_print_stop_and_the_whole_sentence_at_the_printer(
        bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    progress = bench.relay.delivery(ALEX, job).body['progress']
    assert progress['print_stop']['by'] == {'name': 'Sam Rivera', 'you': False}
    subscription = bench.relay.subscribe(SAM, job, lambda report: None)
    assert subscription.first['print_stop']['by'] == {'name': 'Sam Rivera', 'you': True}
    subscription.close()
    sync(bench, dict(running(file_of(job)), state='paused'), watch=W1, job=job)
    assert current(bench, ALEX)['at_the_printer'] == STOP_SENTENCE
    assert bench.relay.delivery(ALEX, job).body['progress']['at_the_printer'] == STOP_SENTENCE


def test_without_the_ability_the_sentence_at_the_printer_does_not_name_stop_print(bench):
    bench.agent = dict(NO_STOP_AGENT)
    job = bench.printing()
    sync(bench, dict(running(file_of(job)), state='paused'))
    assert current(bench, ALEX)['at_the_printer'] == errors.AT_THE_PRINTER
    assert current(bench, ALEX)['stop_offered'] is False


@pytest.mark.parametrize('watching', [
    {'id': 'w123'}, {'id': 'W' + 'A' * 16, 'job': None}, W1, [W1], {'id': W1 + 'f'},
    {'id': W1, 'job': 'j../x'}, {'id': W1, 'job': 7}, {'id': 5}, {}])
def test_a_watch_of_another_shape_is_no_watch(bench, watching):
    body = dict(running('Bracket.gcode.3mf'), watching=watching, print_stops_sent=[])
    assert bench.sync(body).status_code == 200
    shown = current(bench, SAM)
    assert (shown['print'], shown['stop_offered']) == (None, False)


@pytest.mark.parametrize('sent', [
    'not a list', {'s': 1}, [None, 5, ['x'], 's' + 'x' * 10_000], ['s' + '0' * 16] * 1000])
def test_print_stops_sent_of_another_shape_change_nothing(bench, sent):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    body = dict(running(file_of(job)), watching={'id': W1, 'job': job}, print_stops_sent=sent)
    assert bench.sync(body).status_code == 200
    assert stop_record(bench)['state'] == 'given'


def test_only_the_first_twenty_ids_named_as_sent_are_read(bench):
    job = printing(bench)
    bench.relay.stop_print(SAM, job)
    stop_id = stop_record(bench)['id']
    going(bench, job, sent=['s' + '0' * 16] * 20 + [stop_id])
    assert stop_record(bench)['state'] == 'given'
    going(bench, job, sent=[stop_id])
    assert stop_record(bench)['state'] == 'sent'


def test_the_two_intervals_are_settings(bench):
    settings = RelaySettings()
    assert (settings.print_stop_lapse_s, settings.printer_not_stopped_s) == (60.0, 30.0)
    quick = Bench(settings=RelaySettings(print_stop_lapse_s=0.5, printer_not_stopped_s=0.25))
    quick.agent = dict(STOPPING)
    quick.paired()
    job = printing(quick)
    quick.relay.stop_print(SAM, job)
    quick.clock.advance(0.5)
    quick.relay.tick()
    assert quick.paired_record()['print_stop']['state'] == 'lapsed'
    quick.relay.stop_print(SAM, job)
    stop_id = quick.paired_record()['print_stop']['id']
    going(quick, job, sent=[stop_id])
    quick.clock.advance(0.25)
    quick.relay.tick()
    assert quick.paired_record()['print_stop']['state'] == 'not_stopped'
