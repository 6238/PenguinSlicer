"""The stand-in caller (together/caller.py): the front server's part for one machine, on the
contract's Relay. The page's printer requests answer as the relay's calls do, with the front
server's own refusals as error reports; every path under /printer/ reaches the relay's
connector_app unchanged; a progress stream gives the contract's events; the one sliced file is
kept by the front server's rule. The connector is played by plain requests; the clock is
service_fakes' fake front server clock. No socket, no thread, no waiting."""

import hashlib
import json

import pytest

from penguin_delivery_relay import SlicedFileGone, StoreUnavailable

import together.caller as caller_module
from joined_steps import ADDITION, CONNECTOR_NAME, PRINTER_NAME, STAND_IN_VALUES
from service_fakes import AGENT, IDLE, Clock, Log, printers_body, running
from together.caller import SLICE, USER, StandInCaller

DATA = b'the sample sliced file, whole'
CONNECTOR = 'd0123456789abcdef'
CODE = 'B6MQDN77'


class Shop:
    def __init__(self, tmp_path):
        self.clock = Clock()
        self.log = Log()
        sliced = tmp_path / 'sample_part.gcode.3mf'
        sliced.write_bytes(DATA)
        self.caller = StandInCaller(store_root=str(tmp_path / 'state'),
                                    sliced_path=str(sliced), clock=self.clock, log=self.log)
        # The relay's start without its thread, as service_fakes.Bench does.
        self.caller.relay._started_at = self.clock.now()
        self.client = _client(self.caller.app)
        self.token = None
        self.printer_id = None

    def offer(self):
        answer = self.client.post('/printer/connector/pair', headers=AGENT,
                                  json={'code': CODE, 'connector': CONNECTOR})
        if answer.status_code == 200:
            self.token = answer.get_json()['token']
        return answer

    def sync(self, snapshot=IDLE, progress=None, changes=()):
        body = printers_body(snapshot, self.printer_id, progress)
        body['connection_changes'] += list(changes)
        return self.client.post('/printer/connector/sync', json=body,
                                headers=dict(AGENT, Authorization=f'Bearer {self.token}'))

    def job(self, answer):
        """The one job a sync answer hands out, or None."""
        jobs = answer.get_json()['jobs']
        return jobs[0] if jobs else None

    def connector(self, method, path, **kwargs):
        return self.client.open(path, method=method,
                                headers=dict(AGENT, Authorization=f'Bearer {self.token}'),
                                **kwargs)

    def paired(self):
        """The printer connector paired through the page, its printer added through the page,
        the addition collected and reported `applied`, and the printer listed."""
        assert self.offer().status_code == 404
        answer = self.client.post('/api/printer/connectors',
                                  json={'code': 'b6mq-dn77', 'name': CONNECTOR_NAME})
        assert answer.status_code == 201, answer.get_json()
        assert self.offer().status_code == 200
        assert self.sync().status_code == 200
        answer = self.client.post('/api/printer/printers', json={
            'connector': CONNECTOR, 'name': PRINTER_NAME, 'values': dict(STAND_IN_VALUES),
            'addition': ADDITION})
        assert answer.status_code == 202, answer.get_json()
        printer_id = answer.get_json()['printer']
        handed = self.sync().get_json()['connection_changes']
        assert [(c['id'], c['add']) for c in handed] == [(ADDITION, True)]
        self.printer_id = printer_id
        assert self.sync(changes=[{'id': ADDITION, 'printer': printer_id,
                                   'results': {'add': 'applied'}, 'existing': None}]
                         ).status_code == 200
        return self

    def send(self):
        answer = self.client.post('/api/printer/deliveries', json={'slice': SLICE})
        assert answer.status_code == 202, answer.get_json()
        return answer.get_json()['delivery']['id']


def _client(app):
    from werkzeug.test import Client
    from werkzeug.wrappers import Response

    class JsonResponse(Response):
        def get_json(self):
            return json.loads(self.get_data(as_text=True))

    return Client(app, JsonResponse)


