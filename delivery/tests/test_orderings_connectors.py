"""The table of required orderings, its rows of the printer connector's pairing (the several
printers design, "Adding and removing across a restart": rules 3, 8 and 9): an addition in
flight when the pairing changes, the refusals that are not a removal, pairing again, and a
printer connector removed. Each test ends on the table's stated end (`World.settled`)."""

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import run_loop as rl

from link_faults import Canned
from orderings import SERIALS, Held, World
from service_fakes import ALEX, CONNECTOR, OTHER_GROUP, Asker

ELSEWHERE = Asker(ALEX.user_key, ALEX.user_name, OTHER_GROUP)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path).paired()


def checking(world):
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: printer in world.connector.additions.checking())
    return printer


def code_shown(world):
    return world.connector.config.pairing_code


# -- an addition in flight and the pairing (rules 3, 8, 9) -------------------------------------

def test_the_connector_removed_while_a_check_runs(tmp_path):
    world = World(tmp_path).paired()
    printer = checking(world)
    world.tab.remove_connector(world.pairing())
    world.drive(10)                               # `403 removed` at its next sync
    world.executor.holding = False
    world.executor.release()
    assert world.access_codes_written() == [] and world.held() == {}
    assert world.connector.relay.token is None
    world.settled()
    assert world.record(printer)['state'] == 'ended'


def test_a_401_while_a_check_runs_abandons_it(tmp_path):
    world = World(tmp_path).paired()
    printer = checking(world)
    world.link.inject('sync', 'repair')
    world.drive(5)
    world.executor.holding = False
    world.executor.release()
    assert world.held() == {}                     # nothing written under the next token
    assert printer not in world.connector.additions.checking()


def test_earlier_removed_at_a_new_pairing_while_an_addition_is_collected(tmp_path):
    world = World(tmp_path).paired()
    printer = checking(world)
    world.link.down_until = world() + 3600        # offline: it does not hear the removal
    world.tab.remove_connector(world.pairing())
    cfg_path_code = 'ZZZZ1111'
    world.connector.config.pairing_code = cfg_path_code   # `pair` run on its computer
    world.connector.relay.token = None
    world.link.down_until = None
    world.connector.tick()
    assert world.tab.call('pair_connector', cfg_path_code, 'Shop').status == 201
    world.drive(30)
    assert world.connector.relay.last_paired['earlier_removed'] is True
    world.executor.holding = False
    world.executor.release()
    assert world.held() == {}
    world.drive(10)
    world.settled()
    assert world.record(printer)['state'] == 'ended'


# -- refusals that are not a removal (rule 8) --------------------------------------------------

def test_a_bare_403_keeps_the_token_and_every_printer_and_is_tried_again(world):
    printer = world.added()
    token = world.connector.relay.token
    world.link.inject('sync', 'bare_403', 'bare_403')
    world.drive(30)
    assert world.connector.relay.token == token
    assert list(world.held()) == [printer]
    assert world.lines('connector_request')[-1]['status'] == 200      # answered again
    assert any(rl.NOT_RECOGNISED.split('.')[0] in line for line in world.logged)
    world.settled()


def test_a_401_forgets_the_token_and_keeps_every_printer(world):
    printer = world.added()
    world.link.inject('sync', 'repair')
    world.drive(5)
    assert world.connector.relay.token is None
    assert list(world.held()) == [printer]


@pytest.mark.parametrize('answer', ['not_json', 'other_pairing'])
def test_a_403_not_the_relays_or_naming_another_pairing_forgets_nothing(world, answer):
    printer = world.added()
    token = world.connector.relay.token
    world.link.inject('sync', f'403_{answer}')
    world.drive(10)
    assert world.connector.relay.token == token
    assert list(world.held()) == [printer]
    world.settled()


# -- pairing again (rule 9) ---------------------------------------------------------------------

def pair_again(world, code, asker=ALEX):
    world.connector.config.pairing_code = code    # `pair` run on its computer
    world.connector.writer.set_token('')
    world.connector.relay.token = None
    world.connector.tick()
    assert world.tab.call('pair_connector', code, 'Shop', asker=asker).status == 201
    world.drive(30)


def test_pair_run_at_a_paired_connector_with_two_printers_into_the_same_onshape_group(world):
    first = world.added(1, SERIALS[0])
    second = world.added(2, SERIALS[1])
    pair_again(world, 'ZZZZ1111')
    assert sorted(world.connector.relay.last_paired['kept']) == sorted([first, second])
    assert sorted(world.held()) == sorted([first, second])
    assert all(world.record(p)['state'] == 'added' for p in (first, second))
    world.settled()


