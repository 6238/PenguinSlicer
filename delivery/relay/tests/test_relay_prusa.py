"""Prusa printers in the relay (contracts/relay-caller.md and connector-relay.md, "Prusa
printers"; docs/specs/2026-12-29-prusa-printers-design-details.md): the addition, the send to
its end, the connection change, the three values, and what a printer connector that does not list
`prusa_link` is given and not given.

The contract's Relay on the fakes of service_fakes, on the fake clock."""

import dataclasses
import json
import os
import re
from pathlib import Path

import pytest

from penguin_delivery_relay import PlateNeeds, RelaySettings, connection_change, errors, kinds
from penguin_delivery_relay import model_families as mf
from penguin_delivery_relay import printer_records as prc
from penguin_delivery_relay import prusalink_reading
from penguin_delivery_relay.abilities import RELAYS

from service_fakes import (AGENT, ALEX, CONNECTOR, GROUP, SAM, Bench, example, same_shape,
                           sliced_file)
from test_printer_values import Fetch

with open(os.path.join(os.path.dirname(__file__), '..', '..', 'tests', 'fixtures',
                       'prusalink-answers.json'), encoding='utf-8') as handle:
    PRUSALINK = json.load(handle)
STATES = {state['name']: state for state in PRUSALINK['states']}

ADDITION = 'c2d9f4a60b83e71c5'
#: A second addition, of another Prusa.
SECOND = 'c71f0a5b2d94e8c36'
#: A made-up username and password, and what is typed in the place of either.
LOGIN, TYPED = ('maker', 'made up words'), 'another'
VALUES = {'address': '192.168.1.60', 'username': LOGIN[0], 'password': LOGIN[1]}
PRUSA = prc.printer_id_for(GROUP, ADDITION)
LACKING = frozenset(RELAYS) - {'prusa_link', 'prusa_models'}
#: What the first connector that serves a Prusa lists: it knows the MK3S+ alone.
MK3S_ONLY = frozenset(RELAYS) - {'prusa_models'}
#: A Prusa's plate.
NEEDS = PlateNeeds(material='PETG', nozzle_diameter_mm=0.4, nozzle_flow='standard',
                   filament_id=None, printer_model='Prusa MK3S+')
#: What a Prusa's sentences never name: a Bambu Lab printer's own things.
BAMBU_WORDS = re.compile(r'Bambu|LAN Only|Developer Mode|access code|serial|storage card|spool|AMS|'
                         r'touchscreen', re.IGNORECASE)


def lists(bench, abilities):
    """The bench's connector lists these abilities from now on."""
    bench.agent = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(sorted(abilities))})


def add(bench, model=None, **changed):
    return bench.relay.add_printer(ALEX, CONNECTOR, 'Bench MK3S+', dict(VALUES, **changed),
                                   ADDITION, kind='prusa', model=model)


def entry(state, *, file=None, **more):
    """The connector's entry of the Prusa in a state of the fixture; `file` in place of the
    print's name there."""
    row = STATES[state]
    text = json.dumps({'status': row['status'], 'job': row['job']})
    shown = dict(row['entry'])
    case = shown.pop('outage_case')
    if file is not None and shown['file']:
        text = text.replace(shown['file'], file)
        shown['file'] = file
    answers = json.loads(text)
    body = dict(shown, printer=PRUSA, kind='prusa', unrecognised=None, job_name=shown['file'],
                stage_code=None, layer=0, layers=0, whole=True, model='MK3S+',
                found_by='typed', found_age_s=None, report_age_s=0,
                printer_report=dict(answers, nozzle_diameter=0.4), printer_report_cut=False)
    if case is not None:
        body.update(printer_report=None, outage={'case': case})
    return dict(body, **more)


def sync(bench, *entries, results=(), hold=False):
    answer = bench.sync_body({'boot': 'b71c0e2a', 'os': 'Windows', 'hold': hold,
                              'connection_changes': list(results), 'checking': [],
                              'printers': list(entries)})
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


@pytest.fixture
def bench():
    """A group with one printer connector and one Prusa, added through it."""
    bench = Bench(settings=RelaySettings(
        end_settle_s=0.0, changes_per_minute=1000, status_per_minute=1000,
        program_abilities=lambda system: frozenset(RELAYS))).connector_paired()
    sync(bench)
    assert add(bench).status == 202
    sync(bench)
    sync(bench, entry('idle'), results=[{
        'id': ADDITION, 'printer': PRUSA, 'results': {'add': 'applied'}, 'existing': None,
        'serial_end': '7F2K'}])
    return bench


