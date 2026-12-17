"""The table of required orderings, its rows of a removal of a printer (the several printers
design, "Adding and removing across a restart": rules 3 and 6): a removal during an
addition's check, recorded once whatever stops between its writes, against the start gate,
across deploys and a network that drops, against sending, with its history entry written
once, and followed by the same printer added again. Each test ends on the table's stated end
(`World.settled`)."""

import pytest

from orderings import SERIALS, Held, World
from service_fakes import ALEX

TEN_MINUTES = 600


@pytest.fixture
def world(tmp_path):
    return World(tmp_path).paired()


def entries_of_printers(world):
    """The history entries of printers (the printer connector's pairing writes its own)."""
    return [lines for _g, _u, _e, lines in world.history
            if any(line.get('what') == 'printer' for line in lines)]


def gone(world, printer):
    record = world.record(printer)
    return printer not in world.held() and (record is None or record['state'] == 'ended')


# -- a removal during the check (rules 3, 6) ------------------------------------------------

@pytest.mark.parametrize('by', ['remove', 'expiry'])
def test_forget_while_the_addition_is_checked(tmp_path, by):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    printer = world.tab.add().body['printer']
    assert world.drive(10, lambda: printer in world.connector.additions.checking())
    if by == 'remove':
        assert world.tab.remove(printer).body == {'removed': True}
    else:
        world.drive(TEN_MINUTES + 10)
    world.drive(10)                               # `forget` reaches it; the check still runs
    # Abandoned at `forget`: no longer in `checking`, so the next sync settles the record.
    assert printer not in world.connector.additions.checking()
    assert world.record(printer)['state'] == 'ended'
    world.executor.holding = False
    world.executor.release()                      # the check ends: nothing written
    world.drive(10)
    assert gone(world, printer)
    assert world.access_codes_written() == []
    world.settled()


def test_the_second_of_two_additions_removed_while_it_waits_the_forget_answer_lost(tmp_path):
    world = World(tmp_path).paired()
    world.executor = Held()
    world.connector.additions.executor = world.executor
    first = world.tab.add(1, SERIALS[0], name='First').body['printer']
    second = world.tab.add(2, SERIALS[1], name='Second').body['printer']
    assert world.drive(10, lambda: second in world.connector.additions.checking())
    world.tab.remove(second)
    world.link.inject('sync', 'late')             # the answer carrying `forget` lost
    world.drive(10)                               # sent again, and taken
    world.executor.holding = False
    world.executor.release()
    assert world.drive(60, lambda: gone(world, second)
                       and world.record(first)['state'] == 'added')
    assert list(world.held()) == [first]
    world.settled()


def test_a_removal_of_a_printer_being_added_whose_values_the_other_relay_holds(tmp_path):
    world = World(tmp_path).paired()
    world.link.down_until = world() + 60          # not collected yet
    printer = world.tab.add().body['printer']
    other = world.deploy(overlap=True)
    assert world.tab.remove(printer, relay=other).body == {'removed': True}
    world.route_to(world.other)                   # the connector reaches the relay holding it
    world.drive(90)
    assert world.checked == []                    # never handed out again
    assert gone(world, printer)
    world.settled()


# -- a removal recorded once (rules 6, 9) -------------------------------------------------------

@pytest.mark.parametrize('then', ['repeat', 'tick'])
def test_a_front_server_stopped_between_the_removals_write_and_its_jobs_endings(world, then):
    printer = world.added()
    job = world.send().body['delivery']['id']
    relay = world.relay.relay
    relay._complete_printer = lambda *a, **k: None        # it stops right after the write
    assert world.tab.remove(printer).body == {'removed': True}
    world.deploy()
    if then == 'repeat':
        assert world.tab.remove(printer).body == {'removed': False}
    world.advance(5)                              # the next reader: the new relay's round
    progress = world.relay.relay.delivery(ALEX, job).body['progress']
    assert (progress['state'], progress['error']['code']) == ('failed', 'delivery.printer_removed')
    assert world.drive(30, lambda: gone(world, printer))
    assert len(entries_of_printers(world)) == 2   # its addition's entry and its removal's
    world.settled()


# -- the gate against the ending (rule 6) -------------------------------------------------------

@pytest.mark.parametrize('first', ['grant', 'ending'])
def test_the_gates_grant_at_a_and_the_removals_ending_at_b(tmp_path, first):
    from service_fakes import ALEX
    world = World(tmp_path).paired()
    printer = world.added()
    job = world.send().body['delivery']['id']
    a = world.relay
    b = world.deploy(overlap=True)
    world.route_to(a)
    a.token = world.connector.relay.token
    if first == 'grant':
        granted = a.start(job, instance='shop-pc-2').get_json()
        b.relay.remove_printer(ALEX, printer)
    else:
        b.relay.remove_printer(ALEX, printer)
        granted = a.start(job, instance='shop-pc-2').get_json()
    progress = b.relay.delivery(ALEX, job).body['progress']
    if granted.get('start'):
        assert progress['error']['detail'].startswith('starting')
    else:
        assert granted == {'start': False, 'outcome': 'refused'}
        assert progress['error']['detail'].startswith('not_started')


# -- a removal across deploys and a network that drops (rule 6) ----------------------------------

