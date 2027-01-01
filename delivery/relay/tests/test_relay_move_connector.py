"""Moving a printer connector with its printers to another configuration (contracts/relay-caller.md,
"Moving a printer connector"; contracts/connector-relay.md, "A token of a printer connector that
was moved"): the one write that is the move, what it leaves due made in any number of pieces,
and a printer connector that goes on with the token it has.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock. The real connectors are in delivery/tests/."""

import json
import threading

import pytest

from penguin_delivery_relay import Asker, RelaySettings, StoreUnavailable
from penguin_delivery_relay import printer_records as prc
from penguin_delivery_relay.abilities import HEARD
from service_fakes import (AGENT, ALEX, CODE, CONNECTOR, GROUP, SAM, Bench, MemoryStore, example,
                           running, same_shape, sliced_file)

#: The configuration it goes to, and a third.
HOME, THIRD = '6202bb11c0ffee0098765432', '72b0d1e3f5c8a90123456789'
ALEX_AT_HOME = Asker(ALEX.user_key, ALEX.user_name, HOME)
ALEX_AT_THIRD = Asker(ALEX.user_key, ALEX.user_name, THIRD)
NAMES = {GROUP: '6238 (Popcorn Penguins)', HOME: 'FRC 1678', THIRD: 'FRC 254'}
NEW_CODE = 'C7NRFP88'
SETTINGS = RelaySettings(end_settle_s=0.0, changes_per_minute=1000)
VALUES = {'serial': '0938ABCD00004F2A', 'address': '192.168.1.40', 'access_code': '40917253'}


class CutStore(MemoryStore):
    """A store that takes `writes_left` more writes, then refuses every one: a front server
    that stopped between two writes."""

    writes_left = None

    def _check(self, write=False):
        super()._check(write)
        if write and self.writes_left is not None:
            if self.writes_left == 0:
                raise StoreUnavailable('the front server stopped here')
            self.writes_left -= 1


class History(dict):
    """The front server's writer: entry id -> (group, user, lines), one id written once."""

    def __call__(self, group, user, entry, lines):
        self.setdefault(entry, (group, user['name'], lines))
        return True

    def moves(self):
        return sorted((group, who, line) for group, who, lines in self.values()
                      for line in map(tuple, map(dict.items, lines)) if 'moved' in str(line))


def made(store=None):
    bench = Bench(store=store or MemoryStore(), settings=SETTINGS)
    bench.history = bench.relay.history = History()
    return bench.paired()


@pytest.fixture
def bench():
    return made()


def restarted(bench):
    after = bench.restarted()
    after.history = after.relay.history = bench.history
    return after


def move(bench, asker=ALEX, to=HOME, name=None):
    return bench.relay.move_connector(asker, CONNECTOR, to, name, from_name=NAMES[asker.group],
                                      to_name=NAMES[to])


def token_of(answer):
    return answer.get_json().get('token')


def place_of(bench, token):
    return bench.relay.read_token(token)[1]


def refused(answer):
    return answer.status, answer.body['code']


# -- the move -----------------------------------------------------------------------------------

