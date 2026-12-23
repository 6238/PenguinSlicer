"""Answering a printer's warning from the page, the relay's side (warning_answers.py;
docs/specs/2026-12-22-printer-warnings-design.md): which warnings, that
a picture is offered and never required, and each row of the design's table "When things cross" that the relay decides. The fake clock
moves every time; the pictures are the relay's own, asked for by a user, taken by the connector
and fetched (camera_pictures.py)."""

import base64
import json
import re

import pytest

from penguin_delivery_relay import RelaySettings, StoreUnavailable, pause_warnings
from penguin_delivery_relay import warning_answers as wa
from penguin_delivery_relay import printer_reading as pr

from service_fakes import (AGENT, ALEX, ALEX_ELSEWHERE, IDLE, SAM, Bench, example, reported,
                           running)

W1, W2 = 'w' + '1' * 16, 'w' + '2' * 16
OTHER_ID = 'a' + '9' * 16
CAMERA, BED = '05008072', '0500806E'
BOTH = ['try_again', 'ignore']


class PrinterCamera:
    """A printer that shares its camera, in each of its reports; and one whole picture of it."""

    def __init__(self, bench):
        self.bench = bench
        self.share('rtsps://192.0.2.7:322/streaming/live/1')

    def share(self, url):
        self.bench.seen = {'ipcam': {'rtsp_url': url},
                           'lights_report': [{'node': 'chamber_light', 'mode': 'on'}]}

    def take(self, user=ALEX, light='as_it_was', printer=None):
        """A picture asked for by the user, taken at once and given to that user; its id."""
        bench = self.bench
        body = bench.body(bench.last)
        if printer:
            body['printers'].append(dict(body['printers'][0], printer=printer, state='idle'))
            assert bench.sync_body(body).status_code == 200
        printer = printer or bench.printer_id
        picture = bench.relay.ask_picture(user, printer).body['picture']
        assert [asked['picture'] for asked in bench.sync_body(body).get_json()[
            'pictures_asked']] == [picture]
        data = base64.b64encode(b'\x00\x00\x00\x01\x67 made-up picture').decode()
        assert bench.client.post('/printer/connector/picture', headers=bench.headers(), json={
            'picture': picture, 'printer': printer, 'light': light, 'format': 'h264',
            'data': data, 'taken_s': 0.0}).status_code == 204
        assert bench.relay.picture(user, printer, picture).status == 200
        return picture

    def another(self):
        """A second printer of the group at the same connector; its id."""
        record = dict(self.bench.printer_record(), printer='p' + '9' * 16, name='Garage H2S')
        self.bench.store.put(f'printer/printers/{ALEX.group}/{record["printer"]}.json',
                             json.dumps(record).encode())
        self.bench.relay._fresh_printer(ALEX.group, record['printer'])
        return record['printer']


@pytest.fixture
def bench():
    return Bench().paired()


@pytest.fixture
def camera(bench):
    return PrinterCamera(bench)


def paused(job, code=CAMERA, mark='4', **report):
    """The printer paused on a warning, as the H2S reports it: `err` holds a mark of the pause
    before the code."""
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    snapshot = reported(dict(running(file), state='paused', error=f'PRINT_ERROR_{code}'))
    snapshot['printer_report'].update({'err': mark + code, 'job_attr': 18}, **report)
    return snapshot


def sync(bench, snapshot, *, watch=W1, job=None, sent=(), held=(), replies=None, stops=()):
    body = dict(snapshot, watching=None if watch is None else {'id': watch, 'job': job},
                print_stops_sent=list(stops), print_stop_answers=None,
                warning_answers_sent=list(sent), warning_answers_held=list(held),
                warning_answer_replies=replies)
    if getattr(bench, 'seen', None):
        body['printer_report'] = dict(body['printer_report'], **bench.seen)
    bench.last = body
    answer = bench.sync(body)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def current(bench, asker=ALEX):
    return bench.relay.printer(asker).body['printer']['current']


def warned(bench, asker=ALEX):
    return current(bench, asker)['pause_warning']


def record(bench):
    return bench.paired_record().get('warning_answer')


