"""Other Bambu Lab models in the relay (docs/specs/2026-12-15-other-bambu-models-design-details.md):
the family table and its marks, each model's standing, the model's identity, the refusals at
Send and the warning, the start's refusal, the line of a model not yet seen and the key of the
fault tables. Every model but the H2S is believed: these tests hold the code to the table, not
the table to the printers."""

from dataclasses import dataclass
from typing import Optional

import pytest

from penguin_delivery_relay import errors, faults, plate_fit
from penguin_delivery_relay import model_families as mf
from penguin_delivery_relay import printer_reading as pr
from penguin_delivery_relay.contract import PlateNeeds
from penguin_delivery_relay.printer_reading import Nozzle

PRINTER_ID = 'p9a4d7e2c05b1f836'


@dataclass(frozen=True)
class Plate:
    """What the plate needs, with the sliced file's `printer_model` (the wider catalog's
    change, which `PlateNeeds` has not taken yet)."""
    material: Optional[str] = 'PETG'
    nozzle_diameter_mm: Optional[float] = 0.6
    nozzle_flow: Optional[str] = 'high_flow'
    filament_id: Optional[str] = None
    filament_profile: Optional[str] = None
    printer_model: Optional[str] = None


def record(model, name='Shop printer', **more):
    """A printer record as unit 2R keeps it: `model` in the one form, never a serial."""
    return dict({'printer': PRINTER_ID, 'name': name, 'model': model}, **more)


class Lines(list):
    """A relay's `log(event, **fields)`."""
    def __call__(self, event, **fields):
        self.append((event, {k: v for k, v in fields.items() if v is not None}))


class Unread(list):
    """The reading's `log(path, value)`, for what it cannot read."""
    def __call__(self, path, value):
        self.append((path, value))


# -- the family table ------------------------------------------------------------------------

def test_every_cell_of_the_family_table_carries_a_mark():
    for family, row in mf.MODEL_FAMILIES.items():
        assert set(row) == set(mf.FAMILY_FIELDS) | {'models'}, family
        for name, fact in row.items():
            facts = row['models'].values() if name == 'models' else [fact]
            for each in facts:
                assert isinstance(each, mf.Fact), (family, name)
                assert isinstance(each.mark, str) and each.mark.strip(), (family, name)
        for model, fact in row['models'].items():
            assert fact.value in mf.STANDINGS, (family, model)


def test_only_the_h2s_is_seen_and_every_other_mark_is_believed():
    for family, row in mf.MODEL_FAMILIES.items():
        for model, fact in row['models'].items():
            assert (fact.value == 'seen') == (model == 'H2S'), model
            if fact.value != 'seen':
                assert not fact.mark.startswith('seen'), model
        for name in mf.FAMILY_FIELDS:
            seen = row[name].mark.startswith('seen')
            assert not seen or family == 'H2', (family, name)


def test_the_families_and_their_models_are_the_specs():
    assert {family: sorted(row['models']) for family, row in mf.MODEL_FAMILIES.items()} == {
        'X1': ['X1', 'X1 Carbon', 'X1E'], 'P1': ['P1P', 'P1S'], 'A1': ['A1', 'A1 mini'],
        'P2S': ['P2S'], 'H2': ['H2S'], 'MK3': ['MK3S+'],
        'Prusa': ['CORE One', 'CORE One L', 'MINI+', 'MK3.5', 'MK4', 'MK4S', 'XL']}
    assert sorted(mf.TWO_NOZZLE_MODELS) == ['H2D', 'H2D Pro', 'X2D']


def test_every_model_the_tables_name_is_a_model_of_the_relays_one_table():
    names = {name for name, _mark in pr.MODEL_IDS.values()}
    listed = {m for row in mf.MODEL_FAMILIES.values() for m in row['models']}
    assert listed | set(mf.TWO_NOZZLE_MODELS) <= names | set(pr.PRUSA_MODELS)


def test_a_fault_prefix_of_a_family_names_a_table_the_relay_holds():
    for family, row in mf.MODEL_FAMILIES.items():
        for prefix in row['fault_prefixes'].value:
            assert faults.message(prefix, '05008061') is not None or \
                faults.message(prefix, '0300010000010001') is not None or \
                faults._table(prefix) is not None, (family, prefix)