def shown(bench, asker=ALEX):
    [printer] = bench.relay.printers(asker).body['printers']
    return printer


def connector(bench):
    [one] = bench.relay.printers(ALEX).body['connectors']
    return one


def record(bench):
    return bench.printer_record(printer_id=PRUSA)


def send(bench):
    sliced = dataclasses.replace(sliced_file(name='L_Bracket-20261229-0930.gcode.3mf'),
                                 needs=NEEDS)
    bench.files.add(sliced)
    return bench.relay.send(ALEX, sliced, printer=PRUSA)


def printing(bench):
    """A send as far as printing; returns its delivery job's id and its file at PrusaLink."""
    job = send(bench).body['delivery']['id']
    [given] = sync(bench, entry('idle'))['jobs']
    assert given['id'] == job
    assert bench.start(job).get_json()['start'] is True
    file = f'L_Bracket-20261229-0930-{job}.gcode'
    assert bench.ack(job, printer_file=file).status_code == 200
    sync(bench, entry('printing', file=file))
    return job, file


# -- added -----------------------------------------------------------------------------------

def test_an_addition_is_given_with_its_kind_and_becomes_the_contracts_record():
    bench = Bench().connector_paired()
    sync(bench)
    assert add(bench).status == 202
    assert bench.relay.printers(SAM).body['additions'][0]['kind'] == 'prusa'
    answer = sync(bench)
    assert answer['connection_changes'] == [{
        'id': ADDITION, 'printer': PRUSA, 'add': True, 'kind': 'prusa', 'model': 'MK3S+',
        'values': VALUES}]
    assert record(bench)['serial_end'] is None
    [result] = example('connector-relay/sync-body-prusa.json')['connection_changes']
    answer = sync(bench, entry('idle'), results=[dict(result, printer=PRUSA)])
    kept = example('relay-caller/printer-record-prusa.json')
    same_shape(record(bench), kept, 'record')
    for key in ('kind', 'state', 'serial_end', 'model', 'nozzle', 'nozzles'):
        assert record(bench)[key] == kept[key], key
    given = example('connector-relay/sync-answer-prusa.json')
    assert answer['printers'] == [dict(given['printers'][0], printer=PRUSA)]
    assert answer['printer_messages_filter']['ignored_paths'][-6:] == \
        given['printer_messages_filter']['ignored_paths']
    [_line] = [line for line in bench.log.events('printer_addition') if line['kind'] == 'prusa']
    assert not any(VALUES['password'] in repr(line) for line in bench.log)
    assert VALUES['password'].encode() not in b''.join(bench.store.records.values())


def test_the_printers_list_is_the_contracts(bench):
    expected = example('wizard-front/printers-prusa.json')
    same_shape(shown(bench), expected['printers'][0], 'printer')
    for key in ('state', 'kind', 'serial_end', 'nozzle', 'nozzles', 'model', 'model_standing',
                'printer_warnings', 'camera', 'filament_sources'):
        assert shown(bench)[key] == expected['printers'][0][key], key
    same_shape(connector(bench), expected['connectors'][1], 'connector')


@pytest.mark.parametrize('word', ['not_prusalink', 'other_model', 'printer_not_told',
                                  'prusalink_too_old', 'rejected', 'address_silent'])
def test_every_other_result_of_an_addition_is_written(word):
    bench = Bench().connector_paired()
    sync(bench)
    add(bench)
    sync(bench)
    sync(bench, results=[{'id': ADDITION, 'printer': PRUSA, 'results': {'add': word},
                          'existing': None, 'serial_end': None}])
    assert (record(bench)['state'], record(bench)['result']) == ('ended', word)


@pytest.mark.parametrize('field, value, code, detail', [
    ('address', 'http://192.168.1.60', 'delivery.address_invalid', None),
    ('address', '192.168.1.60:70000', 'delivery.address_invalid', None),
    ('username', 'ab', 'delivery.username_invalid', 'too_short'),
    ('username', 'a' * 257, 'delivery.username_invalid', 'too_long'),
    ('username', 'ma:ker', 'delivery.username_invalid', 'character'),
    ('username', 'ma"ker', 'delivery.username_invalid', 'character'),
    ('password', '', 'delivery.password_invalid', 'empty'),
    ('password', 'a' * 257, 'delivery.password_invalid', 'too_long')])
def test_a_typed_value_that_is_not_one_is_refused(bench, field, value, code, detail):
    for answer in (
            bench.relay.add_printer(ALEX, CONNECTOR, 'Another', dict(VALUES, **{field: value}),
                                    'c' + '1' * 16, kind='prusa'),
            bench.relay.connection_change(ALEX, PRUSA, {field: value})):
        assert (answer.status, answer.body['code']) == (422, code)
        assert detail is None or answer.body['detail'] == detail
        assert not BAMBU_WORDS.search(answer.body['message'] + answer.body['remedy'])
    if detail in ('too_short', 'empty'):
        assert answer.body == example(f'wizard-front/printer-{field}-invalid.json')


