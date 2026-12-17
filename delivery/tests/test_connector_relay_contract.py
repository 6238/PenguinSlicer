"""Printer delivery against contracts/connector-relay.md: what the connector sends the relay
and what the relay answers have the shapes of the contract's examples, and the contract lists
every route the relay serves and no other.

The two halves deploy at different moments (a connector left running across a deploy of the
front server), so the wire between them is a contract. Each example of
contracts/examples/connector-relay/ is held here to what the code does: the connector's real
RunLoop and RelayClient talk to the contract's Relay (`relay.connector_app`) in the same
process, and the test records each request's body and each answer as they cross. If an
example and the code disagree, the example is wrong, not the code."""

import json
import os
import re

import pytest

from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient

import connector_fakes
from link_faults import Shop
from service_fakes import Bench, same_shape
from together.transport import InProcessSession

CONTRACTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                                          '..', 'contracts'))
EXAMPLES = os.path.join(CONTRACTS, 'examples', 'connector-relay')
#: The keys of a sync body that only some syncs carry: `hold` on an idle connector's held
#: sync, `job_progress` while the connector holds a delivery job.
SOMETIMES = {'hold', 'job_progress'}
#: The keys a connector sends only once the relay has listed `print_stop` (`watching`,
#: `print_stops_sent`) and `remove_files` (`removed`).
AFTER_ABILITIES = {'watching', 'print_stops_sent', 'removed'}


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as handle:
        return json.load(handle)


def contract_text():
    with open(os.path.join(CONTRACTS, 'connector-relay.md'), encoding='utf-8') as handle:
        return handle.read()


def recorded(link):
    """Every exchange across the shop's link from now on: method, path, the body sent, the
    status and the JSON answer (None for the sliced file)."""
    seen = []
    deliver = link._deliver

    def recording(method, path, headers, body, base):
        response = deliver(method, path, headers, body, base)
        seen.append({'method': method, 'path': path, 'body': body,
                     'status': response.status_code,
                     'answer': response.get_json(silent=True)})
        return response

    link._deliver = recording
    return seen


@pytest.fixture(scope='module')
def exchanges(tmp_path_factory):
    """One connector paired and one delivery job printed to its end, every exchange recorded.
    The connector hears the printer through the real PrinterLink, so its snapshot is the one a
    connector at a real printer sends."""
    shop = Shop(tmp_path_factory.mktemp('shop'), linked=True)
    shop.config.printer_name = 'Shop H2S'
    shop.config.printer_model = 'H2S'
    seen = recorded(shop.link)
    shop.online()
    job = shop.send()
    assert shop.drive(900, lambda: shop.final(job))
    assert shop.report(job)['state'] == 'done', shop.report(job)
    return seen


def bodies(exchanges, route):
    return [e for e in exchanges if e['path'].startswith('/printer/connector/')
            and e['path'].endswith(route)]


def test_the_sync_body_the_connector_sends_has_the_examples_keys(exchanges):
    """The body of a connector of this version, which lists `fault_codes` and `print_stop`
    (`sync-body-report.json`); `sync-body.json` is the body of the version before."""
    expected = example('sync-body-report.json')
    syncs = [dict(e['body']) for e in bodies(exchanges, '/sync')]
    assert syncs
    for body in syncs:
        assert isinstance(body.pop('printer_report'), (dict, type(None)))
        assert isinstance(body.pop('printer_report_cut'), bool)
        expected.pop('printer_report', None)
        expected.pop('printer_report_cut', None)
        # `watching` and `print_stops_sent` go only to a relay that has listed `print_stop`,
        # so not in the first sync.
        assert ('watching' in body) == ('print_stops_sent' in body) == ('removed' in body)
        if 'removed' in body:
            assert isinstance(body['removed'], list)
            assert all(isinstance(name, str) for name in body['removed'])
        if 'watching' in body:
            assert body['watching'] is None or set(body['watching']) == {'id', 'job'}
            assert isinstance(body['print_stops_sent'], list)
        assert set(body) - SOMETIMES - AFTER_ABILITIES == \
            set(expected) - SOMETIMES - AFTER_ABILITIES, sorted(body)
        assert set(body['printer']) == set(expected['printer'])
        if 'hold' in body:
            assert body['hold'] is True
    assert any('watching' in body for body in syncs)
    progress = [body['job_progress'] for body in syncs if 'job_progress' in body]
    shown = expected['job_progress']
    assert any(set(p) == set(shown) and p['stage'] == shown['stage'] for p in progress), \
        progress
    skipped = SOMETIMES | AFTER_ABILITIES
    for body in syncs:
        same_shape({k: v for k, v in body.items() if k not in skipped},
                   {k: v for k, v in expected.items() if k not in skipped}, 'sync body')


