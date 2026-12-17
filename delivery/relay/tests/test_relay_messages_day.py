"""The day's ceiling on printer messages, per printer
(docs/specs/2026-12-15-several-printers-design-details.md, "What is kept where", "The day's
ceiling"; contracts/relay-caller.md, To be built, the line `printer_messages_day`), and
telemetry's `printer` read on the relay's side (contracts/connector-relay.md, To be built,
"Telemetry").

The count is kept per `(group, printer)` for a printer whose record is `added` (the relay's
`printer_added`, given to the telemetry's intake), and under the connector's own key for any
other id and for messages without one. The relay's memory only, on the fake clock: the
messages are handed to the intake as the telemetry route hands them, and one test goes through
the route."""

import json
import os
from datetime import datetime, timezone

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import telemetry as tm
from service_fakes import AGENT, CONNECTOR, GROUP, OTHER_CONNECTOR, OTHER_GROUP, START, Bench

HEAD = {'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
        'runtime': 'CPython 3.12.7'}
P1, P2 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f'
UNLISTED = 'p0000000000000003'
EXAMPLE = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'contracts', 'examples',
                       'to-be-built', 'relay-caller', 'log-line-printer-messages-day.json')


def entry(seq, printer=None):
    sent = {'seq': seq, 'at': '2026-11-28T18:12:41.204Z', 'bytes': 30,
            'message': {'print': {'command': 'push_status', 'sequence_id': str(seq)}}}
    if printer is not None:
        sent['printer'] = printer
    return sent


SIZE = tm.compact_size(entry(10, P1))


class Sender:
    """One paired connector's printer messages, its `seq` rising across its printers."""

    def __init__(self, bench, connector=CONNECTOR, group=GROUP):
        self.bench, self.connector, self.group, self.seq = bench, connector, group, 9

    def send(self, *printers):
        entries = []
        for printer in printers:
            self.seq += 1
            entries.append(entry(self.seq, printer))
        self.bench.relay.telemetry.take(connector=self.connector, boot='b71c0e2a', head=HEAD,
                                        reports=[], group=self.group, address='203.0.113.7',
                                        printer_messages=entries)


def added(*printers):
    return lambda group, connector, printer: (group, printer) in {
        (GROUP, p) for p in printers} | {(OTHER_GROUP, p) for p in printers}


def written(bench):
    return [(fields['connector'], fields.get('printer'))
            for comp, event, fields in bench.log if event == 'printer_message']


def day_lines(bench):
    return bench.log.events('printer_messages_day')


def iso(seconds):
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def bench_with(ceiling_messages=2, printers=(P1, P2)):
    bench = Bench(settings=RelaySettings(
        end_settle_s=0.0, telemetry_printer_message_day_bytes=ceiling_messages * SIZE))
    bench.relay.telemetry.printer_added = added(*printers)
    return bench


def next_hour(bench):
    """The clock moved to the next whole UTC hour, and the relay's round run."""
    bench.clock.advance(3600 - bench.clock.now() % 3600 + 0.1)
    bench.relay.tick()


# -- the count per printer ----------------------------------------------------------------------

def test_one_printer_at_its_ceiling_cuts_nothing_of_another_printer_or_connector():
    bench = bench_with()
    shop = Sender(bench)
    shop.send(P1, P1, P1)                                       # the third is past P1's ceiling
    shop.send(P2, P2)
    other = Sender(bench, OTHER_CONNECTOR, OTHER_GROUP)
    other.send(P1, P1)                                          # P1's id in another group
    assert written(bench) == [(CONNECTOR, P1)] * 2 + [(CONNECTOR, P2)] * 2 + \
        [(OTHER_CONNECTOR, P1)] * 2


def test_messages_under_an_id_without_an_added_record_count_under_the_connectors_key():
    bench = bench_with(ceiling_messages=3, printers=(P1,))
    shop = Sender(bench)
    shop.send(UNLISTED, None, 'not an id', UNLISTED)            # one count of three
    shop.send(P1, P1, P1)                                       # its own, whole
    assert written(bench) == [(CONNECTOR, UNLISTED), (CONNECTOR, None), (CONNECTOR, None),
                              (CONNECTOR, P1), (CONNECTOR, P1), (CONNECTOR, P1)]


def test_without_a_record_check_every_message_counts_under_its_connector():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0,
                                         telemetry_printer_message_day_bytes=2 * SIZE))
    assert bench.relay.telemetry.printer_added(GROUP, CONNECTOR, P1) is False
    Sender(bench).send(P1, P2, P1)
    assert written(bench) == [(CONNECTOR, P1), (CONNECTOR, P2)]


def test_a_count_after_a_new_relays_start_begins_at_nothing_with_its_new_counted_since():
    bench = bench_with()
    Sender(bench).send(P1, P1)
    bench.clock.advance(60)
    after = bench.restarted()
    after.relay.telemetry.printer_added = added(P1, P2)
    Sender(after).send(P1)                                      # a new relay: taken
    assert written(after) == [(CONNECTOR, P1)]
    next_hour(after)
    [line] = day_lines(after)
    assert (line['bytes_today'], line['capped'], line['counted_since']) == (
        SIZE, False, iso(START + 60))


# -- the line ----------------------------------------------------------------------------------

