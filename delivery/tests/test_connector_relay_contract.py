"""Printer delivery against contracts/connector-relay.md: what the connector sends the relay
and what the relay answers have the shapes of the contract's examples, and the contract lists
every route the relay serves and no other.

The two halves deploy at different moments (a connector left running across a deploy of the
front server), so the wire between them is a contract. Each example of
contracts/examples/connector-relay/ is held here to what the code does: a connector's
process (harness/) talks to the contract's Relay (`relay.connector_app`), and the test records
each request's body and each answer as they cross. If an
example and the code disagree, the example is wrong, not the code."""

import json
import os
import re

import pytest

from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient

import connector_fakes
from harness import ProcessShop
from service_fakes import AGENT, ALEX, CONNECTOR, Bench, same_shape
from together.transport import InProcessSession

CONTRACTS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                                          '..', 'contracts'))
EXAMPLES = os.path.join(CONTRACTS, 'examples', 'connector-relay')
#: The keys of a sync body that only some syncs carry: `hold` on an idle connector's held
#: sync; `boot` and `os` from a connector with telemetry (the shop's has none).
SOMETIMES = {'hold', 'boot', 'os'}
#: The keys of a printer's entry a connector sends only once the relay has listed
#: `print_stop` (`watching`, `print_stops_sent`, `print_stop_answers`) and `remove_files`
#: (`removed`).
AFTER_ABILITIES = {'watching', 'print_stops_sent', 'print_stop_answers', 'removed',
                   'warning_answers_sent', 'warning_answer_replies'}
#: The keys of a sync answer left out when there is nothing to give (contracts/connector-
#: relay.md, "Several printers and other Bambu Lab models"), and `token`, given only with a
#: renewed one.
LEFT_OUT_WHEN_EMPTY = {'print_stops', 'warning_answers', 'remove', 'values_asked',
                       'pictures_asked', 'assign', 'token'}


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as handle:
        return json.load(handle)


def same_items(items, shown, where):
    """Every item of a list in the shape of the example's first item."""
    for number, item in enumerate(items):
        same_shape(item, shown[0], f'{where}[{number}]')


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
    The connector hears the printer's messages, so its snapshot is the one a connector at a
    real printer sends."""
    shop = ProcessShop(tmp_path_factory.mktemp('shop'))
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
    """The body of a connector of this version (`sync-body-printers.json`): the connector's
    keys, and one entry for each printer it holds, of the example's keys."""
    expected = example('sync-body-printers.json')
    shown = expected['printers'][0]
    syncs = [dict(e['body']) for e in bodies(exchanges, '/sync')]
    assert syncs
    for body in syncs:
        assert set(body) - SOMETIMES == set(expected) - SOMETIMES, sorted(body)
        if 'hold' in body:
            assert body['hold'] is True
        assert isinstance(body['checking'], list)
        same_items(body['connection_changes'], expected['connection_changes'],
                   'connection_changes')
        for entry in body['printers']:
            # `watching`, `print_stops_sent`, `print_stop_answers` and `removed` go only to a
            # relay that has listed `print_stop` and `remove_files`, so not in the first sync.
            assert ('watching' in entry) == ('print_stops_sent' in entry) == \
                ('removed' in entry)
            assert set(entry) - AFTER_ABILITIES == \
                set(shown) - AFTER_ABILITIES, json.dumps(entry)[:3000]
            skipped = AFTER_ABILITIES | {'printer_report', 'job_progress'}
            same_shape({k: v for k, v in entry.items() if k not in skipped},
                       {k: v for k, v in shown.items() if k not in skipped},
                       'sync body printer')
            assert isinstance(entry['printer_report'], (dict, type(None)))
    entries = [entry for body in syncs for entry in body['printers']]
    assert entries and any('watching' in entry for entry in entries)
    progress = [entry['job_progress'] for entry in entries if entry['job_progress']]
    assert any(set(p) == set(shown['job_progress']) and p['stage'] == 'starting'
               for p in progress), progress
    # The result of the addition reported once, of the example's shape.
    reported = [c for body in syncs for c in body['connection_changes']]
    assert [c['results'] for c in reported] == [{'add': 'applied'}]