def test_the_connector_and_its_printers_are_in_the_other_configuration(bench):
    before = bench.printer_record()
    answer = move(bench, SAM, name=' Workshop ')
    expected = example('wizard-front/printer-connector-moved.json')
    same_shape(answer.body, expected)
    assert (answer.status, answer.body['name'], answer.body['configuration']) == (
        200, 'Workshop', HOME)
    left = bench.relay.printers(ALEX).body
    assert left == {'printers': [], 'connectors': [], 'additions': [], 'removed': []}
    # The connector, nobody touching it: served with the token it has, then given another.
    given = token_of(bench.sync())
    assert place_of(bench, given) == HOME
    there = bench.relay.printers(ALEX_AT_HOME).body
    assert [(c['name'], c['state']) for c in there['connectors']] == [('Workshop', 'online')]
    [printer] = there['printers']
    assert (printer['id'], printer['name'], printer['state'], printer['revision']) == (
        bench.printer_id, 'Shop H2S', 'free', before['revision'])
    assert token_of(bench.sync(token=given)) is None       # and then no other
    # The records: what was left, and what went, in the contract's fields.
    record = bench.connector_record()
    assert set(example('relay-caller/connector-record-moved.json')) <= set(record)
    assert (record['state'], record['moves'], record['moved']['finished']) == ('moved', 1, True)
    went = bench.connector_record(HOME)
    assert (went['state'], went['moves'], went['moved_from']) == ('paired', 1, [GROUP])
    assert went['paired_at'] == record['paired_at'] and 'moved' not in went
    ended = bench.printer_record()
    assert (ended['state'], ended['why'], ended['moves']) == ('ended', 'moved', 1)
    assert bench.printer_record(HOME)['moved_from'] == [GROUP]
    assert bench.history.moves() == sorted([
        (GROUP, 'Sam Rivera', (('what', 'printer_connector'), ('how', 'moved_out'),
                               ('name', 'Shop'), ('configuration', 'FRC 1678'))),
        (HOME, 'Sam Rivera', (('what', 'printer_connector'), ('how', 'moved_in'),
                              ('name', 'Workshop'),
                              ('configuration', '6238 (Popcorn Penguins)')))])
    bench.clock.advance(prc.ENDED_KEEP_S)
    bench.relay.tick()
    assert prc.printer_name(GROUP, bench.printer_id) not in bench.store.records
    assert bench.connector_record()['state'] == 'moved'                    # kept


def test_a_repeat_is_answered_as_the_first_and_changes_nothing(bench):
    first = move(bench, name='Workshop')
    writes = list(bench.store.writes)
    again = move(bench, name='Workshop')
    assert (again.status, again.body) == (200, first.body)
    assert bench.store.writes == writes
    assert refused(move(bench, name='Other')) == (404, 'delivery.connector_unknown')
    assert refused(move(bench, to=THIRD)) == (404, 'delivery.connector_unknown')


def test_the_configuration_it_would_go_to_refuses_it(bench):
    def other(number, name):
        code = f'C7NRE{number:03d}'.replace('0', 'A').replace('1', 'B')
        bench.offer(code, f'd{number:016x}')
        assert bench.relay.pair_connector(ALEX_AT_HOME, code, name).status == 201

    before = dict(bench.store.records)
    assert refused(move(bench, name='')) == (422, 'delivery.name_invalid')
    assert bench.store.records == before
    other(2, 'SHOP')
    answer = move(bench)
    assert refused(answer) == (409, 'delivery.connector_name_taken')
    record = dict(bench.printer_record(), group=HOME, printer='p' + '1' * 16, name='shop h2s',
                  connector=f'd{2:016x}')
    bench.store.put(prc.printer_name(HOME, record['printer']), json.dumps(record).encode())
    bench.relay._fresh_printer(HOME, record['printer'])
    assert refused(move(bench, name='Workshop')) == (409, 'delivery.printer_name_taken')
    bench.relay.remove_printer(ALEX_AT_HOME, record['printer'])
    for number in range(3, 22):
        bench.clock.advance(60)
        other(number, f'C{number}')
    assert refused(move(bench, name='Workshop')) == (409, 'delivery.too_many_connectors')
    assert bench.connector_record()['state'] == 'paired'


def test_a_configuration_it_is_paired_with_by_itself_refuses_it(bench):
    bench.offer(NEW_CODE)
    assert bench.relay.pair_connector(ALEX_AT_HOME, NEW_CODE, 'Mine').status == 201
    assert refused(move(bench)) == (409, 'delivery.connector_name_taken')
    bench.relay.remove_connector(ALEX_AT_HOME, CONNECTOR,
                                 bench.connector_record(HOME)['paired_at'])
    assert move(bench).status == 200                # a removed record there is replaced