# -- the standing ----------------------------------------------------------------------------

@pytest.mark.parametrize('model, standing', [
    ('H2S', 'seen'), ('Bambu Lab H2S', 'seen'), ('O1S', 'seen'),
    ('X1 Carbon', 'believed'), ('BL-P001', 'believed'), ('X1', 'believed'),
    ('BL-P002', 'believed'), ('X1E', 'believed'), ('C13', 'believed'),
    ('P1P', 'believed'), ('C11', 'believed'), ('Bambu Lab P1S', 'believed'),
    ('C12', 'believed'), ('A1', 'believed'), ('N2S', 'believed'),
    ('A1 mini', 'believed'), ('bambu lab a1 MINI', 'believed'), ('N1', 'believed'),
    ('P2S', 'slicing_only'), ('N7', 'slicing_only'),
    ('H2D', 'two_nozzles'), ('O1D', 'two_nozzles'), ('H2D Pro', 'two_nozzles'),
    ('O1E', 'two_nozzles'), ('X2D', 'two_nozzles'), ('N6', 'two_nozzles'),
    ('H2C', 'not_in_catalog'), ('O1C', 'not_in_catalog'), ('O1C2', 'not_in_catalog'),
    ('A2L', 'not_in_catalog'), ('N9', 'not_in_catalog'),
    ('Bambu Lab Z9 Turbo', 'not_in_catalog'), ('Z9', 'not_in_catalog'),
    (None, 'model_not_known'), ('', 'model_not_known'), ('   ', 'model_not_known'),
    (7, 'model_not_known'), (['H2S'], 'model_not_known')])
def test_the_standing_of_every_model_of_the_relays_table(model, standing):
    assert mf.model_standing(model) == standing


def test_every_model_id_of_the_relays_table_has_a_standing_other_than_not_known():
    for model_id, (name, _mark) in pr.MODEL_IDS.items():
        assert mf.model_standing(model_id) == mf.model_standing(name) != 'model_not_known'


@pytest.mark.parametrize('model, serial, standing', [
    (None, '0930000A0000001', 'seen'),             # no answer: the serial's prefix
    ('', '01P00A0000001', 'believed'),
    ('H2S', '0930000A0000001', 'seen'),            # both, agreeing
    ('X1 Carbon', '0930000A0000001', 'model_not_known'),   # both, disagreeing
    ('Z9', '0930000A0000001', 'not_in_catalog'),   # an answer no table lists wins
    (None, 'ZZZ0000', 'model_not_known')])
def test_the_answer_wins_and_the_prefix_is_read_only_without_one(model, serial, standing):
    assert mf.model_standing(model, serial) == standing


def test_the_identity_names_both_when_they_disagree():
    found = pr.model_identity('Bambu Lab X1 Carbon', '0930000A0000001')
    assert (found.model, found.answer_model, found.prefix_model, found.disagrees) == \
        (None, 'X1 Carbon', 'H2S', True)
    found = pr.model_identity('Bambu Lab Z9\n‮ Turbo' + 'x' * 80, None)
    assert found.model is None and found.unlisted == ('Bambu Lab Z9 Turbo' + 'x' * 80)[:40]


def test_the_one_form_of_a_model():
    assert mf.one_form('O1S') == 'Bambu Lab H2S'
    assert mf.one_form('bambu lab a1 mini') == 'Bambu Lab A1 mini'
    assert mf.one_form('Z9') is None and mf.one_form(None) is None


# -- the family's facts in a sync answer ----------------------------------------------------

def test_printer_family_gives_the_facts_of_the_models_family():
    assert mf.printer_family('Bambu Lab H2S') == {
        'standing': 'seen', 'start_address': 'store', 'upload_folder': '',
        'whole_report_every_s': 3, 'reports': 'whole'}
    assert mf.printer_family('P1S') == {
        'standing': 'believed', 'start_address': 'sdcard', 'upload_folder': '',
        'whole_report_every_s': 300, 'reports': 'changes'}
    assert mf.printer_family('A1 mini') == mf.printer_family('P1S')
    assert mf.printer_family('X1E') == {
        'standing': 'believed', 'start_address': 'store', 'upload_folder': '',
        'whole_report_every_s': 3, 'reports': 'whole'}
    # The P2S: slicing only, every cell that decides a send not known.
    assert mf.printer_family('P2S') == {
        'standing': 'slicing_only', 'start_address': None, 'upload_folder': None,
        'whole_report_every_s': 300, 'reports': None}


