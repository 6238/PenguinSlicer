"""Error reports (contracts/error-report.md) for every failure printer delivery can report.

Every failure has a stable code in CODES, with the sentence a user reads, the remedy,
whether the same request may succeed if sent again, and where it happened. A failure is
reported from where it happens, by its code:

- the connector acknowledges a failed delivery job with the code (`delivery.upload_failed`,
  say) and the underlying evidence in `detail`;
- the relay builds its own refusals, expiries and print outcomes by code.

The engine's refusals of a send are one line of text (`PrinterRelay._refusal`), and a
connector that sends no code (one older than this version) gives its reason as text:
`error_report(text)` matches the texts in RULES to a code, falling through to
`delivery.job_failed`.

`detail` is the underlying evidence, with any download token cut out, since a download
path is a bearer credential. No pairing code, access code or token ever reaches a report.
"""

import json
import re
from dataclasses import dataclass
from typing import Optional

_DOWNLOAD_TOKEN_RE = re.compile(r'(/download/)[^\s\'"]+')
# A bearer token or signed connector credential that slipped into an exception's text.
_BEARER_RE = re.compile(r'(Bearer\s+)[^\s\'"]+')

#: The service's words (contracts/error-report.md, "The service's words"): the two sentences
#: every component gives for a failure of the service, character for character.
SERVICE_MESSAGE = 'Something went wrong inside PenguinSlicer.'
SERVICE_REMEDY = 'Tell PenguinSlicer developers what you were doing when it happened.'


@dataclass(frozen=True)
class Code:
    message: str            # may use {fields}; a part in [...] that names a field goes
                            # when that field is missing (see fill)
    remedy: str
    retryable: bool
    stage: Optional[str] = None
    action: Optional[str] = None


