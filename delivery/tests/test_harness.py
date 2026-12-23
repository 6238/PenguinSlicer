"""The harness itself (harness/; README-details.md, "The harness"): the rules of the wire, what
becomes of a process that breaks them, a planted fault it must catch, and the recorded
exchanges played to a connector."""

import json
import os

import pytest

from penguin_delivery_connector import run_loop, start_record

import harness
import test_start_decided
from harness import ProcessShop, program, python_connector, recording, wire
from link_faults import ConnectorDied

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
                                  'SYNC_INTERVAL'])
def test_the_harness_has_the_run_loops_figures(name):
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


@pytest.mark.parametrize('case', [
    pytest.param(_the_note_at('noted', start_record.SENDING, 0), id='noted'),
    pytest.param(_the_note_at('sent', start_record.SENDING, 1), id='sent'),
    # test_fixed_sequences.py's N2: a second start command while the first is pending.
    pytest.param(lambda tmp_path: test_start_decided.resend_case(
        tmp_path, show_after=50, death='sent', relay_restart='both'), id='two-starts')])
def test_a_connector_that_skips_the_note_before_the_command_is_caught(
        tmp_path, monkeypatch, case):
    """The fault the kill points are there for, planted in the Python test build: each test
    that must see it fails, and by its own assertion, not by a fault of the wire. (A
    connector alone restarted at `noted` or `sent` starts no second print even so: the relay
    tells it of the start it granted.)"""
    monkeypatch.setattr(wire, 'chosen_connector', lambda: python_connector('skip-the-note'))
    with pytest.raises(AssertionError) as fault:
        case(tmp_path)
    assert not isinstance(fault.value, wire.WireFault), fault.value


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
