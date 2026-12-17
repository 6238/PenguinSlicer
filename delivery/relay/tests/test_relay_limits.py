"""Phase 5's item 12: the limits on the rate of requests, counted for each signed-in user on
the page's calls and for each connector (by connector id) on the connector's routes; the offer of a
pairing code, which has neither, for the whole relay and for the address it came from.

Every limit is reached on the fake clock and lifts when its minute has passed. The figures
are `RelaySettings`' fields; a test that needs a small one sets it."""

import pytest

from penguin_delivery_relay import Asker, RelaySettings
from penguin_delivery_relay.limits import PRUNE_ABOVE, Limit, RateLimiter, address_key

from relay_fakes import FakeClock
from service_fakes import (AGENT, ALEX, CODE, CONNECTOR, GROUP, IDLE, OTHER_GROUP,
                           SAM, Bench, sliced_file)

OTHER_CODE = 'C7NRE0H8'
SECOND_CONNECTOR = 'd00000000000000a1'
#: A user of the second group, with its own printer and connector.
RIO = Asker('7b2e4c1a3d9f6e5c0a8b3456', 'Rio Park', OTHER_GROUP)


def answers(call, times):
    return [call().status for _ in range(times)]


# -- the page's calls: each user has an allowance of their own ------------------------------

@pytest.mark.parametrize('limit, message', [
    ('status', 'Too many questions about the printer.'),
    ('progress', 'Too many questions about your print.'),
    ('changes', 'Too many sends and other changes to the printer.'),
])
def test_two_users_of_one_group_each_have_their_own_allowance(limit, message):
    bench = Bench(settings=RelaySettings(status_per_minute=3, progress_per_minute=3,
                                         changes_per_minute=3))
    bench.paired()
    bench.clock.advance(60)                 # the bench's own pairing counted as a change
    jobs = {}
    if limit == 'progress':
        jobs[ALEX] = bench.send(ALEX)
        bench.relay.cancel(ALEX, jobs[ALEX])
        jobs[SAM] = bench.send(SAM, sliced_file('6f3c9d20', user=SAM))
    ask = {
        'status': lambda asker: bench.relay.printer(asker),
        'progress': lambda asker: bench.relay.delivery(asker, jobs[asker]),
        # A rename that changes nothing answers 200 and is still a change counted.
        'changes': lambda asker: bench.relay.rename_connector(asker, CONNECTOR, 'Shop'),
    }[limit]
    for _ in range(3):
        assert ask(ALEX).status != 429
    refused = ask(ALEX)
    assert refused.status == 429
    assert refused.body['code'] == 'delivery.rate_limited'
    assert refused.body['message'] == message
    assert refused.body['remedy'] == 'Wait a minute, then try again.'
    assert refused.headers == {'Retry-After': '60'}
    # The other user of the same group is not touched by it.
    assert ask(SAM).status != 429
    # The limit lifts when the minute has passed, and only then.
    bench.clock.advance(59)
    assert ask(ALEX).status == 429
    bench.clock.advance(1)
    assert ask(ALEX).status != 429


def test_sends_cancels_stop_followings_and_the_printers_writes_share_one_allowance():
    bench = Bench(settings=RelaySettings(changes_per_minute=5))
    bench.paired()                                       # 1, the pairing with a right code
    job = bench.send()                                   # 2
    assert bench.relay.cancel(ALEX, job).status == 200   # 3
    assert bench.relay.stop_following(ALEX, job).status == 409   # 4, refused but counted
    assert bench.relay.rename_connector(ALEX, CONNECTOR, 'Shop').status == 200        # 5
    refused = bench.relay.remove_printer(ALEX, bench.printer_id)
    assert refused.status == 429 and refused.body['code'] == 'delivery.rate_limited'


def test_wrong_codes_past_a_users_limit_are_refused_for_that_user_only():
    bench = Bench(settings=RelaySettings(wrong_codes_per_minute=2))
    assert answers(lambda: bench.relay.pair_connector(ALEX, 'ZZZZZZZZ', 'Shop'), 2) == [404, 404]
    refused = bench.relay.pair_connector(ALEX, 'ZZZZZZZZ', 'Shop')
    assert refused.status == 429
    assert refused.body['message'] == 'Too many wrong codes.'
    assert refused.body['remedy'] == 'Wait a minute, then try again.'
    assert bench.relay.pair_connector(SAM, 'ZZZZZZZZ', 'Shop').status == 404
    bench.clock.advance(60)
    assert bench.relay.pair_connector(ALEX, 'ZZZZZZZZ', 'Shop').status == 404


def test_a_wait_of_up_to_half_a_minute_is_named_in_seconds():
    bench = Bench(settings=RelaySettings(wrong_codes_per_minute=1))
    bench.relay.pair_connector(ALEX, 'ZZZZZZZZ', 'Shop')
    bench.clock.advance(35)
    refused = bench.relay.pair_connector(ALEX, 'ZZZZZZZZ', 'Shop')
    assert refused.headers == {'Retry-After': '25'}
    assert refused.body['remedy'] == 'Wait 25 seconds, then try again.'


