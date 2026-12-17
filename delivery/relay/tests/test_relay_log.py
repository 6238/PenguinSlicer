"""Phase 5's item 14: the relay's lines in the whole service's form, handed to the caller's
`log(component, event, fields)`, which adds the time. The relay keeps no log of its own.

(No line holds a secret: the guard of tests/secret_guard.py checks every line of every test
of the suite.)"""

import builtins
import io
import json
import logging
import traceback

import pytest

from penguin_delivery_relay import Relay, RelaySettings, SecretKeys
from penguin_delivery_relay.service import MAX_TRACE_CHARS, trace_text

from service_fakes import (ALEX, BUILD_TIME, CODE_OF, GROUP, SAM, Bench, running,
                           sliced_file)

#: The fields the caller adds itself; the relay never hands them.
CALLERS = {'time', 'component', 'event'}


def whole(bench):
    """A whole delivery with a refusal, a cancel and a failure in it."""
    bench.paired()
    bench.relay.pair_connector(SAM, 'ZZZZZZZZ', 'Shop')
    first = bench.send()
    bench.relay.cancel(ALEX, first)
    job = bench.printing()
    bench.relay.send(SAM, sliced_file('6f3c9d20', user=SAM))      # refused: in flight
    bench.finish(job)
    return job


def plain_json(value):
    """Is this made of JSON's own kinds only, so that it parses back as it was?"""
    return json.loads(json.dumps(value)) == value


def test_every_line_is_a_component_an_event_and_plain_json_fields(bench):
    whole(bench)
    bench.relay.tick()
    assert len(bench.log) > 20
    for component, event, fields in bench.log:
        assert component == 'relay'
        assert isinstance(event, str) and event
        assert isinstance(fields, dict) and plain_json(fields), (event, fields)
        assert not CALLERS & set(fields), (event, fields)
        if event != 'printer_ending':
            # `printer_ending` names every field of the contract's line, null where the
            # ending or the printer's report has none (relay-caller.md, "The log"); `send`
            # names its six fields about the choice of source likewise ("The line of a
            # send"), and leaves out every other field that is unset.
            named = Relay.SEND_CHOICE_FIELDS if event == 'send' else ()
            assert None not in [value for key, value in fields.items()
                                if key not in named], (event, fields)


def test_the_relay_writes_no_file_no_output_and_no_log_of_its_own(bench, monkeypatch,
                                                                    capsys, caplog):
    opened = []
    real_open = builtins.open

    def watched(file, *args, **kwargs):
        opened.append(file)
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, 'open', watched)
    monkeypatch.setattr(io, 'open', watched)
    caplog.set_level(logging.DEBUG)
    whole(bench)
    bench.relay.tick()
    bench.relay.stop()
    assert opened == []
    assert capsys.readouterr() == ('', '')
    assert [r for r in caplog.records if r.name.startswith('penguin_delivery_relay')] == []


def test_a_sends_lines_carry_the_user_key_and_the_group(bench):
    job = whole(bench)
    about = [(event, fields) for _c, event, fields in bench.log
             if event in ('send', 'delivery_stage', 'delivery_ended', 'cancel')]
    assert about
    for event, fields in about:
        assert fields.get('group') == GROUP, (event, fields)
        assert fields.get('user_key') in (ALEX.user_key, SAM.user_key), (event, fields)
    ended = [f for f in bench.log.events('delivery_ended') if f['delivery'] == job]
    assert ended and ended[0]['user_key'] == ALEX.user_key


def test_every_error_a_user_is_shown_is_logged_with_its_code_the_user_and_the_group(bench):
    whole(bench)
    for _ in range(11):
        bench.relay.pair_connector(SAM, 'ZZZZZZZZ', 'Shop')
    refused = [fields for _c, _e, fields in bench.log
               if isinstance(fields.get('code'), str) and fields.get('status', 0) >= 400
               and 'user_key' in fields]
    codes = {fields['code'] for fields in refused}
    assert {'delivery.pairing_code_unknown', 'delivery.rate_limited'} <= codes
    assert [f for f in bench.log.events('send') if f['status'] == 409]   # the refused send
    for fields in refused:
        assert fields['group'] == GROUP
        assert (fields['user_key'], fields['user_name']) in (
            (ALEX.user_key, 'Alex Chen'), (SAM.user_key, 'Sam Rivera'))