@pytest.mark.parametrize('model', [None, '', 'H2D', 'X2D', 'H2C', 'Z9'])
def test_printer_family_is_null_for_a_model_with_no_family(model):
    assert mf.printer_family(model) is None


# -- the printer object's two fields ---------------------------------------------------------

def test_printer_fields_work_the_standing_out_from_the_records_model():
    assert mf.printer_fields(record('Bambu Lab P1S')) == {'model_standing': 'believed',
                                                         'printer_warnings': []}
    assert mf.printer_fields(record(None)) == {'model_standing': 'model_not_known',
                                              'printer_warnings': []}
    assert mf.printer_fields(None) == {'model_standing': 'model_not_known',
                                       'printer_warnings': []}


def test_a_paired_printer_record_of_before_is_read_by_its_model_then_its_serial():
    paired = {'connector': 'd0', 'printer_name': 'Shop H2S', 'printer_model': 'H2S',
              'printer_serial': '01P00A'}
    assert mf.printer_fields(paired)['model_standing'] == 'seen'
    del paired['printer_model']
    assert mf.printer_fields(paired)['model_standing'] == 'believed'    # 01P: a P1S


def test_the_signed_commands_warning_is_a_whole_error_report():
    reading = pr.read({'fun': '35FF1AFFF9CB3'}, None, Unread())
    assert reading.signed_only is True
    fields = mf.printer_fields(record('Bambu Lab P1S', name='Shop P1S'), reading=reading)
    assert fields['model_standing'] == 'believed'
    (warning,) = fields['printer_warnings']
    assert warning == {
        'code': 'delivery.signed_commands_possible',
        'message': 'Shop P1S may not take commands from PenguinSlicer.',
        'remedy': 'If the print does not start, check that LAN Only Mode and Developer Mode '
                  'are on.',
        'retryable': False,
        'detail': "the printer's report sets bit 0x20000000 of fun"}


def test_a_clear_or_unknown_signing_bit_warns_of_nothing():
    for report in ({'fun': '35FF18FFF9CB3'}, {}, {'fun': 'zz'}):     # the H2S's fun: clear
        reading = pr.read(report, None, Unread())
        assert mf.printer_fields(record('H2S'), reading=reading)['printer_warnings'] == []


# -- the refusals at Send --------------------------------------------------------------------

@pytest.mark.parametrize('model, variant, message', [
    ('Bambu Lab P2S', 'slicing_only', 'PenguinSlicer cannot send to a Bambu Lab P2S yet.'),
    ('Bambu Lab H2D', 'two_nozzles',
     'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.'),
    ('Bambu Lab H2C', 'not_in_catalog', 'PenguinSlicer does not slice for a Bambu Lab H2C yet.'),
    ('Z9 Turbo', 'not_in_catalog', 'PenguinSlicer does not slice for a Z9 Turbo yet.'),
    (None, 'model_not_known',
     'Shop printer has not told PenguinSlicer which Bambu Lab model it is.')])
def test_a_model_that_cannot_be_sent_to_is_refused(model, variant, message):
    report = mf.send_refusal(record(model), Plate())
    assert report['code'] == 'delivery.model_cannot_be_sent_to'
    assert report['message'] == message
    assert report['remedy'] == 'Choose another printer.'
    assert report['retryable'] is False
    assert report['detail'].startswith(f'{variant}: printer {PRINTER_ID} ')


def test_the_refusal_reads_as_the_contracts_example():
    report = mf.send_refusal(record('Bambu Lab P2S', name='Garage P2S'), Plate())
    assert report['detail'] == \
        'slicing_only: printer p9a4d7e2c05b1f836 is a Bambu Lab P2S, standing slicing_only'


