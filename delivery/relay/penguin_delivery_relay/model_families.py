"""The printer models and their families (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Which models, and the family table").

One table, MODEL_FAMILIES, keyed by family. Each family lists its models, each with its own
standing and the mark of that standing, and the family's facts, each with its own mark. Every
cell but the H2S's is believed, except what its mark says was seen: a calibration run on one
model (the details, "How a model moves from believed to seen") corrects the family's facts and
changes only that model's standing, as data, never the code below. Marks: **seen** (at a real printer, with when), **src**
(Orca's source, believed for the printer), **post** (Bambu Lab's blog), **guide** (a
third-party guide), **claim** (a community library or report).

The functions here are the relay's seam (contracts/relay-caller.md, "What the relay asks of
its seams"), called by the relay's service: the standing of a model, the family's facts for a
sync answer, the refusals at Send and the printer's warnings, the refusal read from a start's
answer, the line of a model not yet seen, and the key of the fault tables.

A model is named in any form the relay's one table (`printer_reading.MODEL_IDS`) reads: its
model id ("O1S"), its short form ("H2S", the connector's) or the one form ("Bambu Lab H2S",
the printer record's and the printer object's).
"""

import re
import threading
import weakref
from typing import NamedTuple, Optional

from . import errors
from . import kinds
from . import printer_reading as pr

#: The standings a model can have (contracts/wizard-front-server.md, To be built:
#: `model_standing`).
STANDINGS = ('seen', 'believed', 'slicing_only', 'two_nozzles', 'not_in_catalog',
             'model_not_known')
#: The standings a send is allowed for; every other refuses with
#: `delivery.model_cannot_be_sent_to`.
SENDABLE = frozenset({'seen', 'believed'})
#: The standings that write `printer_model_not_yet_seen` at a printer's first report.
NOT_YET_SEEN = frozenset({'believed', 'slicing_only', 'two_nozzles'})


class Fact(NamedTuple):
    """One cell of the family table: its value and its mark."""
    value: object
    mark: str


#: The family's facts, each a Fact: how it reports (`whole` or `changes`; documentation, the
#: connector's merge handles both), its idle stage (documentation: `printer_reading.NO_STAGE`
#: reads -1 and 255 alike), whether it prints only from a storage card, the start's address
#: (`store`, `ftp:///<name>`, or `sdcard`, `file:///sdcard/<name>`), the upload's folder from the
#: file port's root (the two name the same file: `/sdcard` is that root), the
#: least gap between two requests for a whole report, where the two switches are on its
#: screen (for the guide page), the prefixes of its fault tables, and whether it answers the
#: model question. None where not known.
FAMILY_FIELDS = ('reports', 'idle_stage', 'needs_storage_card', 'start_address',
                 'upload_folder', 'whole_report_every_s', 'screen_place', 'fault_prefixes',
                 'answers_model_question')

_POST = ('post Mon 2025-01-20: Developer Mode "for the X1, P1, A1, and A1 Mini"')
_H2S_SEEN = 'seen Sat 2026-12-05: the first prints at the H2S'
#: Where a printer that prints from its card keeps a file, and how a start names it there: the
#: file port's root is the card, which the printer itself calls `/sdcard`. Orca's `ftp_folder`
#: `sdcard/` is that second name and no folder of the file port. Read Fri 2027-01-01 in three
#: programs used with these printers.
_CARD_IS_THE_ROOT = ('claim: bambuddy, bambu-printer-manager and ha-bambulab name a file by its '
                     'path from the root of the file port')
_CARD_START = ('claim: ha-bambulab and bambu-printer-manager start these models with '
               'file:///sdcard/ and the path from the root of the file port; bambuddy starts them '
               'with ftp://')