@pytest.mark.parametrize('address', ['192.168.1.60', '192.168.1.60:8080', 'prusa.local',
                                     'prusa.local:8080'])
def test_an_ip_address_or_a_host_name_is_taken_with_a_port(address):
    assert connection_change.prusa_address_refusal(address) is None


# -- PrusaLink's answers ---------------------------------------------------------------------

@pytest.mark.parametrize('name', sorted(STATES))
def test_every_state_of_prusalink_reads_as_the_fixture_says(bench, name):
    row = STATES[name]
    if row['before'] is not None:
        sync(bench, entry(row['before']))
    sync(bench, entry(name))
    printer = shown(bench)
    assert printer['state'] == row['reading']['printer_state']
    reading = prusalink_reading.read(entry(name)['printer_report'], lambda path, value: None)
    assert reading.waiting is row['reading']['waiting']
    if row['entry']['state'] in ('running', 'paused'):
        assert (printer['current']['percent'], printer['current']['remaining_min']) == (
            row['entry']['percent'], row['entry']['remaining_min'])
    if row['entry']['outage_case'] is not None:
        assert printer['outage']['case'] == row['entry']['outage_case']


def test_every_row_of_the_states_has_a_mark():
    assert all(state.mark.startswith(('read: ', 'believed: '))
               for state in prusalink_reading.STATES.values())


@pytest.mark.parametrize('state, ended, by', [
    ('finished', 'done', None), ('stopped', 'stopped', {'kind': 'printer'}),
    ('unplugged_in_a_print', 'failed', None)])
def test_a_print_seen_at_the_printer_ends_as_prusalink_says(bench, state, ended, by):
    sync(bench, entry('printing'))
    sync(bench, entry(state))
    ending = shown(bench)['last_ending']
    assert (ending['ended'], ending['stopped_by']) == (ended, by)
    assert ending['printer_fault'] is None


def test_a_fault_with_no_print_seen_is_no_prints_ending(bench):
    sync(bench, entry('too_hot'))
    assert shown(bench)['last_ending'] is None


# -- from a send to its end ------------------------------------------------------------------

def test_a_print_is_sent_followed_and_done(bench):
    job, file = printing(bench)
    printer = shown(bench)
    assert (printer['state'], printer['current']['percent']) == ('printing', 12)
    assert bench.relay.delivery(ALEX, job).body['progress']['stage'] == 'printing'
    sync(bench, entry('attention_in_a_print', file=file))
    assert shown(bench)['state'] == 'waiting_for_person'
    sync(bench, entry('finished', file=file))
    assert shown(bench)['last_print']['ended'] == 'done'
    assert sync(bench, entry('idle'))['remove'] == [{'printer': PRUSA, 'file': file}]
    assert [line['kind'] for line in bench.log.events('send')] == ['prusa']


@pytest.mark.parametrize('restarted', [False, True])
def test_a_finish_heard_by_a_connector_started_again_names_no_file_and_is_the_prints(
        bench, restarted):
    """PrusaLink's FINISHED has no job, and a connector started again knows no name for it. The
    record of a Prusa's print holds no stage that says it was seen."""
    job, _file = printing(bench)
    if restarted:
        bench = bench.restarted()
    sync(bench, entry('finished', file=''))
    assert bench.relay.delivery(ALEX, job).body['progress']['state'] == 'done'
    assert shown(bench)['last_ending']['ended'] == 'done'


def test_a_print_stop_goes_out_and_ends_the_print_as_the_users(bench):
    job, file = printing(bench)
    watching = {'id': 'w0c4e8a2f6b1d3957', 'job': job}
    sync(bench, entry('printing', file=file, watching=watching))
    assert bench.relay.stop_print(ALEX, job).status == 202
    [stop] = sync(bench, entry('printing', file=file, watching=watching))['print_stops']
    sync(bench, entry('stopped', file=file, watching=watching, print_stops_sent=[stop['id']]))
    assert shown(bench)['last_print']['ended'] == 'stopped'
    assert shown(bench)['last_ending']['stopped_by']['kind'] == 'user'


