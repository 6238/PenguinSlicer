"""The final review's findings on the relay, each a test that fails for the finding's reason:

- a download address in the lines of a body too large and of an exception;
- a token that is the same text for good and works again when its connector is paired again;
- a sync with a number that is not finite, answered 500 from inside the engine;
- control and direction characters of the connector's snapshot reaching a user;
- a page's id written uncut into the log;
- after a restart, the relay's round reaching only the groups some request has read, and a
  token collected past its fifteen minutes;
- typings of a wrong code in flight together passing the limit.

The contract's Relay on the fakes of service_fakes."""

import json

import pytest

from penguin_delivery_relay import RelaySettings, UnknownDelivery
from penguin_delivery_relay import errors

from service_fakes import ALEX, CODE, CONNECTOR, GROUP, Bench, running, sliced_file


@pytest.fixture
def bench():
    return Bench(settings=RelaySettings())


def every_line_text(bench):
    return json.dumps([fields for _c, _e, fields in bench.log])


# -- the download address in the log -------------------------------------------------------

def test_a_too_large_body_on_a_download_address_writes_no_download_address(bench):
    bench.paired()
    job = bench.collected()
    path = bench.sync().get_json()['job']['download_path']
    secret = path.rsplit('/', 1)[1]
    answer = bench.client.get(path, data=b'x' * 70000)
    assert answer.status_code == 413
    [line] = bench.log.events('connector_request')[-1:]
    assert line['route'] == 'too_large'
    assert secret not in every_line_text(bench) and job
    assert line['path'].startswith('/printer/download/')    # the route is still readable


def test_an_exception_on_a_download_address_writes_no_download_address(bench, monkeypatch):
    bench.paired()
    bench.collected()
    path = bench.sync().get_json()['job']['download_path']
    secret = path.rsplit('/', 1)[1]

    def broken(*args, **kwargs):
        raise KeyError('a fault inside the fetch')

    monkeypatch.setattr(bench.relay, 'find_download', broken)
    assert bench.fetch(path).status_code == 500
    [line] = bench.log.events('connector_request_failed')
    assert secret not in every_line_text(bench)
    assert line['path'].startswith('/printer/download/')


# -- a token for each pairing ----------------------------------------------------------------

def test_a_token_of_an_earlier_pairing_never_works_again(bench):
    bench.paired()
    old = bench.token
    paired_at = bench.connector_record()['paired_at']
    assert bench.relay.remove_connector(ALEX, CONNECTOR, paired_at).body == {'removed': True}
    bench.clock.advance(5)
    assert bench.offer(code='ZZZZ2222').status_code == 404
    assert bench.relay.pair_connector(ALEX, 'ZZZZ2222', 'Shop').status == 201
    assert bench.offer(code='ZZZZ2222').status_code == 200
    new = bench.token
    assert new != old
    refused = bench.sync(token=old)
    assert refused.status_code == 403 and refused.get_json() == {'error': 'unpaired'}
    assert bench.sync(token=new).status_code == 200


def test_a_token_from_before_tokens_named_their_pairing_works_and_is_replaced(bench):
    bench.paired()
    legacy = bench.relay._serializer(bench.keys.current).dumps(
        {'connector': CONNECTOR, 'group': GROUP})
    answer = bench.sync(token=legacy)
    assert answer.status_code == 200
    renewed = answer.get_json()['token']
    assert bench.relay.read_token_and_key(renewed)[3] == bench.paired_record()['paired_at']
    assert bench.log.events('token_reissued')
    assert 'token' not in bench.sync(token=renewed).get_json()


def test_a_connectors_token_in_its_telemetry_text_is_cut_out(bench):
    bench.paired()
    body = {'connector': CONNECTOR, 'boot': 'b71c0e2a', 'version': '1.1.0',
            'platform': {'system': 'Linux', 'release': '6', 'machine': 'x86_64',
                         'python': '3.11'},
            'reports': [{'n': 1, 'event': 'error', 'at': '2026-11-28T18:12:31Z',
                         'fields': {'where': 'syncing', 'kind': 'ValueError',
                                    'message': f'bad answer to {bench.token} here'}}]}
    answer = bench.client.post('/printer/connector/telemetry', json=body,
                               headers=bench.headers())
    assert answer.status_code == 200, answer.get_json()
    lines = [fields for component, _e, fields in bench.log if component == 'connector']
    assert lines and bench.token not in json.dumps(lines)


def test_a_connectors_token_in_its_telemetry_trace_is_cut_out(bench):
    """A trace is kept from its newest end: the cut of a bare token holds there too."""
    bench.paired()
    body = {'connector': CONNECTOR, 'boot': 'b71c0e2a', 'version': '1.1.0',
            'platform': {'system': 'Linux', 'release': '6', 'machine': 'x86_64',
                         'python': '3.11'},
            'reports': [{'n': 1, 'event': 'error', 'at': '2026-11-28T18:12:31Z',
                         'fields': {'where': 'syncing', 'kind': 'ValueError',
                                    'message': 'bad answer',
                                    'trace': f'relay.sync > {bench.token} > relay.f:3'}}]}
    answer = bench.client.post('/printer/connector/telemetry', json=body,
                               headers=bench.headers())
    assert answer.status_code == 200, answer.get_json()
    lines = [fields for component, _e, fields in bench.log if component == 'connector']
    assert lines and bench.token not in json.dumps(lines)
    assert '<token>' in json.dumps(lines)


# -- numbers that are not finite ----------------------------------------------------------

