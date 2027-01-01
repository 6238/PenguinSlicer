"""Connector telemetry, the relay's half (README-details.md, "Connector telemetry"), on a fake
clock and a list as its log: `POST /printer/connector/telemetry` through `connector_app`."""

import json
import os

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import telemetry as tm
from service_fakes import (AGENT, ALEX, BUILD_TIME, CODE_OF, CONNECTOR, GROUP, OTHER_GROUP,
                           Bench)

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures', 'telemetry')
PLATFORM = {'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
            'runtime': 'CPython 3.12.7'}
HEAD = ['connector', 'group', 'verified', 'code_of', 'build_time', 'os', 'os_version',
        'machine', 'runtime', 'boot', 'n', 'connector_time', 'level']


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding='utf-8') as handle:
        return json.load(handle)


EXAMPLES = {report['event']: report for report in fixture('events.json')['reports']}


def report(n, event='computer_slept', fields=None, at='2026-11-28T18:02:09.880Z'):
    if fields is None:
        fields = dict(EXAMPLES[event]['fields']) if event in EXAMPLES else {}
    return {'n': n, 'at': at, 'event': event, 'level': 'info', 'fields': fields}


def body(reports, *, connector=CONNECTOR, boot='b71c0e2a', version=None, platform=None):
    """A request's body; `version`, the field retired with code ids, only when given, as a
    connector of before them sent it."""
    sent = {'connector': connector, 'boot': boot,
            'platform': dict(PLATFORM) if platform is None else platform,
            'reports': reports}
    if version is not None:
        sent['version'] = version
    return sent


def post(bench, data, *, token=None, address='203.0.113.7', raw=None, agent=None):
    headers = dict(AGENT)
    if agent is not None:
        headers['User-Agent'] = agent
    if token:
        headers['Authorization'] = f'Bearer {token}'
    kwargs = {'data': raw, 'content_type': 'application/json'} if raw is not None \
        else {'json': data}
    return bench.client.post('/printer/connector/telemetry', headers=headers,
                             environ_base={'REMOTE_ADDR': address}, **kwargs)


def lines(bench, component='connector'):
    return [(event, fields) for comp, event, fields in bench.log if comp == component]


@pytest.fixture
def bench():
    return Bench().paired()


# -- each event, and the line it becomes ----------------------------------------------------

def test_each_event_of_the_table_sent_with_exactly_its_fields_becomes_one_line_in_order(bench):
    reports = [report(n, event) for n, event in enumerate(EXAMPLES, start=1)]
    answer = post(bench, body(reports), token=bench.token)
    assert answer.status_code == 200
    assert answer.get_json() == {'accepted_through': len(reports)}
    written = lines(bench)
    assert [event for event, _ in written] == list(EXAMPLES)
    for (event, fields), sent in zip(written, reports):
        row = tm.EVENTS[event]
        # `connector_started`'s own `code_of` gives way to the head's, the User-Agent's
        # word for the same thing.
        assert list(fields) == HEAD + [name for name in row['fields']
                                       if name in sent['fields'] and name not in HEAD] + (
                                           ['tries'] if event == 'file_removed' else [])
        assert fields['connector'] == CONNECTOR and fields['group'] == GROUP
        assert fields['verified'] is True and fields['level'] == EXAMPLES[event]['level']
        assert fields['connector_time'] == sent['at'] and fields['n'] == sent['n']
        for name, value in sent['fields'].items():
            assert fields[name] == (CODE_OF if name == 'code_of' else value), (event, name)


def test_the_relays_table_is_the_fixture_files_table():
    assert list(tm.EVENTS) == list(EXAMPLES)
    for event, example in EXAMPLES.items():
        row = tm.EVENTS[event]
        assert row['level'] == example['level'], event
        assert row['before_pairing'] is example['before_pairing'], event
        assert list(row['fields']) == list(example['fields']), event


def test_a_line_is_the_contracts_example_line(bench):
    """contracts/examples/relay-caller/log-line-telemetry.json, but for the connector id: the
    examples' id has fifteen digits where the contract says sixteen (service_fakes)."""
    example = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', '..',
                                          'contracts', 'examples', 'relay-caller',
                                          'log-line-telemetry.json'), encoding='utf-8'))
    sent = {key: value for key, value in example['fields'].items()
            if key in tm.EVENTS['printer_connect_failed']['fields']}
    post(bench, body([{'n': 17, 'at': example['fields']['connector_time'],
                       'event': 'printer_connect_failed', 'level': 'warning',
                       'fields': sent}], boot=example['fields']['boot']), token=bench.token)
    [(event, fields)] = lines(bench)
    expected = dict(example['fields'], connector=CONNECTOR)
    assert event == example['event']
    assert list(fields.items()) == list(expected.items())


def test_the_fixture_files_exchanges_answer_as_written():
    for exchange in fixture('exchanges.json')['exchanges']:
        bench = Bench().paired()
        token = {'paired': bench.token, 'none': None, 'bad': 'not-a-token',
                 'unpaired': bench.relay.issue_token(CONNECTOR, OTHER_GROUP, None)}[exchange['token']]
        answer = post(bench, exchange['body'], token=token)
        assert answer.status_code == exchange['status'], exchange['name']
        assert answer.get_json() == exchange['answer'], exchange['name']
        written = lines(bench)
        assert len(written) == exchange['lines'], exchange['name']
        for _event, fields in written:
            assert fields['verified'] is exchange['verified']


def test_a_removal_tried_again_and_again_is_a_line_for_each_answer_with_a_count(bench):
    first, other = 'j8f3a2c10', 'j8f3a2c11'
    said = ([(first, 'unconfirmed', '550 Delete operation failed.')] * 40
            + [(other, 'unconfirmed', '550 Delete operation failed.'),
               (first, 'removed', '250 Delete operation successful.')])
    for n, (delivery, outcome, detail) in enumerate(said, start=1):
        post(bench, body([report(n, 'file_removed', {
            'delivery': delivery, 'outcome': outcome, 'detail': detail})]), token=bench.token)
        bench.clock.advance(10)
    assert [(line['delivery'], line['outcome'], line['tries'], line.get('earlier_tries'))
            for _event, line in lines(bench)] == [
        (first, 'unconfirmed', 1, None), (first, 'unconfirmed', 10, None),
        (other, 'unconfirmed', 1, None), (first, 'removed', 1, 40)]


# -- what is dropped or cut -----------------------------------------------------------------

