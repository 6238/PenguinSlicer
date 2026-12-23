"""Phase 5's item 7 with both halves together: a connector's process (harness/) with its held
sync on, talking to the contract's Relay through an in-process session, with both clocks fake.
The connector sends its held sync at the command `held`; the relay, holding it, sleeps on its
fake clock, and that sleep is where the test makes what ends it.

The shop is the one of `test_pairing_together.py`."""

import pytest

from test_pairing_together import Shop


class HoldingShop(Shop):
    """The shop, paired, its connector then started with the held sync on and its first sync
    made."""

    def __init__(self, tmp_path):
        super().__init__(tmp_path)
        self.paired()
        self.loop.end()
        self.opened = {'held_sync': True, 'rand': [0.3]}
        self.bodies = []
        self.opened['sends'] = lambda path, body: self.bodies.append((path, body))
        self.loop = self.start_connector()
        self.tick()

    def held(self, meanwhile):
        """The held sync sent, `meanwhile()` called once the relay holds it: what it does must
        end the hold. Returns the seconds the relay asked its clock for."""
        asked = []

        def sleep(seconds, stop):
            asked.append(seconds)
            until = self.wall.now() + seconds
            meanwhile()
            assert stop.is_set() or self.wall.now() >= until, 'the relay still holds the sync'
            return stop.is_set()

        self.wall.sleep = sleep
        try:
            assert self.loop.do('held')['ran'], 'the connector has no held sync to send'
        finally:
            del self.wall.sleep
        held_for, = asked
        return held_for


@pytest.fixture
def shop(tmp_path):
    return HoldingShop(tmp_path)


def test_the_connector_learns_that_the_relay_holds_from_its_first_sync(shop):
    (path, first), = shop.bodies
    assert path == '/printer/connector/sync' and not first.get('hold')
    assert shop.loop.do('held')['ran'] is False
    shop.tick()
    shop.held(shop.relay.stop)
    assert [body.get('hold') for _path, body in shop.bodies[1:]] == [True]


def test_a_send_during_a_held_sync_reaches_the_connector_at_once(shop):
    answers = []
    shop.tick()                                   # idle: the held sync goes out
    shop.held(lambda: answers.append(shop.send()))
    answer, = answers
    assert answer.status == 202
    delivery = answer.body['delivery']['id']
    assert shop.printer.started == [f'Gusset_Plate-20261128-1205-{delivery}.gcode.3mf']
    assert shop.relay_bench.record(delivery)['collected_at'] is not None
    held = [f['held_s'] for f in shop.relay_bench.log.events('connector_request')
            if f['route'] == 'sync' and f.get('held_s') is not None]
    assert held == [0]                            # answered the moment the send came


def test_an_idle_connectors_held_sync_is_answered_after_55_s_and_posted_again(shop):
    shop.tick()
    made = len(shop.bodies)

    def nothing_comes():
        for _ in range(11):                       # the main loop goes on meanwhile ...
            shop.tick(5)
        assert len(shop.bodies) == made + 1       # ... and posts no other sync

    assert shop.held(nothing_comes) == 55
    assert shop.loop.do('held')['ran'] is False
    shop.tick()                                   # the next held sync, at once
    shop.held(shop.relay.stop)
    assert len(shop.bodies) == made + 2


def test_a_deploy_answers_the_held_sync_and_the_connector_waits_its_random_time(shop):
    shop.tick()
    shop.held(shop.relay.stop)                    # the front server is asked to stop
    made = len(shop.bodies)
    shop.tick(2.9)
    assert shop.loop.do('held')['ran'] is False   # within its random wait of 3 s: nothing
    assert len(shop.bodies) == made
    shop.tick(0.2)
    assert len(shop.bodies) + shop.loop.do('held')['ran'] == made + 1