def test_a_whole_sync_answer_has_the_examples_keys_and_shapes():
    """One sync answer that carries a delivery job, an addition handed out and a printer to
    forget, beside every key each answer carries, held whole against
    `sync-answer-printers.json`: the same keys but those left out when there is nothing to
    give, and every item of the example's shape."""
    bench = Bench().paired()
    values = {'serial': '0938TESTPRINTR2', 'address': '192.168.1.52', 'access_code': '1234abcd'}
    added = bench.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', values, 'c' + '1' * 16)
    removed = bench.relay.add_printer(ALEX, CONNECTOR, 'Back room', dict(values, serial=
                                      '0938TESTPRINTR3'), 'c' + '2' * 16).body['printer']
    assert added.status == 202
    assert bench.relay.remove_printer(ALEX, removed).body == {'removed': True}
    job = bench.send()
    # The connector still checks the addition removed, so the relay tells it to forget it.
    body = dict(bench.body(), checking=[removed])
    answer = bench.sync_body(body).get_json()              # the answer as sent, unread
    expected = example('sync-answer-printers.json')
    assert set(answer) == set(expected) - LEFT_OUT_WHEN_EMPTY, sorted(answer)
    assert [j['id'] for j in answer['jobs']] == [job]
    same_items([{k: v for k, v in j.items() if k not in WHEN_KNOWN} for j in answer['jobs']],
               expected['jobs'], 'jobs')
    assert [c['printer'] for c in answer['connection_changes']] == [added.body['printer']]
    same_items(answer['connection_changes'], expected['connection_changes'],
               'connection_changes')
    assert answer['forget'] == [removed]
    # The printers added to this connector (one still being added is named once added).
    assert [p['printer'] for p in answer['printers']] == [bench.printer_id]
    same_items(answer['printers'], expected['printers'], 'printers')
    assert isinstance(answer['connector_name'], str)
    assert answer['model_marks'] and all(
        isinstance(mark, str) and isinstance(model, str)
        for mark, model in answer['model_marks'].items())
    same_shape(answer['printer_messages_filter'], expected['printer_messages_filter'],
               'printer_messages_filter')
    for key in ('holds', 'stopping', 'printer_messages'):
        assert isinstance(answer[key], bool), key


#: The keys of a handed job that the relay adds only when it knows them: the age of the start
#: gate's yes for this job, and the printer's last start given to an earlier job.
WHEN_KNOWN = {'start_granted_age_s', 'previous_start'}


def test_the_sync_answer_with_a_job_is_the_one_the_connector_was_handed(exchanges):
    expected = example('sync-answer-printers.json')
    answers = [e['answer'] for e in bodies(exchanges, '/sync')]
    for answer in answers:
        assert set(answer) <= set(expected), sorted(answer)
        assert set(expected) - LEFT_OUT_WHEN_EMPTY <= set(answer), sorted(answer)
    handed = [answer for answer in answers if answer['jobs']]
    assert handed
    assert any('start_granted_age_s' in answer['jobs'][0] for answer in handed)
    for answer in handed:
        jobs = [{k: v for k, v in j.items() if k not in WHEN_KNOWN} for j in answer['jobs']]
        same_items(jobs, expected['jobs'], 'jobs')
        for job in answer['jobs']:
            if 'start_granted_age_s' in job:
                assert job['start_granted'] is True
                assert isinstance(job['start_granted_age_s'], int)
    # Once the print has ended, the relay names its file to remove until it is reported
    # removed.
    naming = [answer for answer in answers if 'remove' in answer]
    assert naming, 'the ended print\'s file was never named'
    for answer in naming:
        same_items(answer['remove'], expected['remove'], 'remove')
    # The addition handed out, of the example's shape, until the connector reported it.
    given = [c for answer in answers for c in answer['connection_changes']]
    assert given
    same_items(given, expected['connection_changes'], 'connection_changes')