def test_a_field_not_in_its_row_and_an_event_not_in_the_list_are_dropped_and_counted(bench):
    fields = dict(EXAMPLES['computer_slept']['fields'], home='/Users/alex', extra=1)
    answer = post(bench, body([report(1, 'computer_slept', fields),
                               report(2, 'printer_on_fire', {'how': 'very'})]),
                  token=bench.token)
    assert answer.get_json() == {'accepted_through': 2}
    [(event, line)] = lines(bench)
    assert event == 'computer_slept' and 'home' not in line and 'extra' not in line
    unknown = bench.log.events('telemetry_unknown')
    assert sorted((u['event'], u['count']) for u in unknown) == [
        ('computer_slept', 2), ('printer_on_fire', 1)]
    assert all(u['connector'] == CONNECTOR for u in unknown)


def test_a_note_is_written_with_its_kind_and_its_own_fields_cleaned(bench):
    sent = {'kind': 'upload_retry', 'delivery': 'j8f3a2c10', 'attempt': 2, 'wait_s': 7.5,
            'went': True, 'said': 'the code 7K3M-Q9XW was refused'}
    answer = post(bench, body([report(1, 'note', sent)]), token=bench.token)
    assert answer.get_json() == {'accepted_through': 1}
    [(event, line)] = lines(bench)
    assert event == 'note'
    assert list(line)[:len(HEAD) + 1] == HEAD + ['kind']
    assert sorted(list(line)[len(HEAD):]) == sorted(sent)
    assert line['kind'] == 'upload_retry' and line['delivery'] == 'j8f3a2c10'
    assert (line['attempt'], line['wait_s'], line['went']) == (2, 7.5, True)
    assert line['said'] == 'the code <code> was refused'
    assert bench.log.events('telemetry_unknown') == []


def test_a_notes_kind_that_is_not_a_word_its_object_fields_and_its_ninth_are_dropped(bench):
    own = {f'f{n}': n for n in range(1, 10)}
    sent = {'kind': 'Not A Word', 'thing': {'a': 1}, 'Bad-Name': 1, 'delivery': '../etc', **own}
    post(bench, body([report(1, 'note', sent)]), token=bench.token)
    [(_event, line)] = lines(bench)
    assert 'kind' not in line and 'thing' not in line and 'Bad-Name' not in line
    assert 'delivery' not in line
    assert [name for name in line if name.startswith('f')] == [f'f{n}' for n in range(1, 8)]
    [unknown] = bench.log.events('telemetry_unknown')
    assert (unknown['event'], unknown['count']) == ('note', 4)


def test_unknown_lines_are_written_at_most_once_a_minute_for_each_connector(bench):
    post(bench, body([report(1, 'nope')]), token=bench.token)
    post(bench, body([report(2, 'nope')]), token=bench.token)
    assert [u['count'] for u in bench.log.events('telemetry_unknown')] == [1]
    bench.clock.advance(60)
    bench.relay.tick()
    assert [u['count'] for u in bench.log.events('telemetry_unknown')] == [1, 1]


def test_texts_over_their_length_are_cut(bench):
    # (No run of k or o: the bench's secret keys are b'k' * 32 and b'o' * 32.)
    fields = {'doing': 'uploading', 'kind': 'Q' * 400, 'message': 'm' * 400,
              'where': 'w' * 400, 'trace': 't', 'delivery': 'j8f3a2c10'}
    post(bench, body([report(1, 'error', fields)]), token=bench.token)
    [(_, line)] = lines(bench)
    assert len(line['kind']) == 300 and len(line['message']) == 300
    assert len(line['where']) == 300
    post(bench, body([report(2, 'fetch_failed', {'delivery': 'j8f3a2c10', 'attempt': 1,
                                                 'reason': 'r', 'detail': 'd' * 1200})]),
         token=bench.token)
    assert len(lines(bench)[-1][1]['detail']) == 1000
    # A trace is cut to 2,000 kept from its newest end (with the other fields of an error,
    # 2,000 characters are over the line's 2,048 bytes: the fit below shortens it again).
    assert tm.field_value(tm.TRACE, 'a' * 600 + 'z' * 2000) == (True, 'z' * 2000)


def own_fields(line):
    """The fields of a line that its report gave: those after the relay's head."""
    return {name: value for name, value in line.items() if name not in HEAD}


def test_a_report_over_2048_bytes_as_the_log_writes_it_is_fitted_newest_frames_kept(bench):
    """Every text at its length in four-byte characters, sent without a token: about
    12 KB as UTF-8 and 35 KB as the log's JSON writes it, with each character escaped.
    The line keeps the report's own fields to 2,048 bytes as the log writes them, the
    trace's outermost frames going first, then the detail, then the message, then the
    longest other text, each cut marked by `…`; the whole line is then about 2.5 KB."""
    wide = '\U0001F600'
    frames = ' > '.join(f'penguin_delivery_connector.m{i}:f:{i}' for i in range(200))
    fields = {'doing': 'uploading', 'kind': wide * 300, 'message': wide * 300,
              'where': wide * 300, 'trace': wide * 1000 + frames[-1000:],
              'delivery': 'j8f3a2c10'}
    answer = post(bench, body([report(1, 'error', fields)],
                              platform={name: 'p' * 80 for name in PLATFORM}))
    assert answer.status_code == 200
    [(_, line)] = lines(bench)
    own = own_fields(line)
    assert len(json.dumps(own).encode()) <= tm.MAX_REPORT_BYTES
    assert len(json.dumps(line, ensure_ascii=False).encode()) <= 2_600
    assert len(json.dumps(line).encode()) <= 2_600
    # The trace was cut first, from its oldest end, down to its newest frames.
    assert own['trace'].startswith('…') and own['trace'].endswith(
        ' > penguin_delivery_connector.m199:f:199')
    assert own['doing'] == 'uploading' and own['delivery'] == 'j8f3a2c10'


def test_an_ascii_error_over_2048_bytes_loses_trace_frames_and_keeps_its_texts_whole(bench):
    """An ordinary error: a 300-character message and a trace of frames that, together,
    are over 2,048 bytes. The trace's outermost frames go first, so the message, the kind
    and the where come through whole."""
    frames = ' > '.join(f'penguin_delivery_connector.m{i}:f:{i}' for i in range(200))[-2000:]
    fields = {'doing': 'uploading', 'kind': 'OSError', 'message': 'm' * 300,
              'where': 'penguin_delivery_connector.printer:upload:412',
              'trace': frames, 'delivery': 'j8f3a2c10'}
    post(bench, body([report(1, 'error', dict(fields))]), token=bench.token)
    [(_, line)] = lines(bench)
    own = own_fields(line)
    assert len(json.dumps(own).encode()) <= tm.MAX_REPORT_BYTES
    assert {name: own[name] for name in ('doing', 'kind', 'message', 'where', 'delivery')} \
        == {name: fields[name] for name in ('doing', 'kind', 'message', 'where', 'delivery')}
    assert own['trace'].startswith('… > ')
    assert own['trace'].endswith(' > penguin_delivery_connector.m199:f:199')
    assert len(own['trace']) < len(fields['trace'])