def test_a_move_counts_as_a_change_and_a_store_that_fails_changes_nothing():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, changes_per_minute=3)).paired()
    bench.store.fail_writes = True
    with pytest.raises(StoreUnavailable):
        move(bench)
    bench.store.fail_writes = False
    assert bench.connector_record()['state'] == 'paired'
    assert [move(bench).status for _ in range(3)] == [200, 200, 429]   # the pairing was the first


# -- its printers in every state ------------------------------------------------------------------

def test_a_printer_being_removed_is_forgotten_there(bench):
    bench.relay.remove_printer(SAM, bench.printer_id)
    move(bench)
    assert bench.printer_record(HOME)['state'] == 'removing'
    assert bench.sync().get_json()['forget'] == [bench.printer_id]
    assert [r['name'] for r in bench.relay.printers(ALEX_AT_HOME).body['removed']] == ['Shop H2S']
    assert bench.relay.printers(ALEX).body['removed'] == []


def test_a_printer_being_added_is_forgotten_there(bench):
    addition = 'c' + '1' * 16
    added = bench.relay.add_printer(ALEX, CONNECTOR, 'Bench H2S', VALUES, addition)
    move(bench)
    there = bench.printer_record(HOME, added.body['printer'])
    assert (there['state'], there['why'], there['result']) == ('removing', 'not_added',
                                                              'not_added')
    checking = dict(bench.body(), checking=[added.body['printer']])
    answer = bench.sync_body(checking).get_json()
    assert answer['forget'] == [added.body['printer']]
    assert answer['connection_changes'] == []           # its values are handed to nobody
    assert bench.relay.printers(ALEX).body['additions'] == []
    repeat = bench.relay.add_printer(ALEX, CONNECTOR, 'Bench H2S', VALUES, addition)
    assert (repeat.status, repeat.body['result']) == (202, 'not_added')


def test_a_printer_written_here_as_the_move_was_made_is_taken_along(bench):
    move(bench)
    late = dict(bench.printer_record(HOME), group=GROUP, printer='p' + '2' * 16, state='adding',
                addition='c' + '2' * 16, asked_at=bench.printer_record(HOME)['added_at'])
    bench.store.put(prc.printer_name(GROUP, late['printer']), json.dumps(late).encode())
    bench.relay._fresh_printer(GROUP, late['printer'])
    bench.relay.tick()
    assert bench.printer_record(GROUP, late['printer'])['state'] == 'ended'
    assert bench.printer_record(HOME, late['printer'])['state'] == 'removing'


# -- its delivery jobs ------------------------------------------------------------------------------

@pytest.mark.parametrize('how, detail, message', [
    ('queued', 'not_started',
     'Sam Rivera moved Shop H2S to another configuration before the print started.'),
    ('granted', 'starting',
     'Sam Rivera moved Shop H2S to another configuration as the print was starting.'),
    ('printing', 'printing', None)])
def test_a_move_ends_each_live_job_by_how_far_it_had_gone(bench, how, detail, message):
    if how == 'queued':
        job = bench.send()
    elif how == 'granted':
        job = bench.collected()
        bench.uploading(job)
        assert bench.start(job).get_json()['start'] is True
    else:
        job = bench.printing()
    assert move(bench, SAM).status == 200
    report = bench.relay.delivery(ALEX, job).body['progress']
    expected = example('wizard-front/printer-delivery-printer-moved.json')['progress']
    assert (report['state'], report['error']['code']) == ('failed', 'delivery.printer_moved')
    assert report['error']['message'] == (message or expected['error']['message'])
    assert report['error']['detail'].startswith(
        f'{detail}: the printer connector {CONNECTOR} of printer {bench.printer_id} was moved')
    if how == 'printing':
        assert report['error']['remedy'] == expected['error']['remedy']
    # The connector asks for its start or reports on it, in the other configuration: unknown.
    assert bench.start(job).status_code == 404
    bench.sync()
    assert bench.relay.printers(ALEX_AT_HOME).body['printers'][0]['last_print'] is None