#: Every code printer delivery can report. README-details.md lists the same codes; each has a test
#: that produces it on purpose.
CODES = {
    # -- refused before any delivery job exists ------------------------------------------
    'delivery.not_paired': Code(
        'The configuration has no printer yet.',
        'Pair a printer in the printer details, then send the print again.', False, 'send'),
    'delivery.connector_never_reported': Code(
        'The printer connector has not connected to PenguinSlicer yet.',
        'Check that the printer connector is running and that its computer is on and '
        'online.', True, 'send'),
    'delivery.no_printer_status': Code(
        'The printer has not reported its status yet.',
        'Wait a moment, then send the print again.', True, 'send'),
    'delivery.connector_silent': Code(
        'The printer connector has been offline[ for {minutes} minutes| for a while].',
        'Check that the computer running the printer connector is on and online, then send '
        'the print again.', True, 'send'),
    'delivery.printer_busy': Code(
        'The printer is busy printing[ {name}| a file][, {percent} percent done].',
        'Wait for that print to finish, then send this one.', True, 'send'),
    'delivery.printer_paused': Code(
        'The printer has a paused print[, {name},] waiting for someone.',
        'Ask someone at the printer to resume or cancel the paused print, then send this '
        'one.', True, 'send'),
    'delivery.printer_unreachable': Code(
        'Cannot reach the printer. The printer connector is running, but the printer is not '
        'responding to it.',
        'Check that the printer is on and connected to the same network as the computer '
        'running the printer connector, then send the print again.', True, 'send'),
    'delivery.printer_state_unrecognised': Code(
        'PenguinSlicer does not recognise the status the printer is reporting. It cannot '
        'tell whether the printer is free.',
        'Look at the printer\'s screen, then send the print again in a moment.', True,
        'send'),
    'delivery.job_in_flight': Code(
        'Another print is already on its way to the printer.',
        'Wait until that print has started, then send this one.', True, 'send'),
    'delivery.nozzle_mismatch': Code(
        'This plate was sliced for a[ {plate_nozzle}] nozzle[; the printer reports a '
        '{printer_nozzle} nozzle| other than the one the printer reports].',
        'Fit [a {plate_nozzle} nozzle|the nozzle this plate was sliced for] to the printer, '
        'then send the print again.', False),
    # -- the filament source a send names (PR-14; plate_fit.source_refusal) ----------------
    'delivery.filament_source_gone': Code(
        'The printer no longer reports the filament source chosen to print from.',
        'Choose a filament source again, then send the print.', False),
    'delivery.filament_source_empty': Code(
        'The slot chosen to print from holds no spool.',
        'Load a spool into that slot or choose another filament source, then send the '
        'print again.', True),
    'delivery.filament_source_unnamable': Code(
        'The printer connector cannot start a print from the filament source chosen.',
        'Choose another filament source, then send the print again.', False),
    'delivery.rate_limited': Code(
        'Too many questions reached PenguinSlicer in a short time.',
        'Wait a minute, then try again.', True),
    'delivery.cancel_too_late': Code(
        'The start command for this print has already been sent to the printer, so it can '
        'no longer be cancelled from here.',
        'Press Stop print, or stop the print on the printer\'s screen, if it should not go '
        'on.', False, 'starting'),
    'delivery.start_being_sent': Code(
        'The printer connector may already have told the printer to start this print. You '
        'can no longer cancel it here.',
        'Look at the printer. If this print starts, press Stop print or stop it on the '
        'printer\'s screen. If it does not, send it again once PenguinSlicer shows how this '
        'print ended.', False, 'starting'),
    'delivery.start_not_shown_yet': Code(
        'The printer has not shown yet whether this print started. PenguinSlicer is still '
        'waiting to see.',
        'Wait for the printer to show the print, or look at the printer\'s screen.', False,
        'starting'),
    'delivery.already_finished': Code(
        'This print has already ended, so there is nothing to cancel, stop or stop '
        'following.',
        'Look at the print\'s last report to see how it ended.', False),
    # -- the print stop (PR-11) ------------------------------------------------------------
    'delivery.nothing_printing': Code(
        'Nothing is printing now, so there is nothing to stop.',
        'Look at the printer\'s status at the top of the panel.', False),
    'delivery.print_stop_unavailable': Code(
        'This printer connector is out of date and cannot stop a print from PenguinSlicer.',
        'Stop the print on the printer\'s screen. Restart the printer connector to update '
        'it, so that later prints can be stopped from PenguinSlicer.', False),
    'delivery.print_stop_lapsed': Code(
        'The print could not be stopped from here.',
        'Stop it on the printer\'s screen.', True),
    'delivery.printer_did_not_stop': Code(
        'The printer did not stop.',
        'Stop the print on the printer\'s screen.', True),
    'delivery.printer_refused_stop': Code(
        'The printer refused to stop the print.',
        'The print can be stopped on the printer\'s screen.', True),
    # -- the warning answer (warning_answers.py) ---------------------------------------------
    'delivery.warning_gone': Code(
        'The printer is no longer waiting on this warning.',
        'Look at what the printer shows now.', False),
    'delivery.warning_answer_lapsed': Code(
        'The answer did not reach the printer.',
        'Answer again, or answer the warning on the printer\'s screen.', True),
    'delivery.warning_closed': Code(
        'This warning can no longer be answered from PenguinSlicer.',
        'Answer it on the printer\'s screen.', False),
    'delivery.printer_refused_answer': Code(
        'The printer did not accept the answer.',
        'Answer the warning on the printer\'s screen.', False),
    'delivery.printer_ignored_answer': Code(
        'The printer did not act on the answer.',
        'Answer the warning on the printer\'s screen.', False),
    'delivery.still_reporting': Code(
        'The printer is still reporting this print, so it is running and can only be '
        'stopped at the printer.',
        'Stop the print on the printer\'s own screen if it should not go on.', False,
        'printing'),
    'delivery.not_started': Code(
        'This print has not been started on the printer yet, so it can still be cancelled.',
        'Cancel the print instead if it should not go ahead.', False, None, 'cancel'),
    'delivery.start_without_instance': Code(
        'This printer connector is out of date. PenguinSlicer did not let it start the '
        'print.',
        'Restart the printer connector to update it, then send the print again.',
        False, 'starting'),
    # -- the page's printer requests through the contract's Relay (service.py) ---------
    'delivery.pairing_code_unknown': Code(
        'No printer connector is showing that code right now.',
        'Check the code and try again in a moment.', True),
    'delivery.already_paired': Code(
        'The configuration already has a printer paired[, {name}].',
        'Unpair[ {name}| it] in the printer details first, then type the new code.', False),
    'delivery.unpair_while_printing': Code(
        '[{name}|The printer] is printing a plate that PenguinSlicer is following, so it '
        'cannot be unpaired now.',
        'Unpair it when the print has ended.', True),
    # -- a connection change from the page (README-details.md, "A connection change") ------
    # The sentences are the design's (docs/specs/2026-12-07-printer-unreachable-design.md,
    # "How the messages are written"). No detail names the value or its length.
    'delivery.printer_unknown': Code(
        'This printer is no longer in the configuration.',
        'Choose another printer.', False),
    'delivery.connection_change_unavailable': Code(
        'This printer connector is too old to take changes from this page.',
        'Restart it on its computer, then enter the change again.', False),
    'delivery.access_code_invalid': Code(
        'That is not an access code.',
        'Read the access code on the printer\'s screen under Settings, then LAN Only, and '
        'enter it again.', False),
    'delivery.address_invalid': Code(
        'That is not an IP address.',
        'Read the IP address on the printer\'s screen under Settings, then LAN Only, and '
        'enter it again.', False),
    # -- a Prusa printer (contracts/error-report.md, Printer delivery's) -----------------
    'delivery.username_invalid': Code(
        'That is not a username PrusaLink can have.',
        'Type the username that opens the PrusaLink page of the printer.', False),
    'delivery.password_invalid': Code(
        'That is not a password PrusaLink can have.',
        'Type the password that opens the PrusaLink page of the printer.', False),
    'delivery.connector_lacks_kind': Code(
        '[The printer connector {name}|The printer connector] cannot use a [{model}|Prusa printer] yet.',
        'Restart it on its computer. If that does not help, the printer connector that can is '
        'not out yet for that computer.', False),
    # A failure of the service: the service's words (contracts/error-report.md).
    'delivery.request_too_large': Code(SERVICE_MESSAGE, SERVICE_REMEDY, False),
    # -- several printers (docs/specs/2026-12-15-several-printers-design-details.md, "When
    # things fail"), landed as data by unit 2A; 2R raises them. A code with several
    # sentences names the default here and the others in VARIANTS.
    'delivery.connector_name_taken': Code(
        '[The configuration already has a printer connector named {name}.|The configuration '
        'already has a printer connector with that name.]',
        'Choose another name.', False),
    'delivery.printer_name_taken': Code(
        '[The configuration already has a printer named {name}.|The configuration already has '
        'a printer with that name.]',
        'Choose another name.', False),
    'delivery.name_invalid': Code(
        'A name has 1 to 40 characters.', 'Type a shorter name.', False),
    'delivery.serial_invalid': Code(
        'A serial number has 8 to 32 letters and digits.',
        'Copy it again from the printer\'s screen.', False),
    'delivery.connector_unknown': Code(
        'This printer connector is no longer in the configuration.',
        'Look at the list of printers again.', False),
    'delivery.connector_offline': Code(
        'The printer connector[ {name}] is offline.',
        'Start it, then press Add printer again.', True),
    'delivery.nozzles_invalid': Code(
        'A printer has at least one nozzle, each of a size and flow PenguinSlicer slices '
        'for.',
        'Look at the list of nozzles again.', False),
    'delivery.values_no_answer': Code(
        '[{name} did not answer.|The printer connector did not answer.]',
        'Try again in a moment.', True),
    # -- a camera picture (camera_pictures.py) ------------------------------------------
    'delivery.camera_none': Code(
        'PenguinSlicer cannot show the camera of [{name}|this printer].',
        'Check the printer in person.', False),
    'delivery.camera_off': Code(
        '[{name}|The printer] is not sharing its camera.',
        'On the printer\'s touchscreen, turn on LAN Only Liveview.', False),
    'delivery.picture_unknown': Code(
        'This picture is no longer kept.', 'Take a new picture.', True),
    'delivery.picture_failed': Code(
        'The printer connector could not get a picture from [{name}|the printer].',
        'Try again in a moment.', True),
    'delivery.picture_format': Code(
        'The camera of [{name}|this printer] sends pictures PenguinSlicer cannot show yet.',
        'Check the printer in person.', False),
    'delivery.printer_removed': Code(
        '[{remover} removed {name}|This printer was removed] before the print started.',
        'Choose another printer, then send again.', False),
    'delivery.printer_moved': Code(
        '[{remover} moved {name}|This printer was moved] to another configuration before the '
        'print started.',
        'Send it again.', False),
    'delivery.stop_after_removal': Code(
        '[{remover} removed {name}|This printer was removed] before the stop reached it.',
        'Stop the print on the printer\'s screen.', False),
    'delivery.printer_was_removed': Code(
        '[{remover} removed {name}.|This printer was removed.]',
        'Choose another printer, then send.', False),
    'delivery.too_many_printers': Code(
        'The printer connector[ {name}] already serves 10 printers.',
        'Remove one before adding another.', False),
    'delivery.too_many_connectors': Code(
        'The configuration already has 20 printer connectors.',
        'Remove one before pairing another.', False),
    'delivery.printer_not_named': Code(
        'The configuration has several printers, and this page did not say which.',
        'Reload the page to choose a printer.', False),
    'delivery.connector_needs_restart': Code(
        'The print did not start, because the printer connector needs a restart to take '
        'PenguinSlicer\'s update.',
        'Restart the printer connector on its computer, then send again.', False),
    # -- other Bambu Lab models (docs/specs/2026-12-15-other-bambu-models-design.md, "The
    # words for the printer's models"), landed as data by unit 2A; 2M raises them.
    'delivery.model_cannot_be_sent_to': Code(
        '[{name}|This printer] has not told PenguinSlicer which Bambu Lab model it is.',
        'Choose another printer.', False),
    'delivery.plate_for_another_model': Code(
        '[These parts were sliced for a {plate_model}, and {name} is a {model}.|These parts '
        'were sliced for another printer type.]',
        '[Slice them again for {name}, then send.|Slice them again for this printer, then '
        'send.]', False),
    'delivery.storage_card_missing': Code(
        '[{name}|The printer] has no storage card in it.',
        'Put a microSD card in the printer, then send again.', False),
    'delivery.storage_card_problem': Code(
        '[{name}|The printer] reports a problem with its storage card.',
        'Check the card in the printer, then send again.', False),
    'delivery.start_refused_unverified': Code(
        '[{name}|The printer] refused to start the print. It answered that it could not '
        'verify where the command came from.',
        'Check that LAN Only Mode and Developer Mode are on, then send again.', False,
        'starting'),
    'delivery.signed_commands_possible': Code(
        '[{name}|This printer] may not take commands from PenguinSlicer.',
        'If the print does not start, check that LAN Only Mode and Developer Mode are on.',
        False),
    # -- a delivery job that ended before the print started -----------------------------
    'delivery.job_not_picked_up': Code(
        'The printer connector did not pick up the print in time.',
        'Check that the printer connector is running and that its computer is on and online, '
        'then send the print again.', True, 'waiting_for_connector'),
    'delivery.job_not_confirmed': Code(
        'The printer connector picked up the print and then went offline [for {minutes} '
        'minutes|for too long]. The print was cancelled before it started.',
        'Check that the printer connector is running and that its computer is on and online, '
        'then send the print again.', True),
    'delivery.cancelled': Code(
        'The print was cancelled before it started.',
        'Send the print again when you are ready.', True),
    'delivery.printer_unreachable_at_start': Code(
        'The printer did not respond to the printer connector[ for {minutes} minutes]. The '
        'printer connector did not start the print.',
        'Check that the printer is on and connected to the same network as the computer '
        'running the printer connector, then send the print again.', True,
        'waiting_for_printer'),
    'delivery.printer_busy_at_start': Code(
        'The printer was busy with another print[, {percent} percent done], when this one '
        'arrived.',
        'Wait for that print to finish, then send this one.', True, 'waiting_for_printer'),
    'delivery.printer_state_unrecognised_at_start': Code(
        'When the print arrived, PenguinSlicer did not recognise the status the printer was '
        'reporting. The printer connector did not start the print.',
        'Look at the printer\'s screen, then send the print again.', True,
        'waiting_for_printer'),
    'delivery.earlier_start_unsettled': Code(
        'An earlier print sent to this printer may have started, and the printer has not '
        'shown[ within {minutes} minutes] whether it did. PenguinSlicer did not start this '
        'print.',
        'Look at the printer, then send this print again.', True,
        'waiting_for_earlier_print'),
    'delivery.start_not_recorded': Code(
        'The printer connector could not save a file on its computer. It did not start the '
        'print.',
        'Check that the computer running the printer connector has free space and lets the '
        'printer connector save its files, then send the print again.', True, 'starting'),
    'delivery.printer_error_at_start': Code(
        'The printer showed an error when the print was sent.',
        'Ask someone at the printer to clear the error on its screen, then send the print '
        'again.', True, 'starting'),
    # The connector's acknowledgement (PR-14): the chosen slot held no spool at the start.
    'delivery.filament_source_empty_at_start': Code(
        'The slot chosen to print from held no spool when the print was about to start, so '
        'the print was not started.',
        'Load a spool into that slot or choose another filament source, then send the print '
        'again.', True, 'starting'),
    'delivery.download_failed': Code(
        'The printer connector could not download the sliced file.',
        'Send the print again. If it fails twice, check that the computer running the '
        'printer connector is online.', True, 'downloading'),
    'delivery.download_corrupt': Code(
        'The sliced file was damaged when the printer connector downloaded it.',
        'Send the print again. If it fails twice, check that the computer running the '
        'printer connector is online.', True, 'downloading'),
    'delivery.upload_failed': Code(
        'The printer connector could not send the file to the printer. The printer\'s storage '
        'may be full.',
        'Check that the printer is on and connected to the same network as the computer '
        'running the printer connector, that its storage has room, and that LAN Only Mode '
        'and Developer Mode are on, then send the print again.', True, 'uploading'),
    'delivery.start_refused': Code(
        'The printer refused to start the print.',
        'Check the printer screen for a message, then send the print again.', True,
        'starting'),
    'delivery.start_timeout': Code(
        'The printer did not show the print as started[ within {seconds} seconds| in '
        'time].',
        'Look at the printer before sending again, because the part may be printing '
        'already. If it is not, check that LAN Only Mode and Developer Mode are on.', False,
        'starting'),
    'delivery.start_other_file': Code(
        'The printer started a different file instead of this print.',
        'Look at the printer: stop the other print if nobody meant to start it, then send '
        'this one again.', False, 'starting'),
    'delivery.job_failed': Code(
        'The printer connector could not send the print to the printer.',
        'Send the print again. If it fails twice, check the computer running the printer '
        'connector.', True),
    # -- a print that started -----------------------------------------------------------
    'delivery.print_failed': Code(
        'The print failed.',
        'Look at the printer and clear its screen, then send the print again.', True,
        'printing'),
    'delivery.print_ended_while_waiting': Code(
        'The print ended while the printer was waiting for someone.',
        'Look at the printer and clear its screen, then send the print again.', True,
        'waiting_for_person'),
    'delivery.print_vanished': Code(
        'The printer stopped reporting this print without saying it finished.',
        'Look at the printer to see whether the part is complete.', False, 'printing'),
    'delivery.outcome_unknown': Code(
        'Contact with the printer was lost after this print was handed over to be started, '
        'so PenguinSlicer cannot tell whether it is printing, has finished or never '
        'started.',
        'Check the printer to see whether the part printed, and send it again only if it '
        'did not.', False, 'printing'),
}