@pytest.fixture
def shop(tmp_path):
    return Shop(tmp_path)


def test_pairing_and_adding_through_the_page_hands_the_connector_its_token_and_printer(shop):
    assert shop.client.get('/api/printer').get_json()['printer']['state'] == 'no_printer'
    assert shop.client.get('/api/printers').get_json()['printers'] == []
    shop.paired()
    printer = shop.client.get('/api/printer').get_json()['printer']
    assert printer['pairing'] == 'complete' and printer['name'] == PRINTER_NAME
    assert printer['state'] == 'free'
    listed = shop.client.get('/api/printers').get_json()
    assert [p['id'] for p in listed['printers']] == [shop.printer_id]
    assert [c['name'] for c in listed['connectors']] == [CONNECTOR_NAME]


@pytest.mark.parametrize('method', ['POST', 'DELETE'])
def test_the_pairing_of_one_printer_is_retired_as_at_the_front_server(shop, method):
    answer = shop.client.open('/api/printer/pairing', method=method, json={'code': CODE})
    assert answer.status_code == 404
    assert answer.get_json()['code'] == 'front.no_such_request'


def test_a_whole_delivery_through_the_page_and_the_connectors_routes(shop):
    shop.paired()
    delivery = shop.send()
    job = shop.job(shop.sync())
    assert job['id'] == delivery
    fetched = shop.client.get(job['download_path'])
    assert fetched.status_code == 200 and fetched.get_data() == DATA
    assert job['sha256'] == hashlib.sha256(DATA).hexdigest() and job['size'] == len(DATA)
    started = shop.connector('POST', f'/printer/connector/jobs/{delivery}/start',
                          json={'instance': 'one-machine-1'})
    assert started.get_json()['start'] is True
    assert shop.connector('POST', f'/printer/connector/jobs/{delivery}/ack',
                       json={'ok': True}).status_code == 200
    file = f'sample_part-{delivery}'
    shop.sync(running(file, 40))
    progress = shop.client.get(f'/api/printer/deliveries/{delivery}').get_json()['progress']
    assert (progress['state'], progress['stage']) == ('running', 'printing')
    shop.sync(dict(running(file, 100, remaining=0), state='finished'))
    progress = shop.client.get(f'/api/printer/deliveries/{delivery}').get_json()['progress']
    assert progress['state'] == 'done'
    assert progress['sliced_file_kept']['slice'] == SLICE
    mine = shop.client.get('/api/printer/mine').get_json()
    assert mine['live'] is None and mine['last_print']['id'] == delivery


def test_a_cancel_and_a_stop_following_reach_the_relay(shop):
    shop.paired()
    delivery = shop.send()
    answer = shop.client.post(f'/api/printer/deliveries/{delivery}/stop-following')
    assert answer.status_code == 409
    assert answer.get_json()['code'] == 'delivery.not_started'
    answer = shop.client.post(f'/api/printer/deliveries/{delivery}/cancel')
    assert answer.status_code == 200
    assert answer.get_json()['progress']['state'] == 'cancelled'


def test_removing_the_printer_connector_through_the_page(shop):
    shop.paired()
    connector, = shop.client.get('/api/printers').get_json()['connectors']
    answer = shop.client.delete(f'/api/printer/connectors/{CONNECTOR}?pairing='
                                f'{connector["paired"]["at"]}')
    assert answer.status_code == 200 and answer.get_json() == {'removed': True}
    assert shop.client.get('/api/printer').get_json()['printer']['state'] == 'no_printer'
    refused = shop.sync()
    assert refused.status_code == 403 and refused.get_json()['removed'] is True


def test_removing_the_printer_through_the_page(shop):
    shop.paired()
    answer = shop.client.delete(f'/api/printer/printers/{shop.printer_id}')
    assert answer.status_code == 200 and answer.get_json() == {'removed': True}
    assert shop.sync().get_json()['forget'] == [shop.printer_id]
    assert shop.client.get('/api/printers').get_json()['printers'] == []