def test_the_file_of_a_print_from_before_the_move_is_removed(bench):
    bench.agent = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(sorted(HEARD))})
    job = bench.collected()
    name = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    bench.uploading(job)
    bench.start(job)
    bench.sync()
    bench.ack(job, printer_file=name)
    bench.sync(running(name))
    bench.finish(job)
    bench.sync()
    move(bench)
    after = restarted(bench)                       # which reads the jobs left behind itself
    after.agent = bench.agent
    assert after.sync().get_json()['remove'] == [name]
    body = after.body()
    body['printers'][0]['removed'] = [name]
    assert 'remove' not in after.sync_body(body).get_json()
    assert after.record(job)['file_removed_at'] is not None


# -- a front server that stops in between ---------------------------------------------------------

def at_work(store):
    """A connector with a print going, a printer being removed and one being added."""
    bench = made(store)
    bench.job = bench.printing()
    for number, state in ((3, 'removing'), (4, 'adding')):
        record = dict(bench.printer_record(), printer='p' + str(number) * 16, state=state,
                      name=f'P{number}', addition='c' + str(number) * 16,
                      asked_at=bench.printer_record()['added_at'], why=None)
        bench.store.put(prc.printer_name(GROUP, record['printer']), json.dumps(record).encode())
        bench.relay._fresh_printer(GROUP, record['printer'])
    return bench


def outcome(bench):
    """What the move came to, without what each run draws or counts by itself."""
    found = {}
    for name, data in bench.store.records.items():
        record = json.loads(data)
        if name.startswith('printer/deliveries/'):
            found['job'] = (record['ended'], record['final_report']['error']['code'])
            continue
        for key in ('revision', 'history_due'):
            record.pop(key, None)
        if 'moved' in record:
            record['moved'] = dict(record['moved'], entry_out=None, entry_in=None)
        found[name] = record
    return found, bench.history.moves()


def writes_of_a_move():
    """The writes of a move nothing stops."""
    bench = at_work(CutStore())
    before = len(bench.store.writes)
    assert move(bench, name='Workshop').status == 200
    return len(bench.store.writes) - before, outcome(bench)


WRITES, WHOLE = writes_of_a_move()


@pytest.mark.parametrize('writes', range(1, WRITES))
def test_a_move_cut_after_any_write_is_finished(writes):
    store = CutStore()
    bench = at_work(store)
    store.writes_left = writes
    assert move(bench, name='Workshop').status == 200      # the first write is the move
    store.writes_left = None
    after = restarted(bench)
    after.relay.tick()
    assert outcome(after) == WHOLE


def test_a_history_that_does_not_answer_is_written_at_a_later_tick(bench):
    bench.relay.history = lambda *entry: False
    assert move(bench).status == 200
    assert bench.sync().status_code == 200               # and the connector is served
    assert bench.connector_record()['moved']['finished'] is False
    bench.relay.history = bench.history
    bench.relay.tick()
    assert bench.connector_record()['moved']['finished'] is True
    assert [line[0] for line in bench.history.moves()] == sorted([GROUP, HOME])


def test_a_request_finishes_a_cut_move_or_is_503():
    store = CutStore()
    bench = made(store)
    store.writes_left = 1
    move(bench)
    after = restarted(bench)
    for answer in (after.sync(), after.client.get('/printer/connector/ping',
                                                  headers=after.headers())):
        assert (answer.status_code, answer.get_json()) == (503, {'error': 'store unavailable'})
    store.writes_left = None
    assert place_of(after, token_of(after.sync())) == HOME
    assert after.printer_record()['state'] == 'ended'