def test_the_sync_answer_the_relay_gives_has_the_examples_keys():
    bench = Bench().paired()
    idle = bench.sync().get_json()
    assert idle == example('sync-answer-idle.json')
    job = bench.send()
    answer = bench.sync().get_json()
    assert answer['job']['id'] == job
    same_shape(answer, example('sync-answer-job.json'), 'sync answer')


#: The keys of a handed job that the relay adds only when it knows them: the age of the start
#: gate's yes for this job, and the printer's last start given to an earlier job.
WHEN_KNOWN = {'start_granted_age_s', 'previous_start'}


def test_the_sync_answer_with_a_job_is_the_one_the_connector_was_handed(exchanges):
    expected = example('sync-answer-job.json')
    handed = [e['answer'] for e in bodies(exchanges, '/sync') if e['answer']['job']]
    assert handed
    assert any('start_granted_age_s' in answer['job'] for answer in handed)
    for answer in handed:
        job = {k: v for k, v in answer['job'].items() if k not in WHEN_KNOWN}
        same_shape(dict(answer, job=job), expected, 'sync answer')
        if 'start_granted_age_s' in answer['job']:
            assert answer['job']['start_granted'] is True
            assert isinstance(answer['job']['start_granted_age_s'], int)
    idle = [e['answer'] for e in bodies(exchanges, '/sync') if e['answer']['job'] is None]
    assert idle
    # Once the print has ended, the relay names its file to remove until it is reported
    # removed (`sync-answer-remove.json`); before, the idle answer is the example as it stands.
    naming = [answer for answer in idle if 'remove' in answer]
    assert naming, 'the ended print\'s file was never named'
    for answer in naming:
        same_shape(answer, example('sync-answer-remove.json'), 'sync answer naming files')
    assert all(answer == example('sync-answer-idle.json') for answer in idle
               if 'remove' not in answer)


@pytest.mark.parametrize('name', ['telemetry-request.json', 'telemetry-outage-reports.json'])
def test_the_telemetry_request_has_the_examples_shape(tmp_path, name):
    """The connector's own events, and the five of a printer that cannot be connected to
    (`telemetry-outage-reports.json`)."""
    expected = example(name)
    bench = Bench()
    session = InProcessSession(bench.relay.connector_app)
    sent = []
    post = session.post

    def recording(url, **kwargs):
        sent.append(kwargs['json'])
        return post(url, **kwargs)

    session.post = recording
    client = RelayClient('https://relay.test', session=session)
    config = ConnectorConfig(backend_url='https://relay.test', connector_id=expected['connector'],
                             path=str(tmp_path / 'config.toml'))
    clock = connector_fakes.FakeClock()
    telemetry = tm.Telemetry(client, config, clock=clock,
                             wall=bench.clock.now, rand=lambda: 0.0)
    for report in expected['reports']:
        telemetry.note(report['event'], **report['fields'])
    telemetry.flush()
    assert len(sent) == 1
    same_shape(sent[0], expected, 'telemetry request')
    for report, shown in zip(sent[0]['reports'], expected['reports']):
        assert set(report['fields']) == set(shown['fields'])
    assert telemetry.last_answer is not None
    # The relay takes the example as it stands: a connector with no token, its reports
    # accepted through the last `n`.
    answer = bench.client.post('/printer/connector/telemetry', json=expected,
                               headers={'User-Agent': 'penguinslicer-connector/fd9f31483dc2 '
                                                      '(built 2026-12-05T22:03:11Z)'})
    assert answer.status_code == 200
    assert answer.get_json() == {'accepted_through': expected['reports'][-1]['n']}