def test_after_the_message_the_longest_other_text_is_cut_first(bench):
    """A trace of one frame cannot lose frames; once the message is the cut mark alone,
    the longer of the where and the kind is cut and the shorter kept whole."""
    fields = {'doing': 'uploading', 'kind': ('OSError ' * 13)[:100], 'message': 'm' * 300,
              'where': ('penguin_delivery_connector.printer:upload:412 ' * 6)[:250],
              'trace': 't' * 1700, 'delivery': 'j8f3a2c10'}
    post(bench, body([report(1, 'error', dict(fields))]), token=bench.token)
    [(_, line)] = lines(bench)
    own = own_fields(line)
    assert len(json.dumps(own).encode()) <= tm.MAX_REPORT_BYTES
    assert own['message'] == '…'
    assert own['kind'] == fields['kind']
    assert own['where'].endswith('…') and len(own['where']) > 100
    assert own['trace'] == fields['trace']


def test_texts_of_equal_length_are_cut_with_the_kind_last(bench):
    """The where and the kind at the same length: the where is cut first, so the
    exception's class is the last text to go before the trace."""
    fields = {'doing': 'uploading', 'kind': ('OSError ' * 38)[:300], 'message': 'm' * 300,
              'where': ('penguin_delivery_connector.printer:upload:412 ' * 7)[:300],
              'trace': 't' * 1500, 'delivery': 'j8f3a2c10'}
    post(bench, body([report(1, 'error', dict(fields))]), token=bench.token)
    [(_, line)] = lines(bench)
    own = own_fields(line)
    assert len(json.dumps(own).encode()) <= tm.MAX_REPORT_BYTES
    assert own['kind'] == fields['kind']
    assert own['where'] != fields['where']


def test_a_report_within_2048_bytes_is_written_whole(bench):
    fields = {'doing': 'uploading', 'kind': 'OSError', 'message': 'm' * 300,
              'where': 'penguin_delivery_connector.printer:upload:412',
              'trace': 't' * 1500, 'delivery': 'j8f3a2c10'}
    post(bench, body([report(1, 'error', fields)]), token=bench.token)
    [(_, line)] = lines(bench)
    assert own_fields(line) == fields


def test_a_value_of_the_wrong_kind_is_dropped_and_a_word_out_of_its_set_is_other(bench):
    post(bench, body([report(1, 'printer_connect_failed',
                             {'attempt': 'three', 'reason': 'gremlins', 'took_ms': float('inf'),
                              'next_try_s': True, 'detail': 7})]), token=bench.token)
    [(_, line)] = lines(bench)
    assert line['reason'] == 'other'
    for name in ('attempt', 'took_ms', 'next_try_s', 'detail'):
        assert name not in line
    post(bench, body([report(2, 'connector_stopping', {'why': 'boredom', 'ran_s': 3})]),
         token=bench.token)
    assert 'why' not in lines(bench)[-1][1]
    post(bench, body([report(3, 'job_received', {'delivery': '../etc', 'size_bytes': 1})]),
         token=bench.token)
    assert 'delivery' not in lines(bench)[-1][1]


def test_a_pairing_code_in_the_display_form_is_removed(bench):
    for n, code in enumerate(('7K3M-Q9XW', '7k3m q9xw'), start=1):
        post(bench, body([report(n, 'error', {'doing': 'pairing', 'kind': 'ValueError',
                                              'message': f'the code {code} was refused',
                                              'where': 'x:y:1', 'trace': 'x:y:1'})]),
             token=bench.token)
        assert lines(bench)[-1][1]['message'] == 'the code <code> was refused'


def test_a_platform_field_is_cut_to_64_and_a_non_ascii_character_is_a_question_mark(bench):
    platform = dict(PLATFORM, os='Wíndows\nX', machine='m' * 80)
    post(bench, body([report(1)], platform=platform), token=bench.token)
    [(_, line)] = lines(bench)
    assert line['os'] == 'W?ndows?X' and line['machine'] == 'm' * 64


def test_a_line_carries_the_code_id_and_build_time_of_the_user_agent_never_the_body(bench):
    """The body's `version`, which a connector of before code ids sends, is retired: its
    report is taken, the line shows no code (its agent names a version, not a code id), and
    nothing of the body's field reaches the line, however hostile."""
    post(bench, body([report(1)]), token=bench.token)
    post(bench, body([report(1)], boot='00000002', version='1.1.0\n{"code_of": "x"}' * 50),
         token=bench.token, agent='penguinslicer-connector/1.1.0')
    [(_, new), (_, old)] = lines(bench)
    assert (new['code_of'], new['build_time']) == (CODE_OF, BUILD_TIME)
    assert (old['code_of'], old['build_time']) == (None, None)
    assert 'connector_version' not in old and 'version' not in old


# -- what proves a report --------------------------------------------------------------------

def test_no_token_writes_unverified_with_no_group_and_drops_events_after_pairing(bench):
    answer = post(bench, body([report(1, 'computer_slept'), report(2, 'job_received'),
                               report(3, 'error')]))
    assert answer.get_json() == {'accepted_through': 3}
    written = lines(bench)
    assert [event for event, _ in written] == ['computer_slept', 'error']
    assert all(f['verified'] is False and f['group'] is None and f['connector'] == CONNECTOR
               for _, f in written)


def test_a_connection_checked_report_without_a_token_is_kept(bench):
    """`pair` and `status` send the connection check's reports with no token, even from a
    paired connector, so the relay keeps them unproven, every field as sent."""
    sent = {'step': 'login', 'outcome': 'failed', 'reason': 'refused', 'took_ms': 318,
            'system': 'windows', 'command': 'pair'}
    answer = post(bench, body([report(1, 'connection_checked', dict(sent))]))
    assert answer.get_json() == {'accepted_through': 1}
    [(event, fields)] = lines(bench)
    assert event == 'connection_checked'
    assert fields['verified'] is False and fields['group'] is None
    assert fields['level'] == 'warning'
    assert {name: fields[name] for name in sent} == sent
    assert list(fields) == HEAD + list(sent)


@pytest.mark.parametrize('name, value', [('step', 'bogus'), ('outcome', 'maybe'),
                                         ('command', 'run')])
def test_a_connection_checked_word_out_of_its_set_is_dropped(bench, name, value):
    sent = {'step': 'tls', 'outcome': 'ok', 'took_ms': 12, 'system': 'macos',
            'command': 'status', name: value}
    post(bench, body([report(1, 'connection_checked', sent)]))
    [(_event, fields)] = lines(bench)
    assert name not in fields


