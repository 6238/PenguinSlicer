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
    """The contract's example."""
    from service_fakes import example
    expected = example('wizard-front/printer-send-nozzle-mismatch.json')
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


@pytest.mark.parametrize('needed', [0.2, 0.2000000029802322, 0.204, 0.196])
@pytest.mark.parametrize('needed_flow, reported_flow', [
    ('standard', 'high_flow'), ('high_flow', 'standard'), ('standard', 'standard')])
def test_a_plate_for_a_0_2_mm_nozzle_never_compares_the_flow(needed, needed_flow, reported_flow):
    """A 0.2 mm nozzle is standard in Orca whatever the printer reports (the wider catalog's
    details, "Printer delivery at Send"): only the diameter is compared."""
    assert plate_fit.nozzle_refusal(PlateNeeds('PLA', needed, needed_flow),
                                    Nozzle(0.2, reported_flow)) is None
    assert plate_fit.nozzle_refusal(PlateNeeds('PLA', needed, needed_flow),
                                    Nozzle(0.4, reported_flow))['code'] == 'delivery.nozzle_mismatch'


def test_a_plate_for_a_0_4_mm_nozzle_still_compares_the_flow():
    report = plate_fit.nozzle_refusal(PlateNeeds('PLA', 0.4, 'standard'), Nozzle(0.4, 'high_flow'))
    assert report['code'] == 'delivery.nozzle_mismatch'
    assert report['message'] == ('This plate was sliced for a 0.4 mm standard nozzle; the printer '
                                 'reports a 0.4 mm high-flow nozzle.')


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
                          'colour': '#E4572E', 'name': 'PLA Basic', 'profile': None,
                          'identified': True,
                          'loaded': False, 'empty': False, 'choosable': True, 'reason': None}


def test_with_the_ability_an_empty_slot_and_a_kind_not_named_are_not_choosable():
    objects = plate_fit.source_objects(
        [source('external'), source(slot=0), source(slot=1, empty=True),
         source(unit=40, unit_kind=None)], can_choose=True)
    assert [(o['choosable'], o['reason']) for o in objects] == [
        (True, None), (True, None), (False, 'This slot is empty.'), (False, CANNOT)]


def test_no_sources_is_null():
    assert plate_fit.source_objects(None, can_choose=True) is None


def test_the_verdict_on_a_plate_without_sources():
    refused = plate_fit.for_plate(HIGH_0_6, Nozzle(0.6, 'standard'), None, can_choose=True)
    assert refused['send_allowed'] is False
    assert refused['refusal'] == plate_fit.nozzle_refusal(HIGH_0_6, Nozzle(0.6, 'standard'))
    assert (refused['print_from'], refused['warnings']) == (None, [])
    assert plate_fit.for_plate(PlateNeeds(None, None, None), None, None, can_choose=True) == {
        'print_from': None, 'send_allowed': True, 'refusal': None, 'warnings': []}


# -- choosing the filament source (PR-14, T14.1) ------------------------------------------

EXTERNAL = {'kind': 'external'}


def slot(unit, number):
    return {'kind': 'ams', 'unit': unit, 'slot': number}


def spool(place, material='PETG', *, loaded=False, empty=False, identified=True,
          unit_kind='ams', profile_id=None):
    """A source at `place` (EXTERNAL or `slot(u, s)`)."""
    external = place['kind'] == 'external'
    return Source(place=dict(place), material=None if empty else material, colour=None,
                  name=None, identified=identified and not empty, loaded=loaded,
                  empty=empty and not external, unit_kind=None if external else unit_kind,
                  profile_id=None if empty else profile_id)


PETG = PlateNeeds(material='PETG', nozzle_diameter_mm=None, nozzle_flow=None)


def chosen(sources, needs=PETG, can_choose=True):
    return plate_fit.choices(needs, sources, can_choose=can_choose).print_from


def test_the_loaded_source_of_the_plates_material_is_preselected():
    assert chosen([spool(EXTERNAL), spool(slot(0, 0)), spool(slot(0, 1), loaded=True)]) == \
        slot(0, 1)


