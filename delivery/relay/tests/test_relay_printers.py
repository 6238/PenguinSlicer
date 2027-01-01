"""The Printers section's calls on the relay's side (several printers' details, "The Printers
section", "When things fail", "Two users at once"; contracts/relay-caller.md, To be built):
`GET /api/printers`, pairing a printer connector with its refusals, renames last write wins, a
printer's form with its list of nozzles, and the history entries they leave.

The contract's Relay on the fakes of service_fakes, on the fake clock."""

import pytest

from penguin_delivery_relay import RelaySettings

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, SAM, Bench, example, same_shape

SAVE = 'k8w2n5q1x7c3b9m4v6zt'
STANDARD_04 = {'diameter_mm': 0.4, 'flow': 'standard'}
HIGH_06 = {'diameter_mm': 0.6, 'flow': 'high_flow'}


def fitted(bench):
    """A sync whose printer's report names a 0.4 mm nozzle and no flow."""
    report = {'gcode_state': 'IDLE', 'print_error': 0, 'hms': [], 'nozzle_diameter': '0.4'}
    assert bench.sync(dict(IDLE, printer_report=report, printer_report_cut=False)) \
        .status_code == 200
    return bench


def history_bench():
    written = []
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, changes_per_minute=1000))
    bench.relay.history = lambda group, user, entry, lines: written.append(
        (entry, user, lines)) or True
    fitted(bench.paired())
    return bench, written


# -- GET /api/printers ----------------------------------------------------------------------------

def test_the_printers_list_has_the_contracts_shape():
    bench = Bench().paired()
    body = bench.relay.printers(SAM).body
    expected = example('wizard-front/printers.json')
    assert set(body) == set(expected)
    same_shape(body['connectors'][0], dict(expected['connectors'][0], adds={'prusa': 'yes', 'prusa_models': 'yes'}),
               'connector')
    printer = body['printers'][0]
    assert set(printer) == set(expected['printers'][1]) | {'kind'}
    assert (printer['id'], printer['name'], printer['printer_connector']) == (
        bench.printer_id, 'Shop H2S', {'id': CONNECTOR, 'name': 'Shop'})
    assert 'address' not in printer
    assert body['connectors'][0]['state'] == 'online'
    assert body['connectors'][0]['paired']['by'] == {'name': 'Alex Chen', 'you': False}


def test_the_list_is_limited_as_every_question_about_the_printer():
    bench = Bench(settings=RelaySettings(end_settle_s=0.0, status_per_minute=1))
    assert bench.relay.printers(ALEX).status == 200
    assert bench.relay.printers(ALEX).status == 429


# -- pairing --------------------------------------------------------------------------------------

def test_a_taken_name_and_too_many_connectors_are_refused():
    bench = Bench(settings=RelaySettings(changes_per_minute=1000)).paired()
    bench.offer(code='C7NRE0H8', connector='d' + '1' * 16)
    answer = bench.relay.pair_connector(SAM, 'C7NRE0H8', ' SHOP ')
    assert (answer.status, answer.body['code']) == (409, 'delivery.connector_name_taken')
    assert answer.body['message'] == 'Another printer connector of this Onshape group is named SHOP.'
    answer = bench.relay.pair_connector(SAM, 'C7NRE0H8', '')
    assert (answer.status, answer.body['code']) == (422, 'delivery.name_invalid')


def test_twenty_connectors_is_the_limit():
    bench = Bench(settings=RelaySettings(changes_per_minute=1000, wrong_codes_per_minute=1000,
                                         offers_per_address_per_minute=1000))
    codes = [f'C7NRE{n:03d}'.replace('0', 'A').replace('1', 'B') for n in range(21)]
    for number, code in enumerate(codes[:20]):
        bench.offer(code=code, connector=f'd{number:016x}')
        assert bench.relay.pair_connector(ALEX, code, f'C{number}').status == 201
    bench.offer(code=codes[20], connector='d' + 'f' * 16)
    answer = bench.relay.pair_connector(ALEX, codes[20], 'C20')
    assert (answer.status, answer.body['code']) == (409, 'delivery.too_many_connectors')


# -- renames ----------------------------------------------------------------------------------------

def test_a_connectors_rename_is_last_write_wins_with_a_history_entry_each():
    bench, written = history_bench()
    revision = bench.connector_record()['revision']
    assert bench.relay.rename_connector(ALEX, CONNECTOR, 'Workshop').body == {
        'connector': CONNECTOR, 'name': 'Workshop', 'revision': revision + 1,
        'configuration': ALEX.group}
    assert bench.relay.rename_connector(SAM, CONNECTOR, 'Garage').body['name'] == 'Garage'
    renames = [lines for _e, _u, lines in written if lines[0]['how'] == 'renamed']
    assert renames == [[{'what': 'printer_connector', 'how': 'renamed', 'name': 'Workshop',
                         'old_name': 'Shop'}],
                       [{'what': 'printer_connector', 'how': 'renamed', 'name': 'Garage',
                         'old_name': 'Workshop'}]]
    assert bench.connector_record()['renamed_by']['name'] == 'Sam Rivera'
    assert bench.sync().get_json()['connector_name'] == 'Garage'
    answer = bench.relay.rename_connector(ALEX, 'd' + '2' * 16, 'X')
    assert (answer.status, answer.body['code']) == (404, 'delivery.connector_unknown')