MODEL_FAMILIES = {
    'X1': {
        'models': {
            'X1 Carbon': Fact('believed', f'{_POST}; firmware 01.08.03.00 (guide)'),
            'X1': Fact('believed', f'{_POST}; firmware 01.08.03.00 (guide); Orca\'s own '
                                   'profile (BL-P002) not read, the row rests on the X1 '
                                   'Carbon\'s'),
            'X1E': Fact('believed', 'Orca\'s profile puts it with the X1; no source read '
                                    'says it has Developer Mode'),
        },
        'reports': Fact('whole', 'claim: OpenBambuAPI'),
        'idle_stage': Fact(-1, 'claim'),
        'needs_storage_card': Fact(False, 'src: Orca 2.4.2 support_print_without_sd true'),
        'start_address': Fact('store', 'weakly believed: Orca 2.4.2\'s profile has no '
                                       'ftp_folder (src); posts disagree (claim)'),
        'upload_folder': Fact('', 'src: Orca 2.4.2, no ftp_folder'),
        'whole_report_every_s': Fact(3, 'src: Orca\'s least gap'),
        'screen_place': Fact('Settings, then LAN Mode', 'guide'),
        'fault_prefixes': Fact((), 'src: Orca 2.4.2 resources/hms holds none; Bambu Lab\'s '
                                   'tables not fetched (backlog)'),
        'answers_model_question': Fact(True, 'claim: OpenBambuAPI, ha-bambulab'),
    },
    'P1': {
        'models': {
            'P1P': Fact('believed', f'{_POST}; firmware 01.08.02.00 (guide); seen Thu '
                                    '2026-12-31: connected, logged in to, its reports read and its '
                                    'file port\'s root listed; seen Fri 2027-01-01: a print sent to '
                                    'it finished, its report then naming no file'),
            'P1S': Fact('believed', f'{_POST}; firmware 01.08.02.00 (guide)'),
        },
        'reports': Fact('changes', 'claim; that its reports are read, seen Thu 2026-12-31 at a P1P'),
        'idle_stage': Fact(255, 'claim'),
        'needs_storage_card': Fact(True, 'src: Orca 2.4.2 support_print_without_sd false'),
        'start_address': Fact('sdcard', _CARD_START),
        'upload_folder': Fact('', f'{_CARD_IS_THE_ROOT}; seen Thu 2026-12-31 at a P1P: no upload '
                                  'to sdcard/ arrived'),
        'whole_report_every_s': Fact(300, 'claim: OpenBambuAPI\'s rule for a P1P'),
        'screen_place': Fact('Settings, then WLAN', 'guide'),
        'fault_prefixes': Fact((), 'src: Orca 2.4.2 resources/hms holds none; Bambu Lab\'s '
                                   'tables not fetched (backlog)'),
        'answers_model_question': Fact(True, 'claim: OpenBambuAPI, ha-bambulab'),
    },
    'A1': {
        'models': {
            'A1': Fact('believed', f'{_POST}; firmware 01.05.00.00 (guide)'),
            'A1 mini': Fact('believed', f'{_POST}; firmware 01.05.00.00 (guide)'),
        },
        'reports': Fact('changes', 'claim'),
        'idle_stage': Fact(255, 'claim'),
        'needs_storage_card': Fact(True, 'src: Orca 2.4.2 support_print_without_sd false'),
        'start_address': Fact('sdcard', _CARD_START),
        'upload_folder': Fact('', _CARD_IS_THE_ROOT),
        'whole_report_every_s': Fact(300, 'claim: OpenBambuAPI\'s rule for a P1P'),
        'screen_place': Fact('Settings, then WLAN, then LAN-only Mode', 'guide'),
        'fault_prefixes': Fact((), 'src: Orca 2.4.2 resources/hms holds none; Bambu Lab\'s '
                                   'tables not fetched (backlog)'),
        'answers_model_question': Fact(True, 'claim: OpenBambuAPI, ha-bambulab'),
    },
    'P2S': {
        'models': {
            'P2S': Fact('slicing_only', 'guide: shipped with Developer Mode; nothing read says '
                                        'how it reports, starts a print or shows idle'),
        },
        'reports': Fact(None, 'not known'),
        'idle_stage': Fact(None, 'not known'),
        'needs_storage_card': Fact(False, 'src: Orca 2.4.2 support_print_without_sd true'),
        'start_address': Fact(None, 'not known'),
        'upload_folder': Fact(None, 'not known'),
        'whole_report_every_s': Fact(300, 'none: the safe figure'),
        'screen_place': Fact('Settings, then LAN Mode', 'guide'),
        'fault_prefixes': Fact(('22E',), 'claim: a decoder on Bambu Lab\'s forum, not opened'),
        'answers_model_question': Fact(None, 'not known'),
    },
    'H2': {
        'models': {
            'H2S': Fact('seen', 'seen Sat 2026-12-05 and Sun 2026-12-13: printed from '
                                'PenguinSlicer'),
        },
        'reports': Fact('whole', _H2S_SEEN),
        'idle_stage': Fact(-1, _H2S_SEEN),
        'needs_storage_card': Fact(False, _H2S_SEEN),
        'start_address': Fact('store', _H2S_SEEN),
        'upload_folder': Fact('', _H2S_SEEN),
        'whole_report_every_s': Fact(3, 'src: Orca\'s least gap; the H2S takes it'),
        'screen_place': Fact('Settings, then LAN Only', _H2S_SEEN),
        'fault_prefixes': Fact(('093',), 'believed: every H2S fault read so far is in 093'),
        'answers_model_question': Fact(True, 'seen Sun 2026-12-13: the hosted log, get_version, '
                                             'product_name "Bambu Lab H2S"'),
    },
    'MK3': {
        'models': {
            'MK3S+': Fact('believed', 'read: PrusaLink 0.8.1; no print from PenguinSlicer seen'),
        },
        'reports': Fact('prusalink', 'read: PrusaLink web/main.py:192, :569 (prusalink_reading)'),
        'idle_stage': Fact(None, 'read: PrusaLink names no stage'),
        'needs_storage_card': Fact(False, 'read: PrusaLink keeps the file on its Raspberry Pi'),
        'start_address': Fact(None, 'none: PrusaLink starts a file by its name'),
        'upload_folder': Fact(None, 'none: PrusaLink takes the file by its name'),
        'whole_report_every_s': Fact(None, 'none: every answer is whole'),
        'screen_place': Fact(None, 'none: no switch to turn on'),
        'fault_prefixes': Fact((), 'none: PrusaLink names no code'),
        'answers_model_question': Fact(None, 'none: the connector reads the type itself'),
    },
    # Those with PrusaLink in their own firmware.
    'Prusa': {
        'models': {name: Fact('believed', 'read: Prusa-Firmware-Buddy 9.2.0; no print from '
                                          'PenguinSlicer seen')
                   for name in pr.PRUSA_MODELS if name != 'MK3S+'},
        'reports': Fact('prusalink', 'read: lib/WUI/nhttp/status_renderer.cpp'),
        'idle_stage': Fact(None, 'read: PrusaLink names no stage'),
        'needs_storage_card': Fact(False, 'read: it prints from the USB drive its file is sent to'),
        'start_address': Fact(None, 'none: PrusaLink starts a file by its name'),
        'upload_folder': Fact(None, 'none: PrusaLink takes the file by its name'),
        'whole_report_every_s': Fact(None, 'none: every answer is whole'),
        'screen_place': Fact(None, 'none: no switch to turn on'),
        'fault_prefixes': Fact((), 'none: PrusaLink names no code'),
        'answers_model_question': Fact(None, 'none: a person chose the model'),
    },
}