def test_failing_that_the_first_ams_slot_of_the_plates_material():
    assert chosen([spool(EXTERNAL), spool(slot(0, 0), 'PLA', loaded=True),
                   spool(slot(0, 1)), spool(slot(0, 2))]) == slot(0, 1)


def test_failing_that_the_external_spool_of_the_plates_material():
    assert chosen([spool(EXTERNAL), spool(slot(0, 0), 'PLA', loaded=True)]) == EXTERNAL


def test_failing_that_nothing_is_preselected():
    assert chosen([spool(EXTERNAL, 'PLA'), spool(slot(0, 0), 'PLA', loaded=True),
                   spool(slot(0, 1), empty=True)]) is None


def test_only_a_choosable_source_is_preselected():
    # An empty slot reports no material; one of an unknown kind is never preselected.
    assert chosen([spool(EXTERNAL, 'PLA'), spool(slot(40, 0), unit_kind=None, loaded=True)]) \
        is None


@pytest.mark.parametrize('material, same', [
    ('PETG-CF', False), (' petg ', True), ('Petg', True), ('PET', False), (None, False),
    ('PETG HF', False)])
def test_two_materials_are_the_same_after_trimming_and_upper_casing(material, same):
    assert (chosen([spool(slot(0, 0), material)]) == slot(0, 0)) is same


def test_with_no_material_in_the_plate_nothing_is_preselected_or_warned_of():
    choices = plate_fit.choices(PlateNeeds(None, 0.4, None), [spool(slot(0, 0), loaded=True)],
                                can_choose=True)
    assert (choices.print_from, choices.warnings) == (None, [])
    assert plate_fit.choices(None, [spool(slot(0, 0))], can_choose=True).print_from is None


DIFFERS = ("The printer reports this spool as PLA, but the plate was sliced for PETG. Load "
           "PETG, or correct the material on the printer's screen.")
NO_MATERIAL = ('The printer reports no material for this spool. The plate was sliced for PETG. '
               "Set the spool's material on the printer's screen.")


def test_each_warnings_words():
    choices = plate_fit.choices(PETG, [
        spool(EXTERNAL, 'PLA'), spool(slot(0, 2)), spool(slot(0, 3), empty=True),
        spool(slot(1, 0), None, identified=False)], can_choose=True)
    assert choices.warnings == [
        {'place': EXTERNAL, 'message': DIFFERS},
        {'place': slot(1, 0), 'message': NO_MATERIAL}]


@pytest.mark.parametrize('place', [EXTERNAL, slot(0, 0)])
def test_a_spool_set_on_the_printers_screen_counts_as_known(place):
    """No tag read (`identified` false), the material set by a person at the printer: it is
    warned of exactly as a spool whose tag was read, the external spool and an AMS slot
    alike."""
    for identified in (True, False):
        assert plate_fit.choices(PETG, [spool(place, 'PETG', identified=identified)],
                                 can_choose=True).warnings == []
        assert plate_fit.choices(PETG, [spool(place, 'PLA', identified=identified)],
                                 can_choose=True).warnings == [
            {'place': place, 'message': DIFFERS}]
        assert plate_fit.choices(PETG, [spool(place, None, identified=identified)],
                                 can_choose=True).warnings == [
            {'place': place, 'message': NO_MATERIAL}]


# -- the filament profile: the plate's against the spool's ----------------------------------

GENERIC_PETG = PlateNeeds('PETG', None, None, filament_id='GFG99', filament_profile='Generic PETG')


def warnings(needs, *sources):
    return [w['message'] for w in plate_fit.choices(needs, list(sources),
                                                    can_choose=True).warnings]


@pytest.mark.parametrize('needs, profile_id', [
    (GENERIC_PETG, 'GFG99'),    # the plate's own profile
    (GENERIC_PETG, 'GFG60'),    # the H2S's spools set to PETG on its screen: PolyLite PETG
    (GENERIC_PETG, 'GFX42'),    # an id the table does not hold
    (GENERIC_PETG, None),       # a printer reporting no profile for the spool
    (PETG, 'GFG60'),            # a sliced plate of before the profile was recorded
])
def test_the_same_material_is_a_match_with_no_warning_whatever_the_profile(needs, profile_id):
    """The owner, Mon 2026-12-07: profiles of one material are interchangeable here."""
    assert warnings(needs, spool(slot(0, 0), profile_id=profile_id)) == []


