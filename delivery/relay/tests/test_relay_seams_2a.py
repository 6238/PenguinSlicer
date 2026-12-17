"""The seams unit 2A of the build before other Onshape groups landed in the relay, for the units
that fill them without editing service.py or connector_app.py: model_families.py (2M) and
printer_values.py (2V). Each function answers as the code did before it existed, and each is
called where the plan says, which these tests show by standing in for it."""

import pytest

from penguin_delivery_relay import Relay, RelaySettings, SecretKeys, errors
from penguin_delivery_relay import model_families as mf
from penguin_delivery_relay import printer_values as pv

from service_fakes import (ALEX, CONNECTOR, IDLE, KEY, Bench, Clock, Log, MemoryStore,
                           SlicedFiles, sliced_file)

H2S_FAMILY = {'standing': 'seen', 'start_address': 'store', 'upload_folder': '',
              'whole_report_every_s': 3, 'reports': 'whole'}


def error_code(bench, job):
    """The code of a delivery job's error report, as the page reads it."""
    return bench.relay.delivery(ALEX, job).body['progress']['error']['code']


# -- model_families, as the code was before it ------------------------------------------------

@pytest.mark.parametrize('model', ['H2S', 'Bambu Lab H2S', ' H2S '])
def test_the_h2s_is_seen_in_either_form(model):
    assert mf.model_standing(model) == 'seen'
    assert mf.printer_family(model) == H2S_FAMILY


@pytest.mark.parametrize('model', [None, '', 'X1 Carbon', 'Bambu Lab P1S', 'H2D', 7])
def test_every_other_model_is_not_known_until_2m_fills_the_table(model):
    assert mf.model_standing(model) == 'model_not_known'
    assert mf.printer_family(model) is None


def test_the_other_functions_answer_as_before():
    assert mf.send_refusal({'printer_model': 'X1 Carbon'}, object()) is None
    assert mf.start_refusal({'command': 'project_file', 'result': 'failed',
                             'reason': 'verify'}) is None
    assert mf.model_seen('p0123456789abcdef', 'P1S', lambda *a, **k: 1 / 0) is None
    assert mf.printer_fields({'printer_model': 'P1S'}) == {'model_standing': 'seen',
                                                          'printer_warnings': []}
    assert mf.printer_fields(None) == {'model_standing': 'model_not_known',
                                       'printer_warnings': []}


@pytest.mark.parametrize('serial, key', [('093abc', '093'), ('01P00A', '01P'), ('ab', 'AB'),
                                         (None, None), ('', None)])
def test_the_table_key_is_the_serials_first_three_characters(serial, key):
    assert mf.table_key('H2S', serial) == key


# -- printer_values, as the code was before it ------------------------------------------------

def test_no_ask_is_held_and_no_value_passes():
    assert pv.asks_for('g', 'd') == []
    assert pv.answer('g', 'd', {'ask': 'v0', 'printer': 'p0', 'missing': True},
                     lambda *a, **k: None) is False
    assert pv.values_in_hand() == frozenset()


# -- the calls in place -----------------------------------------------------------------------

def test_the_relay_takes_a_history_callable_and_none_by_default():
    def made(**extra):
        return Relay(store=MemoryStore(), sliced_files=SlicedFiles(Clock()), clock=Clock(),
                     log=Log(), secret_keys=SecretKeys(current=KEY),
                     settings=RelaySettings(), **extra)
    assert made().history is None
    history = lambda group, user, entry, lines: True  # noqa: E731
    assert made(history=history).history is history


def test_the_printer_object_carries_the_two_fields_of_printer_fields():
    bench = Bench()
    assert bench.relay.printer(ALEX).body['printer']['model_standing'] == 'model_not_known'
    bench.paired()
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['model_standing'] == 'seen'
    assert printer['printer_warnings'] == []


def test_printer_fields_is_given_the_paired_printer_record(monkeypatch):
    seen = []
    monkeypatch.setattr(mf, 'printer_fields', lambda record: seen.append(record) or
                        {'model_standing': 'believed', 'printer_warnings': [{'code': 'x'}]})
    bench = Bench().paired()
    printer = bench.relay.printer(ALEX).body['printer']
    assert (printer['model_standing'], printer['printer_warnings']) == ('believed', [{'code': 'x'}])
    assert seen[-1]['connector'] == CONNECTOR


def test_a_sync_answer_names_no_ask_and_the_printers_family_is_ready_for_it():
    bench = Bench().paired()
    answer = bench.sync().get_json()
    assert 'values_asked' not in answer and 'printers' not in answer
    printer = (ALEX.group, CONNECTOR)
    assert bench.relay.sync_printers(printer) == [{'printer': None, 'name': 'Shop H2S',
                                                   'printer_family': H2S_FAMILY}]
    assert bench.relay.sync_printers((ALEX.group, 'd0000000000000a1')) == []