def _lacks_kind():
    """The sentences of `delivery.connector_lacks_kind`, by `<what was asked>:<the word of
    adds>` (kinds.py)."""
    who = '[The printer connector {name}|The printer connector]'
    use = f'{who} cannot use a [{{model}}|Prusa printer] yet.'
    job = ('The print did not start, because [the printer connector {name}|the printer '
           'connector] cannot use a [{model}|Prusa printer] yet.')
    forms = {}
    for said, message, again in (
            ('add', f'{who} cannot add a [{{model}}|Prusa printer] yet.', 'add the printer again'),
            ('send', use, 'send again'), ('job', job, 'send again'), ('use', use, 'try again')):
        for word, remedy in (
                ('restart', f'Restart it on its computer, then {again}.'),
                ('not_out', 'The printer connector for [{computer}|that computer] that can is not '
                            'out yet. Choose another printer until it is.'),
                ('other_program', 'Download the printer connector again and run it in place of '
                                  'this one.'),
                ('not_known', CODES['delivery.connector_lacks_kind'].remedy)):
            forms[f'{said}:{word}'] = (message, remedy)
    return forms


#: The codes whose sentence depends on which rule or case it is: `variant` -> (message,
#: remedy), each filled as the code's own. The code's own sentence in CODES is the first.
#: `report_for_code(code, variant=...)` picks one; a variant not listed gives the code's own.
VARIANTS = {
    'delivery.name_invalid': {
        'too_long': ('A name has 1 to 40 characters.', 'Type a shorter name.'),
        'empty': ('A name cannot be empty.', 'Type a name.'),
        'character': ('A name cannot hold that character.',
                      'Type the name again without it.'),
    },
    'delivery.printer_removed': {
        'not_started': (CODES['delivery.printer_removed'].message,
                        CODES['delivery.printer_removed'].remedy),
        'starting': ('[{remover} removed {name}|This printer was removed] as the print was '
                     'starting.',
                     'Check the printer\'s screen to see whether it started.'),
        'printing': ('[{remover} removed {name}, and PenguinSlicer|This printer was removed, '
                     'and PenguinSlicer] no longer follows this print.',
                     'Check the printer\'s screen to see how it ends.'),
    },
    'delivery.printer_moved': {
        'not_started': (CODES['delivery.printer_moved'].message,
                        CODES['delivery.printer_moved'].remedy),
        'starting': ('[{remover} moved {name}|This printer was moved] to another configuration '
                     'as the print was starting.',
                     'Check the printer\'s screen to see whether it started.'),
        'printing': ('[{remover} moved {name}|This printer was moved] to another configuration, '
                     'and PenguinSlicer no longer follows this print.',
                     'Check the printer\'s screen to see how it ends.'),
    },
    # A delivery job's final report (`send`, the code's own), and the fetch of a printer's
    # three values from a printer connector that cannot be asked (`values`).
    'delivery.connector_needs_restart': {
        'send': (CODES['delivery.connector_needs_restart'].message,
                 CODES['delivery.connector_needs_restart'].remedy),
        'values': ('[The printer connector {name}|The printer connector] needs a restart to take '
                   'PenguinSlicer\'s update.', 'Restart it on its computer, then try again.'),
        'camera': ('[The printer connector {name}|The printer connector] needs a restart before '
                   'it can take pictures.', 'Restart it on its computer, then try again.'),
        # a send of parts sliced for another build plate than Textured PEI
        'build_plate': ('[The printer connector {name}|The printer connector] needs a restart '
                        'before it can print on the build plate these parts were sliced for.',
                        'Restart it on its computer, then send again.'),
    },
    'delivery.connector_offline': {
        'picture': (CODES['delivery.connector_offline'].message,
                    'Start it, then take the picture again.'),
    },
    'delivery.printer_was_removed': {
        'send': (CODES['delivery.printer_was_removed'].message,
                 CODES['delivery.printer_was_removed'].remedy),
        'list': (CODES['delivery.printer_was_removed'].message,
                 'Look at the list of printers again.'),
    },
    'delivery.model_cannot_be_sent_to': {
        'model_not_known': (CODES['delivery.model_cannot_be_sent_to'].message,
                            CODES['delivery.model_cannot_be_sent_to'].remedy),
        'model_disagrees': ('PenguinSlicer cannot tell which Bambu Lab model [{name}|this '
                            'printer] is.', 'Choose another printer.'),
        'two_nozzles': ('PenguinSlicer cannot slice for or send to a printer with two nozzles '
                        'yet.', 'Choose another printer.'),
        'slicing_only': ('PenguinSlicer cannot send to [a {model}|this printer] yet.',
                         'Choose another printer.'),
        'not_in_catalog': ('PenguinSlicer does not slice for [a {model}|this printer] yet.',
                           'Choose another printer.'),
        'prusa': ('PenguinSlicer cannot send to [{name}|this Prusa printer] yet.',
                  'Choose another printer.'),
    },
    # The second forms for a Prusa, chosen by the printer's kind (kinds.PRUSA).
    'delivery.address_invalid': {
        'prusa': (CODES['delivery.address_invalid'].message,
                  'Read the IP address on the printer\'s screen and enter it again.'),
    },
    'delivery.upload_failed': {
        # By the printer's own answer (model_families.failure_variant).
        'storage_full': ('The printer\'s storage is full.',
                         'Delete files from the printer, then send the print again.'),
        'storage_card': ('The printer could not store the file.',
                         'Check that a microSD card is in the printer and has room, then send the '
                         'print again.'),
        'prusa': (CODES['delivery.upload_failed'].message,
                  'Check that the printer and its Raspberry Pi are on, that the Raspberry Pi is '
                  'connected to the same network as the computer running the printer connector, '
                  'and that its storage has room, then send the print again.'),
        # A Prusa with its own PrusaLink (kinds.failure_variant).
        'prusa_built_in': (CODES['delivery.upload_failed'].message,
                           'Check that the printer is on and connected to the same network as the '
                           'computer running the printer connector, and that the USB drive in it has '
                           'room, then send the print again.'),
        'prusa_no_room': ('The printer could not store the file.',
                          'Check that a USB drive is in the printer and has room, then send the print '
                          'again.'),
    },
    'delivery.start_timeout': {
        'prusa': (CODES['delivery.start_timeout'].message,
                  'Look at the printer before sending again, because the part may be printing '
                  'already.'),
    },
    'delivery.connector_lacks_kind': _lacks_kind(),
}


