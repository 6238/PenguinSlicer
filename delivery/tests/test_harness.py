"""The harness itself (harness/; README-details.md, "The harness"): the rules of the wire, what
becomes of a process that breaks them, a planted fault it must catch, and the recorded
exchanges played to a connector."""

import functools
import json
import os
import re

import pytest

from penguin_delivery_connector import run_loop, start_record

import harness
import test_link_faults
import test_print_stop_together as print_stop
import test_start_decided
import test_warning_answer_together as warning_answer
from harness import (Connector, ProcessShop, in_process, program, python_connector, recording,
                     wire)
from link_faults import ConnectorDied
from secret_guard import GUARD
from together.transport import InProcessSession

HELLO = '{"tell": "hello", "wire": 1, "connector": "made up"}'


def saying(*lines, then='cat >/dev/null'):
    """A process that says these lines, whatever it is told, and then runs `then`."""
    return program('sh', '-c', f"printf '%s\\n' \"$@\"; {then}", 'sh', *lines)


def test_one_print_from_pairing_to_its_end(tmp_path):
    """The whole path once, and the end by `close`: the process ends by itself with status 0
    and lets its folder go, so another connector may start in it."""
    shop = ProcessShop(tmp_path)
    shop.online()
    job_id = shop.send()
    assert shop.drive(600, lambda: shop.final(job_id))
    assert shop.report(job_id)['state'] == 'done'
    assert len(shop.printer.started) == 1
    assert not os.path.exists(shop.start_record_path)
    shop.process.close()
    assert shop.process.status == 0
    shop.restart_connector()
    shop.tick()


@pytest.mark.parametrize('connector', ['python', 'rust'])
def test_the_two_ends_of_the_wire_agree(tmp_path, connector):
    """What only a real process of each kind shows. The Rust project's own test command does
    the same with the test build it makes, so this suite needs no Rust."""
    start = python_connector()
    if connector == 'rust':
        if wire.named_program() is None:
            pytest.skip('PENGUIN_TEST_CONNECTOR names no Rust test build; '
                        'make -C delivery/connector-rust test runs this with its own')
        start = wire.chosen_connector()
    assert wire.open_tick_and_close(start, tmp_path) == connector


@pytest.mark.parametrize('name', ['START_SLOW_SECONDS', 'START_SETTLE_SECONDS',
                                  'FRESH_REPORT_SECONDS', 'WARNING_REPORT_SECONDS',
                                  'SYNC_INTERVAL', 'SYNC_PRINTING_SECONDS', 'PRINTER_POLL_SECONDS',
                                  'CONNECTOR_REMOVED', 'NOT_RECOGNISED', 'PAIRED_AS',
                                  'TOKEN_REFUSED'])
def test_the_harness_has_the_run_loops_figures_and_sentences(name):
    """The tests count from the harness's figures, for any connector."""
    assert getattr(harness, name) == getattr(run_loop, name)


# --- the stack rule ------------------------------------------------------------------------

def test_a_command_inside_an_unanswered_question_is_finished_first_three_deep(tmp_path):
    """A job sleeps inside the first tick; a second tick goes inside that sleep and syncs;
    a third command goes inside that request. Each ends before the
    question it came in is answered, and the first tick ends last."""
    passed = []
    shop = ProcessShop(tmp_path, record=lambda arrow, line: passed.append(json.loads(line)))
    shop.online()
    http = shop.process.answers['http']

    def http_with_a_command_inside(**request):
        if len(shop.process._open) == 2:
            shop.process.do('addition')
        return http(**request)

    shop.process.answers['http'] = http_with_a_command_inside
    shop.link.inject('start', 'timeout')                # the job then sleeps before it asks again
    job_id = shop.send()
    assert shop.drive(600, lambda: shop.final(job_id))
    assert shop.report(job_id)['state'] == 'done'
    open_now, deepest = [], 0
    for message in passed:
        if 'do' in message:
            open_now.append(('do', message['n']))
        elif 'ask' in message:
            open_now.append(('ask', message['n']))
        elif 'done' in message:
            assert open_now.pop() == ('do', message['done'])
        elif 'answer' in message:
            assert open_now.pop() == ('ask', message['answer'])
        deepest = max(deepest, sum(kind == 'do' for kind, _n in open_now))
    assert open_now == [] and deepest == 3