@pytest.mark.parametrize('route', ['sync', 'ping'])
def test_a_request_finishes_a_cut_move_back_or_is_503(route):
    """The token names the configuration it goes back to, whose record still says `moved`."""
    store = CutStore()
    bench = made(store)
    assert move(bench).status == 200                   # the connector off: it keeps its token
    store.writes_left = 1
    assert move(bench, ALEX_AT_HOME, GROUP).status == 200
    after = restarted(bench)

    def asked():
        return after.sync() if route == 'sync' else after.client.get(
            '/printer/connector/ping', headers=after.headers())

    answer = asked()
    assert (answer.status_code, answer.get_json()) == (503, {'error': 'store unavailable'})
    store.writes_left = None
    assert asked().status_code == 200
    assert after.connector_record()['state'] == 'paired'
    assert after.printer_record()['state'] == 'added'


def test_another_move_or_pairing_first_finishes_the_one_before():
    store = CutStore()
    bench = made(store)
    store.writes_left = 3                              # the connector and its printer are there
    move(bench)
    with pytest.raises(StoreUnavailable):
        move(bench, ALEX_AT_HOME, THIRD)
    bench.offer(NEW_CODE)
    with pytest.raises(StoreUnavailable):
        bench.relay.pair_connector(ALEX, NEW_CODE, 'Shop')
    assert bench.connector_record(HOME)['state'] == 'paired'
    store.writes_left = None
    assert move(bench, ALEX_AT_HOME, THIRD).status == 200
    assert bench.connector_record()['moved']['finished'] is True


def test_a_move_finished_late_leaves_what_was_done_since():
    store = CutStore()
    bench = made(store)
    store.writes_left = 3
    move(bench)
    store.writes_left = None
    after = restarted(bench)
    pairing = after.connector_record(HOME)['paired_at']
    assert after.relay.remove_connector(ALEX_AT_HOME, CONNECTOR, pairing).body == {
        'removed': True}
    after.relay.tick()
    assert after.connector_record()['moved']['finished'] is True
    assert after.connector_record(HOME)['state'] == 'removed'
    assert after.printer_record(HOME)['why'] == 'connector_removed'


# -- one move after another ----------------------------------------------------------------------

def test_moved_twice(bench):
    move(bench)
    move(bench, ALEX_AT_HOME, THIRD)
    given = token_of(bench.sync())                     # a token two moves old
    assert place_of(bench, given) == THIRD
    assert bench.connector_record(THIRD)['moved_from'] == [GROUP, HOME]
    assert bench.connector_record(THIRD)['moves'] == 2
    assert [p['id'] for p in bench.relay.printers(ALEX_AT_THIRD).body['printers']] == [
        bench.printer_id]


def test_moved_back(bench):
    move(bench)
    at_home = token_of(bench.sync())
    assert move(bench, ALEX_AT_HOME, GROUP).status == 200
    assert bench.connector_record()['moved_from'] == [HOME]
    assert bench.connector_record(HOME)['state'] == 'moved'
    assert token_of(bench.sync()) is None                 # the first token names it again
    assert place_of(bench, token_of(bench.sync(token=at_home))) == GROUP
    assert bench.relay.printers(ALEX).body['printers'][0]['state'] == 'free'


# -- a printer connector that was off, removed, paired again ---------------------------------------

def test_off_during_the_move(bench):
    move(bench)
    bench.clock.advance(40 * 24 * 3600)
    after = restarted(bench)
    after.relay.tick()
    for old in (after.token, after.relay.issue_token(CONNECTOR, GROUP, None)):
        given = token_of(after.sync(token=old))
        assert after.relay.read_token_and_key(given) == (
            CONNECTOR, HOME, 'current', after.connector_record(HOME)['paired_at'])