#: The models with two nozzles: no family row, neither read for a send nor sent to (the
#: backlog entry "One nozzle of a two-nozzle printer"). Their standing is `two_nozzles`.
TWO_NOZZLE_MODELS = {
    'H2D': 'src: Orca 2.4.2 ships its profile; two nozzles',
    'H2D Pro': 'src: Orca 2.4.2 ships its profile; two nozzles',
    'X2D': 'src: Orca 2.4.2 ships its profile; two nozzles',
}


# -- a model's family and standing -----------------------------------------------------------

def _family_of(short):
    for name, family in MODEL_FAMILIES.items():
        if short in family['models']:
            return name, family
    return None, None


def family_name(model) -> Optional[str]:
    """The family a model belongs to ("P1"), or None for a model no family lists."""
    return _family_of(pr.listed_model(model))[0]


def short_model(model) -> Optional[str]:
    """A listed model in the connector's short form ("H2S"), or None."""
    return pr.listed_model(model)


def one_form(model) -> Optional[str]:
    """A listed model in the one form ("Bambu Lab H2S"), or None."""
    short = pr.listed_model(model)
    return pr.full_name(short) if short is not None else None


def _standing_of(identity):
    """(the standing, the variant of `delivery.model_cannot_be_sent_to` that says why)."""
    if identity.disagrees:
        return 'model_not_known', 'model_disagrees'
    if identity.unlisted is not None:
        return 'not_in_catalog', 'not_in_catalog'
    if identity.model is None:
        return 'model_not_known', 'model_not_known'
    if identity.model in TWO_NOZZLE_MODELS:
        return 'two_nozzles', 'two_nozzles'
    _name, family = _family_of(identity.model)
    if family is None:
        return 'not_in_catalog', 'not_in_catalog'
    standing = family['models'][identity.model].value
    return standing, standing