def test_a_disagreement_is_refused_in_its_own_words():
    report = mf.model_refusal('X1 Carbon', '0930000A0000001', name='Shop printer',
                              printer=PRINTER_ID)
    assert report['code'] == 'delivery.model_cannot_be_sent_to'
    assert report['message'] == 'PenguinSlicer cannot tell which Bambu Lab model Shop printer is.'
    assert report['detail'].startswith('model_disagrees: ')
    assert mf.model_refusal('H2S', None) is None


@pytest.mark.parametrize('model', ['Bambu Lab H2S', 'Bambu Lab X1 Carbon', 'P1S', 'A1 mini'])
def test_a_seen_or_believed_model_is_refused_nothing(model):
    assert mf.send_refusal(record(model), Plate()) is None
    assert mf.send_refusal(record(model), None) is None


def test_a_plate_sliced_for_another_model_is_refused():
    report = mf.send_refusal(record('Bambu Lab P1S', name='Shop P1S'),
                             Plate(printer_model='Bambu Lab H2S'))
    assert report == {
        'code': 'delivery.plate_for_another_model',
        'message': 'These parts were sliced for a Bambu Lab H2S, and Shop P1S is a Bambu Lab P1S.',
        'remedy': 'Slice them again for Shop P1S, then send.',
        'retryable': False,
        'detail': "the sliced file's printer_model is Bambu Lab H2S; printer p9a4d7e2c05b1f836 "
                  'is a Bambu Lab P1S'}


@pytest.mark.parametrize('plate_model', ['Bambu Lab P1S', 'P1S', 'bambu lab p1s', None, '',
                                         'C12'])
def test_a_plate_for_the_same_model_or_for_none_is_refused_nothing(plate_model):
    assert mf.send_refusal(record('Bambu Lab P1S'), Plate(printer_model=plate_model)) is None


def test_a_plate_of_before_with_no_printer_model_is_refused_nothing():
    assert mf.send_refusal(record('Bambu Lab P1S'),
                           PlateNeeds(material='PETG', nozzle_diameter_mm=0.4,
                                      nozzle_flow='standard')) is None


def card_reading(**report):
    return pr.read(report, None, Unread())


@pytest.mark.parametrize('report, field, state', [
    ({'home_flag': 0}, 'home_flag', 0),
    ({'home_flag': 0x100}, 'home_flag', 1),
    ({'home_flag': 0x200}, 'home_flag', 2),
    ({'home_flag': 0x300}, 'home_flag', 3),
    ({'home_flag': -1066969705}, 'home_flag', 1),       # the H2S's, as a signed integer
    ({'aux': '2001004', 'home_flag': 0}, 'aux', 1),     # the H2S's: aux wins
    ({'aux': 0x0000}, 'aux', 0), ({'aux': '2000'}, 'aux', 2), ({'aux': 0x3000}, 'aux', 3)])
def test_the_storage_card_is_read_from_aux_else_home_flag(report, field, state):
    reading = card_reading(**report)
    assert (reading.card, reading.card_field) == (state, field)


@pytest.mark.parametrize('value', ['not hex', 1.5, True, [1], -(2 ** 40)])
def test_a_card_field_of_another_form_is_a_line_and_not_known(value):
    lines = Unread()
    reading = pr.read({'home_flag': value}, None, lines)
    assert reading.card is None
    assert ('print.home_flag', value) in lines


def test_a_report_without_either_field_gives_no_card_state():
    assert card_reading().card is None


def test_a_model_that_needs_a_card_is_refused_with_none_in_it():
    reading = card_reading(home_flag=0)
    report = mf.send_refusal(record('Bambu Lab P1S', name='Shop P1S'), Plate(),
                             reading=reading)
    assert report == {
        'code': 'delivery.storage_card_missing',
        'message': 'Shop P1S has no storage card in it.',
        'remedy': 'Put a microSD card in the printer, then send again.',
        'retryable': False,
        'detail': "the P1 family needs a storage card; the printer's report reads the card "
                  'state 0 from home_flag'}


@pytest.mark.parametrize('state', [2, 3])
def test_a_card_with_a_problem_is_refused(state):
    reading = card_reading(aux=state << 12)
    report = mf.send_refusal(record('Bambu Lab A1 mini', name='Desk A1'), Plate(),
                             reading=reading)
    assert report['code'] == 'delivery.storage_card_problem'
    assert report['message'] == 'Desk A1 reports a problem with its storage card.'
    assert report['remedy'] == 'Check the card in the printer, then send again.'
    assert report['detail'].endswith(f'card state {state} from aux')


