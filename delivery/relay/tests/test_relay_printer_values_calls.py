"""The relay's calls into unit 2V's module for a printer's three values
(contracts/relay-caller.md, To be built: `printer_values(asker, printer)`): the call's rate limit
and record check before `printer_values.fetch`, the sync answer's asks of this relay only, no
sync held while an ask waits, and the day's ceiling told which printers are `added`.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock."""

import threading

import pytest

from penguin_delivery_relay import Asker, RelaySettings
from penguin_delivery_relay import printer_values as pv

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, OTHER_GROUP, Bench

CEILING_S = 10.0


@pytest.fixture
def bench():
    return Bench().paired()


def test_the_call_refuses_a_printer_not_added_in_the_askers_group(bench):
    elsewhere = Asker(ALEX.user_key, ALEX.user_name, OTHER_GROUP)
    for asker, printer in ((ALEX, 'p0000000000000000'), (elsewhere, bench.printer_id)):
        answer = bench.relay.printer_values(asker, printer)
        assert answer.status == 404
        assert answer.body['code'] == 'delivery.printer_unknown'


def test_the_call_counts_toward_the_users_questions_about_the_printer(bench):
    settings = RelaySettings(end_settle_s=0.0, status_per_minute=1, values_wait_s=0.0)
    bench = Bench(settings=settings).paired()
    bench.relay.printer_values(ALEX, bench.printer_id)
    answer = bench.relay.printer_values(ALEX, bench.printer_id)
    assert answer.status == 429 and answer.body['code'] == 'delivery.rate_limited'


def test_the_call_hands_the_record_and_its_connector_to_fetch(bench, monkeypatch):
    seen = []
    monkeypatch.setattr(pv, 'fetch', lambda relay, asker, printer, connector, name:
                        seen.append((relay, asker, printer, connector, name)) or 'fetched')
    assert bench.relay.printer_values(ALEX, bench.printer_id) == 'fetched'
    assert seen == [(bench.relay, ALEX, bench.printer_id, CONNECTOR, 'Shop')]


def test_the_sync_answer_names_only_this_relays_asks(bench, monkeypatch):
    calls = []
    monkeypatch.setattr(pv, 'asks_for', lambda group, connector, relay=None:
                        calls.append(relay) or [])
    assert bench.sync().status_code == 200
    assert calls == [bench.relay]


def test_no_sync_is_held_while_an_ask_waits(bench, monkeypatch):
    monkeypatch.setattr(pv, 'asks_for', lambda group, connector, relay=None:
                        [{'ask': 'v' + '0' * 16, 'printer': bench.printer_id}])
    answered = []
    thread = threading.Thread(target=lambda: answered.append(bench.sync(dict(IDLE, hold=True))),
                              daemon=True)
    thread.start()
    thread.join(CEILING_S)
    assert answered and answered[0].get_json()['values_asked']


def test_the_days_ceiling_is_told_which_printers_are_added(bench):
    added = bench.relay.telemetry.printer_added
    assert added(GROUP, CONNECTOR, bench.printer_id) is True
    assert added(GROUP, CONNECTOR, 'p0000000000000000') is False
    assert added(OTHER_GROUP, CONNECTOR, bench.printer_id) is False
    bench.relay.remove_printer(ALEX, bench.printer_id)
    assert added(GROUP, CONNECTOR, bench.printer_id) is False
