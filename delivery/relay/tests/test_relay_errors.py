"""The error reports: one test per failure kind, each producing the failure on purpose
through the contract's Relay (its calls and its connector routes, on the fakes of
service_fakes) or, for the engine's own refusal texts, through the engine, then checking
the report a caller receives.

The shape is checked against contracts/error-report.md: the required fields and their types,
complete sentences, and no download token in any field."""

import pytest

from penguin_delivery_relay import errors, printer_reading
from penguin_delivery_relay.relay import PrinterRelay

from relay_fakes import FakeClock
from service_fakes import ALEX, IDLE, Bench, running, sliced_file

REQUIRED = {'code': str, 'message': str, 'remedy': str, 'retryable': bool, 'detail': str}
OPTIONAL = {'where': dict, 'action': str}


def assert_contract_shape(report):
    for field, kind in REQUIRED.items():
        assert isinstance(report[field], kind), field
    assert set(report) <= set(REQUIRED) | set(OPTIONAL), report
    for field, kind in OPTIONAL.items():
        if field in report:
            assert isinstance(report[field], kind), field
    assert report['code'].startswith('delivery.')
    for sentence in (report['message'], report['remedy']):
        assert sentence[0].isupper() and sentence.endswith('.'), sentence
        assert 'delivery.' not in sentence
    assert set(report.get('where', {})) <= {'part', 'instance', 'height_mm', 'stage'}


def online(snapshot=IDLE):
    """A relay whose group is paired and whose connector has just synced `snapshot`."""
    bench = Bench().paired()
    assert bench.sync(snapshot).status_code == 200
    return bench


def refused_send(bench):
    """A send of a slice no other send of the test used, so it is never a repeat."""
    sliced = sliced_file('6f3c9d20')
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert answer.status == 409, answer
    return answer.body


def ended_report(bench, job):
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['state'] == 'failed', report
    return report['error']


def failed_by_text(reason):
    """A delivery job collected, then acknowledged as failed with the text `reason` and no
    code, as a connector older than this version does."""
    bench = online()
    job = bench.collected()
    assert bench.ack(job, ok=False, error=reason).status_code == 200
    return ended_report(bench, job)


# --- refused sends ------------------------------------------------------------------------

def test_not_paired():
    bench = Bench()
    report = refused_send(bench)
    assert report['code'] == 'delivery.not_paired'
    assert report['retryable'] is False
    assert_contract_shape(report)


def test_connector_never_reported():
    bench = Bench()
    assert bench.offer().status_code == 404
    assert bench.relay.pair(ALEX, 'B6MQDN77').status == 201      # no token collected yet
    report = refused_send(bench)
    assert report['code'] == 'delivery.connector_never_reported'
    assert report['retryable'] is True
    assert_contract_shape(report)


def test_no_printer_status_from_the_engines_refusal():
    """A record with no snapshot: the engine's text, read as its code. The Relay itself
    refuses sooner (`delivery.connector_never_reported`) whenever the connector has not synced."""
    engine = PrinterRelay(clock=FakeClock())
    engine.note_connector('7K3MQ9XW')
    ok, reason, _job = engine.claim_job('7K3MQ9XW', job_id='j8f3a2c1',
                                        download_path='/printer/download/t', filename='f',
                                        group_number=None)
    assert not ok
    report = errors.error_report(reason)
    assert report['code'] == 'delivery.no_printer_status'
    assert_contract_shape(report)


def test_connector_silent_names_the_minutes():
    """The relay hears the connector, not the printer: the message says which went quiet."""
    bench = online()
    bench.clock.advance(7 * 60)
    report = refused_send(bench)
    assert report['code'] == 'delivery.connector_silent'
    assert report['message'] == ('The computer the printer connector runs on was last heard '
                                 'from 7 minutes ago.')
    assert_contract_shape(report)


def test_printer_busy():
    bench = online(running('other-jdeadbeef.gcode.3mf', 42))
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_busy'
    assert report['message'] == 'The printer is busy printing a file, 42 percent done.'
    assert report['detail'] == 'Printer busy at 42 percent'
    assert_contract_shape(report)


def test_printer_busy_with_a_print_sent_from_here_names_it():
    bench = online()
    job = bench.printing()
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_busy'
    assert report['message'] == ('The printer is busy printing '
                                 'Gusset_Plate-20261128-1205.gcode.3mf, 38 percent done.')
    assert job not in str(report)


