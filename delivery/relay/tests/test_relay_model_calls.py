"""The relay's calls into unit 2M's module for other Bambu Lab models
(docs/orchestration/before-other-teams/build/2M.md, "Calls missing in service.py"): the reading
handed to the send's refusal and to the printer's fields, the model's refusal before the
nozzle's, `for_plate` refused for the model, `model_seen` told its line's fields, the sync
answer's `model_marks` from the relay's one table, and the record's model in the one form.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock."""

import dataclasses

from penguin_delivery_relay import PlateNeeds
from penguin_delivery_relay import model_families as mf
from penguin_delivery_relay import printer_reading as pr

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, Bench, sliced_file


def paired(model='Bambu Lab H2S'):
    bench = Bench()
    bench.connector_paired()
    bench.printer_added(model=model)
    short = model[len('Bambu Lab '):] if model else None
    assert bench.sync(dict(IDLE, printer={'model': short})).status_code == 200
    return bench


def test_the_send_and_the_printer_fields_are_given_the_reading(monkeypatch):
    bench = paired()
    seen = []
    monkeypatch.setattr(mf, 'send_refusal', lambda printer, plate, reading=None:
                        seen.append(('send', reading)) or None)
    real_fields = mf.printer_fields
    monkeypatch.setattr(mf, 'printer_fields', lambda printer, reading=None:
                        seen.append(('fields', reading)) or real_fields(printer, reading))
    bench.relay.printer(ALEX)
    bench.files.add(sliced_file())
    bench.relay.send(ALEX, sliced_file())
    assert {kind for kind, reading in seen if reading is not None} == {'send', 'fields'}


def test_the_models_refusal_comes_before_the_nozzles():
    bench = paired(model='Bambu Lab Z9 Turbo')
    needs = PlateNeeds(material='PETG', nozzle_diameter_mm=0.4, nozzle_flow='standard')
    sliced = dataclasses.replace(sliced_file(), needs=needs)
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert answer.body['code'] == 'delivery.model_cannot_be_sent_to'


def test_a_plate_sliced_for_another_printer_type_is_refused_from_its_printer_model():
    """`PlateNeeds.printer_model`, the sliced file's summary's (contracts/sliced-file.md), which
    the front server passes on: a plate sliced for a P1S is refused at an H2S."""
    bench = paired()
    needs = PlateNeeds(material='PETG', nozzle_diameter_mm=0.6, nozzle_flow='high_flow',
                       printer_model='Bambu Lab P1S')
    sliced = dataclasses.replace(sliced_file(), needs=needs)
    bench.files.add(sliced)
    answer = bench.relay.send(ALEX, sliced)
    assert (answer.status, answer.body['code']) == (409, 'delivery.plate_for_another_model')
    same = dataclasses.replace(sliced_file('6f3c9d20'), needs=dataclasses.replace(
        needs, printer_model='Bambu Lab H2S'))
    bench.files.add(same)
    assert bench.relay.send(ALEX, same).status == 202


def test_for_plate_is_refused_for_a_model_that_cannot_be_sent_to():
    bench = paired(model='Bambu Lab Z9 Turbo')
    needs = PlateNeeds(material='PETG', nozzle_diameter_mm=0.6, nozzle_flow='high_flow')
    [printer] = bench.relay.printers(ALEX, needs).body['printers']
    for_plate = printer['for_plate']
    assert for_plate['send_allowed'] is False
    assert for_plate['refusal']['code'] == 'delivery.model_cannot_be_sent_to'


def test_model_seen_is_told_the_lines_fields(monkeypatch):
    seen = []
    monkeypatch.setattr(mf, 'model_seen', lambda printer_id, model, write_line, **fields:
                        seen.append((printer_id, model, fields)))
    bench = paired()
    printer_id, model, fields = seen[-1]
    assert (printer_id, model) == (bench.printer_id, 'Bambu Lab H2S')
    assert (fields['group'], fields['connector'], fields['printer_name']) == \
        (GROUP, CONNECTOR, 'Shop H2S')


def test_the_sync_answer_gives_the_relays_model_marks():
    bench = paired()
    assert bench.sync().get_json()['model_marks'] == pr.model_marks()


def test_the_records_model_is_the_one_form_for_a_listed_model_and_the_text_else():
    bench = paired(model=None)
    bench.sync(dict(IDLE, printer={'model': 'h2s'}))
    assert bench.printer_record()['model'] == 'Bambu Lab H2S'
    bench.sync(dict(IDLE, printer={'model': 'Z9 Turbo'}))
    assert bench.printer_record()['model'] == 'Bambu Lab Z9 Turbo'
