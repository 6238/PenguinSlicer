"""What a plate needs against what the printer reports (`plate_fit.py`): the refusal for the
nozzle, with the sentence naming both, and the printer object's nozzle and filament sources."""

import pytest

from penguin_delivery_relay import PlateNeeds
from penguin_delivery_relay import plate_fit
from penguin_delivery_relay.printer_reading import Nozzle, Source

HIGH_0_6 = PlateNeeds(material='PETG', nozzle_diameter_mm=0.6, nozzle_flow='high_flow')


def test_a_printer_reporting_another_diameter_is_refused():
    report = plate_fit.nozzle_refusal(HIGH_0_6, Nozzle(0.4, 'high_flow'))
    assert report['code'] == 'delivery.nozzle_mismatch'
    assert report['message'] == ('This plate was sliced for a 0.6 mm high-flow nozzle; the '
                                 'printer reports a 0.4 mm high-flow nozzle.')


def test_a_printer_reporting_another_flow_is_refused_in_the_specs_words():
    report = plate_fit.nozzle_refusal(HIGH_0_6, Nozzle(0.6, 'standard'))
    assert report == {
        'code': 'delivery.nozzle_mismatch',
        'message': 'This plate was sliced for a 0.6 mm high-flow nozzle; the printer reports '
                   'a 0.6 mm standard nozzle.',
        'remedy': 'Fit a 0.6 mm high-flow nozzle to the printer, then send the print again.',
        'retryable': False,
        'detail': 'the plate needs a nozzle of 0.6 mm, high_flow; the printer reports 0.6 mm, '
                  'standard'}


def test_the_example_refusal_is_the_relays():
    """The contract's example, under "To be built" until T13.7 moves it."""
    import os
    from service_fakes import EXAMPLES, example
    name = 'wizard-front/printer-send-nozzle-mismatch.json'
    expected = example(name if os.path.exists(os.path.join(EXAMPLES, name))
                       else 'to-be-built/' + name)
    assert plate_fit.nozzle_refusal(
        PlateNeeds('PLA', 0.4, 'high_flow'), Nozzle(0.4, 'standard')) == expected


@pytest.mark.parametrize('needs, nozzle', [
    (HIGH_0_6, Nozzle(0.6, None)),                       # the printer reports no flow
    (HIGH_0_6, Nozzle(None, 'high_flow')),               # nor a diameter
    (HIGH_0_6, None),                                    # no nozzle at all
    (None, Nozzle(0.4, 'standard')),                     # a sliced file of before the deploy
    (PlateNeeds(None, None, None), Nozzle(0.4, 'standard')),
    (PlateNeeds('PETG', None, 'high_flow'), Nozzle(0.4, 'high_flow')),
    (PlateNeeds('PETG', 0.6, None), Nozzle(0.6, 'standard')),
    (HIGH_0_6, Nozzle(0.6, 'high_flow')),
    # needs of a type the front server should have passed as None are not checked
    (PlateNeeds('PETG', float('nan'), 'turbo'), Nozzle(0.4, 'standard')),
    (PlateNeeds('PETG', '0.6', None), Nozzle(0.4, 'standard')),
    (PlateNeeds('PETG', -0.6, True), Nozzle(0.4, 'standard')),
])
def test_whatever_either_side_lacks_is_not_checked(needs, nozzle):
    assert plate_fit.nozzle_refusal(needs, nozzle) is None


@pytest.mark.parametrize('needed', [0.6000000238418579, 0.604, 0.596])
def test_the_diameters_are_compared_after_each_is_rounded_to_the_hundredth(needed):
    needs = PlateNeeds('PETG', needed, 'high_flow')
    assert plate_fit.nozzle_refusal(needs, Nozzle(0.6, 'high_flow')) is None
    assert plate_fit.nozzle_refusal(PlateNeeds('PETG', 0.61, None), Nozzle(0.6, None))


@pytest.mark.parametrize('needs, nozzle, message', [
    (PlateNeeds(None, 0.6, None), Nozzle(0.4, 'standard'),
     'This plate was sliced for a 0.6 mm nozzle; the printer reports a 0.4 mm standard '
     'nozzle.'),
    (PlateNeeds(None, None, 'high_flow'), Nozzle(None, 'standard'),
     'This plate was sliced for a high-flow nozzle; the printer reports a standard nozzle.'),
    (PlateNeeds(None, 0.4, 'standard'), Nozzle(0.25, None),
     'This plate was sliced for a 0.4 mm standard nozzle; the printer reports a 0.25 mm '
     'nozzle.'),
])
def test_the_sentence_names_what_each_side_says(needs, nozzle, message):
    assert plate_fit.nozzle_refusal(needs, nozzle)['message'] == message


def test_the_nozzle_object():
    assert plate_fit.nozzle_object(Nozzle(0.6, 'high_flow')) == \
        {'diameter_mm': 0.6, 'flow': 'high_flow'}
    assert plate_fit.nozzle_object(None) is None


def source(kind='ams', unit=0, slot=0, *, empty=False, unit_kind='ams', material='PLA'):
    place = {'kind': 'external'} if kind == 'external' else \
        {'kind': 'ams', 'unit': unit, 'slot': slot}
    return Source(place=place, material=material, colour='#E4572E', name='PLA Basic',
                  identified=True, loaded=False, empty=empty,
                  unit_kind=None if kind == 'external' else unit_kind)


CANNOT = 'The printer connector cannot start a print from this unit.'


def test_without_the_ability_only_the_external_spool_is_choosable():
    objects = plate_fit.source_objects(
        [source('external'), source(slot=0), source(slot=1, empty=True),
         source(unit=128, unit_kind='ams_ht')], can_choose=False)
    assert [(o['choosable'], o['reason']) for o in objects] == [
        (True, None), (False, CANNOT), (False, CANNOT), (False, CANNOT)]
    assert objects[0] == {'place': {'kind': 'external'}, 'material': 'PLA',
                          'colour': '#E4572E', 'name': 'PLA Basic', 'identified': True,
                          'loaded': False, 'empty': False, 'choosable': True, 'reason': None}


def test_with_the_ability_an_empty_slot_and_a_kind_not_named_are_not_choosable():
    objects = plate_fit.source_objects(
        [source('external'), source(slot=0), source(slot=1, empty=True),
         source(unit=40, unit_kind=None)], can_choose=True)
    assert [(o['choosable'], o['reason']) for o in objects] == [
        (True, None), (True, None), (False, 'This slot is empty.'), (False, CANNOT)]


def test_no_sources_is_null():
    assert plate_fit.source_objects(None, can_choose=True) is None


def test_the_verdict_on_a_plate_at_this_pull_request():
    refused = plate_fit.for_plate(HIGH_0_6, Nozzle(0.6, 'standard'))
    assert refused['send_allowed'] is False
    assert refused['refusal'] == plate_fit.nozzle_refusal(HIGH_0_6, Nozzle(0.6, 'standard'))
    assert (refused['print_from'], refused['warnings']) == (None, [])
    assert plate_fit.for_plate(PlateNeeds(None, None, None), None) == {
        'print_from': None, 'send_allowed': True, 'refusal': None, 'warnings': []}
