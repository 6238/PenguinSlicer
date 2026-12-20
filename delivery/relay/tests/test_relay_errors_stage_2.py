"""The error codes of several printers and of other Bambu Lab models, landed as data by unit 2A
of the build before other Onshape groups: each code's sentences, filled and with none of their
figures known. The units that raise them (2R, 2M) test each produced on purpose."""

import pytest

from penguin_delivery_relay import errors

FILLED = [
    ('delivery.connector_name_taken', None, {'name': 'Shop'},
     'Another printer connector of this Onshape group is named Shop.', 'Choose another name.'),
    ('delivery.printer_name_taken', None, {'name': 'Garage H2S'},
     'Another printer of this Onshape group is named Garage H2S.', 'Choose another name.'),
    ('delivery.name_invalid', 'too_long', {}, 'A name has 1 to 40 characters.',
     'Type a shorter name.'),
    ('delivery.name_invalid', 'empty', {}, 'A name cannot be empty.', 'Type a name.'),
    ('delivery.name_invalid', 'character', {}, 'A name cannot hold that character.',
     'Type the name again without it.'),
    ('delivery.serial_invalid', None, {}, 'A serial number has 8 to 32 letters and digits.',
     "Copy it again from the printer's screen."),
    ('delivery.connector_unknown', None, {},
     'This printer connector is no longer in this Onshape group.',
     'Look at the list of printers again.'),
    ('delivery.connector_offline', None, {'name': 'Shop'},
     'The printer connector Shop is offline.', 'Start it, then press Add printer again.'),
    ('delivery.nozzles_invalid', None, {},
     'A printer has at least one nozzle, each of a size and flow PenguinSlicer slices for.',
     'Look at the list of nozzles again.'),
    ('delivery.values_no_answer', None, {'name': 'Shop'}, 'Shop did not answer.',
     'Try again in a moment.'),
    ('delivery.printer_removed', 'not_started', {'remover': 'Sam Rivera', 'name': 'Garage H2S'},
     'Sam Rivera removed Garage H2S before the print started.',
     'Choose another printer, then send again.'),
    ('delivery.printer_removed', 'starting', {'remover': 'Sam Rivera', 'name': 'Garage H2S'},
     'Sam Rivera removed Garage H2S as the print was starting.',
     "Check the printer's screen to see whether it started."),
    ('delivery.printer_removed', 'printing',
     {'remover': 'Sam Rivera', 'name': "the printer connector Alex's house"},
     "Sam Rivera removed the printer connector Alex's house, and PenguinSlicer no longer "
     'follows this print.', "Check the printer's screen to see how it ends."),
    ('delivery.stop_after_removal', None, {'remover': 'Sam Rivera', 'name': 'Garage H2S'},
     'Sam Rivera removed Garage H2S before the stop reached it.',
     "Stop the print on the printer's screen."),
    ('delivery.printer_was_removed', 'send', {'remover': 'Sam Rivera', 'name': 'Garage H2S'},
     'Sam Rivera removed Garage H2S.', 'Choose another printer, then send.'),
    ('delivery.printer_was_removed', 'list', {'remover': 'Sam Rivera', 'name': 'Garage H2S'},
     'Sam Rivera removed Garage H2S.', 'Look at the list of printers again.'),
    ('delivery.too_many_printers', None, {'name': 'Shop'},
     'The printer connector Shop already serves 10 printers.',
     'Remove one before adding another.'),
    ('delivery.too_many_connectors', None, {},
     'This Onshape group already has 20 printer connectors.',
     'Remove one before pairing another.'),
    ('delivery.printer_not_named', None, {},
     'This Onshape group has several printers, and this page did not say which.',
     'Reload the page to choose a printer.'),
    ('delivery.connector_needs_restart', None, {},
     "The print did not start, because the printer connector needs a restart to take "
     "PenguinSlicer's update.", 'Restart the printer connector on its computer, then send again.'),
    ('delivery.connector_needs_restart', 'values', {'name': 'Shop'},
     "The printer connector Shop needs a restart to take PenguinSlicer's update.",
     'Restart it on its computer, then try again.'),
    ('delivery.connector_needs_restart', 'values', {},
     "The printer connector needs a restart to take PenguinSlicer's update.",
     'Restart it on its computer, then try again.'),
    ('delivery.printer_unknown', None, {}, 'This printer is no longer in this Onshape group.',
     'Choose another printer.'),
    ('delivery.model_cannot_be_sent_to', 'model_not_known', {'name': "Alex's printer"},
     "Alex's printer has not told PenguinSlicer which Bambu Lab model it is.",
     'Choose another printer.'),
    ('delivery.model_cannot_be_sent_to', 'model_disagrees', {'name': "Alex's printer"},
     "PenguinSlicer cannot tell which Bambu Lab model Alex's printer is.",
     'Choose another printer.'),
    ('delivery.model_cannot_be_sent_to', 'two_nozzles', {},
     'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.',
     'Choose another printer.'),
    ('delivery.model_cannot_be_sent_to', 'slicing_only', {'model': 'Bambu Lab P2S'},
     'PenguinSlicer cannot send to a Bambu Lab P2S yet.', 'Choose another printer.'),
    ('delivery.model_cannot_be_sent_to', 'not_in_catalog', {'model': 'Bambu Lab H2C'},
     'PenguinSlicer does not slice for a Bambu Lab H2C yet.', 'Choose another printer.'),
    ('delivery.plate_for_another_model', None,
     {'plate_model': 'Bambu Lab H2S', 'name': 'Shop P1S', 'model': 'Bambu Lab P1S'},
     'These parts were sliced for a Bambu Lab H2S, and Shop P1S is a Bambu Lab P1S.',
     'Slice them again for Shop P1S, then send.'),
    ('delivery.storage_card_missing', None, {'name': 'Shop P1S'},
     'Shop P1S has no storage card in it.',
     'Put a microSD card in the printer, then send again.'),
    ('delivery.storage_card_problem', None, {'name': 'Shop P1S'},
     'Shop P1S reports a problem with its storage card.',
     'Check the card in the printer, then send again.'),
    ('delivery.start_refused_unverified', None, {'name': 'Shop P1S'},
     'Shop P1S refused to start the print. It answered that it could not verify where the '
     'command came from.',
     'Check that LAN Only Mode and Developer Mode are on, then send again.'),
    ('delivery.signed_commands_possible', None, {'name': 'Shop P1S'},
     'Shop P1S may not take commands from PenguinSlicer.',
     'If the print does not start, check that LAN Only Mode and Developer Mode are on.'),
]


