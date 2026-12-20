"""A printer's three values fetched for its screen, the relay's side
(docs/specs/2026-12-15-several-printers-design-details.md, "The three values fetched for a
printer's screen"; contracts/relay-caller.md and contracts/connector-relay.md, To be built):
the ask in the next sync answer, a held sync answered at once, the answer handed to the waiting
request, `no_answer` at the wait's end on the fake clock, a connector without
`printer_values`, an answer for an ask this relay does not hold answered `404` with
`printer_values_dropped`, `delivery.connector_offline` and `delivery.values_no_answer` as
whole error reports, and the planted values kept nowhere.

The relay's call `printer_values(asker, printer)` finds the printer's record and its connector
and hands the rest to `printer_values.fetch`; these tests call `fetch` with the bench's paired
connector, its sync and its answer going through the real `connector_app`. Every value is made
up at run time."""

import json
import secrets
import threading

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import printer_values as pv

from service_fakes import AGENT, ALEX, CONNECTOR, GROUP, IDLE, Bench
from test_relay_outage import new_bench, paired, printer

#: The real seconds a test waits for a thread of its own: a ceiling, reached only by a test
#: that is already failing.
CEILING_S = 10.0
#: The bench's printer id and its connector's name, as the relay's call would give them.
PRINTER = 'p8e04c6a1d93b257f'
NAME = 'Shop'


def made_up_values():
    """A serial number, an IP address and an access code made up at run time, of the forms a
    printer's have."""
    return {'serial': '0938' + secrets.token_hex(6).upper(),
            'address': f'198.51.100.{secrets.randbelow(200) + 20}',
            'access_code': secrets.token_hex(4)}


class Fetch:
    """`printer_values.fetch` on a thread of its own, as a page's request waits on the front
    server's."""

    def __init__(self, bench, asker=ALEX, printer_id=PRINTER, connector=CONNECTOR):
        self.result = self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True,
                                       args=(bench.relay, asker, printer_id, connector))
        self.thread.start()

    def _run(self, relay, asker, printer_id, connector):
        try:
            self.result = pv.fetch(relay, asker, printer_id, connector, NAME)
        except Exception as error:      # noqa: BLE001 - the test reads it
            self.error = error

    def ended(self):
        self.thread.join(CEILING_S)
        assert not self.thread.is_alive(), 'the request never ended'
        return self.result


def asking(bench):
    """A request waiting on the fake clock, its ask made."""
    fetch = Fetch(bench)
    bench.clock.wait_for_sleepers(1)
    return fetch


def asked(bench, snapshot=IDLE):
    """The asks of the connector's next sync answer."""
    answer = bench.sync(snapshot)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json().get('values_asked')


def answer(bench, body, relay_bench=None):
    target = relay_bench or bench
    return target.client.post('/printer/connector/printer-values', headers=bench.headers(),
                              json=body)


def asked_lines(bench):
    return bench.log.events('printer_values_asked')


@pytest.fixture
def bench():
    return Bench().paired()


# -- the exchange ---------------------------------------------------------------------------