def test_each_source_names_its_profile_where_the_table_knows_it():
    objects = plate_fit.source_objects(
        [spool(slot(0, 0), profile_id='GFG60'), spool(slot(0, 1), profile_id=' gfg99 '),
         spool(slot(0, 2), profile_id='GFX42'), spool(slot(0, 3)),
         spool(slot(1, 0), empty=True, profile_id='GFG60')], can_choose=True)
    assert [o['profile'] for o in objects] == [
        'PolyLite PETG', 'Generic PETG', None, None, None]


def test_another_material_and_no_material_keep_their_warnings_whatever_the_profile():
    assert warnings(GENERIC_PETG, spool(EXTERNAL, 'PLA', profile_id='GFL99'),
                    spool(slot(0, 0), None, profile_id='GFG99')) == [DIFFERS, NO_MATERIAL]


def test_a_source_of_the_plates_profile_is_preselected_before_one_of_its_material_only():
    """The loaded slot and the first slot are PETG of another profile; the external spool is
    the plate's own (its id compared after trimming and upper-casing): it wins. With none of
    the plate's profile, the order of the material stands, whatever the profiles."""
    other = 'GFG60'
    assert chosen([spool(slot(0, 0), profile_id=other, loaded=True),
                   spool(slot(0, 1), profile_id=other), spool(EXTERNAL, profile_id=' gfg99 ')],
                  GENERIC_PETG) == EXTERNAL
    assert chosen([spool(slot(0, 0), profile_id=other),
                   spool(slot(0, 1), profile_id=other, loaded=True)], GENERIC_PETG) == slot(0, 1)
    assert chosen([spool(slot(0, 0), profile_id=other), spool(slot(0, 1))],
                  GENERIC_PETG) == slot(0, 0)
    assert chosen([spool(slot(0, 0), profile_id='GFG99')], PETG) == slot(0, 0)


def test_the_relays_table_of_profile_names_is_the_contracts():
    import json
    import os
    path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'contracts', 'examples',
                        'filament-profile-names.json')
    with open(path, encoding='utf-8') as fh:
        assert plate_fit.PROFILE_NAMES == json.load(fh)
    assert plate_fit.PROFILE_NAMES['GFG60'] == 'PolyLite PETG'


def test_a_source_that_cannot_be_chosen_carries_no_warning():
    choices = plate_fit.choices(PETG, [spool(slot(0, 0), 'PLA')], can_choose=False)
    assert choices.warnings == []


def test_the_plates_material_is_named_as_the_sliced_file_gives_it():
    needs = PlateNeeds(' petg ', None, None)
    warning = plate_fit.choices(needs, [spool(slot(0, 0), 'PLA')], can_choose=True).warnings
    assert warning[0]['message'] == ("The printer reports this spool as PLA, but the plate "
                                     "was sliced for petg. Load petg, or correct the material on "
                                     "the printer's screen.")


def test_without_the_ability_only_the_external_spool_is_preselected():
    """A connector listing `fault_codes` but not `filament_sources`, with an AMS reported: an
    AMS slot of the plate's material loaded is not preselected."""
    sources = [spool(EXTERNAL, 'PLA'), spool(slot(0, 0), loaded=True)]
    assert chosen(sources, can_choose=False) is None
    assert chosen([spool(EXTERNAL), spool(slot(0, 0), loaded=True)], can_choose=False) == \
        EXTERNAL


def test_no_sources_preselects_nothing_and_warns_of_nothing():
    choices = plate_fit.choices(PETG, None, can_choose=True)
    assert (choices.print_from, choices.warnings) == (None, [])


