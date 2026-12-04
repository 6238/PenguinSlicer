"""Phase 5's item 7 with both halves together: the connector's real RelayClient and RunLoop,
its held sync on a thread of its own, talking to the contract's Relay through an
in-process session, with both clocks fake. The held sync sleeps on the relay's fake clock;
the test waits for it to reach its wait (an event), then makes what ends it.

The shop is the one of `test_pairing_together.py`."""

import threading

import pytest

from connector_fakes import StepExecutor
from test_pairing_together import Shop

#: A ceiling on a real wait for the held sync's thread to end, reached only by a test that
#: is already failing.
CEILING_S = 10.0


class OneHeldThread:
    """The held sync's runner of `run` (a thread of its own), which also says when the
    held sync it ran has ended."""

    def __init__(self):
        self.ended = threading.Event()
        self.threads = []

    def submit(self, fn):
        def run():
            try:
                fn()
            finally:
                self.ended.set()

        thread = threading.Thread(target=run, name='held-sync', daemon=True)
        self.threads.append(thread)
        thread.start()

    def wait(self):
        assert self.ended.wait(CEILING_S), 'the held sync never ended'
        for thread in self.threads:
            thread.join(CEILING_S)
        self.ended.clear()


@pytest.fixture
def shop(tmp_path):
    shop = Shop(tmp_path).paired()
    shop.runner = OneHeldThread()
    shop.loop.held_executor = shop.runner
    shop.jobs = StepExecutor()
    shop.loop.executor = shop.jobs
    return shop


def test_the_connector_learns_that_the_relay_holds_from_its_first_sync(shop):
    assert shop.loop.relay_holds is True


def test_a_send_during_a_held_sync_reaches_the_connector_at_once(shop):
    shop.tick()                                   # idle: the held sync goes out
    shop.wall.wait_for_sleepers(1)                # and the relay holds it
    answer = shop.send()
    assert answer.status == 202
    shop.runner.wait()
    delivery = answer.body['delivery']['id']
    assert shop.loop.running_job_id == delivery and len(shop.jobs.pending) == 1
    assert shop.relay_bench.record(delivery)['collected_at'] is not None
    syncs = [f for f in shop.relay_bench.log.events('connector_request') if f['route'] == 'sync']
    assert syncs[-1]['held_s'] == 0               # answered the moment the send came


def test_an_idle_connectors_held_sync_is_answered_after_55_s_and_posted_again(shop):
    shop.tick()
    shop.wall.wait_for_sleepers(1)
    made = len(shop.session.calls)
    shop.wall.advance(55)
    shop.runner.wait()
    assert shop.loop.held_in_flight is False
    shop.tick()                                   # the next held sync, at once
    shop.wall.wait_for_sleepers(1)
    assert len(shop.session.calls) == made + 1
    shop.relay.stop()                             # ends it, so nothing is left running
    shop.runner.wait()


def test_a_deploy_answers_the_held_sync_and_the_connector_waits_its_random_time(shop):
    shop.loop.rand = lambda: 0.3
    shop.tick()
    shop.wall.wait_for_sleepers(1)
    shop.relay.stop()                             # the front server is asked to stop
    shop.runner.wait()
    assert shop.loop.quiet_until == pytest.approx(shop.mono() + 3.0)
    made = len(shop.session.calls)
    shop.tick(2)
    assert len(shop.session.calls) == made        # within its random wait: nothing