def test_the_connection_checks_report_has_the_examples_shape_and_is_taken_without_a_token(
        tmp_path):
    """The connector notes a step of the connection check as the example shows it, and the
    relay takes that report from a connector with no token (that it is kept in the log is
    `test_a_connection_checked_report_without_a_token_is_kept`, in the relay's suite)."""
    shown = example('telemetry-connection-checked.json')
    bench = Bench()
    session = InProcessSession(bench.relay.connector_app)
    sent = []
    post = session.post

    def recording(url, **kwargs):
        sent.append(kwargs['json'])
        return post(url, **kwargs)

    session.post = recording
    client = RelayClient('https://relay.test', session=session)
    config = ConnectorConfig(backend_url='https://relay.test', connector_id='d3f8a61c09b27e450',
                             path=str(tmp_path / 'config.toml'))
    telemetry = tm.Telemetry(client, config,
                             clock=connector_fakes.FakeClock(), wall=bench.clock.now,
                             rand=lambda: 0.0)
    telemetry.note(shown['event'], **shown['fields'])
    telemetry.flush()
    [report] = [r for r in sent[0]['reports'] if r['event'] == shown['event']]
    same_shape(report, shown, 'connection check report')
    assert report['level'] == shown['level'] and report['fields'] == shown['fields']
    assert telemetry.last_answer == ('accepted', report['n'])


def test_a_large_telemetry_body_is_refused_as_the_contract_says():
    """Telemetry decides its own limit from its token, before every route's limit: without a
    token that verifies, 400 over 32,768 bytes, whatever the size; with one, 400 over
    1,048,576. Every other route: the 413 over 65,536, which runs before the route."""
    from penguin_delivery_relay import telemetry as relay_tm
    from penguin_delivery_relay.connector_app import MAX_REQUEST_BYTES
    bench = Bench().paired()

    def post(size, path='/printer/connector/telemetry', token=None):
        body = '{"connector": "' + 'x' * (size - len('{"connector": ""}')) + '"}'
        assert len(body) == size
        headers = {'Authorization': f'Bearer {token}'} if token else {}
        return bench.client.post(path, data=body, content_type='application/json',
                                 headers=headers)

    for size in (relay_tm.MAX_BODY_BYTES + 1, MAX_REQUEST_BYTES + 1):
        over_telemetry = post(size)
        assert over_telemetry.status_code == 400
        assert over_telemetry.get_json() == {'error': 'request too large'}
    proven = post(relay_tm.MAX_PROVEN_BODY_BYTES, token=bench.token)
    assert proven.status_code == 400
    assert proven.get_json() == {'error': 'connector is not a connector id'}
    over_proven = post(relay_tm.MAX_PROVEN_BODY_BYTES + 1, token=bench.token)
    assert over_proven.get_json() == {'error': 'request too large'}
    over_every = post(MAX_REQUEST_BYTES + 1, path='/printer/connector/sync', token=bench.token)
    assert over_every.status_code == 413
    answer = over_every.get_json()
    assert answer['error'] == 'request too large'
    assert answer['error_report']['code'] == 'delivery.request_too_large'
    text = contract_text()
    assert f"{relay_tm.MAX_BODY_BYTES:,}" in text and f'{MAX_REQUEST_BYTES:,}' in text
    assert f"{relay_tm.MAX_PROVEN_BODY_BYTES:,}" in text


def test_the_offer_has_the_examples_shape(exchanges):
    offers = [e for e in exchanges if e['path'] == '/printer/connector/pair']
    assert offers
    for offer in offers:
        same_shape(offer['body'], example('offer.json'), 'offer')
    assert offers[-1]['status'] == 200 and set(offers[-1]['answer']) == {'token'}
    assert all(o['answer'] == {'error': 'not paired'} for o in offers[:-1])


def test_the_ack_has_the_examples_shape(exchanges):
    acks = [e for e in bodies(exchanges, '/ack')]
    assert [a['answer'] for a in acks] == [{'ok': True}]
    # A connector that lists `remove_files`, to a relay that lists it, names the file it wrote.
    same_shape(acks[0]['body'], example('ack-printer-file.json'), 'ack')
    assert acks[0]['body']['printer_file'].endswith('.gcode.3mf')
    assert acks[0]['body']['ok'] is True