def test_the_line_is_written_once_an_hour_for_each_printer_that_sent_in_that_hour():
    bench = bench_with(ceiling_messages=10)
    shop = Sender(bench)
    shop.send(P1, P2, P1, None)
    bench.relay.tick()
    assert day_lines(bench) == []                               # the hour is not over
    next_hour(bench)
    assert day_lines(bench) == [
        {'group': GROUP, 'connector': CONNECTOR, 'printer': None, 'bytes_today':
         tm.compact_size(entry(13)), 'ceiling': 10 * SIZE, 'capped': False,
         'counted_since': iso(START)},
        {'group': GROUP, 'connector': CONNECTOR, 'printer': P1, 'bytes_today': 2 * SIZE,
         'ceiling': 10 * SIZE, 'capped': False, 'counted_since': iso(START)},
        {'group': GROUP, 'connector': CONNECTOR, 'printer': P2, 'bytes_today': SIZE,
         'ceiling': 10 * SIZE, 'capped': False, 'counted_since': iso(START)}]
    bench.relay.tick()
    next_hour(bench)
    assert len(day_lines(bench)) == 3                           # nothing sent: no line
    shop.send(P2)
    next_hour(bench)
    assert [(l['printer'], l['bytes_today']) for l in day_lines(bench)[3:]] == [(P2, 2 * SIZE)]


def test_the_line_is_written_once_when_a_printer_reaches_the_ceiling():
    bench = bench_with()
    shop = Sender(bench)
    shop.send(P1, P1)
    assert day_lines(bench) == []                               # at the ceiling, none past it
    shop.send(P1, P1, P1)
    [line] = day_lines(bench)
    assert (line['printer'], line['bytes_today'], line['capped']) == (P1, 2 * SIZE, True)
    next_hour(bench)
    assert [l['capped'] for l in day_lines(bench)] == [True, True]


def test_a_new_utc_day_counts_from_nothing_since_the_days_start():
    bench = bench_with()
    shop = Sender(bench)
    shop.send(P1, P1, P1)
    midnight = (START // 86400 + 1) * 86400
    bench.clock.advance(midnight - START + 30)
    bench.relay.tick()
    # The hour that ended the day is written with the day's count, before it starts again.
    assert [(l['bytes_today'], l['capped']) for l in day_lines(bench)][-1] == (2 * SIZE, True)
    shop.send(P1)
    assert written(bench)[-1] == (CONNECTOR, P1)
    next_hour(bench)
    last = day_lines(bench)[-1]
    assert (last['bytes_today'], last['counted_since']) == (SIZE, iso(midnight))


def test_the_line_has_the_contracts_fields_in_order():
    with open(EXAMPLE, encoding='utf-8') as handle:
        example = json.load(handle)
    bench = bench_with()
    Sender(bench).send(P1)
    next_hour(bench)
    [line] = day_lines(bench)
    assert list(line) == list(example['fields'])
    assert [comp for comp, event, _f in bench.log if event == 'printer_messages_day'] == \
        ['relay']


def test_the_near_ceiling_line_names_the_printer_it_counts():
    bench = bench_with(ceiling_messages=10)
    Sender(bench).send(*[P1] * 9)
    [near] = bench.log.events('printer_messages_near_ceiling')
    assert (near['printer'], near['bytes_today']) == (P1, 9 * SIZE)


def test_a_full_days_line_names_the_printer_whose_messages_it_dropped():
    bench = bench_with()
    Sender(bench).send(P1, P1, P1, P1)
    bench.clock.advance(86400)
    bench.relay.tick()
    [day] = bench.log.events('telemetry_day_full')
    assert (day['connector'], day['scope'], day['count'], day['printer']) == (
        CONNECTOR, 'printer_messages', 2, P1)


# -- telemetry's printer, through the route ---------------------------------------------------

def post(bench, sent):
    headers = dict(AGENT, Authorization=f'Bearer {bench.token}')
    answer = bench.client.post('/printer/connector/telemetry', headers=headers, json=sent)
    assert answer.status_code == 200, answer.get_json()
    return answer


def test_a_printer_id_on_a_message_and_on_a_printer_event_is_on_its_line():
    bench = bench_with(ceiling_messages=10).paired()
    post(bench, {'connector': CONNECTOR, 'boot': 'b71c0e2a', 'platform': HEAD,
                 'reports': [{'n': 1, 'at': '2026-11-28T18:12:40.512Z',
                              'event': 'printer_connecting', 'level': 'info',
                              'fields': {'printer': P2, 'attempt': 4}},
                             {'n': 2, 'at': '2026-11-28T18:12:40.600Z',
                              'event': 'printer_connecting', 'level': 'info',
                              'fields': {'printer': 'not an id', 'attempt': 5}}],
                 'printer_messages': [entry(1, P1), entry(2, 'p12')]})
    connecting = bench.log.events('printer_connecting')
    assert [(f.get('printer'), f['attempt']) for f in connecting] == [(P2, 4), (None, 5)]
    assert bench.log.events('telemetry_unknown') == []          # the field is the relay's
    assert written(bench) == [(CONNECTOR, P1), (CONNECTOR, None)]


@pytest.mark.parametrize('event', sorted(tm.PRINTER_EVENTS))
def test_every_printer_event_of_the_contract_carries_the_printer(event):
    assert event in tm.EVENTS