@pytest.mark.parametrize('deploys', [1, 2])
def test_the_connector_offline_when_asked_back_after_deploys(world, deploys):
    printer = world.added()
    world.link.down_until = world() + 3600
    world.tab.remove(printer)
    for _ in range(deploys):
        world.drive(60)
        world.deploy()
    world.link.down_until = None
    assert world.drive(60, lambda: gone(world, printer))
    world.settled()


def test_a_new_relay_before_the_next_contact_the_removal_written_by_the_other(world):
    printer = world.added()
    world.link.down_until = world() + 30
    old = world.relay
    world.deploy(overlap=True)
    world.tab.remove(printer, relay=old)
    assert world.drive(90, lambda: gone(world, printer))
    world.settled()


@pytest.mark.parametrize('fault', ['late', 'timeout'])
def test_the_answer_carrying_forget_or_the_next_sync_lost(world, fault):
    printer = world.added()
    world.tab.remove(printer)
    world.link.inject('sync', fault)
    assert world.drive(60, lambda: gone(world, printer))
    world.settled()


def test_the_connector_restarting_between_forgetting_and_its_next_sync(world):
    printer = world.added()
    world.tab.remove(printer)
    world.link.inject('sync', 'late')             # forgotten, its next sync not yet made
    world.tick()
    world.start_connector()
    assert world.drive(60, lambda: gone(world, printer))
    world.settled()


def test_the_removal_asked_twice_and_on_two_relays(world):
    printer = world.added()
    other = world.deploy(overlap=True)
    answers = [world.tab.remove(printer, relay=world.other).body,
               world.tab.remove(printer, relay=other).body]
    assert sorted(a['removed'] for a in answers) == [False, True]
    assert world.drive(60, lambda: gone(world, printer))
    assert len(entries_of_printers(world)) == 2
    world.settled()


# -- a removal and sending (rules 6, 8) ------------------------------------------------------------

def test_a_send_asked_of_relay_b_after_relay_a_wrote_the_removal(world):
    printer = world.added()
    old = world.relay
    world.deploy(overlap=True)
    world.tab.remove(printer, relay=old)
    answer = world.send(printer)
    assert (answer.status, answer.body['code']) == (404, 'delivery.printer_was_removed')


@pytest.mark.parametrize('asked_of', ['same', 'other'])
def test_a_job_collected_before_the_removal_is_refused_at_the_gate(world, asked_of):
    from service_fakes import IDLE, printers_body
    printer = world.added()
    job = world.send().body['delivery']['id']
    # Collected by the connector's sync, played here so that its start is asked only after.
    world.relay.token = world.connector.relay.token
    collected = world.relay.sync_body(printers_body(IDLE, printer)).get_json()['jobs']
    assert [j['id'] for j in collected] == [job]
    if asked_of == 'other':
        old = world.relay
        world.deploy(overlap=True)
        world.relay.token = old.token
    world.tab.remove(printer)
    # No start either way: refused while the relay still holds the job live, or the job
    # already ended by the removal and so unknown to the gate (the connector reads both as
    # no start, relay_client.start_gate).
    gate = world.relay.start(job)
    assert (gate.status_code, gate.get_json()) in (
        (200, {'start': False, 'outcome': 'refused'}), (404, {'error': 'unknown job'}))
    assert world.relay.relay.delivery(ALEX, job).body['progress']['error']['code'] == \
        'delivery.printer_removed'


def test_a_print_going_when_the_printer_is_removed(world):
    from service_fakes import ALEX
    printer = world.added()
    job = world.send().body['delivery']['id']
    assert world.drive(60, lambda: world.printers[SERIALS[0]].started)
    world.drive(10)
    world.tab.remove(printer)
    progress = world.relay.relay.delivery(ALEX, job).body['progress']
    assert (progress['error']['code'], progress['error']['detail'].split(':')[0]) == (
        'delivery.printer_removed', 'printing')
    assert world.drive(60, lambda: gone(world, printer))
    assert len(world.printers[SERIALS[0]].started) == 1      # no start after the removal
    world.settled()


# -- the history (written once) ----------------------------------------------------------------------

def test_the_removal_written_on_both_relays_at_once_writes_one_entry(world):
    printer = world.added()
    other = world.deploy(overlap=True)
    world.tab.remove(printer, relay=other)
    world.tab.remove(printer, relay=world.other)
    world.advance(5)
    removals = [lines for _g, _u, _e, lines in world.history
                if any(line.get('how') == 'removed' for line in lines)]
    assert len(removals) == 1


# -- a removal then an addition ------------------------------------------------------------------------

@pytest.mark.parametrize('deploy', [False, True])
def test_the_same_printer_added_again_before_the_connectors_next_contact(world, deploy):
    printer = world.added()
    world.link.down_until = world() + 60
    world.tab.remove(printer)
    if deploy:
        world.deploy()
    again = world.tab.add(2, SERIALS[0], name='Again')
    if deploy:
        # The new relay has heard no sync of it: an addition waits for its next contact.
        assert (again.status, again.body['code']) == (409, 'delivery.connector_offline')
        world.link.down_until = None
        assert world.drive(30, lambda: world.tab.add(2, SERIALS[0], name='Again').status
                           == 202)
        again = world.tab.add(2, SERIALS[0], name='Again')
    assert again.status == 202, again.body
    new = again.body['printer']
    world.link.down_until = None
    assert world.drive(90, lambda: world.record(new)['state'] == 'added' and gone(world, printer))
    assert list(world.held()) == [new]
    world.settled()
