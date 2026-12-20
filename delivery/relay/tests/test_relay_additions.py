"""Adding a printer (several printers' details, "Adding and removing across a restart", rules 1
to 5; contracts/relay-caller.md, To be built: `add_printer`): the record `adding` written before
the values are held, one record for one press however often it is repeated, the hand-out only
while the record is `adding` on that connector, every result written by whichever relay hears it,
completion by a listing or `applied`, and expiry at ten minutes against completion.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock. Every value is made up."""

import pytest

from penguin_delivery_relay import printer_records as prc

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, SAM, Bench

ADDITION = 'c0123456789abcdef'
VALUES = {'serial': '0938TESTPRINTR2', 'address': '192.168.1.52', 'access_code': '1234abcd'}
PRINTER = prc.printer_id_for(GROUP, ADDITION)


@pytest.fixture
def bench():
    return Bench().paired()


def add(bench, asker=ALEX, name='Garage H2S', values=None, addition=ADDITION,
        connector=CONNECTOR):
    return bench.relay.add_printer(asker, connector, name, dict(values or VALUES), addition)


def sync(bench, *, reports=(), checking=(), also=()):
    """The connector's sync: its printer, and the printers `also` it lists."""
    body = bench.body(IDLE)
    body['printers'] += [dict(body['printers'][0], printer=printer) for printer in also]
    body['connection_changes'] = list(reports)
    body['checking'] = list(checking)
    answer = bench.sync_body(body)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def result(printer=PRINTER, word='applied', existing=None, addition=ADDITION):
    return {'id': addition, 'printer': printer, 'results': {'add': word}, 'existing': existing}


def record(bench):
    return bench.printer_record(printer_id=PRINTER)


def listed(bench, asker=ALEX):
    return bench.relay.printers(asker).body


# -- the record first ---------------------------------------------------------------------------

def test_an_addition_writes_the_record_adding_and_hands_it_out_once_asked():
    bench = Bench().paired()
    answer = add(bench)
    assert answer.status == 202 and answer.body == {'addition': ADDITION, 'printer': PRINTER}
    shown = record(bench)
    assert (shown['state'], shown['name'], shown['serial_end'], shown['connector']) == \
        ('adding', 'Garage H2S', 'TR2'.rjust(4, 'R')[-4:] if False else 'NTR2', CONNECTOR)
    assert VALUES['serial'] not in bench.store.records[
        f'printer/printers/{GROUP}/{PRINTER}.json'].decode()
    [given] = sync(bench)['connection_changes']
    assert given == {'id': ADDITION, 'printer': PRINTER, 'add': True, 'values': VALUES}
    [addition] = listed(bench)['additions']
    assert (addition['id'], addition['state'], addition['result']) == (ADDITION, 'adding', None)
    assert addition['by'] == {'name': 'Alex Chen', 'you': True}


def test_a_repeat_of_one_press_names_the_same_record_and_never_moves_its_ten_minutes(bench):
    add(bench)
    asked_at = record(bench)['asked_at']
    bench.clock.advance(9 * 60)
    again = add(bench, name='Other name', asker=SAM)
    assert again.body == {'addition': ADDITION, 'printer': PRINTER}
    assert (record(bench)['asked_at'], record(bench)['name']) == (asked_at, 'Garage H2S')
    bench.clock.advance(60)
    bench.relay.tick()
    assert (record(bench)['state'], record(bench)['result']) == ('removing', 'not_added')


def test_completion_by_applied_and_a_repeat_after_it_answers_applied_even_offline(bench):
    add(bench)
    sync(bench, reports=[result()], also=[PRINTER])
    shown = record(bench)
    assert (shown['state'], shown['result']) == ('added', 'applied')
    bench.clock.advance(600)                        # the connector now offline
    assert add(bench).body == {'addition': ADDITION, 'printer': PRINTER, 'result': 'applied'}
    assert [p['id'] for p in listed(bench)['printers']] == [PRINTER, bench.printer_id]


def test_completion_by_the_listing_alone(bench):
    add(bench)
    sync(bench, also=[PRINTER])
    assert record(bench)['state'] == 'added'


@pytest.mark.parametrize('word', ['rejected', 'address_silent', 'address_other_serial',
                                  'already_added', 'not_accepting'])
def test_every_other_result_is_written_and_the_record_is_forgotten(bench, word):
    add(bench)
    # Still checked: the result written, the record `removing`, the connector told to forget.
    sync(bench, reports=[result(word=word, existing=bench.printer_id)], checking=[PRINTER])
    shown = record(bench)
    assert (shown['state'], shown['result'], shown['why']) == ('removing', word, word)
    assert sync(bench, checking=[PRINTER])['forget'] == [PRINTER]
    [addition] = listed(bench)['additions']
    assert addition['result'] == word
    assert addition['existing'] == (bench.printer_id if word == 'already_added' else None)
    sync(bench)                                     # neither listed nor checking: settled
    assert record(bench)['state'] == 'ended'
    assert listed(bench)['additions'][0]['result'] == word      # for ten minutes


def test_a_result_heard_by_the_relay_that_does_not_hold_the_addition_is_written(bench):
    add(bench)
    other = bench.restarted()
    assert sync(other, reports=[result(word='rejected')])['connection_changes'] == []
    assert listed(bench)['additions'][0]['result'] in (None, 'rejected')
    assert other.printer_record(printer_id=PRINTER)['result'] == 'rejected'


def test_the_values_are_dropped_once_collected_and_never_handed_out_again(bench):
    add(bench)
    sync(bench, checking=[PRINTER])
    assert sync(bench, checking=[PRINTER])['connection_changes'] == []
    assert VALUES['access_code'] not in bench.relay.values_in_hand()