def test_no_more_than_four_commands_are_open_at_once(tmp_path):
    shop = ProcessShop(tmp_path)
    shop.process._open = [1, 2, 3, 4]
    with pytest.raises(wire.WireFault, match='4 commands are open'):
        shop.process.do('tick')


@pytest.mark.parametrize('question', sorted(wire.NO_COMMAND_INSIDE))
def test_no_command_goes_inside_a_question_asked_with_a_lock_held(question):
    process = wire.Process(saying(HELLO, json.dumps({'ask': question, 'n': 1})),
                           answers={question: lambda: process.do('tick')})
    with pytest.raises(wire.WireFault, match=f'no command goes inside {question}'):
        process.do('open')


# --- a process that breaks the rules -------------------------------------------------------

def test_a_process_that_ends_untold_fails_the_test_and_shows_its_standard_error():
    process = wire.Process(saying(HELLO, then='echo it fell over >&2; exit 3'), answers={})
    with pytest.raises(wire.ProcessEnded) as fault:
        process.do('open')
    assert 'status 3' in str(fault.value) and 'it fell over' in str(fault.value)


def test_a_silent_process_is_ended_by_the_guard():
    """`guard_s` is short because this process never says anything more, however long the
    harness waits; no other test shortens it."""
    process = wire.Process(saying(HELLO), answers={}, guard_s=0.05)
    with pytest.raises(wire.ProcessSilent, match='said nothing for 0.05 s'):
        process.do('open')
    assert process.status == -9
    with pytest.raises(wire.WireFault, match='is ended'):
        process.do('tick')


def test_a_failed_test_can_show_the_last_lines_of_each_of_its_connectors(tmp_path):
    shop = ProcessShop(tmp_path)
    shop.online()
    shop.restart_connector()
    first, second = wire.last_words().split('\n-- connector 2')
    assert 'ended, status -9' in first and 'running' in second
    assert '/printer/connector/sync' in first and '→ {"do": "open"' in second
    assert len(first.splitlines()) == 1 + wire.LINES_SHOWN
    assert max(map(len, first.splitlines())) <= wire.CHARACTERS_SHOWN + 2


@pytest.mark.parametrize('lines, fault', [
    ((HELLO, '{"ask": "riddle", "n": 1}'), 'unknown question'),
    ((HELLO, '{"ask": "sleep", "n": 2}'), 'another number'),
    ((HELLO, '{"done": 9}'), 'command 1 is open'),
    ((HELLO, 'a stray print'), 'not a line of the wire'),
    (('{"done": 1}',), 'not hello'),
    (('{"tell": "hello", "wire": 2}',), 'not hello of wire 1')])
def test_a_line_that_breaks_the_wire_fails_the_test(lines, fault):
    process = wire.Process(saying(*lines), answers={'sleep': lambda **_fields: {}})
    with pytest.raises(wire.WireFault, match=fault):
        process.do('open')


@pytest.mark.parametrize('command, fields', [
    ('dance', {}),
    ('open', {'wire': 1, 'home': '/nowhere', 'code': 'B6MQDN77', 'seconds': {'nap_seconds': 1}}),
    ('open', {'wire': 1, 'home': '/nowhere', 'code': 'B6MQDN77', 'points': ['teatime']})])
def test_a_connector_told_what_it_does_not_know_ends_with_status_70(command, fields):
    process = wire.Process(wire.chosen_connector(), answers={})
    with pytest.raises(wire.ProcessEnded, match='status 70'):
        process.do(command, **fields)