def test_pair_run_into_another_onshape_group_keeps_both_as_unknown_there(world):
    first = world.added(1, SERIALS[0])
    second = world.added(2, SERIALS[1])
    pair_again(world, 'ZZZZ1111', asker=ELSEWHERE)
    held = world.held()
    assert sorted(held) == sorted([first, second]) and all(e.unknown for e in held.values())
    assert world.tab.call('printers', asker=ELSEWHERE).body['printers'] == []
    assert any('has no record of the printer' in line for line in world.logged)


def test_removed_while_offline_then_paired_again_starts_empty(world):
    world.added()
    world.link.down_until = world() + 3600
    world.tab.remove_connector(world.pairing())
    world.link.down_until = None
    pair_again(world, 'ZZZZ1111')
    assert world.connector.relay.last_paired['earlier_removed'] is True
    assert world.held() == {}
    world.settled()


def test_paired_again_after_the_state_bucket_lost_its_record(world):
    printer = world.added()
    for name in [n for n in world.store.records if n.startswith('printer/')]:
        world.store.delete(name)
    world.deploy()
    pair_again(world, 'ZZZZ1111')
    held = world.held()
    assert list(held) == [printer] and held[printer].unknown
    assert world.tab.listed()['printers'] == []
    world.settled()


def test_paired_again_with_its_settings_file_lost(world):
    printer = world.added()
    cfg.save_config(cfg.ConnectorConfig(backend_url=world.connector.config.backend_url,
                                        connector_id=CONNECTOR), path=world.config_path)
    world.start_connector()
    world.connector.tick()
    code = world.connector.config.pairing_code
    assert world.tab.call('pair_connector', code, 'Shop').status == 201
    world.drive(30)
    record = world.record(printer)
    assert (record['state'], record['why']) == ('ended', 'not_on_connector')
    assert [r['printer'] for r in world.tab.listed()['removed']] == [printer]
    world.settled()


# -- a printer connector removed (rule 9) ---------------------------------------------------------

@pytest.mark.parametrize('away', ['online', 'offline', 'offline_across_a_deploy'])
def test_a_connector_removed_forgets_every_printer_of_that_pairing(world, away):
    printer = world.added()
    if away != 'online':
        world.link.down_until = world() + 600
    world.tab.remove_connector(world.pairing())
    if away == 'offline_across_a_deploy':
        world.drive(60)
        world.deploy()
    world.link.down_until = None
    world.drive(30)
    assert world.held() == {} and world.connector.relay.token is None
    assert world.record(printer)['state'] == 'ended'
    assert any(rl.CONNECTOR_REMOVED in line for line in world.logged)
    world.settled()


def test_the_ack_gate_and_telemetry_with_the_removed_token_at_relay_b(world):
    world.added()
    token = world.connector.relay.token
    old = world.relay
    b = world.deploy(overlap=True)
    old.relay.remove_connector(ALEX, CONNECTOR, world.pairing())
    b.token = token
    for answer in (b.ack('j00000001'), b.start('j00000001'),
                   b.client.post('/printer/connector/telemetry', headers=b.headers(),
                                 json={'connector': CONNECTOR, 'boot': 'b71c0e2a',
                                       'platform': {'os': 'Linux'}, 'reports': [
                                           {'n': 1, 'at': '2026-11-28T18:12:40.000Z',
                                            'event': 'computer_slept', 'level': 'info',
                                            'fields': {'slept_s': 40}}]})):
        assert answer.status_code == 403, answer.get_json()
    refused = b.sync_body({'connection_changes': [], 'checking': [], 'printers': []})
    assert (refused.status_code, refused.get_json()['removed']) == (403, True)


def test_removed_paired_again_then_a_late_repeat_of_the_removal_changes_nothing(world):
    world.added()
    earlier = world.pairing()
    world.tab.remove_connector(earlier)
    world.drive(10)                               # it hears it and shows a new code
    code = code_shown(world)
    assert world.tab.call('pair_connector', code, 'Shop').status == 201
    world.drive(30)
    again = world.tab.remove_connector(earlier)
    assert again.body == {'removed': False}
    assert world.store.json(f'printer/connectors/{ALEX.group}/{CONNECTOR}.json')['state'] == \
        'paired'


def test_the_old_token_tried_after_the_new_pairing_is_a_bare_403_forgetting_nothing(world):
    world.added()
    old_token = world.connector.relay.token
    pair_again(world, 'ZZZZ1111')
    world.relay.token = old_token
    refused = world.relay.sync_body({'connection_changes': [], 'checking': [], 'printers': []})
    assert refused.status_code == 403 and 'removed' not in refused.get_json()
    world.settled()
