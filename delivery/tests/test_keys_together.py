"""Phase 5's item 11 with both halves together: the relay's secret key replaced under a
connector started from its files, the connector's real RelayClient and RunLoop talking to the
contract's Relay through an in-process session. The shop is the one of
`test_pairing_together.py`."""

import hashlib

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_relay import SecretKeys

from no_abilities_connector import NoAbilitiesClient
from service_fakes import SAM, Bench
from test_pairing_together import BASE, CONNECTOR, Shop
from together.transport import InProcessSession

NEW_KEY = b'n' * 32
NEWER_KEY = b'w' * 32


def deployed(shop, keys):
    """The front server restarted with these keys, on the same store and clock."""
    old = shop.relay_bench
    shop.relay.stop()
    bench = Bench(store=old.store, clock=old.clock, files=old.files, keys=keys)
    shop.relay_bench, shop.relay = bench, bench.relay
    shop.session = InProcessSession(bench.relay.connector_app)
    shop.loop.relay._session = shop.session
    shop.loop.quiet_until = None        # the deploy's random wait is item 7's, tested there


@pytest.fixture
def shop(tmp_path):
    return Shop(tmp_path).paired()


def test_a_planned_replacement_renews_the_connectors_token_and_interrupts_nothing(shop):
    old_key = shop.relay_bench.keys.current
    old_token = shop.loop.relay.token
    deployed(shop, SecretKeys(current=NEW_KEY, previous=old_key))
    shop.tick(5)                                  # a sync with the old token, answered
    new_token = cfg.load_config(shop.config_path).token
    assert new_token and new_token != old_token
    assert shop.loop.relay.token == new_token
    assert shop.relay_bench.log.events('previous_key_used')
    shop.tick(5)                                  # the first sync with the new one
    record = shop.relay_bench.paired_record()
    assert record['token_key'] == hashlib.sha256(NEW_KEY).hexdigest()[:16]
    assert shop.relay.previous_key_connectors() == []
    # The previous key removed, as the procedure says once no record shows it.
    deployed(shop, SecretKeys(current=NEW_KEY))
    shop.tick(5)
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 200
    assert shop.send().status == 202
    shop.tick(5)
    assert len(shop.printer.started) == 1
    assert shop.lines('pairing code:')[1:] == []  # never asked to pair again


def test_a_connector_that_lists_no_abilities_keeps_its_token_until_it_restarts(shop):
    """A connector started before a deploy that lists no abilities (no_abilities_connector)
    lacks `several_printers`: its syncs are answered 200 with nothing but the word that it
    must restart, so no new token either. Its old token is still taken while the previous key
    is kept, and it stays listed among the connectors still to be given a new token; once it
    restarts with the current code its next sync gives it the new token. (It is given no job
    either: test_abilities_together.py.)"""
    old_key = shop.relay_bench.keys.current
    old_token = shop.loop.relay.token
    deployed(shop, SecretKeys(current=NEW_KEY, previous=old_key))
    current_client = shop.loop.relay
    shop.loop.relay = NoAbilitiesClient(BASE, token=old_token, session=shop.session)
    for _ in range(3):
        shop.tick(5)
    assert shop.loop.relay.token == old_token
    assert cfg.load_config(shop.config_path).token == old_token
    assert {line['status'] for line in shop.relay_bench.log.events('connector_request')} \
        == {200}
    assert [c['connector'] for c in shop.relay.previous_key_connectors()] == [CONNECTOR]
    # Started again with the current code: the new token at its first sync.
    current_client.token = old_token
    shop.loop.relay = current_client
    shop.tick(5)
    new_token = cfg.load_config(shop.config_path).token
    assert new_token and new_token != old_token and shop.loop.relay.token == new_token
    shop.tick(5)
    assert shop.relay.previous_key_connectors() == []


def test_a_connector_restarted_after_the_renewal_starts_with_the_new_token(shop):
    deployed(shop, SecretKeys(current=NEW_KEY, previous=shop.relay_bench.keys.current))
    shop.tick(5)
    renewed = shop.loop.relay.token
    shop.loop.stop()
    shop.loop = shop.start_connector()
    shop.loop.relay._session = shop.session
    assert shop.loop.relay.token == renewed
    deployed(shop, SecretKeys(current=NEW_KEY))
    shop.tick(5)
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 200


def test_two_replacements_in_a_row_leave_a_connector_that_synced_between_them_paired(shop):
    first = shop.relay_bench.keys.current
    deployed(shop, SecretKeys(current=NEW_KEY, previous=first))
    shop.tick(5)
    shop.tick(5)
    deployed(shop, SecretKeys(current=NEWER_KEY, previous=NEW_KEY))
    shop.tick(5)
    shop.tick(5)
    deployed(shop, SecretKeys(current=NEWER_KEY))
    shop.tick(5)
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 200


def test_after_an_emergency_replacement_the_connector_says_it_must_be_paired_again(shop):
    deployed(shop, SecretKeys(current=NEW_KEY))   # the leaked key is not kept
    shop.tick(5)
    assert shop.relay_bench.log.events('connector_request')[-1]['status'] == 401
    said = shop.lines('no longer accepts')
    assert said == [rl.TOKEN_REFUSED]
    new_code = shop.lines('Pairing code:')[-1]
    assert 'NEWC-0DE1' in new_code
    settings = cfg.load_config(shop.config_path)
    assert settings.token == '' and [p.printer for p in settings.printers] == [shop.printer_id]
    # What the connector's screen says to do: type the new code. Pairing the same printer
    # connector again keeps its printers (rule 9: its record is `paired`).
    shop.tick(30)
    assert shop.relay.pair_connector(SAM, 'NEWC-0DE1', 'Shop').status == 201
    shop.tick(30)
    shop.tick()
    assert shop.loop.relay.last_paired['kept'] == [shop.printer_id]
    assert shop.printer_object()['state'] == 'free'
    assert shop.relay_bench.connector_record()['token_key'] == \
        hashlib.sha256(NEW_KEY).hexdigest()[:16]
    assert [p.printer for p in cfg.load_config(shop.config_path).printers] == [shop.printer_id]