def test_prusalinks_refusal_of_a_stop_is_the_printers(bench):
    job, file = printing(bench)
    watching = {'id': 'w0c4e8a2f6b1d3957', 'job': job}
    sync(bench, entry('printing', file=file, watching=watching))
    bench.relay.stop_print(ALEX, job)
    [stop] = sync(bench, entry('printing', file=file, watching=watching))['print_stops']
    sync(bench, entry('printing', file=file, watching=watching, print_stops_sent=[stop['id']],
                      print_stop_answers={'id': stop['id'], 'sequence_id': None, 'answers': [
                          {'result': '409', 'reason': 'Cannot stop the print.'}]}))
    error = shown(bench)['current']['print_stop']['error']
    assert (error['code'], error['message']) == (
        'delivery.printer_refused_stop', 'The printer refused to stop the print.')


def test_a_start_prusalink_refused_says_what_it_answered(bench):
    job = send(bench).body['delivery']['id']
    sync(bench, entry('idle'))
    bench.start(job)
    bench.client.post(f'/printer/connector/jobs/{job}/ack', headers=bench.headers(),
                      json=example('connector-relay/ack-start-refused-prusa.json'))
    error = bench.relay.delivery(ALEX, job).body['progress']['error']
    assert error['code'] == 'delivery.start_refused'
    assert 'Printer is not in state to print.' in error['detail']
    assert not BAMBU_WORDS.search(error['message'] + error['remedy'])


@pytest.mark.parametrize('code', ['delivery.upload_failed', 'delivery.start_timeout'])
def test_a_failed_print_of_a_prusa_is_told_in_its_own_words(bench, code):
    job = send(bench).body['delivery']['id']
    sync(bench, entry('idle'))
    bench.start(job)
    bench.ack(job, ok=False, code=code, error='it did not work')
    error = bench.relay.delivery(ALEX, job).body['progress']['error']
    assert error['code'] == code
    assert not BAMBU_WORDS.search(error['message'] + error['remedy'])


def test_a_plate_of_another_printer_type_is_refused(bench):
    sliced = dataclasses.replace(sliced_file(), needs=dataclasses.replace(
        NEEDS, printer_model='Bambu Lab H2S'))
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced, printer=PRUSA)
    assert (answer.status, answer.body['code']) == (409, 'delivery.plate_for_another_model')


def test_a_model_of_prusa_no_table_lists_is_refused_in_its_own_words():
    report = mf.send_refusal({'kind': 'prusa', 'model': 'Prusa iX', 'name': 'Bench'}, NEEDS)
    assert (report['code'], report['message']) == (
        'delivery.model_cannot_be_sent_to', 'PenguinSlicer cannot send to Bench yet.')


# -- the values ------------------------------------------------------------------------------

def test_a_connection_change_carries_a_prusas_values_and_its_results(bench):
    assert bench.relay.connection_change(
        ALEX, PRUSA, {'username': LOGIN[0], 'password': TYPED}).status == 202
    [given] = sync(bench, entry('idle'))['connection_changes']
    assert given['values'] == {'username': LOGIN[0], 'password': TYPED}
    results = dict.fromkeys(('username', 'password'), 'not_prusalink')
    sync(bench, entry('idle'), results=[{'id': given['id'], 'printer': PRUSA,
                                         'results': results, 'other_serial_end': None}])
    assert shown(bench)['connection_change']['results'] == results
    assert {line['kind'] for line in bench.log.events('connection_change')} == {'prusa'}


def test_a_change_with_a_value_of_the_other_kind_is_the_callers_fault(bench):
    with pytest.raises(ValueError):
        bench.relay.connection_change(ALEX, PRUSA, {'access_code': 'zq7wxv0k'})


# -- a printer connector that cannot -----------------------------------------------------------

def put_back(bench, *entries):
    """The connector runs an earlier program from now on, which lists none of its Prusas."""
    lists(bench, LACKING)
    return sync(bench, *entries)


def lines(bench):
    return [(line['on'], line['why']) for line in bench.log.events('connector_lacks_kind')]


@pytest.mark.parametrize('settings, runtime, system, word', [
    ({}, None, 'Windows', 'not_known'),
    ({'program_abilities': lambda system: frozenset(RELAYS)}, None, None, 'not_known'),
    ({'program_abilities': lambda system: frozenset() if system == 'macOS' else frozenset(RELAYS)},
     None, 'macOS', 'not_out'),
    ({'program_abilities': lambda system: LACKING}, 'CPython 3.12.3', 'Windows', 'not_out'),
    ({'program_abilities': lambda system: frozenset(RELAYS)}, 'CPython 3.12.3', 'Windows',
     'other_program'),
    ({'program_abilities': lambda system: frozenset(RELAYS)}, 'Rust 1.92.0', 'Windows',
     'restart')])