def test_a_card_is_never_asked_of_a_model_that_does_not_need_one():
    reading = card_reading(home_flag=0)
    for model in ('Bambu Lab H2S', 'Bambu Lab X1 Carbon'):
        assert mf.send_refusal(record(model), Plate(), reading=reading) is None


def test_a_card_state_not_given_or_normal_refuses_nothing():
    for reading in (None, card_reading(), card_reading(home_flag=0x100)):
        assert mf.send_refusal(record('Bambu Lab P1S'), Plate(), reading=reading) is None


def test_the_model_is_refused_before_the_plate_and_the_plate_before_the_card():
    reading = card_reading(home_flag=0)
    assert mf.send_refusal(record('Bambu Lab P2S'), Plate(printer_model='Bambu Lab H2S'),
                           reading=reading)['code'] == 'delivery.model_cannot_be_sent_to'
    assert mf.send_refusal(record('Bambu Lab P1S'), Plate(printer_model='Bambu Lab H2S'),
                           reading=reading)['code'] == 'delivery.plate_for_another_model'


def test_the_verdict_on_a_plate_takes_the_models_refusal_before_the_nozzles():
    refusal = mf.send_refusal(record('Bambu Lab P2S'), Plate())
    verdict = plate_fit.for_plate(Plate(), Nozzle(0.4, 'standard'), None, can_choose=True,
                                  model_refusal=refusal)
    assert verdict['send_allowed'] is False and verdict['refusal'] == refusal
    as_before = plate_fit.for_plate(Plate(), Nozzle(0.4, 'standard'), None, can_choose=True)
    assert as_before['refusal']['code'] == 'delivery.nozzle_mismatch'
    assert plate_fit.for_plate(Plate(), Nozzle(0.6, 'high_flow'), None, can_choose=True,
                               model_refusal=None)['send_allowed'] is True


def test_every_refusal_and_the_warning_passes_the_words_rules():
    """Each sentence a user reads here is one of errors.py's, which check_user_words.py reads;
    this holds that no figure is left unfilled."""
    reports = [mf.send_refusal(record(m), Plate()) for m in ('P2S', 'H2D', 'H2C', None)]
    reports.append(mf.send_refusal(record('P1S'), Plate(printer_model='H2S')))
    reports.append(mf.send_refusal(record('P1S'), Plate(), reading=card_reading(home_flag=0)))
    reports.append(mf.send_refusal(record('P1S'), Plate(), reading=card_reading(home_flag=0x200)))
    reports += mf.printer_fields(record('P1S'),
                                 reading=card_reading(fun='20000000'))['printer_warnings']
    for report in reports:
        assert '{' not in report['message'] + report['remedy'], report
        assert set(report) >= {'code', 'message', 'remedy', 'retryable', 'detail'}
        assert report['code'] in errors.CODES


# -- the start's answer ----------------------------------------------------------------------

@pytest.mark.parametrize('answer', [
    {'command': 'project_file', 'result': 'failed', 'reason': 'verify failed'},
    {'command': 'project_file', 'result': 'FAILED', 'reason': 'mqtt message verify failed'},
    {'command': 'project_file', 'result': 'fail', 'reason': 'Verification failed'}])
def test_a_start_refused_for_verification_ends_the_delivery_job_with_its_code(answer):
    assert mf.start_refusal(answer) == 'delivery.start_refused_unverified'


@pytest.mark.parametrize('answer', [
    None, {}, 'verify failed', {'command': 'project_file', 'result': 'success', 'reason': ''},
    {'command': 'project_file', 'result': 'failed', 'reason': 'file not found'},
    {'command': 'project_file', 'result': 'failed', 'reason': None},
    {'command': 'stop', 'result': 'failed', 'reason': 'verify failed'},
    {'command': 'project_file', 'result': 7, 'reason': 'verify failed'}])
def test_any_other_answer_leaves_the_acknowledgements_own_code(answer):
    assert mf.start_refusal(answer) is None


# -- a refused upload ------------------------------------------------------------------------