def test_a_sync_answer_names_the_asks_printer_values_holds(monkeypatch):
    asked = []
    monkeypatch.setattr(pv, 'asks_for', lambda group, connector: asked.append(
        (group, connector)) or [{'ask': 'v0000000000000001', 'printer': 'p0000000000000001'}])
    bench = Bench().paired()
    answer = bench.sync().get_json()
    assert answer['values_asked'] == [{'ask': 'v0000000000000001',
                                       'printer': 'p0000000000000001'}]
    assert asked[-1][0] == ALEX.group


def test_values_in_hand_joins_the_values_printer_values_holds(monkeypatch):
    monkeypatch.setattr(pv, 'values_in_hand', lambda: frozenset({'MADEUPSERIAL01'}))
    assert 'MADEUPSERIAL01' in Bench().relay.values_in_hand()


def test_a_send_is_refused_by_send_refusal(monkeypatch):
    bench = Bench().paired()
    report = errors.report_for_code('delivery.storage_card_missing', name='Shop H2S',
                                    detail='card 0')
    monkeypatch.setattr(mf, 'send_refusal', lambda record, plate: report)
    sliced = sliced_file()
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert answer.status == 409
    assert answer.body['code'] == 'delivery.storage_card_missing'


def test_the_starts_answer_is_read_by_start_refusal(monkeypatch):
    read = []
    monkeypatch.setattr(mf, 'start_refusal', lambda answer: read.append(answer)
                        or 'delivery.start_refused_unverified')
    bench = Bench().paired()
    job = bench.collected()
    answer = {'command': 'project_file', 'result': 'failed', 'reason': 'verify failed'}
    assert bench.ack(job, ok=True, start_answer=answer).status_code == 200
    assert read == [answer]
    assert error_code(bench, job) == 'delivery.start_refused_unverified'


def test_an_ack_without_a_start_answer_reads_as_before(monkeypatch):
    read = []
    monkeypatch.setattr(mf, 'start_refusal', lambda answer: read.append(answer))
    bench = Bench().paired()
    job = bench.collected()
    assert bench.ack(job, ok=False, error='The upload failed.',
                     code='delivery.upload_failed').status_code == 200
    assert read == [None]
    assert error_code(bench, job) == 'delivery.upload_failed'


def test_the_fault_tables_are_looked_up_by_table_key(monkeypatch):
    keys = []
    monkeypatch.setattr(mf, 'table_key', lambda model, serial: keys.append((model, serial))
                        or 'XYZ')
    bench = Bench().paired()
    bench.sync()
    assert keys and all(model == 'H2S' and isinstance(serial, str) for model, serial in keys)


def test_the_model_a_sync_names_is_handed_to_model_seen(monkeypatch):
    seen = []
    monkeypatch.setattr(mf, 'model_seen', lambda printer, model, write_line: seen.append(
        (printer, model)))
    bench = Bench().paired()
    bench.sync(dict(IDLE, printer={'model': 'P1S', 'name': 'Shop H2S', 'serial': '01P00A'}))
    assert seen and seen[-1][1] == 'P1S'
    assert seen[-1][0].startswith('p') and len(seen[-1][0]) == 17


# -- the connector's answer for the three values ----------------------------------------------

def test_an_answer_for_an_ask_the_relay_does_not_hold_is_404():
    bench = Bench().paired()
    answer = bench.client.post('/printer/connector/printer-values', headers=bench.headers(),
                               json={'ask': 'v0000000000000001', 'printer': 'p0000000000000001',
                                     'missing': True})
    assert answer.status_code == 404
    assert answer.get_json() == {'error': 'unknown ask'}


def test_an_answer_printer_values_takes_is_204(monkeypatch):
    given = []
    monkeypatch.setattr(pv, 'answer', lambda group, connector, body, write_line: given.append(
        (group, connector, body)) or True)
    bench = Bench().paired()
    body = {'ask': 'v0000000000000001', 'printer': 'p0000000000000001',
            'values': {'serial': 'MADEUP', 'address': '10.0.0.9', 'access_code': 'AC9Q7Z31'}}
    answer = bench.client.post('/printer/connector/printer-values', headers=bench.headers(),
                               json=body)
    assert answer.status_code == 204
    assert given == [(ALEX.group, given[0][1], body)]
    assert all('AC9Q7Z31' not in repr(line) for line in bench.log)


def test_the_answer_route_takes_the_token_and_at_most_1024_bytes():
    bench = Bench().paired()
    assert bench.client.post('/printer/connector/printer-values', json={},
                             headers={'Authorization': 'Bearer nope'}).status_code == 401
    big = {'ask': 'v0000000000000001', 'printer': 'p', 'pad': 'x' * 1100}
    assert bench.client.post('/printer/connector/printer-values', json=big,
                             headers=bench.headers()).status_code == 413
