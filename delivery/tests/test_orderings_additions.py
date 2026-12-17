"""The table of required orderings, its rows of an addition (the several printers design,
"Adding and removing across a restart": rules 1 to 5): a new relay replacing the old and the
connector restarting at each moment of an addition, one press of the page held to one record,
an addition never half done, expiry against completion, and an addition on two relays. Each
test releases the events in one order and ends on the table's stated end (`World.settled`).

What these show that each half's own suite cannot (each half was built against a fake of the
other): that the real connector and the real relay, through restarts and a network that holds,
drops and repeats, end in agreement."""

import pytest

from penguin_delivery_relay import printer_records as prc

from orderings import SERIALS, Held, World
from service_fakes import CONNECTOR

TEN_MINUTES = 600


@pytest.fixture
def world(tmp_path):
    return World(tmp_path).paired()


def collected(world, printer):
    """The connector has collected the addition of `printer` (it lists it in `checking`)."""
    return printer in world.connector.additions.checking()


# -- a new relay replaces the old, or the connector restarts, at each moment ------------------

@pytest.mark.parametrize('moment', ['before_collection', 'after_collection', 'after_applied'])
@pytest.mark.parametrize('resend', ['before_sync', 'after_sync'])
def test_an_addition_across_a_deploy_at_each_moment(tmp_path, moment, resend):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    answer = world.tab.add()
    printer = answer.body['printer']
    if moment != 'before_collection':
        assert world.drive(10, lambda: collected(world, printer))
    if moment == 'after_applied':
        world.executor.release()                  # checked and written; its result not sent
    world.deploy()                                # the new relay holds no values
    if resend == 'before_sync':
        again = world.tab.add()                   # the tab's resend, the same addition id
        assert again.body['printer'] == printer
    world.tick()
    if resend == 'after_sync':
        assert world.tab.add().body['printer'] == printer
    world.executor.holding = False
    world.executor.release()
    assert world.drive(30, lambda: world.record(printer)['state'] == 'added'), \
        world.record(printer)
    held = world.settled()
    assert list(held) == [printer] and world.checked == [SERIALS[0]]


@pytest.mark.parametrize('moment', ['before_collection', 'after_collection', 'after_applied'])
def test_an_addition_across_a_restart_of_the_connector_at_each_moment(tmp_path, moment):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    if moment != 'before_collection':
        assert world.drive(10, lambda: collected(world, printer))
    if moment == 'after_applied':
        world.executor.release()
    world.executor = Held()
    world.executor.holding = False
    world.start_connector()                       # a new process from its home
    assert world.drive(30, lambda: world.record(printer)['state'] == 'added'), \
        world.record(printer)
    assert list(world.settled()) == [printer]


@pytest.mark.parametrize('order', ['restart_then_deploy', 'deploy_then_restart'])
def test_an_addition_across_a_restart_and_a_deploy_in_both_orders(tmp_path, order):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    world.executor = Held()
    world.executor.holding = False
    for step in order.split('_then_'):
        if step == 'restart':
            world.start_connector()
        else:
            world.deploy()
        world.tick()
    world.tab.add()                               # the tab resends to the new relay
    assert world.drive(30, lambda: world.record(printer)['state'] == 'added')
    assert list(world.settled()) == [printer]


# -- one press (rule 1) --------------------------------------------------------------------

def test_the_pages_request_lost_and_sent_again_makes_one_record(world):
    first = world.tab.add()                       # its answer lost on the way to the page
    again = world.tab.add()
    assert again.status == 202 and again.body['printer'] == first.body['printer']
    assert len([r for r in world.records().values() if r['addition']]) == 1
    assert world.drive(30, lambda: world.record(first.body['printer'])['state'] == 'added')
    world.settled()


def test_a_repeat_after_applied_with_the_connector_offline_answers_applied(world):
    printer = world.added()
    world.advance(3600)                           # the connector is offline now
    again = world.tab.add(1, name='Printer 1')
    assert (again.status, again.body.get('result')) == (202, 'applied')
    assert world.relay.relay._additions == {}     # nothing held for it
    world.settled()


def test_a_repeat_at_minute_nine_does_not_move_its_ten_minutes(tmp_path):
    world = World(tmp_path).paired()
    world.executor = Held()                       # the check never ends
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    asked = world.record(printer)['asked_at']
    world.drive(540)
    world.tab.add()
    assert world.record(printer)['asked_at'] == asked
    world.drive(55)                               # minute 9 and 55 s: its first request's
    assert world.record(printer)['state'] == 'adding'      # ten minutes not yet over
    world.drive(10)                               # the relay's next rounds, past them
    assert world.record(printer)['result'] == 'not_added'


def test_a_repeat_with_another_name_or_connector_is_answered_from_the_record(world):
    first = world.tab.add(1, name='First')
    again = world.tab.add(1, name='Second', connector='d' + '9' * 16)
    assert again.status == 202 and again.body['printer'] == first.body['printer']
    record = world.record(first.body['printer'])
    assert (record['name'], record['connector']) == ('First', CONNECTOR)
    assert world.drive(30, lambda: world.record(first.body['printer'])['state'] == 'added')
    assert world.held()[first.body['printer']].printer_serial == SERIALS[0]
    world.settled()


def test_the_request_repeated_at_the_other_relay_during_the_overlap(world):
    first = world.tab.add()
    other = world.deploy(overlap=True)
    world.route_to(world.other)                   # the connector still reaches the old one
    again = world.tab.add(relay=other)
    assert again.body['printer'] == first.body['printer']
    assert world.drive(30, lambda: world.record(first.body['printer'])['state'] == 'added')
    assert world.checked == [SERIALS[0]]
    world.settled()