def test_the_ask_is_in_the_next_sync_answer_and_the_answer_reaches_the_request(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    assert ask['printer'] == PRINTER and pv.ASK_RE.fullmatch(ask['ask'])
    values = made_up_values()
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': values}) \
        .status_code == 204
    result = fetch.ended()
    assert (result.status, result.body) == (200, values)
    assert asked_lines(bench) == [{'group': GROUP, 'printer': PRINTER, 'connector': CONNECTOR,
                                   'user_key': ALEX.user_key, 'user_name': ALEX.user_name,
                                   'outcome': 'shown'}]
    assert asked(bench) is None                     # answered: no longer asked
    assert pv.values_in_hand() == frozenset()


def test_the_ask_is_given_at_every_sync_until_it_is_answered(bench):
    fetch = asking(bench)
    first, second = asked(bench), asked(bench)
    assert first == second and len(first) == 1
    answer(bench, {'ask': first[0]['ask'], 'printer': PRINTER, 'missing': True})
    fetch.ended()


def test_a_held_sync_is_answered_at_once_for_an_ask(bench):
    held = {}
    syncing = threading.Thread(target=lambda: held.update(
        answer=bench.sync(dict(IDLE, hold=True))), daemon=True)
    syncing.start()
    bench.clock.wait_for_sleepers(1)                # the sync is held
    fetch = Fetch(bench)
    syncing.join(CEILING_S)
    assert not syncing.is_alive(), 'the held sync was not answered for the ask'
    body = held['answer'].get_json()
    assert [ask['printer'] for ask in body['values_asked']] == [PRINTER]
    [line] = [f for f in bench.log.events('connector_request') if f.get('route') == 'sync'
              and f.get('held_s') is not None]
    assert line['held_s'] == 0
    answer(bench, {'ask': body['values_asked'][0]['ask'], 'printer': PRINTER,
                   'values': made_up_values()})
    assert fetch.ended().status == 200


def test_no_answer_within_the_wait_is_values_no_answer(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    bench.clock.advance(bench.relay.settings.values_wait_s)
    result = fetch.ended()
    assert result.status == 504
    assert result.body == {
        'code': 'delivery.values_no_answer', 'message': 'Shop did not answer.',
        'remedy': 'Try again in a moment.', 'retryable': True,
        'detail': f'ask {ask["ask"]} for printer {PRINTER} on connector {CONNECTOR} had no '
                  'answer within values_wait_s 15'}
    assert asked_lines(bench)[-1]['outcome'] == 'no_answer'
    assert asked(bench) is None


def test_an_answer_just_inside_the_wait_is_shown(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    bench.clock.advance(bench.relay.settings.values_wait_s - 1)
    values = made_up_values()
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': values}) \
        .status_code == 204
    assert fetch.ended().body == values


def test_the_wait_is_a_setting_with_15_seconds_by_default():
    assert RelaySettings().values_wait_s == 15.0
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, values_wait_s=0.25)).paired()
    fetch = asking(bench)
    bench.clock.advance(0.25)
    result = fetch.ended()
    assert result.status == 504 and result.body['detail'].endswith('values_wait_s 0.25')


def test_an_answer_after_the_wait_is_dropped(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    bench.clock.advance(bench.relay.settings.values_wait_s)
    assert fetch.ended().status == 504
    late = answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': made_up_values()})
    assert (late.status_code, late.get_json()) == (404, {'error': 'unknown ask'})
    assert bench.log.events('printer_values_dropped') == [
        {'group': GROUP, 'connector': CONNECTOR, 'printer': PRINTER, 'ask': ask['ask'],
         'why': 'no_ask'}]


def test_a_connector_without_printer_values_is_never_asked_and_answered_at_once_to_restart(bench):
    """A printer connector of before the update cannot be asked: the relay knows it, so it
    answers at once, naming who restarts the printer connector and where, never after a wait
    with "Try again in a moment.", which cannot help (the stage 2 review's F11)."""
    bench.agent = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
        name for name in AGENT['X-PenguinSlicer-Abilities'].split(',')
        if name != 'printer_values')})
    assert bench.sync().status_code == 200          # heard without the ability
    result = Fetch(bench).ended()                   # no sleeper: the fake clock never moves
    assert result.status == 409
    assert result.body == {
        'code': 'delivery.connector_needs_restart',
        'message': "The printer connector Shop needs a restart to take PenguinSlicer's update.",
        'remedy': 'Restart it on its computer, then try again.', 'retryable': False,
        'detail': f'printer {PRINTER} on connector {CONNECTOR} was not asked: the connector '
                  'does not list printer_values'}
    assert asked(bench) is None
    assert asked_lines(bench)[-1]['outcome'] == 'needs_restart'


def test_a_connector_that_does_not_hold_the_printer_ends_the_request_at_once(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'missing': True}) \
        .status_code == 204
    result = fetch.ended()
    assert result.status == 504
    assert result.body['message'] == 'Shop did not answer.'
    assert result.body['detail'].endswith('was answered: the connector does not hold the '
                                          'printer')