NAME = 'Secret_Plans_of_Someone'


@pytest.mark.parametrize('snapshot, code, fields', [
    (dict(running(f'{NAME}.gcode.3mf', 42)), None, None),
    (dict(running(f'{NAME}-jdeadbeef.gcode.3mf', 42), state='paused'), None, None),
    (IDLE, 'delivery.printer_busy_at_start', {'name': NAME, 'percent': 42}),
    (IDLE, 'delivery.start_other_file', {'name': NAME}),
])
def test_the_printers_own_name_for_a_print_reaches_no_sentence(snapshot, code, fields):
    """The name a printer gives a print it was not sent from PenguinSlicer is never in a
    sentence a user reads: neither in a refused send nor in a delivery job ended for it."""
    bench = online(snapshot)
    if code is None:
        report = refused_send(bench)
    else:
        job = bench.collected()
        assert bench.ack(job, ok=False, error=f'busy with {NAME}', code=code,
                         fields=fields).status_code == 200
        report = ended_report(bench, job)
    assert NAME not in report['message'] and NAME not in report['remedy'], report
    assert_contract_shape(report)


def test_printer_paused():
    bench = online(dict(IDLE, state='paused', file='other.gcode.3mf'))
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_paused'
    assert_contract_shape(report)


def test_printer_unreachable():
    bench = online(dict(IDLE, state='unreachable'))
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_unreachable'
    assert_contract_shape(report)


def test_busy_without_a_percent_never_says_none():
    bench = online(dict(running('other-jdeadbeef.gcode.3mf'), percent=None))
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_busy'
    assert report['message'] == 'The printer is busy printing a file.'
    assert_contract_shape(report)


def test_printer_state_unrecognised_keeps_the_raw_value_in_the_detail():
    """Round 3, defect 1: a main state the connector does not know refuses the send with its
    own report, true whatever the printer is doing, retryable."""
    bench = online(dict(IDLE, state='unrecognised', unrecognised="gcode_state 'SLICING'"))
    report = refused_send(bench)
    assert report['code'] == 'delivery.printer_state_unrecognised'
    assert report['message'] == ('The printer reported something this version of '
                                 'PenguinSlicer does not know, so it cannot tell whether the '
                                 'printer is free.')
    assert report['remedy'] == 'Check the printer, then try again in a moment.'
    assert report['retryable'] is True
    assert report['detail'] == "Printer state not recognised: gcode_state 'SLICING'"
    assert_contract_shape(report)


def test_a_printer_in_its_failed_state_takes_a_send():
    """Round 3, defect 4: the printer's last print ended badly; it is free."""
    bench = online(dict(IDLE, state='error', error='PRINT_ERROR_0300400C'))
    assert bench.send()


def test_no_message_ever_shows_a_missing_figure():
    """Round 3, defect 1: every sentence, with none of its figures known, reads whole."""
    for code in errors.CODES:
        for fields in ({}, {'name': None, 'percent': None, 'minutes': None, 'seconds': None},
                       {'percent': 'None', 'name': 'unknown'}):
            message = errors.report_for_code(code, **fields)['message']
            for missing in ('None', 'unknown', '{', '}', '[', ']', '  ', ' ,', ' .'):
                assert missing not in message, (code, fields, message)
    assert errors.error_report('Printer busy, printing x at 3 percent')['message'] == \
        'The printer is busy printing x, 3 percent done.'


def test_job_in_flight():
    bench = online()
    bench.send()
    report = refused_send(bench)
    assert report['code'] == 'delivery.job_in_flight'
    assert_contract_shape(report)


# --- delivery jobs that ended without a print ----------------------------------------------

def test_job_not_picked_up():
    bench = online()
    job = bench.send()
    bench.clock.advance(3 * 60 + 1)
    bench.relay.tick()
    report = ended_report(bench, job)
    assert report['code'] == 'delivery.job_not_picked_up'
    assert report['where'] == {'stage': 'waiting_for_connector'}
    assert_contract_shape(report)


