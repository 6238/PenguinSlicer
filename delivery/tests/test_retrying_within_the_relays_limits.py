"""The connector retrying from its first wait of 1 s stays inside the relay's counts a minute
(README-details.md, "Retrying"): the connector's waits (retrying.py, telemetry.py) against the
relay's figures (RelaySettings) and its own counter (limits.RateLimiter). Every draw is at its
lowest, so every wait is at its shortest."""

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import retrying
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.relay_client import RelayUnreachable
from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay.limits import Limit, RateLimiter

from connector_fakes import FakeClock, FakeRelay

SETTINGS = RelaySettings()


def most_in_a_minute(times):
    return max(sum(1 for t in times if start <= t < start + 60.0) for start in times)


def failing_request(seconds=3600.0):
    """The times of the attempts of one request that fails every time, the shortest waits."""
    times, wait = [0.0], retrying.FIRST_WAIT_S
    while times[-1] < seconds:
        times.append(times[-1] + retrying.spread(wait, 0.0))
        wait = retrying.next_wait(wait)
    return times


def test_one_failing_request_stays_inside_every_count_a_minute_it_meets():
    # The sync, an acknowledgement, the start gate, a download: each retried on its own.
    most = most_in_a_minute(failing_request())
    assert most == 10
    assert most <= min(SETTINGS.syncs_per_minute, SETTINGS.connector_requests_per_minute,
                       SETTINGS.downloads_per_address_per_minute)


def test_an_acknowledgement_and_the_start_gate_failing_together_stay_inside_their_count():
    # The two share the relay's 60 a minute of the start gate, the acknowledgement and the
    # ping; two failing sequences side by side, shifted by any part of a second.
    for shift in (0.0, 0.3, 0.7):
        times = failing_request() + [t + shift for t in failing_request()]
        assert most_in_a_minute(sorted(times)) <= SETTINGS.connector_requests_per_minute


def counted(times, limit):
    """How many of the requests at `times` the relay's own counter refuses."""
    clock = FakeClock()
    limiter = RateLimiter(clock)
    refused = 0
    for t in times:
        clock.now = 1000.0 + t
        refused += limiter.hit('telemetry', 'connector', limit) is not None
    return refused


@pytest.mark.parametrize('answered_first', range(0, 8))
def test_telemetry_answered_then_failing_is_never_refused_for_its_count(tmp_path, answered_first):
    """Telemetry sends at most every 10 s while it is answered and retries from 1 s once it
    fails: whatever number of answered requests come before the failures, no minute holds
    more than the relay's 12 requests of one connector."""
    relay = FakeRelay(token='a-token')
    relay.telemetry_answers = ([('accepted', None)] * answered_first
                               + [RelayUnreachable('no answer')] * 100)
    config = cfg.ConnectorConfig(backend_url='https://relay.test', token='a-token',
                                 path=str(tmp_path / 'config.toml'))
    clock = FakeClock()
    telemetry = tm.Telemetry(relay, config, clock=clock, wall=clock, rand=lambda: 0.0,
                             boot='b0', platform={})
    times = []
    while clock() < 1000.0 + 240.0:
        if not telemetry.pending():
            telemetry.note('computer_slept', slept_s=1)
        if telemetry.send_due():
            times.append(clock() - 1000.0)
        clock.advance(0.1)
    limit = Limit(SETTINGS.telemetry_requests_per_minute, 60.0)
    assert len(times) > answered_first + 10
    assert most_in_a_minute(times) == (11 if answered_first else 10)
    assert most_in_a_minute(times) <= SETTINGS.telemetry_requests_per_minute
    assert counted(times, limit) == 0