@pytest.mark.parametrize('model, answered, variant', [
    ('P1P', '553 Could not create file.', 'storage_card'),
    ('Bambu Lab A1 mini', '550 Could not create file.', 'storage_card'),
    ('H2S', '553 Could not create file.', None),
    ('H2S', '552 Exceeded storage allocation', 'storage_full'),
    ('P1S', '452 Insufficient storage space.', 'storage_full'),
    ('P1S', '426 No space left on device', 'storage_full'),
    ('P1S', '426 Failure reading network stream.', None),
    (None, '553 Could not create file.', None)])
def test_a_refused_uploads_sentence_follows_the_printers_answer(model, answered, variant):
    detail = f'3 attempts; last: the printer answered: {answered}'
    assert mf.failure_variant(model, detail) == variant
    if variant:
        report = errors.report_for_code('delivery.upload_failed', variant=variant, detail=detail)
        assert 'may be full' not in report['message'] and 'print again' in report['remedy']


# -- a model not yet seen --------------------------------------------------------------------

def test_a_believed_model_is_written_once_for_each_printer_id():
    lines = Lines()
    for _ in range(3):
        mf.model_seen(PRINTER_ID, 'P1S', lines, group='g1', connector='d1',
                      printer_name='Shop P1S')
    mf.model_seen('p0000000000000002', 'Bambu Lab P1S', lines, group='g1', connector='d1',
                  printer_name='Garage P1S')
    assert lines == [
        ('printer_model_not_yet_seen', {'group': 'g1', 'connector': 'd1', 'printer': PRINTER_ID,
                                        'printer_name': 'Shop P1S', 'model': 'Bambu Lab P1S',
                                        'family': 'P1'}),
        ('printer_model_not_yet_seen', {'group': 'g1', 'connector': 'd1',
                                        'printer': 'p0000000000000002',
                                        'printer_name': 'Garage P1S', 'model': 'Bambu Lab P1S',
                                        'family': 'P1'})]


@pytest.mark.parametrize('model, family', [('P2S', 'P2S'), ('H2D', None), ('X1E', 'X1'),
                                           ('N1', 'A1')])
def test_a_slicing_only_two_nozzle_or_believed_model_is_written(model, family):
    lines = Lines()
    mf.model_seen(PRINTER_ID, model, lines)
    (event, fields), = lines
    assert event == 'printer_model_not_yet_seen'
    assert fields.get('family') == family and fields['model'] == mf.one_form(model)


@pytest.mark.parametrize('model', ['H2S', 'Bambu Lab H2S', 'H2C', None, ''])
def test_a_seen_model_a_listed_model_outside_the_catalog_or_none_writes_nothing(model):
    lines = Lines()
    mf.model_seen(PRINTER_ID, model, lines)
    assert lines == []


def test_a_model_no_table_lists_is_written_unlisted_once():
    lines = Lines()
    for _ in range(2):
        mf.model_seen(PRINTER_ID, 'Bambu Lab Z9\n Turbo' + 'y' * 60, lines, group='g1',
                      connector='d1', printer_name='New one')
    assert lines == [
        ('printer_model_unlisted', {'group': 'g1', 'connector': 'd1', 'printer': PRINTER_ID,
                                    'model': ('Bambu Lab Z9 Turbo' + 'y' * 60)[:40]}),
        ('printer_model_not_yet_seen', {'group': 'g1', 'connector': 'd1', 'printer': PRINTER_ID,
                                        'printer_name': 'New one', 'model': 'unlisted'})]


def test_a_disagreement_is_written_naming_both_and_never_the_serial():
    lines = Lines()
    serial = '0930000A0000001'
    for _ in range(2):
        mf.model_seen(PRINTER_ID, 'X1 Carbon', lines, group='g1', connector='d1',
                      serial=serial)
    assert lines == [('printer_model_disagrees', {
        'group': 'g1', 'connector': 'd1', 'printer': PRINTER_ID, 'answer': 'Bambu Lab X1 Carbon',
        'prefix_model': 'Bambu Lab H2S'})]
    assert serial not in repr(lines) and '093' not in repr(lines)