def test_a_refusal_about_a_delivery_job_names_it(bench):
    bench.paired()
    job = bench.printing()
    bench.relay.cancel(ALEX, job)
    [line] = [f for f in bench.log.events('cancel') if f['status'] == 409]
    assert (line['code'], line['delivery'], line['user_name']) == (
        'delivery.cancel_too_late', job, 'Alex Chen')


def test_an_exception_on_a_connector_route_is_logged_with_its_stack_trace(bench, monkeypatch):
    bench.paired()

    def broken(*args, **kwargs):
        raise KeyError('a fault inside the relay')

    monkeypatch.setattr(bench.relay.engine, 'store_status', broken)
    answer = bench.sync()
    assert answer.status_code == 500
    [line] = bench.log.events('connector_request_failed')
    assert 'KeyError' in line['error']
    assert 'Traceback' in line['trace'] and 'broken' in line['trace']
    assert len(line['trace']) <= 4000


def test_a_long_stack_trace_keeps_its_end_the_innermost_frame_and_the_exception():
    def chained(depth):
        """An exception caused by a chain of others: the trace prints the causes first,
        and the exception being handled last."""
        if depth == 0:
            raise KeyError('the first cause')
        try:
            chained(depth - 1)
        except Exception as cause:
            if depth == 40:
                raise ValueError('the innermost fault') from cause
            raise RuntimeError(f'cause {depth}') from cause

    try:
        chained(40)
    except ValueError:
        full = traceback.format_exc()
        kept = trace_text()
    assert len(full) > MAX_TRACE_CHARS == 4000
    assert len(kept) == MAX_TRACE_CHARS
    assert kept.endswith('ValueError: the innermost fault\n')
    assert kept[1:] == full[-(MAX_TRACE_CHARS - 1):]
    assert 'the first cause' in full and 'the first cause' not in kept   # the start is cut


def test_an_exception_in_the_relays_round_is_logged_with_its_stack_trace():
    bench = Bench(start=False)

    def broken():
        raise RuntimeError('a fault in the round')

    bench.relay.tick = broken
    bench.relay.start()
    bench.clock.wait_for_sleepers(1)
    bench.clock.round(5)
    bench.relay.stop()
    [line] = bench.log.events('tick_failed')
    assert 'RuntimeError' in line['error'] and 'Traceback' in line['trace']


def test_the_lines_of_a_connectors_requests_name_the_connector_and_the_group(bench):
    whole(bench)
    lines = bench.log.events('connector_request')
    authorised = [f for f in lines if f['route'] in ('sync', 'ack', 'start', 'ping')
                  and f['status'] == 200]
    assert authorised
    for fields in authorised:
        assert fields['connector'] == 'd3f8a61c09b27e450' and fields['group'] == GROUP
        assert (fields['code_of'], fields['build_time']) == (CODE_OF, BUILD_TIME)


def test_the_line_of_each_previous_key_use_and_of_each_key_move_is_the_relays():
    bench = Bench().paired()
    after = Bench(store=bench.store, clock=bench.clock, files=bench.files,
                  keys=SecretKeys(current=b'n' * 32, previous=bench.keys.current))
    after.token = bench.token
    after.token = after.sync().get_json()['token']
    after.sync()
    events = [event for _c, event, _f in after.log]
    assert 'previous_key_used' in events and 'token_key_moved' in events
    for _c, event, fields in after.log:
        assert plain_json(fields)


@pytest.fixture
def bench():
    return Bench(settings=RelaySettings())


# -- what the front server's Sentry sender reads (relay-caller.md) ---------------------------

def test_every_relay_line_with_a_delivery_code_carries_its_kind(bench):
    """`error_kind` beside every code of the error report's: `user` for each `delivery.*`
    code, `service` for `delivery.request_too_large`; none beside a connector request's
    refusal word, which is no code of the error report's."""
    whole(bench)
    for _ in range(11):
        bench.relay.pair_connector(SAM, 'ZZZZZZZZ', 'Shop')
    big = b'{"x": "' + b'y' * 600_000 + b'"}'
    assert bench.client.post('/printer/connector/sync', data=big,
                             content_type='application/json').status_code == 413
    assert bench.client.post('/printer/connector/sync', json={}).status_code == 401
    coded = [(event, fields) for _c, event, fields in bench.log
             if isinstance(fields.get('code'), str)]
    codes = {fields['code'] for _e, fields in coded}
    assert {'delivery.pairing_code_unknown', 'delivery.rate_limited', 'token_invalid'} <= codes
    [refused_send] = [f for f in bench.log.events('send') if f['status'] == 409]
    assert refused_send['code'].startswith('delivery.')     # written by `log_fields`
    [ended] = bench.log.events('delivery_ended')[-1:]
    assert ended.get('code') is None and 'error_kind' not in ended
    for event, fields in coded:
        expected = ('service' if fields['code'] == 'delivery.request_too_large'
                    else 'user' if fields['code'].startswith('delivery.') else None)
        assert fields.get('error_kind') == expected, (event, fields)
    [too_large] = [f for f in bench.log.events('connector_request') if f['route'] == 'too_large']
    assert (too_large['code'], too_large['error_kind']) == ('delivery.request_too_large',
                                                            'service')