def test_a_connection_checked_system_out_of_its_set_is_other(bench):
    post(bench, body([report(1, 'connection_checked',
                             {'step': 'ports', 'outcome': 'ok', 'system': 'beos'})]))
    [(_event, fields)] = lines(bench)
    assert fields['system'] == 'other'


def test_a_bad_token_is_401_and_an_unpaired_connectors_token_403_and_nothing_is_written(bench):
    assert post(bench, body([report(1)]), token='forged').status_code == 401
    unpaired = bench.relay.issue_token(CONNECTOR, OTHER_GROUP, None)
    answer = post(bench, body([report(1)]), token=unpaired)
    assert answer.status_code == 403 and answer.get_json() == {'error': 'unpaired'}
    assert lines(bench) == []
    assert [line['status'] for line in bench.log.events('connector_request')
            if line['route'] == 'telemetry'] == [401, 403]


def test_a_store_that_fails_to_prove_a_token_is_503_and_the_connector_keeps_its_reports(bench):
    restarted = bench.restarted()             # the group's records not yet read
    restarted.store.failing = True
    answer = post(restarted, body([report(1)]), token=bench.token)
    assert answer.status_code == 503
    assert answer.get_json() == {'error': 'store unavailable'}
    assert lines(restarted) == []
    restarted.store.failing = False
    assert post(restarted, body([report(1)]), token=bench.token).get_json() == \
        {'accepted_through': 1}


def test_an_outdated_connector_is_not_refused_its_telemetry():
    """A connector that names an old version and lists no ability, with its token or without."""
    bench = Bench().paired()
    old = {'User-Agent': 'penguinslicer-connector/0.0.1'}
    answer = bench.client.post('/printer/connector/telemetry', json=body([report(1)]),
                               headers=dict(old, Authorization=f'Bearer {bench.token}'))
    assert answer.status_code == 200 and len(lines(bench)) == 1
    assert bench.relay.printer(ALEX).body['printer']['connector']['outdated'] is True
    answer = bench.client.post('/printer/connector/telemetry', json=body([report(2)]),
                               headers=old)
    assert answer.status_code == 200 and len(lines(bench)) == 2


def test_a_token_naming_another_connector_is_refused_401(bench):
    answer = post(bench, body([report(1)], connector='d00000000000000a1'), token=bench.token)
    assert answer.status_code == 401 and lines(bench) == []


def test_a_body_over_32768_bytes_is_400_and_one_of_51_reports_is_400(bench):
    """Without a token: a token that verifies reads up to 1,048,576 bytes (below)."""
    big = body([report(1, 'computer_slept', {'slept_s': 1})])
    text = json.dumps(big)
    padded = text[:-1] + ', "pad": "' + 'x' * (tm.MAX_BODY_BYTES - len(text) - 11) + '"}'
    assert len(padded.encode()) == tm.MAX_BODY_BYTES
    assert post(bench, None, token=bench.token, raw=padded).status_code == 200
    assert post(bench, None, raw=padded).status_code == 200
    over = padded[:-2] + 'x"}'
    assert len(over.encode()) == tm.MAX_BODY_BYTES + 1
    answer = post(bench, None, raw=over)
    assert answer.status_code == 400 and answer.get_json() == {'error': 'request too large'}
    answer = post(bench, body([report(n) for n in range(2, 53)]), token=bench.token)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'reports is not a list of 1 to 50 reports'}
    assert post(bench, None, token=bench.token, raw='not json').status_code == 400


def _shaped(**changes):
    sent = body([report(1), report(2)])
    for name, value in changes.items():
        if name == 'report':
            sent['reports'][1] = value
        else:
            sent[name] = value
    return sent


@pytest.mark.parametrize('sent, error', [
    (['a list'], 'the body is not a JSON object'),
    (_shaped(connector='d123'), 'connector is not a connector id'),
    (_shaped(connector=None), 'connector is not a connector id'),
    (_shaped(boot='B71C0E2A'), 'boot is not eight hexadecimal digits'),
    (_shaped(boot=7), 'boot is not eight hexadecimal digits'),
    (_shaped(platform='Windows'), 'platform is not an object'),
    (_shaped(reports=[]), 'reports is not a list of 1 to 50 reports'),
    (_shaped(report='a report'), 'a report is not an object'),
    (_shaped(report={'n': 1, 'at': 'x', 'event': 'computer_slept'}),
     'the reports are not in rising n from 1'),
    (_shaped(report={'n': True, 'event': 'computer_slept'}),
     'the reports are not in rising n from 1'),
    (_shaped(report={'n': 2, 'at': 'x', 'fields': {}}), 'report 2 has no event'),
    (_shaped(report={'n': 2, 'event': 'computer_slept', 'fields': ['slept_s']}),
     "report 2's fields are not an object"),
])
def test_a_body_not_of_the_shape_is_400_naming_what_is_wrong(bench, sent, error):
    for token in (bench.token, None):
        answer = post(bench, sent, token=token)
        assert answer.status_code == 400 and answer.get_json() == {'error': error}
    assert lines(bench) == []


def test_a_body_nested_too_deep_and_an_n_past_10_to_the_12_are_400(bench):
    deep = '{"connector": ' + '[' * 15_000 + ']' * 15_000 + '}'
    answer = post(bench, None, token=bench.token, raw=deep)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'the body is not a JSON object'}
    answer = post(bench, body([report(10 ** 30)]), token=bench.token)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'the reports are not in rising n from 1'}
    assert post(bench, body([report(10 ** 12)]), token=bench.token).status_code == 200


def test_a_number_past_10_to_the_12_is_dropped_and_one_at_it_kept(bench):
    post(bench, body([report(1, 'computer_slept', {'slept_s': 10 ** 12 + 1}),
                      report(2, 'computer_slept', {'slept_s': -(10 ** 12)}),
                      report(3, 'printer_connected', {'attempt': 10 ** 13})]),
         token=bench.token)
    written = [fields for _, fields in lines(bench)]
    assert 'slept_s' not in written[0] and written[1]['slept_s'] == -(10 ** 12)
    assert 'attempt' not in written[2]


def test_no_report_replaces_a_field_the_relay_puts_on_its_line(bench):
    """A note's own fields, sent with no token, cannot make the line verified, name another
    group or connector, or name a code id or build time the User-Agent did not."""
    spoof = {'kind': 'x', 'message': 'm', 'verified': True, 'group': OTHER_GROUP,
             'connector': 'd0000000000000a1', 'code_of': 'NOT A CODE ID {"a":1}',
             'build_time': 'tomorrow', 'boot': '00000000', 'level': 'error'}
    assert post(bench, body([report(1, 'note', spoof)])).status_code == 200
    [(_, line)] = lines(bench)
    assert (line['verified'], line['group'], line['connector']) == (False, None, CONNECTOR)
    assert (line['code_of'], line['build_time']) == (CODE_OF, BUILD_TIME)
    assert (line['boot'], line['level']) == ('b71c0e2a', 'info')