def test_each_relay_keeps_its_own_once_marks():
    class Relay:
        def __init__(self):
            self.lines = Lines()

        def log(self, event, **fields):
            self.lines(event, **fields)

    one, two = Relay(), Relay()
    mf.model_seen(PRINTER_ID, 'P1S', one.log)
    mf.model_seen(PRINTER_ID, 'P1S', two.log)
    mf.model_seen(PRINTER_ID, 'P1S', one.log)
    assert len(one.lines) == len(two.lines) == 1


def test_a_line_that_fails_to_write_is_not_marked_written():
    def failing(event, **fields):
        raise RuntimeError('the log is down')

    lines = Lines()
    with pytest.raises(RuntimeError):
        mf.model_seen(PRINTER_ID, 'P1S', failing)
    mf.model_seen(PRINTER_ID, 'P1S', lines)
    assert [event for event, _ in lines] == ['printer_model_not_yet_seen']


# -- the key of the fault tables -------------------------------------------------------------

@pytest.mark.parametrize('model, serial, key', [
    ('H2S', None, '093'), ('Bambu Lab H2S', '01P00A', '093'),      # keyed by the model
    ('P2S', None, '22E'),
    ('X1 Carbon', '00M0000', None), ('P1S', '01P00A', None), ('A1 mini', None, None),
    (None, '0930000A0000001', '093'), (None, '239ABC', '239'),     # no model: as before
    ('H2D', '094X', '094'), ('Z9', '31B000', '31B'),
    (None, None, None), (None, '', None)])
def test_the_fault_tables_are_keyed_by_the_models_family(model, serial, key):
    assert mf.table_key(model, serial) == key


def test_a_believed_models_fault_shows_the_code_and_no_sentence():
    report = {'print_error': 0x05008061}
    h2s = pr.read(report, mf.table_key('H2S', None), Unread())
    p1s = pr.read(report, mf.table_key('P1S', '0930000A0000001'), Unread())
    assert h2s.fault.message is not None
    assert (p1s.fault.code_shown, p1s.fault.message) == ('0500-8061', None)


# -- the serial prefixes the connector is given ---------------------------------------------

def test_the_model_marks_are_the_relays_one_table_in_the_short_form():
    marks = pr.model_marks()
    assert marks == {prefix: name for prefix, (name, _mark) in pr.SERIAL_PREFIXES.items()}
    assert marks['093'] == 'H2S'
    assert all(not name.startswith('Bambu Lab') for name in marks.values())


# -- the relay's reading -------------------------------------------------------------------

def test_a_loaded_slot_the_report_does_not_list_reads_as_nothing_loaded_with_no_line():
    lines = Unread()
    report = {'ams': {'ams': [{'id': '0', 'tray': [{'id': '0', 'tray_type': 'PLA'}]}],
                      'tray_exist_bits': '1', 'tray_now': '255'},
              'device': {'extruder': {'info': [{'id': 0, 'snow': 0xFF}]}}}     # the X1 Carbon's
    sources = pr.sources(report, lines)
    assert [s.loaded for s in sources] == [False]
    assert lines == []
    report['ams']['tray_now'] = '7'                  # unit 1 slot 3, which no unit lists
    del report['device']
    assert [s.loaded for s in pr.sources(report, lines)] == [False]
    assert lines == []


@pytest.mark.parametrize('report, signed', [
    ({'fun': '20000000'}, True), ({'fun': '35FF1AFFF9CB3'}, True),
    ({'fun': '35FF18FFF9CB3'}, False),                  # the H2S's, seen clear
    ({'fun': '', 'flag3': 0x10}, True), ({'fun': '', 'flag3': 0x0F}, False),
    ({'flag3': 0x10}, True),                            # no fun at all reads as empty
    ({'fun': '0', 'flag3': 0x10}, False),               # a fun given decides alone
    ({}, None)])
def test_the_signing_bits(report, signed):
    assert pr.read(report, None, Unread()).signed_only is signed


@pytest.mark.parametrize('fun', ['not hex', 7.5, ['20000000'], True])
def test_a_fun_of_another_form_is_a_line_and_no_warning(fun):
    lines = Unread()
    reading = pr.read({'fun': fun, 'flag3': 0x10}, None, lines)
    assert reading.signed_only is None
    assert ('print.fun', fun) in lines