@pytest.mark.parametrize('code, variant, fields, message, remedy', FILLED)
def test_each_codes_sentences_fill(code, variant, fields, message, remedy):
    report = errors.report_for_code(code, variant=variant, detail='d', **fields)
    assert (report['message'], report['remedy']) == (message, remedy)
    assert errors.kind_of(code) == 'user'


@pytest.mark.parametrize('code, variant', sorted({(c, v) for c, v, *_ in FILLED}, key=str))
def test_no_variant_ever_shows_a_missing_figure(code, variant):
    for fields in ({}, {'name': None, 'remover': None, 'model': None}, {'name': 'unknown'}):
        report = errors.report_for_code(code, variant=variant, **fields)
        for text in (report['message'], report['remedy']):
            for missing in ('None', 'unknown', '{', '}', '[', ']', '  ', ' ,', ' .'):
                assert missing not in text, (code, variant, fields, text)


@pytest.mark.parametrize('code', ['delivery.upload_failed', 'delivery.start_timeout'])
def test_an_upload_refused_or_a_start_not_shown_says_to_check_lan_only_and_developer_mode(code):
    """The other models' design: the failures of an upload and of a start the printer did not
    show (its `upload_refused` and `start_not_shown`) gain the step about LAN Only Mode and
    Developer Mode, which a printer of another model may need turned on."""
    remedy = errors.report_for_code(code, detail='d')['remedy']
    assert 'LAN Only Mode and Developer Mode are on' in remedy, remedy


def test_a_variant_not_listed_gives_the_codes_own_sentence():
    assert errors.report_for_code('delivery.name_invalid', variant='other')['message'] == \
        'A name has 1 to 40 characters.'
