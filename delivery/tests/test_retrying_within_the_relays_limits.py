"""The connector retrying from its first wait of 1 s stays inside the relay's counts a minute
(README-details.md, "Retrying"): what a connector asks for while nothing answers it, held
against the relay's figures (RelaySettings). Every draw of the connector's is at its lowest,
so every wait is at its shortest."""

import pytest
import requests

import fake_clocks
import settings_folder
from harness import Connector, ProcessShop
from link_faults import BASE
from penguin_delivery_relay import RelaySettings
from service_fakes import CONNECTOR, GROUP

SETTINGS = RelaySettings()


def most_in_a_minute(times):
    return max(sum(1 for t in times if start <= t < start + 60.0) for start in times)


def times_of(shop, *exchanges):
    return [at for at, name in shop.link.calls if name in exchanges]


@pytest.mark.parametrize('failing', ['download', 'start', 'ack'])
def test_a_request_of_a_delivery_that_fails_every_time_stays_inside_its_count(tmp_path, failing):
    shop = ProcessShop(tmp_path, rand=(0.0,))
    shop.online()
    shop.link.calls.clear()
    shop.link.inject(failing, *['timeout'] * 200)
    shop.send()
    shop.drive(600)
    limit = (SETTINGS.downloads_per_address_per_minute if failing == 'download'
             else SETTINGS.connector_requests_per_minute)
    times = times_of(shop, failing)
    assert len(times) > 3
    # The start gate and the acknowledgement share one count, so two such side by side fit too.
    assert 2 * most_in_a_minute(times) <= limit
    assert most_in_a_minute(times_of(shop, 'sync')) <= SETTINGS.syncs_per_minute


class Unanswered:
    """A PenguinSlicer that answers the first `answered` requests with reports, and no other
    request."""

    def __init__(self, clock, answered):
        self.clock, self.answered, self.times = clock, answered, {'sync': [], 'telemetry': []}

    def _send(self, _method, url, json=None, **_asked):
        kind = url.rsplit('/', 1)[-1]
        self.times[kind].append(self.clock())
        if kind == 'telemetry' and len(self.times[kind]) <= self.answered:
            return Accepted(json['reports'][-1]['n'])
        raise requests.ConnectionError('Connection refused')


class Accepted:
    status_code, headers = 200, {}

    def __init__(self, through):
        self.content = b'{"accepted_through": %d}' % through

    def iter_content(self, _size):
        return [self.content]


@pytest.mark.parametrize('answered_first', [0, 1, 4, 7])
def test_syncs_and_reports_stay_inside_their_counts_when_answers_stop(tmp_path, answered_first):
    """Reports go at most every 10 s while they are answered and are retried from 1 s once they
    fail: whatever number of answered requests come before the failures, no minute holds more
    than the relay's 12 requests of one connector."""
    settings_folder.save(settings_folder.Settings(
        backend_url=BASE, connector_id=CONNECTOR, token='a-made-up-token',
        pairing={'group': GROUP, 'paired_at': '2026-11-28T18:00:00Z'}), tmp_path / 'config.toml')
    clock = fake_clocks.FakeClock()
    unanswered = Unanswered(clock, answered_first)
    connector = Connector(tmp_path, unanswered, now=clock, wall=clock, sleep=clock.sleep,
                          printers=[], rand=[0.0],
                          reports={'boot': 'b71c0e2a', 'platform': {'os': 'Linux'}})
    while clock() < 1000.0 + 240.0:
        connector.tick()
        clock.advance(0.5)
    reports, syncs = unanswered.times['telemetry'], unanswered.times['sync']
    assert len(reports) > answered_first + 5 and len(syncs) > 5
    assert most_in_a_minute(reports) <= SETTINGS.telemetry_requests_per_minute
    assert most_in_a_minute(syncs) <= SETTINGS.syncs_per_minute
