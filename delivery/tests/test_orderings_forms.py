"""The table of required orderings, its rows of ended records and of both halves at once (the
several printers design, "Adding and removing across a restart": rules 7 and 8, and the row
"Both"): an ended record deleted after its day, a repeat meeting it before, an answer that
leaves a printer out, a print stop for one printer answered while another's addition is
checked, and a report for a printer being removed. Each test ends on the table's stated end
(`World.settled`). (A printer's form by two users at once and a rename are the relay's own,
held by relay/tests/test_relay_printers.py: no connector takes part in them.)"""

import pytest

from penguin_delivery_relay import printer_records as prc

from orderings import SERIALS, Held, World
from service_fakes import ALEX

DAY = 24 * 3600


@pytest.fixture
def world(tmp_path):
    return World(tmp_path).paired()


def test_an_ended_record_is_deleted_after_its_day_and_a_repeat_before_is_answered_from_it(world):
    printer = world.added()
    world.tab.remove(printer)
    assert world.drive(30, lambda: world.record(printer)['state'] == 'ended')
    again = world.tab.add(1, name='Printer 1')    # the page's late repeat of its addition
    assert (again.status, again.body['code']) == (404, 'delivery.printer_was_removed')
    assert world.record(printer)['state'] == 'ended'      # never `adding` again
    world.advance(DAY - 120)
    world.relay.relay.tick()
    assert world.record(printer) is not None
    world.advance(240)
    world.relay.relay.tick()
    assert world.record(printer) is None
    assert world.lines('printer_record_removed')
    world.settled()


def test_an_answer_that_leaves_a_printer_out_forgets_nothing(world):
    first = world.added(1, SERIALS[0])
    second = world.added(2, SERIALS[1])
    real = world.connector.relay.sync_answer

    def without_second(body, **kwargs):
        answer = real(body, **kwargs)
        answer['printers'] = [p for p in answer.get('printers') or () if p['printer'] != second]
        return answer

    world.connector.relay.sync_answer = without_second
    world.drive(30)
    assert sorted(world.held()) == sorted([first, second])
    world.settled()


def test_a_print_stop_for_one_printer_answered_while_anothers_addition_is_checked(world):
    first = world.added(1, SERIALS[0])
    job = world.send(first).body['delivery']['id']
    assert world.drive(60, lambda: world.printers[SERIALS[0]].started)
    world.drive(15)
    world.executor = Held()
    world.connector.additions.executor = world.executor
    second = world.tab.add(2, SERIALS[1], name='Printer 2').body['printer']
    assert world.drive(10, lambda: second in world.connector.additions.checking())
    assert world.tab.call('stop_print', job).status == 202
    assert world.drive(30, lambda: world.printers[SERIALS[0]].stops == 1)
    world.executor.holding = False
    world.executor.release()
    assert world.drive(60, lambda: world.record(second)['state'] == 'added')
    progress = world.relay.relay.delivery(ALEX, job).body['progress']
    assert progress['state'] in ('failed', 'cancelled', 'done')
    world.settled()


def test_a_report_for_a_printer_being_removed_writes_no_record(world):
    printer = world.added()
    world.link.down_until = world() + 3600       # the removal does not reach it at once
    world.tab.remove(printer)
    revision = world.record(printer)['revision']
    # Its report reaches the relay as the connector is back, before `forget` is applied.
    world.relay.token = world.connector.relay.token
    from service_fakes import printers_body, running
    answer = world.relay.sync_body(printers_body(running('something_else', 40), printer))
    assert answer.status_code == 200 and answer.get_json()['forget'] == [printer]
    assert world.record(printer)['revision'] == revision           # nothing written to it
    assert world.record(printer)['state'] == 'removing'
    assert prc.printer_name(world.record(printer)['group'], printer) in world.store.records