def test_expiry_and_completion_one_wins(bench):
    add(bench)
    bench.clock.advance(600)
    bench.relay.tick()
    sync(bench, reports=[result()])                 # applied, late
    assert (record(bench)['state'], record(bench)['result']) == ('removing', 'not_added')
    assert sync(bench, also=[PRINTER])['forget'] == [PRINTER]


def test_an_ended_record_is_deleted_a_day_later_and_answers_repeats_until_then(bench):
    add(bench)
    bench.relay.remove_printer(ALEX, PRINTER)
    sync(bench)
    assert record(bench)['state'] == 'ended'
    refused = add(bench)
    assert (refused.status, refused.body['code']) == (404, 'delivery.printer_was_removed')
    assert refused.body['where'] == {'printer': PRINTER}
    bench.clock.advance(24 * 3600)
    bench.relay.tick()
    assert f'printer/printers/{GROUP}/{PRINTER}.json' not in bench.store.records


# -- the refusals -------------------------------------------------------------------------------

@pytest.mark.parametrize('name, variant', [('', 'empty'), ('   ', 'empty'),
                                           ('x' * 41, 'too_long'), ('Shop‮', 'character')])
def test_a_name_that_is_not_one_is_refused_by_its_rule(bench, name, variant):
    answer = add(bench, name=name)
    assert (answer.status, answer.body['code']) == (422, 'delivery.name_invalid')
    expected = {'empty': 'A name cannot be empty.', 'too_long': 'A name has 1 to 40 characters.',
                'character': 'A name cannot hold that character.'}[variant]
    assert answer.body['message'] == expected


def test_a_taken_name_is_refused_counting_adding_records(bench):
    add(bench)
    answer = add(bench, name=' garage h2s ', addition='c' + 'f' * 16)
    assert (answer.status, answer.body['code']) == (409, 'delivery.printer_name_taken')
    assert answer.body['message'] == 'Another printer of this Onshape group is named garage h2s.'


@pytest.mark.parametrize('field, value, code', [
    ('serial', 'SHORT1', 'delivery.serial_invalid'),
    ('serial', '0938 TEST PRINTER', 'delivery.serial_invalid'),
    ('access_code', 'a b', 'delivery.access_code_invalid'),
    ('address', 'not an address!', 'delivery.address_invalid')])
def test_a_typed_value_that_is_not_one_is_refused_naming_no_part_of_it(bench, field, value, code):
    answer = add(bench, values=dict(VALUES, **{field: value}))
    assert (answer.status, answer.body['code']) == (422, code)
    text = repr(answer.body) + repr(list(bench.log))
    assert value not in text and VALUES['access_code'] not in text
    assert f'printer/printers/{GROUP}/{PRINTER}.json' not in bench.store.records


def test_the_simulated_printers_ports_may_travel_in_the_address(bench):
    """The address `host:mqtt,ftps` (the several printers design, "The printer connector's
    own computer"): the simulated printer's ports, which a printer connector takes only from
    a front server that is not hosted, and from a hosted one reads as the host alone. The
    relay holds and hands it out as typed."""
    answer = add(bench, values=dict(VALUES, address='127.0.0.1:18883,18990'))
    assert answer.status == 202, answer.body
    assert bench.relay._additions[(GROUP, PRINTER)].values['address'] == '127.0.0.1:18883,18990'


@pytest.mark.parametrize('address', ['127.0.0.1:18883', '127.0.0.1:1,2,3', '127.0.0.1:a,b',
                                     '127.0.0.1:0,990', '127.0.0.1:8883,70000',
                                     '127.0.0.1:-1,2', ':18883,18990'])
def test_an_address_with_ports_not_of_that_form_is_refused(bench, address):
    answer = add(bench, values=dict(VALUES, address=address))
    assert (answer.status, answer.body['code']) == (422, 'delivery.address_invalid')


def test_an_unknown_or_offline_connector_is_refused(bench):
    answer = add(bench, connector='d' + '9' * 16)
    assert (answer.status, answer.body['code']) == (404, 'delivery.connector_unknown')
    bench.clock.advance(121)
    answer = add(bench)
    assert (answer.status, answer.body['code']) == (409, 'delivery.connector_offline')
    assert answer.body['message'] == 'The printer connector Shop is offline.'


def test_ten_printers_on_a_connector_and_five_additions_held_are_the_limits():
    bench = Bench(settings=__import__('penguin_delivery_relay').RelaySettings(
        changes_per_minute=1000)).paired()
    for number in range(4):
        assert add(bench, name=f'P{number}', addition=f'c{number:016x}').status == 202
    assert add(bench, name='P5', addition='c' + 'a' * 16).status == 202     # five adding
    refused = add(bench, name='P6', addition='c' + 'b' * 16)
    assert refused.status == 429
    sync(bench, also=[prc.printer_id_for(GROUP, f'c{n:016x}') for n in range(4)]
         + [prc.printer_id_for(GROUP, 'c' + 'a' * 16)])
    for number in range(6, 10):
        assert add(bench, name=f'P{number}', addition=f'c{number:016x}').status == 202
    sync(bench, also=[prc.printer_id_for(GROUP, f'c{n:016x}') for n in list(range(4)) + list(range(6, 10))]
         + [prc.printer_id_for(GROUP, 'c' + 'a' * 16)])
    refused = add(bench, name='P11', addition='c' + 'e' * 16)
    assert (refused.status, refused.body['code']) == (409, 'delivery.too_many_printers')