#: The texts the relay and older connectors produce, matched in order to a code. The named
#: groups fill the code's message.
RULES = (
    ('delivery.not_paired', r'No printer paired'),
    ('delivery.connector_never_reported',
     r"The connector's computer has not reported since the service started; "
     r'check the setup guide\.'),
    ('delivery.no_printer_status', r'No printer reporting yet; try again in a moment\.'),
    ('delivery.connector_silent', r'Printer offline, last seen (?P<minutes>\d+) min ago'),
    ('delivery.printer_busy',
     r'Printer busy(?:, printing (?P<name>.*?))?(?: at (?P<percent>\d+) percent)?'),
    ('delivery.printer_paused', r'Paused(?:, (?P<name>.*))?'),
    ('delivery.printer_unreachable', r"Printer unreachable from the connector's computer"),
    ('delivery.printer_state_unrecognised', r'Printer state not recognised: (?P<value>.*)'),
    ('delivery.job_in_flight', r'A job is already on its way to the printer'),
    ('delivery.job_not_picked_up', r'printer did not pick up the job'),
    ('delivery.job_not_confirmed', r'printer did not confirm the job'),
    ('delivery.start_refused', r'the printer refused the print start command'),
    ('delivery.start_timeout', r'the printer did not start the file within (?P<seconds>\d+)s'),
    ('delivery.printer_error_at_start', r'printer error: (?P<error>.*)'),
)