@pytest.mark.parametrize('fault', ['timeout', 'late'])
def test_the_sync_carrying_the_addition_or_its_answer_lost(world, fault):
    """`timeout`: the request carrying it never reaches the relay; `late`: the relay handed
    the addition out, and its answer never reached the connector."""
    printer = world.tab.add().body['printer']
    world.link.inject('sync', fault)
    assert world.drive(60, lambda: world.record(printer)['state'] == 'added')
    assert world.checked == [SERIALS[0]]
    world.settled()


def test_the_sync_reporting_applied_lost_and_sent_again(tmp_path):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    world.link.inject('sync', 'late')            # the sync after the check: answer lost
    world.executor.holding = False
    world.executor.release()
    assert world.drive(60, lambda: world.record(printer)['state'] == 'added')
    assert world.checked == [SERIALS[0]]
    world.settled()


# -- never half done (rules 4, 5) -------------------------------------------------------------

@pytest.mark.parametrize('away_s, ends', [(TEN_MINUTES + 30, 'not_added'), (120, 'added')])
def test_the_connectors_network_lost_after_collection(tmp_path, away_s, ends):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    world.link.down_until = world() + away_s
    world.executor.holding = False
    world.executor.release()                      # it writes the printer, its result unsent
    world.drive(away_s + 60)
    record = world.record(printer)
    if ends == 'added':
        assert record['state'] == 'added'
    else:
        assert record is None or record['result'] == 'not_added'
        listed = world.tab.listed()['additions']
        assert [a['result'] for a in listed if a['printer'] == printer] in ([], ['not_added'])
    world.settled()


def test_the_store_refusing_the_adding_write_holds_nothing(world):
    world.store.fail_writes = True
    try:
        world.tab.add()
    except Exception as error:                    # noqa: BLE001  (StoreUnavailable)
        assert type(error).__name__ == 'StoreUnavailable'
    world.store.fail_writes = False
    assert world.relay.relay._additions == {} and world.records() == {}
    world.drive(30)
    world.settled()


def test_the_tab_closed_before_collection_then_a_deploy(tmp_path):
    world = World(tmp_path).paired()
    world.link.down_until = world() + 30          # the connector does not collect it at once
    printer = world.tab.add().body['printer']
    world.deploy()                                # its values were in the old relay only
    world.drive(TEN_MINUTES + 30)
    assert world.record(printer)['result'] == 'not_added'
    assert world.relay.relay.values_in_hand() == frozenset()
    assert world.checked == []
    world.settled()


# -- expiry against completion (rule 5) -------------------------------------------------------

@pytest.mark.parametrize('first', ['expiry', 'completion'])
def test_applied_reaching_relay_b_as_relay_a_writes_the_expiry(tmp_path, first):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    world.link.down_until = world() + TEN_MINUTES + 5
    world.drive(TEN_MINUTES - 5)
    world.link.down_until = None
    world.executor.holding = False
    a = world.relay
    world.deploy(overlap=True)                    # B answers the connector, A ticks
    world.route_to(world.relay)
    world.advance(10)                             # past the ten minutes
    if first == 'expiry':
        a.relay.tick()
        world.executor.release()
        world.drive(30)
    else:
        world.executor.release()
        world.connector.tick()
        a.relay.tick()
        world.drive(30)
    world.drive(60)
    record = world.record(printer)
    won = record['state'] if record else 'ended'
    # One write won; the connector holds the printer only if `added` won, and the page's
    # result is the winner's.
    assert (won == 'added') == (printer in world.held())
    result = [a['result'] for a in world.tab.listed()['additions'] if a['printer'] == printer]
    assert result == (['applied'] if won == 'added' else ['not_added'])
    if first == 'expiry':
        assert won == 'ended'
    world.settled()


# -- on two relays (rules 2, 3) -----------------------------------------------------------------

def test_the_same_addition_handed_out_by_both_relays_while_its_check_runs(tmp_path):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    other = world.deploy(overlap=True)
    world.tab.add(relay=other)                    # the tab resends to the new relay: B holds it
    world.drive(5)
    world.route_to(world.other)
    world.drive(5)
    world.route_to(world.relay)
    world.executor.holding = False
    world.executor.release()
    assert world.drive(30, lambda: world.record(printer)['state'] == 'added')
    assert world.checked == [SERIALS[0]]          # one check
    world.settled()


def test_rejected_reported_to_the_relay_that_does_not_hold_the_addition(tmp_path):
    world = World(tmp_path, check=lambda *a: 'rejected').paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: collected(world, printer))
    world.deploy(overlap=True)                    # B holds no values of it
    world.executor.holding = False
    world.executor.release()
    world.drive(30)
    listed = world.tab.listed()['additions']
    assert [a['result'] for a in listed if a['printer'] == printer] == ['rejected']
    assert printer not in world.held()
    world.settled()


def test_a_listing_by_another_connector_completes_nothing(world):
    world.link.down_until = world() + 3600       # the printer's own connector is away
    printer = world.tab.add().body['printer']
    # Another printer connector of the Onshape group, paired, lists the printer's id.
    bench, other = world.relay, 'd' + 'e' * 16
    assert bench.offer('X4KZ9QW2', connector=other).status_code == 404
    assert world.tab.call('pair_connector', 'X4KZ9QW2', 'Other').status == 201
    assert bench.offer('X4KZ9QW2', connector=other).status_code == 200
    answer = bench.sync_body({'connection_changes': [], 'checking': [],
                              'printers': [{'printer': printer, 'state': 'idle'}]})
    assert answer.status_code == 200
    assert world.record(printer)['state'] == 'adding'
    assert world.lines('printer_listed_by_other_connector')