def test_a_fault_it_does_not_know_ends_a_test_build_with_status_70():
    process = wire.Process(wire.chosen_connector('tea-in-the-printer'), answers={})
    with pytest.raises(wire.ProcessEnded, match='status 70'):
        process.do('tick')


def test_an_exception_in_the_connectors_pass_ends_it_and_fails_the_test(tmp_path):
    """`run` logs an exception out of a pass and goes on; here it must not pass unseen."""
    shop = ProcessShop(tmp_path)
    shop.online()
    shop.process.answers['http'] = lambda **_request: {'failed': 'a postcard'}
    with pytest.raises(wire.ProcessEnded, match='postcard'):
        shop.drive(10)


@pytest.mark.parametrize('event', [
    {'printer': 'STANDIN0001', 'postcard': True}, {'printer': 'ANOTHER0001', 'connected': True}])
def test_an_event_it_does_not_know_ends_the_connector_with_status_70(tmp_path, event):
    shop = ProcessShop(tmp_path)
    shop.online()
    shop.process.events = lambda: [event]
    with pytest.raises(wire.ProcessEnded, match='status 70'):
        shop.tick()


# --- the guard that looks for secrets ------------------------------------------------------

@pytest.mark.parametrize('line', [
    {'tell': 'line', 'screen': True, 'text': '2026-11-28 18:12:30 its code is 40917253'},
    {'tell': 'line', 'screen': False, 'text': 'its code is 40917253'},
    {'ask': 'http', 'n': 1, 'method': 'POST', 'path': '/printer/connector/telemetry',
     'headers': {}, 'timeout': 10, 'body': {'reports': [{'event': 'note', 'n': 1, 'fields': {
         'kind': 'idle', 'text': 'its code is 40917253'}}]}},
    {'ask': 'http', 'n': 1, 'method': 'POST', 'path': '/printer/connector/telemetry',
     'headers': {}, 'timeout': 10, 'body': {'printer_messages': [
         {'seq': 1, 'raw_base64': 'aXRzIGNvZGUgaXMgNDA5MTcyNTM='}]}}],
    ids=['screen', 'log file', 'report', "printer's message"])
def test_the_guard_sees_an_access_code_a_process_tells_or_sends(tmp_path, line):
    def no_relay(_environ, start_response):
        start_response('200 OK', [])
        return [b'{}']

    GUARD.note_secret('40917253')
    Connector(tmp_path, InProcessSession(no_relay), now=lambda: 0.0, wall=lambda: 0.0,
              sleep=None, printers=[],
              start=saying(HELLO, json.dumps(line), '{"done": 1}'))
    assert {secret for secret, _line in GUARD.found()} == {'40917253'}
    GUARD.reset()                                 # seen: this test does not fail for it


# --- kill points ---------------------------------------------------------------------------

@pytest.mark.parametrize('point, phase, commands', [
    ('gate', None, 0), ('noted', start_record.SENDING, 0), ('sent', start_record.SENDING, 1),
    ('marked', start_record.SENT, 1)])
def test_a_connector_killed_at_each_kill_point_leaves_the_note_of_that_moment(
        tmp_path, point, phase, commands):
    """What each kill point means: what the note on the disk says and whether the printer was
    told, as the process ends there; and it is gone before the next one starts."""
    shop = ProcessShop(tmp_path, points=recording.KILL_POINTS)
    shop.online()
    found = {}

    def look_then_die():
        note = start_record.load(shop.start_record_path)
        found.update(note=note and (note['job_id'], note['phase']),
                     commands=len(shop.printer.commanded), process=shop.process)
        raise ConnectorDied()

    shop.at_point(point, look_then_die)
    job_id = shop.send()
    assert shop.drive(60, lambda: len(shop.processes) == 2)
    assert found['process'].status == -9
    assert found['note'] == (phase and (job_id, phase))
    assert found['commands'] == commands