FALLBACK = 'delivery.job_failed'

_COMPILED = tuple((code, re.compile(pattern)) for code, pattern in RULES)

#: What to do at the printer while a print waits for a person: the relay's one fixed
#: sentence (contracts/wizard-front-server.md, `at_the_printer`), with the sentence that offers
#: Stop print when the print's `stop_offered` is true.
AT_THE_PRINTER = ("Fix the error showing on the printer's screen, then resume the print from "
                  "the printer's screen.")
#: Said after it for a warning the printer lets a person ignore (pause_warnings.ANSWERABLE).
IGNORE_AT_THE_PRINTER = (" If the same warning comes back and nothing is wrong, ignore it on the "
                         "printer's screen.")
#: The sentence for a Prusa: PrusaLink does not say what the printer waits for.
LOOK_AT_THE_PRINTER = "Look at the printer's screen."
STOP_INSTEAD = ' To stop the print instead, press Stop print.'
AT_THE_PRINTER_WITH_STOP = AT_THE_PRINTER + STOP_INSTEAD


#: The most characters of evidence an error report's `detail` carries, and of a connector's
#: one line of reason. A report travels in every status answer and stream event, so
#: nothing in it may grow with the size of a sliced file.
MAX_DETAIL_CHARS = 2000
MAX_REASON_CHARS = 300