def test_the_kind_of_every_code_is_the_error_reports():
    from penguin_delivery_relay import errors

    for code in errors.CODES:
        assert errors.kind_of(code) == (
            'service' if code == 'delivery.request_too_large' else 'user'), code
    assert errors.kind_of('delivery.from_a_newer_connector') == 'user'
    assert [errors.kind_of(value) for value in ('rate_limited', None, 7, '')] == [None] * 4


#: The relay's lines written from an exception (relay-caller.md, "What the front server's
#: Sentry sender reads").
EXCEPTION_LINES = ('tick_failed', 'connector_request_failed', 'send_choice_failed',
                   'record_write_failed', 'records_unread', 'record_unreadable',
                   'record_remove_failed')


def exception_line(log, event):
    lines = log.events(event)
    assert lines, f'no {event} line'
    return lines[0]


def assert_exception_fields(line, cls, message_part, function):
    assert line['exception_class'] == cls, line
    assert message_part in line['exception_message'], line
    frames = line['frames']
    assert frames and all(set(frame) == {'file', 'line', 'function'} for frame in frames)
    assert all(isinstance(frame['line'], int) and frame['line'] > 0 for frame in frames)
    assert all(not frame['file'].startswith('/') for frame in frames), frames
    assert function in [frame['function'] for frame in frames], frames
    assert 'error' in line          # the text beside them stays as it was


def test_the_exception_lines_are_the_contracts():
    from penguin_delivery_relay import errors

    assert errors.EXCEPTION_EVENTS == frozenset(EXCEPTION_LINES)


def test_a_round_that_raises_writes_its_exceptions_fields():
    bench = Bench(start=False)

    def broken():
        raise RuntimeError('a fault in the round')

    bench.relay.engine.tick = broken
    bench.relay.start()
    bench.clock.wait_for_sleepers(1)
    bench.clock.round(5)
    bench.relay.stop()
    line = exception_line(bench.log, 'tick_failed')
    assert_exception_fields(line, 'RuntimeError', 'a fault in the round', 'broken')
    assert line['frames'][-1]['function'] == 'broken'          # oldest first
    assert line['frames'][0]['file'] == 'penguin_delivery_relay/service.py'


def test_a_connector_request_that_raises_writes_its_exceptions_fields(bench, monkeypatch):
    bench.paired()

    def broken(*args, **kwargs):
        raise KeyError('a fault inside the relay')

    monkeypatch.setattr(bench.relay.engine, 'store_status', broken)
    assert bench.sync().status_code == 500
    assert_exception_fields(exception_line(bench.log, 'connector_request_failed'), 'KeyError',
                            'a fault inside the relay', 'broken')


def test_a_fault_in_the_sends_choice_writes_its_exceptions_fields(bench, monkeypatch):
    from penguin_delivery_relay import plate_fit

    def broken(*args, **kwargs):
        raise RuntimeError('a fault in the choice /download/' + 'a' * 32)

    bench.paired()
    monkeypatch.setattr(plate_fit, 'send_choice', broken)
    bench.send()
    line = exception_line(bench.log, 'send_choice_failed')
    assert_exception_fields(line, 'RuntimeError', 'a fault in the choice', 'broken')
    assert 'a' * 32 not in line['exception_message']      # a download address is cut out


def test_a_write_the_store_refuses_writes_its_exceptions_fields(bench):
    bench.paired()
    bench.clock.advance(bench.relay.settings.online_s + 1)
    bench.store.fail_writes = True
    bench.relay.tick()
    assert_exception_fields(exception_line(bench.log, 'record_write_failed'),
                            'StoreUnavailable', 'the fake store is failing', 'put')


