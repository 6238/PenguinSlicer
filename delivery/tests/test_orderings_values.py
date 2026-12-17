"""The table of required orderings, its row of the three values fetched for a printer's screen
(the several printers design, "The three values fetched for a printer's screen"): the page's
request waiting on one relay while the connector reaches the other, an answer reaching the
relay that did not ask, and Try again reaching an online connector. The real connector run
loop answers from its settings file; the page's request waits on a thread of its own on the
fake clock, as it waits on a request thread of the front server. Each test ends with no value
in a record, a line or the relays' hands."""

import json
import threading

import pytest

from orderings import World, values
from service_fakes import ALEX

#: The real seconds a test waits for the request's thread: a ceiling, reached only by a test
#: that is already failing.
CEILING_S = 10.0


class Fetch:
    """The page's `GET /api/printer/printers/<id>/values` on a thread of its own."""

    def __init__(self, bench, printer):
        self.answer = None
        self.thread = threading.Thread(target=self._run, args=(bench, printer), daemon=True)
        self.thread.start()
        bench.clock.wait_for_sleepers(1)

    def _run(self, bench, printer):
        self.answer = bench.relay.printer_values(ALEX, printer)

    def ended(self):
        self.thread.join(CEILING_S)
        assert not self.thread.is_alive(), 'the request never ended'
        return self.answer


def nowhere(world, typed):
    text = json.dumps([world.store.json(name) for name in world.store.records]) + \
        json.dumps([list(bench.log) for bench in world.relays()], default=str)
    for value in (typed['serial'], typed['address'], typed['access_code']):
        assert value not in text
        assert all(value not in bench.relay.values_in_hand() for bench in world.relays())


@pytest.fixture
def world(tmp_path):
    return World(tmp_path).paired()


def test_the_request_waits_on_relay_a_while_the_sync_reaches_relay_b(world):
    printer = world.added()
    a = world.relay
    world.deploy(overlap=True)                    # the connector now reaches B
    fetch = Fetch(a, printer)
    world.drive(world.relay.relay.settings.values_wait_s + 1)
    assert (fetch.ended().status, fetch.answer.body['code']) == (504, 'delivery.values_no_answer')
    assert world.lines('printer_values_dropped') == []        # B put no ask
    nowhere(world, values())


def test_the_ask_handed_out_by_a_and_the_connectors_answer_reaching_b(world):
    printer = world.added()
    a = world.relay
    b = world.deploy(overlap=True)
    world.route_to(a)
    fetch = Fetch(a, printer)
    real_answer = world.connector.relay.printer_values

    def to_b(*args, **kwargs):
        world.route_to(b)                         # the answer goes through the other relay
        return real_answer(*args, **kwargs)

    world.connector.relay.printer_values = to_b
    assert world.drive(10, lambda: b.log.events('printer_values_dropped'))
    assert [line['why'] for line in b.log.events('printer_values_dropped')] == ['no_ask']
    world.drive(world.relay.relay.settings.values_wait_s)
    assert fetch.ended().status == 504
    nowhere(world, values())


def test_try_again_reaching_an_online_connector_shows_the_values(world):
    printer = world.added()
    world.link.down_until = world() + 30          # the first ask finds no connector syncing
    first = Fetch(world.relay, printer)
    world.drive(world.relay.relay.settings.values_wait_s + 1)
    assert first.ended().status == 504
    world.link.down_until = None
    made = len(world.link.delivered)
    assert world.drive(90, lambda: any(path.endswith('/sync')        # back, after its waits
                                       for _m, path in world.link.delivered[made:]))
    again = Fetch(world.relay, printer)
    made = len(world.link.delivered)
    # The ask reaches the connector at its next sync, and its answer the relay: the event the
    # request's thread waits for (its own end is joined, never raced by the fake clock).
    assert world.drive(10, lambda: any(path.endswith('/printer-values')
                                       for _m, path in world.link.delivered[made:]))
    assert again.ended().status == 200, again.answer
    assert again.answer.body == values()
    nowhere(world, values())