@pytest.mark.parametrize('body, detail', [
    (None, "the body's 'slice' is missing or not a string"),
    ({'slice': 7}, "the body's 'slice' is missing or not a string"),
])
def test_a_send_that_cannot_be_read_is_bad_request(shop, body, detail):
    answer = shop.client.post('/api/printer/deliveries', json=body)
    assert answer.status_code == 400
    assert answer.get_json() == caller_module.bad_request(detail)
    assert answer.get_json()['code'] == 'front.bad_request'


@pytest.mark.parametrize('path, body', [
    ('/api/printer/connectors', {'code': None, 'name': 'Shop'}),
    ('/api/printer/connectors', {'code': CODE}),
    ('/api/printer/printers', {'connector': CONNECTOR, 'name': 'Shop H2S',
                               'addition': ADDITION}),
])
def test_a_pairing_or_addition_that_cannot_be_read_is_bad_request(shop, path, body):
    answer = shop.client.post(path, json=body)
    assert answer.status_code == 400
    assert answer.get_json()['code'] == 'front.bad_request'


def test_a_send_of_another_slice_is_slice_unknown(shop):
    shop.paired()
    answer = shop.client.post('/api/printer/deliveries', json={'slice': '5e2b8c19'})
    assert answer.status_code == 404
    assert answer.get_json()['code'] == 'front.slice_unknown'
    assert "'5e2b8c19'" in answer.get_json()['detail']


def test_an_unknown_delivery_is_delivery_unknown_on_every_route(shop):
    shop.paired()
    for method, path in (('GET', '/api/printer/deliveries/j0000000000'),
                         ('POST', '/api/printer/deliveries/j0000000000/cancel'),
                         ('POST', '/api/printer/deliveries/j0000000000/stop-following'),
                         ('GET', '/api/printer/deliveries/j0000000000/events')):
        answer = shop.client.open(path, method=method)
        assert answer.status_code == 404, path
        assert answer.get_json()['code'] == 'front.delivery_unknown'
        assert "'j0000000000'" in answer.get_json()['detail']


def test_a_store_that_fails_is_state_bucket_unreachable(shop, monkeypatch):
    def failing(*_args, **_kwargs):
        raise StoreUnavailable('reading printer/paired/one-machine.json failed')

    monkeypatch.setattr(shop.caller.store, 'get', failing)
    monkeypatch.setattr(shop.caller.store, 'list', failing)
    answer = shop.client.get('/api/printer')
    assert answer.status_code == 503
    report = answer.get_json()
    assert report['code'] == 'front.state_bucket_unreachable' and report['retryable'] is True
    assert 'StoreUnavailable' in report['detail']


def test_every_path_under_printer_reaches_the_connector_app_and_no_other(shop):
    answer = shop.client.get('/printer/no-such-route')
    assert answer.status_code == 404 and answer.get_json() == {'error': 'not found'}
    answer = shop.client.get('/no-such-page')
    assert answer.status_code == 404
    assert answer.headers['Content-Type'].startswith('text/html')    # the page's, not JSON


def _events(response):
    """The stream's events, one at a time, as text."""
    for piece in response.response:
        yield piece.decode() if isinstance(piece, bytes) else piece


def test_a_progress_stream_gives_version_the_first_report_each_new_one_and_ends(shop):
    shop.paired()
    delivery = shop.send()
    response = shop.client.get(f'/api/printer/deliveries/{delivery}/events',
                               buffered=False)
    assert response.headers['Content-Type'].startswith('text/event-stream')
    events = _events(response)
    assert next(events) == 'event: version\ndata: {"version": "stand-in"}\n\n'
    first = next(events)
    assert first.startswith('event: progress\nid: ')
    assert json.loads(first.split('data: ', 1)[1])['stage'] == 'waiting_for_connector'
    assert shop.client.post(f'/api/printer/deliveries/{delivery}/cancel').status_code == 200
    final = json.loads(next(events).split('data: ', 1)[1])
    assert final['state'] == 'cancelled'
    assert list(events) == []
    response.close()