def test_a_note_failed_at_its_kill_point_starts_nothing(tmp_path):
    shop = ProcessShop(tmp_path, points=['gate'])
    shop.online()
    shop.at_point('gate', lambda: 'fail')
    job_id = shop.send()
    assert shop.drive(600, lambda: shop.final(job_id))
    assert shop.report(job_id)['error']['code'] == 'delivery.start_not_recorded'
    assert shop.printer.commanded == []


def _the_note_at(point, phase, commands):
    return lambda tmp_path: (
        test_a_connector_killed_at_each_kill_point_leaves_the_note_of_that_moment(
            tmp_path, point, phase, commands))


def _warned(test):
    return lambda tmp_path: test(warning_answer.Warned(tmp_path))


#: Each planted fault, with the tests that must fail with it, by name.
CAUGHT_BY = {
    'skip-the-note': {
        'noted': _the_note_at('noted', start_record.SENDING, 0),
        'sent': _the_note_at('sent', start_record.SENDING, 1),
        # test_fixed_sequences.py's N2: a second start command while the first is pending. (A
        # connector alone restarted at `noted` or `sent` starts no second print even so: the
        # relay tells it of the start it granted.)
        'two starts': lambda tmp_path: test_start_decided.resend_case(
            tmp_path, show_after=50, death='sent', relay_restart='both')},
    'skip-the-look-after-the-gate': {
        meanwhile: functools.partial(
            test_start_decided.test_a_printer_that_changes_while_the_gate_is_asked_is_not_started,
            meanwhile=meanwhile, code=code)
        for meanwhile, code in (('someone_prints', 'delivery.printer_busy_at_start'),
                                ('silent', 'delivery.printer_unreachable_at_start'))},
    'start-after-the-gates-no': {
        'another has sent it': (
            test_start_decided
            .test_a_connector_refused_at_the_gate_never_starts_what_another_has_sent)},
    'raised-start-is-refused': {
        "test_fixed_sequences.py's G12": lambda tmp_path: test_start_decided.starts_case(
            tmp_path, show_after=None, previous_end='error', linger=True,
            partial=[(21, 2), (73, 21)], quiet=[(79, 30)], outages=[(33, 34), (72, 23)],
            whole_after=17, start_fault='after')},
    'evidence-of-an-earlier-print': {
        'a left-over end': (
            test_start_decided.test_a_left_over_end_that_stays_is_a_start_the_printer_ignored)},
    'stop-sent-again': {
        'the relay gives it on': (
            print_stop.test_a_printer_that_ignores_the_stop_is_said_not_to_have_stopped)},
    'warning-answer-sent-again': {
        'the relay gives it on': _warned(
            warning_answer.test_an_answer_given_at_sync_after_sync_is_sent_once)},
    'pause-answered-again': {
        'a relay that forgot': _warned(
            warning_answer.test_one_pause_takes_one_message_whatever_the_relay_gives)},
    'warning-answer-on-an-old-report': {
        'another pause since': _warned(
            warning_answer.test_an_answer_that_waited_is_not_sent_once_another_warning_shows),
        'waited in vain': _warned(
            warning_answer.test_an_answer_that_waited_in_vain_is_never_sent_later)},
    'warning-answer-for-another-pause': {
        'during the sync': _warned(
            warning_answer
            .test_a_warning_that_comes_back_while_the_sync_is_answered_is_not_answered),
        'during the wait': _warned(
            warning_answer.test_an_answer_that_waited_is_not_sent_once_another_warning_shows)},
    'warning-answer-after-a-stop': {
        'a stop ignored': _warned(
            warning_answer.test_no_answer_goes_to_a_print_a_stop_was_sent_to)},
    'stop-for-another-watch': {
        'killed': (
            print_stop.test_a_connector_killed_as_a_stop_was_sent_sends_no_second_one),
        'out of sight': (
            print_stop.test_a_break_in_the_watch_is_another_print_and_is_never_stopped)},
}


def test_every_fault_of_the_python_test_build_has_its_tests():
    text = open(os.path.join(os.path.dirname(wire.__file__), 'python_build.py')).read()
    named = re.findall(r"^    '([a-z-]+)': ", text.split('\nFAULTS = {')[1].split('\n}')[0], re.M)
    assert named == list(CAUGHT_BY)