def model_standing(model, serial=None) -> str:
    """The model's standing: its row's for a model a family lists; `two_nozzles` for a model
    of TWO_NOZZLE_MODELS; `not_in_catalog` for a model the relay's table names but no family
    lists (the H2C, the A2L) and for a name no table lists; `model_not_known` when no model
    is known or, with a serial, the answer and the serial's prefix disagree."""
    return _standing_of(pr.model_identity(model, serial))[0]


def printer_family(model) -> Optional[dict]:
    """The family's facts a sync answer gives the connector for one printer
    (contracts/connector-relay.md, To be built: `printer_family`), or None when the model is
    not known or no family lists it. A cell not known is None."""
    short = pr.listed_model(model)
    _name, family = _family_of(short)
    if family is None:
        return None
    return {'standing': family['models'][short].value,
            'start_address': family['start_address'].value,
            'upload_folder': family['upload_folder'].value,
            'whole_report_every_s': family['whole_report_every_s'].value,
            'reports': family['reports'].value}


# -- a printer's record ----------------------------------------------------------------------

def _record_model(printer):
    """The model a printer's record keeps (`model`, or a paired-printer record's
    `printer_model`), and the serial to read only when it keeps none (a paired-printer record
    of before, for a printer paired by its address)."""
    model = printer.get('model') or printer.get('printer_model')
    if isinstance(model, str) and model.strip():
        return model, None
    serial = printer.get('printer_serial')
    return None, serial if isinstance(serial, str) else None


def _record_name(printer):
    name = printer.get('name') or printer.get('printer_name')
    return name if isinstance(name, str) and name else None


def _shown_model(identity):
    """The model as a sentence names it: the one form for a listed model, else the name as
    the printer gave it."""
    if identity.model is not None:
        return pr.full_name(identity.model)
    return identity.unlisted


def model_refusal(model, serial=None, *, name=None, printer=None,
                  kind=kinds.BAMBU) -> Optional[dict]:
    """The error report `delivery.model_cannot_be_sent_to` for a model whose standing refuses
    a send, in the variant that says why, or None for a seen or believed model."""
    identity = pr.model_identity(model, serial)
    standing, variant = _standing_of(identity)
    if standing in SENDABLE:
        return None
    if kind == kinds.PRUSA:
        variant = kinds.PRUSA
    shown = _shown_model(identity)
    what = f'is a {shown}' if shown else (
        f'answers {pr.full_name(identity.answer_model)} and its serial names '
        f'{pr.full_name(identity.prefix_model)}' if identity.disagrees else 'names no model')
    return errors.report_for_code(
        'delivery.model_cannot_be_sent_to', variant=variant, name=name, model=shown,
        detail=f'{variant}: printer {printer or "of the send"} {what}, standing {standing}')


def record_model(printer) -> Optional[str]:
    """The listed model of a printer's record in the short form ("H2S"), or None when none is
    known, no table lists it, or the answer and the serial's prefix disagree."""
    return pr.model_identity(*_record_model(printer)).model


def _same_model(one, other):
    """Do two models name the same one, compared in the one form (a name no table lists by
    its text after the maker's name, case aside)?"""
    def form(model):
        listed = pr.listed_model(model)
        if listed is not None:
            return listed.upper()
        text = model.strip().upper()
        return text[len(pr.MAKER):].strip() if text.startswith(pr.MAKER.upper()) else text
    return form(one) == form(other)