def test_a_printers_rename_is_last_write_wins_and_names_it_on_the_connectors_screen():
    bench, written = history_bench()
    answer = bench.relay.update_printer(ALEX, bench.printer_id, SAVE, name='Garage H2S')
    assert answer.status == 200 and answer.body['name'] == 'Garage H2S'
    assert bench.sync().get_json()['printers'][0]['name'] == 'Garage H2S'
    assert written[-1][2] == [{'what': 'printer', 'how': 'renamed', 'name': 'Garage H2S',
                               'old_name': 'Shop H2S'}]


# -- a printer's form -------------------------------------------------------------------------------

def test_the_first_report_writes_the_fitted_nozzle_into_an_empty_list():
    bench = Bench().paired()
    assert bench.printer_record()['nozzles'] == []
    fitted(bench)
    record = bench.printer_record()
    # A nozzle reported with no flow is written in the list as standard.
    assert record['nozzles'] == [STANDARD_04]
    assert record['nozzle'] == {'diameter_mm': 0.4, 'flow': None}


def test_a_form_applies_removals_then_additions_to_the_list_as_stored():
    bench, written = history_bench()
    answer = bench.relay.update_printer(ALEX, bench.printer_id, SAVE,
                                        nozzles_added=[STANDARD_04, HIGH_06])
    assert answer.body['nozzles'] == [STANDARD_04, HIGH_06]
    assert written[-1][2] == [{'what': 'nozzle', 'how': 'added', 'name': 'Shop H2S',
                               'nozzle': HIGH_06}]
    # A repeat of one press writes nothing and leaves no second entry.
    entries = len(written)
    again = bench.relay.update_printer(ALEX, bench.printer_id, SAVE,
                                       nozzles_added=[HIGH_06])
    assert again.body == answer.body and len(written) == entries
    removed = bench.relay.update_printer(SAM, bench.printer_id, 'b' * 20,
                                         nozzles_removed=[STANDARD_04])
    assert removed.body['nozzles'] == [HIGH_06]


def test_two_users_adding_different_nozzles_both_keep_theirs():
    bench, written = history_bench()
    other = bench.restarted()                          # its memory behind the first write
    other.relay.printers(SAM)
    bench.relay.update_printer(ALEX, bench.printer_id, 'a' * 20, nozzles_added=[HIGH_06])
    other.relay.update_printer(SAM, bench.printer_id, 'b' * 20,
                               nozzles_added=[{'diameter_mm': 0.8, 'flow': 'standard'}])
    assert bench.printer_record()['nozzles'] == [
        STANDARD_04, HIGH_06, {'diameter_mm': 0.8, 'flow': 'standard'}]


@pytest.mark.parametrize('removed, added', [
    ([STANDARD_04], []), ([], [{'diameter_mm': 0.7, 'flow': 'standard'}]),
    ([], [{'diameter_mm': 0.2, 'flow': 'high_flow'}])])
def test_a_list_left_empty_or_of_a_nozzle_not_sliced_for_is_refused(removed, added):
    bench = fitted(Bench().paired())
    answer = bench.relay.update_printer(ALEX, bench.printer_id, SAVE, nozzles_removed=removed,
                                        nozzles_added=added)
    assert (answer.status, answer.body['code']) == (422, 'delivery.nozzles_invalid')
    assert bench.printer_record()['nozzles'] == [STANDARD_04]


def test_a_printer_name_taken_is_refused():
    bench = Bench().paired()
    bench.relay.add_printer(ALEX, CONNECTOR, 'Garage', {
        'serial': '0938TESTPRINTR2', 'address': '192.168.1.52', 'access_code': '1234abcd'},
        'c' + '4' * 16)
    answer = bench.relay.update_printer(ALEX, bench.printer_id, SAVE, name='garage')
    assert (answer.status, answer.body['code']) == (409, 'delivery.printer_name_taken')


def test_a_pairing_and_an_additions_completion_are_history_entries():
    bench, written = history_bench()
    whats = [lines[0] for _e, _u, lines in written]
    assert {'what': 'printer_connector', 'how': 'added', 'name': 'Shop'} in whats
    for entry, user, _lines in written:
        assert len(entry) == 20 and entry.isalnum() and entry.islower() or entry.isdigit()
        assert user == {'user_key': ALEX.user_key, 'name': 'Alex Chen'}