# -- the connector's routes: each connector has an allowance of its own ---------------------------

def two_connectors(settings):
    """One relay with two groups paired, each with its own connector, both synced once."""
    bench = Bench(settings=settings)
    bench.paired()
    first = bench.token
    assert bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR, name='Lab X1').status_code == 404
    assert bench.relay.pair_connector(RIO, OTHER_CODE, 'Lab').status == 201
    assert bench.offer(code=OTHER_CODE, connector=SECOND_CONNECTOR, name='Lab X1').status_code == 200
    second = bench.token
    bench.token = first
    return bench, first, second


def test_two_connectors_each_have_their_own_allowance_of_syncs():
    bench, first, second = two_connectors(RelaySettings(syncs_per_minute=3))
    assert bench.relay.read_token(second) == (SECOND_CONNECTOR, OTHER_GROUP)
    # The first connector's sync in `paired` counted one of its three.
    assert [bench.sync(token=first).status_code for _ in range(2)] == [200, 200]
    refused = bench.sync(token=first)
    assert refused.status_code == 429
    assert refused.headers['Retry-After'] == '60'
    assert [bench.sync(token=second).status_code for _ in range(3)] == [200, 200, 200]
    assert bench.sync(token=second).status_code == 429
    bench.clock.advance(60)
    assert bench.sync(token=first).status_code == 200
    assert bench.sync(token=second).status_code == 200


def test_two_connectors_each_have_their_own_allowance_of_other_requests():
    bench, first, second = two_connectors(RelaySettings(connector_requests_per_minute=2))

    def ping(token):
        return bench.client.get('/printer/connector/ping',
                                headers=dict(AGENT, Authorization=f'Bearer {token}'))

    assert [ping(first).status_code for _ in range(3)] == [200, 200, 429]
    assert [ping(second).status_code for _ in range(3)] == [200, 200, 429]
    bench.clock.advance(60)
    assert ping(first).status_code == 200


def test_a_connectors_syncs_and_its_other_requests_are_counted_apart():
    bench = Bench(settings=RelaySettings(syncs_per_minute=2,
                                         connector_requests_per_minute=2))
    bench.paired()                                        # one sync
    assert bench.sync().status_code == 200
    assert bench.sync().status_code == 429
    ping = bench.client.get('/printer/connector/ping', headers=bench.headers())
    assert ping.status_code == 200


def test_a_token_that_does_not_verify_is_counted_for_its_address_not_a_connector():
    bench = Bench(settings=RelaySettings(syncs_per_minute=2))
    bench.paired()
    for _ in range(2):
        assert bench.sync(token='forged').status_code == 401
    assert bench.sync(token='forged').status_code == 429
    # The paired connector, behind another address, still syncs.
    other = bench.client.post('/printer/connector/sync', json=IDLE, headers=bench.headers(),
                              environ_base={'REMOTE_ADDR': '10.0.0.9'})
    assert other.status_code == 200


# -- the offer of a pairing code: the whole relay, and each address -------------------------

def offer_from(bench, address, code=CODE, connector=CONNECTOR):
    return bench.client.post('/printer/connector/pair', json={'code': code, 'connector': connector},
                             headers=AGENT, environ_base={'REMOTE_ADDR': address})


def test_one_address_past_its_offers_does_not_use_up_the_whole_relays():
    """A stranger offering without pause from one address is refused after ten a minute,
    and those refusals count nothing toward the relay's sixty: every other address still
    offers."""
    bench = Bench()
    for _ in range(10):
        assert offer_from(bench, '203.0.113.7').status_code == 404
    for _ in range(200):
        assert offer_from(bench, '203.0.113.7').status_code == 429
    for number in range(5):
        for _ in range(10):
            assert offer_from(bench, f'198.51.100.{number}').status_code == 404


def test_the_whole_relay_stops_at_sixty_offers_a_minute_and_lifts_after_it():
    bench = Bench()
    for number in range(6):
        for _ in range(10):
            assert offer_from(bench, f'198.51.100.{number}').status_code == 404
    refused = offer_from(bench, '198.51.100.200')
    assert refused.status_code == 429
    assert refused.headers['Retry-After'] == '60'
    assert [line['code'] for line in bench.log.events('connector_request')
            if line['status'] == 429] == ['rate_limited']
    bench.clock.advance(60)
    assert offer_from(bench, '198.51.100.200').status_code == 404


def test_an_address_past_its_ten_offers_is_refused_while_another_passes_and_both_lift():
    bench = Bench()
    for _ in range(10):
        assert offer_from(bench, '203.0.113.7').status_code == 404
    assert offer_from(bench, '203.0.113.7').status_code == 429
    assert offer_from(bench, '203.0.113.8').status_code == 404
    bench.clock.advance(60)
    assert offer_from(bench, '203.0.113.7').status_code == 404