def send_refusal(printer, plate, reading=None) -> Optional[dict]:
    """The error report refusing a send for the printer's model, the plate's printer type or
    the storage card, in that order, or None. `printer` is its record, `plate` what the plate
    needs (its `printer_model`, the sliced file's, read when it has one), `reading` the
    relay's reading of the printer's report (the storage card is not checked without one).
    A card state the report does not give refuses nothing: the upload's own failure speaks."""
    if printer is None:
        return None
    model, serial = _record_model(printer)
    name, printer_id = _record_name(printer), printer.get('printer')
    refusal = model_refusal(model, serial, name=name, printer=printer_id,
                            kind=kinds.kind_of(printer))
    if refusal is not None:
        return refusal
    identity = pr.model_identity(model, serial)
    shown = _shown_model(identity)
    plate_model = getattr(plate, 'printer_model', None)
    if isinstance(plate_model, str) and plate_model.strip() and shown is not None \
            and not _same_model(plate_model, shown):
        plate_shown = one_form(plate_model) or plate_model.strip()
        return errors.report_for_code(
            'delivery.plate_for_another_model', plate_model=plate_shown, name=name,
            model=shown,
            detail=f"the sliced file's printer_model is {plate_shown}; printer "
                   f'{printer_id or "of the send"} is a {shown}')
    family_key, family = _family_of(identity.model)
    if family is None or not family['needs_storage_card'].value or reading is None \
            or reading.card is None or reading.card == 1:
        return None
    code = 'delivery.storage_card_missing' if reading.card == 0 \
        else 'delivery.storage_card_problem'
    return errors.report_for_code(
        code, name=name,
        detail=f'the {family_key} family needs a storage card; the printer\'s report reads '
               f'the card state {reading.card} from {reading.card_field}')


def printer_fields(printer, reading=None) -> dict:
    """The printer object's `model_standing` and `printer_warnings` for a printer (its
    record), the standing worked out from the record's model at every answer, so that a
    restart changes nothing; the warnings from the relay's reading of its report, when given.
    With no printer, `model_not_known`, so the field is never null."""
    if printer is None:
        return {'model_standing': 'model_not_known', 'printer_warnings': []}
    model, serial = _record_model(printer)
    warnings = []
    if reading is not None and reading.signed_only:
        bit = pr.FUN_SIGNED_BIT if reading.signed_field == 'fun' else pr.FLAG3_SIGNED_BIT
        warnings.append(errors.report_for_code(
            'delivery.signed_commands_possible', name=_record_name(printer),
            detail=f"the printer's report sets bit {bit:#x} of {reading.signed_field}"))
    return {'model_standing': model_standing(model, serial), 'printer_warnings': warnings}


# -- the start's answer ----------------------------------------------------------------------

#: A refused start's answer (claim: community posts, a refused start answered with `result`
#: failed and `reason` "mqtt message verify failed"): the result's words for a failure, and
#: the word in the reason that names verification. Believed for every model; the H2S has
#: never refused a start.
FAILED_RESULTS = frozenset({'failed', 'fail'})
VERIFICATION_WORD = 'verif'


def start_refusal(answer) -> Optional[str]:
    """The code a printer's answer to the start command ends its delivery job with
    (`delivery.start_refused_unverified`), or None, the acknowledgement's own code then
    standing."""
    if not isinstance(answer, dict) or answer.get('command') != 'project_file':
        return None
    result, reason = answer.get('result'), answer.get('reason')
    if isinstance(result, str) and result.strip().lower() in FAILED_RESULTS \
            and isinstance(reason, str) and VERIFICATION_WORD in reason.lower():
        return 'delivery.start_refused_unverified'
    return None


def start_words(answer) -> Optional[str]:
    """A printer's own answer to the start command, for the detail of a print that did not
    start, or None when it gave none."""
    if not isinstance(answer, dict) or answer.get('command') != 'project_file':
        return None
    said = [answer[key] for key in ('result', 'reason') if isinstance(answer.get(key), str)]
    return f'the printer answered the start: {", ".join(said)}' if said else None


# -- a refused upload ------------------------------------------------------------------------