@pytest.mark.parametrize('sent, shown', [('0123456789ab', '0123456789ab'),
                                         ('NOT A CODE ID', None), ('0123456789AB', None)])
def test_connector_starteds_own_code_id_stands_only_where_the_agent_named_none(
        bench, sent, shown):
    fields = {'paired': True, 'code_of': sent}
    post(bench, body([report(1, 'connector_started', fields)]), token=bench.token,
         agent='penguinslicer-connector/1.1.0')
    post(bench, body([report(1, 'connector_started', fields)], boot='00000002'),
         token=bench.token)
    [(_, old), (_, new)] = lines(bench)
    assert old['code_of'] == shown
    assert new['code_of'] == CODE_OF


def test_a_missing_platform_field_is_written_unknown(bench):
    sent = body([report(1)], platform={'os': 'Linux', 'machine': 7})
    assert post(bench, sent, token=bench.token).status_code == 200
    [(_, line)] = lines(bench)
    assert line['os'] == 'Linux'
    assert line['os_version'] == 'unknown' and line['machine'] == 'unknown'
    assert line['runtime'] == 'unknown'


# -- the limits -------------------------------------------------------------------------------

def test_a_connector_sending_every_ten_seconds_is_never_refused_and_the_thirteenth_is_429(bench):
    n = 0
    for _ in range(3):                       # three minutes at the connector's pace
        n += 1
        assert post(bench, body([report(n)]), token=bench.token).status_code == 200
        for _ in range(6):
            bench.clock.advance(10)
            n += 1
            assert post(bench, body([report(n)]), token=bench.token).status_code == 200
    bench.clock.advance(60)
    for _ in range(12):
        n += 1
        assert post(bench, body([report(n)]), token=bench.token).status_code == 200
    answer = post(bench, body([report(n + 1)]), token=bench.token)
    assert answer.status_code == 429
    assert 1 <= int(answer.headers['Retry-After']) <= 60
    assert answer.get_json() == {'error': 'rate limited'}


def test_61_reports_in_a_minute_answer_accepted_through_the_sixtieth(bench):
    first = post(bench, body([report(n) for n in range(1, 51)]), token=bench.token)
    assert first.get_json() == {'accepted_through': 50}
    second = post(bench, body([report(n) for n in range(51, 62)]), token=bench.token)
    assert second.get_json() == {'accepted_through': 60}
    assert len(lines(bench)) == 60
    bench.clock.advance(60)
    third = post(bench, body([report(61)]), token=bench.token)
    assert third.get_json() == {'accepted_through': 61}
    assert len(lines(bench)) == 61


def test_the_5001st_report_of_a_day_is_dropped_and_the_days_line_written(bench):
    settings = RelaySettings(telemetry_reports_per_minute=10_000,
                             telemetry_requests_per_minute=10_000)
    bench = Bench(settings=settings).paired()
    n = 0
    for _ in range(100):
        post(bench, body([report(n + k) for k in range(1, 51)]), token=bench.token)
        n += 50
    assert len(lines(bench)) == 5000
    answer = post(bench, body([report(5001), report(5002)]), token=bench.token)
    assert answer.get_json() == {'accepted_through': 5002}
    assert len(lines(bench)) == 5000
    assert bench.log.events('telemetry_day_full') == []
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    [day] = bench.log.events('telemetry_day_full')
    assert day['connector'] == CONNECTOR and day['count'] == 2 and day['scope'] == 'connector'
    post(bench, body([report(5003)]), token=bench.token)
    assert len(lines(bench)) == 5001


def test_unverified_reports_past_30_from_one_address_wait_while_another_address_passes(bench):
    answer = post(bench, body([report(n) for n in range(1, 41)]), address='198.51.100.1')
    assert answer.get_json() == {'accepted_through': 30}
    other = post(bench, body([report(1)], boot='aaaaaaaa'), address='198.51.100.2')
    assert other.get_json() == {'accepted_through': 1}
    assert len(lines(bench)) == 31


def test_unverified_requests_past_60_a_minute_from_one_address_are_429(bench):
    for n in range(1, 61):
        assert post(bench, body([report(n)], boot=f'{n:08x}')).status_code == 200
    assert post(bench, body([report(1)], boot='ffffffff')).status_code == 429
    assert post(bench, body([report(1)]), address='198.51.100.9').status_code == 200


def test_the_whole_relay_keeps_at_most_300_unverified_reports_a_minute(bench):
    kept = 0
    for address in range(11):
        answer = post(bench, body([report(n) for n in range(1, 31)]),
                      address=f'198.51.100.{address}')
        kept += answer.get_json()['accepted_through']
    assert kept == 300 and len(lines(bench)) == 300
    assert post(bench, body([report(1)]), address='198.51.100.99').get_json() == \
        {'accepted_through': 0}
    # A paired connector is not touched.
    assert post(bench, body([report(1)]), token=bench.token).get_json() == \
        {'accepted_through': 1}


def test_a_report_the_full_relay_refuses_is_not_counted_against_its_address():
    """The address's minute is given back when the whole relay's refuses the report: an
    address that waited for the relay is not then refused for reports it never had kept."""
    settings = RelaySettings(telemetry_unverified_reports_per_minute=3,
                             telemetry_relay_unverified_reports_per_minute=2)
    bench = Bench(settings=settings).paired()
    assert post(bench, body([report(1)], boot='aaaaaaaa'),
                address='198.51.100.1').get_json() == {'accepted_through': 1}
    bench.clock.advance(30)                        # the whole relay's minute opened at 0
    assert post(bench, body([report(1)]), address='198.51.100.2').get_json() == \
        {'accepted_through': 1}
    for _ in range(3):                             # the whole relay is full
        assert post(bench, body([report(2)]), address='198.51.100.2').get_json() == \
            {'accepted_through': 1}
    bench.clock.advance(30)                        # its minute is out; the address's is not
    assert post(bench, body([report(2), report(3)]),
                address='198.51.100.2').get_json() == {'accepted_through': 3}


def test_the_10001st_unverified_report_of_a_day_is_dropped_with_its_one_line():
    settings = RelaySettings(telemetry_unverified_reports_per_minute=10_000,
                             telemetry_relay_unverified_reports_per_minute=100_000,
                             telemetry_unverified_requests_per_minute=10_000)
    bench = Bench(settings=settings).paired()
    for address in range(10):
        for start in range(0, 1000, 50):
            answer = post(bench, body([report(start + k) for k in range(1, 51)]),
                          address=f'198.51.100.{address}')
            assert answer.status_code == 200
    assert len(lines(bench)) == 10_000
    answer = post(bench, body([report(1)]), address='192.0.2.1')
    assert answer.get_json() == {'accepted_through': 1}
    assert len(lines(bench)) == 10_000
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    [day] = bench.log.events('telemetry_day_full')
    assert day['connector'] is None and day['scope'] == 'relay' and day['count'] == 1