def test_the_word_of_adds_and_the_refusal_it_gives(settings, runtime, system, word):
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, **settings)).connector_paired()
    lists(bench, LACKING)
    bench.sync_body({'boot': 'b71c0e2a', 'os': system, 'hold': False, 'connection_changes': [],
                     'checking': [], 'printers': []})
    if runtime is not None:
        assert bench.client.post('/printer/connector/telemetry', headers=bench.headers(), json={
            'connector': CONNECTOR, 'boot': 'b71c0e2a',
            'platform': {'os': system, 'runtime': runtime}, 'reports': [{
                'n': 1, 'at': '2026-12-29T17:31:04.118Z', 'event': 'note'}]}).status_code == 200
    one = connector(bench)
    assert one['adds'] == {'prusa': word, 'prusa_models': word}
    assert one['connector']['outdated'] is False          # it does without what no printer needs
    refused = add(bench, address='not looked at')
    assert (refused.status, refused.body['code']) == (409, 'delivery.connector_lacks_kind')
    assert ('Restart' in refused.body['remedy']) == (word in ('restart', 'not_known'))
    if word == 'restart':
        assert refused.body == example('wizard-front/printer-add-connector-lacks-kind.json')
    if word == 'not_out' and system == 'macOS':
        assert refused.body['remedy'] == example(
            'wizard-front/printer-send-connector-lacks-kind.json')['remedy']
    assert lines(bench) == [('add', word)]


def test_a_connector_not_heard_since_the_relay_started_is_not_known(bench):
    again = bench.restarted()
    assert connector(again)['adds']['prusa'] == 'not_known'
    sync(again, entry('idle'))
    assert connector(again)['adds']['prusa'] == 'yes'


def test_a_connector_put_back_is_given_nothing_of_its_prusa(bench):
    """Offline with its case, each call refused, no word of it in an answer, and nothing that
    waits for it keeps the sync from being held."""
    bench.relay.connection_change(ALEX, PRUSA, {'password': TYPED})
    answer = put_back(bench)
    assert {key: answer[key] for key in ('jobs', 'connection_changes', 'printers', 'forget')} == {
        'jobs': [], 'connection_changes': [], 'printers': [], 'forget': []}
    assert not any(path.startswith('prusalink')
                   for path in answer['printer_messages_filter']['ignored_paths'])
    assert PRUSA not in json.dumps(answer)
    assert bench.relay.connector_may_hold((GROUP, CONNECTOR))
    printer = shown(bench)
    assert (printer['state'], printer['outage']['case']) == ('offline', 'connector_lacks_kind')
    refused = [send(bench), bench.relay.connection_change(ALEX, PRUSA, {'password': TYPED}),
               bench.relay.printer_values(ALEX, PRUSA)]
    assert [(a.status, a.body['code']) for a in refused] == \
        [(409, 'delivery.connector_lacks_kind')] * 3
    assert lines(bench) == [('send', 'restart'), ('change', 'restart'), ('values', 'restart')]
    lists(bench, RELAYS)
    [given] = sync(bench, entry('idle'))['connection_changes']
    assert given['values'] == {'password': TYPED}
    assert shown(bench)['state'] == 'free'


def test_what_already_waited_for_a_connector_put_back_is_not_given_to_it(bench):
    assert bench.relay.add_printer(ALEX, CONNECTOR, 'Second MK3S+',
                                   dict(VALUES, address='192.168.1.61'), SECOND,
                                   kind='prusa').status == 202
    answer = put_back(bench)
    assert (answer['connection_changes'], answer.get('values_asked')) == ([], None)
    assert bench.relay.connector_may_hold((GROUP, CONNECTOR))
    lists(bench, RELAYS)
    [given] = sync(bench, entry('idle'))['connection_changes']
    assert given['id'] == SECOND


def test_an_ask_for_the_values_that_waited_is_not_given_to_a_connector_put_back(bench):
    fetch = Fetch(bench, printer_id=PRUSA)
    bench.clock.wait_for_sleepers(1)
    assert put_back(bench).get('values_asked') is None
    lists(bench, RELAYS)
    [ask] = sync(bench, entry('idle'))['values_asked']
    assert ask['printer'] == PRUSA
    bench.clock.advance(bench.relay.settings.values_wait_s)
    assert fetch.ended().status == 504