def test_the_example_verdict_on_a_plate_is_the_relays():
    """The contract's printer-free-for-plate.json: its sources as the relay reads them give
    its `for_plate`."""
    from service_fakes import example
    printer = example('wizard-front/printer-free-for-plate.json')['printer']
    id_of = {name: key for key, name in plate_fit.PROFILE_NAMES.items()}
    sources = [Source(place=s['place'], material=s['material'], colour=s['colour'],
                      name=s['name'], identified=s['identified'], loaded=s['loaded'],
                      empty=s['empty'], unit_kind=None if s['place']['kind'] == 'external'
                      else 'ams', profile_id=id_of.get(s['profile']))
               for s in printer['filament_sources']]
    nozzle = Nozzle(printer['nozzle']['diameter_mm'], printer['nozzle']['flow'])
    assert plate_fit.source_objects(sources, can_choose=True) == printer['filament_sources']
    assert plate_fit.for_plate(PlateNeeds('PLA', 0.4, 'high_flow'), nozzle, sources,
                               can_choose=True) == printer['for_plate']


def refusal(print_from, sources, can_choose=True):
    return plate_fit.source_refusal(print_from, sources, can_choose=can_choose)


def test_a_source_no_longer_reported_is_gone():
    report = refusal(slot(1, 0), [spool(EXTERNAL), spool(slot(0, 0))])
    assert report['code'] == 'delivery.filament_source_gone'
    assert report['detail'] == ("print_from ams unit 1 slot 0 is not among the printer's "
                                'filament sources in its last report')
    assert refusal(slot(0, 0), None)['code'] == 'delivery.filament_source_gone'


def test_an_empty_slot_is_refused_empty():
    report = refusal(slot(0, 3), [spool(EXTERNAL), spool(slot(0, 3), empty=True)])
    assert report['code'] == 'delivery.filament_source_empty'
    assert report['retryable'] is True
    assert report['detail'] == "print_from ams unit 0 slot 3 is empty in the printer's last report"


def test_a_unit_the_start_cannot_name_is_unnamable():
    report = refusal(slot(4, 0), [spool(slot(4, 0), unit_kind=None)])
    assert report['code'] == 'delivery.filament_source_unnamable'
    assert report['detail'] == ('print_from ams unit 4 slot 0: a unit of a kind the start '
                                'command cannot name')


def test_without_the_ability_another_source_than_the_external_spool_is_unnamable():
    report = refusal(slot(0, 0), [spool(EXTERNAL), spool(slot(0, 0))], can_choose=False)
    assert report['code'] == 'delivery.filament_source_unnamable'
    assert 'does not list filament_sources' in report['detail']


@pytest.mark.parametrize('place', [
    {'kind': 'ams', 'unit': True, 'slot': 0},          # True equals 1 in Python; not a number
    {'kind': 'ams', 'unit': 0},
    {'kind': 'ams', 'unit': 0, 'slot': 0, 'extra': 1},
    {'kind': 'external', 'unit': 0},
    {'kind': 'spool'}, 'external', 0])
def test_a_place_of_another_shape_is_unnamable(place):
    sources = [spool(EXTERNAL), spool(slot(1, 0)), spool(slot(0, 0))]
    assert refusal(place, sources)['code'] == 'delivery.filament_source_unnamable'


@pytest.mark.parametrize('print_from, sources, can_choose', [
    (None, [spool(slot(0, 0), empty=True)], False),       # no choice: the external spool
    (None, None, True),
    (EXTERNAL, None, False),                              # named: what no choice means
    (EXTERNAL, [spool(slot(0, 0))], True),
    (slot(0, 0), [spool(slot(0, 0), 'PLA', identified=False)], True),   # a warning only
])
def test_what_is_not_refused(print_from, sources, can_choose):
    assert refusal(print_from, sources, can_choose) is None


def test_the_refusals_are_the_contracts_examples():
    import os
    from service_fakes import example

    def expected(code):
        return example(f'wizard-front/printer-send-filament-source-{code}.json')
    assert refusal(slot(1, 0), [spool(slot(0, 0))]) == expected('gone')
    assert refusal(slot(0, 3), [spool(slot(0, 3), empty=True)]) == expected('empty')
    assert refusal(slot(4, 0), [spool(slot(4, 0), unit_kind=None)]) == expected('unnamable')