def test_one_address_past_1000_unverified_reports_a_day_is_dropped():
    settings = RelaySettings(telemetry_unverified_reports_per_minute=10_000,
                             telemetry_unverified_requests_per_minute=10_000,
                             telemetry_relay_unverified_reports_per_minute=100_000)
    bench = Bench(settings=settings).paired()
    for start in range(0, 1000, 50):
        post(bench, body([report(start + k) for k in range(1, 51)]))
    assert len(lines(bench)) == 1000
    post(bench, body([report(1001)]))
    assert len(lines(bench)) == 1000
    post(bench, body([report(1)]), address='192.0.2.1')
    assert len(lines(bench)) == 1001


# -- repeats and the memory of keys -----------------------------------------------------------

def test_a_repeated_request_is_written_once(bench):
    sent = body([report(1), report(2)])
    assert post(bench, sent, token=bench.token).get_json() == {'accepted_through': 2}
    assert post(bench, sent, token=bench.token).get_json() == {'accepted_through': 2}
    assert len(lines(bench)) == 2
    assert post(bench, sent).get_json() == {'accepted_through': 2}
    assert post(bench, sent).get_json() == {'accepted_through': 2}
    assert len(lines(bench)) == 4


def test_an_unverified_request_claiming_a_verified_connector_changes_nothing_it_takes(bench):
    post(bench, body([report(n) for n in range(1, 18)]), token=bench.token)
    claimed = post(bench, body([report(10_000)]))
    assert claimed.get_json() == {'accepted_through': 10_000}
    assert lines(bench)[-1][1]['verified'] is False
    answer = post(bench, body([report(18), report(19)]), token=bench.token)
    assert answer.get_json() == {'accepted_through': 19}
    assert [f['n'] for _, f in lines(bench)[-2:]] == [18, 19]
    assert all(f['verified'] for _, f in lines(bench)[-2:])


def test_2001_unverified_boots_keep_2000_keys_and_an_hour_forgets_one():
    settings = RelaySettings(telemetry_unverified_requests_per_minute=10_000,
                             telemetry_unverified_reports_per_minute=10_000,
                             telemetry_relay_unverified_reports_per_minute=100_000,
                             telemetry_unverified_reports_per_day=100_000,
                             telemetry_relay_unverified_reports_per_day=100_000)
    bench = Bench(settings=settings).paired()
    intake = bench.relay.telemetry
    for index in range(2001):
        post(bench, body([report(1)], boot=f'{index:08x}'))
    assert intake.unverified_keys() == 2000
    # The first was forgotten: its resend is written again, unverified like the first.
    post(bench, body([report(1)], boot=f'{0:08x}'))
    assert len(lines(bench)) == 2002
    # The latest is remembered: its resend is not.
    post(bench, body([report(1)], boot=f'{2000:08x}'))
    assert len(lines(bench)) == 2002
    bench.clock.advance(3600)
    post(bench, body([report(1)], boot='feedface'))
    assert intake.unverified_keys() == 1
    post(bench, body([report(1)], boot=f'{2000:08x}'))
    assert len(lines(bench)) == 2004


def test_a_verified_connectors_new_boot_leaves_one_key_for_it(bench):
    post(bench, body([report(1), report(2)]), token=bench.token)
    post(bench, body([report(1)], boot='00000002'), token=bench.token)
    assert len(bench.relay.telemetry._verified) == 1
    assert [f['boot'] for _, f in lines(bench)] == ['b71c0e2a', 'b71c0e2a', '00000002']


def test_every_answer_writes_its_request_line_with_the_connector_and_its_code(bench):
    post(bench, body([report(1)]), token=bench.token)
    post(bench, body([report(1)], boot='00000009'))
    requests = [f for f in bench.log.events('connector_request') if f['route'] == 'telemetry']
    assert [(r['status'], r.get('connector'), r.get('group'), r['code_of'], r['build_time'],
             r['accepted_through']) for r in requests] == [
        (200, CONNECTOR, GROUP, CODE_OF, BUILD_TIME, 1),
        (200, CONNECTOR, None, CODE_OF, BUILD_TIME, 1)]


# -- printer messages (contracts/connector-relay.md, the telemetry route) ---------------------

STATUS = {'print': {'command': 'push_status', 'gcode_state': 'RUNNING', 'mc_percent': 3}}


def entry_size(entry):
    """An entry's bytes as the relay measures it: its compact JSON in UTF-8."""
    return len(json.dumps(entry, separators=(',', ':'), ensure_ascii=False).encode())


def pm(seq, message=None, *, raw=None, at='2026-11-28T18:12:41.204Z'):
    entry = {'seq': seq, 'at': at, 'bytes': 0}
    if raw is not None:
        entry['raw_base64'] = raw
    else:
        entry['message'] = STATUS if message is None else message
    return entry


def with_messages(reports, messages, **head):
    sent = body(reports, **head)
    sent['printer_messages'] = messages
    return sent


def printer_lines(bench):
    return [fields for event, fields in lines(bench) if event == 'printer_message']


def test_a_printer_message_is_written_as_the_contracts_example_line(bench):
    example = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', '..',
                                          'contracts', 'examples',
                                          'relay-caller', 'log-line-printer-message.json'),
                             encoding='utf-8'))
    sent = example['fields']
    entry = {'seq': sent['seq'], 'at': sent['connector_time'], 'bytes': sent['bytes'],
             'unchanged_left_out': sent['unchanged_left_out'], 'message': sent['message']}
    answer = post(bench, with_messages([], [entry], boot=sent['boot']), token=bench.token)
    assert answer.status_code == 200
    assert answer.get_json() == {'accepted_through': 0,
                                 'printer_messages_through': sent['seq']}
    [line] = printer_lines(bench)
    expected = dict(sent, connector=CONNECTOR, group=GROUP)
    assert list(line.items()) == list(expected.items())
    after = sent['seq'] + 1
    raw = post(bench, with_messages([], [pm(after, raw='ABP/cHVzaF9zdGF0dXM/') | {
        'access_code_found': True}], boot=sent['boot']), token=bench.token)
    assert raw.get_json()['printer_messages_through'] == after
    line = printer_lines(bench)[-1]
    assert line['raw_base64'] == 'ABP/cHVzaF9zdGF0dXM/' and 'message' not in line
    assert line['access_code_found'] is True