def test_a_store_that_cannot_be_read_writes_its_exceptions_fields(bench):
    bench.store.failing = True
    bench.relay.tick()
    assert_exception_fields(exception_line(bench.log, 'records_unread'), 'StoreUnavailable',
                            'the fake store is failing', 'list')


def test_a_record_that_cannot_be_read_writes_its_exceptions_fields(bench):
    from penguin_delivery_relay import StoreUnavailable

    bench.store.records[f'printer/paired/{GROUP}.json'] = b'{"format": 99}'
    with pytest.raises(StoreUnavailable):
        bench.relay.printer(ALEX)
    line = exception_line(bench.log, 'record_unreadable')
    assert line['exception_class'] == 'Unreadable' and line['frames']


def test_a_removal_the_store_refuses_writes_its_exceptions_fields(bench):
    assert bench.offer().status_code == 404
    assert bench.relay.pair_connector(ALEX, 'b6mq dn77', 'Shop').status == 201
    bench.clock.advance(bench.relay.settings.token_collection_s + 1)
    bench.store.fail_writes = True
    bench.relay.tick()
    assert_exception_fields(exception_line(bench.log, 'record_remove_failed'),
                            'StoreUnavailable', 'the fake store is failing', 'delete')


def test_a_line_of_such_an_event_written_with_no_exception_carries_no_fields(bench):
    bench.relay.log('record_write_failed', group=GROUP, error='said, not raised')
    [line] = bench.log.events('record_write_failed')
    assert not {'exception_class', 'exception_message', 'frames'} & set(line)


def test_a_line_of_another_event_carries_no_exception_fields_inside_an_except(bench):
    try:
        raise ValueError('handled elsewhere')
    except ValueError:
        bench.relay.log('relay_started', started_at='2026-11-28T18:12:30Z')
    [line] = bench.log.events('relay_started')
    assert 'exception_class' not in line


def test_a_print_going_on_writes_no_line_per_sync_beyond_its_request_line(bench):
    """The log is one line per request and per change, never a line per figure: ten syncs
    of a print at the same stage write ten request lines and no stage line."""
    bench.paired()
    job = bench.printing()
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    before = len(bench.log)
    for percent in range(40, 50):
        bench.sync(running(file, percent))
    added = [event for _c, event, _f in bench.log[before:]]
    assert added == ['connector_request'] * 10


def test_each_step_is_a_line_with_the_user(bench):
    """Each step of a print stop (asked, given, sent, lapsed, not stopped, dropped) is one
    line with the user who asked, the group, the connector, the print stop and the delivery
    job (the design of Thu 2026-12-03, "Stopping a print")."""
    bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities':
                                       'print_stop,printer_messages,several_printers'})
    bench.paired()

    def going(job, sent=()):
        body = dict(running(f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'),
                    watching={'id': 'w' + '1' * 16, 'job': job}, print_stops_sent=list(sent))
        assert bench.sync(body).status_code == 200

    def stop_id():
        return bench.paired_record()['print_stop']['id']

    # Asked, given, sent, and dropped when the print ended.
    first = bench.printing()
    bench.relay.stop_print(SAM, first)
    going(first)
    going(first, [stop_id()])
    bench.finish(first)
    # Lapsed.
    second = bench.printing()
    bench.relay.stop_print(SAM, second)
    going(second)
    bench.clock.advance(60)
    bench.relay.tick()
    # Not stopped.
    bench.relay.stop_print(SAM, second)
    going(second)
    going(second, [stop_id()])
    bench.clock.advance(30)
    going(second, [stop_id()])
    steps = ('print_stop_asked', 'print_stop_given', 'print_stop_sent', 'print_stop_lapsed',
             'print_stop_not_stopped', 'print_stop_dropped')
    lines = [(event, fields) for _c, event, fields in bench.log if event in steps]
    assert [event for event, _f in lines] == [
        'print_stop_asked', 'print_stop_given', 'print_stop_sent', 'print_stop_dropped',
        'print_stop_asked', 'print_stop_given', 'print_stop_lapsed',
        'print_stop_asked', 'print_stop_given', 'print_stop_sent', 'print_stop_not_stopped']
    for event, fields in lines:
        assert (fields['user_key'], fields['user_name'], fields['group'],
                fields['connector']) == (SAM.user_key, 'Sam Rivera', GROUP,
                                         bench.paired_record()['connector']), event
        assert fields['delivery'] in (first, second), event
        assert fields['print_stop'].startswith('s'), event