#: The file port's answer to an upload, as the two printer connectors quote it.
_STORE_ANSWER = re.compile(r'(?:the printer answered: |execute function: |\breply )(\d{3})\b')
#: The answers of an FTP server with no room (RFC 959), and its words for it.
FULL_ANSWERS = frozenset({'452', '552'})
FULL_WORDS = 'no space left'
#: Its answers when it cannot make or write the file (claim, bambuddy: 550 from a P1S with no
#: card in it, 553 with none, a full one or one not formatted; 451 is RFC 959's local error).
REFUSED_ANSWERS = frozenset({'451', '550', '553'})


def failure_variant(model, detail) -> Optional[str]:
    """The sentence of a failed upload (errors.VARIANTS) by the printer's own answer in `detail`:
    `storage_full` when it says it has no room, `storage_card` when a model that prints from a
    card could not make the file; None when it says neither."""
    answers = set(_STORE_ANSWER.findall(detail or ''))
    if answers & FULL_ANSWERS or FULL_WORDS in (detail or '').lower():
        return 'storage_full'
    _name, family = _family_of(pr.listed_model(model))
    if family is not None and family['needs_storage_card'].value and answers & REFUSED_ANSWERS:
        return 'storage_card'
    return None


# -- a model not yet seen --------------------------------------------------------------------

#: The lines written, by relay (the owner of the line writer, by identity: id -> (a weak
#: reference to it, its marks)), each mark a (printer id, event): each line at most once for
#: each printer id in a relay's life. An owner's entry goes when the owner does.
_written = {}
_written_lock = threading.Lock()


def _marks_of(owner):
    key = id(owner)
    entry = _written.get(key)
    if entry is not None and entry[0]() is owner:
        return entry[1]

    def gone(ref, key=key):
        if _written.get(key, (None,))[0] is ref:
            _written.pop(key, None)
    try:
        ref = weakref.ref(owner, gone)
    except TypeError:                   # an owner that takes no weak reference: kept
        def ref(owner=owner):
            return owner
    marks = set()
    _written[key] = (ref, marks)
    return marks


def _once(write_line, printer_id, event, **fields):
    owner = getattr(write_line, '__self__', write_line)
    key = (printer_id, event)
    with _written_lock:
        marks = _marks_of(owner)
        if key in marks:
            return
    write_line(event, **fields)
    with _written_lock:
        marks.add(key)


def model_seen(printer_id, model, write_line, *, group=None, connector=None,
               printer_name=None, serial=None) -> None:
    """A printer's model taken from a report. At most once for each printer id in this
    relay's life: `printer_model_not_yet_seen` while the model's standing is believed,
    slicing only or two nozzles, and for a model no table lists (`model` `unlisted`, after
    its `printer_model_unlisted`); `printer_model_disagrees` when the answer and the serial's
    prefix (`serial`, given only by a sync that still names it) disagree, never naming the
    serial."""
    identity = pr.model_identity(model, serial)
    where = {'group': group, 'connector': connector, 'printer': printer_id}
    if identity.disagrees:
        _once(write_line, printer_id, 'printer_model_disagrees', **where,
              answer=pr.full_name(identity.answer_model),
              prefix_model=pr.full_name(identity.prefix_model))
        return
    if identity.unlisted is not None:
        _once(write_line, printer_id, 'printer_model_unlisted', **where,
              model=identity.unlisted)
        _once(write_line, printer_id, 'printer_model_not_yet_seen', **where,
              printer_name=printer_name, model='unlisted')
        return
    standing, _variant = _standing_of(identity)
    if standing in NOT_YET_SEEN:
        _once(write_line, printer_id, 'printer_model_not_yet_seen', **where,
              printer_name=printer_name, model=pr.full_name(identity.model),
              family=family_name(identity.model))


# -- the fault tables ------------------------------------------------------------------------

def table_key(model, serial) -> Optional[str]:
    """The key of the fault and reading tables for a printer: its family's fault prefix for a
    model a family lists (None for a family with no table: the X1, P1 and A1, whose tables are
    not fetched, so a fault shows its code with no sentence); for any other model, or none,
    the first three characters of its serial number, upper case, as before."""
    _name, family = _family_of(pr.listed_model(model))
    if family is not None:
        prefixes = family['fault_prefixes'].value
        return prefixes[0] if prefixes else None
    if not isinstance(serial, str) or not serial:
        return None
    return serial[:3].upper()