def test_a_printer_message_of_262144_bytes_is_taken_whole_and_one_byte_more_is_refused(bench):
    entry = pm(1, {'d': ''})
    entry['message']['d'] = 'x' * (tm.MAX_PRINTER_MESSAGE_BYTES - entry_size(entry))
    assert entry_size(entry) == tm.MAX_PRINTER_MESSAGE_BYTES == 262_144
    answer = post(bench, with_messages([], [entry]), token=bench.token)
    assert answer.status_code == 200
    assert printer_lines(bench)[0]['message'] == entry['message']
    over = pm(2, {'d': entry['message']['d'] + 'x'})
    answer = post(bench, with_messages([], [over]), token=bench.token)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'printer message 2 is over 262144 bytes'}
    assert len(printer_lines(bench)) == 1


def test_a_printer_message_is_not_cleaned(bench):
    message = {'print': {'print_error': '0500-8061', 'note': 'y' * 400}}
    assert tm.PAIRING_CODE_RE.search(message['print']['print_error'])
    post(bench, with_messages([], [pm(1, message)]), token=bench.token)
    [line] = printer_lines(bench)
    assert line['message'] == message


def test_the_count_left_out_is_written_only_as_a_whole_number_from_1(bench):
    given = [7, 3.0, 0, -2, 1.5, True, '9', None, [1], 10 ** 13, 10 ** 12]
    entries = [pm(n + 1) | {'unchanged_left_out': value} for n, value in enumerate(given)]
    answer = post(bench, with_messages([], entries), token=bench.token)
    assert answer.get_json()['printer_messages_through'] == len(given)
    written = [line.get('unchanged_left_out') for line in printer_lines(bench)]
    assert written == [7, 3, None, None, None, None, None, None, None, None, 10 ** 12]


def test_printer_messages_count_toward_no_limit_in_a_minute(bench):
    seq = 0
    for _ in range(12):
        batch = [pm(seq + k) for k in range(1, 51)]
        seq += 50
        answer = post(bench, with_messages([], batch), token=bench.token)
        assert answer.get_json()['printer_messages_through'] == seq
    assert len(printer_lines(bench)) == 600


def test_a_rate_limited_telemetry_report_holds_back_no_printer_message_and_is_taken_later(bench):
    post(bench, body([report(n) for n in range(1, 51)]), token=bench.token)
    post(bench, body([report(n) for n in range(51, 61)]), token=bench.token)
    answer = post(bench, with_messages([report(61)], [pm(1), pm(2), pm(3)]), token=bench.token)
    assert answer.get_json() == {'accepted_through': 60, 'printer_messages_through': 3}
    assert len(printer_lines(bench)) == 3
    bench.clock.advance(60)
    answer = post(bench, with_messages([report(61)], []), token=bench.token)
    assert answer.get_json() == {'accepted_through': 61, 'printer_messages_through': 3}
    assert [f['n'] for e, f in lines(bench) if e == 'computer_slept'].count(61) == 1


def test_a_request_sent_again_after_a_lost_answer_writes_each_printer_message_once(bench):
    sent = with_messages([report(1)], [pm(1), pm(2)])
    first = post(bench, sent, token=bench.token).get_json()
    assert post(bench, sent, token=bench.token).get_json() == first
    assert first == {'accepted_through': 1, 'printer_messages_through': 2}
    assert [f['seq'] for f in printer_lines(bench)] == [1, 2]


def test_seq_is_kept_apart_for_each_boot(bench):
    post(bench, with_messages([], [pm(1), pm(2)]), token=bench.token)
    answer = post(bench, with_messages([], [pm(1)], boot='00000002'), token=bench.token)
    assert answer.get_json()['printer_messages_through'] == 1
    assert [(f['boot'], f['seq']) for f in printer_lines(bench)] == [
        ('b71c0e2a', 1), ('b71c0e2a', 2), ('00000002', 1)]


@pytest.mark.parametrize('seqs', [[2, 1], [1, 1], [0], [True], ['1'], [10 ** 13]])
def test_printer_messages_not_in_rising_seq_are_a_400(bench, seqs):
    answer = post(bench, with_messages([], [pm(seq) for seq in seqs]), token=bench.token)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'the printer messages are not in rising seq from 1'}
    assert lines(bench) == []


def test_a_request_with_only_printer_messages_is_taken(bench):
    answer = post(bench, with_messages([], [pm(1)]), token=bench.token)
    assert answer.status_code == 200 and len(printer_lines(bench)) == 1
    empty = post(bench, with_messages([], []), token=bench.token)
    assert empty.status_code == 400
    assert empty.get_json() == {'error': 'reports is not a list of 1 to 50 reports'}


def test_the_days_ceiling_drops_printer_messages_past_it_and_writes_one_line():
    size = entry_size(pm(1))
    settings = RelaySettings(telemetry_printer_message_day_bytes=2 * size)
    bench = Bench(settings=settings).paired()
    answer = post(bench, with_messages([], [pm(1), pm(2), pm(3), pm(4)]), token=bench.token)
    assert answer.get_json()['printer_messages_through'] == 4
    answer = post(bench, with_messages([], [pm(5)]), token=bench.token)
    assert answer.get_json()['printer_messages_through'] == 5
    assert [f['seq'] for f in printer_lines(bench)] == [1, 2]
    assert bench.log.events('telemetry_day_full') == []
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    [day] = bench.log.events('telemetry_day_full')
    assert (day['connector'], day['scope'], day['count']) == (
        CONNECTOR, 'printer_messages', 3)
    post(bench, with_messages([], [pm(6)]), token=bench.token)
    assert [f['seq'] for f in printer_lines(bench)] == [1, 2, 6]
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    assert len(bench.log.events('telemetry_day_full')) == 1


def test_printer_messages_past_80_percent_of_the_days_bytes_write_one_line_a_day():
    """`printer_messages_near_ceiling` (relay-caller.md, "What the front server's Sentry
    sender reads"): once a UTC day for a connector whose printer messages pass 80 percent of
    the day's bytes, with the day's bytes, the ceiling and the share; none below it."""
    size = entry_size(pm(1))
    settings = RelaySettings(telemetry_printer_message_day_bytes=10 * size)
    bench = Bench(settings=settings).paired()
    post(bench, with_messages([], [pm(seq) for seq in range(1, 9)]), token=bench.token)
    assert bench.log.events('printer_messages_near_ceiling') == []        # 80 percent: not past
    post(bench, with_messages([], [pm(9)]), token=bench.token)
    [near] = bench.log.events('printer_messages_near_ceiling')
    assert near == {'connector': CONNECTOR, 'group': GROUP, 'bytes_today': 9 * size,
                    'limit': 10 * size, 'share': 0.9}
    assert [comp for comp, event, _f in bench.log
            if event == 'printer_messages_near_ceiling'] == ['relay']
    post(bench, with_messages([], [pm(10), pm(11)]), token=bench.token)
    assert len(bench.log.events('printer_messages_near_ceiling')) == 1    # once a day
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    # Each of these is one byte larger (a two-digit seq): seven are under 80 percent.
    post(bench, with_messages([], [pm(seq) for seq in range(12, 19)]), token=bench.token)
    assert len(bench.log.events('printer_messages_near_ceiling')) == 1
    post(bench, with_messages([], [pm(19), pm(20)]), token=bench.token)
    assert len(bench.log.events('printer_messages_near_ceiling')) == 2    # the next day's