def test_a_quiet_stream_sends_a_comment_line(shop, monkeypatch):
    monkeypatch.setattr(caller_module, 'HEARTBEAT_S', 0)
    shop.paired()
    delivery = shop.send()
    response = shop.client.get(f'/api/printer/deliveries/{delivery}/events',
                               buffered=False)
    events = _events(response)
    next(events), next(events)
    assert next(events) == ': keep-alive\n\n'
    response.close()


def test_a_stream_the_page_closes_leaves_no_subscription_on_the_relay(shop):
    shop.paired()
    delivery = shop.send()
    response = shop.client.get(f'/api/printer/deliveries/{delivery}/events',
                               buffered=False)
    events = _events(response)
    next(events), next(events)
    assert shop.caller.relay._subscriptions.get(delivery)       # following it now
    response.close()                                             # the page goes away
    assert not shop.caller.relay._subscriptions.get(delivery)


def test_a_stream_ends_without_a_final_report_when_the_relay_stops(shop):
    shop.paired()
    delivery = shop.send()
    response = shop.client.get(f'/api/printer/deliveries/{delivery}/events',
                               buffered=False)
    events = _events(response)
    next(events), next(events)
    shop.caller.stop()
    assert list(events) == []
    response.close()


def test_the_sliced_file_is_kept_two_hours_after_its_slice_and_its_last_print(shop):
    files = shop.caller.sliced
    sliced_at = files.sliced_at
    assert files.expiry(USER.user_key, SLICE, print_live=True, last_print_ended_at=None) == \
        {'slice': SLICE, 'expires_at': None, 'expires_in_s': None}
    kept = files.expiry(USER.user_key, SLICE, print_live=False, last_print_ended_at=None)
    assert kept['expires_in_s'] == 7200
    shop.clock.advance(7000)
    kept = files.expiry(USER.user_key, SLICE, print_live=False,
                        last_print_ended_at=sliced_at + 6000)
    assert kept['expires_in_s'] == 6200
    shop.clock.advance(200)
    assert files.expiry(USER.user_key, SLICE, print_live=False,
                        last_print_ended_at=None) is None


def test_the_clock_on_one_machine_reads_its_time_and_ends_a_wait_on_its_event():
    """The by-hand relay's clock, given a stand-in for the time of day; its wait is on the
    event alone, so a set event ends it at once (never waited on here)."""
    import threading

    clock = caller_module.RealClock(lambda: 1_789_300_000.0)
    assert clock.now() == 1_789_300_000.0
    stop = threading.Event()
    stop.set()
    assert clock.sleep(3600, stop) is True
    clock.wake()


def test_start_and_stop_start_the_relays_thread_and_end_it(tmp_path):
    import threading

    sliced = tmp_path / 's.gcode.3mf'
    sliced.write_bytes(DATA)
    log = Log()
    caller = StandInCaller(store_root=str(tmp_path / 'state'), sliced_path=str(sliced),
                           clock=caller_module.RealClock(lambda: 1_789_300_000.0), log=log)
    assert caller.start() is caller
    assert any(t.name == 'relay-tick' for t in threading.enumerate())
    caller.stop()
    assert [event for _c, event, _f in log][:1] == ['relay_started']
    assert log.events('relay_stopped')


def test_only_the_one_slice_of_the_one_user_opens(shop):
    files = shop.caller.sliced
    with files.open(USER.user_key, SLICE) as reader:
        assert reader.size_bytes == len(DATA) and b''.join(reader.chunks()) == DATA
    for user_key, slice_id in ((USER.user_key, 'other'), ('someone-else', SLICE)):
        with pytest.raises(SlicedFileGone):
            files.open(user_key, slice_id)