def test_an_answer_not_of_the_contracts_form_ends_the_request_without_a_value(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    values = made_up_values()
    values['extra'] = 'x'
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': values}) \
        .status_code == 204
    result = fetch.ended()
    assert result.status == 504
    assert result.body['detail'].endswith('was answered in a form the relay does not read')
    assert values['serial'] not in json.dumps(list(bench.log))


@pytest.mark.parametrize('body', [
    {'ask': 'v0000000000000001', 'printer': PRINTER, 'missing': True},
    {'printer': PRINTER, 'missing': True},
    {'ask': 'not an ask', 'printer': PRINTER, 'missing': True},
    [],
])
def test_an_answer_for_an_ask_this_relay_does_not_hold_is_404(bench, body):
    reply = answer(bench, body)
    assert (reply.status_code, reply.get_json()) == (404, {'error': 'unknown ask'})
    [dropped] = bench.log.events('printer_values_dropped')
    assert dropped['why'] == 'no_ask' and dropped['group'] == GROUP


def test_a_dropped_line_never_holds_a_text_sent_in_an_ids_place(bench):
    values = made_up_values()
    answer(bench, {'ask': values['serial'], 'printer': values['address'],
                   'values': values})
    [dropped] = bench.log.events('printer_values_dropped')
    assert set(dropped) == {'group', 'connector', 'why'}
    assert not any(value in json.dumps(list(bench.log)) for value in values.values())


def test_an_answer_for_another_printer_takes_nothing(bench):
    fetch = asking(bench)
    [ask] = asked(bench)
    assert answer(bench, {'ask': ask['ask'], 'printer': 'p0000000000000002',
                          'values': made_up_values()}).status_code == 404
    assert asked(bench) == [ask]                     # still waiting
    answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'missing': True})
    fetch.ended()


def test_an_offline_connector_is_connector_offline_at_once(bench):
    bench.clock.advance(bench.relay.settings.online_s + 1)
    result = pv.fetch(bench.relay, ALEX, PRINTER, CONNECTOR, NAME)
    assert result.status == 409
    assert result.body == {
        'code': 'delivery.connector_offline',
        'message': 'The printer connector Shop is offline.',
        'remedy': 'Start it, then press Add printer again.', 'retryable': True,
        'detail': f'connector {CONNECTOR} last synced 121 s ago, more than online_s 120'}
    assert asked_lines(bench)[-1]['outcome'] == 'not_connected'
    assert pv.asks_for(GROUP, CONNECTOR) == []


def test_a_connector_not_heard_since_the_start_is_connector_offline():
    bench = Bench().paired().restarted()
    result = pv.fetch(bench.relay, ALEX, PRINTER, CONNECTOR, NAME)
    assert result.status == 409
    assert result.body['detail'] == (f'connector {CONNECTOR} has not synced since the front '
                                     'server started')


def test_two_requests_for_one_printer_each_get_their_own_answer(bench):
    first = asking(bench)
    second = Fetch(bench)
    bench.clock.wait_for_sleepers(2)
    asks = asked(bench)
    assert len(asks) == 2 and len({a['ask'] for a in asks}) == 2
    given = [made_up_values(), made_up_values()]
    for ask, values in zip(asks, given):
        answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': values})
    assert sorted(json.dumps(f.ended().body, sort_keys=True) for f in (first, second)) == \
        sorted(json.dumps(v, sort_keys=True) for v in given)


def test_an_answer_reaching_another_relay_is_404_there_and_the_request_ends_no_answer(bench):
    other = bench.restarted()
    assert other.sync().status_code == 200          # the connector now syncs with relay B
    fetch = asking(bench)                            # relay A holds the request
    [ask] = pv.asks_for(GROUP, CONNECTOR, relay=bench.relay)
    assert pv.asks_for(GROUP, CONNECTOR, relay=other.relay) == []
    reply = answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': made_up_values()},
                   relay_bench=other)
    assert reply.status_code == 404
    assert [line['why'] for line in other.log.events('printer_values_dropped')] == ['no_ask']
    bench.clock.advance(bench.relay.settings.values_wait_s)
    assert fetch.ended().status == 504