def test_an_offer_the_whole_relay_refuses_is_given_back_to_its_address():
    """An address refused by the relay's sixty, not by its own ten, still has its ten once
    the relay's minute lifts: the relay's refusals are not counted for the address."""
    bench = Bench()
    for number in range(6):
        for _ in range(10):
            assert offer_from(bench, f'198.51.100.{number}').status_code == 404
    bench.clock.advance(30)
    for _ in range(15):
        assert offer_from(bench, '203.0.113.7').status_code == 429
    bench.clock.advance(30)                               # the relay's minute lifts
    for _ in range(10):
        assert offer_from(bench, '203.0.113.7').status_code == 404
    assert offer_from(bench, '203.0.113.7').status_code == 429


def test_an_ipv6_address_is_counted_by_its_64():
    """One machine is commonly given a whole /64: counted by its full address it would have
    as many offers as it liked (phase 3's security review, F9)."""
    bench = Bench()
    for number in range(10):
        assert offer_from(bench, f'2001:db8:1:2::{number + 1:x}').status_code == 404
    assert offer_from(bench, '2001:db8:1:2:ffff:ffff:ffff:ffff').status_code == 429
    assert offer_from(bench, '2001:db8:1:3::1').status_code == 404


def test_downloads_and_unverified_requests_are_counted_by_the_64_too():
    bench = Bench(settings=RelaySettings(syncs_per_minute=2))
    bench.paired()
    for number in range(2):
        assert bench.client.post('/printer/connector/sync', json=IDLE,
                                 headers=bench.headers(token='forged'),
                                 environ_base={'REMOTE_ADDR': f'2001:db8::{number + 1}'}
                                 ).status_code == 401
    assert bench.client.post('/printer/connector/sync', json=IDLE,
                             headers=bench.headers(token='forged'),
                             environ_base={'REMOTE_ADDR': '2001:db8::99'}).status_code == 429


@pytest.mark.parametrize('address, key', [
    ('203.0.113.7', '203.0.113.7'), ('2001:db8:1:2:3:4:5:6', '2001:db8:1:2::/64'),
    ('::ffff:203.0.113.7', '203.0.113.7'), ('unknown', 'unknown')])
def test_the_key_an_address_is_counted_by(address, key):
    assert address_key(address) == key


def test_the_figures_are_the_guides():
    settings = RelaySettings()
    assert (settings.status_per_minute, settings.progress_per_minute,
            settings.changes_per_minute, settings.wrong_codes_per_minute) == (120, 120, 10, 10)
    assert (settings.syncs_per_minute, settings.connector_requests_per_minute) == (120, 60)
    assert (settings.offers_per_minute, settings.offers_per_address_per_minute,
            settings.downloads_per_address_per_minute) == (60, 10, 30)


def test_the_group_of_the_second_connector_is_its_own():
    bench, _first, second = two_connectors(RelaySettings())
    assert bench.connector_record(OTHER_GROUP, SECOND_CONNECTOR)['group'] == OTHER_GROUP
    assert bench.connector_record(GROUP)['connector'] == CONNECTOR
    assert bench.sync(token=second).status_code == 200


# -- the rate limiter on its own (limits.py) ------------------------------------------------

class TestRateLimiter:
    def test_a_window_allows_its_count_then_answers_the_wait(self):
        clock = FakeClock(100.0)
        limiter = RateLimiter(clock)
        limit = Limit(3, 60.0)
        assert [limiter.hit('r', 'k', limit) for _ in range(3)] == [None, None, None]
        clock.advance(15)
        assert limiter.hit('r', 'k', limit) == 45.0

    def test_the_window_opens_at_the_first_request_and_closes_after_its_period(self):
        clock = FakeClock(100.0)
        limiter = RateLimiter(clock)
        limit = Limit(1, 60.0)
        assert limiter.hit('r', 'k', limit) is None
        clock.advance(59.9)
        assert limiter.hit('r', 'k', limit) == pytest.approx(0.1)
        clock.advance(0.1)
        assert limiter.hit('r', 'k', limit) is None

    def test_routes_and_keys_count_separately(self):
        limiter = RateLimiter(FakeClock())
        limit = Limit(1, 60.0)
        assert limiter.hit('a', 'k', limit) is None
        assert limiter.hit('b', 'k', limit) is None
        assert limiter.hit('a', 'other', limit) is None
        assert limiter.hit('a', 'k', limit) is not None

    def test_expired_windows_are_pruned_once_the_table_is_large(self):
        clock = FakeClock()
        limiter = RateLimiter(clock)
        for n in range(PRUNE_ABOVE + 1):
            limiter.hit('r', n, Limit(1, 60.0))
        clock.advance(61)
        limiter.hit('r', 'fresh', Limit(1, 60.0))
        assert len(limiter) == 1

    def test_reset_forgets_every_count(self):
        limiter = RateLimiter(FakeClock())
        limiter.hit('r', 'k', Limit(1, 60.0))
        limiter.reset()
        assert len(limiter) == 0
        assert limiter.hit('r', 'k', Limit(1, 60.0)) is None

    def test_a_limit_names_itself_in_words(self):
        assert str(Limit(60, 60.0)) == '60 per 1 minute'
        assert str(Limit(5, 10.0)) == '5 per 10 seconds'