def test_job_not_confirmed_is_retryable_because_the_gate_was_never_passed():
    """Only a job whose start was never granted ends on the deadline, and its gate is shut
    from then on, so the part cannot be printing: sending again is safe."""
    bench = online()
    job = bench.collected()
    bench.clock.advance(15 * 60 + 1)
    bench.relay.tick()
    report = ended_report(bench, job)
    assert report['code'] == 'delivery.job_not_confirmed'
    assert report['retryable'] is True
    assert 'unknown' not in report['message']
    assert_contract_shape(report)


def test_start_refused():
    report = failed_by_text('the printer refused the print start command')
    assert report['code'] == 'delivery.start_refused'
    assert_contract_shape(report)


def test_start_timeout():
    report = failed_by_text('the printer did not start the file within 60s')
    assert report['code'] == 'delivery.start_timeout'
    assert report['message'] == 'The printer did not show the print as started within 60 seconds.'
    assert report['retryable'] is False
    assert_contract_shape(report)


def test_printer_error_at_start():
    report = failed_by_text('printer error: HMS_0300_0100_0001_0004')
    assert report['code'] == 'delivery.printer_error_at_start'
    assert_contract_shape(report)


@pytest.mark.parametrize('reason', [
    'download answered 404',
    'GET /printer/download/<token> failed: timed out',
    "OSError('connection refused')",
    None,
])
def test_job_failed_for_any_other_reason(reason):
    report = failed_by_text(reason)
    assert report['code'] == 'delivery.job_failed'
    assert report['detail'] == (reason or '')
    assert_contract_shape(report)


@pytest.mark.parametrize('code', ['X' * 1000, 'HMS_' + '0' * 5000, 'PRINT_ERROR_' + 'F' * 400,
                                  'GET /printer/download/s3cr3t-t0ken', 'Bearer s3cr3t-t0ken'])
def test_a_previous_connectors_error_text_reaches_a_user_only_as_a_code(code):
    """No text of the connector's is a user's to read: an error text in neither known form
    gives no fault at all, so nothing of it (a token included) reaches a page."""
    assert printer_reading.fault_from_text(code) is None


# --- the adapter itself -------------------------------------------------------------------

def test_a_download_token_never_reaches_any_field():
    report = errors.error_report('GET /printer/download/s3cr3t-t0ken failed: reset')
    assert 's3cr3t' not in str(report)
    assert report['detail'] == 'GET /printer/download/<token> failed: reset'


def test_every_rule_is_reachable_and_produces_the_contract_shape():
    """Each rule's own example text must land on that rule, not on an earlier one."""
    examples = {
        'delivery.not_paired': 'No printer paired',
        'delivery.connector_never_reported': ("The connector's computer has not "
                                           'reported since the service started; check '
                                           'the setup guide.'),
        'delivery.no_printer_status': 'No printer reporting yet; try again in a moment.',
        'delivery.connector_silent': 'Printer offline, last seen 0 min ago',
        'delivery.printer_busy': 'Printer busy, printing a file',
        'delivery.printer_paused': 'Paused, a file',
        'delivery.printer_unreachable': "Printer unreachable from the connector's computer",
        'delivery.printer_state_unrecognised': "Printer state not recognised: state 'x'",
        'delivery.job_in_flight': 'A job is already on its way to the printer',
        'delivery.job_not_picked_up': 'printer did not pick up the job',
        'delivery.job_not_confirmed': 'printer did not confirm the job',
        'delivery.start_refused': 'the printer refused the print start command',
        'delivery.start_timeout': 'the printer did not start the file within 60s',
        'delivery.printer_error_at_start': 'printer error: unknown',
    }
    assert set(examples) == {code for code, _pattern in errors.RULES}
    for code, text in examples.items():
        report = errors.error_report(text)
        assert report['code'] == code, text
        assert_contract_shape(report)


@pytest.mark.parametrize('value, text', [
    (None, None), ('', None), (0, None), ([], None), ({}, None), (False, None),
    ('download answered 404', 'download answered 404'),
    (503, '503'), (True, 'true'), (['a', 1], '["a", 1]'), ({'b': 2, 'a': 1}, '{"a": 1, "b": 2}'),
    ('GET /printer/download/s3cr3t failed', 'GET /printer/download/<token> failed'),
    ({'url': '/printer/download/s3cr3t'}, '{"url": "/printer/download/<token>"}'),
])
def test_an_acknowledgement_reason_becomes_one_string_without_a_token(value, text):
    assert errors.reason_text(value) == text