def test_removed_after_the_move(bench):
    move(bench)
    given = token_of(bench.sync())
    pairing = bench.connector_record(HOME)['paired_at']
    bench.relay.remove_connector(ALEX_AT_HOME, CONNECTOR, pairing)
    for token in (given, bench.token):
        answer = bench.sync(token=token)
        assert (answer.status_code, answer.get_json()) == (
            403, {'error': 'unpaired', 'removed': True, 'pairing': pairing})
    # Paired again where it was first, it is told that the earlier pairing was removed.
    bench.clock.advance(60)
    bench.offer(NEW_CODE)
    assert bench.relay.pair_connector(ALEX, NEW_CODE, 'Shop').status == 201
    answer = bench.offer(NEW_CODE, pairing={'group': GROUP, 'paired_at': pairing}).get_json()
    assert (answer['earlier_removed'], answer['kept']) == (True, [])
    assert (bench.connector_record()['state'], bench.connector_record()['moves']) == ('paired', 1)
    assert bench.sync().status_code == 200


def test_a_pairing_over_a_moved_record_not_collected_puts_it_back(bench):
    move(bench)
    bench.clock.advance(60)
    bench.offer(NEW_CODE)
    assert bench.relay.pair_connector(ALEX, NEW_CODE, 'Shop').status == 201
    bench.clock.advance(SETTINGS.token_collection_s)
    bench.relay.tick()
    assert bench.connector_record()['moved']['to'] == HOME
    assert place_of(bench, token_of(bench.sync())) == HOME


def test_a_pairing_not_collected_yet_is_collected_after_the_move():
    bench = Bench(settings=SETTINGS)
    bench.offer()
    assert bench.relay.pair_connector(ALEX, CODE, 'Shop').status == 201
    assert move(bench).status == 200
    after = bench.restarted()                                  # an index read from the store
    answer = after.offer()
    assert answer.status_code == 200 and after.relay.read_token(after.token) == (CONNECTOR, HOME)
    assert after.sync().status_code == 200
    assert after.connector_record()['code_hash'] is None


def test_a_pairing_never_collected_is_undone_where_it_went():
    bench = Bench(settings=SETTINGS)
    bench.offer()
    bench.relay.pair_connector(ALEX, CODE, 'Shop')
    move(bench)
    bench.clock.advance(SETTINGS.token_collection_s)
    bench.relay.tick()
    assert prc.connector_name(HOME, CONNECTOR) not in bench.store.records
    assert bench.relay.printers(ALEX_AT_HOME).body['connectors'] == []


# -- the sync that is being answered ----------------------------------------------------------------

def test_a_held_sync_ends_at_the_move(bench):
    answers = []
    body = dict(bench.body(), hold=True)
    thread = threading.Thread(target=lambda: answers.append(bench.sync_body(body)))
    thread.start()
    bench.clock.wait_for_sleepers(1)
    move(bench)
    thread.join()                                  # no time passed
    answer = answers[0].get_json()
    assert place_of(bench, answer['token']) == HOME
    assert [p['printer'] for p in answer['printers']] == [bench.printer_id]
    assert bench.relay.printers(ALEX_AT_HOME).body['connectors'][0]['state'] == 'online'


def test_telemetry_of_a_token_from_before_is_the_other_configurations(bench):
    move(bench)
    body = {'connector': CONNECTOR, 'boot': 'b71c0e2a', 'platform': {'os': 'Linux'},
            'reports': [{'n': 1, 'at': '2026-11-28T18:02:09.880Z', 'event': 'computer_slept',
                         'level': 'info', 'fields': {}}]}
    answer = bench.client.post('/printer/connector/telemetry', json=body,
                               headers=bench.headers())
    assert answer.status_code == 200, answer.get_json()
    [line] = [fields for fields in bench.log.events('connector_request')
              if fields['route'] == 'telemetry']
    assert line['group'] == HOME


def test_a_sliced_file_sent_there_is_printed_with_the_old_token(bench):
    move(bench)
    bench.sync()
    sliced = sliced_file('0000beef')
    bench.files.add(sliced)
    sent = bench.relay.send(ALEX_AT_HOME, sliced)
    assert sent.status == 202, sent.body
    job = sent.body['delivery']['id']
    assert bench.sync().get_json()['job']['id'] == job
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    assert bench.ack(job).status_code == 200