# -- the planted values -----------------------------------------------------------------------

class SentryStandIn:
    """The front server's Sentry gate as the relay's lines meet it: each line, as it is
    written, with the never fields (`serial`, `address`, `access_code`) dropped at any depth
    and every value of the relay's `values_in_hand()` at that moment replaced."""

    NEVER = ('serial', 'address', 'access_code')

    def __init__(self, relay):
        self.records = []
        self._relay = relay
        self._log = relay._log_function
        relay._log_function = self

    def __call__(self, component, event, fields):
        self._log(component, event, fields)
        hand = sorted(self._relay.values_in_hand(), key=len, reverse=True)
        self.records.append(self._scrub({'event': event, **fields}, hand))

    def _scrub(self, value, hand):
        if isinstance(value, dict):
            return {k: self._scrub(v, hand) for k, v in value.items() if k not in self.NEVER}
        if isinstance(value, list):
            return [self._scrub(v, hand) for v in value]
        if isinstance(value, str):
            for held in hand:
                value = value.replace(held, '<in hand>')
        return value


def test_planted_values_never_kept(capfd, monkeypatch):
    """Planted values in the connector's answer and in an addition, and in the message of an
    exception raised while they pass, are in no store record, no line written, no printed
    output and no record of the Sentry stand-in; `values_in_hand()` holds them while they pass
    and nothing after."""
    bench = paired(new_bench())
    sentry = SentryStandIn(bench.relay)
    planted = []
    in_hand_seen = []

    # 1. In an addition: the values a user types for a printer, through the relay's call for
    # them (as built, the connection change of the group's printer).
    typed = made_up_values()
    planted += [typed['access_code'], typed['address']]
    change = bench.relay.connection_change(ALEX, printer(bench)['id'],
                                           {'access_code': typed['access_code'],
                                            'address': typed['address']})
    assert change.status == 202, change.body
    change_id = change.body['printer']['connection_change']['id']
    assert bench.sync().get_json()['connection_change']['id'] == change_id
    # The connector says it applied both: the change ends, and its values with it.
    assert bench.sync(dict(IDLE, connection_change={
        'id': change_id, 'results': {'access_code': 'applied', 'address': 'applied'},
        'other_serial_end': None})).status_code == 200
    assert not {typed['access_code'], typed['address']} & bench.relay.values_in_hand()

    # 1b. In an addition of a printer (`add_printer`, several printers' rule 1): in hand while
    # the call passes and while the relay holds them for the connector, gone once the
    # connector has collected the addition and reported it.
    added = made_up_values()
    planted += added.values()
    seen_in_call = []
    real_refusal = bench.relay._values_refusal

    def watched(values):
        seen_in_call.append(bench.relay.values_in_hand())
        return real_refusal(values)

    monkeypatch.setattr(bench.relay, '_values_refusal', watched)
    addition = bench.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', dict(added),
                                       'c' + '7' * 16)
    assert addition.status == 202, addition.body
    new_printer = addition.body['printer']
    assert seen_in_call and set(added.values()) <= seen_in_call[0]
    assert set(added.values()) <= bench.relay.values_in_hand()        # held for the connector
    handed = bench.sync_body(bench.body()).get_json()['connection_changes']
    assert [c['values'] for c in handed if c.get('add')] == [added]
    reported = dict(bench.body(), checking=[], connection_changes=[
        {'id': 'c' + '7' * 16, 'printer': new_printer, 'results': {'add': 'applied'},
         'existing': None}])
    assert bench.sync_body(reported).status_code == 200
    assert not set(added.values()) & bench.relay.values_in_hand()
    # An exception whose message holds them, raised while an addition's call passes.
    broken = made_up_values()
    planted += broken.values()

    def raising(values):
        raise ValueError(f'a fault with {values["serial"]} at {values["address"]}')

    monkeypatch.setattr(bench.relay, '_values_refusal', raising)
    with pytest.raises(ValueError):
        bench.relay.add_printer(ALEX, CONNECTOR, 'Bench H2S', dict(broken), 'c' + '8' * 16)
    assert not set(broken.values()) & bench.relay.values_in_hand()

    # 2. In the connector's answer: in hand while the answer is taken and while the request
    # gives them to the page.
    given = made_up_values()
    planted += given.values()
    real_hand_over, real_shown = pv._hand_over, pv._shown

    def hand_over(item, values):
        in_hand_seen.append(('answer', bench.relay.values_in_hand()))
        real_hand_over(item, values)

    def shown(values):
        in_hand_seen.append(('request', bench.relay.values_in_hand()))
        return real_shown(values)

    monkeypatch.setattr(pv, '_hand_over', hand_over)
    monkeypatch.setattr(pv, '_shown', shown)
    fetch = asking(bench)
    [ask] = asked(bench)
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': given}) \
        .status_code == 204
    assert fetch.ended().body == given
    for where, hand in in_hand_seen:
        assert set(given.values()) <= hand, where

    # 3. An exception whose message holds them, raised while the connector's answer is taken.
    faulty = made_up_values()
    planted += faulty.values()

    def raising_hand_over(item, values):
        raise ValueError(f'a fault with {values["serial"]} at {values["address"]} using '
                         f'{values["access_code"]}')

    monkeypatch.setattr(pv, '_hand_over', raising_hand_over)
    fetch = asking(bench)
    [ask] = asked(bench)
    assert answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': faulty}) \
        .status_code == 500
    [failed] = bench.log.events('connector_request_failed')
    assert pv.WITHHELD in failed['error'] and failed['exception_class'] == 'ValuesFault'
    bench.clock.advance(bench.relay.settings.values_wait_s)
    assert fetch.ended().status == 504

    # 4. An exception whose message holds them, raised while the request gives them.
    late = made_up_values()
    planted += late.values()
    monkeypatch.setattr(pv, '_hand_over', real_hand_over)

    def raising_shown(values):
        raise RuntimeError(f'the answer failed for {values["serial"]} {values["address"]} '
                           f'{values["access_code"]}')

    monkeypatch.setattr(pv, '_shown', raising_shown)
    fetch = asking(bench)
    [ask] = asked(bench)
    answer(bench, {'ask': ask['ask'], 'printer': PRINTER, 'values': late})
    fetch.ended()
    assert isinstance(fetch.error, pv.ValuesFault)
    assert fetch.error.__cause__ is None and fetch.error.__suppress_context__
    raised = str(fetch.error)

    # Nothing is kept or written anywhere.
    stored = b' '.join(bench.store.records.values()).decode('utf-8', 'replace')
    lines = json.dumps(list(bench.log), default=str)
    sent = json.dumps(sentry.records, default=str)
    printed = ''.join(capfd.readouterr())
    after = bench.relay.values_in_hand() | pv.values_in_hand()
    for value in planted:
        for where, text in (('store', stored), ('lines', lines), ('Sentry stand-in', sent),
                            ('printed output', printed), ('the fault', raised)):
            assert value not in text, f'{value} found in {where}'
        assert value not in after, f'{value} still in hand'
    assert asked_lines(bench) and len(bench.log) > 10


def test_a_fault_while_the_values_pass_names_its_kind_without_them():
    values = made_up_values()
    text = pv._withheld(KeyError(f'{values["serial"]}/{values["access_code"]}'),
                        values.values())
    assert text == f"KeyError: '{pv.WITHHELD}/{pv.WITHHELD}'"


def test_values_in_hand_never_raises(monkeypatch):
    monkeypatch.setattr(pv, '_passing', None)
    assert pv.values_in_hand() == frozenset()