@pytest.mark.parametrize('abilities, kept', [(RELAYS, [PRUSA]), (LACKING, [])])
def test_a_connector_paired_again_is_told_of_its_prusa_only_when_it_can_use_one(
        bench, abilities, kept):
    lists(bench, abilities)
    bench.clock.advance(60)
    paired_at = bench.connector_record()['paired_at']
    offer = {'code': 'C7NRFP88', 'connector': CONNECTOR,
             'pairing': {'group': GROUP, 'paired_at': paired_at}}

    def offered():
        return bench.client.post('/printer/connector/pair', headers=bench.agent, json=offer)
    assert offered().status_code == 404
    assert bench.relay.pair_connector(ALEX, offer['code'], 'Shop').status == 201
    assert offered().get_json()['kept'] == kept


def test_a_print_not_started_ends_and_one_going_waits_for_news(bench):
    job = send(bench).body['delivery']['id']
    put_back(bench)
    final = bench.relay.delivery(ALEX, job).body['progress']
    expected = example('wizard-front/printer-delivery-connector-lacks-kind.json')['progress']
    assert final['state'] == 'failed'
    assert final['error'] == dict(expected['error'], detail=expected['error']['detail'].replace(
        expected['job'], job))
    assert lines(bench) == [('job', 'restart')]
    lists(bench, RELAYS)
    sync(bench, entry('idle'))
    going, file = printing(bench)
    put_back(bench)
    assert bench.relay.delivery(ALEX, going).body['progress']['stage'] == 'printing'
    stop = bench.relay.stop_print(ALEX, going)
    assert (stop.status, stop.body['code']) == (409, 'delivery.connector_lacks_kind')
    assert lines(bench)[-1] == ('stop', 'restart')
    lists(bench, RELAYS)
    sync(bench, entry('finished', file=file))
    assert bench.relay.delivery(ALEX, going).body['progress']['state'] == 'done'


def test_a_removal_waits_for_a_connector_that_can(bench):
    put_back(bench)
    assert remove(bench).status in (200, 202)
    assert sync(bench)['forget'] == []
    assert record(bench)['state'] == 'removing'
    lists(bench, RELAYS)
    assert sync(bench, entry('idle'))['forget'] == [PRUSA]
    sync(bench)
    assert record(bench)['state'] == 'ended' and record(bench)['kind'] == 'prusa'


def remove(bench):
    return bench.relay.remove_printer(ALEX, PRUSA)


def test_paired_again_with_a_connector_that_cannot_keeps_the_prusa_to_be_checked(bench):
    """Rule 9's check of what a new pairing kept waits, for a Prusa, for a sync that lists it."""
    kept = dict(bench.connector_record(), kept_check=[PRUSA])
    bench.store.put(prc.connector_name(GROUP, CONNECTOR), json.dumps(kept).encode())
    again = bench.restarted()
    put_back(again)
    assert again.connector_record()['kept_check'] == [PRUSA]
    assert record(again)['state'] == 'added'
    lists(again, RELAYS)
    sync(again)
    assert (record(again)['state'], record(again)['why']) == ('ended', 'not_on_connector')
    assert again.connector_record()['kept_check'] is None


def test_an_entry_of_a_kind_the_relay_does_not_know_is_left_alone(bench):
    for _ in range(2):
        sync(bench, dict(entry('printing'), kind='another'))
    assert shown(bench)['state'] == 'free'
    [line] = bench.log.events('printer_kind_unknown')
    assert (line['printer'], line['kind']) == (PRUSA, 'another')


def test_a_group_of_bambu_lab_printers_is_answered_as_before():
    """A connector that lacks only what a Prusa needs: the same answers, and not out of date."""
    able, before = Bench().paired(), Bench().paired()
    lists(before, LACKING)
    answers = [bench.sync().get_json() for bench in (able, before)]
    filters = [answer.pop('printer_messages_filter') for answer in answers]
    assert answers[0] == answers[1]
    assert filters[0]['ignored_paths'][:len(filters[1]['ignored_paths'])] == \
        filters[1]['ignored_paths']
    listed = [bench.relay.printers(ALEX).body for bench in (able, before)]
    assert listed[0]['printers'] == listed[1]['printers']
    assert listed[1]['connectors'][0]['connector']['outdated'] is False


def test_the_nozzle_an_mk3s_reports_first_is_the_one_listed():
    bench = Bench().connector_paired()
    sync(bench)
    add(bench)
    sync(bench)
    shown_now = entry('idle')
    shown_now['printer_report']['nozzle_diameter'] = 0.25
    sync(bench, shown_now, results=[{'id': ADDITION, 'printer': PRUSA, 'results': {'add': 'applied'},
                                     'existing': None, 'serial_end': '7F2K'}])
    assert record(bench)['nozzles'] == [{'diameter_mm': 0.25, 'flow': 'standard'}]
    answer = bench.relay.update_printer(ALEX, PRUSA, 'k8w2n5q1x7c3b9m4v6zt', nozzles_added=[
        {'diameter_mm': 0.5, 'flow': 'standard'}])
    assert answer.status == 200