def test_the_start_gate_answer_has_the_examples_shape(exchanges):
    gates = bodies(exchanges, '/start')
    assert len(gates) == 1
    assert set(gates[0]['body']) == {'instance'}
    assert gates[0]['answer'] == example('start-gate-answer.json')


def test_a_connection_changes_sync_body_and_answer_have_the_examples_keys(tmp_path):
    """A printer that cannot be connected to: the sync body of a connector of now, its looking
    on, has the keys of `sync-body-followed.json` (the printer's address and how it was found,
    `boot`, `os`, `outage`, `followed`, `connection_change`), and the sync answer that hands
    it a connection change has the shape of `sync-answer-connection-change.json`; the body
    while the printer is unreachable has the outage of `sync-body-unreachable.json`."""
    from test_connection_change_together import ChangeShop
    shop = ChangeShop(tmp_path).paired()
    sent = []
    post = shop.session.post

    def recording(url, **kwargs):
        response = post(url, **kwargs)
        if url.endswith('/sync'):
            sent.append((kwargs['json'], response.json()))
        return response

    shop.session.post = recording
    assert shop.change({'access_code': 'NEWCODE9'}).status == 202
    shop.ticks()
    followed = example('sync-body-followed.json')
    # The snapshot's other keys are the printer link's, held by the sync body's test above
    # (this shop's printer is the stand-in); these are the looking's.
    new = set(followed) - set(example('sync-body-report.json')) - AFTER_ABILITIES
    assert new == {'boot', 'os', 'outage', 'followed', 'connection_change'}
    for body, _answer in sent:
        assert new <= set(body), sorted(new - set(body))
        assert set(body['printer']) == set(followed['printer'])
        same_shape(body['printer'], followed['printer'], 'sync body printer')
        assert re.fullmatch(r'[0-9a-f]{8}', body['boot']) and isinstance(body['os'], str)
    reported = [body['connection_change'] for body, _ in sent if body['connection_change']]
    assert reported and all(set(c) == set(followed['connection_change']) for c in reported)
    given = [answer for _body, answer in sent if 'connection_change' in answer]
    assert given, 'no sync answer handed the change'
    shown = example('sync-answer-connection-change.json')
    for answer in given:
        same_shape(answer['connection_change'], shown['connection_change'], 'change')
        assert set(answer) - {'print_stop', 'remove'} == set(shown)
    # The printer lost: the outage the connector sends has the example's keys at every level.
    shop.printer._snapshot = dict(shop.printer._snapshot, state='unreachable')
    shop.loop.looking.on_connection('failed', reason='timeout', took_ms=5000)
    shop.ticks()
    unreachable = example('sync-body-unreachable.json')
    outages = [body['outage'] for body, _ in sent if body.get('outage')]
    assert outages
    for outage in outages:
        assert set(outage) == set(unreachable['outage'])
        for key, value in outage.items():
            if value is not None:       # a value not read or not known is null
                same_shape(value, unreachable['outage'][key], f'outage.{key}')


ROUTE_HEADING = re.compile(r'^### `(GET|POST) (/printer/\S+)`$', re.MULTILINE)


def generic(path):
    """A path with each of its variable parts written alike, so that the contract's `<id>`
    and the code's `<job_id>` are the same route."""
    return re.sub(r'<[^>]+>', '<>', path)


#: A route a "To be built" section names in bold (the connector's answer for a printer's
#: three values, landed by unit 2A of the build before other Onshape groups ahead of its use).
TO_BE_BUILT_ROUTE = re.compile(r'\*\*`(GET|POST) (/printer/\S+)`\*\*')


def test_every_route_the_contract_lists_is_served_and_no_other():
    text = contract_text()
    listed = {(method, generic(path)) for method, path in ROUTE_HEADING.findall(text)}
    listed |= {(method, generic(path)) for method, path in TO_BE_BUILT_ROUTE.findall(text)}
    app = Bench().relay.connector_app
    served = {(method, generic(rule.rule)) for rule in app.url_map.iter_rules()
              if rule.endpoint != 'static'
              for method in rule.methods - {'HEAD', 'OPTIONS'}}
    assert listed == served