@pytest.fixture
def stopped_on(bench):
    """`stopped_on(code)`: a print of Alex's, paused on that warning. Its delivery job's id."""
    def make(code=CAMERA, **fields):
        job = bench.printing(ALEX)
        sync(bench, paused(job, code, **fields), job=job)
        return job
    return make


def press(bench, job, kind='ignore', asker=ALEX, warning=None, **fields):
    warning = warning or warned(bench, asker)['id']
    return bench.relay.answer_warning(asker, job, warning, kind, **fields)


def refused(answer, code):
    assert (answer.status, answer.body['code']) == (409, code)


# -- which warnings, and their sets -----------------------------------------------------------

def test_a_camera_warning_goes_to_the_connector_and_the_print_goes_on(bench, stopped_on):
    job = stopped_on()
    shown = warned(bench)
    assert (shown['set'], shown['answers'], shown['picture'], shown['answer']) == (
        'camera', BOTH, None, None)
    answer = press(bench, job, asker=SAM)
    assert answer.status == 202
    by = answer.body['printer']['current']['pause_warning']
    assert (by['answers'], by['answer']['state'], by['answer']['by']) == (
        [], 'asked', {'name': 'Sam Rivera', 'you': True})
    assert warned(bench, ALEX)['answer']['by'] == {'name': 'Sam Rivera', 'you': False}
    given = sync(bench, paused(job), job=job)['warning_answer']
    assert given == {'id': record(bench)['id'], 'watch': W1, 'answer': 'ignore',
                     'print_error': 0x05008072, 'mark': '405008072'}
    assert re.fullmatch(r'a[0-9a-f]{16}', given['id'])
    # The word that it was sent, and the print going on, in one sync.
    after = sync(bench, running(f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'), job=job,
                 sent=[given['id']])
    assert 'warning_answers' not in after
    assert record(bench)['state'] == 'worked'
    assert current(bench)['pause_warning'] is None
    names = [line[1] for line in bench.log if line[1].startswith('warning_answer')]
    assert names == [f'warning_answer_{n}' for n in ('asked', 'given', 'sent', 'worked')]


@pytest.mark.parametrize('code, report', [
    ('0C008043', {}),                                   # filament on the nozzle: on no list
    (CAMERA, {'err': '0'}), (CAMERA, {'err': None}),       # no mark of the pause
    (CAMERA, {'err': '40500806E'}),                     # a mark of another warning
    (CAMERA, {'job_attr': 0x20}),                       # a laser job
    (CAMERA, {'gcode_state': 'RUNNING'}),               # not paused
])
def test_a_warning_that_may_not_be_answered_has_no_buttons(bench, camera, stopped_on, code,
                                                           report):
    job = stopped_on(code, **report)
    assert (warned(bench) if current(bench) else None) is None
    refused(press(bench, job, warning='q' + '0' * 16), 'delivery.warning_gone')


@pytest.mark.parametrize('model', ['Bambu Lab P1S', 'Bambu Lab X1 Carbon'])
def test_a_model_with_no_evidence_of_its_pauses_keeps_the_text_and_no_buttons(bench, stopped_on,
                                                                          model):
    job = bench.printing(ALEX)

    def another_model(record):
        record.update(model=model, printer_serial=None)
        return record

    bench.relay.change_printer((ALEX.group, bench.printer_id), another_model, 'the test')
    sync(bench, dict(paused(job), printer={'model': model}), job=job)
    assert warned(bench) is None
    assert 'ignore it' not in current(bench)['at_the_printer']
    refused(press(bench, job, warning='q' + '0' * 16), 'delivery.warning_gone')


def test_a_print_that_seems_to_be_failing_only_goes_on_and_the_printer_is_told_to_resume(
        bench, stopped_on):
    job = stopped_on('03008003')
    assert (warned(bench)['set'], warned(bench)['answers']) == ('failing', ['ignore'])
    refused(press(bench, job, 'try_again'), 'delivery.warning_gone')
    assert record(bench) is None
    assert press(bench, job).status == 202
    given = sync(bench, paused(job, '03008003'), job=job)['warning_answer']
    assert (given['answer'], given['print_error']) == ('try_again', 0x03008003)
    assert warned(bench)['answer']['answer'] == record(bench)['answer'] == 'ignore'


def test_an_earlier_connector_shows_the_text_and_no_buttons(bench, stopped_on):
    bench.agent['X-PenguinSlicer-Abilities'] = AGENT['X-PenguinSlicer-Abilities'].replace(
        ',warning_answers', '')
    stopped_on()
    assert warned(bench) is None
    assert current(bench)['at_the_printer'].startswith('Fix the error')


def test_the_sentence_at_the_printer_says_a_listed_warning_can_be_ignored_there():
    assert 'ignore it' in pause_warnings.at_the_printer('0500-8072', False, 'H2S')
    assert 'ignore it' in pause_warnings.at_the_printer('0500-806E', True, 'H2S')
    assert 'ignore it' not in pause_warnings.at_the_printer('0300-8003', True, 'H2S')
    assert pause_warnings.at_the_printer(None, True, 'H2S').endswith('press Stop print.')


# -- a picture is offered beside a warning, and never required ------------------------------------

def dark(camera):
    camera.take(light='off')


def old(camera):
    camera.take()
    camera.bench.clock.advance(300)


def failed(camera):
    bench = camera.bench
    picture = bench.relay.ask_picture(ALEX, bench.printer_id).body['picture']
    bench.sync_body(bench.body(bench.last))
    assert bench.client.post('/printer/connector/picture', headers=bench.headers(), json={
        'picture': picture, 'printer': bench.printer_id, 'light': 'as_it_was',
        'failed': 'no_picture'}).status_code == 204
    assert bench.relay.picture(ALEX, bench.printer_id, picture).status == 502


@pytest.mark.parametrize('kind', BOTH)
@pytest.mark.parametrize('before', [lambda camera: None, dark, old, failed],
                         ids=['none', 'dark', 'old', 'failed'])
def test_a_bed_warning_is_answered_whatever_picture_the_user_has(bench, camera, stopped_on,
                                                                 before, kind):
    job = stopped_on(BED)
    before(camera)
    sync(bench, paused(job, BED), job=job)
    shown = warned(bench)
    assert (shown['set'], shown['answers'], shown['picture']) == ('bed', BOTH, 'offered')
    assert press(bench, job, kind).status == 202
    assert sync(bench, paused(job, BED), job=job)['warning_answer']['answer'] == kind


@pytest.mark.parametrize('code', [BED, CAMERA])
def test_with_no_picture_to_be_had_none_is_offered_and_the_buttons_stand(bench, camera,
                                                                       stopped_on, code):
    camera.share('disable')
    job = stopped_on(code)
    assert (warned(bench)['answers'], warned(bench)['picture']) == (BOTH, None)
    assert press(bench, job).status == 202


# -- when things cross ----------------------------------------------------------------------------

def test_the_first_of_two_users_is_kept_and_shown_to_the_second(bench, stopped_on):
    job = stopped_on()
    warning = warned(bench)['id']
    press(bench, job, 'try_again', SAM)
    first = record(bench)
    answer = press(bench, job, 'ignore', ALEX, warning=warning)
    assert answer.status == 202
    shown = answer.body['printer']['current']['pause_warning']['answer']
    assert (shown['answer'], shown['by']['name']) == ('try_again', 'Sam Rivera')
    assert record(bench) == first


def test_a_warning_changed_before_the_press_is_not_answered(bench, stopped_on):
    job = stopped_on()
    warning = warned(bench)['id']
    sync(bench, paused(job, mark='5'), job=job)             # the same warning, another pause
    refused(press(bench, job, warning=warning), 'delivery.warning_gone')


def test_an_answer_not_yet_sent_is_dropped_when_the_pause_changes(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    assert 'warning_answers' not in sync(bench, paused(job, mark='5'), job=job)
    assert record(bench) is None
    assert warned(bench)['answers'] == BOTH


def test_one_report_without_the_mark_is_not_another_pause(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    given = sync(bench, paused(job, err='?'), job=job)['warning_answer']
    sync(bench, paused(job, err='?'), job=job, sent=[given['id']])
    assert record(bench)['state'] == 'sent'


def test_the_same_warning_after_an_answer_is_a_new_question_and_says_so(bench, stopped_on):
    job = stopped_on()
    press(bench, job, 'try_again')
    sent = [sync(bench, paused(job), job=job)['warning_answer']['id']]
    assert warned(bench)['again'] is False
    sync(bench, paused(job, mark='5'), job=job, sent=sent)
    shown = warned(bench)
    assert (shown['again'], shown['answers'], shown['answer']) == (True, BOTH, None)
    sync(bench, paused(job, BED, mark='8'), job=job)
    assert warned(bench)['again'] is False


def test_given_again_until_the_outcome_is_known_and_not_after(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    given = sync(bench, paused(job), job=job)['warning_answer']
    assert sync(bench, paused(job), job=job)['warning_answer'] == given
    assert sync(bench, paused(job), job=job, sent=[given['id']])['warning_answer'] == given
    bench.clock.advance(30)
    assert 'warning_answers' not in sync(bench, paused(job), job=job, sent=[given['id']])
    shown = warned(bench)
    assert (shown['answers'], shown['answer']['state'], shown['answer']['error']['code']) == (
        [], 'no_effect', 'delivery.printer_ignored_answer')
    # That pause takes no other answer.
    assert press(bench, job).body['printer']['current']['pause_warning']['answer'][
        'state'] == 'no_effect'


def test_an_answer_not_sent_in_a_minute_lapses_and_may_be_given_again(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    bench.clock.advance(60)
    shown = warned(bench)
    assert (shown['answers'], shown['answer']['error']['code']) == (
        BOTH, 'delivery.warning_answer_lapsed')
    first = record(bench)['id']
    assert press(bench, job).status == 202
    assert record(bench)['id'] != first


@pytest.mark.parametrize('why, state, code, answers', [
    ('not_known', 'lapsed', 'delivery.warning_answer_lapsed', BOTH),
    ('already_answered', 'closed', 'delivery.warning_closed', []),
    ('stop_sent', 'closed', 'delivery.warning_closed', []),
    ('a word of a later version', 'closed', 'delivery.warning_closed', []),
])
def test_an_answer_the_connector_held_ends_at_once_and_says_so(bench, stopped_on, why, state, code,
                                                              answers):
    job = stopped_on()
    press(bench, job)
    given = sync(bench, paused(job), job=job)['warning_answer']['id']
    after = sync(bench, paused(job), job=job, held=[{'id': given, 'why': why}])
    assert 'warning_answers' not in after
    shown = warned(bench)
    assert (shown['answer']['state'], shown['answer']['error']['code'], shown['answers']) == (
        state, code, answers)


def test_words_of_held_answers_of_another_form_change_nothing(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    given = sync(bench, paused(job), job=job)['warning_answer']['id']
    sync(bench, paused(job), job=job, held=['x', {'id': given}, {'id': OTHER_ID, 'why': 'not_known'}])
    assert record(bench)['state'] == 'given'


@pytest.mark.parametrize('sent', [True, False], ids=['sent', 'given, no word of it'])
@pytest.mark.parametrize('breaks', [True, False], ids=['a look with no watch', 'a restart'])
def test_a_pause_whose_answer_may_have_gone_takes_no_other_under_a_new_watch(bench, stopped_on,
                                                                          sent, breaks):
    job = stopped_on()
    press(bench, job)
    given = sync(bench, paused(job), job=job)['warning_answer']['id']
    sync(bench, paused(job), job=job, sent=[given] if sent else [])
    if breaks:
        sync(bench, dict(paused(job), whole=False), watch=None)
    assert 'warning_answers' not in sync(bench, paused(job), watch=W2, job=job) or sent
    assert warned(bench)['answers'] == []
    press(bench, job, 'try_again')
    assert record(bench)['id'] == given
    bench.clock.advance(30)
    sync(bench, paused(job), watch=W2, job=job)
    shown = warned(bench)
    assert (shown['answers'], shown['answer']['error']['code']) == (
        [], 'delivery.printer_ignored_answer' if sent else 'delivery.warning_closed')
    # The next pause is a new question.
    sync(bench, paused(job, mark='5'), watch=W2, job=job)
    assert warned(bench)['answers'] == BOTH


def test_a_first_answer_that_may_have_gone_is_not_forgotten_at_the_second(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    sync(bench, paused(job), job=job)
    bench.clock.advance(60)
    press(bench, job)                       # the first lapsed, with no word of it
    second = record(bench)
    assert (second['state'], second['earlier']) == ('asked', True)
    sync(bench, paused(job), watch=W2, job=job)
    assert warned(bench)['answers'] == []


@pytest.mark.parametrize('replies, state', [
    ([{'result': 'FAIL', 'reason': 'ERROR STATE', 'err_code': 7, 'sequence_id': '900'}],
     'refused'),
    ([{'result': 'success', 'sequence_id': '900'}], 'sent'),
    ([{'result': 'FAIL', 'sequence_id': '14109'}], 'sent'),       # one given at the screen
    ([{'result': 'FAIL'}, 'x', {}], 'sent'),
])
def test_the_printers_reply_to_our_own_message_decides(bench, stopped_on, replies, state):
    job = stopped_on()
    press(bench, job)
    sent = sync(bench, paused(job), job=job)['warning_answer']['id']
    sync(bench, paused(job), job=job, sent=[sent],
         replies={'id': sent, 'sequence_id': '900', 'answers': replies})
    assert record(bench)['state'] == state
    if state == 'refused':
        assert warned(bench)['answer']['error']['code'] == 'delivery.printer_refused_answer'
        line = bench.log.events('warning_answer_refused')[0]
        assert (line['result'], line['reason'], line['err_code']) == ('FAIL', 'ERROR STATE', '7')


@pytest.mark.parametrize('value', [None, [], {'id': 'x', 'sequence_id': '1', 'answers': []},
                                   {'id': 'a' + '1' * 16, 'sequence_id': 1, 'answers': []},
                                   {'id': 'a' + '1' * 16, 'sequence_id': '1', 'answers': {}}])
def test_replies_of_another_form_are_none(value):
    assert wa.read_replies(value) is None


def test_a_restarted_connector_is_not_given_it(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    assert 'warning_answers' not in sync(bench, paused(job), watch=W2, job=job)
    assert record(bench) is None                    # never handed out: a new question
    assert warned(bench)['answers'] == BOTH


def test_it_goes_on_across_a_restart_of_the_front_server(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    after = bench.restarted()
    assert current(after)['pause_warning'] is None           # until the next sync
    assert sync(after, paused(job), job=job)['warning_answer']['id'] == record(bench)['id']


def test_a_print_stop_wins_over_an_answer_not_yet_sent(bench, stopped_on):
    job = stopped_on()
    warning = warned(bench)['id']
    press(bench, job)
    assert bench.relay.stop_print(SAM, job).status == 202
    answer = sync(bench, paused(job), job=job)
    assert 'warning_answers' not in answer and answer['print_stop']
    assert record(bench) is None
    assert warned(bench)['answers'] == []
    refused(press(bench, job, warning=warning), 'delivery.warning_gone')


def test_a_print_stop_that_comes_while_a_sync_is_answered_holds_the_answer_back(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    step, answers = bench.relay.warning_answers.step, bench.relay.warning_answers

    def then_a_stop(*printer):
        answer = step(*printer)
        answers.step = step
        assert bench.relay.stop_print(SAM, job).status == 202
        return answer

    listed = frozenset({wa.ABILITY})
    answers.step = then_a_stop
    assert answers.for_sync((ALEX.group, bench.printer_id), listed) is None


def test_the_end_of_the_print_drops_it(bench, stopped_on):
    job = stopped_on()
    press(bench, job)
    sync(bench, IDLE, watch=None)
    assert record(bench) is None


def test_a_connector_gone_quiet_offers_no_answer(bench, stopped_on):
    stopped_on()
    warning = warned(bench)['id']
    bench.clock.advance(121)
    assert current(bench)['pause_warning'] is None
    refused(bench.relay.answer_warning(ALEX, W1, warning, 'ignore'), 'delivery.warning_gone')


def test_another_group_and_a_print_of_no_form_are_answered_as_gone(bench, stopped_on):
    job = stopped_on()
    warning = warned(bench)['id']
    refused(bench.relay.answer_warning(ALEX_ELSEWHERE, job, warning, 'ignore'),
            'delivery.warning_gone')
    refused(bench.relay.answer_warning(ALEX, '../x', warning, 'ignore'), 'delivery.warning_gone')
    assert record(bench) is None


def test_a_store_that_refuses_the_press_changes_nothing(bench, stopped_on):
    job = stopped_on()
    warning = warned(bench)['id']
    bench.store.fail_writes = True
    with pytest.raises(StoreUnavailable):
        press(bench, job, warning=warning)
    bench.store.fail_writes = False
    assert record(bench) is None
    # Not written as given: not handed out, so that what was handed out is always known.
    press(bench, job, warning=warning)
    bench.store.fail_writes = True
    assert 'warning_answers' not in sync(bench, paused(job), job=job)
    bench.store.fail_writes = False
    assert sync(bench, paused(job), job=job)['warning_answer']


def test_presses_are_counted_with_the_other_changes():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, changes_per_minute=1)).paired()
    bench.relay.answer_warning(ALEX, W1, 'q' + '0' * 16, 'ignore')
    assert bench.relay.answer_warning(ALEX, W1, 'q' + '0' * 16, 'ignore').status == 429


@pytest.mark.parametrize('report, expected', [
    ({'print_error': 0x05008072, 'err': '405008072', 'job_attr': 18},
     (0x05008072, '405008072', True)),
    ({'print_error': 0, 'err': '0'}, (None, None, True)),
    ({'err': 405008072, 'job_attr': 'x'}, (None, None, False)),
    ({}, (None, None, True)),
])
def test_the_reading_of_the_pause(report, expected):
    read = pr.read(report, '093', lambda *_: None)
    assert (read.print_error, read.pause_mark, read.plain_print) == expected


# -- the contracts' examples --------------------------------------------------------------------

@pytest.mark.parametrize('name, camera_works, kind', [
    ('printer-waiting-with-hint', False, None), ('printer-waiting-for-person', False, None),
    ('printer-warning-bed', True, None), ('printer-warning-failing', True, None),
    ('printer-warning-answer-accepted', False, 'asked'),
    ('printer-warning-answer-refused', False, 'refused')])
def test_the_page_is_given_the_examples_warning(bench, camera, stopped_on, name, camera_works,
                                                kind):
    if not camera_works:
        camera.share('disable')
    shown = example(f'wizard-front/{name}.json')['printer']['current']
    job = stopped_on(shown['printer_fault']['code'].replace('-', ''))
    if kind:
        press(bench, job)
    if kind == 'refused':
        given = sync(bench, paused(job, '05008086'), job=job)['warning_answer']
        sync(bench, paused(job, '05008086'), job=job, sent=[given['id']], replies={
            'id': given['id'], 'sequence_id': '1',
            'answers': [{'result': 'FAIL', 'reason': 'ERROR STATE', 'sequence_id': '1'}]})
    ours, theirs = dict(warned(bench)), dict(shown['pause_warning'])
    assert re.fullmatch(r'q[0-9a-f]{16}', ours.pop('id')) and theirs.pop('id')
    for answer in (ours['answer'], theirs['answer']):
        if answer:
            assert answer.pop('asked_at')
            if answer['error']:
                assert answer['error'].pop('detail')
                answer['error'] = {k: answer['error'][k]
                                   for k in ('code', 'message', 'remedy', 'retryable')}
    assert ours == theirs
    assert current(bench)['at_the_printer'] == shown['at_the_printer']


def test_the_contracts_example_of_a_reply_is_read_and_the_record_has_its_keys(bench, stopped_on):
    body = example('connector-relay/sync-body-warning-answered.json')
    answer_id, sequence, (reply,) = wa.read_replies(body['warning_answer_replies'])
    assert answer_id in body['warning_answers_sent']
    assert (reply['sequence_id'], reply['result']) == (sequence, 'FAIL')
    press(bench, stopped_on())
    assert set(record(bench)) == set(
        example('relay-caller/printer-record-warning-answer.json')['warning_answer'])