# -- the later models --------------------------------------------------------------------------

def later(model='MK4S', state='idle', *, version=None, **more):
    """The entry of a Prusa added as that model, whose own PrusaLink says `version` of itself."""
    said = dict(PRUSALINK['built_in_version'], **(version or {}))
    del said['hostname']
    shown = entry(state, **more)
    shown.update(model=model, printer_report=dict(shown['printer_report'], version=said))
    return shown


def later_bench(model='Prusa MK4S', version=None):
    bench = Bench(settings=RelaySettings(
        end_settle_s=0.0, program_abilities=lambda system: frozenset(RELAYS))).connector_paired()
    sync(bench)
    assert add(bench, model=model).status == 202
    [given] = sync(bench)['connection_changes']
    assert given['model'] == model.removeprefix('Prusa ')
    said = dict(PRUSALINK['built_in_version'], **(version or {}))
    sync(bench, later(version=version), results=[{
        'id': ADDITION, 'printer': PRUSA, 'results': {'add': 'applied'}, 'existing': None,
        'serial_end': '7F2K', 'version': said}])
    return bench


def test_the_model_a_person_chose_stands_and_another_the_printer_says_is_shown():
    bench = later_bench('Prusa CORE One')
    printer = shown(bench)
    assert (printer['model'], printer['stated_model']) == ('Prusa CORE One', 'Prusa MK4S')
    assert (printer['state'], printer['model_standing']) == ('free', 'believed')
    # Its size is told and its flow is not: the first of its nozzles is a standard one.
    assert printer['nozzle'] == {'diameter_mm': 0.4, 'flow': None}
    assert printer['nozzles'] == [{'diameter_mm': 0.4, 'flow': 'standard'}]
    # A plate for the chosen model is sent, whatever the printer says.
    bench.files.add(sliced := dataclasses.replace(sliced_file(), needs=dataclasses.replace(
        NEEDS, printer_model='Prusa CORE One', nozzle_flow='high_flow')))
    assert bench.relay.send(ALEX, sliced, printer=PRUSA).status == 202


@pytest.mark.parametrize('chosen, version', [
    ('Prusa MK4S', {}), ('Prusa MK4S', {'printer': '1.3.10'}), ('Prusa MK4', {'printer': '1.3.9'}),
    ('Prusa MK4', {'printer': None}), ('Prusa MK4', {'printer': '99.1.0'})])
def test_no_other_model_is_shown_when_it_is_the_same_or_not_told(chosen, version):
    assert shown(later_bench(chosen, version))['stated_model'] is None


def test_every_model_a_prusa_can_say_is_one_a_person_can_choose():
    assert set(prusalink_reading.STATED.values()) == set(mf.pr.PRUSA_MODELS)


def test_the_relay_the_page_and_the_catalog_name_the_same_prusas_and_nozzles():
    """Three lists kept by hand: a model in one alone could be added and not sliced for."""
    root = Path(__file__).resolve().parents[3]
    catalog = json.loads((root / 'slice/src/penguin_slice/profiles/catalog/index.json').read_text())
    rows = [row for row in catalog['printers'] if row['model'].startswith('Prusa ')]
    assert {row['model'] for row in rows} == set(kinds.MODELS)
    assert {row['model'] for row in rows if 'high_flow' in row['nozzle_flows']} == \
        {mf.pr.full_name(name) for name in mf.pr.PRUSA_HIGH_FLOW}
    assert {row['nozzle_diameter_mm'] for row in catalog['printers']} == set(prc.NOZZLE_DIAMETERS)
    page = (root / 'wizard/src/printer-kind.js').read_text()
    listed = page.split('PRUSA_MODELS = Object.freeze([')[1].split('])')[0]
    first = re.search(r"FIRST_PRUSA = '([^']+)'", page)[1]
    assert [first, *re.findall(r"'([^']+)'", listed)] == list(kinds.MODELS)


def test_what_a_prusa_says_of_itself_is_a_line_when_it_changes():
    bench = later_bench('Prusa CORE One')
    sync(bench, later('CORE One'))
    sync(bench, later('CORE One', version={'firmware': '9.3.0'}))
    lines = bench.log.events('prusa_stated')
    assert [line['firmware'] for line in lines] == ['9.2.0+13478', '9.3.0']
    assert {name: lines[0][name] for name in ('model', 'stated_model', 'stated_as', 'api_version')} == {
        'model': 'Prusa CORE One', 'stated_model': 'Prusa MK4S', 'stated_as': '1.4.1', 'api_version': '2.0.0'}
    [added] = bench.log.events('printer_addition')
    assert (added['model'], added['stated_as'], added['stated_model']) == (
        'Prusa CORE One', '1.4.1', 'Prusa MK4S')