#: The figures a connector may send beside a failure's code, to fill its sentence, and how
#: long each may be.
FIELD_NAMES = frozenset({'seconds', 'minutes', 'name', 'percent', 'error'})
MAX_FIELD_CHARS = 120


def capped(text, limit=MAX_DETAIL_CHARS):
    """The text cut to `limit` characters, saying how much was cut."""
    if len(text) <= limit:
        return text
    note = f' ... [{len(text) - limit} more characters cut]'
    return text[:max(0, limit - len(note))] + note


def redact(text):
    """The text with any download token or bearer credential replaced."""
    text = _DOWNLOAD_TOKEN_RE.sub(r'\1<token>', text or '')
    return _BEARER_RE.sub(r'\1<token>', text)


def reason_text(value, limit=MAX_REASON_CHARS):
    """A connector's acknowledgement `error` as the relay stores it: None when there is no
    reason (any empty value), else one string with any download token cut out, at most
    `limit` characters. A number, a list or an object is kept as its JSON text."""
    if not value:
        return None
    if not isinstance(value, str):
        value = json.dumps(value, sort_keys=True, default=str)
    return capped(redact(value[:limit * 4]), limit)


def connector_fields(value):
    """The figures a connector sent beside a failure's code, kept only when they are known
    names with short plain values; anything else is dropped."""
    if not isinstance(value, dict):
        return {}
    kept = {}
    for key, item in value.items():
        if key not in FIELD_NAMES or isinstance(item, bool):
            continue
        if isinstance(item, (int, float)):
            kept[key] = item
        elif isinstance(item, str) and item:
            kept[key] = redact(item[:MAX_FIELD_CHARS])
    return kept