@pytest.mark.parametrize('value', [503, ['a'], {'a': 1}, None])
def test_error_report_accepts_a_reason_that_is_not_a_string(value):
    report = errors.error_report(value)
    assert report['code'] == 'delivery.job_failed'
    assert report['detail'] == (errors.reason_text(value) or '')
    assert_contract_shape(report)


def test_an_exception_becomes_one_line_naming_its_class_without_a_token():
    assert errors.exception_text(OSError('first\nsecond')) == 'OSError: first'
    assert errors.exception_text(KeyError()) == 'KeyError'
    assert errors.exception_text(ValueError('/printer/download/s3cr3t')) == \
        'ValueError: /printer/download/<token>'
    assert len(errors.exception_text(ValueError('x' * 500))) == 200


def test_every_text_rule_names_a_known_code_and_each_code_one_rule_at_most():
    codes = [code for code, _pattern in errors.RULES]
    assert len(codes) == len(set(codes))
    assert set(codes) | {errors.FALLBACK} <= set(errors.CODES)


def test_every_code_builds_a_report_of_the_contract_shape():
    for code in errors.CODES:
        assert_contract_shape(errors.report_for_code(code, detail='x'))


def test_an_unknown_code_is_reported_truthfully_with_the_code_kept_in_detail():
    report = errors.report_for_code('delivery.from_a_newer_connector', detail='evidence')
    assert report['code'] == 'delivery.job_failed'
    assert report['detail'] == "code 'delivery.from_a_newer_connector' from the connector; evidence"
    assert_contract_shape(report)


def test_the_guide_lists_exactly_the_codes_printer_delivery_can_report():
    import os
    import re
    guide = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'README-details.md')
    with open(guide, encoding='utf-8') as fh:
        listed = set(re.findall(r'^\| `(delivery\.[a-z_]+)` \|', fh.read(), re.MULTILINE))
    assert listed == set(errors.CODES)


# The connector's failure codes, built from the `fields` its acknowledgement carries (defect 3):
# each sentence in full, with no "unknown" where a figure belongs.
CONNECTOR_SENTENCES = [
    ('delivery.start_timeout', {'seconds': 60},
     'The printer did not show the print as started within 60 seconds.'),
    ('delivery.printer_unreachable_at_start', {'minutes': 10},
     'The computer the printer connector runs on could not reach the printer for 10 '
     'minutes.'),
    # The name the printer gives a print it was not sent from here is not shown (T9.4).
    ('delivery.printer_busy_at_start', {'name': 'bracket.gcode.3mf', 'percent': 42},
     'The printer was busy with another print, 42 percent done, when this one arrived.'),
    ('delivery.start_other_file', {'name': 'someone_elses_part'},
     'The printer started a different file instead of this print.'),
    ('delivery.printer_error_at_start', {'error': 'PRINT_ERROR_07008011'},
     'The printer showed an error when the print was sent.'),
]


@pytest.mark.parametrize('code, fields, sentence', CONNECTOR_SENTENCES)
def test_a_connector_failure_reads_with_its_figures(code, fields, sentence):
    report = errors.error_report('whatever the connector said', code=code, fields=fields)
    assert report['code'] == code
    assert report['message'] == sentence
    assert 'unknown' not in report['message']


@pytest.mark.parametrize('code, fields, sentence', CONNECTOR_SENTENCES)
def test_the_figures_reach_the_report_through_the_ack_route(code, fields, sentence):
    bench = online()
    job = bench.collected()
    assert bench.ack(job, ok=False, error='x', code=code, fields=fields).status_code == 200
    assert ended_report(bench, job)['message'] == sentence


def test_only_known_short_plain_fields_are_kept():
    kept = errors.connector_fields({'name': 'n' * 500, 'percent': 5, 'seconds': True,
                                 'minutes': [1], 'error': '', 'junk': 'x',
                                 'detail': 'not a field'})
    assert kept == {'name': 'n' * errors.MAX_FIELD_CHARS, 'percent': 5}
    assert errors.connector_fields(['not', 'a', 'dict']) == {}


def test_a_detail_that_is_not_text_is_kept_as_its_json_and_cut():
    report = errors.report_for_code('delivery.upload_failed', detail={'lines': ['x'] * 5000})
    assert report['detail'].startswith('{"lines": ["x"')
    assert len(report['detail']) <= errors.MAX_DETAIL_CHARS
