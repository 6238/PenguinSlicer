"""The moment of the relay's last tick (contracts/relay-caller.md, "What the front server's
Sentry sender reads"): `last_tick_at`, in the caller's clock's seconds, moved by each tick
that finished without an exception and left as it was by one that raised, so that the front
server's failure check can tell rounds that stopped from rounds that go on."""

import pytest

from service_fakes import Bench


def test_no_tick_yet_is_none():
    assert Bench().relay.last_tick_at is None


def test_each_finished_tick_moves_it_to_the_clocks_moment():
    bench = Bench()
    bench.relay.tick()
    first = bench.clock.now()
    assert bench.relay.last_tick_at == first
    bench.clock.advance(5)
    bench.relay.tick()
    assert bench.relay.last_tick_at == first + 5


def test_a_tick_that_raises_leaves_it_where_it_was():
    bench = Bench()
    bench.relay.tick()
    before = bench.relay.last_tick_at

    def broken():
        raise RuntimeError('a fault in the round')

    bench.relay.engine.tick = broken
    bench.clock.advance(5)
    with pytest.raises(RuntimeError):
        bench.relay.tick()
    assert bench.relay.last_tick_at == before


def test_a_round_of_a_relay_stood_down_is_a_finished_tick():
    bench = Bench()
    bench.relay.stand_down()
    bench.relay.tick()
    assert bench.relay.last_tick_at == bench.clock.now()


def test_the_relays_own_thread_moves_it_and_a_failed_round_does_not():
    bench = Bench(start=False)
    bench.relay.start()
    bench.clock.wait_for_sleepers(1)
    bench.clock.round(5)
    finished = bench.clock.now()
    assert bench.relay.last_tick_at == finished

    def broken():
        raise RuntimeError('a fault in the round')

    bench.relay.engine.tick = broken
    bench.clock.round(5)
    bench.relay.stop()
    assert bench.relay.last_tick_at == finished
    assert bench.log.events('tick_failed')