def exception_text(error):
    """One line naming an exception, for the `error` text and `detail`."""
    name = error.__class__.__name__
    lines = str(error).splitlines()
    text = f'{name}: {lines[0]}' if lines and lines[0] else name
    return redact(text[:200])


# -- what the front server's Sentry sender reads (contracts/relay-caller.md) ----------------

def kind_of(code):
    """The kind of a code a relay line carries (contracts/error-report.md, "Printer
    delivery's"): `service` for a code whose sentence is the service's words
    (`delivery.request_too_large`), `user` for every other `delivery.*` code, None for
    anything else (a connector request's refusal word such as `rate_limited`)."""
    if not isinstance(code, str) or not code.startswith('delivery.'):
        return None
    definition = CODES.get(code)
    if definition is not None and definition.message == SERVICE_MESSAGE:
        return 'service'
    return 'user'


#: The relay's lines written from an exception: each carries the exception's fields
#: (`exception_fields`) beside its `error` and `trace` text, so that the front server never
#: parses `trace`. A later such line joins this set.
EXCEPTION_EVENTS = frozenset({
    'tick_failed', 'connector_request_failed', 'send_choice_failed', 'record_write_failed',
    'records_unread', 'record_unreadable', 'record_remove_failed'})
#: The most frames `exception_fields` keeps: the innermost, where the failure happened (the
#: front server's `errors.FRAMES_KEPT`).
FRAMES_KEPT = 50