@pytest.mark.parametrize('fault, by', [(fault, by) for fault in CAUGHT_BY
                                       for by in CAUGHT_BY[fault]])
def test_a_planted_fault_is_caught(tmp_path, monkeypatch, fault, by):
    """Each test that must see the fault fails, and by its own assertion, not by a fault of the
    wire. Without this, that they pass would show little."""
    faulty = wire.chosen_connector(fault)
    monkeypatch.setattr(wire, 'chosen_connector', lambda: faulty)
    with pytest.raises(AssertionError) as caught:
        CAUGHT_BY[fault][by](tmp_path)
    assert not isinstance(caught.value, wire.WireFault), caught.value


# --- the connector with no process ------------------------------------------------------------

@pytest.mark.parametrize('case, sequence', [
    (test_start_decided.starts_case, dict(
        show_after=40, previous_end='idle_error', linger=True, whole_after=17, someone=(14, 23),
        cancel_at=27, death='noted', start_fault='after', relay_restart_at=27)),
    (test_start_decided.resend_case, dict(show_after=50, death='sent', relay_restart='both')),
    (test_link_faults.faults_case, dict(
        faults={'sync': ['truncated'], 'ack': ['reset_after', '429_hint', '503']},
        outages=[(78, 13)], quiet=[(143, 58)], restart_connector_at=100, whole_after=38,
        quiet_from_upload=(2, 1), start_fault='after'))],
    ids=['starts', 'resend', 'faults'])
def test_the_connector_with_no_process_does_what_a_process_does(tmp_path, monkeypatch, case,
                                                                sequence):
    """The tests of random sequences rest on this: at every moment the same requests, the same
    looks at the printer and the same words of the relay, deaths included."""
    shops = []
    made = ProcessShop.__init__

    def init(self, *args, **kwargs):
        shops.append(self)
        made(self, *args, **kwargs)
    monkeypatch.setattr(ProcessShop, '__init__', init)
    for name, form in (('process', python_connector()), ('none', in_process.InProcess)):
        monkeypatch.setattr(wire, 'chosen_connector', lambda form=form: form)
        (tmp_path / name).mkdir()
        case(tmp_path / name, **sequence)
    process, none = [
        (shop.link.calls, [(at, read['state'], read['whole'], read['report_age_s'])
                           for at, read in shop.printer.reads],
         [(at, *said) for at, _job, *said in shop.observed], len(shop.printer.commanded),
         len(shop.processes)) for shop in shops]
    assert process[-1] > 1 or case is test_link_faults.faults_case
    assert none == process
    assert (run_loop.START_SETTLE_SECONDS, start_record.save.__module__) == (
        harness.START_SETTLE_SECONDS, start_record.__name__), 'it left what it changed'


# --- the recorded exchanges ----------------------------------------------------------------

@pytest.mark.parametrize('name', recording.names())
def test_a_connector_asks_what_the_recorded_exchange_asks(tmp_path, name):
    recording.play(name, str(tmp_path), wire.chosen_connector())


def test_a_played_exchange_that_differs_is_caught(tmp_path, monkeypatch):
    lines = recording.read('one-print.jsonl')
    at = next(i for i, line in enumerate(lines) if line.get('from', {}).get('ask') == 'start')
    lines[at]['from']['name'] = 'another_part.gcode.3mf'
    monkeypatch.setattr(recording, 'read', lambda name: lines)
    with pytest.raises(AssertionError, match=f'one-print.jsonl, line {at + 1}: said'):
        recording.play('one-print.jsonl', str(tmp_path), wire.chosen_connector())


def test_the_examples_are_one_of_each_kind():
    assert recording.names() == sorted(
        ['pairing-and-a-printer-added.jsonl', 'one-print.jsonl',
         *(f'killed-at-{point}.jsonl' for point in recording.KILL_POINTS)])