def test_the_reports_a_connector_sends_have_the_examples_shapes(tmp_path):
    """The reports of a printer that refuses, is out of reach, and is given another address on
    the page, as a connector's process sends them: the request, and each report whose event an
    example shows."""
    from test_connection_change_together import NEW_IP, PRINTER_IP, ChangeShop
    shown = [example(name) for name in ('telemetry-request.json',
                                        'telemetry-outage-reports.json')]
    of_event = {report['event']: report for request in shown for report in request['reports']}
    shop = ChangeShop(tmp_path).paired()
    shop.printer.off = True
    shop.network.devices[PRINTER_IP] = None
    shop.tick()
    shop.heard.more = [{'connecting': True},
                       {'failed': 'timeout', 'detail': 'timed out', 'next_try_s': 1}]
    shop.ticks(60)
    assert shop.change({'address': NEW_IP}).status == 202
    shop.ticks()
    requests = [body for path, body in shop.sent if path.endswith('/telemetry')]
    seen = set()
    for request in requests:
        same_shape({k: v for k, v in request.items() if k != 'printer_messages'},
                   dict(shown[0], reports=request['reports']), 'telemetry request')
        for report in request['reports']:
            if report['event'] in of_event:
                event, expected = report['event'], of_event[report['event']]
                seen.add(event)
                same_shape(dict(report, fields={}), dict(expected, n=1, fields={}), event)
                # A field not read or not known is left out; `printer` came with several.
                fields = {k: v for k, v in report['fields'].items() if k != 'printer'}
                same_shape(fields, {k: v for k, v in expected['fields'].items() if k in fields},
                           f'{event} fields')
                if event != 'printer_probe':
                    assert set(fields) == set(expected['fields']), event
    assert seen == {'printer_connect_failed', 'printer_probe', 'connection_change'}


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
    1,048,576. The sync: 413 over 65,536 bytes and 53,248 more for each printer past the
    first, at most ten. Every other route: the 413 over 65,536, which runs before the
    route."""
    from penguin_delivery_relay import telemetry as relay_tm
    from penguin_delivery_relay.connector_app import (MAX_REQUEST_BYTES, MAX_SYNC_BYTES,
                                                      sync_bytes_allowed)
    bench = Bench().paired()

    def post(size, path='/printer/connector/telemetry', token=None):
        body = '{"connector": "' + 'x' * (size - len('{"connector": ""}')) + '"}'
        assert len(body) == size
        # A connector of this version names its abilities (one without `several_printers` is
        # answered at once with the word that it must restart).
        headers = dict(AGENT, Authorization=f'Bearer {token}') if token else {}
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
    over_every = post(MAX_REQUEST_BYTES + 1, path=f'/printer/connector/jobs/{"j" * 9}/ack',
                      token=bench.token)
    assert over_every.status_code == 413
    answer = over_every.get_json()
    assert answer['error'] == 'request too large'
    assert answer['error_report']['code'] == 'delivery.request_too_large'
    # A sync naming one printer is held to the first figure; past it, refused 413.
    over_sync = post(sync_bytes_allowed(1) + 1, path='/printer/connector/sync',
                     token=bench.token)
    assert over_sync.status_code == 413
    assert sync_bytes_allowed(1) == MAX_REQUEST_BYTES
    assert MAX_SYNC_BYTES == sync_bytes_allowed(10) == MAX_REQUEST_BYTES + 9 * 53248
    assert post(MAX_SYNC_BYTES + 1, path='/printer/connector/sync',
                token=bench.token).status_code == 413
    text = contract_text()
    assert f"{relay_tm.MAX_BODY_BYTES:,}" in text and f'{MAX_REQUEST_BYTES:,}' in text
    assert f"{relay_tm.MAX_PROVEN_BODY_BYTES:,}" in text
    assert f'{MAX_SYNC_BYTES:,}' in text


def test_the_offer_has_the_examples_shape(exchanges):
    """The offer of a connector of this version (`offer-pairing.json`), its earlier pairing
    none here, and the answer that gives the token (`pair-answer.json`)."""
    offers = [e for e in exchanges if e['path'] == '/printer/connector/pair']
    assert offers
    shown = example('offer-pairing.json')
    for offer in offers:
        assert set(offer['body']) == set(shown)
        same_shape({k: v for k, v in offer['body'].items() if k != 'pairing'},
                   {k: v for k, v in shown.items() if k != 'pairing'}, 'offer')
        assert offer['body']['pairing'] is None          # a connector never paired before
    assert offers[-1]['status'] == 200
    same_shape(offers[-1]['answer'], example('pair-answer.json'), 'pair answer')
    assert (offers[-1]['answer']['kept'], offers[-1]['answer']['earlier_removed']) == (
        [], False)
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
    on, carries `boot` and `os`, each printer's entry `found_by`, `found_age_s`, `outage` and
    `followed`, and its change's results in `connection_changes` (the example's entry with
    the printer's id, `results` and `existing`, the built `other_serial_end` only when there
    is one); the sync answer that hands it a change names the printer by its id; and the
    entry while the printer is unreachable has the outage of `sync-body-printers.json`'s
    printer out of reach, with no address in it."""
    from test_connection_change_together import ChangeShop
    shop = ChangeShop(tmp_path).paired()
    answers = []
    shop.loop.new_answer = lambda _path, answer: answers.append(answer) or answer
    assert shop.change({'access_code': 'NEWCODE9'}).status == 202
    shop.ticks()
    expected = example('sync-body-printers.json')
    for body in shop.syncs():
        assert {'boot', 'os', 'connection_changes', 'printers'} <= set(body), sorted(body)
        assert (body['boot'], body['os']) == ('b71c0e2a', 'Linux')
        for entry in body['printers']:
            assert {'found_by', 'found_age_s', 'outage', 'followed'} <= set(entry)
    reported = [c for body in shop.syncs() for c in body['connection_changes']]
    assert reported
    for change in reported:
        assert set(change) - {'other_serial_end'} == set(expected['connection_changes'][0])
        assert change['printer'] == shop.bench.printer_id
    given = [c for answer in answers for c in answer['connection_changes']]
    assert given, 'no sync answer handed the change'
    shown = example('sync-answer-connection-change.json')['connection_change']
    for change in given:
        # `{"id", "printer", "add", "values"}`: a change's `add` false (an addition's true).
        assert set(change) == set(shown) | {'add'} and change['add'] is False
        assert change['printer'] == shop.bench.printer_id
        same_shape(change['values'], shown['values'], 'change values')
    # The printer lost: the outage the connector sends has the example's keys at every level.
    shop.printer.off = True
    shop.tick()
    shop.heard.more = [{'connecting': True}, {'failed': 'timeout', 'next_try_s': 1}]
    shop.ticks()
    unreachable = expected['printers'][1]['outage']
    outages = [entry['outage'] for body in shop.syncs() for entry in body['printers']
               if entry.get('outage')]
    assert outages
    for outage in outages:
        assert set(outage) == set(unreachable)
        for key, value in outage.items():
            if value is not None:       # a value not read or not known is null
                same_shape(value, unreachable[key], f'outage.{key}')


ROUTE_HEADING = re.compile(r'^### `(GET|POST) (/printer/\S+)`$', re.MULTILINE)


def generic(path):
    """A path with each of its variable parts written alike, so that the contract's `<id>`
    and the code's `<job_id>` are the same route."""
    return re.sub(r'<[^>]+>', '<>', path)


def test_every_route_the_contract_lists_is_served_and_no_other():
    text = contract_text()
    listed = {(method, generic(path)) for method, path in ROUTE_HEADING.findall(text)}
    app = Bench().relay.connector_app
    served = {(method, generic(rule.rule)) for rule in app.url_map.iter_rules()
              if rule.endpoint != 'static'
              for method in rule.methods - {'HEAD', 'OPTIONS'}}
    assert listed == served