def exception_fields(error):
    """An exception's fields for a line: `exception_class` (its class's name),
    `exception_message` (its message, any download token or bearer credential cut out) and
    `frames` (its traceback's frames, oldest first, each `{"file", "line", "function"}`, at
    most the innermost FRAMES_KEPT). A file is named from its package's folder on
    (`penguin_delivery_relay/service.py`), never by the machine's path to it."""
    import traceback

    frames = traceback.extract_tb(error.__traceback__)[-FRAMES_KEPT:]
    return {'exception_class': type(error).__name__,
            'exception_message': redact(str(error)),
            'frames': [{'file': _short_file(frame.filename), 'line': frame.lineno or 0,
                        'function': frame.name} for frame in frames]}


def _short_file(path):
    """`path` from the folder after the last `site-packages` or `src` on; else from its
    folder on, when that folder is one of PenguinSlicer's packages (`penguin_*`); else its
    name alone."""
    parts = path.replace('\\', '/').split('/')
    for marker in ('site-packages', 'src'):
        if marker in parts[:-1]:
            at = len(parts) - 1 - parts[::-1].index(marker)
            return '/'.join(parts[at + 1:])
    if len(parts) > 1 and parts[-2].startswith('penguin_'):
        return '/'.join(parts[-2:])
    return parts[-1]


#: `[text with {figures}|otherwise]` in a message: the text when every figure in it is
#: known, else `otherwise` (or nothing). A missing figure never reaches a sentence as
#: "None" or "unknown": every figure in CODES sits inside such a part, and a test renders
#: every message with none of them.
_OPTIONAL_RE = re.compile(r'\[([^\[\]|]*)(?:\|([^\[\]]*))?\]')
_FIELD_RE = re.compile(r'\{(\w+)\}')


def _known(value):
    return value is not None and str(value) not in ('', 'None', 'unknown')


def fill(message, values):
    """The message with its figures filled in, dropping each optional part whose figures
    are not all known."""
    def choose(match):
        part, otherwise = match.group(1), match.group(2) or ''
        if all(_known(values.get(name)) for name in _FIELD_RE.findall(part)):
            return part
        return otherwise
    return _OPTIONAL_RE.sub(choose, message).format_map(values)


def report_for_code(code, *, detail='', variant=None, **fields):
    """The error report for `code`. An unknown code (from a newer connector, say) is reported
    truthfully as `delivery.job_failed` with the code it came with kept in `detail`. For a
    code of VARIANTS, `variant` picks its sentence (the code's own when not listed)."""
    definition = CODES.get(code)
    if definition is None:
        detail = f'code {code!r} from the connector; {detail}' if code else detail
        code, definition = FALLBACK, CODES[FALLBACK]
    forms = VARIANTS.get(code, {})
    if variant not in forms and isinstance(variant, str):
        variant = variant.partition('_')[0]             # `prusa_built_in` as `prusa`
    message, remedy = forms.get(variant, (definition.message, definition.remedy))
    values = {k: v for k, v in fields.items() if v is not None}
    if not isinstance(detail, str):
        detail = reason_text(detail, MAX_DETAIL_CHARS) or ''
    report = {
        'code': code,
        'message': fill(message, values),
        'remedy': fill(remedy, values),
        'retryable': definition.retryable,
        # Cut before the redaction runs, so a huge text costs nothing; cut again after.
        'detail': capped(redact(detail[:MAX_DETAIL_CHARS * 2])),
    }
    if definition.stage:
        report['where'] = {'stage': definition.stage}
    if definition.action:
        report['action'] = definition.action
    return report


def rule_for(text):
    """(code, match) for one of the relay's failure texts; (FALLBACK, None) for any other."""
    for code, pattern in _COMPILED:
        match = pattern.fullmatch(text)
        if match:
            return code, match
    return FALLBACK, None


def error_report(text, *, code=None, detail=None, fields=None, variant=None):
    """The error report for one failure the relay reported as `text`.

    With `code` (a connector that names its failure) the code decides, filled from the
    connector's `fields` (see connector_fields); the text is the detail unless a detail is
    given. Without it the text is matched against RULES. `variant` picks the sentence of a code
    of VARIANTS."""
    if text is None:
        text = ''
    elif not isinstance(text, str):
        text = reason_text(text) or ''
    if code:
        values = connector_fields(fields)
        return report_for_code(code, detail=detail if detail else text, variant=variant, **values)
    matched, match = rule_for(text)
    fields = match.groupdict() if match else {}
    return report_for_code(matched, detail=text, variant=variant, **fields)