@pytest.mark.parametrize('number', ['Infinity', 'NaN', '1e400', '-Infinity'])
def test_a_sync_whose_progress_has_a_number_that_is_not_finite_is_answered(bench, number):
    bench.paired()
    job = bench.collected()
    body = ('{"printers": [{"printer": "%s", "state": "idle", "job_progress": {"id": "%s", '
            '"stage": "uploading", "bytes_sent": %s, "bytes_total": %s, "fraction": %s, '
            '"waited_s": %s}}]}' % (bench.printer_id, job, number, number, number, number))
    answer = bench.client.post('/printer/connector/sync', data=body,
                               headers=dict(bench.headers(),
                                            **{'Content-Type': 'application/json'}))
    assert answer.status_code == 200
    report = bench.relay.delivery(ALEX, job).body['progress']
    assert report['stage'] == 'uploading'
    assert 'bytes_sent' not in report


# -- the snapshot's texts --------------------------------------------------------------------

TRICK = '<b>x</b>‮\nline\x07​' + 'a' * 500


def test_no_text_of_the_connectors_snapshot_reaches_a_user(bench):
    """The wait's words are the relay's own (PR-9): a connector's labels reach no user."""
    bench.paired()
    snapshot = dict(running('their.gcode.3mf'), state='paused', waiting_label=TRICK,
                    at_the_printer=TRICK, stage_label=TRICK, error=TRICK)
    assert bench.sync(snapshot).status_code == 200
    printer = bench.relay.printer(ALEX).body['printer']
    assert 'waiting_label' not in printer['current']
    assert printer['current']['at_the_printer'] == errors.AT_THE_PRINTER
    assert printer['current']['printer_fault'] is None
    assert '<b>x</b>' not in repr(printer)


def test_the_printers_file_name_in_a_refusal_has_no_control_characters(bench):
    bench.paired()
    assert bench.sync(dict(running('evil‮\nname.gcode.3mf'))).status_code == 200
    sliced = sliced_file()
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert answer.status == 409
    assert '‮' not in answer.body['message'] and '\n' not in answer.body['message']


# -- a print going quiet and coming back -----------------------------------------------------

def test_a_print_going_quiet_and_coming_back_writes_a_line_each_way(bench):
    bench.paired()
    job = bench.printing()
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    bench.clock.advance(41)                    # past the forty seconds with no word
    bench.relay.tick()
    bench.relay.tick()
    [quiet] = bench.log.events('delivery_quiet')
    assert (quiet['delivery'], quiet['group'], quiet['stage']) == (job, GROUP, 'printing')
    assert quiet['stale_age_s'] >= 41 and quiet['user_key'] == ALEX.user_key
    assert bench.sync(running(file, 40)).status_code == 200
    [back] = bench.log.events('delivery_heard_again')
    assert (back['delivery'], back['connector']) == (job, CONNECTOR)
    assert len(bench.log.events('delivery_quiet')) == 1


# -- the page's ids in the log ---------------------------------------------------------------

def test_an_unknown_id_a_page_sent_is_cut_in_the_line(bench):
    bench.paired()
    with pytest.raises(UnknownDelivery):
        bench.relay.subscribe(ALEX, 'j' * 50000, lambda report: None)
    [line] = bench.log.events('delivery_unknown')
    assert len(line['delivery']) == 64


# -- the round after a restart ---------------------------------------------------------------

def test_after_a_restart_the_round_removes_a_record_a_day_old_in_a_group_nobody_opened():
    bench = Bench()
    bench.paired()
    job = bench.printing()
    bench.finish(job)
    assert bench.record(job)['ended'] == 'done'
    after = bench.restarted()
    after.clock.advance(25 * 3600)
    after.relay.tick()
    after.relay.tick()
    assert f'printer/deliveries/{GROUP}/{job}.json' not in after.store.list('printer/')
    assert after.log.events('record_removed')


def test_after_a_restart_the_round_undoes_a_pairing_whose_token_was_never_collected():
    bench = Bench()
    bench.offer()
    assert bench.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    after = bench.restarted()
    after.clock.advance(15 * 60)
    after.relay.tick()
    assert not after.store.list('printer/connectors/')
    assert after.log.events('pairing_undone')


def test_a_round_that_cannot_read_the_store_tries_again_at_the_next():
    bench = Bench()
    bench.paired()
    after = bench.restarted()
    after.store.failing = True
    after.relay.tick()
    assert after.log.events('records_unread')
    after.store.failing = False
    after.relay.tick()
    assert GROUP in after.relay._groups


def test_a_token_is_not_collected_past_its_fifteen_minutes():
    bench = Bench()
    bench.offer()
    assert bench.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    after = bench.restarted()
    after.relay._all_read = True                 # the round has not reached the group yet
    after.clock.advance(15 * 60)
    assert after.offer().status_code == 404
    assert bench.connector_record()['token_collected_at'] is None


# -- wrong codes in flight together ----------------------------------------------------------

def test_typings_in_flight_together_cannot_pass_the_wrong_code_limit():
    """A typing is counted before it is looked at: the store's read inside the call lets
    a second typing in, which must already see the first counted."""
    bench = Bench(settings=RelaySettings(wrong_codes_per_minute=1))
    inner = []
    original = bench.relay._pair_connector

    def nested(asker, code, name):
        if not inner:
            inner.append(None)
            inner[0] = bench.relay.pair_connector(asker, 'YYYY3333', name)
        return original(asker, code, name)

    bench.relay._pair_connector = nested
    first = bench.relay.pair_connector(ALEX, 'ZZZZ2222', 'Shop')
    assert first.status == 404
    assert inner[0].status == 429


def test_a_right_code_is_not_counted_as_a_wrong_one():
    bench = Bench(settings=RelaySettings(wrong_codes_per_minute=1))
    bench.offer()
    assert bench.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    assert bench.relay.pair_connector(ALEX, 'ZZZZ2222', 'Shop').status == 404   # the first
    assert bench.relay.pair_connector(ALEX, 'ZZZZ2222', 'Shop').status == 429