def test_why_an_address_was_no_prusalink_is_in_the_line_of_the_addition():
    bench = Bench().connector_paired()
    sync(bench)
    add(bench, model='Prusa XL')
    sync(bench)
    why = 'GET /api/version answered 404, not as PrusaLink does'
    sync(bench, results=[{'id': ADDITION, 'printer': PRUSA, 'results': {'add': 'not_prusalink'},
                          'existing': None, 'detail': why}])
    [line] = bench.log.events('printer_addition')
    assert (line['result'], line['detail'], line['model']) == ('not_prusalink', why, 'Prusa XL')


@pytest.mark.parametrize('model, kind', [('Prusa iX', 'prusa'), ('Bambu Lab H2S', 'prusa'),
                                         ('Prusa MK4S', 'bambu')])
def test_a_model_that_is_none_to_choose_is_the_callers_fault(bench, model, kind):
    with pytest.raises(ValueError):
        bench.relay.add_printer(ALEX, CONNECTOR, 'Another', VALUES, SECOND, kind=kind, model=model)


def test_the_connector_that_knows_the_mk3s_alone_serves_it_and_no_later_model(bench):
    """The first released connector with Prusas: its MK3S+ as before, and nothing of the others."""
    lists(bench, MK3S_ONLY)
    [family] = sync(bench, entry('idle'))['printers']
    assert family['kind'] == 'prusa'
    one = connector(bench)
    assert one['adds'] == {'prusa': 'yes', 'prusa_models': 'restart'}
    assert one['connector']['outdated'] is False
    refused = bench.relay.add_printer(ALEX, CONNECTOR, 'Shop MK4S', VALUES, SECOND, kind='prusa',
                                      model='Prusa MK4S')
    assert (refused.status, refused.body['message'], refused.body['detail']) == (
        409, 'The printer connector Shop cannot add a Prusa MK4S yet.',
        f'restart: connector {CONNECTOR} lists no prusa_models')
    assert bench.relay.add_printer(ALEX, CONNECTOR, 'Second MK3S+', VALUES, SECOND,
                                   kind='prusa').status == 202
    [given] = sync(bench, entry('idle'))['connection_changes']
    assert 'model' not in given
    assert send(bench).status == 202


def test_a_connector_put_back_to_the_first_one_is_given_nothing_of_a_later_model():
    bench = later_bench()
    lists(bench, MK3S_ONLY)
    answer = sync(bench, later())
    assert (answer['printers'], answer['forget']) == ([], [])
    printer = shown(bench)
    assert (printer['state'], printer['outage']['case']) == ('offline', 'connector_lacks_kind')
    assert send(bench).body['message'] == 'The printer connector Shop cannot use a Prusa MK4S yet.'
    lists(bench, RELAYS)
    sync(bench, later())
    assert shown(bench)['state'] == 'free'


@pytest.mark.parametrize('detail, message, words', [
    ('PUT /api/v1/files/usb/x.gcode answered 507: Failed to create file',
     'The printer could not store the file.', 'USB drive'),
    ('it closed without an answer', errors.CODES['delivery.upload_failed'].message, 'USB drive')])
def test_a_file_a_later_prusa_did_not_take_names_no_raspberry_pi(detail, message, words):
    bench = later_bench()
    bench.files.add(sliced := dataclasses.replace(sliced_file(), needs=dataclasses.replace(
        NEEDS, printer_model='Prusa MK4S')))
    job = bench.relay.send(ALEX, sliced, printer=PRUSA).body['delivery']['id']
    sync(bench, later())
    bench.start(job)
    bench.ack(job, ok=False, code='delivery.upload_failed', error='x', detail=detail)
    error = bench.relay.delivery(ALEX, job).body['progress']['error']
    assert error['message'] == message and words in error['remedy']
    assert 'Raspberry' not in error['remedy']


def test_every_sentence_for_a_prusa_names_nothing_of_bambu_labs():
    for code, variants in errors.VARIANTS.items():
        for variant, (message, remedy) in variants.items():
            if (variant or '').startswith('prusa') or code == 'delivery.connector_lacks_kind':
                assert not BAMBU_WORDS.search(message + remedy), (code, variant)
    assert not BAMBU_WORDS.search(errors.LOOK_AT_THE_PRINTER)
    assert set(kinds.VALUES['prusa']) == set(VALUES)