def test_other_reports_are_kept_after_printer_messages_reach_the_days_ceiling():
    settings = RelaySettings(telemetry_printer_message_day_bytes=1)
    bench = Bench(settings=settings).paired()
    answer = post(bench, with_messages([report(1, 'error')], [pm(1)]), token=bench.token)
    assert answer.get_json() == {'accepted_through': 1, 'printer_messages_through': 1}
    assert [event for event, _ in lines(bench)] == ['error']


def test_a_printer_message_without_a_token_is_dropped(bench):
    answer = post(bench, with_messages([report(1)], [pm(1), pm(2)]))
    assert answer.get_json() == {'accepted_through': 1, 'printer_messages_through': 2}
    assert printer_lines(bench) == [] and len(lines(bench)) == 1


def _padded(sent, size):
    text = json.dumps(sent)
    padded = text[:-1] + ', "pad": "' + 'x' * (size - len(text) - 11) + '"}'
    assert len(padded.encode()) == size
    return padded


def test_a_body_of_1048576_bytes_with_a_token_that_verifies_is_read_and_one_more_is_refused(
        bench):
    padded = _padded(with_messages([report(1)], [pm(1)]), tm.MAX_PROVEN_BODY_BYTES)
    assert tm.MAX_PROVEN_BODY_BYTES == 1_048_576
    answer = post(bench, None, token=bench.token, raw=padded)
    assert answer.status_code == 200 and len(printer_lines(bench)) == 1
    over = padded[:-2] + 'x"}'
    answer = post(bench, None, token=bench.token, raw=over)
    assert answer.status_code == 400 and answer.get_json() == {'error': 'request too large'}


def test_the_reports_part_over_32768_bytes_is_a_400(bench):
    fields = {'doing': 'uploading', 'kind': 'k', 'message': 'm' * 280, 'where': 'w',
              'trace': 't', 'delivery': 'j8f3a2c10'}
    reports = [report(n, 'error', dict(fields)) for n in range(1, 51)]
    reports[0]['fields']['pad'] = 'p' * 20_000
    answer = post(bench, with_messages(reports, [pm(1)]), token=bench.token)
    assert answer.status_code == 400
    assert answer.get_json() == {'error': 'reports are over 32768 bytes'}


class Guarded:
    """A request's stream that fails the test when read past `limit` bytes."""

    def __init__(self, data, limit):
        self._data, self._limit, self.read_bytes = data, limit, 0

    def read(self, size=-1):
        size = len(self._data) - self.read_bytes if size is None or size < 0 else size
        assert self.read_bytes + size <= self._limit, 'read past the limit'
        piece = self._data[self.read_bytes:self.read_bytes + size]
        self.read_bytes += len(piece)
        return piece

    def readinto(self, buffer):
        piece = self.read(len(buffer))
        buffer[:len(piece)] = piece
        return len(piece)

    def readline(self, size=-1):
        return self.read(size)


@pytest.mark.parametrize('authorization', [None, 'Bearer forged'])
def test_a_body_over_32768_bytes_without_a_token_that_verifies_is_refused_unread(
        bench, authorization):
    data = _padded(with_messages([report(1)], [pm(1)]), tm.MAX_BODY_BYTES + 1).encode()
    headers = dict(AGENT, **({'Authorization': authorization} if authorization else {}))
    stated = Guarded(data, 0)
    answer = bench.client.post('/printer/connector/telemetry', headers=headers,
                               content_type='application/json',
                               environ_overrides={'wsgi.input': stated,
                                                  'CONTENT_LENGTH': str(len(data))})
    assert answer.status_code == 400 and answer.get_json() == {'error': 'request too large'}
    assert stated.read_bytes == 0
    unstated = Guarded(data + b' ' * 100_000, tm.MAX_BODY_BYTES + 1)
    environ = {'wsgi.input': unstated, 'wsgi.input_terminated': True}
    answer = bench.client.post('/printer/connector/telemetry', headers=headers,
                               content_type='application/json', environ_overrides=environ)
    assert answer.status_code == 400 and answer.get_json() == {'error': 'request too large'}
    assert lines(bench) == []


@pytest.mark.parametrize('entry, error', [
    (pm(1, [1, 2]), 'printer message 1 is not an object with a message or raw_base64'),
    (pm(1, 'text'), 'printer message 1 is not an object with a message or raw_base64'),
    ({'seq': 1, 'at': 'x', 'bytes': 1}, 'printer message 1 is not an object with a message '
                                        'or raw_base64'),
    (dict(pm(1), raw_base64='AA=='), 'printer message 1 is not an object with a message '
                                     'or raw_base64'),
    (pm(1, raw=7), 'printer message 1 is not an object with a message or raw_base64'),
    (dict(pm(1), bytes=-1), 'printer message 1 has no bytes'),
    (dict(pm(1), bytes='9'), 'printer message 1 has no bytes'),
])
def test_a_message_that_is_not_an_object_is_a_400(bench, entry, error):
    answer = post(bench, with_messages([], [entry]), token=bench.token)
    assert answer.status_code == 400 and answer.get_json() == {'error': error}
    answer = post(bench, with_messages([report(1)], 'not a list'), token=bench.token)
    assert answer.get_json() == {'error': 'printer_messages is not a list'}


def test_with_the_setting_off_a_printer_message_sent_anyway_is_dropped():
    bench = Bench(settings=RelaySettings(printer_messages=False)).paired()
    answer = post(bench, with_messages([], [pm(1), pm(2), pm(3)]), token=bench.token)
    assert answer.get_json()['printer_messages_through'] == 3
    assert printer_lines(bench) == []
    [refused] = bench.log.events('printer_messages_refused')
    assert refused == {'connector': CONNECTOR, 'count': 3}
    post(bench, with_messages([], [pm(4), pm(5)]), token=bench.token)
    assert len(bench.log.events('printer_messages_refused')) == 1
    bench.clock.advance(60)
    bench.relay.tick()
    assert [r['count'] for r in bench.log.events('printer_messages_refused')] == [3, 2]


def test_a_request_without_printer_messages_is_answered_as_today(bench):
    assert post(bench, body([report(1)]), token=bench.token).get_json() == \
        {'accepted_through': 1}
